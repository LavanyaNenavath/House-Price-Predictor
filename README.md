# Housing Price Intelligence

**Lavanya Nenavath | Data analytics & machine learning portfolio**

An educational, reproducible US housing-data analysis and interactive regression explorer. This upgraded version of House Price Predictor combines Python, SQL, model evaluation and a browser-based scenario dashboard.

[Open dashboard locally](index.html) · [Analysis findings](reports/INSIGHTS.md) · [Notebook](HousePricePredictor.ipynb) · [Model comparison](reports/model_comparison.csv)

![Model comparison and income-quartile analysis](reports/analysis_summary.png)

## Project objective

Investigate how area-level housing characteristics relate to recorded prices, compare regression methods against a mean baseline, and create a transparent scenario tool that explains changes in estimated price.

## Verified results

| Metric | Result |
|---|---:|
| Valid records in checked-in CSV | 200 |
| Median observed price | $1.20 million |
| Selected model | Ridge regression |
| 5-fold training CV MAE | $87,461 |
| Held-out MAE | $79,024 |
| Held-out RMSE | $104,685 |
| Held-out R² | 0.887 |
| Observed interval coverage | 82.5% (33 of 40 test records) |

The earlier README described a 5,000-row dataset, but the actual checked-in HousingDataset.csv contains 200 rows. These results are computed from that file. R² measures explained variance on the held-out sample; it is not prediction accuracy.

## Key findings

- The top area-income quartile has a mean recorded price of $1,424,512, versus $918,987 in the lowest quartile: a difference of $505,525. This is an association, not a causal effect.
- Ridge regression and ordinary linear regression perform similarly, and both outperform the mean baseline and tree-model benchmarks on the shared training CV folds.
- The estimator exposes linear feature contributions, observed input ranges, and a calibrated uncertainty range. The observed test coverage falls below the nominal 90% target.

## How to use

### Interactive dashboard

Open `index.html` in a web browser. No server, API, or package installation is required to use the packaged results. Change the five fields, compare the estimated price with the typical scenario, and explore the analysis charts. It runs locally in JavaScript.

To host the static dashboard with GitHub Pages, publish the repository root from its main branch. This repository does not require a deployed Python server.

### Reproduce the Python and SQL analysis

From the repository root, retain the original `HousingDataset.csv` file. Install Python 3.10+ and run:

```bash
python -m pip install -r requirements.txt
python src/train.py
python -m unittest discover -s tests -v
```

To explore the notebook, install Jupyter separately (`python -m pip install notebook`), then run `jupyter notebook HousePricePredictor.ipynb` from the project root.

The script automatically regenerates the dashboard model data, reports, plots and SQL summary CSV. A custom CSV of the same schema can also be passed with `python src/train.py --data path/to/file.csv`.

## Data and methodology

- Source: the repository's existing USA Housing educational dataset (`HousingDataset.csv`); its original redistribution rights have not been verified. The upgrade does not repackage the source CSV or addresses.
- Features: average area income, average area house age, average number of rooms, average number of bedrooms, and area population. Target: recorded price (USD).
- Validate completeness, numeric ranges and consistency; remove duplicate numeric rows; exclude addresses from modeling.
- Split with seed 42 into 120 training, 40 calibration and 40 held-out test rows.
- Compare mean baseline, linear regression, ridge regression, random forest and gradient boosting using five-fold cross-validation on training only.
- Choose the lowest CV MAE among the portable, interpretable linear-family models. Fit on training, calibrate with absolute residuals, evaluate the held-out test once.
- Use SQLite window functions (NTILE) for area-income quartiles. Export aggregate data, model coefficients and metrics, not individual observations.

## Files

| Path | Purpose |
|---|---|
| `index.html`, `assets/` | Interactive responsive dashboard and model data |
| `HousePricePredictor.ipynb` | Reproducible exploratory notebook |
| `src/train.py` | Cleaning, model benchmarking, validation and export |
| `sql/income_segments.sql` | Income-quartile aggregation |
| `reports/` | Findings, charts, model metrics and aggregate CSVs |
| `tests/test_project.py` | Data-cleaning, quantile and export consistency tests |
| `HousingDataset.csv` | Existing input data (not included in the upgrade package) |

## Limitations

This small educational dataset lacks dates, detailed property information and independent market validation. Input values are area-level averages, not individual property specifications. The split-conformal interval targets 90% marginal coverage under exchangeability, not guaranteed coverage for every prediction. No appraisal, investment recommendation, or live market valuation is provided.

The original PDF can remain as historical documentation; the regenerated findings and metrics in reports/ supersede earlier numbers. This portfolio upgrade was developed with AI assistance; review and run the code before presenting it in interviews.

Original repository license: MIT (see existing LICENSE). The dataset may have separate terms.
