"""From the project root run python -m unittest discover -s tests -v."""
import unittest
import numpy as np
import pandas as pd
import torch
from engine import (ACTIONS, ROOT, load_bundle, transform, read_flows, run_csv, evaluate,
                    export_log, decide, InputError, replay)


class TestEngine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        torch.set_num_threads(1)
        cls.bundle = load_bundle()
        cls.raw = (ROOT/"data/sample-flows.csv").read_bytes()
        cls.demo = run_csv(cls.raw, cls.bundle)

    def test_thresholds(self):
        for a,b in self.bundle.cuts.values():
            values = np.array([np.nextafter(a, 0), a, np.nextafter(b, 0), b])
            if np.isfinite(b):
                self.assertEqual(decide(values,a,b).tolist(),["Allow","Review","Review","Simulate block"])
            else:
                self.assertEqual(decide(values[:3],a,b).tolist(),["Allow","Review","Review"])

    def test_model_reload(self):
        again = run_csv(self.raw, load_bundle())
        for model in again.scores:
            np.testing.assert_array_equal(again.scores[model], self.demo.scores[model])

    def test_features_only(self):
        run = run_csv((ROOT/"data/features-only.csv").read_bytes(), self.bundle)
        self.assertEqual(run.frame.id.tolist(), list(range(1,13)))
        for name in self.demo.scores:
            np.testing.assert_array_equal(run.scores[name],self.demo.scores[name])
        with self.assertRaises(InputError):
            evaluate(run)

    def test_reordered_columns_and_labels(self):
        d = self.demo.frame.copy()
        d["label"] = 1 - d.label
        d["attack_cat"] = "hidden"
        d["id"] += 100
        other = run_csv(d.iloc[:,::-1].to_csv(index=False).encode(),self.bundle)
        for name in self.demo.actions:
            np.testing.assert_array_equal(other.actions[name],self.demo.actions[name])

    def test_bad_inputs(self):
        base = self.demo.frame
        bad = [b"",b"not,a,flow\n1,2,3",b"\xff\xff",self.raw.splitlines()[0]+b"\n1,2\n",
               b"dur,"+self.raw]
        for f in [base.assign(id=1),base.assign(label=2),base.assign(dur=np.inf),
                  base.assign(proto=" "),base.assign(spkts="bad"),base.drop(columns="state")]:
            bad.append(f.to_csv(index=False).encode())
        for raw in bad:
            with self.assertRaises(InputError):
                run_csv(raw,self.bundle)

    def test_unknown_category(self):
        d = self.demo.frame.copy()
        d.loc[0,"state"]="new_class"
        spec = self.bundle.spec
        a, unknown, _ = transform(d,spec)
        self.assertEqual(a.shape,(12,193))
        self.assertEqual(unknown["state"],1)
        cols = [j for j, c in enumerate(spec["output_columns"]) if c.startswith("state_")]
        self.assertEqual(a[0,cols].sum(),0.0)

    def test_one_class(self):
        normal = self.demo.frame.query("label == 0").iloc[:1]
        r = run_csv(normal.to_csv(index=False).encode(), self.bundle)
        report = evaluate(r)
        self.assertTrue(report.recall.isna().all() and report.roc_auc.isna().all())

    def test_status_and_replay(self):
        initial = self.demo.actions["DNN"].copy()
        flagged = np.flatnonzero(initial != ACTIONS[0])
        self.assertGreater(len(flagged), 0)
        idx = int(flagged[0])
        selected = int(self.demo.frame.id.iloc[idx])
        frame = export_log(self.demo, "DNN", {selected})
        self.assertNotIn("label", frame)
        self.assertNotIn("attack_cat", frame)
        self.assertEqual(frame.loc[idx, "review_status"], "Reviewed")
        self.assertEqual(frame.review_status.eq("Reviewed").sum(), 1)
        for sample_id in (1, 254, 274):
            position = int(np.flatnonzero(self.demo.frame.id.to_numpy() == sample_id)[0])
            score = self.demo.scores["DNN"][position]
            low, high = self.bundle.cuts["DNN"]
            expected = "Simulate block" if score >= high else "Review" if score >= low else "Allow"
            self.assertEqual(replay(self.demo, sample_id).loc["DNN", "decision"], expected)
        np.testing.assert_array_equal(initial,self.demo.actions["DNN"])
        with self.assertRaises(InputError):
            replay(self.demo,-1)


if __name__ == "__main__":
    unittest.main()
