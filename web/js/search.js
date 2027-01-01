// The search form on the start page and the product page.
import { $, make, recall, remember } from "./dom.js";
import { onLanguage, t } from "./text.js";

const DISTANCES = [2, 5, 10, 25];
const address = new URLSearchParams(location.search);

export const state = {
  id: address.get("id"),
  search: address.get("search") ?? "",
  near: address.get("near") ?? recall("near") ?? "",
  km: DISTANCES.includes(Number(address.get("km"))) ? Number(address.get("km")) : 10,
};

export function query(values) {
  const used = Object.entries(values).filter(([, value]) => value);
  return new URLSearchParams(used).toString();
}

export const areaQuery = () =>
  state.near ? query({ near: state.near, radius_km: state.km }) : "";

export const pageQuery = (values) =>
  query({ ...values, near: state.near, km: state.near && state.km });

function drawDistances() {
  const buttons = DISTANCES.map((km) =>
    make(
      "button",
      {
        type: "button",
        className: "button small",
        "aria-pressed": String(km === state.km),
        onclick: () => {
          state.km = km;
          submit();
        },
      },
      `${km} km`,
    ),
  );
  $("distances").replaceChildren(make("span", {}, t("within")), ...buttons);
  $("distances").hidden = !state.near;
}

let load;

function submit() {
  state.near = $("near").value.trim();
  remember("near", state.near);
  const search = $("search").value.trim();
  if (state.id && search) {
    location.href = `./?${pageQuery({ search })}`;
    return;
  }
  state.search = search;
  history.replaceState(null, "", `?${pageQuery({ id: state.id, search })}`);
  drawDistances();
  load();
}

export function showError(error) {
  const box = $("message");
  box.hidden = false;
  if (error.status === 409) {
    const choices = error.detail.choices.map((place) =>
      make(
        "button",
        {
          type: "button",
          className: "button small",
          onclick: () => {
            $("near").value = `${place.postcode} ${place.name}`;
            submit();
          },
        },
        `${place.name} (${place.district})`,
      ),
    );
    box.replaceChildren(
      make("p", {}, t("choosePlace")),
      make("div", { className: "buttons" }, ...choices),
    );
  } else {
    const unknown = error.detail === "Product not found" ? "unknownProduct" : "unknownPlace";
    const key = { 0: "offline", 404: unknown, 422: "unknownPlace" }[error.status] ?? "failed";
    box.replaceChildren(make("p", { className: "error" }, t(key)));
  }
}

// Shows what goes on while fetch runs. The free server needs a minute after a break.
// Returns null if it failed or a newer search has started.
let newest = 0;

export async function loading(fetch) {
  const box = $("message");
  const mine = ++newest;
  const say = (key) => {
    box.hidden = false;
    box.replaceChildren(make("p", { className: "muted" }, t(key)));
  };
  say("loading");
  const timer = setTimeout(() => mine === newest && say("slow"), 4000);
  try {
    const result = await fetch();
    if (mine !== newest) return null;
    box.hidden = true;
    return result;
  } catch (error) {
    if (mine === newest) showError(error);
    return null;
  } finally {
    clearTimeout(timer);
  }
}

export function startSearch(onLoad) {
  load = onLoad;
  $("search").value = state.search;
  $("near").value = state.near;
  $("search-form").addEventListener("submit", (event) => {
    event.preventDefault();
    submit();
  });
  onLanguage(drawDistances);
  load();
}
