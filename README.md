# Marble

Personal working preferences and reusable coding workflows.

## Layout

```
memory/        working preferences and their index
observations/  general tool behavior and its index
evaluations/   reasons for harness changes and follow-up evidence
skills/        portable workflows
codex/         global instructions and additional memory
scripts/       guarded synchronization and change reporting
weekly-log/    local logs, excluded from version control
```

Read the memory and observation indexes before using a linked entry. Feedback memories
are standing instructions. Recheck observations according to their expiry rules.

The global instructions link to `codex/AGENTS.md`. On this Mac the checkout is
`/Users/alexr/Marble`. Adjust those paths when setting up another machine.
`scripts/sync.sh` synchronizes a clean `main` and refuses divergent histories.

Skills describe portable procedures. Keep outside organizations, client registries,
project records, and unrelated repository details out of this repository and its history.
Use local, untracked storage for private name registries and project logs.

## Memory use

Run `python3 scripts/memory-use.py report` to see which entries sessions opened, how long the lookups
took, and how large the indexes are. A Claude Code `SessionEnd` hook runs `memory-use.py log`, and the
report adds any sessions the hook missed. The log stays in `.private/` and holds no prompts or replies.
It cannot show an entry that an agent should have opened but did not. Codex sessions are not logged.

## Self-improvement history

Run `python3 scripts/change-history.py` to see the all-time change count,
weekly activity, and which areas and files changed in the last 30 calendar
days. Use `--days 90` for a different window or `--json` for the underlying
commit dates, areas, and file changes.

Each nonempty first-parent commit on `main` counts as one change, dated by its
Git committer timestamp in UTC. A commit can touch multiple areas. This
includes existing history and updates when changes land on `main`. The report
runs locally from Git metadata and requires no separate logging.

Run `python3 scripts/change-history.py --evaluations` for change origins,
observed outcomes, and recurrences. The [evaluation guide](evaluations/README.md)
explains how to compare behavior before and after a change and record later
failures under the same issue.

For local before-and-after runs and reviewable pull requests, see the [change replay workflow](evaluations/README.md#replay-a-proposal-before-publishing).
