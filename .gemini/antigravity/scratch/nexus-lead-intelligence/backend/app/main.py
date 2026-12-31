"""FastAPI Application Entrypoint & REST API Routers for NEXUS Lead Intelligence."""

from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
import json
from fastapi import Depends, FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from app.config import (
    DEFAULT_PRIORITY_WEIGHTS,
    DEFAULT_SCORING_WEIGHTS,
    DEFAULT_THRESHOLDS,
    ENVIRONMENT,
)
from app.database import SessionLocal, get_db, init_db
from app.models import (
    ActivityEvent,
    AgentExecution,
    AnomalyAlert,
    AutomationExecution,
    AutomationWorkflow,
    DataLineage,
    FollowUpTask,
    HumanApproval,
    IntegrationConfig,
    Lead,
    MLModelRecord,
    NAIERecommendation,
    QualificationResult,
    Representative,
    RoutingAssignment,
    SystemSetting,
    User,
)
from app.schemas import (
    ApprovalDecisionRequest,
    CounterfactualRequest,
    DraftRequest,
    LeadCreate,
    LeadUpdate,
    LoginRequest,
    OutcomeRequest,
    RepUpdate,
    RouteRequest,
    ScenarioRequest,
    SettingsUpdate,
)
from app.security import (
    create_access_token,
    get_current_user,
    require_min_role,
    verify_password,
)
from app.seed import seed_demo_dataset
from app.services.agents import (
    ACTION_AUTHORIZATION_MATRIX,
    AGENT_CAPABILITY_REGISTRY,
    run_orchestration_pipeline,
    run_performance_agent,
    run_qa_self_healing_agent,
)
from app.services.automation import (
    generate_communication_draft,
    handle_follow_up_outcome,
    send_to_mail_catcher,
    trigger_follow_up_workflow,
)
from app.services.cognitive import (
    run_adversarial_robustness_lab,
    run_causal_analysis,
    run_cognitive_reasoning,
    run_counterfactual_analysis,
    run_decision_consistency_lab,
    run_responsible_ai_audit,
)
from app.services.digital_twin import get_digital_twin_snapshot, run_scenario_simulation
from app.services.enterprise_suite import (
    generate_meta_hypotheses,
    get_decision_memory,
    query_knowledge_graph,
    run_contextual_bandit_sim,
    run_federated_learning_sim,
    run_reproducible_experiment,
    scan_entity_resolution,
    verify_lead_decision,
)
from app.services.governance import (
    compute_system_health_index,
    detect_anomalies,
    generate_naie_recommendations,
)
from app.services.intake import import_leads_from_csv, ingest_lead
from app.services.integrations import ensure_default_integrations, run_integration_sync
from app.services.ml_engine import check_model_drift, predict_lead_conversion, train_and_compare_models
from app.services.qualification import get_scoring_config, score_lead
from app.services.routing import route_lead


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    db = SessionLocal()
    try:
        seed_demo_dataset(db, reset=False)
    finally:
        db.close()
    yield


