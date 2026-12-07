"""Reproducible synthetic radar demo data; no real Penang or NYC locations copied."""
import csv
import json
import math
import random
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path
from uuid import UUID, uuid5

ROOT = Path(__file__).resolve().parents[1]
AS_OF = datetime.fromisoformat('2026-12-08T00:00:00+08:00')
NAMESPACE = UUID('bc2a39d8-a546-46a9-87b9-251bbbf52d51')
ANCHORS = {'island': [('George Town',5.414,100.330),('Air Itam',5.400,100.280),('Bayan Lepas',5.295,100.260)], 'mainland': [('Butterworth',5.396,100.369),('Bukit Mertajam',5.365,100.464),('Nibong Tebal',5.169,100.472)]}
TEXT = {'blocked_drain':['Debris obstructs the roadside drain','Water is stagnant inside the gutter'], 'flooding':['Rainwater covers the access road','Water has collected near the junction'], 'pothole':['A hole has formed in the road surface','Broken asphalt makes the lane uneven'], 'illegal_dumping':['Discarded rubbish is piling up beside the road','Bulky waste has been left near the walkway'], 'streetlight_out':['The street lamp is not operating at night','The roadside light remains off after sunset'], 'bad_odour':['An unpleasant smell persists outdoors','A foul smell is noticeable near the walkway']}

def offset(lat, lon, r, angle):
    return round(lat+r*math.sin(angle)/111195,7), round(lon+r*math.cos(angle)/(111195*math.cos(math.radians(lat))),7)

def sample_quantiles(rng, q):
    values = [0]+[float(q[k]) for k in ('p25','median','p75','p90')]
    values += [values[-1]*1.5]
    levels = [0,.25,.5,.75,.9,1]
    p = rng.random()
    i = next(i for i in range(5) if p <= levels[i+1])
    return values[i]+(values[i+1]-values[i])*(p-levels[i])/(levels[i+1]-levels[i])

def generate(stats, seed=20261208, per_region=300):
    rng=random.Random(seed); rows=[]; metadata=[]
    cats=sorted(TEXT); total=sum(stats['categories'][c]['n'] for c in cats)
    # Equal-category component prevents small NYC categories disappearing from demo.
    weights=[.5/len(cats)+.5*stats['categories'][c]['n']/total for c in cats]
    for region, anchors in ANCHORS.items():
        history={c:[] for c in cats}
        for i in range(per_region):
            c=rng.choices(cats,weights=weights)[0]; s=stats['categories'][c]
            town,lat,lon=rng.choice(anchors)
            stamp=AS_OF-timedelta(days=rng.uniform(0,90))
            near=s['nearby_prior_same_category_250m_7d']
            # Design a repeated-report-like scenario, not a known same incident.
            related=bool(history[c]) and rng.random()<near['fraction']
            if related:
                prior=rng.choice(history[c]); town,lat,lon=prior[:3]
                stamp=prior[3]+timedelta(hours=min(168,sample_quantiles(rng,near['associated_gap_hours'])))
                if stamp>AS_OF: related=False
            if related:
                r=min(250,sample_quantiles(rng,near['nearest_distance_m']))
            else:
                town,lat,lon=rng.choice(anchors); stamp=AS_OF-timedelta(days=rng.uniform(0,90)); r=rng.uniform(0,600)
            lat,lon=offset(lat,lon,r,rng.uniform(0,2*math.pi)); history[c].append((town,lat,lon,stamp))
            duration=sample_quantiles(rng,s['closure_days'])
            closed=stamp+timedelta(days=duration)
            if closed>AS_OF or rng.random()<s['not_marked_closed']/s['n']: closed=None
            uid=str(uuid5(NAMESPACE,f'{seed}:{region}:{i}'))
            rows.append(dict(complaint_id=uid,title='Synthetic '+c.replace('_',' '),description=rng.choice(TEXT[c])+'. Simulated report.',category=c,latitude=lat,longitude=lon,created_at=stamp.isoformat(),status='resolved' if closed else 'submitted',resolved_at=closed.isoformat() if closed else '',data_origin='synthetic',region=region,council='MBPP' if region=='island' else 'MBSP'))
            metadata.append(dict(complaint_id=uid,town_anchor=town,simulated_nearby_report=related))
    return rows,metadata

def write_csv(path, rows):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

def main():
    stats=json.loads((ROOT/'docs/nyc_statistics.json').read_text(encoding='utf-8'))
    rows,meta=generate(stats)
    write_csv(ROOT/'datasets/synthetic/radar_complaints.csv',rows)
    write_csv(ROOT/'datasets/synthetic/radar_scenario_metadata.csv',meta)
    summary={'records':len(rows),'seed':20261208,'as_of':AS_OF.isoformat(),'regions':dict(Counter(r['region'] for r in rows)),'categories':dict(Counter(r['category'] for r in rows)),'statuses':dict(Counter(r['status'] for r in rows)),'simulated_nearby_reports':sum(m['simulated_nearby_report'] for m in meta),'limitations':['Synthetic only; approximate town anchors not verified against roads or council polygons.','Category weights are 50% uniform and 50% selected Brooklyn frequencies, not measured Penang frequencies.','Nearby report fractions, spatial and time quantiles guide simulation; not confirmed incident or recurrence labels.','Closure times use NYC quantiles as a proxy, not verified repair durations.','Never mix with existing training/test datasets or live complaint records.']}
    (ROOT/'docs/radar_dataset_summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    print(json.dumps(summary,indent=2))
if __name__=='__main__': main()
