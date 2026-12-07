from datetime import datetime, timedelta, timezone
from analytics.civic_risk_radar import detect_hotspots
import pytest
NOW=datetime(2026,12,7,tzinfo=timezone.utc)
def row(i,lat=5.4,lon=100.3,**changes):
    return dict({'complaint_id':str(i),'latitude':lat,'longitude':lon,'category':'pothole','data_origin':'synthetic','region':'island','status':'submitted','created_at':NOW.isoformat()},**changes)
def run(rows,**kw): return detect_hotspots(rows,as_of=NOW,**kw)
def test_two_clusters_and_noise():
    r=run([row(i,5.4+i*.0001) for i in range(3)]+[row(i+3,5.45+i*.0001) for i in range(3)]+[row(8,5.6)])
    assert r['hotspot_count']==2 and r['isolated_reports']==1
    assert sum(h['report_count'] for h in r['hotspots'])==6
@pytest.mark.parametrize('field,value',[('data_origin','resident_submission'),('region','mainland')])
def test_separate_groups(field,value):
    assert run([row(1),row(2),row(3,**{field:value})])['hotspot_count']==0
def test_filters():
    r=run([row(1),row(1),row(2,latitude=None),row(3,data_origin='nyc311'),row(4,created_at=(NOW+timedelta(days=1)).isoformat()),row(5,status='rejected'),row(6,created_at=(NOW-timedelta(days=31)).isoformat())])
    assert r['eligible_reports']==1 and sum(r['excluded'].values())==6

def test_active_and_recent_counts():
    r=run([row(1),row(2,status='resolved',resolved_at=NOW.isoformat()),row(3,created_at=(NOW-timedelta(days=12)).isoformat())]); h=r['hotspots'][0]
    assert h['active_count']==2 and h['recent_count']==2 and 0<=h['attention_score']<=100

def test_order_stable():
    rows=[row(i) for i in range(4)]
    assert run(rows)==run(list(reversed(rows)))

def test_empty(): assert run([])['hotspots']==[]
def test_bad_settings():
    with pytest.raises(ValueError): run([],eps_m=0)
