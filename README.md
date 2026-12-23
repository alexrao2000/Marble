# Marble

A personal coding-agent harness for working-style memories and skills. Automatically records usage metrics and provides tools to generate and run evaluations and improve from evidence. Designed for Claude Code and Codex. Marble runs locally using Python and Git.

Marble's [design system](design-system/README.md) and improvement workflow were used to develop the Marble dashboard and the [Alpha evaluation workbench](https://github.com/alexrao2000/Alpha). Both projects serve as practical applications of the shared design reasoning.

![Marble memory access workbench with the selected task evidence alongside the matrix](docs/screenshots/memory-access.jpg)

*Memory access and model activity, shown with synthetic demonstration data.*

## Install or restore

Clone Marble into a directory of your choice. Run these commands from the harness checkout. Choose a personal-state directory outside it.

```sh
python3 scripts/marble.py audit
python3 scripts/marble.py init --state ~/marble-personal
python3 scripts/marble.py save -m 'Initialize personal state' .marble-state.json .gitignore memory observations
python3 scripts/marble.py install-agents --agent both
```

Add whichever of `preferences observations skills configuration` you want to `init --inherit`, or start with empty personal indexes. The [initialization skill](skills/marble-init/SKILL.md) guides the process. Use `install-agents --skills` to link imported skills. It preserves unrelated configuration. `--migrate-legacy` replaces the old Marble loader and leaves a local backup.

The built-in [UI skill](skills/marble-ui/SKILL.md) routes visual and interaction changes to design guidance, relevant indexed feedback, and specialist skills. It covers focused edits of existing interfaces as well as new designs.

The personal working copy is a separate Git repository containing data. The public harness provides commands and distributable packages. The local configuration at `~/.config/marble/config.json` records the state path and approved synchronization destination. Set `MARBLE_CONFIG` to select another configuration file. Install the harness independently from the private state on each device.

### Optional private synchronization

Create or choose a private remote with the user's explicit approval. GitHub is optional. For GitHub, Marble checks repository visibility before configuring or synchronizing it. For other remotes, the user confirms its privacy. Local-only state works without an account.

```sh
python3 scripts/marble.py remote <private-git-url> --confirm-private
python3 scripts/marble.py sync
# On another device:
python3 scripts/marble.py restore --state ~/marble-personal --remote <private-git-url> --confirm-private
python3 scripts/marble.py install-agents --agent both --skills
```

Use `restore --state PATH` for an existing local repository. If it has a personal remote, pass `--confirm-private` again. Git identity and authentication stay local to each machine.

## Working, saving, publishing

| Operation | Effect |
|---|---|
| Edit | Modify the active personal working copy directly. |
| `index` | Rebuild shared memory and observation indexes. |
| `save -m MESSAGE PATH...` | Commit selected files and matching saved indexes to personal history. Other changes and staging remain pending. |
| `record-check --change ID --activity ACTIVITY --result RESULT --evidence TEXT` | Append a validated personal task or replay outcome to an existing hypothesis. |
| `review-hypotheses [--apply]` | Recompute the local review queue; apply eligible personal archival only under the configured policy. |
| `sync` | Synchronize committed personal history with the configured private remote. Pending files stay local. |
| `import PACKAGE` | Copy package files into personal state and track their upstream origin. |
| `promote PACKAGE PATH... --confirm-reviewed` | Prepare specifically reviewed package files in the public harness for separate review and publication. |

Use ordinary Git status, diff, and restore in the personal directory to review or discard selected edits. `save` generates saved indexes from the selected files plus the previous saved version. Working indexes still reflect unsaved entries. `sync` transfers only saved commits to the configured personal destination and refuses divergent histories. `scripts/sync.sh` delegates to personal synchronization. Maintainers explicitly use `scripts/sync.sh --harness` for public harness development.

Normal synchronization and outcome recording now schedule a local background
hypothesis review. It refreshes recent retrieval telemetry, groups independent
evidence by current hypothesis revision, and publishes a private queue with
collecting, further-testing, promotion-ready and removal-ready decisions.
A recorded project success is an observed criterion outcome; promotion and
retirement rely on structured comparative evidence. Configure meaningful
effects, minimum independent observations and scope in
`config/hypothesis-review.json`. No provider call is made by the reviewer.
A qualified promotion goes through the existing reviewed publication workflow.
A policy can permit reversible archival of a saved, unchanged personal trial,
including an explicit personal history commit. See the evaluation guide.

