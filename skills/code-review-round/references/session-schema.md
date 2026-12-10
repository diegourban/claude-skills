# session.json

What the model writes at wrap-up for `scripts/report.py`. The model supplies judgement (each
contribution's level, which key issues were found, extras and their validity, quotes, model comments);
the script derives coverage, caps, levels, picks, the radar and the record.

```json
{
  "date": "2026-12-09",
  "pr": "java-partial-refund",
  "plan": {"length": "full", "author": "...", "pushbacks": [{"kind": "defend", "prefer_category": "bug"}]},
  "company": "optional: the company the user named, only so check keeps it out of the record",
  "setup": "Code review round ready: <title>, Java, about 60 minutes. ...",
  "summary": "Two of two high-severity issues found. Strongest: security. Weakest: tests and docs. Type report ...",
  "communication": "S",
  "contributions": [{"key": "understanding", "level": "D"}, {"key": "coaching", "level": "S", "also": "tradeoffs"}],
  "issues": {"money-as-double": "found", "non-constant-time-compare": "found_hinted"},
  "tooling": [{"tool": "Find Security Bugs", "issues": ["sql-injection"], "stage": "CI gate"}],
  "extras": [{"text": "helper name is unclear", "category": "readability", "valid": true}],
  "summary_order": ["money-as-double", "non-constant-time-compare"],
  "prose": {"bugs": {"quote": "verbatim", "why": "...", "next": "..."}},
  "feedback_lines": {"landed": "...", "work_on": "..."},
  "model_comments": [{"issue": "money-as-double", "comment": "how a strong reviewer would write it to the author"}],
  "focus": ["tests: ...", "understanding: ...", "coaching: ..."],
  "transcript": [
    {"speaker": "interviewer", "kind": "intro", "text": "..."},
    {"speaker": "candidate", "phase": "clarify", "text": "..."},
    {"speaker": "candidate", "phase": "review", "text": "...", "finds": ["money-as-double"], "refs": ["src/main/java/.../RefundCalculator.java:42"]},
    {"speaker": "author", "kind": "pushback", "target": "money-as-double", "text": "..."},
    {"speaker": "interviewer", "kind": "hint", "hint": ["non-constant-time-compare", 1], "text": "..."}
  ]
}
```

Fields:

- `pr`: a bank id. `plan`: the `report.py plan` output, unchanged.
- `contributions`: one per rated contribution. `key` is one of `understanding`, `bugs`, `security`,
  `readability`, `tests`, `coaching`, `tradeoffs` (never `communication`, rated once in
  `communication`); `also` adds axes; `level` is `N`, `D`, `S` or `E`; `flag: damaging` for a harmful
  suggestion or a rude comment; `topic` groups contributions for the "later weaker" rule.
- `issues`: key issue id to `found` or `found_hinted`; anything absent is `missed`. Only ids in the key.
- `extras`: other points the candidate raised, each with an `id` (used in `raises`), `category`, and
  `valid`: `true`, `"taste"` or `false`.
- `summary_order`: the key issue ids in the order the candidate's summary to the author put them.
- `transcript`: every turn. Candidate turns carry `phase` (`clarify`, `review`, `tradeoffs`,
  `questions`), `finds` (key issue ids raised in that turn), `raises` (extra points, free ids) and
  `refs` (`file:line` cited). Interviewer turns carry `kind` (`intro`, `question`, `answer`, `hint`
  with `hint: [issue id, 1|2]`); author turns carry `kind: pushback` and `target` (an id the candidate
  raised) and `pushback_kind` (the plan's kind). The interviewer records a skipped pushback as
  `kind: pushback_skipped` with `pushback_kind`, the time check as `kind: time_check`, and the
  block-or-wait question as `kind: tradeoffs_question`. Never set `names` on an interviewer turn: it
  marks the interviewer naming an unraised issue.
- `model_comments`: three, each about an issue id in the key.
- `tooling`: each tool the candidate suggested, from the rubric's vocabulary, with the key issue ids
  it was suggested for and the stage (`IDE`, `pre-commit`, `CI gate`, `review`, `runtime`).
- Hint turns carry `requested: true` when the candidate asked for that hint; an unrequested hint counts
  as the interviewer moving the round on.
- Interviewer turns may also be `kind: silence` ("…"), `prompt` (a neutral "where next?"),
  `transition` (the interviewer moved the round on) and `tooling_question`. Candidate turns that move
  the round on carry `drives: true`.
- Never put contact details or the company name in the focus points or anywhere in the record.
