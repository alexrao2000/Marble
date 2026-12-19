# Observations index

One line per entry. Read this first; open an entry only when its subject is in scope. Run an
entry's re-check before relying on it if it is older than its `recheck_after_days`.

## Active

- [The bundled macOS shlock rejected a stale PID lock](macos-shlock-stale-pid.md) — macOS shlock and lockf · observed 2026-12-18 · compare dead-owner checks with lockf acquisition

- [Local Codex browser transcripts retain tool results and screenshots](codex-browser-transcript-artifacts.md) — Codex desktop local sessions · observed 2026-12-17 · pair browser call IDs with transcript outputs and decode a captured image

- [System curl retrieved a connector file link that Python rejected](macos-curl-connector-file-link-trust.md) — macOS 27.0.1 · observed 2026-12-15 · compare both clients on the same fresh link

- [A sidebar project move can leave a chat bound to its old worktree](codex-sidebar-move-keeps-chat-directory.md) — Codex desktop on macOS · observed 2026-12-14 · compare the next turn’s working directory after a project move

- [Godot Web Compatibility may ignore a directional light’s mask](godot-compatibility-directional-light-mask.md) — Godot 4.5.1 Web Compatibility on headless Chromium with ANGLE Metal · observed 2026-12-12 · compare two masked mesh layers with directional and omni fills

- [Managed sandbox can reject a valid Developer ID signature](macos-sandbox-developer-id-verification.md) — macOS codesign with Codex workspace sandbox and Godot 4.5.1 · observed 2026-12-12 · verify the identical bundle in both execution modes

- [A stable scrollbar gutter can offset fixed positioning in Chrome](chrome-fixed-viewport-scrollbar-gutter.md) — Chrome 158.0.8127.109 on macOS · observed 2026-12-12 · compare a fixed rectangle with and without a stable root gutter

- [A hidden headless Chrome preview can report focus while frames pause](chromium-headless-preview-visibility.md) — Chrome for Testing 156.0.8078.4 on macOS · observed 2026-12-13 · compare visibility and interval counts before and after activating the target

- [Langfuse image runtime recovered after a low-disk pull](langfuse-image-runtime-after-low-disk-pull.md) — Langfuse 4.97.0, Docker Desktop Engine 29.9.2 · observed 2026-12-11 · compare Node and the sign-in route before and after re-pulling the pinned image

- [Chrome toolbar popups can shrink with a viewport-relative body width](chrome-extension-toolbar-popup-viewport-width.md) — Chrome 158.0.8127.109 on macOS · observed 2026-12-11 · compare two CSS width declarations using an actual toolbar popup

- [Headless Chromium previews can retain the whole HTTP response on disk](chromium-headless-preview-http-cache.md) — Chrome for Testing 156.0.8078.4 on macOS · observed 2026-12-11 · compare disposable profile cache sizes with and without no-store

- [Claude Code PATH can select an older JavaScript CLI](claude-code-path-selects-old-js-cli.md) — npm 2.0.1 and native 2.1.197 on macOS · observed 2026-12-11 · compare both executables with --version

- [Godot built-in D-pad directions listen to controller 0](godot-built-in-controller-bindings.md) — Godot 4.5.1 macOS InputMap · observed 2026-12-11 · compare default actions with device 0, device 2, and an any-device binding

- [Curie runner retries an unreachable model, then stays failed](curie-runner-model-outage-retry.md) — Curie 0.17.8 skill-tier runner · observed 2026-12-09 · return 502 from the model endpoint and read /status afterwards

- [Curie with local Qwen3 could still emit reasoning with thinking disabled](curie-ollama-disabled-thinking.md) — Curie 0.17.8 / Claude Agent SDK / Ollama 0.24.0 · observed 2026-12-08 · compare SDK settings and assistant blocks in a synthetic tool turn

- [Godot macOS ZIP exports can share the same staging bundle](godot-macos-zip-staging.md) — Godot 4.5.1 macOS exporter · observed 2026-12-04 · compare simultaneous exports with a shared and separate TMPDIR

- [Godot logs when a lambda captures a freed node](godot-freed-lambda-capture.md) — Godot 4.5.1 GDScript on macOS · observed 2026-12-04 · compare direct and weak captures after freeing a node

- [Godot headless ImageTexture readback can retain the initial pixels](godot-headless-image-texture-update.md) — Godot 4.5.1 headless on macOS · observed 2026-12-03 · compare in-place updates with fresh textures

- [An open Codex browser tab requested a PNG at a fresh favicon URL](codex-browser-favicon-refresh.md) — Codex desktop in-app browser · observed 2026-12-03 · compare tab reload requests after a missing icon

