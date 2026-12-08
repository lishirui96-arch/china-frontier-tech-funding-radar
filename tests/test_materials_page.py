from __future__ import annotations

import re

import pytest
from starlette.testclient import TestClient

from funding_radar.materials_service import MaterialsDataService
from public_site.app import app


client = TestClient(app)
service = MaterialsDataService()


EXPECTED = {
    (30, "material"): (31, 30, 1, 0, 31),
    (30, "application"): (31, 13, 18, 0, 31),
    (90, "material"): (131, 126, 4, 1, 130),
    (90, "application"): (131, 62, 68, 1, 130),
    (365, "material"): (560, 537, 21, 2, 558),
    (365, "application"): (560, 225, 333, 2, 558),
}


@pytest.mark.parametrize("days,dimension", EXPECTED)
def test_all_six_filter_combinations_render_from_v5(days, dimension):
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
    ("application", 14, "APP-OTHER"),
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
    assert category_total >= denominator if dimension == "material" else category_total == denominator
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
    ("material", "MAT-OTHER", 0, 21, 2, 23, 21),
    ("application", "APP-OTHER", 312, 21, 2, 335, 333),
])
def test_other_pages_show_three_groups_and_correct_365_counts(
    dimension, category_id, pending, boundary, excluded, total, chart_other
):
    response = client.get(f"/materials/categories/{category_id}?window=365&dimension={dimension}")
    assert response.status_code == 200
    assert "待分类" in response.text
    assert "材料边界待核验" in response.text
    assert "不纳入材料统计" in response.text
    assert f"可查看事件总数{total}起" in response.text
    assert f"计入柱状图的其他事件数{chart_other}起" in response.text
    data = service.window(365, dimension)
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
