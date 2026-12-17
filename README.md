# im-so-smart

> "아 그거 알아요" 라고 말한 개념, 진짜 설명할 수 있나요?

안다고 **착각**하는 CS 기초와 직무 기본기를 찾아내는 Claude Code 메타인지 면접관.

면접에서 무너지는 건 모르는 개념이 아닙니다. 안다고 믿었던 개념입니다. 모르는 건 공부하면 되는데, 안다고 착각한 건 공부할 생각조차 안 하니까요.

AI 튜터는 넘쳐납니다. 그런데 다들 "맞았나 틀렸나"만 봅니다. 저는 **"얼마나 확신했는데 얼마나 틀렸나"** 를 재고 싶었습니다. 그래서 만들었습니다.

```
[cs-core] illusion 1 / unknown 0 / hidden 0 / known 1 / 미시도 18
  착각: net.osi-layers OSI 7계층과 TCP/IP 4계층
[frontend] illusion 0 / unknown 0 / hidden 0 / known 0 / 미시도 12
오늘 복습: 1개
```

## 설치

Claude Code에서:

```bash
/plugin marketplace add yura0302/i-want-smart
/plugin install im-so-smart@i-want-smart
```

## 시작하기

두 단계면 됩니다.

1. `/im-so-smart` 를 입력합니다. 처음 한 번만 롤(프론트, 백엔드, 데브옵스, AI), 목표(면접, 수업, 자기계발), 마감일을 묻습니다.
2. 문제가 나오면 **답하기 전에** 확신도를 고르고, 내 말로 설명합니다.

끝. 나머지는 알아서 기록하고, 다음에 뭘 복습할지 정해 줍니다.

## 어떻게 동작하나

```mermaid
graph LR
    A[문제] --> B[확신도 먼저<br/>1 모름 ~ 4 가르칠 수 있음]
    B --> C[내 말로 설명<br/>객관식 없음]
    C --> D[채점관 에이전트<br/>대화 맥락 없이 루브릭만]
    D --> E{확신 vs 점수}
    E -->|확신 높음, 점수 낮음| F[착각<br/>복습 1순위]
    E -->|확신 높음, 점수 높음| G[진짜 앎<br/>간격 2배]
    E -->|확신 낮음, 점수 높음| H[숨은 실력]
    E -->|확신 낮음, 점수 낮음| I[모름]
    F --> J[(attempts.jsonl)]
    G --> J
    H --> J
    I --> J
    J --> A
```

|  | 점수 높음 | 점수 낮음 |
| --- | --- | --- |
| **확신 높음** | 진짜 앎 | **착각** (최우선 복습) |
| **확신 낮음** | 숨은 실력 | 모름 (정상) |

## 사용법

**`/im-so-smart`**: 오늘 복습할 개념과 새 문제를 합쳐 5개. 매일 이것만 써도 됩니다.

**`/im-so-smart check react`**: 주제 하나만 빠르게 진단합니다. 롤 이름, id 접두어(`net`, `db`), 제목 일부 다 됩니다.

**`/im-so-smart interview`**: 깊이 사다리 모의 면접. `무엇 → 어떻게 → 왜 → 트레이드오프 → 엣지 케이스` 순서로 꼬리 질문을 하고, **몇 번째 단계에서 막혔는지** 기록합니다.

**`/im-so-smart code`**: 지금 열어 둔 레포에서 문제를 냅니다. "`src/cache.ts:42` 에서 TTL이 지나면 무슨 일이 일어나고 왜 이렇게 짰나요?" 내 코드를 내가 설명 못 하면 그게 제일 아픕니다.

**`/im-so-smart import jd.md`**: 채용공고나 강의계획서를 넣으면 거기 맞는 개념 팩을 만들어 줍니다. 지원하는 회사 맞춤 문제집이 됩니다.

**`/im-so-smart map`**: 내 지식 지도. 롤별 4칸 개수와 착각 목록.

새 세션을 열면 복습할 게 있을 때 한 줄로 알려 줍니다: `im-so-smart: 오늘 복습 3개 (착각 1개)`

## 다른 것들과 뭐가 다른가

