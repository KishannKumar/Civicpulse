"""Officer-facing composition; no backend, model or root-cause changes."""
from .detector import clean, get_encoder
from complaint_intelligence.pattern_finder.features import normalize
from complaint_intelligence.recurrence import detect_recurrence

class SharedSemanticSimilarity:
    name='sentence-transformers/all-MiniLM-L6-v2'
    def scores(self,query,passages):
        if not passages: return []
        import numpy as np
        vec=get_encoder().vectors([query,*passages]); q=vec[query]
        return [float(np.clip(np.dot(q,vec[p]),0,1)) for p in passages]

def assess(new_complaint, candidates, *, pattern=None, comeback=None, root=None, similarity=None):
    from complaint_intelligence.correlation import find_related_complaints
    if root is None:
        from complaint_intelligence.root_cause import rank_hypotheses
        root=rank_hypotheses
    pattern=pattern or find_related_complaints; comeback=comeback or detect_recurrence
    records=list(candidates or [])
    # Recurrence must receive full historical records, not Pattern Finder's narrow history list.
    p=pattern(new_complaint,records)
    c=comeback(new_complaint,records)
    try: current=normalize(new_complaint)
    except (ValueError,TypeError,OverflowError) as e:
        return {'pattern_finder':p,'comeback_detector':c,'root_cause':{'status':'insufficient_evidence','reason':str(e)},'review_required':True}
    # No predicted recurrence gets promoted to an officer-verified observation.
    r=root(current,nearby_complaints=p.get('nearby_complaints',[]),history=c.get('history_records',[]),similarity=similarity or SharedSemanticSimilarity())
    return {'pattern_finder':p,'comeback_detector':c,'root_cause':r,'review_required':True}
