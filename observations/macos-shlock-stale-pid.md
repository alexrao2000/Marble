---
name: macos-shlock-stale-pid
description: The bundled shlock rejected a freshly written lock even after reporting its owner process dead.
metadata:
  type: observation
  group: systems
  index: The bundled macOS shlock rejected a stale PID lock
  subject: macOS bundled shlock and lockf utilities
  observed: 2026-12-18
  status: active
  recheck_after_days: 30
---

## Observed

The bundled `/usr/bin/shlock` returned exit status 1 for a lock file containing
the PID of an exited child. Its debug output reported that the process was dead,
then reported `lock time changed` and left the file in place. A direct Node
`process.kill(pid, 0)` returned ESRCH for the same PID. This occurred with normal
and elevated command execution.

## Evidence

A disposable directory held an ASCII PID lock file. A synchronous `/usr/bin/true`
child supplied the exited PID. Running `shlock -d -p <current PID> -f <lock>`
reported a dead owner followed by `lock time changed <mtime> >= 0` and exited 1.
This also reproduced in a native-host fixture. The test did not establish why
shlock compared against zero or whether an older lock file behaves differently.

A controlled `lockf -k -t 0 <lock> <command>` check held a lock while a child
waited on stdin. A second acquisition failed while the owner ran, then succeeded
after the owner exited, even with the file retained.

## Re-check

Create a temporary directory and run a synchronous child that immediately exits.
Write its PID followed by a newline to a lock file. Confirm that probing the PID
returns ESRCH. Run the bundled shlock with `-d`, the current PID, and that file.
Record exit status and debug output. Separately hold a lock with lockf, attempt
concurrent acquisition, then retry after the holder exits. Remove the fixture.

## Apply

Use the bundled lockf for process-scoped mutual exclusion. Its manual recommends
it over the deprecated shlock. On macOS, `-n` means the lock file must already
exist. Use `-k -t 0` to retain the file and fail immediately when it is locked.
Verify lock ownership through acquisition rather than file existence.

## History

- 2026-12-18 — Measured stale-PID rejection by shlock and verified concurrent
  exclusion and automatic release with lockf.
