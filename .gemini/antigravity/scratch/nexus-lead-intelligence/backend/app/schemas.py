"""Pydantic v2 request and response schemas for NEXUS Lead Intelligence."""

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str
    password: str


class LeadCreate(BaseModel):
    full_name: str = Field(..., min_length=1, max_length=255)
    email: str = Field(..., min_length=3, max_length=255)
    phone: str = ""
    company_name: str = ""
    job_title: str = ""
    industry: str = ""
    company_website: str = ""
    geography: str = "Global"
    source_name: str = "Website Form"
    campaign_id: str = ""
    acquisition_channel: str = "Inbound"
    business_requirement: str = ""
    estimated_budget: float = 0.0
    purchase_timeline: str = "Unknown"
    additional_info: str = ""
    consent_status: bool = True
    auto_orchestrate: bool = True


class LeadUpdate(BaseModel):
    full_name: str | None = None
    phone: str | None = None
    company_name: str | None = None
    job_title: str | None = None
    industry: str | None = None
    geography: str | None = None
    business_requirement: str | None = None
    estimated_budget: float | None = None
    purchase_timeline: str | None = None
    outcome_status: str | None = None
    do_not_contact: bool | None = None


class RouteRequest(BaseModel):
    strategy: str = "composite"
    force_reassign: bool = False


class RepUpdate(BaseModel):
    is_available: bool | None = None
    max_capacity: int | None = None


class DraftRequest(BaseModel):
    lead_id: int
    objective: str = "Initial Outreach"
    tone: str = "Professional"
    length: str = "Medium"
    technical_depth: str = "Balanced"


class OutcomeRequest(BaseModel):
    outcome: str


class ApprovalDecisionRequest(BaseModel):
    status: str  # APPROVED, REJECTED, MODIFIED
    human_decision: str = ""
    review_notes: str = ""


class CounterfactualRequest(BaseModel):
    high_priority_threshold: float | None = None
    simulated_budget: float | None = None
    simulated_timeline: str | None = None
    reps_available: bool = True


class ScenarioRequest(BaseModel):
    scenario_type: str
    params: dict = Field(default_factory=dict)


class SettingsUpdate(BaseModel):
    scoring_weights: dict[str, float] | None = None
    qualification_thresholds: dict[str, float] | None = None
    priority_weights: dict[str, float] | None = None
