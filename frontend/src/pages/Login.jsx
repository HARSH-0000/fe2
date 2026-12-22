import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../AuthContext";

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await login(username, password);
      navigate("/");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  function quickFill(u) {
    setUsername(u);
    setPassword("password123");
  }

  return (
    <div className="centered-page">
      <div className="card login-card">
        <h1>OBLIQ-in</h1>
        <p className="subtitle">Mini Audit Document Review System</p>

        <form onSubmit={handleSubmit}>
          <label>Username</label>
          <input value={username} onChange={(e) => setUsername(e.target.value)} autoFocus />

          <label>Password</label>
          <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} />

          {error && <div className="error-box">{error}</div>}

          <button type="submit" disabled={loading}>
            {loading ? "Signing in…" : "Sign in"}
          </button>
        </form>

        <div className="demo-accounts">
          <p>Demo accounts (password: <code>password123</code>) — two separate firms, to demonstrate tenant isolation:</p>
          <div className="firm-block">
            <strong>Firm A — ABC &amp; Co.</strong>
            <button className="link-btn" onClick={() => quickFill("rohit")}>rohit (staff)</button>
            <button className="link-btn" onClick={() => quickFill("aman")}>aman (reviewer)</button>
          </div>
          <div className="firm-block">
            <strong>Firm B — XYZ &amp; Co.</strong>
            <button className="link-btn" onClick={() => quickFill("priya")}>priya (staff)</button>
            <button className="link-btn" onClick={() => quickFill("vikram")}>vikram (reviewer)</button>
          </div>
        </div>
      </div>
    </div>
  );
}
