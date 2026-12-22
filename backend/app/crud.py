"""
Every function here that reads or writes Client/Document/AuditEvent
rows takes the current firm_id and filters on it. This is the single
enforcement point for tenant isolation: as long as every route calls
through these functions (and never runs a raw query against models.Client
/ models.Document directly), a user from Firm A structurally cannot
reach Firm B's rows - not because a button is hidden, but because the
row is never selected out of the database in the first place.

Where a lookup by id fails the firm_id filter, we raise 404 (not 403).
Returning 403 would confirm to an attacker that the row *exists* in
another firm; 404 reveals nothing about whether the id is valid,
someone else's, or simply wrong.
"""
import datetime as dt
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from . import models


def record_event(
    db: Session, *, firm_id: int, document_id: int, actor: models.User,
    action: str, comment: Optional[str] = None,
) -> models.AuditEvent:
    event = models.AuditEvent(
        firm_id=firm_id,
        document_id=document_id,
        actor_id=actor.id,
        actor_name=actor.full_name,
        action=action,
        comment=comment,
        created_at=dt.datetime.utcnow(),
    )
    db.add(event)
    return event


# ---- Clients (firm-scoped) ----

def list_clients(db: Session, firm_id: int):
    return db.query(models.Client).filter(models.Client.firm_id == firm_id).all()


def create_client(db: Session, firm_id: int, name: str) -> models.Client:
    client = models.Client(firm_id=firm_id, name=name)
    db.add(client)
    db.commit()
    db.refresh(client)
    return client


def get_client_or_404(db: Session, firm_id: int, client_id: int) -> models.Client:
    client = (
        db.query(models.Client)
        .filter(models.Client.id == client_id, models.Client.firm_id == firm_id)
        .first()
    )
    if not client:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client not found")
    return client


# ---- Documents (firm-scoped) ----

def create_document(db: Session, firm_id: int, client_id: int, doc_type: str) -> models.Document:
    doc = models.Document(
        firm_id=firm_id, client_id=client_id, doc_type=doc_type,
        status=models.DocumentStatus.pending,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


def get_document_or_404(db: Session, firm_id: int, document_id: int) -> models.Document:
    doc = (
        db.query(models.Document)
        .filter(models.Document.id == document_id, models.Document.firm_id == firm_id)
        .first()
    )
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    return doc


def upload_document(db: Session, doc: models.Document, actor: models.User, filename: str):
    was_correction = doc.status == models.DocumentStatus.correction_required
    doc.filename = filename
    doc.uploaded_by_id = actor.id
    doc.uploaded_at = dt.datetime.utcnow()
    doc.status = models.DocumentStatus.uploaded
    doc.review_comment = None
    verb = "uploaded revised document" if was_correction else "uploaded"
    record_event(
        db, firm_id=doc.firm_id, document_id=doc.id, actor=actor,
        action=f"{verb} {filename}",
    )
    db.commit()
    db.refresh(doc)
    return doc


def start_review(db: Session, doc: models.Document, actor: models.User):
    if doc.status != models.DocumentStatus.uploaded:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only an uploaded document can enter review.",
        )
    doc.status = models.DocumentStatus.under_review
    record_event(
        db, firm_id=doc.firm_id, document_id=doc.id, actor=actor,
        action=f"started reviewing {doc.filename}",
    )
    db.commit()
    db.refresh(doc)
    return doc


def approve_document(db: Session, doc: models.Document, actor: models.User, comment: Optional[str]):
    if doc.status not in (models.DocumentStatus.under_review, models.DocumentStatus.uploaded):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Document must be uploaded or under review before it can be approved.",
        )
    doc.status = models.DocumentStatus.approved
    doc.review_comment = comment
    record_event(
        db, firm_id=doc.firm_id, document_id=doc.id, actor=actor,
        action=f"approved {doc.filename}", comment=comment,
    )
    db.commit()
    db.refresh(doc)
    return doc


def request_correction(db: Session, doc: models.Document, actor: models.User, comment: str):
    if not comment or not comment.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A reason is required when requesting a correction.",
        )
    if doc.status not in (models.DocumentStatus.under_review, models.DocumentStatus.uploaded):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Document must be uploaded or under review before requesting a correction.",
        )
    doc.status = models.DocumentStatus.correction_required
    doc.review_comment = comment
    record_event(
        db, firm_id=doc.firm_id, document_id=doc.id, actor=actor,
        action="requested correction", comment=comment,
    )
    db.commit()
    db.refresh(doc)
    return doc
