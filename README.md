# unvibe

**A Claude Code skill that turns "the AI wrote it and it worked" into proven, measured understanding.**

`unvibe` is a personal engineering-mentor loop. You run `/unvibe` for 3–10 minutes once or twice a day; it teaches and tests you on the tools, frameworks, and architecture in *your own* projects, and tracks your real mastery over time in a local ledger + HTML dashboard.

It's built to **de-vibe** you as an engineer: to make you accountable for the code you ship, close the gap between what you *think* you know and what you've *proven*, and accumulate a credible, evidence-backed record of your skills.

<p align="center">
  <img src="assets/dashboard.png" alt="unvibe dashboard — stats, mastery by domain, recurring mistakes, tool database, and journal" width="760">
</p>

> 📊 The dashboard above is a populated example. Open [`examples/demo-dashboard.html`](examples/demo-dashboard.html) in a browser to explore it, or [`dashboard.html`](dashboard.html) for an empty fresh one.

## Why

- **Measured, not feel-good.** A topic's mastery only goes up when you *pass a test at the next level*. No promotion for hand-wavy or AI-recited answers.
- **Calibration.** You self-rate your confidence; the skill tracks the gap between confidence and proven mastery and calls out overconfidence.
- **Spaced repetition.** Weak and stale topics resurface on an SM-2-style schedule so knowledge sticks.
- **A mistake log that heals.** Recurring misconceptions are tracked and marked *resolved* once you outgrow them — visible proof of growth.
- **A resume-grade tool database.** Every tool you actually use, in which project, at what proven level — useful for CVs and client conversations.

## How it works

Two layers, deliberately separated for token economy over months of use:

| Layer | What | Where |
|---|---|---|
| **Data** (source of truth) | Compact JSON the model reads and *surgically* edits each session | `~/.claude/unvibe/state.json` + `journal.jsonl` |
| **View** (generated) | A self-contained HTML dashboard rendered by a deterministic Python script — **the model never writes HTML** | `~/.claude/unvibe/dashboard.html` |

Each session the model touches only a few KB of JSON, not the dashboard — so cost stays flat even after a year of daily use.

### Mastery rubric (0–5)

| Level | Meaning |
|---|---|
| 0 | Unknown / not yet assessed |
| 1 | Aware — heard of it, can place it |
| 2 | Familiar — can explain what it is and why it exists |
| 3 | Working — can use it with reference; knows the happy path |
| 4 | Proficient — explains tradeoffs, debugs it, knows alternatives |
| 5 | Authoritative — designs with it, knows when *not* to use it, can teach it |

Question difficulty scales with your level — from "what is X?" at the bottom to code-level design critique at the top.

## Install

Requires [Claude Code](https://claude.com/claude-code) and Python 3.

```bash
# 1. Install the skill (personal skills live in ~/.claude/skills/)
git clone https://github.com/NikolajMeineche/unvibe.git
mkdir -p ~/.claude/skills/unvibe
cp unvibe/SKILL.md unvibe/render_dashboard.py unvibe/seed_state.py ~/.claude/skills/unvibe/

# 2. Initialize an empty learning store
python3 ~/.claude/skills/unvibe/seed_state.py

# 3. Start a session — the first run bootstraps your catalog from your projects
#    (in Claude Code):
/unvibe
```

On the first run the skill asks which projects you're learning from, detects their stack from `package.json` / `pyproject.toml` / `go.mod` / etc., and seeds your topic catalog. From there it's adaptive.

## Usage

| Command | Does |
|---|---|
| `/unvibe` | Adaptive session — reviews what's due, tests weak spots, occasionally teaches something new |
| `/unvibe review` | Only test topics due for review |
| `/unvibe new <topic>` | Teach and start tracking a specific topic |
| `/unvibe add <tool>` | Add a topic to the catalog without a full session |
| `/unvibe status` | Show the dashboard + a readout, no questions |

Open your dashboard any time:

```bash
open ~/.claude/unvibe/dashboard.html      # macOS
xdg-open ~/.claude/unvibe/dashboard.html  # Linux
```

## Files

```
SKILL.md             the mentor logic Claude follows (session protocol, scoring, integrity rules)
render_dashboard.py  deterministic state.json -> dashboard.html renderer
seed_state.py        one-time initializer (creates an empty store; refuses to overwrite)
examples/
  demo-dashboard.html  a populated example so you can see what it looks like in use
dashboard.html       an empty, freshly-seeded dashboard for reference
```

## Customization

It's project- and stack-agnostic. Point it at any projects; it adapts. You can also tell the skill about your own reference docs or internal playbooks for a topic, and at higher mastery it will quiz you against them. Domains, the mastery rubric, and the spaced-repetition parameters all live in plain files you can edit.

## License

MIT © Nikolaj Meineche
