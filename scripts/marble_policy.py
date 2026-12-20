"""Opt-in evidence gates for autonomous personal saves and index-layout consideration."""
from hashlib import sha256
import importlib.util
from pathlib import Path

from marble_state import ROOT, budget, read_json, safe_relative

VALIDATIONS = {"explicit-user-preference", "reproduced-observation", "behavior-regression", "index-retrieval"}


def validate_automatic_save(root, paths, evidence_path):
    policy = read_json(root / "config/persistence.json", {})
    if not policy.get("automatic_saves"):
        raise ValueError("Automatic personal saves are disabled; enable them explicitly in config/persistence.json")
    permitted = set(policy.get("accepted_validations", [])) & VALIDATIONS
    evidence = read_json(evidence_path, {})
    claims = evidence.get("entries", {})
    for value in paths:
        relative = safe_relative(root, value)
        path = root / relative
        if not path.is_file() or path.is_symlink() or not relative.startswith(("memory/", "codex/memory/", "observations/")):
            raise ValueError("Automatic saves require individually validated regular memory or observation files")
        claim = claims.get(relative, {})
        if (claim.get("validation") not in permitted or claim.get("result") != "passed"
                or claim.get("sha256") != sha256(path.read_bytes()).hexdigest() or not claim.get("evidence")):
            raise ValueError(f"No matching positive validation evidence for {relative}")


def layout_candidates(root):
    folder = root / "observations"
    spec = importlib.util.spec_from_file_location("observation_index", ROOT / "scripts/build-index.py")
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)
    groups, _, _ = builder.load(folder)
    current = builder.render(folder)["INDEX.md"]
    baseline = len(current.encode())
    result = []
    for group in groups:
        if group["layout"] != "flat":
            continue
        candidate = builder.render(folder, overrides={group["id"]: "nested"})["INDEX.md"]
        size = len(candidate.encode())
        if size < baseline:
            result.append({"group": group["id"], "baseline_bytes": baseline, "candidate_bytes": size,
                           "saved_bytes": baseline-size, "requires_retrieval_evaluation": True})
    current_limits = budget(folder / "INDEX.md")
    return {"consider_restructuring": current_limits["bytes"] >= 20 * 1024 or current_limits["lines"] >= 160,
            "candidates": sorted(result, key=lambda item: item["saved_bytes"], reverse=True)}