- [Playwright WebKit rejects a synthetic 304 response](playwright-webkit-304-route-fulfill.md) — Playwright 1.62.1 · observed 2026-12-02 · return 304 from a loopback HTTP fixture

- [Godot embedded-window removal can emit an input error](godot-embedded-dialog-input-removal.md) — Godot 4.5.1 embedded Window · observed 2026-12-02 · defer detaching a dialog during its pointer callback

- [Godot Web logs missing interface lookups](godot-web-missing-interface-log.md) — Godot 4.5.1 JavaScriptBridge · observed 2026-12-02 · register the window object before lookup

- [Godot hover callbacks can see the previous button state](godot-button-hover-signal-order.md) — Godot 4.5.1 Control and BaseButton · observed 2026-12-02 · use the signal direction for immediate hover previews

- [Vercel Shareable Links use the _vercel_share query parameter](vercel-shareable-link-query.md) — Vercel Deployment Protection · observed 2026-12-02 · keep access scoped to the tested deployment

- [Blender background Metal initialization can crash in the workspace sandbox](blender-macos-sandbox-metal-init.md) — Blender 4.5.12 LTS / macOS 27.0.1 · observed 2026-12-01 · retry through authorized background execution

- [Godot spring-arm clearance follows physics updates](godot-spring-arm-turn-clearance.md) — Godot 4.5.1 headless on macOS · observed 2026-12-01 · query the updated viewing direction for same-frame camera clearance

- [WebKit offline emulation can block local HTML files](webkit-offline-file-navigation.md) — Playwright WebKit 26.5 on macOS · observed 2026-12-01 · open local files in a normal context and intercept HTTP requests

- [Godot stopped animation may have an invalid cursor](godot-stopped-animation-cursor.md) — Godot 4.5.1 on macOS · observed 2026-11-30 · an assigned clip can survive stop while its time cannot be queried

- [Codex creates dated folders for chats outside projects](codex-projectless-workspace-folders.md) — Codex Desktop 26.1120.50957 on macOS · observed 2026-11-29 · check the desktop chat folder setting when dates appear in the home directory

- [Godot embedded dialogs can retain an oversized form](godot-embedded-dialog-initial-wrap.md) — Godot 4.5.1 embedded AcceptDialog · observed 2026-11-25 · check the bounds of both the window and form controls

- [Vercel CLI can skip allowlisted directories with trailing slashes](vercel-cli-ignore-directory-slashes.md) — Vercel CLI 65.0.0 on macOS · observed 2026-11-24 · write directory exceptions without a trailing slash

- [Vercel CLI can reject sensitive variable updates](vercel-cli-sensitive-env-update.md) — Vercel CLI 50.32.5 on macOS · observed 2026-11-24 · the authenticated edit API accepted an in-place replacement

- [Swagger UI expansion can stall under a fixed test clock](swagger-ui-fixed-clock-expansion.md) — Swagger UI 5 and Playwright 1.62.1 · observed 2026-11-24 · keep Date.now advancing in API-reference tests

- [Godot viewport listeners can see an old Control size](godot-viewport-before-control-resize.md) — Godot 4.5.1 SubViewport and anchors · observed 2026-11-24 · update dependent geometry after the affected Control lays out its children

- [Godot JSON and literal numbers can compare unequal inside containers](godot-json-container-numeric-equality.md) — Godot 4.5.1 GDScript · observed 2026-11-24 · compare imported tile positions as integers
- [Codex commands can lose a background web server on exit](codex-exec-background-server-lifetime.md) — Codex desktop command tool on macOS · observed 2026-11-24 · verify the listener after the launcher returns

- [Godot reference-counted IDs can be negative](godot-refcounted-instance-id-sign.md) — Godot 4.5.1 GDScript · observed 2026-11-24 · compare live object identities without a positive-sign assumption

- [Vercel curl can create a persistent project automation key](vercel-curl-creates-project-automation-key.md) — Vercel CLI 50.32.5 on macOS · observed 2026-11-24 · a protected GET can select a new key as a deployment environment variable

- [Godot Web splash can copy imported texture pixels](godot-web-splash-imported-pixels.md) — Godot 4.5.1 Web exporter · observed 2026-11-23 · compare decoded export pixels when changing image formats

- [Connected presentation snapshots can omit image bytes](connected-presentation-snapshot-image-bytes.md) — Artifact Session presentations, runtime 26.1119.11507 · observed 2026-11-23 · validate exported media and rehydrate authorized originals when needed

