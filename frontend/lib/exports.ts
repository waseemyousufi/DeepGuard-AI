import type { Analysis, Catalog, Metrics, Model } from "./api";
import { reasons, reviewStatus } from "./format";

// Only numeric values and fixed strings derived from the model contract are
// exported. Uploaded text fields and labels never enter the decision log.
export function downloadDecisions(
  data: Analysis,
  model: Model,
  reviewed: ReadonlySet<number>,
  openOnly: boolean,
) {
  const rows = ["id,model,score,action,reason,review_status"];
  const { scores, actions } = data.results[model];
  data.flows.id.forEach((id, i) => {
    const action = actions[i];
    const status = reviewStatus(action, id, reviewed);
    if (!openOnly || status === "Open") {
      rows.push([id, model, scores[i], action, reasons[action], status].join(","));
    }
  });
  saveCsv(`${model}-${openOnly ? "open" : "decisions"}.csv`, rows);
}

const fields = [
  "TN",
  "FP",
  "FN",
  "TP",
  "accuracy",
  "precision",
  "recall",
  "fpr",
  "f1",
  "roc_auc",
  "normal_blocks",
  "attack_blocks",
  "false_block_rate",
] satisfies (keyof Metrics)[];

export function downloadMetrics(data: Analysis, catalog: Catalog) {
  const rows = [["model", ...fields, "T1", "T2"].join(",")];
  for (const { id, t1, t2 } of catalog.models) {
    const metrics = data.results[id].metrics;
    if (metrics) rows.push([id, ...fields.map((key) => metrics[key]), t1, t2].join(","));
  }
  saveCsv("DeepGuard-models.csv", rows);
}

function saveCsv(name: string, rows: string[]) {
  const blob = new Blob(["\uFEFF", rows.join("\n"), "\n"], { type: "text/csv;charset=utf-8" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}
