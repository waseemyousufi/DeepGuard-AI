# DeepGuard AI

Review recorded UNSW-NB15 network flows with three frozen models. **All blocks are simulated.** Neither application captures live traffic, changes firewall rules, trains a model, or writes uploaded data to a database.

## Before running a fresh clone

Git contains the application, tests, configuration, documentation and experiment metadata. The 31 files in `data/`, `models/` and `reports/` stay outside Git. **Restore them before building the Docker images, starting either dashboard or running scoring tests.** If the original folders are already present, just verify the checksums.

| Local directory | What to restore | Where to obtain it |
| --- | --- | --- |
| `data/` | `UNSW_NB15_testing-set.csv` (82,332 rows), `sample-flows.csv` and `features-only.csv` | Obtain the test split from the [UNSW-NB15 project](https://research.unsw.edu.au/projects/unsw-nb15-dataset) under the applicable terms. The exact test file and both project-specific samples are in the original DeepGuard backup. |
| `models/` | `dnn.npz`, `logistic.npz`, `autoencoder.npz`, `preprocessing.json` and `manifest.json` | Request the original frozen bundle from the project owner through an authorized private channel. Keep all five files together to retain the trained weights, thresholds and feature order. |
| `reports/` | All 23 original reports, including partitions, decisions, metrics and figures | Restore the same experiment’s report directory from the owner’s backup. [The checksum manifest](preserved.sha256) lists every required filename. |

The [UNSW project page](https://research.unsw.edu.au/projects/unsw-nb15-dataset) describes academic use, required citations and commercial permission. The [Research Data Australia catalogue](https://researchdata.edu.au/the-unsw-nb15-dataset/1957529) lists GPL 3.0. The terms for redistributing this exact mirrored split and its extracts have not been confirmed. The mirror URLs in [run.json](run.json) document provenance. No separate redistribution grant was found for the trained model package. Keep the bundle, full project backups, exports and built backend image out of GitHub and public registries.

For an authorized backup, point `bundle` at the directory containing the three folders. For the original full-project ZIP, use the extracted `DeepGuard/` directory. Run these commands from the root of a fresh clone. The copy leaves existing files in place.

```bash
bundle=/path/to/authorized/DeepGuard
cp -Rn "$bundle/data" "$bundle/models" "$bundle/reports" .
sha256sum -c preserved.sha256
```

All 39 checks should pass, including eight preserved source and configuration files. If a download differs or a checksum fails, request the matching original from the owner. Do not resave the CSVs, retrain the models or regenerate results to resolve a mismatch. Training data is unnecessary for inference.

## Start with Docker Compose

From the project root, use Docker with the Compose plugin. The first build downloads pinned packages and CPU PyTorch.

```bash
docker compose up --build -d --wait
docker compose ps
```

Open [DeepGuard on localhost](http://127.0.0.1:3000). The dashboard starts on the 82,332-row test set with the validation-selected DNN. For a quick walkthrough, select **12-flow sample**, inspect flow 1, choose **Alert Review**, mark it reviewed, and download **Open alerts** in **Exports**. The reviewed flow drops out of that export while its score and simulated decision stay the same.

Use `DEEPGUARD_PORT=3100 docker compose up --build -d --wait` to change the host port. Inspect logs with `docker compose logs -f backend frontend`. Stop the stack with `docker compose down`.

On the development host, Docker sometimes reported `permission denied` while stopping a running container. If that happens with these images, the following commands request a graceful exit from each service inside its own container. Once both have exited, retry cleanup.

```bash
docker compose exec -T frontend node -e "process.kill(1, 'SIGTERM')"
docker compose exec -T backend python -c "import os, signal; os.kill(1, signal.SIGTERM)"
docker compose ps -a
docker compose down
```

## What lives where

| Path | Responsibility |
| --- | --- |
| `app.py`, `views.py`, `design.css`, `.streamlit/`, `requirements.txt`, `tests/` | Original Streamlit prototype and engine tests, preserved in place |
| `engine.py` | Shared CSV validation, transformation, scoring, thresholds, decisions and evaluation |
| `models/`, `data/`, `reports/` | Local-only weights, preprocessing, datasets and original results |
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

The [experiment record](run.json) describes the original Python 3.13 training environment. The new runtime pins Python 3.12 and the recorded PyTorch, NumPy, pandas and scikit-learn versions. Different CPU kernels, thread counts or library versions can change low-order score digits near a threshold. The historical report files retain their original values. The local file `reports/partitions.csv` records the actual split membership.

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

The benchmark does not estimate attack prevalence or false alarm rates in a different network. The official test split can contain exact matches to earlier rows. See the comparison for unmatched flows. Category counts vary considerably, so rare-class results have limited precision. Do not upload private network records to a shared runtime. The exports contain recorded benchmark data.

## Data attribution

[UNSW Canberra](https://research.unsw.edu.au/projects/unsw-nb15-dataset) · [CSV mirror](https://github.com/Jash-2000/Machine-Learning-Projects/tree/main/UNSW-Network_Packet_Classification)

1. N. Moustafa and J. Slay (2015). *UNSW-NB15: A comprehensive data set for network intrusion detection systems (UNSW-NB15 network data set).* MilCIS.
2. N. Moustafa and J. Slay (2016). *The evaluation of Network Anomaly Detection Systems: Statistical analysis of the UNSW-NB15 data set and the comparison with the KDD99 data set.* Information Security Journal.
3. N. Moustafa et al. (2017). *Novel Geometric Area Analysis Technique for Anomaly Detection Using Trapezoidal Area Estimation on Large-Scale Networks.* IEEE Transactions on Big Data.
4. N. Moustafa et al. (2017). *Big Data Analytics for Intrusion Detection System: Statistical Decision-Making Using Finite Dirichlet Mixture Models.* Data Analytics and Decision Support for Cybersecurity.
5. M. Sarhan, S. Layeghy, N. Moustafa and M. Portmann. *NetFlow Datasets for Machine Learning-Based Network Intrusion Detection Systems.* BDTA 2020.
