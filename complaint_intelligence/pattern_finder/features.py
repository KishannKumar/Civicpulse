"""Shared validated pair features and CPU embedding cache."""
import json, math, re, threading
from collections import OrderedDict
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
import numpy as np
from complaint_intelligence.geographic import distance_m

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FEATURES = ('semantic_cosine','distance_m','hours_apart','same_category','category_compatibility','token_jaccard')
ORIGINS = {'synthetic','resident_submission','municipal_record'}

def load_config(path=None):
    return json.loads(Path(path or HERE/'config.json').read_text(encoding='utf-8'))

def load_compatibility():
    return json.loads((HERE/'compatibility.json').read_text(encoding='utf-8'))

CATEGORIES = tuple(load_compatibility()['categories'])

def parse_time(value):
    d = value if isinstance(value, datetime) else datetime.fromisoformat(str(value).replace('Z','+00:00'))
    if d.tzinfo is None or d.utcoffset() is None:
        raise ValueError('Timezone-aware timestamps required')
    return d.astimezone(timezone.utc)

def normalize(record):
    if hasattr(record,'model_dump'): record = record.model_dump()
    elif hasattr(record,'dict'): record = record.dict()
    if not isinstance(record,dict): raise ValueError('Expected complaint dictionary or Pydantic object')
    r = dict(record)
    for k in ('complaint_id','description'):
        if not isinstance(r.get(k),str) or not r[k].strip(): raise ValueError(f'Missing {k}')
        r[k] = r[k].strip()
    if r.get('category') not in CATEGORIES: raise ValueError('Unsupported category')
    if r.get('data_origin') not in ORIGINS: raise ValueError('Unsupported data origin')
    for k,limit in [('latitude',90),('longitude',180)]:
        if isinstance(r.get(k),bool): raise ValueError('Invalid coordinate')
        try: v = float(r[k])
        except (KeyError,TypeError,ValueError): raise ValueError('Invalid coordinate') from None
        if not math.isfinite(v) or abs(v)>limit: raise ValueError('Invalid coordinate')
        r[k] = v
    r['created_at'] = parse_time(r.get('created_at')).isoformat()
    r['status'] = r.get('status','submitted')
    if r['status'] not in ('submitted','resolved'): raise ValueError('Unsupported status')
    r['resolved_at'] = parse_time(r['resolved_at']).isoformat() if r.get('resolved_at') else None
    if r['status']=='resolved' and not r['resolved_at']: raise ValueError('Resolved complaint missing resolution time')
    if r['resolved_at'] and (r['status']!='resolved' or parse_time(r['resolved_at'])<parse_time(r['created_at'])): raise ValueError('Inconsistent resolution')
    # Whitelist fields; no ground-truth or arbitrary nested values in inference output.
    return {k:r[k] for k in ('complaint_id','description','category','latitude','longitude','created_at','status','resolved_at','data_origin')}

def order_pair(a,b):
    return sorted((a,b),key=lambda r:(parse_time(r['created_at']),r['complaint_id']))

def geometry(a,b):
    return distance_m(a['latitude'],a['longitude'],b['latitude'],b['longitude']), abs((parse_time(a['created_at'])-parse_time(b['created_at'])).total_seconds())/3600

def gate(a,b,cfg):
    if a['complaint_id']==b['complaint_id']: return 'self'
    if (a['data_origin']=='synthetic') != (b['data_origin']=='synthetic'): return 'origin_mismatch'
    old,new = order_pair(a,b)
    if old['resolved_at'] and parse_time(old['resolved_at'])<=parse_time(new['created_at']): return 'previously_resolved'
    d,h=geometry(a,b)
    if d>cfg['max_distance_m']: return 'distance'
    if h>cfg['max_hours']: return 'time'
    return None

class MiniLM:
    def __init__(self, name, revision=None, capacity=8192):
        from sentence_transformers import SentenceTransformer
        self.model=SentenceTransformer(name,device='cpu',revision=revision)
        self.cache=OrderedDict(); self.capacity=capacity; self.lock=threading.RLock()
    def vectors(self,texts):
        texts=list(texts)
        with self.lock:
            missing=list(dict.fromkeys(t for t in texts if t not in self.cache))
            if missing:
                arr=self.model.encode(missing,batch_size=32,normalize_embeddings=True,show_progress_bar=False)
                self.cache.update(zip(missing,np.asarray(arr)))
            result={t:self.cache[t] for t in texts}
            for t in result: self.cache.move_to_end(t)
            while len(self.cache)>self.capacity: self.cache.popitem(last=False)
            return result

@lru_cache(maxsize=2)
def encoder_for(name, revision=None):
    return MiniLM(name,revision)

def features(a,b,vectors,compat):
    va,vb=vectors[a['description']],vectors[b['description']]
    cos=float(np.dot(va,vb)); d,h=geometry(a,b)
    cats=compat['categories']; m=compat['matrix']; i,j=cats.index(a['category']),cats.index(b['category'])
    ta,tb=(set(re.findall(r'\b\w+\b',r['description'].casefold())) for r in (a,b))
    return [float(np.clip(cos,-1,1)),d,h,float(i==j),float(m[i][j]),len(ta&tb)/max(1,len(ta|tb))]

def baseline_values(X,cfg):
    X=np.asarray(X)
    return .45*np.clip(X[:,0],0,1)+.30*np.exp(-X[:,1]/(cfg['max_distance_m']/2))+.15*np.exp(-X[:,2]/(cfg['max_hours']/2))+.10*X[:,4]
