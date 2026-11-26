// Login token for the backend.
// After login the backend gives a signed token. It is sent with every call to the
// backend (axios and fetch) so the backend knows who is asking and what they may do.
import axios from "axios";

const TOKEN = "auth_token";
const ROLE = "user_role";
// Backend address: http://127.0.0.1:5000 locally (.env.development), same website when deployed (.env.production)
const API_BASE = process.env.VUE_APP_API_URL || "";
const isBackend = (url) => typeof url === "string" && (
  /:5000(\/|$)/.test(url) ||
  (API_BASE ? url.startsWith(API_BASE) : url.startsWith("/") && !url.startsWith("//"))
);

export const getToken = () => { try { return localStorage.getItem(TOKEN) || ""; } catch (e) { return ""; } };
export const getRole = () => { try { return localStorage.getItem(ROLE) || ""; } catch (e) { return ""; } };

export function saveLogin(token, role) {
  localStorage.setItem(TOKEN, token || "");
  localStorage.setItem(ROLE, role);
}

/** Forget who is logged in (token and the ids the pages use). */
export function clearLogin() {
  [TOKEN, ROLE, "customer_id", "customer_name", "account_number", "manager_id", "manager_name", "manager_email",
    "employee_id", "employee_name", "employee_email", "employee_designation"].forEach((k) => localStorage.removeItem(k));
}

/** For links opened directly by the browser (document previews): add ?token= */
export function withToken(url) {
  const t = getToken();
  if (!t || !url) return url;
  return url + (url.includes("?") ? "&" : "?") + "token=" + encodeURIComponent(t);
}

let redirecting = false;
function loginExpired() {
  if (redirecting) return;
  const role = getRole();
  const path = window.location.pathname;
  if (["/", "/login", "/register", "/verify", "/forgot", "/reset"].includes(path) || path.startsWith("/staff/") ||
      path.startsWith("/kyc-")) return;
  redirecting = true;
  clearLogin();
  window.location.href = role === "manager" || role === "employee" ? "/staff/login" : "/login";
}

function addHeader(config) {
  const url = (config.baseURL || "") + (config.url || "");
  const t = getToken();
  if (t && isBackend(url)) {
    config.headers = config.headers || {};
    if (typeof config.headers.set === "function") config.headers.set("Authorization", `Bearer ${t}`);
    else config.headers.Authorization = `Bearer ${t}`;
  }
  return config;
}

function onError(error) {
  const url = (error.config?.baseURL || "") + (error.config?.url || "");
  if (error.response?.status === 401 && isBackend(url)) loginExpired();
  return Promise.reject(error);
}

/** Send the token on every request of this axios instance. */
export function attachAuth(instance) {
  instance.interceptors.request.use(addHeader);
  instance.interceptors.response.use((r) => r, onError);
  return instance;
}

let installed = false;
export function installAuth() {
  if (installed) return;
  installed = true;
  attachAuth(axios);
  // Same for fetch() calls to the backend
  const realFetch = window.fetch.bind(window);
  window.fetch = async (input, init = {}) => {
    const url = typeof input === "string" ? input : input?.url;
    const t = getToken();
    if (t && isBackend(url)) {
      const headers = new Headers(init.headers || (typeof input !== "string" ? input.headers : undefined));
      if (!headers.has("Authorization")) headers.set("Authorization", `Bearer ${t}`);
      init = { ...init, headers };
    }
    const res = await realFetch(input, init);
    if (res.status === 401 && isBackend(url)) loginExpired();
    return res;
  };
}
