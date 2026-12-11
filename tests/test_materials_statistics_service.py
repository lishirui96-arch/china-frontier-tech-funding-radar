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
@pytest.mark.parametrize("dimension, category_count", [("material", 7), ("application", 16)])
def test_six_window_dimension_combinations_reconcile(service, days, dimension, category_count):
    result = service.window(days, dimension)
    stats = result["primary_category_statistics"]
    assert len(stats) == category_count
    category_total = sum(item["event_count"] for item in stats)
    assert category_total >= result["chart_denominator"]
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
    assert len(material) + len(application) == 470
    assert len([node for node in material if node["category_level"] == 1]) == 6
    assert len([node for node in application if node["category_level"] == 1]) == 15


def test_application_web_taxonomy_has_expected_levels_and_valid_parents(service):
    def flatten(nodes):
        for node in nodes:
            yield node
            yield from flatten(node["children"])

    nodes = list(flatten(service.window(365, "application")["taxonomy_tree"]))
    by_id = {node["category_id"]: node for node in nodes}
    assert len(by_id) == 316
    assert {level: sum(node["category_level"] == level for node in nodes) for level in (1, 2, 3)} == {
        1: 15, 2: 64, 3: 237,
    }
    for node in nodes:
        if node["category_level"] == 1:
            assert node["parent_id"] == ""
        else:
            assert by_id[node["parent_id"]]["category_level"] == node["category_level"] - 1


def test_application_web_reconciles_task13_confidence_sets(service):
    result = service.window(365, "application")
    assert result["confirmed_classified_event_count"] == 506
    assert result["provisional_classified_event_count"] == 29
    assert result["classified_event_count"] == 535
    assert result["candidate_classified_event_count"] == 29
    assert result["other_event_count"] == 23
    assert result["application_mapping_count"] == 601
    assert result["multi_application_event_count"] == 58
    assert result["classified_event_count"] + result["other_event_count"] == 558

    confirmed = {row["stable_event_id"] for row in result["financing_events"] if row.get("verification_status") == "confirmed_classification"}
    provisional = {row["stable_event_id"] for row in result["financing_events"] if row.get("verification_status") == "provisional_classification"}
    other = {row["stable_event_id"] for row in result["other_groups"]["待分类"]}
    assert not (confirmed & provisional or confirmed & other or provisional & other)
    assert len(confirmed) == 506
    assert len(provisional) == 29
    assert len(other) == 23

    other_ids = {row["stable_event_id"] for row in result["other_groups"]["待分类"]}
    assert "13699212-dee4-5163-a376-9baad86a069d" not in other_ids
    approved_detail = service.application_event_detail("13699212-dee4-5163-a376-9baad86a069d")
    assert approved_detail is not None
    assert {row["category_id"] for row in approved_detail["mappings"]} == {"APP-10-02-02"}
    assert "6e9c9152-32e0-5d2e-8b5c-a998b4e00acf" not in other_ids


def test_task13_canonical_application_sources_and_review_outcomes(service):
    application_dir = CLASSIFICATION_BASIS_DIR / "application"
    assert service.APPLICATION_WEB_TAXONOMY_FILE == application_dir / "APPLICATION_TAXONOMY_V4.csv"
    assert service.APPLICATION_WEB_MAPPING_FILE == application_dir / "APPLICATION_EVENT_MAPPINGS_V7.csv"
    assert service.APPLICATION_WEB_OTHER_FILE == application_dir / "APPLICATION_OTHER_EVENTS_V7.csv"


@pytest.mark.parametrize("event_id,category_id,confidence", [
    ("31acd606-3103-5be4-9a7e-9e060fc9b1fc", "APP-15-02", "B"),
    ("c48804c9-62f8-51f7-a6b3-29ddd46b60bd", "APP-12-05", "A"),
])
def test_task15_mapping_metadata(service, event_id, category_id, confidence):
    detail = service.application_event_detail(event_id)
    assert detail is not None
    assert {row["category_id"] for row in detail["mappings"]} == {category_id}
    assert detail["event"]["classification_confidence"] == confidence
    assert detail["event"]["verification_status"] == "confirmed_classification"


def test_task15_taxonomy_nodes_are_routable(service):
    def flatten(nodes):
        for node in nodes:
            yield node
            yield from flatten(node["children"])

    result = service.window(365, "application")
    node_ids = {node["category_id"] for node in flatten(result["taxonomy_tree"])}
    assert {"APP-15", "APP-15-01", "APP-15-02", "APP-15-03", "APP-15-04", "APP-12-05"} <= node_ids
    assert service.category_detail(365, "application", "APP-15-02")["node"]["category_name"] == "材料中试与产业化服务"


