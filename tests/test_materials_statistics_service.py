from pathlib import Path

import pytest

from funding_radar.materials_service import MaterialsDataService


ROOT = Path(__file__).resolve().parents[1]
MATERIALS_DIR = ROOT / "work" / "materials"
CLASSIFICATION_BASIS_DIR = ROOT / "classification_basis"


@pytest.fixture(scope="module")
def service() -> MaterialsDataService:
    return MaterialsDataService(MATERIALS_DIR)


@pytest.mark.parametrize("runtime,canonical", [
    ("MATERIALS_365D_DUAL_CLASSIFIED_EVENTS_V5.csv", "datasets/MATERIALS_365D_DUAL_CLASSIFIED_EVENTS_V5.csv"),
    ("MATERIALS_365D_EVENT_TAXONOMY_MAPPING_V5.csv", "mappings/MATERIALS_365D_EVENT_TAXONOMY_MAPPING_V5.csv"),
    ("MATERIALS_V5_MULTILABEL_CLASSIFICATION_AUDIT.csv", "evidence/MATERIALS_V5_MULTILABEL_CLASSIFICATION_AUDIT.csv"),
    ("MATERIALS_V5_REMAINING_UNCLASSIFIED.csv", "reviews/MATERIALS_V5_REMAINING_UNCLASSIFIED.csv"),
    ("build_materials_v5_multilabel.py", "scripts/build_materials_v5_multilabel.py"),
])
def test_canonical_classification_basis_matches_runtime_files(runtime, canonical):
    assert (MATERIALS_DIR / runtime).read_bytes() == (CLASSIFICATION_BASIS_DIR / canonical).read_bytes()


@pytest.mark.parametrize("days", [30, 90, 365])
@pytest.mark.parametrize("dimension, category_count", [("material", 7), ("application", 14)])
def test_six_window_dimension_combinations_reconcile(service, days, dimension, category_count):
    result = service.window(days, dimension)
    stats = result["primary_category_statistics"]
    assert len(stats) == category_count
    category_total = sum(item["event_count"] for item in stats)
    if dimension == "material":
        assert category_total >= result["chart_denominator"]
    else:
        assert category_total == result["chart_denominator"]
    assert result["chart_denominator"] + result["out_of_scope_event_count"] == result["source_event_count"]
    assert result["other_event_count"] == stats[-1]["event_count"]
    assert len({event_id for item in stats for event_id in item["event_ids"]}) == result["chart_denominator"]


def test_windows_are_nested_and_dimension_does_not_change_source_set(service):
    by_dimension = {}
    for dimension in ("material", "application"):
        sets = []
        for days in (30, 90, 365):
            result = service.window(days, dimension)
            sets.append({row["stable_event_id"] for row in result["financing_events"]})
        assert sets[0] <= sets[1] <= sets[2]
        by_dimension[dimension] = sets
    assert by_dimension["material"] == by_dimension["application"]


def test_dynamic_data_as_of_and_inclusive_windows(service):
    result = service.window(30, "material")
    assert result["data_as_of"] == "2026-12-02"
    assert result["coverage_start"] == "2026-11-03"
    assert result["coverage_end"] == "2026-12-02"


def test_other_groups_are_mutually_exclusive(service):
    result = service.window(365, "application")
    pending = {row["stable_event_id"] for row in result["other_groups"]["待分类"]}
    boundary = {row["stable_event_id"] for row in result["other_groups"]["材料边界待核验"]}
    excluded = {row["stable_event_id"] for row in result["other_groups"]["不纳入材料统计"]}
    assert not (pending & boundary or pending & excluded or boundary & excluded)
    assert len(pending | boundary) == result["other_event_count"]
    assert len(excluded) == result["out_of_scope_event_count"]


def test_taxonomy_tree_retains_all_formal_nodes(service):
    def flatten(nodes):
        for node in nodes:
            yield node
            yield from flatten(node["children"])

    material = list(flatten(service.window(365, "material")["taxonomy_tree"]))
    application = list(flatten(service.window(365, "application")["taxonomy_tree"]))
    assert len(material) + len(application) == 449
    assert len([node for node in material if node["category_level"] == 1]) == 6
    assert len([node for node in application if node["category_level"] == 1]) == 13


def test_v5_sources_and_statuses_are_active(service):
    assert service.EVENTS_FILE.endswith("_V5.csv")
    assert service.MAPPING_FILE.endswith("_V5.csv")
    assert service.TAXONOMY_FILE == "MATERIALS_TAXONOMY_1207_V2_FULL.csv"
    result = service.window(365, "material")
    formal_ids = {
        event_id
        for row in result["primary_category_statistics"][:-1]
        for event_id in row["event_ids"]
    }
    assert "f1f759e0-b202-5de6-bef4-7f19d46203cf" in formal_ids  # classified_inferred
    assert "b1626bab-6b2f-5d6f-a1e8-822fa2eff738" in formal_ids  # classified_related
    assert "255aeee6-6831-5013-8053-ea0af163aad2" in formal_ids  # task 7 direct evidence
    assert "ed5ef809-c6cc-5fb4-a453-e9a826ccbbfb" in formal_ids  # task 7 related evidence


def test_v5_retains_task7_statuses_and_provisional_flags(service):
    result = service.window(365, "material")
    events = {row["stable_event_id"]: row for row in result["financing_events"]}
    assert events["255aeee6-6831-5013-8053-ea0af163aad2"]["classification_basis_type"] == "direct"
    assert events["ed5ef809-c6cc-5fb4-a453-e9a826ccbbfb"]["business_role"] == "material_manufacturer"
    assert events["bba37a65-4789-5a64-a03d-42b00bfe8456"]["material_provisional"] == "yes"


def test_material_multilabel_events_count_in_each_confirmed_category(service):
    result = service.window(365, "material")
    stats = {row["category_id"]: set(row["event_ids"]) for row in result["primary_category_statistics"]}
    fengrui = "d58002ef-abc7-5d84-b69d-c90675576342"
    yifeide = "de12cf6c-9259-5457-871f-214a4965a5bb"
    shengui = "d5b15fff-53b7-5ee9-bb8a-0b0ae9fdf411"
    assert fengrui in stats["MAT-02"] and fengrui in stats["MAT-04"]
    assert yifeide in stats["MAT-01"] and yifeide in stats["MAT-02"] and yifeide in stats["MAT-04"]
    assert shengui in stats["MAT-04"] and shengui in stats["MAT-05"]
    assert sum(row["event_count"] for row in result["primary_category_statistics"]) > result["chart_denominator"]


def test_named_semantic_corrections(service):
    result = service.window(365, "application")
    events = {row["stable_event_id"]: row for row in result["financing_events"]}
    assert events["ce72747b-5b00-55e0-b999-82dbd6502d78"]["category_id"] == "APP-01-02"
    assert events["18c5c386-a4e5-5144-bd22-9a893dc39e15"]["category_id"] == "APP-01"
    assert events["1c3fd5cc-d1f7-5d62-8647-c6bdf4f58689"]["category_id"] == "APP-01-03"
    assert events["94131365-b3c3-5f83-970d-40ae12ad96bd"]["category_id"] == "APP-07-03"


def test_invalid_parameters(service):
    with pytest.raises(ValueError):
        service.window(7, "material")
    with pytest.raises(ValueError):
        service.window(30, "unknown")