Personal changes may stay pending while evidence accumulates. Direct user preferences, reproduced observations, and behavioral changes with useful regression results have different validation needs. Review the [evaluation guide](evaluations/README.md). Personal persistence and public promotion are independent decisions. An optional `config/persistence.json` can enable `automatic_saves` and select `accepted_validations` from `explicit-user-preference`, `reproduced-observation`, `behavior-regression`, and `index-retrieval`. Then `save --automatic --evidence PATH -m MESSAGE FILE...` requires each file to have a positive result, exact SHA-256 and evidence reference in the evidence JSON `entries` mapping (`validation`, `result: "passed"`, `sha256`, `evidence`). Marble does not generate or certify the underlying evidence; the evaluator or user supplies it. No agent hook enables automatic saving by default.

### Memory packages

- **Preferences:** indexed active entries in `memory/` and `codex/memory/`. Entries are editable. Superseded unindexed files remain in the original package history.
- **Observations:** technical entries, subject grouping, and re-check instructions.
- **Skills:** portable workflows, copied so adaptations do not change the upstream version.
- **Configuration:** optional portable personal instructions.

`packages.json` keeps the upstream revision and content hash for each imported file. Updates preserve local edits while upstream is unchanged. When both change, the import reports a conflict and preserves the local file. Review the upstream version, resolve manually or explicitly keep the local edit with `import PACKAGE --keep-local`. Upstream removals are reported for local review. Native project memory is outside these packages.

## Native agent memory

Marble shares one personal working copy across agents and preserves native project scopes. Claude loads the shared indexes through `CLAUDE.md` imports and continues native auto-memory management for project entries. Codex reads the same shared memory, its optional agent-specific index, and the project's native `MEMORY.md` when present. Agent settings and hook configuration remain on each machine.

Claude's [auto-memory settings](https://code.claude.com/docs/en/memory#storage-location) support an `autoMemoryDirectory` per project. Marble keeps the native project directory unless the user explicitly registers a portable project. Register an existing directory in place or redirect an empty one into personal state:

```sh
python3 scripts/marble.py project --cwd <project> --native-dir <native-memory-directory>
python3 scripts/marble.py project --cwd <project> --redirect --id <stable-project-id>
python3 scripts/marble.py context --agent codex --cwd <project>
```

A redirect writes a project-local Claude setting; Codex uses the same directory. If native memory has content, Marble requires an explicit move before redirecting, or it can manage the original in place. Use the same stable project ID on other devices and register the new checkout path. Keep `.claude/settings.local.json` out of project commits.

Shared indexes use memory metadata. Claude maintains its native project index directly. The native load limit is 200 lines or 25 KB. `index` reports both measures; the flat observation index stays in use until retrieval tests justify changing it. Run `index --consider-layout` to estimate candidate savings without editing the chosen layout. Test a candidate layout in an isolated copy with `python3 scripts/build-index.py --root PATH --layout SUBJECT=nested` and compare retrieval accuracy, latency, and context use before adopting it.

## Usage, evaluation and dashboard

Claude and Codex adapters register local lifecycle hooks. Codex requires reviewing and trusting its hook using `/hooks`. `python3 scripts/memory-use.py report --agent all` summarizes sessions; `catch-up` imports available transcripts when hooks missed them. The adapters recognize local transcript formats on a best-effort basis. They record models, index sizes and versions, retrieved entries, timings, approximate returned characters and context tokens where available. The start hook captures working-index byte sizes and hashes, including pending edits. Older records fall back to saved Git history or an unknown measurement. Logs are local and contain derived metadata only. Raw prompts and replies are never written to Marble's telemetry log. Timing methods differ between agents. Expected-entry evaluations are needed to measure recall.

```sh
python3 scripts/dashboard.py --catch-up
```

Open `http://127.0.0.1:8765` to monitor activity by agent, lookup coverage, model comparisons, and index budgets. Select a memory-map cell to inspect the corresponding task, or open skills and improvements from their live summaries. The activity overview and global scope stay visible while switching focus at desktop widths. No hosting or external telemetry service is required.

