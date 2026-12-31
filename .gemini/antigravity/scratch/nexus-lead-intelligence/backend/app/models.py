"""Normalized relational database models for NEXUS Lead Intelligence."""

from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(64), unique=True, nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    full_name = Column(String(128), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(32), nullable=False, default="ANALYST")
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class LeadSource(Base):
    __tablename__ = "lead_sources"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(64), unique=True, nullable=False, index=True)
    channel_type = Column(String(64), nullable=False)
    description = Column(String(255), default="")
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Company(Base):
    __tablename__ = "companies"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    normalized_name = Column(String(255), unique=True, nullable=False, index=True)
    industry = Column(String(128), default="Unknown", index=True)
    website = Column(String(255), default="")
    size_tier = Column(String(64), default="Mid-Market")
    geography = Column(String(128), default="Global")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    leads = relationship("Lead", back_populates="company_rel")


class Representative(Base):
    __tablename__ = "representatives"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(128), nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    industries_json = Column(Text, default="[]", nullable=False)
    territories_json = Column(Text, default="[]", nullable=False)
    is_available = Column(Boolean, default=True, nullable=False)
    max_capacity = Column(Integer, default=15, nullable=False)
    current_workload = Column(Integer, default=0, nullable=False)
    avg_response_hours = Column(Float, default=2.5, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Lead(Base):
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True, index=True)
    lead_uid = Column(String(64), unique=True, nullable=False, index=True)
    full_name = Column(String(255), nullable=False)
    email = Column(String(255), nullable=False)
    normalized_email = Column(String(255), nullable=False, index=True)
    phone = Column(String(64), default="")
    normalized_phone = Column(String(64), default="", index=True)
    company_name = Column(String(255), default="")
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=True)
    job_title = Column(String(128), default="")
    industry = Column(String(128), default="Unknown", index=True)
    company_website = Column(String(255), default="")
    geography = Column(String(128), default="Global", index=True)
    source_name = Column(String(64), default="Website Form", index=True)
    source_id = Column(Integer, ForeignKey("lead_sources.id"), nullable=True)
    campaign_id = Column(String(128), default="")
    acquisition_channel = Column(String(64), default="Inbound")
    business_requirement = Column(Text, default="")
    estimated_budget = Column(Float, default=0.0)
    budget_tier = Column(String(64), default="Unknown")
    purchase_timeline = Column(String(64), default="Unknown")
    additional_info = Column(Text, default="")
    consent_status = Column(Boolean, default=True, nullable=False)
    do_not_contact = Column(Boolean, default=False, nullable=False)

    intake_status = Column(String(32), default="NEW", nullable=False, index=True)
    lead_type = Column(String(32), default="BUYER", nullable=False, index=True)  # BUYER, SPAM, JOB_SEEKER, PARTNER
    qualification_category = Column(String(32), default="PENDING", nullable=False, index=True)
    qualification_score = Column(Float, default=0.0, nullable=False, index=True)
    priority_index = Column(Float, default=0.0, nullable=False, index=True)
    conversion_probability = Column(Float, nullable=True)
    outcome_status = Column(String(32), default="NEW", nullable=False, index=True)

    assigned_rep_id = Column(Integer, ForeignKey("representatives.id"), nullable=True, index=True)
    is_duplicate_suspect = Column(Boolean, default=False, nullable=False)
    duplicate_of_id = Column(Integer, ForeignKey("leads.id"), nullable=True)
    is_synthetic = Column(Boolean, default=False, nullable=False, index=True)
    correlation_id = Column(String(64), nullable=False, index=True)
    data_quality_score = Column(Float, default=0.0, nullable=False)

    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    company_rel = relationship("Company", back_populates="leads")
    qualification_results = relationship(
        "QualificationResult", back_populates="lead", order_by="QualificationResult.version.desc()"
    )


