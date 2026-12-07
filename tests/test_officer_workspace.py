from datetime import datetime, timezone, timedelta
from uuid import uuid4
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from backend.officer_workspace import read_photo, snapshot_metadata
from backend.main import app


def test_snapshot_metadata():
    now = datetime.now(timezone.utc)
    assert not snapshot_metadata(now, now, now)['record_changed']
    assert snapshot_metadata(now, now, now+timedelta(seconds=1))['record_changed']


def test_photo_valid(tmp_path):
    uid = uuid4(); folder = tmp_path/'uploads'/'complaints'; folder.mkdir(parents=True)
    image = b'\x89PNG\r\n\x1a\nexample'; (folder/f'{uid}.png').write_bytes(image)
    assert read_photo(uid, f'uploads/complaints/{uid}.png', tmp_path) == (image, 'image/png')


@pytest.mark.parametrize('path', [None, '../secret.png', 'uploads/complaints/other.jpg', 'uploads/complaints/test.svg'])
def test_photo_wrong_path(tmp_path, path):
    with pytest.raises(HTTPException) as exc: read_photo(uuid4(), path, tmp_path)
    assert exc.value.status_code == 404


def test_photo_invalid_type(tmp_path):
    uid=uuid4(); folder=tmp_path/'uploads'/'complaints'; folder.mkdir(parents=True)
    (folder/f'{uid}.jpg').write_bytes(b'<html>not a photo</html>')
    with pytest.raises(HTTPException) as exc: read_photo(uid, f'uploads/complaints/{uid}.jpg', tmp_path)
    assert exc.value.status_code == 415


def test_workspace_requires_authentication():
    client=TestClient(app); base='/api/officer-workspace'; uid=uuid4()
    assert client.get(base+'/priority-queue').status_code==401
    assert client.get(f'{base}/complaints/{uid}/photo').status_code==401
    assert client.get(f'{base}/complaints/{uid}/analysis').status_code==401
    assert client.post(f'{base}/complaints/{uid}/analysis').status_code==401
