"""Derive administrative closure benchmarks from real selected NYC 311 records."""
import csv, json, math, hashlib
from collections import defaultdict, Counter
from datetime import datetime, timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CUTOFF=datetime(2026,2,1,tzinfo=timezone.utc)
END=datetime(2026,3,1,tzinfo=timezone.utc)
def dt(s):
    t=datetime.fromisoformat(s.replace('Z','+00:00'))
    if t.tzinfo is None: raise ValueError('timezone missing')
    return t.astimezone(timezone.utc)
def quantile(a,q):
    a=sorted(a); i=(len(a)-1)*q; lo=math.floor(i); hi=math.ceil(i)
    return a[lo]+(a[hi]-a[lo])*(i-lo)
def stats(a):
    return dict(n=len(a),p50_hours=round(quantile(a,.5),4),p90_hours=round(quantile(a,.9),4))
def build(path):
    all_d=defaultdict(list); train=defaultdict(list); test=defaultdict(list); counts=Counter(); missing=Counter(); seen=set(); ambiguous=0; rows=[]
    with path.open(encoding='utf-8-sig',newline='') as f:
        for r in csv.DictReader(f):
            if r['unique_key'] in seen: raise ValueError('duplicate complaint ID')
            seen.add(r['unique_key']); cat=r['category']; counts[cat]+=1
            if 'Catch Basin Clogged/Flooding' in r['descriptor']: ambiguous+=1
            created=dt(r['created_date']); rows.append(created)
            try:
                if r['status'].lower()!='closed': raise ValueError('not closed')
                closed=dt(r['closed_date']); hours=(closed-created).total_seconds()/3600
                if hours<0: raise ValueError('negative duration')
            except (ValueError,TypeError): missing[cat]+=1; continue
            all_d[cat].append(hours)
            if created<CUTOFF and closed<CUTOFF: train[cat].append(hours)
            if CUTOFF<=created<END: test[cat].append(hours)
    results={}
    for cat in sorted(counts):
        a=stats(all_d[cat]); b=stats(train[cat]); t=test[cat]
        results[cat]={**a,'reports':counts[cat],'without_valid_closure':missing[cat],'early_closed_by_cutoff':b,'february_observed_closed':{**stats(t),'within_early_p90_fraction':round(sum(v<=b['p90_hours'] for v in t)/len(t),4)}}
    return {'dataset':'Selected Brooklyn NYC 311 complaints, corrected mapping v1','source_url':'https://data.cityofnewyork.us/Social-Services/311-Service-Requests-from-2020-to-Present/erm2-nwe9','sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'records':len(seen),'created_min':min(rows).isoformat(),'created_max':max(rows).isoformat(),'ambiguous_catch_basin_or_flooding':ambiguous,'cutoff':CUTOFF.isoformat(),'february_end':END.isoformat(),'categories':results,'limitations':['Selected Brooklyn records, not representative Penang service times.','Closed-only durations have selection/censoring bias; closure is not a verified repair.','February comparison is descriptive, not urgency validation; later observed closure times may be included.','No urgency labels or officer-confirmed severity. Full sample quantiles used as descriptive backlog reference, not SLA.','Source timestamps as supplied; timezone normalization not independently verified.']}
if __name__=='__main__':
    r=build(ROOT/'datasets/nyc/nyc311_civicpulse_corrected.csv'); dest=ROOT/'docs/priority_evidence.json'; dest.write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8'); print(f"Analysed {r['records']} real NYC complaints; saved {dest}")
