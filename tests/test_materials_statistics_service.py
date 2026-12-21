from pathlib import Path

import pytest

from funding_radar.materials_service import MaterialsDataService


ROOT = Path(__file__).resolve().parents[1]
MATERIALS_DIR = ROOT / "work" / "materials"
CLASSIFICATION_BASIS_DIR = ROOT / "classification_basis"
APPLICATION_OTHER_GROUPS = ("潜在应用", "已确认材料业务但用途未确定", "材料边界待核验")


def application_other_ids(result):
    return {
        row["stable_event_id"]
        for name in APPLICATION_OTHER_GROUPS
        for row in result["other_groups"][name]
    }


@pytest.fixture(scope="module")
def service() -> MaterialsDataService:
    return MaterialsDataService(MATERIALS_DIR)


@pytest.mark.parametrize("runtime,canonical", [
    ("MATERIALS_365D_DUAL_CLASSIFIED_EVENTS_V9.csv", "datasets/MATERIALS_365D_DUAL_CLASSIFIED_EVENTS_V9.csv"),
    ("MATERIALS_365D_EVENT_TAXONOMY_MAPPING_V9.csv", "mappings/MATERIALS_365D_EVENT_TAXONOMY_MAPPING_V9.csv"),
    ("MATERIALS_V5_MULTILABEL_CLASSIFICATION_AUDIT.csv", "evidence/MATERIALS_V5_MULTILABEL_CLASSIFICATION_AUDIT.csv"),
    ("MATERIALS_V5_REMAINING_UNCLASSIFIED.csv", "reviews/MATERIALS_V5_REMAINING_UNCLASSIFIED.csv"),
    ("build_materials_v5_multilabel.py", "scripts/build_materials_v5_multilabel.py"),
])
def test_canonical_classification_basis_matches_runtime_files(runtime, canonical):
    assert (MATERIALS_DIR / runtime).read_bytes() == (CLASSIFICATION_BASIS_DIR / canonical).read_bytes()


@pytest.mark.parametrize("days", [30, 90, 365])
@pytest.mark.parametrize("dimension, category_count", [("material", 7), ("application", 17)])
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
    assert result["data_as_of"] == "2026-12-21"
    assert result["coverage_start"] == "2026-11-22"
    assert result["coverage_end"] == "2026-12-21"


def test_other_groups_are_mutually_exclusive(service):
    result = service.window(365, "application")
    potential = {row["stable_event_id"] for row in result["other_groups"]["潜在应用"]}
    unknown = {row["stable_event_id"] for row in result["other_groups"]["已确认材料业务但用途未确定"]}
    boundary = {row["stable_event_id"] for row in result["other_groups"]["材料边界待核验"]}
    excluded = {row["stable_event_id"] for row in result["other_groups"]["不纳入材料统计"]}
    groups = [potential, unknown, boundary, excluded]
    assert all(not (left & right) for index, left in enumerate(groups) for right in groups[index + 1:])
    assert len(potential | unknown | boundary) == result["other_event_count"]
    assert (len(potential), len(unknown), len(boundary)) == (0, 3, 4)
    assert len(excluded) == result["out_of_scope_event_count"]


def test_taxonomy_tree_retains_all_formal_nodes(service):
    def flatten(nodes):
        for node in nodes:
            yield node
            yield from flatten(node["children"])

    material = list(flatten(service.window(365, "material")["taxonomy_tree"]))
    application = list(flatten(service.window(365, "application")["taxonomy_tree"]))
    assert len(material) + len(application) == 481
    assert len([node for node in material if node["category_level"] == 1]) == 6
    assert len([node for node in application if node["category_level"] == 1]) == 16


def test_application_web_taxonomy_has_expected_levels_and_valid_parents(service):
    def flatten(nodes):
        for node in nodes:
            yield node
            yield from flatten(node["children"])

    nodes = list(flatten(service.window(365, "application")["taxonomy_tree"]))
    by_id = {node["category_id"]: node for node in nodes}
    assert len(by_id) == 327
    assert {level: sum(node["category_level"] == level for node in nodes) for level in (1, 2, 3)} == {
        1: 16, 2: 74, 3: 237,
    }
    for node in nodes:
        if node["category_level"] == 1:
            assert node["parent_id"] == ""
        else:
            assert by_id[node["parent_id"]]["category_level"] == node["category_level"] - 1


