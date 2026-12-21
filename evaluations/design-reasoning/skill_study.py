"""Review native skill activation and rendered design evidence on matched briefs."""
import argparse
from collections import Counter, defaultdict
import html
import json
from pathlib import Path
import random
import sys

from gallery import protected, STYLE
from run import BRIEFS, MODELS, ROOT

sys.path.insert(0, str(ROOT / "scripts"))
from marble_access import skill_activations
from marble_skill_use import claude_events, codex_events

SKILLS = ("compact-metadata", "aligned-dropdowns")
AXES = ("title_case", "compact_metadata", "formatting", "separators", "depth", "dropdowns", "content_hierarchy")


def evidence(run, agent):
    trace = run / "native-transcript.jsonl"
    stream = run / "native-output.jsonl"
    models, discovered = set(), set()
    if stream.exists():
        for line in stream.open():
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if row.get("type") == "system" and row.get("subtype") == "init":
                models.add(row.get("model"))
                discovered.update(name for name in row.get("skills", []) if name in SKILLS)
            if row.get("type") == "assistant":
                models.add(row.get("message", {}).get("model"))
    activations = []
    if trace.exists():
        reader = claude_events if agent == "claude" else codex_events
        activations = [row for row in skill_activations(list(reader(trace))) if row["skill"] in SKILLS]
        models.update(row.get("model") for row in activations)
        if agent == "codex":
            for line in trace.open():
                if '"turn_context"' not in line:
                    continue
                try:
                    row = json.loads(line)
                    if row.get("type") == "turn_context":
                        models.add(row.get("payload", {}).get("model"))
                except ValueError:
                    continue
    counts = Counter((row["skill"], row["method"]) for row in activations)
    return {"models": sorted(model for model in models if model), "discovered": sorted(discovered),
            "trace_available": trace.exists(), "skills": {name: {
                "native": counts[name, "native-invocation"], "observed": counts[name, "skill-read"]
            } for name in SKILLS}}


def prepare(old, study, output, labeled=False):
    output.mkdir(parents=True, exist_ok=True)
    briefs = json.loads(BRIEFS.read_text())
    jobs = [(brief["id"], agent, condition) for brief in briefs for agent in MODELS
            for condition in ("reasoning", "skills")]
    random.Random(902).shuffle(jobs)
    mapping = {f"sample-{i+1:02d}": {"brief": b, "agent": a, "condition": c}
               for i, (b, a, c) in enumerate(jobs)}
    (study / "skill-review-key.json").write_text(json.dumps(mapping, indent=2))
    summary_path = study / "skill-summary.json"
    summary = json.loads(summary_path.read_text()) if labeled and summary_path.exists() else None
    sections = []
    for brief in briefs:
        cards = []
        for ident, meta in mapping.items():
            if meta["brief"] != brief["id"]:
                continue
            run = (study if meta["condition"] == "skills" else old) / brief["id"] / meta["agent"] / meta["condition"]
            source = run / "index.html"
            label = ident if not labeled else f"{meta['agent'].title()} — {'Skills Enabled' if meta['condition'] == 'skills' else 'Previous Guide'}"
            if source.exists():
                folder = output / ident
                folder.mkdir(exist_ok=True)
                (folder / "index.html").write_text(protected(source.read_text()), encoding="utf-8")
                path = ident + "/index.html"
                details = ""
                if summary:
                    evaluation = next((entry for entry in summary["entries"] if entry["id"] == ident), {})
                    details = '<p class="muted">' + html.escape(evaluation.get("review", {}).get("notes", "")) + '</p>'
                cards.append(f'<article><div class="meta"><h3>{html.escape(label)}</h3></div><iframe title="{ident}" sandbox="allow-scripts" src="{path}" loading="lazy"></iframe><div class="links"><a href="{path}">Open Prototype</a>{details}</div></article>')
            else:
                cards.append(f'<article><div class="meta"><h3>{html.escape(label)}</h3></div><div class="missing">No Prototype</div></article>')
        sections.append(f'<section><h2>{html.escape(brief["name"])}</h2><div class="grid">{"".join(cards)}</div></section>')
    table = ""
    if summary:
        heads = ["Agent / Condition", "Model", "Compact Skill", "Dropdown Skill", "Title Case", "Metadata", "Formats", "Separators", "Depth", "Dropdowns", "Name/Value Hierarchy"]
        rows = []
        for group in summary["groups"]:
            cells = [f"{group['agent'].title()} / {group['condition']}", ", ".join(group["models"]) or f"{MODELS[group['agent']]} (Requested)"]
            for name in SKILLS:
                item = group["activation"][name]
                cells.append(f"{item['sessions']}/{group['runs']}" if group["condition"] == "skills" else "Unavailable")
            for axis in AXES:
                item = group["review"][axis]
                score = f"{item['pass']}/{item['applicable']}" if item["applicable"] else "—"
                if item.get("unverified"):
                    score += f" ({item['unverified']} Unverified)"
                cells.append(score)
            rows.append('<tr>' + ''.join(f'<td>{html.escape(cell)}</td>' for cell in cells) + '</tr>')
        table = '<section class="summary"><h2>Measured Compliance</h2><p>Full passes / applicable prototypes. Skill counts are sessions with successful native or explicit-read evidence. Earlier guide runs lacked skill instrumentation. Name/value hierarchy is a supplementary review of representative repeated fields, added after the study was frozen.</p><div class="table-wrap"><table><thead><tr>' + ''.join(f'<th>{h}</th>' for h in heads) + '</tr></thead><tbody>' + ''.join(rows) + '</tbody></table></div></section>'
    (output / "index.html").write_text(f'<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Design Skills Evaluation</title><style>{STYLE}</style></head><body><header><h1>Design Skills Evaluation</h1></header><main>{table}{"".join(sections)}</main></body></html>')
    return mapping


