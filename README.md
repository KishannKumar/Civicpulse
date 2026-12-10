# CivicPulse AI

CivicPulse AI is a CAT304 sustainability project at Universiti Sains Malaysia. It supports SDG 11 through a bilingual civic complaint portal for Penang Island (MBPP) and Mainland (MBSP).

Residents can submit geolocated complaints with photos and track their status. Officers can manage complaints, save AI investigations, review the priority queue and Civic Risk Radar, export analytics, and add private investigation notes. Status history records changes made after the Phase 6 migration.

## Run locally

Use an existing Python environment with the project dependencies, or create a virtual environment with a Python version supported by the installed PyTorch packages. The frontend requires Node.js and npm.

From the project root in PowerShell:

```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

Before starting the backend, copy `.env.example` to `.env` and configure a local PostgreSQL connection and a private JWT signing key. The current backend expects a provisioned `users` and `complaints` schema. The historical `database/schema.sql` documents the original starter schema. On an existing compatible database, follow the [officer workspace setup](docs/OFFICER_WORKSPACE.md) for AI snapshots and the [Phase 6 rollout guide](docs/PHASE_6_DATABASE.md) for notes and history.

From another PowerShell window:

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd run dev
```

Open [CivicPulse](http://127.0.0.1:5173) or the [FastAPI docs](http://127.0.0.1:8000/docs). Residents register through the site. An administrator provisions officer accounts in PostgreSQL. The frontend defaults to `http://127.0.0.1:8000`. Set `VITE_API_BASE_URL` before building if the API lives elsewhere.

## Verify

Use an isolated PostgreSQL connection for backend tests. Set `DATABASE_URL` for the test process and set `CIVICPULSE_PHASE6_TEST_DSN` to a separate disposable database named `civicpulse_phase6_test_*` to enable the Phase 6 integration tests.

```powershell
.venv\Scripts\python.exe -m pytest -q
Set-Location frontend
npm.cmd run build
```

The repository includes runtime AI artifacts and supporting datasets. Keep the local environment file, uploaded complaint photos, database backups, virtual environments and generated build files out of Git.

For a fresh cloud demo, see the [cloud deployment guide](docs/CLOUD_DEPLOYMENT.md).
