import { api, loggedIn, toLogin } from "./api.js";
import { $, make } from "./dom.js";
import { date, euro } from "./format.js";
import "./layout.js";
import { t } from "./text.js";

const PAGE = 20;
let receipts = [];
let complete = false;

async function remove(receipt) {
  const question = t("deleteReceipt", { shop: receipt.shop.name, date: date(receipt.date) });
  if (!confirm(question)) return;
  try {
    await api("DELETE", `/receipts/${receipt.id}`);
    receipts = receipts.filter((other) => other !== receipt);
    draw();
  } catch (error) {
    showError(error);
  }
}

function row(receipt) {
  return make(
    "tr",
    {},
    make("td", {}, receipt.shop.name, make("small", {}, date(receipt.date))),
    make(
      "td",
      { className: "number" },
      make("strong", {}, euro(receipt.total)),
      make("small", {}, t("itemCount", { count: receipt.items.length })),
    ),
    make(
      "td",
      {},
      make(
        "div",
        { className: "buttons" },
        make("a", { className: "button small", href: `receipt.html?id=${receipt.id}` }, t("edit")),
        make(
          "button",
          { type: "button", className: "button small", onclick: () => remove(receipt) },
          t("delete"),
        ),
      ),
    ),
  );
}

function draw() {
  $("rows").replaceChildren(...receipts.map(row));
  $("empty").hidden = !complete || receipts.length > 0;
  $("more").hidden = complete;
}

function showError(error) {
  $("message").hidden = false;
  $("message").textContent = t(error.status ? "failed" : "offline");
}

async function load() {
  try {
    const page = await api("GET", `/receipts?limit=${PAGE}&offset=${receipts.length}`);
    receipts.push(...page);
    complete = page.length < PAGE;
    $("message").hidden = true;
    draw();
  } catch (error) {
    showError(error);
  }
}

if (loggedIn()) load();
else toLogin();
$("more").addEventListener("click", load);
document.addEventListener("language", draw);
