from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.ai import router as ai_router
from app.api.auth import router as auth_router
from app.api.knowledge import router as knowledge_router
from app.api.practice import router as practice_router


def create_app() -> FastAPI:
    app = FastAPI(
        title="智脉·智学引擎 API",
        version="0.1.0",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health")
    def health():
        return {"ok": True}

    app.include_router(auth_router, prefix="/api/auth", tags=["auth"])
    app.include_router(knowledge_router, prefix="/api/knowledge", tags=["knowledge"])
    app.include_router(practice_router, prefix="/api/practice", tags=["practice"])
    app.include_router(ai_router, prefix="/api/ai", tags=["ai"])

    return app


app = create_app()