class DataLineage(Base):
    __tablename__ = "data_lineage"

    id = Column(Integer, primary_key=True, index=True)
    lead_id = Column(Integer, ForeignKey("leads.id"), nullable=False, index=True)
    field_name = Column(String(64), nullable=False)
    original_value = Column(Text, default="")
    normalized_value = Column(Text, default="")
    source = Column(String(64), default="intake")
    modification_origin = Column(String(64), default="SYSTEM_NORMALIZATION")
    modified_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class QualificationResult(Base):
    __tablename__ = "qualification_results"

    id = Column(Integer, primary_key=True, index=True)
    lead_id = Column(Integer, ForeignKey("leads.id"), nullable=False, index=True)
    version = Column(Integer, default=1, nullable=False)
    model_version = Column(String(64), nullable=False)
    business_fit = Column(Float, nullable=False)
    engagement_quality = Column(Float, nullable=False)
    purchase_intent = Column(Float, nullable=False)
    commercial_potential = Column(Float, nullable=False)
    data_confidence = Column(Float, nullable=False)
    final_score = Column(Float, nullable=False)
    category = Column(String(32), nullable=False)
    positive_factors_json = Column(Text, default="[]")
    negative_factors_json = Column(Text, default="[]")
    missing_info_json = Column(Text, default="[]")
    explanation = Column(Text, nullable=False)
    recommended_action = Column(String(255), nullable=False)
    is_synthetic = Column(Boolean, default=False, nullable=False)
    evaluated_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    lead = relationship("Lead", back_populates="qualification_results")


class RoutingAssignment(Base):
    __tablename__ = "routing_assignments"

    id = Column(Integer, primary_key=True, index=True)
    lead_id = Column(Integer, ForeignKey("leads.id"), nullable=False, index=True)
    representative_id = Column(Integer, ForeignKey("representatives.id"), nullable=True)
    strategy = Column(String(64), nullable=False)
    status = Column(String(32), nullable=False)
    reason = Column(Text, nullable=False)
    explanation_json = Column(Text, default="[]")
    assigned_by = Column(String(64), default="ROUTING_ENGINE")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class FollowUpTask(Base):
    __tablename__ = "follow_up_tasks"

    id = Column(Integer, primary_key=True, index=True)
    lead_id = Column(Integer, ForeignKey("leads.id"), nullable=False, index=True)
    representative_id = Column(Integer, ForeignKey("representatives.id"), nullable=True)
    task_type = Column(String(64), nullable=False)
    channel = Column(String(32), default="Email")
    tone = Column(String(32), default="Professional")
    subject = Column(String(255), default="")
    draft_content = Column(Text, default="")
    approval_status = Column(String(32), default="PENDING_APPROVAL", nullable=False)
    status = Column(String(32), default="PENDING", nullable=False, index=True)
    due_at = Column(DateTime(timezone=True), nullable=False)
    outcome = Column(String(64), default="")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)


