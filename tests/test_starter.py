from fastapi.testclient import TestClient
from backend.main import app
from complaint_intelligence.geographic import distance_m
from complaint_intelligence.correlation import relationship_score
from analytics.priority import priority_score

def test_health():
    assert TestClient(app).get('/api/health').json()['ai_ready'] is False

def test_complaints_require_authentication():
    response = TestClient(app).get('/api/complaints')
    assert response.status_code == 401


def test_intelligence_requires_authentication():
    client = TestClient(app)
    assert client.get('/api/intelligence/hotspots').status_code == 401
    assert client.get('/api/intelligence/complaints/00000000-0000-0000-0000-000000000001').status_code == 401

def test_distance():
    assert distance_m(5,100,5,100)==0
    assert 110 < distance_m(0,0,.001,0) < 112

def test_scores():
    assert abs(relationship_score(1,1,1,1)-1)<1e-8
    assert abs(priority_score(1,1,1,1,1,1)-100)<1e-8
