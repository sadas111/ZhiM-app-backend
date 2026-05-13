from __future__ import annotations

from typing import Optional

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import decode_token
from app.db.session import get_db
from app.models.user import User


bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user_optional(
    db: Session = Depends(get_db),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> Optional[User]:
    if not credentials or not credentials.credentials:
        return None

    token = credentials.credentials
    try:
        payload = decode_token(token)
        account = payload.get("sub")
    except Exception:
        return None

    if not account:
        return None

    return db.query(User).filter(User.account == account).first()


def get_current_user(
    db: Session = Depends(get_db),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> User:
    if not credentials or not credentials.credentials:
        raise HTTPException(status_code=401, detail="未登录")

    token = credentials.credentials
    try:
        payload = decode_token(token)
        account = payload.get("sub")
    except Exception:
        raise HTTPException(status_code=401, detail="登录已过期，请重新登录")

    if not account:
        raise HTTPException(status_code=401, detail="登录已过期，请重新登录")

    user = db.query(User).filter(User.account == account).first()
    if not user:
        raise HTTPException(status_code=401, detail="账号不存在或已被删除")
    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="无权限")
    return user

