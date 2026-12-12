"""Digital Twin multicriteria assessment framework (sections 4.1 / 4.2).

Scoring rules mirror dt_assessment_framework.html:
- Evidence tiers T1–T5: met when all core checks are ticked; partly met when
  at least one check is ticked; otherwise not met.
- Trust groups V / R / E: reported as counts (not a ladder).
- Integration maturity from data-flow direction, automation, and entity source.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

DATA_PATH = Path(__file__).with_name("framework_data.json")

LEVEL_OPTIONS = ["Patient", "System", "Coupled"]
DIR_OPTIONS = {
    "none": "No data flow",
    "in": "Into the twin only",
    "both": "Both directions",
}
AUTO_OPTIONS = {
    "manual": "Manually (file, upload)",
    "auto": "Automatically",
}
FREQ_OPTIONS = ["Offline", "Per event", "Near real time"]
SRC_OPTIONS = {
    "real": "Real",
    "sim": "Simulated",
}
STATUS_LABEL = {"met": "Met", "part": "Partly met", "not": "Not met"}

# Per §4.2: tick what evidence supports, and record whether it was reported
# by the developers or verified independently.
EVIDENCE_NONE = "none"
EVIDENCE_REPORTED = "reported"
EVIDENCE_VERIFIED = "verified"
EVIDENCE_OPTIONS = {
    EVIDENCE_NONE: "Not met",
    EVIDENCE_REPORTED: "Reported by developers",
    EVIDENCE_VERIFIED: "Independently verified",
}
EVIDENCE_SHORT = {
    EVIDENCE_NONE: "—",
    EVIDENCE_REPORTED: "Reported",
    EVIDENCE_VERIFIED: "Verified",
}


def load_data() -> dict[str, Any]:
    return json.loads(DATA_PATH.read_text())


def normalize_evidence(evidence: dict[str, str] | None = None, checks: set[str] | None = None) -> dict[str, str]:
    """Keep only reported/verified entries."""
    out: dict[str, str] = {}
    for cid, src in (evidence or {}).items():
        if src in (EVIDENCE_REPORTED, EVIDENCE_VERIFIED):
            out[cid] = src
    # Back-compat: plain check sets count as developer-reported evidence.
    for cid in checks or set():
        out.setdefault(cid, EVIDENCE_REPORTED)
    return out


@dataclass
class Assessment:
    name: str = ""
    physical_entity: str = ""
    virtual_entity: str = ""
    twin_data: str = ""
    services: str = ""
    level: str = "Patient"
    direction: str = "none"
    automation: str = "manual"
    frequency: str = "Offline"
    entity_source: str = "real"
    standards: bool = False
    evidence: dict[str, str] = field(default_factory=dict)
    # Deprecated alias kept for callers; always derived from evidence.
    checks: set[str] = field(default_factory=set)

    def __post_init__(self) -> None:
        self.evidence = normalize_evidence(self.evidence, self.checks)
        self.checks = set(self.evidence)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "physical_entity": self.physical_entity,
            "virtual_entity": self.virtual_entity,
            "twin_data": self.twin_data,
            "services": self.services,
            "level": self.level,
            "direction": self.direction,
            "automation": self.automation,
            "frequency": self.frequency,
            "entity_source": self.entity_source,
            "standards": self.standards,
            "checks": sorted(self.checks),
            "evidence": {cid: self.evidence[cid] for cid in sorted(self.evidence)},
        }


def maturity(direction: str, automation: str, entity_source: str) -> str:
    if direction == "none" or automation == "manual":
        label = "Digital model"
    elif direction == "in":
        label = "Digital shadow"
    else:
        label = "Digital twin"
    if entity_source == "sim":
        return f"{label} (simulated entity)"
    return label


def tier_status(tier: dict[str, Any], checks: set[str]) -> str:
    core = [c[0] for c in tier["checks"] if c[2]]
    if core and all(cid in checks for cid in core):
        return "met"
    if any(c[0] in checks for c in tier["checks"]):
        return "part"
    return "not"


def trust_score(group: dict[str, Any], checks: set[str]) -> int:
    return sum(1 for c in group["checks"] if c[0] in checks)


def evaluate(assessment: Assessment, data: dict[str, Any] | None = None) -> dict[str, Any]:
    data = data or load_data()
    evidence = normalize_evidence(assessment.evidence, assessment.checks)
    checks = set(evidence)
    n_reported = sum(1 for src in evidence.values() if src == EVIDENCE_REPORTED)
    n_verified = sum(1 for src in evidence.values() if src == EVIDENCE_VERIFIED)

    tiers_out = []
    evidence_done = 0
    evidence_total = 0
    for tier in data["tiers"]:
        status = tier_status(tier, checks)
        satisfied = [c[0] for c in tier["checks"] if c[0] in checks]
        missing = [c[0] for c in tier["checks"] if c[0] not in checks]
        core_ids = [c[0] for c in tier["checks"] if c[2]]
        core_missing = [cid for cid in core_ids if cid not in checks]
        check_details = [
            {
                "id": c[0],
                "label": c[1],
                "core": bool(c[2]),
                "satisfied": c[0] in checks,
                "evidence": evidence.get(c[0], EVIDENCE_NONE),
                "evidence_label": EVIDENCE_OPTIONS[evidence.get(c[0], EVIDENCE_NONE)],
            }
            for c in tier["checks"]
        ]
        evidence_done += len(satisfied)
        evidence_total += len(tier["checks"])
        tiers_out.append(
            {
                "id": tier["id"],
                "name": tier["name"],
                "status": status,
                "status_label": STATUS_LABEL[status],
                "satisfied": satisfied,
                "missing": missing,
                "core_missing": core_missing,
                "checks": check_details,
                "n_satisfied": len(satisfied),
                "n_total": len(tier["checks"]),
                "n_reported": sum(1 for c in check_details if c["evidence"] == EVIDENCE_REPORTED),
                "n_verified": sum(1 for c in check_details if c["evidence"] == EVIDENCE_VERIFIED),
            }
        )

    trust_out = []
    for group in data["trust"]:
        satisfied = [c[0] for c in group["checks"] if c[0] in checks]
        missing = [c[0] for c in group["checks"] if c[0] not in checks]
        check_details = [
            {
                "id": c[0],
                "label": c[1],
                "satisfied": c[0] in checks,
                "evidence": evidence.get(c[0], EVIDENCE_NONE),
                "evidence_label": EVIDENCE_OPTIONS[evidence.get(c[0], EVIDENCE_NONE)],
            }
            for c in group["checks"]
        ]
        n = len(satisfied)
        m = len(group["checks"])
        trust_out.append(
            {
                "id": group["id"],
                "name": group["name"],
                "question": group["q"],
                "score": n,
                "total": m,
                "satisfied": satisfied,
                "missing": missing,
                "checks": check_details,
                "n_reported": sum(1 for c in check_details if c["evidence"] == EVIDENCE_REPORTED),
                "n_verified": sum(1 for c in check_details if c["evidence"] == EVIDENCE_VERIFIED),
            }
        )

    mat = maturity(assessment.direction, assessment.automation, assessment.entity_source)

    strongest_tier = None
    for t in tiers_out:
        if t["status"] == "met":
            strongest_tier = t["id"]
    main_gap = None
    for t in tiers_out:
        if t["status"] != "met":
            main_gap = t["id"]
            break

    return {
        "assessment": assessment.to_dict(),
        "maturity": mat,
        "tiers": tiers_out,
        "trust": trust_out,
        "evidence_done": evidence_done,
        "evidence_total": evidence_total,
        "n_reported": n_reported,
        "n_verified": n_verified,
        "strongest_met_tier": strongest_tier,
        "main_gap_tier": main_gap,
        "direction_label": DIR_OPTIONS.get(assessment.direction, assessment.direction),
        "automation_label": AUTO_OPTIONS.get(assessment.automation, assessment.automation),
        "source_label": SRC_OPTIONS.get(assessment.entity_source, assessment.entity_source),
    }


def profile_text(result: dict[str, Any]) -> str:
    a = result["assessment"]
    lines = [
        f"Digital twin profile: {a['name'] or 'Unnamed twin'}",
        f"Physical entity: {a['physical_entity'] or '—'}",
        f"Virtual entity: {a['virtual_entity'] or '—'}",
        f"Twin data: {a['twin_data'] or '—'}",
        f"Services: {a['services'] or '—'}",
        f"Twin level: {a['level']}",
        f"Integration maturity: {result['maturity']}",
        f"Updates: {a['frequency']}"
        + (", standards-based" if a["standards"] else ""),
        "",
    ]
    lines.append(
        f"Evidence source: {result.get('n_reported', 0)} reported, "
        f"{result.get('n_verified', 0)} independently verified"
    )
    lines.append("")
    for t in result["tiers"]:
        bits = []
        for c in t["checks"]:
            if not c["satisfied"]:
                continue
            mark = "V" if c["evidence"] == EVIDENCE_VERIFIED else "R"
            bits.append(f"{c['id']}:{mark}")
        suffix = f" ({', '.join(bits)})" if bits else ""
        lines.append(f"{t['id']} {t['name']}: {t['status_label']}{suffix}")
    lines.append("")
    for g in result["trust"]:
        bits = []
        for c in g["checks"]:
            if not c["satisfied"]:
                continue
            mark = "V" if c["evidence"] == EVIDENCE_VERIFIED else "R"
            bits.append(f"{c['id']}:{mark}")
        suffix = f" ({', '.join(bits)})" if bits else ""
        lines.append(f"{g['name']}: {g['score']}/{g['total']}{suffix}")
    lines.append("")
    lines.append("R = reported by developers; V = independently verified")
    return "\n".join(lines)


def case_to_assessment(case: dict[str, Any]) -> Assessment:
    # Cases were coded from reports/papers → default evidence source is "reported".
    raw_evidence = case.get("evidence") or {}
    check_ids = set(case.get("checks", []))
    evidence = normalize_evidence(raw_evidence, check_ids)
    return Assessment(
        name=case["name"],
        physical_entity=case.get("pe", ""),
        virtual_entity=case.get("ve", ""),
        twin_data=case.get("dd", ""),
        services=case.get("ss", ""),
        level=case.get("level", "Patient"),
        direction=case.get("dir", "none"),
        automation=case.get("auto", "manual"),
        frequency=case.get("freq", "Offline"),
        entity_source=case.get("src", "real"),
        standards=bool(case.get("std", False)),
        evidence=evidence,
        checks=set(evidence),
    )


def unmet_improvement_candidates(result: dict[str, Any]) -> list[dict[str, Any]]:
    """Rank unmet checks by impact (tier order, core first) then effort heuristic."""
    candidates: list[dict[str, Any]] = []
    # Higher impact for earlier incomplete tiers and core checks that unlock "met"
    impact_rank = {"T1": 5, "T2": 4, "T3": 4, "T4": 5, "T5": 3, "V": 3, "R": 2, "E": 3}
    effort_hint = {
        "1a": 2, "1b": 2, "1c": 3, "1d": 4,
        "2a": 3, "2b": 3, "2c": 2, "2d": 3, "2e": 4,
        "3a": 3, "3b": 4, "3c": 4, "3d": 4,
        "4a": 4, "4b": 4, "4c": 2, "4d": 2, "4e": 5,
        "5a": 3, "5b": 4, "5c": 3, "5d": 5,
        "V1": 1, "V2": 2, "V3": 2, "V4": 1,
        "R1": 3, "R2": 2, "R3": 2, "R4": 4,
        "E1": 2, "E2": 1, "E3": 1, "E4": 3, "E5": 4,
    }

    for t in result["tiers"]:
        for c in t["checks"]:
            if c["satisfied"]:
                continue
            unlocks = (
                c["core"]
                and len(t["core_missing"]) == 1
                and t["core_missing"][0] == c["id"]
            )
            # Prefer unlocking a partly-met tier, then other core evidence gaps
            impact = (
                impact_rank.get(t["id"], 2)
                + (3 if c["core"] else 0)
                + (10 if unlocks else 0)
                + (3 if t["status"] == "part" and c["core"] else 0)
            )
            effort = effort_hint.get(c["id"], 3)
            candidates.append(
                {
                    "check_id": c["id"],
                    "label": c["label"],
                    "group": t["id"],
                    "group_name": t["name"],
                    "core": c["core"],
                    "impact": impact,
                    "effort": effort,
                    "unlocks_tier": unlocks,
                    "priority": impact / max(effort, 1),
                }
            )

    for g in result["trust"]:
        for c in g["checks"]:
            if c["satisfied"]:
                continue
            impact = impact_rank.get(g["id"], 2)
            effort = effort_hint.get(c["id"], 3)
            candidates.append(
                {
                    "check_id": c["id"],
                    "label": c["label"],
                    "group": g["id"],
                    "group_name": g["name"],
                    "core": False,
                    "impact": impact,
                    "effort": effort,
                    "unlocks_tier": False,
                    "priority": impact / max(effort, 1),
                }
            )

    # Optional upgrades: independently verify checks that are only developer-reported.
    for block in list(result["tiers"]) + list(result["trust"]):
        for c in block["checks"]:
            if c.get("evidence") != EVIDENCE_REPORTED:
                continue
            impact = 2 + (2 if c.get("core") else 0)
            effort = max(effort_hint.get(c["id"], 3), 3)
            candidates.append(
                {
                    "check_id": c["id"],
                    "label": f"Independently verify: {c['label']}",
                    "group": block["id"],
                    "group_name": block["name"],
                    "core": bool(c.get("core", False)),
                    "impact": impact,
                    "effort": effort,
                    "unlocks_tier": False,
                    "priority": impact / max(effort, 1),
                }
            )

    candidates.sort(key=lambda x: (-x["priority"], -x["impact"], x["effort"], x["check_id"]))
    return candidates
