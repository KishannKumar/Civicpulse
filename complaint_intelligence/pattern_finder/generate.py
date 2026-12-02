"""Synthetic scenario simulation; no actual complaints or NYC incident labels."""
import argparse,csv,random,math,json
from datetime import datetime,timedelta
from collections import Counter
from pathlib import Path
from .features import ROOT,load_config,load_compatibility,CATEGORIES

PHRASES={
'blocked_drain':['the roadside drain is clogged','water cannot get through the gutter','leaves and debris cover the drain opening','the culvert seems obstructed','the drain is full and not flowing','there is standing dirty water inside the channel','the inlet has silted up','the grate is packed with litter'],
'flooding':['water is covering the road','the lane is submerged after rain','a pool of water blocks access','rainwater is spilling across the pavement','the water level has risen onto the footpath','vehicles are passing through deep water','the driveway is inundated','water has collected across the junction'],
'pothole':['there is a deep hole in the asphalt','the road has a broken patch','a crater is damaging tyres','the pavement surface has collapsed','there is a depression in the driving lane','a section of tarmac has broken away','the road surface is badly damaged','a water filled hole is hard to see'],
'illegal_dumping':['bags of rubbish have been left outside','someone dumped bulky waste by the road','there is a heap of discarded material','uncollected refuse is piling up','trash has been tipped onto the verge','old furniture and plastic are scattered around','a pile of mixed waste is beside the access road','rubbish is accumulating near the walkway'],
'streetlight_out':['the street lamp is not working','the road is dark because a light is out','a lamp post does not switch on at night','the light keeps flickering and goes off','the street lighting has failed','one of the roadside lights is dead','the walkway is unlit after sunset','the lamp near the entrance is off'],
'bad_odour':['there is a strong foul smell','a sewage like smell is coming from outside','the area smells rotten','a bad smell is drifting along the road','the stench is noticeable near the pavement','there is a persistent unpleasant odour','a sour smell is bothering people passing by','the air smells of stagnant waste']}
SITES=['near the shop entrance','beside the service lane','by the junction','opposite the parking area','near the bus stop','along the access road','beside the footpath','behind the row of shops','next to a driveway','near the roadside verge']
DETAILS=['plastic bags nearby','water sitting on the surface','a concrete cover nearby','brown residue on the ground','a patch of wet pavement','a damaged curb','leaves scattered around','a metal grate nearby','a bend in the road','no obvious source visible','a narrow passage','a nearby wall']
STYLES=['{p} {s}. {d}. Please check.','Hi, {p} {s} and I noticed {d}.','{s}: {p}. Also {d}.','Could someone look at this? {p} {s}.','{p}. Location {s}.','Noticed {d} {s}; {p}.','{p} {s}, pls help','Reporting an issue {s}. {p}.']

def offset(lat,lon,e,n):
    return round(lat+n/111195,7),round(lon+e/(111195*math.cos(math.radians(lat))),7)

def write_csv(path,rows):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

def generate(cfg):
    rng=random.Random(cfg['seed']); rows=[]; labels=[]; cats=list(CATEGORIES)
    start=datetime.fromisoformat(cfg['start_date']); blocks=cfg['blocks_per_region']
    def category(): return rng.choices(cats,weights=[cfg['category_weights'][c] for c in cats])[0]
    for region,anchors in cfg['anchors'].items():
        for b in range(blocks):
            family=f'{region}-{b:03d}'; town,lat,lon=rng.choice(anchors)
            lat,lon=offset(lat,lon,rng.uniform(-160,160),rng.uniform(-160,160))
            base=start+timedelta(days=rng.uniform(0,cfg['span_days']))
            primary=category(); site=rng.choice(SITES); detail=rng.choice(DETAILS)
            sizes=rng.choice([(2,2,1),(3,1,1),(2,1,2),(1,3,1),(4,1)])
            recurrence=len(sizes)>1 and rng.random()<cfg['recurrence_fraction']
            first_end=base+timedelta(hours=rng.uniform(80,190)) if recurrence else None
            for j,count in enumerate(sizes):
                inc=f'{family}-{j}'; is_recur=recurrence and j==1
                if j==0 or is_recur:
                    c=primary; elat,elon=lat,lon; esite,edetail=site,detail
                    t=base if j==0 else first_end+timedelta(hours=rng.uniform(12,240))
                else:
                    c=primary if rng.random()<.55 else category()
                    near=rng.random()<cfg['nearby_negative_fraction']
                    radius=rng.uniform(5,160) if near else rng.uniform(250,380)
                    angle=rng.uniform(0,2*math.pi); elat,elon=offset(lat,lon,radius*math.cos(angle),radius*math.sin(angle))
                    t=base+timedelta(hours=rng.uniform(-24,72) if near else rng.uniform(100,360))
                    esite=site if rng.random()<.65 else rng.choice(SITES); edetail=detail if rng.random()<.45 else rng.choice(DETAILS)
                times=sorted(t+timedelta(hours=rng.uniform(0, (rng.choice(cfg['report_delay_hours_choices']) if rng.random()<cfg['outlier_report_fraction'] else rng.choice(cfg['report_delay_hours_choices'][:-1])))) for _ in range(count))
                # First incident in a recurrence closes only after all its reports.
                if j==0 and recurrence:
                    first_end=max(first_end,max(times)+timedelta(hours=2)); closed=first_end
                else: closed=max(times)+timedelta(hours=rng.uniform(2,120)) if rng.random()<cfg['resolved_fraction'] else None
                for k,stamp in enumerate(times):
                    cc=c
                    if k and rng.random()<cfg['cross_category_fraction']:
                        cc=rng.choice(cfg['scenario_categories'][c])
                    # Spread overlaps across positive and negative pairs; occasional long-range positive.
                    spread=rng.choice(cfg['report_spread_m_choices'] if rng.random()<cfg['outlier_report_fraction'] else cfg['report_spread_m_choices'][:-1]); angle=rng.uniform(0,2*math.pi); rad=rng.uniform(0,spread)
                    la,lo=offset(elat,elon,rad*math.cos(angle),rad*math.sin(angle))
                    desc=rng.choice(STYLES).format(p=rng.choice(PHRASES[cc]),s=esite if rng.random()<.65 else rng.choice(SITES),d=edetail if rng.random()<.65 else rng.choice(DETAILS))
                    if rng.random()<.5: desc=desc[0].upper()+desc[1:]
                    rid=f'PF-SYN-{rng.getrandbits(64):016x}'
                    rows.append(dict(complaint_id=rid,description=desc,category=cc,latitude=la,longitude=lo,created_at=stamp.isoformat(),status='resolved' if closed else 'submitted',resolved_at=closed.isoformat() if closed else '',data_origin='synthetic'))
                    labels.append(dict(complaint_id=rid,ground_truth_incident_id=inc,split_family=family,region=region,town=town,recurrence_of=f'{family}-0' if is_recur else ''))
    rng.shuffle(rows); rng.shuffle(labels)
    return rows,labels

def main():
    p=argparse.ArgumentParser(); p.add_argument('--config'); p.add_argument('--root',type=Path,default=ROOT); a=p.parse_args(); cfg=load_config(a.config)
    rows,labels=generate(cfg)
    write_csv(a.root/'datasets/synthetic/pattern_complaints.csv',rows); write_csv(a.root/'datasets/evaluation/pattern_incident_labels.csv',labels)
    print(json.dumps({'complaints':len(rows),'regions':Counter(x['region'] for x in labels),'incidents':len(set(x['ground_truth_incident_id'] for x in labels)),'categories':Counter(x['category'] for x in rows)},indent=2))
if __name__=='__main__': main()
