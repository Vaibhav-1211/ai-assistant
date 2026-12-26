"""
Mock business tools — plain Python functions called by the agent logic.
No LangChain. No external dependencies.
"""

import random
import string
from datetime import datetime, timedelta


# ─────────────────────────────────────────────────────────────────────────────
# Ticket Tool
# ─────────────────────────────────────────────────────────────────────────────

VALID_PRIORITIES = {"low", "medium", "high", "critical"}


def _random_ticket_id() -> str:
    return "TKT-" + "".join(random.choices(string.digits, k=4))


def create_ticket(
    title: str,
    priority: str = "medium",
    department: str = "General IT",
) -> dict:
    """Create a mock support/IT/HR ticket and return confirmation data."""
    priority = priority.lower().strip()
    if priority not in VALID_PRIORITIES:
        priority = "medium"

    now = datetime.utcnow()
    resolution_hours = {"low": 72, "medium": 24, "high": 8, "critical": 2}

    return {
        "ticket_id": _random_ticket_id(),
        "title": title,
        "priority": priority,
        "department": department,
        "status": "open",
        "assigned_to": "On-Call Team",
        "created_at": now.isoformat() + "Z",
        "estimated_resolution": (
            now + timedelta(hours=resolution_hours[priority])
        ).isoformat()
        + "Z",
        "sla_breach_risk": priority in {"high", "critical"},
    }


# ─────────────────────────────────────────────────────────────────────────────
# Employee Directory Tool
# ─────────────────────────────────────────────────────────────────────────────

_EMPLOYEES: dict[str, dict] = {
    "maya rodriguez": {
        "name": "Maya Rodriguez",
        "department": "Engineering",
        "title": "Staff Software Engineer",
        "email": "maya.rodriguez@example.com",
        "manager": "Owen Brooks",
        "location": "Denver, CO",
        "hire_date": "2022-04-12",
        "team_size": 7,
        "slack_handle": "@maya.rodriguez",
    },
    "noah kim": {
        "name": "Noah Kim",
        "department": "Product",
        "title": "Principal Product Manager",
        "email": "noah.kim@example.com",
        "manager": "Claire Bennett",
        "location": "Boston, MA",
        "hire_date": "2021-09-06",
        "team_size": 5,
        "slack_handle": "@noah.kim",
    },
    "elena novak": {
        "name": "Elena Novak",
        "department": "Human Resources",
        "title": "People Operations Director",
        "email": "elena.novak@example.com",
        "manager": "CEO",
        "location": "Portland, OR",
        "hire_date": "2020-02-18",
        "team_size": 6,
        "slack_handle": "@elena.novak",
    },
    "liam o'connor": {
        "name": "Liam O'Connor",
        "department": "Sales",
        "title": "Regional Account Director",
        "email": "liam.oconnor@example.com",
        "manager": "Nadia Hassan",
        "location": "Minneapolis, MN",
        "hire_date": "2023-01-23",
        "team_size": None,
        "slack_handle": "@liam.oconnor",
    },
    "amina diallo": {
        "name": "Amina Diallo",
        "department": "Engineering",
        "title": "Platform Reliability Lead",
        "email": "amina.diallo@example.com",
        "manager": "Owen Brooks",
        "location": "Remote (Raleigh, NC)",
        "hire_date": "2021-06-14",
        "team_size": 4,
        "slack_handle": "@amina.diallo",
    },
}


def get_employee_info(name: str) -> dict:
    """Look up an employee by name. Supports partial / case-insensitive matching."""
    key = name.lower().strip()

    # Exact match first
    if key in _EMPLOYEES:
        return _EMPLOYEES[key]

    # Partial match (first name or last name)
    for db_key, emp in _EMPLOYEES.items():
        parts = db_key.split()
        if any(part in key or key in part for part in parts):
            return emp

    return {
        "error": "Employee not found",
        "searched_for": name,
        "suggestion": (
            "Available employees: Maya Rodriguez, Noah Kim, Elena Novak, "
            "Liam O'Connor, Amina Diallo"
        ),
    }


# ─────────────────────────────────────────────────────────────────────────────
# Report Generator Tool
# ─────────────────────────────────────────────────────────────────────────────

