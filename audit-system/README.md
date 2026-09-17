# OBLIQ-in — Mini Audit Document Review System

A small working prototype of one slice of a CA-firm audit workflow:
Client → Documents → Review → Approve/Request Correction → Audit History with basic role separation and firm-level (tenant) data isolation.

This is an evaluation prototype, not a production system. Scope was kept
deliberately small — see "What I did not build" below.



## Stack

Backend: Python, FastAPI, SQLAlchemy, SQLite, JWT auth (python-jose), bcrypt (passlib)
Frontend: React (Vite), react-router-dom, plain fetch

### Backend
```bash
cd backend
python3 -m venv venv && source venv/bin/activate  
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
On first run this creates `audit_system.db` (SQLite) and seeds two demo firms
(see below). Interactive API docs: http://localhost:8000/docs

### Frontend
```bash
cd frontend
npm install
npm run dev
```
Open http://localhost:5173. The frontend expects the backend at
`http://localhost:8000` (configurable via `frontend/.env` → `VITE_API_URL`).

### Demo accounts
All passwords: `password123`

| Firm | Username | Role |
|---|---|---|
| ABC & Co. (Firm A) | `rohit` | staff |
| ABC & Co. (Firm A) | `aman` | reviewer |
| XYZ & Co. (Firm B) | `priya` | staff |
| XYZ & Co. (Firm B) | `vikram` | reviewer |

Firm A's demo client (ABC Traders Pvt. Ltd.) already has one document
(Bank Statement) walked through a full upload → review → correction → re-upload → approve cycle, so the audit history has something real to look at immediately after logging in.

### Document status model
`pending → uploaded → under_review → approved`, with a side branch
`under_review → correction_required → uploaded` (back into the review queue).
A correction request always requires a comment; the document cannot move to
`correction_required` without one.

### Roles
- **Staff:** upload documents, view status, respond to correction requests.
- **Reviewer:** everything staff can do to a document except upload is gated separately — reviewers can start review, approve, and request
  correction, and can also create clients/document types.
- **Admin** exists as an optional third role (per the spec) with the same
  permissions as reviewer; no separate admin-only functionality was added
  since the spec didn't need it and adding one would be scope creep.

Roles are enforced **server-side** via a FastAPI dependency
(`auth.require_role(...)`) on each route — not just hidden in the UI. The
frontend also hides buttons a role can't use, but that's a UX nicety, not
the security boundary; hitting the API directly as a staff user with a
reviewer-only action returns `403`.

### How tenant (firm) isolation actually works
This was called out as the key thing being evaluated, so to be explicit
about the mechanism rather than just asserting it works:

1. Every tenant-scoped table (`users`, `clients`, `documents`, `audit_events`)
   has a `firm_id` column.
2. `firm_id` is embedded in the JWT at login time, read from the
   authenticated `User` row in the database — **the client never gets to
   send or choose its own `firm_id`**. There's no `firm_id` field anywhere
   in a request body or query parameter.
3. Every single read/write function in `crud.py` takes `firm_id` as a
   required argument and filters on it
   (`WHERE clients.firm_id = :firm_id AND clients.id = :id`, etc.).
   There is no code path — no route, no helper — that queries
   `Client`/`Document`/`AuditEvent` without that filter.
4. When a lookup by id doesn't match the caller's `firm_id`, the API
   returns **404**, not 403. A 403 would confirm to an attacker that the
   row exists in *someone else's* firm; 404 gives no information about
   whether the id is valid, someone else's, or simply wrong.

I verified this manually: logging in as `rohit` (Firm A) and requesting
`GET /api/clients/2` (Firm B's client) returns `404 Not Found`, even though
the row genuinely exists in the database — Firm A's token simply never
produces a query that could return it.

This is also the answer to "authentication ≠ authorization, hiding a
button ≠ security": authentication (JWT) proves *who* you are; the
firm-scoped queries in `crud.py` are the *authorization* layer that decides
*what rows* that identity is allowed to touch, completely independent of
what the frontend chooses to render.



## What would I improve if I had one more week?

The single highest-value improvement would be real, secured file storage
instead of filename-only metadata. Right now "upload" is a stand-in a
genuine audit tool is worthless if the underlying PDF isn't actually kept
and retrievable
download URLs (so files aren't served through the app server or made
public), and a virus/malformed-file scan on upload, since these are
uncontrolled documents from clients.
Close behind that: production-grade auth. The current JWT setup uses a
hardcoded secret and long-lived tokens with no refresh flow — fine for a
prototype, not fine for firms handling client financial data. I'd move the
secret to environment/secrets-manager config, add short-lived access
tokens with refresh tokens, and add rate-limiting on `/auth/login` to
resist credential-stuffing.

