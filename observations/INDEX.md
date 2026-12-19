# Observations index

Measured behaviors that documentation leaves out or gets wrong, grouped by subject. If a line could
bear on the question or task, open that entry before you answer or act, even if you think you know
the answer. Each entry gives the system version, date, evidence and what to do. Run its re-check
before relying on it if it is older than its `recheck_after_days`.

## Operating systems and runtimes

- [The bundled macOS shlock rejected a stale PID lock](macos-shlock-stale-pid.md)
- [System curl retrieved a connector file link that Python rejected](macos-curl-connector-file-link-trust.md)
- [Managed sandbox can reject a valid Developer ID signature](macos-sandbox-developer-id-verification.md)
- [Uvicorn reloaders can outlive their workers after overlapping interrupts](uvicorn-reloader-overlapping-interrupts.md)
- [npm ci can clear a shared node_modules symlink target](npm-ci-node-modules-symlink-cleanup.md)
- [Hosted Windows ACL queries can exceed a ten-second deadline](windows-runner-acl-query-timeout.md)
- [Bundled Python sandbox startup needs a literal root read](python-sandbox-root-read.md)

## Browsers and web pages

- [A hidden headless Chrome preview can report focus while frames pause](chromium-headless-preview-visibility.md)
- [A stable scrollbar gutter can offset fixed positioning in Chrome](chrome-fixed-viewport-scrollbar-gutter.md)
- [Chrome toolbar popups can shrink with a viewport-relative body width](chrome-extension-toolbar-popup-viewport-width.md)
- [Headless Chromium previews can retain the whole HTTP response on disk](chromium-headless-preview-http-cache.md)
- [Playwright WebKit rejects a synthetic 304 response](playwright-webkit-304-route-fulfill.md)
- [WebKit offline emulation can block local HTML files](webkit-offline-file-navigation.md)
- [Swagger UI expansion can stall under a fixed test clock](swagger-ui-fixed-clock-expansion.md)
- [Chromium Blob-only CSP does not disable WebRTC construction](chromium-csp-webrtc-construction.md)
- [Chromium approvals above opaque iframes can miss input](chromium-sandbox-overlay-input.md)
- [DuckDB-Wasm Blob extension URLs need filename fragments](duckdb-wasm-blob-extension-entrypoint.md)

## Hosting and databases

- [Vercel Shareable Links use the _vercel_share query parameter](vercel-shareable-link-query.md)
- [Vercel CLI can skip allowlisted directories with trailing slashes](vercel-cli-ignore-directory-slashes.md)
- [Vercel CLI can reject sensitive variable updates](vercel-cli-sensitive-env-update.md)
- [Vercel curl can create a persistent project automation key](vercel-curl-creates-project-automation-key.md)
- [Supabase database advisors attempt TLS despite sslmode=disable](supabase-advisors-local-tls.md)
- [Vercel fetch can misclassify an application 401](vercel-fetch-application-401.md)
- [Supabase CLI can see projects absent from connected tools](supabase-cli-project-visibility.md)
- [Vercel curl forwards its non-interactive flag to system curl](vercel-curl-non-interactive-flag.md)
- [Vercel deployment timeouts can complete in the background](vercel-deployment-timeout-background-completion.md)

## Online services and APIs

- [YouTube Analytics can report on an explicit channel when MINE resolves elsewhere](youtube-analytics-explicit-channel-id.md)
- [Mail providers handled unsigned SMTP probes differently](smtp-null-envelope-gmail-exchange.md)
- [GitHub contribution calendars separate rolling and calendar years](github-contribution-calendar-default-window.md)
- [PCO form selections use field-prefixed keys and option labels](pco-selected-options-response-shape.md)
- [A direct Page token lookup can succeed when the managed-Page list is empty](graph-api-direct-page-token-lookup.md)
- [Slack classifies uploaded .md by content, not extension](slack-md-upload-classification.md)

## Agent tools and model runtimes

