from __future__ import annotations

import re

import pytest
from starlette.testclient import TestClient

from funding_radar.materials_service import MaterialsDataService
from public_site.app import app


client = TestClient(app)
service = MaterialsDataService()


EXPECTED = {
    (30, "material"): (29, 24, 5, 0, 29),
    (30, "application"): (29, 29, 0, 0, 29),
    (90, "material"): (115, 107, 8, 0, 115),
    (90, "application"): (115, 114, 1, 0, 115),
    (365, "material"): (541, 515, 24, 2, 539),
    (365, "application"): (541, 532, 7, 2, 539),
}


@pytest.mark.parametrize("days,dimension", EXPECTED)
def test_all_six_filter_combinations_render_from_current_data(days, dimension):
    response = client.get(f"/materials?window={days}&dimension={dimension}")
    assert response.status_code == 200
    assert f'data-window="{days}"' in response.text
    assert f'data-dimension="{dimension}"' in response.text
    assert "MATERIALS_UNIFIED_EVENTS" not in response.text


def test_three_period_buttons_and_two_dimension_buttons_render():
    response = client.get("/materials?window=30&dimension=material")
    assert response.status_code == 200
    for days in (30, 90, 365):
        assert f">近{days}天</a>" in response.text
    assert ">按材料</a>" in response.text
    assert ">按应用</a>" in response.text


def test_time_and_dimension_links_preserve_the_other_filter():
    material = client.get("/materials?window=90&dimension=material").text
    assert 'href="/materials?window=365&amp;dimension=material"' in material
    assert 'href="/materials?window=90&amp;dimension=application"' in material
    application = client.get("/materials?window=365&dimension=application").text
    assert 'href="/materials?window=30&amp;dimension=application"' in application
    assert 'href="/materials?window=365&amp;dimension=material"' in application


def test_direct_url_restores_active_filter_state():
    response = client.get("/materials?window=365&dimension=application")
    assert 'class="materials-period active" href="/materials?window=365&amp;dimension=application"' in response.text
    assert 'class="materials-dimension active" href="/materials?window=365&amp;dimension=application"' in response.text


@pytest.mark.parametrize("dimension,count,other_id", [
    ("material", 7, "MAT-OTHER"),
    ("application", 17, "APP-OTHER"),
])
def test_primary_category_cards_include_zero_count_nodes_and_other(dimension, count, other_id):
    response = client.get(f"/materials?window=30&dimension={dimension}")
    assert response.text.count('class="material-category-card') == count
    assert f'/materials/categories/{other_id}?window=30&amp;dimension={dimension}' in response.text


@pytest.mark.parametrize("days,dimension", EXPECTED)
def test_service_baseline_and_chart_reconciliation(days, dimension):
    source, classified, other, excluded, denominator = EXPECTED[(days, dimension)]
    data = service.window(days, dimension)
    assert (
        data["source_event_count"], data["classified_event_count"], data["other_event_count"],
        data["out_of_scope_event_count"], data["chart_denominator"],
    ) == (source, classified, other, excluded, denominator)
    category_total = sum(row["event_count"] for row in data["primary_category_statistics"])
    assert category_total >= denominator
    assert denominator + excluded == source


def test_chart_uses_service_counts_and_percentages():
    data = service.window(365, "application")
    response = client.get("/materials?window=365&dimension=application")
    for row in data["primary_category_statistics"]:
        assert f'data-category-id="{row["category_id"]}"' in response.text
        assert f"<b>{row['event_count']} 起</b><em>{row['share']:.1%}</em>" in response.text


@pytest.mark.parametrize("category_id,dimension,name", [
    ("MAT-01", "material", "金属材料"),
    ("MAT-01-01", "material", "合金材料"),
    ("MAT-01-01-01", "material", "高温合金"),
    ("APP-01", "application", "半导体与先进封装材料"),
    ("APP-01-04-03", "application", "介电材料"),
])
def test_first_second_and_third_level_category_routes(category_id, dimension, name):
    response = client.get(f"/materials/categories/{category_id}?window=365&dimension={dimension}")
    assert response.status_code == 200
    assert f"<h1>{name}</h1>" in response.text
    assert 'data-window="365"' in response.text
    assert f'data-dimension="{dimension}"' in response.text
    assert "分类关联融资事件" in response.text


