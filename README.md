# DeepGuard AI

**Evaluating intrusion detection thresholds on UNSW-NB15**

M. Waseem Yousufi · Afghan International Islamic University · December 2026

Can three intrusion detectors keep false alarms within the limits set during validation? On 82,332 recorded test flows, all three exceeded both limits. The deep neural network detected the most attacks, but it also flagged 15.37% of normal flows against a 5% target. All blocking decisions are simulated.

## Review the research

| Folder | Open on GitHub |
| --- | --- |
| [01 · Paper](01-Paper/) | [Read the nine-page paper](01-Paper/DeepGuard-AI.pdf) · [Study design and dataset](04-Project/docs/guides/01-study.md) |
| [02 · Presentation](02-Presentation/) | [View the 15 slides](02-Presentation/DeepGuard-AI.pdf) · [PowerPoint with speaker notes](02-Presentation/DeepGuard-AI.pptx) |
| [03 · Evaluation](03-Evaluation/) | [Compare results and browse all 23 reports](04-Project/docs/guides/02-results.md) · [Review the notebook outputs](04-Project/notebook/DeepGuard-AI.ipynb) |
| [04 · Project](04-Project/) | [Application overview](04-Project/README.md) · [Run the demo](04-Project/docs/guides/03-demo.md) · [Code and tests](04-Project/docs/guides/04-code-and-tests.md) |

**For offline reading**, [download the repository ZIP](https://github.com/waseemyousufi/DeepGuard-AI/archive/refs/heads/main.zip), extract it and open `00-Start-Here.html` in a browser. The guide, slides and saved notebook outputs are available without installing Python.

### Which results should I use?

| Experiment | DNN recall | False-alert rate | False simulated-block rate | Flow 254 score |
| --- | ---: | ---: | ---: | ---: |
| Earlier paper run (results on slide 12) | 91.64% | 15.51% | 3.51% | 0.786826 |
| [Saved models](04-Project/models/) and [test metrics](04-Project/reports/test-metrics.csv) used by the dashboard | 91.58% | 15.37% | 3.38% | 0.768059 |

Both runs place flow 254 in **Review**. Slide 13 of the updated presentation uses the saved dashboard score (0.768059). The paper’s appendix describes the original training notebook. This repository includes a separate [evaluation notebook](04-Project/notebook/DeepGuard-AI.ipynb) that replays the saved models. In Section 5, inspect flow 254 and set `reveal_label = True` to check the recorded label.

## Run the dashboard

From the repository root with Docker Compose installed, run these commands.

```bash
cd 04-Project
sha256sum -c preserved.sha256
docker compose up --build -d --wait
```

On macOS, use `shasum -a 256 -c preserved.sha256` for the checksum step. Open [the dashboard](http://127.0.0.1:3000), select **12-flow sample**, and inspect **flow 254** with the DNN. The expected decision is **Review**. Stop the dashboard with `docker compose down` from the same directory.

The [recorded data](04-Project/data/), [model weights](04-Project/models/), [experiment settings](04-Project/run.json) and [evaluation reports](04-Project/reports/) are bundled with the application. The notebook replays inference with these weights. The original training code and training CSV are outside this repository.
