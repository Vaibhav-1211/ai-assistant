"""
test_tools.py — Pure unit tests for business tool functions in backend/tools.py.

These tests import and call the tool functions DIRECTLY — no HTTP server,
no LLM, no network required. They run instantly and are safe to run offline.

Accurate against the real tools.py implementation:
  - create_ticket returns: ticket_id, title, priority, department, status,
      assigned_to, created_at, estimated_resolution, sla_breach_risk
  - get_employee_info returns employee dict or error dict (never raises)
  - generate_report returns dict with type, date_range, generated_at,
      generated_by, summary, kpis
  - query_knowledge_base returns a plain string
"""

import sys
import os

# Allow direct import of the backend package without installing it
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../backend"))

from tools import create_ticket, get_employee_info, generate_report, query_knowledge_base


# ── create_ticket ─────────────────────────────────────────────────────────────

def test_create_ticket_returns_ticket_id():
    """create_ticket result contains a 'ticket_id' field that starts with 'TKT-'."""
    result = create_ticket("VPN Issue", "high", "IT")
    assert result["ticket_id"].startswith("TKT-")


def test_create_ticket_status_is_open():
    """Newly created ticket always has status == 'open'."""
    result = create_ticket("Test Issue", "medium", "Engineering")
    assert result["status"] == "open"


def test_create_ticket_valid_priorities():
    """All four valid priority levels are preserved verbatim in the result."""
    for priority in ["low", "medium", "high", "critical"]:
        result = create_ticket("Test", priority, "IT")
        assert result["priority"] == priority, f"Priority mismatch for '{priority}'"


def test_create_ticket_invalid_priority_defaults_to_medium():
    """An unrecognised priority string is silently coerced to 'medium'."""
    result = create_ticket("Test", "ultra-critical-xyz", "IT")
    assert result["priority"] == "medium"


def test_create_ticket_has_created_at():
    """Result contains a 'created_at' ISO timestamp string."""
    result = create_ticket("Test", "low", "HR")
    assert "created_at" in result
    assert isinstance(result["created_at"], str)
    assert "T" in result["created_at"]


def test_create_ticket_has_estimated_resolution():
    """Result contains an 'estimated_resolution' ISO timestamp string."""
    result = create_ticket("Test", "high", "Engineering")
    assert "estimated_resolution" in result
    assert isinstance(result["estimated_resolution"], str)


def test_create_ticket_has_department():
    """Department passed to create_ticket is echoed back in the result."""
    result = create_ticket("Test", "high", "Engineering")
    assert result["department"] == "Engineering"


def test_create_ticket_high_priority_sla_breach_risk():
    """High and critical priority tickets have sla_breach_risk == True."""
    for priority in ["high", "critical"]:
        result = create_ticket("Test", priority, "IT")
        assert result["sla_breach_risk"] is True, f"Expected sla_breach_risk for '{priority}'"


def test_create_ticket_low_priority_no_sla_risk():
    """Low and medium priority tickets have sla_breach_risk == False."""
    for priority in ["low", "medium"]:
        result = create_ticket("Test", priority, "IT")
        assert result["sla_breach_risk"] is False, f"Expected no sla_breach_risk for '{priority}'"


def test_create_ticket_title_preserved():
    """The title field in the result matches exactly what was passed in."""
    result = create_ticket("VPN connectivity failure in London office", "medium", "IT")
    assert result["title"] == "VPN connectivity failure in London office"


def test_create_ticket_assigned_to_on_call():
    """Default assignee is 'On-Call Team'."""
    result = create_ticket("Test", "medium", "IT")
    assert result["assigned_to"] == "On-Call Team"


# ── get_employee_info ─────────────────────────────────────────────────────────

def test_get_employee_maya_rodriguez():
    """Maya Rodriguez is found in Engineering with correct email."""
    result = get_employee_info("Maya Rodriguez")
    assert result["department"] == "Engineering"
    assert result["email"] == "maya.rodriguez@example.com"


def test_get_employee_noah_kim():
    """Noah Kim is found in the Product department."""
    result = get_employee_info("Noah Kim")
    assert result["department"] == "Product"


def test_get_employee_elena_novak():
    """Elena Novak is found in Human Resources."""
    result = get_employee_info("Elena Novak")
    assert result["department"] == "Human Resources"


def test_get_employee_liam_oconnor():
    """Liam O'Connor is found in Sales."""
    result = get_employee_info("Liam O'Connor")
    assert result["department"] == "Sales"


def test_get_employee_amina_diallo():
    """Amina Diallo is found in Engineering."""
    result = get_employee_info("Amina Diallo")
    assert result["department"] == "Engineering"


def test_get_employee_not_found_returns_dict():
    """Lookup for an unknown name returns a dict (with an 'error' key), never raises."""
    result = get_employee_info("Nobody Exists XYZ")
    assert isinstance(result, dict)
    assert "error" in result


def test_get_employee_not_found_contains_suggestion():
    """Not-found result includes a 'suggestion' field listing available names."""
    result = get_employee_info("Totally Unknown Person")
    assert "suggestion" in result


def test_get_employee_case_insensitive_exact():
    """Lowercase lookup for 'maya rodriguez' still returns the correct record."""
    result = get_employee_info("maya rodriguez")
    assert result.get("name") == "Maya Rodriguez"


def test_get_employee_partial_first_name():
    """Partial first-name match 'Amina' resolves to Amina Diallo's record."""
    result = get_employee_info("Amina")
    assert result.get("department") == "Engineering"


