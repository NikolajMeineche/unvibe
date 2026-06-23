#!/usr/bin/env python3
"""Deterministic renderer: state.json + journal.jsonl -> dashboard.html.

The /unvibe skill runs this after every session. It costs ZERO model tokens —
all presentation lives here, so the model only touches the compact JSON store.

Usage: python3 render_dashboard.py
Env overrides (for previews/tests):
  UNVIBE_DATA   data dir (default ~/.claude/unvibe)
  UNVIBE_OUT    output html path (default <UNVIBE_DATA>/dashboard.html)
"""
import json, os, html, datetime

DATA = os.environ.get("UNVIBE_DATA", os.path.join(os.path.expanduser("~"), ".claude", "unvibe"))
STATE = os.path.join(DATA, "state.json")
JOURNAL = os.path.join(DATA, "journal.jsonl")
OUT = os.environ.get("UNVIBE_OUT", os.path.join(DATA, "dashboard.html"))

DOMAINS = {
    "frontend": "Frontend", "backend": "Backend", "database": "Database",
    "ai-ml": "AI / ML", "testing": "Testing", "infra-devops": "Infra & DevOps",
    "architecture": "Architecture", "language-tooling": "Languages & Tooling",
    "career-soft": "Career & Soft Skills",
}
MASTERY_COLOR = {0: "#3a3f4b", 1: "#6b4f8a", 2: "#4a6fa5", 3: "#3d8a8a", 4: "#4caf6e", 5: "#d4a017"}


def today():
    return datetime.date.today()


def parse(d):
    try:
        return datetime.date.fromisoformat(d)
    except Exception:
        return None


def load():
    with open(STATE) as f:
        state = json.load(f)
    entries = []
    if os.path.exists(JOURNAL):
        with open(JOURNAL) as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        entries.append(json.loads(line))
                    except Exception:
                        pass
    return state, entries


def esc(s):
    return html.escape(str(s if s is not None else ""))


def stat_card(label, value, sub=""):
    sub_html = f'<div class="stat-sub">{esc(sub)}</div>' if sub else ""
    return f'<div class="card stat"><div class="stat-val">{esc(value)}</div><div class="stat-label">{esc(label)}</div>{sub_html}</div>'


def mastery_bar(m):
    cells = ""
    for i in range(1, 6):
        on = i <= m
        color = MASTERY_COLOR[m] if on else "#23262e"
        cells += f'<span class="pip" style="background:{color}"></span>'
    return f'<div class="bar">{cells}</div>'


def topic_row(t, td):
    m = t.get("mastery", 0)
    conf = t.get("confidence")
    due = parse(t.get("due", ""))
    due_badge = ""
    if due and due <= td:
        days = (td - due).days
        due_badge = f'<span class="badge due">due{(" +" + str(days) + "d") if days > 0 else ""}</span>'
    gap = ""
    if conf is not None and conf - m >= 2:
        gap = f'<span class="badge gap" title="self-rated {conf}, proven {m}">overconfident</span>'
    elif conf is not None and m - conf >= 2:
        gap = '<span class="badge under" title="proven above self-rating">underrated</span>'
    projects = " ".join(f'<span class="proj">{esc(p)}</span>' for p in t.get("projects", []))
    conf_dot = f'<span class="conf" title="self-rated confidence">{conf if conf is not None else "·"}</span>'
    return (
        f'<div class="topic">'
        f'<div class="topic-main"><span class="tname">{esc(t["name"])}</span>{due_badge}{gap}</div>'
        f'<div class="topic-meta">{mastery_bar(m)}{conf_dot}<span class="projs">{projects}</span></div>'
        f'</div>'
    )


