import { z } from "zod";

export const modelIds = ["DNN", "Logistic", "Autoencoder"] as const;
export const actions = ["Allow", "Review", "Simulate block"] as const;
export const sources = { test: "UNSW-NB15 test set", sample: "12-flow sample", upload: "Upload CSV" };
export type Source = keyof typeof sources;
export type Model = (typeof modelIds)[number];
export type Action = (typeof actions)[number];

const modelId = z.enum(modelIds);
const modelSpec = z.object({
  id: modelId,
  name: z.string(),
  t1: z.number(),
  t2: z.number(),
});
const catalogSchema = z
  .object({
    primary: modelId,
    models: z.array(modelSpec).length(modelIds.length),
    alert_limit: z.number(),
    block_limit: z.number(),
  })
  .refine(({ models }) => new Set(models.map((m) => m.id)).size === modelIds.length);

const count = z.number().int().nonnegative();
const rate = z.number().min(0).max(1).nullable();
const metrics = z.object({
  TN: count,
  FP: count,
  FN: count,
  TP: count,
  accuracy: rate,
  precision: rate,
  recall: rate,
  fpr: rate,
  f1: rate,
  roc_auc: rate,
  normal_blocks: count,
  attack_blocks: count,
  false_block_rate: rate,
});
const result = z.object({
  scores: z.array(z.number()),
  actions: z.array(z.enum(actions)),
  counts: z.tuple([count, count, count]),
  metrics: metrics.nullable(),
  categories: z.array(
    z.object({
      category: z.string(),
      detected: count,
      attacks: count,
      recall: z.number(),
    }),
  ),
});
const analysisSchema = z
  .object({
    source: z.enum(["test", "sample", "upload"]),
    model: modelId,
    flows: z.object({
      id: z.array(count).min(1),
      proto: z.array(z.string()),
      service: z.array(z.string()),
      state: z.array(z.string()),
      label: z.array(z.union([z.literal(0), z.literal(1)])).nullable(),
    }),
    unknown: z.record(z.string(), count),
    outside: count,
    results: z.record(modelId, result),
  })
  .refine(({ flows, results }) => {
    const n = flows.id.length;
    return (
      Object.values(flows).every((col) => col === null || col.length === n) &&
      Object.values(results).every(
        (r) =>
          r.scores.length === n &&
          r.actions.length === n &&
          r.counts.reduce((a, b) => a + b) === n &&
          Boolean(r.metrics) === Boolean(flows.label),
      )
    );
  });

export type Catalog = z.infer<typeof catalogSchema>;
export type ModelSpec = z.infer<typeof modelSpec>;
export type Analysis = z.infer<typeof analysisSchema>;
export type Metrics = z.infer<typeof metrics>;
export type Result = z.infer<typeof result>;

async function readJson<T>(path: string, schema: z.ZodType<T>, signal: AbortSignal, body?: FormData) {
  const response = await fetch(path, { method: body ? "POST" : "GET", body, signal, cache: "no-store" });
  const json: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const error = z.object({ detail: z.string() }).safeParse(json);
    throw new Error(error.success ? error.data.detail : `Scoring service error (${response.status}).`);
  }
  const validated = schema.safeParse(json);
  if (!validated.success) throw new Error("The scoring service returned an incompatible response.");
  return validated.data;
}

export function getCatalog(signal: AbortSignal) {
  return readJson("/api/models", catalogSchema, signal);
}

export function analyze(source: Source, file: File | null, signal: AbortSignal) {
  if (source !== "upload") return readJson(`/api/analysis?source=${source}`, analysisSchema, signal);
  if (!file || !file.size || file.size > 36 * 1024 ** 2) {
    return Promise.reject<Analysis>(new Error("Choose a non-empty CSV of at most 36 MiB."));
  }
  const body = new FormData();
  body.set("file", file);
  return readJson("/api/analysis", analysisSchema, signal, body);
}
