import axios from "axios";

const apiBase =
  (import.meta.env.VITE_API_BASE || "").replace(/\/$/, "") || "";
const baseURL = apiBase ? `${apiBase}/api/v1` : "/api/v1";

const client = axios.create({
  baseURL,
  timeout: 60000,
});

client.interceptors.request.use((config) => {
  const token = localStorage.getItem("admin_token");
  if (token) {
    config.headers = config.headers ?? {};
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export default client;
