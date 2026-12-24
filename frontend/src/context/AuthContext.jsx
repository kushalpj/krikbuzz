// Remembers who is logged in.
import { createContext, useContext, useEffect, useState } from "react";
import { api, tokens } from "../api/client.js";

const AuthContext = createContext(null);
export const useAuth = () => useContext(AuthContext);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(Boolean(tokens.get()));

  useEffect(() => {
    if (!tokens.get()) return;
    api
      .get("/auth/me")
      .then(({ data }) => setUser(data))
      .catch(() => tokens.clear())
      .finally(() => setLoading(false));
  }, []);

  async function signIn(path, form) {
    const { data } = await api.post(path, form);
    tokens.set({ access: data.access, refresh: data.refresh });
    setUser(data.user);
  }

  async function logout() {
    const saved = tokens.get();
    tokens.clear();
    setUser(null);
    if (saved) await api.post("/auth/logout", { refresh: saved.refresh }).catch(() => {});
  }

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        login: (form) => signIn("/auth/login", form),
        signup: (form) => signIn("/auth/signup", form),
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}
