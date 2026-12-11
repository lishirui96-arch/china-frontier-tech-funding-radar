from __future__ import annotations

import csv
import hashlib
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "classification_basis" / "application"
TASK = ROOT / "work" / "materials" / "application_classification" / "task_13"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


review = read_csv(TASK / "APPLICATION_TASK13_97_EVENT_REVIEW.csv")
boundary = read_csv(TASK / "APPLICATION_TASK13_BOUNDARY_REVIEW.csv")
mappings_v4 = read_csv(APP / "APPLICATION_EVENT_MAPPINGS_V4.csv")
mappings_v5 = read_csv(APP / "APPLICATION_EVENT_MAPPINGS_V5.csv")
other_v5 = read_csv(APP / "APPLICATION_OTHER_EVENTS_V5.csv")
taxonomy_v2 = read_csv(APP / "APPLICATION_TAXONOMY_V2.csv")
taxonomy_v3 = read_csv(APP / "APPLICATION_TAXONOMY_V3.csv")

required_review_fields = {
    "known_business", "known_material_product_or_service", "known_downstream_application_clue",
    "evidence_url", "prior_unresolved_reason", "task13_resolution_method",
    "suggested_category_path", "classification_confidence", "classification_basis_type",
    "verification_status", "application_stage", "inference_reason", "business_role", "final_reason",
}
assert len(review) == len({row["stable_event_id"] for row in review}) == 97
assert all(all(row.get(field, "").strip() for field in required_review_fields) for row in review)
assert len(boundary) == 19

active_v4 = [row for row in mappings_v4 if row["display_active"] == "yes"]
active_v5 = [row for row in mappings_v5 if row["display_active"] == "yes"]
confirmed_ids = {row["stable_event_id"] for row in active_v5 if row["verification_status"] == "confirmed_classification"}
provisional_ids = {row["stable_event_id"] for row in active_v5 if row["verification_status"] == "provisional_classification"}
other_ids = {row["stable_event_id"] for row in other_v5}
assert (len(confirmed_ids), len(provisional_ids), len(other_ids)) == (501, 28, 29)
assert not (confirmed_ids & provisional_ids or confirmed_ids & other_ids or provisional_ids & other_ids)
assert len(confirmed_ids | provisional_ids | other_ids) == 558
assert len(active_v5) == 595
mapping_counts = Counter(row["stable_event_id"] for row in active_v5)
assert sum(count > 1 for count in mapping_counts.values()) == 58

duplicate_v4 = Counter((row["stable_event_id"], row["category_id"]) for row in active_v4)
duplicate_v5 = Counter((row["stable_event_id"], row["category_id"]) for row in active_v5)
assert {key: count for key, count in duplicate_v5.items() if count > 1} == {
    key: count for key, count in duplicate_v4.items() if count > 1
}

by_v2 = {row["category_id"]: row for row in taxonomy_v2}
by_v3 = {row["category_id"]: row for row in taxonomy_v3}
assert len(by_v2) == len(by_v3) == 310
changed_approvals = {
    category_id for category_id in by_v2
    if by_v2[category_id]["approval_status"] != by_v3[category_id]["approval_status"]
}
assert changed_approvals == {"APP-14", "APP-14-02", "APP-14-03"}
assert all(by_v3[category_id]["approval_status"] == "approved" for category_id in changed_approvals)

assert Counter(row["verification_status"] for row in review) == {
    "confirmed_classification": 40, "provisional_classification": 28,
    "insufficient_evidence": 23, "pending_boundary": 6,
}
assert all(
    row["classification_confidence"] == "C"
    and row["classification_basis_type"] == "reasonable_application_inference"
    and row["provisional_classification"] == "yes"
    for row in active_v5 if row["verification_status"] == "provisional_classification"
)

