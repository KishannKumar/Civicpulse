"""Incident-first synthetic benchmark; development and final test are separate commands."""
import argparse, csv, hashlib, json, math, re
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
from .detector import ComebackDetector, load_settings, clean, parse_time, distance_m
ROOT=Path(__file__).resolve().parents[2]

class SmokeEncoder:
    """Deterministic lexical test double; NOT MiniLM or a production fallback."""
    def vectors(self,texts):
        result={}
        for t in set(texts):
            v=np.zeros(512)
            for w in re.findall(r'\w+',t.casefold()): v[int(hashlib.sha256(w.encode()).hexdigest()[:8],16)%512]+=1
            result[t]=v/max(1,np.linalg.norm(v))
        return result

def read_csv(path):
    with open(path,encoding='utf-8',newline='') as f: return list(csv.DictReader(f))

def load_data(root=ROOT):
    paths=[root/'datasets/synthetic/pattern_complaints.csv',root/'datasets/evaluation/pattern_incident_labels.csv',root/'datasets/evaluation/pattern_split_manifest.csv']
    rows,labels,manifest=map(read_csv,paths)
    def unique(rs):
        d={r['complaint_id']:r for r in rs}
        if len(d)!=len(rs): raise ValueError('Duplicate complaint ID in benchmark')
        return d
    lookup=unique(labels); split=unique(manifest); data=unique(rows)
    if set(data)!=set(lookup) or set(data)!=set(split): raise ValueError('Dataset IDs differ')
    partitions=defaultdict(list); families={}; incident_splits={}; parents={}
    for rid,r in data.items():
        if r['data_origin']!='synthetic': raise ValueError('Synthetic benchmark only')
        l=lookup[rid]; p=split[rid]['partition']; gid=l['ground_truth_incident_id']; fam=l['split_family']
        if p not in ('train','validation','test'): raise ValueError('Unknown partition')
        if families.setdefault(fam,p)!=p or incident_splits.setdefault(gid,p)!=p: raise ValueError('Split leakage')
        if parents.setdefault(gid,l['recurrence_of'])!=l['recurrence_of']: raise ValueError('Inconsistent recurrence labels')
        partitions[p].append(r)
    for gid,parent in parents.items():
        if parent and (parent not in incident_splits or incident_splits[parent]!=incident_splits[gid] or parent==gid): raise ValueError('Invalid recurrence family')
    fingerprints={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    return partitions,lookup,fingerprints

def cases(rows,labels,grouped):
    by=defaultdict(list)
    for r in rows: by[labels[r['complaint_id']]['ground_truth_incident_id']].append(r)
    # One first complaint per incident; group-free inference never receives truth IDs.
    for gid,rs in sorted(by.items()):
        query=min(rs,key=lambda r:(parse_time(r['created_at']),r['complaint_id']))
        now=parse_time(query['created_at']); parent=labels[query['complaint_id']]['recurrence_of']
        history=[r for r in rows if parse_time(r['created_at'])<=now and r['complaint_id']!=query['complaint_id']]
        def add(r):
            return dict(r,incident_id=labels[r['complaint_id']]['ground_truth_incident_id'],incident_id_verified=True) if grouped else dict(r)
        # Reference time from latest prior closure, if all previously observed parent reports closed.
        parent_rows=[r for r in history if labels[r['complaint_id']]['ground_truth_incident_id']==parent]
        closed=[r for r in parent_rows if r['status']=='resolved' and r['resolved_at'] and parse_time(r['resolved_at'])<now]
        gap=(now-max(parse_time(r['resolved_at']) for r in closed)).total_seconds()/86400 if closed else None
        # Hard-negative subset independent of selected threshold: any resolved report within 250m.
        challenge=any(r['status']=='resolved' and r['resolved_at'] and parse_time(r['resolved_at'])<now and distance_m(float(query['latitude']),float(query['longitude']),float(r['latitude']),float(r['longitude']))<=250 for r in history)
        yield gid,add(query),[add(r) for r in history],parent,gap,challenge

def metrics(rows):
    tp=sum(r['truth'] and r['predicted'] for r in rows); fp=sum(not r['truth'] and r['predicted'] for r in rows)
    fn=sum(r['truth'] and not r['predicted'] for r in rows); tn=len(rows)-tp-fp-fn
    def div(a,b): return a/b if b else None
    return {'n':len(rows),'positive':tp+fn,'negative':tn+fp,'precision':div(tp,tp+fp),'recall':div(tp,tp+fn),'f1':div(2*tp,2*tp+fp+fn),'confusion_matrix':[[tn,fp],[fn,tp]],'accuracy':div(tp+tn,len(rows))}

def evaluate(rows,labels,cfg,encoder=None,grouped=False):
    detector=ComebackDetector(cfg,encoder,'lexical_smoke_only' if encoder else None); results=[]
    for gid,q,history,parent,gap,challenge in cases(rows,labels,grouped):
        output=detector.detect(q,history)
        if any('Semantic encoder unavailable' in w for w in output['warnings']): raise RuntimeError('Semantic encoder failed; evaluation aborted rather than reporting false negatives')
        eligible={labels[r]['ground_truth_incident_id'] for r in output['eligible_record_ids']}
        accepted=[c for c in output['previous_incident_candidates'] if c['decision']=='potential_recurrence']
        retrieved=list(dict.fromkeys(labels[c['representative_complaint_id']]['ground_truth_incident_id'] for c in accepted))
        result={'incident_id':gid,'query_id':q['complaint_id'],'category':q['category'],'truth':bool(parent),'parent':parent or None,'predicted':output['recurrence_status']=='potential_recurrence','status':output['recurrence_status'],'score':output['matching_score'],'candidate_recalled':bool(parent and parent in eligible),'retrieved_incidents':retrieved,'parent_retrieved':bool(parent and parent in retrieved),'parent_top1':bool(parent and retrieved and retrieved[0]==parent),'predicted_distinct_count':output['potential_recurrence_count'],'true_direct_parent_count':int(bool(parent)),'gap_days':gap,'challenge':challenge,'excluded':output['excluded']}
        results.append(result)
    positives=[r for r in results if r['truth']]; counts=[r for r in results if r['predicted_distinct_count'] is not None]; negpos=[r for r in results if r['truth'] or r['challenge']]
    def ratio(n,d): return n/d if d else None
    def interval(r):
        d=r['gap_days']; return 'unknown' if d is None else '<1 day' if d<1 else '1–7 days' if d<=7 else '8–30 days' if d<=30 else '>30 days'
    return {'metrics_all':metrics(results),'metrics_nearby_challenge':metrics(negpos),'candidate_filter_recall':ratio(sum(r['candidate_recalled'] for r in positives),len(positives)),'historical_parent_retrieval_recall':ratio(sum(r['parent_retrieved'] for r in positives),len(positives)),'historical_parent_top1_accuracy':ratio(sum(r['parent_top1'] for r in positives),len(positives)),'count_coverage':ratio(len(counts),len(results)),'direct_parent_count_accuracy_when_known':ratio(sum(r['predicted_distinct_count']==r['true_direct_parent_count'] for r in counts),len(counts)),'by_category':{c:metrics([r for r in results if r['category']==c]) for c in cfg['categories']},'positive_recall_by_interval':{i:metrics([r for r in positives if interval(r)==i]) for i in ('unknown','<1 day','1–7 days','8–30 days','>30 days')},'status_counts':dict(Counter(r['status'] for r in results)),'errors':[r for r in results if r['truth']!=r['predicted']],'cases':results}

def save(path,data):
    path.parent.mkdir(parents=True,exist_ok=True); path.write_text(json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8')

def main():
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('--stage',choices=['develop','test','smoke','activate'],required=True); ap.add_argument('--root',type=Path,default=ROOT); ap.add_argument('--output',type=Path,default=ROOT/'models/comeback_detector'); args=ap.parse_args()
    parts,labels,fingerprints=load_data(args.root); cfg=load_settings(); output=args.output; mode=args.stage
    if mode=='activate':
        # Explicit operator action after inspecting the final report; never tune here.
        lock=json.loads((output/'threshold_lock.json').read_text(encoding='utf-8'))
        final=json.loads((output/'final_test.json').read_text(encoding='utf-8'))
        if lock['fingerprints']!=fingerprints or final['fingerprints']!=fingerprints or final['config']!=lock['config'] or lock['encoder']!='MiniLM' or final['encoder']!='MiniLM': raise SystemExit('Inconsistent evaluation artifacts')
        from .detector import CONFIG_PATH
        save(CONFIG_PATH,lock['config']); print('Validated threshold activated. Restart application processes to reload configuration.'); return
    if mode=='develop':
        if (output/'final_test.json').exists(): raise SystemExit('Final test exists: do not retune against it. Use a new independent benchmark.')
        # Group-free is primary, no oracle IDs in model selection. Grid fixed in configuration.
        trials=[]
        for t in cfg['threshold_grid']:
            setting=dict(cfg,threshold=t); report=evaluate(parts['validation'],labels,setting)
            m=report['metrics_nearby_challenge']; trials.append({'threshold':t,'metrics':m})
        best=max(trials,key=lambda x:(x['metrics']['f1'] or 0,x['metrics']['precision'] or 0,x['threshold']))
        lock={'config':dict(cfg,threshold=best['threshold']),'fingerprints':fingerprints,'encoder':'MiniLM','trials':trials,'selection':'validation nearby challenge F1, precision, higher threshold tie break'}
        save(output/'threshold_lock.json',lock); print(json.dumps(lock,indent=2)); return
    if mode=='test':
        lock=json.loads((output/'threshold_lock.json').read_text(encoding='utf-8'))
        if lock['fingerprints']!=fingerprints or lock['encoder']!='MiniLM': raise SystemExit('Dataset/encoder differs from development lock')
        if (output/'final_test.json').exists(): raise SystemExit('Final test already recorded; do not repeatedly evaluate.')
        cfg=lock['config']; partitions=['test']; encoder=None; filename='final_test.json'
    else:
        # Smoke only; fixed threshold, no parameter tuning. Does not use MiniLM.
        partitions=['train','validation','test']; encoder=SmokeEncoder(); filename='lexical_smoke.json'
    result={'mode':mode,'encoder':'lexical_smoke_only' if encoder else 'MiniLM','synthetic_only':True,'config':cfg,'fingerprints':fingerprints,'partitions':{}}
    for p in partitions:
        result['partitions'][p]={'group_free_primary':evaluate(parts[p],labels,cfg,encoder,False),'oracle_grouping_diagnostic':evaluate(parts[p],labels,cfg,encoder,True)}
    save(output/filename,result)
    print(json.dumps({p:{k:v['metrics_all'] for k,v in r.items()} for p,r in result['partitions'].items()},indent=2))

if __name__=='__main__': main()
