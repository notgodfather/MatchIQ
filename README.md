# MatchIQ

MatchIQ is an end-to-end **Entity Resolution (Record Linkage)** platform that links two messy tabular datasets (`A` and `B`) into calibrated `MATCH`, `REVIEW`, and `NON-MATCH` decisions using schema-agnostic normalization, multi-rule blocking, 28+ domain similarity features, isotonic-calibrated LightGBM, greedy 1-to-1 conflict resolution, and a human-in-the-loop review dashboard.

## Project Structure
- `core/matchiq/`: Pure ML & data pipeline (`io`, `normalize`, `blocking`, `features`, `models`, `resolution`, `pipeline.py`, `cli.py`) plus FastAPI backend (`api/`) and SQLAlchemy/Alembic persistence (`db/`, `alembic/`).
- `frontend/`: React 19 + Vite + Tailwind CSS v4 web dashboard.
- `experiments/`: Reproducible experiment scripts (`run_e01`–`run_e07`) and committed CSV/JSON/PNG outputs in `experiments/results/`.
- `docs/`: [architecture.md](docs/architecture.md), [ml-methodology.md](docs/ml-methodology.md), [experiments.md](docs/experiments.md), and [decisions.md](docs/decisions.md).
- `scripts/`: Dataset downloaders and test dataset generators (`download_data.py`, `prepare_test_datasets.py`, `generate_review_pdf.py`).

## Pipeline Architecture
1. **Upload & Profile (`POST /datasets`)**: UTF-8/Latin-1 encoding detection, delimiter sniffing, header validation, missingness & sample profiling.
2. **Schema Mapping & Normalization**: Maps raw columns (with multi-column concatenation) to canonical fields (`name`, `phone`, `email`, `address`, `city`, `state`, `postcode`, `company`, `dob`, `other_text`).
3. **Blocking**: Union of exact (`phone`, `email`), phonetic `name_key` (Metaphone + initial + city), capped token matching (`max_block_size=1000`), and optional chunked TF-IDF char-3gram kNN (`MATCHIQ_ENABLE_TFIDF=true`).
4. **Feature Engineering & Calibrated Scoring**: Computes schema-agnostic similarity features with native `NaN` + `<field>_missing` indicators, scored via isotonic-calibrated LightGBM.
5. **Three-Way Decision & 1-to-1 Resolution**: Uses validation-tuned thresholds (`T_review = 0.29`, `T_match = 0.80`) and greedy bipartite resolution (`resolve_one_to_one`).
6. **Review Queue & Joined CSV Export**: Inspect per-field similarity breakdowns and side-by-side record attributes, approve/reject `REVIEW` pairs, and export enriched CSVs.

## Key Evaluation Results (from `experiments/results/`)

- **Blocking (E2)**: Reduces candidate space by **98.85%** on Febrl4 and **97.39%** on Synthetic-India while retaining **100%** pairs completeness (`e02_blocking_*.json`).
- **5-Fold Entity-Level CV (E1)**: Calibrated LightGBM achieves **0.9960 ± 0.0051 F1** on Synthetic-India (`0.9935 ± 0.0046` in hard mode without phone/email) and **0.9977 ± 0.0014 F1** on Febrl4, outperforming rule-based baselines `B1` (`0.9180` / `0.7820`) and `B2` (`0.3377` / `0.0546`).
- **Field Dropout Ablation (E3)**: Training with 20% field dropout raises hard-mode (no phone/email) F1 from **0.6903** to **0.9823** (`e03_ablations.csv`).
- **Calibration & Thresholds (E5)**: Trained on combined Synthetic-India + Febrl4 entity splits, LightGBM achieves **0.9976** precision, **0.9805** recall, **0.9890** F1, and **0.00021** Brier score on the combined held-out test set (`1.0000` precision / `0.9982` F1 on Synthetic-India test; `0.9969` precision / `0.9864` F1 on Febrl4 test, `model_card.json`).

See [docs/experiments.md](docs/experiments.md) for full tables covering E1–E7.

### Model Performance & Calibration
![Model Performance](experiments/results/ml_baselines_f1.png)

![Calibration Curve](experiments/results/calibration_curve.png)

### Feature Importance, Noise Robustness & Scalability
![Feature Importance](experiments/results/e03_feature_importance.png)

![Noise Robustness](experiments/results/e04_noise_curve.png)

![Scalability](experiments/results/e07_scalability.png)

## Quick Start

### Web App (Local Development)
1. Start backend:
   ```bash
   cd core && uv run uvicorn matchiq.api.main:app --reload
   ```
2. Start frontend:
   ```bash
   cd frontend && npm run dev
   ```
3. Open `http://localhost:5173` and upload two CSVs (sample datasets can be generated with `cd core && uv run python ../scripts/prepare_test_datasets.py`).

### Standalone CLI (No Web Stack)
```bash
cd core && uv run python -m matchiq.cli run \
  --dataset-a ../data/test_datasets/01_quick_demo_india/A.csv \
  --dataset-b ../data/test_datasets/01_quick_demo_india/B.csv \
  --mapping ../experiments/synthetic_mapping.json \
  --model matchiq/models/model.pkl \
  --model-card matchiq/models/model_card.json \
  --output /tmp/matchiq_results.csv
```

### Tests & Linting
```bash
cd core && uv run pytest -v
cd core && uv run ruff check .
```

## Limitations
- Synthetic Indian data is cleaner than arbitrary production CRM exports.
- Febrl4 is an Australian benchmark with 4-digit postcodes (rejected by the strict 6-digit Indian PIN normalizer).
- Unstructured product-description datasets (e.g., Abt-Buy) are out of scope for the tabular feature set.
- User uploads without ground truth report calibrated confidence distributions and review rates rather than true accuracy.
- `block_tfidf_knn` is disabled by default in the web runner (`MATCHIQ_ENABLE_TFIDF=false`) to stay within Render's 512 MB RAM ceiling.
