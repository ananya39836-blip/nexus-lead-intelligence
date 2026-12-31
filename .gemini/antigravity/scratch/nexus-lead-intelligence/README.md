# NEXUS Lead Intelligence

**Installable Lead Intake, Qualification, Routing & Follow-Up Automation Hub**

### Live Hosted Deployment
- **Frontend (Vercel)**: https://nexus-lead-intelligence.vercel.app
- **Backend API (Render)**: https://nexus-lead-intelligence-yz69.onrender.com
- **API Health & Swagger Docs**: https://nexus-lead-intelligence-yz69.onrender.com/docs  
  *(Note: The Render free-tier backend spins down after inactivity; the first request may take ~30–50 seconds to wake up.)*

NEXUS filters spam and job-seeker noise, scores and explains real buyer inquiries, routes leads to matched sales representatives, gates every first-reply draft behind human approval before sending to a local mail catcher, and logs every automation step.

---

## 1. Install (One-Command Docker Compose or Local)

### Option A — One-Command Docker Compose (Includes Mailpit Mail Catcher)
```bash
docker compose up --build
```
- **Web App**: http://localhost:5173
- **FastAPI Docs**: http://localhost:8000/docs
- **Mailpit Mail Catcher UI**: http://localhost:8025

### Option B — Clean Local Install (Without Docker)
1. **Backend**:
   ```bash
   cd backend
   pip install -r requirements.txt
   python -m uvicorn app.main:app --reload --port 8000
   ```
2. **Frontend** (new terminal):
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
Open **http://localhost:5173**. On first boot, NEXUS creates the database and seeds **200 synthetic sample leads** (real buyers, spam, job seekers, partners, and duplicates).

---

## 2. Configure
Copy `.env.example` to `.env` (optional; sensible defaults work out of the box):
- `NEXUS_SECRET_KEY`: Signing key for bearer tokens
- `NEXUS_DATABASE_URL`: Defaults to `sqlite:///./data/nexus.db` (supports PostgreSQL)
- `NEXUS_SMTP_HOST` / `NEXUS_SMTP_PORT`: Set to `mailpit` / `1025` (or `localhost` / `1025`) for local SMTP capture

---

## 3. Use
1. **Lead Intake (`/intake`)**: Submit website/form leads or upload a CSV; duplicates are flagged without auto-merging.
2. **Lead Intelligence (`/leads`)**: Filter by **Lead Type** (`BUYER`, `SPAM`, `JOB_SEEKER`, `PARTNER`) or **Category** (`HIGH_PRIORITY`, `QUALIFIED`, `NURTURE`, `LOW_PRIORITY`).
3. **Qualification & Routing (`/qualification`, `/routing`)**: Inspect 5-dimension scores + written reasons, adjust thresholds, and route leads via 6 strategies.
4. **Approval & Mail Catcher (`/automation`)**: Edit/approve first-reply drafts, click **Send to Mail Catcher**, and view captured replies in the Mail Catcher inbox or at `http://localhost:8025`.
5. **Pipeline & Run Logs (`/pipeline`, `/observability`)**: Track stages (`NEW`, `CONTACTED`, `RESPONDED`, `MEETING_SCHEDULED`, `CONVERTED`, `LOST`), inspect per-lead run logs, and retry failed steps after a simulated model outage.

---

## 4. Troubleshoot
- **Port 8000 in use**: Stop any stale Python/uvicorn process and restart `python -m uvicorn app.main:app --port 8000` inside `backend/`.
- **`tsc: Permission denied` on Linux**: Run `rm -rf node_modules && npm install` inside `frontend/`.

---

## 5. Uninstall / Reset
- **Reset Demo Data**: Click **Reset Demo Dataset** in **Observability & Logs** (or `POST /api/demo/reset`).
- **Docker Uninstall**: `docker compose down -v`
- **Local Uninstall**: Delete `backend/data/nexus.db` and the project directory.
