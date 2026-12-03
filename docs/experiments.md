# MatchIQ Experiments (E1–E7)

Every metric below is directly reproduced from committed outputs in [experiments/results/](file:///Users/ankitranjan/miniproject/experiments/results).

## E1: Baseline Ladder vs. ML (5-Fold Entity-Level CV)

Evaluated with 5-fold entity-level cross-validation (`seed=42`, 20% field dropout during training) in [run_e01_ml_baselines.py](file:///Users/ankitranjan/miniproject/experiments/run_e01_ml_baselines.py).

### Synthetic-India (Standard) — [e01_ml_baselines_synthetic_india.csv](file:///Users/ankitranjan/miniproject/experiments/results/e01_ml_baselines_synthetic_india.csv)

| Model | Precision (mean ± std) | Recall (mean ± std) | F1 (mean ± std) | PR-AUC | Pred Time (s) |
|---|---|---|---|---|---|
| B1 (`fuzz.WRatio >= 0.92`) | 0.9666 ± 0.0168 | 0.8741 ± 0.0254 | 0.9180 ± 0.0215 | — | 0.995 |
| B2 (Weighted Avg ≥ 0.60) | 0.2032 ± 0.0069 | 1.0000 ± 0.0000 | 0.3377 ± 0.0094 | — | 2.149 |
| Logistic Regression (`lr`) | 0.9523 ± 0.0139 | 0.9971 ± 0.0030 | 0.9742 ± 0.0084 | 0.9989 | 0.021 |
| Random Forest (`rf`) | 0.9978 ± 0.0032 | 0.9964 ± 0.0082 | 0.9971 ± 0.0048 | 1.0000 | 0.182 |
| LightGBM (`lgbm`) | 0.9978 ± 0.0049 | 0.9942 ± 0.0055 | 0.9960 ± 0.0051 | 0.9992 | 0.101 |
| XGBoost (`xgb`) | 0.9964 ± 0.0063 | 0.9993 ± 0.0016 | 0.9978 ± 0.0039 | 1.0000 | 0.060 |

### Synthetic-India Hard Mode (No Phone/Email) — [e01_ml_baselines_synthetic_india_hard.csv](file:///Users/ankitranjan/miniproject/experiments/results/e01_ml_baselines_synthetic_india_hard.csv)

| Model | Precision (mean ± std) | Recall (mean ± std) | F1 (mean ± std) | PR-AUC |
|---|---|---|---|---|
| B1 | 0.9666 ± 0.0168 | 0.8741 ± 0.0254 | 0.9180 ± 0.0215 | — |
| B2 | 0.0586 ± 0.0018 | 1.0000 ± 0.0000 | 0.1107 ± 0.0032 | — |
| `lr` | 0.9411 ± 0.0087 | 0.9914 ± 0.0065 | 0.9656 ± 0.0065 | 0.9966 |
| `rf` | 0.9964 ± 0.0043 | 0.9864 ± 0.0101 | 0.9913 ± 0.0047 | 0.9994 |
| `lgbm` | 0.9943 ± 0.0083 | 0.9928 ± 0.0044 | 0.9935 ± 0.0046 | 0.9991 |
| `xgb` | 0.9929 ± 0.0067 | 0.9943 ± 0.0041 | 0.9936 ± 0.0038 | 0.9990 |

### Febrl4 (5,000 × 5,000) — [e01_ml_baselines_febrl4.csv](file:///Users/ankitranjan/miniproject/experiments/results/e01_ml_baselines_febrl4.csv)

| Model | Precision (mean ± std) | Recall (mean ± std) | F1 (mean ± std) | PR-AUC |
|---|---|---|---|---|
| B1 | 0.8525 ± 0.0351 | 0.7228 ± 0.0072 | 0.7820 ± 0.0165 | — |
| B2 | 0.0281 ± 0.0009 | 0.9828 ± 0.0053 | 0.0546 ± 0.0018 | — |
| `lr` | 0.9994 ± 0.0005 | 0.9942 ± 0.0033 | 0.9968 ± 0.0016 | 0.9998 |
| `rf` | 0.9990 ± 0.0007 | 0.9924 ± 0.0051 | 0.9957 ± 0.0025 | 1.0000 |
| `lgbm` | 0.9992 ± 0.0008 | 0.9962 ± 0.0019 | 0.9977 ± 0.0014 | 0.9998 |
| `xgb` | 0.9992 ± 0.0004 | 0.9968 ± 0.0018 | 0.9980 ± 0.0009 | 0.9999 |

---

## E2: Blocking Completeness & Reduction Ratio

Executed via [run_e02_blocking.py](file:///Users/ankitranjan/miniproject/experiments/run_e02_blocking.py).

| Dataset | Union Candidates | Pairs Completeness | Reduction Ratio | Pairs Quality | Runtime (s) | Source |
|---|---|---|---|---|---|---|
| Febrl4 (25M possible) | 287,717 | 1.0000 | 0.9885 (98.85%) | 0.0174 | 0.966 | [e02_blocking_febrl4.json](file:///Users/ankitranjan/miniproject/experiments/results/e02_blocking_febrl4.json) |
| Synthetic-India (4.4M possible) | 114,943 | 1.0000 | 0.9739 (97.39%) | 0.0122 | 0.297 | [e02_blocking_synthetic_india.json](file:///Users/ankitranjan/miniproject/experiments/results/e02_blocking_synthetic_india.json) |
| Synthetic-India Hard Mode | 114,942 | 1.0000 | 0.9739 (97.39%) | 0.0122 | 0.315 | [e02_blocking_synthetic_india_hard.json](file:///Users/ankitranjan/miniproject/experiments/results/e02_blocking_synthetic_india_hard.json) |

Without TF-IDF kNN, `token_name_address` alone achieves **98.36%** completeness on Febrl4 and **99.93%** on Synthetic-India (`tfidf_knn` adds the final **1.04%** on Febrl4 and **0.07%** on Synthetic-India).

---

## E3: Feature Importance & Drop-Field Ablations

Executed via [run_e03_ablations.py](file:///Users/ankitranjan/miniproject/experiments/run_e03_ablations.py) → [e03_ablations.csv](file:///Users/ankitranjan/miniproject/experiments/results/e03_ablations.csv), [e03_feature_importance.csv](file:///Users/ankitranjan/miniproject/experiments/results/e03_feature_importance.csv).

Top permutation-importance features (PR-AUC drop): `phone_edit_dist_le_1` (`0.0260`), `name_token_set` (`0.0202`), `address_token_set` (`0.0035`), `email_local_jaro` (`0.0022`).

| Training Regime | Evaluation Scenario | Precision | Recall | F1 | PR-AUC |
|---|---|---|---|---|---|
| `with_field_dropout` (20%) | `full` | 0.9948 | 0.9965 | 0.9956 | 1.0000 |
| `with_field_dropout` (20%) | `drop_phone` | 0.9947 | 0.9773 | 0.9859 | 0.9980 |
| `with_field_dropout` (20%) | `hard_mode_no_phone_email` | 0.9946 | 0.9703 | 0.9823 | 0.9943 |
| `with_field_dropout` (20%) | `name_address_only` | 0.9946 | 0.9685 | 0.9814 | 0.9909 |
| `no_field_dropout` | `full` | 0.9930 | 0.9965 | 0.9948 | 0.9982 |
| `no_field_dropout` | `drop_phone` | 0.9970 | 0.5857 | 0.7379 | 0.9662 |
| `no_field_dropout` | `hard_mode_no_phone_email` | 0.9967 | 0.5280 | 0.6903 | 0.9154 |

Field dropout prevents the model from over-relying on phone numbers, lifting hard-mode F1 from **0.6903** to **0.9823**.

---

## E4: Noise Robustness (0%–40% Field Perturbation)

Executed via [run_e04_noise.py](file:///Users/ankitranjan/miniproject/experiments/run_e04_noise.py) → [e04_noise_robustness.csv](file:///Users/ankitranjan/miniproject/experiments/results/e04_noise_robustness.csv).

| Noise Level | `B1` F1 | `lr` F1 | `rf` F1 | `lgbm` F1 |
|---|---|---|---|---|
| 0.0 | 0.9914 | 1.0000 | 1.0000 | 1.0000 |
| 0.1 | 0.9733 | 0.9763 | 0.9978 | 0.9978 |
| 0.2 | 0.9510 | 0.9836 | 0.9989 | 0.9967 |
| 0.3 | 0.9280 | 0.9802 | 0.9978 | 0.9955 |
| 0.4 | 0.8875 | 0.9802 | 0.9967 | 0.9921 |

---

## E5: Calibration & Threshold Selection

Executed via [run_e05_calibration.py](file:///Users/ankitranjan/miniproject/experiments/run_e05_calibration.py) using independent entity-level 60/20/20 train/val/test splits across **Synthetic-India** (with 25% training field dropout) and **Febrl4** (`seed=42`). Outputs: [model_card.json](file:///Users/ankitranjan/miniproject/experiments/results/model_card.json), [e05_threshold_sweep.csv](file:///Users/ankitranjan/miniproject/experiments/results/e05_threshold_sweep.csv).

- **Validation-selected thresholds**: `T_review = 0.29`, `T_match = 0.80`
- **Combined held-out test (`T_match = 0.80`)**: Precision = **0.9976**, Recall = **0.9805**, F1 = **0.9890**, Brier score = **0.00021**, PR-AUC = **0.999159**, Review count = **20**
- **Synthetic-India test split**: Precision = **1.0000**, Recall = **0.9964**, F1 = **0.9982**, Brier score = **0.000042**, Review count = **4**
- **Febrl4 test split**: Precision = **0.9969**, Recall = **0.9760**, F1 = **0.9864**, Brier score = **0.000276**, Review count = **16**

---

## E6: Cross-Dataset Generalization

Executed via [run_e06_generalization.py](file:///Users/ankitranjan/miniproject/experiments/run_e06_generalization.py) → [e06_generalization.csv](file:///Users/ankitranjan/miniproject/experiments/results/e06_generalization.csv) over shared fields (`name`, `address`, `city`).

| Train → Test | `lr` F1 | `rf` F1 | `lgbm` F1 | `lgbm` PR-AUC |
|---|---|---|---|---|
| `febrl4` → `synthetic-india-shared` | 0.9132 | 0.9162 | 0.9041 | 0.8744 |
| `synthetic-india-shared` → `febrl4` | 0.8251 | 0.8408 | 0.7661 | 0.9041 |

---

## E7: Scalability Benchmark

Executed via [run_e07_scalability.py](file:///Users/ankitranjan/miniproject/experiments/run_e07_scalability.py) using the production blocker configuration (`enable_tfidf=False`) → [e07_scalability.csv](file:///Users/ankitranjan/miniproject/experiments/results/e07_scalability.csv).

| Entities (`n_A` / `n_B`) | Candidates | Reduction Ratio | Blocking (s) | Features (s) | Total Pipeline (s) | Peak RSS (MB) |
|---|---|---|---|---|---|---|
| 2,000 / 2,200 | 47,614 | 0.989179 | 0.131 | 1.854 | 2.408 | 307.83 |
| 10,000 / 11,000 | 479,993 | 0.995636 | 0.567 | 19.174 | 23.635 | 1354.83 |
| 25,000 / 27,500 | 41,620 | 0.999939 | 1.252 | 1.663 | 5.806 | 1354.83 |
| 50,000 / 55,000 | 117,482 | 0.999957 | 2.430 | 4.808 | 13.356 | 1354.83 |

At 10k rows, many shared tokens fall just below `max_block_size=1000`, inflating candidate count (`479,993`); at 25k–50k rows, those high-frequency blocks exceed `max_block_size` and are pruned, keeping runtime under 14 seconds.