@pytest.mark.parametrize("event_id,category_id,confidence,status", [
    ("15c7e5aa-4ef0-5001-b235-472ea0f7615b", "APP-03", "A", "confirmed_classification"),
    ("65cc5c45-3b4c-5c7b-8532-4d81dfcf9fda", "APP-11-03", "A", "confirmed_classification"),
    ("7b9e9165-4565-5c59-92cb-c90091f3c04a", "APP-11-04-04", "A", "confirmed_classification"),
    ("caf1998b-61c2-5254-b9cc-98a776e0c931", "APP-08-04", "C", "provisional_classification"),
])
def test_task14_mapping_metadata(service, event_id, category_id, confidence, status):
    detail = service.application_event_detail(event_id)
    assert detail is not None
    assert {row["category_id"] for row in detail["mappings"]} == {category_id}
    assert detail["event"]["classification_confidence"] == confidence
    assert detail["event"]["verification_status"] == status

    approved = {
        "4a0248fb-a92a-5ca6-bca7-bb44f84a285f": "APP-11",
        "7df35225-3b79-5045-af2e-cfd7de619738": "APP-07",
        "70ad51de-5bdd-5f36-87d2-f37543df2132": "APP-01-04",
        "0725c663-2093-5f77-8248-a50617f10050": "APP-11",
        "912a3cd1-4627-5c52-b02f-d0993ea889bc": "APP-09",
        "a7a155d2-0a08-5917-b660-3c3a7bb37b5d": "APP-01-04",
        "9d36c8e7-27a1-5424-9ec2-5687038141e5": "APP-11",
    }
    result = service.window(365, "application")
    other_ids = {row["stable_event_id"] for row in result["other_groups"]["待分类"]}
    assert approved.keys().isdisjoint(other_ids)
    for event_id, category_id in approved.items():
        detail = service.application_event_detail(event_id)
        assert detail is not None
        assert {row["category_id"] for row in detail["mappings"]} == {category_id}

    approved_app14_ids = {
        "6a5573bd-c68d-53ef-a1db-a7f900a978da",
        "7385c8d1-99f8-5649-8873-295d22ab7a44",
        "8ba7ce99-63ca-539c-bbab-14edd5cc0fc9",
    }
    assert approved_app14_ids.isdisjoint(other_ids)
    assert service.application_event_detail("8ba7ce99-63ca-539c-bbab-14edd5cc0fc9")["mappings"][0]["category_id"] == "APP-14-03"


@pytest.mark.parametrize("event_id", [
    "9434cd54-511c-5375-8a18-be400d8f6227",
    "a4a65ca6-5151-5938-9836-95018bcc0878",
    "031b6b2f-035d-5b90-85a0-ee341ef56034",
])
def test_task13_provisional_mapping_metadata(service, event_id):
    detail = service.application_event_detail(event_id)
    assert detail is not None
    assert detail["event"]["verification_status"] == "provisional_classification"
    assert detail["event"]["classification_confidence"] == "C"
    assert detail["event"]["provisional_classification"] == "yes"
    assert detail["event"]["classification_basis_type"] == "reasonable_application_inference"
    assert detail["event"]["inference_reason"]


def test_task09_target_has_two_verified_pending_primary_mappings_and_left_other(service):
    event_id = "35ddc722-2656-58f9-88c9-afec0465920a"
    result = service.window(365, "application")
    other_ids = {row["stable_event_id"] for row in result["other_groups"]["待分类"]}
    assert event_id not in other_ids
    detail = service.application_event_detail(event_id)
    assert detail is not None
    assert detail["event"]["company"] == "明斯特新材料"
    assert detail["event"]["date"] == "2026-07-29"
    assert detail["event"]["round"] == "A轮"
    assert {row["category_id"] for row in detail["mappings"]} == {"APP-01-03-02", "APP-05"}
    assert all(row["mapping_type"] == "primary_pending_confirmation" for row in detail["mappings"])
    assert all(row["primary_pending_confirmation"] == "yes" for row in detail["mappings"])
    by_category = {row["category_id"]: row for row in detail["mappings"]}
    assert by_category["APP-01-03-02"]["l1_name"] == "半导体与先进封装材料"
    assert by_category["APP-01-03-02"]["l2_name"] == "晶圆制造"
    assert by_category["APP-01-03-02"]["l3_name"] == "光刻胶"
    assert by_category["APP-05"]["l1_name"] == "增材制造材料"
    assert by_category["APP-05"]["l2_name"] == ""
    assert detail["event"]["investors"]
    assert detail["event"]["source_url"]


def test_primary_pending_confirmation_is_preserved(service):
    detail = service.category_detail(365, "application", "APP-08")
    pending_ids = {row["stable_event_id"] for row in detail["primary_pending_events"]}
    assert "a7959a60-a026-5b51-bf36-04128ca85402" in pending_ids


def test_task10_approved_events_left_other_without_new_duplicate_pairs(service):
    approved_ids = {
        "f93409b6-9152-594f-b157-19886ae6ea89", "adbe2f43-390d-5cd4-9ea2-834b36d6513a",
        "6cbf6943-41b1-57cb-985f-1d50fa85dc4b", "94975d38-2a07-5113-9964-595a9b6fbfe4",
        "70f12f7a-e5a1-5f7c-92cd-917cf3f95403", "a7912ae6-ef95-556c-a507-a5c999da5f76",
        "0da077ca-ef38-5a8d-b88c-3216acfad477", "6fdb0117-afce-5d59-b891-b90a34a1a390",
    }
    result = service.window(365, "application")
    other_ids = {row["stable_event_id"] for row in result["other_groups"]["待分类"]}
    assert approved_ids.isdisjoint(other_ids)
    assert approved_ids <= {row["stable_event_id"] for row in result["financing_events"]}
    for event_id in approved_ids:
        detail = service.application_event_detail(event_id)
        assert detail is not None
        pairs = [(row["category_id"], row["mapping_type"]) for row in detail["mappings"]]
        assert len(pairs) == len(set(pairs))


@pytest.mark.parametrize("event_id", [
    "6cbf6943-41b1-57cb-985f-1d50fa85dc4b",
    "94975d38-2a07-5113-9964-595a9b6fbfe4",
])
def test_task10_zhongnai_multilabel_mappings_are_pending_primary(service, event_id):
    detail = service.application_event_detail(event_id)
    assert detail is not None
    assert {row["category_id"] for row in detail["mappings"]} == {"APP-03", "APP-08"}
    assert all(row["mapping_type"] == "primary_pending_confirmation" for row in detail["mappings"])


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
