[DeepGuard AI](../../README.md) · [1. Study](01-study.md) · [2. Results](02-results.md) · **3. Demo** · [4. Code and tests](04-code-and-tests.md)

# Run DeepGuard AI

Choose the [Docker dashboard](#quick-start), the [Python notebook](#replay-notebook) or a [local development setup](#local-development). Both interfaces only score recorded files. They never capture traffic or change firewall rules.

## Quick start

The repository includes three dataset files, five model files and 23 reports. A fresh clone is ready for inference without a separate data download or training step. To run the web dashboard, install Git and Docker with the Compose plugin.

If you already have a copy, open a terminal in `04-Project/` next to `docker-compose.yml` and skip the first two commands.

```bash
git clone https://github.com/waseemyousufi/DeepGuard-AI.git
cd DeepGuard-AI/04-Project
sha256sum -c preserved.sha256
docker compose up --build -d --wait
docker compose ps
```

On macOS, use `shasum -a 256 -c preserved.sha256`. The [checksum manifest](../../preserved.sha256) covers the 31 files in `data/`, `models/` and `reports/` plus eight original source and configuration files. All 39 checks should pass. The paper, presentation and replay notebook were added later and are outside this manifest. If a checksum fails, restore the affected file from a clean copy of the same commit before continuing. The evaluation notebook cannot rebuild missing weights. The first Docker build downloads pinned dependencies, including CPU PyTorch. For a setup without Docker, see [Local development](#local-development).

Open [DeepGuard on localhost](http://127.0.0.1:3000). The dashboard starts on the 82,332-row test set with the validation-selected DNN.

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

## Follow one flow through the dashboard

1. Under **Overview**, choose the **12-flow sample**, keep **DNN** selected and enter flow ID **254**. The saved DNN scores this flow at 0.768059. It exceeds T1 (0.705453) and stays below T2 (0.879894), so the decision is **Review**. Slide 13 of the updated presentation shows this saved model score. The earlier paper run scored the flow at 0.786826 and also selected Review.
2. In **Alert Review**, compare the decisions. The DNN and logistic regression select Review, while the autoencoder selects Allow. Turn on **Reveal label** to check that the DNN raised a correct alert. Mark the alert reviewed.
3. In **Exports**, download **Open alerts**. Flow 254 should have left the DNN queue. Its original decision remains in the full decision log.
4. Choose the **UNSW-NB15 test set** and open **Evaluation**. Compare the DNN figures with [the saved test results](../../reports/test-metrics.csv). The 12-row sample has a different class mix.

## Working with recorded flows

- **Overview** shows decision counts, the decision mix over up to 52 consecutive groups, a flow inspector and a 10-row paginated log. Select a row or enter its numeric ID.
- **Alert Review** filters open or reviewed alerts and compares the same flow across models. Flags live in browser memory for the current file, separately per model. Changing files or refreshing clears them.
- **Evaluation** computes metrics from the current file's labels. T1 counts Review and Simulate block as alerts. T2 is the simulated-block threshold. Missing denominators or classes display as N/A. The validation targets come from `run.json` and never adjust the cutoffs.
- **Exports** provides all decisions, open alerts, aggregate metrics, both example files and three original evaluation reports. Decision CSVs omit labels and raw features. Rates in CSVs are fractions.

Choose **Upload CSV** to analyze a UTF-8 table with the 42 fields in the local template `data/features-only.csv`. The limits are 36 MiB and 200,000 rows. Headers must be unique. Optional `id`, `label` and `attack_cat` are excluded from the model inputs. IDs must be unique non-negative integers of up to 15 digits. Omitting them generates sequential IDs starting at 1. Labels must be 0 for normal or 1 for attack. Unlabeled files still support prediction and review.

The saved schema in `models/preprocessing.json` defines 39 numeric transformations and 154 categorical indicators in a fixed order. Unknown categories produce zero indicator blocks. Values outside the training range stay unclipped. Expand **Input checks & model details** for counts and full-precision cutoffs. Only scores from the same model share a scale.

## Replay notebook

Open [DeepGuard-AI.ipynb](../../notebook/DeepGuard-AI.ipynb) to review the saved tables and figure on GitHub. This inference-only notebook verifies the original checksums, scores the bundled test CSV with all three frozen models and compares all 246,996 decisions with the archived reports.

To run it locally, use a Python 3.12 environment from `04-Project/`.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt ipykernel==7.4.0
python -m ipykernel install --sys-prefix --name deepguard --display-name "DeepGuard (Python 3.12)"
```

In Jupyter or VS Code, select the **DeepGuard (Python 3.12)** kernel from this environment and run all cells. Section 5 starts with `flow_id = 254`. Compare each model’s decision, then set `reveal_label = True` and rerun the cell to see the recorded attack category. This notebook evaluates the bundled models. The paper’s appendix describes a different notebook used for training.

## Local development

Use CPython 3.12 (tested with 3.12.16) and Node.js 22 (tested with 22.22.1). The commands below use a POSIX shell. Keep any existing Streamlit virtual environment separate. Run from `04-Project/` in each terminal unless the command changes directory.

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

## Deployment notes

Compose runs Gunicorn and the standalone Next.js server as non-root users with Linux capabilities dropped. The backend filesystem is read-only except for temporary process files in memory. The model, dataset and report files are copied into the backend image at build time. Run the checksum check before building. Rebuild and rerun parity checks when changing dependencies.

The default deployment binds only to loopback and has no built-in authentication. For a shared deployment, put an authenticated TLS reverse proxy in front of Next.js and restrict access to trusted users. Keep Django private. Configure request limits for the 36 MiB CSV plus multipart overhead and allow enough time and memory to score an entire file. Avoid logging upload bodies or response data. A single Gunicorn worker limits concurrent memory use. The first load includes the full test-set analysis.

[Next — Inspect the code, API and tests →](04-code-and-tests.md)
