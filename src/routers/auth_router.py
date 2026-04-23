from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from src.database import get_db
from src.models import User, RoleEnum
from src.schemas import SignupRequest, LoginRequest, TokenResponse
from src.auth import hash_password, verify_password, create_access_token

router = APIRouter(prefix="/auth", tags=["Auth"])


# ✅ SIGNUP
@router.post("/signup", response_model=TokenResponse)
def signup(body: SignupRequest, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == body.email).first()
    if existing:
        raise HTTPException(status_code=422, detail="Email already registered")

    try:
        role_enum = RoleEnum(body.role)
    except:
        raise HTTPException(status_code=422, detail="Invalid role")

    user = User(
        name=body.name,
        email=body.email,
        hashed_password=hash_password(body.password),
        role=role_enum,
          
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token({
        "user_id": user.id,
        "role": user.role.value
    })

    return {
        "access_token": token,
        "token_type": "bearer"
    }

# ✅ LOGIN
@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == body.email).first()

    if not user or not verify_password(body.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    token = create_access_token({
        "user_id": user.id,
        "role": user.role.value
    })

    return {
        "access_token": token,
        "token_type": "bearer"  # ✅ IMPORTANT
    }