def test_get_employee_result_has_all_fields():
    """A successful lookup result includes name, department, title, email, manager."""
    result = get_employee_info("Maya Rodriguez")
    for field in ["name", "department", "title", "email", "manager"]:
        assert field in result, f"Missing field: {field}"


# ── generate_report ───────────────────────────────────────────────────────────

def test_generate_report_sales():
    """Sales report contains 'type' field matching 'Sales Performance Report', generated_at, and summary.

    Note: generate_report() returns the key 'type' (display name), not 'report_type'.
    """
    result = generate_report("sales", "Q2 2024")
    # tools.py uses 'type' as the display name key, not 'report_type'
    assert "Sales" in result.get("type", "")
    assert "generated_at" in result
    assert "summary" in result


def test_generate_report_all_types():
    """All four report types return a dict containing a non-empty 'type' display-name string.

    Note: generate_report() uses 'type' for the human-readable report name (e.g. 'Sales
    Performance Report'), NOT 'report_type'. Each result must also have generated_at.
    """
    expected_keywords = {
        "sales": "Sales",
        "support": "Support",
        "hr": "Human Resources",
        "engineering": "Engineering",
    }
    for rtype in ["sales", "support", "hr", "engineering"]:
        result = generate_report(rtype, "last 30 days")
        assert isinstance(result, dict)
        assert expected_keywords[rtype] in result.get("type", ""), (
            f"'type' field missing keyword '{expected_keywords[rtype]}' for report_type='{rtype}'"
        )


def test_generate_report_has_kpis():
    """Sales report contains a non-empty 'kpis' dict with at least 4 entries."""
    result = generate_report("sales", "Q1")
    kpis = result.get("kpis", {})
    assert isinstance(kpis, dict)
    assert len(kpis) >= 4


def test_generate_report_has_generated_by():
    """Report contains a 'generated_by' field (provenance metadata)."""
    result = generate_report("hr", "last 30 days")
    assert "generated_by" in result


def test_generate_report_has_date_range():
    """The date_range passed in is echoed back in the report."""
    result = generate_report("engineering", "Q3 2024")
    assert result.get("date_range") == "Q3 2024"


def test_generate_report_unknown_type_fallback():
    """An unrecognised report type returns a general overview dict, not an error."""
    result = generate_report("marketing", "last 30 days")
    assert isinstance(result, dict)
    assert "summary" in result
    assert "note" in result  # fallback includes an explanation note


def test_generate_report_engineering_has_sprint_velocity():
    """Engineering report KPIs contain 'sprint_velocity'."""
    result = generate_report("engineering", "last 30 days")
    kpis = result.get("kpis", {})
    assert "sprint_velocity" in kpis


def test_generate_report_support_has_csat():
    """Support report KPIs contain 'csat_score'."""
    result = generate_report("support", "last 30 days")
    kpis = result.get("kpis", {})
    assert "csat_score" in kpis


# ── query_knowledge_base ──────────────────────────────────────────────────────

def test_query_leave_policy():
    """'leave policy' query returns a non-empty string with meaningful content."""
    result = query_knowledge_base("leave policy")
    assert isinstance(result, str)
    assert len(result) > 20
    assert "leave" in result.lower()


def test_query_expense_policy():
    """'expense policy' query returns a non-empty string."""
    result = query_knowledge_base("expense policy")
    assert isinstance(result, str)
    assert len(result) > 20


def test_query_remote_work():
    """'remote work' query returns a non-empty string."""
    result = query_knowledge_base("remote work")
    assert isinstance(result, str)
    assert len(result) > 20


def test_query_onboarding():
    """'onboarding' query returns a non-empty string."""
    result = query_knowledge_base("onboarding")
    assert isinstance(result, str)
    assert len(result) > 20


def test_query_performance_review():
    """'performance review' query returns a non-empty string."""
    result = query_knowledge_base("performance review")
    assert isinstance(result, str)
    assert len(result) > 20


def test_query_all_topics():
    """All five documented KB topics return non-empty strings without raising."""
    topics = ["leave policy", "expense policy", "remote work", "onboarding", "performance review"]
    for topic in topics:
        result = query_knowledge_base(topic)
        assert isinstance(result, str)
        assert len(result) > 0, f"Empty result for topic: {topic!r}"


def test_query_unknown_topic_no_crash():
    """An unrecognised topic returns a fallback string (no exception, not empty)."""
    result = query_knowledge_base("unknown xyz topic nobody ever wrote")
    assert isinstance(result, str)
    assert len(result) > 0


def test_query_unknown_topic_contains_help_message():
    """Fallback response for a truly unknown topic mentions available topics or HR contact.

    Uses a string with NO words that appear in any KB key, so partial keyword matching
    cannot accidentally return a real policy entry.
    """
    # 'xyzzy' / 'quantum' / 'blockchain' have no keywords that overlap with:
    # 'leave', 'expense', 'remote', 'work', 'onboarding', 'performance', 'review', 'policy'
    result = query_knowledge_base("xyzzy quantum foobar nonsense")
    assert "leave policy" in result.lower() or "hr@" in result.lower() or "available" in result.lower()


def test_query_partial_keyword_match():
    """A partial keyword like 'expense' resolves to the expense policy entry."""
    result = query_knowledge_base("expense")
    assert isinstance(result, str)
    assert "expenses.example.com" in result.lower() or "expense" in result.lower()
