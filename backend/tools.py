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
    "sarah chen": {
        "name": "Sarah Chen",
        "department": "Engineering",
        "title": "Senior Software Engineer",
        "email": "sarah.chen@company.com",
        "manager": "David Lee",
        "location": "San Francisco, CA",
        "hire_date": "2021-03-15",
        "team_size": 6,
        "slack_handle": "@sarah.chen",
    },
    "raj patel": {
        "name": "Raj Patel",
        "department": "Product",
        "title": "Senior Product Manager",
        "email": "raj.patel@company.com",
        "manager": "Emma Rodriguez",
        "location": "New York, NY",
        "hire_date": "2020-07-01",
        "team_size": 4,
        "slack_handle": "@raj.patel",
    },
    "maria garcia": {
        "name": "Maria Garcia",
        "department": "Human Resources",
        "title": "HR Director",
        "email": "maria.garcia@company.com",
        "manager": "CEO",
        "location": "Austin, TX",
        "hire_date": "2019-01-10",
        "team_size": 8,
        "slack_handle": "@maria.garcia",
    },
    "james wilson": {
        "name": "James Wilson",
        "department": "Sales",
        "title": "Senior Account Executive",
        "email": "james.wilson@company.com",
        "manager": "Karen Thompson",
        "location": "Chicago, IL",
        "hire_date": "2022-05-20",
        "team_size": None,
        "slack_handle": "@james.wilson",
    },
    "priya sharma": {
        "name": "Priya Sharma",
        "department": "Engineering",
        "title": "DevOps Lead",
        "email": "priya.sharma@company.com",
        "manager": "David Lee",
        "location": "Remote (Seattle, WA)",
        "hire_date": "2020-11-30",
        "team_size": 5,
        "slack_handle": "@priya.sharma",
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
            "Available employees: Sarah Chen, Raj Patel, Maria Garcia, "
            "James Wilson, Priya Sharma"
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
            "generated_by": "Enterprise AI Assistant",
            "summary": (
                "Strong performance this period with revenue exceeding targets by 12.4%. "
                "Enterprise segment leading growth; SMB slightly below plan."
            ),
            "kpis": {
                "total_revenue": "$2,847,000",
                "revenue_vs_target": "+12.4%",
                "deals_closed": 47,
                "avg_deal_size": "$60,574",
                "pipeline_value": "$8,200,000",
                "win_rate": "34%",
                "churn_rate": "2.1%",
                "nrr": "118%",
            },
        },
        "support": {
            "type": "Customer Support Report",
            "date_range": date_range,
            "generated_at": now.isoformat() + "Z",
            "generated_by": "Enterprise AI Assistant",
            "summary": (
                "Ticket resolution times improved by 18% following new triage automation. "
                "Customer satisfaction trending upward; P1 escalations down 40%."
            ),
            "kpis": {
                "tickets_opened": 312,
                "tickets_resolved": 298,
                "resolution_rate": "95.5%",
                "avg_resolution_hours": 4.2,
                "csat_score": "4.7 / 5.0",
                "nps": 62,
                "first_response_sla": "98.1%",
                "escalation_rate": "3.2%",
            },
        },
        "hr": {
            "type": "Human Resources Report",
            "date_range": date_range,
            "generated_at": now.isoformat() + "Z",
            "generated_by": "Enterprise AI Assistant",
            "summary": (
                "Headcount grew 8% with 22 new hires across Engineering and Sales. "
                "Attrition at 6.2% remains well below the 12% industry average."
            ),
            "kpis": {
                "total_headcount": 284,
                "new_hires": 22,
                "voluntary_attrition": "6.2%",
                "open_positions": 15,
                "avg_time_to_fill_days": 38,
                "avg_tenure_years": 2.8,
                "engagement_score": "82%",
                "training_completion": "91%",
            },
        },
        "engineering": {
            "type": "Engineering Metrics Report",
            "date_range": date_range,
            "generated_at": now.isoformat() + "Z",
            "generated_by": "Enterprise AI Assistant",
            "summary": (
                "Sprint velocity improved 22% after tooling upgrades. "
                "Bug backlog reduced by 30%; deployment frequency at all-time high."
            ),
            "kpis": {
                "sprint_velocity": "84 story points",
                "deployment_frequency": "3.2 / day",
                "lead_time_hours": 18.5,
                "change_failure_rate": "2.1%",
                "mttr_minutes": 14,
                "system_uptime": "99.97%",
                "open_bugs": 43,
                "code_coverage": "78%",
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
        "generated_by": "Enterprise AI Assistant",
        "summary": "Overall business performance is strong across all departments.",
        "note": (
            f"Report type '{report_type}' was not recognized. "
            "Showing general overview. Available types: sales, support, hr, engineering."
        ),
        "kpis": {
            "company_health_score": "A+",
            "overall_revenue_growth": "+12.4%",
            "employee_satisfaction": "82%",
            "system_uptime": "99.97%",
            "customer_nps": 62,
        },
    }


# ─────────────────────────────────────────────────────────────────────────────
# Knowledge Base Tool
# ─────────────────────────────────────────────────────────────────────────────

_KB: dict[str, str] = {
    "leave policy": (
        "Employees are entitled to 20 days of paid time off (PTO) per year, accruing at 1.67 days/month. "
        "PTO requests must be submitted at least 3 business days in advance via the HR portal (hr.company.com). "
        "Unused PTO carries over up to a maximum of 10 days; anything beyond is forfeited at year-end. "
        "Sick leave is separate: 10 days/year, non-accruing, and cannot be carried over."
    ),
    "expense policy": (
        "All business expenses must be submitted within 30 days of incurrence via Expensify. "
        "Meals are reimbursable up to $75/person for client-facing dinners and $40/person for internal meetings. "
        "Any single expense over $500 requires prior manager approval with a business justification note. "
        "Software subscriptions require IT and Finance sign-off regardless of amount."
    ),
    "remote work": (
        "Employees may work remotely up to 3 days per week; Tuesdays and Thursdays are default in-office days. "
        "Core collaboration hours are 10am–3pm in your local timezone — you must be reachable during this window. "
        "All remote work arrangements must be documented and agreed upon with your direct manager. "
        "An annual equipment allowance of $500 is provided for home office setup, claimable via Expensify."
    ),
    "onboarding": (
        "New hires complete a 2-week structured onboarding program covering IT setup, security compliance training, "
        "and department shadowing. A dedicated onboarding buddy is assigned for the first 90 days. "
        "All required compliance modules (Security, Privacy, Code of Conduct) must be completed within 30 days. "
        "Onboarding check-ins with HR occur at Day 30, Day 60, and Day 90."
    ),
    "performance review": (
        "Performance reviews are conducted bi-annually in June and December. "
        "The process includes self-assessment, manager assessment, and optional 360-degree peer feedback. "
        "Ratings use a 5-point scale: Exceptional, Exceeds Expectations, Meets Expectations, Needs Improvement, Unsatisfactory. "
        "Merit increases and promotions are determined during the December cycle."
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
        "For further assistance, please contact HR at hr@company.com or open a ticket."
    )
