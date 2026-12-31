import type { Action, Model } from "./api";

const number = new Intl.NumberFormat("en-US");
export const integer = (value: number) => number.format(value);
export const percent = (value: number | null, digits = 2) =>
  value === null ? "N/A" : (value * 100).toFixed(digits) + "%";

export function score(value: number, model: Model) {
  if (model !== "Autoencoder") return value.toFixed(6);
  // The prototype uses Python's .8g for reconstruction error.
  const rounded = Number(value.toPrecision(8));
  if (rounded === 0 || (rounded >= 1e-4 && rounded < 1e8)) return String(rounded);
  const [mantissa, exponent] = rounded.toExponential().split("e");
  return mantissa + "e" + exponent[0] + exponent.slice(1).padStart(2, "0");
}

export const reasons: Record<Action, string> = {
  Allow: "score < T1",
  Review: "T1 <= score < T2",
  "Simulate block": "score >= T2",
};

export function reviewStatus(action: Action, id: number, reviewed: ReadonlySet<number>) {
  if (action === "Allow") return "Not applicable";
  return reviewed.has(id) ? "Reviewed" : "Open";
}