app = FastAPI(
    title="NEXUS Lead Intelligence API",
    version="5.0.0",
    description="Autonomous Lead Intelligence, Qualification, Routing & Workflow Orchestration Hub",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _serialize_lead(lead: Lead, reps_map: dict[int, str] | None = None) -> dict:
    rep_name = reps_map.get(lead.assigned_rep_id) if (reps_map and lead.assigned_rep_id) else None
    return {
        "id": lead.id,
        "lead_uid": lead.lead_uid,
        "full_name": lead.full_name,
        "email": lead.email,
        "phone": lead.normalized_phone or lead.phone,
        "company_name": lead.company_name,
        "job_title": lead.job_title,
        "industry": lead.industry,
        "company_website": lead.company_website,
        "geography": lead.geography,
        "source_name": lead.source_name,
        "campaign_id": lead.campaign_id,
        "acquisition_channel": lead.acquisition_channel,
        "business_requirement": lead.business_requirement,
        "estimated_budget": lead.estimated_budget,
        "budget_tier": lead.budget_tier,
        "purchase_timeline": lead.purchase_timeline,
        "consent_status": lead.consent_status,
        "do_not_contact": lead.do_not_contact,
        "intake_status": lead.intake_status,
        "lead_type": lead.lead_type,
        "qualification_category": lead.qualification_category,
        "qualification_score": lead.qualification_score,
        "priority_index": lead.priority_index,
        "conversion_probability": lead.conversion_probability,
        "outcome_status": lead.outcome_status,
        "assigned_rep_id": lead.assigned_rep_id,
        "assigned_rep_name": rep_name,
        "is_duplicate_suspect": lead.is_duplicate_suspect,
        "duplicate_of_id": lead.duplicate_of_id,
        "is_synthetic": lead.is_synthetic,
        "correlation_id": lead.correlation_id,
        "data_quality_score": lead.data_quality_score,
        "created_at": lead.created_at.isoformat() if lead.created_at else None,
        "updated_at": lead.updated_at.isoformat() if lead.updated_at else None,
    }


@app.get("/api/health")
def health_check(db: Session = Depends(get_db)):
    lead_count = db.query(Lead).count()
    return {
        "status": "ok",
        "environment": ENVIRONMENT,
        "database": "connected",
        "leads_count": lead_count,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


# --- AUTH & RBAC ---
@app.post("/api/auth/login")
def login(body: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == body.username, User.is_active.is_(True)).first()
    if not user or not verify_password(body.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid username or password")
    token = create_access_token(user.username, user.role)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {"id": user.id, "username": user.username, "full_name": user.full_name, "role": user.role, "email": user.email},
    }


@app.get("/api/auth/me")
def get_me(current_user: User = Depends(get_current_user)):
    return {
        "id": current_user.id,
        "username": current_user.username,
        "full_name": current_user.full_name,
        "role": current_user.role,
        "email": current_user.email,
    }


@app.get("/api/users")
def list_users(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_min_role("ADMINISTRATOR")),
):
    users = db.query(User).all()
    return [{"id": u.id, "username": u.username, "full_name": u.full_name, "role": u.role, "email": u.email, "is_active": u.is_active} for u in users]


# --- LEADS & INTAKE ---
@app.get("/api/leads")
def list_leads(
    search: str = "",
    category: str = "",
    lead_type: str = "",
    source: str = "",
    duplicates_only: bool = False,
    unassigned_only: bool = False,
    sort_by: str = "priority_index",
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    q = db.query(Lead)
    if search:
        pat = f"%{search.strip()}%"
        q = q.filter((Lead.full_name.ilike(pat)) | (Lead.email.ilike(pat)) | (Lead.company_name.ilike(pat)) | (Lead.lead_uid.ilike(pat)))
    if category:
        q = q.filter(Lead.qualification_category == category)
    if lead_type:
        q = q.filter(Lead.lead_type == lead_type)
    if source:
        q = q.filter(Lead.source_name == source)
    if duplicates_only:
        q = q.filter(Lead.is_duplicate_suspect.is_(True))
    if unassigned_only:
        q = q.filter(Lead.assigned_rep_id.is_(None))

    if sort_by == "qualification_score":
        q = q.order_by(Lead.qualification_score.desc())
    elif sort_by == "created_at":
        q = q.order_by(Lead.created_at.desc())
    else:
        q = q.order_by(Lead.priority_index.desc(), Lead.qualification_score.desc())

    total = q.count()
    items = q.offset(offset).limit(limit).all()
    reps_map = {r.id: r.name for r in db.query(Representative).all()}
    return {"total": total, "items": [_serialize_lead(l, reps_map) for l in items]}


@app.post("/api/leads", status_code=201)
def create_lead(
    body: LeadCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_min_role("SALES_REPRESENTATIVE")),
):
    try:
        lead, meta = ingest_lead(db, body.model_dump(), is_synthetic=False, actor=current_user.username)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    orchestration = None
    if body.auto_orchestrate:
        orchestration = run_orchestration_pipeline(db, lead)
        db.refresh(lead)

    reps_map = {r.id: r.name for r in db.query(Representative).all()}
    return {"lead": _serialize_lead(lead, reps_map), "validation_meta": meta, "orchestration": orchestration}


@app.post("/api/leads/import-csv")
async def import_csv(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _user: User = Depends(require_min_role("SALES_REPRESENTATIVE")),
):
    content = (await file.read()).decode("utf-8", errors="replace")
    try:
        res = import_leads_from_csv(db, content, source_name=f"CSV ({file.filename})")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    for lid in res["imported_ids"]:
        lead = db.query(Lead).filter(Lead.id == lid).first()
        if lead:
            score_lead(db, lead, actor="CSV_PIPELINE")
    return res


@app.get("/api/leads/{lead_id}")
def get_lead_profile(
    lead_id: int,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    reps_map = {r.id: r.name for r in db.query(Representative).all()}
    quals = (
        db.query(QualificationResult)
        .filter(QualificationResult.lead_id == lead.id)
        .order_by(QualificationResult.version.desc())
        .all()
    )
    assignments = (
        db.query(RoutingAssignment)
        .filter(RoutingAssignment.lead_id == lead.id)
        .order_by(RoutingAssignment.created_at.desc())
        .all()
    )
    tasks = (
        db.query(FollowUpTask)
        .filter(FollowUpTask.lead_id == lead.id)
        .order_by(FollowUpTask.created_at.desc())
        .all()
    )
    events = (
        db.query(ActivityEvent)
        .filter(ActivityEvent.lead_id == lead.id)
        .order_by(ActivityEvent.created_at.desc())
        .all()
    )
    lineage = db.query(DataLineage).filter(DataLineage.lead_id == lead.id).all()

    return {
        "lead": _serialize_lead(lead, reps_map),
        "qualifications": [
            {
                "id": q.id,
                "version": q.version,
                "model_version": q.model_version,
                "business_fit": q.business_fit,
                "engagement_quality": q.engagement_quality,
                "purchase_intent": q.purchase_intent,
                "commercial_potential": q.commercial_potential,
                "data_confidence": q.data_confidence,
                "final_score": q.final_score,
                "category": q.category,
                "positive_factors": json.loads(q.positive_factors_json),
                "negative_factors": json.loads(q.negative_factors_json),
                "missing_info": json.loads(q.missing_info_json),
                "explanation": q.explanation,
                "recommended_action": q.recommended_action,
                "evaluated_at": q.evaluated_at.isoformat(),
            }
            for q in quals
        ],
        "assignments": [
            {
                "id": a.id,
                "representative_id": a.representative_id,
                "representative_name": reps_map.get(a.representative_id, "UNASSIGNED QUEUE"),
                "strategy": a.strategy,
                "status": a.status,
                "reason": a.reason,
                "explanation": json.loads(a.explanation_json),
                "created_at": a.created_at.isoformat(),
            }
            for a in assignments
        ],
        "follow_up_tasks": [
            {
                "id": t.id,
                "task_type": t.task_type,
                "channel": t.channel,
                "subject": t.subject,
                "draft_content": t.draft_content,
                "approval_status": t.approval_status,
                "status": t.status,
                "due_at": t.due_at.isoformat(),
                "outcome": t.outcome,
            }
            for t in tasks
        ],
        "timeline": [
            {
                "id": e.id,
                "event_type": e.event_type,
                "actor": e.actor,
                "subsystem": e.source_subsystem,
                "description": e.description,
                "created_at": e.created_at.isoformat(),
            }
            for e in events
        ],
        "lineage": [
            {
                "field_name": d.field_name,
                "original_value": d.original_value,
                "normalized_value": d.normalized_value,
                "source": d.source,
                "origin": d.modification_origin,
            }
            for d in lineage
        ],
    }


@app.patch("/api/leads/{lead_id}")
def update_lead(
    lead_id: int,
    body: LeadUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_min_role("SALES_REPRESENTATIVE")),
):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    for k, v in body.model_dump(exclude_none=True).items():
        setattr(lead, k, v)
    db.add(
        ActivityEvent(
            lead_id=lead.id,
            correlation_id=lead.correlation_id,
            event_type="LEAD_UPDATED",
            actor=current_user.username,
            source_subsystem="CRM_PIPELINE",
            description=f"Lead updated by {current_user.username}.",
        )
    )
    db.commit()
    db.refresh(lead)
    return _serialize_lead(lead)


@app.delete("/api/leads/{lead_id}")
def delete_lead(
    lead_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_min_role("ADMINISTRATOR")),
):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    for tbl in (ActivityEvent, AgentExecution, AutomationExecution, DataLineage, FollowUpTask, HumanApproval, QualificationResult, RoutingAssignment):
        db.query(tbl).filter(tbl.lead_id == lead.id).delete()
    db.delete(lead)
    db.commit()
    return {"deleted": lead_id}


