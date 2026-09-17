import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "./AuthContext";

export default function Layout({ children }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  function handleLogout() {
    logout();
    navigate("/login");
  }

  return (
    <div className="app-shell">
      <header className="top-bar">
        <Link to="/" className="brand">OBLIQ-in Audit</Link>
        {user && (
          <div className="user-badge">
            <span className="firm-pill">{user.firm_name}</span>
            <span>{user.full_name}</span>
            <span className="role-pill">{user.role}</span>
            <button className="link-btn" onClick={handleLogout}>Log out</button>
          </div>
        )}
      </header>
      <main className="content">{children}</main>
    </div>
  );
}
