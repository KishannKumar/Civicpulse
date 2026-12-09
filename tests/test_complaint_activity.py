"""Phase 6 integration tests against a dedicated, disposable PostgreSQL database."""

from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient

from backend import auth, complaint_activity, main


MIGRATION = Path(__file__).resolve().parents[1] / 'database' / 'complaint_notes_and_history.sql'


@pytest.fixture(scope='module')
def phase6_database():
    dsn = os.environ.get('CIVICPULSE_PHASE6_TEST_DSN')
    if not dsn:
        pytest.skip('Set CIVICPULSE_PHASE6_TEST_DSN to a disposable PostgreSQL database.')

    def connect():
        return psycopg.connect(dsn)

    with connect() as conn:
        database_name = conn.execute('SELECT current_database()').fetchone()[0]
        if not database_name.startswith('civicpulse_phase6_test_'):
            pytest.fail('Phase 6 integration tests require a database named civicpulse_phase6_test_*.')
        conn.execute('''
            CREATE TABLE IF NOT EXISTS public.users (
                user_id UUID PRIMARY KEY, full_name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL, role TEXT NOT NULL, is_active BOOLEAN NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS public.complaints (
                complaint_id UUID PRIMARY KEY, user_id UUID REFERENCES public.users(user_id),
                title TEXT NOT NULL, description TEXT NOT NULL, category TEXT NOT NULL,
                latitude DOUBLE PRECISION, longitude DOUBLE PRECISION, address TEXT, region TEXT,
                council TEXT, image_path TEXT, status TEXT NOT NULL, data_origin TEXT NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP, resolved_at TIMESTAMPTZ
            );
        ''')
    return connect


def apply_migration(connect):
    with connect() as conn:
        conn.autocommit = True
        conn.execute(MIGRATION.read_text(encoding='utf-8'))


@pytest.fixture
def cases(phase6_database, monkeypatch):
    connect = phase6_database
    for module in (auth, complaint_activity, main):
        monkeypatch.setattr(module, 'get_connection', connect)

    users = {
        key: {'user_id': uuid4(), 'full_name': name, 'role': role}
        for key, name, role in (
            ('officer', 'Test Officer', 'officer'),
            ('owner', 'Test Owner', 'resident'),
            ('other', 'Other Resident', 'resident'),
        )
    }
    complaint_id = uuid4()
    with connect() as conn:
        for user in users.values():
            conn.execute('''
                INSERT INTO public.users (user_id, full_name, email, password_hash, role, is_active)
                VALUES (%s, %s, %s, 'unused-by-token-tests', %s, TRUE)
            ''', (user['user_id'], user['full_name'], f"{user['user_id']}@example.test", user['role']))
            user['email'] = f"{user['user_id']}@example.test"
        conn.execute('''
            INSERT INTO public.complaints (complaint_id, user_id, title, description, category, status, data_origin)
            VALUES (%s, %s, 'Test complaint', 'Isolated Phase 6 fixture', 'pothole', 'under_review', 'resident_submission')
        ''', (complaint_id, users['owner']['user_id']))
    apply_migration(connect)

    headers = {
        key: {'Authorization': f'Bearer {auth.create_access_token(user)}'}
        for key, user in users.items()
    }
    with TestClient(main.app) as client:
        yield client, f'/api/complaints/{complaint_id}', headers, users, connect


def test_notes_validate_persist_and_remain_officer_only(cases):
    client, path, headers, users, connect = cases
    endpoint = f'{path}/notes'
    assert client.get(endpoint).status_code == 401
    for role in ('owner', 'other'):
        assert client.get(endpoint, headers=headers[role]).status_code == 403
        assert client.post(endpoint, json={'note_text': 'Denied'}, headers=headers[role]).status_code == 403
    empty = client.get(endpoint, headers=headers['officer'])
    assert empty.json() == []
    assert empty.headers['cache-control'] == 'no-store'
    for invalid in (' \t\n ', 'a' * 4001, 'invalid\x00note'):
        assert client.post(endpoint, json={'note_text': invalid}, headers=headers['officer']).status_code == 422
    missing = f'/api/complaints/{uuid4()}/notes'
    assert client.get(missing, headers=headers['officer']).status_code == 404
    assert client.post(missing, json={'note_text': 'Valid'}, headers=headers['officer']).status_code == 404

    payload = {'note_text': '  First note\nSecond line  ', 'officer_id': str(users['owner']['user_id'])}
    first = client.post(endpoint, json=payload, headers=headers['officer'])
    second = client.post(endpoint, json={'note_text': 'Second note'}, headers=headers['officer'])
    assert first.status_code == second.status_code == 201
    assert first.json()['officer_name'] == 'Test Officer'
    assert first.json()['note_text'] == 'First note\nSecond line'
    apply_migration(connect)
    assert client.get(endpoint, headers=headers['officer']).json() == [first.json(), second.json()]
    assert 'First note' not in client.get(path, headers=headers['owner']).text
    assert client.get(f'{path}/status-history', headers=headers['owner']).json() == []