- [Godot tween steps can return true after owner deletion is queued](godot-tween-queued-owner-custom-step.md) — Godot 4.5.1 Tween · observed 2026-11-21 · verify endpoint and actual cleanup separately from the step return

- [Godot stopped audio does not retain pause state](godot-stopped-audio-pause-state.md) — Godot 4.5.1 AudioStreamPlayer · observed 2026-11-21 · distinguish silent stopped voices from paused playback

- [Godot paused library growth can crash a later stop](godot-paused-library-growth-stop-crash.md) — Godot 4.5.1 AnimationPlayer · observed 2026-11-21 · stop before mutating the sampled animation library

- [Vercel fetch can misclassify an application 401](vercel-fetch-application-401.md) — connected Vercel fetch tool and CLI 50.32.5 · observed 2026-11-18 · inspect the application response through existing CLI authorization before changing protection

- [Supabase database advisors attempt TLS despite sslmode=disable](supabase-advisors-local-tls.md) — Supabase CLI 2.90.0 on macOS · observed 2026-11-18 · use TLS on the disposable test database

- [Supabase CLI can see projects absent from connected tools](supabase-cli-project-visibility.md) — Supabase connected tools and CLI 2.90.0 · observed 2026-11-17 · compare existing CLI access before concluding a project is inaccessible

- [YouTube Analytics can report on an explicit channel when MINE resolves elsewhere](youtube-analytics-explicit-channel-id.md) — YouTube Analytics API v2 and Data API v3 · observed 2026-11-15 · verify the intended channel by its exact ID

- [Vercel curl forwards its non-interactive flag to system curl](vercel-curl-non-interactive-flag.md) — Vercel CLI 65.0.0 native on macOS · observed 2026-11-09 · omit the flag for authenticated deployment checks

- [Mail providers handled unsigned SMTP probes differently](smtp-null-envelope-gmail-exchange.md) — inbound SMTP · observed 2026-11-07 · Gmail rejected a probe, Exchange Online queued probes that reached Junk or quarantine, and a consumer Outlook.com probe reached Junk

- [GitHub contribution calendars separate rolling and calendar years](github-contribution-calendar-default-window.md) — GitHub.com · observed 2026-11-05 · default grid includes leading week padding

- [PCO form selections use field-prefixed keys and option labels](pco-selected-options-response-shape.md) — People API 2025-07-17 · observed 2026-11-05 · resolve fixed options before aggregating referrals

- [Granola background actions can leave stale immediate snapshots](granola-background-action-stale-state.md) — Granola macOS through Codex Computer Use · observed 2026-11-05 · check fresh state and the connector before repeating a mutation

- [Vercel deployment timeouts can complete in the background](vercel-deployment-timeout-background-completion.md) — Vercel API / CLI 50.32.5 · observed 2026-11-05 · resolve the canonical alias and exact SHA before retrying

- [Uvicorn reloaders can outlive their workers after overlapping interrupts](uvicorn-reloader-overlapping-interrupts.md) — Uvicorn 0.36.0/concurrently 9.1.2 on macOS · observed 2026-11-05 · bound request shutdown and owned reloader-group cleanup separately

- [Godot exported wrappers need editable declarations for nested attachments](godot-export-instanced-attachments.md) — Godot 4.5.1 scene export · observed 2026-11-05 · project loading alone did not detect dropped sockets

- [Quaternius Standard base-character normal URIs are mismatched](quaternius-standard-eye-normal-uri.md) — Universal Base Characters Standard · observed 2026-11-05 · use the verified adjacent Godot normal textures

- [Godot physics-frame input pulses can erase attack edges](godot-physics-frame-input-pulses.md) — Godot 4.5.1 headless · observed 2026-11-04 · hold injected presses across full physics ticks

- [npm ci can clear a shared node_modules symlink target](npm-ci-node-modules-symlink-cleanup.md) — npm 11.19.1 / Node 24.22.2 on macOS · observed 2026-11-04 · unlink directory symlinks before clean installs

- [A direct Page token lookup can succeed when the managed-Page list is empty](graph-api-direct-page-token-lookup.md) — social platform Graph API v26.0 · observed 2026-11-04 · verify the derived token against the known Page ID

- [Hosted Windows ACL queries can exceed a ten-second deadline](windows-runner-acl-query-timeout.md) — Windows hosted runner / PowerShell 5 · observed 2026-11-03 · peer jobs passed; permission checks must still fail closed

- [CUA viewport overrides may affect a different bound tab](cua-viewport-selected-tab.md) — Codex desktop in-app browser · observed 2026-11-03 · measure the intended tab after setting its viewport

