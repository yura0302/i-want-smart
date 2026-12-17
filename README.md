# im-so-smart

**english** | [한국어](./README.ko.md) | [日本語](./README.ja.md)

i'm [yura0302](https://github.com/yura0302). i built this for a moment every developer knows: you say "yeah, i know this one", and the second follow-up question takes you apart.

the concepts that sink you in an interview aren't the ones you don't know. you study those. it's the ones you're *sure* you know. you never review them, because why would you?

every ai tutor out there checks if your answer is right. none of them check how sure you were before you answered. that gap is the whole point.

**im-so-smart is my answer.** it's a claude code agent that asks how confident you are *before* you explain a concept, grades your explanation with a separate examiner, and puts every "confident but wrong" concept at the top of your review queue.

```
[cs-core] illusion 1 / unknown 0 / hidden 0 / known 0 / untried 19
  illusion: net.osi-layers OSI 7계층과 TCP/IP 4계층
[frontend] illusion 0 / unknown 0 / hidden 0 / known 0 / untried 12
due today: 1
```

## install

in claude code:

```bash
/plugin marketplace add yura0302/i-want-smart
/plugin install im-so-smart@i-want-smart
```

## get started

two steps:

1. run `/im-so-smart`. the first time, it asks for your roles (frontend, backend, devops, ai), your goal (interview, class, self-study), and an optional deadline.
2. when a question shows up, pick your confidence **before** you answer, then explain it in your own words.

that's it. it logs everything and decides what you review next. it talks to you in english, korean, or japanese, whichever you use.

## how it works

```mermaid
graph LR
    A[question] --> B[confidence first<br/>1 no idea ~ 4 could teach it]
    B --> C[explain in your own words<br/>no multiple choice]
    C --> D[grader agent<br/>sees only the rubric, not the chat]
    D --> E{confidence vs score}
    E -->|sure, but wrong| F[illusion<br/>review first]
    E -->|sure, and right| G[known<br/>interval doubles]
    E -->|unsure, but right| H[hidden skill]
    E -->|unsure, and wrong| I[unknown]
    F --> J[(attempts.jsonl)]
    G --> J
    H --> J
    I --> J
    J --> A
```

|  | high score | low score |
| --- | --- | --- |
| **high confidence** | known | **illusion** (review first) |
| **low confidence** | hidden skill | unknown (fine, go study) |

## usage

### just use `/im-so-smart`

five questions a day, due reviews first. this alone gets you most of the value.

```
/im-so-smart
```

<details>
<summary>all six commands</summary>

| command | for |
| --- | --- |
| `/im-so-smart` | today's reviews plus new questions, five total. |
| `/im-so-smart check react` | a quick check on one topic. a role, an id prefix (`net`, `db`), or part of a title. |
| `/im-so-smart interview` | a mock interview that climbs a depth ladder: what, how, why, tradeoffs, edge cases. it records **the step where you got stuck**, and stalling before "how" counts as not knowing it, even if your first answer was perfect. |
| `/im-so-smart code` | questions about the repo you have open. "what happens at `src/cache.ts:42` when the ttl expires, and why did you write it that way?" |
| `/im-so-smart import jd.md` | turns a job posting or a syllabus into a concept pack. a question set for the company you're applying to. |
| `/im-so-smart map` | your knowledge map: the four buckets per role, and every illusion. |

</details>

when you open a new session and something is due, it tells you in one line: `im-so-smart: 3 due today (1 illusion). /im-so-smart`

## how it's different

| | confidence vs score | where you got stuck | questions from your code | history that persists |
| --- | --- | --- | --- | --- |
| general ai study modes | no | no | no | depends on memory |
| interview question banks | no | no | no | wrong-answer notes |
| anki, remnote | self-rated only | no | no | yes |
| other claude code learning skills | on the roadmap | no | no | some |
| **im-so-smart** | **yes** | **yes** | **yes** | **yes** |

surveyed from public docs in december 2026. for why calibration matters, see this [chi 2025 paper](https://dl.acm.org/doi/full/10.1145/3706598.3713960).

## why it's built this way

**the grader is a separate agent.** if the same chat that asked the question and nudged you also grades you, it goes easy on you. the grader sees your answer and the rubric. it never sees the chat or your confidence. listing keywords doesn't earn points:

```json
{"atoms_hit":["SYN, SYN-ACK, ACK 순서"],
 "missing":["양쪽 초기 시퀀스 번호를 서로 확인","2번이면 서버 쪽 시퀀스 번호 수신을 확인할 수 없음"],
 "feedback":"The answer lists only the SYN, SYN-ACK, ACK order. It doesn't say that each side sends and acknowledges its own initial sequence number."}
```

**no multiple choice.** if you can guess, comparing confidence to score means nothing.

**concepts are split into atoms.** it doesn't ask "do you know the tcp handshake?" it tells you *which* atom you missed: the order, the sequence number exchange, or why it takes three steps.

**one script owns every rule.** the illusion call, the review intervals, and the log all live in `iws.py`. the model can't bend the rules mid-session.

**your history stays on your machine.** one file, `~/.im-so-smart/attempts.jsonl`. no server, no account. back it up with git.

## built-in packs

| pack | concepts | examples |
| --- | --- | --- |
| `cs-core` | 20 | osi layers, tcp handshake, process vs thread, deadlock, indexes, isolation levels |
| `frontend` | 12 | rendering pipeline, event loop, react reconciliation, cors, hydration |
| `backend` | 12 | idempotency, session vs jwt, n+1, connection pools, queue delivery guarantees |
| `devops` | 12 | containers vs vms, kubernetes, probes, canary deploys, slos |
| `ai` | 12 | bias and variance, data leakage, self-attention, rag, llm evals |

the packs are written in korean today. the agent translates each question into your language and grades answers in any of the three. native english and japanese packs are a great first PR.

missing your role? `/im-so-smart import` builds one. or send a pack. PRs are welcome!

## structure

```text
i-want-smart/
├── .claude-plugin/              # plugin.json, marketplace.json
├── agents/
│   └── im-so-smart-grader.md    # the grader subagent
├── skills/im-so-smart/
│   ├── SKILL.md                 # the interviewer skill
│   ├── iws.py                   # the only owner of state and rules (python stdlib only)
│   └── packs/                   # five concept packs
├── hooks/hooks.json             # review reminder at session start
├── tests/                       # rule tests
└── eval/                        # grader accuracy check
```

the design lives in [`SPEC.md`](./SPEC.md). the plan and the competitor survey live in [`PLAN.md`](./PLAN.md). both are in korean.

## develop

```bash
python3 -m unittest discover tests   # rule tests
python3 eval/run_grader.py           # grader accuracy on 12 labeled answers (needs the claude cli)
claude plugin validate .
```

## license

MIT
