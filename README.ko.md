# im-so-smart

[english](./README.md) | **한국어** | [日本語](./README.ja.md)

나는 [yura0302](https://github.com/yura0302). 개발자라면 다 아는 순간을 위해 이걸 만들었다. "아 그거 알아요" 라고 말했는데, 두 번째 꼬리 질문에서 무너지는 순간.

면접에서 무너지는 건 모르는 개념이 아니다. 모르는 건 공부하면 된다. 문제는 *안다고 확신하는* 개념이다. 확신하니까 복습할 생각조차 안 한다.

AI 튜터는 넘쳐난다. 다들 답이 맞았는지는 본다. 그런데 답하기 전에 얼마나 확신했는지는 아무도 안 본다. 그 차이가 핵심이다.

**im-so-smart가 내 답이다.** 개념을 설명하기 *전에* 확신도를 묻고, 별도 채점관이 설명을 채점하고, "확신했는데 틀린" 개념을 복습 큐 맨 앞에 올리는 Claude Code 에이전트다.

```
[cs-core] illusion 1 / unknown 0 / hidden 0 / known 0 / untried 19
  illusion: net.osi-layers OSI 7계층과 TCP/IP 4계층
[frontend] illusion 0 / unknown 0 / hidden 0 / known 0 / untried 12
due today: 1
```

## 설치

Claude Code에서:

```bash
/plugin marketplace add yura0302/i-want-smart
/plugin install im-so-smart@i-want-smart
```

## 시작하기

두 단계:

1. `/im-so-smart` 를 실행한다. 처음 한 번만 롤(프론트, 백엔드, 데브옵스, AI), 목표(면접, 수업, 자기계발), 마감일(선택)을 묻는다.
2. 문제가 나오면 **답하기 전에** 확신도를 고르고, 내 말로 설명한다.

끝. 기록은 알아서 쌓이고, 다음에 뭘 복습할지도 알아서 정한다. 한국어, 영어, 일본어 중 내가 쓰는 말로 대답한다.

## 동작 방식

```mermaid
graph LR
    A[문제] --> B[확신도 먼저<br/>1 모름 ~ 4 가르칠 수 있음]
    B --> C[내 말로 설명<br/>객관식 없음]
    C --> D[채점관 에이전트<br/>대화는 못 보고 루브릭만 봄]
    D --> E{확신 vs 점수}
    E -->|확신했는데 틀림| F[착각<br/>복습 1순위]
    E -->|확신했고 맞음| G[진짜 앎<br/>간격 2배]
    E -->|자신 없었는데 맞음| H[숨은 실력]
    E -->|자신 없었고 틀림| I[모름]
    F --> J[(attempts.jsonl)]
    G --> J
    H --> J
    I --> J
    J --> A
```

|  | 점수 높음 | 점수 낮음 |
| --- | --- | --- |
| **확신 높음** | 진짜 앎 | **착각** (복습 1순위) |
| **확신 낮음** | 숨은 실력 | 모름 (괜찮다, 공부하면 된다) |

## 사용법

### 그냥 `/im-so-smart` 만 써라

하루 다섯 문제, 복습할 것부터. 이것만 써도 가치의 대부분을 얻는다.

```
/im-so-smart
```

<details>
<summary>명령 여섯 개 전부</summary>

| 명령 | 용도 |
| --- | --- |
| `/im-so-smart` | 오늘 복습과 새 문제, 합쳐서 다섯 개. |
| `/im-so-smart check react` | 주제 하나 빠른 점검. 롤 이름, id 접두어(`net`, `db`), 제목 일부 다 된다. |
| `/im-so-smart interview` | 깊이 사다리 모의 면접: 무엇, 어떻게, 왜, 트레이드오프, 엣지 케이스. **어느 단계에서 막혔는지** 기록한다. "어떻게" 단계를 못 넘기면 첫 답이 완벽했어도 모르는 걸로 친다. |
| `/im-so-smart code` | 지금 열린 레포에서 문제를 낸다. "`src/cache.ts:42` 에서 TTL이 지나면 무슨 일이 일어나고, 왜 이렇게 짰나요?" |
| `/im-so-smart import jd.md` | 채용공고나 강의계획서로 개념 팩을 만든다. 지원하는 회사 맞춤 문제집이 된다. |
| `/im-so-smart map` | 내 지식 지도. 롤별 네 칸과 착각 목록 전부. |

</details>

새 세션을 열었을 때 복습할 게 있으면 한 줄로 알려 준다: `im-so-smart: 3 due today (1 illusion). /im-so-smart`

## 뭐가 다른가

| | 확신 vs 점수 | 막힌 단계 기록 | 내 코드로 출제 | 기록 누적 |
| --- | --- | --- | --- | --- |
| 범용 AI 스터디 모드 | X | X | X | 메모리에 의존 |
| 면접 질문 서비스 | X | X | X | 오답노트 |
| Anki, RemNote | 자기 평가만 | X | X | O |
| 다른 Claude Code 학습 스킬 | 로드맵 단계 | X | X | 일부 |
| **im-so-smart** | **O** | **O** | **O** | **O** |

2026년 12월 공개 자료 기준으로 조사했다. 확신도 보정이 왜 중요한지는 [CHI 2025 논문](https://dl.acm.org/doi/full/10.1145/3706598.3713960) 참고.

## 왜 이렇게 만들었나

**채점관은 별도 에이전트다.** 문제를 내고 힌트를 흘린 대화가 직접 채점하면 후해진다. 채점관은 답안과 루브릭만 본다. 대화도, 확신도도 못 본다. 키워드만 나열하면 점수 없다:

```json
{"atoms_hit":["SYN, SYN-ACK, ACK 순서"],
 "missing":["양쪽 초기 시퀀스 번호를 서로 확인","2번이면 서버 쪽 시퀀스 번호 수신을 확인할 수 없음"],
 "feedback":"패킷 순서만 말했고 양쪽이 초기 시퀀스 번호를 주고받아 확인한다는 점이 빠졌습니다."}
```

**객관식이 없다.** 찍어서 맞힐 수 있으면 확신도 비교가 의미 없다.

**개념을 원자로 쪼갰다.** "TCP handshake 알아요?" 를 묻는 게 아니다. 순서, 시퀀스 번호 교환, 왜 세 번인지 중 *어떤* 원자가 빠졌는지 알려 준다.

**규칙은 스크립트 하나가 소유한다.** 착각 판정, 복습 간격, 기록이 전부 `iws.py` 에 있다. 모델이 세션 중에 규칙을 바꿀 수 없다.

**기록은 내 컴퓨터에만.** 파일 하나, `~/.im-so-smart/attempts.jsonl`. 서버 없음, 계정 없음. git으로 백업하면 된다.

## 내장 팩

| 팩 | 개념 수 | 예시 |
| --- | --- | --- |
| `cs-core` | 20 | OSI 계층, TCP handshake, 프로세스와 스레드, 데드락, 인덱스, 격리 수준 |
| `frontend` | 12 | 렌더링 파이프라인, 이벤트 루프, React 재조정, CORS, 하이드레이션 |
| `backend` | 12 | 멱등성, 세션 vs JWT, N+1, 커넥션 풀, 메시지 큐 전달 보장 |
| `devops` | 12 | 컨테이너 vs VM, 쿠버네티스, probe, 카나리 배포, SLO |
| `ai` | 12 | 편향과 분산, 데이터 누수, self-attention, RAG, LLM 평가 |

팩은 지금 한국어로 쓰여 있다. 에이전트가 질문을 내 언어로 옮기고, 세 언어 중 어느 걸로 답해도 채점한다. 영어, 일본어 원어 팩은 첫 PR로 딱 좋다.

내 롤이 없나? `/im-so-smart import` 로 만들면 된다. 팩을 보내 줘도 좋다. PR 환영!

## 구조

```text
i-want-smart/
├── .claude-plugin/              # plugin.json, marketplace.json
├── agents/
│   └── im-so-smart-grader.md    # 채점관 서브에이전트
├── skills/im-so-smart/
│   ├── SKILL.md                 # 면접관 스킬
│   ├── iws.py                   # 상태와 규칙의 유일한 주인 (파이썬 표준 라이브러리만)
│   └── packs/                   # 개념 팩 다섯 개
├── hooks/hooks.json             # 세션 시작 시 복습 알림
├── tests/                       # 규칙 테스트
└── eval/                        # 채점관 정확도 측정
```

설계는 [`SPEC.md`](./SPEC.md), 기획과 경쟁 조사는 [`PLAN.md`](./PLAN.md) 에 있다.

## 개발

```bash
python3 -m unittest discover tests   # 규칙 테스트
python3 eval/run_grader.py           # 라벨 답안 12개로 채점관 정확도 측정 (claude CLI 필요)
claude plugin validate .
```

## 라이선스

MIT
