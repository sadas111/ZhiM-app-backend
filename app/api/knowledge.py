from __future__ import annotations

from typing import Dict, List, Optional, Tuple
import json
import jieba
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, get_current_user_optional, require_admin
from app.db.session import get_db
from app.models.knowledge import (
    KnowledgeEdge,
    KnowledgeFavorite,
    KnowledgeNote,
    KnowledgePoint,
    KnowledgeSearchHistory,
)
from app.models.user import User
from app.schemas.common import ApiResponse
from app.schemas.knowledge import (
    KnowledgePointDetail,
    KnowledgePointSummary,
    KnowledgeSearchRequest,
    KnowledgeTreeNode,
    KnowledgeGraphResponse,
    LearningPathRequest,
    LearningPathResponse,
    NoteResponse,
    NoteUpsertRequest,
)

router = APIRouter()

def _kp_to_summary(x: KnowledgePoint) -> KnowledgePointSummary:
    return KnowledgePointSummary(
        kp_id=x.kp_id,
        subject=x.subject,
        stage=x.stage,
        grade=x.grade,
        chapter=x.chapter,
        section=x.section,
        title=x.title,
        importance=x.importance,
    )


def _kp_to_detail(x: KnowledgePoint, prerequisites: List[str], children: List[str]) -> KnowledgePointDetail:
    # Normalize examples to a list of dicts to satisfy Pydantic schema
    examples: List[dict] = []
    if x.examples:
        if isinstance(x.examples, list):
            examples = x.examples
        elif isinstance(x.examples, str):
            try:
                loaded = json.loads(x.examples)
                if isinstance(loaded, list):
                    examples = loaded
                else:
                    examples = [loaded]
            except Exception:
                # Fallback: wrap raw string
                examples = [dict(text=x.examples)]
        else:
            # Fallback for unexpected types
            examples = [dict(value=x.examples)]

    return KnowledgePointDetail(
        **_kp_to_summary(x).dict(),
        definition=x.definition,
        key_points=x.key_points,
        pitfalls=x.pitfalls,
        examples=examples,
        extensions=x.extensions,
        prerequisites=prerequisites,
        children=children,
    )


def _tree_insert(root: Dict[str, KnowledgeTreeNode], path: List[Tuple[str, str]]):
    """
    path: list of (node_type, label), ordered from high->low.
    The last element may be node_type='kp' with label being title, and key containing kp_id.
    """
    cur = root
    for node_type, label in path:
        key = f"{node_type}:{label}"
        if node_type == "kp":
            key = f"kp:{label}"

        node = cur.get(key)
        if not node:
            node = KnowledgeTreeNode(key=key, label=label, node_type=node_type, kp_id=None, children=[])
            cur[key] = node
        # Build index for next level
        nxt = {c.key: c for c in node.children}
        cur = nxt
        node.children = list(cur.values())


