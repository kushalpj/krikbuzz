// One Axios instance for every request. It adds the login token automatically.
import axios from "axios";

export const API_URL = import.meta.env.VITE_API_URL ?? (import.meta.env.DEV ? "http://localhost:8000" : "");
export const api = axios.create({ baseURL: `${API_URL}/api`, timeout: 15000 });

export const tokens = {
  get: () => JSON.parse(localStorage.getItem("kb_tokens") || "null"),
  set: (value) => localStorage.setItem("kb_tokens", JSON.stringify(value)),
  clear: () => localStorage.removeItem("kb_tokens"),
};

api.interceptors.request.use((config) => {
  const saved = tokens.get();
  if (saved && !config.url.startsWith("/auth/")) {
    config.headers.Authorization = `Bearer ${saved.access}`;
  }
  if (saved && config.url === "/auth/me") {
    config.headers.Authorization = `Bearer ${saved.access}`;
  }
  return config;
});

// If the access token has expired, get a new one once and repeat the request.
api.interceptors.response.use(undefined, async (error) => {
  const request = error.config;
  const saved = tokens.get();
  if (error.response?.status === 401 && saved && !request.retried && request.url !== "/auth/refresh") {
    request.retried = true;
    try {
      const { data } = await api.post("/auth/refresh", { refresh: saved.refresh });
      tokens.set({ ...saved, access: data.access });
      return api(request);
    } catch {
      tokens.clear();
      window.location.assign("/login");
    }
  }
  return Promise.reject(error);
});

// Turn any server error into one readable sentence.
export function errorText(error) {
  const data = error.response?.data;
  if (!data) return "Cannot reach the server. Is the backend running?";
  if (data.detail) return data.detail;
  return Object.entries(data)
    .map(([field, messages]) => `${field}: ${[].concat(messages).join(" ")}`)
    .join(" ");
}