def test_category_detail_preserves_filters_and_distinguishes_secondary_events():
    response = client.get("/materials/categories/MAT-01?window=90&dimension=material")
    assert 'href="/materials?window=90&amp;dimension=material"' in response.text
    assert "下级正式分类" in response.text
    detail = service.category_detail(90, "material", "MAT-01")
    if detail["secondary_events"]:
        assert "辅助标签关联事件" in response.text


@pytest.mark.parametrize("dimension,category_id,pending,boundary,excluded,total,chart_other", [
    ("material", "MAT-OTHER", 5, 19, 2, 26, 24),
    ("application", "APP-OTHER", 7, 4, 2, 9, 7),
])
def test_other_pages_show_three_groups_and_correct_365_counts(
    dimension, category_id, pending, boundary, excluded, total, chart_other
):
    response = client.get(f"/materials/categories/{category_id}?window=365&dimension={dimension}")
    assert response.status_code == 200
    assert "待分类" in response.text
    if dimension == "material":
        assert "材料边界待核验" in response.text
        assert "不纳入材料统计" in response.text
        assert f"可查看事件总数{total}起" in response.text
        assert f"计入柱状图的其他事件数{chart_other}起" in response.text
    else:
        assert "其他（待进一步分类）" in response.text
        assert "搜索企业或产品" in response.text
        assert "已确认材料业务但用途未确定" in response.text
        assert "材料边界待核验" in response.text
        assert f"当前窗口{pending}起" in response.text
    data = service.window(365, dimension)
    if dimension == "application":
        assert len(data["other_groups"]["潜在应用"]) == 0
        assert len(data["other_groups"]["已确认材料业务但用途未确定"]) == 3
        assert len(data["other_groups"]["材料边界待核验"]) == 4
    else:
        assert len(data["other_groups"]["待分类"]) == pending
        assert len(data["other_groups"]["材料边界待核验"]) == boundary
    assert len(data["other_groups"]["不纳入材料统计"]) == excluded


def test_out_of_scope_events_are_not_in_default_news_or_chart_denominator():
    data = service.window(30, "material")
    excluded = {row["stable_event_id"] for row in data["other_groups"]["不纳入材料统计"]}
    response = client.get("/materials?window=30&dimension=material")
    assert not excluded & set(re.findall(r'data-event-id="([^"]+)"', response.text))
    assert data["chart_denominator"] + len(excluded) == data["source_event_count"]


@pytest.mark.parametrize("dimension", ["material", "application"])
def test_365_news_pagination_can_access_every_candidate_event(dimension):
    data = service.window(365, dimension)
    expected = {
        row["stable_event_id"] for row in data["financing_events"]
        if row["other_group"] != "不纳入材料统计"
    }
    found = set()
    page = 1
    while True:
        response = client.get(f"/materials?window=365&dimension={dimension}&page={page}")
        assert response.status_code == 200
        found.update(re.findall(r'class="material-news-card" data-event-id="([^"]+)"', response.text))
        match = re.search(rf"第{page}/(\d+)页", response.text)
        assert match
        pages = int(match.group(1))
        if page >= pages:
            break
        page += 1
    assert found == expected


def test_material_pages_do_not_show_financing_amount_fields_or_amount_fragments():
    urls = [
        "/materials?window=365&dimension=material",
        "/materials?window=365&dimension=application",
        "/materials/categories/MAT-01?window=365&dimension=material",
        "/materials/categories/MAT-OTHER?window=365&dimension=material",
    ]
    for url in urls:
        text = client.get(url).text
        assert "融资金额" not in text
        assert not re.search(r"\d+(?:\.\d+)?(?:亿元|万元)", text)


@pytest.mark.parametrize("category_id", [
    "MAT-01-07", "MAT-01-08", "MAT-02-01-04", "MAT-02-07", "MAT-02-08",
    "MAT-03-10", "MAT-03-12", "MAT-04-07", "MAT-04-08", "MAT-05-07",
    "MAT-06-03-05", "MAT-06-03-06", "MAT-06-03-07", "MAT-06-04", "MAT-06-05",
])
def test_all_v2_material_taxonomy_extensions_are_accessible(category_id):
    response = client.get(f"/materials/categories/{category_id}?window=365&dimension=material")
    assert response.status_code == 200
    assert f"{category_id}</small>" in response.text


