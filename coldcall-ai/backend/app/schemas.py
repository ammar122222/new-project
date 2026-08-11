from datetime import datetime
from typing import Optional, List, Dict, Any

from pydantic import BaseModel, ConfigDict


class UserCreate(BaseModel):
    email: str
    password: str


class UserOut(BaseModel):
    id: int
    email: str
    is_admin: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class CampaignCreate(BaseModel):
    name: str
    persona: Optional[str] = "AI Sales Agent"
    objective: Optional[str] = "Qualify the prospect and book a meeting."
    greeting: Optional[str] = "Hi, this is an AI assistant. Is now a quick minute?"
    compliance_message: Optional[str] = "This call may be recorded and may use AI."


class CampaignUpdate(BaseModel):
    name: Optional[str] = None
    persona: Optional[str] = None
    objective: Optional[str] = None
    greeting: Optional[str] = None
    compliance_message: Optional[str] = None


class CampaignOut(BaseModel):
    id: int
    name: str
    persona: Optional[str]
    objective: Optional[str]
    greeting: Optional[str]
    compliance_message: Optional[str]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ContactCreate(BaseModel):
    name: str
    phone: str
    consent: bool = False
    notes: Optional[str] = ""


class ContactOut(BaseModel):
    id: int
    campaign_id: int
    name: str
    phone: str
    consent: bool
    dnc: bool
    notes: Optional[str]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ConsentBody(BaseModel):
    consent: bool


class DncBody(BaseModel):
    dnc: bool


class CallStart(BaseModel):
    campaign_id: int
    contact_id: int
    direction: str = "outbound"


class CallOut(BaseModel):
    id: int
    campaign_id: int
    contact_id: int
    direction: str
    status: str
    outcome: Optional[str]
    started_at: datetime
    ended_at: Optional[datetime]
    duration: Optional[int]
    vicidial_call_id: Optional[str]

    model_config = ConfigDict(from_attributes=True)


class CallMessageOut(BaseModel):
    id: int
    call_id: int
    role: str
    content: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class LogOut(BaseModel):
    id: int
    created_at: datetime
    level: str
    source: str
    message: str
    meta: Optional[Dict[str, Any]] = {}

    model_config = ConfigDict(from_attributes=True)


class HealthOut(BaseModel):
    status: str
    model: str
    latency_ms: Optional[int] = None
    details: Optional[str] = None
