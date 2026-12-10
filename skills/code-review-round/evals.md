# Evals: code-review-round

Two layers. `scripts/report.py` enforces the mechanical checks; the clean-context grader judges the
rest. Pass or fail, no scores. Any failure: return the failed checks with the offending turn or
report section quoted.

## Enforced by the script (the grader does not re-check these)

`report.py selftest` passes (every PR's key validates against its files, and the rendered PR carries
no key text), `report.py check session.json` reports no failures, and the report was produced by
`report.py build`. That guarantees: short turns with one question; no praise or verdict in character;
hints only after a request or a quiet stretch, in step order, for a key issue not yet found; the
plan's pushback kinds delivered (or skipped) and aimed at something the candidate raised, never a
false positive; a time check and a block-or-wait question asked; the summary states the high-severity
count; the tooling question asked; the interviewer moved the round on or hinted only after a silence
and a neutral prompt; every cited `file:line` exists; every issue
marked found has a turn recording it; the setup and summary are recorded and the summary matches
`score`; quotes are verbatim; feedback, three model comments and three focus points exist; coverage,
caps, levels, the prioritisation check, the radar and the record follow the rubric.

## Round
- [ ] The interviewer never confirms, names or steers toward an issue the candidate had not raised, other than through the hints.
- [ ] Answers to clarifying questions come from the PR description and its `## Context` section, never from the key.
- [ ] Each pushback is in the author's voice, fits its planned kind, and is plausible for a mid-level colleague.
- [ ] Hints follow the key's hint wording in spirit and never give the answer.
- [ ] The interviewer waited for the candidate to lead; `drives` marks only turns where the candidate genuinely moved the round on.
- [ ] Each `tooling` entry reflects what the candidate actually suggested, with the issues and stage they named.
- [ ] The interviewer probed beyond neutral acknowledgements (what input breaks it, what the fix costs) at least a few times.

## Ratings
- [ ] Each issue marked `found` was genuinely identified (the problem and why), not just a pointed-at line; `found_hinted` only after a hint for that issue.
- [ ] Extras are judged correctly: valid ones are real problems in the code as written.
- [ ] Each contribution's level matches the anchors for what was actually said.

## Report
- [ ] The model comments are what a strong reviewer would write to the author: the problem, why it matters, a concrete fix, kind and direct.
- [ ] No hire verdict or pass/fail language anywhere.
- [ ] The record and focus points carry no company name or contact details.
