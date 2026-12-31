"""Frozen offline scoring for UNSW-NB15 flow tables. No capture or network actions."""
from __future__ import annotations

import csv
import io
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from torch import nn
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parent
MODEL_DIR = ROOT / "models"
ACTIONS = ("Allow", "Review", "Simulate block")
MODEL_FILES = {"DNN": "dnn.npz",
               "Logistic": "logistic.npz",
               "Autoencoder": "autoencoder.npz"}
MAX_BYTES = 36 * 1024 ** 2
MAX_ROWS = 200_000


class InputError(ValueError):
    """User-facing CSV error."""


class Autoencoder(nn.Module):
    def __init__(self):
        super().__init__()
        self.encoder = nn.Sequential(nn.Linear(193, 64), nn.ReLU(), nn.Linear(64, 16))
        self.decoder = nn.Sequential(nn.Linear(16, 64), nn.ReLU(), nn.Linear(64, 193))

    def forward(self, x):
        return self.decoder(self.encoder(x))


@dataclass(frozen=True)
class Bundle:
    spec: dict
    models: dict
    cuts: dict


@dataclass
class Run:
    frame: pd.DataFrame
    scores: dict
    actions: dict
    unknown: dict
    outside: int


def load_bundle() -> Bundle:
    """Load local, checked NPZ arrays. Neither uploads nor flags can change weights."""
    manifest = json.loads((MODEL_DIR / "manifest.json").read_text(encoding="utf-8"))
    for name in [*MODEL_FILES.values(), "preprocessing.json"]:
        if (MODEL_DIR / name).stat().st_size != manifest[name]:
            raise RuntimeError(f"Model package check failed for {name}. Rebuild the app from the notebook.")
    spec = json.loads((MODEL_DIR / "preprocessing.json").read_text(encoding="utf-8"))
    names = spec["numeric"] + [f"{c}_{v}" for c, group in
                               zip(spec["categorical"], spec["categories"]) for v in group]
    if len(names) != 193 or names != spec["output_columns"] or spec["clip"]:
        raise RuntimeError("Unexpected serialized feature layout.")
    nets = {
        "DNN": nn.Sequential(nn.Linear(193, 128), nn.ReLU(), nn.Dropout(0.2),
                             nn.Linear(128, 64), nn.ReLU(), nn.Dropout(0.2),
                             nn.Linear(64, 32), nn.ReLU(), nn.Linear(32, 1)),
        "Logistic": nn.Linear(193, 1),
        "Autoencoder": Autoencoder(),
    }
    cuts = {}
    for name, net in nets.items():
        with np.load(MODEL_DIR / MODEL_FILES[name], allow_pickle=False) as w:
            t1, t2 = w["T1"].item(), w["T2"].item()
            if w["feature_names"].tolist() != names or not (0 < t1 < t2 and np.isfinite(t1)):
                raise RuntimeError(f"Incompatible weights or thresholds for {name}.")
            net.load_state_dict({k: torch.from_numpy(w[k]) for k in net.state_dict()})
            cuts[name] = (t1, t2)
        net.requires_grad_(False)
        net.eval()
    return Bundle(spec, nets, cuts)


def read_flows(raw: bytes, spec: dict) -> pd.DataFrame:
    """A strict CSV schema prevents accidental leakage or misaligned columns."""
    if not raw or len(raw) > MAX_BYTES:
        raise InputError("Choose a non-empty CSV of at most 36 MiB.")
    if b"\0" in raw:
        raise InputError("Use a UTF-8 CSV without null bytes.")
    try:
        reader = csv.reader(io.TextIOWrapper(io.BytesIO(raw), encoding="utf-8-sig", newline=""),
                            strict=True)
        header = next(reader, [])
        if not header or len(set(header)) != len(header):
            raise InputError("The CSV must have a header with unique column names.")
        required = set(spec["input_columns"])
        missing = sorted(required.difference(header))
        if missing:
            raise InputError("Missing required fields: " + ", ".join(missing[:8]) +
                             (" …" if len(missing) > 8 else "") + ". Download the CSV template.")
        if set(header) - required - {"id", "label", "attack_cat"}:
            raise InputError("Remove extra columns. Only id, label and attack_cat are optional.")
        n = 0
        for row in reader:
            if not row:
                continue
            n += 1
            if n > MAX_ROWS:
                raise InputError("Use 200,000 records or fewer in one CSV.")
            if len(row) != len(header):
                raise InputError(f"Check the number of fields in data row {n:,}.")
        if not n:
            raise InputError("The file contains headers but no flows.")
        strings = {k: str for k in [*spec["categorical"], "attack_cat", "id"] if k in header}
        frame = pd.read_csv(io.BytesIO(raw), encoding="utf-8-sig", keep_default_na=False,
                            dtype=strings, low_memory=False)
        if len(frame) != n:
            raise InputError("Check for empty or malformed records.")
    except (UnicodeError, csv.Error, pd.errors.ParserError, pd.errors.EmptyDataError) as e:
        raise InputError("Use a comma-separated UTF-8 CSV with a single header row.") from e
    if "id" in frame:
        if not frame.id.str.fullmatch(r"[0-9]{1,15}").all():
            raise InputError("Use unique non-negative numeric IDs of up to 15 digits, or omit id.")
        frame["id"] = frame.id.astype(np.int64)
        if not frame.id.is_unique:
            raise InputError("Duplicate IDs found. Make id unique or omit it for generated row IDs.")
    else:
        frame.insert(0, "id", np.arange(1, len(frame) + 1))
    for c in spec["numeric"]:
        values = pd.to_numeric(frame[c], errors="coerce").astype(np.float64)
        if not np.isfinite(values).all():
            raise InputError(f"Column {c} requires a finite number in every row.")
        frame[c] = values
    for c in spec["categorical"]:
        if not frame[c].str.strip().str.len().between(1, 80).all():
            raise InputError(f"Use non-empty values of at most 80 characters in {c}.")
    if "label" in frame:
        labels = pd.to_numeric(frame.label, errors="coerce")
        if not labels.isin([0, 1]).all():
            raise InputError("Use 0 for normal and 1 for attack in every row, or omit label.")
        frame["label"] = labels.astype(np.int8)
    return frame


