from typing import Optional
from pydantic import BaseModel, Field


class DealCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    customer_id: Optional[str] = None
    value: float = Field(default=0.0, ge=0)
    stage: str = Field(default="Prospecting")  # Prospecting, Qualification, Proposal, Negotiation, Won, Lost
    probability: int = Field(default=20, ge=0, le=100)
    expected_close_date: Optional[str] = None
    assigned_to: Optional[str] = None
    lost_reason: Optional[str] = None
    notes: Optional[str] = None


class DealUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    customer_id: Optional[str] = None
    value: Optional[float] = Field(default=None, ge=0)
    stage: Optional[str] = None
    probability: Optional[int] = Field(default=None, ge=0, le=100)
    expected_close_date: Optional[str] = None
    assigned_to: Optional[str] = None
    lost_reason: Optional[str] = None
    notes: Optional[str] = None
