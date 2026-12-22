const BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

function getToken() {
  return localStorage.getItem("token");
}

async function request(path, { method = "GET", body } = {}) {
  const headers = { "Content-Type": "application/json" };
  const token = getToken();
  if (token) headers["Authorization"] = `Bearer ${token}`;

  const res = await fetch(`${BASE_URL}${path}`, {
    method,
    headers,
    body: body ? JSON.stringify(body) : undefined,
  });

  if (res.status === 401) {
    localStorage.removeItem("token");
    window.location.href = "/login";
    throw new Error("Session expired");
  }

  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.detail || `Request failed (${res.status})`);
  }
  return data;
}

export const api = {
  login: (username, password) =>
    request("/api/auth/login", { method: "POST", body: { username, password } }),
  me: () => request("/api/me"),
  getClients: () => request("/api/clients"),
  createClient: (name) => request("/api/clients", { method: "POST", body: { name } }),
  getClient: (id) => request(`/api/clients/${id}`),
  addDocumentType: (clientId, doc_type) =>
    request(`/api/clients/${clientId}/documents`, { method: "POST", body: { doc_type } }),
  getDocument: (id) => request(`/api/documents/${id}`),
  uploadDocument: (id, filename) =>
    request(`/api/documents/${id}/upload`, { method: "POST", body: { filename } }),
  startReview: (id) => request(`/api/documents/${id}/start-review`, { method: "POST", body: {} }),
  approveDocument: (id, comment) =>
    request(`/api/documents/${id}/approve`, { method: "POST", body: { comment } }),
  requestCorrection: (id, comment) =>
    request(`/api/documents/${id}/request-correction`, { method: "POST", body: { comment } }),
};
