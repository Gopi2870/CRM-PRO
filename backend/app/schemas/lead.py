from typing import List, Optional
from pydantic import BaseModel, EmailStr, Field


class LeadCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=150)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(default=None, max_length=40)
    company: Optional[str] = Field(default=None, max_length=150)
    title: Optional[str] = Field(default=None, max_length=120)
    source: str = Field(default="Website")
    status: str = Field(default="New")  # New, Contacted, Qualified, Proposal, Negotiation, Converted, Lost
    score: int = Field(default=0, ge=0, le=100)
    estimated_value: float = Field(default=0.0, ge=0)
    priority: str = Field(default="Medium")
    consent_status: str = Field(default="Pending")
    calling_eligible: bool = False
    next_follow_up_date: Optional[str] = None
    assigned_to: Optional[str] = None
    notes: Optional[str] = None


class LeadUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=150)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(default=None, max_length=40)
    company: Optional[str] = Field(default=None, max_length=150)
    title: Optional[str] = Field(default=None, max_length=120)
    source: Optional[str] = None
    status: Optional[str] = None
    score: Optional[int] = Field(default=None, ge=0, le=100)
    estimated_value: Optional[float] = Field(default=None, ge=0)
    assigned_to: Optional[str] = None
    notes: Optional[str] = None


class LeadConvertRequest(BaseModel):
    create_deal: bool = True
    deal_title: Optional[str] = None
    deal_value: Optional[float] = Field(default=None, ge=0)
    deal_stage: str = "Qualification"


class LeadBulkUpdateRequest(BaseModel):
    lead_ids: List[str]
    status: Optional[str] = None
    assigned_to: Optional[str] = None
