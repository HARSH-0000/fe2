import datetime as dt
from typing import Optional, List

from pydantic import BaseModel, ConfigDict

from .models import Role, DocumentStatus


# ---- Auth ----

class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: Role
    full_name: str
    firm_name: str


# ---- Users ----

class MeResponse(BaseModel):
    id: int
    username: str
    full_name: str
    role: Role
    firm_id: int
    firm_name: str


# ---- Clients ----

class ClientCreate(BaseModel):
    name: str


class ClientOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    created_at: dt.datetime


class ClientDetailOut(ClientOut):
    documents: List["DocumentOut"] = []


# ---- Documents ----

class DocumentCreate(BaseModel):
    doc_type: str


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    client_id: int
    doc_type: str
    status: DocumentStatus
    filename: Optional[str] = None
    uploaded_at: Optional[dt.datetime] = None
    review_comment: Optional[str] = None


class DocumentUpload(BaseModel):
    filename: str


class ReviewDecision(BaseModel):
    comment: Optional[str] = None


class AuditEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    actor_name: str
    action: str
    comment: Optional[str] = None
    created_at: dt.datetime


class DocumentDetailOut(DocumentOut):
    client_name: str
    uploaded_by_name: Optional[str] = None
    history: List[AuditEventOut] = []


ClientDetailOut.model_rebuild()
