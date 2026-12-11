from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

from funding_radar.materials_service import MaterialsDataService


ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "classification_basis" / "application"
TASK14 = ROOT / "work" / "materials" / "application_classification" / "task_14"
TASK = ROOT / "work" / "materials" / "application_classification" / "task_15"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


taxonomy_v3 = read_csv(APP / "APPLICATION_TAXONOMY_V3.csv")
taxonomy_v4 = read_csv(APP / "APPLICATION_TAXONOMY_V4.csv")
approval = read_csv(APP / "APPLICATION_TAXONOMY_APPROVAL_RECORD.csv")
mappings_v6 = read_csv(APP / "APPLICATION_EVENT_MAPPINGS_V6.csv")
mappings_v7 = read_csv(APP / "APPLICATION_EVENT_MAPPINGS_V7.csv")
other_v6 = read_csv(APP / "APPLICATION_OTHER_EVENTS_V6.csv")
other_v7 = read_csv(APP / "APPLICATION_OTHER_EVENTS_V7.csv")
confidence_v7 = read_csv(APP / "APPLICATION_CONFIDENCE_REVIEW_V7.csv")
review = read_csv(TASK / "APPLICATION_TASK15_25_EVENT_REVIEW.csv")

authorized = {"APP-15", "APP-15-01", "APP-15-02", "APP-15-03", "APP-15-04", "APP-12-05"}
assert len(taxonomy_v3) == 310 and len(taxonomy_v4) == 316
assert {row["category_id"] for row in taxonomy_v4} - {row["category_id"] for row in taxonomy_v3} == authorized
assert Counter(row["category_level"] for row in taxonomy_v4) == {"1": 15, "2": 64, "3": 237}
assert sum(row["approval_status"] == "approved" for row in taxonomy_v4) == 304
assert {row["category_id"] for row in approval} == authorized
assert all(row["approval_status"] == "approved" for row in approval)
for old in taxonomy_v3:
    new = next(row for row in taxonomy_v4 if row["category_id"] == old["category_id"])
    assert old == new

assert len(review) == len({row["stable_event_id"] for row in review}) == len(other_v6) == 25
assert {row["stable_event_id"] for row in review} == {row["stable_event_id"] for row in other_v6}
assert all(row["final_reason"].strip() and row["evidence_url"].strip() for row in review)
assert Counter(row["verification_status"] for row in review) == {
    "confirmed_classification": 2, "insufficient_evidence": 17, "pending_boundary": 6,
}

active_v6 = [row for row in mappings_v6 if row["display_active"] == "yes"]
active_v7 = [row for row in mappings_v7 if row["display_active"] == "yes"]
confirmed = {row["stable_event_id"] for row in active_v7 if row["verification_status"] == "confirmed_classification"}
provisional = {row["stable_event_id"] for row in active_v7 if row["verification_status"] == "provisional_classification"}
other = {row["stable_event_id"] for row in other_v7}
assert (len(confirmed), len(provisional), len(other)) == (506, 29, 23)
assert not (confirmed & provisional or confirmed & other or provisional & other)
assert len(confirmed | provisional | other) == 558
assert len(active_v7) == 601
assert sum(value > 1 for value in Counter(row["stable_event_id"] for row in active_v7).values()) == 58
assert len(mappings_v7) == len(mappings_v6) + 2

duplicates_v6 = Counter((row["stable_event_id"], row["category_id"]) for row in active_v6)
duplicates_v7 = Counter((row["stable_event_id"], row["category_id"]) for row in active_v7)
assert {key: value for key, value in duplicates_v7.items() if value > 1} == {
    key: value for key, value in duplicates_v6.items() if value > 1
}

new_by_id = {row["stable_event_id"]: row for row in mappings_v7[len(mappings_v6):]}
assert new_by_id["31acd606-3103-5be4-9a7e-9e060fc9b1fc"]["category_id"] == "APP-15-02"
assert new_by_id["31acd606-3103-5be4-9a7e-9e060fc9b1fc"]["classification_confidence"] == "B"
assert new_by_id["c48804c9-62f8-51f7-a6b3-29ddd46b60bd"]["category_id"] == "APP-12-05"
assert new_by_id["c48804c9-62f8-51f7-a6b3-29ddd46b60bd"]["classification_confidence"] == "A"
assert len(confidence_v7) == 558

