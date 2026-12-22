"""
Data model.

Every tenant-scoped table (User, Client, Document, AuditEvent) carries
a firm_id column. This is the backbone of the multi-tenancy story:
every query in crud.py filters on firm_id taken from the authenticated
user's JWT, never from anything the client sends in the URL/body. See
README.md -> "How tenant isolation actually works" for the full
explanation.
"""
import enum
import datetime as dt

from sqlalchemy import (
    Column, Integer, String, DateTime, ForeignKey, Enum, Text, UniqueConstraint
)
from sqlalchemy.orm import relationship

from .database import Base


class Role(str, enum.Enum):
    staff = "staff"
    reviewer = "reviewer"
    admin = "admin"  # optional partner/admin role, per spec


class DocumentStatus(str, enum.Enum):
    pending = "pending"
    uploaded = "uploaded"
    under_review = "under_review"
    approved = "approved"
    correction_required = "correction_required"


class Firm(Base):
    __tablename__ = "firms"

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False, unique=True)

    users = relationship("User", back_populates="firm")
    clients = relationship("Client", back_populates="firm")


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    firm_id = Column(Integer, ForeignKey("firms.id"), nullable=False, index=True)
    username = Column(String, nullable=False, index=True)
    full_name = Column(String, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(Enum(Role), nullable=False)

    firm = relationship("Firm", back_populates="users")

    # Usernames only need to be unique *within* a firm, not globally -
    # two different firms can both have a user called "admin".
    __table_args__ = (UniqueConstraint("firm_id", "username", name="uq_firm_username"),)


class Client(Base):
    __tablename__ = "clients"

    id = Column(Integer, primary_key=True)
    firm_id = Column(Integer, ForeignKey("firms.id"), nullable=False, index=True)
    name = Column(String, nullable=False)
    created_at = Column(DateTime, default=dt.datetime.utcnow)

    firm = relationship("Firm", back_populates="clients")
    documents = relationship("Document", back_populates="client", cascade="all, delete-orphan")


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True)
    firm_id = Column(Integer, ForeignKey("firms.id"), nullable=False, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)
    doc_type = Column(String, nullable=False)  # e.g. "Bank Statement"
    status = Column(Enum(DocumentStatus), nullable=False, default=DocumentStatus.pending)

    # Metadata-only "upload" per the task's scope (no real file storage).
    filename = Column(String, nullable=True)
    uploaded_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    uploaded_at = Column(DateTime, nullable=True)

    # Latest reviewer comment, shown on the document detail view.
    # The full history of every comment lives in AuditEvent - this is
    # just a convenience field for "what's the current note".
    review_comment = Column(Text, nullable=True)

    client = relationship("Client", back_populates="documents")
    events = relationship(
        "AuditEvent", back_populates="document",
        cascade="all, delete-orphan", order_by="AuditEvent.created_at",
    )


class AuditEvent(Base):
    """
    Append-only audit trail.

    No API route ever updates or deletes a row in this table - the only
    write path is AuditEvent(...) + db.add() inside crud.record_event(),
    called from within the same transaction as the state change it
    describes. There is deliberately no PUT/PATCH/DELETE route for
    audit events at all, so "not freely editable by normal users" is
    enforced by the API surface itself, not just by role checks.
    """
    __tablename__ = "audit_events"

    id = Column(Integer, primary_key=True)
    firm_id = Column(Integer, ForeignKey("firms.id"), nullable=False, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False, index=True)
    actor_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    actor_name = Column(String, nullable=False)  # denormalized snapshot at time of action
    action = Column(String, nullable=False)      # e.g. "uploaded", "approved"
    comment = Column(Text, nullable=True)
    created_at = Column(DateTime, default=dt.datetime.utcnow, index=True)

    document = relationship("Document", back_populates="events")
