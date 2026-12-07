# Civic Risk Radar — initial implementation

## Run
From the CivicPulse root, with the existing virtual environment active:

```powershell
python -m analytics.penang_supplement
python -m analytics.civic_risk_radar
python -m pytest -q tests/test_civic_risk_radar.py
```

The generator reads the existing `docs/nyc_statistics.json`; it writes only the new radar CSVs and dataset summary. It does not change the original pattern finder dataset, labels or models. The 600 complaints have deterministic UUIDs, synthetic provenance and approximate town anchors, not verified addresses. Do not insert these into the live complaints table. The synthetic sampling uses a 50/50 blend of uniform category weights and selected Brooklyn category proportions, NYC closure duration quantiles, and approximate nearby reporting fractions and distance/time quantiles. The 287 ambiguous catch basin records remain a limitation. All simulation choices are provisional; neither the synthetic categories nor council labels establish real-world incidence or geographic boundaries.

## Backend interface

```python
from analytics.civic_risk_radar import detect_hotspots
result = detect_hotspots(complaints, window_days=30, eps_m=250, min_samples=3)
```

Pass dictionaries containing `complaint_id`, `category`, `latitude`, `longitude`, `created_at` (timezone-aware), `status`, `data_origin`, optional `resolved_at` and `region`. Only pass authorized, in-scope complaints to this function; actual Penang boundary validation is an upstream responsibility. Missing region is grouped separately. NYC data is rejected; synthetic, resident_submission and municipal_record are never clustered together. DBSCAN uses radians and eps in metres divided by Earth radius. The defaults (250m, 3 complaints, 30 days) are provisional design settings. The historical demo explicitly uses 2026-12-08 00:00 MYT; live calls default to the current UTC timestamp. The CLI uses the historical demo snapshot unless `--as-of` is specified.

Output: `hotspots` with center, counts, categories, complaint IDs, attention score and review flag; eligible, isolated and excluded report counts. Score = 50*min(report_count/10,1) + 30*min(active_count/10,1) + 20*recent_count/report_count. Recent means last 7 days (or the configured shorter window). Low <40, moderate 40–69.99, high >=70. These are area attention heuristics, NOT Aqil's complaint urgency, calibrated risks, or forecasts. A DBSCAN cluster can extend past 250m because of chaining; counts are reports, not incidents. Current status is not a complete historical status history. No inference of causation or verified repairs is made.

Initial execution: 600 synthetic reports, 214 in the 30-day window, 12 hotspots, 15 isolated reports. Eight targeted tests passed in the authoring environment (Python 3, scikit-learn 1.8). The complete local project suite and website integration have not been tested. No existing backend or frontend files are changed. Review and integrate through an officer-authorized backend endpoint later.
