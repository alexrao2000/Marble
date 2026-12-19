---
name: curie-runner-model-outage-retry
description: Curie's skill-tier runner kept retrying an unreachable model endpoint for minutes, then stayed in classified-failure
metadata:
  type: observation
  group: agent-tools
  index: Curie runner retries an unreachable model, then stays failed
  subject: Curie 0.17.8 skill-tier runner with an Anthropic-compatible base URL override
  observed: 2026-12-09
  status: active
  recheck_after_days: 30
---

## Observed

When the model endpoint behind `ANTHROPIC_BASE_URL` returned 502 (connection refused upstream), one turn retried the model call about every 35 seconds for several minutes. Afterwards `/status` reported `classified-failure` with empty `tool_access`, and later turns did not recover until the runner was replaced with `curie skill down` and `curie skill up`.

## Evidence

A local translating proxy logged each retried call with its error. The runner's `/status` read `{"status": "classified-failure", "ready": true, "turn_active": false, "tool_access": []}` after the turn ended.

## Re-check

Point a skill-tier runner at a proxy that returns 502, send one message, and read `/status` after the turn ends. Then send a second message with the endpoint healthy.

## Apply

In a live demo, show model errors as they happen and restart the runner after any model outage instead of waiting on the turn.

## History

- 2026-12-09 — Measured through a local OpenAI translating proxy.
