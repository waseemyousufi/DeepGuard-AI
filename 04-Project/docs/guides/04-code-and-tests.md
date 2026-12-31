[DeepGuard AI](../../README.md) · [1. Study](01-study.md) · [2. Results](02-results.md) · [3. Demo](03-demo.md) · **4. Code and tests**

# Implementation and verification

## Trace a prediction

1. The [dashboard](../../frontend/app/page.tsx) requests a recorded file or submits a CSV through the [Next.js proxy](../../frontend/app/api/%5B...path%5D/route.ts).
2. [Django views](../../backend/api/views.py) validate the request and call the [scoring adapter](../../backend/api/scoring.py).
3. In [engine.py](../../engine.py), `read_flows` checks the input, `transform` orders the features, `score` applies each saved model and `decide` compares the score with its two thresholds.
4. The API returns the decisions and, when labels are present, the evaluation. The [original Streamlit app](../../app.py) calls the same engine directly. The [parity check](../../verification/check_parity.py) compares both paths.

## What lives where

| Path | Responsibility |
| --- | --- |
| [app.py](../../app.py), [views.py](../../views.py), [design.css](../../design.css), `.streamlit/`, `requirements.txt`, [tests/](../../tests/) | Original Streamlit prototype and engine tests, preserved in place |
| [engine.py](../../engine.py) | Shared CSV validation, transformation, scoring, thresholds, decisions and evaluation |
| [models/](../../models/), [data/](../../data/), [reports/](../../reports/) | Frozen weights, preprocessing schema, test inputs and archived research results |
| [docs/](../../docs/), [notebook/](../../notebook/) | Research paper, presentation in PowerPoint and PDF, and offline evaluation notebook |
| [run.json](../../run.json) | Experiment settings, versions, selected model and source URLs |
| [backend/config/](../../backend/config/), [backend/api/](../../backend/api/) | Django configuration, DRF request validation and read-only scoring endpoints |
| [frontend/app/](../../frontend/app/) | Next.js App Router, page state, styling and same-origin API proxy |
| [frontend/components/](../../frontend/components/), [frontend/lib/](../../frontend/lib/) | Dashboard views, shared controls, Zod contracts, formatting and CSV exports |
| [backend/tests/](../../backend/tests/), [frontend/tests/](../../frontend/tests/), [verification/](../../verification/) | API regression tests, Playwright workflows and direct Streamlit comparison |
| [preserved.sha256](../../preserved.sha256) | Pre-migration checksums for 39 original files |

The engine locates artifacts relative to its own file. Both interfaces use that same module and the same files. The backend scores the entire file before filtering or paging. It caches only the frozen bundle and the two bundled analyses. Uploads run in memory and return all three models' results in one response. No database, migrations, background workers or persistent upload directory are needed.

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

In the [activated Python 3.12 environment](03-demo.md#local-development), run the following from `04-Project/`. On macOS use `shasum -a 256 -c preserved.sha256` for the first check.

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

The [experiment record](../../run.json) describes the original Python 3.13 training environment. The application uses Python 3.12 and the recorded PyTorch, NumPy, pandas and scikit-learn versions. Different CPU kernels, thread counts or library versions can change low-order score digits near a threshold. The historical report files retain their original values.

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

[Back to the project overview](../../README.md)
