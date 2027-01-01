// Used by login.html and signup.html.
import { api, saveToken } from "./api.js";
import { $ } from "./dom.js";
import "./layout.js";
import { t } from "./text.js";

const ERRORS = {
  0: "offline",
  401: "wrongLogin",
  409: "emailTaken",
  422: "checkEmail",
  429: "tooManyLogins",
};
const next = new URLSearchParams(location.search).get("next") ?? "";
// Only pages of this site, so a link can't send people somewhere else after the login.
const target = /^(receipt|receipts|account)\.html(\?id=\d+)?$/.test(next) ? next : "receipts.html";
const form = $("login-form");
const signup = form.dataset.signup === "yes";

if (next) {
  $("other").search = `?next=${encodeURIComponent(next)}`;
  $("first").hidden = false;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const account = { email: $("email").value.trim(), password: $("password").value };
  $("error").textContent = "";
  $("send").disabled = true;
  try {
    if (signup) await api("POST", "/signup", account);
    saveToken((await api("POST", "/login", account)).access_token);
    location.replace(target);
  } catch (error) {
    $("error").textContent = t(ERRORS[error.status] ?? "failed");
    $("send").disabled = false;
  }
});
