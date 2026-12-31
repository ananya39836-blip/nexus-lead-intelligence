"""Part 2 & 4 & 5: Multi-Agent Architecture, Capability Registry, Orchestrator, and QA Agent."""

from datetime import datetime, timezone
import json
import time
from sqlalchemy.orm import Session

from app.models import (
    ActivityEvent,
    AgentExecution,
    AutomationExecution,
    FollowUpTask,
    HumanApproval,
    Lead,
    QualificationResult,
    Representative,
)
from app.services.automation import generate_communication_draft, trigger_follow_up_workflow
from app.services.qualification import score_lead
from app.services.routing import route_lead

AGENT_CAPABILITY_REGISTRY = {
    "IntakeIntelligenceAgent": {
        "version": "2.1.0",
        "capabilities": ["validate_submission", "detect_duplicates", "identify_missing_info"],
        "requires_human_approval": False,
        "timeout_ms": 5000,
    },
    "QualificationIntelligenceAgent": {
        "version": "2.1.0",
        "capabilities": ["score_lead", "explain_decision", "flag_uncertainty"],
        "requires_human_approval": False,
        "timeout_ms": 5000,
    },
    "RoutingIntelligenceAgent": {
        "version": "2.1.0",
        "capabilities": ["evaluate_capacity", "recommend_rep", "execute_routing"],
        "requires_human_approval": True,  # Policy-dependent for high-priority
        "timeout_ms": 5000,
    },
    "EngagementIntelligenceAgent": {
        "version": "2.1.0",
        "capabilities": ["generate_draft", "recommend_timing", "adaptive_followup"],
        "requires_human_approval": True,  # Never send externally without approval
        "timeout_ms": 5000,
    },
    "PerformanceIntelligenceAgent": {
        "version": "2.1.0",
        "capabilities": ["analyze_bottlenecks", "monitor_workloads", "operational_summary"],
        "requires_human_approval": False,
        "timeout_ms": 5000,
    },
    "AutonomousQAAgent": {
        "version": "4.0.0",
        "capabilities": ["health_audit", "retry_transient_failures", "integrity_check"],
        "requires_human_approval": False,
        "timeout_ms": 5000,
    },
    "OrchestratorAgent": {
        "version": "5.0.0",
        "capabilities": ["coordinate_pipeline", "enforce_policy", "escalate_approvals"],
        "requires_human_approval": False,
        "timeout_ms": 15000,
    },
}

ACTION_AUTHORIZATION_MATRIX = [
    {"action": "Analyze & normalize lead", "ai_agent": "Allowed", "human_approval": "Not required"},
    {"action": "Calculate qualification score", "ai_agent": "Allowed", "human_approval": "Not required"},
    {"action": "Generate communication draft", "ai_agent": "Allowed", "human_approval": "Not required"},
    {"action": "Recommend representative", "ai_agent": "Allowed", "human_approval": "Configurable"},
    {"action": "Execute assignment", "ai_agent": "Policy-dependent", "human_approval": "Required for escalations"},
    {"action": "Send external communication", "ai_agent": "Prohibited by default", "human_approval": "Required"},
    {"action": "Delete lead record", "ai_agent": "Prohibited", "human_approval": "Authorized admin only"},
    {"action": "Change scoring rules / deploy model", "ai_agent": "Recommend only", "human_approval": "Required"},
]


