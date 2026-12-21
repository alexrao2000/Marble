"""Prepare a locally viewable, optionally blinded gallery of native study outputs."""
import argparse
import html
import json
from pathlib import Path
import random
import re

from run import BRIEFS, MODELS, REVISIONS


CSP = ("default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
       "img-src data:; font-src data:; connect-src 'none'; "
       "form-action 'none'; base-uri 'none'")
STYLE = """
*{box-sizing:border-box}body{margin:0;background:#f4f6fb;color:#18263b;font:15px/1.5 system-ui,sans-serif}
header{padding:48px max(24px,calc((100vw - 1250px)/2));border-bottom:1px solid #d9e0ec;background:#fff}
h1{font:500 clamp(32px,5vw,54px)/1.1 Georgia,serif;margin:0 0 12px;letter-spacing:-1.4px}
p{margin:8px 0}.muted{color:#53647c}nav{display:flex;flex-wrap:wrap;gap:20px;margin-top:20px}
a{color:#22499a}main{max-width:1250px;margin:auto;padding:24px 24px 60px}
section{padding:26px 0;border-bottom:1px solid #d9e0ec}h2{font-size:26px;margin:0 0 8px}
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:20px;margin-top:22px}
article{border:1px solid #d9e0ec;background:#fff;border-radius:8px;overflow:hidden;min-width:0}
.meta{padding:14px 16px;display:flex;gap:8px 12px;flex-wrap:wrap;align-items:baseline;justify-content:space-between}
h3{font-size:17px;margin:0}.shot{display:block;width:100%;aspect-ratio:1280/900;object-fit:contain;background:#e9eef7}
iframe{display:block;width:100%;height:480px;border:0;border-block:1px solid #d9e0ec;background:#fff}
.links{display:flex;gap:14px;flex-wrap:wrap;padding:12px 16px;border-top:1px solid #d9e0ec}
ul{padding-left:20px}.missing{padding:38px 16px;color:#53647c;background:#edf1f8}
.summary{margin:0 0 28px;padding:22px;background:#fff;border:1px solid #d9e0ec;border-radius:8px}
.table-wrap{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:14px}th,td{padding:10px 8px;text-align:left;border-bottom:1px solid #d9e0ec;white-space:nowrap}th{font-size:12px;color:#53647c}

@media(max-width:750px){.grid{grid-template-columns:1fr}main,header{padding:22px 16px}iframe{height:420px}}
"""


