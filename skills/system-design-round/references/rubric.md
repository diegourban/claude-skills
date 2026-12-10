# Rubric

Levels are judgements against written anchors, not measurements: Novice, Developing, Skilled,
Expert. There is no population data behind them, so the report never shows a score, a percentile or
a hire verdict. Rating each contribution and marking coverage is the model's job; caps, levels, picks,
the radar and the record are computed by `scripts/report.py`, whose selftest pins the cases.

## The nine axes (radar order)

| Key | Axis | Rated from |
|---|---|---|
| requirements | Requirements | Functional and non-functional requirements, scope (in and out), back-of-envelope estimates |
| api_data | API and data | Endpoints, request and response shapes, schema, keys and indexes |
| architecture | Architecture | The end-to-end high-level design and how data flows through it |
| scalability | Scalability | Vertical and horizontal scaling, caching, load balancing, replication, partitioning |
| reliability | Reliability | Availability, failure modes, consistency, concurrency (races, locking), idempotency |
| security | Security | Authentication, authorisation, data protection, abuse and attack paths |
| observability | Observability | Structured logging, metrics and dashboards, tracing, alerting with SLOs and runbooks |
| tradeoffs | Trade-offs | Named technologies with reasons, alternatives weighed, honest limitations and improvements |
| communication | Leadership and communication | Leading the round, narrating the design, validating choices with the interviewers, time; rated once from the whole round |

## Level anchors

| Axis | Novice | Developing | Skilled | Expert |
|---|---|---|---|---|
| requirements | Starts drawing with no questions | Asks about features only | User journeys and business rules, functional and non-functional, scope, estimated load | Product-centric: turns journeys and numbers into design drivers and revisits them |
| api_data | No API or schema | Lists endpoints or tables loosely | Concrete requests, responses and schema with keys | Designs for evolution, idempotency and access patterns |
| architecture | Disconnected boxes, or complexity first | A plausible flow with gaps | A simple workable design first, then a complete end-to-end flow | Grows the simple design step by step, with clear boundaries and ownership |
| scalability | "Add more servers" | Names techniques without fit | Applies the right techniques to the actual bottleneck | Quantifies limits and plans the next order of magnitude |
| reliability | Ignores failure | Mentions retries | Handles failure, consistency and duplicates explicitly | Designs for partial failure and proves correctness under races |
| security | None | Authentication only | Threats specific to this system and their mitigations | Defence in depth, least privilege, abuse cases |
| observability | None | Logs or metrics only | Logging, metrics, tracing and alerting tied to the system's SLOs | Also runbooks and how on-call would find each failure fast |
| tradeoffs | "A database", "a cache" | Names technologies without reasons | Named choices with reasons and the alternative given up | Revisits own choices, names limitations and what to change first |
| communication | Waits to be led, or monologues | Narrates, but the interviewers move the round on | Leads each part, narrates decisions, checks choices with the interviewers ("does this fit what you need?") | Drives the whole session, summarises, turns hints and curveballs into collaboration |

## Coverage and the caps

Each prompt's JSON block (`references/prompts.md`) lists `hidden` requirements and `must_cover` items.
During the round the model records each hidden requirement revealed (only after a question reached it)
and marks each must-cover item `covered` (raised unprompted, or in answer to a general question),
`covered_probe` (only after a question or hint aimed at that item), `partial` (part of it, e.g. a queue
without retries) or `missed`. Three fixed checklists come from the round's own expectations:

- **Observability four:** `logging`, `metrics`, `tracing`, `alerting` (with SLOs and runbooks).
- **Scaling five:** `vertical-horizontal`, `caching`, `load-balancing`, `replication`, `partitioning`.
- **Requirements four:** `journeys` (user journeys and business rules asked about), `estimate`
  (back-of-envelope load and storage derived by the candidate), `availability` and `latency` (targets or
  deadlines settled in exploration).

Caps (applied after rating; `covered_probe` and `partial` count half):

- **requirements:** no hidden requirement uncovered: Novice; fewer than half: at most Developing; under
  two points on the requirements three: at most Developing.
- **Each axis with must-cover items:** none covered: Novice; any `key` item not `covered` outright: at
  most Developing.
- **observability:** none of the four: Novice; fewer than four covered outright: at most Developing.
- **scalability:** also at most Developing with fewer than three of the scaling five.
- **tradeoffs:** at most Developing when fewer than half the components in the technology table are
  named with a reason.
- **architecture:** at most Developing without a simple workable design first (`simple_first`).
- **communication:** at most Developing when the interviewers moved the round on (`transition`) more
  often than the candidate did (`drives`).

## Contributions that show two axes

A contribution can rate a second axis with `also`. Give each axis its own level (`also: {"security":
"S"}`) unless the same level genuinely holds for both; a string or list repeats the level.

## Hints and the technology probe

- **Hints** are direction-setting questions ("What happens if the provider is down for an hour?"),
  given only when the candidate asks or after about four turns without progress. Never an answer.
- **Technology probe:** the first time a component is named generically ("a queue"), one interviewer
  asks once which one and why. Each component lands in the technology table as `generic`, `named` or
  `named_reason`.

## Notes and feedback

The debrief opens with the interviewers' notes: strengths, concerns and whether each was addressed,
open points. Then one "what landed" (highest axis) and one "work on" (lowest), picked by the script,
ties by radar order, each with a verbatim quote. Three additions a strong answer would have made. No
verdict, no hire call.
