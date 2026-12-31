# DeepGuard AI

DeepGuard AI compares three trained intrusion detectors on recorded UNSW-NB15 network flows. Inspect a flow, review alerts and export decisions in the Next.js dashboard or the original Streamlit prototype. Both use the same Python scoring engine. **All blocks are simulated.** Neither application captures live traffic or changes firewall rules.

[Quick start](#quick-start) · [Dataset](#dataset) · [Trained models](#trained-models) · [Evaluation reports](#evaluation-reports) · [Research paper](#research-paper) · [Presentation](#presentation) · [Replay notebook](#replay-notebook)

## Quick start

The repository includes three dataset files, five model files and 23 reports. A fresh clone is ready for inference without a separate data download or training step. To run the web dashboard, install Git and Docker with the Compose plugin.

```bash
git clone https://github.com/waseemyousufi/DeepGuard-AI.git
cd DeepGuard-AI
sha256sum -c preserved.sha256
docker compose up --build -d --wait
docker compose ps
```

On macOS, use `shasum -a 256 -c preserved.sha256`. The [checksum manifest](preserved.sha256) covers the 31 files in `data/`, `models/` and `reports/` plus eight original source and configuration files. All 39 checks should pass. The paper, presentation and replay notebook were added later and are outside this manifest. The first Docker build downloads pinned dependencies, including CPU PyTorch. For a setup without Docker, see [Local development](#local-development).

Open [DeepGuard on localhost](http://127.0.0.1:3000). The dashboard starts on the 82,332-row test set with the validation-selected DNN. For a quick walkthrough, select **12-flow sample**, inspect flow 1, choose **Alert Review**, mark it reviewed, and download **Open alerts** in **Exports**. The reviewed flow drops out of that export while its score and simulated decision stay the same.

Use `DEEPGUARD_PORT=3100 docker compose up --build -d --wait` to change the host port. Inspect logs with `docker compose logs -f backend frontend`. Stop the stack with `docker compose down`.

<details>
<summary>Troubleshooting a permission error when stopping Docker</summary>

If Docker reports `permission denied` while stopping a running container, the following commands request a graceful exit from each service inside its own container. Once both have exited, retry cleanup.

```bash
docker compose exec -T frontend node -e "process.kill(1, 'SIGTERM')"
docker compose exec -T backend python -c "import os, signal; os.kill(1, signal.SIGTERM)"
docker compose ps -a
docker compose down
```

</details>

## Dataset

The [UNSW-NB15 benchmark](https://research.unsw.edu.au/projects/unsw-nb15-dataset) provides labeled network flows. The test split contains **37,000 normal flows and 45,332 attacks**. Start with the sample to inspect individual decisions, then use the full split to compare performance.

| Included file | Rows | Use |
| --- | ---: | --- |
| [UNSW_NB15_testing-set.csv](data/UNSW_NB15_testing-set.csv) | 82,332 | Full labeled test split used by the dashboard and evaluation notebook |
| [sample-flows.csv](data/sample-flows.csv) | 12 | Labeled examples for a quick walkthrough |
| [features-only.csv](data/features-only.csv) | 12 | The same examples with only the 42 model inputs, suitable as an upload template |

The original experiment divided the 175,341 rows of `UNSW_NB15_training-set.csv` into 140,272 fitting rows and 35,069 validation rows. The repository includes the [split assignments](reports/partitions.csv). The training CSV is available separately through [UNSW](https://research.unsw.edu.au/projects/unsw-nb15-dataset). [run.json](run.json) records the exact source URLs used for the experiment, software versions, seed, epochs and batch size. See [Data attribution](#data-attribution) for references.

## Trained models

Each NumPy archive contains frozen weights, feature names and two model-specific cutoffs. The [preprocessing schema](models/preprocessing.json) transforms 39 numeric fields and three categorical fields into 193 ordered features. The [model manifest](models/manifest.json) records file sizes. The [scoring engine](engine.py) verifies the feature order and loads the stored cutoffs at full precision.

| Model | Scoring method | Alert threshold T1 | Simulated block threshold T2 |
| --- | --- | ---: | ---: |
| [DNN](models/dnn.npz) · default | Feedforward neural network with three hidden layers | 0.705453 | 0.879894 |
| [Logistic](models/logistic.npz) | Logistic regression baseline | 0.797226 | 0.944281 |
| [Autoencoder](models/autoencoder.npz) | Mean squared reconstruction error | 0.00009528 | 0.00028526 |

The table rounds thresholds for display. Scores below T1 yield **Allow**, scores from T1 up to but excluding T2 yield **Review**, and scores at or above T2 yield **Simulate block**. Both Review and Simulate block count as alerts. Compare each score only with its own model's thresholds.

## Evaluation reports

The [test results](reports/test-metrics.csv) below correspond to the weights in this repository. Recall measures the share of attacks flagged. Both false rates use all 37,000 normal flows as their denominator.

| Model | Precision | Recall | F1 | False alerts | False simulated blocks |
| --- | ---: | ---: | ---: | ---: | ---: |
| DNN | 87.95% | 91.58% | 89.73% | 15.37% | 3.38% |
| Logistic | 88.89% | 83.52% | 86.12% | 12.79% | 1.43% |
| Autoencoder | 90.53% | 72.26% | 80.37% | 9.26% | 3.58% |

The DNN detected the most attacks (41,514). It also flagged 5,687 normal flows and proposed blocking 1,251 of them. **All three models exceeded both validation targets on the test split** — 5% for false alerts and 1% for false simulated blocks.

![Validation and test recall and false-alert rates for all three models](reports/validation-test.png)

Browse the [23 original reports](reports/) by question.

| Question | Evidence |
| --- | --- |
| How did performance change across splits and attack families? | [Validation cutoffs](reports/validation.csv) · [Test metrics](reports/test-metrics.csv) · [Unmatched test inputs](reports/unmatched-test.csv) · [Recall by category](reports/recall-by-category.csv) |
| What did each model decide? | [DNN](reports/DNN-decisions.csv) · [Logistic](reports/Logistic-decisions.csv) · [Autoencoder](reports/Autoencoder-decisions.csv) · [DNN policy totals](reports/policy-outcomes.csv) · [Open alerts](reports/open-alerts.csv) · [Dashboard snapshot](reports/flow-dashboard.png) |
| How did training progress? | [Loss curves](reports/loss-curves.png) · [DNN loss](reports/DNN-loss.csv) · [Logistic loss](reports/Logistic-loss.csv) · [Autoencoder loss](reports/Autoencoder-loss.csv) |
| What was in the training data? | [Schema](reports/input-schema.csv) · [Quality checks](reports/quality.csv) · [Class balance](reports/class-balance.csv) · [Category counts](reports/training-categories.csv) · [Distribution](reports/training-distribution.png) · [Label conflicts](reports/label-conflicts.csv) · [Partitions](reports/partitions.csv) |
| How fast was inference in the recorded experiment? | [Latency measurements](reports/latency.csv) |

## Research paper

M. Waseem Yousufi, [*Evaluating DeepGuard’s Intrusion Detection Thresholds on UNSW-NB15*](docs/DeepGuard-IEEE-Revised-Title.pdf), Afghan International Islamic University, 16 December 2026 (PDF, 9 pages).

The paper asks whether thresholds chosen on validation data keep false alarms within the same limits on the test split. **The paper and slides describe an earlier experiment.** They report DNN recall of 91.64% and a false-alert rate of 15.51%. The checked-in weights yield 91.58% and 15.37%, respectively. When reproducing the application, use the [saved thresholds](reports/validation.csv) and [test metrics](reports/test-metrics.csv) for this run.

## Presentation

The 15-slide presentation explains the research questions, dataset, model comparison and false-alarm tradeoffs. Slide 13 walks through the simulated decision for flow 254.

- [Editable PowerPoint with speaker notes](docs/DeepGuard-AI.pptx)
- [PDF slides for reading on a phone or in a browser](docs/DeepGuard-AI.pdf)

## Replay notebook

Open [DeepGuard-AI.ipynb](notebook/DeepGuard-AI.ipynb) to review the saved tables and figure on GitHub. This inference-only notebook verifies the original checksums, scores the bundled test CSV with all three frozen models and compares all 246,996 decisions with the archived reports.

To run it locally, use a Python 3.12 environment from the repository root.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt ipykernel==7.4.0
python -m ipykernel install --sys-prefix --name deepguard --display-name "DeepGuard (Python 3.12)"
```

In Jupyter or VS Code, select the **DeepGuard (Python 3.12)** kernel from this environment and run all cells. The notebook reads the repository files locally and displays aggregate results.

## What lives where

| Path | Responsibility |
| --- | --- |
| `app.py`, `views.py`, `design.css`, `.streamlit/`, `requirements.txt`, `tests/` | Original Streamlit prototype and engine tests, preserved in place |
| `engine.py` | Shared CSV validation, transformation, scoring, thresholds, decisions and evaluation |
| [models/](models/), [data/](data/), [reports/](reports/) | Frozen weights, preprocessing schema, test inputs and archived research results |
| [docs/](docs/), [notebook/](notebook/) | Research paper, presentation in PowerPoint and PDF, and offline evaluation notebook |
| `run.json` | Experiment settings, versions, selected model and source URLs |
| `backend/config/`, `backend/api/` | Django configuration, DRF request validation and read-only scoring endpoints |
| `frontend/app/` | Next.js App Router, page state, styling and same-origin API proxy |
| `frontend/components/`, `frontend/lib/` | Dashboard views, shared controls, Zod contracts, formatting and CSV exports |
| `backend/tests/`, `frontend/tests/`, `verification/` | API regression tests, Playwright workflows and direct Streamlit comparison |
| `preserved.sha256` | Pre-migration checksums for 39 original files |

The engine locates artifacts relative to its own file. Both interfaces use that same module and the same files. The backend scores the entire file before filtering or paging. It caches only the frozen bundle and the two bundled analyses. Uploads run in memory and return all three models' results in one response. No database, migrations, background workers or persistent upload directory are needed.

## Local development

Use CPython 3.12 (tested with 3.12.16) and Node.js 22 (tested with 22.22.1). The commands below use a POSIX shell. Keep any existing Streamlit virtual environment separate. Run from the repository root unless the command changes directory.

**Terminal 1 — Django**

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
python -m backend.manage check
python -m backend.manage runserver 127.0.0.1:8008
```

**Terminal 2 — Next.js**

```bash
cd frontend
npm ci
npm run dev -- --hostname 127.0.0.1 --port 3000
```

Open [the local dashboard](http://127.0.0.1:3000). To use another backend origin, set `DEEPGUARD_API_URL` in the Next.js server environment, for example `http://127.0.0.1:8008`. This URL stays on the server. Django accepts loopback and the Compose service name by default. Set `DJANGO_ALLOWED_HOSTS` to a comma-separated list of backend hostnames when changing that topology.

**Run the original Streamlit application**

The original `python -m streamlit run app.py` entry point is unchanged. To compare both applications in the same Python 3.12 environment, install the combined pins and apply the original one-thread CPU setting to every Streamlit rerun.

```bash
source .venv/bin/activate
python -m pip install -r verification/requirements.txt
OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -m streamlit run app.py
```

The original dashboard listens on [127.0.0.1:8501](http://127.0.0.1:8501). The commands leave the pre-existing `venv/` and the original requirements file unchanged.

## Working with recorded flows

- **Overview** shows decision counts, the decision mix over up to 52 consecutive groups, a flow inspector and a 10-row paginated log. Select a row or enter its numeric ID.
- **Alert Review** filters open or reviewed alerts and compares the same flow across models. Flags live in browser memory for the current file, separately per model. Changing files or refreshing clears them.
- **Evaluation** computes metrics from the current file's labels. T1 counts Review and Simulate block as alerts. T2 is the simulated-block threshold. Missing denominators or classes display as N/A. The validation targets come from `run.json` and never adjust the cutoffs.
- **Exports** provides all decisions, open alerts, aggregate metrics, both example files and three original evaluation reports. Decision CSVs omit labels and raw features. Rates in CSVs are fractions.

Choose **Upload CSV** to analyze a UTF-8 table with the 42 fields in the local template `data/features-only.csv`. The limits are 36 MiB and 200,000 rows. Headers must be unique. Optional `id`, `label` and `attack_cat` are excluded from the model inputs. IDs must be unique non-negative integers of up to 15 digits. Omitting them generates sequential IDs starting at 1. Labels must be 0 for normal or 1 for attack. Unlabeled files still support prediction and review.

The saved schema in `models/preprocessing.json` defines 39 numeric transformations and 154 categorical indicators in a fixed order. Unknown categories produce zero indicator blocks. Values outside the training range stay unclipped. Expand **Input checks & model details** for counts and full-precision cutoffs. Only scores from the same model share a scale.

## Read-only HTTP API

The table uses direct Django paths at `http://127.0.0.1:8008`. Through Next.js, use the same paths without the final slash. In Compose, only the Next.js port is published.

| Request | Result |
| --- | --- |
| `GET /api/models/` | Model IDs, names, exact T1/T2 values, primary model and validation targets |
| `GET /api/analysis/?source=sample&model=Logistic` | Aligned flow columns, diagnostics, all scores, actions, totals and evaluations |
| `POST /api/analysis/` | Stateless multipart computation with one `file` and optional `model`. Returns the same structure, with no saved run |
| `GET /api/decisions/?source=test&model=DNN&action=Review&page=1&page_size=10` | Selected model's filtered count and ordered rows with ID, score and action |
| `GET /api/evaluation/?source=sample&model=Autoencoder` | Selected model's metrics and recall by recorded attack category |
| `GET /api/downloads/<filename>` | Allowlisted sample or archived report with its original bytes |

Built-in sources are `test` (default) and `sample`. Model IDs are `DNN` (default), `Logistic` and `Autoencoder`. The optional action filter accepts `Allow`, `Review` or `Simulate block`. Pages start at 1 and page size is 1–1,000. Uploaded files have no lookup ID. Their decisions and evaluations are in the POST response only. When labels are absent, `metrics` is null. An undefined individual rate is also null.

Download names are `sample-flows.csv`, `features-only.csv`, `test-metrics.csv`, `validation.csv` and `unmatched-test.csv`. For example, with either local setup running, these requests go through the Next.js proxy.

```bash
curl -fsS http://127.0.0.1:3000/api/models
curl -fsS 'http://127.0.0.1:3000/api/decisions?source=sample&model=DNN&action=Review'
curl -fsS -F 'file=@data/features-only.csv' -F 'model=Autoencoder' http://127.0.0.1:3000/api/analysis
```

## Tests and parity

In the activated Python 3.12 environment, run the following from the root. On macOS use `shasum -a 256 -c preserved.sha256` for the first check.

```bash
sha256sum -c preserved.sha256
python -m unittest discover -s tests -v
python -m backend.manage test backend.tests -v 2
docker compose config --quiet
```

The Django tests also run inside the image with `docker compose run --rm --no-deps backend python -m backend.manage test backend.tests`. They compare decoded JSON with a separately loaded engine bundle, including full-file uploads, reordered fields, unlabeled inputs, single-class metrics and every archived test decision by ID.

For the end-to-end comparison, start the web stack, install `verification/requirements.txt` and run the following. The script starts Streamlit's test driver internally. It supplies the features-only bytes at the file widget because Streamlit 1.54's test driver lacks a file-upload control. The original application handles validation, transformation and scoring.

```bash
python -m verification.check_parity --port 3000
```

The comparison requires **exact equality** of IDs, unrounded scores and decisions through Next.js and Django. The three files cover (82,332 + 12 + 12) × 3 = **247,068 predictions**. Test-set decisions checked against the original reports are shown below.

| Model | Allow | Review | Simulate block |
| --- | ---: | ---: | ---: |
| DNN | 35,131 | 7,346 | 39,855 |
| Logistic | 39,740 | 9,953 | 32,639 |
| Autoencoder | 46,146 | 3,997 | 32,189 |

The [experiment record](run.json) describes the original Python 3.13 training environment. The application uses Python 3.12 and the recorded PyTorch, NumPy, pandas and scikit-learn versions. Different CPU kernels, thread counts or library versions can change low-order score digits near a threshold. The historical report files retain their original values.

Run the browser tests against the running stack. The browser suite exercises all four views, alert status isolation, CSV downloads, valid and invalid uploads, and a phone-sized layout.

```bash
cd frontend
npm ci
npm run typecheck
npm run build
npx playwright install chromium
npm test
```

If Chrome is already installed, skip the browser download and run `PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH=/usr/bin/google-chrome npm test`. Override `BASE_URL` for another local dashboard port.

## Deployment notes

Compose runs Gunicorn and the standalone Next.js server as non-root users with Linux capabilities dropped. The backend filesystem is read-only except for temporary process files in memory. The model, dataset and report files are copied into the backend image at build time. Run the checksum check before building. Rebuild and rerun parity checks when changing dependencies.

The default deployment binds only to loopback and has no built-in authentication. For a shared deployment, put an authenticated TLS reverse proxy in front of Next.js and restrict access to trusted users. Keep Django private. Configure request limits for the 36 MiB CSV plus multipart overhead and allow enough time and memory to score an entire file. Avoid logging upload bodies or response data. A single Gunicorn worker limits concurrent memory use. The first load includes the full test-set analysis.

## Scope

The benchmark does not estimate attack prevalence or false alarm rates in a different network. The official test split can contain exact matches to earlier rows. See the [comparison for unmatched flows](reports/unmatched-test.csv). Category counts vary considerably, so rare-class results have limited precision. Do not upload private network records to a shared runtime. The exports contain recorded benchmark data.

## Data attribution

See the [UNSW Canberra project page](https://research.unsw.edu.au/projects/unsw-nb15-dataset) for dataset terms and citation requirements, the [UNSW dataset record](https://doi.org/10.26190/5d7ac5b1e8485) for provenance and the [pinned CSV mirror](https://github.com/Jash-2000/Machine-Learning-Projects/tree/011b60a7018a22f99f84262ba256f0c78fc824cf/UNSW-Network_Packet_Classification) for the files used in the experiment.

1. N. Moustafa and J. Slay (2015). *UNSW-NB15: A comprehensive data set for network intrusion detection systems (UNSW-NB15 network data set).* MilCIS.
2. N. Moustafa and J. Slay (2016). *The evaluation of Network Anomaly Detection Systems: Statistical analysis of the UNSW-NB15 data set and the comparison with the KDD99 data set.* Information Security Journal.
3. N. Moustafa et al. (2017). *Novel Geometric Area Analysis Technique for Anomaly Detection Using Trapezoidal Area Estimation on Large-Scale Networks.* IEEE Transactions on Big Data.
4. N. Moustafa et al. (2017). *Big Data Analytics for Intrusion Detection System: Statistical Decision-Making Using Finite Dirichlet Mixture Models.* Data Analytics and Decision Support for Cybersecurity.
5. M. Sarhan, S. Layeghy, N. Moustafa and M. Portmann. *NetFlow Datasets for Machine Learning-Based Network Intrusion Detection Systems.* BDTA 2020.
