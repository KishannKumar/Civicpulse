"""Officer-only analysis snapshots, queue summaries and original complaint photos."""
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID
import logging

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.encoders import jsonable_encoder
from backend.auth import require_role
from backend.database import get_connection

router = APIRouter(prefix='/api/officer-workspace', tags=['Officer Workspace'])
officer = require_role('officer')
logger = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parents[1]
LIVE = "data_origin IN ('resident_submission','municipal_record')"
NO_CACHE = {'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff'}
ACTIVE = {'submitted', 'under_review', 'in_progress'}


def snapshot_metadata(saved_at, record_updated_at, current_updated_at):
    return {'saved_at': saved_at, 'record_updated_at': record_updated_at,
            'record_changed': record_updated_at != current_updated_at,
            'historical_snapshot': True}


def read_photo(complaint_id, image_path, root=ROOT):
    if not image_path:
        raise HTTPException(404, 'No photograph attached.')
    # Only the exact filename created by Bala's upload endpoint is accepted.
    allowed = {'.jpg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp'}
    prefix = f'uploads/complaints/{complaint_id}'
    ext = next((ext for ext in allowed if image_path == prefix + ext), None)
    if ext is None:
        raise HTTPException(404, 'Photograph unavailable.')
    folder = (root / 'uploads' / 'complaints').resolve()
    file = folder / (str(complaint_id) + ext)
    try:
        if file.resolve().parent != folder or file.is_symlink():
            raise HTTPException(404, 'Photograph unavailable.')
        with file.open('rb') as stream:
            data = stream.read(5 * 1024 * 1024 + 1)
    except OSError:
        raise HTTPException(404, 'Photograph file unavailable.')
    magic_ok = {'.jpg': data.startswith(b'\xff\xd8\xff'),
                '.png': data.startswith(b'\x89PNG\r\n\x1a\n'),
                '.webp': data.startswith(b'RIFF') and data[8:12] == b'WEBP'}[ext]
    if not magic_ok or len(data) > 5 * 1024 * 1024:
        raise HTTPException(415, 'Invalid or unsupported photograph.')
    return data, allowed[ext]


def current_record(cur, complaint_id, lock=False):
    cur.execute(f'SELECT updated_at, status, image_path FROM public.complaints WHERE complaint_id = %s AND {LIVE}' + (' FOR SHARE' if lock else ''), (complaint_id,))
    row = cur.fetchone()
    if not row:
        raise HTTPException(404, 'Live complaint not found.')
    return row


@router.post('/complaints/{complaint_id}/analysis')
def save_analysis(complaint_id: UUID, response: Response, current_user: dict = Depends(officer)):
    """Compute using the existing integration, then persist the latest snapshot."""
    from backend.ai_routes import complaint_intelligence
    response.headers.update(NO_CACHE)
    try:
        with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
            before = current_record(cur, complaint_id)
        if before['status'] == 'rejected':
            raise HTTPException(409, 'Rejected complaints are not analysed.')
        result = jsonable_encoder(complaint_intelligence(complaint_id, current_user))
        if result.get('status') == 'not_applicable':
            return result
        priority = result.get('smart_priority') or {}
        score = priority.get('score') if priority.get('status') == 'review_required' else None
        level = priority.get('level') if score is not None else None
        if isinstance(score, bool) or not isinstance(score, (int, float)) or not 0 <= score <= 100 or level not in {'low','medium','high','critical'}:
            score = level = None
        with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
            after = current_record(cur, complaint_id, lock=True)
            if before['updated_at'] != after['updated_at'] or before['status'] != after['status']:
                raise HTTPException(409, 'Complaint changed during analysis. Please run again.')
            cur.execute('''INSERT INTO public.complaint_ai_snapshots
                (complaint_id, record_updated_at, saved_at, result, priority_score, priority_level)
                VALUES (%s, %s, CURRENT_TIMESTAMP, %s, %s, %s)
                ON CONFLICT (complaint_id) DO UPDATE SET
                record_updated_at=EXCLUDED.record_updated_at, saved_at=EXCLUDED.saved_at,
                result=EXCLUDED.result, priority_score=EXCLUDED.priority_score,
                priority_level=EXCLUDED.priority_level RETURNING saved_at''',
                (complaint_id, after['updated_at'], Jsonb(result), score, level))
            saved_at = cur.fetchone()['saved_at']
        return {**result, '_snapshot': snapshot_metadata(saved_at, after['updated_at'], after['updated_at'])}
    except psycopg.Error:
        logger.exception('Analysis snapshot storage failed')
        raise HTTPException(503, 'Analysis could not be saved. Check database migration and connection.')


@router.get('/complaints/{complaint_id}/analysis')
def get_saved_analysis(complaint_id: UUID, response: Response, current_user: dict = Depends(officer)):
    response.headers.update(NO_CACHE)
    try:
        with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
            current = current_record(cur, complaint_id)
            cur.execute('SELECT result, saved_at, record_updated_at FROM public.complaint_ai_snapshots WHERE complaint_id=%s', (complaint_id,))
            saved = cur.fetchone()
        if saved is None:
            raise HTTPException(404, 'No saved analysis yet. Use Analyse Complaint first.')
        return {**saved['result'], '_snapshot': snapshot_metadata(saved['saved_at'], saved['record_updated_at'], current['updated_at'])}
    except psycopg.Error:
        logger.exception('Snapshot retrieval failed')
        raise HTTPException(503, 'Saved analysis unavailable. Check database setup.')


@router.get('/priority-queue')
def priority_queue(response: Response, current_user: dict = Depends(officer)):
    response.headers.update(NO_CACHE)
    try:
        with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
            cur.execute('''SELECT s.complaint_id, s.priority_score, s.priority_level, s.saved_at,
                s.record_updated_at FROM public.complaint_ai_snapshots s
                JOIN public.complaints c ON c.complaint_id=s.complaint_id
                WHERE c.data_origin IN ('resident_submission','municipal_record')
                AND c.status IN ('submitted','under_review','in_progress')
                AND c.updated_at=s.record_updated_at AND s.priority_score IS NOT NULL
                ORDER BY s.priority_score DESC, s.saved_at DESC''')
            return cur.fetchall()
    except psycopg.Error:
        logger.exception('Priority queue retrieval failed')
        raise HTTPException(503, 'Priority queue unavailable. Check database setup.')


@router.get('/complaints/{complaint_id}/photo')
def complaint_photo(complaint_id: UUID, current_user: dict = Depends(officer)):
    try:
        with get_connection() as conn, conn.cursor(row_factory=dict_row) as cur:
            row = current_record(cur, complaint_id)
    except psycopg.Error:
        logger.exception('Complaint photo lookup failed')
        raise HTTPException(503, 'Photograph unavailable.')
    data, media_type = read_photo(complaint_id, row['image_path'])
    return Response(content=data, media_type=media_type, headers=NO_CACHE)
