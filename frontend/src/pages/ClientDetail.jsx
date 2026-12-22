import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { api } from "../api/client";
import { useAuth } from "../AuthContext";
import StatusBadge from "../StatusBadge";

export default function ClientDetail() {
  const { clientId } = useParams();
  const { user } = useAuth();
  const [client, setClient] = useState(null);
  const [error, setError] = useState("");
  const [newDocType, setNewDocType] = useState("");
  const [adding, setAdding] = useState(false);

  const canManage = user?.role === "reviewer" || user?.role === "admin";

  async function load() {
    try {
      setClient(await api.getClient(clientId));
    } catch (err) {
      setError(err.message);
    }
  }

  useEffect(() => { load(); }, [clientId]);

  async function handleAddDoc(e) {
    e.preventDefault();
    if (!newDocType.trim()) return;
    setAdding(true);
    try {
      await api.addDocumentType(clientId, newDocType.trim());
      setNewDocType("");
      await load();
    } catch (err) {
      setError(err.message);
    } finally {
      setAdding(false);
    }
  }

  if (error) return <div className="error-box">{error}</div>;
  if (!client) return <p>Loading…</p>;

  return (
    <div>
      <Link to="/" className="back-link">← All clients</Link>
      <div className="page-header">
        <h2>{client.name}</h2>
      </div>

      {canManage && (
        <form onSubmit={handleAddDoc} className="inline-form">
          <input
            placeholder="Required document name (e.g. TDS Return)"
            value={newDocType}
            onChange={(e) => setNewDocType(e.target.value)}
          />
          <button type="submit" disabled={adding}>Add required document</button>
        </form>
      )}

      <table className="doc-table">
        <thead>
          <tr>
            <th>Document</th>
            <th>Status</th>
            <th>File</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          {client.documents.map((d) => (
            <tr key={d.id}>
              <td>{d.doc_type}</td>
              <td><StatusBadge status={d.status} /></td>
              <td className="muted">{d.filename || "—"}</td>
              <td>
                <Link to={`/documents/${d.id}`} className="link-btn">Open →</Link>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
