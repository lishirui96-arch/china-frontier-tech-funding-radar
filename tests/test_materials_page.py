from starlette.testclient import TestClient

from public_site.app import app


client = TestClient(app)


def test_materials_page_is_independent_and_uses_static_showcase_data():
    response = client.get("/materials")
    assert response.status_code == 200
    assert "材料融资热点雷达" in response.text
    assert "156 起" in response.text
    assert "143 家" in response.text
    assert "暂无可统计金额" in response.text
    assert response.text.count('class="material-bar-row"') == 12
    assert response.text.count('class="material-hot-card"') == 5
    assert 'class="active nav-feature" href="/materials"' in response.text


def test_home_keeps_working_and_has_materials_navigation():
    response = client.get("/")
    assert response.status_code == 200
    assert 'href="/materials"' in response.text
    assert "材料融资热点雷达" not in response.text
