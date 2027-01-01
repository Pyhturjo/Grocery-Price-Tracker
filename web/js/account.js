import { api, loggedIn, logOut, toLogin } from "./api.js";
import { $ } from "./dom.js";
import "./layout.js";
import { onLanguage, t } from "./text.js";

if (loggedIn()) {
  api("GET", "/account")
    .then(({ email }) => onLanguage(() => ($("email").textContent = t("loggedInAs", { email }))))
    .catch((error) => ($("email").textContent = t(error.status ? "failed" : "offline")));
} else {
  toLogin();
}

$("logout").addEventListener("click", () => {
  logOut();
  location.href = "./";
});

$("delete-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    await api("POST", "/account/delete", { password: $("password").value });
    logOut();
    location.href = "./";
  } catch (error) {
    const key = { 0: "offline", 403: "wrongPassword", 429: "tooManyLogins" }[error.status];
    $("error").textContent = t(key ?? "failed");
  }
});
