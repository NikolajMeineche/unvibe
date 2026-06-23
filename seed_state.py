#!/usr/bin/env python3
"""Seeder for the unvibe learning store — creates an EMPTY, project-agnostic catalog.

Safe: refuses to overwrite an existing state.json. The /unvibe skill bootstraps the
catalog on first run by detecting your projects' stacks, so this starts clean.

Paths can be overridden with env vars (used for previews/tests):
  UNVIBE_DATA   data dir (default ~/.claude/unvibe)
"""
import json, os, sys, datetime

DATA = os.environ.get("UNVIBE_DATA", os.path.join(os.path.expanduser("~"), ".claude", "unvibe"))
STATE = os.path.join(DATA, "state.json")
JOURNAL = os.path.join(DATA, "journal.jsonl")
TODAY = os.environ.get("UNVIBE_TODAY", datetime.date.today().isoformat())

RUBRIC = {
    "0": "Unknown / not yet assessed",
    "1": "Aware — heard of it, can place it",
    "2": "Familiar — can explain what it is and why it exists",
    "3": "Working — can use it with reference; knows the happy path",
    "4": "Proficient — explains tradeoffs, debugs it, knows alternatives",
    "5": "Authoritative — designs with it, knows when NOT to use it, can teach it",
}


def main():
    if os.path.exists(STATE):
        print(f"REFUSING: {STATE} already exists. Delete it manually to re-seed.", file=sys.stderr)
        sys.exit(1)
    os.makedirs(DATA, exist_ok=True)
    state = {
        "meta": {
            "owner": "",            # set by the skill on first run
            "created": TODAY,
            "lastSession": None,
            "totalSessions": 0,
            "totalMinutes": 0,
            "streakDays": 0,
            "lastSessionDate": None,
            "schemaVersion": 1,
        },
        "rubric": RUBRIC,
        "topics": [],               # bootstrapped by the skill from your projects
        "recurringMistakes": [],
    }
    with open(STATE, "w") as f:
        json.dump(state, f, indent=2)
    if not os.path.exists(JOURNAL):
        with open(JOURNAL, "w") as f:
            f.write(json.dumps({
                "date": TODAY, "type": "system",
                "summary": "Learning store initialized. Run /unvibe to bootstrap your catalog from your projects.",
                "topics": [], "minutes": 0,
            }) + "\n")
    print(f"Initialized empty store -> {STATE}")


if __name__ == "__main__":
    main()
