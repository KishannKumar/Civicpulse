# CivicPulse AI cloud deployment guide

This guide prepares an independent demo. Use fictional reports, dedicated credentials, and a fresh Neon database. The operational database and the existing Netlify deployment stay in service during preparation.

## Hosting decision

| Component | Recommended setup | Free-tier limits and caveats |
| --- | --- | --- |
| Frontend | Reuse the existing Netlify project. | Confirm the account's current deploy and traffic allowances. The public homepage is reachable. Its `/login` deep link currently returns 404 and its bundle includes the old loopback API default. [Netlify Vite docs](https://docs.netlify.com/build/frameworks/framework-setup-guides/vite/) · [Plans](https://www.netlify.com/pricing/) |
| PostgreSQL | Neon Free, project `civicpulse-demo`, database `civicpulse_demo`, PostgreSQL 17. | 1 GB of PostgreSQL storage, 100 CU-hours and 5 GB of public transfer per project per month. Compute sleeps when idle. Keep the account on Free. [Neon pricing](https://neon.com/pricing) |
| Full backend and AI | OCI Always Free Ampere A1, one Linux Arm64 VM with 2 OCPUs and 12 GB RAM, subject to availability. | Home-region capacity can be unavailable and idle machines may be reclaimed. Oracle may require payment-card verification. Work within the Always Free allocations without upgrading to paid resources. [OCI Free Tier](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier.htm) · [Always Free limits](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm) |
| Photograph storage | Recommend a **private Neon Object Storage bucket**, pending approval and integration. | Neon Free includes 5 GB of object storage per project. Object-storage egress counts toward the public transfer allowance. [Neon pricing](https://neon.com/pricing) · [Neon Object Storage](https://neon.com/blog/building-neon-object-storage) |

Render Free offers 0.1 CPU and 512 MB RAM, sleeps after inactivity, and has no persistent disk. A local authenticated analysis using cached weights took about 19 seconds on the first request, about 0.6 seconds warm, and peaked at about 2.64 GiB of process working set. That makes Render Free unsuitable for all six features. Hugging Face now requires a subscription to create a Docker Space on CPU Basic. If OCI capacity is unavailable, the previously verified Windows demo tunnel remains the zero-cost short-term fallback while that computer is online. [Render compute plans](https://render.com/docs/compute-plans) · [Render Free limitations](https://render.com/docs/free) · [Hugging Face Spaces eligibility](https://huggingface.co/docs/huggingface_hub/guides/manage-spaces)

### AI runtime

- **AI Photo Identifier** uses OpenAI CLIP ViT-B/32 and multilingual MiniLM. **Complaint Pattern Finder** uses the tracked `pattern_model.joblib` classifier with MiniLM embeddings. **Root-Cause Detective** uses multilingual MiniLM plus the tracked knowledge JSON. **Problem Comeback Detector** can load MiniLM for candidate comparison. **Smart Priority Assistant** uses the tracked reference statistics and rules. **Civic Risk Radar** runs CPU DBSCAN over the complaint rows.
- The trained pattern classifier is about 4 KB. The observed cache contains roughly 577 MiB for CLIP, 87 MiB for `all-MiniLM-L6-v2`, and 449 MiB for multilingual MiniLM weights, plus tokenizer and configuration files. Multiple in-process model instances can coexist. Use one Uvicorn worker. The first uncached analysis must download weights, so allow outbound HTTPS to Hugging Face and keep `HF_HOME` on a persistent mount. Run an officer analysis to warm and validate the models after provisioning. An API health response checks PostgreSQL and does not load or validate model weights.
- The Dockerfile uses Python 3.12 and CPU-only PyTorch wheels. ARM CPU wheels are available, but the container, cold start, model accuracy, and response time on the OCI VM still need verification. Watch memory during the cold test, test a second warm request, and check the HTTPS proxy timeout. A Cloudflare Quick Tunnel can be used for a short demo without a stable hostname. Cloudflare's proxy can time out a slow first request, so warm the models through the VM's loopback listener first. [PyTorch CPU wheels](https://download.pytorch.org/whl/cpu/torch/) · [Cloudflare proxy limits](https://developers.cloudflare.com/fundamentals/reference/connection-limits/)

## Environment variables

| Variable | Where | Value or purpose |
| --- | --- | --- |
| `DATABASE_URL` | Backend only | Neon connection string for `civicpulse_demo`. Use the dashboard-generated connection string and retain its TLS options. `sslmode=verify-full` verifies the server identity when the client trusts its CA. Use the direct URL for administrative SQL and the pooled URL for the app if pooling is enabled. [Neon TLS guide](https://neon.com/docs/connect/connect-securely) |
| `JWT_SECRET_KEY` | Backend only | A new cryptographically random signing key for the cloud demo. Keep it private and stable across restarts. Use at least 32 random bytes. |
| `JWT_ALGORITHM` | Backend only, optional | Defaults to `HS256`. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Backend only, optional | Access token lifetime in minutes. Uses the backend default when omitted. |
| `CORS_ALLOWED_ORIGINS` | Backend | `https://civicpulse-rst7.netlify.app`. Add exact approved preview origins using commas if needed. Local Vite origins are allowed automatically. |
| `PORT` | Backend | Platform-assigned listening port. The Dockerfile defaults to `8000`. |
| `COMPLAINT_UPLOAD_DIR` | Backend, optional | Absolute private directory for the existing filesystem store. The container defaults to `/var/lib/civicpulse/complaints`. Local development still defaults to `uploads/complaints`. |
| `HF_HOME` | Backend, optional | Persistent cache for public model files. The container defaults to `/var/lib/civicpulse/huggingface`. |
| `OFFICER_NAME`, `OFFICER_EMAIL`, `OFFICER_PASSWORD` | One-off backend process | Officer provisioning inputs. Enter them securely for that process and omit them from the long-running service environment. |
| `VITE_API_BASE_URL` | Netlify build | Public HTTPS backend origin, with no API path, such as `https://api.example.com`. This value is public. Netlify builds reject missing, non-HTTPS and loopback values. |

## After you approve deployment

1. **Confirm the Git connection.** In the existing Netlify site's build settings, confirm that it deploys `KishannKumar/Civicpulse` from `antigravity-development`. The local `kishann` remote points to the official repository. `Poshhha/Civicpulse` is retained as `upstream`. Reuse the current Netlify site to keep its history.
2. **Create the database on Neon Free.** Create project `civicpulse-demo` with PostgreSQL 17, then create database `civicpulse_demo`. In Neon's SQL Editor select that database and verify `SELECT current_database();`. Apply [cloud_bootstrap.sql](../database/cloud_bootstrap.sql) once. It uses one transaction, refuses a different database name or existing app tables, and contains structure only. It creates users, complaints, snapshots, Phase 6 notes and status history, plus the relevant constraints and indexes. The older `database/schema.sql` remains a historical reference. Avoid running the separate existing Phase 6 migration after this fresh bootstrap. If a database already contains app tables, review its schema before planning any incremental migration.
3. **Set up the backend on an Always Free-eligible VM.** Install Docker on the Linux Arm64 VM and check out the approved code. Store the backend variables above in a private environment file on the VM outside the checkout, with owner-only permissions. Run the build and start commands below. Use a named Docker volume for the existing private upload store and model cache. Confirm that `/api/health` returns HTTP 200 before opening public access.
4. **Expose HTTPS.** Put a TLS reverse proxy in front of loopback port 8000 using an HTTPS hostname you already control. Alternatively, run `cloudflared tunnel --url http://127.0.0.1:8000` on the VM for a short demo. A Quick Tunnel gets a new hostname when restarted and has no uptime guarantee. Keep PostgreSQL and the raw port 8000 private. Verify the public health URL. [Cloudflare Quick Tunnels](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/)
5. **Provision fictional accounts and complaints.** In the backend container, use the interactive officer command below. Register a fictional resident through the frontend after connecting it. To load the optional [fictional demo seed](../database/cloud_demo_seed.sql), use `resident@demo.example` for that resident and run the seed in the Neon SQL Editor against `civicpulse_demo`. It inserts seven fictional reports; running it again leaves existing fixture rows intact. Upload only fictional images through the app, and run AI analysis through the normal officer workflow to generate real snapshots.
6. **Update the existing Netlify site.** Set `VITE_API_BASE_URL` in its build environment. The checked-in Netlify settings specify base `frontend`, command `npm run build`, publish `dist`, and the SPA rewrite for routes like `/login`. Deploy the approved branch only after the public backend is healthy. Reload a deep link and verify the API origin, both logins, ownership checks, photo access, notes, status history, export, both languages, and cold and warm AI calls.

```bash
docker build -t civicpulse-ai .
docker run -d --name civicpulse --restart unless-stopped \
  --env-file /secure/path/civicpulse-cloud.env \
  --mount source=civicpulse-data,target=/var/lib/civicpulse \
  -p 127.0.0.1:8000:8000 civicpulse-ai
curl --fail http://127.0.0.1:8000/api/health

docker exec -it civicpulse python -c 'import getpass, os; from backend.seed_officers import create_officer; os.environ["OFFICER_NAME"] = input("Officer name: "); os.environ["OFFICER_EMAIL"] = input("Officer demo email: "); os.environ["OFFICER_PASSWORD"] = getpass.getpass("Officer demo password: "); create_officer()'
```

## Photo storage approval

The existing upload and read paths support a private disk mount now. A named volume survives container replacement on the same VM. Keep its backups private and account for VM or volume loss. With approval, add a Neon S3-compatible adapter using a private bucket and server-side credentials, scoped to the demo branch and uploads bucket wherever supported. Keep the existing UUID-derived object paths and FastAPI ownership and officer checks. The browser should continue to fetch photos through authenticated FastAPI endpoints. The AI adapter should receive bytes through the same private retrieval path. Limit volume and request traffic to the free quotas. No object storage integration is included in this preparation.
