# Operating systems and runtimes

Active observations about macOS commands, signing and sandboxing; Windows runners; Python, Uvicorn, npm.

- [The bundled macOS shlock rejected a stale PID lock](../macos-shlock-stale-pid.md) — macOS shlock and lockf · observed 2026-12-18 · compare dead-owner checks with lockf acquisition
- [System curl retrieved a connector file link that Python rejected](../macos-curl-connector-file-link-trust.md) — macOS 27.0.1 · observed 2026-12-15 · compare both clients on the same fresh link
- [Managed sandbox can reject a valid Developer ID signature](../macos-sandbox-developer-id-verification.md) — macOS codesign with Codex workspace sandbox and Godot 4.5.1 · observed 2026-12-12 · verify the identical bundle in both execution modes
- [Uvicorn reloaders can outlive their workers after overlapping interrupts](../uvicorn-reloader-overlapping-interrupts.md) — Uvicorn 0.36.0/concurrently 9.1.2 on macOS · observed 2026-11-05 · bound request shutdown and owned reloader-group cleanup separately
- [npm ci can clear a shared node_modules symlink target](../npm-ci-node-modules-symlink-cleanup.md) — npm 11.19.1 / Node 24.22.2 on macOS · observed 2026-11-04 · unlink directory symlinks before clean installs
- [Hosted Windows ACL queries can exceed a ten-second deadline](../windows-runner-acl-query-timeout.md) — Windows hosted runner / PowerShell 5 · observed 2026-11-03 · peer jobs passed; permission checks must still fail closed
- [Bundled Python sandbox startup needs a literal root read](../python-sandbox-root-read.md) — CPython 3.12.14 / macOS 27.0.1 · observed 2026-10-31 · filesystem allowlist needs the root directory itself; home data and network restrictions still hold
