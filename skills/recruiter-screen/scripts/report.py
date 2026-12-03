#!/usr/bin/env python3
"""recruiter-screen: the deterministic half of the call.

The model plays the recruiter and rates each answer (judgement). This script does what is a fixed
rule in references/rubric.md: the session plan, levels, pitch timing, the salary facts, feedback
picks, radar points, filler counts, the session record, transcript checks, and the report.

Usage:
  report.py plan [--asked "tag1, tag2"] [--exclude id1,id2] [--english] [--seed N]  # style, order, curveballs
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
TEMPLATE = REFS / "report-template.html"
POOLS = REFS / "pools.json"

LEVELS = ["N", "D", "S", "E"]
NAMES = {"N": "Novice", "D": "Developing", "S": "Skilled", "E": "Expert"}
AXES = ["pitch", "motivation", "fit", "logistics", "salary", "questions", "rapport"]
LABELS = {"pitch": "Pitch", "motivation": "Motivation", "fit": "Fit evidence", "logistics": "Logistics",
          "salary": "Salary handling", "questions": "Your questions", "rapport": "Rapport and communication"}
RADAR_LABELS = {"pitch": "Pitch", "motivation": "Motivation", "fit": "Fit", "logistics": "Logistics",
                "salary": "Salary", "questions": "Questions", "rapport": "Rapport"}
RADAR = [
    ["170,140", "170,110", "170,80", "170,50"],
    ["193,151", "217,133", "240,114", "264,95"],
    ["199,177", "228,183", "258,190", "287,197"],
    ["183,197", "196,224", "209,251", "222,278"],
    ["157,197", "144,224", "131,251", "118,278"],
    ["141,177", "112,183", "82,190", "53,197"],
    ["147,151", "123,133", "100,114", "76,95"],
]
MIDDLE = ["pitch", "motivation", "fit", "logistics", "salary"]
SECTIONS = ["opening"] + MIDDLE + ["questions"]
WPM = 140
FILLERS = ["basically", "actually", "literally", "you know", "i mean", "kind of", "sort of", "um", "uh", "erm"]
PRAISE = re.compile(r"\b(great answer|excellent|perfect answer|well done|spot on|impressive|love that answer)\b", re.I)
# Judging the candidate is banned everywhere; a factual description of the process is allowed at the close.
JUDGE_WORDS = re.compile(r"\b(advance you|move you forward|put you (through|forward)|you('ll| will) (go|move) (on|through|forward)|"
                         r"you passed|you failed|hire you|reject(ed)?|you('re| are) (a )?(strong|good) fit)\b", re.I)
VERDICT_WORDS = re.compile(r"\b(advance|reject(ed)?|next round|move (you )?forward|hire|hiring decision|verdict|"
                           r"you passed|you failed|your score)\b", re.I)
COMPOUND = re.compile(r",\s+and (what|how|why|who|which|when|where)\b[^?]*\?", re.I)
SENTENCE_END = re.compile(r"(?<!\d)[.!?]+(?!\d)")


def idx(level):
    return LEVELS.index(level)


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


# ---------- plan ----------

def plan(asked=(), english=False, seed=None, exclude=()):
    if seed is None:
        seed = random.SystemRandom().randrange(1_000_000)
    rng = random.Random(seed)
    pools = json.loads(POOLS.read_text())
    asked = set(asked)
    cbs = pools["curveballs"]
    pool = [c for c in cbs if (c != "english" or english) and c not in exclude]
    rng.shuffle(pool)
    pool.sort(key=lambda c: (c != "english", f"curveball:{c}" in asked))  # english first if asked for, then unseen
    curveballs, used = [], set()
    while pool and len(curveballs) < 2:  # two curveballs, in different sections where possible
        c = next((x for x in pool if set(cbs[x]["sections"]) - used), pool[0])
        pool.remove(c)
        options = [x for x in cbs[c]["sections"] if x not in used] or cbs[c]["sections"]
        curveballs.append({"id": c, "angle": cbs[c]["angle"], "section": rng.choice(options)})
        used.add(curveballs[-1]["section"])
    styles = sorted(pools["styles"])
    style = rng.choice([x for x in styles if f"style:{x}" not in asked] or styles)
    # The pitch comes first; the rest in any order. A rushed recruiter may run a knock-out check
    # (logistics or salary) before the pitch.
    rest = [x for x in MIDDLE if x != "pitch"]
    rng.shuffle(rest)
    middle = ["pitch"] + rest
    if style == "rushed" and rng.random() < 0.5:
        knockout = rng.choice(["logistics", "salary"])
        middle = [knockout] + [x for x in middle if x != knockout]
    return {
        "seed": seed, "style": style, "style_note": pools["styles"][style],
        "recruiter_name": rng.choice(pools["recruiter_names"]),
        "order": ["opening"] + middle + ["questions"],
        "curveballs": curveballs,
        "angles": {k: rng.choice(v) for k, v in pools["question_angles"].items()},
        "planned_tags": [f"style:{style}"] + [f"curveball:{c['id']}" for c in curveballs],
    }


# ---------- scoring ----------

def effective(a):
    return "N" if a.get("flag") == "damaging" else a["level"]


def assign(answers):
    if not answers:
        return "n/o"
    effs = [effective(a) for a in answers]
    best = max(range(len(effs)), key=lambda i: idx(effs[i]))
    level = effs[best]
    if any(a.get("flag") == "damaging" for a in answers):  # a damaging answer is not erased by a later good one
        level = min(level, "D", key=idx)
    topic = answers[best].get("topic")
    if topic is not None:
        for a, e in zip(answers[best + 1:], effs[best + 1:]):
            if a.get("topic") == topic and idx(e) < idx(level):
                return LEVELS[max(0, idx(level) - 1)]
    return level


def money(v, currency):
    return f"{v:,.0f} {currency}"


def score(s):
    by_key = {}
    for a in s.get("answers", []):
        if a.get("level") not in LEVELS:
            raise SystemExit(f"answer level must be one of N, D, S, E, got {a.get('level')!r}")
        keys = [a["key"]] + ([a["also"]] if isinstance(a.get("also"), str) else list(a.get("also", [])))
        for k in keys:
            if k not in AXES or k == "rapport":
                raise SystemExit(f"answer key must be one of {AXES[:-1]}, got {k!r}")
            by_key.setdefault(k, []).append(a)
    levels = {k: assign(by_key.get(k, [])) for k in AXES[:-1]}
    if s.get("rapport", "n/o") not in set(LEVELS) | {"n/o"}:
        raise SystemExit(f"rapport must be N, D, S, E or n/o, got {s['rapport']!r}")
    levels["rapport"] = s.get("rapport", "n/o")
    shown = [k for k in AXES if levels[k] != "n/o"]
    flat = len(shown) > 1 and len({levels[k] for k in shown}) == 1
    landed = min(shown, key=lambda k: (-idx(levels[k]), AXES.index(k))) if shown else None
    rest = [k for k in shown if k != landed]
    work_on = min(rest, key=lambda k: (idx(levels[k]), AXES.index(k))) if rest else landed

    # Pitch timing from the candidate's first answer in the pitch section.
    turns = s.get("transcript", [])
    pitch_turns = [t for t in turns if t.get("speaker") == "candidate" and t.get("section") == "pitch"]
    pitch_turn = max(pitch_turns, key=lambda t: len(t["text"].split())) if pitch_turns else None
    words = len(pitch_turn["text"].split()) if pitch_turn else 0
    secs = round(words / WPM * 60) if words else None
    if secs is None:
        pitch_line = "no pitch recorded"
    else:
        verdict = "short; aim for about two minutes" if secs < 45 else (
            "long; aim for about two minutes" if secs > 150 else "within the two-minute range")
        pitch_line = f"about {secs} seconds ({words} words at {WPM} words a minute), {verdict}"

    # Salary facts: what was said against the hidden band.
    h = s.get("hidden", {})
    lo, hi = h.get("band", [None, None])
    cur = h.get("currency", "EUR")
    said = s.get("said_salary", {"kind": "none"})
    kind = said.get("kind", "none")
    need = {"number": ["value"], "range": ["low", "high"], "position": ["where"], "deflected": [], "none": []}
    if kind not in need or any(said.get(f) is None for f in need[kind]):
        raise SystemExit(f"said_salary: kind must be one of {sorted(need)} with fields {need.get(kind, '?')}")
    band_txt = f"their band was {money(lo, cur)} to {money(hi, cur)}" if lo is not None else "no band recorded"
    shared = any(t.get("reveals") == "band" for t in turns)
    if kind in ("number", "range"):
        low = said.get("low", said.get("value"))
        high = said.get("high", low)
        named = money(low, cur) if low == high else f"{money(low, cur)} to {money(high, cur)}"
        if hi is not None and low > hi:
            pos = "above their whole band, a red flag for them"
        elif lo is not None and high < lo:
            pos = "below their whole band, leaving room on the table"
        elif lo is not None and low < lo + (hi - lo) / 2:
            pos = "in the lower half of their band"
        else:
            pos = "in the upper half of their band"
        salary_line = f"You said {named}: {pos}; {band_txt}."
    elif kind == "position":
        salary_line = f"You positioned yourself {said['where']} rather than naming a figure; {band_txt}."
    elif kind == "deflected":
        salary_line = f"You did not name a figure; {band_txt}."
    else:
        salary_line = f"Salary did not come up; {band_txt}."
    salary_line += " The recruiter shared the band." if shared else " The band was not shared."

    must = h.get("must_haves", [])
    covered = [m for m in must if m in s.get("must_haves_covered", [])]
    hm_found = any(t.get("reveals") == "hm_priority" for t in turns)
    out = {
        "levels": levels, "flat": flat,
        "strongest": None if flat else landed, "weakest": None if flat else work_on,
        "feedback": {"landed": landed, "work_on": work_on},
        "pitch": {"words": words, "seconds": secs, "line": pitch_line},
        "salary_line": salary_line, "band_shared": shared,
        "must_haves": {"covered": covered, "all": must}, "hm_priority_found": hm_found,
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
    p = s.get("plan", {})
    focus = " ".join(f"{i}) {f}" for i, f in enumerate(s.get("focus", []), 1))
    secs = out["pitch"]["seconds"]
    # No company name and no salary figures in the record.
    return "\n".join([
        "recruiter-screen record v1",
        f"date: {s['date']} | style: {p.get('style', '-')} | job description: {'yes' if s.get('has_jd') else 'no'} | "
        f"curveballs: {', '.join(c['id'] for c in p.get('curveballs', [])) or '-'}",
        "levels: " + " ".join(f"{k}={out['levels'][k]}" for k in AXES),
        f"pitch: {'~' + str(secs) + 's' if secs else '-'} | band shared: {'yes' if out['band_shared'] else 'no'} | "
        f"must-haves: {len(out['must_haves']['covered'])}/{len(out['must_haves']['all'])} | "
        f"hiring manager priority found: {'yes' if out['hm_priority_found'] else 'no'}",
        f"focus: {focus}",
        "asked: " + ", ".join(s.get("asked", [])),
    ])


# ---------- checks ----------

def money_forms(v):
    k = v / 1000
    return {f"{v:,.0f}", f"{v:,.0f}".replace(",", "."), f"{v:.0f}", f"{k:g}k", f"{k:g} k", f"{k:g} thousand"}


def said_figures(s):
    ss = s.get("said_salary", {})
    return {v for v in (ss.get("value"), ss.get("low"), ss.get("high")) if isinstance(v, (int, float))}


def check(s):
    fails = []
    try:
        out = score(s)
    except SystemExit as err:
        return [f"score: {err}"]
    turns = s.get("transcript", [])
    rec = [t for t in turns if t.get("speaker") == "recruiter"]
    if rec and rec[0].get("section") != "opening":
        fails.append("the call must open with the recruiter's introduction and role pitch")
    if rec and rec[-1].get("section") != "questions":
        fails.append("the call must end with the candidate's questions to the recruiter")
    if turns and not any(t.get("section") == "questions" for t in turns):
        fails.append("no questions section: the candidate never got to ask theirs")
    if len(rec) > 20:
        fails.append(f"{len(rec)} recruiter turns; the budget is 20")
    lo, hi = s.get("hidden", {}).get("band", [None, None])
    # Edges the candidate already said aloud are theirs to hear back, not a leak.
    band_forms = set().union(*(money_forms(v) for v in (lo, hi) if v is not None and v not in said_figures(s)))
    unlocked = set()
    for n, t in enumerate(turns, 1):
        sp, text = t.get("speaker"), t.get("text", "")
        if sp == "candidate":
            if t.get("unlocks"):
                unlocked.add(t["unlocks"])
            continue
        if sp != "recruiter":
            fails.append(f"turn {n}: unknown speaker {sp!r}")
            continue
        if len([x for x in SENTENCE_END.split(text) if x.strip()]) > (5 if t.get("section") == "opening" else 3):
            fails.append(f"turn {n}: recruiter turn too long")
        if text.count("?") > 1 or COMPOUND.search(text):
            fails.append(f"turn {n}: more than one question in a turn")
        judged = JUDGE_WORDS.search(text) or (t.get("section") != "questions" and VERDICT_WORDS.search(text))
        if PRAISE.search(text) or judged:
            fails.append(f"turn {n}: praise, feedback or a verdict in character")
        if "band" not in unlocked and any(re.search(r"(?<![\d,.])" + re.escape(f) + r"(?!\d|[,.]\d)", text, re.I)
                                          for f in band_forms):
            fails.append(f"turn {n}: the recruiter states the band before the candidate earned it")
        for key in ("band", "hm_priority"):
            if t.get("reveals") == key and key not in unlocked:
                fails.append(f"turn {n}: reveals {key} before a candidate move unlocked it")
    pl = s.get("plan")
    if pl:
        seen = [t.get("section") for t in rec if t.get("section") in MIDDLE]
        firsts = list(dict.fromkeys(seen))
        if firsts and firsts != [x for x in pl["order"] if x in firsts]:
            fails.append(f"sections ran {firsts}, plan order is {[x for x in pl['order'] if x in MIDDLE]}")
        cb_tags = {t.get("curveball") for t in rec if t.get("curveball")}
        for c in pl.get("curveballs", []):
            if c["id"] not in cb_tags:
                fails.append(f"curveball {c['id']!r} from the plan never came up (tag the turn with curveball)")
    if not s.get("setup"):
        fails.append("setup: the setup line is not recorded")
    summary = s.get("summary", "")
    if turns and not summary:
        fails.append("summary: the spoken summary is not recorded")
    elif VERDICT_WORDS.search(summary):
        fails.append("summary: carries a verdict")
    elif not out["flat"]:
        for slot in ("strongest", "weakest"):
            names = {out[slot], LABELS[out[slot]].lower(), RADAR_LABELS[out[slot]].lower()}
            if not any(n in summary.lower() for n in names):
                fails.append(f"summary: must name the {slot} area from score ({LABELS[out[slot]]}); run score first")
    leaks = {f.lower() for v in said_figures(s) | set(s.get("hidden", {}).get("band", [])) if v for f in money_forms(v)}
    company = s.get("hidden", {}).get("company", "")
    for item in s.get("focus", []) + s.get("asked", []):
        low = item.lower()
        if any(re.search(r"(?<![\d,.])" + re.escape(f) + r"(?!\d|[,.]\d)", low) for f in leaks) or (company and company.lower() in low):
            fails.append(f"record: {item!r} carries a figure or the company name")
    notes = s.get("notes", {})
    for line in notes.get("strengths", []) + [c.get("concern", "") for c in notes.get("concerns", [])] + notes.get("open", []):
        if VERDICT_WORDS.search(line):
            fails.append(f"notes: verdict language in {line!r}")
    if not notes.get("concerns") and not notes.get("strengths"):
        fails.append("notes: the recruiter's notes are empty")
    said = re.sub(r"\s+", " ", " ".join(t["text"] for t in turns if t.get("speaker") == "candidate")).lower()
    for k in AXES:
        if out["levels"][k] != "n/o":
            q = re.sub(r"\s+", " ", s.get("prose", {}).get(k, {}).get("quote", "")).strip().lower().strip("\"'.")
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
    reps = s.get("replays", [])
    if not 2 <= len(reps) <= 3 or not any(r.get("section") == "pitch" for r in reps):
        fails.append("replays: two or three, one of them the pitch")
    for rp in reps:
        if rp.get("section") == "pitch" and not 180 <= len(rp.get("stronger", "").split()) <= 300:
            fails.append(f"replays: the pitch replay has {len(rp.get('stronger', '').split())} words; "
                         f"write 180 to 300 (about 75 to 130 seconds spoken)")
    if len(s.get("focus", [])) != 3:
        fails.append(f"focus: expected 3 items, got {len(s.get('focus', []))}")
    if turns and not s.get("asked"):
        fails.append("asked: record the plan's tags that actually came up")
    return fails


# ---------- rendering ----------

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
        p = s.get("prose", {}).get(k, {})
        quote = f'<blockquote>"{e(p["quote"])}"</blockquote>' if p.get("quote") else ""
        rows += (f"<tr><td>{LABELS[k]}</td><td>{NAMES[lv[k]]}</td><td>{quote}{e(p.get('why', ''))}</td>"
                 f"<td>{e(p.get('next', ''))}</td></tr>\n")
    notes = s.get("notes", {})
    notes_html = "".join(f"<p><b>Strength:</b> {e(x)}</p>" for x in notes.get("strengths", []))
    notes_html += "".join(f"<p><b>Concern:</b> {e(c['concern'])} ({'addressed' if c.get('addressed') else 'not addressed'})</p>"
                          for c in notes.get("concerns", []))
    notes_html += "".join(f"<p><b>Open:</b> {e(x)}</p>" for x in notes.get("open", []))
    fb = s.get("feedback_lines", {})
    for slot in ("landed", "work_on"):
        if VERDICT_WORDS.search(fb.get(slot, "")):
            raise SystemExit(f"verdict language in the {slot} feedback")
    mh = out["must_haves"]
    pl = s.get("plan", {})
    h = s.get("hidden", {})
    subs = {
        "DATE": s["date"], "ROLE": e(s.get("role", "the role")), "STYLE": e(pl.get("style", "-")),
        "CURVEBALLS": e(", ".join(c["id"] for c in pl.get("curveballs", [])) or "none"),
        "NOTES": notes_html or "<p>none</p>",
        "CANDIDATE_POINTS": out["candidate_points"],
        "STRONGEST": "even profile" if out["flat"] else LABELS.get(out["strongest"], "-"),
        "WEAKEST": "none stands out" if out["flat"] else LABELS.get(out["weakest"], "-"),
        "NOT_SHOWN": ", ".join(LABELS[k] for k in out["not_shown"]) or "none",
        "SALARY_LINE": e(out["salary_line"]), "PITCH_LINE": e(out["pitch"]["line"]),
        "MUST_HAVES": e(f"{len(mh['covered'])} of {len(mh['all'])}" + (
            " (" + "; ".join(m + (" — covered" if m in mh["covered"] else " — not covered") for m in mh["all"]) + ")"
            if mh["all"] else "")),
        "HM_PRIORITY": e((h.get("hm_priority", "-") + (" — you found it" if out["hm_priority_found"] else " — not found"))),
        "ROWS": rows,
        "LANDED_AXIS": LABELS.get(out["feedback"]["landed"], "-"), "LANDED": e(fb.get("landed", "")),
        "WORK_ON_AXIS": LABELS.get(out["feedback"]["work_on"], "-"), "WORK_ON": e(fb.get("work_on", "")),
        "REPLAYS": "".join(f"<p><i>{e(r.get('moment', ''))}</i><br>You said: \"{e(r.get('said', ''))}\"<br>"
                           f"Stronger: \"{e(r.get('stronger', ''))}\"</p>\n" for r in s.get("replays", [])) or "<p>none</p>",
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
    plans = [plan(seed=n) for n in (1, 2, 3)]
    assert len({tuple(p["order"]) for p in plans}) == 3
    for p in plans:
        assert p["order"][0] == "opening" and p["order"][-1] == "questions" and sorted(p["order"][1:-1]) == sorted(MIDDLE)
        assert len(p["curveballs"]) == 2 and all(c["id"] != "english" for c in p["curveballs"])
    for n in range(200):
        p = plan(seed=n)
        first = p["order"][1]
        assert first == "pitch" or (p["style"] == "rushed" and first in ("logistics", "salary")
                                    and p["order"][2] == "pitch"), (n, p["style"], p["order"])
    assert any(plan(seed=n)["order"][1] != "pitch" for n in range(200))  # the knock-out happens sometimes
    assert "english" in [c["id"] for c in plan(english=True, seed=4)["curveballs"]]
    avoid = plan(asked=[f"curveball:{c}" for c in ("gap", "short-tenures", "long-tenure", "overqualified")], seed=5)
    assert not {c["id"] for c in avoid["curveballs"]} & {"gap", "short-tenures", "long-tenure", "overqualified"}
    pitch_words = " ".join(["word"] * 400) + " basically basically basically"
    p = plan(seed=1)
    order = [x for x in p["order"] if x in MIDDLE]
    turns = [{"speaker": "recruiter", "section": "opening", "text": "Hi, I'm Anna, I recruit for the platform team. The role is a senior backend job. Shall we start?"}]
    for sec in order:
        tag = {"curveball": p["curveballs"][0]["id"]} if sec == order[0] else (
            {"curveball": p["curveballs"][1]["id"]} if sec == order[1] else {})
        turns.append(dict({"speaker": "recruiter", "section": sec, "text": f"Tell me about {sec}?"}, **tag))
        text = pitch_words if sec == "pitch" else f"my answer on {sec} with a concrete example"
        cand = {"speaker": "candidate", "section": sec, "text": text}
        if sec == "salary":
            cand["unlocks"] = "band"
        turns.append(cand)
        if sec == "salary":
            turns.append({"speaker": "recruiter", "section": "salary", "text": "The band is 70k to 85k.", "reveals": "band"})
    turns += [{"speaker": "recruiter", "section": "questions", "text": "What would you like to ask me?"},
              {"speaker": "candidate", "section": "questions", "text": "what does the hiring manager need most", "unlocks": "hm_priority"},
              {"speaker": "recruiter", "section": "questions", "text": "Someone who can lead the migration.", "reveals": "hm_priority"},
              {"speaker": "recruiter", "section": "questions", "text": "Next is a technical interview with the team, then a final round."}]
    s = {
        "date": "2026-12-03", "has_jd": True, "role": "Senior backend engineer", "plan": p,
        "setup": "Recruiter call ready: about 15 to 20 minutes.", "summary": "Strongest: your questions. Weakest: pitch, about two minutes fifty. Type report.",
        "hidden": {"band": [70000, 85000], "currency": "EUR", "must_haves": ["Kafka", "on-call"], "hm_priority": "lead the migration"},
        "rapport": "S",
        "answers": [{"key": "pitch", "level": "D"}, {"key": "fit", "level": "S", "also": "motivation"},
                    {"key": "logistics", "level": "S"}, {"key": "salary", "level": "D"}, {"key": "questions", "level": "E"}],
        "said_salary": {"kind": "range", "low": 78000, "high": 82000},
        "must_haves_covered": ["Kafka"],
        "notes": {"strengths": ["clear Kafka example"], "concerns": [{"concern": "notice period", "addressed": True}], "open": []},
        "prose": {k: {"quote": f"my answer on {'fit' if k in ('fit', 'motivation') else k}" if k not in ("pitch", "questions", "rapport")
                       else ("word word word" if k in ("pitch", "rapport") else "what does the hiring manager need most"),
                      "why": "w", "next": "n"} for k in AXES},
        "feedback_lines": {"landed": "Your question found the real need.", "work_on": "Cut the pitch to two minutes."},
        "replays": [{"section": "pitch", "moment": "pitch", "said": "a", "stronger": " ".join(["fact"] * 220)}, {"section": "salary", "moment": "m", "said": "c", "stronger": "d"}],
        "focus": ["pitch: two minutes", "salary: ask the band first", "fit: name the on-call gap"],
        "asked": p["planned_tags"], "transcript": turns,
    }
    o = score(s)
    lv = o["levels"]
    assert [lv[k] for k in AXES] == ["D", "S", "S", "S", "D", "E", "S"], lv
    assert o["feedback"] == {"landed": "questions", "work_on": "pitch"}
    assert o["pitch"]["seconds"] == round(403 / WPM * 60) and "long" in o["pitch"]["line"], o["pitch"]
    assert "in the upper half of their band" in o["salary_line"] and "shared the band" in o["salary_line"], o["salary_line"]
    assert o["must_haves"]["covered"] == ["Kafka"] and o["hm_priority_found"] and o["fillers"] == {"basically": 3}
    assert "78" not in o["record"] and "70" not in o["record"] and "must-haves: 1/2" in o["record"]
    assert check(s) == [], check(s)
    # Fixes from the dry run.
    assert all(c["section"] in json.loads(POOLS.read_text())["curveballs"][c["id"]]["sections"]
               for n in range(40) for c in plan(seed=n)["curveballs"])
    assert all(len({c["section"] for c in plan(seed=n)["curveballs"]}) == 2 for n in range(200))
    assert "gap" not in [c["id"] for c in plan(seed=1, exclude=["gap"])["curveballs"]]
    dmg = score(dict(s, answers=s["answers"] + [{"key": "motivation", "level": "N", "flag": "damaging"}]))
    assert dmg["levels"]["motivation"] == "D"
    echo = dict(s, said_salary={"kind": "number", "value": 85000}, transcript=[turns[0], {"speaker": "recruiter", "section": order[0], "text": "Got it, 85k noted. Notice period?"}] + turns[1:])
    assert not any("band before" in f for f in check(echo))
    for leak in ("Our range goes up to 85K.", "We go to €85.000 max."):
        t2 = dict(s, transcript=[turns[0], {"speaker": "recruiter", "section": order[0], "text": leak}] + turns[1:])
        assert any("band before" in f for f in check(t2)), leak
    assert any("carries a figure" in f for f in check(dict(s, focus=["salary: you said 78k", "a", "b"])))
    assert any("company name" in f for f in check(dict(s, hidden=dict(s["hidden"], company="Harbourline"),
                                                         focus=["fit: Harbourline wants Kafka", "a", "b"])))
    assert any("run score first" in f for f in check(dict(s, summary="Strongest: fit. Weakest: logistics.")))
    assert any("pitch replay" in f for f in check(dict(s, replays=[{"section": "pitch", "stronger": "short"}, s["replays"][1]])))
    try:
        score(dict(s, said_salary={"kind": "number"}))
        raise AssertionError("said_salary without a value must fail")
    except SystemExit:
        pass
    assert "positioned yourself in the upper half" in score(dict(s, said_salary={"kind": "position", "where": "in the upper half"}))["salary_line"]
    judge = dict(s, transcript=turns + [{"speaker": "recruiter", "section": "questions", "text": "I'll put you through to the next round."}])
    assert any("verdict in character" in f for f in check(judge))
    early = dict(s, transcript=[turns[0], {"speaker": "recruiter", "section": order[0], "text": "Our band tops out at 85k. Expectations?"}] + turns[1:])
    assert any("band before" in f for f in check(early))
    bad = dict(s, summary="You will advance to the next round.", transcript=[
        {"speaker": "recruiter", "section": "pitch", "text": "Great answer, excellent! Why leave, and what do you want?"}])
    f = " | ".join(check(bad))
    for expected in ("open with the recruiter", "more than one question", "praise", "summary", "questions section"):
        assert expected in f, (expected, f)
    low = score(dict(s, said_salary={"kind": "number", "value": 60000}))
    assert "below their whole band" in low["salary_line"]
    high = score(dict(s, said_salary={"kind": "number", "value": 95000}))
    assert "above their whole band" in high["salary_line"]
    page, _ = build(s)
    assert "{{" not in page and "lead the migration" in page and "Concern:" in page
    rows = re.findall(r"^\s*\|\s*\d\s*\|\s*\w+\s*\|((?:\s*\d+,\d+\s*\|){4})", TEMPLATE.read_text(), re.M)
    assert [[c.strip() for c in r.split("|") if c.strip()] for r in rows] == RADAR, "template radar table drifted"
    print("selftest ok")


def main(argv):
    if len(argv) < 2 or argv[1] not in ("plan", "score", "check", "build", "selftest"):
        print(__doc__)
        return 2
    if argv[1] == "selftest":
        selftest()
        return 0
    if argv[1] == "plan":
        seed = argv[argv.index("--seed") + 1] if "--seed" in argv else None
        if seed is not None and not seed.isdigit():
            raise SystemExit("--seed takes a non-negative integer")
        def tags(name):
            return [t.strip() for t in argv[argv.index(name) + 1].split(",") if t.strip()] if name in argv else []
        print(json.dumps(plan(tags("--asked"), "--english" in argv, int(seed) if seed else None, tags("--exclude")), indent=2))
        return 0
    s = json.loads(Path(argv[2]).read_text())
    if argv[1] == "score":
        print(json.dumps(score(s), indent=2))
    elif argv[1] == "check":
        fails = check(s)
        print("\n".join(fails) or "all mechanical checks pass")
        return 1 if fails else 0
    else:
        dest = Path(argv[argv.index("-o") + 1]) if "-o" in argv else Path(f"recruiter-call-{s['date']}.html")
        page, out = build(s)
        dest.write_text(page)
        print(f"wrote {dest}\n\n{out['record']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
