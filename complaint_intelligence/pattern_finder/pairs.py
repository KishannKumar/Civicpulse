"""Split scenario families before pairing; retain every eligible hard negative."""
import csv,random
from collections import defaultdict,Counter
from itertools import combinations
from .features import normalize,gate,geometry,features

def read_csv(path):
    with open(path,encoding='utf-8',newline='') as f: return list(csv.DictReader(f))

def split_records(rows,labels,seed=42):
    by_id={r['complaint_id']:r for r in labels}; ids=[r['complaint_id'] for r in rows]
    if len(set(ids))!=len(ids) or len(by_id)!=len(labels) or set(ids)!=set(by_id): raise ValueError('Complaint/label IDs must be unique and aligned')
    by_region=defaultdict(set); family_by_inc={}; region_by_family={}
    for l in labels:
        f=l['split_family']; i=l['ground_truth_incident_id']; reg=l['region']
        if family_by_inc.setdefault(i,f)!=f or region_by_family.setdefault(f,reg)!=reg: raise ValueError('Inconsistent split family')
        by_region[reg].add(f)
    for l in labels:
        parent=l.get('recurrence_of')
        if parent and family_by_inc.get(parent)!=l['split_family']: raise ValueError('Recurrence family mismatch')
    rng=random.Random(seed); allocation={}
    for reg,fs in sorted(by_region.items()):
        fs=sorted(fs); rng.shuffle(fs); n=len(fs)
        if n<5: raise ValueError('Need at least five families per region')
        a=int(n*.6); b=int(n*.8)
        for j,f in enumerate(fs): allocation[f]='train' if j<a else 'validation' if j<b else 'test'
    parts={k:[] for k in ('train','validation','test')}
    for r in rows:
        l=by_id[r['complaint_id']]; parts[allocation[l['split_family']]].append(normalize(r))
    return parts,by_id

def build_pairs(rows,labels,cfg):
    eligible=[]; counts=Counter(); missed=[]
    for a,b in combinations(rows,2):
        ia,ib=a['complaint_id'],b['complaint_id']; y=int(labels[ia]['ground_truth_incident_id']==labels[ib]['ground_truth_incident_id'])
        reason=gate(a,b,cfg); counts['all_positive' if y else 'all_negative']+=1
        if reason:
            if y: missed.append({'a':ia,'b':ib,'label':1,'reason':reason}); counts['missed_positive']+=1
            continue
        eligible.append((a,b,y)); counts['eligible_positive' if y else 'eligible_negative']+=1
    return eligible,dict(counts),missed

def matrix(pairs,encoder,compat):
    import numpy as np
    v=encoder.vectors(r['description'] for a,b,_ in pairs for r in (a,b))
    return np.asarray([features(a,b,v,compat) for a,b,_ in pairs],dtype=float).reshape(-1,6),np.asarray([y for _,_,y in pairs],dtype=int)

if __name__=='__main__':
    import argparse,json
    from pathlib import Path
    from .features import ROOT,load_config
    from .generate import write_csv
    p=argparse.ArgumentParser(); p.add_argument('--config'); p.add_argument('--root',type=Path,default=ROOT); args=p.parse_args(); cfg=load_config(args.config)
    parts,lookup=split_records(read_csv(args.root/'datasets/synthetic/pattern_complaints.csv'),read_csv(args.root/'datasets/evaluation/pattern_incident_labels.csv'),cfg['seed'])
    all_pairs=[]; manifest=[]; report={}
    for k,rows in parts.items():
        ps,c,missed=build_pairs(rows,lookup,cfg)
        manifest.extend(dict(complaint_id=r['complaint_id'],partition=k) for r in rows)
        all_pairs.extend(dict(partition=k,a=a['complaint_id'],b=b['complaint_id'],label=y) for a,b,y in ps)
        report[k]={'complaints':len(rows),'incidents':len({lookup[r['complaint_id']]['ground_truth_incident_id'] for r in rows}),'counts':c,'candidate_filter_recall':c.get('eligible_positive',0)/max(1,c.get('all_positive',0))}
    out=args.root/'datasets/evaluation'; write_csv(out/'pattern_pairs.csv',all_pairs); write_csv(out/'pattern_split_manifest.csv',manifest)
    (out/'pattern_candidate_audit.json').write_text(json.dumps(report,indent=2),encoding='utf-8'); print(json.dumps(report,indent=2))