def summarize(old, study):
    mapping = json.loads((study / "skill-review-key.json").read_text())
    reviews = json.loads((study / "skill-review.json").read_text())
    entries, groups = [], defaultdict(list)
    for ident, meta in mapping.items():
        run = (study if meta["condition"] == "skills" else old) / meta["brief"] / meta["agent"] / meta["condition"]
        result_path = run / "result.json"
        result = json.loads(result_path.read_text()) if result_path.exists() else {}
        entry = {"id": ident, **meta, "status": result.get("status", "missing"), "prototype": (run / "index.html").exists(),
                 "activation": evidence(run, meta["agent"]), "review": reviews.get(ident, {})}
        entries.append(entry)
        groups[meta["agent"], meta["condition"]].append(entry)
    stats = []
    for (agent, condition), rows in sorted(groups.items()):
        models = sorted({model for r in rows for model in r["activation"]["models"]})
        activation = {name: {"sessions": sum(bool(r["activation"]["skills"][name]["native"] or r["activation"]["skills"][name]["observed"]) for r in rows),
                       "native": sum(r["activation"]["skills"][name]["native"] for r in rows),
                       "observed": sum(r["activation"]["skills"][name]["observed"] for r in rows)} for name in SKILLS}
        review = {}
        for axis in AXES:
            ratings = Counter(r["review"].get(axis, "unreviewed") for r in rows)
            review[axis] = {**dict(ratings), "pass": ratings["pass"], "applicable": sum(ratings[name] for name in ("pass", "partial", "fail"))}
        stats.append({"agent": agent, "condition": condition, "runs": len(rows), "models": models,
                      "prototypes": sum(r["prototype"] for r in rows), "completed": sum(r["status"] == "completed" for r in rows),
                      "activation": activation, "review": review,
                      "task_checks": sum(len(r["review"].get("tasks", [])) for r in rows),
                      "tasks_passed": sum(sum(r["review"].get("tasks", [])) for r in rows),
                      "phone_width_passes": sum(r["review"].get("mobile_overflow_px") == 0 for r in rows),
                      "desktop_dots": sum(r["review"].get("desktop_dots", 0) for r in rows),
                      "dropdown_count": sum(r["review"].get("dropdown_count", 0) for r in rows),
                      "dropdown_aligned": sum(r["review"].get("dropdown_aligned", 0) for r in rows)})
    return {"groups": stats, "entries": entries}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--previous", type=Path, required=True)
    parser.add_argument("--study", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--summarize", action="store_true")
    args = parser.parse_args()
    prepare(args.previous, args.study, args.out)
    if args.summarize:
        summary = summarize(args.previous, args.study)
        (args.study / "skill-summary.json").write_text(json.dumps(summary, indent=2))
        prepare(args.previous, args.study, args.out, labeled=True)
        print(json.dumps(summary["groups"], indent=2))


if __name__ == "__main__":
    main()
