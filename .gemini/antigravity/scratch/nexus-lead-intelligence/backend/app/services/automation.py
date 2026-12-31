"""Module E: Event-Driven & Adaptive Follow-Up Automation + Communication Studio."""

from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
import json
import os
import smtplib
import time
import uuid
from sqlalchemy.orm import Session

from app.models import (
    ActivityEvent,
    AutomationExecution,
    AutomationWorkflow,
    FollowUpTask,
    HumanApproval,
    Lead,
)


def generate_communication_draft(
    lead: Lead,
    objective: str = "Initial Outreach",
    tone: str = "Professional",
    length: str = "Medium",
    technical_depth: str = "Balanced",
) -> tuple[str, str]:
    """Deterministic template-based provider (replaceable LLMProvider interface) without inventing facts."""
    first_name = lead.full_name.split()[0] if lead.full_name else "there"
    company = lead.company_name or "your organization"
    req_snippet = (
        lead.business_requirement.strip()
        if lead.business_requirement
        else "your stated operational objectives"
    )
    timeline_note = (
        f" regarding your {lead.purchase_timeline} timeline"
        if lead.purchase_timeline and lead.purchase_timeline != "Unknown"
        else ""
    )

    if objective == "Internal Briefing":
        subject = f"[Internal Brief] {lead.full_name} ({company}) — {lead.qualification_category}"
        body = (
            f"Lead: {lead.full_name} ({lead.job_title or 'Role unspecified'}) at {company}\n"
            f"Industry: {lead.industry} | Geography: {lead.geography}\n"
            f"Qualification Score: {lead.qualification_score}/100 ({lead.qualification_category})\n"
            f"Stated Requirement: {req_snippet}\n"
            f"Estimated Budget: ${lead.estimated_budget:,.0f} | Timeline: {lead.purchase_timeline}\n"
            f"Note: Simulated internal briefing generated from verified intake fields."
        )
        return subject, body

    greeting = f"Hi {first_name}," if tone in ("Concise", "Consultative") else f"Dear {lead.full_name},"
    closing = "Best regards,\nNEXUS Advisory Team"

    if objective == "Meeting Request":
        subject = f"Scheduling a brief discussion for {company}"
        core = (
            f"Thank you for sharing details about {req_snippet}. "
            f"We would welcome a 20-minute call{timeline_note} to review how we can support {company}."
        )
    elif objective == "Demo Invitation":
        subject = f"Tailored platform walkthrough for {company}"
        core = (
            f"Based on your interest in {req_snippet}, we have prepared a focused walkthrough "
            f"highlighting workflows relevant to {lead.industry}."
        )
    elif objective == "Information Request":
        subject = f"Quick clarification on {company}'s requirements"
        core = (
            f"To ensure we align the right specialist for {company}, could you share your target "
            f"implementation timeline and estimated budget scope?"
        )
    elif objective == "Re-engagement":
        subject = f"Checking in on {company}'s priorities"
        core = (
            f"Following up on our earlier note regarding {req_snippet}. "
            f"Let us know if {timeline_note or 'your current priorities'} have shifted."
        )
    else:
        subject = f"Next steps for {company} — {lead.industry}"
        core = (
            f"Thank you for reaching out regarding {req_snippet}. "
            f"Our {lead.industry} team reviewed your inquiry{timeline_note} and prepared next-step options."
        )

    if technical_depth == "Technical":
        core += " We can also walk through API integration, data governance, and architecture specs."
    if length == "Short":
        body = f"{greeting}\n\n{core}\n\n{closing}"
    else:
        body = (
            f"{greeting}\n\n{core}\n\n"
            f"Please let us know a convenient time this week, or reply directly with any questions.\n\n"
            f"{closing}\n\n[SIMULATED DRAFT — NOT SENT EXTERNALLY]"
        )
    return subject, body


