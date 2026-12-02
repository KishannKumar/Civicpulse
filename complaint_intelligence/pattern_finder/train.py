"""One fixed train/validation/test experiment. Test only selected ML model."""
import argparse,json,platform,hashlib
from importlib.metadata import version
from pathlib import Path
from collections import Counter
import numpy as np
import sklearn,joblib
from sklearn.ensemble import RandomForestClassifier,GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.utils.class_weight import compute_sample_weight
from sklearn.metrics import accuracy_score,precision_score,recall_score,f1_score,confusion_matrix,roc_auc_score,average_precision_score,precision_recall_curve
from .features import ROOT,FEATURES,load_config,load_compatibility,encoder_for,baseline_values
from .pairs import read_csv,split_records,build_pairs,matrix
from .grouping import grouping_metrics
from .generate import write_csv
VERSION='1.0.0'

def metrics(y,s,t):
    p=s>=t
    return dict(accuracy=float(accuracy_score(y,p)),precision=float(precision_score(y,p,zero_division=0)),recall=float(recall_score(y,p,zero_division=0)),f1=float(f1_score(y,p,zero_division=0)),confusion_matrix=confusion_matrix(y,p,labels=[0,1]).tolist(),roc_auc=float(roc_auc_score(y,s)),average_precision=float(average_precision_score(y,s)),positive=int(sum(y)),negative=int(len(y)-sum(y)))

def choose_threshold(y,s,min_precision):
    p,r,t=precision_recall_curve(y,s); p,r=p[:-1],r[:-1]; f=2*p*r/np.maximum(p+r,1e-12)
    eligible=np.flatnonzero(p>=min_precision); met=bool(len(eligible)); pool=eligible if met else np.arange(len(t))
    i=max(pool,key=lambda i:(f[i],p[i],r[i],t[i])); return float(t[i]),met

def train(cfg,root=ROOT,encoder=None,*,smoke=False):
    if encoder is not None and not smoke: raise ValueError('Injected encoders are test-only')
    if encoder is None: encoder=encoder_for(cfg['embedding_model'],cfg.get('embedding_revision'))
    cp=root/'datasets/synthetic/pattern_complaints.csv'; lp=root/'datasets/evaluation/pattern_incident_labels.csv'
    rows,labels=split_records(read_csv(cp),read_csv(lp),cfg['seed']); compat=load_compatibility()
    # Test pair construction/embedding deferred until after model and threshold selection.
    data={}; summary={}; pair_rows=[]
    def prepare(k):
        ps,counts,missed=build_pairs(rows[k],labels,cfg); X,y=matrix(ps,encoder,compat)
        if len(set(y))!=2: raise ValueError(f'{k}: both classes needed')
        summary[k]={'complaints':len(rows[k]),'incidents':len({labels[r['complaint_id']]['ground_truth_incident_id'] for r in rows[k]}),'pair_counts':counts,'candidate_filter_recall':counts['eligible_positive']/counts['all_positive']}
        pair_rows.extend(dict(partition=k,a=a['complaint_id'],b=b['complaint_id'],label=z) for a,b,z in ps)
        return ps,X,y,missed
    tr,X,y,_=prepare('train'); vp,V,vy,_=prepare('validation')
    models={'logistic_regression':Pipeline([('scale',StandardScaler()),('classifier',LogisticRegression(max_iter=1000,class_weight='balanced',random_state=cfg['seed']))]),'random_forest':Pipeline([('classifier',RandomForestClassifier(n_estimators=150,max_depth=7,min_samples_leaf=3,class_weight='balanced',random_state=cfg['seed'],n_jobs=1))]),'gradient_boosting':Pipeline([('classifier',GradientBoostingClassifier(n_estimators=100,max_depth=2,min_samples_leaf=4,random_state=cfg['seed']))])}
    comparison={}; b=baseline_values(V,cfg); t,met=choose_threshold(vy,b,cfg['min_precision']); comparison['weighted_baseline']={'threshold':t,'precision_target_met':met,**metrics(vy,b,t)}
    for name,model in models.items():
        kw={'classifier__sample_weight':compute_sample_weight('balanced',y)} if name=='gradient_boosting' else {}
        model.fit(X,y,**kw); s=model.predict_proba(V)[:,1]; t,met=choose_threshold(vy,s,cfg['min_precision']); comparison[name]={'threshold':t,'precision_target_met':met,**metrics(vy,s,t)}
    # Prefer feasible models, then F1, AP, precision; baseline remains a comparison only.
    name=max(models,key=lambda n:(comparison[n]['precision_target_met'],comparison[n]['f1'],comparison[n]['average_precision'],comparison[n]['precision']))
    model=models[name]; threshold=comparison[name]['threshold']
    ps,T,ty,missed=prepare('test'); scores=model.predict_proba(T)[:,1]; pred=scores>=threshold
    edges={tuple(sorted((a['complaint_id'],b['complaint_id']))):float(s) for (a,b,_),s in zip(ps,scores)}
    errors=[dict(a=a['complaint_id'],b=b['complaint_id'],label=z,score=float(s),features=dict(zip(FEATURES,map(float,x)))) for (a,b,z),s,x,p in zip(ps,scores,T,pred) if int(p)!=z]
    test=metrics(ty,scores,threshold); tn,fp=test['confusion_matrix'][0]; fn,tp=test['confusion_matrix'][1]; fn+=len(missed); tn+=summary['test']['pair_counts']['all_negative']-test['negative']
    end={'confusion_matrix':[[tn,fp],[fn,tp]],'precision':tp/max(1,tp+fp),'recall':tp/max(1,tp+fn),'f1':2*tp/max(1,2*tp+fp+fn),'accuracy':(tp+tn)/(tp+tn+fp+fn)}
    metadata={'version':VERSION,'model':name,'classifier_parameters':model.named_steps['classifier'].get_params(), 'threshold':threshold,'feature_order':list(FEATURES),'config':cfg,'compatibility':compat,'sklearn_version':sklearn.__version__,'python_version':platform.python_version(),'dependency_versions':{k:version(k) for k in (['numpy','scikit-learn','joblib'] if smoke else ['numpy','scikit-learn','joblib','sentence-transformers','transformers','torch'])},'synthetic_only_training':True,'smoke_only':smoke,'dataset_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (cp,lp)}}
    report={'scope':'injected encoder smoke test ONLY' if smoke else 'synthetic MiniLM evaluation, not real Penang performance','metadata':metadata,'partitions':summary,'validation_comparison':comparison,'selected_test_candidate_metrics':test,'selected_test_end_to_end':end,'test_grouping':grouping_metrics([r['complaint_id'] for r in rows['test']],edges,threshold,labels),'test_errors':errors,'test_missed_positive_pairs':missed}
    if not smoke:
        out=root/'models/pattern_finder'; out.mkdir(parents=True,exist_ok=True)
        joblib.dump({'pipeline':model,'metadata':metadata},out/'pattern_model.joblib')
        (out/'metadata.json').write_text(json.dumps(metadata,indent=2),encoding='utf-8')
        (out/'evaluation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        write_csv(root/'datasets/evaluation/pattern_pairs.csv',pair_rows)
    return report

def main():
    p=argparse.ArgumentParser(); p.add_argument('--config'); p.add_argument('--root',type=Path,default=ROOT); a=p.parse_args(); report=train(load_config(a.config),a.root); print(json.dumps({k:v for k,v in report.items() if k not in ('test_errors','test_missed_positive_pairs')},indent=2))
if __name__=='__main__': main()
