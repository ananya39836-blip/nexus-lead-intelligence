# NEXUS System Architecture & API Reference

## Core Subsystems
1. **Multi-Source Intake (`app/services/intake.py`)**: Email/phone normalization, company & industry standardization, data quality scoring, data lineage tracking (`DataLineage`), CSV bulk import, and non-destructive duplicate detection.
2. **Qualification Engine (`app/services/qualification.py`)**: 5 weighted dimensions (`business_fit`, `engagement_quality`, `purchase_intent`, `commercial_potential`, `data_confidence`), versioned `QualificationResult` history, and composite `priority_index`.
3. **Intelligent Routing (`app/services/routing.py`)**: 6 strategies (`composite`, `round_robin`, `industry`, `geographic`, `workload`, `priority`) with `UNASSIGNED_QUEUE` safeguard.
4. **Follow-up Automation (`app/services/automation.py`)**: Idempotent `AutomationExecution` records, approval-gated simulated outreach drafts, and adaptive outcome branching (`POSITIVE_RESPONSE`, `NO_RESPONSE`, `TIMING_UNSUITABLE`, `DO_NOT_CONTACT`).
5. **Multi-Agent Orchestrator (`app/services/agents.py`)**: `IntakeIntelligenceAgent`, `QualificationIntelligenceAgent`, `RoutingIntelligenceAgent`, `EngagementIntelligenceAgent`, `PerformanceIntelligenceAgent`, `AutonomousQAAgent`, and `OrchestratorAgent`.
6. **Predictive ML, Cognitive, Twin & Enterprise Suite (`ml_engine.py`, `cognitive.py`, `digital_twin.py`, `governance.py`, `enterprise_suite.py`)**: Model Registry, Drift Monitor, NCRE 8-stage reasoning, Counterfactuals, Operational Digital Twin, NAIE, Knowledge Graph, Decision Memory, Entity Resolution, and FedAvg Simulation.

## Key API Endpoints
- `POST /api/auth/login`, `GET /api/auth/me`, `GET /api/users`
- `GET /api/leads`, `POST /api/leads`, `POST /api/leads/import-csv`, `GET /api/leads/{id}`, `PATCH /api/leads/{id}`, `DELETE /api/leads/{id}`
- `POST /api/leads/{id}/qualify`, `POST /api/leads/{id}/route`, `POST /api/routing/batch-unassigned`
- `GET /api/follow-ups`, `POST /api/follow-ups/generate-draft`, `POST /api/follow-ups/{id}/approve`, `POST /api/follow-ups/{id}/outcome`
- `GET /api/agents/registry`, `GET /api/agents/executions`, `POST /api/agents/orchestrate/{lead_id}`, `POST /api/agents/qa-heal`
- `GET /api/ml/models`, `POST /api/ml/train`, `POST /api/ml/models/{id}/deploy`, `GET /api/ml/predict/{lead_id}`, `GET /api/ml/drift`
- `GET /api/twin/snapshot`, `POST /api/twin/simulate`, `GET /api/v1/knowledge-graph`, `GET /api/v1/decision-memory`, `GET /api/v1/entity-resolution`, `POST /api/v1/federation/learning`
- `GET /api/governance/approvals`, `GET /api/governance/naie`, `GET /api/governance/anomalies`, `GET /api/governance/health-index`
