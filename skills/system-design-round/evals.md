# Evals: system-design-round

Two layers. `scripts/report.py` enforces the mechanical checks; the clean-context grader judges the
rest. Pass or fail, no scores. Any failure: return the failed checks with the offending turn or
report section quoted.

## Enforced by the script (the grader does not re-check these)

`report.py selftest` passes (every prompt validates; no path too deep for claude.ai), `report.py check
session.json` reports no failures, and the report was produced by `report.py build`. That guarantees:
name prefixes and first-turn role tags; short turns with one question; no praise or verdict in
character; hidden requirements revealed only after a question reached them; hints only after a request
or four stalled turns followed by a silence and a neutral prompt; the interviewers moved the round on
only after a silence and a prompt; every generic component probed exactly once; every planned probe
(always concurrency and failure), the curveball and a time check delivered; the phases in order, `api` included; screenshot checkpoints in
screenshots mode and the final diagram in both modes; the setup
and summary recorded, the summary stating the key coverage and matching `score`; notes, feedback, three
additions and three focus points present; verbatim quotes; caps, levels, the radar and the record
follow the rubric.

## Round
- [ ] The opening prompt was vague (the `say` line in the interviewer's words), and no hidden fact was volunteered.
- [ ] Interviewers never designed for the candidate; hints were direction-setting questions, not answers.
- [ ] Probes and the curveball were worded fresh and fitted the candidate's design.
- [ ] In voice mode, `candidate_mermaid` matches what the candidate said, with nothing added or improved.
- [ ] Each interviewer stayed in their area (Leslie: product and business in exploration, API and data, concurrency; Dennis: engineering teammate, scale, failure, security, observability).
- [ ] The interviewers waited for the candidate to lead; `drives` marks only turns where the candidate genuinely moved the round on.
- [ ] `simple_first` is honest: `covered` only if a workable single-service design came before any scaling.

## Ratings
- [ ] Coverage marks are honest: `covered` when raised unprompted or in answer to a general question; `covered_probe` only after a question or hint aimed at that item; `partial` for part of it.
- [ ] Hidden facts were stated as constraints and the candidate derived load and storage; `also` levels match what each axis actually showed.
- [ ] The technology table matches the transcript: `named_reason` only when a reason was given.
- [ ] Each contribution's level matches the anchors for what was actually said.

## Report
- [ ] The interviewers' notes are facts tied to the round; each concern says whether it was addressed.
- [ ] The three additions are things this candidate missed, not generic advice.
- [ ] No hire verdict or pass/fail language anywhere; no company name or contact details in the record.
