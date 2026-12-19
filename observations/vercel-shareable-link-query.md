---
name: vercel-shareable-link-query
description: A Vercel deployment share link sets its access cookie through the _vercel_share query parameter
metadata:
  type: observation
  group: hosting
  index: Vercel Shareable Links use the _vercel_share query parameter
  subject: Vercel Deployment Protection shareable links
  observed: 2026-12-02
  status: active
  recheck_after_days: 30
---

## Observed

An unpromoted deployment accepted its temporary Shareable Link secret through
the `_vercel_share` query parameter. Vercel returned a same-origin 307 and set
its access cookie. The browser could then authenticate to the application.

## Evidence

The deployment-specific API returned a secret with the shareable-link scope
and a five-minute expiry. The same secret in `vercel-share` and
`__vercel_share` led to the Vercel sign-in redirect. The accepted query set
the access cookie, and normal requests in the same cookie jar reached the
application. The secret was revoked and the project protection stayed enabled.

## Re-check

On an authorized test deployment, create a short-lived Shareable Link. Check
the generated link or send one request with the parameter and a private cookie
jar. Confirm the same-origin redirect and that subsequent requests reach the
application. Revoke the test link and remove the local cookie jar.

## Apply

Keep the link and cookies private. Use a single deployment and an explicit
expiry for tests that need scoped access. Verify application sign-in separately.

## History

- 2026-12-02 — Measured the accepted parameter and verified link revocation.
