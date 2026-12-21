"""Present full-viewport comparison captures from a focused design replay."""
import argparse
import html
import json
from pathlib import Path

from gallery import protected, STYLE
from run import BRIEFS


def build(previous, study, output):
    output.mkdir(parents=True, exist_ok=True)
    briefs = {brief["id"]: brief["name"] for brief in json.loads(BRIEFS.read_text())}
    results = [json.loads(path.read_text()) for path in sorted(study.glob("*/*/skills/result.json"))]
    review_path = study / "contrast-review.json"
    reviews = json.loads(review_path.read_text()) if review_path.exists() else {}
    sections = []
    for agent in sorted({result["agent"] for result in results}):
        agent_name = "Claude Code" if agent == "claude" else "Codex"
        sections.append(f'<section><h2>{agent_name}</h2>')
        pair_review = reviews.get("pairs", {}).get(agent)
        if pair_review:
            sections.append(f'<p class="muted">{html.escape(pair_review)}</p>')
        for generation, root, title in (("previous", previous, "Previous Skills Study"), ("replay", study, "Composition Replay")):
            cards = []
            for result in results:
                if result["agent"] != agent:
                    continue
                brief = result["brief"]
                run = root / brief / agent / "skills"
                source = run / "index.html"
                ident = f"{agent}-{brief}-{generation}"
                folder = output / ident
                folder.mkdir(exist_ok=True)
                heading = html.escape(briefs[brief])
                if source.exists():
                    (folder / "index.html").write_text(protected(source.read_text()), encoding="utf-8")
                    screenshot = output / "shots" / f"{ident}.jpg"
                    picture = (f'<a href="{ident}/index.html"><img class="shot" src="shots/{ident}.jpg" alt="Full desktop view of {heading}"></a>'
                               if screenshot.exists() else f'<iframe title="{heading}" sandbox="allow-scripts" src="{ident}/index.html"></iframe>')
                    review = reviews.get(ident, {})
                    caption = review.get("notes", "")
                    details = f'<p class="muted">{html.escape(caption)}</p>' if caption else ""
                    family = (result.get("visual_family_draw") or "").replace("-", " ").title()
                    state = (f'<span class="muted">{html.escape(family)}, {html.escape(result["status"].title())} Run</span>'
                             if generation == "replay" else "")
                    cards.append(f'<article><div class="meta"><h3>{heading}</h3>{state}</div>{picture}<div class="links"><a href="{ident}/index.html">Open Prototype</a>{details}</div></article>')
                else:
                    cards.append(f'<article><div class="meta"><h3>{heading}</h3></div><div class="missing">No Prototype</div></article>')
            sections.append(f'<h3>{title}</h3><div class="grid">{"".join(cards)}</div>')
        sections.append('</section>')
    note = ('<p class="muted">The earlier interfaces shared warm, light neutral fields and similar panel compositions. '
            'The replay gives both agents an identical seeded family draw for each product. Compare the full-screen silhouette, '
            'dominant working area and surfaces independently of control-level compliance.</p>')
    (output / "index.html").write_text(f'<!doctype html><html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Composition Replay</title><style>{STYLE}</style></head><body><header><h1>Composition Replay</h1>{note}</header><main>{"".join(sections)}</main></body></html>')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--previous", type=Path, required=True)
    parser.add_argument("--study", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    build(args.previous, args.study, args.out)


if __name__ == "__main__":
    main()
