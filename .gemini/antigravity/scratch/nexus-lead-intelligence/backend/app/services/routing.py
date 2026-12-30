"""Module D: Intelligent Lead Routing Engine with Safeguards and Assignment History."""

import json
from sqlalchemy.orm import Session

from app.models import ActivityEvent, Lead, Representative, RoutingAssignment

ROUTING_STRATEGIES = ("composite", "round_robin", "industry", "geographic", "workload", "priority")


def route_lead(
    db: Session,
    lead: Lead,
    strategy: str = "composite",
    force_reassign: bool = False,
    assigned_by: str = "ROUTING_ENGINE",
) -> RoutingAssignment:
    """Assign a lead to an optimal representative or place into UNASSIGNED_QUEUE."""
    strategy = strategy.lower()
    if strategy not in ROUTING_STRATEGIES:
        raise ValueError(f"Unsupported routing strategy '{strategy}'.")

    # Prevent accidental duplicate assignment unless explicitly requested
    if lead.assigned_rep_id and not force_reassign:
        existing_rep = db.query(Representative).filter(Representative.id == lead.assigned_rep_id).first()
        if existing_rep:
            assignment = RoutingAssignment(
                lead_id=lead.id,
                representative_id=existing_rep.id,
                strategy=strategy,
                status="ASSIGNED",
                reason=f"Lead already assigned to {existing_rep.name}; duplicate reassignment prevented.",
                explanation_json=json.dumps(["Duplicate assignment safeguard triggered"]),
                assigned_by=assigned_by,
            )
            db.add(assignment)
            db.commit()
            db.refresh(assignment)
            return assignment

    reps = (
        db.query(Representative)
        .filter(
            Representative.is_available.is_(True),
            Representative.current_workload < Representative.max_capacity,
        )
        .all()
    )

    if not reps:
        assignment = RoutingAssignment(
            lead_id=lead.id,
            representative_id=None,
            strategy=strategy,
            status="UNASSIGNED_QUEUE",
            reason="No representatives available below capacity threshold; placed in UNASSIGNED REVIEW QUEUE.",
            explanation_json=json.dumps(["Zero available representatives below max_capacity"]),
            assigned_by=assigned_by,
        )
        db.add(assignment)
        db.add(
            ActivityEvent(
                lead_id=lead.id,
                correlation_id=lead.correlation_id,
                event_type="ROUTING_QUEUED",
                actor=assigned_by,
                source_subsystem="ROUTING_ENGINE",
                description="Lead placed in UNASSIGNED REVIEW QUEUE (no available capacity).",
            )
        )
        db.commit()
        db.refresh(assignment)
        return assignment

    scored_candidates: list[tuple[float, Representative, list[str]]] = []
    for rep in reps:
        industries = json.loads(rep.industries_json or "[]")
        territories = json.loads(rep.territories_json or "[]")
        ind_match = lead.industry in industries or "All" in industries
        geo_match = lead.geography in territories or "Global" in territories

        reasons: list[str] = []
        score = 0.0
        utilization = rep.current_workload / max(rep.max_capacity, 1)

        if strategy == "round_robin":
            score = -rep.current_workload
            reasons.append(f"Round-robin lowest active count ({rep.current_workload})")
        elif strategy == "industry":
            score = (100.0 if ind_match else 0.0) - rep.current_workload * 2.0
            reasons.append("Industry expertise matched" if ind_match else "Fallback non-specialty rep")
        elif strategy == "geographic":
            score = (100.0 if geo_match else 0.0) - rep.current_workload * 2.0
            reasons.append("Geographic territory supported" if geo_match else "Fallback territory rep")
        elif strategy == "workload":
            score = (1.0 - utilization) * 100.0
            reasons.append(f"Workload utilization {utilization:.0%} ({rep.current_workload}/{rep.max_capacity})")
        elif strategy == "priority":
            resp_bonus = max(0.0, 20.0 - rep.avg_response_hours * 3.0)
            score = (40.0 if ind_match else 0.0) + resp_bonus + (1.0 - utilization) * 40.0
            reasons.append(f"Priority-optimized (avg response {rep.avg_response_hours:.1f}h)")
        else:  # composite
            score = (
                (45.0 if ind_match else 0.0)
                + (25.0 if geo_match else 0.0)
                + (1.0 - utilization) * 30.0
            )
            if ind_match:
                reasons.append(f"Industry expertise matches ({lead.industry})")
            if geo_match:
                reasons.append(f"Geographic territory supported ({lead.geography})")
            reasons.append(f"Workload below threshold ({rep.current_workload}/{rep.max_capacity})")
            reasons.append("Representative marked available")

        scored_candidates.append((score, rep, reasons))

    scored_candidates.sort(key=lambda item: item[0], reverse=True)
    _, best_rep, best_reasons = scored_candidates[0]

    # Decrement previous rep workload on reassignment
    if lead.assigned_rep_id and lead.assigned_rep_id != best_rep.id:
        old_rep = db.query(Representative).filter(Representative.id == lead.assigned_rep_id).first()
        if old_rep and old_rep.current_workload > 0:
            old_rep.current_workload -= 1

    prev_rep_id = lead.assigned_rep_id
    lead.assigned_rep_id = best_rep.id
    best_rep.current_workload += 1

    status_label = "REASSIGNED" if prev_rep_id else "ASSIGNED"
    reason_text = f"Assigned to {best_rep.name} via '{strategy}' strategy: " + "; ".join(best_reasons)

    assignment = RoutingAssignment(
        lead_id=lead.id,
        representative_id=best_rep.id,
        strategy=strategy,
        status=status_label,
        reason=reason_text,
        explanation_json=json.dumps(best_reasons),
        assigned_by=assigned_by,
    )
    db.add(assignment)
    db.add(
        ActivityEvent(
            lead_id=lead.id,
            correlation_id=lead.correlation_id,
            event_type="LEAD_ASSIGNED",
            actor=assigned_by,
            source_subsystem="ROUTING_ENGINE",
            description=reason_text,
            payload_json=json.dumps({"rep_id": best_rep.id, "rep_name": best_rep.name, "strategy": strategy}),
        )
    )
    db.commit()
    db.refresh(assignment)
    return assignment
