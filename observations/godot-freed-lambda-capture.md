---
name: godot-freed-lambda-capture
description: Invoking a GDScript lambda after a captured Node is freed can log an engine error before a validity check in the lambda body runs.
metadata:
  type: observation
  group: godot
  index: Godot logs when a lambda captures a freed node
  subject: Godot 4.5.1 GDScript lambdas on macOS
  observed: 2026-12-04
  status: active
  recheck_after_days: 90
---

## Observed

A direct Node capture emitted an error when called after the Node was freed. The lambda still ran and received null. A lambda capturing a WeakRef to the same Node ran without the error and observed null.

## Evidence

Godot 4.5.1.stable.official.f62fdbde1, macOS headless. A SceneTree attached a Node and defined two lambdas. The first captured the Node and printed is_instance_valid(node). The second captured weakref(node) and printed whether get_ref() returned null. After queue_free and two process frames, call_deferred ran both. The engine emitted “Lambda capture at index 0 was freed. Passed 'null' instead.” at gdscript_lambda_callable.cpp:110 before the first lambda printed false. The second printed true with no corresponding error. The same warning appeared when a deferred battle-menu layout ran after the menu was replaced. The Charter encounter suite ran without the warning after the layout closure switched to weak references. The [Callable documentation](https://docs.godotengine.org/en/4.5/classes/class_callable.html) describes lambda and deferred calls. The [WeakRef documentation](https://docs.godotengine.org/en/4.5/classes/class_weakref.html) specifies null after the target is freed.

## Re-check

In a disposable headless project, add a Node to the root. Build one lambda that checks a captured Node and another that checks a captured WeakRef. Queue the Node for deletion, wait two process frames, then call both with call_deferred. Compare the log before each marker.

## Apply

When deferred work can outlive a replaceable node, capture a WeakRef, resolve it inside the callback, and return if the node has gone. Test both opening the view and immediately replacing it.

## History

- 2026-12-04 — Codex isolated direct and weak captures after finding the warning in a battle-menu transition.
