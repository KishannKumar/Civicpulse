"""Read-only officer intelligence. No complaint category/status is automatically changed."""
import logging
from datetime import datetime, timezone
from threading import RLock

from complaint_intelligence.correlation import find_related_complaints
from complaint_intelligence.recurrence import detect_recurrence
from complaint_intelligence.root_cause import rank_hypotheses
from complaint_intelligence.comeback_detector.integration import SharedSemanticSimilarity
from analytics.civic_risk_radar import detect_hotspots
from analytics.smart_priority import assess_priority

logger = logging.getLogger(__name__)
LOCK = RLock()
LIVE = {'resident_submission', 'municipal_record'}
ACTIVE = {'submitted', 'under_review', 'in_progress'}


def adapt(row, *, at=None):
    """Translate database UUID/date/status types to the existing AI contract."""
    if row.get('data_origin') not in LIVE or row.get('status') not in ACTIVE | {'resolved'}:
        return None
    r = {k: row.get(k) for k in ('complaint_id', 'description', 'category', 'latitude', 'longitude', 'created_at', 'status', 'resolved_at', 'data_origin')}
    r['complaint_id'] = str(r['complaint_id'])
    if at is not None and r['status'] == 'resolved' and r['resolved_at'] is not None and r['resolved_at'] > at:
        r['status'], r['resolved_at'] = 'submitted', None
    if r['status'] in ACTIVE:
        r['status'], r['resolved_at'] = 'submitted', None
    for key in ('created_at', 'resolved_at'):
        if isinstance(r[key], datetime):
            r[key] = r[key].isoformat()
    return r


def attempt(name, function, fallback=None):
    try:
        return function()
    except Exception:
        logger.exception('AI component failed: %s', name)
        return {'status': 'unavailable', 'reason': f'{name} failed; check server logs.', **(fallback or {})}


def photo_analysis(row):
    from backend.officer_workspace import read_photo
    from photo_ai.integration import analyse_complaint
    from tempfile import TemporaryDirectory
    from pathlib import Path
    from uuid import UUID
    description = row.get('description') or ''
    if row.get('image_path'):
        data, media = read_photo(UUID(str(row['complaint_id'])), row['image_path'])
        suffix = {'image/jpeg': '.jpg', 'image/png': '.png', 'image/webp': '.webp'}[media]
        with TemporaryDirectory() as folder:
            path = Path(folder) / ('photo' + suffix)
            path.write_bytes(data)
            result = analyse_complaint(image_path=str(path), description=description)
    elif description.strip():
        result = analyse_complaint(description=description)
    else:
        return {'status': 'insufficient_evidence', 'reason': 'No photo or description.'}
    return {**{k: v for k, v in result.items() if k != 'text_embedding'}, 'status': 'review_required'}


def analyse(row, candidates):
    current = adapt(row)
    if current is None:
        return {'status': 'not_applicable', 'reason': 'Only non-rejected live complaints are analysed.', 'review_required': True}
    # The database supplies timezone-aware datetime values. Evaluate prior context at report creation.
    at = row['created_at']
    history = [r for r in (adapt(x, at=at) for x in candidates if x['complaint_id'] != row['complaint_id'] and x['created_at'] <= at) if r is not None]
    missing_geo = current['latitude'] is None or current['longitude'] is None
    with LOCK:
        photo = attempt('AI Photo Identifier', lambda: photo_analysis(row))
        evidence = photo.get('root_cause_evidence')
        if photo.get('status') == 'review_required' and evidence and not photo.get('image_out_of_scope'):
            current['image_analysis'] = evidence
        if missing_geo:
            p = {'status': 'insufficient_evidence', 'reason': 'Complaint has no coordinates.', 'related_complaints': [], 'nearby_complaints': []}
            c = {'recurrence_status': 'insufficient_evidence', 'reason': 'Complaint has no coordinates.', 'history_records': []}
        else:
            p = attempt('Pattern Finder', lambda: find_related_complaints(current, history), {'related_complaints': [], 'nearby_complaints': []})
            c = attempt('Comeback Detector', lambda: detect_recurrence(current, history), {'recurrence_status': 'unavailable', 'history_records': []})
        root = attempt('Root-Cause Detective', lambda: rank_hypotheses(current, similarity=get_root_similarity(), nearby_complaints=p.get('nearby_complaints', []), history=c.get('history_records', [])), {'hypotheses': []})
    priority = attempt('Smart Priority Assistant', lambda: assess_priority(row, pattern=p, comeback=c))
    return {'schema_version': '1.1.0', 'photo_identifier': photo, 'status': 'review_required', 'complaint_id': current['complaint_id'], 'review_required': True, 'pattern_finder': p, 'comeback_detector': c, 'root_cause': root, 'smart_priority': priority, 'limitations': ['Resident category is unchanged; available AI visual evidence informs root-cause hypotheses. Priority uses reported text and contextual signals, not inferred hazards.', 'Current database status is not a full historical status audit.', 'No inferred result confirms an incident, cause or recurrence.']}


def radar(rows, *, window_days=30, as_of=None):
    return detect_hotspots([r for r in rows if r.get('data_origin') in LIVE], window_days=window_days, as_of=as_of or datetime.now(timezone.utc))


from functools import lru_cache
from complaint_intelligence.root_cause import SemanticSimilarity

class RootMultilingualSimilarity(SemanticSimilarity):
    name = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

@lru_cache(maxsize=1)
def get_root_similarity():
    return RootMultilingualSimilarity()

