"""Adapt the prototype's in-memory results to JSON without rescoring rows."""

import json
import math
from functools import cache, lru_cache

import torch

import engine


EXPERIMENT = json.loads((engine.ROOT / "run.json").read_text(encoding="utf-8"))
MODEL_NAMES = {
    "DNN": "Deep neural network",
    "Logistic": "Logistic regression",
    "Autoencoder": "Autoencoder",
}
SOURCES = {
    "test": engine.ROOT / "data" / "UNSW_NB15_testing-set.csv",
    "sample": engine.ROOT / "data" / "sample-flows.csv",
}


@cache
def bundle() -> engine.Bundle:
    return engine.load_bundle()


def model_catalog() -> dict:
    cuts = bundle().cuts
    return {
        "primary": EXPERIMENT["primary"],
        "alert_limit": EXPERIMENT["alert_limit"],
        "block_limit": EXPERIMENT["block_limit"],
        "models": [
            {"id": key, "name": MODEL_NAMES[key], "t1": low, "t2": high}
            for key, (low, high) in cuts.items()
        ],
    }


def _categories(run: engine.Run, model: str) -> list[dict]:
    frame = run.frame
    if "label" not in frame or "attack_cat" not in frame:
        return []
    attacks = frame.loc[frame.label.eq(1), ["attack_cat"]].copy()
    attacks["detected"] = run.actions[model][attacks.index] != engine.ACTIONS[0]
    return (
        attacks.groupby("attack_cat")["detected"]
        .agg(detected="sum", attacks="size", recall="mean")
        .sort_values("recall")
        .reset_index(names="category")
        .to_dict(orient="records")
    )


def analyze(raw: bytes) -> dict:
    # OpenMP's thread limit can be local to the calling thread. Apply the
    # prototype's single-thread policy even when another worker loaded the bundle.
    torch.set_num_threads(1)
    # Batch shape can affect floating-point arithmetic. Score the entire CSV
    # once, and only then select the columns exposed to the dashboard.
    run = engine.run_csv(raw, bundle())
    report = {}
    if "label" in run.frame:
        for model, metrics in engine.evaluate(run).to_dict(orient="index").items():
            # A missing class or zero denominator is N/A in the prototype.
            report[model] = {
                key: value if math.isfinite(value) else None
                for key, value in metrics.items()
            }
    return {
        "flows": {
            field: run.frame[field].tolist() if field in run.frame else None
            for field in ("id", "proto", "service", "state", "label")
        },
        "unknown": run.unknown,
        "outside": run.outside,
        "results": {
            model: {
                "scores": run.scores[model].tolist(),
                "actions": actions.tolist(),
                "counts": engine.counts(actions),
                "metrics": report.get(model),
                "categories": _categories(run, model),
            }
            for model, actions in run.actions.items()
        },
    }


@lru_cache(maxsize=len(SOURCES))
def bundled_analysis(source: str) -> dict:
    """Only packaged datasets may enter the cache. Treat results as read-only."""
    return analyze(SOURCES[source].read_bytes())