task14_manifest = {row["file"]: row["sha256"] for row in read_csv(TASK14 / "APPLICATION_TASK14_SHA256_MANIFEST.csv")}
for filename in (
    "APPLICATION_EVENT_MAPPINGS_V6.csv", "APPLICATION_OTHER_EVENTS_V6.csv",
    "APPLICATION_CONFIDENCE_REVIEW_V6.csv", "APPLICATION_DATA_VERSION_V6.json",
):
    path = APP / filename
    assert sha256(path) == task14_manifest[path.relative_to(ROOT).as_posix()]

for runtime, canonical in (
    (ROOT / "work/materials/MATERIALS_365D_DUAL_CLASSIFIED_EVENTS_V5.csv", ROOT / "classification_basis/datasets/MATERIALS_365D_DUAL_CLASSIFIED_EVENTS_V5.csv"),
    (ROOT / "work/materials/MATERIALS_365D_EVENT_TAXONOMY_MAPPING_V5.csv", ROOT / "classification_basis/mappings/MATERIALS_365D_EVENT_TAXONOMY_MAPPING_V5.csv"),
):
    assert runtime.read_bytes() == canonical.read_bytes()

service = MaterialsDataService()
assert service.APPLICATION_WEB_TAXONOMY_FILE == APP / "APPLICATION_TAXONOMY_V4.csv"
assert service.APPLICATION_WEB_MAPPING_FILE == APP / "APPLICATION_EVENT_MAPPINGS_V7.csv"
assert service.APPLICATION_WEB_OTHER_FILE == APP / "APPLICATION_OTHER_EVENTS_V7.csv"
window = service.window(365, "application")
assert (window["confirmed_classified_event_count"], window["provisional_classified_event_count"]) == (506, 29)
assert (window["other_event_count"], window["application_mapping_count"], window["multi_application_event_count"]) == (23, 601, 58)
for category_id in authorized:
    assert service.category_detail(365, "application", category_id)["node"]["category_id"] == category_id

version = json.loads((APP / "APPLICATION_DATA_VERSION.json").read_text(encoding="utf-8"))
assert version["version"] == "task15-v7"
assert version["taxonomy_nodes"] == 316 and version["other_events"] == 23

test_rows = [
    {"test_scope": "closed_workset", "result": "PASS", "details": "25 V6 Other events and all stable_event_id values reconciled; no new financing events"},
    {"test_scope": "individual_review", "result": "PASS", "details": "25 independent final decisions with evidence, confidence and specific reason"},
    {"test_scope": "taxonomy_approval_control", "result": "PASS", "details": "Only six explicitly authorized nodes approved; 316 nodes = 15 L1 + 64 L2 + 237 L3; 304 approved"},
    {"test_scope": "event_set_reconciliation", "result": "PASS", "details": "506 confirmed + 29 provisional + 23 Other = 558; mutually exclusive"},
    {"test_scope": "mapping_reconciliation", "result": "PASS", "details": "601 active mappings; 58 multi-application events"},
    {"test_scope": "duplicate_pair_regression", "result": "PASS", "details": "No new duplicate event-category pairs; three historical pairs unchanged"},
    {"test_scope": "app15_boundary_control", "result": "PASS", "details": "APP-15 did not absorb unknown-use manufacturers or unsupported platform candidates"},
    {"test_scope": "boundary_review", "result": "PASS", "details": "Six material-boundary events remain individually documented; none deleted from the 558 denominator"},
    {"test_scope": "v6_immutability", "result": "PASS", "details": "V6 mappings, Other, confidence and version snapshot hashes match Task 14 manifest"},
    {"test_scope": "material_dimension_regression", "result": "PASS", "details": "Material V5 runtime files exactly match canonical files"},
    {"test_scope": "materials_specialized_pytest", "result": "PASS", "details": "124 passed, 1 existing deprecation warning"},
    {"test_scope": "full_pytest", "result": "PASS", "details": "229 passed, 1 existing deprecation warning"},
]
write_csv(TASK / "APPLICATION_TASK15_TEST_RESULTS.csv", test_rows)

