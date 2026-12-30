"""Part 3 & 5: Operational Digital Twin & NEXUS Scenario Laboratory."""

from sqlalchemy.orm import Session

from app.models import AutomationExecution, FollowUpTask, Lead, Representative
from app.services.qualification import get_scoring_config


def get_digital_twin_snapshot(db: Session) -> dict:
    """Build a live software representation of the platform's operational state from DB."""
    leads = db.query(Lead).all()
    reps = db.query(Representative).all()
    pending_tasks = db.query(FollowUpTask).filter(FollowUpTask.status == "PENDING").count()
    overdue_tasks = db.query(FollowUpTask).filter(FollowUpTask.status == "OVERDUE").count()
    failed_execs = db.query(AutomationExecution).filter(AutomationExecution.status == "FAILED").count()

    total_capacity = sum(r.max_capacity for r in reps if r.is_available)
    used_capacity = sum(r.current_workload for r in reps if r.is_available)
    available_slots = max(0, total_capacity - used_capacity)
    unassigned_count = sum(1 for l in leads if l.assigned_rep_id is None)

    cat_dist = {"HIGH_PRIORITY": 0, "QUALIFIED": 0, "NURTURE": 0, "LOW_PRIORITY": 0, "PENDING": 0}
    for l in leads:
        cat_dist[l.qualification_category] = cat_dist.get(l.qualification_category, 0) + 1

    bottlenecks = []
    if available_slots < 5:
        bottlenecks.append("Low remaining representative capacity")
    if overdue_tasks > 0:
        bottlenecks.append(f"{overdue_tasks} overdue follow-up task(s)")
    if unassigned_count > 5:
        bottlenecks.append(f"{unassigned_count} leads currently unassigned")
    if failed_execs > 0:
        bottlenecks.append(f"{failed_execs} failed automation execution(s)")

    return {
        "is_simulation": False,
        "total_leads": len(leads),
        "category_distribution": cat_dist,
        "unassigned_queue_depth": unassigned_count,
        "representative_capacity": {
            "total_available_reps": sum(1 for r in reps if r.is_available),
            "total_capacity": total_capacity,
            "used_capacity": used_capacity,
            "available_slots": available_slots,
            "utilization_pct": round((used_capacity / max(total_capacity, 1)) * 100, 1),
        },
        "follow_up_queue": {"pending": pending_tasks, "overdue": overdue_tasks},
        "bottlenecks": bottlenecks,
    }


def run_scenario_simulation(db: Session, scenario_type: str, params: dict) -> dict:
    """Execute hypothetical operational simulations without modifying production records."""
    baseline = get_digital_twin_snapshot(db)
    leads = db.query(Lead).all()
    reps = db.query(Representative).all()
    _, thresholds, _ = get_scoring_config(db)

    if scenario_type == "volume_increase":
        pct = float(params.get("increase_pct", 50))
        factor = 1.0 + pct / 100.0
        sim_leads = int(round(baseline["total_leads"] * factor))
        extra_leads = sim_leads - baseline["total_leads"]
        avail_slots = baseline["representative_capacity"]["available_slots"]
        projected_unassigned = max(0, extra_leads - avail_slots) + baseline["unassigned_queue_depth"]
        projected_tasks = baseline["follow_up_queue"]["pending"] + int(round(extra_leads * 0.75))
        return {
            "is_simulation": True,
            "scenario_type": scenario_type,
            "params": {"increase_pct": pct},
            "baseline": baseline,
            "simulated": {
                "projected_total_leads": sim_leads,
                "projected_unassigned_queue": projected_unassigned,
                "projected_pending_tasks": projected_tasks,
                "capacity_shortfall": max(0, extra_leads - avail_slots),
            },
            "summary": f"A {pct:.0f}% volume surge (+{extra_leads} leads) creates a capacity shortfall of {max(0, extra_leads - avail_slots)} slots.",
            "limitations": "Simulation assumes constant category mix and current representative capacity.",
        }

    if scenario_type == "rep_unavailability":
        unavailable_count = int(params.get("unavailable_reps", 1))
        active_reps = [r for r in reps if r.is_available]
        removed = active_reps[:unavailable_count]
        remaining = active_reps[unavailable_count:]
        displaced_workload = sum(r.current_workload for r in removed)
        remaining_free = sum(max(0, r.max_capacity - r.current_workload) for r in remaining)
        overflow = max(0, displaced_workload - remaining_free)
        return {
            "is_simulation": True,
            "scenario_type": scenario_type,
            "params": {"unavailable_reps": unavailable_count, "simulated_offline": [r.name for r in removed]},
            "baseline": baseline,
            "simulated": {
                "remaining_reps": len(remaining),
                "displaced_leads": displaced_workload,
                "remaining_free_capacity": remaining_free,
                "unassigned_overflow": overflow,
            },
            "summary": f"Taking {len(removed)} rep(s) offline displaces {displaced_workload} leads with {overflow} overflowing into UNASSIGNED_QUEUE.",
            "limitations": "Hypothetical capacity simulation; does not reassign production leads.",
        }

    if scenario_type == "threshold_change":
        hp = float(params.get("high_priority", thresholds.get("high_priority", 80.0)))
        qual = float(params.get("qualified", thresholds.get("qualified", 60.0)))
        nur = float(params.get("nurture", thresholds.get("nurture", 40.0)))
        sim_dist = {"HIGH_PRIORITY": 0, "QUALIFIED": 0, "NURTURE": 0, "LOW_PRIORITY": 0}
        for l in leads:
            s = l.qualification_score
            if s >= hp:
                sim_dist["HIGH_PRIORITY"] += 1
            elif s >= qual:
                sim_dist["QUALIFIED"] += 1
            elif s >= nur:
                sim_dist["NURTURE"] += 1
            else:
                sim_dist["LOW_PRIORITY"] += 1
        return {
            "is_simulation": True,
            "scenario_type": scenario_type,
            "params": {"high_priority": hp, "qualified": qual, "nurture": nur},
            "baseline": baseline["category_distribution"],
            "simulated": sim_dist,
            "summary": f"Threshold shift changes HIGH_PRIORITY from {baseline['category_distribution']['HIGH_PRIORITY']} to {sim_dist['HIGH_PRIORITY']}.",
            "limitations": "Evaluated against current qualification scores; does not alter stored QualificationResults.",
        }

    # Default: automation_failure / followup_policy
    fail_rate = float(params.get("failure_rate_pct", 20))
    pending = baseline["follow_up_queue"]["pending"]
    impacted = int(round(pending * (fail_rate / 100.0)))
    return {
        "is_simulation": True,
        "scenario_type": scenario_type,
        "params": {"failure_rate_pct": fail_rate},
        "baseline": baseline,
        "simulated": {
            "impacted_tasks": impacted,
            "retry_queue_depth": impacted,
            "manual_review_needed": max(0, impacted // 2),
        },
        "summary": f"Simulated {fail_rate:.0f}% automation failure impacts {impacted} pending tasks.",
        "limitations": "Synthetic failure injection simulation.",
    }
