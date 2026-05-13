from __future__ import annotations

import random
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_admin
from app.db.session import get_db
from app.models.practice import PracticeAttempt, PracticeAttemptItem, QuestionModel, WrongbookItem
from app.models.user import User
from app.schemas.common import ApiResponse
from sqlalchemy import func

from app.schemas.practice import (
    PracticeGenerateRequest,
    PracticeImportRequest,
    PracticeImportResult,
    PracticeReport,
    PracticeSubmitRequest,
    Question,
    WrongbookQuestion,
    WeakPointReport,
    WrongbookUpdateRequest,
)

router = APIRouter()

def _normalize_options(raw):
    if raw is None:
        return []
    if not isinstance(raw, list):
        return raw
    out = []
    for item in raw:
        if isinstance(item, str):
            out.append(item)
            continue
        if isinstance(item, dict):
            # preferred shape: {"key": "A", "text": "..."}
            if "text" in item:
                out.append(str(item.get("text") or ""))
                continue
            # tolerate UI-ish shapes
            if "label" in item:
                out.append(str(item.get("label") or ""))
                continue
        out.append(str(item))
    return out

def _order_by_random(db: Session):
    dialect = getattr(getattr(db, "bind", None), "dialect", None)
    name = getattr(dialect, "name", "") if dialect else ""
    # sqlite/postgres: RANDOM(); mysql: RAND()
    if name in {"mysql", "mariadb"}:
        return func.rand()
    return func.random()

def _pick_random(q, db: Session, n: int):
    if n <= 0:
        return []
    return q.order_by(_order_by_random(db)).limit(n).all()

def _to_question(q: QuestionModel) -> Question:
    return Question(
        q_id=q.q_id,
        subject=q.subject,
        kp_id=q.kp_id,
        difficulty=q.difficulty,
        qtype=q.qtype,
        stem=q.stem,
        options=_normalize_options(q.options),
        answer=q.answer,
        analysis=q.analysis,
    )


