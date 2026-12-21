from typing import Optional
from pydantic import BaseModel, Field


class TaskCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    priority: str = Field(default="Medium")  # Low, Medium, High, Urgent
    status: str = Field(default="Pending")  # Pending, In Progress, Completed, Cancelled
    category: str = Field(default="Follow-up")
    due_date: Optional[str] = None
    assigned_to: Optional[str] = None
    related_type: Optional[str] = None  # customer, lead, deal
    related_id: Optional[str] = None
    is_recurring: bool = False
    recurrence_interval: Optional[str] = None  # daily, weekly, monthly


class TaskUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = None
    priority: Optional[str] = None
    status: Optional[str] = None
    category: Optional[str] = None
    due_date: Optional[str] = None
    assigned_to: Optional[str] = None
    related_type: Optional[str] = None
    related_id: Optional[str] = None
    is_recurring: Optional[bool] = None
    recurrence_interval: Optional[str] = None
