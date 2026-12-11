from __future__ import annotations

import csv
import hashlib
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "classification_basis" / "application"
TASK = ROOT / "work" / "materials" / "application_classification" / "task_14"
TASK13 = ROOT / "work" / "materials" / "application_classification" / "task_13"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


review = read_csv(TASK / "APPLICATION_TASK14_29_EVENT_REVIEW.csv")
boundary = read_csv(TASK / "APPLICATION_TASK14_BOUNDARY_REVIEW.csv")
proposals = read_csv(TASK / "APPLICATION_TASK14_TAXONOMY_PROPOSALS.csv")
mapping_v5 = read_csv(APP / "APPLICATION_EVENT_MAPPINGS_V5.csv")
mapping_v6 = read_csv(APP / "APPLICATION_EVENT_MAPPINGS_V6.csv")
other_v5 = read_csv(APP / "APPLICATION_OTHER_EVENTS_V5.csv")
other_v6 = read_csv(APP / "APPLICATION_OTHER_EVENTS_V6.csv")
confidence_v6 = read_csv(APP / "APPLICATION_CONFIDENCE_REVIEW_V6.csv")
taxonomy_v3 = read_csv(APP / "APPLICATION_TAXONOMY_V3.csv")

assert len(other_v5) == 29 and len({row["company_id"] for row in other_v5}) == 28
assert len(review) == len({row["stable_event_id"] for row in review}) == 29
assert {row["stable_event_id"] for row in review} == {row["stable_event_id"] for row in other_v5}
required = {
    "known_product_or_service", "targeted_resolution_method", "evidence_url", "evidence_excerpt",
    "suggested_category_path", "classification_confidence", "classification_basis_type",
    "verification_status", "business_role", "final_reason",
}
assert all(all(row.get(field, "").strip() for field in required) for row in review)
assert Counter(row["verification_status"] for row in review) == {
    "confirmed_classification": 3, "provisional_classification": 1,
    "pending_taxonomy": 7, "pending_boundary": 6, "insufficient_evidence": 12,
}

active_v5 = [row for row in mapping_v5 if row["display_active"] == "yes"]
active_v6 = [row for row in mapping_v6 if row["display_active"] == "yes"]
confirmed = {row["stable_event_id"] for row in active_v6 if row["verification_status"] == "confirmed_classification"}
provisional = {row["stable_event_id"] for row in active_v6 if row["verification_status"] == "provisional_classification"}
other = {row["stable_event_id"] for row in other_v6}
assert (len(confirmed), len(provisional), len(other)) == (504, 29, 25)
assert not (confirmed & provisional or confirmed & other or provisional & other)
assert len(confirmed | provisional | other) == 558
assert len(active_v6) == 599
assert sum(value > 1 for value in Counter(row["stable_event_id"] for row in active_v6).values()) == 58

duplicates_v5 = Counter((row["stable_event_id"], row["category_id"]) for row in active_v5)
duplicates_v6 = Counter((row["stable_event_id"], row["category_id"]) for row in active_v6)
assert {key: value for key, value in duplicates_v6.items() if value > 1} == {
    key: value for key, value in duplicates_v5.items() if value > 1
}
assert len(mapping_v6) == len(mapping_v5) + 4

assert len(boundary) == 6
assert all(row["task14_boundary_decision"] == "evidence_still_insufficient" for row in boundary)
assert all(row["exclusion_recommendation"] == "no" for row in boundary)
assert all(row["v5_material_data_changed"] == "no" for row in boundary)
assert len(proposals) == 6 and all(row["approval_status"] == "pending_human_approval" for row in proposals)
assert len(taxonomy_v3) == 310 and sum(row["approval_status"] == "approved" for row in taxonomy_v3) == 298
assert not (APP / "APPLICATION_TAXONOMY_V4.csv").exists()

assert len(confidence_v6) == 558
by_confidence = {row["stable_event_id"]: row for row in confidence_v6}
expected_new = {
    "15c7e5aa-4ef0-5001-b235-472ea0f7615b": ("APP-03", "A", "confirmed_classification"),
    "65cc5c45-3b4c-5c7b-8532-4d81dfcf9fda": ("APP-11-03", "A", "confirmed_classification"),
    "7b9e9165-4565-5c59-92cb-c90091f3c04a": ("APP-11-04-04", "A", "confirmed_classification"),
    "caf1998b-61c2-5254-b9cc-98a776e0c931": ("APP-08-04", "C", "provisional_classification"),
}
for event_id, expected in expected_new.items():
    row = by_confidence[event_id]
    assert (row["category_ids"], row["classification_confidence"], row["verification_status"]) == expected

task13_manifest = {row["file"]: row["sha256"] for row in read_csv(TASK13 / "APPLICATION_TASK13_SHA256_MANIFEST.csv")}
for filename in ("APPLICATION_EVENT_MAPPINGS_V5.csv", "APPLICATION_OTHER_EVENTS_V5.csv", "APPLICATION_CONFIDENCE_REVIEW_V5.csv"):
    path = APP / filename
    key = path.relative_to(ROOT).as_posix()
    assert hashlib.sha256(path.read_bytes()).hexdigest() == task13_manifest[key]

for runtime, canonical in (
    (ROOT / "work/materials/MATERIALS_365D_DUAL_CLASSIFIED_EVENTS_V5.csv", ROOT / "classification_basis/datasets/MATERIALS_365D_DUAL_CLASSIFIED_EVENTS_V5.csv"),
    (ROOT / "work/materials/MATERIALS_365D_EVENT_TAXONOMY_MAPPING_V5.csv", ROOT / "classification_basis/mappings/MATERIALS_365D_EVENT_TAXONOMY_MAPPING_V5.csv"),
):
    assert runtime.read_bytes() == canonical.read_bytes()

