export const state = {
  access: localStorage.getItem("accessToken"),
  refresh: localStorage.getItem("refreshToken"),
  user: JSON.parse(localStorage.getItem("currentUser") || "null"),
};

export function isLoggedIn() {
  return Boolean(state.access && state.user);
}

export function setSession(payload) {
  if (payload.access) {
    state.access = payload.access;
    localStorage.setItem("accessToken", payload.access);
  }
  if (payload.refresh) {
    state.refresh = payload.refresh;
    localStorage.setItem("refreshToken", payload.refresh);
  }
  if (payload.user) {
    state.user = payload.user;
    localStorage.setItem("currentUser", JSON.stringify(payload.user));
  }
}

export function clearSession() {
  state.access = null;
  state.refresh = null;
  state.user = null;
  localStorage.removeItem("accessToken");
  localStorage.removeItem("refreshToken");
  localStorage.removeItem("currentUser");
}

export async function apiFetch(path, options = {}, retry = true) {
  const headers = new Headers(options.headers || {});
  if (state.access) headers.set("Authorization", `Bearer ${state.access}`);
  const isForm = options.body instanceof FormData;
  if (options.body && !isForm && !headers.has("Content-Type")) headers.set("Content-Type", "application/json");
  const response = await fetch(path, { ...options, headers });
  if (response.status === 401 && retry && state.refresh) {
    const refreshed = await refreshAccess();
    if (refreshed) return apiFetch(path, options, false);
  }
  const text = await response.text();
  const data = text ? JSON.parse(text) : {};
  if (!response.ok) throw Object.assign(new Error(data.detail || "Request failed."), { status: response.status, data });
  return data;
}

async function refreshAccess() {
  try {
    const response = await fetch("/api/auth/refresh", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh: state.refresh }),
    });
    if (!response.ok) throw new Error("Refresh failed");
    setSession(await response.json());
    return true;
  } catch (_error) {
    clearSession();
    return false;
  }
}

export function toast(message, kind = "info") {
  const root = document.querySelector("#toastRoot");
  const node = document.createElement("div");
  node.className = `toast ${kind}`;
  node.textContent = message;
  root.appendChild(node);
  setTimeout(() => node.remove(), 3000);
}

export function escapeHTML(value = "") {
  return String(value).replace(/[&<>"']/g, (char) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#039;",
  }[char]));
}

export function relativeTime(dateValue) {
  const seconds = Math.max(0, Math.floor((Date.now() - new Date(dateValue).getTime()) / 1000));
  if (seconds < 45) return "just now";
  if (seconds < 3600) return `${Math.floor(seconds / 60)}m`;
  if (seconds < 86400) return `${Math.floor(seconds / 3600)}h`;
  return `${Math.floor(seconds / 86400)}d`;
}

export function navigate(path) {
  history.pushState({}, "", path);
  window.dispatchEvent(new Event("route"));
}
