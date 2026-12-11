from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "classification_basis" / "application"
TASK15 = ROOT / "work" / "materials" / "application_classification" / "task_15"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    mappings = read_csv(APP / "APPLICATION_EVENT_MAPPINGS_V8.csv")
    potential = read_csv(APP / "APPLICATION_POTENTIAL_MAPPINGS_V8.csv")
    other = read_csv(APP / "APPLICATION_OTHER_EVENTS_V8.csv")
    confidence = read_csv(APP / "APPLICATION_CONFIDENCE_REVIEW_V8.csv")
    taxonomy = read_csv(APP / "APPLICATION_TAXONOMY_V5.csv")
    boundary = read_csv(APP / "APPLICATION_FINAL_BOUNDARY_REVIEW.csv")
    version = json.loads((APP / "APPLICATION_DATA_VERSION.json").read_text(encoding="utf-8"))

    active = [row for row in mappings if row["display_active"] == "yes"]
    confirmed = {row["stable_event_id"] for row in active if row["verification_status"] == "confirmed_classification"}
    provisional = {row["stable_event_id"] for row in active if row["verification_status"] == "provisional_classification"}
    product_function = [row for row in active if row["classification_basis_type"] == "product_function_classification"]
    other_ids = {row["stable_event_id"] for row in other}
    counts = Counter(row["stable_event_id"] for row in active)

    assert (len(active), len(confirmed), len(provisional), len(product_function), len(other)) == (615, 520, 29, 14, 9)
    assert all(row["mapping_scope"] == "cross_industry_product_function" for row in product_function)
    assert all(row["terminal_application_status"] == "not_asserted" for row in product_function)
    assert all(row["classification_confidence"] == "B" for row in product_function)
    assert len({row["stable_event_id"] for row in product_function}) == 14
    assert sum(value > 1 for value in counts.values()) == 58
    assert not (confirmed & provisional or confirmed & other_ids or provisional & other_ids)
    assert len(confirmed | provisional | other_ids) == 558

    assert potential == []
    assert Counter(row["final_application_state"] for row in other) == {
        "confirmed_material_application_unknown": 3, "pending_material_boundary": 6,
    }
    assert len(boundary) == 6 and len(confidence) == 558 and len(taxonomy) == 325
    assert Counter(row["category_level"] for row in taxonomy) == {"1": 16, "2": 72, "3": 237}
    assert sum(row["approval_status"] == "approved" for row in taxonomy) == 313
    assert all(row["task16_boundary_decision"] == "unable_to_confirm_material_boundary" for row in boundary)
    assert all(row["exclusion_recommendation"] == "no" for row in boundary)
    assert version["reconciliation"] == "520 confirmed + 29 provisional + 9 Other = 558."

    prior_manifest = {row["file"]: row["sha256"] for row in read_csv(TASK15 / "APPLICATION_TASK15_SHA256_MANIFEST.csv")}
    immutable_v7 = [
        "classification_basis/application/APPLICATION_CONFIDENCE_REVIEW_V7.csv",
        "classification_basis/application/APPLICATION_EVENT_MAPPINGS_V7.csv",
        "classification_basis/application/APPLICATION_OTHER_EVENTS_V7.csv",
        "classification_basis/application/APPLICATION_TAXONOMY_V4.csv",
        "classification_basis/application/APPLICATION_DATA_VERSION_V7.json",
    ]
    assert all(sha256(ROOT / rel) == prior_manifest[rel] for rel in immutable_v7)

    generated_csvs = [
        APP / "APPLICATION_EVENT_MAPPINGS_V8.csv", APP / "APPLICATION_POTENTIAL_MAPPINGS_V8.csv",
        APP / "APPLICATION_OTHER_EVENTS_V8.csv", APP / "APPLICATION_CONFIDENCE_REVIEW_V8.csv",
        APP / "APPLICATION_FINAL_BOUNDARY_REVIEW.csv", APP / "APPLICATION_TAXONOMY_V5.csv",
    ]
    assert all(path.read_bytes().startswith(b"\xef\xbb\xbf") for path in generated_csvs)
    print("task16 validation passed: 520 confirmed; 29 provisional; 14 product-function; 9 Other; 615 mappings; 325 taxonomy nodes")


if __name__ == "__main__":
    main()
