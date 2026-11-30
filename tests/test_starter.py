from fastapi.testclient import TestClient
from backend.main import app
from complaint_intelligence.geographic import distance_m
from complaint_intelligence.correlation import relationship_score
from analytics.priority import priority_score

def test_health():
    assert TestClient(app).get('/api/health').json()['ai_ready'] is False

def test_sample_records():
    response = TestClient(app).get('/api/complaints')
    assert response.status_code == 200
    assert len(response.json()) == 7
    assert all(r['data_origin']=='synthetic' for r in response.json())
    assert 'ground_truth_incident_id' not in response.json()[0]

def test_distance():
    assert distance_m(5,100,5,100)==0
    assert 110 < distance_m(0,0,.001,0) < 112

def test_scores():
    assert abs(relationship_score(1,1,1,1)-1)<1e-8
    assert abs(priority_score(1,1,1,1,1,1)-100)<1e-8