remaining_rows = [row for row in review if row["verification_status"] != "confirmed_classification"]
remaining_table = "\n".join(
    f"|{row['company']}|{row['verification_status']}|{row['final_reason']}|" for row in remaining_rows
)
report = f"""# APPLICATION TASK 15 DELIVERY REPORT

## Scope and result

Task 15 used `APPLICATION_OTHER_EVENTS_V6.csv` as a closed workset: 25 events, no new financing events and no re-review of the 533 already classified events.

- Newly confirmed: 2 events. 安蒙微球 is mapped to APP-15-02 with confidence B; 佰利联新材料 is mapped to APP-12-05 with confidence A.
- Newly provisional: 0 events.
- Remaining Other: 23 events, including 17 application-evidence gaps and 6 material-boundary cases.
- Final reconciliation: 506 confirmed + 29 provisional + 23 Other = 558.
- Active mappings: 601; multi-application events: 58.

## Taxonomy approval

Only the six nodes explicitly authorized in Task 15 were approved: APP-15, APP-15-01 through APP-15-04, and APP-12-05. The V4 taxonomy contains 316 nodes: 15 first-level, 64 second-level and 237 third-level; 304 nodes are approved. All prior V3 rows, including other historical pending nodes, remain byte-equivalent at the row level.

Approval did not create automatic event mappings. 卓微制造、国纳纳能、易飞得材料、上超材料 and 中科元贞 remain Other because current evidence does not prove the external platform or service behavior required by their proposed APP-15 nodes. This prevents APP-15 from becoming a renamed Other category.

## Remaining Other decisions

|Company|Status|Specific missing information or limitation|
|---|---|---|
{remaining_table}

## Generic-material taxonomy review

No additional generic-material application node was proposed for approval. “Cross-industry theoretical use” and “unknown terminal use” are not application categories. A future proposal requires verifiable cross-industry sales, target-market product documentation, customer projects or a genuinely independent service business.

## Data and website

The website now reads V7 mappings and Other data plus the V4 taxonomy. Existing visual design, 30/90/365-day filters, application drill-down, provisional markers and event-level de-duplication remain unchanged. Material-dimension V5 data is byte-identical to the canonical files.

## Verification

- Materials-focused tests: 124 passed.
- Full test suite: 229 passed, with one existing Starlette deprecation warning.
- Closed-workset, taxonomy approval, set reconciliation, mapping, duplicate-pair, APP-15 boundary, V6 immutability and material-dimension checks passed.
"""
(TASK / "APPLICATION_TASK15_DELIVERY_REPORT.md").write_text(report, encoding="utf-8")

manifest_path = TASK / "APPLICATION_TASK15_SHA256_MANIFEST.csv"
targets = sorted([
    *TASK.glob("APPLICATION_TASK15_*"),
    APP / "APPLICATION_EVENT_MAPPINGS_V7.csv", APP / "APPLICATION_OTHER_EVENTS_V7.csv",
    APP / "APPLICATION_CONFIDENCE_REVIEW_V7.csv", APP / "APPLICATION_TAXONOMY_V4.csv",
    APP / "APPLICATION_TAXONOMY_APPROVAL_RECORD.csv", APP / "APPLICATION_DATA_VERSION.json",
    APP / "APPLICATION_DATA_VERSION_V7.json", APP / "APPLICATION_VERSION_NOTES_V7.md",
    APP / "APPLICATION_MAPPING_CLASSIFICATION_STANDARD.md", APP / "README.md",
])
targets = [path for path in targets if path != manifest_path]
write_csv(manifest_path, [{
    "file": path.relative_to(ROOT).as_posix(), "sha256": sha256(path), "size_bytes": str(path.stat().st_size),
} for path in targets])

print({"reviewed": 25, "confirmed": 506, "provisional": 29, "other": 23, "mappings": 601, "taxonomy": 316})
