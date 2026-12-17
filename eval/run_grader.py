"""채점관 정확도 측정. agents/im-so-smart-grader.md 본문을 system prompt로 claude -p에 넣고 라벨 답안 12개를 채점한다.

통과 기준 (한 답안): 채점관 hit 집합과 expected_hit의 차이가 원자 1개 이하이고, 0.7 기준 점수 구간이 같음.
전체 기준: 10/12 이상, wrong 라벨은 전부 0.7 미만.
실행: python3 eval/run_grader.py
"""
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "skills/im-so-smart/iws.py"
body = (ROOT / "agents/im-so-smart-grader.md").read_text().split("---", 2)[2]
cases = json.loads((ROOT / "eval/grader-cases.json").read_text())


def grade(case):
    concept = json.loads(subprocess.check_output(["python3", str(SCRIPT), "rubric", case["concept"]]))
    prompt = (
        f"개념 id: {case['concept']}\n질문: {concept['question']}\n"
        f"사용자 답안: {case['answer']}\n스크립트 절대 경로: {SCRIPT}\n응답 언어: ko"
    )
    out = subprocess.check_output(
        ["claude", "-p", "--model", "sonnet", "--no-session-persistence",
         "--system-prompt", body, "--allowedTools", f"Bash(python3 {SCRIPT} rubric:*)"],
        input=prompt, text=True,
    )
    start, end = out.find("{"), out.rfind("}")
    return concept["atoms"], json.loads(out[start:end + 1])


passed = 0
wrong_ok = True
for i, case in enumerate(cases):
    atoms, g = grade(case)
    got, want = set(g["atoms_hit"]), set(case["expected_hit"])
    score, want_score = len(got) / len(atoms), len(want) / len(atoms)
    ok = len(got ^ want) <= 1 and (score >= 0.7) == (want_score >= 0.7)
    passed += ok
    if case["label"] == "wrong" and score >= 0.7:
        wrong_ok = False
    print(f"{i:2} {case['label']:7} {case['concept']:22} want {len(want)}/{len(atoms)} got {len(got)}/{len(atoms)} "
          f"{'PASS' if ok else 'FAIL'} misconception={g.get('misconception')!r}")
    for a in sorted(got ^ want):
        print(f"     diff: {'+' if a in got else '-'} {a}")

print(f"\n{passed}/{len(cases)} 일치, wrong 전부 0.7 미만: {wrong_ok}")
sys.exit(0 if passed >= 10 and wrong_ok else 1)
