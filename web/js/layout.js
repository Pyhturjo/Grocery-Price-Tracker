import { loggedIn } from "./api.js";
import { make } from "./dom.js";
import { isGerman, onLanguage, startPage, switchLanguage, t } from "./text.js";

const header = make("header", { className: "header" });
const footer = make("footer", { className: "footer" });
document.body.prepend(header);
document.body.append(footer);
startPage();

function link(href, key, className = "") {
  return make("a", { href, className }, t(key));
}

onLanguage(() => {
  const pages = loggedIn()
    ? [link("receipts.html", "myReceipts"), link("account.html", "account")]
    : [link("login.html", "login")];
  const language = make(
    "button",
    { type: "button", className: "link", lang: isGerman() ? "en" : "de", onclick: switchLanguage },
    isGerman() ? "English" : "Deutsch",
  );
  header.replaceChildren(
    make(
      "div",
      { className: "width" },
      make("a", { href: "./", className: "home" }, "Grocery Price Tracker"),
      link("receipt.html", "addReceipt", "button"),
      ...pages,
      language,
    ),
  );
  footer.replaceChildren(
    make(
      "div",
      { className: "width" },
      link("privacy.html", "privacy"),
      make(
        "span",
        {},
        `${t("postcodeData")} `,
        make("a", { href: "https://www.geonames.org/" }, "GeoNames"),
        ", ",
        make("a", { href: "https://creativecommons.org/licenses/by/4.0/" }, "CC BY 4.0"),
      ),
    ),
  );
});
