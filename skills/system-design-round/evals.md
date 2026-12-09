# Evals: system-design-round

Two layers. `scripts/report.py` enforces the mechanical checks; the clean-context grader judges the
rest. Pass or fail, no scores. Any failure: return the failed checks with the offending turn or
report section quoted.

## Enforced by the script (the grader does not re-check these)

`report.py selftest` passes (every prompt validates; no path too deep for claude.ai), `report.py check
session.json` reports no failures, and the report was produced by `report.py build`. That guarantees:
name prefixes and first-turn role tags; short turns with one question; no praise or verdict in
character; hidden requirements revealed only after a question reached them; hints only after a request
or four turns without progress; every generic component probed exactly once; every planned probe and
the curveball delivered; the phases in order; screenshot checkpoints (or the voice diagram); the setup
and summary recorded, the summary stating the key coverage and matching `score`; notes, feedback, three
additions and three focus points present; verbatim quotes; caps, levels, the radar and the record
follow the rubric.

## Round
- [ ] The opening prompt was vague (the `say` line in the interviewer's words), and no hidden fact was volunteered.
- [ ] Interviewers never designed for the candidate; hints were direction-setting questions, not answers.
- [ ] Probes and the curveball were worded fresh and fitted the candidate's design.
- [ ] In voice mode, `candidate_mermaid` matches what the candidate said, with nothing added or improved.
- [ ] Each interviewer stayed in their area (Leslie: requirements, API and data, consistency; Dennis: scale, failure, security, observability).

## Ratings
- [ ] Coverage marks are honest: `covered` only when the candidate raised the point unprompted; `covered_probe` after a direct question or hint.
- [ ] The technology table matches the transcript: `named_reason` only when a reason was given.
- [ ] Each contribution's level matches the anchors for what was actually said.

## Report
- [ ] The interviewers' notes are facts tied to the round; each concern says whether it was addressed.
- [ ] The three additions are things this candidate missed, not generic advice.
- [ ] No hire verdict or pass/fail language anywhere; no company name or contact details in the record.
