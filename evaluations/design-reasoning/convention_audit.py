"""Require explicit, independently reviewed dispositions for UI conventions."""
import json
from pathlib import Path

REGISTRY = Path(__file__).resolve().parents[2] / "design-system/conventions.json"
STATUSES = {"pass", "exception", "not_applicable", "fail", "unverified"}


def load_conventions(snapshot=None):
    path = Path(snapshot) / "design-system/conventions.json" if snapshot else REGISTRY
    return json.loads((path if path.exists() else REGISTRY).read_text())["conventions"]


def audit_instructions(conventions, surfaces=()):
    identifiers = ", ".join(row["id"] for row in conventions)
    instructions = (
        "Audit every convention ID individually. Use an object keyed by these IDs: " + identifiers +
        ". Each entry has status (pass, exception, not_applicable, fail, or unverified), "
        "evidence (the specific visible component, observed behavior or measurement), and reason "
        "(required for every status other than pass; exceptions must describe the competing product "
        "need and why the usual convention is less appropriate). A general design score cannot "
        "substitute for a disposition. Never claim hover, keyboard, or asynchronous transitions "
        "were verified from a still screenshot. For surface depth, identify the rendered "
        "relationships between the main working regions and their supporting plane or recesses. "
        "For metadata hierarchy, cite adjacent text roles and how their treatment distinguishes "
        "them. A list of CSS properties or polished individual controls is insufficient evidence."
    )
    if any(row["id"] == "state_transition_motion" for row in conventions):
        instructions += (" For motion, inspect the transition itself, including normal and reduced motion, "
                         "and cite the changed view or control and its intermediate state. A still image cannot verify motion.")
    if surfaces:
        instructions += (" Also include a surface_audits object keyed by " + ", ".join(surfaces) +
                         ". Each surface entry is a complete convention audit for that view. "
                         "A pass on one view does not establish a pass on another.")
    return instructions


def audit_errors(audit, conventions):
    if not isinstance(audit, dict):
        return ["Convention audit is missing."]
    errors = []
    for convention in conventions:
        ident = convention["id"]
        entry = audit.get(ident)
        if not isinstance(entry, dict):
            errors.append(f"{ident}: disposition missing")
            continue
        status = entry.get("status")
        if not isinstance(status, str) or status not in STATUSES:
            errors.append(f"{ident}: invalid disposition")
            continue
        if not isinstance(entry.get("evidence"), str) or not entry["evidence"].strip():
            errors.append(f"{ident}: concrete evidence missing")
        if status != "pass" and (not isinstance(entry.get("reason"), str) or not entry["reason"].strip()):
            errors.append(f"{ident}: contextual reason missing")
    return errors


def browser_verdict(candidate, ident):
    """Return True/False for a measured assertion, None when no assertion ran."""
    if ident == "dropdown_alignment":
        chevrons = candidate.get("chevrons")
        if chevrons:
            return all(row.get("delta", 2) <= 1 and row.get("inset", 0) > 0 for row in chevrons)
        checks = [row for device in candidate.get("browser", {}).values() for row in device.get("chevrons", [])]
        if checks:
            return all(row.get("delta", 2) <= 1 and row.get("inset", 0) > 0 for row in checks)
    if ident == "dimension_stability":
        measured = candidate.get("layout_stability")
        if measured:
            return all(item.get("max_shift_px", 2) <= 1 for item in measured)
    if ident == "familiar_icon_actions":
        checks = [row for device in candidate.get("browser", {}).values() for row in device.get("iconTooltips", [])]
        if checks:
            return all(row.get("named") and row.get("hover") and row.get("focus") for row in checks)
    measured = candidate.get("convention_checks", {}).get(ident)
    if type(measured) is bool:
        return measured
    return None


def convention_gate(designer, reviewer, candidate, conventions=None):
    conventions = load_conventions() if conventions is None else conventions
    errors = audit_errors(designer, conventions) + audit_errors(reviewer, conventions)
    if errors:
        return {"passed": False, "reasons": errors}
    for convention in conventions:
        ident = convention["id"]
        declared = designer[ident]["status"]
        inspected = reviewer[ident]["status"]
        measured = browser_verdict(candidate, ident)
        if measured is False:
            errors.append(f"{ident}: browser evidence failed")
        elif declared == "pass" and inspected == "pass":
            if convention.get("browser_check") and measured is not True:
                errors.append(f"{ident}: required browser measurement missing")
        elif (declared, inspected) in {("pass", "unverified"), ("unverified", "pass")} and convention.get("browser_check") and measured is True:
            continue
        elif declared == "exception" and inspected == "exception":
            continue
        elif declared == "not_applicable" and inspected == "not_applicable" and measured is None:
            continue
        else:
            errors.append(f"{ident}: designer {declared}, independent review {inspected}")
    for surface, report in candidate.get("surface_reports", {}).items():
        designer_surfaces = designer.get("surface_audits")
        reviewer_surfaces = reviewer.get("surface_audits")
        if not isinstance(designer_surfaces, dict) or not isinstance(reviewer_surfaces, dict):
            errors.append(f"{surface}: per-view audit missing")
            continue
        result = convention_gate(designer_surfaces.get(surface), reviewer_surfaces.get(surface), report, conventions)
        errors.extend(f"{surface}: {reason}" for reason in result["reasons"])
    return {"passed": not errors, "reasons": errors}
