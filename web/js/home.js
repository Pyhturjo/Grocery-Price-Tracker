import { api } from "./api.js";
import { $, make } from "./dom.js";
import { distance, euro, productName, unitName } from "./format.js";
import "./layout.js";
import { areaQuery, loading, pageQuery, startSearch, state } from "./search.js";
import { t } from "./text.js";

let result = null;

function row(offer) {
  const address = `product.html?${pageQuery({ id: offer.product.id })}`;
  const place = offer.distance_km == null ? offer.shop.city : distance(offer.distance_km);
  return make(
    "tr",
    { className: "open", onclick: () => (location.href = address) },
    make("td", {}, make("a", { href: address }, productName(offer.product))),
    make("td", {}, offer.shop.name, make("small", {}, place)),
    make(
      "td",
      { className: "number" },
      make("strong", {}, euro(offer.unit_price)),
      make("small", {}, t("perUnit", { unit: unitName(offer.per) })),
    ),
  );
}

function draw() {
  $("results").hidden = !result?.offers.length;
  $("empty").hidden = !result || result.offers.length > 0;
  if (!result) return;
  $("rows").replaceChildren(...result.offers.map(row));
  $("empty-text").textContent = result.near
    ? t("noPricesNear", { place: result.near.name })
    : t("noPrices");
}

startSearch(async () => {
  result = null;
  draw();
  const search = new URLSearchParams(areaQuery());
  if (state.search) search.set("search", state.search);
  const answer = await loading(() => api("GET", `/products/offers?${search}`));
  if (answer) {
    result = answer;
    draw();
  }
});
document.addEventListener("language", draw);
