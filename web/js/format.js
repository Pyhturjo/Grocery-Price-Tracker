import { isGerman, locale, t } from "./text.js";

export function euro(value) {
  return Number(value).toLocaleString(locale(), { style: "currency", currency: "EUR" });
}

export function number(value) {
  return Number(value).toLocaleString(locale(), { maximumFractionDigits: 3 });
}

// Measured between postcode areas, so short distances can't be exact.
export function distance(km) {
  return km < 1 ? "< 1\u00a0km" : `${number(km)}\u00a0km`;
}

export function unitName(unit) {
  return unit === "piece" ? t("piece") : unit;
}

export function packSize({ size, unit }) {
  return `${number(size)}\u00a0${unit === "piece" ? t("pieces") : unit}`;
}

export function productName({ name, brand }) {
  return brand ? `${name}, ${brand}` : name;
}

// Reads the parts itself, because new Date("2026-12-01") means midnight in London.
export function toDate(iso) {
  const [year, month, day] = iso.split("-").map(Number);
  return new Date(year, month - 1, day);
}

export function date(iso, options = { day: "numeric", month: "short", year: "numeric" }) {
  return toDate(iso).toLocaleDateString(isGerman() ? "de-DE" : "en-GB", options);
}

export function today() {
  const parts = new Intl.DateTimeFormat("en-CA", { timeZone: "Europe/Berlin" });
  return parts.format(new Date());
}

// "1,49" or "1.49" with two decimals becomes 149. Whole numbers avoid rounding errors.
export function parseNumber(input, decimals) {
  const match = input.trim().match(/^(\d{1,5})(?:[.,](\d+))?$/);
  if (!match || (match[2] ?? "").length > decimals) return null;
  return Number(match[1] + (match[2] ?? "").padEnd(decimals, "0"));
}

export function decimalText(whole, decimals) {
  const digits = String(Math.abs(whole)).padStart(decimals + 1, "0");
  const sign = whole < 0 ? "-" : "";
  return `${sign}${digits.slice(0, -decimals)}.${digits.slice(-decimals)}`;
}

// Cents for a quantity in thousandths, rounded like the server does it.
export function lineCents(cents, thousandths) {
  return Math.floor((cents * thousandths + 500) / 1000);
}