![Marble improvement evidence workbench with change history and paired evidence](docs/screenshots/improvement-evidence.jpg)

*Improvement evidence, shown with synthetic demonstration data.*

The [telemetry module](scripts/marble_telemetry.py) provides shared local JSONL storage for agent adapters. The [native access adapter](scripts/marble_access.py) records per-event task attribution, file scope and version hash into `.private/memory-access.jsonl`. The dashboard displays distinct file loads, direct reads, inferred shell reads, and the tasks that made them. Native session titles are shown when available; uncategorized submissions use their project and turn number. Native Codex session titles are read from its local session index on demand. Raw prompts, shell commands, tool responses, and memory contents are discarded before recording.

The Skill Usage view counts observed skill activations by skill and model. Claude's successful native `Skill` calls count per invocation. Successful explicit `SKILL.md` reads count as inferred activations, deduplicated per skill, task and model and reconciled with native calls. Codex explicit reads provide inferred evidence when native skill invocation events are unavailable. Model attribution uses the native tool or turn context when available. Unknown models and unobserved implicit loads limit coverage. The agent and period filters also apply to skill metrics. Run `python3 scripts/marble_skill_use.py --days 30` to recover recent evidence from local transcripts and merge it into the existing native access log.

The adapters use the [Claude Code hooks reference](https://code.claude.com/docs/en/hooks) and [Codex hooks reference](https://learn.chatgpt.com/docs/hooks).

| Native signal | Claude Code | Codex |
|---|---|---|
| Task boundary | `UserPromptSubmit`, with local sequence and `Stop` | `UserPromptSubmit`, keyed by native `turn_id` |
| Context load | `InstructionsLoaded` for observed imports and instruction loads | No equivalent documented hook |
| Explicit access | `PostToolUse` for supported readers and shell commands | `PostToolUse` for supported readers and shell commands |

A context load belongs to session context, because it can occur before a task or asynchronously. An explicit successful file tool counts once per invocation. Shell access is an estimate from explicit Markdown operands in recognized reader commands; arbitrary shell code, implicit searches and unsuccessful calls are outside its coverage. Claude's automatically loaded native project memory may be present in context without firing `InstructionsLoaded`. Codex has its own generated memory stores, `memories/` and `memories_v2/`, whose explicit Markdown reads are tracked separately when they occur. Automatic memory injection remains an unobserved path. Native memory generation settings and stores are preserved. Retrieval effectiveness still requires expected-entry evaluation. The prior transcript summaries remain available for sessions without native access telemetry, and native totals are computed independently.

Codex also has a conservative local transcript-recovery path. Normal Marble
synchronization schedules an incremental recent-transcript scan in the
background, and `python3 scripts/marble_retrieval.py catch-up --days 7` can
catch up explicitly. `python3 scripts/marble_retrieval.py report` joins native
and recovered **distinct task-file exposures** without double-counting their
overlap. Recovered observations require completed, confirmed literal reads;
ambiguous wrapper results are skipped. Historical file contents, hashes, and
sizes stay unknown unless an instrumented retrieval emitted an exact revision
receipt. For a trial or other entry whose revision matters, the agent can use
`python3 scripts/marble.py read-entry memory/ENTRY.md` instead of a raw file
read. This prints the entry and a concise version receipt, allowing the
fallback to tie a confirmed read to that specific revision. The local recovery log is separate from native telemetry.
Neither source alone establishes that a loaded instruction affected behavior.

Use `install-agents --agent both` to install or refresh the hooks; existing unrelated hooks are preserved. New Codex hook definitions require the user's native review and trust. View current access events alongside session summaries and evaluation evidence in the local dashboard.

## Harness development

Public implementation lives under `scripts/`, the dashboard, skills, and the design system. Keep secrets, unrelated project names, private project records, and machine-specific configuration out of public files and history. Run `python3 -m unittest discover -s evaluations -v` and `python3 scripts/build-index.py --root . --check` before publishing harness changes.

Run `python3 scripts/change-history.py` for public implementation changes and `--evaluations` for origins, outcomes and recurrences. See the [evaluation guide](evaluations/README.md) for before-and-after tests, the replay workflow and evidence requirements. Personal evaluation summaries may be saved in `evidence/history.jsonl` in private state. Keep raw traces local. The dashboard displays both ledgers when available.
