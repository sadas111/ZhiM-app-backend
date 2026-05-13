from __future__ import annotations

from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class KnowledgePointSummary(BaseModel):
    kp_id: str
    subject: str
    stage: str
    grade: str
    chapter: str
    section: Optional[str] = None
    title: str
    importance: int = Field(3, ge=1, le=5)


class KnowledgePointDetail(KnowledgePointSummary):
    definition: Optional[str] = None
    key_points: Optional[str] = None
    pitfalls: Optional[str] = None
    examples: List[Dict] = []
    extensions: Optional[str] = None
    prerequisites: List[str] = []
    children: List[str] = []


class KnowledgeSearchRequest(BaseModel):
    q: str
    subject: Optional[str] = None
    stage: Optional[str] = None
    grade: Optional[str] = None


class KnowledgeTreeNode(BaseModel):
    key: str
    label: str
    node_type: str = Field(..., description="subject/stage/grade/chapter/section/kp")
    kp_id: Optional[str] = None
    children: List["KnowledgeTreeNode"] = []


KnowledgeTreeNode.update_forward_refs()


class NoteUpsertRequest(BaseModel):
    content: str = Field(..., description="笔记内容（先支持纯文本；图片后续扩展）")


class NoteResponse(BaseModel):
    kp_id: str
    content: str


class LearningPathRequest(BaseModel):
    subject: str
    stage: str
    grade: str
    goal: str = Field("review", description="preview/review/fill_gaps/exam")
    max_items: int = Field(20, ge=1, le=200)


class LearningPathItem(BaseModel):
    kp_id: str
    title: str
    suggest_minutes: int = Field(15, ge=5, le=120)


class LearningPathResponse(BaseModel):
    items: List[LearningPathItem]


class KnowledgeGraphNode(BaseModel):
    id: str
    label: str
    importance: int = 3


class KnowledgeGraphEdge(BaseModel):
    source: str
    target: str
    edge_type: str = "parent"


class KnowledgeGraphResponse(BaseModel):
    nodes: List[KnowledgeGraphNode]
    edges: List[KnowledgeGraphEdge]