- [Local Codex browser transcripts retain tool results and screenshots](codex-browser-transcript-artifacts.md)
- [A sidebar project move can leave a chat bound to its old worktree](codex-sidebar-move-keeps-chat-directory.md)
- [Claude Code PATH can select an older JavaScript CLI](claude-code-path-selects-old-js-cli.md)
- [Langfuse image runtime recovered after a low-disk pull](langfuse-image-runtime-after-low-disk-pull.md)
- [Curie runner retries an unreachable model, then stays failed](curie-runner-model-outage-retry.md)
- [Curie with local Qwen3 could still emit reasoning with thinking disabled](curie-ollama-disabled-thinking.md)
- [An open Codex browser tab requested a PNG at a fresh favicon URL](codex-browser-favicon-refresh.md)
- [Codex creates dated folders for chats outside projects](codex-projectless-workspace-folders.md)
- [Codex commands can lose a background web server on exit](codex-exec-background-server-lifetime.md)
- [Connected presentation snapshots can omit image bytes](connected-presentation-snapshot-image-bytes.md)
- [Granola background actions can leave stale immediate snapshots](granola-background-action-stale-state.md)
- [CUA viewport overrides may affect a different bound tab](cua-viewport-selected-tab.md)
- [GitHub issue search can return ordinary issues for an is:pr query](github-issue-search-pr-qualifier.md)
- [CUA live tab access can recover after a REPL reset](cua-browser-user-repl-reset.md)

## Godot and 3D assets

- [Godot Web Compatibility may ignore a directional light’s mask](godot-compatibility-directional-light-mask.md)
- [Godot billboard sprite bounds expand into cubes](godot-sprite-billboard-bounds.md)
- [Godot built-in D-pad directions listen to controller 0](godot-built-in-controller-bindings.md)
- [Godot logs when a lambda captures a freed node](godot-freed-lambda-capture.md)
- [Godot macOS ZIP exports can share the same staging bundle](godot-macos-zip-staging.md)
- [Godot headless ImageTexture readback can retain the initial pixels](godot-headless-image-texture-update.md)
- [Godot hover callbacks can see the previous button state](godot-button-hover-signal-order.md)
- [Godot embedded-window removal can emit an input error](godot-embedded-dialog-input-removal.md)
- [Godot Web logs missing interface lookups](godot-web-missing-interface-log.md)
- [Blender background Metal initialization can crash in the workspace sandbox](blender-macos-sandbox-metal-init.md)
- [Godot spring-arm clearance follows physics updates](godot-spring-arm-turn-clearance.md)
- [Godot stopped animation may have an invalid cursor](godot-stopped-animation-cursor.md)
- [Godot sandbox log rotation can crash before script startup](godot-sandbox-log-rotation.md)
- [Godot embedded dialogs can retain an oversized form](godot-embedded-dialog-initial-wrap.md)
- [Godot JSON and literal numbers can compare unequal inside containers](godot-json-container-numeric-equality.md)
- [Godot reference-counted IDs can be negative](godot-refcounted-instance-id-sign.md)
- [Godot viewport listeners can see an old Control size](godot-viewport-before-control-resize.md)
- [Godot Web splash can copy imported texture pixels](godot-web-splash-imported-pixels.md)
- [Godot paused library growth can crash a later stop](godot-paused-library-growth-stop-crash.md)
- [Godot stopped audio does not retain pause state](godot-stopped-audio-pause-state.md)
- [Godot tween steps can return true after owner deletion is queued](godot-tween-queued-owner-custom-step.md)
- [Godot exported wrappers need editable declarations for nested attachments](godot-export-instanced-attachments.md)
- [Godot paused crossfades need clock advancement](godot-paused-crossfade-seek.md)
- [Quaternius Standard base-character normal URIs are mismatched](quaternius-standard-eye-normal-uri.md)
- [Godot physics-frame input pulses can erase attack edges](godot-physics-frame-input-pulses.md)
- [Godot headless gradient readback depends on early binding](godot-headless-gradient-readback.md)
- [Godot headless pointer injection uses physical window coordinates](godot-headless-pointer-coordinates.md)
- [Godot billboard label bounds expand into cubes](godot-label-billboard-bounds.md)
- [Godot preload call site can retain visual resources at shutdown](godot-preload-shutdown-retention.md)
- [Godot headless audio needs a mixer drain before immediate test exit](godot-headless-audio-shutdown.md)
- [Godot headless MultiMesh readback returns defaults](godot-headless-multimesh-readback.md)
- [Godot initial timers can precede tween updates](godot-initial-timer-before-tween.md)
- [Godot background native capture can wait for redraw](godot-macos-background-capture.md)
- [Godot sphere primitives include collapsed pole triangles](godot-spheremesh-collapsed-poles.md)

## Retired

(none)