| | 확신도 vs 점수 | 막힌 깊이 기록 | 내 코드로 출제 | 기록 누적 | 한국어 |
| --- | --- | --- | --- | --- | --- |
| ChatGPT Study Mode, Gemini Guided Learning | X | X | X | 메모리 의존 | O |
| 꼬꼬면, 모카번 등 면접 질문 서비스 | X | X | X | 오답노트 | O |
| Anki, RemNote | 자기 평가만 | X | X | O | O |
| Claude Code 학습 스킬들 | 로드맵 단계 | X | X | 일부 | X |
| **im-so-smart** | **O** | **O** | **O** | **O** | **O** |

2026년 12월 기준 공개 자료로 조사했습니다. 확신도 보정이 학습 효과를 올린다는 근거는 [CHI 2025 연구](https://dl.acm.org/doi/full/10.1145/3706598.3713960) 를 보세요.

## 왜 이렇게 만들었나

**채점관을 분리했습니다.** 문제를 내고 힌트를 준 대화가 직접 채점하면 후해집니다. 채점관 에이전트는 대화도 확신도도 모른 채 답안과 루브릭만 봅니다. 키워드만 나열한 답은 점수를 못 받습니다.

```json
{"atoms_hit":["SYN, SYN-ACK, ACK 순서"],
 "missing":["양쪽 초기 시퀀스 번호를 서로 확인","2번이면 서버 쪽 시퀀스 번호 수신을 확인할 수 없음"],
 "feedback":"패킷 순서만 말했고 시퀀스 번호를 서로 확인한다는 목적이 빠졌습니다."}
```

**객관식이 없습니다.** 찍어서 맞히면 확신도 비교가 의미 없어집니다.

**개념을 원자로 쪼갰습니다.** "TCP handshake 아세요?" 가 아니라 "SYN 순서 / 시퀀스 번호 교환 / 왜 3번인지" 중 **뭐가 빠졌는지** 알려 줍니다.

**규칙은 스크립트 하나가 소유합니다.** 착각 판정, 복습 간격, 기록은 전부 `iws.py` 에서만 일어납니다. AI가 기분 따라 규칙을 바꾸지 않습니다.

**기록은 내 컴퓨터에.** `~/.im-so-smart/attempts.jsonl` 한 파일. 서버 없음, 계정 없음. git으로 백업할 수 있습니다.

## 내장 개념 팩

| 팩 | 개념 수 | 예시 |
| --- | --- | --- |
| `cs-core` | 20 | OSI 계층, TCP handshake, 프로세스와 스레드, 데드락, 인덱스, 격리 수준 |
| `frontend` | 12 | 렌더링 파이프라인, 이벤트 루프, React 재조정, CORS, 하이드레이션 |
| `backend` | 12 | 멱등성, 세션 vs JWT, N+1, 커넥션 풀, 메시지 큐 전달 보장 |
| `devops` | 12 | 컨테이너 vs VM, 쿠버네티스, probe, 카나리 배포, SLO |
| `ai` | 12 | 편향 분산, 데이터 누수, self-attention, RAG, LLM 평가 |

부족하면 `/im-so-smart import` 로 직접 만드세요. PR도 환영합니다.

## 구조

```text
i-want-smart/
├── .claude-plugin/          # plugin.json, marketplace.json
├── agents/
│   └── im-so-smart-grader.md   # 채점관 서브에이전트
├── skills/im-so-smart/
│   ├── SKILL.md             # 면접관 스킬
│   ├── iws.py               # 상태와 규칙의 유일한 주인 (파이썬 표준 라이브러리만)
│   └── packs/               # 개념 팩 5개
├── hooks/hooks.json         # 세션 시작 시 복습 알림
├── tests/                   # 규칙 테스트
└── eval/                    # 채점관 정확도 측정
```

설계 문서는 [`SPEC.md`](./SPEC.md), 기획과 경쟁 조사는 [`PLAN.md`](./PLAN.md).

## 개발

```bash
python3 -m unittest discover tests   # 규칙 테스트 13개
python3 eval/run_grader.py           # 채점관 정확도 (라벨 답안 12개, claude CLI 필요)
claude plugin validate .
```

## License

MIT
