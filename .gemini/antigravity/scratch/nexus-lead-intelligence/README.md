# NEXUS Lead Intelligence

**Autonomous Lead Intelligence, Qualification & Workflow Orchestration Hub**

NEXUS transforms fragmented multi-source lead submissions into structured, explainable intelligence and coordinates automated routing, approval-gated follow-up sequences, predictive modeling, operational digital twin simulations, and multi-agent governance.

## Architecture Overview
- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS, Recharts, Lucide React (`frontend/`)
- **Backend**: Python, FastAPI, Pydantic v2, SQLAlchemy 2.x (`backend/`)
- **Database**: SQLite (`backend/data/nexus.db`, PostgreSQL-compatible via `NEXUS_DATABASE_URL`)
- **Intelligence & ML**: 5-Dimension Explainable Qualification Engine, Scikit-Learn Predictive Pipeline (`LogisticRegression`, `RandomForest`, `GradientBoosting`), NCRE Cognitive Reasoning, Contextual Bandit & FedAvg Prototypes, Operational Digital Twin, Enterprise Knowledge Graph

## Local Execution

### 1. Backend (FastAPI)
```powershell
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
On first startup, the backend initializes all 19 relational tables and seeds a **55-lead synthetic demonstration dataset** (`is_synthetic=True`), 6 sales representatives, 5 RBAC users, 4 adaptive workflows, ML benchmark models, and NAIE insights.

### 2. Frontend (React + Vite)
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

### Demo Credentials (RBAC)
| Role | Username | Password |
| --- | --- | --- |
| Administrator | `admin` | `admin123` |
| Manager | `manager` | `manager123` |
| Sales Representative | `rep` | `rep123` |
| Analyst | `analyst` | `analyst123` |
| Viewer | `viewer` | `viewer123` |

## Testing
```powershell
cd backend
python -m pytest -v tests/
```

## Known Limitations & Governance Boundaries
- **Synthetic Benchmark ML**: When fewer than 30 real `CONVERTED`/`LOST` outcomes exist, the ML pipeline trains on clearly labeled synthetic data (`is_synthetic_data=True`) and explicitly states it does not establish real-world conversion accuracy.
- **Simulated Communications & Federation**: External email/SMS/CRM integrations and FedAvg multi-node training run in safe local simulation mode unless authorized external credentials are configured.
- **Human-in-the-Loop**: External outreach drafts and high-risk policy changes require explicit human approval.