@router.get("/tree", response_model=ApiResponse[List[KnowledgeTreeNode]])
def list_tree(
    subject: Optional[str] = None,
    stage: Optional[str] = None,
    grade: Optional[str] = None,
    db: Session = Depends(get_db),
):
    q = db.query(KnowledgePoint)
    if subject:
        q = q.filter(KnowledgePoint.subject == subject)
    if stage:
        q = q.filter(KnowledgePoint.stage == stage)
    if grade:
        q = q.filter(KnowledgePoint.grade == grade)

    items = q.order_by(
        KnowledgePoint.subject,
        KnowledgePoint.stage,
        KnowledgePoint.grade,
        KnowledgePoint.chapter,
        KnowledgePoint.section,
        KnowledgePoint.title,
    ).all()

    # Build nested: subject->stage->grade->chapter->section->kp
    subjects: Dict[str, KnowledgeTreeNode] = {}

    # Index maps for child insertion
    stage_maps: Dict[str, Dict[str, KnowledgeTreeNode]] = {}
    grade_maps: Dict[str, Dict[str, KnowledgeTreeNode]] = {}
    chapter_maps: Dict[str, Dict[str, KnowledgeTreeNode]] = {}
    section_maps: Dict[str, Dict[str, KnowledgeTreeNode]] = {}

    for kp in items:
        subject_key = f"subject:{kp.subject}"
        subj = subjects.get(subject_key)
        if not subj:
            subj = KnowledgeTreeNode(key=subject_key, label=kp.subject, node_type="subject", children=[])
            subjects[subject_key] = subj
            stage_maps[subject_key] = {}

        stage_key = f"{subject_key}|stage:{kp.stage}"
        stage_node = stage_maps[subject_key].get(stage_key)
        if not stage_node:
            stage_node = KnowledgeTreeNode(key=stage_key, label=kp.stage, node_type="stage", children=[])
            stage_maps[subject_key][stage_key] = stage_node
            subj.children.append(stage_node)
            grade_maps[stage_key] = {}

        grade_key = f"{stage_key}|grade:{kp.grade}"
        grade_node = grade_maps[stage_key].get(grade_key)
        if not grade_node:
            grade_node = KnowledgeTreeNode(key=grade_key, label=kp.grade, node_type="grade", children=[])
            grade_maps[stage_key][grade_key] = grade_node
            stage_node.children.append(grade_node)
            chapter_maps[grade_key] = {}

        chapter_key = f"{grade_key}|chapter:{kp.chapter}"
        chapter_node = chapter_maps[grade_key].get(chapter_key)
        if not chapter_node:
            chapter_node = KnowledgeTreeNode(key=chapter_key, label=kp.chapter, node_type="chapter", children=[])
            chapter_maps[grade_key][chapter_key] = chapter_node
            grade_node.children.append(chapter_node)
            section_maps[chapter_key] = {}

        sec_label = kp.section or "未分节"
        section_key = f"{chapter_key}|section:{sec_label}"
        section_node = section_maps[chapter_key].get(section_key)
        if not section_node:
            section_node = KnowledgeTreeNode(key=section_key, label=sec_label, node_type="section", children=[])
            section_maps[chapter_key][section_key] = section_node
            chapter_node.children.append(section_node)

        kp_node = KnowledgeTreeNode(
            key=f"kp:{kp.kp_id}",
            label=kp.title,
            node_type="kp",
            kp_id=kp.kp_id,
            children=[],
        )
        section_node.children.append(kp_node)

    return ApiResponse(data=list(subjects.values()))


@router.get("/detail/{kp_id}", response_model=ApiResponse[KnowledgePointDetail])
def detail(kp_id: str, db: Session = Depends(get_db)):
    kp = db.query(KnowledgePoint).filter(KnowledgePoint.kp_id == kp_id).first()
    if not kp:
        return ApiResponse(ok=False, message="知识点不存在", data=None)

    prereq = (
        db.query(KnowledgeEdge)
        .filter(KnowledgeEdge.to_kp_id == kp_id, KnowledgeEdge.edge_type == "parent")
        .order_by(KnowledgeEdge.from_kp_id)
        .all()
    )
    children = (
        db.query(KnowledgeEdge)
        .filter(KnowledgeEdge.from_kp_id == kp_id, KnowledgeEdge.edge_type == "parent")
        .order_by(KnowledgeEdge.to_kp_id)
        .all()
    )

    return ApiResponse(
        data=_kp_to_detail(
            kp,
            prerequisites=[x.from_kp_id for x in prereq],
            children=[x.to_kp_id for x in children],
        )
    )


@router.post("/search", response_model=ApiResponse[List[KnowledgePointSummary]])
def search(
    payload: KnowledgeSearchRequest,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_current_user_optional),
):
    q_raw = payload.q.strip()
    if not q_raw:
        return ApiResponse(data=[])

    q = db.query(KnowledgePoint)
    if payload.subject:
        q = q.filter(KnowledgePoint.subject == payload.subject)
    if payload.stage:
        q = q.filter(KnowledgePoint.stage == payload.stage)
    if payload.grade:
        q = q.filter(KnowledgePoint.grade == payload.grade)

    # simple token-based fuzzy match
    tokens = [t.strip() for t in jieba.lcut(q_raw) if t.strip()]
    if not tokens:
        tokens = [q_raw]

    cond = None
    for t in tokens[:8]:
        like = f"%{t}%"
        c = (KnowledgePoint.title.like(like)) | (KnowledgePoint.definition.like(like)) | (KnowledgePoint.key_points.like(like))
        cond = c if cond is None else (cond | c)

    items = q.filter(cond).order_by(KnowledgePoint.importance.desc()).limit(50).all()

    if user:
        db.add(
            KnowledgeSearchHistory(
                user_id=user.id,
                q=q_raw,
                subject=payload.subject,
                stage=payload.stage,
                grade=payload.grade,
            )
        )
        db.commit()

    return ApiResponse(data=[_kp_to_summary(x) for x in items])


