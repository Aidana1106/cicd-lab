"""Ортақ баптаулар және fixtures.

Орта айнымалылары (run.py өзі орнатады):
  APP_VERSION = v1 | v2   — қай нұсқа тестіленеді
  OPTIMIZED   = 1          — оңтайландырылған жиынтық (тесттерді оқшаулау + қайталанатын тесттерді алып тастау)
Қосымша опция:
  --shuffle-seed N         — тесттерді кездейсоқ ретпен жүргізу (flaky іздеу үшін)
"""
import importlib
import json
import os
import pathlib
import random
import uuid

import pytest
from fastapi.testclient import TestClient

VERSION = os.getenv("APP_VERSION", "v1")
OPTIMIZED = os.getenv("OPTIMIZED") == "1"
APP = importlib.import_module(f"app_{VERSION}.main")
DATA = json.loads((pathlib.Path(__file__).parent / "data" / "test_data.json").read_text(encoding="utf-8"))


def pytest_addoption(parser):
    parser.addoption("--shuffle-seed", type=int, default=None, help="тесттер ретін араластыру")


def pytest_report_header(config):
    return f"Тестіленетін нұсқа: app_{VERSION} ({APP.app.version}) | оңтайландырылған: {OPTIMIZED}"


def pytest_collection_modifyitems(config, items):
    keep, drop = [], []
    for item in items:
        if VERSION == "v1" and item.get_closest_marker("v2_feature"):
            item.add_marker(pytest.mark.skip(reason="жаңа функция тек v2-де бар"))
        if OPTIMIZED and item.get_closest_marker("duplicate"):
            drop.append(item)
        else:
            keep.append(item)
    if drop:
        config.hook.pytest_deselected(items=drop)
        items[:] = keep
    seed = config.getoption("--shuffle-seed")
    if seed is not None:
        random.Random(seed).shuffle(items)


@pytest.fixture(autouse=True)
def _isolation():
    """Оңтайландырылған режимде әр тест таза деректермен басталады."""
    if OPTIMIZED:
        APP.reset_data()
    yield


@pytest.fixture(scope="session")
def client():
    return TestClient(APP.app)


def _token(client, user):
    r = client.post("/api/auth/login", json=DATA["users"][user])
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture(scope="session")
def admin(client):
    """Әкімшінің Authorization тақырыбы."""
    return _token(client, "admin")


@pytest.fixture(scope="session")
def teacher(client):
    """Оқытушының (admin емес) Authorization тақырыбы."""
    return _token(client, "teacher")


@pytest.fixture
def student_payload():
    """Жарамды студент деректері — email әр тестте бірегей."""
    p = dict(DATA["valid_student"])
    p["email"] = f"st_{uuid.uuid4().hex[:8]}@enu.kz"
    return p


@pytest.fixture
def new_student(client, admin, student_payload):
    """API арқылы жаңа студент жасап, оны қайтарады."""
    r = client.post("/api/students", json=student_payload, headers=admin)
    assert r.status_code == 201, r.text
    return r.json()
