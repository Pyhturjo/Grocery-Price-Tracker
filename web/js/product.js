import { api } from "./api.js";
import { drawChart } from "./chart.js";
import { $, make } from "./dom.js";
import { date, distance, euro, packSize, productName, unitName } from "./format.js";
import "./layout.js";
import { areaQuery, loading, pageQuery, startSearch, state } from "./search.js";
import { t } from "./text.js";

const SORTS = {
  distance: (offer) => offer.distance_km,
  price: (offer) => Number(offer.price),
  unit: (offer) => Number(offer.unit_price),
};
let offers = null;
let history = null;
let sort = "unit";

function sortHead(key, text, className = "") {
  const active = key === sort;
  const head = make(
    "th",
    { className: `number ${className}`, scope: "col" },
    make(
      "button",
      {
        type: "button",
        className: "link",
        id: `sort-${key}`,
        onclick: () => {
          sort = key;
          drawOffers();
          $(`sort-${key}`).focus();
        },
      },
      active ? `${text} ▲` : text,
    ),
  );
  if (active) head.setAttribute("aria-sort", "ascending");
  return head;
}

function row(offer, lowest) {
  const { shop } = offer;
  const far = offer.distance_km == null ? null : distance(offer.distance_km);
  const address = [shop.street, far ? null : `${shop.postcode} ${shop.city}`];
  return make(
    "tr",
    { className: offer.unit_price === lowest ? "cheapest" : "" },
    make(
      "td",
      {},
      shop.name,
      make(
        "small",
        {},
        address.filter(Boolean).join(", "),
        far && make("span", { className: "phone-only" }, shop.street ? `, ${far}` : far),
      ),
    ),
    far && make("td", { className: "number wide-only" }, far),
    make(
      "td",
      { className: "number" },
      euro(offer.price),
      make(
        "small",
        {},
        `${packSize(offer.product)}, ${date(offer.date, { day: "numeric", month: "short" })}`,
      ),
    ),
    make("td", { className: "number" }, make("strong", {}, euro(offer.unit_price))),
  );
}

function drawOffers() {
  const list = offers.offers;
  $("where").textContent = offers.near
    ? t("shopsNear", { place: offers.near.name })
    : t("shopsAll");
  $("offers").hidden = !list.length;
  $("no-offers").hidden = list.length > 0;
  if (!list.length) {
    $("no-offers").textContent = offers.near
      ? t("noPricesNear", { place: offers.near.name })
      : t("noPrices");
    return;
  }
  if (!offers.near && sort === "distance") sort = "unit";
  $("heads").replaceChildren(
    make("th", { scope: "col" }, t("shop")),
    ...(offers.near ? [sortHead("distance", t("distance"), "wide-only")] : []),
    sortHead("price", t("price")),
    sortHead("unit", t("perUnitHead", { unit: unitName(list[0].per) })),
  );
  const lowest = list[0].unit_price;
  const sorted = list.toSorted((a, b) => SORTS[sort](a) - SORTS[sort](b));
  $("rows").replaceChildren(...sorted.map((offer) => row(offer, lowest)));
}

function drawHistory() {
  const { points, per } = history;
  $("history").hidden = !points.length;
  if (!points.length) return;
  $("history-title").textContent = t("history", { unit: unitName(per) });

  const lowest = new Map();
  for (const { date: day, unit_price: price } of points) {
    if (!lowest.has(day) || Number(price) < Number(lowest.get(day))) lowest.set(day, price);
  }
  const days = [...lowest].map(([day, price]) => ({ date: day, price }));
  const single = days.length === 1;
  $("chart").toggleAttribute("hidden", single);
  if (single) {
    $("picked").textContent = t("onePrice", {
      price: euro(days[0].price),
      date: date(days[0].date),
    });
  } else {
    drawChart($("chart"), $("picked"), days);
  }
  $("points").replaceChildren(
    ...points.toReversed().map((point) =>
      make(
        "tr",
        {},
        make("td", {}, date(point.date)),
        make("td", {}, `${point.shop.name}, ${point.shop.city}`),
        make(
          "td",
          { className: "number" },
          `${euro(point.price)} (${packSize(point)})`,
        ),
      ),
    ),
  );
}

function draw() {
  if (!offers) return;
  $("name").textContent = productName(history.product);
  document.title = `${productName(history.product)} - Grocery Price Tracker`;
  $("all").href = `./?${pageQuery({})}`;
  drawOffers();
  drawHistory();
}

startSearch(async () => {
  const path = `/products/${encodeURIComponent(state.id)}`;
  const answers = await loading(() =>
    Promise.all([
      api("GET", `${path}/cheapest?${areaQuery()}`),
      api("GET", `${path}/history?${areaQuery()}`),
    ]),
  );
  if (answers) [offers, history] = answers;
  else offers = null;
  $("product").hidden = !answers;
  draw();
});
document.addEventListener("language", draw);
new ResizeObserver(() => offers && drawHistory()).observe($("product"));
