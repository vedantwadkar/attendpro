from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from datetime import timedelta, datetime, timezone
from jose import JWTError, jwt
from dotenv import load_dotenv
import os

from src.database import get_db
from src.models import Attendance, User, Session as SessionModel
from src.schemas import MonitoringTokenRequest
from src.auth import decode_token, create_access_token

load_dotenv()

MONITORING_API_KEY = os.getenv("MONITORING_API_KEY", "monitor-secret-key-123")
SECRET_KEY = os.getenv("SECRET_KEY", "fallback-secret-key")
ALGORITHM = os.getenv("ALGORITHM", "HS256")

bearer_scheme = HTTPBearer()

# Attach to /auth prefix (registered in main.py under auth router)
router = APIRouter(tags=["Monitoring Auth"])

# Separate router for /monitoring endpoints
monitoring_router = APIRouter(prefix="/monitoring", tags=["Monitoring"])


def get_monitoring_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
):
    """Validate the scoped monitoring token (not the standard login token)."""
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired monitoring token")

    if payload.get("scope") != "monitoring":
        raise HTTPException(status_code=401, detail="Token is not scoped for monitoring access")
    if payload.get("role") != "monitoring_officer":
        raise HTTPException(status_code=401, detail="Not a monitoring officer token")

    return payload


@router.post("/monitoring-token")
def get_monitoring_token(
    body: MonitoringTokenRequest,
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
):
    """
    Step 1: Login normally to get a standard JWT.
    Step 2: Call this endpoint with that JWT + the API key to get a scoped monitoring token.
    """
    # Validate standard login JWT
    payload = decode_token(credentials.credentials)
    if payload.get("role") != "monitoring_officer":
        raise HTTPException(status_code=403, detail="Only monitoring officers can request this token")

    # Validate API key
    if body.key != MONITORING_API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API key")

    # Issue short-lived scoped token (1 hour)
    scoped_token = create_access_token(
        data={
            "user_id": payload.get("user_id"),
            "role": "monitoring_officer",
            "scope": "monitoring",
        },
        expires_delta=timedelta(hours=1),
    )
    return {"monitoring_token": scoped_token, "expires_in": "1 hour", "scope": "monitoring"}


@monitoring_router.get("/attendance")
def monitoring_attendance(
    db: Session = Depends(get_db),
    _: dict = Depends(get_monitoring_user),
):
    records = db.query(Attendance).all()
    result = []
    for r in records:
        student = db.query(User).filter(User.id == r.student_id).first()
        session = db.query(SessionModel).filter(SessionModel.id == r.session_id).first()
        result.append({
            "attendance_id": r.id,
            "session_id": r.session_id,
            "session_title": session.title if session else "Unknown",
            "student_id": r.student_id,
            "student_name": student.name if student else "Unknown",
            "status": r.status,
            "marked_at": r.marked_at.isoformat(),
        })
    return {"total": len(result), "records": result}


# Block all write methods on /monitoring/attendance — return 405
@monitoring_router.post("/attendance")
@monitoring_router.put("/attendance")
@monitoring_router.delete("/attendance")
@monitoring_router.patch("/attendance")
def monitoring_write_blocked():
    raise HTTPException(status_code=405, detail="Method Not Allowed")
