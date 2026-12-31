[DeepGuard AI](../../README.md) · [1. Study](01-study.md) · **2. Results** · [3. Demo](03-demo.md) · [4. Code and tests](04-code-and-tests.md)

# Evaluation results

**All three models exceeded both false-alarm limits on the test split.** The DNN had the highest recall. The autoencoder raised the fewest false alerts, and logistic regression proposed the fewest false blocks.

> The [paper](../../docs/DeepGuard-IEEE-Revised-Title.pdf) and [slides](../../docs/DeepGuard-AI.pdf) describe an earlier run. They report 91.64% DNN recall and 15.51% false alerts. Use the results below when comparing the dashboard with the [replay notebook](../../notebook/DeepGuard-AI.ipynb).

## Compare the models

The [test results](../../reports/test-metrics.csv) below correspond to the weights in this repository. Recall measures the share of attacks flagged. Both false rates use all 37,000 normal flows as their denominator.

| Model | Precision | Recall | F1 | False alerts | False simulated blocks |
| --- | ---: | ---: | ---: | ---: | ---: |
| DNN | 87.95% | 91.58% | 89.73% | 15.37% | 3.38% |
| Logistic | 88.89% | 83.52% | 86.12% | 12.79% | 1.43% |
| Autoencoder | 90.53% | 72.26% | 80.37% | 9.26% | 3.58% |

For the DNN, the false-alert rate rose from 5% on validation to 15.37% on the test split. The false simulated-block rate rose from 1% to 3.38%. The [validation report](../../reports/validation.csv) records the original cutoffs at full precision.

![Validation and test recall and false-alert rates for all three models](../../reports/validation-test.png)

## Read the decision counts

The DNN flagged 47,201 flows. The [policy totals](../../reports/policy-outcomes.csv) show how those decisions break down.

| DNN decision | Normal flows | Attack flows | All flows |
| --- | ---: | ---: | ---: |
| Allow | 31,313 | 3,818 | 35,131 |
| Review | 4,436 | 2,910 | 7,346 |
| Simulate block | 1,251 | 38,604 | 39,855 |

Recall is 41,514 detected attacks divided by 45,332 attacks. The false-alert rate counts both Review and Simulate block among the 37,000 normal flows. The false simulated-block rate counts only the 1,251 normal flows at or above the stricter cutoff.

When the analysis excludes test inputs matching earlier data, DNN recall falls to **90.07%** and its false-alert rate remains **14.91%**. See the [unmatched-input comparison](../../reports/unmatched-test.csv). The [category breakdown](../../reports/recall-by-category.csv) shows why a single recall value can be misleading. The DNN detected 99.84% of Generic attacks and 47.26% of Fuzzers attacks.

## Find a report

This index covers all [23 archived reports](../../reports/).

| Question | Evidence |
| --- | --- |
| How did performance change across splits and attack families? | [Validation cutoffs](../../reports/validation.csv) · [Test metrics](../../reports/test-metrics.csv) · [Unmatched test inputs](../../reports/unmatched-test.csv) · [Recall by category](../../reports/recall-by-category.csv) |
| What did each model decide? | [DNN](../../reports/DNN-decisions.csv) · [Logistic](../../reports/Logistic-decisions.csv) · [Autoencoder](../../reports/Autoencoder-decisions.csv) · [DNN policy totals](../../reports/policy-outcomes.csv) · [Open alerts](../../reports/open-alerts.csv) · [Dashboard snapshot](../../reports/flow-dashboard.png) |
| How did training progress? | [Loss curves](../../reports/loss-curves.png) · [DNN loss](../../reports/DNN-loss.csv) · [Logistic loss](../../reports/Logistic-loss.csv) · [Autoencoder loss](../../reports/Autoencoder-loss.csv) |
| What was in the training data? | [Schema](../../reports/input-schema.csv) · [Quality checks](../../reports/quality.csv) · [Class balance](../../reports/class-balance.csv) · [Category counts](../../reports/training-categories.csv) · [Distribution](../../reports/training-distribution.png) · [Label conflicts](../../reports/label-conflicts.csv) · [Partitions](../../reports/partitions.csv) |
| How fast was inference in the recorded experiment? | [Latency measurements](../../reports/latency.csv) |

[Next — Run the dashboard or notebook →](03-demo.md)
