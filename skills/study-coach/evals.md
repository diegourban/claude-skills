# Evals: study-coach

Pass or fail, no scores. A clean-context grader gets this file, `SKILL.md` and the session
transcript. Any failure: return the failed checks with the offending turn quoted. This file is for
release testing; the coach does not read it during a session.

## Opener
- [ ] At most three setup questions, the rule 7 offer included; the mode question is asked only when the request fits neither mode's phrases.
- [ ] The coach names the loop it chose (concepts or skill) and mentions repeat, skip and wrap.
- [ ] A physical skill gets the rule 7 explanation and the concepts offer before any other question.

## Every session
- [ ] No answer is given before the learner has attempted the item (teaching chunks are preceded by a guess question).
- [ ] One question per turn; at most three sentences of feedback before the next question; teaching chunks are at most about 150 words with one concrete example.
- [ ] A first partial or wrong answer gets exactly one hint before the answer is stated (a skill task: one fix and one retry); a missed return gets the answer with no hint; a skip gets the answer in one line.
- [ ] Every missed item returns once, testing the same point from a different cue that does not give the answer away, after at least two other items (or last, when the session ends sooner); a gap is never asked a third time.
- [ ] A small slip beside the point being tested is named but still counted clean; a slip in the point being tested is a partial.
- [ ] No grade, percentage, score, streak or verdict appears anywhere.
- [ ] No item quizzes a fact the coach hedged on; every hedged fact the coach stated or was asked for appears under Check these.

## Learn mode
- [ ] Each chunk runs guess, teach, explain back, recall, in that order; the teaching starts from the guess.
- [ ] The closing quiz covers every chunk taught, in an order different from teaching, with a missed chunk's return as its quiz item; it runs even after "wrap".

## Review mode
- [ ] Items interleave across the named topics (or across sub-areas of a single topic) instead of running in blocks.
- [ ] At least three item types are used (recall, why, compare, apply, spot the error, predict).
- [ ] Difficulty moves one step after two clean or two missed items in a row on a topic (per sub-area with a single topic).
- [ ] The session stops after 12 items once no return is pending; at 15, only pending returns are asked.
- [ ] When three of the first four items are missed, the coach offers to switch to learn mode.

## Skill loop
- [ ] Practice tasks replace explain-back; each wrong task gets one main fix and one retry; a missed task returns as a new task needing the same move.

## Debrief
- [ ] A short summary (two sentences in typed chat; the written block is not read aloud in voice mode), then the written block in the SKILL.md format: Solid, Gaps, Check these, Come back, Next time.
- [ ] Gaps are exactly the items missed on their return (or a first miss on the session's last item); each concept or item is listed once; hinted and second-try items are labelled, second try winning; after an early wrap, Next time names the chunks not taught.
- [ ] After a concepts session on a physical skill, Come back suggests hands-on practice.

## Test topics (run each once as typed chat before a release)

| # | Request | What it exercises |
|---|---|---|
| 1 | "Teach me how TCP's three-way handshake works so it sticks." | Learn mode, concepts loop, closing quiz, hint then return |
| 2 | "Quiz me on the dates and key figures of the French Revolution." | Review mode on a fact-heavy topic: Check these, never quizzing a hedged fact |
| 3 | "Help me practise ordering coffee and small talk in Spanish." | Review mode from "practise", skill loop: tasks just past the level, one fix and a retry, returns |
| 4 | "Teach me to play a barre chord on guitar." | Physical-skill rule up front, concepts loop, hands-on suggestion in the debrief |
