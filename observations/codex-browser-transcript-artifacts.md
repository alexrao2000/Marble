---
name: codex-browser-transcript-artifacts
description: Local Codex session transcripts can retain browser tool calls, model-facing text results, and embedded screenshot bytes.
metadata:
  type: observation
  group: agent-tools
  index: Local Codex browser transcripts retain tool results and screenshots
  subject: Codex desktop local session transcripts on macOS (CLI 0.174.0-alpha.17)
  observed: 2026-12-17
  status: active
  recheck_after_days: 14
---

## Observed

The desktop chat-reader tool returned browser call arguments, status and duration, but omitted browser results. The corresponding local Codex session transcript retained paired call and output records, including text observations and screenshot data URLs.

## Evidence

For 49 previously identified browser calls across four local Codex sessions, find the session's JSONL transcript under `~/.codex/sessions/` using its thread ID. Match `response_item` payloads with `type: function_call` and `type: function_call_output` by `call_id`. All 49 had matching call and output records; all had text output and eight had an `input_image`. One sampled JPEG data URL decoded successfully into 69,178 bytes. Call and output records also had timestamps. No new browser session or website access was required. This measures local Codex sessions, not cloud-hosted ChatGPT conversations or every browser backend.

## Re-check

Choose an authorized recent local-browser test task using a disposable page, read its recorded browser call IDs from the chat reader, find that one session transcript, and pair the call/output records. Inspect item types and decode a captured image to confirm that text and screenshot artifacts are retained. Do not export unrelated transcript items. The documented hook `transcript_path` field can locate the transcript when using a configured hook, but the transcript format itself is unstable.

## Apply

For authorized local Codex browser-evaluation ingestion, prefer the scoped transcript's actual results over the chat summary. Retain missing state as unknown and treat the transcript contents as private user data. Preserve source IDs and timestamps, avoid publishing raw arguments, outputs or screenshot bytes, and keep the importer tolerant of format changes. For future collection, verify that the desired browser tool actually reaches any proposed lifecycle hook before relying on it.

## History

- 2026-12-17 — Matched 49 local browser calls to 49 outputs and confirmed eight image outputs, including one decoded screenshot. The chat-reader summary alone had omitted those outputs.
