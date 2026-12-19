# Hosting and databases

Active observations about Vercel deployments, CLI and protection; Supabase.

- [Vercel Shareable Links use the _vercel_share query parameter](../vercel-shareable-link-query.md) — Vercel Deployment Protection · observed 2026-12-02 · keep access scoped to the tested deployment
- [Vercel CLI can skip allowlisted directories with trailing slashes](../vercel-cli-ignore-directory-slashes.md) — Vercel CLI 65.0.0 on macOS · observed 2026-11-24 · write directory exceptions without a trailing slash
- [Vercel CLI can reject sensitive variable updates](../vercel-cli-sensitive-env-update.md) — Vercel CLI 50.32.5 on macOS · observed 2026-11-24 · the authenticated edit API accepted an in-place replacement
- [Vercel curl can create a persistent project automation key](../vercel-curl-creates-project-automation-key.md) — Vercel CLI 50.32.5 on macOS · observed 2026-11-24 · a protected GET can select a new key as a deployment environment variable
- [Vercel fetch can misclassify an application 401](../vercel-fetch-application-401.md) — connected Vercel fetch tool and CLI 50.32.5 · observed 2026-11-18 · inspect the application response through existing CLI authorization before changing protection
- [Supabase database advisors attempt TLS despite sslmode=disable](../supabase-advisors-local-tls.md) — Supabase CLI 2.90.0 on macOS · observed 2026-11-18 · use TLS on the disposable test database
- [Supabase CLI can see projects absent from connected tools](../supabase-cli-project-visibility.md) — Supabase connected tools and CLI 2.90.0 · observed 2026-11-17 · compare existing CLI access before concluding a project is inaccessible
- [Vercel curl forwards its non-interactive flag to system curl](../vercel-curl-non-interactive-flag.md) — Vercel CLI 65.0.0 native on macOS · observed 2026-11-09 · omit the flag for authenticated deployment checks
- [Vercel deployment timeouts can complete in the background](../vercel-deployment-timeout-background-completion.md) — Vercel API / CLI 50.32.5 · observed 2026-11-05 · resolve the canonical alias and exact SHA before retrying
