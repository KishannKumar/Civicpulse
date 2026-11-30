from pathlib import Path
import csv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from shared.contracts import Complaint

app = FastAPI(title='CivicPulse AI Starter')
app.add_middleware(CORSMiddleware, allow_origins=['http://localhost:5173','http://127.0.0.1:5173'], allow_methods=['GET'], allow_headers=['*'])
ROOT = Path(__file__).resolve().parents[1]

@app.get('/api/health')
def health():
    return {'status': 'ok', 'stage': 'starter', 'ai_ready': False}

@app.get('/api/complaints', response_model=list[Complaint])
def complaints():
    # Read-only demonstration. Bala: replace with database retrieval.
    with (ROOT / 'datasets/synthetic/sample_complaints.csv').open(encoding='utf-8', newline='') as f:
        return [Complaint(**{**row, 'resolved_at': row['resolved_at'] or None}) for row in csv.DictReader(f)]