def test_public_history_ownership_and_legacy_complaints(cases):
    client, path, headers, users, connect = cases
    endpoint = f'{path}/status-history'
    assert client.get(endpoint).status_code == 401
    assert client.get(endpoint, headers=headers['owner']).json() == []
    assert client.get(endpoint, headers=headers['other']).status_code == 404
    assert client.get(f'/api/complaints/{uuid4()}/status-history', headers=headers['officer']).status_code == 404
    assert client.patch(f'{path}/status', json={'status': 'resolved'}, headers=headers['owner']).status_code == 403
    for status in ('in_progress', 'resolved'):
        result = client.patch(f'{path}/status', json={'status': status}, headers=headers['officer'])
        assert result.status_code == 200
        assert result.json()['changed'] is True
    updated = result.json()['complaint']
    assert updated['updated_at'] == updated['resolved_at']

    officer_history = client.get(endpoint, headers=headers['officer']).json()
    resident_history = client.get(endpoint, headers=headers['owner']).json()
    assert [(row['previous_status'], row['new_status']) for row in resident_history] == [
        ('under_review', 'in_progress'), ('in_progress', 'resolved')
    ]
    assert all(set(row) == {'history_id', 'previous_status', 'new_status', 'changed_at'} for row in resident_history)
    assert officer_history[-1]['officer_name'] == 'Test Officer'
    assert resident_history[-1]['changed_at'] == updated['updated_at']
    with connect() as conn:
        actor = conn.execute('SELECT changed_by FROM public.complaint_status_history WHERE history_id = %s',
                             (resident_history[-1]['history_id'],)).fetchone()[0]
    assert actor == users['officer']['user_id']

    repeated = client.patch(f'{path}/status', json={'status': 'resolved'}, headers=headers['officer']).json()
    assert repeated['changed'] is False
    assert repeated['complaint'] == updated
    assert client.get(endpoint, headers=headers['owner']).json() == resident_history


def test_history_insert_failure_rolls_back_status_update(cases):
    client, path, headers, users, _ = cases
    original = client.get(path, headers=headers['owner']).json()
    main.app.dependency_overrides[auth.get_current_user] = lambda: {**users['officer'], 'user_id': uuid4()}
    try:
        result = client.patch(f'{path}/status', json={'status': 'resolved'})
    finally:
        main.app.dependency_overrides.pop(auth.get_current_user, None)
    assert result.status_code == 500
    assert client.get(path, headers=headers['owner']).json() == original
    assert client.get(f'{path}/status-history', headers=headers['owner']).json() == []


@pytest.mark.parametrize('targets', [('resolved', 'resolved'), ('resolved', 'in_progress')])
def test_concurrent_updates_record_only_actual_transitions(cases, targets):
    client, path, headers, _, _ = cases

    def update(status):
        return client.patch(f'{path}/status', headers=headers['officer'], json={'status': status})

    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(update, targets))
    assert all(response.status_code == 200 for response in responses)
    history = client.get(f'{path}/status-history', headers=headers['officer']).json()
    assert len(history) == sum(response.json()['changed'] for response in responses) == len(set(targets))
    assert history[0]['previous_status'] == 'under_review'
    if len(history) == 2:
        assert history[1]['previous_status'] == history[0]['new_status']
    assert client.get(path, headers=headers['owner']).json()['status'] == history[-1]['new_status']
