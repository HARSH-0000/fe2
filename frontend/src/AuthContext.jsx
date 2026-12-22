import { createContext, useContext, useState, useCallback } from "react";
import { api } from "./api/client";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    const raw = localStorage.getItem("user");
    return raw ? JSON.parse(raw) : null;
  });

  const login = useCallback(async (username, password) => {
    const res = await api.login(username, password);
    localStorage.setItem("token", res.access_token);
    const info = {
      role: res.role,
      full_name: res.full_name,
      firm_name: res.firm_name,
    };
    localStorage.setItem("user", JSON.stringify(info));
    setUser(info);
    return info;
  }, []);

  const logout = useCallback(() => {
    localStorage.removeItem("token");
    localStorage.removeItem("user");
    setUser(null);
  }, []);

  return (
    <AuthContext.Provider value={{ user, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
