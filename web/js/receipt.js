// Adds a receipt, or corrects the one in ?id=
import { api, loggedIn, toLogin } from "./api.js";
import { $ } from "./dom.js";
import { decimalText, euro, lineCents, packSize, parseNumber, productName, today } from "./format.js";
import "./layout.js";
import { onLanguage, t, translate } from "./text.js";

const NEGATIVE = ["discount", "deposit_return", "item_return"];
const WITH_PRODUCT = ["product", "item_return"];
const id = new URLSearchParams(location.search).get("id");
const field = (item, name) => item.querySelector(`[name="${name}"]`);
const items = () => [...$("items").children];

function addItem(line) {
  const item = $("item").content.firstElementChild.cloneNode(true);
  translate(item);
  if (line) {
    field(item, "kind").value = line.kind;
    field(item, "price").value = line.price.replace("-", "");
    field(item, "quantity").value = String(Number(line.quantity));
    // A discount can belong to a product. The form doesn't show that, so keep it here.
    item.hiddenProduct = line.product;
    if (line.product) fillProduct(item, line.product);
  }
  field(item, "kind").addEventListener("change", () => showFields(item));
  item.querySelector(".remove").addEventListener("click", () => {
    item.remove();
    if (!items().length) addItem();
    drawSum();
  });
  watchName(item);
  showFields(item);
  $("items").append(item);
  return item;
}

function fillProduct(item, product) {
  for (const name of ["name", "brand", "unit"]) field(item, name).value = product[name];
  field(item, "size").value = String(Number(product.size));
}

function showFields(item) {
  const shown = WITH_PRODUCT.includes(field(item, "kind").value);
  for (const label of item.querySelectorAll(".product-field")) label.hidden = !shown;
  drawSum();
}

// Suggests products that are already known, so the same one isn't typed in two ways.
function watchName(item) {
  const input = field(item, "name");
  let found = [];
  let timer;
  input.addEventListener("input", () => {
    const chosen = found.find((product) => suggestion(product) === input.value);
    if (chosen) {
      fillProduct(item, chosen);
      return;
    }
    clearTimeout(timer);
    timer = setTimeout(async () => {
      const search = input.value.trim();
      if (search.length < 2) return;
      found = await api("GET", `/products?${new URLSearchParams({ search, limit: 8 })}`).catch(
        () => [],
      );
      if (document.activeElement === input) {
        $("known-products").replaceChildren(
          ...found.map((product) => new Option("", suggestion(product))),
        );
      }
    }, 250);
  });
  input.addEventListener("focus", () => $("known-products").replaceChildren());
}

const suggestion = (product) => `${productName(product)}, ${packSize(product)}`;

function amount(item) {
  const cents = parseNumber(field(item, "price").value, 2);
  const quantity = parseNumber(field(item, "quantity").value, 3);
  if (!cents || !quantity) return null;
  const sign = NEGATIVE.includes(field(item, "kind").value) ? -1 : 1;
  return { price: sign * cents, quantity, sum: sign * lineCents(cents, quantity) };
}

const sumCents = () => items().reduce((sum, item) => sum + (amount(item)?.sum ?? 0), 0);

function drawSum() {
  $("sum").textContent = t("itemsSum", { sum: euro(sumCents() / 100) });
}

function parseTotal() {
  const input = $("total").value.trim();
  const cents = parseNumber(input.replace(/^[-−]/, ""), 2);
  return cents && /^[-−]/.test(input) ? -cents : cents;
}

// Marks the wrong fields. Returns the receipt, or the message to show.
function readForm() {
  const wrong = [];
  const check = (input, fine) => {
    input.setAttribute("aria-invalid", String(!fine));
    if (!fine) wrong.push(input);
  };
  const shop = {};
  for (const name of ["name", "street", "postcode", "city"]) {
    shop[name] = $(`shop-${name}`).value.trim();
    check($(`shop-${name}`), name === "postcode" ? /^\d{5}$/.test(shop[name]) : name === "street" || shop[name]);
  }
  const day = $("date").value;
  check($("date"), day && day <= today());

  const lines = items().map((item) => {
    const kind = field(item, "kind").value;
    const line = amount(item);
    check(field(item, "price"), parseNumber(field(item, "price").value, 2));
    check(field(item, "quantity"), parseNumber(field(item, "quantity").value, 3));
    let product = kind === "discount" ? (item.hiddenProduct ?? null) : null;
    if (WITH_PRODUCT.includes(kind)) {
      const size = parseNumber(field(item, "size").value, 3);
      product = {
        name: field(item, "name").value.trim(),
        brand: field(item, "brand").value.trim(),
        size: size && decimalText(size, 3),
        unit: field(item, "unit").value,
      };
      check(field(item, "name"), product.name);
      check(field(item, "size"), size);
    }
    if (product) delete product.id;
    return line && {
      kind,
      product,
      price: decimalText(line.price, 2),
      quantity: decimalText(line.quantity, 3),
    };
  });
  const total = parseTotal();
  check($("total"), total != null);

  if (wrong.length) {
    wrong[0].focus();
    return { message: t(day > today() && wrong.length === 1 ? "futureDate" : "fixFields") };
  }
  if (total !== sumCents()) {
    check($("total"), false);
    return { message: t("sumDiffers", { sum: euro(sumCents() / 100), total: euro(total / 100) }) };
  }
  return { receipt: { shop, date: day, total: decimalText(total, 2), items: lines } };
}

$("receipt-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const { receipt, message } = readForm();
  $("error").textContent = message ?? "";
  if (!receipt) return;
  $("save").disabled = true;
  try {
    if (id) await api("PATCH", `/receipts/${encodeURIComponent(id)}`, receipt);
    else await api("POST", "/receipts", receipt);
    location.href = "receipts.html";
  } catch (error) {
    const key = { 0: "offline", 404: "noReceipt", 422: "fixFields" }[error.status] ?? "failed";
    $("error").textContent = t(key);
    $("save").disabled = false;
  }
});
$("receipt-form").addEventListener("input", drawSum);
$("add-item").addEventListener("click", () => field(addItem(), "kind").focus());

async function start() {
  $("date").max = today();
  if (!id) {
    $("date").value = today();
    addItem();
    return;
  }
  try {
    const receipt = await api("GET", `/receipts/${encodeURIComponent(id)}`);
    for (const name of ["name", "street", "postcode", "city"]) {
      $(`shop-${name}`).value = receipt.shop[name];
    }
    $("date").value = receipt.date;
    $("total").value = receipt.total;
    receipt.items.forEach(addItem);
  } catch (error) {
    $("receipt-form").hidden = true;
    $("load-error").textContent = t(error.status ? "noReceipt" : "offline");
  }
}

if (loggedIn()) {
  if (id) $("title").dataset.t = "editReceipt";
  translate();
  start();
  onLanguage(drawSum);
} else {
  toLogin();
}
