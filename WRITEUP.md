# Bike-Share Demand Planner: One-Page Write-up

**Goal.** At midnight, forecast system-wide rentals for each of the next 24 hours so staff can move bikes before peaks, with explanations an operator can follow.

**Data and split.** UCI Bike Sharing hourly data (17,379 rows, 165 hours missing). Chronological split: train to 2012-11-05; validation 2012-11-06 to 2012-12-03 (28 days); test 2012-12-04 to 2012-12-31 (28 days). Missing hours stay NaN and are never filled with zero.

**Inputs and leakage rules.** Origin is midnight; only rows with timestamp before the origin are used. Inputs are calendar fields known in advance plus demand lags of at least 24 hours and a rolling same-hour average. `cnt`, `casual`, `registered` and all weather columns are excluded (no same-day or forecast weather exists in the data, so weather is left out entirely). A validation check fails if a forbidden column appears.

**Models compared.** Seasonal Naive (same hour last week), LightGBM (14 features), and Holt-Winters (168 h seasonality). LightGBM was tuned over 3 configurations on validation only; Config C was selected on lowest validation MAE.

**Results.** Validation MAE: LightGBM 49.72. Final test (scored once): MAE / RMSE of LightGBM 40.73 / 65.29, Holt-Winters 59.27 / 102.18, Seasonal Naive 63.06 / 110.35. Run time for the 28-day forecast is far below 10 minutes on a CPU (Holt-Winters about 250 s, LightGBM about 0.01 s).

**Explanations.** LightGBM uses exact tree contributions that sum to the prediction; Holt-Winters uses level, trend and seasonal parts; Seasonal Naive names the source hours. Each day is compared with similar recent days, a reliability flag is attached, and text comes from fixed templates with banned-term checks. Uncertainty is stated through rule-based flags, not prediction intervals.

**Limitations.**
- Holt-Winters did not converge within its iteration limit.
- No weather input, so weather-driven swings are not explained.
- Test data is loaded by the same scripts that train; tuning on it is not blocked in code, only avoided by procedure.
- Explanation text is not machine-validated against the facts.
- Reliability flags are heuristics.

**Production notes.** Retrain weekly on a rolling window, track MAE against the baseline, and keep the move-by recommendation a rule, not a model.