def test_scope_note_and_business_role_are_visible():
    home = client.get("/materials?window=365&dimension=material")
    assert "统计范围包含材料研发、生产、加工及相关设备、检测、技术服务和具有明确材料产业链关联的企业。" in home.text
    detail = client.get("/materials/categories/MAT-06-05?window=365&dimension=material")
    assert "下游器件及制造" in detail.text


def test_task7_classified_event_shows_external_classification_evidence():
    response = client.get("/materials/categories/MAT-04-06?window=365&dimension=material")
    assert response.status_code == 200
    assert "东科聚芯" in response.text
    assert "分类依据" in response.text
    assert "thepaper.cn/newsDetail_forward_33579058" in response.text


def test_home_and_other_existing_route_still_work_without_material_filter_markup():
    home = client.get("/")
    methodology = client.get("/methodology")
    assert home.status_code == methodology.status_code == 200
    assert "materials-dimension-filter" not in home.text
    assert 'href="/materials"' in home.text


def test_new_application_root_and_leaf_routes_render():
    root = client.get("/materials/categories/APP-14?window=365&dimension=application")
    leaf = client.get("/materials/categories/APP-12-04-06?window=365&dimension=application")
    assert root.status_code == leaf.status_code == 200
    assert "消费与生活应用材料" in root.text
    assert "辐射制冷涂层" in leaf.text


def test_application_other_page_exposes_search_filters_and_stable_ids():
    response = client.get("/materials/categories/APP-OTHER?window=365&dimension=application")
    assert response.status_code == 200
    assert 'id="application-other-search"' in response.text
    assert 'id="application-other-material"' in response.text
    assert 'id="application-other-reason"' in response.text
    assert "stable_event_id" in response.text
    assert "company_id" in response.text


def test_primary_pending_confirmation_is_visible_without_forced_primary():
    response = client.get("/materials/categories/APP-08?window=365&dimension=application")
    assert response.status_code == 200
    assert "主分类待确认的多应用事件" in response.text
    assert "德斯泰新" in response.text


@pytest.mark.parametrize("category_id,category_name", [
    ("APP-01-03-02", "光刻胶"),
    ("APP-05", "增材制造材料"),
])
def test_task09_target_appears_in_both_application_categories(category_id, category_name):
    event_id = "35ddc722-2656-58f9-88c9-afec0465920a"
    response = client.get(f"/materials/categories/{category_id}?window=365&dimension=application")
    assert response.status_code == 200
    assert category_name in response.text
    assert "明斯特新材料" in response.text
    assert "2026-07-29" in response.text
    assert "A轮" in response.text
    assert f'data-event-id="{event_id}"' in response.text
    assert "主分类待确认的多应用事件" in response.text
    assert f'href="/events/{event_id}"' in response.text


def test_task09_event_detail_shows_two_pending_primary_application_labels():
    event_id = "35ddc722-2656-58f9-88c9-afec0465920a"
    response = client.get(f"/events/{event_id}")
    assert response.status_code == 200
    assert "明斯特新材料" in response.text
    assert "2026-07-29" in response.text
    assert "A轮" in response.text
    assert "光刻胶" in response.text
    assert "增材制造材料" in response.text
    assert response.text.count("主次待确认") == 2
    assert f'data-event-id="{event_id}"' in response.text
    assert "一级：半导体与先进封装材料；二级：晶圆制造；三级：光刻胶" in response.text
    assert "一级：增材制造材料；二级：未细分；三级：未细分" in response.text
    assert "融资金额：</b>未披露" in response.text
    assert "投资方：" in response.text
    assert "查看原始融资新闻" in response.text


def test_task09_target_is_absent_from_other_page():
    event_id = "35ddc722-2656-58f9-88c9-afec0465920a"
    response = client.get("/materials/categories/APP-OTHER?window=365&dimension=application")
    assert response.status_code == 200
    assert event_id not in response.text
    assert "当前窗口7起" in response.text


def test_task16_product_function_classification_is_formally_visible():
    event_id = "dd57e1d6-009c-5eb8-834b-e89842756acb"
    category = client.get("/materials/categories/APP-16-03?window=365&dimension=application")
    detail = client.get(f"/events/{event_id}")
    other = client.get("/materials/categories/APP-OTHER?window=365&dimension=application")
    assert category.status_code == detail.status_code == other.status_code == 200
    assert "分类关联融资事件" in category.text and event_id in category.text
    assert "产品功能分类" in detail.text
    assert "终端行业：未作确认" in detail.text
    assert event_id not in other.text


