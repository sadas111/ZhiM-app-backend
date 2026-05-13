from __future__ import annotations

from typing import Any, List, Optional

from pydantic import BaseModel, Field, field_validator


class QuestionOption(BaseModel):
    key: str
    text: str


class Question(BaseModel):
    q_id: str
    subject: str
    kp_id: str
    difficulty: int = Field(2, ge=1, le=3, description="1基础 2中档 3难题")
    qtype: str = Field("single", description="single/fill/essay/exp")
    stem: str
    options: List[QuestionOption] = []
    answer: Optional[str] = None
    analysis: Optional[str] = None

    @field_validator("options", mode="before")
    @classmethod
    def _coerce_options(cls, v: Any):
        """
        Backward/forward compatible with:
        - ["A", "B", ...]  (legacy)
        - [{"key":"A","text":"..."}, ...] (preferred)
        """
        if v is None:
            return []
        if not isinstance(v, list):
            return v

        out = []
        for idx, item in enumerate(v):
            if isinstance(item, str):
                # legacy list[str] -> list[{key,text}]
                key = chr(ord("A") + idx)
                out.append({"key": key, "text": item})
                continue
            if isinstance(item, dict):
                if "key" in item and "text" in item:
                    out.append(item)
                    continue
                # tolerate other shapes often seen in UIs
                if "label" in item and "value" in item:
                    out.append({"key": str(item["value"]), "text": str(item["label"])})
                    continue
                if "id" in item and "text" in item:
                    out.append({"key": str(item["id"]), "text": str(item["text"])})
                    continue
            out.append(item)
        return out


class PracticeGenerateRequest(BaseModel):
    mode: str = Field("kp", description="kp/comprehensive/mock")
    subject: str
    kp_ids: List[str] = []
    difficulty: Optional[int] = Field(None, ge=1, le=3)
    count: int = Field(5, ge=1, le=50)


class PracticeSubmitItem(BaseModel):
    q_id: str
    user_answer: str
    cost_ms: Optional[int] = Field(None, ge=0)


class PracticeSubmitRequest(BaseModel):
    subject: str
    items: List[PracticeSubmitItem]


class PracticeReport(BaseModel):
    total: int
    correct: int
    accuracy: float
    wrong_q_ids: List[str]
    weak_kp_ids: List[str]


class WeakPointItem(BaseModel):
    kp_id: str
    accuracy: float = Field(..., ge=0.0, le=1.0)
    total: int = Field(..., ge=0)


class WeakPointReport(BaseModel):
    subject: str
    items: List[WeakPointItem]


class WrongbookUpdateRequest(BaseModel):
    status: str = Field(..., description="new/reviewing/mastered")
    reason: Optional[str] = Field(None, description="错误原因（可选）")


class WrongbookQuestion(Question):
    # 来自错题本标记
    status: str = Field(..., description="new/reviewing/mastered")
    reason: Optional[str] = Field(None, description="错误原因（可选）")
    # 来自最近一次“做错”的用户作答（用于展示“你的答案”）
    user_answer: Optional[str] = Field(None, description="用户错误作答（可选）")


class PracticeImportRequest(BaseModel):
    items: List[Question] = Field(..., description="题目列表（建议包含 answer/analysis）")
    source: Optional[str] = Field(None, description="来源标记（可选）")
    overwrite: bool = Field(True, description="若 q_id 已存在，是否覆盖更新")


class PracticeImportResult(BaseModel):
    total: int
    created: int
    updated: int
    skipped: int

