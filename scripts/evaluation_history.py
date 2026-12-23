"""Read the append-only record of why guidance changed and what happened next."""

from collections import Counter
from datetime import date, datetime, timezone
import fcntl
import json
from hashlib import sha256
import math
import re
from uuid import uuid4


ORIGINS = ("user-feedback", "self-detected", "mixed", "maintenance", "unknown")
RESULTS = ("helped", "did-not-help", "inconclusive", "recurred")
ACTIVITIES = ("ordinary", "development", "replay", "unknown")
OUTCOMES = ("met", "missed", "unknown")
VERIFICATIONS = ("objective", "user-feedback", "reviewed-rubric", "unverified")
GUARDRAILS = ("preserved", "regressed", "unknown")
DIGEST = re.compile(r"[0-9a-f]{64}")
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def require_text(event, *keys):
    for key in keys:
        if not isinstance(event.get(key), str) or not event[key].strip():
            raise ValueError(f"{key} must contain text")


def unit_digest(unit):
    return sha256(unit.encode("utf-8")).hexdigest() if unit else None


def validate_observation(event):
    if "outcome" in event and event["outcome"] not in OUTCOMES:
        raise ValueError("invalid observed criterion outcome")
    if "verification" in event and event["verification"] not in VERIFICATIONS:
        raise ValueError("invalid outcome verification")
    for key in ("revision", "unit", "session"):
        if key in event and (not isinstance(event[key], str) or not DIGEST.fullmatch(event[key])):
            raise ValueError(f"invalid {key} digest")
    if "recorded_at" in event:
        stamp = datetime.fromisoformat(event["recorded_at"])
        if stamp.tzinfo is None:
            raise ValueError("recorded_at must include timezone")
    comparison = event.get("comparison")
    if comparison is not None:
        if not isinstance(comparison, dict) or not event.get("revision") or not event.get("unit"):
            raise ValueError("paired evidence requires a frozen revision and independent unit")
        require_text(event, "before", "after")
        if not isinstance(comparison.get("metric", "criterion-quality"), str) or not SLUG.fullmatch(comparison.get("metric", "criterion-quality")):
            raise ValueError("paired evidence requires a metric identifier")
        if comparison.get("guardrails") not in GUARDRAILS:
            raise ValueError("paired evidence requires a guardrail outcome")
        for key in ("baseline", "candidate"):
            score = comparison.get(key)
            if isinstance(score, bool) or not isinstance(score, (int, float)) or not math.isfinite(score) or not 0 <= score <= 1:
                raise ValueError("paired scores must be finite numbers between 0 and 1")
        if event["result"] == "helped" and comparison["candidate"] <= comparison["baseline"]:
            raise ValueError("helped requires a positive paired change")


def validate_check(event, changes):
    require_text(event, "change", "result", "evidence")
    if event["change"] not in changes or event["result"] not in RESULTS:
        raise ValueError("unknown change or invalid result")
    if event.get("activity", "unknown") not in ACTIVITIES:
        raise ValueError("invalid evidence activity")
    validate_observation(event)
    target = changes[event["change"]]
    previous = target["checks"][-1] if target["checks"] else target
    if event["date"] < previous["date"]:
        raise ValueError("checks for a change must be in date order")
    if event["result"] in ("helped", "did-not-help"):
        require_text(event, "before", "after")
    return target


def record_check(path, change, activity, result, evidence, before=None, after=None, day=None,
                 *, outcome=None, verification=None, revision=None, unit=None, session=None,
                 baseline=None, candidate=None, guardrails=None, metric=None):
    day = day or date.today().isoformat()
    if date.fromisoformat(day).isoformat() != day:
        raise ValueError("date must use YYYY-MM-DD")
    event = {"type": "check", "id": "check-" + uuid4().hex, "change": change,
             "date": day, "activity": activity, "result": result, "evidence": evidence,
             "recorded_at": datetime.now(timezone.utc).isoformat()}
    for key, value in (("outcome", outcome), ("verification", verification), ("revision", revision),
                       ("unit", unit_digest(unit)), ("session", unit_digest(session))):
        if value is not None:
            event[key] = value
    if any(value is not None for value in (baseline, candidate, guardrails, metric)):
        event["comparison"] = {"baseline": baseline, "candidate": candidate, "guardrails": guardrails,
                               "metric": metric or "criterion-quality"}
    if before is not None:
        event["before"] = before
    if after is not None:
        event["after"] = after
    # Lock the existing append-only ledger across validation and writing.
    # This never creates a ledger or a change on the recorder's behalf.
    with path.open("r+", encoding="utf-8") as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        changes = {entry["id"]: entry for entry in load_history(path)}
        validate_check(event, changes)
        existing = stream.read()
        stream.seek(0, 2)
        separator = "\n" if existing and not existing.endswith("\n") else ""
        stream.write(separator + json.dumps(event, ensure_ascii=False) + "\n")
        stream.flush()
    return event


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
                target = validate_check(event, changes)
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
    activities = Counter()
    for change in sorted(changes, key=lambda item: item["date"]):
        issue = issues.setdefault(change["issue"], {"changes": [], "recurrences": 0})
        issue["changes"].append(change)
        origins[change["origin"]] += 1
        checks = change["checks"]
        activities.update(check.get("activity", "unknown") for check in checks)
        result = checks[-1]["result"] if checks else "pending"
        outcomes[result] += 1
        issue["current_result"] = result
        issue["recurrences"] += sum(check["result"] == "recurred" for check in checks)
    return {
        "tracked_changes": len(changes),
        "origin_counts": dict(origins),
        "outcome_counts": dict(outcomes),
        "evidence_activity_counts": dict(activities),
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
