"""Descriptive NYC 311 analysis; not Penang ground truth."""
import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.neighbors import BallTree

ROOT = Path(__file__).resolve().parents[1]
RADIUS_M = 6371000.0


def quantiles(values):
    a = np.asarray(values, dtype=float)
    a = a[np.isfinite(a)]
    return {"n": int(len(a)), **{k: round(float(np.quantile(a, q)), 4) if len(a) else None
            for k, q in [("p25", .25), ("median", .5), ("p75", .75), ("p90", .9)]}}


def analyse(path):
    df = pd.read_csv(path)
    df['created'] = pd.to_datetime(df.created_date, utc=True, errors='coerce')
    df['closed'] = pd.to_datetime(df.closed_date, utc=True, errors='coerce')
    if df.unique_key.duplicated().any() or df.created.isna().any():
        raise ValueError('Duplicate IDs or invalid creation dates; review source before analysis.')
    geo = df.valid_coordinates.eq(True) & df.latitude.between(-90, 90) & df.longitude.between(-180, 180)
    duration = (df.closed - df.created).dt.total_seconds()/86400
    closed = df.status.eq('Closed') & duration.ge(0) & duration.notna()
    df['closure_days'] = duration.where(closed)
    df['geo_ok'] = geo
    by_category = {}
    for category, group in df.groupby('category'):
        by_category[category] = {'n': int(len(group)), 'with_coordinates': int(group.geo_ok.sum()),
          'not_marked_closed': int((group.status != 'Closed').sum()),
          'closure_days': quantiles(group.closure_days.dropna())}
    g = df.loc[geo].reset_index(drop=True)
    if len(g):
        rad = np.radians(g[['latitude', 'longitude']].to_numpy())
        tree = BallTree(rad, metric='haversine')
        ids, dist = tree.query_radius(rad, r=250/RADIUS_M, return_distance=True)
        times = (g.created - g.created.min()).dt.total_seconds().to_numpy()/3600
        cats = g.category.to_numpy()
        # A prior report, not a verified shared incident or recurrence.
        for label in by_category:
            n = 0; closest = []; gaps = []
            for i in np.flatnonzero(cats == label):
                js = ids[i]; dt = times[i] - times[js]
                ok = (dt > 0) & (dt <= 168) & (cats[js] == label)
                if ok.any():
                    candidates = np.flatnonzero(ok)
                    best = candidates[np.argmin(dist[i][candidates])]
                    closest.append(dist[i][best]*RADIUS_M)
                    gaps.append(dt[best]); n += 1
            total = int((cats == label).sum())
            by_category[label]['nearby_prior_same_category_250m_7d'] = {
                'eligible_reports': total, 'reports_with_prior': n,
                'fraction': round(n/total, 4) if total else None,
                'nearest_distance_m': quantiles(closest), 'associated_gap_hours': quantiles(gaps)}
    ambiguous = df.descriptor.str.contains('Catch Basin Clogged/Flooding', case=False, regex=False, na=False)
    return {'records': len(df), 'duplicate_ids': int(df.unique_key.duplicated().sum()),
       'created_min': df.created.min().isoformat(), 'created_max': df.created.max().isoformat(),
       'borough_counts': {k:int(v) for k,v in df.borough.value_counts().items()},
       'valid_coordinates': int(geo.sum()), 'closed_status': int(df.status.eq('Closed').sum()),
       'valid_closed_durations': int(closed.sum()), 'not_marked_closed': int((df.status != 'Closed').sum()),
       'ambiguous_catch_basin_or_flooding': int(ambiguous.sum()),
       'categories': by_category,
       'monthly_counts': pd.crosstab(df.created.dt.strftime('%Y-%m'), df.category).to_dict(orient='index'),
       'limitations': ['Selected Brooklyn records only; category counts are not representative incidence rates.',
         'March is partial; no annual trend inference.', 'Coordinate missingness and address geocoding can bias spatial estimates.',
         'Nearby prior same-category reports do not prove a shared incident or recurrence.',
         'Recorded closure is administrative, not a verified repair or urgency label.',
         'Catch basin clogged/flooding is ambiguous; no automatic relabeling without evidence.',
         'Input timestamps are used as supplied; source timezone normalization is not independently verified.']}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--input', type=Path, default=ROOT/'datasets/nyc/nyc311_civicpulse_corrected.csv')
    parser.add_argument('--output', type=Path, default=ROOT/'docs/nyc_statistics.json')
    args = parser.parse_args()
    result = analyse(args.input)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(f"Analysed {result['records']} records; {result['valid_coordinates']} geocoded.")
    print(f'Saved {args.output}')
