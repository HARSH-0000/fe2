"""
Seeds two separate firms with their own users/clients/documents, so
that tenant isolation is visible the moment you log in - not something
you have to set up yourself first.

Login as rohit / aman (Firm A) vs priya / vikram (Firm B) and note that
neither can ever see the other firm's client list, even though both
are hitting the same API with a valid token.
"""
from sqlalchemy.orm import Session

from .database import SessionLocal
from . import models, auth, crud


DEMO_PASSWORD = "password123"


def run_seed():
    db: Session = SessionLocal()
    try:
        if db.query(models.Firm).count() > 0:
            return  # already seeded

        # ---- Firm A: ABC & Co. ----
        firm_a = models.Firm(name="ABC & Co.")
        db.add(firm_a)
        db.flush()

        rohit = models.User(
            firm_id=firm_a.id, username="rohit", full_name="Rohit Sharma",
            hashed_password=auth.hash_password(DEMO_PASSWORD), role=models.Role.staff,
        )
        aman = models.User(
            firm_id=firm_a.id, username="aman", full_name="Aman Gupta",
            hashed_password=auth.hash_password(DEMO_PASSWORD), role=models.Role.reviewer,
        )
        db.add_all([rohit, aman])
        db.flush()

        client_abc = models.Client(firm_id=firm_a.id, name="ABC Traders Pvt. Ltd.")
        db.add(client_abc)
        db.flush()

        for doc_type in ["Bank Statement", "Sales Register", "Purchase Register", "GST Return", "Expense Summary"]:
            db.add(models.Document(
                firm_id=firm_a.id, client_id=client_abc.id, doc_type=doc_type,
                status=models.DocumentStatus.pending,
            ))

        # ---- Firm B: XYZ & Co. ----
        firm_b = models.Firm(name="XYZ & Co.")
        db.add(firm_b)
        db.flush()

        priya = models.User(
            firm_id=firm_b.id, username="priya", full_name="Priya Nair",
            hashed_password=auth.hash_password(DEMO_PASSWORD), role=models.Role.staff,
        )
        vikram = models.User(
            firm_id=firm_b.id, username="vikram", full_name="Vikram Rao",
            hashed_password=auth.hash_password(DEMO_PASSWORD), role=models.Role.reviewer,
        )
        db.add_all([priya, vikram])
        db.flush()

        client_xyz = models.Client(firm_id=firm_b.id, name="XYZ Retail Ltd.")
        db.add(client_xyz)
        db.flush()

        for doc_type in ["Bank Statement", "Sales Register", "GST Return"]:
            db.add(models.Document(
                firm_id=firm_b.id, client_id=client_xyz.id, doc_type=doc_type,
                status=models.DocumentStatus.pending,
            ))

        db.commit()

        # Walk one document in Firm A through the full lifecycle so the
        # audit history has something realistic to show immediately.
        bank_stmt = (
            db.query(models.Document)
            .filter(models.Document.client_id == client_abc.id, models.Document.doc_type == "Bank Statement")
            .first()
        )
        crud.upload_document(db, bank_stmt, actor=rohit, filename="Bank_Statement.pdf")
        crud.start_review(db, bank_stmt, actor=aman)
        crud.request_correction(db, bank_stmt, actor=aman, comment="Page 3 is missing. Please upload the complete bank statement.")
        crud.upload_document(db, bank_stmt, actor=rohit, filename="Bank_Statement_v2.pdf")
        crud.start_review(db, bank_stmt, actor=aman)
        crud.approve_document(db, bank_stmt, actor=aman, comment=None)

    finally:
        db.close()
