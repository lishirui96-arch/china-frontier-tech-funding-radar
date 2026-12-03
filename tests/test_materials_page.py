from starlette.testclient import TestClient

from public_site.app import app


client = TestClient(app)


def test_materials_page_is_independent_and_has_empty_state():
    response = client.get("/materials")
    assert response.status_code == 200
    assert "材料融资热点雷达" in response.text
    assert "0 起" in response.text
    assert "0 家" in response.text
    assert "0 个" in response.text
    assert "暂无可统计金额" in response.text
    assert "暂无材料融资分布数据" in response.text
    assert "暂无热点材料赛道" in response.text
    assert "暂无融资动态" in response.text
    assert 'class="material-bar-row"' not in response.text
    assert 'class="material-hot-card"' not in response.text
    assert 'class="active nav-feature" href="/materials"' in response.text


def test_home_keeps_working_and_has_materials_navigation():
    response = client.get("/")
    assert response.status_code == 200
    assert 'href="/materials"' in response.text
    assert "材料融资热点雷达" not in response.text
