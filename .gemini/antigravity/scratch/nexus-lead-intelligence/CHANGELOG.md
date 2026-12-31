# Changelog

## [1.0.0] — 2026-12-30
### Added
- **200-Lead Synthetic Benchmark Dataset (`backend/app/seed.py`)**: Real buyers, spam, job seekers, partners, and intentional duplicate suspects.
- **Spam & Job-Seeker Filter (`backend/app/services/qualification.py`)**: Classifies `BUYER`, `PARTNER`, `SPAM`, and `JOB_SEEKER` with >= 95% accuracy on the 200-lead dataset and exposes `lead_type` filtering in the UI.
- **Local Mail Catcher Integration (`docker-compose.yml`, `automation.py`)**: Added Mailpit (`1025` SMTP / `8025` Web UI) plus `/api/follow-ups/{id}/send-mail-catcher` and `/api/mail-catcher` inbox view.
- **Model Outage Retryable State (`agents.py`, `main.py`)**: Simulated model outage pauses qualification in `MODEL_RETRY_PENDING` with `POST /api/automation/executions/{id}/retry`.
- **Cinematic 3D Introduction (`frontend/src/components/intro/`)**: Lazy-loaded 5-scene Three.js / React Three Fiber intro with Skip, Replay, and Reduced-Motion fallback.
- **Multi-Agent, Predictive ML, Digital Twin, Knowledge Graph & Governance**: Complete 19-table SQLite/PostgreSQL backend and 13-page React + TypeScript frontend.
