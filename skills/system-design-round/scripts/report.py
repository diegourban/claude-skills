#!/usr/bin/env python3
"""system-design-round: the deterministic half of the round.

The model plays the two interviewers and rates each contribution (judgement). This script does what
is a fixed rule in references/rubric.md: picking a prompt, the session plan, coverage caps, levels,
picks, the radar, the session record, transcript checks, and the report.

Usage:
  report.py pick [--done id1,id2] [--seed N]          # print one prompt id
  report.py plan <prompt-id> [--short] [--seed N]     # deep-dive probes, curveball, budgets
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
BANK = REFS / "prompts.md"
TEMPLATE = REFS / "report-template.html"

LEVELS = ["N", "D", "S", "E"]
NAMES = {"N": "Novice", "D": "Developing", "S": "Skilled", "E": "Expert"}
AXES = ["requirements", "api_data", "architecture", "scalability", "reliability", "security",
        "observability", "tradeoffs", "communication"]
LABELS = {"requirements": "Requirements", "api_data": "API and data", "architecture": "Architecture",
          "scalability": "Scalability", "reliability": "Reliability", "security": "Security",
          "observability": "Observability", "tradeoffs": "Trade-offs", "communication": "Leadership and communication"}
RADAR_LABELS = dict(LABELS, api_data="API/data", communication="Leadership")
RADAR = [
    ["170,140", "170,110", "170,80", "170,50"],
    ["189,147", "209,124", "228,101", "247,78"],
    ["200,165", "229,160", "259,154", "288,149"],
    ["196,185", "222,200", "248,215", "274,230"],
    ["180,198", "191,226", "201,255", "211,283"],
    ["160,198", "149,226", "139,255", "129,283"],
    ["144,185", "118,200", "92,215", "66,230"],
    ["140,165", "111,160", "81,154", "52,149"],
    ["151,147", "131,124", "112,101", "93,78"],
]
OBSERVABILITY = ["logging", "metrics", "tracing", "alerting"]
SCALING = ["vertical-horizontal", "caching", "load-balancing", "replication", "partitioning"]
REQS = ["journeys", "estimate", "availability", "latency"]  # user journeys and business rules; numbers; targets
PRIORITY = ["wallet"]  # picked first until done once
GENERAL_PROBES = {
    "concurrency": "two requests touching the same <core entity> at the same moment: what happens, and what stops it going wrong",
    "failure": "the <most critical dependency> fails halfway through the main flow: what state is left behind, and how it recovers",
}
PHASES = ["clarify", "api", "hld", "deep", "observability", "evaluate", "questions"]
CURVEBALLS = {
    "online": ["a full outage of one region or availability zone", "ten times the usual traffic on a peak sales day",
               "a downstream provider that is down for an hour", "a storm of duplicate events from upstream",
               "the main database's primary fails over in the middle of the day"],
    "batch": ["the input for one day arrives twice, hours apart", "the job's input is ten times its usual size",
              "the job dies two-thirds of the way through", "an upstream correction arrives days after the run",
              "the database's primary fails over while the job is writing"],
}
BUDGETS = {"full": {"clarify": 6, "api": 5, "hld": 7, "deep": 12, "observability": 3, "evaluate": 3, "questions": 2},
           "short": {"clarify": 4, "api": 3, "hld": 5, "deep": 6, "observability": 2, "evaluate": 2, "questions": 1}}
STALL_TURNS = 4
FILLERS = ["basically", "actually", "literally", "you know", "i mean", "kind of", "sort of", "um", "uh", "erm"]
PRAISE = re.compile(r"\b(great (answer|design|point|idea)|excellent|perfect|spot on|nailed it|impressive|love (it|that))\b", re.I)
VERDICT_WORDS = re.compile(r"\b(you('ll| will)? (advance|be rejected|move forward|pass this|fail this)|move you forward|"
                           r"next round|(would|will|we'd) hire|hiring decision|verdict|you passed|you failed|your score)\b", re.I)
# A compound question; a bare ", and why?" tail is the technology probe and is allowed.
COMPOUND = re.compile(r"\b(what|how|why|who|which|when|where|do|does|did|is|are|can|could|would|should)\b[^?.!]*,"
                      r"\s+and (?:(?:what|how|who|which|when|where)\b[^?]*|why\b[^?]+)\?", re.I)
SENTENCE_END = re.compile(r"[.!?]+(?=\s|$)")
ABBREVIATIONS = re.compile(r"\b(e\.g|i\.e|etc|vs|approx)\.", re.I)
QUESTION_MARK = re.compile(r"\?(?=\s|$|[\"')\]])")
HINT_REQUEST = re.compile(r"\b(hint|nudge|i'?m stuck|i am stuck)\b", re.I)
HINT_DECLINED = re.compile(r"\b(no|don't|do not|without)( need)?( a| any)? (hint|nudge)s?\b", re.I)
NUMBER_WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
                "eleven", "twelve"]
CURLY = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"'})
OVERLAP = ["fail over", "fails over", "failover", "primary", "outage", "down for", "traffic", "tenfold", "ten times",
           "duplicate", "twice"]


def num(n):
    """A count as digits or as a spoken word."""
    return rf"(?:{n}|{NUMBER_WORDS[n]})" if n < len(NUMBER_WORDS) else str(n)


def norm(text):
    return re.sub(r"\s+", " ", text.translate(CURLY)).strip().lower().strip("\"'.")
STATUSES = ("covered", "covered_probe", "partial", "missed")


def idx(level):
    return LEVELS.index(level)


# ---------- the bank ----------

def bank():
    text = BANK.read_text()
    out = {}
    for m in re.finditer(r"^## ([a-z0-9-]+): .+?\n```json\n(.*?)```", text, re.M | re.S):
        p = json.loads(m.group(2))
        if p["id"] != m.group(1):
            raise SystemExit(f"prompt heading {m.group(1)} does not match its id {p['id']}")
        validate(p)
        out[p["id"]] = p
    return out


def validate(p):
    problems = []
    if len(p["hidden"]) < 3:
        problems.append("needs at least three hidden requirements")
    if not any(m["key"] for m in p["must_cover"]) or sum(m["key"] for m in p["must_cover"]) < 3:
        problems.append("needs at least three key must-cover items")
    for m in p["must_cover"]:
        if m["axis"] not in AXES or m["axis"] == "communication":
            problems.append(f"{m['id']}: unknown axis {m['axis']}")
    if set(p["probes"]) != {"Leslie", "Dennis"} or min(len(v) for v in p["probes"].values()) < 2:
        problems.append("probes need at least two angles for each of Leslie and Dennis")
    if not p["reference"]["mermaid"].startswith("flowchart"):
        problems.append("reference mermaid must be a flowchart")
    ids = [h["id"] for h in p["hidden"]] + [m["id"] for m in p["must_cover"]]
    if len(ids) != len(set(ids)):
        problems.append("duplicate ids")
    if problems:
        raise SystemExit(f"prompt {p['id']}: " + "; ".join(problems))


def pick(done=(), seed=None):
    ids = sorted(bank())
    for pid in PRIORITY:
        if pid in ids and pid not in done:
            return pid
    pool = [i for i in ids if i not in done] or ids
    return random.Random(seed).choice(pool)


def plan(pid, short=False, seed=None):
    if seed is None:
        seed = random.SystemRandom().randrange(1_000_000)
    rng = random.Random(seed)
    p = bank().get(pid) or sys.exit(f"unknown prompt {pid!r}")
    first = rng.choice(["Leslie", "Dennis"])
    second = "Dennis" if first == "Leslie" else "Leslie"
    # Every round probes concurrency (Leslie) and failure modes (Dennis); full rounds add one prompt-specific probe.
    picked = [{"by": "Leslie", "topic": "concurrency", "angle": GENERAL_PROBES["concurrency"]},
              {"by": "Dennis", "topic": "failure", "angle": GENERAL_PROBES["failure"]}]
    picked.sort(key=lambda q: q["by"] != first)
    if not short:
        who = rng.choice(["Leslie", "Dennis"])
        picked.append({"by": who, "topic": "prompt", "angle": rng.choice(p["probes"][who])})
    probes = [dict(q, n=i) for i, q in enumerate(picked, 1)]
    # The curveball never repeats a scenario a probe already covers.
    probe_text = " ".join(q["angle"] for q in probes).lower()
    pool = CURVEBALLS[p.get("kind", "online")] + p.get("curveballs", [])
    fresh = [c for c in pool if not any(w in c.lower() and w in probe_text for w in OVERLAP)]
    curveball = rng.choice(fresh or pool)
    length = "short" if short else "full"
    return {"seed": seed, "prompt": pid, "length": length, "deep_dive_opens": first, "probes": probes,
            "curveball": curveball, "curveball_by": "Leslie" if first == "Dennis" else "Dennis",
            "budgets": BUDGETS[length]}


# ---------- scoring ----------

def as_list(x):
    return [] if x is None else ([x] if isinstance(x, str) else list(x))


def effective(c):
    return "N" if c.get("flag") == "damaging" else c["level"]


def assign(cs):
    if not cs:
        return "n/o"
    effs = [effective(c) for c in cs]
    best = max(range(len(effs)), key=lambda i: idx(effs[i]))
    level = effs[best]
    if any(c.get("flag") == "damaging" for c in cs):
        level = min(level, "D", key=idx)
    topic = cs[best].get("topic")
    if topic is not None:
        for c, e in zip(cs[best + 1:], effs[best + 1:]):
            if c.get("topic") == topic and idx(e) < idx(level):
                return LEVELS[max(0, idx(level) - 1)]
    return level


def status_map(given, ids, what):
    unknown = set(given) - set(ids)
    if unknown:
        raise SystemExit(f"{what}: unknown ids {sorted(unknown)}")
    out = {}
    for i in ids:
        st = given.get(i, "missed")
        if st not in STATUSES:
            raise SystemExit(f"{what} {i}: status must be one of {', '.join(STATUSES)}")
        out[i] = st
    return out


def points(statuses):
    return sum(1 if v == "covered" else 0.5 if v in ("covered_probe", "partial") else 0 for v in statuses)


def also_levels(c):
    """`also` adds axes: a string or list repeats the level; a dict gives each axis its own level."""
    a = c.get("also", [])
    if isinstance(a, dict):
        return dict(a)
    return {k: c["level"] for k in ([a] if isinstance(a, str) else a)}


def score(s):
    p = bank().get(s["prompt"])
    if p is None:
        raise SystemExit(f"unknown prompt {s['prompt']!r}")
    by_key = {}
    for c in s.get("contributions", []):
        for k, lvl in [(c["key"], c.get("level"))] + list(also_levels(c).items()):
            if lvl not in LEVELS:
                raise SystemExit(f"contribution level must be one of N, D, S, E, got {lvl!r}")
            if k not in AXES or k == "communication":
                raise SystemExit(f"contribution key must be one of {AXES[:-1]}, got {k!r}")
            by_key.setdefault(k, []).append(dict(c, level=lvl))
    if s.get("communication", "n/o") not in set(LEVELS) | {"n/o"}:
        raise SystemExit("communication must be N, D, S, E or n/o")
    levels = {k: assign(by_key.get(k, [])) for k in AXES[:-1]}
    levels["communication"] = s.get("communication", "n/o")

    turns = s.get("transcript", [])
    hidden_ids = [h["id"] for h in p["hidden"]]
    revealed = [h for h in hidden_ids if any(h in as_list(t.get("reveals")) for t in turns)]
    reqs = status_map(s.get("requirements_checklist", {}), REQS, "requirements_checklist")
    must = status_map(s.get("must_cover", {}), [m["id"] for m in p["must_cover"]], "must_cover")
    obs = status_map(s.get("observability", {}), OBSERVABILITY, "observability")
    scal = status_map(s.get("scaling", {}), SCALING, "scaling")
    tech = s.get("technology", [])
    for t in tech:
        if t.get("status") not in ("generic", "named", "named_reason"):
            raise SystemExit(f"technology {t.get('component')!r}: status must be generic, named or named_reason")

    caps = {}

    def cap(axis, to, why):
        base = levels[axis] if levels[axis] != "n/o" else "N"
        new = min(base, to, key=idx)
        if new != levels[axis]:  # only note a cap that changed something
            caps.setdefault(axis, why)
        levels[axis] = new

    if not revealed:
        cap("requirements", "N", "no hidden requirement uncovered")
    elif len(revealed) * 2 < len(hidden_ids):
        cap("requirements", "D", "fewer than half the hidden requirements uncovered")
    for axis in AXES[:-1]:
        items = [m for m in p["must_cover"] if m["axis"] == axis]
        if not items:
            continue
        if points(must[m["id"]] for m in items) == 0:
            cap(axis, "N", "no must-cover item covered")
        elif any(m["key"] and must[m["id"]] != "covered" for m in items):
            cap(axis, "D", "a key item missed, partial or covered only after a probe")
    covered_obs = sum(v == "covered" for v in obs.values())
    if points(obs.values()) == 0:
        cap("observability", "N", "none of logging, metrics, tracing, alerting")
    elif covered_obs < 4:
        cap("observability", "D", f"{covered_obs} of the observability four covered unprompted")
    if points(scal.values()) < 3:
        cap("scalability", "D", "fewer than three of the scaling five")
    if tech and sum(t["status"] == "named_reason" for t in tech) * 2 < len(tech):
        cap("tradeoffs", "D", "fewer than half the components named with a reason")
    if points(reqs.values()) < 2:
        cap("requirements", "D", "estimates, availability and latency targets mostly unsettled")

    led = sum(1 for t in turns if t.get("speaker") == "candidate" and t.get("drives"))
    pushed = sum(1 for t in turns if t.get("kind") == "transition")
    if led + pushed and pushed * 2 > led + pushed:
        cap("communication", "D", "the interviewers moved the round on more often than you did")
    if s.get("simple_first") not in (None, "covered", "partial", "missed"):
        raise SystemExit("simple_first must be covered, partial or missed")
    if s.get("simple_first", "missed") != "covered":
        cap("architecture", "D", "no simple, workable design before scaling")

    shown = [k for k in AXES if levels[k] != "n/o"]
    flat = len(shown) > 1 and len({levels[k] for k in shown}) == 1
    landed = min(shown, key=lambda k: (-idx(levels[k]), AXES.index(k))) if shown else None
    rest = [k for k in shown if k != landed]
    work_on = min(rest, key=lambda k: (idx(levels[k]), AXES.index(k))) if rest else landed
    key_items = [m["id"] for m in p["must_cover"] if m["key"]]
    out = {
        "prompt": p["id"], "title": p["title"], "levels": levels, "flat": flat, "caps": caps,
        "strongest": None if flat else landed, "weakest": None if flat else work_on,
        "feedback": {"landed": landed, "work_on": work_on},
        "hidden": {"revealed": revealed, "total": len(hidden_ids)},
        "must_cover": must, "key_covered": sum(must[i] == "covered" for i in key_items), "key_total": len(key_items),
        "observability": obs, "scaling": scal, "technology": tech, "requirements_checklist": reqs,
        "leadership": {"you": led, "interviewers": pushed}, "simple_first": s.get("simple_first", "missed"),
        "hints": sum(1 for t in turns if t.get("kind") == "hint"),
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
    focus = " ".join(f"{i}) {f}" for i, f in enumerate(s.get("focus", []), 1))
    obs_n = points(out["observability"].values())
    scal_n = points(out["scaling"].values())
    return "\n".join([
        "system-design-round record v1",
        f"date: {s['date']} | prompt: {out['prompt']} | length: {s.get('plan', {}).get('length', 'full')} | "
        f"hints: {out['hints']} | mode: {s.get('mode', '-')}",
        "levels: " + " ".join(f"{k}={out['levels'][k]}" for k in AXES),
        f"led transitions: {out['leadership']['you']}/{out['leadership']['you'] + out['leadership']['interviewers']} | "
        f"simple first: {out['simple_first']}",
        f"coverage: hidden={len(out['hidden']['revealed'])}/{out['hidden']['total']} key={out['key_covered']}/{out['key_total']} "
        f"observability={obs_n:g}/4 scaling={scal_n:g}/5 requirements-checklist={points(out['requirements_checklist'].values()):g}/4",
        f"focus: {focus}",
    ])


# ---------- checks ----------

def check(s):
    fails = []
    try:
        out = score(s)
        p = bank()[s["prompt"]]
    except SystemExit as err:
        return [f"score: {err}"]
    turns = s.get("transcript", [])
    first_turn = {}
    unlocked, asked_hint, stalled = set(), False, 0
    generic_seen, probed = set(), set()
    probes_done, curveball_done, phases, time_checked = set(), False, [], False
    silenced = prompted = answered_silence = False
    interviewer_moves = 0
    for n, t in enumerate(turns, 1):
        sp, text, kind = t.get("speaker"), t.get("text", ""), t.get("kind", "question")
        ph = t.get("phase")
        if ph and ph not in PHASES:
            fails.append(f"turn {n}: unknown phase {ph!r}")
        elif ph and (not phases or phases[-1] != ph):
            phases.append(ph)
        if sp == "candidate":
            unlocked |= set(as_list(t.get("unlocks")))
            asked_hint = asked_hint or bool(HINT_REQUEST.search(text) and not HINT_DECLINED.search(text))
            if silenced:
                answered_silence = True
            stalled = 0 if t.get("progress", True) else stalled + 1
            if t.get("progress", True):
                silenced = prompted = False
            generic_seen |= set(t.get("generic", []))
            continue
        if sp not in ("Leslie", "Dennis"):
            fails.append(f"turn {n}: unknown speaker {sp!r}")
            continue
        if kind == "silence":  # a deliberate pause: the candidate should lead
            silenced, answered_silence = True, False
            continue
        if kind == "prompt" and silenced and answered_silence:  # the candidate had a turn after the silence
            prompted = True
        if kind == "transition":
            interviewer_moves += 1
            if not (silenced and prompted):
                fails.append(f"turn {n}: the interviewer moved the round on before a silence and a neutral prompt")
            silenced = prompted = False
        if sp not in first_turn:
            first_turn[sp] = n
            if not re.match(re.escape(sp) + r" here, [^.?]{3,40}\.", text):
                fails.append(f"turn {n}: {sp}'s first turn needs a role tag ('{sp} here, <role>.')")
        elif not text.startswith(f"{sp} here."):
            fails.append(f"turn {n}: does not start with '{sp} here.'")
        if len([x for x in SENTENCE_END.split(ABBREVIATIONS.sub("", text)) if x.strip()]) > (5 if kind in ("intro", "answer", "curveball") else 3):
            fails.append(f"turn {n}: turn too long")
        if len(QUESTION_MARK.findall(text)) > 1 or COMPOUND.search(text):
            fails.append(f"turn {n}: more than one question in a turn")
        if PRAISE.search(text) or VERDICT_WORDS.search(text):
            fails.append(f"turn {n}: praise or a verdict in character")
        for h in as_list(t.get("reveals")):
            if h not in unlocked:
                fails.append(f"turn {n}: reveals {h!r} before a question reached it")
        if kind == "hint":
            if not (asked_hint or (stalled >= STALL_TURNS and silenced and prompted)):
                fails.append(f"turn {n}: hint without a request, or before {STALL_TURNS} stalled turns, a silence and a prompt")
            if not asked_hint:
                silenced = prompted = False
            asked_hint, stalled = False, 0
        if kind == "tech_probe":
            c = t.get("component")
            if c in probed:
                fails.append(f"turn {n}: {c!r} was already probed once")
            probed.add(c)
        if kind == "probe":
            probes_done.add(t.get("probe"))
        if kind == "curveball":
            curveball_done = True
        if kind == "time_check":
            time_checked = True
    time_checked = time_checked or any("time_check" in as_list(t.get("volunteers")) for t in turns)
    pl = s.get("plan", {})
    if turns:
        missing = [q["n"] for q in pl.get("probes", []) if q["n"] not in probes_done]
        if missing:
            fails.append(f"planned deep-dive probes {missing} never asked (kind: probe, probe: <n>)")
        if pl.get("curveball") and not curveball_done:
            fails.append("the planned curveball never came up (kind: curveball)")
        for c in sorted(generic_seen - probed):
            fails.append(f"technology: {c!r} was named generically and never probed (kind: tech_probe)")
        need = [x for x in PHASES if not (x == "evaluate" and pl.get("length") == "short")]
        got = [x for x in phases if x in need]
        if [x for x in need if x in got] != list(dict.fromkeys(got)):
            fails.append(f"phases out of order: {list(dict.fromkeys(phases))}")
        for x in ("clarify", "api", "hld", "deep", "observability", "questions"):
            if x not in phases:
                fails.append(f"phase {x!r} never happened")
        if not time_checked:
            fails.append("no time check in character (kind: time_check)")
        mode = s.get("mode")
        cps = {c.get("phase") for c in s.get("checkpoints", [])}
        if mode not in ("screenshots", "voice"):
            fails.append("mode: must be screenshots or voice")
        elif mode == "screenshots" and not {"hld", "final"} <= cps:
            fails.append("checkpoints: screenshots mode needs one after the high-level design and one at the end")
        if not s.get("candidate_mermaid"):
            fails.append("candidate_mermaid: the final design is needed for the report in both modes")
    if not s.get("setup"):
        fails.append("setup: the setup line is not recorded")
    summary = s.get("summary", "")
    if turns and not summary:
        fails.append("summary: the spoken summary is not recorded")
    elif summary:
        if VERDICT_WORDS.search(summary):
            fails.append("summary: carries a verdict")
        if not re.search(rf"\b{num(out['key_covered'])} (of|out of) {num(out['key_total'])}\b", summary, re.I):
            fails.append(f"summary: must say {out['key_covered']} of {out['key_total']} key items covered")
        if not out["flat"]:
            for slot in ("strongest", "weakest"):
                names = {out[slot], LABELS[out[slot]].lower(), RADAR_LABELS[out[slot]].lower()}
                if not any(x in summary.lower() for x in names):
                    fails.append(f"summary: must name the {slot} axis from score ({LABELS[out[slot]]}); run score first")
    notes = s.get("notes", {})
    if not notes.get("strengths") and not notes.get("concerns"):
        fails.append("notes: the interviewers' notes are empty")
    for line in notes.get("strengths", []) + [c.get("concern", "") for c in notes.get("concerns", [])] + notes.get("open", []):
        if VERDICT_WORDS.search(line):
            fails.append(f"notes: verdict language in {line!r}")
    said = norm(" ".join(t["text"] for t in turns if t.get("speaker") == "candidate"))
    contributed = {k for c in s.get("contributions", []) for k in [c["key"], *also_levels(c)]} | {"communication"}
    for k in AXES:
        if out["levels"][k] != "n/o" and k in contributed:
            q = norm(s.get("prose", {}).get(k, {}).get("quote", ""))
            if not q:
                fails.append(f"prose {k}: a rated axis needs a verbatim quote")
            elif turns and q not in said:
                fails.append(f"prose {k}: quote is not verbatim from the candidate's turns")
    for slot in ("landed", "work_on"):
        txt = s.get("feedback_lines", {}).get(slot, "")
        if not txt:
            fails.append(f"feedback {slot}: missing")
        elif VERDICT_WORDS.search(txt):
            fails.append(f"feedback {slot}: verdict language")
    if len(s.get("additions", [])) != 3:
        fails.append("additions: three things a strong answer would have added")
    if len(s.get("focus", [])) != 3:
        fails.append(f"focus: expected 3 items, got {len(s.get('focus', []))}")
    company = s.get("company", "")
    if company and any(company.lower() in x.lower() for x in s.get("focus", [])):
        fails.append("record: a focus point carries the company name")
    return fails


# ---------- rendering ----------

def e(x):
    return html.escape(str(x), quote=True)


def build(s):
    out = score(s)
    p = bank()[s["prompt"]]
    lv = out["levels"]
    t = re.sub(r"<!--.*?-->\n?", "", TEMPLATE.read_text(), flags=re.S)
    contributed = {k for c in s.get("contributions", []) for k in [c["key"], *also_levels(c)]} | {"communication"}
    rows = ""
    for k in AXES:
        cap_note = f" <i>(capped: {e(out['caps'][k])})</i>" if k in out["caps"] else ""
        if lv[k] == "n/o":
            rows += f"<tr><td>{LABELS[k]}</td><td>not shown</td><td>-</td><td>-</td></tr>\n"
            continue
        pr = s.get("prose", {}).get(k, {})
        ev = (f'<blockquote>"{e(pr["quote"])}"</blockquote>{e(pr.get("why", ""))}' if k in contributed and pr.get("quote")
              else "not raised in the round")
        rows += f"<tr><td>{LABELS[k]}</td><td>{NAMES[lv[k]]}{cap_note}</td><td>{ev}</td><td>{e(pr.get('next', ''))}</td></tr>\n"
    label = {"covered": "covered", "covered_probe": "covered after a probe", "partial": "partly covered", "missed": "missed"}
    hidden = "".join(f"<tr><td>{e(h['text'])}</td><td>{'uncovered' if h['id'] in out['hidden']['revealed'] else 'never asked'}</td></tr>\n"
                     for h in p["hidden"])
    must = "".join(f"<tr><td>{e(m['text'])}{' <b>(key)</b>' if m['key'] else ''}</td><td>{LABELS[m['axis']]}</td>"
                   f"<td>{label[out['must_cover'][m['id']]]}</td></tr>\n" for m in p["must_cover"])
    obs = ", ".join(f"{k}: {label[v]}" for k, v in out["observability"].items())
    scal = ", ".join(f"{k}: {label[v]}" for k, v in out["scaling"].items())
    tlabel = {"generic": "generic", "named": "named, no reason", "named_reason": "named with a reason"}
    tech = "".join(f"<tr><td>{e(x.get('component', ''))}</td><td>{e(x.get('choice', '-'))}</td><td>{tlabel[x['status']]}</td></tr>\n"
                   for x in out["technology"]) or "<tr><td colspan=3>none recorded</td></tr>"
    notes = s.get("notes", {})
    notes_html = "".join(f"<p><b>Strength:</b> {e(x)}</p>" for x in notes.get("strengths", []))
    notes_html += "".join(f"<p><b>Concern:</b> {e(c['concern'])} ({'addressed' if c.get('addressed') else 'not addressed'})</p>"
                          for c in notes.get("concerns", []))
    notes_html += "".join(f"<p><b>Open:</b> {e(x)}</p>" for x in notes.get("open", []))
    fb = s.get("feedback_lines", {})
    for slot in ("landed", "work_on"):
        if VERDICT_WORDS.search(fb.get(slot, "")):
            raise SystemExit(f"verdict language in the {slot} feedback")
    subs = {
        "DATE": s["date"], "TITLE": e(p["title"]), "LENGTH": e(s.get("plan", {}).get("length", "full")),
        "HINTS": out["hints"], "CURVEBALL": e(s.get("plan", {}).get("curveball", "-")),
        "NOTES": notes_html or "<p>none</p>",
        "COVERAGE_LINE": e(f"{len(out['hidden']['revealed'])} of {out['hidden']['total']} hidden requirements uncovered; "
                           f"{out['key_covered']} of {out['key_total']} key items covered"),
        "HIDDEN_ROWS": hidden, "MUST_ROWS": must, "OBSERVABILITY": e(obs), "SCALING": e(scal), "TECH_ROWS": tech,
        "REQS": e(", ".join(f"{k}: {label[v]}" for k, v in out["requirements_checklist"].items())),
        "LEADERSHIP": e(f"you moved the round on {out['leadership']['you']} times, the interviewers "
                        f"{out['leadership']['interviewers']} times; simple design first: {label[out['simple_first']]}"),
        "SIMPLE": e(p["reference"].get("simple", "-")),
        "CANDIDATE_POINTS": out["candidate_points"],
        "STRONGEST": "even profile" if out["flat"] else LABELS.get(out["strongest"], "-"),
        "WEAKEST": "none stands out" if out["flat"] else LABELS.get(out["weakest"], "-"),
        "NOT_SHOWN": ", ".join(LABELS[k] for k in out["not_shown"]) or "none",
        "ROWS": rows,
        "LANDED_AXIS": LABELS.get(out["feedback"]["landed"], "-"), "LANDED": e(fb.get("landed", "")),
        "WORK_ON_AXIS": LABELS.get(out["feedback"]["work_on"], "-"), "WORK_ON": e(fb.get("work_on", "")),
        "CANDIDATE_MERMAID": e(s.get("candidate_mermaid") or "flowchart LR\n  A[No diagram recorded]"),
        "REFERENCE_MERMAID": e(p["reference"]["mermaid"]),
        "CHECKPOINTS": "".join(f"<li>{e(c.get('phase', ''))}: {e(c.get('what', ''))}</li>" for c in s.get("checkpoints", []))
                       or "<li>voice mode: no screenshots</li>",
        "REFERENCE_COMPONENTS": "".join(f"<li>{e(c)}</li>" for c in p["reference"]["components"]),
        "PITFALLS": "".join(f"<li>{e(c)}</li>" for c in p["pitfalls"]),
        "ADDITIONS": "".join(f"<li>{e(x)}</li>" for x in s.get("additions", [])) or "<li>none</li>",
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
    b = bank()
    assert len(b) == 9 and "wallet" in b, sorted(b)
    assert pick(seed=1) == "wallet"  # the priority prompt comes first
    others = [i for i in sorted(b) if i != "wallet"]
    assert pick(done=["wallet"] + others[:7], seed=1) == others[7]
    assert all(b[i]["reference"].get("simple") for i in b)
    plans = [plan("webhook-delivery", seed=n) for n in range(6)]
    assert len({json.dumps([q["angle"] for q in pl["probes"]]) for pl in plans}) > 1
    for pl in plans:
        assert len(pl["probes"]) == 3 and pl["probes"][0]["by"] == pl["deep_dive_opens"]
        assert {q["topic"] for q in pl["probes"]} == {"concurrency", "failure", "prompt"}
    assert {q["topic"] for q in plan("webhook-delivery", short=True, seed=1)["probes"]} == {"concurrency", "failure"}
    pid = "idempotent-payments-api"
    pl = plan(pid, seed=2)
    p = b[pid]
    keys = [m["id"] for m in p["must_cover"] if m["key"]]
    turns = [
        {"speaker": "Leslie", "kind": "intro", "phase": "clarify", "text": "Leslie here, staff engineer. Design a payments API with safe retries. Where would you like to start?"},
        {"speaker": "candidate", "phase": "clarify", "text": "what load are we talking about basically basically basically", "unlocks": ["volume"]},
        {"speaker": "Dennis", "kind": "answer", "phase": "clarify", "reveals": "volume", "text": "Dennis here, platform team. About 4,000 a second at peak."},
        {"speaker": "candidate", "phase": "api", "drives": True, "text": "POST payments with an Idempotency-Key header"},
        {"speaker": "candidate", "phase": "hld", "text": "a service and a queue in front of the card network", "generic": ["queue"]},
        {"speaker": "Dennis", "kind": "tech_probe", "component": "queue", "phase": "hld", "text": "Dennis here. Which queue would you pick there?"},
        {"speaker": "candidate", "phase": "hld", "text": "SQS because we do not need ordering"},
    ]
    for q in pl["probes"]:
        turns.append({"speaker": q["by"], "kind": "probe", "probe": q["n"], "phase": "deep", "text": f"{q['by']} here. What about it?"})
        turns.append({"speaker": "candidate", "phase": "deep", "text": "a unique constraint on merchant and key"})
    turns += [{"speaker": "Leslie", "kind": "curveball", "phase": "deep", "text": "Leslie here. A client bug now sends everything three times. What changes?"},
              {"speaker": "Dennis", "kind": "time_check", "phase": "deep", "text": "Dennis here. We have about fifteen minutes left. Shall we look at operations?"},
              {"speaker": "candidate", "phase": "observability", "text": "structured logs with request ids and alerts on SLO burn"},
              {"speaker": "Dennis", "kind": "question", "phase": "evaluate", "text": "Dennis here. What would you change first?"},
              {"speaker": "candidate", "phase": "evaluate", "drives": True, "text": "the multi-region story is weak"},
              {"speaker": "Leslie", "kind": "question", "phase": "questions", "text": "Leslie here. What would you like to ask us?"}]
    s = {
        "date": "2026-12-09", "prompt": pid, "plan": pl, "company": "Acme Pay",
        "setup": "System design round ready: about 75 minutes.",
        "communication": "S",
        "contributions": [{"key": "requirements", "level": "S"}, {"key": "api_data", "level": "S"},
                          {"key": "reliability", "level": "E"}, {"key": "tradeoffs", "level": "S"},
                          {"key": "observability", "level": "S"}, {"key": "scalability", "level": "S"}],
        "must_cover": {keys[0]: "covered", keys[1]: "covered", keys[2]: "covered_probe"},
        "observability": {"logging": "covered", "metrics": "covered", "tracing": "missed", "alerting": "covered"},
        "scaling": {"vertical-horizontal": "covered", "caching": "missed", "load-balancing": "covered", "replication": "covered_probe"},
        "technology": [{"component": "queue", "choice": "SQS", "status": "named_reason"},
                       {"component": "database", "choice": "PostgreSQL", "status": "named"}],
        "mode": "screenshots", "simple_first": "covered",
        "requirements_checklist": {"journeys": "covered", "estimate": "covered", "availability": "covered", "latency": "partial"},
        "checkpoints": [{"phase": "hld", "what": "boxes"}, {"phase": "final", "what": "boxes plus store"}],
        "candidate_mermaid": "flowchart LR\n  A[API] --> Q[[SQS]]", "notes": {"strengths": ["clear key scoping"], "concerns": [{"concern": "multi-region", "addressed": False}]},
        "prose": {k: {"quote": "a unique constraint on merchant and key", "why": "w", "next": "n"} for k in AXES},
        "feedback_lines": {"landed": "Your constraint answer was exact.", "work_on": "Ask about regions earlier."},
        "additions": ["a", "b", "c"], "focus": ["observability: add tracing", "scalability: caching", "requirements: ask regions"],
        "transcript": turns,
    }
    o = score(s)
    lv = o["levels"]
    assert o["hidden"]["revealed"] == ["volume"] and lv["requirements"] == "D"  # 1 of 4 uncovered
    assert lv["observability"] == "D" and "observability" in o["caps"]  # 3 of 4
    assert lv["reliability"] == "E" or o["must_cover"][keys[2]] != "covered"  # caps only where key items sit
    assert lv["tradeoffs"] == "S"  # 1 of 2 named with a reason is not fewer than half
    assert o["key_covered"] == 2 and o["key_total"] == len(keys)
    assert "Acme" not in o["record"] and "observability=3/4" in o["record"]
    s["summary"] = (f"{o['key_covered']} of {o['key_total']} key items covered. Strongest: {LABELS[o['strongest']]}. "
                    f"Weakest: {LABELS[o['weakest']]}. Type report.")
    assert check(s) == [], check(s)
    bad = dict(s, transcript=[
        {"speaker": "Leslie", "kind": "hint", "phase": "clarify", "reveals": "clients", "text": "Leslie here. Great answer! What do clients send, and what do they retry?"},
        {"speaker": "candidate", "phase": "hld", "text": "a cache", "generic": ["cache"]}], checkpoints=[])
    f = " | ".join(check(bad))
    for expected in ("role tag", "praise", "more than one question", "before a question reached", "hint without",
                     "never asked", "curveball", "never probed", "checkpoints", "never happened"):
        assert expected in f, (expected, f)
    assert any("company name" in x for x in check(dict(s, focus=["Acme Pay wants X", "a", "b"])))
    # Fixes from the dry run.
    def extra(turn):
        return check(dict(s, transcript=s["transcript"] + [turn]))
    assert not any("more than one question" in f for f in extra(
        {"speaker": "Dennis", "kind": "tech_probe", "component": "scheduler", "phase": "deep", "text": "Dennis here. Which scheduler, and why?"}))
    assert not any("too long" in f for f in extra(
        {"speaker": "Leslie", "kind": "answer", "phase": "deep", "text": "Leslie here. Some stores, e.g. DynamoDB, are regional. Others are global. That matters. Go on."}))
    two = dict(s, transcript=[dict(turns[1], unlocks=["volume", "clients"]),
                              dict(turns[2], reveals=["volume", "clients"])] + turns[3:])
    assert score(two)["hidden"]["revealed"] == ["volume", "clients"]
    split = score(dict(s, contributions=[{"key": "reliability", "level": "E", "also": {"security": "S"}}]))
    assert split["levels"]["security"] in ("S", "D", "N") and split["levels"]["security"] != "E"
    assert any("security" in f and "quote" in f for f in check(dict(s, contributions=[{"key": "reliability", "level": "E", "also": {"security": "S"}}], prose={})))
    probed_scaling = score(dict(s, scaling={"vertical-horizontal": "covered", "caching": "covered_probe", "load-balancing": "covered_probe", "replication": "covered_probe"}))
    assert "scalability" in probed_scaling["caps"] or idx(probed_scaling["levels"]["scalability"]) <= idx("D")
    assert any("voice mode" in f or "candidate_mermaid" in f for f in check(dict(s, mode="voice", candidate_mermaid="")))
    assert any("checkpoints" in f for f in check(dict(s, checkpoints=[])))
    assert all(pl_["curveball"] in CURVEBALLS["batch"] + b["reconciliation"].get("curveballs", [])
               for pl_ in [plan("reconciliation", seed=n) for n in range(10)])
    assert score(dict(s, must_cover={keys[0]: "partial"}))["must_cover"][keys[0]] == "partial"
    # Leadership: the interviewers wait; silence, then a neutral prompt, before moving the round or hinting.
    stall = [{"speaker": "candidate", "phase": "deep", "text": "hmm", "progress": False}] * 4
    pushy = dict(s, transcript=s["transcript"] + [{"speaker": "Leslie", "kind": "transition", "phase": "observability", "text": "Leslie here. Let's talk operations?"}])
    assert any("before a silence and a neutral prompt" in f for f in check(pushy))
    patient = dict(s, transcript=s["transcript"] + stall + [
        {"speaker": "Dennis", "kind": "silence", "phase": "deep", "text": "..."},
        {"speaker": "candidate", "phase": "deep", "text": "I'm not sure", "progress": False},
        {"speaker": "Dennis", "kind": "prompt", "phase": "deep", "text": "Dennis here. Where would you like to go next?"},
        {"speaker": "Dennis", "kind": "hint", "phase": "deep", "text": "Dennis here. What happens when the store is slow?"}])
    assert not any("hint without" in f or "neutral prompt" in f for f in check(patient))
    # Silence straight into a prompt gives the candidate no turn: it does not license a move.
    rushed = dict(s, transcript=s["transcript"] + [
        {"speaker": "Leslie", "kind": "silence", "phase": "deep", "text": "..."},
        {"speaker": "Leslie", "kind": "prompt", "phase": "deep", "text": "Leslie here. Where next?"},
        {"speaker": "Leslie", "kind": "transition", "phase": "observability", "text": "Leslie here. Operations?"}])
    assert any("neutral prompt" in f for f in check(rushed))
    # One silence and prompt license one move, not two.
    twice = dict(s, transcript=s["transcript"] + [
        {"speaker": "Leslie", "kind": "silence", "phase": "deep", "text": "..."},
        {"speaker": "candidate", "phase": "deep", "text": "hmm", "progress": False},
        {"speaker": "Leslie", "kind": "prompt", "phase": "deep", "text": "Leslie here. Where next?"},
        {"speaker": "Leslie", "kind": "transition", "phase": "observability", "text": "Leslie here. Operations?"},
        {"speaker": "Leslie", "kind": "transition", "phase": "evaluate", "text": "Leslie here. Weak spots?"}])
    assert sum("neutral prompt" in f for f in check(twice)) == 1
    # Spoken numbers and curly apostrophes.
    assert num(3) == "(?:3|three)" and norm("I\u2019d lock it.") == "i'd lock it"
    assert not HINT_REQUEST.search("x") and HINT_DECLINED.search("I don't need a hint")
    # The curveball never repeats a probe's scenario.
    for sd in range(300):
        pl = plan("wallet", seed=sd)
        txt = " ".join(q["angle"] for q in pl["probes"]).lower()
        assert not any(w in pl["curveball"].lower() and w in txt for w in OVERLAP), (sd, pl["curveball"])
        assert pl["curveball_by"] in ("Leslie", "Dennis")
    led_by_them = score(dict(s, transcript=[dict(t, drives=False) for t in s["transcript"]] + [
        {"speaker": "Leslie", "kind": "transition", "phase": "deep", "text": "x"}]))
    assert idx(led_by_them["levels"]["communication"]) <= idx("D") and led_by_them["leadership"]["interviewers"] == 1
    assert idx(score(dict(s, simple_first="missed"))["levels"]["architecture"]) <= idx("D")
    assert any("key items covered" in x for x in check(dict(s, summary="Strongest: x. Weakest: y.")))
    low = score(dict(s, technology=[{"component": "q", "status": "generic"}, {"component": "db", "status": "named"},
                                    {"component": "c", "status": "named_reason"}]))
    assert idx(low["levels"]["tradeoffs"]) <= idx("D")
    page, _ = build(s)
    assert "{{" not in page and "mermaid" in page and p["title"] in page
    rows = re.findall(r"^\s*\|\s*\d\s*\|\s*\w+\s*\|((?:\s*\d+,\d+\s*\|){4})", TEMPLATE.read_text(), re.M)
    assert [[c.strip() for c in r.split("|") if c.strip()] for r in rows] == RADAR, "template radar table drifted"
    deepest = max(len(x.relative_to(HERE.parent.parent).parts) - 1 for x in HERE.parent.rglob("*") if x.is_file())
    assert deepest <= 9, f"a path is {deepest} folders deep; claude.ai rejects more than 10"
    print("selftest ok")


def main(argv):
    cmds = ("pick", "plan", "score", "check", "build", "selftest")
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
        print(pick([d.strip() for d in (opt("--done") or "").split(",") if d.strip()], seed))
    elif argv[1] == "plan":
        print(json.dumps(plan(argv[2], "--short" in argv, seed), indent=2))
    else:
        s = json.loads(Path(argv[2]).read_text())
        if argv[1] == "score":
            print(json.dumps(score(s), indent=2))
        elif argv[1] == "check":
            fails = check(s)
            print("\n".join(fails) or "all mechanical checks pass")
            return 1 if fails else 0
        else:
            dest = Path(opt("-o", f"system-design-{s['date']}.html"))
            page, out = build(s)
            dest.write_text(page)
            print(f"wrote {dest}\n\n{out['record']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