def generate_report(report_type: str, date_range: str = "last 30 days") -> dict:
    """Generate a mock business report with realistic KPIs."""
    report_type = report_type.lower().strip()
    now = datetime.utcnow()

    _reports = {
        "sales": {
            "type": "Sales Performance Report",
            "date_range": date_range,
            "generated_at": now.isoformat() + "Z",
            "generated_by": "Cedarline Systems AI Assistant",
            "summary": (
                "Steady growth this period with revenue ahead of plan by 9.8%. "
                "Mid-market expansion led performance; renewals stayed ahead of target."
            ),
            "kpis": {
                "total_revenue": "$3,412,000",
                "revenue_vs_target": "+9.8%",
                "deals_closed": 53,
                "avg_deal_size": "$64,377",
                "pipeline_value": "$9,650,000",
                "win_rate": "36%",
                "churn_rate": "1.8%",
                "nrr": "121%",
            },
        },
        "support": {
            "type": "Customer Support Report",
            "date_range": date_range,
            "generated_at": now.isoformat() + "Z",
            "generated_by": "Cedarline Systems AI Assistant",
            "summary": (
                "Median resolution times dropped 15% after updated routing rules rolled out. "
                "Customer satisfaction rose steadily and P1 escalations fell 32%."
            ),
            "kpis": {
                "tickets_opened": 284,
                "tickets_resolved": 271,
                "resolution_rate": "95.4%",
                "avg_resolution_hours": 3.8,
                "csat_score": "4.8 / 5.0",
                "nps": 67,
                "first_response_sla": "98.6%",
                "escalation_rate": "2.7%",
            },
        },
        "hr": {
            "type": "Human Resources Report",
            "date_range": date_range,
            "generated_at": now.isoformat() + "Z",
            "generated_by": "Cedarline Systems AI Assistant",
            "summary": (
                "Headcount grew 9% with 26 new hires across Engineering and Product. "
                "Voluntary attrition at 5.4% remains comfortably below sector benchmarks."
            ),
            "kpis": {
                "total_headcount": 318,
                "new_hires": 26,
                "voluntary_attrition": "5.4%",
                "open_positions": 19,
                "avg_time_to_fill_days": 34,
                "avg_tenure_years": 3.1,
                "engagement_score": "85%",
                "training_completion": "94%",
            },
        },
        "engineering": {
            "type": "Engineering Metrics Report",
            "date_range": date_range,
            "generated_at": now.isoformat() + "Z",
            "generated_by": "Cedarline Systems AI Assistant",
            "summary": (
                "Sprint throughput rose 18% following CI pipeline optimizations. "
                "Defect backlog dropped 26% with deployment cadence hitting a quarterly high."
            ),
            "kpis": {
                "sprint_velocity": "92 story points",
                "deployment_frequency": "4.1 / day",
                "lead_time_hours": 15.2,
                "change_failure_rate": "1.7%",
                "mttr_minutes": 11,
                "system_uptime": "99.98%",
                "open_bugs": 31,
                "code_coverage": "83%",
            },
        },
    }

    if report_type in _reports:
        return _reports[report_type]

    # Fallback: general overview
    return {
        "type": "General Business Overview",
        "date_range": date_range,
        "generated_at": now.isoformat() + "Z",
        "generated_by": "Cedarline Systems AI Assistant",
        "summary": "Overall Cedarline Systems operations are tracking ahead of plan across teams.",
        "note": (
            f"Report type '{report_type}' was not recognized. "
            "Showing general overview. Available types: sales, support, hr, engineering."
        ),
        "kpis": {
            "company_health_score": "A",
            "overall_revenue_growth": "+9.8%",
            "employee_satisfaction": "85%",
            "system_uptime": "99.98%",
            "customer_nps": 67,
        },
    }


# ─────────────────────────────────────────────────────────────────────────────
# Knowledge Base Tool
# ─────────────────────────────────────────────────────────────────────────────

_KB: dict[str, str] = {
    "leave policy": (
        "Cedarline Systems employees receive 22 days of paid time off (PTO) per year, accruing at 1.83 days/month. "
        "PTO requests must be submitted at least 5 business days in advance via the HR portal (hr.example.com). "
        "Unused PTO carries over up to a maximum of 8 days; any excess expires at year-end. "
        "Sick leave is separate: 12 days/year, non-accruing, and does not carry over."
    ),
    "expense policy": (
        "All business expenses must be submitted within 21 days of purchase via expenses.example.com. "
        "Meals are reimbursable up to $80/person for client meetings and $45/person for internal team meals. "
        "Any single expense over $400 requires prior manager approval with a short justification note. "
        "Software subscriptions require IT and Finance sign-off regardless of cost."
    ),
    "remote work": (
        "Employees may work remotely up to 3 days per week; Mondays and Wednesdays are default in-office days. "
        "Core collaboration hours are 9:30am–2:30pm in your local timezone — please stay reachable during this window. "
        "All remote schedules must be documented and agreed with your direct manager. "
        "An annual stipend of $600 is available for home office equipment via expenses.example.com."
    ),
    "onboarding": (
        "New hires at Cedarline Systems complete a 2-week onboarding program covering workstation setup, security training, "
        "and team shadowing. A peer mentor is assigned for the first 60 days. "
        "Required compliance modules (Security, Data Privacy, Workplace Conduct) must be finished within 21 days. "
        "People Operations check-ins happen at Day 30, Day 60, and Day 90."
    ),
    "performance review": (
        "Performance reviews run bi-annually in April and October. "
        "Each cycle covers self-assessment, manager evaluation, and optional peer feedback. "
        "Ratings follow a 5-point scale: Outstanding, Strong, Solid, Developing, Needs Action. "
        "Merit adjustments and promotions are finalized during the October review cycle."
    ),
}


def query_knowledge_base(topic: str) -> str:
    """Search company policy documentation. Returns relevant policy text."""
    topic_lower = topic.lower().strip()

    # Exact match
    if topic_lower in _KB:
        return _KB[topic_lower]

    # Keyword match
    for key, value in _KB.items():
        keywords = key.split()
        if any(kw in topic_lower for kw in keywords):
            return value

    return (
        f"No specific documentation found for '{topic}'. "
        "Available topics: leave policy, expense policy, remote work, onboarding, performance review. "
        "For further assistance, please contact HR at hr@example.com or open a ticket."
    )
