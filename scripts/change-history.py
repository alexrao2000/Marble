"""Report changes that landed on Marble's main branch."""

import argparse
from collections import Counter
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess

from evaluation_history import evaluation_report, load_history, print_evaluations


def read_changes(repo):
    output = subprocess.check_output(
        [
            "git", "-C", str(repo), "log", "--first-parent", "--root",
            "--diff-merges=first-parent", "--no-renames", "--no-color",
            "--no-show-signature", "--no-notes", "--format=%x00%H%x00%cI",
            "--name-status", "-z", "refs/heads/main",
        ],
    ).decode("utf-8", errors="surrogateescape")
    fields = iter(output.split("\0"))
    next(fields)
    for sha in fields:
        committed_at = next(fields)
        files = []
        for status in fields:
            if not status:
                break
            files.append({"path": next(fields), "status": status.lstrip("\n")})
        if files:
            yield {"commit": sha, "committed_at": committed_at, "files": files}


def area_for(path):
    if path.startswith("codex/memory/"):
        return "memory"
    if path == "AGENTS.md" or path.startswith("codex/"):
        return "harness"
    folder, separator, _ = path.partition("/")
    return folder if separator else "repository"


def week_start(day):
    return day - timedelta(days=day.weekday())


def summarize(changes, today, days):
    start = today - timedelta(days=min(days - 1, today.toordinal() - 1))
    end_week = week_start(today)
    weeks = Counter()
    week = week_start(start)
    while week <= end_week:
        weeks[week.isoformat()] = 0
        week += timedelta(weeks=1)
    areas = Counter()
    files = Counter()
    recent = []
    for change in changes:
        committed_on = datetime.fromisoformat(change["committed_at"]).astimezone(timezone.utc).date()
        if start <= committed_on <= today:
            paths = {file["path"] for file in change["files"]}
            affected_areas = sorted({area_for(path) for path in paths})
            recent.append({**change, "areas": affected_areas})
            weeks[week_start(committed_on).isoformat()] += 1
            areas.update(affected_areas)
            files.update(sorted(paths))
    return {
        "period": {"from": start.isoformat(), "through": today.isoformat(), "timezone": "UTC"},
        "all_time_count": len(changes),
        "period_count": len(recent),
        "weekly_counts": dict(weeks),
        "area_counts": dict(areas.most_common()),
        "file_counts": dict(files.most_common()),
        "changes": recent,
    }


def print_report(report):
    period = report["period"]
    print(f'{report["all_time_count"]} changes on main')
    print(f'{report["period_count"]} changes from {period["from"]} through {period["through"]} UTC')
    print("\nChanges by week (Monday UTC)")
    for week, count in report["weekly_counts"].items():
        print(f"  {week}  {count}")
    if report["area_counts"]:
        print("\nChanges by area")
        for area, count in report["area_counts"].items():
            print(f"  {count:4}  {area}")
        print("\nMost changed files")
        for path, count in list(report["file_counts"].items())[:5]:
            print(f"  {count:4}  {path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--days", type=int, default=30, help="calendar days through today in UTC")
    parser.add_argument("--evaluations", action="store_true", help="report tracked outcomes and recurrences")
    parser.add_argument("--json", action="store_true", help="include the individual changes")
    args = parser.parse_args()
    if args.days < 1:
        parser.error("--days must be positive")
    repo = Path(__file__).resolve().parent.parent
    if args.evaluations:
        try:
            report = evaluation_report(load_history(repo / "evaluations" / "history.jsonl"))
        except (OSError, ValueError) as error:
            parser.error(str(error))
        display = print_evaluations
    else:
        changes = list(read_changes(repo))
        report = summarize(changes, datetime.now(timezone.utc).date(), args.days)
        display = print_report
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        display(report)


if __name__ == "__main__":
    main()
