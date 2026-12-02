from decimal import Decimal
from os import getenv
from time import monotonic, sleep
from uuid import uuid4

import httpx
import pytest


@pytest.fixture
def api():
    with httpx.Client(base_url=getenv("API_BASE_URL", "http://127.0.0.1:8000"), timeout=10) as client:
        yield client


def test_health_and_docs(api):
    assert api.get("/health").json() == {"status": "ok", "database": "postgresql"}
    assert api.get("/docs").status_code == 200


def test_grades(api):
    summary = api.post("/grades/summary", json={"grades": [5, 2, 4]}).json()
    assert summary["average"] == 3.67
    assert summary["first_fail_position"] == 2
    assert summary["passed"] is True
    assert api.post("/grades/summary", json={"grades": []}).status_code == 422


def test_registration_worker_graphql_and_catalog(api):
    suffix = uuid4().hex
    email = f"kt6-{suffix}@example.com"
    registration = {"name": "Студент", "email": email, "password": "test-password"}
    response = api.post("/auth/register", json=registration)
    assert response.status_code == 200, response.text
    user = response.json()
    assert user["task_id"]
    task_path = f"/tasks/{user['task_id']}"
    assert api.get(task_path).json()["status"] == "PENDING"
    assert api.post("/register", json={**registration, "email": email.upper()}).status_code == 409
    login = api.post("/auth/login", data={"username": email, "password": registration["password"]})
    assert login.status_code == 200, login.text
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    assert api.get("/profile", headers=headers).json() == {
        "id": user["id"], "name": registration["name"], "email": email, "role": "user"
    }
    assert api.get("/admin/stats", headers=headers).status_code == 403
    assert api.post("/graphql", json={"query": "{ me { email } }"}).json()["errors"]

    first = api.post("/graphql", headers=headers, json={"query": "{ me { email } }"})
    second = api.post("/graphql", headers=headers, json={"query": "{ me { id email role } }"})
    assert first.json() == {"data": {"me": {"email": email}}}
    assert second.json() == {"data": {"me": {"id": user["id"], "email": email, "role": "user"}}}

    item = {"name": f"Товар {suffix}", "price": "120.50"}
    assert api.post("/products", json=item).status_code == 401
    created = api.post("/products", headers=headers, json=item)
    assert created.status_code == 201, created.text
    product_id = created.json()["id"]
    assert api.get(f"/products/{product_id}").json()["name"] == item["name"]
    assert all(product["id"] != product_id for product in api.get("/products", params={"max_price": 100}).json())
    assert api.post("/products", headers=headers, json=item).status_code == 409
    order_response = api.post("/orders", headers=headers, json={"product_ids": [product_id]})
    assert order_response.status_code == 201, order_response.text
    order = order_response.json()
    assert Decimal(order["total_price"]) == Decimal("120.50")
    assert [product["id"] for product in order["products"]] == [product_id]
    assert [item["id"] for item in api.get("/orders", headers=headers).json()] == [order["id"]]

    deadline = monotonic() + 30
    while monotonic() < deadline:
        status = api.get(task_path).json()
        if status["status"] == "SUCCESS":
            assert status["result"]["user_id"] == user["id"]
            break
        assert status["status"] == "PENDING", status
        sleep(0.25)
    else:
        pytest.fail("Celery did not finish in time")