@router.get("/search/history", response_model=ApiResponse[List[str]])
def search_history(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    qs = (
        db.query(KnowledgeSearchHistory.q)
        .filter(KnowledgeSearchHistory.user_id == user.id)
        .order_by(KnowledgeSearchHistory.id.desc())
        .limit(20)
        .all()
    )
    return ApiResponse(data=[x[0] for x in qs])


@router.post("/favorite/{kp_id}", response_model=ApiResponse[bool])
def toggle_favorite(kp_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    kp = db.query(KnowledgePoint).filter(KnowledgePoint.kp_id == kp_id).first()
    if not kp:
        raise HTTPException(status_code=404, detail="知识点不存在")

    existed = (
        db.query(KnowledgeFavorite)
        .filter(KnowledgeFavorite.user_id == user.id, KnowledgeFavorite.kp_id == kp_id)
        .first()
    )
    if existed:
        db.delete(existed)
        db.commit()
        return ApiResponse(data=False)

    db.add(KnowledgeFavorite(user_id=user.id, kp_id=kp_id))
    db.commit()
    return ApiResponse(data=True)


@router.get("/favorites", response_model=ApiResponse[List[KnowledgePointSummary]])
def list_favorites(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    favs = db.query(KnowledgeFavorite.kp_id).filter(KnowledgeFavorite.user_id == user.id).all()
    kp_ids = [x[0] for x in favs]
    if not kp_ids:
        return ApiResponse(data=[])
    items = db.query(KnowledgePoint).filter(KnowledgePoint.kp_id.in_(kp_ids)).all()
    # keep order roughly by importance
    items.sort(key=lambda x: x.importance, reverse=True)
    return ApiResponse(data=[_kp_to_summary(x) for x in items])


@router.get("/note/{kp_id}", response_model=ApiResponse[Optional[NoteResponse]])
def get_note(kp_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    note = (
        db.query(KnowledgeNote)
        .filter(KnowledgeNote.user_id == user.id, KnowledgeNote.kp_id == kp_id)
        .first()
    )
    if not note:
        return ApiResponse(data=None)
    return ApiResponse(data=NoteResponse(kp_id=kp_id, content=note.content))


@router.put("/note/{kp_id}", response_model=ApiResponse[NoteResponse])
def upsert_note(
    kp_id: str,
    payload: NoteUpsertRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    kp = db.query(KnowledgePoint).filter(KnowledgePoint.kp_id == kp_id).first()
    if not kp:
        raise HTTPException(status_code=404, detail="知识点不存在")

    note = (
        db.query(KnowledgeNote)
        .filter(KnowledgeNote.user_id == user.id, KnowledgeNote.kp_id == kp_id)
        .first()
    )
    if note:
        note.content = payload.content
    else:
        note = KnowledgeNote(user_id=user.id, kp_id=kp_id, content=payload.content)
        db.add(note)
    db.commit()
    return ApiResponse(data=NoteResponse(kp_id=kp_id, content=note.content))


@router.delete("/note/{kp_id}", response_model=ApiResponse[bool])
def delete_note(kp_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    note = (
        db.query(KnowledgeNote)
        .filter(KnowledgeNote.user_id == user.id, KnowledgeNote.kp_id == kp_id)
        .first()
    )
    if not note:
        return ApiResponse(data=False)
    db.delete(note)
    db.commit()
    return ApiResponse(data=True)


@router.post("/seed/demo", response_model=ApiResponse[int])
def seed_demo(db: Session = Depends(get_db), _: User = Depends(require_admin)):
    """
    Insert a small demo dataset to help frontend dev.
    Safe to call multiple times (skips existing kp_id).
    """
    demo = [
        dict(
            kp_id="math-junior-7-1-1",
            subject="数学",
            stage="初中",
            grade="七年级",
            chapter="第一章",
            section="1.1",
            title="有理数的概念",
            importance=5,
            definition="有理数包括整数和分数（正、负、零）。",
            key_points="分类、数轴表示、相反数与绝对值的直观理解。",
            pitfalls="把0当成正数或负数；分数符号位置错误等。",
            examples=[{"stem": "判断：-3/5 属于有理数吗？", "answer": "是", "analysis": "分数属于有理数。"}],
            extensions="后续会用到绝对值与数轴距离的联系。",
        ),
        dict(
            kp_id="math-junior-7-1-2",
            subject="数学",
            stage="初中",
            grade="七年级",
            chapter="第一章",
            section="1.2",
            title="数轴与绝对值",
            importance=4,
            definition="数轴用来表示实数；绝对值表示到原点的距离。",
            key_points="绝对值的几何意义；数轴上点与数的对应。",
            pitfalls="绝对值非负；|-a|=|a|。",
            examples=[],
            extensions=None,
        ),
    ]

    created = 0
    for item in demo:
        existed = db.query(KnowledgePoint).filter(KnowledgePoint.kp_id == item["kp_id"]).first()
        if existed:
            continue
        db.add(KnowledgePoint(**item))
        created += 1

    if created:
        # parent edge: 1.1 -> 1.2
        existed_edge = (
            db.query(KnowledgeEdge)
            .filter(
                KnowledgeEdge.from_kp_id == "math-junior-7-1-1",
                KnowledgeEdge.to_kp_id == "math-junior-7-1-2",
                KnowledgeEdge.edge_type == "parent",
            )
            .first()
        )
        if not existed_edge:
            db.add(KnowledgeEdge(from_kp_id="math-junior-7-1-1", to_kp_id="math-junior-7-1-2", edge_type="parent"))

        db.commit()

    return ApiResponse(data=created)


@router.post("/path/generate", response_model=ApiResponse[LearningPathResponse])
def generate_path(payload: LearningPathRequest, db: Session = Depends(get_db)):
    """
    MVP: rule-based learning path.
    - preview: order by chapter/section, include top importance first
    - review/fill_gaps/exam: prioritize higher importance
    """
    q = (
        db.query(KnowledgePoint)
        .filter(
            KnowledgePoint.subject == payload.subject,
            KnowledgePoint.stage == payload.stage,
            KnowledgePoint.grade == payload.grade,
        )
    )

    if payload.goal == "preview":
        items = q.order_by(
            KnowledgePoint.chapter,
            KnowledgePoint.section,
            KnowledgePoint.importance.desc(),
        ).limit(payload.max_items).all()
    else:
        items = q.order_by(
            KnowledgePoint.importance.desc(),
            KnowledgePoint.chapter,
            KnowledgePoint.section,
        ).limit(payload.max_items).all()

    resp_items = []
    for kp in items:
        suggest = 10 + int(max(0, min(5, kp.importance)) * 5)
        resp_items.append(dict(kp_id=kp.kp_id, title=kp.title, suggest_minutes=suggest))

    return ApiResponse(data=LearningPathResponse(items=resp_items))


@router.get("/graph", response_model=ApiResponse[KnowledgeGraphResponse])
def graph(
    kp_id: Optional[str] = None,
    subject: Optional[str] = None,
    stage: Optional[str] = None,
    grade: Optional[str] = None,
    limit: int = 200,
    db: Session = Depends(get_db),
):
    """
    MVP: return nodes+edges for graph visualization.
    - If kp_id provided: return 1-hop neighborhood
    - Else: return a limited subgraph by filters
    """
    limit = max(10, min(limit, 500))

    if kp_id:
        edges = (
            db.query(KnowledgeEdge)
            .filter((KnowledgeEdge.from_kp_id == kp_id) | (KnowledgeEdge.to_kp_id == kp_id))
            .limit(limit)
            .all()
        )
        kp_ids = {kp_id}
        for e in edges:
            kp_ids.add(e.from_kp_id)
            kp_ids.add(e.to_kp_id)
        kps = db.query(KnowledgePoint).filter(KnowledgePoint.kp_id.in_(list(kp_ids))).all()
    else:
        q = db.query(KnowledgePoint)
        if subject:
            q = q.filter(KnowledgePoint.subject == subject)
        if stage:
            q = q.filter(KnowledgePoint.stage == stage)
        if grade:
            q = q.filter(KnowledgePoint.grade == grade)
        kps = q.order_by(KnowledgePoint.importance.desc()).limit(limit).all()
        kp_ids = {x.kp_id for x in kps}
        edges = (
            db.query(KnowledgeEdge)
            .filter(KnowledgeEdge.from_kp_id.in_(list(kp_ids)), KnowledgeEdge.to_kp_id.in_(list(kp_ids)))
            .limit(limit)
            .all()
        )

    nodes = [{"id": x.kp_id, "label": x.title, "importance": x.importance} for x in kps]
    resp_edges = [{"source": e.from_kp_id, "target": e.to_kp_id, "edge_type": e.edge_type} for e in edges]
    return ApiResponse(data=KnowledgeGraphResponse(nodes=nodes, edges=resp_edges))