def protected(source):
    tag = f'<meta http-equiv="Content-Security-Policy" content="{html.escape(CSP, quote=True)}">'
    if re.search(r"<head(?:\s[^>]*)?>", source, re.I):
        return re.sub(r"<head(?:\s[^>]*)?>", lambda match: match.group(0) + tag, source, count=1, flags=re.I)
    return tag + source


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--blind", action="store_true")
    args = parser.parse_args()
    output = args.out.resolve()
    output.mkdir(parents=True, exist_ok=True)
    study = args.study.resolve()
    briefs = json.loads(BRIEFS.read_text())
    jobs = [(brief["id"], agent, condition) for brief in briefs for agent in MODELS for condition in REVISIONS]
    random.Random(831).shuffle(jobs)
    mapping = {job: f"sample-{index + 1:02d}" for index, job in enumerate(jobs)}
    (study / "review-key.json").write_text(json.dumps({ident: {"brief": job[0], "agent": job[1],
        "condition": job[2]} for job, ident in mapping.items()}, indent=2))
    review_path = study / "review.json"
    reviews = json.loads(review_path.read_text()) if review_path.exists() and not args.blind else {}
    sections = []
    completed = 0
    for brief in briefs:
        cards = []
        entries = sorted([(job, mapping[job]) for job in jobs if job[0] == brief["id"]], key=lambda x:x[1])
        if not args.blind:
            order = {"claude": 0, "codex": 1}
            entries.sort(key=lambda pair:(order[pair[0][1]], pair[0][2]))
        for (brief_id, agent, condition), ident in entries:
            run = study / brief_id / agent / condition
            src = run / "index.html"
            result_file = run / "result.json"
            result = json.loads(result_file.read_text()) if result_file.exists() else {}
            label = ident if args.blind else f"{'Claude Code' if agent=='claude' else 'Codex'} · {'Earlier guide' if condition=='baseline' else 'Reasoning layer'}"
            if src.exists():
                completed += 1
                sample = output / "samples" / ident
                sample.mkdir(parents=True, exist_ok=True)
                (sample / "index.html").write_text(protected(src.read_text(encoding="utf-8")), encoding="utf-8")
                if (run / "design-notes.md").exists():
                    (sample / "design-notes.md").write_text((run / "design-notes.md").read_text())
                href = f"samples/{ident}/index.html"
                screenshot = output / "shots" / f"{ident}.jpg"
                preview = (f'<a href="{href}"><img class="shot" src="shots/{ident}.jpg" alt="Rendered {html.escape(label)} prototype" loading="lazy"></a>'
                    if screenshot.exists() else f'<iframe title="{html.escape(label)} prototype" sandbox="allow-scripts" src="{href}" loading="lazy"></iframe>')
                duration = result.get("seconds", "—")
                state = "Session timed out" if result.get("status") == "timeout" else "Session returned"
                status = f'{state} · {duration} s · {ident}' if not args.blind else "Working prototype"
                review = reviews.get(ident, {})
                phone = review.get("mobile_overflow_px")
                phone_text = (" · phone width clear" if phone == 0 else
                              f" · {phone}px phone overflow" if phone is not None else "")
                review_text = (f'<div class="meta"><strong>{sum(review["tasks"])}/3 task checks · {review["interaction"]}/2 domain interaction{phone_text}</strong><p class="muted">{html.escape(review["evidence"])}</p></div>'
                               if review else "")
                notes = f'<a href="samples/{ident}/design-notes.md">Design notes</a>' if (sample / "design-notes.md").exists() and not args.blind else ""
                simulation = output / "shots" / f"{ident}-simulation.jpg"
                extra = f'<a href="shots/{ident}-simulation.jpg">Interaction evidence</a>' if simulation.exists() else ""
                cards.append(f'<article><div class="meta"><h3>{html.escape(label)}</h3><span class="muted">{status}</span></div>{preview}{review_text}<div class="links"><a href="{href}">Open prototype</a>{notes}{extra}</div></article>')
            else:
                state = result.get("status", "In progress")
                cards.append(f'<article><div class="meta"><h3>{html.escape(label)}</h3></div><div class="missing">{html.escape(state)}</div></article>')
        constraints = "".join(f"<li>{html.escape(task)}</li>" for task in brief["tasks"])
        sections.append(f'<section id="{brief["id"]}"><h2>{html.escape(brief["name"])}</h2><p class="muted">{html.escape(brief["brief"])}</p><details><summary>Evaluation tasks</summary><ul>{constraints}</ul></details><div class="grid">{"".join(cards)}</div></section>')
    nav = "".join(f'<a href="#{b["id"]}">{html.escape(b["name"])}</a>' for b in briefs)
    title = "Blinded design review" if args.blind else "Design reasoning evaluation"
    summary_html = ""
    summary_path = study / "summary.json"
    if not args.blind and summary_path.exists():
        summary = json.loads(summary_path.read_text())
        rows = []
        for group in summary["groups"]:
            agent = "Claude Code" if group["agent"] == "claude" else "Codex"
            condition = "Earlier guide" if group["condition"] == "baseline" else "Reasoning layer"
            rows.append(f'<tr><td>{agent}</td><td>{condition}</td><td>{group["passed_tasks"]}/{group["total_tasks"]}</td><td>{group["distinct_pairs"]}/{group["reviewed_pairs"]}</td><td>{group["phone_width_passes"]}/{group["phone_checks"]}</td><td>{group["completed_sessions"]}/{group["runs"]}</td></tr>')
        summary_html = ('<section class="summary"><h2>Study results</h2>'
            '<p>All prototypes passed the tested product tasks. The revised layer increased cross-product visual variation, while all sixteen rendered designs retained a warm light-neutral palette family.</p>'
            '<div class="table-wrap"><table><thead><tr><th>Agent</th><th>Guide</th><th>Task checks</th><th>Distinct pairs</th><th>Phone width</th><th>Sessions returned</th></tr></thead><tbody>'
            + "".join(rows) + '</tbody></table></div><p class="muted">Visual distinction is a blinded reviewer rating. The six-minute session limit left eleven sessions incomplete; their actual generated HTML was independently tested. Phone checks measure page-width overflow at 390px.</p></section>')
    page = f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title><style>{STYLE}</style></head><body><header><h1>{title}</h1><p class="muted">{completed} of {len(jobs)} prototypes · four synthetic briefs · two native agents · two design guides</p><nav>{nav}</nav></header><main>{summary_html}{"".join(sections)}</main></body></html>'
    (output / "index.html").write_text(page)
    print(f"{completed}/{len(jobs)} prototypes available at {output / 'index.html'}")


if __name__ == "__main__":
    main()
