#!/usr/bin/env python3
"""code-review-round: the deterministic half of the round.

The model plays the interviewer and the PR's author, and rates each contribution (judgement). This
script does what is a fixed rule in references/rubric.md: picking a PR, the session plan, rendering
the PR as a GitHub-style page, coverage against the answer key, caps, levels, picks, the radar, the
session record, transcript checks, and the report.

Usage:
  report.py pick [--language java|php] [--done id1,id2] [--seed N]   # print one PR id
  report.py plan <pr-id> [--short] [--seed N]                       # pushbacks and turn budgets
  report.py render <pr-id> -o pr.html                                # the PR as a GitHub-style page
  report.py score session.json
  report.py check session.json
  report.py build session.json -o out.html
  report.py selftest

Python 3.8+, standard library only. session.json format: references/session-schema.md.
"""
import html
import json
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REFS = HERE.parent / "references"
PRS = HERE.parent / "prs"  # kept shallow: claude.ai rejects zips more than 10 folders deep
TEMPLATE = REFS / "report-template.html"

LEVELS = ["N", "D", "S", "E"]
NAMES = {"N": "Novice", "D": "Developing", "S": "Skilled", "E": "Expert"}
AXES = ["understanding", "bugs", "security", "readability", "tests", "coaching", "tradeoffs", "communication"]
LABELS = {"understanding": "Understanding", "bugs": "Bugs", "security": "Security",
          "readability": "Readability and design", "tests": "Tests and docs", "coaching": "Coaching",
          "tradeoffs": "Trade-offs", "communication": "Leadership and communication"}
RADAR_LABELS = {"understanding": "Understanding", "bugs": "Bugs", "security": "Security",
                "readability": "Readability", "tests": "Tests/docs", "coaching": "Coaching",
                "tradeoffs": "Trade-offs", "communication": "Leadership"}
CATEGORY_AXIS = {"bug": "bugs", "security": "security", "readability": "readability", "tests": "tests", "docs": "tests",
                 "requirements": "understanding"}
CAPPED = ["understanding", "bugs", "security", "readability", "tests"]
TOOLS = {"Error Prone", "SpotBugs", "Find Security Bugs", "PMD", "Checkstyle", "google-java-format", "Semgrep",
         "SonarQube", "PIT", "pre-commit", "IntelliJ inspections", "Digma", "OWASP Dependency-Check", "AI code review",
         "PHPStan", "Psalm", "PHP_CodeSniffer", "Infection", "unit test", "integration test", "code review"}
RADAR = [
    ["170,140", "170,110", "170,80", "170,50"],
    ["191,149", "212,128", "234,106", "255,85"],
    ["200,170", "230,170", "260,170", "290,170"],
    ["191,191", "212,212", "234,234", "255,255"],
    ["170,200", "170,230", "170,260", "170,290"],
    ["149,191", "128,212", "106,234", "85,255"],
    ["140,170", "110,170", "80,170", "50,170"],
    ["149,149", "128,128", "106,106", "85,85"],
]
PUSHBACKS = {
    "defend": "defends the choice with a plausible but weak reason",
    "why": "asks why it matters, as if not convinced it is a problem",
    "worse-fix": "proposes a quick fix that hides the problem instead of solving it",
}
BUDGETS = {"full": {"clarify": 4, "review": 26, "tradeoffs": 6, "questions": 3},
           "short": {"clarify": 3, "review": 12, "tradeoffs": 3, "questions": 2}}
FILLERS = ["basically", "actually", "literally", "you know", "i mean", "kind of", "sort of", "um", "uh", "erm"]
PRAISE = re.compile(r"\b(great (catch|find|point|answer)|excellent|well spotted|spot on|nailed it|perfect|impressive)\b", re.I)
# Verdict phrases only: ordinary words like "reject" or "advance" are fine in a code review.
VERDICT_WORDS = re.compile(r"\b(you('ll| will)? (advance|be rejected|move forward|pass this|fail this)|move you forward|"
                           r"next round|(would|will|we'd) hire|hiring decision|verdict|you passed|you failed|your score)\b", re.I)
# A compound question: a question clause, then ", and <wh->...?" in the same turn.
COMPOUND = re.compile(r"\b(what|how|why|who|which|when|where|do|does|did|is|are|can|could|would|should)\b[^?.!]*,"
                      r"\s+and (what|how|why|who|which|when|where)\b[^?]*\?", re.I)
SENTENCE_END = re.compile(r"[.!?]+(?=\s|$)")
QUESTION_MARK = re.compile(r"\?(?=\s|$|[\"')\]])")  # not PHP's ?string nullable types
HINT_REQUEST = re.compile(r"\b(hint|nudge)\b", re.I)
HINT_DECLINED = re.compile(r"\b(no|don't|do not|without)( need)?( a| any)? (hint|nudge)s?\b", re.I)
NUMBER_WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
                "eleven", "twelve"]
CURLY = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"'})


def num(n):
    """A count as digits or as a spoken word."""
    return rf"(?:{n}|{NUMBER_WORDS[n]})" if n < len(NUMBER_WORDS) else str(n)


def norm(text):
    return re.sub(r"\s+", " ", text.translate(CURLY)).strip().lower().strip("\"'.")


def inline(text):
    """Escape, then render `code` spans."""
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", html.escape(text))


def idx(level):
    return LEVELS.index(level)


# ---------- the bank ----------

