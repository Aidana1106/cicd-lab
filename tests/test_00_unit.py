"""Unit тесттер — HTTP-сыз, жеке функцияларды тексереді (3-тапсырма: Unit Test қосу)."""
import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from conftest import APP

VALID = {"full_name": "Тест Студент", "email": "t@enu.kz", "group": "АЖ-43", "course": 4, "gpa": 3.5}


def test_reset_data_restores_seed():
    APP.STUDENTS[999] = {"id": 999}
    APP.reset_data()
    assert set(APP.STUDENTS) == {1, 2}


def test_auth_without_header_raises_401():
    with pytest.raises(HTTPException) as e:
        APP.auth(None)
    assert e.value.status_code == 401


def test_auth_with_unknown_token_raises_401():
    with pytest.raises(HTTPException) as e:
        APP.auth("Bearer fake")
    assert e.value.status_code == 401


@pytest.mark.parametrize("course", [1, 4])
def test_student_model_accepts_boundary_course(course):
    assert APP.StudentIn(**{**VALID, "course": course}).course == course


@pytest.mark.parametrize("field, value", [("course", 0), ("course", 5), ("gpa", 4.1), ("email", "bad")])
def test_student_model_rejects_invalid(field, value):
    with pytest.raises(ValidationError):
        APP.StudentIn(**{**VALID, field: value})
