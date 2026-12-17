import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "skills" / "im-so-smart" / "iws.py"
DAY0 = date(2026, 12, 1)

ATOMS = ["a1", "a2", "a3"]
FIXTURE = {
    "role": "zz",
    "title": "테스트 팩",
    "concepts": [
        {"id": "zz.one", "title": "One", "question": "q1", "prereq": [], "atoms": ATOMS, "misconceptions": []},
        {"id": "zz.two", "title": "Two", "question": "q2", "prereq": ["zz.one"], "atoms": ATOMS, "misconceptions": []},
        {"id": "zz.three", "title": "Three", "question": "q3", "prereq": [], "atoms": ATOMS, "misconceptions": []},
    ],
}


def grade(n_hit):
    return json.dumps({"atoms_hit": ATOMS[:n_hit], "missing": ATOMS[n_hit:], "misconception": None})


class IwsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        # Run a copy so the builtin packs/ next to the real script never leak into these tests.
        shutil.copy(SCRIPT, self.tmp / "iws.py")
        self.home = self.tmp / "home"
        self.write_pack("zz.json", FIXTURE)
        self.run_ok("profile", "--roles", "zz")

    def write_pack(self, name, pack):
        d = self.home / "packs"
        d.mkdir(parents=True, exist_ok=True)
        (d / name).write_text(json.dumps(pack), encoding="utf-8")
        return d / name

    def cli(self, *args, day=DAY0):
        env = dict(os.environ, IWS_HOME=str(self.home), IWS_TODAY=day.isoformat())
        return subprocess.run([sys.executable, str(self.tmp / "iws.py"), *args],
                              capture_output=True, text=True, env=env)

    def run_ok(self, *args, day=DAY0):
        r = self.cli(*args, day=day)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def log(self, concept, confidence, hit, day=DAY0):
        return json.loads(self.run_ok("log", "--concept", concept, "--confidence", str(confidence),
                                      "--grade", grade(hit), day=day))

    def next_ids(self, day=DAY0):
        return [(i["id"], i["reason"], i["quadrant"]) for i in json.loads(self.run_ok("next", day=day))]

    def test_quadrant_cells(self):
        cases = [(4, 3, "known"), (3, 2, "illusion"), (2, 3, "hidden"), (1, 0, "unknown")]
        for confidence, hit, expected in cases:
            with self.subTest(confidence=confidence, hit=hit):
                self.assertEqual(self.log("zz.one", confidence, hit)["quadrant"], expected)

    def test_illusion_comes_first_in_next(self):
        self.log("zz.one", 1, 0, day=DAY0)  # unknown, due DAY0+1
        self.log("zz.three", 4, 1, day=DAY0 + timedelta(5))  # illusion, due same day
        reviews = [x for x in self.next_ids(day=DAY0 + timedelta(5)) if x[1] == "review"]
        self.assertEqual(reviews, [("zz.three", "review", "illusion"), ("zz.one", "review", "unknown")])

    def test_known_streak_doubles_and_caps_at_60(self):
        day, gaps = DAY0, []
        for _ in range(7):
            nxt = date.fromisoformat(self.log("zz.one", 4, 3, day=day)["next_review"])
            gaps.append((nxt - day).days)
            day = nxt
        self.assertEqual(gaps, [3, 6, 12, 24, 48, 60, 60])

    def test_streak_resets_after_other_quadrant(self):
        self.log("zz.one", 4, 3)
        self.log("zz.one", 1, 0)
        self.assertEqual(self.log("zz.one", 4, 3)["next_review"], (DAY0 + timedelta(3)).isoformat())

    def test_deadline_caps_interval(self):
        self.run_ok("profile", "--deadline", (DAY0 + timedelta(4)).isoformat())
        self.assertEqual(self.log("zz.one", 4, 3)["next_review"], (DAY0 + timedelta(2)).isoformat())
        self.run_ok("profile", "--deadline", (DAY0 - timedelta(1)).isoformat())
        self.assertEqual(self.log("zz.three", 2, 3)["next_review"], DAY0.isoformat())

    def test_log_rejects_unknown_concept(self):
        r = self.cli("log", "--concept", "zz.nope", "--confidence", "3", "--grade", grade(3))
        self.assertEqual(r.returncode, 1)
        self.assertFalse((self.home / "attempts.jsonl").exists())

    def test_log_rejects_grade_not_matching_atoms(self):
        bad = [
            {"atoms_hit": ["a1"], "missing": ["a2"], "misconception": None},  # a3 dropped
            {"atoms_hit": ["a1", "a2"], "missing": ["a3", "zzz"], "misconception": None},  # unknown atom
            {"atoms_hit": ["a1", "a2"], "missing": ["a2", "a3"], "misconception": None},  # overlap
        ]
        for g in bad:
            with self.subTest(grade=g):
                r = self.cli("log", "--concept", "zz.one", "--confidence", "3", "--grade", json.dumps(g))
                self.assertEqual(r.returncode, 1)
        self.assertFalse((self.home / "attempts.jsonl").exists())

    def test_new_concepts_gated_by_prereq(self):
        self.assertEqual(self.next_ids(), [("zz.one", "new", None), ("zz.three", "new", None)])
        self.log("zz.one", 1, 0)
        self.assertIn(("zz.two", "new", None), self.next_ids())

    def test_due_silent_on_empty_log_and_counts_after(self):
        self.assertEqual(self.run_ok("due"), "")
        self.assertEqual(self.run_ok("due", "--hook"), "")
        self.log("zz.one", 4, 0)  # illusion, due now
        self.assertEqual(self.run_ok("due").strip(), "im-so-smart: 1 due today (1 illusion). /im-so-smart")
        hook = json.loads(self.run_ok("due", "--hook"))
        self.assertIn("1 due today", hook["systemMessage"])
        self.assertEqual(hook["hookSpecificOutput"]["hookEventName"], "SessionStart")

    def test_validate_pack(self):
        one_atom = json.loads(json.dumps(FIXTURE))
        one_atom["role"] = "yy"
        for i, c in enumerate(one_atom["concepts"]):
            c["id"] = f"yy.c{i}"
            c["prereq"] = []
        good = self.tmp / "good.json"
        good.write_text(json.dumps(one_atom), encoding="utf-8")
        self.assertEqual(json.loads(self.run_ok("validate-pack", str(good))), {"ok": True, "count": 3})
        one_atom["concepts"][0]["atoms"] = ["only"]
        bad = self.tmp / "bad.json"
        bad.write_text(json.dumps(one_atom), encoding="utf-8")
        self.assertEqual(self.cli("validate-pack", str(bad)).returncode, 1)

    def test_duplicate_id_across_packs_is_load_error(self):
        dup = dict(FIXTURE, role="other", concepts=[FIXTURE["concepts"][0]])
        self.write_pack("other.json", dup)
        self.assertEqual(self.cli("packs").returncode, 1)
        self.assertEqual(self.cli("next").returncode, 1)

    def test_packs_lists_fixture(self):
        packs = json.loads(self.run_ok("packs"))
        self.assertEqual([(p["role"], p["count"]) for p in packs], [("zz", 3)])

    def test_packs_with_no_packs_at_all(self):
        (self.home / "packs" / "zz.json").unlink()
        self.assertEqual(json.loads(self.run_ok("packs")), [])


if __name__ == "__main__":
    unittest.main()
