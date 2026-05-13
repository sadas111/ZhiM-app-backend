from __future__ import annotations

from typing import Any, Optional

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class QuestionModel(Base):
    __tablename__ = "questions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    q_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)

    subject: Mapped[str] = mapped_column(String(32), index=True)
    kp_id: Mapped[str] = mapped_column(String(64), index=True)
    difficulty: Mapped[int] = mapped_column(Integer, default=2, index=True)  # 1-3
    qtype: Mapped[str] = mapped_column(String(16), default="single", index=True)

    stem: Mapped[str] = mapped_column(Text)
    options: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    answer: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    analysis: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    source: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)

    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class PracticeAttempt(Base):
    __tablename__ = "practice_attempts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True)

    subject: Mapped[str] = mapped_column(String(32), index=True)
    mode: Mapped[str] = mapped_column(String(16), default="kp")  # kp/comprehensive/mock

    total: Mapped[int] = mapped_column(Integer, default=0)
    correct: Mapped[int] = mapped_column(Integer, default=0)
    accuracy: Mapped[int] = mapped_column(Integer, default=0)  # store as 0-100 int for simplicity

    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PracticeAttemptItem(Base):
    __tablename__ = "practice_attempt_items"
    __table_args__ = (UniqueConstraint("attempt_id", "q_id", name="uq_attempt_q"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    attempt_id: Mapped[int] = mapped_column(Integer, ForeignKey("practice_attempts.id", ondelete="CASCADE"), index=True)

    q_id: Mapped[str] = mapped_column(String(64), index=True)
    kp_id: Mapped[str] = mapped_column(String(64), index=True)
    user_answer: Mapped[str] = mapped_column(Text)
    is_correct: Mapped[int] = mapped_column(Integer, default=0)  # 0/1
    cost_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)


class WrongbookItem(Base):
    __tablename__ = "wrongbook_items"
    __table_args__ = (UniqueConstraint("user_id", "q_id", name="uq_wrong_user_q"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    q_id: Mapped[str] = mapped_column(String(64), index=True)
    kp_id: Mapped[str] = mapped_column(String(64), index=True)
    status: Mapped[str] = mapped_column(String(16), default="new")  # new/reviewing/mastered
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