def trigger_follow_up_workflow(
    db: Session,
    lead: Lead,
    trigger_event: str = "QUALIFICATION_COMPLETED",
    idempotency_key: str | None = None,
) -> AutomationExecution:
    """Execute category-based follow-up workflow with idempotency and failure handling."""
    t0 = time.perf_counter()
    idem_key = idempotency_key or f"{trigger_event}:{lead.id}:{lead.qualification_category}:{uuid.uuid4().hex[:6]}"

    existing = db.query(AutomationExecution).filter(AutomationExecution.idempotency_key == idem_key).first()
    if existing:
        return existing

    workflow = (
        db.query(AutomationWorkflow)
        .filter(
            AutomationWorkflow.is_active.is_(True),
            AutomationWorkflow.condition_category.in_([lead.qualification_category, "ALL"]),
        )
        .first()
    )

    if lead.do_not_contact or not lead.consent_status:
        execution = AutomationExecution(
            workflow_id=workflow.id if workflow else None,
            lead_id=lead.id,
            correlation_id=lead.correlation_id,
            trigger_event=trigger_event,
            idempotency_key=idem_key,
            status="CANCELLED",
            action_performed="Outreach suppressed due to consent/DNC policy",
            result_summary="No follow-up task created (do_not_contact=True).",
            duration_ms=round((time.perf_counter() - t0) * 1000, 2),
        )
        db.add(execution)
        db.commit()
        db.refresh(execution)
        return execution

    now = datetime.now(timezone.utc)
    cat = lead.qualification_category

    if cat == "HIGH_PRIORITY":
        subject, draft = generate_communication_draft(lead, objective="Meeting Request", tone="Enterprise")
        task = FollowUpTask(
            lead_id=lead.id,
            representative_id=lead.assigned_rep_id,
            task_type="Priority Review & Outreach",
            channel="Email (Simulated)",
            tone="Enterprise",
            subject=subject,
            draft_content=draft,
            approval_status="PENDING_APPROVAL",
            status="PENDING",
            due_at=now + timedelta(hours=4),
        )
        db.add(task)
        db.add(
            HumanApproval(
                lead_id=lead.id,
                agent_name="EngagementIntelligenceAgent",
                decision_type="OUTREACH_DRAFT_APPROVAL",
                ai_recommendation=f"Approve priority outreach draft for {lead.full_name} (score {lead.qualification_score})",
                evidence_json=json.dumps({"subject": subject, "category": cat}),
                confidence=0.88,
                status="PENDING",
            )
        )
        action = "Created priority follow-up task, simulated outreach draft, and approval request"
    elif cat == "QUALIFIED":
        subject, draft = generate_communication_draft(lead, objective="Initial Outreach", tone="Professional")
        task = FollowUpTask(
            lead_id=lead.id,
            representative_id=lead.assigned_rep_id,
            task_type="Standard Qualification Follow-up",
            channel="Email (Simulated)",
            tone="Professional",
            subject=subject,
            draft_content=draft,
            approval_status="PENDING_APPROVAL",
            status="PENDING",
            due_at=now + timedelta(hours=24),
        )
        db.add(task)
        action = "Created 24h follow-up task and simulated outreach draft"
    elif cat == "NURTURE":
        subject, draft = generate_communication_draft(lead, objective="Information Request", tone="Consultative")
        task = FollowUpTask(
            lead_id=lead.id,
            representative_id=lead.assigned_rep_id,
            task_type="Nurture Sequence Step 1",
            channel="Email (Simulated)",
            tone="Consultative",
            subject=subject,
            draft_content=draft,
            approval_status="PENDING_APPROVAL",
            status="PENDING",
            due_at=now + timedelta(days=5),
        )
        db.add(task)
        action = "Enrolled in 5-day nurture sequence with simulated draft"
    else:
        action = "Placed in review queue; automated outreach suppressed for LOW_PRIORITY"

    execution = AutomationExecution(
        workflow_id=workflow.id if workflow else None,
        lead_id=lead.id,
        correlation_id=lead.correlation_id,
        trigger_event=trigger_event,
        idempotency_key=idem_key,
        status="COMPLETED",
        action_performed=action,
        result_summary=f"Workflow completed for category={cat}.",
        duration_ms=round((time.perf_counter() - t0) * 1000, 2),
    )
    db.add(execution)
    db.add(
        ActivityEvent(
            lead_id=lead.id,
            correlation_id=lead.correlation_id,
            event_type="WORKFLOW_EXECUTED",
            actor="AUTOMATION_ENGINE",
            source_subsystem="AUTOMATION",
            description=action,
        )
    )
    db.commit()
    db.refresh(execution)
    return execution


