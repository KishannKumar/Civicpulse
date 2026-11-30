# CivicPulse AI — Starter (not completed)
CAT304, USM. English-only, six complaint categories. Two portals, six intended intelligent features. Restarted independently of Bala's existing repository.

## Run locally (Windows PowerShell, from project root)
Use Python 3.11 or 3.12 for later ML compatibility and Node.js 22. Install Git separately.
```
py -3.11 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m uvicorn backend.main:app --reload
```
Open http://127.0.0.1:8000/api/health or http://127.0.0.1:8000/docs.
In a second terminal:
```
cd frontend
npm install
npm run dev
```
Open http://localhost:5173, choose Officer portal, click Load sample complaints.
To test, in a terminal at the project root:
```
.venv\Scripts\python.exe -m pytest -q
```
## Current state
Working starter API, read-only synthetic CSV retrieval, basic React screens, shared complaint schema, distance utility, two experimental scoring functions, PostgreSQL schema draft and four tests. Resident submission is a non-persistent preview. No photo inference, trained models, database connection, real maps, or full AI features yet. Seven synthetic sample rows and one unverified knowledge entry are examples, not final datasets. NYC and image datasets are not downloaded. No credentials needed for starter.
## Next
See `docs/WORK_DIVISION.md`. Upload to a new GitHub repository once local startup works. Keep `main` stable and create four feature branches. Git branches are created in Git, not in a ZIP.
