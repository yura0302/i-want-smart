#!/usr/bin/env python3
"""im-so-smart: the single owner of state (attempts, profile) and rules (quadrant, schedule).

Python 3.9 stdlib only. See SPEC.md for the CLI contract.
"""
import argparse
import json
import os
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
ID_RE = re.compile(r"^[a-z0-9-]+\.[a-z0-9-]+$")
ROLE_RE = re.compile(r"^[a-z0-9-]+$")
PASS_SCORE = 0.7
CONFIDENT = 3
MIN_DEPTH = 2  # interview: must get past "what" and "how" to pass
# (confidence >= CONFIDENT, passed) -> quadrant
QUADRANT = {
    (True, True): "known",
    (True, False): "illusion",
    (False, True): "hidden",
    (False, False): "unknown",
}
# quadrant -> (base days, doubles with each consecutive repeat)
INTERVAL = {
    "illusion": (0, False),
    "unknown": (1, False),
    "hidden": (2, False),
    "known": (3, True),
}
MAX_INTERVAL = 60
GOALS = ("interview", "course", "self")
SOURCES = ("pack", "code", "interview")
DEFAULT_PROFILE = {"roles": ["cs-core"], "goal": "self", "deadline": None}


class IwsError(Exception):
    pass


def home():
    return Path(os.environ.get("IWS_HOME") or Path.home() / ".im-so-smart")


def now():
    fixed = os.environ.get("IWS_TODAY")
    if not fixed:
        return datetime.now().replace(microsecond=0)
    try:
        return datetime.fromisoformat(fixed)
    except ValueError:
        raise IwsError(f"IWS_TODAY 형식 오류: {fixed}")


def parse_date(text, what):
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise IwsError(f"{what}는 YYYY-MM-DD여야 함: {text}")


