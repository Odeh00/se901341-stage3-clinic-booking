"""Tier-2 (Business Logic): one service per functional requirement."""
from .appointment_service import AppointmentService
from .auth_service import AuthService
from .booking_service import BookingService
from .report_service import ReportService
from .slot_service import SlotService
from .visit_service import VisitService


class Services:
    """Bundle of all services sharing one database."""

    def __init__(self, db):
        self.db = db
        self.auth = AuthService(db)            # FR-1
        self.slots = SlotService(db)           # FR-2
        self.booking = BookingService(db)      # FR-3
        self.appointments = AppointmentService(db)  # FR-4
        self.visits = VisitService(db)         # FR-5
        self.reports = ReportService(db)       # FR-5 (admin summary)
