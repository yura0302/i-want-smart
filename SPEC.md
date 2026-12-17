# i-want-smart 설계 (architect 결과)

레포 이름은 `i-want-smart`, 플러그인과 명령 이름은 `im-so-smart`.

## 두 가지 모양

| | A. 스크립트가 상태를 소유 | B. 모델이 상태를 소유 |
| --- | --- | --- |
| 로그 쓰기 | `iws.py log`만 씀. 입력을 검증한 뒤 추가 | 스킬 지시문대로 Claude가 JSON 줄을 직접 씀 |
| 다음 문제 고르기 | `iws.py next` 한 곳 | 스킬 문서의 규칙을 Claude가 매번 해석 |
| 착각 판정 | `iws.py log`가 계산해서 출력 | 스킬, 채점관, 지도 세 곳에 규칙이 흩어짐 |
| 스킬이 알아야 할 것 | 명령 5개 | 로그 형식, 판정 규칙, 일정 규칙 전부 |

**A를 고른다.** 상태(로그, 프로필)의 주인은 `iws.py` 하나다. 판정 규칙과 일정 규칙도 여기 한 곳에만 있다. 스킬은 대화만 하고, 채점관은 채점만 한다.

## 파일 구조

```
i-want-smart/
  .claude-plugin/plugin.json
  agents/im-so-smart-grader.md        # 채점관 서브에이전트
  skills/im-so-smart/
    SKILL.md                          # 면접관 스킬 (/im-so-smart)
    iws.py                            # 상태와 규칙의 유일한 주인. 파이썬 3.9 표준 라이브러리만
    packs/cs-core.json frontend.json backend.json devops.json ai.json
  hooks/hooks.json                    # SessionStart: iws.py due
  tests/test_iws.py                   # unittest, 표준 라이브러리만
  eval/grader-cases.json              # 채점관 정확도 검증용 라벨 답안 12개
```

사용자 데이터는 `~/.im-so-smart/` (환경변수 `IWS_HOME`으로 바꿀 수 있음. 테스트용):

```
attempts.jsonl      # 추가만 함
profile.json
packs/<name>.json   # import로 만든 사용자 팩
```

## 데이터 모양

### 개념 팩 (`packs/*.json`)

```json
{
  "role": "cs-core",
  "title": "CS 공통",
  "concepts": [
    {
      "id": "net.tcp-handshake",
      "title": "TCP 3-way handshake",
      "question": "TCP 연결을 맺을 때 3-way handshake가 어떻게 진행되고, 왜 2번이 아니라 3번인지 설명해 보세요.",
      "prereq": [],
      "atoms": ["SYN, SYN-ACK, ACK 순서", "양쪽 초기 시퀀스 번호를 서로 확인", "2번이면 서버 쪽 시퀀스 번호 수신을 확인할 수 없음"],
      "misconceptions": ["3-way handshake 중에 데이터를 주고받는다"]
    }
  ]
}
```

- `id`는 전체 팩을 통틀어 유일하다. `<영역>.<이름>` 꼴, 소문자와 숫자와 `-`만.
- `atoms`는 2~5개. 채점의 기준이다. 각 원자는 하나의 사실이고 맞았는지 판단할 수 있어야 한다.
- `prereq`는 다른 개념 `id` 목록. 다른 팩의 개념을 가리켜도 된다.
- 문구는 한국어. 기술 용어는 원어 그대로.

### 시도 기록 (`attempts.jsonl` 한 줄)

```json
{"concept":"net.tcp-handshake","at":"2026-12-17T10:00:00","confidence":4,"atoms_hit":2,"atoms_total":3,"missing":["..."],"misconception":null,"depth":2,"source":"pack","quadrant":"illusion"}
```

- `confidence` 1~4: 1 모름, 2 들어봄, 3 설명 가능, 4 가르칠 수 있음
- `depth` 0~5: 깊이 사다리(무엇, 어떻게, 왜, 트레이드오프, 엣지 케이스)에서 통과한 단계 수. 사다리를 안 탔으면 `null`
- `source`: `pack` | `code` | `interview`
- `quadrant`는 `log`가 계산해서 넣는다. 입력으로 받지 않는다.

### 프로필 (`profile.json`)

```json
{"roles": ["cs-core", "frontend"], "goal": "interview", "deadline": "2027-03-01"}
```

`goal`: `interview` | `course` | `self`. `deadline`은 없으면 `null`.

## 규칙 (iws.py 한 곳에만 존재)

