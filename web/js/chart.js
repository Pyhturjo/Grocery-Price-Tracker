import { svg } from "./dom.js";
import { date, euro, toDate } from "./format.js";
import { t } from "./text.js";

const HEIGHT = 200;
const LEFT = 72;
const RIGHT = 8;
const TOP = 14;
const BOTTOM = 34;

// Draws the lowest price of each day as steps. Pointer and arrow keys pick a day.
export function drawChart(chart, label, days) {
  const width = chart.clientWidth;
  if (!width) return;
  const time = (day) => toDate(day.date).getTime();
  const prices = days.map((day) => Number(day.price));
  const low = Math.min(...prices);
  const high = Math.max(...prices);
  const first = time(days[0]);
  const last = time(days.at(-1));
  const x = (day) => LEFT + ((time(day) - first) / (last - first)) * (width - LEFT - RIGHT);
  const bottom = HEIGHT - BOTTOM;
  const y = (price) =>
    high === low ? (TOP + bottom) / 2 : TOP + ((high - price) / (high - low)) * (bottom - TOP);

  const marks = [...new Set([low, high])].flatMap((price) => [
    svg("path", { class: "grid", d: `M${LEFT} ${y(price)}H${width}` }),
    svg("text", { x: 0, y: y(price) + 5 }, euro(price)),
  ]);
  const steps = days.map((day, i) => `${i ? `H${x(day)}V` : `M${x(day)} `}${y(prices[i])}`);
  const dot = svg("circle", { r: 6 });
  chart.replaceChildren(
    ...marks,
    svg("path", { class: "price", d: steps.join("") }),
    svg("text", { x: LEFT, y: HEIGHT - 6 }, date(days[0].date)),
    svg("text", { x: width - RIGHT, y: HEIGHT - 6, "text-anchor": "end" }, date(days.at(-1).date)),
    dot,
  );
  chart.setAttribute("aria-label", `${euro(low)} - ${euro(high)}`);

  let picked;
  const pick = (index) => {
    picked = Math.max(0, Math.min(days.length - 1, index));
    const day = days[picked];
    dot.setAttribute("cx", x(day));
    dot.setAttribute("cy", y(prices[picked]));
    label.textContent = t("lowestOn", { date: date(day.date), price: euro(day.price) });
  };
  pick(days.length - 1);
  chart.onpointermove = (event) => {
    const pointer = event.clientX - chart.getBoundingClientRect().left;
    const gaps = days.map((day) => Math.abs(x(day) - pointer));
    pick(gaps.indexOf(Math.min(...gaps)));
  };
  chart.onpointerleave = () => pick(days.length - 1);
  chart.onkeydown = (event) => {
    const step = { ArrowLeft: -1, ArrowRight: 1 }[event.key];
    if (!step) return;
    event.preventDefault();
    pick(picked + step);
  };
}