def write_atomic(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


# ---------- packs (boundary) ----------

def _str(v):
    return isinstance(v, str) and v.strip() != ""


def _strs(v):
    return isinstance(v, list) and all(_str(x) for x in v)


def pack_errors(raw, where):
    """Shape errors of one pack, all at once so authors fix them in one pass."""
    if not isinstance(raw, dict):
        return [f"{where}: 최상위가 객체가 아님"]
    errs = [f"{where}: {k}가 비었음" for k in ("role", "title") if not _str(raw.get(k))]
    if _str(raw.get("role")) and not ROLE_RE.match(raw["role"]):
        errs.append(f"{where}: role은 소문자, 숫자, - 만: {raw['role']!r}")
    concepts = raw.get("concepts")
    if not isinstance(concepts, list) or not concepts:
        return errs + [f"{where}: concepts가 비었거나 목록이 아님"]
    seen = set()
    for i, c in enumerate(concepts):
        at = f"{where} concepts[{i}]"
        if not isinstance(c, dict):
            errs.append(f"{at}: 객체가 아님")
            continue
        cid = c.get("id")
        if not (isinstance(cid, str) and ID_RE.match(cid)):
            errs.append(f"{at}: id는 <영역>.<이름> 꼴, 소문자 숫자 - 만: {cid!r}")
        elif cid in seen:
            errs.append(f"{at}: 팩 안에서 id 중복 {cid}")
        seen.add(cid)
        errs += [f"{at}: {k}가 비었음" for k in ("title", "question") if not _str(c.get(k))]
        errs += [f"{at}: {k}는 문자열 목록이어야 함" for k in ("prereq", "misconceptions") if not _strs(c.get(k))]
        atoms = c.get("atoms")
        if not (_strs(atoms) and 2 <= len(atoms) <= 5 and len(set(atoms)) == len(atoms)):
            errs.append(f"{at}: atoms는 서로 다른 문자열 2~5개여야 함")
    return errs


def read_pack(path):
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise IwsError(f"{path}: 읽기 실패: {e}")
    errs = pack_errors(raw, str(path))
    if errs:
        raise IwsError("\n".join(errs))
    return raw


def pack_files():
    # Builtin first, then user packs; this order is the "pack order" for new concepts.
    return sorted((SCRIPT_DIR / "packs").glob("*.json")) + sorted((home() / "packs").glob("*.json"))


def index_concepts(packs):
    """Cross-pack checks. Returns {id: concept + role} in pack order."""
    concepts, owner = {}, {}
    for path, raw in packs:
        for c in raw["concepts"]:
            if c["id"] in concepts:
                raise IwsError(f"개념 id 중복 {c['id']}: {owner[c['id']]} 와 {path}")
            concepts[c["id"]] = dict(c, role=raw["role"])
            owner[c["id"]] = path
    for c in concepts.values():
        unknown = [p for p in c["prereq"] if p not in concepts]
        if unknown:
            raise IwsError(f"{owner[c['id']]}: {c['id']}의 prereq가 없는 개념을 가리킴: {', '.join(unknown)}")
    return concepts


def load_packs():
    packs = [(p, read_pack(p)) for p in pack_files()]
    return packs, index_concepts(packs)


# ---------- state ----------

def read_attempts():
    f = home() / "attempts.jsonl"
    if not f.exists():
        return []
    try:
        return [json.loads(line) for line in f.read_text(encoding="utf-8").splitlines() if line.strip()]
    except ValueError as e:
        raise IwsError(f"{f}: 손상된 줄: {e}")


def history_by_concept(attempts):
    out = {}
    for a in attempts:
        out.setdefault(a["concept"], []).append(a)
    return out


def read_profile():
    f = home() / "profile.json"
    p = dict(DEFAULT_PROFILE)
    if f.exists():
        try:
            p.update(json.loads(f.read_text(encoding="utf-8")))
        except ValueError as e:
            raise IwsError(f"{f}: {e}")
    return p


def deadline_of(profile):
    d = profile.get("deadline")
    return parse_date(d, "deadline") if d else None


# ---------- rules (pure) ----------

def quadrant(confidence, score, depth=None):
    passed = score >= PASS_SCORE and (depth is None or depth >= MIN_DEPTH)
    return QUADRANT[(confidence >= CONFIDENT, passed)]


def next_review(history, deadline):
    """Due date from a concept's attempts (oldest first)."""
    last = history[-1]
    q = last["quadrant"]
    base, doubles = INTERVAL[q]
    streak = 1
    if doubles:
        streak = 0
        for a in reversed(history):
            if a["quadrant"] != q:
                break
            streak += 1
    days = min(MAX_INTERVAL, base * 2 ** (streak - 1))
    day = datetime.fromisoformat(last["at"]).date()
    if deadline:
        days = min(days, max(0, (deadline - day).days // 2))
    return day + timedelta(days=days)


def in_scope(c, topic, roles):
    if topic is None:
        return c["role"] in roles
    return c["role"] == topic or c["id"].startswith(topic) or topic.lower() in c["title"].lower()


def due_reviews(concepts, histories, ids, deadline, today):
    """[(id, quadrant)] due today: illusion first, then most overdue, then pack order."""
    due = []
    for cid in ids:
        h = histories.get(cid)
        if not h:
            continue
        when = next_review(h, deadline)
        if when <= today:
            q = h[-1]["quadrant"]
            due.append(((q != "illusion", -(today - when).days), cid, q))
    due.sort(key=lambda t: t[0])  # stable: ties keep pack order
    return [(cid, q) for _, cid, q in due]


def new_concepts(concepts, histories, ids):
    # A prereq counts once it was attempted, is asked earlier in this batch, or lies outside the scope.
    # Prereqs order questions inside the scope; they never lock a concept out of it.
    scope, picked = set(ids), []
    for cid in ids:
        if cid not in histories and all(p in histories or p in picked or p not in scope
                                        for p in concepts[cid]["prereq"]):
            picked.append(cid)
    return picked


class State:
    """Everything a read command needs, loaded once."""

    def __init__(self, topic=None):
        _, self.concepts = load_packs()
        self.profile = read_profile()
        self.deadline = deadline_of(self.profile)
        self.histories = history_by_concept(read_attempts())
        self.today = now().date()
        roles = self.profile["roles"]
        self.ids = [cid for cid, c in self.concepts.items() if in_scope(c, topic, roles)]

    def reviews(self, ids=None):
        return due_reviews(self.concepts, self.histories, self.ids if ids is None else ids, self.deadline, self.today)


# ---------- commands ----------

def out(obj):
    print(json.dumps(obj, ensure_ascii=False))


def cmd_next(args):
    if args.n < 1:
        raise IwsError("--n은 1 이상")
    s = State(args.topic)
    items = [(cid, "review", q) for cid, q in s.reviews()]
    items += [(cid, "new", None) for cid in new_concepts(s.concepts, s.histories, s.ids)]
    out([
        {"id": cid, "title": s.concepts[cid]["title"], "question": s.concepts[cid]["question"],
         "role": s.concepts[cid]["role"], "reason": reason, "quadrant": q}
        for cid, reason, q in items[: args.n]
    ])


def cmd_rubric(args):
    _, concepts = load_packs()
    if args.id not in concepts:
        raise IwsError(f"알 수 없는 개념: {args.id}")
    out(concepts[args.id])


def parse_grade(text, atoms):
    try:
        g = json.loads(text)
    except ValueError as e:
        raise IwsError(f"--grade가 JSON이 아님: {e}")
    if not isinstance(g, dict):
        raise IwsError("--grade는 객체여야 함")
    hit, missing, mis = g.get("atoms_hit"), g.get("missing"), g.get("misconception")
    if not (_strs(hit) and _strs(missing)):
        raise IwsError("atoms_hit과 missing은 문자열 목록이어야 함")
    if mis is not None and not isinstance(mis, str):
        raise IwsError("misconception은 문자열 또는 null")
    # The grader puts each rubric atom in exactly one of the two lists.
    if sorted(hit + missing) != sorted(atoms):
        raise IwsError("atoms_hit과 missing은 루브릭 atoms를 겹침 없이 하나씩 나눠 담아야 함")
    return hit, missing, mis


def cmd_log(args):
    if args.depth is not None and not 0 <= args.depth <= 5:
        raise IwsError("--depth는 0~5")
    _, concepts = load_packs()
    c = concepts.get(args.concept)
    if c is None:
        raise IwsError(f"알 수 없는 개념: {args.concept}")
    hit, missing, mis = parse_grade(args.grade, c["atoms"])
    score = len(hit) / len(c["atoms"])
    record = {
        "concept": args.concept,
        "at": now().isoformat(),
        "confidence": args.confidence,
        "atoms_hit": len(hit),
        "atoms_total": len(c["atoms"]),
        "missing": missing,
        "misconception": mis,
        "depth": args.depth,
        "source": args.source,
        "quadrant": quadrant(args.confidence, score, args.depth),
    }
    history = history_by_concept(read_attempts()).get(args.concept, []) + [record]
    when = next_review(history, deadline_of(read_profile()))
    f = home() / "attempts.jsonl"
    f.parent.mkdir(parents=True, exist_ok=True)
    with f.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    out({"quadrant": record["quadrant"], "score": round(score, 2), "next_review": when.isoformat()})


def cmd_map(args):
    s = State(args.topic)
    lines = []
    for role in dict.fromkeys(s.concepts[cid]["role"] for cid in s.ids):
        ids = [cid for cid in s.ids if s.concepts[cid]["role"] == role]
        latest = {cid: s.histories[cid][-1]["quadrant"] for cid in ids if cid in s.histories}
        counts = " / ".join(f"{q} {list(latest.values()).count(q)}" for q in INTERVAL)
        lines.append(f"[{role}] {counts} / untried {len(ids) - len(latest)}")
        lines += [f"  illusion: {cid} {s.concepts[cid]['title']}" for cid, q in latest.items() if q == "illusion"]
    lines.append(f"due today: {len(s.reviews())}")
    print("\n".join(lines))


def cmd_due(args):
    s = State()
    due = s.reviews()
    if not due:
        return
    illusions = sum(1 for _, q in due if q == "illusion")
    note = f" ({illusions} illusion)" if illusions else ""
    line = f"im-so-smart: {len(due)} due today{note}. /im-so-smart"
    if args.hook:
        # SessionStart plain stdout only reaches Claude; systemMessage is what the user sees.
        out({"systemMessage": line,
             "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": line}})
    else:
        print(line)


def cmd_profile(args):
    p = read_profile()
    if args.roles is not None:
        roles = [r.strip() for r in args.roles.split(",") if r.strip()]
        known = {raw["role"] for _, raw in load_packs()[0]}
        unknown = [r for r in roles if r not in known]
        if not roles or unknown:
            raise IwsError(f"알 수 없는 role: {', '.join(unknown) or '(비었음)'}. 있는 role: {', '.join(sorted(known))}")
        p["roles"] = roles
    if args.goal is not None:
        p["goal"] = args.goal
    if args.deadline is not None:
        p["deadline"] = None if args.deadline == "none" else parse_date(args.deadline, "--deadline").isoformat()
    if (args.roles, args.goal, args.deadline) != (None, None, None):
        write_atomic(home() / "profile.json", json.dumps(p, ensure_ascii=False) + "\n")
    out(dict(p, exists=(home() / "profile.json").exists()))


def cmd_packs(args):
    packs, _ = load_packs()
    out([{"role": raw["role"], "title": raw["title"], "count": len(raw["concepts"]), "path": str(path)}
         for path, raw in packs])


def checked_pack(path, replacing=None):
    """Read a pack and prove it loads next to the installed ones, so saving it can never break loading."""
    raw = read_pack(path)
    skip = {path, replacing or path}
    others = [(p, r) for p, r in load_packs()[0] if p.resolve() not in skip]
    index_concepts(others + [(path, raw)])
    return raw


def cmd_validate_pack(args):
    raw = checked_pack(Path(args.file).resolve())
    out({"ok": True, "count": len(raw["concepts"])})


def cmd_save_pack(args):
    src = Path(args.file).resolve()
    dest = (home() / "packs" / (read_pack(src)["role"] + ".json")).resolve()
    raw = checked_pack(src, replacing=dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    write_atomic(dest, json.dumps(raw, ensure_ascii=False, indent=2) + "\n")
    p = read_profile()
    if raw["role"] not in p["roles"]:
        p["roles"] = p["roles"] + [raw["role"]]
        write_atomic(home() / "profile.json", json.dumps(p, ensure_ascii=False) + "\n")
    out({"ok": True, "role": raw["role"], "count": len(raw["concepts"]), "path": str(dest)})


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise IwsError(message)


def build_parser():
    p = Parser(prog="iws.py")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("next")
    s.add_argument("--topic")
    s.add_argument("--n", type=int, default=5)
    s.set_defaults(fn=cmd_next)

    s = sub.add_parser("rubric")
    s.add_argument("id")
    s.set_defaults(fn=cmd_rubric)

    s = sub.add_parser("log")
    s.add_argument("--concept", required=True)
    s.add_argument("--confidence", type=int, required=True, choices=range(1, 5))
    s.add_argument("--grade", required=True)
    s.add_argument("--depth", type=int)
    s.add_argument("--source", choices=SOURCES, default="pack")
    s.set_defaults(fn=cmd_log)

    s = sub.add_parser("map")
    s.add_argument("--topic")
    s.set_defaults(fn=cmd_map)

    s = sub.add_parser("due")
    s.add_argument("--hook", action="store_true", help="SessionStart hook JSON으로 감싸 출력")
    s.set_defaults(fn=cmd_due)

    s = sub.add_parser("profile")
    s.add_argument("--roles")
    s.add_argument("--goal", choices=GOALS)
    s.add_argument("--deadline")
    s.set_defaults(fn=cmd_profile)

    s = sub.add_parser("packs")
    s.set_defaults(fn=cmd_packs)

    s = sub.add_parser("validate-pack")
    s.add_argument("file")
    s.set_defaults(fn=cmd_validate_pack)

    s = sub.add_parser("save-pack")
    s.add_argument("file")
    s.set_defaults(fn=cmd_save_pack)
    return p


def main(argv=None):
    try:
        args = build_parser().parse_args(argv)
        args.fn(args)
    except IwsError as e:
        print(f"iws: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