@app.post("/api/leads/{lead_id}/resolve-duplicate")
def resolve_duplicate(
    lead_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_min_role("MANAGER")),
):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    lead.is_duplicate_suspect = False
    db.add(
        ActivityEvent(
            lead_id=lead.id,
            correlation_id=lead.correlation_id,
            event_type="DUPLICATE_CLEARED",
            actor=current_user.username,
            source_subsystem="DATA_GOVERNANCE",
            description=f"Duplicate flag cleared by {current_user.username}.",
        )
    )
    db.commit()
    return {"lead_id": lead.id, "is_duplicate_suspect": False}


# --- QUALIFICATION & ROUTING ---
@app.post("/api/leads/{lead_id}/qualify")
def qualify_lead_endpoint(
    lead_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_min_role("SALES_REPRESENTATIVE")),
):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    res = score_lead(db, lead, actor=current_user.username)
    return {
        "lead_id": lead.id,
        "version": res.version,
        "final_score": res.final_score,
        "category": res.category,
        "explanation": res.explanation,
    }


@app.get("/api/representatives")
def list_representatives(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    reps = db.query(Representative).all()
    return [
        {
            "id": r.id,
            "name": r.name,
            "email": r.email,
            "industries": json.loads(r.industries_json),
            "territories": json.loads(r.territories_json),
            "is_available": r.is_available,
            "max_capacity": r.max_capacity,
            "current_workload": r.current_workload,
            "avg_response_hours": r.avg_response_hours,
        }
        for r in reps
    ]


@app.patch("/api/representatives/{rep_id}")
def update_representative(
    rep_id: int,
    body: RepUpdate,
    db: Session = Depends(get_db),
    _mgr: User = Depends(require_min_role("MANAGER")),
):
    rep = db.query(Representative).filter(Representative.id == rep_id).first()
    if not rep:
        raise HTTPException(status_code=404, detail="Representative not found")
    if body.is_available is not None:
        rep.is_available = body.is_available
    if body.max_capacity is not None:
        rep.max_capacity = max(1, body.max_capacity)
    db.commit()
    return {"id": rep.id, "is_available": rep.is_available, "max_capacity": rep.max_capacity}


@app.post("/api/leads/{lead_id}/route")
def route_lead_endpoint(
    lead_id: int,
    body: RouteRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_min_role("SALES_REPRESENTATIVE")),
):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    try:
        assignment = route_lead(
            db, lead, strategy=body.strategy, force_reassign=body.force_reassign, assigned_by=current_user.username
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {
        "assignment_id": assignment.id,
        "status": assignment.status,
        "representative_id": assignment.representative_id,
        "reason": assignment.reason,
    }


@app.post("/api/routing/batch-unassigned")
def route_all_unassigned(
    strategy: str = "composite",
    db: Session = Depends(get_db),
    current_user: User = Depends(require_min_role("MANAGER")),
):
    unassigned = db.query(Lead).filter(Lead.assigned_rep_id.is_(None)).all()
    assigned_count = 0
    queued_count = 0
    for lead in unassigned:
        res = route_lead(db, lead, strategy=strategy, assigned_by=current_user.username)
        if res.status == "UNASSIGNED_QUEUE":
            queued_count += 1
        else:
            assigned_count += 1
    return {"processed": len(unassigned), "assigned": assigned_count, "queued": queued_count}


@app.get("/api/routing/assignments")
def list_assignments(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    rows = db.query(RoutingAssignment).order_by(RoutingAssignment.id.desc()).limit(100).all()
    reps = {r.id: r.name for r in db.query(Representative).all()}
    leads = {l.id: l.full_name for l in db.query(Lead).all()}
    return [
        {
            "id": a.id,
            "lead_id": a.lead_id,
            "lead_name": leads.get(a.lead_id, ""),
            "representative_name": reps.get(a.representative_id, "UNASSIGNED REVIEW QUEUE"),
            "strategy": a.strategy,
            "status": a.status,
            "reason": a.reason,
            "assigned_by": a.assigned_by,
            "created_at": a.created_at.isoformat(),
        }
        for a in rows
    ]


# --- AUTOMATION & FOLLOW-UP STUDIO ---
@app.get("/api/workflows")
def list_workflows(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    wfs = db.query(AutomationWorkflow).all()
    return [
        {
            "id": w.id,
            "name": w.name,
            "version": w.version,
            "trigger_event": w.trigger_event,
            "condition_category": w.condition_category,
            "steps": json.loads(w.steps_json),
            "is_active": w.is_active,
            "efficiency_score": w.efficiency_score,
        }
        for w in wfs
    ]


@app.post("/api/workflows/{wf_id}/clone")
def clone_workflow(
    wf_id: int,
    db: Session = Depends(get_db),
    _mgr: User = Depends(require_min_role("MANAGER")),
):
    wf = db.query(AutomationWorkflow).filter(AutomationWorkflow.id == wf_id).first()
    if not wf:
        raise HTTPException(status_code=404, detail="Workflow not found")
    clone = AutomationWorkflow(
        name=wf.name,
        version=wf.version + 1,
        trigger_event=wf.trigger_event,
        condition_category=wf.condition_category,
        steps_json=wf.steps_json,
        is_active=True,
        efficiency_score=wf.efficiency_score,
    )
    db.add(clone)
    db.commit()
    db.refresh(clone)
    return {"id": clone.id, "name": clone.name, "version": clone.version}


@app.get("/api/automation/executions")
def list_executions(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    rows = db.query(AutomationExecution).order_by(AutomationExecution.id.desc()).limit(100).all()
    return [
        {
            "id": e.id,
            "lead_id": e.lead_id,
            "correlation_id": e.correlation_id,
            "trigger_event": e.trigger_event,
            "status": e.status,
            "action_performed": e.action_performed,
            "result_summary": e.result_summary,
            "retry_count": e.retry_count,
            "duration_ms": e.duration_ms,
            "executed_at": e.executed_at.isoformat(),
        }
        for e in rows
    ]


@app.post("/api/automation/trigger/{lead_id}")
def trigger_automation_for_lead(
    lead_id: int,
    db: Session = Depends(get_db),
    _user: User = Depends(require_min_role("SALES_REPRESENTATIVE")),
):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    ex = trigger_follow_up_workflow(db, lead, trigger_event="MANUAL_TRIGGER")
    return {"execution_id": ex.id, "status": ex.status, "action_performed": ex.action_performed}


@app.get("/api/follow-ups")
def list_follow_ups(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    tasks = db.query(FollowUpTask).order_by(FollowUpTask.id.desc()).limit(100).all()
    leads = {l.id: l.full_name for l in db.query(Lead).all()}
    return [
        {
            "id": t.id,
            "lead_id": t.lead_id,
            "lead_name": leads.get(t.lead_id, ""),
            "task_type": t.task_type,
            "channel": t.channel,
            "tone": t.tone,
            "subject": t.subject,
            "draft_content": t.draft_content,
            "approval_status": t.approval_status,
            "status": t.status,
            "due_at": t.due_at.isoformat(),
            "outcome": t.outcome,
        }
        for t in tasks
    ]


@app.post("/api/follow-ups/generate-draft")
def generate_draft_endpoint(
    body: DraftRequest,
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    lead = db.query(Lead).filter(Lead.id == body.lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    subj, content = generate_communication_draft(
        lead, objective=body.objective, tone=body.tone, length=body.length, technical_depth=body.technical_depth
    )
    return {"lead_id": lead.id, "subject": subj, "draft_content": content, "simulated_only": True}


@app.post("/api/follow-ups/{task_id}/approve")
def approve_follow_up_draft(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_min_role("SALES_REPRESENTATIVE")),
):
    task = db.query(FollowUpTask).filter(FollowUpTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    task.approval_status = "APPROVED"
    db.add(
        ActivityEvent(
            lead_id=task.lead_id,
            correlation_id=f"task-{task.id}",
            event_type="DRAFT_APPROVED",
            actor=current_user.username,
            source_subsystem="COMMUNICATION_STUDIO",
            description=f"Follow-up draft #{task.id} approved (simulation mode).",
        )
    )
    db.commit()
    return {"task_id": task.id, "approval_status": task.approval_status}


@app.post("/api/follow-ups/{task_id}/send-mail-catcher")
def send_follow_up_to_mail_catcher(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_min_role("SALES_REPRESENTATIVE")),
):
    task = db.query(FollowUpTask).filter(FollowUpTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    try:
        return send_to_mail_catcher(db, task, actor=current_user.username)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/mail-catcher")
def list_mail_catcher_messages(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    tasks = (
        db.query(FollowUpTask)
        .filter(FollowUpTask.approval_status == "SENT_TO_MAIL_CATCHER")
        .order_by(FollowUpTask.completed_at.desc())
        .all()
    )
    leads = {l.id: l for l in db.query(Lead).all()}
    return [
        {
            "task_id": t.id,
            "lead_id": t.lead_id,
            "to": leads[t.lead_id].email if t.lead_id in leads else "",
            "lead_name": leads[t.lead_id].full_name if t.lead_id in leads else "",
            "subject": t.subject,
            "body": t.draft_content,
            "sent_at": t.completed_at.isoformat() if t.completed_at else None,
        }
        for t in tasks
    ]


@app.post("/api/automation/executions/{exec_id}/retry")
def retry_failed_execution(
    exec_id: int,
    db: Session = Depends(get_db),
    _user: User = Depends(require_min_role("SALES_REPRESENTATIVE")),
):
    ex = db.query(AutomationExecution).filter(AutomationExecution.id == exec_id).first()
    if not ex:
        raise HTTPException(status_code=404, detail="Execution not found")
    lead = db.query(Lead).filter(Lead.id == ex.lead_id).first() if ex.lead_id else None
    ex.retry_count += 1
    if lead:
        try:
            score_lead(db, lead, actor="RETRY_HANDLER")
            ex.status = "COMPLETED"
            ex.result_summary = f"Succeeded on retry #{ex.retry_count}"
            ex.error_message = ""
            db.commit()
            return {"execution_id": ex.id, "status": "COMPLETED", "retry_count": ex.retry_count}
        except RuntimeError as exc:
            ex.error_message = str(exc)
            db.commit()
            raise HTTPException(status_code=503, detail=str(exc)) from exc
    ex.status = "COMPLETED"
    db.commit()
    return {"execution_id": ex.id, "status": "COMPLETED", "retry_count": ex.retry_count}


@app.post("/api/settings/model-outage")
def toggle_model_outage(
    enabled: bool,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_min_role("ADMINISTRATOR")),
):
    rec = db.query(SystemSetting).filter(SystemSetting.key == "simulate_model_outage").first()
    val = "true" if enabled else "false"
    if rec:
        rec.value_json = val
    else:
        db.add(SystemSetting(key="simulate_model_outage", value_json=val))
    db.commit()
    return {"simulate_model_outage": enabled}


@app.post("/api/follow-ups/{task_id}/outcome")
def record_follow_up_outcome(
    task_id: int,
    body: OutcomeRequest,
    db: Session = Depends(get_db),
    _user: User = Depends(require_min_role("SALES_REPRESENTATIVE")),
):
    task = db.query(FollowUpTask).filter(FollowUpTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return handle_follow_up_outcome(db, task, body.outcome)


# --- AGENTS & ORCHESTRATOR ---
@app.get("/api/agents/registry")
def get_agent_registry(_user: User = Depends(get_current_user)):
    return {"agents": AGENT_CAPABILITY_REGISTRY, "auth_matrix": ACTION_AUTHORIZATION_MATRIX}


@app.get("/api/agents/executions")
def list_agent_executions(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    rows = db.query(AgentExecution).order_by(AgentExecution.id.desc()).limit(100).all()
    return [
        {
            "id": a.id,
            "agent_name": a.agent_name,
            "lead_id": a.lead_id,
            "correlation_id": a.correlation_id,
            "task_type": a.task_type,
            "status": a.status,
            "output": json.loads(a.output_json),
            "confidence": a.confidence,
            "duration_ms": a.duration_ms,
            "requires_approval": a.requires_approval,
            "created_at": a.created_at.isoformat(),
        }
        for a in rows
    ]


@app.post("/api/agents/orchestrate/{lead_id}")
def orchestrate_lead(
    lead_id: int,
    strategy: str = "composite",
    db: Session = Depends(get_db),
    _user: User = Depends(require_min_role("SALES_REPRESENTATIVE")),
):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    return run_orchestration_pipeline(db, lead, routing_strategy=strategy)


@app.post("/api/agents/performance-audit")
def performance_audit(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    return run_performance_agent(db)


@app.post("/api/agents/qa-heal")
def qa_self_heal(
    db: Session = Depends(get_db),
    _mgr: User = Depends(require_min_role("MANAGER")),
):
    return run_qa_self_healing_agent(db)


# --- PREDICTIVE ML & MODEL GOVERNANCE ---
@app.get("/api/ml/models")
def list_ml_models(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    rows = db.query(MLModelRecord).order_by(MLModelRecord.id.desc()).all()
    return [
        {
            "id": m.id,
            "model_name": m.model_name,
            "algorithm": m.algorithm,
            "version": m.version,
            "dataset_ref": m.dataset_ref,
            "is_synthetic_data": m.is_synthetic_data,
            "metrics": json.loads(m.metrics_json),
            "feature_importances": json.loads(m.feature_importances_json),
            "limitations": m.limitations,
            "deployment_status": m.deployment_status,
            "trained_at": m.trained_at.isoformat(),
        }
        for m in rows
    ]


@app.post("/api/ml/train")
def train_ml_models(
    db: Session = Depends(get_db),
    _mgr: User = Depends(require_min_role("MANAGER")),
):
    return {"trained_models": train_and_compare_models(db)}


@app.post("/api/ml/models/{model_id}/deploy")
def deploy_ml_model(
    model_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_min_role("ADMINISTRATOR")),
):
    target = db.query(MLModelRecord).filter(MLModelRecord.id == model_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="Model not found")
    db.query(MLModelRecord).filter(MLModelRecord.deployment_status == "ACTIVE").update({"deployment_status": "ARCHIVED"})
    target.deployment_status = "ACTIVE"
    db.commit()
    return {"id": target.id, "deployment_status": "ACTIVE"}


@app.get("/api/ml/predict/{lead_id}")
def predict_lead(lead_id: int, db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    return predict_lead_conversion(db, lead)


@app.get("/api/ml/drift")
def model_drift(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    return check_model_drift(db)


# --- COGNITIVE, COUNTERFACTUALS, LABS & DIGITAL TWIN ---
@app.get("/api/cognitive/reason/{lead_id}")
def cognitive_reason(lead_id: int, db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    return run_cognitive_reasoning(db, lead)


@app.post("/api/cognitive/counterfactual/{lead_id}")
def counterfactual(
    lead_id: int,
    body: CounterfactualRequest,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    return run_counterfactual_analysis(
        db,
        lead,
        high_priority_threshold=body.high_priority_threshold,
        simulated_budget=body.simulated_budget,
        simulated_timeline=body.simulated_timeline,
        reps_available=body.reps_available,
    )


@app.get("/api/labs/consistency")
def lab_consistency(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    return run_decision_consistency_lab(db)


@app.get("/api/labs/adversarial")
def lab_adversarial(_user: User = Depends(get_current_user)):
    return run_adversarial_robustness_lab()


@app.get("/api/labs/causal")
def lab_causal(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    return run_causal_analysis(db)


@app.get("/api/labs/responsible-ai")
def lab_responsible_ai(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    return run_responsible_ai_audit(db)


@app.get("/api/twin/snapshot")
def twin_snapshot(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    return get_digital_twin_snapshot(db)


@app.post("/api/twin/simulate")
def twin_simulate(body: ScenarioRequest, db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    return run_scenario_simulation(db, body.scenario_type, body.params)


# --- GOVERNANCE, APPROVALS, NAIE, ANOMALIES, HEALTH ---
@app.get("/api/governance/approvals")
def list_approvals(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    rows = db.query(HumanApproval).order_by(HumanApproval.id.desc()).limit(100).all()
    leads = {l.id: l.full_name for l in db.query(Lead).all()}
    return [
        {
            "id": h.id,
            "lead_id": h.lead_id,
            "lead_name": leads.get(h.lead_id, ""),
            "agent_name": h.agent_name,
            "decision_type": h.decision_type,
            "ai_recommendation": h.ai_recommendation,
            "confidence": h.confidence,
            "status": h.status,
            "reviewer": h.reviewer,
            "human_decision": h.human_decision,
            "review_notes": h.review_notes,
            "created_at": h.created_at.isoformat(),
        }
        for h in rows
    ]


@app.post("/api/governance/approvals/{approval_id}/decide")
def decide_approval(
    approval_id: int,
    body: ApprovalDecisionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_min_role("MANAGER")),
):
    item = db.query(HumanApproval).filter(HumanApproval.id == approval_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Approval request not found")
    item.status = body.status.upper()
    item.reviewer = current_user.username
    item.human_decision = body.human_decision or body.status.upper()
    item.review_notes = body.review_notes
    item.reviewed_at = datetime.now(timezone.utc)
    db.add(
        ActivityEvent(
            lead_id=item.lead_id,
            correlation_id=f"approval-{item.id}",
            event_type="HUMAN_APPROVAL_DECISION",
            actor=current_user.username,
            source_subsystem="HUMAN_IN_THE_LOOP",
            description=f"{item.decision_type} marked {item.status} by {current_user.username}.",
        )
    )
    db.commit()
    return {"id": item.id, "status": item.status, "reviewer": item.reviewer}


@app.get("/api/governance/naie")
def list_naie(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    rows = db.query(NAIERecommendation).order_by(NAIERecommendation.id.desc()).all()
    return [
        {
            "id": r.id,
            "category": r.category,
            "problem": r.problem,
            "observations": json.loads(r.observations_json),
            "impact_assessment": r.impact_assessment,
            "proposed_intervention": r.proposed_intervention,
            "expected_outcome": r.expected_outcome,
            "confidence": r.confidence,
            "status": r.status,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@app.post("/api/governance/naie/refresh")
def refresh_naie(db: Session = Depends(get_db), _mgr: User = Depends(require_min_role("MANAGER"))):
    generate_naie_recommendations(db)
    return list_naie(db, _mgr)


@app.post("/api/governance/naie/{rec_id}/decide")
def decide_naie(
    rec_id: int,
    status: str,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_min_role("ADMINISTRATOR")),
):
    rec = db.query(NAIERecommendation).filter(NAIERecommendation.id == rec_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Recommendation not found")
    rec.status = status.upper()
    db.commit()
    return {"id": rec.id, "status": rec.status}


@app.get("/api/governance/anomalies")
def list_anomalies(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    rows = detect_anomalies(db)
    return [
        {
            "id": a.id,
            "severity": a.severity,
            "subsystem": a.subsystem,
            "title": a.title,
            "evidence": json.loads(a.evidence_json),
            "suggested_action": a.suggested_action,
            "status": a.status,
            "detected_at": a.detected_at.isoformat(),
        }
        for a in rows
    ]


@app.post("/api/governance/anomalies/{alert_id}/resolve")
def resolve_anomaly(
    alert_id: int,
    db: Session = Depends(get_db),
    _mgr: User = Depends(require_min_role("MANAGER")),
):
    alert = db.query(AnomalyAlert).filter(AnomalyAlert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.status = "RESOLVED"
    alert.resolved_at = datetime.now(timezone.utc)
    db.commit()
    return {"id": alert.id, "status": alert.status}


@app.get("/api/governance/health-index")
def health_index(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    return compute_system_health_index(db)


# --- ANALYTICS, OBSERVABILITY, INTEGRATIONS, SETTINGS ---
@app.get("/api/analytics/dashboard")
def analytics_dashboard(
    source: str = "",
    days: int = 30,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    q = db.query(Lead).filter(Lead.created_at >= cutoff)
    if source:
        q = q.filter(Lead.source_name == source)
    leads = q.all()

    cat_counts = {"HIGH_PRIORITY": 0, "QUALIFIED": 0, "NURTURE": 0, "LOW_PRIORITY": 0, "PENDING": 0}
    source_stats: dict[str, dict] = {}
    outcome_counts: dict[str, int] = {}

    for l in leads:
        cat_counts[l.qualification_category] = cat_counts.get(l.qualification_category, 0) + 1
        outcome_counts[l.outcome_status] = outcome_counts.get(l.outcome_status, 0) + 1
        s = source_stats.setdefault(l.source_name, {"source": l.source_name, "count": 0, "avg_score": 0.0, "total_score": 0.0})
        s["count"] += 1
        s["total_score"] += l.qualification_score

    source_perf = [
        {"source": v["source"], "count": v["count"], "avg_score": round(v["total_score"] / max(v["count"], 1), 1)}
        for v in source_stats.values()
    ]

    reps = db.query(Representative).all()
    rep_perf = [
        {
            "name": r.name,
            "workload": r.current_workload,
            "capacity": r.max_capacity,
            "avg_response_hours": r.avg_response_hours,
            "is_available": r.is_available,
        }
        for r in reps
    ]

    pending_followups = db.query(FollowUpTask).filter(FollowUpTask.status == "PENDING").count()
    completed_auto = db.query(AutomationExecution).filter(AutomationExecution.status == "COMPLETED").count()
    failed_auto = db.query(AutomationExecution).filter(AutomationExecution.status == "FAILED").count()
    awaiting_assign = sum(1 for l in leads if l.assigned_rep_id is None)

    funnel = [
        {"stage": "Acquired", "count": len(leads)},
        {"stage": "Validated", "count": sum(1 for l in leads if l.data_quality_score >= 50)},
        {"stage": "Qualified (60+)", "count": cat_counts["HIGH_PRIORITY"] + cat_counts["QUALIFIED"]},
        {"stage": "Assigned", "count": sum(1 for l in leads if l.assigned_rep_id is not None)},
        {"stage": "Engaged", "count": sum(1 for l in leads if l.outcome_status != "NEW")},
        {"stage": "Converted", "count": outcome_counts.get("CONVERTED", 0)},
    ]

    return {
        "kpis": {
            "total_leads": len(leads),
            "new_leads": sum(1 for l in leads if l.outcome_status == "NEW"),
            "qualified_leads": cat_counts["HIGH_PRIORITY"] + cat_counts["QUALIFIED"],
            "high_priority_leads": cat_counts["HIGH_PRIORITY"],
            "awaiting_assignment": awaiting_assign,
            "pending_followups": pending_followups,
            "completed_automations": completed_auto,
            "failed_automations": failed_auto,
        },
        "qualification_distribution": [{"name": k, "value": v} for k, v in cat_counts.items() if v > 0],
        "source_performance": source_perf,
        "representative_workload": rep_perf,
        "conversion_funnel": funnel,
        "outcome_distribution": [{"name": k, "value": v} for k, v in outcome_counts.items()],
        "synthetic_disclaimer": "Dashboard includes clearly labeled synthetic demonstration records.",
    }


@app.get("/api/observability/events")
def list_events(
    correlation_id: str = "",
    lead_id: int | None = None,
    limit: int = 100,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    q = db.query(ActivityEvent)
    if correlation_id:
        q = q.filter(ActivityEvent.correlation_id == correlation_id)
    if lead_id is not None:
        q = q.filter(ActivityEvent.lead_id == lead_id)
    rows = q.order_by(ActivityEvent.id.desc()).limit(limit).all()
    return [
        {
            "id": e.id,
            "lead_id": e.lead_id,
            "correlation_id": e.correlation_id,
            "event_type": e.event_type,
            "actor": e.actor,
            "subsystem": e.source_subsystem,
            "description": e.description,
            "created_at": e.created_at.isoformat(),
        }
        for e in rows
    ]


@app.get("/api/integrations")
def list_integrations(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    rows = ensure_default_integrations(db)
    return [
        {
            "id": i.id,
            "name": i.name,
            "adapter_type": i.adapter_type,
            "status": i.status,
            "last_sync_at": i.last_sync_at.isoformat() if i.last_sync_at else None,
            "imported_count": i.imported_count,
            "exported_count": i.exported_count,
            "last_error": i.last_error,
        }
        for i in rows
    ]


@app.post("/api/integrations/{integration_id}/sync")
def sync_integration(
    integration_id: int,
    db: Session = Depends(get_db),
    _mgr: User = Depends(require_min_role("MANAGER")),
):
    try:
        cfg = run_integration_sync(db, integration_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"id": cfg.id, "name": cfg.name, "exported_count": cfg.exported_count, "last_sync_at": cfg.last_sync_at.isoformat()}


@app.get("/api/settings")
def get_settings(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    w, t, p = get_scoring_config(db)
    return {"scoring_weights": w, "qualification_thresholds": t, "priority_weights": p}


@app.put("/api/settings")
def update_settings(
    body: SettingsUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_min_role("ADMINISTRATOR")),
):
    def _upsert(key: str, val: dict | None):
        if val is None:
            return
        rec = db.query(SystemSetting).filter(SystemSetting.key == key).first()
        if rec:
            rec.value_json = json.dumps(val)
        else:
            db.add(SystemSetting(key=key, value_json=json.dumps(val)))

    _upsert("scoring_weights", body.scoring_weights)
    _upsert("qualification_thresholds", body.qualification_thresholds)
    _upsert("priority_weights", body.priority_weights)
    db.commit()
    return get_settings(db, _admin)


@app.post("/api/demo/reset")
def reset_demo_data(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_min_role("ADMINISTRATOR")),
):
    return seed_demo_dataset(db, reset=True)


# --- PARTS 6-10 CONSOLIDATED ENDPOINTS ---
@app.get("/api/v1/meta/hypotheses")
def meta_hypotheses(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    return generate_meta_hypotheses(db)


@app.post("/api/v1/experiments/run")
def run_experiment_endpoint(
    category: str = "routing",
    seed: int = 42,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    return run_reproducible_experiment(db, category=category, seed=seed)


@app.post("/api/v1/experiments/bandit")
def run_bandit_endpoint(
    seed: int = 42,
    rounds: int = 200,
    _user: User = Depends(get_current_user),
):
    return run_contextual_bandit_sim(seed=seed, rounds=rounds)


@app.get("/api/v1/knowledge-graph")
def knowledge_graph_endpoint(
    lead_id: int | None = None,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    return query_knowledge_graph(db, lead_id=lead_id)


@app.get("/api/v1/decision-memory")
def decision_memory_endpoint(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    return get_decision_memory(db)


@app.get("/api/v1/entity-resolution")
def entity_resolution_endpoint(
    threshold: float = 0.78,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    return scan_entity_resolution(db, threshold=threshold)


@app.post("/api/v1/federation/learning")
def federated_learning_endpoint(
    n_nodes: int = 3,
    rounds: int = 3,
    seed: int = 42,
    _user: User = Depends(get_current_user),
):
    return run_federated_learning_sim(n_nodes=n_nodes, rounds=rounds, seed=seed)


@app.get("/api/v1/verification/{lead_id}")
def verify_decision_endpoint(
    lead_id: int,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    return verify_lead_decision(db, lead)
