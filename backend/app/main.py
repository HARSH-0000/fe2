from typing import List

from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from . import models, schemas, crud, auth
from .database import Base, engine, get_db
from .seed import run_seed

Base.metadata.create_all(bind=engine)
run_seed()  # idempotent - only inserts demo data if the DB is empty

app = FastAPI(title="OBLIQ-in Mini Audit Document Review System")

# Wide-open CORS is fine for a local evaluation prototype talking to a
# local Vite dev server; would be locked down to specific origins in
# any real deployment.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def doc_to_out(doc: models.Document) -> schemas.DocumentOut:
    return schemas.DocumentOut.model_validate(doc)


def doc_to_detail(db: Session, doc: models.Document) -> schemas.DocumentDetailOut:
    uploader = db.query(models.User).filter(models.User.id == doc.uploaded_by_id).first()
    return schemas.DocumentDetailOut(
        id=doc.id, client_id=doc.client_id, doc_type=doc.doc_type, status=doc.status,
        filename=doc.filename, uploaded_at=doc.uploaded_at, review_comment=doc.review_comment,
        client_name=doc.client.name,
        uploaded_by_name=uploader.full_name if uploader else None,
        history=[schemas.AuditEventOut.model_validate(e) for e in doc.events],
    )


# ---------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------

@app.post("/api/auth/login", response_model=schemas.TokenResponse)
def login(payload: schemas.LoginRequest, db: Session = Depends(get_db)):
    user = (
        db.query(models.User)
        .filter(models.User.username == payload.username)
        .first()
    )
    # Deliberately identical error for "no such user" and "wrong
    # password" - don't leak which one it was.
    if not user or not auth.verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password")

    token = auth.create_access_token(user_id=user.id, firm_id=user.firm_id, role=user.role.value)
    return schemas.TokenResponse(
        access_token=token, role=user.role, full_name=user.full_name, firm_name=user.firm.name,
    )


@app.get("/api/me", response_model=schemas.MeResponse)
def me(user: models.User = Depends(auth.get_current_user)):
    return schemas.MeResponse(
        id=user.id, username=user.username, full_name=user.full_name,
        role=user.role, firm_id=user.firm_id, firm_name=user.firm.name,
    )


# ---------------------------------------------------------------------
# Clients
# ---------------------------------------------------------------------

@app.get("/api/clients", response_model=List[schemas.ClientOut])
def get_clients(db: Session = Depends(get_db), user: models.User = Depends(auth.get_current_user)):
    # user.firm_id comes from the verified JWT, never from the request -
    # this is what makes cross-firm access structurally impossible here.
    return crud.list_clients(db, firm_id=user.firm_id)


@app.post("/api/clients", response_model=schemas.ClientOut, status_code=201)
def create_client(
    payload: schemas.ClientCreate, db: Session = Depends(get_db),
    user: models.User = Depends(auth.require_role(models.Role.reviewer, models.Role.admin)),
):
    return crud.create_client(db, firm_id=user.firm_id, name=payload.name)


@app.get("/api/clients/{client_id}", response_model=schemas.ClientDetailOut)
def get_client(
    client_id: int, db: Session = Depends(get_db), user: models.User = Depends(auth.get_current_user)
):
    client = crud.get_client_or_404(db, firm_id=user.firm_id, client_id=client_id)
    return schemas.ClientDetailOut(
        id=client.id, name=client.name, created_at=client.created_at,
        documents=[doc_to_out(d) for d in client.documents],
    )


@app.post("/api/clients/{client_id}/documents", response_model=schemas.DocumentOut, status_code=201)
def add_document_type(
    client_id: int, payload: schemas.DocumentCreate, db: Session = Depends(get_db),
    user: models.User = Depends(auth.require_role(models.Role.reviewer, models.Role.admin)),
):
    crud.get_client_or_404(db, firm_id=user.firm_id, client_id=client_id)  # 404s if cross-firm
    return crud.create_document(db, firm_id=user.firm_id, client_id=client_id, doc_type=payload.doc_type)


# ---------------------------------------------------------------------
# Documents / review workflow
# ---------------------------------------------------------------------

@app.get("/api/documents/{document_id}", response_model=schemas.DocumentDetailOut)
def get_document(
    document_id: int, db: Session = Depends(get_db), user: models.User = Depends(auth.get_current_user)
):
    doc = crud.get_document_or_404(db, firm_id=user.firm_id, document_id=document_id)
    return doc_to_detail(db, doc)


@app.post("/api/documents/{document_id}/upload", response_model=schemas.DocumentDetailOut)
def upload_document(
    document_id: int, payload: schemas.DocumentUpload, db: Session = Depends(get_db),
    # Staff, reviewers, or admins may all upload (a reviewer covering
    # for a colleague shouldn't be blocked) - approval/correction is
    # where the role split actually matters.
    user: models.User = Depends(auth.get_current_user),
):
    doc = crud.get_document_or_404(db, firm_id=user.firm_id, document_id=document_id)
    doc = crud.upload_document(db, doc, actor=user, filename=payload.filename)
    return doc_to_detail(db, doc)


@app.post("/api/documents/{document_id}/start-review", response_model=schemas.DocumentDetailOut)
def start_review(
    document_id: int, db: Session = Depends(get_db),
    user: models.User = Depends(auth.require_role(models.Role.reviewer, models.Role.admin)),
):
    doc = crud.get_document_or_404(db, firm_id=user.firm_id, document_id=document_id)
    doc = crud.start_review(db, doc, actor=user)
    return doc_to_detail(db, doc)


@app.post("/api/documents/{document_id}/approve", response_model=schemas.DocumentDetailOut)
def approve(
    document_id: int, payload: schemas.ReviewDecision, db: Session = Depends(get_db),
    user: models.User = Depends(auth.require_role(models.Role.reviewer, models.Role.admin)),
):
    doc = crud.get_document_or_404(db, firm_id=user.firm_id, document_id=document_id)
    doc = crud.approve_document(db, doc, actor=user, comment=payload.comment)
    return doc_to_detail(db, doc)


@app.post("/api/documents/{document_id}/request-correction", response_model=schemas.DocumentDetailOut)
def request_correction(
    document_id: int, payload: schemas.ReviewDecision, db: Session = Depends(get_db),
    user: models.User = Depends(auth.require_role(models.Role.reviewer, models.Role.admin)),
):
    doc = crud.get_document_or_404(db, firm_id=user.firm_id, document_id=document_id)
    doc = crud.request_correction(db, doc, actor=user, comment=payload.comment)
    return doc_to_detail(db, doc)


@app.get("/api/documents/{document_id}/history", response_model=List[schemas.AuditEventOut])
def get_history(
    document_id: int, db: Session = Depends(get_db), user: models.User = Depends(auth.get_current_user)
):
    doc = crud.get_document_or_404(db, firm_id=user.firm_id, document_id=document_id)
    return [schemas.AuditEventOut.model_validate(e) for e in doc.events]


@app.get("/api/health")
def health():
    return {"status": "ok"}
