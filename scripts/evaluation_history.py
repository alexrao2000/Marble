"""Read the append-only record of why guidance changed and what happened next."""

from collections import Counter
from datetime import date
import json
import re


ORIGINS = ("user-feedback", "self-detected", "mixed", "maintenance", "unknown")
RESULTS = ("helped", "did-not-help", "inconclusive", "recurred")
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def require_text(event, *keys):
    for key in keys:
        if not isinstance(event.get(key), str) or not event[key].strip():
            raise ValueError(f"{key} must contain text")


def load_history(path):
    changes = {}
    seen = set()
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        try:
            event = json.loads(line)
            if not isinstance(event, dict):
                raise ValueError("expected an event object")
            require_text(event, "id", "date", "type")
            if not SLUG.fullmatch(event["id"]) or event["id"] in seen:
                raise ValueError("event IDs must be unique lowercase slugs")
            event_date = date.fromisoformat(event["date"])
            if event_date.isoformat() != event["date"]:
                raise ValueError("date must use YYYY-MM-DD")
            seen.add(event["id"])
            if event["type"] == "change":
                require_text(event, "issue", "origin", "why", "criterion")
                if not SLUG.fullmatch(event["issue"]) or event["origin"] not in ORIGINS:
                    raise ValueError("invalid issue or change origin")
                if "commit" in event and not re.fullmatch(r"[0-9a-f]{40}", event["commit"]):
                    raise ValueError("commit must be a full Git SHA")
                changes[event["id"]] = {**event, "checks": []}
            elif event["type"] == "check":
                require_text(event, "change", "result", "evidence")
                if event["change"] not in changes or event["result"] not in RESULTS:
                    raise ValueError("unknown change or invalid result")
                target = changes[event["change"]]
                previous = target["checks"][-1] if target["checks"] else target
                if event["date"] < previous["date"]:
                    raise ValueError("checks for a change must be in date order")
                if event["result"] in ("helped", "did-not-help"):
                    require_text(event, "before", "after")
                target["checks"].append(event)
            else:
                raise ValueError("event type must be change or check")
        except (TypeError, ValueError) as error:
            raise ValueError(f"{path.name}:{line_number}: {error}") from error
    return list(changes.values())


def evaluation_report(changes):
    issues = {}
    outcomes = Counter()
    origins = Counter()
    for change in sorted(changes, key=lambda item: item["date"]):
        issue = issues.setdefault(change["issue"], {"changes": [], "recurrences": 0})
        issue["changes"].append(change)
        origins[change["origin"]] += 1
        checks = change["checks"]
        result = checks[-1]["result"] if checks else "pending"
        outcomes[result] += 1
        issue["current_result"] = result
        issue["recurrences"] += sum(check["result"] == "recurred" for check in checks)
    return {
        "tracked_changes": len(changes),
        "origin_counts": dict(origins),
        "outcome_counts": dict(outcomes),
        "recurrences": sum(issue["recurrences"] for issue in issues.values()),
        "issues": issues,
    }


def print_evaluations(report):
    print(f'{report["tracked_changes"]} tracked changes, {report["recurrences"]} recorded recurrences')
    for title, key in (("Origins", "origin_counts"), ("Latest outcomes per change", "outcome_counts")):
        counts = ", ".join(f"{name} {count}" for name, count in report[key].items())
        if counts:
            print(f"{title}: {counts}")
    for name, issue in report["issues"].items():
        print(f'\n{name}  [{issue["current_result"]}]')
        print(f'  Recorded recurrences: {issue["recurrences"]}')
        for change in issue["changes"]:
            print(f'  {change["date"]}  {change["origin"]} · {change["why"]}')
            if "commit" in change:
                print(f'    Commit: {change["commit"][:12]}')
            print(f'    Check: {change["criterion"]}')
            for check in change["checks"]:
                print(f'    {check["date"]}  {check["result"]} · {check["evidence"]}')
