"""Compare real Streamlit session results with JSON served through Next.js."""

import argparse
import os
from io import BytesIO
from unittest.mock import patch

# AppTest can start a new script thread on each rerun while app.py caches its
# bundle. Set the prototype's one-thread setting before importing PyTorch.
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"

import numpy as np
import requests
from streamlit.testing.v1 import AppTest

from engine import ROOT


def check(app, response, filename):
    response.raise_for_status()
    if app.exception or app.error:
        raise AssertionError(f"Streamlit could not score {filename}: {app.exception} {app.error}")
    state = app.session_state
    if state["file_bytes"] != (ROOT / "data" / filename).read_bytes():
        raise AssertionError(f"Streamlit did not load the expected file: {filename}")

    run = state["current_run"]
    data = response.json()
    np.testing.assert_array_equal(data["flows"]["id"], run.frame.id)
    for model, scores in run.scores.items():
        result = data["results"][model]
        np.testing.assert_array_equal(result["scores"], scores, err_msg=f"{filename} {model} scores")
        np.testing.assert_array_equal(result["actions"], run.actions[model], err_msg=f"{filename} {model} actions")
    count = len(run.frame) * len(run.scores)
    print(f"{filename} — {count:,} exact score and decision matches")
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", default=3000, type=int, help="Local Next.js port")
    url = f"http://127.0.0.1:{parser.parse_args().port}/api/analysis"
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120).run()
    total = 0
    for source, filename in (("test", "UNSW_NB15_testing-set.csv"), ("sample", "sample-flows.csv")):
        if source == "sample":
            app.selectbox(key="source").select("12-flow sample").run()
        response = requests.get(url, params={"source": source}, timeout=120)
        total += check(app, response, filename)

    # Streamlit 1.54 AppTest has no file-uploader driver. Supply the widget's
    # bytes only, keeping the original application's scoring path intact.
    filename = "features-only.csv"
    raw = (ROOT / "data" / filename).read_bytes()
    with patch("streamlit.file_uploader", return_value=BytesIO(raw)):
        app.selectbox(key="source").select("Upload CSV").run()
    response = requests.post(url, files={"file": (filename, raw, "text/csv")}, timeout=120)
    total += check(app, response, filename)
    print(f"Passed — {total:,} predictions across three models and three files")


if __name__ == "__main__":
    main()
