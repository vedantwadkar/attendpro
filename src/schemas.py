from pydantic import BaseModel
from typing import Optional
from src.models import AttendanceStatusEnum


# --- Auth ---
class SignupRequest(BaseModel):
    name: str
    email: str          # keep simple (no EmailStr)
    password: str
    role: str           # string, convert later in router


class LoginRequest(BaseModel):
    email: str          # keep simple for tests
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str


# --- Batch ---
class BatchCreate(BaseModel):
    name: str
    institution_id: int


class BatchJoin(BaseModel):
    token: str


# --- Session ---
class SessionCreate(BaseModel):
    title: str
    date: str        # "YYYY-MM-DD"
    start_time: str  # "HH:MM"
    end_time: str
    batch_id: int


# --- Attendance ---
class AttendanceMark(BaseModel):
    session_id: int
    status: AttendanceStatusEnum


# --- Monitoring ---
class MonitoringTokenRequest(BaseModel):
    key: str