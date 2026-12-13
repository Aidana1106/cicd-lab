"""Smoke Test — жүйенің ең негізгі функциялары жұмыс істей ме (тез тексеру, ~1 секунд)."""
import pytest

pytestmark = pytest.mark.smoke


def test_health_ok(client):
    """TC-01 / F01: сервис жұмыс істейді."""
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_admin_can_login(client):
    """TC-02 / F02: дұрыс логин мен құпиясөзбен кіру."""
    r = client.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
    assert r.status_code == 200
    assert r.json()["token_type"] == "Bearer"


def test_list_students_ok(client, admin):
    """TC-06 / F06: студенттер тізімі қайтарылады."""
    r = client.get("/api/students", headers=admin)
    assert r.status_code == 200
    assert isinstance(r.json()["items"], list)


def test_get_existing_student(client, admin):
    """TC-09 / F09: бар студентті ID бойынша алу."""
    r = client.get("/api/students/1", headers=admin)
    assert r.status_code == 200
    assert r.json()["id"] == 1