def test_application_home_hides_secondary_classification_metric_cards():
    response = client.get("/materials?window=365&dimension=application")
    assert response.status_code == 200
    assert "正式应用分类事件" in response.text
    assert "暂定应用分类事件" not in response.text
    assert "产品功能分类事件" not in response.text
    assert "其他分类" in response.text and "用途未定及材料边界待核验" in response.text
    assert "Other共7起：用途未定3起，材料边界待核验4起" in response.text


@pytest.mark.parametrize("event_id,company,business", [
    ("06cb0c36-1ea2-53bd-9296-af0f2c40602e", "克洛诺斯", "半导体装备超精密运动平台及核心部件供应商"),
    ("480ab72d-6f84-553c-b07d-28610b1576f0", "唯铂莱", "AI合成生物制造与生物基功能原料生产商"),
])
def test_dec21_events_show_main_business_on_list_and_detail(event_id, company, business):
    listing = client.get("/materials?window=30&dimension=application")
    assert listing.status_code == 200
    assert company in listing.text
    assert f"<b>主营业务：</b>{business}" in listing.text
    detail = client.get(f"/events/{event_id}")
    assert detail.status_code == 200
    assert f"<b>主营业务：</b>{business}" in detail.text


def test_xinzerongchuang_is_provisionally_mapped_to_app_16_09():
    event_id = "29578589-bba2-5595-b81e-bf2123f5a9ea"
    category = client.get("/materials/categories/APP-16-09?window=365&dimension=application")
    detail = client.get(f"/events/{event_id}")
    other = client.get("/materials/categories/APP-OTHER?window=365&dimension=application")
    assert category.status_code == detail.status_code == other.status_code == 200
    assert "通用金属及电子功能件研发与制造技术" in category.text
    assert event_id in category.text and event_id in detail.text
    assert "合理推断，待进一步验证" in detail.text
    assert "终端行业：未作确认" in detail.text
    assert event_id not in other.text


@pytest.mark.parametrize("category_id,company,event_id", [
    ("APP-03", "第一元素", "15c7e5aa-4ef0-5001-b235-472ea0f7615b"),
    ("APP-11-03", "中钢联新", "65cc5c45-3b4c-5c7b-8532-4d81dfcf9fda"),
    ("APP-11-04-04", "秦港智材", "7b9e9165-4565-5c59-92cb-c90091f3c04a"),
])
def test_task14_confirmed_events_render_and_leave_other(category_id, company, event_id):
    category = client.get(f"/materials/categories/{category_id}?window=365&dimension=application")
    other = client.get("/materials/categories/APP-OTHER?window=365&dimension=application")
    assert category.status_code == other.status_code == 200
    assert company in category.text and event_id in category.text
    assert event_id not in other.text


def test_task14_duoken_provisional_label_and_confidence():
    event_id = "caf1998b-61c2-5254-b9cc-98a776e0c931"
    detail = client.get(f"/events/{event_id}")
    other = client.get("/materials/categories/APP-OTHER?window=365&dimension=application")
    assert detail.status_code == other.status_code == 200
    assert "合理推断，待进一步验证" in detail.text
    assert "置信度：C" in detail.text
    assert event_id not in other.text


@pytest.mark.parametrize("category_id,company,event_id", [
    ("APP-10-02-02", "贝欧亿", "13699212-dee4-5163-a376-9baad86a069d"),
    ("APP-10-03-03", "旦源星途", "ad5dfc61-a0de-5fe4-9e0e-980c2a7dac15"),
])
def test_task11_approved_events_render_and_leave_other(category_id, company, event_id):
    category = client.get(f"/materials/categories/{category_id}?window=365&dimension=application")
    other = client.get("/materials/categories/APP-OTHER?window=365&dimension=application")
    assert category.status_code == other.status_code == 200
    assert company in category.text
    assert event_id in category.text
    assert event_id not in other.text


