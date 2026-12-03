# MatchIQ ML Methodology

## 1. Problem Formulation
Given two tabular datasets `A` and `B`, entity resolution identifies record pairs `(a, b) ∈ A × B` that refer to the same real-world entity. Pairwise scoring is modeled as a heavily imbalanced binary classification problem (`1 = match`, `0 = non-match`) preceded by candidate generation (blocking) and followed by 1-to-1 conflict resolution.

## 2. Schema-Agnostic Design & Missingness
User uploads have arbitrary column names and unlabeled rows. Therefore:
- Models are trained offline on labeled benchmark and synthetic datasets using **canonical field types** rather than raw column names.
- Missing fields are **never** equated with mismatches (`NaN` similarity + explicit `<field>_missing` indicator). Tree models (LightGBM, XGBoost) route `NaN` natively; Logistic Regression and Random Forest use explicit constant imputation in `sklearn.pipeline.Pipeline`.
- **Field Dropout Augmentation (`apply_field_dropout`)**: During training, 20% of each field's feature group is randomly masked so the model cannot collapse into a single-identifier rule (e.g., matching only on phone number).

## 3. Leakage-Free Evaluation Protocol
- **Entity-Cluster Splitting (`make_entity_splits` / entity-ID K-Fold)**: Splits are constructed at the entity/cluster level so no record appears across train, validation, and test partitions.
- **End-to-End Recall**: Recall is evaluated against **all** true matches in the test split (`TP / |true_test_pairs|`), accounting for any matches missed during blocking.
- **Validation-Only Threshold Tuning**: Probabilities are calibrated via 5-fold isotonic calibration (`CalibratedClassifierCV(method="isotonic", cv=5)`). Thresholds `T_review` and `T_match` are selected on a held-out validation split and evaluated once on the test split.

## 4. Baseline Ladder
ML models are benchmarked against rule-based baselines on identical splits:
- **B0**: Exact match on normalized phone or email.
- **B1**: Single-field fuzzy name match (`fuzz.WRatio >= 0.92`).
- **B2**: Weighted similarity average over name (`0.40`), phone (`0.30`), email (`0.20`), and address (`0.10`) with threshold `0.60`.
- **ML Models**: Logistic Regression (`lr`), Random Forest (`rf`), LightGBM (`lgbm`), and XGBoost (`xgb`).

## 5. Three-Way Decision & Resolution
1. `p >= T_match` → **MATCH** (auto-accepted)
2. `T_review <= p < T_match` → **REVIEW** (routed to human review queue)
3. `p < T_review` → **NON-MATCH** (discarded)

Pairs with `p >= T_review` pass through greedy 1-to-1 resolution (`resolve_one_to_one`) sorted by descending probability so each record in `A` links to at most one record in `B`.

## 6. Known Limitations
- Synthetic Indian customer data is cleaner and more structured than arbitrary enterprise CRM exports.
- Febrl4 is an Australian benchmark dataset and uses 4-digit postcodes (rejected by the strict 6-digit Indian PIN normalizer).
- Text-heavy product matching (e.g., unstructured e-commerce titles/descriptions) is outside the current tabular string-similarity feature set.
- Unlabeled user uploads report model confidence distributions and review rates rather than ground-truth accuracy.
- In low-memory cloud deployments (512 MB RAM), TF-IDF kNN blocking is disabled by default (`MATCHIQ_ENABLE_TFIDF=false`), trading small recall gains on severe typos without shared tokens for bounded memory usage.