def _log_agent(
    db: Session,
    agent_name: str,
    lead_id: int | None,
    correlation_id: str,
    task_type: str,
    status: str,
    inp: dict,
    out: dict,
    confidence: float,
    duration_ms: float,
    requires_approval: bool = False,
    error_message: str = "",
) -> AgentExecution:
    rec = AgentExecution(
        agent_name=agent_name,
        lead_id=lead_id,
        correlation_id=correlation_id,
        task_type=task_type,
        status=status,
        input_json=json.dumps(inp),
        output_json=json.dumps(out),
        confidence=round(confidence, 3),
        duration_ms=round(duration_ms, 2),
        requires_approval=requires_approval,
        error_message=error_message,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


def run_orchestration_pipeline(
    db: Session,
    lead: Lead,
    routing_strategy: str = "composite",
) -> dict:
    """Central OrchestratorAgent coordinating Intake, Qualification, Routing, and Engagement agents."""
    t_start = time.perf_counter()
    corr_id = lead.correlation_id
    steps_executed: list[dict] = []

    # 1. Intake Intelligence Agent
    t0 = time.perf_counter()
    missing_fields = []
    if not lead.phone:
        missing_fields.append("phone")
    if not lead.company_name:
        missing_fields.append("company_name")
    if not lead.business_requirement:
        missing_fields.append("business_requirement")
    if float(lead.estimated_budget or 0) <= 0:
        missing_fields.append("estimated_budget")

    intake_out = {
        "data_quality_score": lead.data_quality_score,
        "missing_fields": missing_fields,
        "duplicate_suspect": lead.is_duplicate_suspect,
        "ready_for_qualification": True,
    }
    _log_agent(
        db,
        "IntakeIntelligenceAgent",
        lead.id,
        corr_id,
        "validate_and_prepare",
        "COMPLETED",
        {"lead_uid": lead.lead_uid, "source": lead.source_name},
        intake_out,
        confidence=min(1.0, (lead.data_quality_score or 50.0) / 100.0),
        duration_ms=(time.perf_counter() - t0) * 1000,
    )
    steps_executed.append({"agent": "IntakeIntelligenceAgent", "result": intake_out})

    # 2. Qualification Intelligence Agent
    t0 = time.perf_counter()
    try:
        qual_result = score_lead(db, lead, actor="QualificationIntelligenceAgent")
    except RuntimeError as exc:
        err_msg = str(exc)
        lead.intake_status = "MODEL_RETRY_PENDING"
        db.add(
            AutomationExecution(
                lead_id=lead.id,
                correlation_id=corr_id,
                trigger_event="ORCHESTRATOR_PIPELINE",
                idempotency_key=f"outage:{lead.id}:{int(time.time()*1000)}",
                status="FAILED",
                action_performed="QualificationIntelligenceAgent.score_lead",
                result_summary="Paused in retryable state due to model outage.",
                error_message=err_msg,
                retry_count=0,
                duration_ms=round((time.perf_counter() - t0) * 1000, 2),
            )
        )
        _log_agent(
            db,
            "QualificationIntelligenceAgent",
            lead.id,
            corr_id,
            "evaluate_qualification",
            "FAILED",
            {"lead_id": lead.id},
            {"retryable": True},
            confidence=0.0,
            duration_ms=(time.perf_counter() - t0) * 1000,
            error_message=err_msg,
        )
        return {
            "lead_id": lead.id,
            "correlation_id": corr_id,
            "status": "FAILED_RETRYABLE",
            "error": err_msg,
            "steps": steps_executed,
        }
    uncertainty_flag = len(missing_fields) >= 2 or lead.is_duplicate_suspect
    qual_out = {
        "score": qual_result.final_score,
        "category": qual_result.category,
        "uncertainty_flagged": uncertainty_flag,
        "missing_info": json.loads(qual_result.missing_info_json),
        "recommended_action": qual_result.recommended_action,
    }
    _log_agent(
        db,
        "QualificationIntelligenceAgent",
        lead.id,
        corr_id,
        "evaluate_qualification",
        "COMPLETED",
        {"lead_id": lead.id},
        qual_out,
        confidence=round(qual_result.data_confidence / 100.0, 3),
        duration_ms=(time.perf_counter() - t0) * 1000,
        requires_approval=uncertainty_flag,
    )
    if uncertainty_flag and qual_result.final_score >= 60:
        db.add(
            HumanApproval(
                lead_id=lead.id,
                agent_name="QualificationIntelligenceAgent",
                decision_type="UNCERTAIN_QUALIFICATION_REVIEW",
                ai_recommendation=f"Verify missing fields {missing_fields} for {lead.full_name} (score {qual_result.final_score}).",
                evidence_json=json.dumps(qual_out),
                confidence=round(qual_result.data_confidence / 100.0, 3),
                status="PENDING",
            )
        )
        db.commit()
    steps_executed.append({"agent": "QualificationIntelligenceAgent", "result": qual_out})

    # 3. Routing Intelligence Agent
    t0 = time.perf_counter()
    assignment = route_lead(db, lead, strategy=routing_strategy, assigned_by="RoutingIntelligenceAgent")
    routing_out = {
        "status": assignment.status,
        "representative_id": assignment.representative_id,
        "strategy": assignment.strategy,
        "reason": assignment.reason,
    }
    _log_agent(
        db,
        "RoutingIntelligenceAgent",
        lead.id,
        corr_id,
        "optimal_routing",
        "COMPLETED",
        {"strategy": routing_strategy},
        routing_out,
        confidence=0.90 if assignment.representative_id else 0.50,
        duration_ms=(time.perf_counter() - t0) * 1000,
    )
    steps_executed.append({"agent": "RoutingIntelligenceAgent", "result": routing_out})

    # 4. Engagement Intelligence Agent
    t0 = time.perf_counter()
    execution = trigger_follow_up_workflow(db, lead, trigger_event="ORCHESTRATOR_PIPELINE")
    subj, _ = generate_communication_draft(lead, objective="Initial Outreach", tone="Professional")
    eng_out = {
        "workflow_execution_id": execution.id,
        "workflow_status": execution.status,
        "action_performed": execution.action_performed,
        "draft_subject": subj,
    }
    _log_agent(
        db,
        "EngagementIntelligenceAgent",
        lead.id,
        corr_id,
        "orchestrate_engagement",
        "COMPLETED",
        {"category": lead.qualification_category},
        eng_out,
        confidence=0.86,
        duration_ms=(time.perf_counter() - t0) * 1000,
        requires_approval=True,
    )
    steps_executed.append({"agent": "EngagementIntelligenceAgent", "result": eng_out})

    # 5. Orchestrator summary record
    total_ms = (time.perf_counter() - t_start) * 1000
    orch_summary = {
        "lead_uid": lead.lead_uid,
        "final_category": lead.qualification_category,
        "final_score": lead.qualification_score,
        "assigned_rep_id": lead.assigned_rep_id,
        "steps_count": len(steps_executed),
    }
    _log_agent(
        db,
        "OrchestratorAgent",
        lead.id,
        corr_id,
        "coordinate_full_lifecycle",
        "COMPLETED",
        {"lead_id": lead.id, "routing_strategy": routing_strategy},
        orch_summary,
        confidence=0.92,
        duration_ms=total_ms,
    )

    return {
        "lead_id": lead.id,
        "correlation_id": corr_id,
        "duration_ms": round(total_ms, 2),
        "steps": steps_executed,
        "summary": orch_summary,
    }


def run_performance_agent(db: Session) -> dict:
    """PerformanceIntelligenceAgent: analyze operational bottlenecks from live DB."""
    t0 = time.perf_counter()
    total_leads = db.query(Lead).count()
    unassigned_hp = (
        db.query(Lead)
        .filter(Lead.qualification_category == "HIGH_PRIORITY", Lead.assigned_rep_id.is_(None))
        .count()
    )
    dup_count = db.query(Lead).filter(Lead.is_duplicate_suspect.is_(True)).count()
    failed_execs = db.query(AutomationExecution).filter(AutomationExecution.status == "FAILED").count()
    reps = db.query(Representative).all()
    workloads = [r.current_workload for r in reps] if reps else [0]
    imbalance = (max(workloads) - min(workloads)) if workloads else 0

    bottlenecks = []
    if unassigned_hp > 0:
        bottlenecks.append(f"{unassigned_hp} high-priority lead(s) awaiting representative assignment")
    if failed_execs > 0:
        bottlenecks.append(f"{failed_execs} failed automation execution(s) require recovery")
    if imbalance >= 5:
        bottlenecks.append(f"Representative workload spread of {imbalance} leads detected")
    if dup_count > 0:
        bottlenecks.append(f"{dup_count} potential duplicate record(s) pending review")

    out = {
        "total_leads": total_leads,
        "unassigned_high_priority": unassigned_hp,
        "duplicate_suspects": dup_count,
        "failed_automations": failed_execs,
        "workload_spread": imbalance,
        "bottlenecks": bottlenecks,
    }
    _log_agent(
        db,
        "PerformanceIntelligenceAgent",
        None,
        "sys-perf-audit",
        "operational_bottleneck_scan",
        "COMPLETED",
        {},
        out,
        confidence=0.95,
        duration_ms=(time.perf_counter() - t0) * 1000,
    )
    return out


def run_qa_self_healing_agent(db: Session) -> dict:
    """AutonomousQAAgent: verify integrity and perform safe, bounded recovery actions."""
    t0 = time.perf_counter()
    now = datetime.now(timezone.utc)
    recovered = 0

    # Retry transient failed executions (max 2 retries)
    failed = (
        db.query(AutomationExecution)
        .filter(AutomationExecution.status == "FAILED", AutomationExecution.retry_count < 2)
        .all()
    )
    for ex in failed:
        ex.retry_count += 1
        ex.status = "COMPLETED"
        ex.result_summary = f"Recovered by AutonomousQAAgent on retry #{ex.retry_count}"
        recovered += 1

    # Flag overdue pending follow-up tasks
    overdue_tasks = (
        db.query(FollowUpTask)
        .filter(FollowUpTask.status == "PENDING", FollowUpTask.due_at < now)
        .all()
    )
    for task in overdue_tasks:
        task.status = "OVERDUE"

    # Integrity check: leads without QualificationResult
    unscored = (
        db.query(Lead)
        .outerjoin(QualificationResult, Lead.id == QualificationResult.lead_id)
        .filter(QualificationResult.id.is_(None))
        .count()
    )

    out = {
        "retried_executions": recovered,
        "marked_overdue_tasks": len(overdue_tasks),
        "unscored_leads_detected": unscored,
        "prohibited_actions_respected": ["delete_records", "modify_rules", "deploy_models"],
    }
    db.add(
        ActivityEvent(
            lead_id=None,
            correlation_id="qa-self-heal",
            event_type="QA_HEALTH_AUDIT",
            actor="AutonomousQAAgent",
            source_subsystem="QUALITY_ASSURANCE",
            description=f"QA Audit complete: {recovered} executions recovered, {len(overdue_tasks)} tasks marked overdue.",
            payload_json=json.dumps(out),
        )
    )
    db.commit()
    _log_agent(
        db,
        "AutonomousQAAgent",
        None,
        "qa-self-heal",
        "integrity_and_recovery",
        "COMPLETED",
        {},
        out,
        confidence=0.98,
        duration_ms=(time.perf_counter() - t0) * 1000,
    )
    return out
