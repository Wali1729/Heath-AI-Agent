import React, { createContext, useContext, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import { api } from "../api/client";

type User = {
  id: string;
  email: string;
  name?: string | null;
};

type AuthContextValue = {
  user: User | null;
  login: (email: string, password: string) => Promise<void>;
  signup: (name: string, email: string, password: string) => Promise<void>;
  logout: () => void;
};

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

type Props = {
  children: React.ReactNode;
};

export function AuthProvider({ children }: Props) {
  const [user, setUser] = useState<User | null>(null);
  const navigate = useNavigate();

  useEffect(() => {
    const token = localStorage.getItem("hia_token");
    if (!token) return;

    api
      .get<User>("/auth/me")
      .then((res) => setUser(res.data))
      .catch(() => {
        localStorage.removeItem("hia_token");
      });
  }, []);

  const login = async (email: string, password: string) => {
    const params = new URLSearchParams();
    params.append("username", email);
    params.append("password", password);

    const res = await api.post<{ access_token: string }>("/auth/login", params, {
      headers: { "Content-Type": "application/x-www-form-urlencoded" }
    });

    localStorage.setItem("hia_token", res.data.access_token);
    const me = await api.get<User>("/auth/me");
    setUser(me.data);
    navigate("/", { replace: true });
  };

  const signup = async (name: string, email: string, password: string) => {
    await api.post<User>("/auth/signup", { name, email, password });
    await login(email, password);
  };

  const logout = () => {
    localStorage.removeItem("hia_token");
    setUser(null);
    navigate("/login", { replace: true });
  };

  const value: AuthContextValue = { user, login, signup, logout };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used within AuthProvider");
  }
  return ctx;
}

