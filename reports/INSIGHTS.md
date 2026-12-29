# Housing price analysis — reproducible results

**Scope:** 200 rows in the current repository file; 200 valid numeric rows. 0 rows rejected. The earlier README mentioned approximately 5,000 records, but the checked-in file contains 200. Addresses are excluded.

- Median observed price: $1,203,923.
- Mean observed price: $1,206,552.
- Mean price in lowest income quartile: $918,987; highest quartile: $1,424,512. This is a descriptive association, not a causal effect.
- Largest model-based interquartile sensitivity: Area income ($295,491 estimated change holding other features fixed).

## Model selection

Fixed seed 42 yields 120 model-training, 40 calibration and 40 test rows. Candidates use the same five training-only CV folds. The portable browser model is selected on CV MAE among the two transparent linear-family candidates. Tree models and the mean baseline are benchmarks; the held-out test is not used for selection.

| Candidate | CV MAE | CV RMSE | Mean CV R² |
|---|---:|---:|---:|
| Ridge regression | $87,461 | $107,098 | 0.916 |
| Linear regression | $87,513 | $107,008 | 0.916 |
| Gradient boosting | $121,161 | $153,575 | 0.828 |
| Random forest | $148,651 | $183,144 | 0.758 |
| Mean baseline | $288,498 | $374,083 | -0.020 |

Selected model: **Ridge regression**.

## Held-out results

| Metric | Result |
|---|---:|
| MAE | $79,024 |
| RMSE | $104,685 |
| R² | 0.887 |
| Observed interval coverage | 82.5% |

A symmetric split-conformal interval is calculated using the finite-sample 90% absolute-calibration-residual quantile. Its half-width is $141,860. The nominal marginal coverage assumes the calibration and future examples are exchangeable; coverage is not a guarantee for a specific home or changed market. The test sample is only 40 rows.

## Limits and responsible use

- The inputs are **area-level averages**, not exact property details. The CSV is a teaching dataset; verify original provenance and redistribution rights before distributing it.
- No dates, coordinates, actual market listings, property area, financing, condition, appraisal or local market trends are supplied.
- The estimate is an educational scenario, not a real appraisal, price recommendation, or evidence for an investment decision. Inputs beyond the observed training ranges are flagged.
- Regression coefficients describe conditional associations; they do not establish causal effects. The browser shows the same exported coefficients as Python.
- A small test sample makes performance sensitive to the split. No external-market validation has been performed.
