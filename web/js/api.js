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

const AWAKE_FOR = 10 * 60 * 1000;
const GIVE_UP_AFTER = 2 * 60 * 1000;
const pause = (time) => new Promise((done) => setTimeout(done, time));
const markAwake = () => remember("awake", String(Date.now()));
const announce = (starting) =>
  document.dispatchEvent(new CustomEvent("server", { detail: { starting } }));

// The free server sleeps after 15 quiet minutes and needs about a minute to start.
// Waiting for it first means that a login or receipt is never sent twice.
async function waitForServer() {
  const end = Date.now() + GIVE_UP_AFTER;
  const notice = setTimeout(announce, 3000, true);
  try {
    while (navigator.onLine && Date.now() < end) {
      const answer = await fetch("/api/health", { cache: "no-store" })
        .then((response) => response.json())
        .catch(() => null);
      if (answer?.status === "ok") {
        markAwake();
        return;
      }
      await pause(3000);
    }
    throw new ApiError(0);
  } finally {
    clearTimeout(notice);
    announce(false);
  }
}

let waiting = null;

function serverReady() {
  const quiet = Date.now() - Number(recall("awake"));
  if (quiet >= 0 && quiet < AWAKE_FOR) return null;
  waiting ??= waitForServer().finally(() => (waiting = null));
  return waiting;
}

export async function api(method, path, body) {
  await serverReady();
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
  if (data) markAwake();
  else remember("awake", null);
  if (response.ok && data) return data;
  if (response.status === 401 && path !== "/login") {
    logOut();
    toLogin();
  }
  // Without JSON the answer came from the host, because the server is down or starting.
  throw new ApiError(data ? response.status : 0, data?.detail);
}