def test_application_web_reconciles_current_365_day_event_states(service):
    result = service.window(365, "application")
    assert result["confirmed_classified_event_count"] == 502
    assert result["provisional_classified_event_count"] == 30
    assert result["classified_event_count"] == 532
    assert result["product_function_classified_event_count"] == 13
    assert result["candidate_classified_event_count"] == 30
    assert result["other_event_count"] == 7
    assert result["application_mapping_count"] == 593
    assert result["potential_application_event_count"] == 0
    assert result["potential_application_mapping_count"] == 0
    assert result["confirmed_material_application_unknown_count"] == 3
    assert result["application_pending_boundary_count"] == 4
    assert result["multi_application_event_count"] == 54
    assert result["classified_event_count"] + result["other_event_count"] == 539

    confirmed = {row["stable_event_id"] for row in result["financing_events"] if row.get("verification_status") == "confirmed_classification"}
    provisional = {row["stable_event_id"] for row in result["financing_events"] if row.get("verification_status") == "provisional_classification"}
    other = application_other_ids(result)
    assert not (confirmed & provisional or confirmed & other or provisional & other)
    assert len(confirmed) == 502
    assert len(provisional) == 30
    assert len(other) == 7

    other_ids = application_other_ids(result)
    assert "13699212-dee4-5163-a376-9baad86a069d" not in other_ids
    approved_detail = service.application_event_detail("13699212-dee4-5163-a376-9baad86a069d")
    assert approved_detail is not None
    assert {row["category_id"] for row in approved_detail["mappings"]} == {"APP-10-02-02"}
    assert "6e9c9152-32e0-5d2e-8b5c-a998b4e00acf" not in other_ids


def test_current_canonical_application_sources_and_review_outcomes(service):
    application_dir = CLASSIFICATION_BASIS_DIR / "application"
    assert service.APPLICATION_WEB_TAXONOMY_FILE == application_dir / "APPLICATION_TAXONOMY_V7.csv"
    assert service.APPLICATION_WEB_MAPPING_FILE == application_dir / "APPLICATION_EVENT_MAPPINGS_V13.csv"
    assert service.APPLICATION_WEB_POTENTIAL_FILE == application_dir / "APPLICATION_POTENTIAL_MAPPINGS_V13.csv"
    assert service.APPLICATION_WEB_OTHER_FILE == application_dir / "APPLICATION_OTHER_EVENTS_V13.csv"


@pytest.mark.parametrize("event_id,category_id,basis,confidence", [
    ("06cb0c36-1ea2-53bd-9296-af0f2c40602e", "APP-01", "industry_chain_application", "B"),
    ("480ab72d-6f84-553c-b07d-28610b1576f0", "APP-14-04", "direct_application", "A"),
])
def test_dec21_increment_events_are_formally_classified(service, event_id, category_id, basis, confidence):
    detail = service.application_event_detail(event_id)
    assert detail is not None
    assert len(detail["mappings"]) == 1
    assert detail["mappings"][0]["category_id"] == category_id
    assert detail["mappings"][0]["classification_basis_type"] == basis
    assert detail["mappings"][0]["classification_confidence"] == confidence
    assert detail["mappings"][0]["verification_status"] == "confirmed_classification"
    assert event_id not in application_other_ids(service.window(365, "application"))


def test_xinzerongchuang_provisional_product_function_mapping(service):
    event_id = "29578589-bba2-5595-b81e-bf2123f5a9ea"
    detail = service.application_event_detail(event_id)
    assert detail is not None
    assert detail["mappings"][0]["category_id"] == "APP-16-09"
    assert detail["mappings"][0]["classification_confidence"] == "C"
    assert detail["mappings"][0]["classification_basis_type"] == "product_function_classification"
    assert detail["mappings"][0]["verification_status"] == "provisional_classification"
    assert detail["mappings"][0]["terminal_application_status"] == "not_asserted"
    result = service.window(365, "application")
    assert event_id not in application_other_ids(result)


