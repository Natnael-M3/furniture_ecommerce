import axios from "axios";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "/api",
});

const PUBLIC_AUTH_PATHS = ["/auth/login/", "/auth/register/", "/auth/refresh/"];

api.interceptors.request.use((config) => {
  const url = config.url || "";
  const isPublicAuth = PUBLIC_AUTH_PATHS.some((path) => url.includes(path));
  if (!isPublicAuth) {
    const token = localStorage.getItem("access_token");
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const url = error.config?.url || "";
    const isPublicAuth = PUBLIC_AUTH_PATHS.some((path) => url.includes(path));
    if (error.response?.status === 401 && !isPublicAuth) {
      localStorage.removeItem("access_token");
      localStorage.removeItem("refresh_token");
    }
    return Promise.reject(error);
  }
);

export function resolveMediaUrl(url) {
  if (!url) return "";
  const raw = String(url).trim();
  if (!raw) return "";

  const apiBase = import.meta.env.VITE_API_BASE_URL || "/api";
  const backendOrigin = apiBase.startsWith("http")
    ? apiBase.replace(/\/api\/?$/, "").replace(/\/$/, "")
    : "";

  if (/^https?:\/\//i.test(raw)) {
    if (
      typeof window !== "undefined" &&
      window.location.protocol === "https:" &&
      raw.startsWith("http://") &&
      !/^http:\/\/(localhost|127\.0\.0\.1)(:|\/|$)/i.test(raw)
    ) {
      return `https://${raw.slice(7)}`;
    }
    return raw;
  }

  const normalizedPath = raw.startsWith("/") ? raw : `/${raw}`;
  return backendOrigin ? `${backendOrigin}${normalizedPath}` : normalizedPath;
}

export function formatETB(value) {
  const num = Number(value || 0);
  return `${num.toLocaleString("en-ET", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })} ETB`;
}

export default api;
