"""Schemas Pydantic para o contrato HTTP do ChatBot."""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class StatusCount(BaseModel):
    status: str
    count: int
    totalBudget: float = 0


class Stats(BaseModel):
    total: int = 0
    won: int = 0
    conversionRate: int = 0
    byStatus: list[StatusCount] = Field(default_factory=list)


class LeadContext(BaseModel):
    name: str
    status: str
    source: Optional[str] = None
    budget: Optional[float] = None
    property: Optional[str] = None


class PropertyContext(BaseModel):
    title: str
    type: str
    purpose: str
    price: float
    bedrooms: Optional[int] = None
    city: str
    neighborhood: Optional[str] = None


class UserContext(BaseModel):
    name: str = "Corretor"


class CrmContext(BaseModel):
    """Snapshot do CRM enviado pelo backend para fundamentar a resposta."""
    user: UserContext = Field(default_factory=UserContext)
    stats: Stats = Field(default_factory=Stats)
    leads: list[LeadContext] = Field(default_factory=list)
    properties: list[PropertyContext] = Field(default_factory=list)


class ChatRequest(BaseModel):
    message: str
    history: list[ChatMessage] = Field(default_factory=list)
    context: CrmContext = Field(default_factory=CrmContext)


class ChatResponse(BaseModel):
    reply: str
    model: str
