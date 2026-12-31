"""Check the JSON delivered to clients against the untouched Streamlit engine."""
import json
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

import numpy as np
import pandas as pd
import torch
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase

import engine


DATA = engine.ROOT / "data"
REPORTS = engine.ROOT / "reports"


class AnalysisTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Match app.py. The reference bundle is independent of the API's cache.
        torch.set_num_threads(1)
        cls.bundle = engine.load_bundle()
        cls.sample = (DATA / "sample-flows.csv").read_bytes()
        cls.demo = engine.run_csv(cls.sample, cls.bundle)

    def upload(self, raw, model="DNN"):
        file = SimpleUploadedFile("flows.csv", raw, content_type="text/csv")
        return self.client.post("/api/analysis/", {"file": file, "model": model})

    def assert_parity(self, response, run, source):
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["source"], source)
        self.assertEqual(data["unknown"], run.unknown)
        self.assertEqual(data["outside"], run.outside)
        for key in ("id", "proto", "service", "state", "label"):
            expected = run.frame[key].tolist() if key in run.frame else None
            self.assertEqual(data["flows"][key], expected)

        metrics = engine.evaluate(run).to_dict("index") if "label" in run.frame else {}
        self.assertEqual(data["results"].keys(), run.scores.keys())
        for model, scores in run.scores.items():
            with self.subTest(source=source, model=model):
                actual = data["results"][model]
                # Deliberately use exact equality, including after JSON serialization.
                np.testing.assert_array_equal(actual["scores"], scores)
                np.testing.assert_array_equal(actual["actions"], run.actions[model])
                self.assertEqual(actual["counts"], engine.counts(run.actions[model]))
                self.assertEqual(actual["metrics"], metrics.get(model))
                if not metrics:
                    self.assertEqual(actual["categories"], [])

    def test_full_test_set_matches_engine_and_archived_decisions(self):
        raw = (DATA / "UNSW_NB15_testing-set.csv").read_bytes()
        run = engine.run_csv(raw, self.bundle)
        self.assertEqual(len(run.frame), 82_332)
        self.assert_parity(self.client.get("/api/analysis/?source=test"), run, "test")
        self.assert_parity(self.upload(raw), run, "upload")
        for model, actions in run.actions.items():
            with self.subTest(model=model):
                # Historical scores can vary by CPU. Check all archived decisions by ID.
                archive = pd.read_csv(REPORTS / f"{model}-decisions.csv", usecols=["id", "action"])
                np.testing.assert_array_equal(archive.id, run.frame.id)
                np.testing.assert_array_equal(archive.action, actions)

    def test_bundled_and_uploaded_sample(self):
        response = self.client.get("/api/analysis/?source=sample&model=Logistic")
        self.assert_parity(response, self.demo, "sample")
        self.assertEqual(response.json()["model"], "Logistic")
        response = self.upload(self.sample, "Autoencoder")
        self.assert_parity(response, self.demo, "upload")
        self.assertEqual(response.json()["model"], "Autoencoder")
        self.assertIn("no-store", response["Cache-Control"])

    def test_unlabeled_upload(self):
        raw = (DATA / "features-only.csv").read_bytes()
        self.assert_parity(self.upload(raw), engine.run_csv(raw, self.bundle), "upload")

    def test_cached_model_keeps_single_thread_precision_on_new_requests(self):
        self.client.get("/api/models/")  # Prime the shared bundle on the main thread.
        original = engine.run_csv

        def score_on_worker(*args):
            self.assertEqual(torch.get_num_threads(), 1)
            return original(*args)

        def request_on_worker():
            torch.set_num_threads(2)
            return self.upload(self.sample)

        with patch("engine.run_csv", side_effect=score_on_worker), ThreadPoolExecutor(1) as pool:
            response = pool.submit(request_on_worker).result()
        self.assert_parity(response, self.demo, "upload")

    def test_metadata_and_column_order_do_not_change_predictions(self):
        frame = self.demo.frame.copy()
        frame["label"] = 1 - frame.label
        frame["id"] += 100
        frame["attack_cat"] = "unused"
        raw = frame.iloc[:, ::-1].to_csv(index=False).encode()
        response = self.upload(raw)
        self.assert_parity(response, engine.run_csv(raw, self.bundle), "upload")
        for model, scores in self.demo.scores.items():
            np.testing.assert_array_equal(response.json()["results"][model]["scores"], scores)

    def test_single_class_and_unseen_category(self):
        frame = self.demo.frame.assign(label=0, proto="unknown-protocol")
        result = self.upload(frame.to_csv(index=False).encode()).json()
        self.assertEqual(result["unknown"]["proto"], len(frame))
        for model in result["results"].values():
            self.assertIsNone(model["metrics"]["roc_auc"])
            self.assertIsNone(model["metrics"]["recall"])
            self.assertEqual(model["categories"], [])

    def test_model_metadata_preserves_thresholds(self):
        config = json.loads((engine.ROOT / "run.json").read_text())
        data = self.client.get("/api/models/").json()
        for key in ("primary", "alert_limit", "block_limit"):
            self.assertEqual(data[key], config[key])
        cuts = {m["id"]: (m["t1"], m["t2"]) for m in data["models"]}
        self.assertEqual(cuts, self.bundle.cuts)

    def test_filtered_decisions_preserve_order_and_scores(self):
        params = {"source": "sample", "model": "Logistic", "action": "Review",
                  "page": 2, "page_size": 2}
        data = self.client.get("/api/decisions/", params).json()
        log = engine.export_log(self.demo, "Logistic", set())
        rows = log[log.action == "Review"]
        self.assertEqual(data["count"], len(rows))
        fields = ["id", "score", "action"]
        actual = [{key: row[key] for key in fields} for row in data["results"]]
        self.assertEqual(actual, rows.iloc[2:4][fields].to_dict("records"))

    def test_evaluation_by_recorded_attack_category(self):
        data = self.client.get("/api/evaluation/?source=sample&model=DNN").json()
        self.assertEqual(data["model"], "DNN")
        self.assertEqual(data["metrics"], engine.evaluate(self.demo).loc["DNN"].to_dict())
        attacks = self.demo.frame.query("label == 1")
        expected = {}
        for category, group in attacks.groupby("attack_cat"):
            detected = int((self.demo.actions["DNN"][group.index] != "Allow").sum())
            expected[category] = (detected, len(group), detected / len(group))
        actual = {row["category"]: (row["detected"], row["attacks"], row["recall"])
                  for row in data["categories"]}
        self.assertEqual(actual, expected)

    def test_reject_invalid_inputs(self):
        for raw in (b"", b"missing,columns\n1,2", b"\xff", self.sample + b"too,few\n"):
            with self.subTest(raw=raw[:20]):
                response = self.upload(raw)
                self.assertEqual(response.status_code, 400)
                self.assertTrue(response.json()["detail"])
        self.assertEqual(self.client.post("/api/analysis/").status_code, 400)
        self.assertEqual(self.upload(self.sample, "unknown").status_code, 400)
        for path in ("analysis/?source=unknown", "evaluation/?model=unknown",
                     "decisions/?action=unknown", "decisions/?page=0", "decisions/?page_size=0"):
            with self.subTest(path=path):
                response = self.client.get("/api/" + path)
                self.assertEqual(response.status_code, 400)
                self.assertTrue(response.json()["detail"])

    def test_upload_size_and_file_count_limits(self):
        # Exercise the pre-parse limit without allocating a 36 MiB test file.
        response = self.client.generic(
            "POST", "/api/analysis/", b"x", content_type="multipart/form-data; boundary=demo",
            CONTENT_LENGTH=str(engine.MAX_BYTES + 1024 * 1024),
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("36 MiB", response.json()["detail"])
        files = [SimpleUploadedFile(f"{i}.csv", self.sample) for i in range(2)]
        response = self.client.post("/api/analysis/", {"file": files})
        self.assertEqual(response.status_code, 400)
        self.assertTrue(response.json()["detail"])

    def test_download_allowlist_and_bytes(self):
        for path in (DATA / "sample-flows.csv", DATA / "features-only.csv",
                     REPORTS / "test-metrics.csv", REPORTS / "validation.csv",
                     REPORTS / "unmatched-test.csv"):
            with self.subTest(path=path):
                response = self.client.get("/api/downloads/" + path.name)
                self.assertEqual(response.status_code, 200)
                body = b"".join(response.streaming_content) if response.streaming else response.content
                self.assertEqual(body, path.read_bytes())
        for name in ("engine.py", "dnn.npz", "partitions.csv", "../run.json"):
            self.assertEqual(self.client.get("/api/downloads/" + name).status_code, 404)

    def test_downloads_accept_csv_clients(self):
        url = "/api/downloads/test-metrics.csv"
        response = self.client.get(url, HTTP_ACCEPT="text/csv")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/csv")
        self.assertEqual(b"".join(response.streaming_content), (REPORTS / "test-metrics.csv").read_bytes())
        missing = self.client.get("/api/downloads/unknown.csv", HTTP_ACCEPT="text/csv")
        self.assertEqual(missing.status_code, 404)
        self.assertEqual(missing.json(), {"detail": "Unknown download."})
        self.assertEqual(self.client.post(url).status_code, 405)

    def test_no_mutations_or_persistent_uploads(self):
        for path in ("models", "evaluation", "decisions"):
            self.assertEqual(self.client.post(f"/api/{path}/").status_code, 405)
        for method in (self.client.put, self.client.patch, self.client.delete):
            self.assertEqual(method("/api/analysis/").status_code, 405)

        def file_times():
            return {path: path.stat().st_mtime_ns
                    for folder in (DATA, REPORTS, engine.MODEL_DIR)
                    for path in folder.iterdir()}

        before = file_times()
        self.assertEqual(self.upload(self.sample).status_code, 200)
        self.assertEqual(self.client.get("/api/analysis/?source=upload").status_code, 400)
        self.assertEqual(file_times(), before)
