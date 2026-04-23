from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime, timezone

from src.database import get_db
from src.models import (
    Session as SessionModel,
    Batch,
    BatchTrainer,
    BatchStudent,
    Attendance,
    AttendanceStatusEnum,
    User,
    RoleEnum,
)
from src.schemas import SessionCreate, AttendanceMark
from src.auth import require_roles

router = APIRouter(tags=["Sessions & Attendance"])


# ✅ CREATE SESSION (Trainer only)
@router.post("/sessions")
def create_session(
    body: SessionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(RoleEnum.trainer)),
):
    batch = db.query(Batch).filter(Batch.id == body.batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")

    # Check trainer assigned to batch
    assigned = db.query(BatchTrainer).filter(
        BatchTrainer.batch_id == body.batch_id,
        BatchTrainer.trainer_id == current_user.id,
    ).first()

    if not assigned:
        raise HTTPException(status_code=403, detail="Not assigned to this batch")

    session = SessionModel(
        batch_id=body.batch_id,
        trainer_id=current_user.id,
        title=body.title,
        date=body.date,
        start_time=body.start_time,
        end_time=body.end_time,
    )

    db.add(session)
    db.commit()
    db.refresh(session)

    # ✅ FIX: include batch_id (required by tests)
    return {
        "session_id": session.id,
        "title": session.title,
        "batch_id": session.batch_id,
    }


# ✅ MARK ATTENDANCE (Student only)
@router.post("/attendance/mark")
def mark_attendance(
    body: AttendanceMark,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(RoleEnum.student)),
):
    session = db.query(SessionModel).filter(SessionModel.id == body.session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    # Check student is enrolled
    enrolled = db.query(BatchStudent).filter(
        BatchStudent.batch_id == session.batch_id,
        BatchStudent.student_id == current_user.id,
    ).first()

    if not enrolled:
        raise HTTPException(status_code=403, detail="Not enrolled in this batch")

    # Prevent duplicate marking
    existing = db.query(Attendance).filter(
        Attendance.session_id == body.session_id,
        Attendance.student_id == current_user.id,
    ).first()

    if existing:
        raise HTTPException(status_code=422, detail="Already marked")

    attendance = Attendance(
        session_id=body.session_id,
        student_id=current_user.id,
        status=body.status,
        marked_at=datetime.now(timezone.utc),  # ✅ FIX: timezone-safe
    )

    db.add(attendance)
    db.commit()

    # ✅ FIX: include status (required by tests)
    return {
        "message": "Attendance marked",
        "status": body.status,
    }


# ✅ GET SESSION ATTENDANCE (Trainer)
@router.get("/sessions/{session_id}/attendance")
def get_attendance(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(RoleEnum.trainer)),
):
    session = db.query(SessionModel).filter(SessionModel.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    # Check trainer owns session
    if session.trainer_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your session")

    records = db.query(Attendance).filter(
        Attendance.session_id == session_id
    ).all()

    return [
        {
            "student_id": r.student_id,
            "status": r.status,
            "marked_at": r.marked_at,
            "title": session.title,
            "batch_id": session.batch_id,
        }
        for r in records
    ]