- [GitHub issue search can return ordinary issues for an is:pr query](github-issue-search-pr-qualifier.md) — Codex GitHub connector · observed 2026-11-01 · direct PR listing confirmed no open PRs

- [Chromium approvals above opaque iframes can miss input](chromium-sandbox-overlay-input.md) — Chromium 156 / Playwright 1.64.1 · observed 2026-10-31 · overlays missed parent events; permanently separate ingress controls passed measured workflows

- [Chromium Blob-only CSP does not disable WebRTC construction](chromium-csp-webrtc-construction.md) — Chromium 156 · observed 2026-10-31 · opaque sandbox permits an empty-ICE RTCPeerConnection; webrtc CSP directive is unrecognized; connectivity was not tested

- [DuckDB-Wasm Blob extension URLs need filename fragments](duckdb-wasm-blob-extension-entrypoint.md) — DuckDB-Wasm 1.32.0 / Chromium 156 · observed 2026-10-31 · signed JSON/Parquet readers run under Blob-only connect policy when fragments preserve entrypoint names

- [Bundled Python sandbox startup needs a literal root read](python-sandbox-root-read.md) — CPython 3.12.14 / macOS 27.0.1 · observed 2026-10-31 · filesystem allowlist needs the root directory itself; home data and network restrictions still hold

- [CUA live tab access can recover after a REPL reset](cua-browser-user-repl-reset.md) — Codex desktop · observed 2026-10-30 · browser.user unavailable cleared after resetting JavaScript handles and rebinding the same tab

- [Slack classifies uploaded .md by content, not extension](slack-md-upload-classification.md) — Slack · observed 2026-09-14 · non-ASCII bytes read as Binary; a few Pascal reserved words in prose read as Pascal; both hide the document

- [Godot background native capture can wait for redraw](godot-macos-background-capture.md) — Godot 4.5.1 / macOS 27.0.1 · observed 2026-10-29 · timers continue while frame_post_draw waits; explicit force_draw completes the capture

- [Godot headless MultiMesh readback returns defaults](godot-headless-multimesh-readback.md) — Godot 4.5.1 headless · observed 2026-10-29 · individual transform/color getters return defaults; bulk buffers retain submitted data

- [Godot initial timers can precede tween updates](godot-initial-timer-before-tween.md) — Godot 4.5.1 headless · observed 2026-10-29 · short startup timers are not evidence that new tweens advanced; observe process frames

- [Godot headless audio needs a mixer drain before immediate test exit](godot-headless-audio-shutdown.md) — Godot 4.5.1 headless · observed 2026-10-29 · imported WAV playback can survive one-frame shutdown; explicit stop plus 200 ms drain clears it

- [Godot sphere primitives include collapsed pole triangles](godot-spheremesh-collapsed-poles.md) — Godot 4.5.1 SphereMesh · observed 2026-10-29 · filter zero-area pole triples before strict topology/normal checks

- [Godot preload call site can retain visual resources at shutdown](godot-preload-shutdown-retention.md) — Godot 4.5.1 / Poem · observed 2026-10-30 · direct shared-backdrop preload leaks in this dependency graph; runtime load exits cleanly

- [Godot sandbox log rotation can crash before script startup](godot-sandbox-log-rotation.md) — Godot 4.5.1 / macOS sandbox · observed 2026-11-29 · explicit writable --log-file avoids the measured default-user-log failure

- [Godot billboard label bounds expand into cubes](godot-label-billboard-bounds.md) — Godot 4.5.1 headless · observed 2026-10-30 · culling AABBs overestimate lettering; generated triangles retain the text quad
- [Godot billboard sprite bounds expand into cubes](godot-sprite-billboard-bounds.md) — Godot 4.5.1 Sprite3D · observed 2026-12-12 · use the item rectangle for fitted mesh geometry

- [Godot headless pointer injection uses physical window coordinates](godot-headless-pointer-coordinates.md) — Godot 4.5.1 headless · observed 2026-10-30 · a 64×64 Window can back a 1440×900 logical viewport; explicit test Window sizing fixes dispatch

- [Godot headless gradient readback depends on early binding](godot-headless-gradient-readback.md) — Godot 4.5.1 headless · observed 2026-10-30 · early RID/material binding can produce null readback; later gradient changes can retain stale pixels

- [Godot paused crossfades need clock advancement](godot-paused-crossfade-seek.md) — Godot 4.5.1 AnimationPlayer · observed 2026-11-05 · seek-only paused sampling can retain the outgoing pose

## Retired

(none)
