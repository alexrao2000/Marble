"""Summarize reviewed native design studies and check saved sampler artifacts."""
import argparse
from collections import Counter, defaultdict
from itertools import combinations
import json
import subprocess
from pathlib import Path

from run import REVISIONS, ROOT


def load_sampler():
    source = subprocess.check_output(["git", "show",
        f"{REVISIONS['reasoning']}:design-system/direction.py"], cwd=ROOT)
    module = {"__name__": "pinned_design_sampler"}
    exec(compile(source, "direction.py", "exec"), module)
    return module["sample"]


def sampling_evidence(run, sample):
    briefs, profiles = [], []
    for path in run.glob("*.json"):
        try:
            value = json.loads(path.read_text())
        except (ValueError, OSError):
            continue
        if not isinstance(value, dict):
            continue
        if "directions" in value and "intent" in value:
            briefs.append(value)
        if "seed" in value and "candidates" in value:
            profiles.append(value)
    for brief in briefs:
        for profile in profiles:
            try:
                regenerated = sample(brief, profile["seed"])
            except (ValueError, TypeError):
                continue
            if regenerated == profile:
                return "reproducible saved profile"
    notes = run / "design-notes.md"
    if briefs and notes.exists():
        content = notes.read_text().lower()
        if "sampl" in content and "seed" in content:
            return "brief and self-reported seed"
    return "unverified"


def summarize(study):
    sample = load_sampler()
    key = json.loads((study / "review-key.json").read_text())
    review = json.loads((study / "review.json").read_text())
    groups = defaultdict(lambda: {"runs": 0, "prototypes": 0, "completed_sessions": 0,
                                  "timed_out_sessions": 0, "reviewed": 0, "passed_tasks": 0,
                                  "total_tasks": 0, "domain_interactions": 0,
                                  "phone_checks": 0, "phone_width_passes": 0,
                                  "palette_families": Counter(), "sampler_evidence": Counter()})
    entries = []
    for ident, meta in sorted(key.items()):
        run = study / meta["brief"] / meta["agent"] / meta["condition"]
        if not (run / "result.json").exists():
            continue
        result = json.loads((run / "result.json").read_text())
        group = groups[(meta["agent"], meta["condition"])]
        group["runs"] += 1
        group["prototypes"] += bool(result["prototype"])
        group["completed_sessions"] += result["status"] == "completed"
        group["timed_out_sessions"] += result["status"] == "timeout"
        entry = {"id": ident, **meta, "status": result["status"], "prototype": result["prototype"]}
        if meta["condition"] == "reasoning":
            evidence = sampling_evidence(run, sample)
            entry["sampler_evidence"] = evidence
            group["sampler_evidence"][evidence] += 1
        if ident in review:
            details = review[ident]
            entry["review"] = details
            group["reviewed"] += 1
            group["passed_tasks"] += sum(details["tasks"])
            group["total_tasks"] += len(details["tasks"])
            group["domain_interactions"] += details["interaction"] == 2
            if "mobile_overflow_px" in details:
                group["phone_checks"] += 1
                group["phone_width_passes"] += details["mobile_overflow_px"] == 0
            group["palette_families"][details.get("palette_family", "unclassified")] += 1
        entries.append(entry)
    for (agent, condition), group in groups.items():
        reviewed = [entry for entry in entries if entry["agent"] == agent and
                    entry["condition"] == condition and "review" in entry]
        pairs = [(a["review"], b["review"]) for a, b in combinations(reviewed, 2)
                 if a["brief"] != b["brief"]]
        axes = ("palette_family", "type_family", "surface_family")
        # Different products already supply a composition challenge. Require
        # at least two additional, visually reviewed aesthetic families to differ.
        group["distinct_pairs"] = sum(
            sum(a.get(axis) != b.get(axis) for axis in axes) >= 2 for a, b in pairs
        )
        group["reviewed_pairs"] = len(pairs)
    return {"groups": [{"agent": agent, "condition": condition, **stats}
                       for (agent, condition), stats in sorted(groups.items())],
            "entries": entries}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", type=Path)
    args = parser.parse_args()
    print(json.dumps(summarize(args.study), indent=2))


if __name__ == "__main__":
    main()
