"""Regression Test Suite — бұрынғы функциялардың өзгерістен кейін бұзылмағанын тексереді."""
import pytest

from conftest import DATA

pytestmark = pytest.mark.regression


# ---------- Тізім ----------
def test_initial_students_list(client, admin):
    """TC-07 / F06: бастапқы тізімде 2 студент бар."""
    r = client.get("/api/students", headers=admin)
    assert r.status_code == 200
    assert r.json()["count"] == 2


def test_filter_by_course(client, admin):
    """TC-08 / F07: курс бойынша сүзу."""
    r = client.get("/api/students", params={"course": 3}, headers=admin)
    assert r.status_code == 200
    items = r.json()["items"]
    assert items and all(s["course"] == 3 for s in items)


@pytest.mark.parametrize("limit", DATA["invalid_limits"])
def test_limit_out_of_range_400(client, admin, limit):
    """TC-10 / F08: limit 1..100 аралығынан тыс болса — 400."""
    r = client.get("/api/students", params={"limit": limit}, headers=admin)
    assert r.status_code == 400


# ---------- Аутентификация ----------
@pytest.mark.parametrize("creds", DATA["wrong_logins"], ids=["wrong_pass", "unknown_user", "empty"])
def test_login_wrong_credentials_401(client, creds):
    """TC-03 / F03: қате логин немесе құпиясөз — 401."""
    r = client.post("/api/auth/login", json=creds)
    assert r.status_code == 401


def test_request_without_token_401(client):
    """TC-04 / F04: токенсіз сұраныс — 401."""
    assert client.get("/api/students").status_code == 401


def test_invalid_token_401(client):
    """TC-05 / F05: жарамсыз токен — 401."""
    r = client.get("/api/students", headers={"Authorization": "Bearer fake-token"})
    assert r.status_code == 401


# ---------- GET by id ----------
def test_get_missing_student_404(client, admin):
    """TC-11 / F10: жоқ студент — 404."""
    assert client.get("/api/students/99999", headers=admin).status_code == 404


# ---------- POST ----------
def test_create_student_201(client, admin, student_payload):
    """TC-12 / F11: жаңа студент жасау — 201, Location тақырыбы, деректер сақталды."""
    r = client.post("/api/students", json=student_payload, headers=admin)
    assert r.status_code == 201
    body = r.json()
    assert r.headers["Location"] == f"/api/students/{body['id']}"
    assert body["full_name"] == student_payload["full_name"]
    assert client.get(f"/api/students/{body['id']}", headers=admin).status_code == 200


@pytest.mark.parametrize("bad", DATA["invalid_students"], ids=lambda b: b["field"] + ":" + str(b["value"]))
def test_create_invalid_student_422(client, admin, student_payload, bad):
    """TC-13 / F12: қате деректер — 422 (data-driven: 7 жағдай)."""
    student_payload[bad["field"]] = bad["value"]
    r = client.post("/api/students", json=student_payload, headers=admin)
    assert r.status_code == 422, bad["case"]


def test_duplicate_email_409(client, admin, new_student, student_payload):
    """TC-14 / F13: тіркелген email-мен қайта тіркеу — 409."""
    student_payload["email"] = new_student["email"]
    r = client.post("/api/students", json=student_payload, headers=admin)
    assert r.status_code == 409


# ---------- PUT ----------
def test_put_replaces_student(client, admin, new_student, student_payload):
    """TC-15 / F14: PUT барлық өрістерді ауыстырады."""
    student_payload.update(full_name="Жаңа Аты", course=2, gpa=3.0)
    r = client.put(f"/api/students/{new_student['id']}", json=student_payload, headers=admin)
    assert r.status_code == 200
    assert r.json()["full_name"] == "Жаңа Аты"
    assert r.json()["course"] == 2


def test_put_missing_student_404(client, admin, student_payload):
    """TC-16 / F15: жоқ студентті PUT — 404."""
    assert client.put("/api/students/99999", json=student_payload, headers=admin).status_code == 404


# ---------- PATCH ----------
def test_patch_updates_only_given_field(client, admin, new_student):
    """TC-17 / F16: PATCH тек берілген өрісті өзгертеді, қалғандары сақталады."""
    r = client.patch(f"/api/students/{new_student['id']}", json={"gpa": 3.9}, headers=admin)
    assert r.status_code == 200
    body = r.json()
    assert body["gpa"] == 3.9
    assert body["full_name"] == new_student["full_name"], "full_name өзгермеуі керек"
    assert body["email"] == new_student["email"], "email өзгермеуі керек"
    assert body["course"] == new_student["course"], "course өзгермеуі керек"


def test_patch_invalid_gpa_422(client, admin, new_student):
    """TC-18 / F17: PATCH-та қате GPA — 422."""
    r = client.patch(f"/api/students/{new_student['id']}", json={"gpa": 7}, headers=admin)
    assert r.status_code == 422


# ---------- DELETE ----------
def test_admin_deletes_student_204(client, admin, new_student):
    """TC-19 / F18: әкімші студентті жояды — 204, кейін 404."""
    sid = new_student["id"]
    assert client.delete(f"/api/students/{sid}", headers=admin).status_code == 204
    assert client.get(f"/api/students/{sid}", headers=admin).status_code == 404


def test_teacher_cannot_delete_403(client, admin, teacher, new_student):
    """TC-20 / F19: admin емес пайдаланушы жоя алмайды — 403, жазба сақталады."""
    sid = new_student["id"]
    assert client.delete(f"/api/students/{sid}", headers=teacher).status_code == 403
    assert client.get(f"/api/students/{sid}", headers=admin).status_code == 200


def test_delete_missing_student_404(client, admin):
    """TC-21 / F20: жоқ студентті жою — 404."""
    assert client.delete("/api/students/99999", headers=admin).status_code == 404


# ---------- Қайталанатын тесттер (оңтайландыру кезінде алынып тасталады) ----------
@pytest.mark.duplicate
def test_get_student_by_id_again(client, admin):
    """TC-22 / F09: test_01_smoke::test_get_existing_student тестін қайталайды."""
    r = client.get("/api/students/1", headers=admin)
    assert r.status_code == 200 and r.json()["id"] == 1


@pytest.mark.duplicate
def test_login_returns_bearer_token(client):
    """TC-23 / F02: test_01_smoke::test_admin_can_login тестін қайталайды."""
    r = client.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
    assert r.status_code == 200 and r.json()["access_token"]
