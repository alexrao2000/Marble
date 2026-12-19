# Browsers and web pages

Active observations about Chrome, Chromium, WebKit, Playwright, extensions, CSP, browser-side libraries.

- [A stable scrollbar gutter can offset fixed positioning in Chrome](../chrome-fixed-viewport-scrollbar-gutter.md) — Chrome 158.0.8127.109 on macOS · observed 2026-12-12 · compare a fixed rectangle with and without a stable root gutter
- [A hidden headless Chrome preview can report focus while frames pause](../chromium-headless-preview-visibility.md) — Chrome for Testing 156.0.8078.4 on macOS · observed 2026-12-13 · compare visibility and interval counts before and after activating the target
- [Chrome toolbar popups can shrink with a viewport-relative body width](../chrome-extension-toolbar-popup-viewport-width.md) — Chrome 158.0.8127.109 on macOS · observed 2026-12-11 · compare two CSS width declarations using an actual toolbar popup
- [Headless Chromium previews can retain the whole HTTP response on disk](../chromium-headless-preview-http-cache.md) — Chrome for Testing 156.0.8078.4 on macOS · observed 2026-12-11 · compare disposable profile cache sizes with and without no-store
- [Playwright WebKit rejects a synthetic 304 response](../playwright-webkit-304-route-fulfill.md) — Playwright 1.62.1 · observed 2026-12-02 · return 304 from a loopback HTTP fixture
- [WebKit offline emulation can block local HTML files](../webkit-offline-file-navigation.md) — Playwright WebKit 26.5 on macOS · observed 2026-12-01 · open local files in a normal context and intercept HTTP requests
- [Swagger UI expansion can stall under a fixed test clock](../swagger-ui-fixed-clock-expansion.md) — Swagger UI 5 and Playwright 1.62.1 · observed 2026-11-24 · keep Date.now advancing in API-reference tests
- [Chromium approvals above opaque iframes can miss input](../chromium-sandbox-overlay-input.md) — Chromium 156 / Playwright 1.64.1 · observed 2026-10-31 · overlays missed parent events; permanently separate ingress controls passed measured workflows
- [Chromium Blob-only CSP does not disable WebRTC construction](../chromium-csp-webrtc-construction.md) — Chromium 156 · observed 2026-10-31 · opaque sandbox permits an empty-ICE RTCPeerConnection; webrtc CSP directive is unrecognized; connectivity was not tested
- [DuckDB-Wasm Blob extension URLs need filename fragments](../duckdb-wasm-blob-extension-entrypoint.md) — DuckDB-Wasm 1.32.0 / Chromium 156 · observed 2026-10-31 · signed JSON/Parquet readers run under Blob-only connect policy when fragments preserve entrypoint names
