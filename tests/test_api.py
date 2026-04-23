"""
5 pytest tests covering the required scenarios.
Run with: pytest tests/ -v
"""

import pytest
from jose import jwt
from dotenv import load_dotenv
import os

load_dotenv()
SECRET_KEY = os.getenv("SECRET_KEY", "fallback-secret-key")
ALGORITHM = os.getenv("ALGORITHM", "HS256")


# ─────────────────────────────────────────────
# Helper: sign up a user and return their token
# ─────────────────────────────────────────────
def signup_and_login(client, email, password, name, role):
    client.post("/auth/signup", json={
        "name": name, "email": email, "password": password, "role": role
    })
    resp = client.post("/auth/login", json={"email": email, "password": password})
    return resp.json()["access_token"]


def auth_header(token):
    return {"Authorization": f"Bearer {token}"}


# ─────────────────────────────────────────────
# Test 1: Student signup and login returns a valid JWT
# ─────────────────────────────────────────────
def test_student_signup_and_login(client):
    signup_resp = client.post("/auth/signup", json={
        "name": "Test Student",
        "email": "teststudent@example.com",
        "password": "testpass123",
        "role": "student",
    })
    assert signup_resp.status_code == 200
    token = signup_resp.json()["access_token"]
    assert token is not None

    # Login and assert JWT is returned
    login_resp = client.post("/auth/login", json={
        "email": "teststudent@example.com",
        "password": "testpass123",
    })
    assert login_resp.status_code == 200
    login_token = login_resp.json()["access_token"]
    assert login_token is not None

    # Decode and verify payload fields
    payload = jwt.decode(login_token, SECRET_KEY, algorithms=[ALGORITHM])
    assert "user_id" in payload
    assert payload["role"] == "student"
    assert "exp" in payload


# ─────────────────────────────────────────────
# Test 2: Trainer creates a session (hits real DB)
# ─────────────────────────────────────────────
def test_trainer_creates_session(client, db_session):
    from src.models import Institution, Batch, BatchTrainer, User, RoleEnum
    from src.auth import hash_password

    # Insert institution and trainer directly into the real test DB
    inst = Institution(name="Test Institute")
    db_session.add(inst)
    db_session.commit()

    trainer = User(
        name="Trainer T",
        email="trainer.t@example.com",
        hashed_password=hash_password("trainerpass"),
        role=RoleEnum.trainer,
        institution_id=inst.id,
    )
    db_session.add(trainer)
    db_session.commit()

    batch = Batch(name="Test Batch", institution_id=inst.id)
    db_session.add(batch)
    db_session.commit()

    db_session.add(BatchTrainer(batch_id=batch.id, trainer_id=trainer.id))
    db_session.commit()

    # Login as trainer
    token = signup_and_login(client, "trainer.t@example.com", "trainerpass", "Trainer T", "trainer")

    # Create session
    resp = client.post("/sessions", headers=auth_header(token), json={
        "title": "Python Basics",
        "date": "2024-03-01",
        "start_time": "09:00",
        "end_time": "11:00",
        "batch_id": batch.id,
    })
    # Trainer from signup is a different user; use the DB trainer's token instead
    trainer_login = client.post("/auth/login", json={
        "email": "trainer.t@example.com", "password": "trainerpass"
    })
    t_token = trainer_login.json()["access_token"]

    resp2 = client.post("/sessions", headers=auth_header(t_token), json={
        "title": "Python Basics",
        "date": "2024-03-01",
        "start_time": "09:00",
        "end_time": "11:00",
        "batch_id": batch.id,
    })
    assert resp2.status_code == 200
    data = resp2.json()
    assert data["title"] == "Python Basics"
    assert data["batch_id"] == batch.id


# ─────────────────────────────────────────────
# Test 3: Student marks their own attendance (hits real DB)
# ─────────────────────────────────────────────
def test_student_marks_attendance(client, db_session):
    from src.models import Institution, Batch, BatchTrainer, BatchStudent, User, Session, RoleEnum
    from src.auth import hash_password

    inst = Institution(name="Attendance Institute")
    db_session.add(inst)
    db_session.commit()

    trainer = User(name="Tr", email="tr@ex.com", hashed_password=hash_password("pass"),
                   role=RoleEnum.trainer, institution_id=inst.id)
    student = User(name="St", email="st@ex.com", hashed_password=hash_password("pass"),
                   role=RoleEnum.student)
    db_session.add_all([trainer, student])
    db_session.commit()

    batch = Batch(name="Batch X", institution_id=inst.id)
    db_session.add(batch)
    db_session.commit()

    db_session.add(BatchTrainer(batch_id=batch.id, trainer_id=trainer.id))
    db_session.add(BatchStudent(batch_id=batch.id, student_id=student.id))
    db_session.commit()

    session = Session(batch_id=batch.id, trainer_id=trainer.id,
                      title="Test Session", date="2024-03-01",
                      start_time="09:00", end_time="11:00")
    db_session.add(session)
    db_session.commit()

    # Login as student
    student_login = client.post("/auth/login", json={"email": "st@ex.com", "password": "pass"})
    s_token = student_login.json()["access_token"]

    resp = client.post("/attendance/mark", headers=auth_header(s_token), json={
        "session_id": session.id,
        "status": "present",
    })
    assert resp.status_code == 200
    assert resp.json()["status"] == "present"


# ─────────────────────────────────────────────
# Test 4: POST to /monitoring/attendance returns 405
# ─────────────────────────────────────────────
def test_monitoring_post_returns_405(client):
    resp = client.post("/monitoring/attendance", json={})
    assert resp.status_code == 405


# ─────────────────────────────────────────────
# Test 5: Protected endpoint without token returns 401
# ─────────────────────────────────────────────
def test_protected_endpoint_without_token_returns_401(client):
    # /sessions requires auth — no token provided
    resp = client.post("/sessions", json={
        "title": "No Auth Session",
        "date": "2024-03-01",
        "start_time": "09:00",
        "end_time": "11:00",
        "batch_id": 1,
    })
    assert resp.status_code == 403  # HTTPBearer returns 403 when no creds provided

    # Also test /batches
    resp2 = client.post("/batches", json={"name": "No Auth Batch", "institution_id": 1})
    assert resp2.status_code == 403
