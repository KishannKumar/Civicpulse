"""Observed report hotspots, not predictive hazard forecasts or official urgency."""
import csv
import json
import math
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from hashlib import sha256
import numpy as np
from sklearn.cluster import DBSCAN

ROOT=Path(__file__).resolve().parents[1]
RADIUS_M=6371000.0
CATEGORIES={'blocked_drain','flooding','pothole','illegal_dumping','streetlight_out','bad_odour'}
ORIGINS={'synthetic','resident_submission','municipal_record'}
STATUSES={'submitted','under_review','in_progress','resolved','rejected'}

def timestamp(value):
    t=value if isinstance(value,datetime) else datetime.fromisoformat(str(value).replace('Z','+00:00'))
    if t.tzinfo is None or t.utcoffset() is None: raise ValueError('Timezone required')
    return t.astimezone(timezone.utc)

def detect_hotspots(complaints, *, as_of=None, window_days=30, eps_m=250, min_samples=3):
    """Accept complaint dicts from database/API. Never join synthetic/live sources."""
    end=timestamp(as_of) if as_of is not None else datetime.now(timezone.utc)
    if not (math.isfinite(eps_m) and 0<eps_m<=5000 and isinstance(min_samples,int) and min_samples>=2 and isinstance(window_days,int) and 1<=window_days<=365):
        raise ValueError('Invalid DBSCAN/window settings')
    start=end-timedelta(days=window_days); groups=defaultdict(list); excluded=Counter(); seen=set()
    for raw in complaints:
        try:
            rid=str(raw['complaint_id']); origin=raw['data_origin']; region=raw.get('region') or 'unknown'
            if origin not in ORIGINS: excluded['unsupported_origin']+=1; continue
            if region not in ('island','mainland','unknown'): excluded['invalid_region']+=1; continue
            if raw['category'] not in CATEGORIES or raw.get('status') not in STATUSES or not rid.strip() or raw['complaint_id'] is None: raise ValueError('invalid fields')
            created=timestamp(raw['created_at'])
            if not start<=created<=end: excluded['outside_window']+=1; continue
            lat,lon=float(raw['latitude']),float(raw['longitude'])
            if not (-90<=lat<=90 and -180<=lon<=180): raise ValueError('invalid coordinates')
            if raw['status']=='rejected': excluded['rejected']+=1; continue
            if (origin,rid) in seen: excluded['duplicate_id']+=1; continue
            resolved_at=timestamp(raw['resolved_at']) if raw.get('resolved_at') else None
            if resolved_at and resolved_at<created: raise ValueError('invalid closure')
            active=raw['status']!='resolved' or (resolved_at is not None and resolved_at>end)
            groups[(origin,region)].append(dict(id=rid,latitude=lat,longitude=lon,category=raw['category'],created=created,active=active))
            seen.add((origin,rid))
        except (ValueError,TypeError,KeyError,OverflowError): excluded['invalid_or_missing_fields']+=1
    hotspots=[]; isolated=0; eligible=0
    for (origin,region),rows in sorted(groups.items()):
        rows.sort(key=lambda r:r['id']); eligible+=len(rows)
        coords=np.array([[r['latitude'],r['longitude']] for r in rows]); labels=DBSCAN(eps=eps_m/RADIUS_M,min_samples=min_samples,metric='haversine',algorithm='ball_tree').fit_predict(np.radians(coords))
        isolated+=int(np.sum(labels==-1))
        for label in sorted(set(labels)-{-1}):
            indexes=np.where(labels==label)[0]; cluster=[rows[i] for i in indexes]; n=len(cluster); active=sum(r['active'] for r in cluster); recent=sum(r['created']>=end-timedelta(days=min(7,window_days)) for r in cluster)
            # Score is an unvalidated attention heuristic, distinct from Aqil's urgency.
            factors={'volume':round(50*min(n/10,1),2),'active_reports':round(30*min(active/10,1),2),'recent_fraction':round(20*recent/n,2)}
            score=round(sum(factors.values()),2); ids=[r['id'] for r in cluster]; counts=Counter(r['category'] for r in cluster)
            center=np.mean(coords[indexes],axis=0)
            hotspots.append({'hotspot_id':'HR-'+sha256((origin+'|'+region+'|'+'|'.join(ids)).encode()).hexdigest()[:12],'data_origin':origin,'region':region,'center':{'latitude':round(float(center[0]),7),'longitude':round(float(center[1]),7)},'report_count':n,'active_count':active,'recent_count':recent,'category_counts':dict(sorted(counts.items())),'dominant_categories':sorted(c for c,k in counts.items() if k==max(counts.values())),'attention_score':score,'attention_level':'high' if score>=70 else 'moderate' if score>=40 else 'low','score_components':factors,'complaint_ids':ids,'review_required':True})
    hotspots.sort(key=lambda h:(-h['attention_score'],h['hotspot_id']))
    return {'schema_version':'1.0.0','algorithm':'DBSCAN_haversine','as_of':end.isoformat(),'window_start':start.isoformat(),'window_days':window_days,'eps_m':eps_m,'min_samples':min_samples,'eligible_reports':eligible,'isolated_reports':isolated,'excluded':dict(excluded),'hotspot_count':len(hotspots),'hotspots':hotspots,'limitations':['Observed complaint concentrations, not verified physical hazards or future forecasts.','Attention scores are provisional rules, not calibrated probabilities or complaint urgency.','Council membership must be validated upstream; region unknown is separate.','Synthetic, resident and municipal records are clustered separately.','Report count is not unique incident count; DBSCAN clusters may extend beyond eps through density chaining.']}

def main():
    import argparse
    p=argparse.ArgumentParser(); p.add_argument('--input',type=Path,default=ROOT/'datasets/synthetic/radar_complaints.csv'); p.add_argument('--as-of',default='2026-12-08T00:00:00+08:00'); p.add_argument('--window-days',type=int,default=30); p.add_argument('--eps-m',type=float,default=250); p.add_argument('--min-samples',type=int,default=3); a=p.parse_args()
    with a.input.open(encoding='utf-8',newline='') as f: result=detect_hotspots(csv.DictReader(f),as_of=a.as_of,window_days=a.window_days,eps_m=a.eps_m,min_samples=a.min_samples)
    dest=ROOT/'docs/radar_demo_output.json'; dest.write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(f"Eligible: {result['eligible_reports']}; hotspots: {result['hotspot_count']}; isolated: {result['isolated_reports']}")
    for h in result['hotspots'][:8]: print(f"{h['region']} | {h['report_count']} reports | {h['attention_score']}/100 | {h['attention_level']}")
    print(f'Saved {dest}')
if __name__=='__main__': main()
