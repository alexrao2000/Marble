---
name: marble-init
description: Initialize, migrate, or restore a Marble personal memory repository and configure Claude Code or Codex on a new device. Use when someone installs Marble, brings their existing memory into Marble, or changes its private synchronization destination.
---

# Initialize Marble

Locate the public Marble checkout and use `python3 <checkout>/scripts/marble.py --help`. Run `audit` before changing agent configuration. Review the [installation guide](../../README.md) for command examples and privacy boundaries.

Choose with the user whether to start fresh, inherit one or more packages (preferences, observations, skills, configuration), or restore their existing personal repository. Choose a personal directory outside the public checkout. Local Git works without a remote. Creating a remote repository, its visibility, and its identity require an explicit user choice; verify GitHub visibility before configuring or synchronizing it.

- Use `init --state PATH --inherit ...` for a new working copy, or `restore --state PATH` to select an existing one. Add `--remote URL --confirm-private` to clone an approved private remote.
- Review inherited files and save selected paths with `save -m MESSAGE PATH...`. A private remote is configured through `remote URL --confirm-private`; `sync` only transfers saved commits.
- Use `install-agents --agent claude|codex|both` after reviewing existing instructions. Add `--skills` to install editable personal skills, and `--migrate-legacy` only for the known previous Marble loader. Preserve unrelated agent configuration. Codex asks for trust in new lifecycle hooks.
- Keep Claude project auto memory native. Register existing project memory with `project --cwd PROJECT --native-dir PATH`; only choose `--redirect --id STABLE_ID` when the user wants a private, portable project directory and native memory has no content. Existing native content needs an explicit move, never a second working copy.
- Run `index --check`, `status`, and `context --agent claude|codex` to verify paths and indexes. Confirm what each selected agent loads in a fresh session. Review hook logs and report if live verification is unavailable.

Personal edits remain pending until selected for saving. Package updates preserve local edits and report conflicts. Public promotion is a separate, reviewed decision. Never publish credentials, raw traces, or project-specific knowledge to the public repository.
