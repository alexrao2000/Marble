---
name: godot-web-missing-interface-log
description: Godot 4.5.1 Web emits an engine error when JavaScriptBridge.get_interface probes an unset window property.
metadata:
  type: observation
  group: godot
  index: Godot Web logs missing interface lookups
  subject: Godot 4.5.1 Web JavaScriptBridge and browser logs
  observed: 2026-12-02
  status: active
  recheck_after_days: 90
---

## Observed

A get_interface lookup for a browser global that had not yet been registered produced an engine error and returned an empty reference. The project could still register the object and complete the operation.

## Evidence

On a fresh exported Poem page in headless Chromium, the first Open JSON file action probed poemCampaignFiles before evaluating its script. The console emitted No interface 'poemCampaignFiles' registered. The empty-reference branch registered the file picker, which then accepted a local draft through the same action. The [Godot 4.5.1 source](https://github.com/godotengine/godot/blob/4.5.1-stable/platform/web/javascript_bridge_singleton.cpp#L292-L305) shows the fail-and-return path. The [class documentation](https://docs.godotengine.org/en/4.5/classes/class_javascriptbridge.html#class-javascriptbridge-method-get-interface) specifies a valid window property and omits the console behavior for a missing one.

## Re-check

With a fresh Web export, call get_interface for a unique unset property name. Record the returned value and console output. Then register an object at the property through JavaScriptBridge.eval with global execution enabled and repeat the lookup.

## Apply

Register the browser object before asking for the interface. An idempotent installer permits repeated calls without replacing a shared object or its in-flight request state.

## History

- 2026-12-02 — Codex traced the first-open console error in Poem's real exported campaign-file picker.