@pytest.mark.parametrize("category_id,company,event_id", [
    ("APP-11", "氟升科技", "4a0248fb-a92a-5ca6-bca7-bb44f84a285f"),
    ("APP-07", "澜晶光电", "7df35225-3b79-5045-af2e-cfd7de619738"),
    ("APP-01-04", "京旦新材料", "70ad51de-5bdd-5f36-87d2-f37543df2132"),
    ("APP-11", "奥卓新材料", "0725c663-2093-5f77-8248-a50617f10050"),
    ("APP-09", "微纯生物", "912a3cd1-4627-5c52-b02f-d0993ea889bc"),
    ("APP-01-04", "洪量新材科技", "a7a155d2-0a08-5917-b660-3c3a7bb37b5d"),
    ("APP-11", "吉林华阳新材料", "9d36c8e7-27a1-5424-9ec2-5687038141e5"),
])
def test_task12_approved_events_render_and_leave_other(category_id, company, event_id):
    category = client.get(f"/materials/categories/{category_id}?window=365&dimension=application")
    detail = client.get(f"/events/{event_id}")
    other = client.get("/materials/categories/APP-OTHER?window=365&dimension=application")
    assert category.status_code == detail.status_code == other.status_code == 200
    assert company in category.text
    assert event_id in category.text
    assert company in detail.text
    assert event_id not in other.text


@pytest.mark.parametrize("category_id,company,event_id", [
    ("APP-14-02", "众山精密", "6a5573bd-c68d-53ef-a1db-a7f900a978da"),
    ("APP-14-03", "鸿泰鼎新", "8ba7ce99-63ca-539c-bbab-14edd5cc0fc9"),
])
def test_task13_approved_app14_events_leave_other(category_id, company, event_id):
    other = client.get("/materials/categories/APP-OTHER?window=365&dimension=application")
    category = client.get(f"/materials/categories/{category_id}?window=365&dimension=application")
    assert other.status_code == category.status_code == 200
    assert company in category.text
    assert event_id in category.text
    assert event_id not in other.text


@pytest.mark.parametrize("event_id", [
    "9434cd54-511c-5375-8a18-be400d8f6227",
    "a4a65ca6-5151-5938-9836-95018bcc0878",
    "031b6b2f-035d-5b90-85a0-ee341ef56034",
])
def test_task13_provisional_events_are_clearly_labelled(event_id):
    detail = client.get(f"/events/{event_id}")
    assert detail.status_code == 200
    assert "合理推断，待进一步验证" in detail.text
    assert "置信度：C" in detail.text


@pytest.mark.parametrize("category_id,company,event_id", [
    ("APP-07", "拓烯新材料", "f93409b6-9152-594f-b157-19886ae6ea89"),
    ("APP-13-01", "领盛新材料", "a7912ae6-ef95-556c-a507-a5c999da5f76"),
    ("APP-10-03-03", "鹏耀科技", "6fdb0117-afce-5d59-b891-b90a34a1a390"),
])
def test_task10_single_application_targets_render(category_id, company, event_id):
    response = client.get(f"/materials/categories/{category_id}?window=365&dimension=application")
    assert response.status_code == 200
    assert company in response.text
    assert f'data-event-id="{event_id}"' in response.text
    assert f'href="/events/{event_id}"' in response.text


@pytest.mark.parametrize("event_id", [
    "6cbf6943-41b1-57cb-985f-1d50fa85dc4b",
    "94975d38-2a07-5113-9964-595a9b6fbfe4",
])
def test_task10_zhongnai_events_have_two_pending_application_labels(event_id):
    response = client.get(f"/events/{event_id}")
    assert response.status_code == 200
    assert "中耐新材" in response.text
    assert "新能源电池材料" in response.text
    assert "空天（低空）、汽车及交通领域材料" in response.text
    assert response.text.count("主次待确认") == 2


def test_every_application_l1_and_l2_node_route_is_accessible_with_defined_children():
    def flatten(nodes):
        for node in nodes:
            yield node
            yield from flatten(node["children"])

    nodes = list(flatten(service.window(365, "application")["taxonomy_tree"]))
    for node in (row for row in nodes if row["category_level"] in {1, 2}):
        response = client.get(
            f'/materials/categories/{node["category_id"]}?window=365&dimension=application'
        )
        assert response.status_code == 200
        assert f'{node["category_id"]}</small>' in response.text
        for child in node["children"]:
            assert f'/materials/categories/{child["category_id"]}?window=365&amp;dimension=application' in response.text
        if not node["children"]:
            assert "该正式节点没有下一级分类" in response.text


@pytest.mark.parametrize("days", [30, 90, 365])
@pytest.mark.parametrize("dimension", ["material", "application"])
def test_materials_event_list_has_one_row_per_stable_event_id(days, dimension):
    data = service.window(days, dimension)
    event_ids = [row["stable_event_id"] for row in data["financing_events"]]
    assert event_ids
    assert len(event_ids) == len(set(event_ids))
