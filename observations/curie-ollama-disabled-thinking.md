---
name: curie-ollama-disabled-thinking
description: Curie 0.17.8 with local Qwen3 4B did not reliably suppress reasoning through the SDK's disabled mode
metadata:
  type: observation
  group: agent-tools
  index: Curie with local Qwen3 could still emit reasoning with thinking disabled
  subject: Curie 0.17.8 / Claude Agent SDK / Ollama 0.24.0 on macOS
  observed: 2026-12-08
  status: active
  recheck_after_days: 14
---

## Observed

A Curie skill-tier turn using local Qwen3 4B still used its first 768 output tokens for a thinking block when the runner was configured with `CURIE_THINKING=disabled`.

## Evidence

The runner used Ollama's Anthropic-compatible Messages endpoint. With the stock Qwen3 template and a narrowed tool catalog, the SDK request record showed the 768-token limit and omitted the explicit thinking setting. The SDK assistant record showed a thinking block, a `max_tokens` stop and no tool call. Ollama's Anthropic conversion recognizes an explicit disabled thinking object, while its chat route can default capable models to thinking. [Ollama request conversion](https://github.com/ollama/ollama/blob/v0.24.0/anthropic/anthropic.go#L351)

A narrower character-count task completed with a local derivative template that closed the assistant's initial thinking marker. The model still emitted deliberation as ordinary text. The completed turn took 69 seconds. A compact non-thinking comparison returned an empty final reply, so model size alone did not establish a usable tool path.

## Re-check

Run a short synthetic MCP character-count turn in Curie's skill tier with the stock Qwen3 4B model, `CURIE_THINKING=disabled` and a 768-token output cap. Inspect the SDK request record for the thinking setting and the first assistant record for its block types, stop reason and tool call. Compare with the same request on an instruction model without a thinking mode.

## Apply

Measure the actual tool round trip before using a small local model for a timed demonstration. Prefer an instruction model that returns a tool call promptly for the selected task.

## History

- 2026-12-08 — Measured the stock and locally templated Qwen3 paths through Curie's released skill-tier runner.
