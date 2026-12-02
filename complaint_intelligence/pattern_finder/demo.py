"""Run real inference on the existing seven sample complaints after training."""
import json
from .features import ROOT
from .pairs import read_csv
from complaint_intelligence.correlation import find_related_complaints

def main():
    rows=read_csv(ROOT/'datasets/synthetic/sample_complaints.csv')
    current=max((r for r in rows if r['category']=='bad_odour'),key=lambda r:r['created_at'])
    result=find_related_complaints(current,rows)
    print(json.dumps(result,indent=2,allow_nan=False))
if __name__=='__main__': main()
