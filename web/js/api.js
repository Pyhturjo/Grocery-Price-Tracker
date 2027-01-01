import { recall, remember } from "./dom.js";

export class ApiError extends Error {
  constructor(status, detail) {
    super(typeof detail === "string" ? detail : `Error ${status}`);
    this.status = status;
    this.detail = detail;
  }
}

export const loggedIn = () => Boolean(recall("token"));
export const saveToken = (token) => remember("token", token);
export const logOut = () => remember("token", null);

export function toLogin() {
  const page = location.pathname.split("/").pop() + location.search;
  location.replace(`login.html?next=${encodeURIComponent(page)}`);
}

export async function api(method, path, body) {
  const headers = {};
  if (body) headers["Content-Type"] = "application/json";
  if (loggedIn()) headers.Authorization = `Bearer ${recall("token")}`;

  let response;
  try {
    response = await fetch(`/api${path}`, { method, headers, body: body && JSON.stringify(body) });
  } catch {
    throw new ApiError(0);
  }
  if (response.status === 204) return null;
  const data = await response.json().catch(() => null);
  if (response.ok && data) return data;
  if (response.status === 401 && path !== "/login") {
    logOut();
    toLogin();
  }
  // Without JSON the answer came from the host, because the server is down or starting.
  throw new ApiError(data ? response.status : 0, data?.detail);
}
