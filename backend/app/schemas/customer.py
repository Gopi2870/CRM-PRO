from typing import List, Optional
from pydantic import BaseModel, EmailStr, Field


class CustomerCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=150)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(default=None, max_length=40)
    company: Optional[str] = Field(default=None, max_length=150)
    industry: Optional[str] = Field(default=None, max_length=100)
    classification: str = Field(default="Standard")  # Standard, VIP, Enterprise, Partner
    status: str = Field(default="Active")  # Active, Inactive, Churned, Prospect
    source: Optional[str] = Field(default="Direct")
    address: Optional[str] = None
    website: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    notes: Optional[str] = None
    lifetime_value: float = Field(default=0.0, ge=0)


class CustomerUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=150)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(default=None, max_length=40)
    company: Optional[str] = Field(default=None, max_length=150)
    industry: Optional[str] = Field(default=None, max_length=100)
    classification: Optional[str] = None
    status: Optional[str] = None
    source: Optional[str] = None
    address: Optional[str] = None
    website: Optional[str] = None
    tags: Optional[List[str]] = None
    notes: Optional[str] = None
    lifetime_value: Optional[float] = Field(default=None, ge=0)
