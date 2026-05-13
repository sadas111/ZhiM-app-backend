from __future__ import annotations

from typing import Any, Dict, List, Optional

import jieba
import requests
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.knowledge import KnowledgePoint
from app.models.qa import QAMessage, QASession
from app.models.user import User
from app.schemas.common import ApiResponse

router = APIRouter()


class AskRequest(BaseModel):
    text: str = Field(..., description="用户问题（文字/语音转文字/OCR后文本）")
    subject: Optional[str] = None
    kp_id: Optional[str] = None
    session_id: Optional[int] = Field(None, description="继续追问时传入会话ID")


class AskResponse(BaseModel):
    answer: str
    citations: List[Dict] = []
    need_human: bool = False
    session_id: Optional[int] = None


class QASessionSummary(BaseModel):
    id: int
    title: str


class QAMessageResponse(BaseModel):
    id: int
    role: str
    content: str
    citations: Optional[Any] = None


class QAFeedbackRequest(BaseModel):
    rating: int = Field(..., description="1满意/0一般/-1不满意")
    feedback: Optional[str] = None


class AIHealthResponse(BaseModel):
    ok: bool
    llm_base_url: Optional[str] = None
    llm_model: Optional[str] = None
    mode: str
    detail: Optional[str] = None


def _retrieve_context(db: Session, *, text: str, subject: Optional[str], limit: int = 3) -> List[KnowledgePoint]:
    q = db.query(KnowledgePoint)
    if subject:
        q = q.filter(KnowledgePoint.subject == subject)

    tokens = [t.strip() for t in jieba.lcut(text) if t.strip()]
    if not tokens:
        tokens = [text]

    cond = None
    for t in tokens[:8]:
        like = f"%{t}%"
        c = (KnowledgePoint.title.like(like)) | (KnowledgePoint.definition.like(like)) | (KnowledgePoint.key_points.like(like))
        cond = c if cond is None else (cond | c)

    return q.filter(cond).order_by(KnowledgePoint.importance.desc()).limit(limit).all()


def _build_prompt(*, question: str, contexts: List[KnowledgePoint]) -> str:
    parts = [
        "你是一个严格贴合教材的学习助手。",
        "要求：",
        "1) 优先使用给定【参考知识点】作答，给出清晰步骤与关键概念。",
        "2) 不要编造；如果参考不足，请明确说明并给出下一步建议（比如需要哪一章/哪一类题）。",
        "3) 输出格式：先给结论，再给步骤，最后给易错点。",
        "",
        f"【用户问题】{question}",
        "",
        "【参考知识点】",
    ]
    for i, kp in enumerate(contexts, start=1):
        snippet = (kp.definition or kp.key_points or kp.pitfalls or "")[:500]
        parts.append(f"{i}. {kp.kp_id}｜{kp.title}\n{snippet}")
    parts.append("")
    parts.append("【回答】")
    return "\n".join(parts)


def _call_local_llm(prompt: str) -> str:
    if not settings.llm_base_url:
        raise RuntimeError("LLM_BASE_URL not configured")

    base = settings.llm_base_url.rstrip("/")
    model = settings.llm_model or "qwen2.5:7b"
    headers = {"Content-Type": "application/json"}
    if settings.llm_api_key:
        headers["Authorization"] = f"Bearer {settings.llm_api_key}"

    # Ollama-compatible
    if base.endswith(":11434") or base.endswith("11434"):
        r = requests.post(
            f"{base}/api/generate",
            json={"model": model, "prompt": prompt, "stream": False},
            headers=headers,
            timeout=settings.llm_timeout_s,
        )
        r.raise_for_status()
        data = r.json()
        return (data.get("response") or "").strip()

    # Generic fallback: try OpenAI-like chat endpoint
    r = requests.post(
        f"{base}/v1/chat/completions",
        json={
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.2,
        },
        headers=headers,
        timeout=settings.llm_timeout_s,
    )
    r.raise_for_status()
    data = r.json()
    return (data["choices"][0]["message"]["content"] or "").strip()


