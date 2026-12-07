# NYC descriptive analysis
Run from the project root: `python -m analytics.nyc_statistics`.
Dependencies: pandas, numpy, scikit-learn.
The input is the previously corrected Brooklyn subset (6,941 records); the mapping audit documents the initial category filtering. No existing training or test dataset is changed.
Output: `docs/nyc_statistics.json`.
The spatial analysis finds the nearest earlier same-category report within 250 m and 7 days, conditional on a valid coordinate. These thresholds are exploratory project choices, not validated municipal rules. Proximity is not ground truth for a common incident or recurrence. Closure times are administrative durations, not verified repairs. March is incomplete, and the selected records are not representative of Penang. Retain uncertainty for ambiguous catch-basin/flooding descriptors. Do not use NYC coordinates on Penang dashboards.
