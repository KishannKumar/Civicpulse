"""Officer-only read-only API endpoints for Poshen's four modules."""
from uuid import UUID
from datetime import datetime, timedelta, timezone
import logging
import psycopg
from psycopg.rows import dict_row
from fastapi import APIRouter, Depends, HTTPException, Query
from backend.auth import require_role
from backend.database import get_connection

router = APIRouter(prefix='/api/intelligence', tags=['Officer AI'])
officer = require_role('officer')
logger = logging.getLogger(__name__)
FIELDS = 'complaint_id, description, category, latitude, longitude, region, status, data_origin, created_at, resolved_at, image_path'
LIVE = "data_origin IN ('resident_submission', 'municipal_record')"

@router.get('/complaints/{complaint_id}')
def complaint_intelligence(complaint_id: UUID, current_user: dict = Depends(officer)):
    try:
        with get_connection() as conn:
            with conn.cursor(row_factory=dict_row) as cur:
                cur.execute(f'SELECT {FIELDS} FROM public.complaints WHERE complaint_id = %s AND {LIVE}', (complaint_id,))
                current = cur.fetchone()
                if current is None:
                    raise HTTPException(404, 'Live complaint not found.')
                cur.execute(f'''SELECT {FIELDS} FROM public.complaints
                    WHERE {LIVE} AND status <> 'rejected' AND complaint_id <> %s
                    AND created_at <= %s AND (created_at >= %s OR resolved_at >= %s)
                    ORDER BY created_at DESC''', (complaint_id, current['created_at'], current['created_at']-timedelta(days=365), current['created_at']-timedelta(days=365)))
                candidates = cur.fetchall()
    except psycopg.Error:
        logger.exception('Intelligence database query failed')
        raise HTTPException(500, 'Unable to retrieve intelligence data.')
    from backend.ai_service import analyse
    return analyse(current, candidates)

@router.get('/hotspots')
def hotspots(window_days: int = Query(30, ge=1, le=365), current_user: dict = Depends(officer)):
    now = datetime.now(timezone.utc)
    try:
        with get_connection() as conn:
            with conn.cursor(row_factory=dict_row) as cur:
                cur.execute(f'''SELECT {FIELDS} FROM public.complaints WHERE {LIVE}
                    AND created_at >= %s AND created_at <= %s''', (now-timedelta(days=window_days), now))
                rows = cur.fetchall()
    except psycopg.Error:
        logger.exception('Radar database query failed')
        raise HTTPException(500, 'Unable to retrieve radar data.')
    from backend.ai_service import radar
    return radar(rows, window_days=window_days, as_of=now)
