# DeepGuard AI

**Can intrusion detectors keep false alarms within the limits set during validation?** On 82,332 recorded UNSW-NB15 test flows, all three models exceeded both limits. The deep neural network (DNN) detected the most attacks, but it also flagged 15.37% of normal flows against a 5% target.

[Research paper (PDF)](docs/DeepGuard-IEEE-Revised-Title.pdf) · [Slides (PDF)](docs/DeepGuard-AI.pdf) · [PowerPoint with notes](docs/DeepGuard-AI.pptx) · [Evaluation notebook](notebook/DeepGuard-AI.ipynb)

## Suggested reading order

Start with the paper or slides. The first two guides and the saved notebook outputs can be reviewed on GitHub without installing anything.

| Step | Guide | What to look for |
| --- | --- | --- |
| 1 | [Study and methods](docs/guides/01-study.md) | How the dataset was split and how each model turns a score into a decision |
| 2 | [Results and supporting reports](docs/guides/02-results.md) | Which attacks were detected, how many normal flows triggered alerts and where to check all 23 reports |
| 3 | [Dashboard walkthrough](docs/guides/03-demo.md) | How to follow flow 254 from slide 13 through the dashboard and compare the three decisions |
| 4 | [Implementation and tests](docs/guides/04-code-and-tests.md) | How both dashboards use the same Python engine and how to verify prediction parity |

In VS Code, open [DeepGuard.code-workspace](DeepGuard.code-workspace) for a numbered Explorer view. It groups the project by purpose and hides local environments, downloaded dependencies and caches.

## Research paper

M. Waseem Yousufi, [*Evaluating DeepGuard’s Intrusion Detection Thresholds on UNSW-NB15*](docs/DeepGuard-IEEE-Revised-Title.pdf), Afghan International Islamic University, 16 December 2026. The paper is nine pages long.

**Which numbers should I cite?** The paper and slides describe an earlier run with 91.64% DNN recall and 15.51% false alerts. The [saved models](models/) and [test report](reports/test-metrics.csv) in this repository give 91.58% and 15.37%. Use the table below when checking the application.

## Evaluation reports

| Model | Attacks detected (recall) | False alerts | False simulated blocks |
| --- | ---: | ---: | ---: |
| DNN | 91.58% | 15.37% | 3.38% |
| Logistic regression | 83.52% | 12.79% | 1.43% |
| Autoencoder | 72.26% | 9.26% | 3.58% |
| Validation limit | — | ≤ 5% | ≤ 1% |

The DNN flagged 41,514 of 45,332 attacks. Among 37,000 normal flows, 5,687 triggered alerts and 1,251 reached the simulated-block threshold. **All blocking is simulated.** DeepGuard analyzes recorded CSV files and never captures live traffic or changes firewall rules.

[Validation thresholds](reports/validation.csv) · [Test metrics](reports/test-metrics.csv) · [Decision counts](reports/policy-outcomes.csv) · [Index of all reports](docs/guides/02-results.md#find-a-report)

## Replay notebook

Open [DeepGuard-AI.ipynb](notebook/DeepGuard-AI.ipynb) to inspect the saved charts and tables. To repeat the analysis, follow the [Python 3.12 setup](docs/guides/03-demo.md#replay-notebook). The notebook scores all 82,332 test flows with three frozen models and checks 246,996 decisions against the archived reports. Section 5 compares scores and thresholds for any test flow. Try flow 254 to reproduce the dashboard example. The paper’s appendix refers to the original training notebook. That training code and the training CSV are outside this repository.

## Quick start

From `04-Project/`, the folder containing `docker-compose.yml`, run the following with Docker Compose installed.

```bash
sha256sum -c preserved.sha256
docker compose up --build -d --wait
```

On macOS use `shasum -a 256 -c preserved.sha256`. Open [the dashboard](http://127.0.0.1:3000), select **12-flow sample** and inspect **flow 254** with the DNN. Expect **Review**. Stop the application with `docker compose down`.

[Setup and troubleshooting](docs/guides/03-demo.md#quick-start) · [Streamlit and local development](docs/guides/03-demo.md#local-development) · [API](docs/guides/04-code-and-tests.md#read-only-http-api) · [Tests](docs/guides/04-code-and-tests.md#tests-and-parity) · [Deployment](docs/guides/03-demo.md#deployment-notes)

## What lives where

| Material | Files |
| --- | --- |
| Paper and presentation | [Research paper](docs/DeepGuard-IEEE-Revised-Title.pdf) · [15 slides](docs/DeepGuard-AI.pdf) · [Editable deck](docs/DeepGuard-AI.pptx) |
| Dataset | [Test split](data/UNSW_NB15_testing-set.csv) · [12 example flows](data/sample-flows.csv) · [Upload template](data/features-only.csv) |
| Trained models | [DNN](models/dnn.npz) · [Logistic](models/logistic.npz) · [Autoencoder](models/autoencoder.npz) · [Preprocessing](models/preprocessing.json) · [Manifest](models/manifest.json) |
| Experiment | [Settings](run.json) · [Results](reports/) · [Notebook](notebook/) · [Original checksums](preserved.sha256) |
| Application | [Scoring engine](engine.py) · [Original Streamlit app](app.py) · [Django API](backend/) · [Next.js dashboard](frontend/) |
| Verification | [Engine tests](tests/) · [API tests](backend/tests/) · [Browser tests](frontend/tests/) · [Prediction comparison](verification/) |

## Data attribution

The [UNSW-NB15 dataset](https://research.unsw.edu.au/projects/unsw-nb15-dataset) was developed at UNSW Canberra. See the [dataset sources and split sizes](docs/guides/01-study.md#dataset) and [full references](docs/guides/01-study.md#data-attribution). These results describe the benchmark. They do not establish that automatic blocking would be safe on a live network.
