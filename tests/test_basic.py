from fastapi.testclient import TestClient
from src.main import app

client = TestClient(app)


def test_signup():
    response = client.post("/auth/signup", json={
        "name": "TestUser",
        "email": "test1@test.com",
        "password": "123",
        "role": "student"
    })
    assert response.status_code == 200
    assert "access_token" in response.json()


def test_login():
    client.post("/auth/signup", json={
        "name": "LoginUser",
        "email": "login@test.com",
        "password": "123",
        "role": "student"
    })

    response = client.post("/auth/login", json={
        "email": "login@test.com",
        "password": "123"
    })
    assert response.status_code == 200


def test_protected_without_token():
    response = client.post("/batches", json={"name": "Test", "institution_id": 1})
    assert response.status_code == 403 or response.status_code == 401


def test_monitoring_method_not_allowed():
    response = client.post("/monitoring/attendance")
    assert response.status_code == 405


def test_invalid_login():
    response = client.post("/auth/login", json={
        "email": "wrong@test.com",
        "password": "wrong"
    })
    assert response.status_code == 401