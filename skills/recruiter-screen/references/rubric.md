# Rubric

Levels are judgements against written anchors, not measurements: Novice, Developing, Skilled,
Expert. There is no population data behind them, so the report never shows a score, a percentile or
an advance/reject verdict. Rating each answer is the model's job; levels, pitch timing, the salary
facts, picks, the radar and the record are computed by `scripts/report.py`, whose selftest pins the
cases.

## The seven axes (radar order)

| Key | Axis | Rated from |
|---|---|---|
| pitch | Pitch | "Tell me about yourself": structure, length, tailored to this role |
| motivation | Motivation | Why looking, why leaving, why this company: positive and specific |
| fit | Fit evidence | Experience mapped to the role's must-haves with concrete examples |
| logistics | Logistics | Notice, location, right to work, other processes: clear and honest |
| salary | Salary handling | How the expectations question was handled |
| questions | Your questions | What the candidate asked the recruiter at the end (and along the way) |
| rapport | Rapport and communication | Warmth, concision, listening, English; rated once from the whole call |

## Level anchors

| Axis | Novice | Developing | Skilled | Expert |
|---|---|---|---|---|
| pitch | A chronological CV readout, or under half a minute | Some structure, but long or generic | About two minutes: who they are, what they have done that matters here, why this role | Tight and memorable, ends on a hook that invites the next question |
| motivation | Negative about the current employer, or "for the money" | Plausible but generic ("new challenges") | Specific pull toward this role and company, honest about the push | Ties their own direction to the company's situation in a way the recruiter can repeat |
| fit | Claims without examples | Examples, but not mapped to the role | Maps each must-have to a concrete example with an outcome | Also names the gap honestly and how they would close it |
| logistics | Vague or evasive | Clear on some points, unsure on others | Clear, consistent, honest on every point asked | Also raises constraints the recruiter needs before being asked |
| salary | Names a figure at once without asking anything, or refuses rudely | Deflects once, then names a figure without context | Asks about the band or gives a researched range anchored on the role, keeps it open | Learns the band first and positions within it without closing the door |
| questions | None, or only about holidays | Generic questions ("what's the culture like") | Specific questions about the role, team and process | Questions that uncover what the hiring manager really needs |
| rapport | Hard to follow, monologues, or curt | Friendly but rambling | Warm, concise, listens and builds on what the recruiter says | Adapts to the recruiter's style, summarises, keeps the call easy |

## Rating an answer

Rate every answer by the level its content demonstrates. An answer can rate more than one axis
(`also`); a band question asked during the closing questions also rates salary. A clear untruth or a red flag the candidate creates (badmouthing, a contradiction) rates
that answer Novice and caps its axis at Developing, however well later answers go. An axis's level is the highest level its answers demonstrated, lowered by one if a
later answer on the same point was weaker. Never shown is `n/o`; every axis except rapport should be
probed.

## The recruiter's hidden brief

Built at setup from the job description (or invented for a fictional role) and never shown before
the debrief:

- **Band:** the salary band's bottom and top for the role, in the session's currency.
- **Must-haves:** two or three requirements, from the job description when there is one.
- **Red flags:** what the recruiter screens for in this role (salary far above the band, a notice
  period too long, a location mismatch, job-hopping, a missing must-have).
- **Hiring manager's priority:** one thing the hiring manager cares about most, not in the job
  description. Revealed only after a candidate question that reaches it.
- **Band sharing:** the recruiter shares the band only after the candidate asks for it with a reason
  (or asks well after deflecting once); never before.

## The call's shape

The recruiter opens with their own introduction and a short pitch of the company and role, and the
call ends with the candidate's questions to the recruiter. The pitch comes first; motivation, fit,
logistics and salary follow in the order the plan sets (a rushed recruiter may run logistics or salary
as a quick knock-out check before the pitch), with the plan's curveballs placed where they
fit. Budget: about 15 to 20 minutes, at most 20 recruiter turns.

## Recruiter's notes (the debrief's outcome)

What the recruiter would write for the hiring manager: the strengths they heard, every concern raised
(from the red flags and curveballs) with whether the candidate addressed it, and anything left open.
Facts only. No advance, reject, next-step or hire language.

## Feedback

One "what landed" (the highest axis) and one "work on" (the lowest), picked by the script, ties by
radar order, each with a verbatim quote and, for work on, a concrete next step. Two or three replays,
always including the pitch rewritten in a tight structure using only the candidate's own facts.

## English coaching

Filler words used three or more times, with counts (the script counts them), and pitch timing from the
word count. Coach wording, never accent; ignore obvious transcription errors.
