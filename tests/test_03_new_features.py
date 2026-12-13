"""v2.0 жаңа функцияларының тесттері (v1-де өткізіледі — skip)."""
import pytest

pytestmark = [pytest.mark.v2_feature, pytest.mark.regression]


def test_filter_by_group(client, admin):
    """TC-24 / F21: топ бойынша сүзу (регистрге тәуелсіз)."""
    r = client.get("/api/students", params={"group": "аж-31"}, headers=admin)
    assert r.status_code == 200
    items = r.json()["items"]
    assert items and all(s["group"] == "АЖ-31" for s in items)


def test_email_saved_in_lowercase(client, admin, student_payload):
    """TC-25 / F22: email кіші әріппен сақталады."""
    student_payload["email"] = student_payload["email"].upper()
    r = client.post("/api/students", json=student_payload, headers=admin)
    assert r.status_code == 201
    assert r.json()["email"] == student_payload["email"].lower()
