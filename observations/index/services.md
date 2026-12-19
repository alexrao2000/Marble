# Online services and APIs

Active observations about Slack, GitHub pages, YouTube, email delivery, social and People APIs.

- [YouTube Analytics can report on an explicit channel when MINE resolves elsewhere](../youtube-analytics-explicit-channel-id.md) — YouTube Analytics API v2 and Data API v3 · observed 2026-11-15 · verify the intended channel by its exact ID
- [Mail providers handled unsigned SMTP probes differently](../smtp-null-envelope-gmail-exchange.md) — inbound SMTP · observed 2026-11-07 · Gmail rejected a probe, Exchange Online queued probes that reached Junk or quarantine, and a consumer Outlook.com probe reached Junk
- [GitHub contribution calendars separate rolling and calendar years](../github-contribution-calendar-default-window.md) — GitHub.com · observed 2026-11-05 · default grid includes leading week padding
- [PCO form selections use field-prefixed keys and option labels](../pco-selected-options-response-shape.md) — People API 2025-07-17 · observed 2026-11-05 · resolve fixed options before aggregating referrals
- [A direct Page token lookup can succeed when the managed-Page list is empty](../graph-api-direct-page-token-lookup.md) — social platform Graph API v26.0 · observed 2026-11-04 · verify the derived token against the known Page ID
- [Slack classifies uploaded .md by content, not extension](../slack-md-upload-classification.md) — Slack · observed 2026-09-14 · non-ASCII bytes read as Binary; a few Pascal reserved words in prose read as Pascal; both hide the document
