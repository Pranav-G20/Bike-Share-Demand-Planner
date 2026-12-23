# Bike-Share Demand Planner

An offline-capable forecasting and decision-support system that predicts system-wide hourly bike rentals **24 hours ahead** from daily midnight forecast origins using the UCI Bike Sharing hourly dataset (`data/raw/hour.csv`).

## Demo Video

[![Watch the demo video: the Daily Planning page with the bike-move schedule and hourly forecast](docs/demo/demo-poster.jpg)](docs/demo/bike-share-demo.mp4)

[Watch the 4-minute demo](docs/demo/bike-share-demo.mp4) (MP4, with captions), or [download the sharper version](https://github.com/Pranav-G20/Bike-Share-Demand-Planner/releases/download/v1.0.0/bike-share-demo.mp4) (26 MB). It is a recording of this app, narrated by a computer voice. It covers a normal day, switching models, Christmas Day, the model comparison, a check of the explanations, and what the model knows at midnight.

## Screenshots

**Daily Planning:** when to move bikes, the hourly forecast, and the reasons behind it.

![Daily Planning page with the bike-move schedule beside the hourly rental forecast](docs/screenshots/daily-planning.jpg)

**Model Performance:** how far off each model was, and why LightGBM was chosen.

![Model Performance page comparing the average error of three models](docs/screenshots/model-performance.jpg)

**Trust & Methodology:** what the forecast uses, what was checked, and its known limits.

![Trust and Methodology page with the training, validation and test periods](docs/screenshots/trust-methodology.jpg)

## Project Objective & Constraints

- **Forecasting Horizon & Origin:** Generate 24 hourly forecasts (`hr = 0..23`) at each daily midnight forecast origin (`00:00`).
- **Models Compared:** Seasonal Naive baseline, LightGBM, and Holt-Winters (Exponential Smoothing).
- **Chronological Evaluation:**
  - **Test period:** Final 28 calendar days.
  - **Validation period:** Preceding 28 calendar days (used exclusively for hyperparameter tuning and model selection).
  - **Train period:** All preceding historical days.
- **Strict Leakage Prevention:**
  - Never use future target values (`cnt`) or future weather observations as model inputs.
  - Never use `casual` or `registered` as predictors (they sum directly to `cnt`).
- **Missing Timestamp Handling:** Missing hourly timestamps are preserved as unavailable (`NaN`) and are **never** imputed as zero rentals.
- **Coverage-Aware Metrics:** Evaluation metrics exclude unavailable actual observations and explicitly report actual-observation coverage.
- **Offline Dashboard:** The Streamlit dashboard reads precomputed artifacts from `artifacts/` and never trains models at runtime.

## Architecture

1. `src/data/` — Data loading, schema validation, and hourly timeline reindexing
2. `src/validation/` — Chronological train / validation / test splitting
3. `src/features/` — Leakage-safe calendar, lag, and rolling feature engineering
4. `src/models/` — Seasonal Naive, LightGBM, and Holt-Winters forecasters
5. `src/evaluation/` — Validation hyperparameter tuning, backtesting, and coverage-aware metrics
6. `src/models/` & `src/evaluation/` — Model comparison and champion selection
7. `src/explainability/` — Feature attributions and forecast driver explanations
8. `src/utils/` — Configuration loading, logging, and artifact serialization
9. `app/` — Offline Streamlit + Plotly dashboard

## Folder Structure

```text
Bike-Share-Demand-Planner/
├── app/                      # Streamlit dashboard
├── artifacts/
│   ├── explanations/         # Saved feature attribution artifacts
│   ├── forecasts/            # Saved 24-hour forecast outputs
│   └── metrics/              # Validation/test metrics and model comparisons
├── configs/
│   └── config.yaml           # Central project configuration
├── data/
│   ├── raw/                  # Original UCI Bike Sharing dataset (hour.csv, day.csv)
│   └── processed/            # Validated and feature-engineered datasets
├── docs/                     # Design notes and documentation
├── src/
│   ├── data/
│   ├── evaluation/
│   ├── explainability/
│   ├── features/
│   ├── models/
│   ├── utils/
│   └── validation/
├── tests/                    # Pytest unit and leakage-guard tests
├── .gitignore
├── README.md
└── requirements.txt
```

## Setup (Windows PowerShell)

```powershell
# 1. Create virtual environment (Python 3.11 recommended; use `py -m venv .venv` if using another installed version)
py -3.11 -m venv .venv

# 2. Activate virtual environment
.\.venv\Scripts\Activate.ps1

# 3. Install dependencies
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Running the Implemented Pipeline & Tests

```powershell
# 1. Data ingestion, validation, chronological splitting, and audit report
python -m src.data.split_data

# 2. Origin-aware feature engineering and leakage validation
python -m src.features.feature_pipeline

# 3. Seasonal Naive baseline evaluation
python -m src.models.seasonal_naive

# 4. LightGBM validation tuning, holdout evaluation, and baseline comparison
python -m src.models.lightgbm_model

# 5. Run automated test suite
python -m pytest -v
```

## Running the Dashboard

```bash
python -m streamlit run app/streamlit_app.py
```

The dashboard reads frozen artifacts only; it never trains models. Opening it checks the SHA-256 of each registered artifact (Trust & Methodology page).

## Results (28-day final test, scored once)

| Model | MAE | RMSE |
|---|---|---|
| **LightGBM (selected)** | **40.73** | **65.29** |
| Holt-Winters | 59.27 | 102.18 |
| Seasonal Naive (baseline) | 63.06 | 110.35 |

The model was chosen on the validation window only (2012-11-06 to 2012-12-03). Forecast run time for the full 28 days on a CPU: LightGBM about 0.01 s, Seasonal Naive about 0.07 s, Holt-Winters about 250 s, all under the 10-minute limit. See [WRITEUP.md](WRITEUP.md) for method, leakage rules and limitations.

## Dataset Citation

Fanaee-T, Hadi (2013). Bike Sharing Dataset. UCI Machine Learning Repository. Licensed CC BY 4.0.

## Font

The dashboard uses Public Sans, under the SIL Open Font License ([app/static/OFL.txt](app/static/OFL.txt)).
