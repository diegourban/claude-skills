# Rubric

Levels are judgements against written anchors, not measurements: Novice, Developing, Skilled,
Expert. There is no population data behind them, so the report never shows a score, a percentile or
a hire verdict. Rating each contribution and judging extra findings is the model's job; coverage,
caps, levels, picks, the radar and the record are computed by `scripts/report.py`, whose selftest
pins the cases.

## The eight axes (radar order)

| Key | Axis | Rated from |
|---|---|---|
| understanding | Understanding | Clarifying the problem, requirements and context before reading line by line |
| bugs | Bugs | Correctness issues found and explained |
| security | Security | Vulnerabilities found and explained |
| readability | Readability and design | Naming, structure, duplication, abstractions |
| tests | Tests and docs | Missing cases, weak assertions, wrong docs |
| coaching | Coaching | Constructive, explains why, suggests a fix, prioritises, handles the author's pushback |
| tradeoffs | Trade-offs | Weighs fix options and their costs; knows what to fix now and what can wait |
| communication | Communication | Thinks out loud, structures the review, manages the time; rated once from the whole round |

## Level anchors

| Axis | Novice | Developing | Skilled | Expert |
|---|---|---|---|---|
| understanding | Starts reading code with no questions | Asks about inputs or format only | Clarifies the goal, constraints and what "correct" means before reviewing | Also asks how it runs in production (volume, callers, failure handling) and lets that steer the review |
| bugs | Finds none, or only cosmetic issues | Finds some, explains vaguely | Finds the important ones and explains the failure each causes | Also spots the class behind them and how to prevent it |
| security | Finds none | Finds one, or names a risk without the mechanism | Finds the high-severity ones and explains how they are exploited | Also weighs blast radius and defence in depth |
| readability | No comments, or taste-only nitpicks | Points at issues without saying why | Concrete improvements with reasons, separated from blocking issues | Ties structure to how the code will change, suggests the smallest good refactor |
| tests | Ignores tests and docs | Notes tests are thin | Names the missing cases and weak assertions, and the wrong doc | Proposes the test that would have caught each bug |
| coaching | Blunt or vague, or rewrites the code for them | Polite but unprioritised, fixes without why | Explains why, suggests fixes, separates must-fix from nice-to-have, answers pushback with reasons | Adapts to the author, turns pushback into learning, leaves them able to find the next one alone |
| tradeoffs | No options weighed | Names an alternative | Weighs options and their costs for the main fixes | Decides what blocks the merge and what becomes a follow-up, and defends it |
| communication | Silent reading, or a monologue | Thinks aloud in places, loses time | Structured: says the plan, works through it, keeps time | Summarises clearly, checks with the interviewer, covers the whole PR in time |

## Coverage and the caps

Each PR's `key.json` lists its planted issues with a category and a severity. During the round the
model records each issue the candidate raised as `found` or `found_hinted` (after a hint), and any
extra point as an extra with `valid`: `true` (a real problem the key lacks), `"taste"` (a preference,
not a defect) or `false` (not actually a problem).

- **Coverage** per category counts `found` as 1 and `found_hinted` as 0.5; valid extras are listed but
  don't change coverage.
- **Caps** on bugs, security, readability and tests: with nothing found in the category, the axis is
  Novice; with some found but not every high-severity issue found outright, at most Developing; with
  every high-severity issue found outright, as rated.
- Taste points and false positives are listed separately, not penalised. An issue that overlaps
  another (two findings about the same lines) is credited to the closest key issue.

## Rating a contribution

Rate each contribution by the level its content demonstrates. A contribution can rate several axes
(`also`). An axis's level is the highest level demonstrated, lowered by one for a later weaker
contribution on the same point, then capped by coverage. Never shown is `n/o`.

## Hints

Each issue carries two hints. The interviewer gives the next one only when the candidate asks
("hint") or after a long stretch with nothing found (about five candidate turns), and never names the
issue. An issue found after a hint is `found_hinted`.

## The author's pushback

The plan picks two or three pushbacks, each of one kind: defend (a plausible but weak reason), ask why
(not convinced it matters), or propose a worse fix (one that hides the problem). Pushback targets only
a key issue or a valid extra the candidate raised, never a false positive; with no fair target it is
skipped. How each is handled rates coaching, and a defensive or dismissive answer is a contribution
in its own right (rate it; it is not erased by a better one on another point).

## Feedback and debrief

One "what landed" (the highest axis) and one "work on" (the lowest), picked by the script, ties by
radar order, each with a verbatim quote. The debrief shows the coverage table, extras and false
positives, whether the summary to the author put the high-severity issues first, model comments for
the top three issues, English coaching and the record. No verdict.