def transform(frame, spec):
    """Replay 39 saved numeric transformations and 154 categorical indicators."""
    with np.errstate(over="ignore", invalid="ignore"):
        x = frame[spec["numeric"]].to_numpy(dtype=np.float64) * spec["scale"] + spec["offset"]
        numbers = x.astype(np.float32)
    if not np.isfinite(numbers).all():
        raise InputError("A numeric value is too large for this model.")
    outside = int(((numbers < 0) | (numbers > 1)).any(axis=1).sum())
    blocks, unknown = [numbers], {}
    for column, group in zip(spec["categorical"], spec["categories"]):
        codes = pd.Categorical(frame[column], categories=group).codes
        block = np.zeros((len(frame), len(group)), dtype=np.float32)
        known = np.flatnonzero(codes >= 0)
        block[known, codes[known]] = 1.0
        blocks.append(block)
        unknown[column] = int((codes < 0).sum())
    return np.ascontiguousarray(np.concatenate(blocks, axis=1)), unknown, outside


def decide(scores, t1, t2):
    return np.select([scores >= t2, scores >= t1], [ACTIONS[2], ACTIONS[1]], default=ACTIONS[0])


@torch.inference_mode()
def score(matrix, bundle):
    x = torch.from_numpy(matrix)
    results = {}
    for name, model in bundle.models.items():
        if name == "Autoencoder":
            values = torch.cat([(part - model(part)).square().mean(dim=1)
                                for part in x.split(1024)])
        else:
            values = model(x).sigmoid().flatten()
        result = values.numpy().astype(np.float64)
        if not np.isfinite(result).all():
            raise InputError("At least one model produced a non-finite score. Check input ranges.")
        results[name] = result
    return results


def run_csv(raw, bundle):
    frame = read_flows(raw, bundle.spec)
    x, unknown, outside = transform(frame, bundle.spec)
    scores = score(x, bundle)
    actions = {name: decide(s, *bundle.cuts[name]) for name, s in scores.items()}
    return Run(frame, scores, actions, unknown, outside)


def counts(actions):
    return [int(np.sum(actions == act)) for act in ACTIONS]


def evaluate(run):
    if "label" not in run.frame:
        raise InputError("Evaluation needs a binary label column.")
    truth = run.frame.label.to_numpy()
    pos, neg = truth == 1, truth == 0
    def rate(a, b):
        return a / b if b else np.nan
    rows = []
    for name, acts in run.actions.items():
        alert, block = acts != ACTIONS[0], acts == ACTIONS[2]
        tp, fp = int((alert & pos).sum()), int((alert & neg).sum())
        tn, fn = int((~alert & neg).sum()), int((~alert & pos).sum())
        normal_blocks, attack_blocks = int((block & neg).sum()), int((block & pos).sum())
        auc = roc_auc_score(truth, run.scores[name]) if pos.any() and neg.any() else np.nan
        rows.append(dict(model=name, TN=tn, FP=fp, FN=fn, TP=tp,
                         accuracy=(tn+tp)/len(truth), precision=rate(tp,tp+fp),
                         recall=rate(tp,tp+fn), fpr=rate(fp,tn+fp), f1=rate(2*tp,2*tp+fp+fn),
                         roc_auc=auc, normal_blocks=normal_blocks, attack_blocks=attack_blocks,
                         false_block_rate=rate(normal_blocks,tn+fp)))
    return pd.DataFrame(rows).set_index("model")


def export_log(run, name, reviewed):
    actions = run.actions[name]
    ids = run.frame.id
    return pd.DataFrame({
        "id":ids, "model":name, "score":run.scores[name], "action":actions,
        "reason":np.select([actions == ACTIONS[2],actions == ACTIONS[1]],
                           ["score >= T2","T1 <= score < T2"],default="score < T1"),
        "review_status":np.select([actions == ACTIONS[0],ids.isin(reviewed)],
                                  ["Not applicable","Reviewed"],default="Open")})


def replay(run, row_id):
    matches = np.flatnonzero(run.frame.id.to_numpy() == row_id)
    if not matches.size:
        raise InputError("Choose an ID present in this file.")
    i = matches[0]
    return pd.DataFrame([{"model":m, "score":run.scores[m][i], "decision":run.actions[m][i]}
                         for m in run.scores]).set_index("model")
