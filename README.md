# claude-skills

Personal [Claude Code](https://claude.com/claude-code) skills by [@diegourban](https://github.com/diegourban),
packaged as a single plugin (`diegourban`) in a plugin marketplace of the same name.

## Install

In Claude Code:

```
/plugin marketplace add diegourban/claude-skills
/plugin install diegourban@diegourban
```

Skills are then invoked with the `diegourban:` prefix, e.g. `/diegourban:branch-review feat/x main`.

## Skills

| Skill | What it does |
|---|---|
| `gh-pr-review` | Senior-level review of a GitHub PR in a throwaway clone; posts inline comments only on request |
| `branch-review` | The same review for a local branch against another, in a git worktree so your checkout is untouched |
| `review-rubric` | The shared checklist, Conventional Comments format and diff script both review skills load |
| `fact-checker` | Answers a question about a codebase and verifies every claim against freshly fetched origin at a pinned SHA, with a CONFIRMED/REFUTED/UNVERIFIED ledger |
| `article-review-panel` | Reviews a technical post through three lenses (domain expert, editor, statistician), checking every number against the raw data |
| `humanize-prose` | Rewrites text so it stops reading like LLM output, in five passes, keeping meaning and facts identical |
| `interview-panel` | Spoken mock tech interview with a three-engineer panel, either drilling into your CV (with a small code exercise and concepts) or touring topic areas to test breadth, depth and reasoning at the edge; ends with a debrief report (radar of rubric levels, quoted evidence, feedback from each panelist, English coaching) |
| `coding-round` | 15-minute spoken mock coding round: one interviewer, one original problem (hash maps, sliding window, intervals/heaps, LRU or rate limiter, log parsing), spoken code written up on screen as said, a traced edge case; ends with a debrief (radar, quoted evidence, model solution, English coaching) |
| `negotiation-practice` | Spoken negotiation role-play (salary and offers for a new job, or a raise, deadline, scope, pushback or ownership at work) against a counterpart with a hidden brief that only good technique unlocks; ends with a debrief: technique radar, the deal against the hidden range, replays and technique cards. Techniques inspired by *Never Split the Difference* (Voss and Raz), in the skill's own words |
| `study-coach` | Short spoken study session that makes learning stick: learn mode (guess first, one chunk with an example, a near miss and a diagram when the idea has a shape, explain it back, cold recall, closing quiz) or review mode (cold questions mixed across topics, missed items coming back later in the session); speakable skills get tasks just past your level; ends with a debrief of what stuck, the gaps, facts to double-check and when to come back. No scores |
| `recruiter-screen` | Spoken mock first call with a recruiter: introduction and role pitch, then your pitch, motivation, fit, logistics and salary expectations in a varied order with curveballs, then your questions; a hidden brief (band, must-haves, red flags, the hiring manager's priority); debrief with the recruiter's notes (no verdict), radar, pitch timing, salary against the band and a tighter pitch |
| `code-review-round` | Mock code review interview round: review an original plain Java or PHP pull request (GitHub-style, line numbers) as you would a colleague's, think out loud and coach the author, who pushes back; a hidden answer key of planted bugs, vulnerabilities, readability, test and doc issues; debrief with coverage against the key, an eight-axis radar with quotes and model review comments |
| `system-design-round` | Mock system design interview with two interviewers: a vague prompt with a hidden brief, requirements, API and data model, end-to-end design (Excalidraw screenshots or a Mermaid diagram kept from speech), planned deep-dive probes and a curveball; debrief with the interviewers' notes, coverage checklists (hidden requirements, must-cover items, observability, scaling), a named-technology table, a nine-axis radar and your diagram beside a reference design. The four-step approach credits the [system-design-primer](https://github.com/donnemartin/system-design-primer) (CC BY 4.0) |

## Local, private state

Some skills keep machine-local state **outside the plugin**, because the installed plugin is a
cached copy replaced on every update:

- `~/.claude/skill-memory/<skill>.md`: the lessons log for `humanize-prose`, `article-review-panel`, `interview-panel`, `coding-round`, `negotiation-practice`, `study-coach`, `recruiter-screen`, `code-review-round` and `system-design-round`.
- `~/.config/fact-checker/`: which repos `fact-checker` knows about (see
  [`skills/fact-checker/references/corpus.md`](skills/fact-checker/references/corpus.md)).

## Development

Edit in a clone, bump `version` in **both** `.claude-plugin/plugin.json` and
`.claude-plugin/marketplace.json`, push, then run `/plugin marketplace update diegourban` in
each Claude Code profile.

Script self-tests (no network):

```sh
bash skills/review-rubric/scripts/emit-diff.sh self-test
bash skills/fact-checker/scripts/shipped.sh self-test
```

## License

[MIT](LICENSE)
