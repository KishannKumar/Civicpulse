import json
from datetime import datetime, timedelta
import numpy as np
import pytest
from complaint_intelligence.comeback_detector.detector import ComebackDetector,load_settings
from complaint_intelligence.comeback_detector.evaluate import SmokeEncoder,load_data,cases
from complaint_intelligence.comeback_detector.demo import example
from complaint_intelligence.comeback_detector.integration import assess
from complaint_intelligence.recurrence import detect_recurrence

@pytest.fixture
def sample(): return example()
@pytest.fixture
def engine(): return ComebackDetector(encoder=SmokeEncoder())

def test_recurrence(engine,sample):
    q,h=sample; out=engine.detect(q,h)
    assert out['recurrence_status']=='potential_recurrence' and out['days_since_resolution']==13
    assert out['potential_recurrence_count']==1 and out['previous_incident_candidates'][0]['incident_id']=='DEMO-I1'
    assert 'not_probability' in out['score_type']; json.dumps(out,allow_nan=False)

def test_nearby_unrelated(engine,sample):
    q,h=sample; h[0].update(description='A tall lamp post has stopped working.',category='streetlight_out',asset_id_verified=False)
    assert engine.detect(q,h)['recurrence_status']!='potential_recurrence'

def test_asset_mismatch(engine,sample):
    q,h=sample; h[0]['asset_id']='OTHER'; out=engine.detect(q,h)
    assert out['excluded']['different_assets']==1 and not out['previous_incident_candidates']

def test_unverified_asset_ignored(engine,sample):
    q,h=sample; h[0].update(asset_id='OTHER',asset_id_verified=False)
    assert engine.detect(q,h)['recurrence_status']=='potential_recurrence'

def test_same_incident(engine,sample):
    q,h=sample; h[0]['incident_id']=q['incident_id']; out=engine.detect(q,h)
    assert out['recurrence_status']=='possible_ongoing_or_reopened' and out['excluded']['same_incident']==1

def test_duplicates_and_self(engine,sample):
    q,h=sample; out=engine.detect(q,[q,*h,*h]); assert out['potential_recurrence_count']==1
    assert out['excluded']['self']==1 and out['excluded']['duplicate_id']==1

def test_conflicting_duplicates(engine,sample):
    q,h=sample; out=engine.detect(q,[*h,dict(h[0],description='different')]); assert out['recurrence_status']=='insufficient_evidence'
    assert out['excluded']['conflicting_duplicate']==1

@pytest.mark.parametrize('patch',[
    {'status':'submitted','resolved_at':None},
    {'created_at':'2026-11-26T08:00:00+08:00','resolved_at':'2026-11-27T08:00:00+08:00'},
    {'resolved_at':None}, {'resolved_at':'2026-11-09T08:00:00+08:00'},
    {'resolved_at':'2026-11-25T08:00:00+08:00'}, {'resolved_at':'2026-11-26T08:00:00+08:00'},
    {'latitude':float('nan')}, {'longitude':181}, {'created_at':'2026-11-10T08:00:00'},
    {'data_origin':'resident_submission'}, {'data_origin':'nyc311'}, {'description':''},
])
def test_invalid_or_ineligible_history(engine,sample,patch):
    q,h=sample; h[0].update(patch); out=engine.detect(q,h); assert out['recurrence_status']!='potential_recurrence' and not out['history_records']

def test_invalid_current(engine,sample):
    q,h=sample; q['latitude']=91; assert engine.detect(q,h)['recurrence_status']=='insufficient_evidence'

def test_cross_category(engine,sample):
    q,h=sample; q['category']='flooding'; assert engine.detect(q,h)['recurrence_status']=='potential_recurrence'

def test_short_gap(engine,sample):
    q,h=sample; h[0]['resolved_at']='2026-11-25T07:00:00+08:00'; out=engine.detect(q,h)
    assert out['recurrence_status']=='possible_ongoing_or_reopened' and out['potential_recurrence_count']==0

def test_group_counts_and_latest_closure(engine,sample):
    q,h=sample; extra=dict(h[0],complaint_id='SECOND',resolved_at='2026-11-14T08:00:00+08:00'); third=dict(h[0],complaint_id='THIRD',incident_id='DEMO-I0')
    out=engine.detect(q,[*h,extra,third]); assert out['potential_recurrence_count']==2
    group=next(c for c in out['previous_incident_candidates'] if c['incident_id']=='DEMO-I1'); assert group['days_since_resolution']==11

def test_unclosed_group_member(engine,sample):
    q,h=sample; extra=dict(h[0],complaint_id='SECOND',status='submitted',resolved_at=None)
    assert engine.detect(q,[*h,extra])['recurrence_status']=='insufficient_evidence'