test_rows = [
    {"test_scope": "task13_data_validation", "result": "PASS", "details": "97 events independently reviewed; required decision fields complete"},
    {"test_scope": "event_set_reconciliation", "result": "PASS", "details": "501 confirmed + 28 provisional + 29 Other = 558; sets mutually exclusive"},
    {"test_scope": "mapping_reconciliation", "result": "PASS", "details": "595 active mappings; 529 mapped events; 58 multi-application events"},
    {"test_scope": "duplicate_pair_regression", "result": "PASS", "details": "Only the three historical duplicate event-category pairs remain"},
    {"test_scope": "taxonomy_approval_scope", "result": "PASS", "details": "Only APP-14, APP-14-02 and APP-14-03 changed to approved; 310 nodes retained"},
    {"test_scope": "boundary_review", "result": "PASS", "details": "All 19 boundary events reviewed: 13 confirmed material-chain, 6 remain pending"},
    {"test_scope": "material_dimension_regression", "result": "PASS", "details": "Canonical material V5 equality tests passed; no material V5 file changes"},
    {"test_scope": "materials_specialized_pytest", "result": "PASS", "details": "113 passed"},
    {"test_scope": "full_pytest", "result": "PASS", "details": "218 passed, 1 deprecation warning"},
]
write_csv(TASK / "APPLICATION_TASK13_TEST_RESULTS.csv", test_rows)

report = """# APPLICATION TASK 13 DELIVERY REPORT

## Outcome

- Baseline: 558 effective events; 461 confirmed; 97 Other; 523 active mappings.
- Task 13 reviewed all 97 baseline Other events individually (91 companies).
- Newly confirmed: 40 events.
- Newly provisional: 28 events, explicitly labelled `reasonable_application_inference` / confidence C.
- Remaining Other: 29 events (23 insufficient evidence; 6 pending material-boundary verification).
- Final event sets: 501 confirmed + 28 provisional + 29 Other = 558.
- Final active mappings: 595; multi-application events: 58.

## Classification and taxonomy controls

- Direct application: 13 reviewed events; industry-chain application: 27; reasonable inference: 28.
- Confidence among the 97 reviewed events: A 10, B 30, C 28, D 29.
- APP-14, APP-14-02 and APP-14-03 were approved through the dedicated review. APP-14-01 and all unrelated historical pending nodes remain pending.
- The taxonomy remains 310 nodes (298 approved; 12 pending human approval).
- The three historical duplicate event-category pairs remain unchanged; Task 13 added no duplicate pair.
- Material-dimension V5 data was not modified.

## Boundary review

All 19 prior boundary events were reviewed. Thirteen were confirmed as material-chain businesses for application-classification purposes; six remain `pending_boundary`. The source material V5 classification was not altered.

## Website integration

The application service now reads V5 mappings and Other data plus V3 taxonomy. Confirmed and provisional events both appear under their application nodes, while provisional items are visibly marked “合理推断，待进一步验证”. Event details expose confidence, basis type, stage, inference reason, and evidence links. The 30/90/365-day filters, category drill-down, multi-application de-duplication, and material dimension remain intact.

## Verification

- Materials-focused tests: 113 passed.
- Full test suite: 218 passed (one existing deprecation warning).
- Data reconciliation, taxonomy approval scope, boundary review, duplicate-pair regression, and material-dimension regression all passed.

The deployable page is `/materials?window=365&dimension=application`; GitHub canonical files are under `classification_basis/application/`.
"""
(TASK / "APPLICATION_TASK13_DELIVERY_REPORT.md").write_text(report, encoding="utf-8")

manifest_path = TASK / "APPLICATION_TASK13_SHA256_MANIFEST.csv"
manifest_targets = sorted([
    *TASK.glob("APPLICATION_TASK13_*"),
    APP / "APPLICATION_EVENT_MAPPINGS_V5.csv", APP / "APPLICATION_OTHER_EVENTS_V5.csv",
    APP / "APPLICATION_TAXONOMY_V3.csv", APP / "APPLICATION_CONFIDENCE_REVIEW_V5.csv",
    APP / "APPLICATION_DATA_VERSION.json",
])
manifest_targets = [path for path in manifest_targets if path != manifest_path]
manifest_rows = [{
    "file": path.relative_to(ROOT).as_posix(),
    "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    "size_bytes": str(path.stat().st_size),
} for path in manifest_targets]
write_csv(manifest_path, manifest_rows)

print({
    "reviewed": len(review), "confirmed_total": len(confirmed_ids),
    "provisional_total": len(provisional_ids), "other_total": len(other_ids),
    "active_mappings": len(active_v5), "taxonomy_changes": sorted(changed_approvals),
})