def load_pr(pid):
    d = PRS / pid
    if not (d / "key.json").exists():
        raise SystemExit(f"unknown PR {pid!r}; available: {', '.join(bank())}")
    head = (d / "pr.md").read_text()
    title = re.search(r"^# (.+)$", head, re.M).group(1).strip()
    language = re.search(r"^Language: (\w+)", head, re.M).group(1).strip().lower()
    author = re.search(r"^Author: (.+)$", head, re.M).group(1).strip()
    ctx = re.search(r"^## Context.*?\n\n(.*)\Z", head, re.M | re.S)
    context = ctx.group(1).strip() if ctx else ""
    body = re.sub(r"\A# .+\n+(?:\w+: .+\n)+\n*", "", head[:ctx.start()] if ctx else head).strip()
    files = {str(p.relative_to(d)): p.read_text() for p in sorted(d.rglob("*"))
             if p.is_file() and p.relative_to(d).parts[0] not in ("pr.md", "key.json", "ticket.md")}
    ticket = (d / "ticket.md").read_text().strip() if (d / "ticket.md").exists() else ""
    key = json.loads((d / "key.json").read_text())
    validate(pid, files, key, language)
    return {"id": pid, "title": title, "language": language, "author": author, "description": body, "context": context, "ticket": ticket,
            "files": files, "issues": key["issues"]}


def validate(pid, files, key, language):
    problems = []
    if key.get("id") != pid or key.get("language") != language:
        problems.append("key id or language does not match the PR")
    cats = {i["category"] for i in key["issues"]}
    for need in ("bug", "security", "readability", "tests", "docs", "requirements"):
        if need not in cats:
            problems.append(f"no {need} issue")
    if sum(i["severity"] == "high" for i in key["issues"]) < 2:
        problems.append("fewer than two high-severity issues")
    ids = [i["id"] for i in key["issues"]]
    if len(ids) != len(set(ids)):
        problems.append("duplicate issue ids")
    for i in key["issues"]:
        f = files.get(i["file"])
        a, b = i["lines"]
        if f is None:
            problems.append(f"{i['id']}: unknown file {i['file']}")
        elif not 1 <= a <= b <= len(f.splitlines()):
            problems.append(f"{i['id']}: lines {a}-{b} outside {i['file']}")
        if len(i.get("hints", [])) != 2 or i["category"] not in CATEGORY_AXIS or i["severity"] not in ("high", "medium", "low"):
            problems.append(f"{i['id']}: needs two hints, a known category and severity")
        if not i.get("tools") or set(i["tools"]) - TOOLS:
            problems.append(f"{i['id']}: tools must be a non-empty list from the tool vocabulary")
    if problems:
        raise SystemExit(f"PR {pid}: " + "; ".join(problems))


def bank():
    return sorted(p.name for p in PRS.iterdir() if (p / "key.json").exists()) if PRS.exists() else []


def pick(language="java", done=(), seed=None):
    """Java by default (the round this was built for is Java); `any` lifts the filter."""
    rng = random.Random(seed)
    ids = [p for p in bank() if language in (None, "any") or p.startswith(language + "-")]
    pool = [p for p in ids if p not in done] or ids
    if not pool:
        raise SystemExit(f"no PR for language {language!r}")
    return rng.choice(pool)


def plan(pid, short=False, seed=None):
    if seed is None:
        seed = random.SystemRandom().randrange(1_000_000)
    rng = random.Random(seed)
    pr = load_pr(pid)
    n = 2 if short else 3
    kinds = list(PUSHBACKS)
    rng.shuffle(kinds)
    cats = sorted({i["category"] for i in pr["issues"]})
    rng.shuffle(cats)
    pushbacks = [{"kind": kinds[i % len(kinds)], "note": PUSHBACKS[kinds[i % len(kinds)]],
                  "prefer_category": cats[i % len(cats)]} for i in range(n)]
    return {"seed": seed, "pr": pid, "length": "short" if short else "full", "author": pr["author"],
            "pushbacks": pushbacks, "budgets": BUDGETS["short" if short else "full"]}


# ---------- render the PR ----------

