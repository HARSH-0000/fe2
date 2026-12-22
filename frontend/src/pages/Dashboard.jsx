import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import { useAuth } from "../AuthContext";

export default function Dashboard() {
  const { user } = useAuth();
  const [clients, setClients] = useState(null);
  const [error, setError] = useState("");
  const [newName, setNewName] = useState("");
  const [creating, setCreating] = useState(false);

  const canCreateClient = user?.role === "reviewer" || user?.role === "admin";

  async function load() {
    try {
      setClients(await api.getClients());
    } catch (err) {
      setError(err.message);
    }
  }

  useEffect(() => { load(); }, []);

  async function handleCreate(e) {
    e.preventDefault();
    if (!newName.trim()) return;
    setCreating(true);
    try {
      await api.createClient(newName.trim());
      setNewName("");
      await load();
    } catch (err) {
      setError(err.message);
    } finally {
      setCreating(false);
    }
  }

  return (
    <div>
      <div className="page-header">
        <h2>Clients</h2>
      </div>

      {error && <div className="error-box">{error}</div>}

      {canCreateClient && (
        <form onSubmit={handleCreate} className="inline-form">
          <input
            placeholder="New client name (e.g. ABC Traders Pvt. Ltd.)"
            value={newName}
            onChange={(e) => setNewName(e.target.value)}
          />
          <button type="submit" disabled={creating}>Add client</button>
        </form>
      )}

      {clients === null ? (
        <p>Loading…</p>
      ) : clients.length === 0 ? (
        <p className="muted">No clients yet for {user?.firm_name}.</p>
      ) : (
        <div className="card-grid">
          {clients.map((c) => (
            <Link to={`/clients/${c.id}`} key={c.id} className="card client-card">
              <h3>{c.name}</h3>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