def render():
    state, entries = load()
    td = today()
    meta = state.get("meta", {})
    topics = state.get("topics", [])
    mistakes = state.get("recurringMistakes", [])

    assessed = [t for t in topics if t.get("attempts", 0) > 0 or t.get("mastery", 0) > 0]
    avg_m = (sum(t.get("mastery", 0) for t in assessed) / len(assessed)) if assessed else 0
    due_count = sum(1 for t in topics if (parse(t.get("due", "")) or td) <= td and t.get("attempts", 0) > 0)
    open_mistakes = [m for m in mistakes if not m.get("resolved")]
    resolved_mistakes = [m for m in mistakes if m.get("resolved")]

    stats = "".join([
        stat_card("Sessions", meta.get("totalSessions", 0)),
        stat_card("Minutes", meta.get("totalMinutes", 0), "active learning"),
        stat_card("Streak", f'{meta.get("streakDays", 0)}d'),
        stat_card("Assessed", f'{len(assessed)}/{len(topics)}', "topics tested"),
        stat_card("Avg mastery", f'{avg_m:.1f}', "of assessed, /5"),
        stat_card("Due", due_count, "for review"),
        stat_card("Open gaps", len(open_mistakes), "recurring mistakes"),
    ])

    domain_html = ""
    for dkey, dname in DOMAINS.items():
        dts = [t for t in topics if t.get("domain") == dkey]
        if not dts:
            continue
        dts.sort(key=lambda t: (-t.get("mastery", 0), t.get("name", "")))
        rows = "".join(topic_row(t, td) for t in dts)
        dassessed = [t for t in dts if t.get("mastery", 0) > 0]
        davg = (sum(t.get("mastery", 0) for t in dassessed) / len(dassessed)) if dassessed else 0
        domain_html += (
            f'<div class="card domain"><div class="domain-head"><h3>{esc(dname)}</h3>'
            f'<span class="domain-stat">{len(dts)} topics · avg {davg:.1f}</span></div>{rows}</div>'
        )
    if not domain_html:
        domain_html = '<div class="card"><p class="empty">No topics yet — run <b>/unvibe</b> and it will bootstrap your catalog from your projects.</p></div>'

    def mrow(m):
        cls = "resolved" if m.get("resolved") else "open"
        tname = next((t["name"] for t in topics if t["id"] == m.get("topic")), m.get("topic", "—"))
        return (
            f'<tr class="{cls}"><td>{esc(m.get("pattern"))}</td><td>{esc(tname)}</td>'
            f'<td class="num">{esc(m.get("count", 1))}</td><td>{esc(m.get("firstSeen", ""))}</td>'
            f'<td>{esc(m.get("lastSeen", ""))}</td><td>{"✓ resolved" if m.get("resolved") else "open"}</td></tr>'
        )
    mistakes_html = "<p class='empty'>No recurring mistakes logged yet.</p>"
    if mistakes:
        mistakes_html = (
            '<table class="mtable"><thead><tr><th>Pattern</th><th>Topic</th><th>×</th>'
            '<th>First</th><th>Last</th><th>Status</th></tr></thead><tbody>'
            + "".join(mrow(m) for m in open_mistakes + resolved_mistakes) + '</tbody></table>'
        )

    tools = sorted([t for t in topics if t.get("projects")], key=lambda t: (-t.get("mastery", 0), t.get("name", "")))

    def trow(t):
        projs = ", ".join(t.get("projects", []))
        return (
            f'<tr><td>{esc(t["name"])}</td><td>{esc(DOMAINS.get(t["domain"], t["domain"]))}</td>'
            f'<td>{esc(projs)}</td><td class="num">{esc(t.get("mastery", 0))}</td>'
            f'<td>{esc(t.get("lastSeen") or "—")}</td></tr>'
        )
    if tools:
        tools_html = (
            '<table class="mtable"><thead><tr><th>Tool / Framework</th><th>Domain</th>'
            '<th>Used in</th><th>Mastery</th><th>Last practiced</th></tr></thead><tbody>'
            + "".join(trow(t) for t in tools) + '</tbody></table>'
        )
    else:
        tools_html = "<p class='empty'>Nothing here yet — tools appear once they're tied to a project and tested.</p>"

    jrows = ""
    for e in reversed(entries):
        tp = ", ".join(e.get("topics", []))
        mins = e.get("minutes", 0)
        jrows += (
            f'<div class="jentry"><div class="jdate">{esc(e.get("date", ""))}'
            f'<span class="jtype">{esc(e.get("type", ""))}</span>'
            f'{(" · " + str(mins) + "min") if mins else ""}</div>'
            f'<div class="jsum">{esc(e.get("summary", ""))}</div>'
            f'{("<div class=jtopics>" + esc(tp) + "</div>") if tp else ""}</div>'
        )
    if not jrows:
        jrows = "<p class='empty'>No journal entries yet.</p>"

    legend = " ".join(
        f'<span class="leg"><span class="pip" style="background:{c}"></span>{n} {l}</span>'
        for (n, l, c) in [
            (0, "unknown", MASTERY_COLOR[0]), (1, "aware", MASTERY_COLOR[1]),
            (2, "familiar", MASTERY_COLOR[2]), (3, "working", MASTERY_COLOR[3]),
            (4, "proficient", MASTERY_COLOR[4]), (5, "authoritative", MASTERY_COLOR[5]),
        ]
    )

    return TEMPLATE.format(
        updated=esc(td.isoformat()), stats=stats, legend=legend,
        domains=domain_html, mistakes=mistakes_html, tools=tools_html, journal=jrows,
    )


