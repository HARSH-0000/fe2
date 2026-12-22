import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { api } from "../api/client";
import { useAuth } from "../AuthContext";
import StatusBadge from "../StatusBadge";

export default function DocumentDetail() {
  const { documentId } = useParams();
  const { user } = useAuth();
  const [doc, setDoc] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [filename, setFilename] = useState("");
  const [correctionComment, setCorrectionComment] = useState("");
  const [showCorrectionForm, setShowCorrectionForm] = useState(false);

  const isReviewer = user?.role === "reviewer" || user?.role === "admin";

  async function load() {
    try {
      setDoc(await api.getDocument(documentId));
    } catch (err) {
      setError(err.message);
    }
  }

  useEffect(() => { load(); }, [documentId]);

  async function runAction(fn) {
    setError("");
    setBusy(true);
    try {
      await fn();
      await load();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function handleUpload(e) {
    e.preventDefault();
    if (!filename.trim()) return;
    await runAction(() => api.uploadDocument(documentId, filename.trim()));
    setFilename("");
  }

  async function handleStartReview() {
    await runAction(() => api.startReview(documentId));
  }

  async function handleApprove() {
    await runAction(() => api.approveDocument(documentId, null));
  }

  async function handleRequestCorrection(e) {
    e.preventDefault();
    if (!correctionComment.trim()) {
      setError("A reason is required to request a correction.");
      return;
    }
    await runAction(() => api.requestCorrection(documentId, correctionComment.trim()));
    setCorrectionComment("");
    setShowCorrectionForm(false);
  }

  if (!doc && !error) return <p>Loading…</p>;
  if (!doc) return <div className="error-box">{error}</div>;

  const canUpload = doc.status === "pending" || doc.status === "correction_required";
  const canReviewerAct = isReviewer && (doc.status === "uploaded" || doc.status === "under_review");

  return (
    <div>
      <Link to={`/clients/${doc.client_id}`} className="back-link">← {doc.client_name}</Link>

      <div className="page-header">
        <h2>{doc.doc_type}</h2>
        <StatusBadge status={doc.status} />
      </div>

      {error && <div className="error-box">{error}</div>}

      <div className="card detail-card">
        <dl className="detail-grid">
          <dt>Client</dt><dd>{doc.client_name}</dd>
          <dt>Uploaded by</dt><dd>{doc.uploaded_by_name || "—"}</dd>
          <dt>Upload date/time</dt><dd>{doc.uploaded_at ? new Date(doc.uploaded_at).toLocaleString() : "—"}</dd>
          <dt>File</dt><dd>{doc.filename || "—"}</dd>
          <dt>Review comment</dt><dd>{doc.review_comment || "—"}</dd>
        </dl>
      </div>

      {canUpload && (
        <div className="card action-card">
          <h4>{doc.status === "correction_required" ? "Upload corrected document" : "Upload document"}</h4>
          <form onSubmit={handleUpload} className="inline-form">
            <input
              placeholder="Filename (e.g. Bank_Statement.pdf)"
              value={filename}
              onChange={(e) => setFilename(e.target.value)}
            />
            <button type="submit" disabled={busy}>Upload</button>
          </form>
          <p className="muted small">This prototype records the filename and who/when uploaded it — it does not store actual file bytes (out of scope for this evaluation task).</p>
        </div>
      )}

      {isReviewer && doc.status === "uploaded" && (
        <div className="card action-card">
          <button onClick={handleStartReview} disabled={busy}>Start review</button>
        </div>
      )}

      {canReviewerAct && (
        <div className="card action-card">
          <h4>Review decision</h4>
          <div className="button-row">
            <button className="approve-btn" onClick={handleApprove} disabled={busy}>Approve</button>
            <button className="reject-btn" onClick={() => setShowCorrectionForm((v) => !v)} disabled={busy}>
              Request correction
            </button>
          </div>
          {showCorrectionForm && (
            <form onSubmit={handleRequestCorrection} className="stacked-form">
              <textarea
                placeholder='Reason, e.g. "Page 3 is missing. Please upload the complete bank statement."'
                value={correctionComment}
                onChange={(e) => setCorrectionComment(e.target.value)}
                rows={3}
              />
              <button type="submit" disabled={busy}>Submit correction request</button>
            </form>
          )}
        </div>
      )}

      <h3>Audit history</h3>
      <ul className="timeline">
        {doc.history.map((ev) => (
          <li key={ev.id}>
            <div className="timeline-time">{new Date(ev.created_at).toLocaleString()}</div>
            <div className="timeline-body">
              <strong>{ev.actor_name}</strong> {ev.action}
              {ev.comment && <div className="timeline-comment">"{ev.comment}"</div>}
            </div>
          </li>
        ))}
        {doc.history.length === 0 && <li className="muted">No actions recorded yet.</li>}
      </ul>
    </div>
  );
}
