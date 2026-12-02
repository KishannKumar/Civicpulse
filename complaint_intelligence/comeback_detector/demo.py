"""Run a clearly synthetic example; --combined requires working original modules."""
import argparse,json
from .detector import ComebackDetector
from .evaluate import SmokeEncoder
from .integration import assess

def example():
    old={'complaint_id':'DEMO-OLD','description':'The roadside drain is blocked by leaves and water cannot flow.','category':'blocked_drain','latitude':5.41574,'longitude':100.33428,'created_at':'2026-11-10T08:00:00+08:00','resolved_at':'2026-11-12T08:00:00+08:00','status':'resolved','data_origin':'synthetic','incident_id':'DEMO-I1','incident_id_verified':True,'asset_id':'DEMO-DRAIN-1','asset_id_verified':True}
    new=dict(old,complaint_id='DEMO-NEW',incident_id='DEMO-I2',created_at='2026-11-25T08:00:00+08:00',resolved_at=None,status='submitted',description='Leaves are blocking the roadside drain and water cannot flow.')
    return new,[old]

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--smoke',action='store_true'); ap.add_argument('--combined',action='store_true'); args=ap.parse_args()
    if args.smoke and args.combined: ap.error('Smoke and combined are separate modes')
    q,h=example()
    if args.combined: result=assess(q,h)
    else: result=ComebackDetector(encoder=SmokeEncoder() if args.smoke else None,encoder_name='lexical_smoke_only' if args.smoke else None).detect(q,h)
    print(json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False))
if __name__=='__main__':main()
