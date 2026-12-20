# Marble

This file is the legacy global bootstrap for Marble. Install the current adapter with `python3 <Marble-checkout>/scripts/marble.py install-agents --agent codex --migrate-legacy` after initializing or restoring personal state. The [installation guide](../README.md) and [marble-init skill](../skills/marble-init/SKILL.md) describe the available packages and commands.

If personal state is already configured, run `python3 <Marble-checkout>/scripts/marble.py sync` and `context --agent codex` to locate its active indexes. Read relevant entries before acting. Apply feedback as standing guidance and project/reference entries only within their scope.

Save selected personal edits to the private working repository. Use the public harness checkout for implementation changes. Public promotion is a separate, reviewed decision. Keep raw traces, credentials, and machine-specific configuration local.
