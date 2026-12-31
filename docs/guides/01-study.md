[DeepGuard AI](../../README.md) · **1. Study** · [2. Results](02-results.md) · [3. Demo](03-demo.md) · [4. Code and tests](04-code-and-tests.md)

# How the study works

Can a detector keep false alerts at or below 5% and false simulated blocks at or below 1% when it encounters a different set of flows? The experiment chooses thresholds on the validation split, freezes them, and measures both rates on the separate UNSW-NB15 test split.

[Read the paper](../../docs/DeepGuard-IEEE-Revised-Title.pdf) · [View the slides](../../docs/DeepGuard-AI.pdf) · [Open the PowerPoint with notes](../../docs/DeepGuard-AI.pptx)

## Dataset

The [UNSW-NB15 benchmark](https://research.unsw.edu.au/projects/unsw-nb15-dataset) provides labeled network flows. The test split contains **37,000 normal flows and 45,332 attacks**. Start with the sample to inspect individual decisions, then use the full split to compare performance.

| Included file | Rows | Use |
| --- | ---: | --- |
| [UNSW_NB15_testing-set.csv](../../data/UNSW_NB15_testing-set.csv) | 82,332 | Full labeled test split used by the dashboard and evaluation notebook |
| [sample-flows.csv](../../data/sample-flows.csv) | 12 | Labeled examples for a quick walkthrough |
| [features-only.csv](../../data/features-only.csv) | 12 | The same examples with only the 42 model inputs, suitable as an upload template |

The original experiment divided the 175,341 rows of `UNSW_NB15_training-set.csv` into 140,272 fitting rows and 35,069 validation rows. The repository includes the [split assignments](../../reports/partitions.csv). The training CSV is available separately through [UNSW](https://research.unsw.edu.au/projects/unsw-nb15-dataset). See [Data attribution](#data-attribution) for references.

The [experiment record](../../run.json) lists both CSV source URLs, the primary model (DNN), a seed of 42, 15 epochs and a batch size of 64. Training used Python 3.13.18. Inference and verification use Python 3.12. The repository includes the [evaluation notebook](../../notebook/DeepGuard-AI.ipynb) and saved weights. Repeating the original training would also require the original training code, which is unavailable here.

## Trained models

Each NumPy archive contains frozen weights, feature names and two model-specific cutoffs. The [preprocessing schema](../../models/preprocessing.json) transforms 39 numeric fields and three categorical fields into 193 ordered features. The [model manifest](../../models/manifest.json) records file sizes. The [scoring engine](../../engine.py) verifies the feature order and loads the stored cutoffs at full precision.

| Model | Scoring method | Alert threshold T1 | Simulated block threshold T2 |
| --- | --- | ---: | ---: |
| [DNN](../../models/dnn.npz) · default | Feedforward neural network with three hidden layers | 0.705453 | 0.879894 |
| [Logistic](../../models/logistic.npz) | Logistic regression baseline | 0.797226 | 0.944281 |
| [Autoencoder](../../models/autoencoder.npz) | Mean squared reconstruction error | 0.00009528 | 0.00028526 |

The table rounds thresholds for display. Scores below T1 yield **Allow**, scores from T1 up to but excluding T2 yield **Review**, and scores at or above T2 yield **Simulate block**. Both Review and Simulate block count as alerts. Compare each score only with its own model's thresholds.

## Reading one decision

In the [12-flow sample](../../data/sample-flows.csv), flow **254** is a labeled attack in the Exploits category. Its archived DNN score of 0.768059 falls between the two thresholds. The DNN therefore sends it to **Review**. Logistic also selects **Review**, while the autoencoder selects **Allow**. The label lets us check these decisions after scoring.

## Scope

The benchmark does not estimate attack prevalence or false alarm rates in a different network. The official test split can contain exact matches to earlier rows. See the [comparison for unmatched flows](../../reports/unmatched-test.csv). Category counts vary considerably, so rare-class results have limited precision. Do not upload private network records to a shared runtime. The exports contain recorded benchmark data.

## Data attribution

See the [UNSW Canberra project page](https://research.unsw.edu.au/projects/unsw-nb15-dataset) for dataset terms and citation requirements, the [UNSW dataset record](https://doi.org/10.26190/5d7ac5b1e8485) for provenance and the [pinned CSV mirror](https://github.com/Jash-2000/Machine-Learning-Projects/tree/011b60a7018a22f99f84262ba256f0c78fc824cf/UNSW-Network_Packet_Classification) for the files used in the experiment.

1. N. Moustafa and J. Slay (2015). *UNSW-NB15: A comprehensive data set for network intrusion detection systems (UNSW-NB15 network data set).* MilCIS.
2. N. Moustafa and J. Slay (2016). *The evaluation of Network Anomaly Detection Systems: Statistical analysis of the UNSW-NB15 data set and the comparison with the KDD99 data set.* Information Security Journal.
3. N. Moustafa et al. (2017). *Novel Geometric Area Analysis Technique for Anomaly Detection Using Trapezoidal Area Estimation on Large-Scale Networks.* IEEE Transactions on Big Data.
4. N. Moustafa et al. (2017). *Big Data Analytics for Intrusion Detection System: Statistical Decision-Making Using Finite Dirichlet Mixture Models.* Data Analytics and Decision Support for Cybersecurity.
5. M. Sarhan, S. Layeghy, N. Moustafa and M. Portmann. *NetFlow Datasets for Machine Learning-Based Network Intrusion Detection Systems.* BDTA 2020.

[Next — Compare validation and test results →](02-results.md)