def test_unknown_grouping_no_exact_count(engine,sample):
    q,h=sample; h[0]['incident_id_verified']=False; h[0]['ground_truth_incident_id']='LEAK'; out=engine.detect(q,h)
    assert out['recurrence_status']=='potential_recurrence' and out['potential_recurrence_count'] is None and out['unidentified_matching_record_count']==1
    assert out['previous_incident_candidates'][0]['incident_id'] is None

def test_far_and_old(engine,sample):
    q,h=sample; h[0]['longitude']=100.5; assert engine.detect(q,h)['excluded']['distance']==1
    q,h=example(); h[0].update(created_at='2024-01-01T00:00:00Z',resolved_at='2024-01-03T00:00:00Z'); assert engine.detect(q,h)['excluded']['history_window']==1

def test_missing_encoder(sample):
    class Broken:
        def vectors(self,texts): raise ImportError('offline')
    q,h=sample; out=ComebackDetector(encoder=Broken()).detect(q,h); assert out['recurrence_status']=='insufficient_evidence' and out['matching_score'] is None

def test_no_history(engine,sample):
    q,_=sample; assert engine.detect(q,[])['recurrence_status']=='insufficient_evidence'

def test_no_semantic_evidence(engine,sample):
    q,h=sample; h[0]['description']='zebra violin astronomy'; assert engine.detect(q,h)['recurrence_status']=='insufficient_evidence'

def test_real_origin_compatible(engine,sample):
    q,h=sample; q['data_origin']='resident_submission'; h[0]['data_origin']='municipal_record'; assert engine.detect(q,h)['recurrence_status']=='potential_recurrence'

def test_public_signature(monkeypatch,sample,engine):
    import complaint_intelligence.recurrence as r
    monkeypatch.setattr(r,'load_detector',lambda:engine); q,h=sample; assert detect_recurrence(q,h)['recurrence_status']=='potential_recurrence'

def test_object_support(engine,sample):
    class Obj:
        def __init__(self,d): self.d=d
        def model_dump(self): return self.d
    q,h=sample; assert engine.detect(Obj(q),[Obj(h[0])])['recurrence_status']=='potential_recurrence'

def test_integration_actual_pattern_engine(engine,sample):
    from complaint_intelligence.correlation import PatternFinder
    from complaint_intelligence.pattern_finder.features import load_config,load_compatibility
    class Model:
        def predict_proba(self,x): return np.tile([.1,.9],(len(x),1))
    pf=PatternFinder(Model(),{'config':load_config(),'compatibility':load_compatibility(),'threshold':.5,'version':'test','model':'test'},SmokeEncoder())
    q,h=sample; ongoing=dict(q,complaint_id='ONGOING',created_at='2026-11-24T08:00:00+08:00')
    captured={}
    def root(current,**kwargs): captured.update(kwargs); return {'status':'test_double'}
    out=assess(q,[*h,ongoing],pattern=pf.find,comeback=engine.detect,root=root,similarity=object())
    assert out['pattern_finder']['related_complaints'] and out['comeback_detector']['recurrence_status']=='potential_recurrence'
    assert captured['history'][0]['complaint_id']=='DEMO-OLD' and 'verified_scenario_id' not in captured['history'][0]
    assert captured['nearby_complaints'][0]['complaint_id']=='ONGOING'

def test_actual_root_cause_if_available(engine,sample):
    root=pytest.importorskip('complaint_intelligence.root_cause')
    q,h=sample
    out=assess(q,h,pattern=lambda a,b:{'nearby_complaints':[]},comeback=engine.detect,root=root.rank_hypotheses,similarity=root.LexicalSimilarity())
    assert isinstance(out['root_cause'],dict) and out['comeback_detector']['recurrence_status']=='potential_recurrence'

def test_benchmark_leakage():
    parts,labels,_=load_data(); assert sum(map(len,parts.values()))==500
    assert {p:sum(bool(parent) for _,_,_,parent,_,_ in cases(rows,labels,False)) for p,rows in parts.items()}=={'train':14,'validation':4,'test':6}
    for rows in parts.values():
        for _,q,h,_,_,_ in cases(rows,labels,False):
            assert 'ground_truth_incident_id' not in q and 'incident_id' not in q and all('incident_id' not in r for r in h)

def test_invalid_group_member_blocks_closure(engine,sample):
    q,h=sample; extra=dict(h[0],complaint_id='BAD',created_at=None)
    out=engine.detect(q,[*h,extra]); assert out['excluded']['uncertain_incident_closure']==1

def test_non_iterable_history(engine,sample):
    q,_=sample; assert engine.detect(q,42)['recurrence_status']=='insufficient_evidence'

def test_ambiguous_nearby_same_category_requires_review(engine,sample):
    q,h=sample; h[0]['asset_id_verified']=False; q['asset_id_verified']=False
    out=engine.detect(q,h); assert out['review_required'] and out['potential_recurrence_count']==1
    # Same evidence without asset identity cannot establish the same physical asset.
    assert out['previous_incident_candidates'][0]['asset_match']=='unknown'
