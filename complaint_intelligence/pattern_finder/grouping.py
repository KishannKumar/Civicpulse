"""Deterministic complete-link grouping; no transitive-only merges."""
from itertools import combinations

def complete_link(ids,edges,threshold):
    groups={i:{i} for i in ids}; owner={i:i for i in ids}
    for (a,b),score in sorted(edges.items(),key=lambda x:(-x[1],x[0])):
        if score<threshold: break
        x,y=owner[a],owner[b]
        if x==y: continue
        if all(edges.get(tuple(sorted((u,v))),-1)>=threshold for u in groups[x] for v in groups[y]):
            for v in groups[y]: owner[v]=x
            groups[x].update(groups.pop(y))
    return sorted((sorted(g) for g in groups.values()),key=lambda g:g[0])

def grouping_metrics(ids,edges,threshold,labels):
    from sklearn.metrics import adjusted_rand_score,precision_recall_fscore_support
    groups=complete_link(ids,edges,threshold); pred={i:j for j,g in enumerate(groups) for i in g}
    truth=[labels[i]['ground_truth_incident_id'] for i in ids]
    y=[]; p=[]
    for a,b in combinations(ids,2):
        y.append(int(labels[a]['ground_truth_incident_id']==labels[b]['ground_truth_incident_id'])); p.append(int(pred[a]==pred[b]))
    pr,re,f,_=precision_recall_fscore_support(y,p,average='binary',zero_division=0)
    return {'groups':len(groups),'adjusted_rand_index':float(adjusted_rand_score(truth,[pred[i] for i in ids])),'pair_precision':float(pr),'pair_recall':float(re),'pair_f1':float(f)}
