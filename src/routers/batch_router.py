from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime, timedelta, timezone
import secrets

from src.database import get_db
from src.models import (
    Batch,
    BatchTrainer,
    BatchInvite,
    BatchStudent,
    Institution,
    User,
    Session as SessionModel,
    Attendance,
    RoleEnum,
    AttendanceStatusEnum,
)
from src.schemas import BatchCreate, BatchJoin
from src.auth import require_roles

router = APIRouter(prefix="/batches", tags=["Batches"])


# ✅ CREATE BATCH
@router.post("")
def create_batch(
    body: BatchCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(RoleEnum.trainer, RoleEnum.institution)),
):
    inst = db.query(Institution).filter(Institution.id == body.institution_id).first()
    if not inst:
        raise HTTPException(status_code=404, detail="Institution not found")

    batch = Batch(name=body.name, institution_id=body.institution_id)
    db.add(batch)
    db.commit()
    db.refresh(batch)

    # Auto assign trainer
    if current_user.role == RoleEnum.trainer:
        db.add(BatchTrainer(batch_id=batch.id, trainer_id=current_user.id))
        db.commit()

    return {
        "id": batch.id,
        "name": batch.name,
        "institution_id": batch.institution_id,
    }


# ✅ CREATE INVITE
@router.post("/{batch_id}/invite")
def create_invite(
    batch_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(RoleEnum.trainer)),
):
    batch = db.query(Batch).filter(Batch.id == batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")

    assigned = db.query(BatchTrainer).filter(
        BatchTrainer.batch_id == batch_id,
        BatchTrainer.trainer_id == current_user.id,
    ).first()

    if not assigned:
        raise HTTPException(status_code=403, detail="Not assigned to this batch")

    token = secrets.token_urlsafe(16)

    invite = BatchInvite(
        batch_id=batch_id,
        token=token,
        created_by=current_user.id,
        expires_at=datetime.now(timezone.utc) + timedelta(days=7),
        used=False,
    )

    db.add(invite)
    db.commit()
    db.refresh(invite)

    return {
        "invite_token": token,
        "expires_in": "7 days",
    }


# ✅ JOIN BATCH
@router.post("/join")
def join_batch(
    body: BatchJoin,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(RoleEnum.student)),
):
    invite = db.query(BatchInvite).filter(BatchInvite.token == body.token).first()

    if not invite:
        raise HTTPException(status_code=404, detail="Invalid token")

    if invite.used:
        raise HTTPException(status_code=422, detail="Token already used")

    expires_at = invite.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=422, detail="Token expired")

    already = db.query(BatchStudent).filter(
        BatchStudent.batch_id == invite.batch_id,
        BatchStudent.student_id == current_user.id,
    ).first()

    if already:
        raise HTTPException(status_code=422, detail="Already enrolled")

    db.add(BatchStudent(batch_id=invite.batch_id, student_id=current_user.id))
    invite.used = True
    db.commit()

    return {
        "message": "Joined successfully",
        "batch_id": invite.batch_id,
    }


# ✅ BATCH SUMMARY
@router.get("/{batch_id}/summary")
def batch_summary(
    batch_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles(RoleEnum.institution, RoleEnum.programme_manager)
    ),
):
    batch = db.query(Batch).filter(Batch.id == batch_id).first()

    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")

    sessions = db.query(SessionModel).filter(
        SessionModel.batch_id == batch_id
    ).all()

    session_ids = [s.id for s in sessions]

    total = db.query(Attendance).filter(
        Attendance.session_id.in_(session_ids)
    ).count()

    present = db.query(Attendance).filter(
        Attendance.session_id.in_(session_ids),
        Attendance.status == AttendanceStatusEnum.present,
    ).count()

    return {
        "batch_id": batch.id,
        "batch_name": batch.name,
        "total_sessions": len(sessions),
        "total_attendance_records": total,
        "present_count": present,
    }