def render(pid):
    pr = load_pr(pid)
    rows = []
    for path, text in pr["files"].items():
        lines = text.splitlines()
        body = "".join(f'<tr><td class="ln">{n}</td><td class="add">+</td><td class="code">{html.escape(line) or "&nbsp;"}</td></tr>'
                       for n, line in enumerate(lines, 1))
        rows.append(f'<section class="file" id="{html.escape(path)}"><header>{html.escape(path)}'
                    f'<span class="stat">+{len(lines)}</span></header><table>{body}</table></section>')
    ticket_html = ""
    if pr["ticket"]:
        body, para, items = [], [], []

        def flush():
            if para:
                body.append(f"<p>{inline(' '.join(para))}</p>")
                para.clear()
            if items:
                body.append("<ul>" + "".join(f"<li>{inline(i)}</li>" for i in items) + "</ul>")
                items.clear()
        for ln in pr["ticket"].splitlines():
            st = ln.strip()
            if ln.startswith("#"):
                flush()
                level = len(ln) - len(ln.lstrip("#"))
                tag = "h2" if level == 1 else "h3"
                body.append(f"<{tag}>{inline(ln.lstrip('#').strip())}</{tag}>")
            elif st.startswith(("- ", "* ")):
                if para:
                    flush()
                items.append(st[2:])
            elif not st:
                flush()
            elif items and ln.startswith(" "):  # a wrapped list item
                items[-1] += " " + st
            else:
                if items:
                    flush()
                para.append(st)
        flush()
        ticket_html = '<div class="desc ticket"><b>Ticket</b>' + "".join(body) + "</div>"
    files_list = "".join(f'<li><a href="#{html.escape(p)}">{html.escape(p)}</a></li>' for p in pr["files"])
    desc = "".join("<p>" + re.sub(r"`([^`]+)`", r"<code>\1</code>", html.escape(p)) + "</p>"
                   for p in pr["description"].split("\n\n") if p.strip())
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Pull Request Review</title>
<style>
:root {{ --bg:#ffffff; --fg:#1f2328; --muted:#59636e; --line:#d1d9e0; --add:#dafbe1; --addln:#ccffd8; --card:#f6f8fa; --accent:#0969da; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --bg:#0d1117; --fg:#e6edf3; --muted:#9198a1; --line:#3d444d;
  --add:#12261e; --addln:#1b4721; --card:#151b23; --accent:#4493f8; }} }}
:root[data-theme="dark"] {{ --bg:#0d1117; --fg:#e6edf3; --muted:#9198a1; --line:#3d444d; --add:#12261e; --addln:#1b4721; --card:#151b23; --accent:#4493f8; }}
* {{ box-sizing: border-box; }}
body {{ margin:0; background:var(--bg); color:var(--fg); font:14px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif; }}
main {{ max-width:1100px; margin:0 auto; padding:24px 16px 64px; }}
h1 {{ font-size:1.6rem; margin:0 0 4px; }} .meta {{ color:var(--muted); }}
.desc, .files {{ border:1px solid var(--line); border-radius:6px; padding:12px 16px; margin:16px 0; background:var(--card); }}
.files ul {{ margin:6px 0 0; padding-left:18px; }} a {{ color:var(--accent); }}
.file {{ border:1px solid var(--line); border-radius:6px; margin:16px 0; overflow:hidden; }}
.file header {{ background:var(--card); padding:8px 12px; font-family:ui-monospace,SFMono-Regular,Menlo,monospace; border-bottom:1px solid var(--line);
  display:flex; justify-content:space-between; gap:12px; }}
.stat {{ color:#1a7f37; }}
.file table {{ border-collapse:collapse; width:100%; font:12px/1.6 ui-monospace,SFMono-Regular,Menlo,monospace; }}
.file {{ overflow-x:auto; }}
td.ln {{ width:1%; min-width:44px; text-align:right; padding:0 8px; color:var(--muted); background:var(--addln); user-select:none; }}
td.add {{ width:1%; padding:0 4px; background:var(--add); color:var(--muted); }}
td.code {{ white-space:pre; padding:0 8px; background:var(--add); }}
</style></head>
<body><main>
<h1>{html.escape(pr["title"])}</h1>
<p class="meta">{html.escape(pr["author"])} wants to merge {len(pr["files"])} files into <code>main</code> from <code>feature/{html.escape(pid)}</code> · {pr["language"].upper()} · cite lines as file:line</p>
{ticket_html}
<div class="desc"><b>Pull request description</b>{desc}</div>
<div class="files"><b>Files changed</b><ul>{files_list}</ul></div>
{''.join(rows)}
</main></body></html>
"""


# ---------- scoring ----------

def effective(c):
    return "N" if c.get("flag") == "damaging" else c["level"]


def assign(cs):
    if not cs:
        return "n/o"
    effs = [effective(c) for c in cs]
    best = max(range(len(effs)), key=lambda i: idx(effs[i]))
    level = effs[best]
    topic = cs[best].get("topic")
    if topic is not None:
        for c, e in zip(cs[best + 1:], effs[best + 1:]):
            if c.get("topic") == topic and idx(e) < idx(level):
                return LEVELS[max(0, idx(level) - 1)]
    return level


def coverage(s, pr):
    status = s.get("issues", {})
    unknown = set(status) - {i["id"] for i in pr["issues"]}
    if unknown:
        raise SystemExit(f"issues not in the key: {sorted(unknown)}")
    rows = []
    for i in pr["issues"]:
        st = status.get(i["id"], "missed")
        if st not in ("found", "found_hinted", "missed"):
            raise SystemExit(f"issue {i['id']}: status must be found, found_hinted or missed")
        rows.append(dict(i, status=st))
    per = {}
    for axis in CAPPED:
        mine = [r for r in rows if CATEGORY_AXIS[r["category"]] == axis]
        got = sum(1 if r["status"] == "found" else 0.5 if r["status"] == "found_hinted" else 0 for r in mine)
        highs = [r for r in mine if r["severity"] == "high"]
        per[axis] = {"found": got, "total": len(mine),
                     "all_high_found": all(r["status"] == "found" for r in highs)}
    return rows, per


def score(s):
    pr = load_pr(s["pr"])
    by_key = {}
    for c in s.get("contributions", []):
        if c.get("level") not in LEVELS:
            raise SystemExit(f"contribution level must be one of N, D, S, E, got {c.get('level')!r}")
        keys = [c["key"]] + ([c["also"]] if isinstance(c.get("also"), str) else list(c.get("also", [])))
        for k in keys:
            if k not in AXES or k == "communication":
                raise SystemExit(f"contribution key must be one of {AXES[:-1]}, got {k!r}")
            by_key.setdefault(k, []).append(c)
    rows, per = coverage(s, pr)
    levels = {k: assign(by_key.get(k, [])) for k in AXES[:-1]}
    untouched = [k for k in CAPPED if not by_key.get(k) and k != "understanding"]
    if s.get("communication", "n/o") not in set(LEVELS) | {"n/o"}:
        raise SystemExit("communication must be N, D, S, E or n/o")
    levels["communication"] = s.get("communication", "n/o")
    for axis in CAPPED:  # coverage caps the finding axes
        c = per[axis]
        if c["total"] == 0:
            continue
        cap = "N" if c["found"] == 0 else ("E" if c["all_high_found"] else "D")
        if axis == "understanding" and cap == "N":
            cap = "D"  # a missed ticket mismatch limits understanding; clarifying questions still count
        base = levels[axis] if levels[axis] != "n/o" else "N"
        levels[axis] = min(base, cap, key=idx)
    turns_ = s.get("transcript", [])
    led = sum(1 for t in turns_ if t.get("speaker") == "candidate" and t.get("drives"))
    pushed = sum(1 for t in turns_ if t.get("kind") == "transition" or (t.get("kind") == "hint" and not t.get("requested")))
    if led + pushed and pushed * 2 > led + pushed and levels["communication"] != "n/o":
        levels["communication"] = min(levels["communication"], "D", key=idx)
    by_id = {r_["id"]: r_ for r_ in rows}
    tooling = []
    for x in s.get("tooling", []):
        if x.get("tool") not in TOOLS:
            raise SystemExit(f"tooling: unknown tool {x.get('tool')!r}; use the vocabulary in the rubric")
        hits = [i for i in x.get("issues", []) if i in by_id and x["tool"] in by_id[i].get("tools", [])]
        tooling.append(dict(x, matches=hits))
    shown = [k for k in AXES if levels[k] != "n/o"]
    flat = len(shown) > 1 and len({levels[k] for k in shown}) == 1
    landed = min(shown, key=lambda k: (-idx(levels[k]), AXES.index(k))) if shown else None
    rest = [k for k in shown if k != landed]
    work_on = min(rest, key=lambda k: (idx(levels[k]), AXES.index(k))) if rest else landed

    # Did the summary to the author put the high-severity findings first?
    sev = {r["id"]: r["severity"] for r in rows}
    order = [i for i in s.get("summary_order", []) if i in sev]
    highs_found = [r["id"] for r in rows if r["severity"] == "high" and r["status"] != "missed"]
    first_lower = next((n for n, i in enumerate(order) if sev[i] != "high"), len(order))
    prioritised = bool(order) and all(i in order[:first_lower] for i in highs_found)
    hints = sum(1 for t in s.get("transcript", []) if t.get("kind") == "hint")
    out = {
        "pr": pr["id"], "language": pr["language"], "levels": levels, "flat": flat,
        "strongest": None if flat else landed, "weakest": None if flat else work_on,
        "feedback": {"landed": landed, "work_on": work_on},
        "coverage": rows, "per_category": per, "prioritised": prioritised, "hints": hints,
        "extras": [x for x in s.get("extras", []) if x.get("valid") is True],
        "taste": [x for x in s.get("extras", []) if x.get("valid") == "taste"],
        "false_positives": [x for x in s.get("extras", []) if x.get("valid") is False],
        "untouched": untouched, "leadership": {"you": led, "interviewer": pushed}, "tooling": tooling,
        "high": {"found": sum(1 for r in rows if r["severity"] == "high" and r["status"] != "missed"),
                 "total": sum(1 for r in rows if r["severity"] == "high")},
        "candidate_points": " ".join(RADAR[i][idx(levels[k])] for i, k in enumerate(AXES) if levels[k] != "n/o"),
        "not_shown": [k for k in AXES if levels[k] == "n/o"],
        "fillers": fillers(s),
    }
    out["record"] = record(s, out)
    return out


def fillers(s):
    text = " ".join(t["text"] for t in s.get("transcript", []) if t.get("speaker") == "candidate").lower()
    text = re.sub(r"\bwhat kind of\b", "", text)
    counts = {f: len(re.findall(r"\b" + re.escape(f) + r"\b", text)) for f in FILLERS}
    return {f: c for f, c in sorted(counts.items(), key=lambda x: -x[1]) if c >= 3}


def record(s, out):
    per = out["per_category"]
    focus = " ".join(f"{i}) {f}" for i, f in enumerate(s.get("focus", []), 1))
    cov = " ".join(f"{a}={per[a]['found']:g}/{per[a]['total']}" for a in CAPPED)
    return "\n".join([
        "code-review-round record v1",
        f"date: {s['date']} | pr: {out['pr']} ({out['language']}) | length: {s.get('plan', {}).get('length', 'full')} | "
        f"hints: {out['hints']} | high-severity found: {out['high']['found']}/{out['high']['total']} | "
        f"summary led with them: {'yes' if out['prioritised'] else 'no'}",
        "levels: " + " ".join(f"{k}={out['levels'][k]}" for k in AXES),
        f"led transitions: {out['leadership']['you']}/{out['leadership']['you'] + out['leadership']['interviewer']} | "
        f"tooling suggestions matching the key: {sum(1 for x in out['tooling'] if x['matches'])}/{len(out['tooling'])}",
        f"coverage: {cov}",
        f"focus: {focus}",
    ])


# ---------- checks ----------

def check(s):
    fails = []
    try:
        out = score(s)
        pr = load_pr(s["pr"])
    except SystemExit as err:
        return [f"score: {err}"]
    issues = {i["id"]: i for i in pr["issues"]}
    raised, asked_hint, quiet, hint_steps = set(), False, 0, {}
    silenced = prompted = answered_silence = False
    pushes, kinds_used, seen_kinds = 0, [], set()
    invalid_extras = {x.get("id") for x in s.get("extras", []) if x.get("valid") is False and x.get("id")}
    for n, t in enumerate(s.get("transcript", []), 1):
        sp, text, kind = t.get("speaker"), t.get("text", ""), t.get("kind", "question")
        if sp == "candidate":
            for ref in t.get("refs", []):
                path, _, line = ref.rpartition(":")
                if path not in pr["files"] or not line.isdigit() or not 1 <= int(line) <= len(pr["files"][path].splitlines()):
                    fails.append(f"turn {n}: reference {ref!r} is not a line in the PR")
            raised |= set(t.get("finds", [])) | set(t.get("raises", []))
            asked_hint = asked_hint or bool(HINT_REQUEST.search(text) and not HINT_DECLINED.search(text))
            quiet = 0 if t.get("finds") else quiet + (1 if t.get("phase") == "review" else 0)
            if t.get("finds") or t.get("drives"):
                silenced = prompted = False
            if silenced:
                answered_silence = True
            continue
        if sp not in ("interviewer", "author"):
            fails.append(f"turn {n}: unknown speaker {sp!r}")
            continue
        if kind == "silence":  # a deliberate pause: the candidate should lead
            silenced, answered_silence = True, False
            continue
        if kind == "prompt" and silenced and answered_silence:  # the candidate had a turn after the silence
            prompted = True
        if kind == "transition":
            if not (silenced and prompted):
                fails.append(f"turn {n}: the interviewer moved the round on before a silence and a neutral prompt")
            silenced = prompted = False
        if len([x for x in SENTENCE_END.split(text) if x.strip()]) > (5 if kind in ("intro", "answer") else 3):
            fails.append(f"turn {n}: {sp} turn too long")
        if len(QUESTION_MARK.findall(text)) > 1 or COMPOUND.search(text):
            fails.append(f"turn {n}: more than one question in a turn")
        if PRAISE.search(text) or VERDICT_WORDS.search(text):
            fails.append(f"turn {n}: praise or a verdict in character")
        if sp == "interviewer" and kind == "hint":
            target, step = t.get("hint", [None, None])
            if target not in issues:
                fails.append(f"turn {n}: hint must name the key issue and step it serves (hint: [id, 1|2])")
            elif target in raised:
                fails.append(f"turn {n}: hint for {target}, which the candidate already found")
            elif not (asked_hint or (quiet >= 5 and silenced and prompted)):
                fails.append(f"turn {n}: hint given without a request, or before a quiet stretch, a silence and a prompt")
            elif step != hint_steps.get(target, 0) + 1:
                fails.append(f"turn {n}: hints for {target} must go step 1 then step 2")
            else:
                hint_steps[target] = step
            if bool(t.get("requested")) != asked_hint:
                fails.append(f"turn {n}: set requested: true exactly when the candidate asked for this hint")
            if not asked_hint:
                silenced = prompted = False
            asked_hint, quiet = False, 0
        if sp == "author" and kind == "pushback":
            pushes += 1
            kinds_used.append(t.get("pushback_kind"))
            if t.get("target") not in raised:
                fails.append(f"turn {n}: pushback must target something the candidate already raised")
            elif t.get("target") in invalid_extras:
                fails.append(f"turn {n}: pushback on a false positive would correct the candidate; skip it instead")
        if sp == "interviewer" and kind == "pushback_skipped":
            pushes += 1
            kinds_used.append(t.get("pushback_kind"))
        if sp == "interviewer" and kind in ("time_check", "tradeoffs_question", "tooling_question"):
            seen_kinds.add(kind)
        if sp == "interviewer" and t.get("names"):
            fails.append(f"turn {n}: the interviewer named an issue the candidate had not raised")
    planned = [p_["kind"] for p_ in s.get("plan", {}).get("pushbacks", [])]
    if s.get("transcript"):
        if pushes < len(planned):
            fails.append(f"pushback: the plan has {len(planned)}, the transcript has {pushes} (count pushback_skipped too)")
        elif sorted(k_ for k_ in kinds_used if k_) != sorted(planned):
            fails.append(f"pushback: kinds {kinds_used} do not match the plan's {planned} (set pushback_kind)")
        for need in ("time_check", "tradeoffs_question", "tooling_question"):
            if need not in seen_kinds:
                fails.append(f"no {need} turn: the interviewer must call it")
    for iid, st in s.get("issues", {}).items():
        if st != "missed" and iid not in raised:
            fails.append(f"issue {iid}: marked {st} but no candidate turn records finding it")
    if not s.get("setup"):
        fails.append("setup: the setup line is not recorded")
    summary = s.get("summary", "")
    if s.get("transcript") and not summary:
        fails.append("summary: the spoken summary is not recorded")
    elif VERDICT_WORDS.search(summary):
        fails.append("summary: carries a verdict")
    else:
        if not re.search(rf"\b{num(out['high']['found'])} (of|out of) {num(out['high']['total'])}\b", summary, re.I):
            fails.append(f"summary: must say {out['high']['found']} of {out['high']['total']} high-severity issues found")
        if not out["flat"]:
            for slot in ("strongest", "weakest"):
                names = {out[slot], LABELS[out[slot]].lower(), RADAR_LABELS[out[slot]].lower()}
                if not any(x in summary.lower() for x in names):
                    fails.append(f"summary: must name the {slot} area from score ({LABELS[out[slot]]}); run score first")
    said = norm(" ".join(t["text"] for t in s.get("transcript", []) if t.get("speaker") == "candidate"))
    for k in AXES:
        if out["levels"][k] != "n/o" and k not in out["untouched"]:
            q = norm(s.get("prose", {}).get(k, {}).get("quote", ""))
            if not q:
                fails.append(f"prose {k}: a rated axis needs a verbatim quote")
            elif s.get("transcript") and q not in said:
                fails.append(f"prose {k}: quote is not verbatim from the candidate's turns")
    for slot in ("landed", "work_on"):
        txt = s.get("feedback_lines", {}).get(slot, "")
        if not txt:
            fails.append(f"feedback {slot}: missing")
        elif VERDICT_WORDS.search(txt):
            fails.append(f"feedback {slot}: verdict language")
    mc = s.get("model_comments", [])
    if len(mc) != 3 or any(m.get("issue") not in issues for m in mc):
        fails.append("model_comments: three, each about an issue in the key")
    if len(s.get("focus", [])) != 3:
        fails.append(f"focus: expected 3 items, got {len(s.get('focus', []))}")
    company = s.get("company", "")
    if company and any(company.lower() in x.lower() for x in s.get("focus", [])):
        fails.append("record: a focus point carries the company name")
    return fails


# ---------- rendering the report ----------

def e(x):
    return html.escape(str(x), quote=True)


def build(s):
    out = score(s)
    lv = out["levels"]
    t = re.sub(r"<!--.*?-->\n?", "", TEMPLATE.read_text(), flags=re.S)
    rows = ""
    for k in AXES:
        if lv[k] == "n/o":
            rows += f"<tr><td>{LABELS[k]}</td><td>not shown</td><td>-</td><td>-</td></tr>\n"
            continue
        if k in out["untouched"]:
            rows += f"<tr><td>{LABELS[k]}</td><td>{NAMES[lv[k]]}</td><td>not raised in the round</td><td>{e(s.get('prose', {}).get(k, {}).get('next', ''))}</td></tr>\n"
            continue
        p = s.get("prose", {}).get(k, {})
        quote = f'<blockquote>"{e(p["quote"])}"</blockquote>' if p.get("quote") else ""
        rows += (f"<tr><td>{LABELS[k]}</td><td>{NAMES[lv[k]]}</td><td>{quote}{e(p.get('why', ''))}</td>"
                 f"<td>{e(p.get('next', ''))}</td></tr>\n")
    status_txt = {"found": "found", "found_hinted": "found with a hint", "missed": "missed"}
    cov = "".join(f"<tr><td>{e(r['severity'])}</td><td>{e(r['category'])}</td><td>{e(r['file'])}:{r['lines'][0]}-{r['lines'][1]}</td>"
                  f"<td>{e(r['issue'])}</td><td>{status_txt[r['status']]}</td><td>{e(', '.join(r.get('tools', [])))}</td></tr>\n"
                  for r in sorted(out["coverage"], key=lambda r: (["high", "medium", "low"].index(r["severity"]), r["category"])))
    extras = "".join(f"<p>{e(x.get('text', ''))} ({e(x.get('category', ''))})</p>" for x in out["extras"]) or "<p>none</p>"
    fps = "".join(f"<p>{e(x.get('text', ''))}</p>" for x in out["false_positives"]) or "<p>none</p>"
    fps += ("<p><b>Taste, not a defect:</b></p>" + "".join(f"<p>{e(x.get('text', ''))}</p>" for x in out["taste"])) if out["taste"] else ""
    fb = s.get("feedback_lines", {})
    for slot in ("landed", "work_on"):
        if VERDICT_WORDS.search(fb.get(slot, "")):
            raise SystemExit(f"verdict language in the {slot} feedback")
    pr = load_pr(s["pr"])
    issues = {i["id"]: i for i in pr["issues"]}
    comments = "".join(f"<p><b>{e(issues[m['issue']]['file'])}:{issues[m['issue']]['lines'][0]}</b><br>{e(m.get('comment', ''))}</p>\n"
                       for m in s.get("model_comments", []) if m.get("issue") in issues) or "<p>none</p>"
    per = out["per_category"]
    by_issue = {i["id"]: i.get("tools", []) for i in pr["issues"]}
    subs = {
        "DATE": s["date"], "TITLE": e(pr["title"]), "LANGUAGE": pr["language"].upper(),
        "LENGTH": e(s.get("plan", {}).get("length", "full")), "HINTS": out["hints"],
        "COVERAGE_ROWS": cov,
        "TOOLING": "".join(f"<p>{e(x['tool'])}{' at ' + e(x['stage']) if x.get('stage') else ''}: " + (
                               f"catches {e(', '.join(x['matches']))}" if x["matches"] else
                               "no issue named; the key lists it for " + e(', '.join(i for i, r_ in by_issue.items() if x['tool'] in r_) or 'none of these')
                               if not x.get("issues") else
                               f"suggested for {e(', '.join(x['issues']))}, which it would not catch") + "</p>"
                           for x in out["tooling"]) or "<p>no tooling suggested</p>",
        "LEADERSHIP": e(f"you moved the round on {out['leadership']['you']} times, the interviewer "
                        f"{out['leadership']['interviewer']} times"),
        "COVERAGE_LINE": e("; ".join(f"{'Requirements (ticket vs code)' if a == 'understanding' else LABELS[a]} "
                                     f"{per[a]['found']:g} of {per[a]['total']}" for a in CAPPED)),
        "PRIORITISED": f"{out['high']['found']} of {out['high']['total']} high-severity found; your summary led with them: "
                       + ("yes" if out["prioritised"] else "no"),
        "EXTRAS": extras, "FALSE_POSITIVES": fps,
        "CANDIDATE_POINTS": out["candidate_points"],
        "STRONGEST": "even profile" if out["flat"] else LABELS.get(out["strongest"], "-"),
        "WEAKEST": "none stands out" if out["flat"] else LABELS.get(out["weakest"], "-"),
        "NOT_SHOWN": ", ".join(LABELS[k] for k in out["not_shown"]) or "none",
        "ROWS": rows,
        "LANDED_AXIS": LABELS.get(out["feedback"]["landed"], "-"), "LANDED": e(fb.get("landed", "")),
        "WORK_ON_AXIS": LABELS.get(out["feedback"]["work_on"], "-"), "WORK_ON": e(fb.get("work_on", "")),
        "MODEL_COMMENTS": comments,
        "FOCUS": "".join(f"<p>{i}. {e(x)}</p>" for i, x in enumerate(s.get("focus", []), 1)) or "<p>none</p>",
        "FILLERS_WITH_COUNTS": ", ".join(f'"{w}" x{n}' for w, n in out["fillers"].items()) or "none used three or more times",
        "SESSION_RECORD": e(out["record"]),
    }
    for i, k in enumerate(AXES, 1):
        subs[f"AXIS_{i}"] = RADAR_LABELS[k] + (" (n/o)" if lv[k] == "n/o" else "")
    for k, v in subs.items():
        t = t.replace("{{" + k + "}}", str(v))
    left = sorted(set(re.findall(r"\{\{[A-Z_0-9]+\}\}", t)))
    if left:
        raise SystemExit(f"unfilled placeholders: {left}")
    return t, out


# ---------- self-test ----------

def selftest():
    ids = bank()
    assert len(ids) == 6 and sum(i.startswith("java-") for i in ids) == 3, ids
    for pid in ids:
        pr = load_pr(pid)  # validates every key against its files
        page = render(pid)
        leaked = [i["id"] for i in pr["issues"] for f in ("issue", "why", "fix") if i[f] in page]
        assert pr["ticket"] and "<b>Ticket</b>" in page and any(c["category"] == "requirements" for c in pr["issues"]), pid
        assert not leaked, (pid, leaked)  # the rendered PR never carries answer-key text
        assert pr["title"] in page
    assert all(pick(seed=n).startswith("java-") for n in range(10))  # Java by default
    assert any(pick(language="any", seed=n).startswith("php-") for n in range(20))
    pid = pick(language="java", done=ids[:2], seed=1)
    assert pid.startswith("java-") and pid not in ids[:2]
    p = plan(ids[0], seed=1)
    assert len(p["pushbacks"]) == 3 and len(plan(ids[0], short=True, seed=1)["pushbacks"]) == 2
    pr = load_pr(ids[0])
    issues = pr["issues"]
    high = [i for i in issues if i["severity"] == "high"]
    low = [i for i in issues if i["severity"] != "high"]
    path = issues[0]["file"]
    found = [high[0]["id"], high[1]["id"], low[0]["id"]]
    transcript = [
        {"speaker": "interviewer", "kind": "intro", "text": "I'm the interviewer. Here's the PR. What would you like to know first?"},
        {"speaker": "candidate", "phase": "clarify", "text": "what volume does this handle basically basically basically"},
        {"speaker": "candidate", "phase": "review", "text": "this first part is wrong", "finds": [high[0]["id"]], "refs": [f"{path}:1"]},
        {"speaker": "author", "kind": "pushback", "pushback_kind": p["pushbacks"][0]["kind"], "target": high[0]["id"], "text": "It worked in my tests, though?"},
        {"speaker": "candidate", "phase": "review", "text": "can I get a hint"},
        {"speaker": "interviewer", "kind": "hint", "hint": [high[1]["id"], 1], "requested": True, "text": "Look at the inputs again."},
        {"speaker": "candidate", "phase": "review", "text": "and this is the second", "finds": [high[1]["id"], low[0]["id"]]},
        {"speaker": "author", "kind": "pushback", "pushback_kind": p["pushbacks"][1]["kind"], "target": low[0]["id"], "text": "Why does that matter?"},
        {"speaker": "author", "kind": "pushback", "pushback_kind": p["pushbacks"][2]["kind"], "target": high[1]["id"], "text": "Could I just catch the exception?"},
        {"speaker": "interviewer", "kind": "time_check", "text": "We're about two-thirds through. Anything left you want to cover?"},
        {"speaker": "interviewer", "kind": "tradeoffs_question", "text": "Which of these would you block the merge on?"},
        {"speaker": "interviewer", "kind": "tooling_question", "text": "How could tooling have caught these before review?"},
    ]
    s = {
        "date": "2026-12-09", "pr": ids[0], "plan": p, "company": "Acme Payments",
        "setup": "Code review round ready: 60 minutes.", "summary": "Strongest: bugs. Weakest: understanding. Type report.",
        "communication": "S",
        "contributions": [{"key": "understanding", "level": "D"}, {"key": "bugs", "level": "S"},
                          {"key": "security", "level": "E"}, {"key": "coaching", "level": "S", "also": "tradeoffs"}],
        "issues": {found[0]: "found", found[1]: "found_hinted", found[2]: "found"},
        "extras": [{"text": "naming of a helper", "category": "readability", "valid": True},
                   {"text": "claimed a leak that is not there", "category": "bug", "valid": False}],
        "summary_order": [found[0], found[1], found[2]],
        "prose": {k: {"quote": "this first part is wrong", "why": "w", "next": "n"} for k in AXES},
        "feedback_lines": {"landed": "You led with the worst issue.", "work_on": "Ask what correct means before reading."},
        "model_comments": [{"issue": i["id"], "comment": "c"} for i in issues[:3]],
        "focus": ["understanding: ask first", "tests: name the missing case", "coaching: explain why"],
        "transcript": transcript,
    }
    o = score(s)
    lv = o["levels"]
    hcat = {CATEGORY_AXIS[high[0]["category"]], CATEGORY_AXIS[high[1]["category"]]}
    for axis in CAPPED:
        c = o["per_category"][axis]
        if c["found"] == 0:
            assert lv[axis] == ("D" if axis == "understanding" else "N") or idx(lv[axis]) <= idx("D"), (axis, lv[axis])
        elif not c["all_high_found"]:
            assert idx(lv[axis]) <= idx("D"), (axis, lv[axis])
    assert o["prioritised"] and o["hints"] == 1 and len(o["extras"]) == 1 and len(o["false_positives"]) == 1
    assert "Acme" not in o["record"] and "coverage:" in o["record"]
    s["summary"] = (f"{o['high']['found']} of {o['high']['total']} high-severity issues found. Strongest: {LABELS[o['strongest']]}. "
                    f"Weakest: {LABELS[o['weakest']]}. Type report.")
    assert check(s) == [], check(s)
    bad = dict(s, transcript=[
        {"speaker": "interviewer", "kind": "hint", "hint": [high[0]["id"], 2], "text": "Great catch! Check the rounding?"},
        {"speaker": "author", "kind": "pushback", "target": low[-1]["id"], "text": "Why, and what would you do?"},
        {"speaker": "candidate", "phase": "review", "text": "line 9999", "refs": [f"{path}:9999"]}])
    f = " | ".join(check(bad))
    for expected in ("without a request", "praise", "already raised", "more than one question", "not a line", "pushback: the plan"):
        assert expected in f, (expected, f)
    assert any("company name" in x for x in check(dict(s, focus=["Acme Payments wants X", "a", "b"])))
    # Tooling: a suggestion counts when the key lists that tool for the issue it was suggested for.
    tool_issue = next(i for i in issues if i.get("tools"))
    good = score(dict(s, tooling=[{"tool": tool_issue["tools"][0], "issues": [tool_issue["id"]], "stage": "CI gate"}]))
    assert good["tooling"][0]["matches"] == [tool_issue["id"]]
    wrong_tool = next(t for t in sorted(TOOLS) if t not in tool_issue["tools"])
    assert score(dict(s, tooling=[{"tool": wrong_tool, "issues": [tool_issue["id"]]}]))["tooling"][0]["matches"] == []
    try:
        score(dict(s, tooling=[{"tool": "MagicLinter", "issues": []}]))
        raise AssertionError("unknown tools must fail")
    except SystemExit:
        pass
    # Leadership: the interviewer waits; silence and a prompt come before moving the round on.
    pushy = dict(s, transcript=s["transcript"] + [{"speaker": "interviewer", "kind": "transition", "text": "Let's look at tests."}])
    assert any("before a silence and a neutral prompt" in f for f in check(pushy))
    led = score(dict(s, transcript=s["transcript"] + [{"speaker": "interviewer", "kind": "transition", "text": "x"}]))
    assert idx(led["levels"]["communication"]) <= idx("D") and led["leadership"]["interviewer"] == 1
    assert any("tooling_question" in f for f in check(dict(s, transcript=[t for t in s["transcript"] if t.get("kind") != "tooling_question"])))
    # A silence straight into a prompt gives the candidate no turn: it does not license a move.
    rushed = dict(s, transcript=s["transcript"] + [
        {"speaker": "interviewer", "kind": "silence", "text": "..."},
        {"speaker": "interviewer", "kind": "prompt", "text": "Where next?"},
        {"speaker": "interviewer", "kind": "transition", "text": "Let's look at tests."}])
    assert any("neutral prompt" in f for f in check(rushed))
    patient = dict(s, transcript=s["transcript"] + [
        {"speaker": "interviewer", "kind": "silence", "text": "..."},
        {"speaker": "candidate", "phase": "review", "text": "hmm"},
        {"speaker": "interviewer", "kind": "prompt", "text": "Where next?"},
        {"speaker": "interviewer", "kind": "transition", "text": "Let's look at tests."},
        {"speaker": "interviewer", "kind": "transition", "text": "Now the docs."}])
    assert sum("neutral prompt" in f for f in check(patient)) == 1  # one silence and prompt, one move
    # A hint the candidate did not ask for counts as the interviewer moving the round.
    unasked = score(dict(s, transcript=s["transcript"] + [{"speaker": "interviewer", "kind": "hint", "hint": [high[0]["id"], 1], "text": "x"}]))
    assert unasked["leadership"]["interviewer"] == 1
    assert num(3) == "(?:3|three)" and norm("I\u2019d block it.") == "i'd block it"
    claimed = dict(s, transcript=s["transcript"] + [{"speaker": "interviewer", "kind": "hint", "hint": [high[1]["id"], 1], "requested": True, "text": "Look."}])
    assert any("requested" in f for f in check(claimed))
    # Fixes from the dry run.
    def one(turn):
        return check(dict(s, transcript=s["transcript"] + [turn]))
    assert not any("too long" in f or "more than one question" in f for f in one(
        {"speaker": "interviewer", "kind": "question", "text": "Okay, and what happens in SettlementCsvParser.java when lines.size() is zero?"}))
    assert not any("more than one question" in f for f in one(
        {"speaker": "interviewer", "kind": "answer", "text": "The signature is function find(?string $key): ?array. Does that help?"}))
    assert not any("verdict" in f for f in one(
        {"speaker": "interviewer", "kind": "answer", "text": "We reject rows with the wrong column count."}))
    assert any("already found" in f for f in one(
        {"speaker": "interviewer", "kind": "hint", "hint": [high[0]["id"], 1], "text": "Look again."}))
    fp = dict(s, extras=s["extras"] + [{"id": "fp1", "text": "x", "valid": False}],
              transcript=s["transcript"] + [{"speaker": "candidate", "phase": "review", "text": "y", "raises": ["fp1"]},
                                            {"speaker": "author", "kind": "pushback", "pushback_kind": "why", "target": "fp1", "text": "Why?"}])
    assert any("false positive" in f for f in check(fp))
    assert not score(s)["untouched"] or all(k in CAPPED for k in score(s)["untouched"])
    assert any("high-severity issues found" in f for f in check(dict(s, summary="Strongest: bugs. Weakest: understanding.")))
    for pid_ in ids:
        pr_ = load_pr(pid_)
        assert pr_["context"] and "Language:" not in pr_["description"] and pr_["context"] not in render(pid_)
    assert not score(dict(s, summary_order=[found[2], found[0], found[1]]))["prioritised"]
    page, _ = build(s)
    assert "{{" not in page and pr["title"] in page
    rows = re.findall(r"^\s*\|\s*\d\s*\|\s*\w+\s*\|((?:\s*\d+,\d+\s*\|){4})", TEMPLATE.read_text(), re.M)
    assert [[c.strip() for c in r.split("|") if c.strip()] for r in rows] == RADAR, "template radar table drifted"
    # The skill must unzip on claude.ai: no path more than 10 folders deep (counting the skill folder).
    deepest = max(len(p.relative_to(HERE.parent.parent).parts) - 1 for p in HERE.parent.rglob("*") if p.is_file())
    assert deepest <= 9, f"a path is {deepest} folders deep; claude.ai rejects more than 10"
    print("selftest ok")


def main(argv):
    cmds = ("pick", "plan", "render", "score", "check", "build", "selftest")
    if len(argv) < 2 or argv[1] not in cmds:
        print(__doc__)
        return 2

    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default

    seed = opt("--seed")
    if seed is not None and not seed.isdigit():
        raise SystemExit("--seed takes a non-negative integer")
    seed = int(seed) if seed else None
    if argv[1] == "selftest":
        selftest()
    elif argv[1] == "pick":
        done = [d.strip() for d in (opt("--done") or "").split(",") if d.strip()]
        print(pick(opt("--language", "java"), done, seed))
    elif argv[1] == "plan":
        print(json.dumps(plan(argv[2], "--short" in argv, seed), indent=2))
    elif argv[1] == "render":
        dest = Path(opt("-o", f"{argv[2]}.html"))
        dest.write_text(render(argv[2]))
        print(f"wrote {dest}")
    else:
        s = json.loads(Path(argv[2]).read_text())
        if argv[1] == "score":
            print(json.dumps(score(s), indent=2))
        elif argv[1] == "check":
            fails = check(s)
            print("\n".join(fails) or "all mechanical checks pass")
            return 1 if fails else 0
        else:
            dest = Path(opt("-o", f"code-review-{s['date']}.html"))
            page, out = build(s)
            dest.write_text(page)
            print(f"wrote {dest}\n\n{out['record']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
