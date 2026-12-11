from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "classification_basis" / "application"
EVENT_ID = "29578589-bba2-5595-b81e-bf2123f5a9ea"


def read_csv(name: str) -> list[dict[str, str]]:
    path = APP / name
    assert path.read_bytes().startswith(b"\xef\xbb\xbf"), f"{name} must be UTF-8-SIG"
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


mappings = [row for row in read_csv("APPLICATION_EVENT_MAPPINGS_V9.csv") if row["display_active"] == "yes"]
other = read_csv("APPLICATION_OTHER_EVENTS_V9.csv")
confidence = read_csv("APPLICATION_CONFIDENCE_REVIEW_V9.csv")
taxonomy = read_csv("APPLICATION_TAXONOMY_V6.csv")
approval = read_csv("APPLICATION_TAXONOMY_APPROVAL_RECORD_V6.csv")
potential = read_csv("APPLICATION_POTENTIAL_MAPPINGS_V9.csv")
version = json.loads((APP / "APPLICATION_DATA_VERSION.json").read_text(encoding="utf-8"))

pairs = Counter((row["stable_event_id"], row["category_id"]) for row in mappings)
assert max(pairs.values()) == 2 and sum(count > 1 for count in pairs.values()) == 3
assert len(mappings) == 616 and len(other) == 8 and len(confidence) == 558 and len(taxonomy) == 326
assert not potential
assert EVENT_ID not in {row["stable_event_id"] for row in other}
target = [row for row in mappings if row["stable_event_id"] == EVENT_ID]
assert len(target) == 1
assert target[0]["category_id"] == "APP-16-09"
assert target[0]["classification_confidence"] == "C"
assert target[0]["verification_status"] == "provisional_classification"
assert target[0]["classification_basis_type"] == "product_function_classification"
assert target[0]["terminal_application_status"] == "not_asserted"
assert any(row["category_id"] == "APP-16-09" and row["approval_status"] == "approved" for row in taxonomy)
assert any(row["category_id"] == "APP-16-09" and row["approval_status"] == "approved" for row in approval)

confirmed = {row["stable_event_id"] for row in mappings if row["verification_status"] == "confirmed_classification"}
provisional = {row["stable_event_id"] for row in mappings if row["verification_status"] == "provisional_classification"}
other_ids = {row["stable_event_id"] for row in other}
assert not (confirmed & provisional or confirmed & other_ids or provisional & other_ids)
assert (len(confirmed), len(provisional), len(other_ids)) == (520, 30, 8)
assert len(confirmed | provisional | other_ids) == 558
assert version["reconciliation"] == "520 confirmed + 30 provisional + 8 Other = 558."

print("application v9 validation passed: 520 confirmed; 30 provisional; 8 Other; 616 mappings; 326 taxonomy nodes")
