"""Conservative historical matching; scores are evidence indices, not probabilities."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import math
import numpy as np
from complaint_intelligence.pattern_finder.features import (
    normalize, parse_time, load_config as pattern_config, load_compatibility, encoder_for,
)
from complaint_intelligence.geographic import distance_m

CONFIG_PATH = Path(__file__).with_name('config.json')
RECOMMEND = {
    'blocked_drain': 'Inspect the exact drain segment, upstream obstructions and previous clearance records.',
    'flooding': 'Compare rainfall, drainage capacity, flood extent and earlier mitigation work.',
    'pothole': 'Verify road segment, lane and patch location; review pavement and repair records.',
    'illegal_dumping': 'Inspect the same disposal hotspot and review prior removal and prevention measures.',
    'streetlight_out': 'Verify pole identifier and inspect supply, lamp and prior work order.',
    'bad_odour': 'Trace the source and compare drainage, waste and sanitation inspection records.',
}
INVALID = (ValueError, TypeError, OverflowError, KeyError)

def load_settings(path=None):
    cfg = json.loads(Path(path or CONFIG_PATH).read_text(encoding='utf-8'))
    validate_settings(cfg)
    return cfg

def validate_settings(cfg):
    def number(x, lo, hi):
        return not isinstance(x, bool) and isinstance(x,(int,float)) and math.isfinite(x) and lo <= x <= hi
    for k in ('threshold','min_semantic','min_compatibility','asset_bonus'):
        if not number(cfg[k],0,1): raise ValueError(f'Invalid {k}')
    if not number(cfg['short_gap_days'],0,3650) or not number(cfg['asset_max_distance_m'],1,10000): raise ValueError('Invalid time or asset gate')
    if set(cfg['weights']) != {'semantic','spatial','compatibility','recency'} or not all(number(x,0,1) for x in cfg['weights'].values()) or not math.isclose(sum(cfg['weights'].values()),1): raise ValueError('Invalid weights')
    if set(cfg['categories']) != set(RECOMMEND): raise ValueError('Invalid categories')
    for p in cfg['categories'].values():
        if not number(p['radius_m'],1,10000) or not number(p['max_days'],1,3650): raise ValueError('Invalid category policy')
    if not all(number(x,0,1) for x in cfg['threshold_grid']): raise ValueError('Invalid threshold grid')

def raw_dict(record):
    if hasattr(record,'model_dump'): record = record.model_dump()
    elif hasattr(record,'dict'): record = record.dict()
    if not isinstance(record,dict): raise ValueError('Expected complaint object')
    return record

def trusted_id(raw, key):
    value = raw.get(key)
    return value.strip() if raw.get(key+'_verified') is True and isinstance(value,str) and value.strip() else None

def clean(record):
    raw = raw_dict(record)
    r = normalize(raw)
    # Explicit operational metadata only; do not read ground_truth_incident_id or recurrence_of.
    r['incident_id'] = trusted_id(raw,'incident_id')
    r['asset_id'] = trusted_id(raw,'asset_id')
    return r

def same_origin(a,b):
    return (a['data_origin']=='synthetic') == (b['data_origin']=='synthetic')

def get_encoder():
    cfg = pattern_config()
    return encoder_for(cfg['embedding_model'],cfg.get('embedding_revision'))

class ComebackDetector:
    def __init__(self, settings=None, encoder=None, encoder_name=None):
        self.cfg = load_settings() if settings is None else settings
        validate_settings(self.cfg)
        self.encoder = encoder
        self.encoder_name = encoder_name or ('injected_test_encoder' if encoder is not None else pattern_config()['embedding_model'])
        self.compat = load_compatibility()

    def _empty(self, cid=None):
        return {'complaint_id':cid,'recurrence_status':'insufficient_evidence','matching_score':None,
                'score_type':'heuristic_evidence_index_not_probability','previous_incident_candidates':[],
                'previous_resolution_time':None,'days_since_resolution':None,'geographical_distance_m':None,
                'semantic_similarity':None,'category_compatibility':None,'potential_recurrence_count':None,
                'known_matching_incident_count':0,'unidentified_matching_record_count':0,
                'supporting_factors':[],'warnings':[], 'recommended_investigation':[], 'review_required':True,
                'model_or_algorithm_version':self.cfg['version'],'embedding_model':self.encoder_name,
                'threshold':self.cfg['threshold'],'excluded':{},'eligible_record_ids':[], 'history_records':[]}

    def detect(self, new_complaint, resolved_incidents):
        out = self._empty()
        try:
            out['complaint_id'] = raw_dict(new_complaint).get('complaint_id') if isinstance(raw_dict(new_complaint).get('complaint_id'),str) else None
            current = clean(new_complaint)
        except INVALID as e:
            out['warnings'].append('Invalid incoming complaint: '+str(e)); return out
        out['recommended_investigation'] = [RECOMMEND[current['category']], 'Verify incident identity, closure and repair evidence before changing any records.']
        now = parse_time(current['created_at']); excluded = Counter(); eligible=[]; groups=defaultdict(list)
        blocked_groups=set(); seen={}; conflicts=set(); same_episode=False
        if resolved_incidents is None:
            out['warnings'].append('No historical records supplied.'); return out
        try:
            records = iter(resolved_incidents)
        except TypeError:
            out['warnings'].append('Historical input must be an iterable of complaint records.'); return out
        # Collect first, resolve conflicting duplicate records without depending on order.
        for record in records:
            try: raw = raw_dict(record); r = clean(raw)
            except INVALID:
                excluded['invalid_history']+=1
                # An invalid member of a known historical incident may prevent confirming closure.
                try:
                    raw = raw_dict(record); gid=trusted_id(raw,'incident_id')
                    if gid and raw.get('data_origin') in ('synthetic','resident_submission','municipal_record') and same_origin(current,raw):
                        try: prior = parse_time(raw.get('created_at'))<=now
                        except INVALID: prior = True  # Unknown chronology: cannot establish complete closure.
                        if prior: blocked_groups.add(gid)
                except INVALID: pass
                continue
            rid=r['complaint_id']
            if rid==current['complaint_id']:
                excluded['self']+=1; continue
            if not same_origin(current,r): excluded['origin_mismatch']+=1; continue
            if parse_time(r['created_at'])>now: excluded['future']+=1; continue
            if rid in seen:
                excluded['duplicate_id']+=1
                if seen[rid]!=r:
                    conflicts.add(rid)
                    for item in (r,seen[rid]):
                        if item['incident_id']: blocked_groups.add(item['incident_id'])
                continue
            seen[rid]=r
        for rid,r in seen.items():
            if rid in conflicts: excluded['conflicting_duplicate']+=1; continue
            if current['incident_id'] and r['incident_id']==current['incident_id']:
                excluded['same_incident']+=1; same_episode=True; continue
            key=('incident',r['incident_id']) if r['incident_id'] else ('record',rid)
            groups[key].append(r)
        if same_episode: out['warnings'].append('Same verified incident identifier found: possible ongoing report or reopening; excluded from recurrence matches.')
        if conflicts: out['warnings'].append('Conflicting duplicate records excluded; inspect source records.')
        for (kind,gid),rows in groups.items():
            if kind=='incident' and gid in blocked_groups:
                excluded['uncertain_incident_closure']+=len(rows); continue
            # As-of-time closure: all supplied prior reports in a verified group must be closed.
            if any(r['status']!='resolved' or parse_time(r['resolved_at'])>=now for r in rows):
                excluded['not_resolved_before_report']+=len(rows); continue
            closure=max(parse_time(r['resolved_at']) for r in rows)
            days=(now-closure).total_seconds()/86400
            for r in rows:
                a,b=current['category'],r['category']; pa,pb=self.cfg['categories'][a],self.cfg['categories'][b]
                radius=min(pa['radius_m'],pb['radius_m']); max_days=min(pa['max_days'],pb['max_days'])
                cats=self.compat['categories']; comp=float(self.compat['matrix'][cats.index(a)][cats.index(b)])
                ai,bi=current['asset_id'],r['asset_id']; asset='same_verified_asset' if ai and bi and ai==bi else 'different_verified_assets' if ai and bi else 'unknown'
                if asset=='different_verified_assets': excluded['different_assets']+=1; continue
                if asset=='same_verified_asset': radius=max(radius,self.cfg['asset_max_distance_m'])
                distance=distance_m(current['latitude'],current['longitude'],r['latitude'],r['longitude'])
                if distance>radius: excluded['distance']+=1; continue
                if days>max_days: excluded['history_window']+=1; continue
                if comp<self.cfg['min_compatibility']: excluded['category_compatibility']+=1; continue
                eligible.append((kind,gid,r,closure,days,distance,radius,max_days,comp,asset))
        out['excluded']=dict(excluded); out['eligible_record_ids']=sorted(x[2]['complaint_id'] for x in eligible)
        if not eligible:
            out['warnings'].append('No eligible resolved history; absence of evidence is not evidence of no recurrence.')
            if same_episode: out['recurrence_status']='possible_ongoing_or_reopened'
            return out
        # Batch inference and reuse the exact cached Pattern Finder model instance.
        try:
            enc=self.encoder if self.encoder is not None else get_encoder()
            vec=enc.vectors([current['description'],*(x[2]['description'] for x in eligible)])
            q=np.asarray(vec[current['description']],dtype=float)
            if q.ndim!=1 or not np.all(np.isfinite(q)) or np.linalg.norm(q)<=0: raise ValueError('Invalid query embedding')
            similarities=[]
            for x in eligible:
                v=np.asarray(vec[x[2]['description']],dtype=float)
                if v.shape!=q.shape or not np.all(np.isfinite(v)) or np.linalg.norm(v)<=0: raise ValueError('Invalid history embedding')
                similarities.append(float(np.clip(np.dot(q,v)/(np.linalg.norm(q)*np.linalg.norm(v)),-1,1)))
        except Exception as e:
            out['warnings'].append('Semantic encoder unavailable or invalid ('+type(e).__name__+'); no score produced.'); return out
        ranked={}; accepted_rows=defaultdict(list)
        for (kind,gid,r,closure,days,d,radius,window,comp,asset),semantic in zip(eligible,similarities):
            spatial=math.exp(-d/(radius/2)); recency=math.exp(-days/window)
            factors={'semantic':max(0.,semantic),'spatial':spatial,'compatibility':comp,'recency':recency}
            score=min(1.,sum(self.cfg['weights'][k]*v for k,v in factors.items())+(self.cfg['asset_bonus'] if asset=='same_verified_asset' else 0))
            meets=semantic>=self.cfg['min_semantic'] and score>=self.cfg['threshold']
            short=days<self.cfg['short_gap_days']
            # Short intervals cannot reliably distinguish recurrence from premature closure.
            decision='possible_reopened_or_premature_closure' if meets and short else 'potential_recurrence' if meets else 'below_evidence_threshold'
            item={'incident_id':gid if kind=='incident' else None,'representative_complaint_id':r['complaint_id'],
                  'matching_score':score,'decision':decision,'previous_resolution_time':closure.isoformat(),
                  'days_since_resolution':days,'geographical_distance_m':d,'semantic_similarity':semantic,
                  'category_compatibility':comp,'asset_match':asset,'category':r['category'],
                  'factor_scores':factors,'supporting_factors':[f'Description cosine similarity: {semantic:.3f}',f'Reported locations: {d:.1f} m apart',f'Elapsed after latest known closure: {days:.2f} days',f'Category compatibility: {comp:.2f}',f'Asset identity: {asset}'],
                  'warnings':['Reported closure does not establish repair effectiveness.']+(['Very short interval: verify closure or reopening.'] if short else [])}
            key=(kind,gid)
            if meets and not short: accepted_rows[key].append(r)
            rank=(int(decision=='potential_recurrence'),int(decision=='possible_reopened_or_premature_closure'),score,-days,r['complaint_id'])
            if key not in ranked or rank>ranked[key][0]: ranked[key]=(rank,item)
        candidates=[item for _,item in sorted(ranked.values(),key=lambda x:x[0],reverse=True)]
        out['previous_incident_candidates']=candidates
        accepted=[c for c in candidates if c['decision']=='potential_recurrence']; short=[c for c in candidates if c['decision']=='possible_reopened_or_premature_closure']
        top=candidates[0]
        for k in ('matching_score','previous_resolution_time','days_since_resolution','geographical_distance_m','semantic_similarity','category_compatibility','supporting_factors'): out[k]=top[k]
        known=sum(c['incident_id'] is not None for c in accepted); unknown=len(accepted)-known
        out['known_matching_incident_count']=known; out['unidentified_matching_record_count']=unknown
        out['potential_recurrence_count']=None if unknown else known
        if unknown: out['warnings'].append('Unverified incident grouping: cannot report an exact distinct recurrence count.')
        if accepted:
            out['recurrence_status']='potential_recurrence'
            # Only validated original complaint fields enter root-cause context; no generated verification.
            out['history_records']=[normalize(r) for rows in accepted_rows.values() for r in rows]
        elif short or same_episode:
            out['recurrence_status']='possible_ongoing_or_reopened'
            out['warnings'].append('Review short-gap or same-incident evidence; no automatic reopening.')
        elif not any(c['semantic_similarity']>=self.cfg['min_semantic'] for c in candidates):
            out['recurrence_status']='insufficient_evidence'
            out['warnings'].append('No candidate met the minimum semantic evidence requirement.')
        else: out['recurrence_status']='no_recurrence_detected'
        out['warnings'].append('Potential matches are not confirmed common causes or repair failures.')
        return out