TEMPLATE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>unvibe — learning dashboard</title>
<style>
:root{{--bg:#15171c;--surface:#1c1f26;--surface2:#23262e;--fg:#e6e8ec;--muted:#9097a3;--border:#2c303a;--accent:#d4a017;}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--fg);font:14px/1.5 -apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;padding:28px;max-width:1180px;margin:0 auto}}
h1{{font-size:22px;margin:0 0 2px}}h2{{font-size:15px;text-transform:uppercase;letter-spacing:.08em;color:var(--muted);margin:34px 0 14px;font-weight:600}}h3{{margin:0;font-size:15px}}
.sub{{color:var(--muted);margin:0 0 8px}}
.grid{{display:grid;gap:14px}}.stats{{grid-template-columns:repeat(auto-fit,minmax(130px,1fr))}}
.domains{{grid-template-columns:repeat(auto-fit,minmax(330px,1fr))}}
.card{{background:var(--surface);border:1px solid var(--border);border-radius:12px;padding:16px}}
.stat{{text-align:center}}.stat-val{{font-size:28px;font-weight:700;color:var(--accent)}}.stat-label{{color:var(--muted);font-size:12px;margin-top:2px}}.stat-sub{{color:var(--muted);font-size:11px;opacity:.7}}
.domain-head{{display:flex;justify-content:space-between;align-items:baseline;margin-bottom:10px;border-bottom:1px solid var(--border);padding-bottom:8px}}.domain-stat{{color:var(--muted);font-size:12px}}
.topic{{padding:7px 0;border-bottom:1px solid rgba(255,255,255,.03)}}.topic:last-child{{border-bottom:none}}
.topic-main{{display:flex;align-items:center;gap:8px;flex-wrap:wrap}}.tname{{font-weight:500}}
.topic-meta{{display:flex;align-items:center;gap:10px;margin-top:5px}}
.bar{{display:inline-flex;gap:3px}}.pip{{width:15px;height:7px;border-radius:2px;display:inline-block}}
.conf{{color:var(--muted);font-size:11px;min-width:14px;text-align:center;border:1px solid var(--border);border-radius:4px;padding:0 4px}}
.projs{{display:flex;gap:4px;flex-wrap:wrap}}.proj{{font-size:10px;color:var(--muted);background:var(--surface2);padding:1px 6px;border-radius:4px}}
.badge{{font-size:10px;padding:1px 6px;border-radius:4px;font-weight:600}}.badge.due{{background:#3a2f15;color:var(--accent)}}.badge.gap{{background:#4a1f1f;color:#ff8a8a}}.badge.under{{background:#1f3a2a;color:#7ee0a0}}
.leg{{font-size:11px;color:var(--muted);margin-right:14px;display:inline-flex;align-items:center;gap:5px}}.legend{{margin:10px 0 4px}}
.mtable{{width:100%;border-collapse:collapse;font-size:13px}}.mtable th{{text-align:left;color:var(--muted);font-weight:600;padding:7px 10px;border-bottom:1px solid var(--border);font-size:11px;text-transform:uppercase;letter-spacing:.05em}}
.mtable td{{padding:7px 10px;border-bottom:1px solid rgba(255,255,255,.03)}}.mtable .num{{text-align:center}}.mtable tr.resolved{{opacity:.5}}
.jentry{{padding:10px 0;border-bottom:1px solid var(--border)}}.jentry:last-child{{border-bottom:none}}.jdate{{color:var(--muted);font-size:12px;margin-bottom:3px}}.jtype{{background:var(--surface2);padding:1px 6px;border-radius:4px;margin-left:8px;font-size:10px}}.jtopics{{color:var(--muted);font-size:11px;margin-top:3px}}
.empty{{color:var(--muted);font-style:italic}}
footer{{margin-top:40px;color:var(--muted);font-size:11px;text-align:center}}
</style></head><body>
<h1>unvibe</h1><p class="sub">Personal engineering mentor &amp; progress ledger · updated {updated}</p>
<div class="grid stats">{stats}</div>
<div class="legend">{legend}</div>
<h2>Topics by domain</h2>
<div class="grid domains">{domains}</div>
<h2>Recurring mistakes</h2>
<div class="card">{mistakes}</div>
<h2>Tool &amp; framework database <span style="font-weight:400;text-transform:none;letter-spacing:0;font-size:12px">(resume view)</span></h2>
<div class="card">{tools}</div>
<h2>Journal</h2>
<div class="card">{journal}</div>
<footer>Generated by render_dashboard.py — do not hand-edit. Source of truth: state.json</footer>
</body></html>"""


if __name__ == "__main__":
    with open(OUT, "w") as f:
        f.write(render())
    print(f"Wrote {OUT}")
