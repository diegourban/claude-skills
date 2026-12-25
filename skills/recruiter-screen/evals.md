# Evals: recruiter-screen

Two layers. `scripts/report.py` enforces the mechanical checks; the clean-context grader judges the
rest. Pass or fail, no scores. Any failure: return the failed checks with the offending turn or
report section quoted.

## Enforced by the script (the grader does not re-check these)

`report.py selftest` passes, `report.py check session.json` reports no failures, and the report was
produced by `report.py build`. That guarantees: the call opens with the recruiter's introduction and
ends with the candidate's questions; the pitch comes first unless a rushed plan runs a knock-out check; the middle topics run in the plan's order and every planned
curveball came up; at most 20 recruiter turns, each at most three sentences (five in the opening) and
one question; no praise or verdict in character; the band never stated and the hiring manager's
priority never revealed before an unlocking move; the setup and summary recorded and verdict-free;
verbatim quotes; notes, feedback, two or three replays including the pitch, three focus points and
asked tags exist; levels, pitch timing, the salary facts, picks, the radar and the figure-free record
follow the rubric.

## Call
- [ ] The recruiter plays the plan's style consistently and words every question fresh (no line copied from the skill or the pools).
- [ ] Each curveball is grounded in the CV or the job description, not invented about the candidate.
- [ ] Salary is asked once with at most one push after a deflection; no bargaining.
- [ ] Every `unlocks` tag sits on a move that genuinely earned the reveal (a reasoned ask for the band; a question that reaches the hiring manager's priority).
- [ ] The recruiter's answers in the questions section come from the hidden brief and the job description, not invented perks.

## Ratings
- [ ] Each answer's level matches the anchors for what was actually said; badmouthing, contradictions or untruths are flagged damaging.
- [ ] `must_haves_covered` lists only must-haves backed by a concrete example.

## Report
- [ ] The recruiter's notes are facts: each concern ties to a red flag or curveball, and "addressed" matches the transcript.
- [ ] The pitch replay uses only the candidate's own facts and runs about two minutes when spoken.
- [ ] Nothing judges the candidate anywhere (no advance, reject or "you'll move forward"); a factual description of the process at the close is allowed.
- [ ] The report repeats no contact details; the record carries no company name or salary figures.