@router.get("/health", response_model=ApiResponse[AIHealthResponse])
def ai_health():
    """
    Lightweight probe for LLM availability (short timeout).
    No auth required: helps frontend show status before entering AI.
    """
    base = (settings.llm_base_url or "").rstrip("/")
    model = settings.llm_model or ""
    if not base:
        return ApiResponse(
            ok=False,
            message="LLM_BASE_URL 未配置",
            data=AIHealthResponse(ok=False, llm_base_url=None, llm_model=model or None, mode="unconfigured", detail="LLM_BASE_URL is empty"),
        )

    timeout = max(1, min(5, int(settings.llm_timeout_s or 5)))
    headers = {"Content-Type": "application/json"}
    if settings.llm_api_key:
        headers["Authorization"] = f"Bearer {settings.llm_api_key}"

    try:
        # Ollama-compatible
        if base.endswith(":11434") or base.endswith("11434"):
            r = requests.post(
                f"{base}/api/generate",
                json={"model": model or "qwen2.5:latest", "prompt": "ping", "stream": False},
                headers=headers,
                timeout=timeout,
            )
            r.raise_for_status()
            data = r.json()
            resp = (data.get("response") or "").strip()
            if not resp:
                return ApiResponse(
                    ok=False,
                    message="LLM 返回为空",
                    data=AIHealthResponse(ok=False, llm_base_url=base, llm_model=model or None, mode="ollama", detail="empty response"),
                )
            return ApiResponse(data=AIHealthResponse(ok=True, llm_base_url=base, llm_model=model or None, mode="ollama"))

        # OpenAI-like chat endpoint
        r = requests.post(
            f"{base}/v1/chat/completions",
            json={"model": model, "messages": [{"role": "user", "content": "ping"}], "temperature": 0},
            headers=headers,
            timeout=timeout,
        )
        r.raise_for_status()
        data = r.json()
        _ = (data.get("choices") or [{}])[0].get("message", {}).get("content", "")
        return ApiResponse(data=AIHealthResponse(ok=True, llm_base_url=base, llm_model=model or None, mode="openai_compat"))
    except Exception as e:
        return ApiResponse(
            ok=False,
            message="LLM 不可用或超时",
            data=AIHealthResponse(ok=False, llm_base_url=base, llm_model=model or None, mode="error", detail=str(e)),
        )


@router.post("/ask", response_model=ApiResponse[AskResponse])
def ask(payload: AskRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    text = payload.text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="问题不能为空")

    # Load or create session
    session: Optional[QASession] = None
    if payload.session_id:
        session = db.query(QASession).filter(QASession.id == payload.session_id, QASession.user_id == user.id).first()
        if not session:
            raise HTTPException(status_code=404, detail="会话不存在")
    else:
        title = text[:16] if len(text) > 16 else text
        session = QASession(user_id=user.id, title=title or "答疑")
        db.add(session)
        db.commit()
        db.refresh(session)

    # Persist user message
    db.add(QAMessage(session_id=session.id, role="user", content=text, citations=None))
    db.commit()

    contexts = _retrieve_context(db, text=text, subject=payload.subject, limit=3)
    citations = []
    for kp in contexts:
        snippet = (kp.definition or kp.key_points or kp.pitfalls or kp.title or "")[:200]
        citations.append({"kp_id": kp.kp_id, "title": kp.title, "snippet": snippet})

    prompt = _build_prompt(question=text, contexts=contexts)

    need_human = False
    try:
        answer = _call_local_llm(prompt)
        if not answer:
            need_human = True
            answer = "我暂时无法从当前参考知识点中给出可靠回答。建议你补充题目/章节信息或截图，我会再帮你分析。"
    except Exception:
        need_human = True
        answer = "当前AI服务不可用或超时。我已记录该问题，建议稍后重试或咨询老师。"

    # Persist assistant message
    db.add(QAMessage(session_id=session.id, role="assistant", content=answer, citations=citations))
    db.commit()

    return ApiResponse(data=AskResponse(answer=answer, citations=citations, need_human=need_human, session_id=session.id))


@router.get("/sessions", response_model=ApiResponse[List[QASessionSummary]])
def sessions(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    items = db.query(QASession).filter(QASession.user_id == user.id).order_by(QASession.id.desc()).limit(50).all()
    return ApiResponse(data=[QASessionSummary(id=s.id, title=s.title) for s in items])


@router.get("/sessions/{session_id}/messages", response_model=ApiResponse[List[QAMessageResponse]])
def session_messages(session_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    s = db.query(QASession).filter(QASession.id == session_id, QASession.user_id == user.id).first()
    if not s:
        raise HTTPException(status_code=404, detail="会话不存在")
    msgs = db.query(QAMessage).filter(QAMessage.session_id == session_id).order_by(QAMessage.id.asc()).all()
    return ApiResponse(data=[QAMessageResponse(id=m.id, role=m.role, content=m.content, citations=m.citations) for m in msgs])


@router.delete("/sessions/{session_id}", response_model=ApiResponse[bool])
def session_delete(session_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    s = db.query(QASession).filter(QASession.id == session_id, QASession.user_id == user.id).first()
    if not s:
        raise HTTPException(status_code=404, detail="会话不存在")

    # messages.session_id has `ondelete="CASCADE"`, so deleting the session should remove its messages.
    db.delete(s)
    db.commit()
    return ApiResponse(data=True)


@router.post("/messages/{message_id}/feedback", response_model=ApiResponse[bool])
def feedback(
    message_id: int,
    payload: QAFeedbackRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    msg = db.query(QAMessage).filter(QAMessage.id == message_id).first()
    if not msg:
        raise HTTPException(status_code=404, detail="消息不存在")
    # ensure belongs to user
    s = db.query(QASession).filter(QASession.id == msg.session_id, QASession.user_id == user.id).first()
    if not s:
        raise HTTPException(status_code=403, detail="无权限")
    msg.rating = payload.rating
    msg.feedback = payload.feedback
    db.commit()
    return ApiResponse(data=True)

