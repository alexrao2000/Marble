---
name: playwright-webkit-304-route-fulfill
description: Playwright WebKit rejects a synthetic HTTP 304 from route.fulfill and accepts it from a local server
metadata:
  type: observation
  group: browsers
  index: Playwright WebKit rejects a synthetic 304 response
  subject: Playwright 1.62.1, bundled WebKit revision 2336, macOS
  observed: 2026-12-02
  status: active
  recheck_after_days: 30
---

## Observed

A WebKit browser test could send a conditional fetch but failed when its route
handler used `route.fulfill({ status: 304 })`. Playwright reported
`Cannot fulfill with redirect status: 304`. An HTTP server could return the
same 304 to the browser.

## Evidence

A Chromium context received 304 through the mocked route. The WebKit context
reached the matching route and Playwright rejected the synthetic status.
Both engines passed when the route continued to a loopback HTTP endpoint
that sent the 304 and its validation headers. The different port required
the endpoint to handle WebKit's CORS preflight and expose its response
headers.

## Re-check

Intercept a conditional fetch in headless WebKit and try to fulfill it with
304. Then continue the same fetch to a local server returning 304. Compare
the observed response status in each case.

## Apply

Use an actual HTTP response for WebKit tests that exercise 304. Prefer a
same-origin fixture. When overriding to another port, configure CORS for
that test origin and its conditional request and response headers.

## History

- 2026-12-02: Observed the synthetic 304 failure and verified the HTTP workaround in Chromium and WebKit.
