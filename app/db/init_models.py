from __future__ import annotations

# Import all models here so Alembic can discover them.
from app.db.base import Base  # noqa: F401
from app.models.user import User  # noqa: F401
from app.models.knowledge import (  # noqa: F401
    KnowledgeEdge,
    KnowledgeFavorite,
    KnowledgeNote,
    KnowledgePoint,
    KnowledgeSearchHistory,
)
from app.models.practice import (  # noqa: F401
    PracticeAttempt,
    PracticeAttemptItem,
    QuestionModel,
    WrongbookItem,
)
from app.models.qa import QAMessage, QASession  # noqa: F401

