# Apply the project upgrade

1. Extract this ZIP into a temporary folder.
2. Copy the extracted contents into your existing House-Price-Predictor project folder. Replace README.md and HousePricePredictor.ipynb when prompted. Keep your original HousingDataset.csv and LICENSE.
3. Double-click index.html. Move the sliders to try the estimator; reset restores the typical scenario.
4. Upload the changed files and new directories to the existing GitHub repository. Do not create a second repository. Do not upload raw data from this package (none is included).
5. Optional: deploy the static dashboard using GitHub Pages from main / (root). See README for rerunning the Python and SQL analysis.

## Interview preparation

- Why a mean baseline? It shows whether a model improves on a simple constant prediction.
- Why separate train/calibration/test? Model fitting, interval calibration, and final evaluation have separate roles.
- Why ridge? Regularization reduces sensitivity to large coefficients; it narrowly won CV MAE among the interpretable candidates.
- What does MAE mean? Predictions differ from held-out recorded price by about $79,024 in absolute value on average.
- What does R² mean? On this small held-out sample, the model explains approximately 88.7% of the variance in observed prices relative to a constant-mean benchmark. This is not 88.7% accuracy.
- Why SQL quartiles? They summarize observed price differences by income segment, allowing descriptive business questions independent of the estimator.
- What are the limitations? Only 200 records, area-level averages, no dates or external validation, no real appraisal, and observed interval coverage of 82.5% on 40 test rows.
