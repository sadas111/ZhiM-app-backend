from __future__ import annotations

from typing import List, Optional
from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    account: str = Field(..., description="手机号/邮箱/学号")
    password: str = Field(..., min_length=6, max_length=64)


class LoginRequest(BaseModel):
    account: str
    password: str


class UserProfile(BaseModel):
    user_id: str
    account: str
    name: Optional[str] = None
    stage: Optional[str] = Field(None, description="学段：初中/高中/大学")
    grade: Optional[str] = None
    favorite_subjects: List[str] = []


class AuthToken(BaseModel):
    access_token: str
    token_type: str = "bearer"
    profile: UserProfile

