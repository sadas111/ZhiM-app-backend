from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.security import create_access_token, gen_public_user_id, hash_password, verify_password
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import AuthToken, LoginRequest, RegisterRequest, UserProfile
from app.schemas.common import ApiResponse

router = APIRouter()


@router.post("/register", response_model=ApiResponse[UserProfile])
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    existed = db.query(User).filter(User.account == payload.account).first()
    if existed:
        raise HTTPException(status_code=400, detail="账号已存在")

    u = User(
        user_id=gen_public_user_id(),
        account=payload.account,
        password_hash=hash_password(payload.password),
        name=None,
        stage=None,
        grade=None,
        role="student",
    )
    db.add(u)
    db.commit()
    db.refresh(u)

    profile = UserProfile(
        user_id=u.user_id,
        account=u.account,
        name=u.name,
        stage=u.stage,
        grade=u.grade,
        favorite_subjects=[],
    )
    return ApiResponse(data=profile)


@router.post("/login", response_model=ApiResponse[AuthToken])
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    u = db.query(User).filter(User.account == payload.account).first()
    if not u or not verify_password(payload.password, u.password_hash):
        raise HTTPException(status_code=401, detail="账号或密码错误")

    token = create_access_token(subject=u.account)
    profile = UserProfile(
        user_id=u.user_id,
        account=u.account,
        name=u.name,
        stage=u.stage,
        grade=u.grade,
        favorite_subjects=[],
    )
    return ApiResponse(data=AuthToken(access_token=token, profile=profile))


@router.get("/me", response_model=ApiResponse[UserProfile])
def me(current: User = Depends(get_current_user)):
    return ApiResponse(
        data=UserProfile(
            user_id=current.user_id,
            account=current.account,
            name=current.name,
            stage=current.stage,
            grade=current.grade,
            favorite_subjects=[],
        )
    )

