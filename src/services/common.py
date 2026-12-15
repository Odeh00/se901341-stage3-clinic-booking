"""Shared Tier-2 helpers: role checks, date/time parsing."""
from datetime import datetime

from .errors import PermissionDenied, ValidationError

ROLES = ("patient", "doctor", "admin")


def require_role(actor, *roles):
    """RBAC guard used by every service method (NFR-3)."""
    if not actor or actor.get("role") not in roles:
        raise PermissionDenied("You are not allowed to perform this action.")


def parse_date(value):
    try:
        return datetime.strptime((value or "").strip(), "%Y-%m-%d").date()
    except ValueError:
        raise ValidationError("Date must be in the format YYYY-MM-DD.")


def parse_time(value):
    try:
        return datetime.strptime((value or "").strip(), "%H:%M").time()
    except ValueError:
        raise ValidationError("Time must be in the format HH:MM.")


def slot_start(slot):
    """datetime at which a slot (dict with slot_date, start_time) begins."""
    return datetime.strptime(f"{slot['slot_date']} {slot['start_time']}", "%Y-%m-%d %H:%M")


def now_or(now):
    return now or datetime.now()
