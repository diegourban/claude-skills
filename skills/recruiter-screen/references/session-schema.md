# session.json

What the model writes at wrap-up for `scripts/report.py`. The model supplies judgement (each answer's
level, the hidden brief, the notes, quotes, replays); the script derives levels, pitch timing, the
salary facts, picks, the radar and the record.

```json
{
  "date": "2026-12-03",
  "has_jd": true,
  "role": "Senior backend engineer",
  "plan": {"style": "rushed", "order": ["opening", "salary", "pitch", "..."], "curveballs": [{"id": "office-days", "section": "logistics"}]},
  "setup": "Recruiter call ready: Senior backend engineer, about 15 to 20 minutes. Keywords: repeat, time out, wrap up.",
  "summary": "Strongest: fit. Weakest: pitch, about 150 seconds. Type report when you're out of voice mode.",
  "hidden": {"band": [70000, 85000], "currency": "EUR", "must_haves": ["Kafka", "on-call"],
             "red_flags": ["notice over three months"], "hm_priority": "someone to lead the migration"},
  "rapport": "S",
  "answers": [{"key": "pitch", "level": "D"}, {"key": "fit", "level": "S", "also": "motivation"}],
  "said_salary": {"kind": "range", "low": 78000, "high": 82000},
  "must_haves_covered": ["Kafka"],
  "notes": {"strengths": ["..."], "concerns": [{"concern": "...", "addressed": true}], "open": ["..."]},
  "prose": {"fit": {"quote": "verbatim", "why": "...", "next": "..."}},
  "feedback_lines": {"landed": "...", "work_on": "..."},
  "replays": [{"section": "pitch", "moment": "the pitch", "said": "verbatim", "stronger": "a tight pitch from their own facts"}],
  "focus": ["pitch: ...", "salary: ...", "fit: ..."],
  "asked": ["style:rushed", "curveball:office-days"],
  "transcript": [
    {"speaker": "recruiter", "section": "opening", "text": "..."},
    {"speaker": "candidate", "section": "salary", "text": "...", "unlocks": "band"},
    {"speaker": "recruiter", "section": "salary", "text": "...", "reveals": "band"},
    {"speaker": "recruiter", "section": "logistics", "text": "...", "curveball": "office-days"}
  ]
}
```

Fields:

- `plan`: the `report.py plan` output, unchanged. `role`: the role title (shown in the report, not the record).
- `hidden`: the recruiter's hidden brief. `band` is `[bottom, top]` in `currency`.
- `answers`: one per rated answer. `key` is one of `pitch`, `motivation`, `fit`, `logistics`,
  `salary`, `questions` (never `rapport`, rated once in `rapport`); `also` adds axes; `level` is `N`,
  `D`, `S` or `E`; `flag: damaging` for badmouthing, a contradiction or an untruth; `topic` groups
  answers for the "later weaker answer on the same point" rule.
- `said_salary`: `kind` is `number` (with `value`), `range` (with `low`, `high`), `position` (with
  `where`, e.g. "in the upper half of your band"), `deflected` or `none`, in the band's currency.
- `hidden.company`: the company name, used only so `check` keeps it out of the record.
- `must_haves_covered`: the must-haves the candidate backed with a concrete example.
- `transcript`: every turn, with `section` (`opening`, `pitch`, `motivation`, `fit`, `logistics`,
  `salary`, `questions`); recruiter turns carry `curveball`, `reveals` (`band` or `hm_priority`);
  candidate turns carry `unlocks` when the move earned that reveal. The longest candidate turn in
  `pitch` is the pitch the script times.
- `replays`: two or three, each with `section`; one has `section: pitch`, whose `stronger` is 180 to
  300 words.
- Never put contact details in any field. The record never carries the company name or figures.