def handle_follow_up_outcome(db: Session, task: FollowUpTask, outcome: str) -> dict:
    """Adaptive workflow branching based on follow-up outcome."""
    lead = db.query(Lead).filter(Lead.id == task.lead_id).first()
    if not lead:
        raise ValueError("Associated lead not found")

    now = datetime.now(timezone.utc)
    task.outcome = outcome
    task.status = "COMPLETED"
    task.completed_at = now

    outcome_upper = outcome.upper()
    recommendation = ""

    if outcome_upper == "POSITIVE_RESPONSE":
        lead.outcome_status = "RESPONDED"
        subject, draft = generate_communication_draft(lead, objective="Demo Invitation", tone="Consultative")
        next_task = FollowUpTask(
            lead_id=lead.id,
            representative_id=lead.assigned_rep_id,
            task_type="Schedule Product Demonstration",
            channel="Email (Simulated)",
            tone="Consultative",
            subject=subject,
            draft_content=draft,
            approval_status="PENDING_APPROVAL",
            status="PENDING",
            due_at=now + timedelta(hours=12),
        )
        db.add(next_task)
        recommendation = "Positive response recorded; created demo invitation task and updated lead status."
    elif outcome_upper == "NO_RESPONSE":
        subject, draft = generate_communication_draft(lead, objective="Re-engagement", tone="Concise")
        next_task = FollowUpTask(
            lead_id=lead.id,
            representative_id=lead.assigned_rep_id,
            task_type="Adaptive Re-engagement Follow-up",
            channel="Email (Simulated)",
            tone="Concise",
            subject=subject,
            draft_content=draft,
            approval_status="PENDING_APPROVAL",
            status="PENDING",
            due_at=now + timedelta(days=3),
        )
        db.add(next_task)
        recommendation = "No response; scheduled adaptive re-engagement draft in 3 days."
    elif outcome_upper == "TIMING_UNSUITABLE":
        subject, draft = generate_communication_draft(lead, objective="Re-engagement", tone="Professional")
        next_task = FollowUpTask(
            lead_id=lead.id,
            representative_id=lead.assigned_rep_id,
            task_type="Deferred Future Check-in",
            channel="Email (Simulated)",
            tone="Professional",
            subject=subject,
            draft_content=draft,
            approval_status="PENDING_APPROVAL",
            status="PENDING",
            due_at=now + timedelta(days=30),
        )
        db.add(next_task)
        recommendation = "Timing unsuitable; preserved preference and scheduled check-in for +30 days."
    elif outcome_upper == "DO_NOT_CONTACT":
        lead.do_not_contact = True
        lead.consent_status = False
        pending_tasks = (
            db.query(FollowUpTask)
            .filter(FollowUpTask.lead_id == lead.id, FollowUpTask.status == "PENDING")
            .all()
        )
        for pt in pending_tasks:
            pt.status = "CANCELLED"
        recommendation = "DNC requested; communication restriction enabled and pending tasks cancelled."
    else:
        recommendation = f"Outcome '{outcome}' recorded."

    db.add(
        ActivityEvent(
            lead_id=lead.id,
            correlation_id=lead.correlation_id,
            event_type="ADAPTIVE_FOLLOW_UP_BRANCH",
            actor="AUTOMATION_ENGINE",
            source_subsystem="AUTOMATION",
            description=recommendation,
            payload_json=json.dumps({"task_id": task.id, "outcome": outcome_upper}),
        )
    )
    db.commit()
    return {"task_id": task.id, "outcome": outcome_upper, "recommendation": recommendation}


def send_to_mail_catcher(db: Session, task: FollowUpTask, actor: str = "SALES_REP") -> dict:
    """Send an approved draft to the local SMTP mail catcher (e.g. Mailpit) and record history."""
    if task.approval_status not in ("APPROVED", "SENT_TO_MAIL_CATCHER"):
        raise ValueError("Draft must be approved by a human before sending to the mail catcher.")

    lead = db.query(Lead).filter(Lead.id == task.lead_id).first()
    if not lead:
        raise ValueError("Lead not found")

    smtp_host = os.getenv("NEXUS_SMTP_HOST", "")
    smtp_port = int(os.getenv("NEXUS_SMTP_PORT", "1025"))
    smtp_delivered = False

    if smtp_host:
        try:
            msg = EmailMessage()
            msg["Subject"] = task.subject or f"Follow-up for {lead.company_name}"
            msg["From"] = os.getenv("NEXUS_SMTP_FROM", "sales@nexus.local")
            msg["To"] = lead.email
            msg.set_content(task.draft_content or "")
            with smtplib.SMTP(smtp_host, smtp_port, timeout=3) as server:
                server.send_message(msg)
            smtp_delivered = True
        except OSError:
            smtp_delivered = False

    task.approval_status = "SENT_TO_MAIL_CATCHER"
    task.status = "COMPLETED"
    task.completed_at = datetime.now(timezone.utc)
    if lead.outcome_status == "NEW":
        lead.outcome_status = "CONTACTED"

    db.add(
        ActivityEvent(
            lead_id=lead.id,
            correlation_id=lead.correlation_id,
            event_type="SENT_TO_MAIL_CATCHER",
            actor=actor,
            source_subsystem="MAIL_CATCHER",
            description=f"Approved reply '{task.subject}' sent to local mail catcher (smtp_delivered={smtp_delivered}).",
            payload_json=json.dumps({"task_id": task.id, "to": lead.email, "smtp_delivered": smtp_delivered}),
        )
    )
    db.commit()
    return {"task_id": task.id, "status": task.approval_status, "to": lead.email, "smtp_delivered": smtp_delivered}