class AutomationWorkflow(Base):
    __tablename__ = "automation_workflows"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(128), nullable=False)
    version = Column(Integer, default=1, nullable=False)
    trigger_event = Column(String(64), nullable=False)
    condition_category = Column(String(64), default="ALL")
    steps_json = Column(Text, default="[]", nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    efficiency_score = Column(Float, default=100.0, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class AutomationExecution(Base):
    __tablename__ = "automation_executions"

    id = Column(Integer, primary_key=True, index=True)
    workflow_id = Column(Integer, ForeignKey("automation_workflows.id"), nullable=True)
    lead_id = Column(Integer, ForeignKey("leads.id"), nullable=True, index=True)
    correlation_id = Column(String(64), nullable=False, index=True)
    trigger_event = Column(String(64), nullable=False)
    idempotency_key = Column(String(128), unique=True, nullable=False, index=True)
    status = Column(String(32), nullable=False, index=True)
    action_performed = Column(String(255), nullable=False)
    result_summary = Column(Text, default="")
    error_message = Column(Text, default="")
    retry_count = Column(Integer, default=0, nullable=False)
    duration_ms = Column(Float, default=0.0, nullable=False)
    executed_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class ActivityEvent(Base):
    __tablename__ = "activity_events"

    id = Column(Integer, primary_key=True, index=True)
    lead_id = Column(Integer, ForeignKey("leads.id"), nullable=True, index=True)
    correlation_id = Column(String(64), nullable=False, index=True)
    event_type = Column(String(64), nullable=False, index=True)
    actor = Column(String(64), default="SYSTEM")
    source_subsystem = Column(String(64), default="CORE")
    description = Column(Text, nullable=False)
    payload_json = Column(Text, default="{}")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)


class AgentExecution(Base):
    __tablename__ = "agent_executions"

    id = Column(Integer, primary_key=True, index=True)
    agent_name = Column(String(64), nullable=False, index=True)
    lead_id = Column(Integer, ForeignKey("leads.id"), nullable=True, index=True)
    correlation_id = Column(String(64), nullable=False, index=True)
    task_type = Column(String(64), nullable=False)
    status = Column(String(32), nullable=False)
    input_json = Column(Text, default="{}")
    output_json = Column(Text, default="{}")
    confidence = Column(Float, default=0.0)
    duration_ms = Column(Float, default=0.0)
    requires_approval = Column(Boolean, default=False)
    error_message = Column(Text, default="")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class HumanApproval(Base):
    __tablename__ = "human_approvals"

    id = Column(Integer, primary_key=True, index=True)
    lead_id = Column(Integer, ForeignKey("leads.id"), nullable=True, index=True)
    agent_name = Column(String(64), nullable=False)
    decision_type = Column(String(64), nullable=False)
    ai_recommendation = Column(Text, nullable=False)
    evidence_json = Column(Text, default="{}")
    confidence = Column(Float, default=0.0)
    status = Column(String(32), default="PENDING", nullable=False, index=True)
    reviewer = Column(String(64), default="")
    human_decision = Column(Text, default="")
    review_notes = Column(Text, default="")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)


class MLModelRecord(Base):
    __tablename__ = "ml_model_records"

    id = Column(Integer, primary_key=True, index=True)
    model_name = Column(String(128), nullable=False)
    algorithm = Column(String(64), nullable=False)
    version = Column(String(32), nullable=False)
    dataset_ref = Column(String(128), default="synthetic-benchmark")
    is_synthetic_data = Column(Boolean, default=True, nullable=False)
    metrics_json = Column(Text, default="{}")
    feature_importances_json = Column(Text, default="{}")
    limitations = Column(Text, default="")
    deployment_status = Column(String(32), default="STAGING", nullable=False)
    trained_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class AnomalyAlert(Base):
    __tablename__ = "anomaly_alerts"

    id = Column(Integer, primary_key=True, index=True)
    severity = Column(String(16), nullable=False, index=True)
    subsystem = Column(String(64), nullable=False)
    title = Column(String(255), nullable=False)
    evidence_json = Column(Text, default="{}")
    suggested_action = Column(Text, default="")
    status = Column(String(32), default="OPEN", nullable=False, index=True)
    detected_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    resolved_at = Column(DateTime(timezone=True), nullable=True)


class NAIERecommendation(Base):
    __tablename__ = "naie_recommendations"

    id = Column(Integer, primary_key=True, index=True)
    category = Column(String(64), nullable=False)
    problem = Column(Text, nullable=False)
    observations_json = Column(Text, default="[]")
    impact_assessment = Column(Text, default="")
    proposed_intervention = Column(Text, nullable=False)
    expected_outcome = Column(Text, default="")
    confidence = Column(Float, default=0.75)
    status = Column(String(32), default="PENDING", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class IntegrationConfig(Base):
    __tablename__ = "integration_configs"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(64), unique=True, nullable=False)
    adapter_type = Column(String(64), nullable=False)
    status = Column(String(32), default="SIMULATED", nullable=False)
    last_sync_at = Column(DateTime(timezone=True), nullable=True)
    last_error = Column(Text, default="")
    imported_count = Column(Integer, default=0, nullable=False)
    exported_count = Column(Integer, default=0, nullable=False)
    config_json = Column(Text, default="{}")


class SystemSetting(Base):
    __tablename__ = "system_settings"

    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(64), unique=True, nullable=False, index=True)
    value_json = Column(Text, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)
