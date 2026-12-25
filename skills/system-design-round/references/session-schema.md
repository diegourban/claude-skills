# session.json

What the model writes at wrap-up for `scripts/report.py`. The model supplies judgement (each
contribution's level, coverage marks, the technology table, notes, quotes, the candidate's diagram);
the script derives caps, levels, picks, the radar and the record.

```json
{
  "date": "2026-12-09",
  "prompt": "webhook-delivery",
  "plan": {"length": "full", "deep_dive_opens": "Dennis", "probes": [{"n": 1, "by": "Dennis", "angle": "..."}], "curveball": "..."},
  "mode": "screenshots",
  "simple_first": "covered",
  "requirements_checklist": {"journeys": "covered", "estimate": "covered", "availability": "covered", "latency": "covered_probe"},
  "company": "optional: the company the user named, only so check keeps it out of the record",
  "setup": "System design round ready: about 75 minutes, Excalidraw with screenshots. ...",
  "summary": "3 of 4 key items covered. Strongest: reliability. Weakest: observability. Type report ...",
  "communication": "S",
  "contributions": [{"key": "requirements", "level": "S"}, {"key": "reliability", "level": "E", "also": "tradeoffs"}],
  "must_cover": {"durable-queue": "covered", "backoff": "covered_probe"},
  "observability": {"logging": "covered", "metrics": "covered", "tracing": "covered_probe", "alerting": "covered"},
  "scaling": {"vertical-horizontal": "covered", "partitioning": "covered"},
  "technology": [{"component": "queue", "choice": "Kafka", "status": "named_reason"}],
  "checkpoints": [{"phase": "hld", "what": "one line on what the screenshot shows"}, {"phase": "final", "what": "..."}],
  "candidate_mermaid": "flowchart LR\n  A[Producer] --> Q[[Kafka]]",
  "notes": {"strengths": ["..."], "concerns": [{"concern": "...", "addressed": true}], "open": ["..."]},
  "prose": {"reliability": {"quote": "verbatim", "why": "...", "next": "..."}},
  "feedback_lines": {"landed": "...", "work_on": "..."},
  "additions": ["...", "...", "..."],
  "focus": ["observability: ...", "requirements: ...", "tradeoffs: ..."],
  "transcript": [
    {"speaker": "Leslie", "kind": "intro", "phase": "clarify", "text": "Leslie here, staff engineer. ..."},
    {"speaker": "candidate", "phase": "clarify", "text": "...", "unlocks": ["volume"]},
    {"speaker": "Dennis", "kind": "answer", "phase": "clarify", "reveals": "volume", "text": "Dennis here, platform team. ..."},
    {"speaker": "candidate", "phase": "hld", "text": "...", "generic": ["queue"], "progress": true},
    {"speaker": "Dennis", "kind": "tech_probe", "component": "queue", "phase": "hld", "text": "Dennis here. ..."},
    {"speaker": "Dennis", "kind": "probe", "probe": 1, "phase": "deep", "text": "..."},
    {"speaker": "Leslie", "kind": "curveball", "phase": "deep", "text": "..."}
  ]
}
```

Fields:

- `prompt`: a bank id. `plan`: the `report.py plan` output, unchanged.
- `contributions`: one per rated contribution. `key` is any axis except `communication` (rated once in
  `communication`); `also` adds axes, as a dict of axis to level (or a string or list when the same
  level holds); `level` is `N`, `D`, `S` or `E`; `flag: damaging` for a clearly
  wrong claim; `topic` groups contributions for the "later weaker" rule.
- `mode`: `screenshots` (needs checkpoints `hld` and `final`) or `voice`; `candidate_mermaid` is needed
  in both, as the final design for the report.
- `must_cover`, `observability`, `scaling`, `requirements_checklist`: id to `covered`, `covered_probe`,
  `partial` or `missed` (absent is missed). Only ids from the prompt's `must_cover`, the observability four and the scaling five.
- `technology`: every component the candidate placed, with their `choice` and `status` (`generic`,
  `named`, `named_reason`).
- `checkpoints`: one per screenshot, with its `phase` (`hld`, `final`, or another phase) and a line on
  what it shows. In `voice` mode, leave it empty and keep `candidate_mermaid` instead.
- `transcript`: every turn, each with `phase` (`clarify`, `api`, `hld`, `deep`, `observability`,
  `evaluate`, `questions`). Candidate turns carry `unlocks` (hidden ids their question reached),
  `generic` (components named without a technology) and `progress: false` when stuck. Interviewer turns
  carry `kind` (`intro`, `question`, `answer`, `hint`, `tech_probe` with `component`, `probe` with
  `probe: <n>`, `curveball`, `time_check`, `silence`, `prompt`, `transition`) and `reveals` (a hidden id
  or a list of them). Candidate turns that move the round to a new topic or part carry `drives: true`.
- `simple_first`: `covered`, `partial` or `missed`: whether a simple workable design came before scaling.
- Never put contact details or the company name in the focus points or the record.