@pytest.mark.parametrize("event_id,category_id", [
    ("dd57e1d6-009c-5eb8-834b-e89842756acb", "APP-16-03"),
    ("b1d72fdb-d999-5a39-800f-35e1d802b361", "APP-16-04"),
    ("ca0c6453-48ef-571d-af33-b9dc6895e015", "APP-16-02"),
    ("f0168bbf-b689-528f-be13-064fab0e8d37", "APP-16-02"),
    ("d3dda5f2-3869-5f66-a4c1-e2878ff952e3", "APP-16-03"),
    ("c53af44c-d99c-5c71-8336-2fc272f31cf8", "APP-16-08"),
    ("d71b071d-8be4-52d8-954d-6efb96132549", "APP-16-08"),
    ("f1f759e0-b202-5de6-bef4-7f19d46203cf", "APP-16-08"),
    ("de12cf6c-9259-5457-871f-214a4965a5bb", "APP-16-07"),
    ("8cffc667-200d-5311-9f5a-92d96642095f", "APP-16-01"),
    ("61430e23-4170-5d22-aa5a-fd6230a5248a", "APP-16-03"),
])
def test_task16_product_function_mapping_is_formal_and_scoped(service, event_id, category_id):
    detail = service.application_event_detail(event_id)
    assert detail is not None
    assert {row["category_id"] for row in detail["mappings"]} == {category_id}
    assert detail["potential_mappings"] == []
    mapping = detail["mappings"][0]
    assert mapping["classification_basis_type"] == "product_function_classification"
    assert mapping["mapping_scope"] == "cross_industry_product_function"
    assert mapping["terminal_application_status"] == "not_asserted"
    assert mapping["verification_status"] == "confirmed_classification"

    result = service.window(365, "application")
    assert event_id not in application_other_ids(result)
    assert event_id in next(item["event_ids"] for item in result["primary_category_statistics"] if item["category_id"] == "APP-16")


def test_task16_product_function_mapping_is_visible_in_category_detail(service):
    detail = service.category_detail(365, "application", "APP-16-03")
    assert "dd57e1d6-009c-5eb8-834b-e89842756acb" in {
        row["stable_event_id"] for row in detail["primary_events"]
    }
    assert "dd57e1d6-009c-5eb8-834b-e89842756acb" in detail["node"]["event_ids"]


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
    other_ids = application_other_ids(result)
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
    other_ids = application_other_ids(result)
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
    other_ids = application_other_ids(result)
    assert approved_ids.isdisjoint(other_ids)
    visible_ids = {row["stable_event_id"] for row in result["financing_events"]}
    for event_id in approved_ids & visible_ids:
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


def test_v6_sources_and_statuses_are_active(service):
    assert service.EVENTS_FILE.endswith("_V9.csv")
    assert service.MAPPING_FILE.endswith("_V9.csv")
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


def test_v6_retains_in_window_task7_statuses_and_provisional_flags(service):
    result = service.window(365, "material")
    events = {row["stable_event_id"]: row for row in result["financing_events"]}
    assert events["255aeee6-6831-5013-8053-ea0af163aad2"]["classification_basis_type"] == "direct"
    assert events["bba37a65-4789-5a64-a03d-42b00bfe8456"]["material_provisional"] == "yes"


def test_december_increment_is_present_once_and_fully_classified(service):
    result = service.window(365, "application")
    increment = [row for row in result["financing_events"] if "2026-12-03" <= row["date"] <= "2026-12-17"]
    assert len(increment) == 21
    assert len({row["stable_event_id"] for row in increment}) == 21
    assert {row["company"] for row in increment} >= {"玻纳刻", "普特医疗", "致真存储", "开物纪"}
    assert all(row["verification_status"] == "confirmed_classification" for row in increment)
    assert all(row["application_mapping_count"] >= 1 for row in increment)
    assert sum(row["application_mapping_count"] for row in increment) == 23
    by_company = {row["company"]: row for row in increment}
    assert by_company["隐功科技"]["category_id"] == "APP-03"
    assert by_company["玻纳刻"]["category_id"] == "APP-07-03"
    assert by_company["开物纪"]["category_id"] == "APP-15-01"
    assert by_company["俐玛精测"]["category_id"] == "APP-16-07"
    assert by_company["灵动佳芯"]["application_mapping_count"] == 3


def test_december_21_news_increment_is_present_once_and_formally_classified(service):
    result = service.window(365, "application")
    increment = [row for row in result["financing_events"] if row["date"] >= "2026-12-18"]
    assert len(increment) == 2
    assert len({row["stable_event_id"] for row in increment}) == 2
    assert {row["company"] for row in increment} == {"唯铂莱", "克洛诺斯"}
    assert all(row["verification_status"] == "confirmed_classification" for row in increment)
    assert all(row["application_mapping_count"] == 1 for row in increment)
    assert {row["category_id"] for row in increment} == {"APP-01", "APP-14-04"}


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