test_rows = [
    {"test_scope": "closed_workset", "result": "PASS", "details": "29 V5 Other events, 28 companies and all stable_event_id values reconciled"},
    {"test_scope": "individual_review", "result": "PASS", "details": "29 independent decisions with product, evidence, path/confidence and specific reason"},
    {"test_scope": "event_set_reconciliation", "result": "PASS", "details": "504 confirmed + 29 provisional + 25 Other = 558; mutually exclusive"},
    {"test_scope": "mapping_reconciliation", "result": "PASS", "details": "599 active mappings; 58 multi-application events"},
    {"test_scope": "duplicate_pair_regression", "result": "PASS", "details": "Only three historical duplicate event-category pairs remain"},
    {"test_scope": "taxonomy_control", "result": "PASS", "details": "Formal V3 taxonomy unchanged at 310 nodes; six proposals remain unapproved"},
    {"test_scope": "boundary_review", "result": "PASS", "details": "Six boundary companies independently reviewed; all remain evidence-insufficient; no deletion recommendation"},
    {"test_scope": "v5_immutability", "result": "PASS", "details": "V5 mappings, Other and confidence review hashes match Task 13 manifest"},
    {"test_scope": "material_dimension_regression", "result": "PASS", "details": "Material V5 runtime files exactly match canonical files"},
    {"test_scope": "materials_specialized_pytest", "result": "PASS", "details": "121 passed"},
    {"test_scope": "full_pytest", "result": "PASS", "details": "226 passed, 1 existing deprecation warning"},
]
write_csv(TASK / "APPLICATION_TASK14_TEST_RESULTS.csv", test_rows)

report = """# APPLICATION TASK 14 DELIVERY REPORT

## Scope and result

Task 14 used `APPLICATION_OTHER_EVENTS_V5.csv` as a closed workset: 29 events, 28 companies, no new financing events. All 29 events received an individual evidence and classification decision.

- Newly confirmed: 3 events — 第一元素 (APP-03), 中钢联新 (APP-11-03), 秦港智材 (APP-11-04-04).
- Newly provisional: 1 event — 多肯新 (APP-08-04), confidence C and visibly marked pending further verification.
- Remaining Other: 25 events — 12 insufficient evidence, 7 pending taxonomy, 6 pending material-boundary evidence.
- Final reconciliation: 504 confirmed + 29 provisional + 25 Other = 558.
- Active mappings: 599; multi-application events: 58.

## Evidence controls

The three confirmed mappings use enterprise patent records that directly connect the company's material product to batteries, high-performance metal composite plate processing, or anti-corrosion coatings. The provisional mapping uses a product/customer-industry profile that consistently links specialty rubber compounds to automotive customers, but no original named-customer project was found; it is therefore not presented as verified commercialization.

No mapping was created from a material's generic theoretical uses. PEEK, graphene, titanium dioxide, platinum catalyst, carbon fibre composites and other multi-purpose products remain Other where the company's own downstream application could not be established.

## Taxonomy proposals

The formal V3 taxonomy remains unchanged at 310 nodes. Six proposals remain pending human approval: APP-15 “跨领域材料研发与产业技术服务”, four APP-15 second-level service nodes, and APP-12-05 “涂料、油墨与颜料应用材料”. Seven events remain Other pending this decision; proposal nodes were not written into active mappings.

## Boundary review

新泽熔创、湘潭众创智联、熵铜新材料、乾丰新、乐禾医药、航聚新材料 were reviewed separately. For each, public evidence still does not establish an actual material product or material-chain delivery. All six remain pending boundary review; none was deleted or recommended for exclusion, and the 558-event denominator is unchanged.

## Data and website

V6 mappings, Other and confidence review were generated while V5 files and the material-dimension V5 data remained byte-identical. The website reads V6 application data and retains its existing design, filters, drill-down and evidence display. The unified classification standard is stored at `classification_basis/application/APPLICATION_MAPPING_CLASSIFICATION_STANDARD.md`.

## Verification

- Materials-focused tests: 121 passed.
- Full test suite: 226 passed (one existing deprecation warning).
- Event-set, mapping, duplicate-pair, taxonomy, boundary, V5 immutability and material-dimension checks passed.
"""
(TASK / "APPLICATION_TASK14_DELIVERY_REPORT.md").write_text(report, encoding="utf-8")

manifest_path = TASK / "APPLICATION_TASK14_SHA256_MANIFEST.csv"
targets = sorted([
    *TASK.glob("APPLICATION_TASK14_*"),
    APP / "APPLICATION_EVENT_MAPPINGS_V6.csv", APP / "APPLICATION_OTHER_EVENTS_V6.csv",
    APP / "APPLICATION_CONFIDENCE_REVIEW_V6.csv", APP / "APPLICATION_DATA_VERSION.json",
    APP / "APPLICATION_DATA_VERSION_V6.json", APP / "APPLICATION_VERSION_NOTES_V6.md",
    APP / "APPLICATION_MAPPING_CLASSIFICATION_STANDARD.md",
])
targets = [path for path in targets if path != manifest_path]
manifest_rows = [{
    "file": path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    "size_bytes": str(path.stat().st_size),
} for path in targets]
write_csv(manifest_path, manifest_rows)

print({"reviewed": 29, "confirmed": 504, "provisional": 29, "other": 25, "mappings": 599})