점수 `score = atoms_hit / atoms_total`. 통과는 `score >= 0.7`이고, `depth`가 기록된 시도(interview)는 `depth >= 2`도 만족해야 한다. 아래 표의 점수 칸은 이 통과 여부다.

| | score >= 0.7 | score < 0.7 |
| --- | --- | --- |
| confidence >= 3 | `known` | `illusion` |
| confidence <= 2 | `hidden` | `unknown` |

다음 복습까지 간격 (개념의 마지막 시도 기준):

| quadrant | 간격 |
| --- | --- |
| `illusion` | 0일 (즉시) |
| `unknown` | 1일 |
| `hidden` | 2일 |
| `known` | 3일 x 2^(연속 known 횟수 - 1), 최대 60일 |

`deadline`이 있으면 간격은 `(deadline - 오늘) / 2`일을 넘지 않는다 (최소 0일).

복습 우선순위: `illusion` 먼저, 그다음 많이 밀린 순.

## CLI 계약 (`python3 iws.py <명령>`)

출력은 모두 JSON 한 덩어리(stdout), 오류는 stderr와 종료 코드 1. 단 `map`과 `due`는 사람이 읽는 텍스트.

| 명령 | 하는 일 |
| --- | --- |
| `next [--topic T] [--n 5]` | 복습할 개념(밀린 것)을 먼저, 모자라면 새 개념으로 채워 `n`개. `T`는 role 또는 id 접두어(`net`) 또는 제목 부분 일치. 없으면 프로필 roles 전체. 새 개념은 팩 순서대로. 범위 안의 prereq가 아직 안 나왔으면 그 개념은 다음 묶음으로 미룬다. 범위 밖 prereq는 막지 않는다. 각 항목: `{"id","title","question","role","reason":"review|new","quadrant"}` (`quadrant`는 새 개념이면 `null`) |
| `rubric <id>` | 개념 전체 JSON (atoms, misconceptions 포함). 채점관이 읽는다 |
| `log --concept ID --confidence N --grade JSON [--depth D] [--source S]` | `--grade`는 채점관 출력 `{"atoms_hit":[...],"missing":[...],"misconception":null}`. 검증 후 한 줄 추가. 출력 `{"quadrant","score","next_review"}` |
| `map [--topic T]` | role별 4칸 개수, 착각 개념 목록, 오늘 복습 수. 텍스트 |
| `due` | 한 줄. 예: `im-so-smart: 오늘 복습 3개 (착각 1개). /im-so-smart` 로그가 없거나 0개면 아무것도 출력하지 않음 |
| `profile [--roles a,b] [--goal G] [--deadline YYYY-MM-DD|none]` | 인자가 있으면 갱신, 출력은 현재 프로필과 `exists`(프로필 파일이 저장돼 있는지) |
| `packs` | 팩 목록 (내장 + 사용자). `[{"role","title","count","path"}]` |
| `validate-pack <file>` | 팩 형식 검사. 통과하면 `{"ok":true,"count":N}`. 사용자 팩 import 후 저장 전에 쓴다 |
| `save-pack <file>` | `validate-pack`과 같은 검사 후 `$IWS_HOME/packs/<role>.json`으로 설치하고 프로필 roles에 role을 추가. 같은 role이면 교체. 출력 `{"ok","role","count","path"}` |

경계 검증: 팩을 읽을 때, `log` 입력을 받을 때 형식을 검사한다. 그 안쪽 코드는 검증된 값을 믿는다. 알 수 없는 개념 id로 `log`하면 실패한다. `atoms_hit`과 `missing`의 합집합 크기가 `atoms_total`이다 (채점관은 원자 하나하나를 둘 중 하나에 넣는다).

기본 프로필(파일 없을 때): `{"roles":["cs-core"],"goal":"self","deadline":null}`.

## 채점관 계약

입력: 개념 id, 질문, 사용자 답안 (꼬리 질문 답이 있으면 함께). 채점관은 `iws.py rubric <id>`로 루브릭을 직접 읽는다. 대화 맥락과 확신도는 받지 않는다.

출력: JSON 한 덩어리.

```json
{"atoms_hit":["..."],"missing":["..."],"misconception":null,"feedback":"빠진 원자를 짚는 한두 문장"}
```

`atoms_hit`과 `missing`의 원소는 루브릭 `atoms` 문자열을 그대로 복사한다. 원자의 핵심 사실이 답안에 명시적으로 있을 때만 hit. 관련 단어만 나오면 missing.
