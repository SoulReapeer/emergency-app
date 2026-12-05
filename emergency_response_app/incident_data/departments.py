# incident_data/departments.py
"""
Department definitions and automatic category-to-department routing for ERS.
Departments:
1. Medical
2. Fire & Rescue
3. Police
4. Disaster Management
"""

from .categories import incident_categories

# Official Department Constants
DEPARTMENT_MEDICAL = "Medical"
DEPARTMENT_FIRE = "Fire & Rescue"
DEPARTMENT_POLICE = "Police"
DEPARTMENT_DISASTER = "Disaster Management"

ALL_DEPARTMENTS = [
    DEPARTMENT_MEDICAL,
    DEPARTMENT_FIRE,
    DEPARTMENT_POLICE,
    DEPARTMENT_DISASTER,
]

# Canonical mapping of the 15 major incident categories to the 4 departments
CATEGORY_DEPARTMENT_MAP = {
    # ── Medical Department ──────────────────────────────────────────────────
    "medical": DEPARTMENT_MEDICAL,
    "public_health_incident": DEPARTMENT_MEDICAL,

    # ── Fire & Rescue Department ───────────────────────────────────────────
    "fire": DEPARTMENT_FIRE,
    "hazardous_material": DEPARTMENT_FIRE,
    "marine_incident": DEPARTMENT_FIRE,

    # ── Police Department ───────────────────────────────────────────────────
    "police": DEPARTMENT_POLICE,
    "traffic": DEPARTMENT_POLICE,
    "special_situations": DEPARTMENT_POLICE,
    "crowd_control": DEPARTMENT_POLICE,
    "cyber_incident": DEPARTMENT_POLICE,

    # ── Disaster Management Department ─────────────────────────────────────
    "natural_disaster": DEPARTMENT_DISASTER,
    "weather_alert": DEPARTMENT_DISASTER,
    "infrastructure_failure": DEPARTMENT_DISASTER,
    "utility_emergency": DEPARTMENT_DISASTER,
    "aviation_incident": DEPARTMENT_DISASTER,
}


def normalize_category(category: str) -> str:
    """Normalize category string to snake_case lowercase."""
    if not category:
        return ""
    return category.strip().lower().replace(" ", "_").replace("-", "_")


def get_department_for_category(category: str) -> str:
    """
    Returns the responsible Department name for a given category.
    Returns None if category is unmapped (flagged for Admin review).
    """
    norm = normalize_category(category)
    return CATEGORY_DEPARTMENT_MAP.get(norm, None)


def get_department_for_incident_type(incident_type: str) -> str:
    """
    Finds the incident's category and returns the responsible Department name.
    Returns None if type or category is unmapped.
    """
    norm_type = normalize_category(incident_type)
    for cat, types in incident_categories.items():
        if norm_type in types:
            return get_department_for_category(cat)
    return None


def get_categories_for_department(department: str) -> list:
    """Returns all category keys assigned to a department."""
    return [cat for cat, dept in CATEGORY_DEPARTMENT_MAP.items() if dept == department]


def get_department_for_responder(responder) -> str:
    """
    Determines a Responder's department:
    1. Direct 'department' attribute if set and valid.
    2. Derived from 'responder_category' if department is not explicitly set.
    """
    dept = getattr(responder, 'department', None)
    if dept and dept in ALL_DEPARTMENTS:
        return dept

    # Infer from responder_category
    spec = getattr(responder, 'responder_category', '') or ''
    spec_norm = normalize_category(spec)

    # Direct mapping attempts
    if spec_norm in CATEGORY_DEPARTMENT_MAP:
        return CATEGORY_DEPARTMENT_MAP[spec_norm]

    # Keyword heuristics for common specialty titles
    if "med" in spec_norm or "doctor" in spec_norm or "paramedic" in spec_norm:
        return DEPARTMENT_MEDICAL
    if "fire" in spec_norm or "hazmat" in spec_norm or "rescue" in spec_norm or "marine" in spec_norm:
        return DEPARTMENT_FIRE
    if "police" in spec_norm or "traffic" in spec_norm or "swat" in spec_norm or "security" in spec_norm:
        return DEPARTMENT_POLICE
    if "disaster" in spec_norm or "civil" in spec_norm or "weather" in spec_norm or "utility" in spec_norm:
        return DEPARTMENT_DISASTER

    return None


def is_responder_in_department(responder, department: str) -> bool:
    """Checks if a responder belongs to the specified department."""
    resp_dept = get_department_for_responder(responder)
    return resp_dept == department