@router.post("/generate", response_model=ApiResponse[List[Question]])
def generate(
    payload: PracticeGenerateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    base_q = db.query(QuestionModel)
    if payload.subject:
        base_q = base_q.filter(QuestionModel.subject == payload.subject)
    if payload.kp_ids:
        base_q = base_q.filter(QuestionModel.kp_id.in_(payload.kp_ids))

    difficulty: Optional[int] = payload.difficulty
    if difficulty is None:
        last = (
            db.query(PracticeAttempt)
            .filter(PracticeAttempt.user_id == user.id, PracticeAttempt.subject == payload.subject)
            .order_by(PracticeAttempt.id.desc())
            .first()
        )
        if last:
            if last.accuracy >= 80:
                difficulty = 3
            elif last.accuracy >= 60:
                difficulty = 2
            else:
                difficulty = 1

    q = base_q
    applied_difficulty = difficulty is not None
    if applied_difficulty:
        q = q.filter(QuestionModel.difficulty == difficulty)

    picked = _pick_random(q, db, payload.count)

    # If difficulty was auto-selected and results are too few, relax difficulty.
    if len(picked) < payload.count and applied_difficulty and payload.difficulty is None:
        already = {x.q_id for x in picked}
        extra = _pick_random(base_q.filter(~QuestionModel.q_id.in_(already)), db, payload.count - len(picked))
        picked.extend(extra)

    if not picked:
        return ApiResponse(ok=False, message="暂无匹配题目", data=[])

    safe = []
    for qi in picked:
        obj = _to_question(qi).dict()
        obj.pop("answer", None)
        safe.append(Question(**obj))
    return ApiResponse(data=safe)


@router.post("/submit", response_model=ApiResponse[PracticeReport])
def submit(
    payload: PracticeSubmitRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    total = len(payload.items)
    correct = 0
    wrong_q_ids: List[str] = []
    weak_kp_ids: List[str] = []
    kp_wrong: Dict[str, int] = {}
    kp_total: Dict[str, int] = {}
    resolved: List[Dict] = []

    for it in payload.items:
        q = db.query(QuestionModel).filter(QuestionModel.q_id == it.q_id).first()
        if not q:
            wrong_q_ids.append(it.q_id)
            continue
        kp_total[q.kp_id] = kp_total.get(q.kp_id, 0) + 1
        if q.answer == it.user_answer:
            correct += 1
            is_correct = 1
        else:
            wrong_q_ids.append(it.q_id)
            kp_wrong[q.kp_id] = kp_wrong.get(q.kp_id, 0) + 1
            is_correct = 0

            existed = (
                db.query(WrongbookItem)
                .filter(WrongbookItem.user_id == user.id, WrongbookItem.q_id == it.q_id)
                .first()
            )
            if not existed:
                db.add(WrongbookItem(user_id=user.id, q_id=it.q_id, kp_id=q.kp_id, status="new"))

        resolved.append(
            dict(
                q_id=it.q_id,
                kp_id=q.kp_id,
                user_answer=it.user_answer,
                is_correct=is_correct,
                cost_ms=it.cost_ms,
            )
        )

    for kp_id, tot in kp_total.items():
        wrong = kp_wrong.get(kp_id, 0)
        if tot > 0 and (wrong / tot) > 0.4:  # 正确率 < 60%
            weak_kp_ids.append(kp_id)

    accuracy = (correct / total) if total else 0.0
    attempt = PracticeAttempt(
        user_id=user.id,
        subject=payload.subject,
        mode="kp",
        total=total,
        correct=correct,
        accuracy=int(accuracy * 100),
    )
    db.add(attempt)
    db.commit()
    db.refresh(attempt)

    for it in resolved:
        db.add(
            PracticeAttemptItem(
                attempt_id=attempt.id,
                q_id=it["q_id"],
                kp_id=it["kp_id"],
                user_answer=it["user_answer"],
                is_correct=it["is_correct"],
                cost_ms=it["cost_ms"],
            )
        )
    db.commit()

    return ApiResponse(
        data=PracticeReport(
            total=total,
            correct=correct,
            accuracy=accuracy,
            wrong_q_ids=wrong_q_ids,
            weak_kp_ids=weak_kp_ids,
        )
    )


@router.get("/wrongbook", response_model=ApiResponse[List[WrongbookQuestion]])
def wrongbook(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    subject: Optional[str] = None,
):
    # 先取错题本中“最近更新”的记录，再补齐题目字段与用户错误作答
    rows = (
        db.query(WrongbookItem)
        .join(QuestionModel, QuestionModel.q_id == WrongbookItem.q_id)
        .filter(WrongbookItem.user_id == user.id)
    )
    if subject:
        rows = rows.filter(QuestionModel.subject == subject)

    rows = rows.order_by(WrongbookItem.updated_at.desc()).limit(200).all()
    if not rows:
        return ApiResponse(data=[])

    q_ids = [r.q_id for r in rows]

    items = db.query(QuestionModel).filter(QuestionModel.q_id.in_(q_ids)).all()
    by_id = {x.q_id: x for x in items}

    # 批量取每道题“最近一次做错”的 user_answer（用于展示“你的答案”）
    wrong_attempt_rows = (
        db.query(PracticeAttemptItem.q_id, PracticeAttemptItem.user_answer, PracticeAttemptItem.id)
        .join(PracticeAttempt, PracticeAttempt.id == PracticeAttemptItem.attempt_id)
        .filter(
            PracticeAttempt.user_id == user.id,
            PracticeAttemptItem.q_id.in_(q_ids),
            PracticeAttemptItem.is_correct == 0,
        )
    )
    if subject:
        wrong_attempt_rows = wrong_attempt_rows.filter(PracticeAttempt.subject == subject)

    wrong_attempt_rows = wrong_attempt_rows.order_by(PracticeAttemptItem.q_id, PracticeAttemptItem.id.desc()).all()
    user_answer_by_qid = {}
    for r in wrong_attempt_rows:
        if r.q_id not in user_answer_by_qid:
            user_answer_by_qid[r.q_id] = r.user_answer

    out: List[WrongbookQuestion] = []
    for wbi in rows:
        q = by_id.get(wbi.q_id)
        if not q:
            continue
        q_obj = _to_question(q)
        payload = q_obj.model_dump()
        payload.update(
            status=wbi.status,
            reason=wbi.reason,
            user_answer=user_answer_by_qid.get(wbi.q_id),
        )
        out.append(WrongbookQuestion(**payload))

    return ApiResponse(data=out)


@router.get("/weak", response_model=ApiResponse[WeakPointReport])
def weak_points(subject: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(
            PracticeAttemptItem.kp_id.label("kp_id"),
            func.sum(PracticeAttemptItem.is_correct).label("correct"),
            func.count(PracticeAttemptItem.id).label("total"),
        )
        .join(PracticeAttempt, PracticeAttempt.id == PracticeAttemptItem.attempt_id)
        .filter(PracticeAttempt.user_id == user.id, PracticeAttempt.subject == subject)
        .group_by(PracticeAttemptItem.kp_id)
        .having(func.count(PracticeAttemptItem.id) >= 1)
        .all()
    )

    items = []
    for r in rows:
        total = int(r.total or 0)
        corr = int(r.correct or 0)
        acc = (corr / total) if total else 0.0
        if acc < 0.6:
            items.append(dict(kp_id=r.kp_id, accuracy=acc, total=total))
    items.sort(key=lambda x: (x["accuracy"], -x["total"]))
    return ApiResponse(data=WeakPointReport(subject=subject, items=items[:50]))


@router.patch("/wrongbook/{q_id}", response_model=ApiResponse[bool])
def update_wrongbook(
    q_id: str,
    payload: WrongbookUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = db.query(WrongbookItem).filter(WrongbookItem.user_id == user.id, WrongbookItem.q_id == q_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="错题不存在")
    item.status = payload.status
    item.reason = payload.reason
    db.commit()
    return ApiResponse(data=True)


@router.post("/seed/demo", response_model=ApiResponse[int])
def seed_demo(db: Session = Depends(get_db), _: User = Depends(require_admin)):
    demo = [
        dict(
            q_id="q-1",
            subject="数学",
            kp_id="math-junior-7-1-1",
            difficulty=1,
            qtype="single",
            stem="下列属于有理数的是：",
            options=["π", "√2", "-3/5", "1.414213..."],
            answer="-3/5",
            analysis="分数属于有理数；π、√2、无限不循环小数为无理数。",
            source="demo",
        )
    ]
    created = 0
    for item in demo:
        existed = db.query(QuestionModel).filter(QuestionModel.q_id == item["q_id"]).first()
        if existed:
            continue
        db.add(QuestionModel(**item))
        created += 1
    if created:
        db.commit()
    return ApiResponse(data=created)


@router.post("/questions/import", response_model=ApiResponse[PracticeImportResult])
def import_questions(
    payload: PracticeImportRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Import/Upsert questions into DB.

    Notes:
    - Uses q_id as the unique key.
    - If overwrite=false, existing records will be skipped.
    """
    items = payload.items or []
    total = len(items)
    created = 0
    updated = 0
    skipped = 0

    source = (payload.source or "").strip() or f"user:{user.id}"

    for q in items:
        q_id = str(q.q_id or "").strip()
        if not q_id:
            skipped += 1
            continue

        existed = db.query(QuestionModel).filter(QuestionModel.q_id == q_id).first()
        if existed and not payload.overwrite:
            skipped += 1
            continue

        data = q.model_dump()
        # Persist options in a tolerant shape (list[dict]/list[str] both ok)
        options_raw = data.get("options", [])
        options_payload = []
        if isinstance(options_raw, list):
            for it in options_raw:
                if isinstance(it, dict) and "key" in it and "text" in it:
                    options_payload.append({"key": str(it["key"]), "text": str(it["text"])})
                else:
                    options_payload.append(it)
        else:
            options_payload = options_raw

        row = dict(
            q_id=q_id,
            subject=str(data.get("subject") or "").strip() or "未分类",
            kp_id=str(data.get("kp_id") or "").strip() or "imported",
            difficulty=int(data.get("difficulty") or 2),
            qtype=str(data.get("qtype") or "single").strip() or "single",
            stem=str(data.get("stem") or "").strip(),
            options=options_payload,
            answer=(None if data.get("answer") is None else str(data.get("answer"))),
            analysis=(None if data.get("analysis") is None else str(data.get("analysis"))),
            source=source,
        )

        if existed:
            for k, v in row.items():
                setattr(existed, k, v)
            updated += 1
        else:
            db.add(QuestionModel(**row))
            created += 1

    if created or updated:
        db.commit()

    return ApiResponse(data=PracticeImportResult(total=total, created=created, updated=updated, skipped=skipped))

