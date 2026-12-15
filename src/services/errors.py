"""Business-rule errors raised by Tier-2 and shown as clear messages in Tier-1 (NFR-1)."""


class ServiceError(Exception):
    """Base class: a business rule or validation was violated."""


class ValidationError(ServiceError):
    """Input is missing or malformed."""


class AuthError(ServiceError):
    """Wrong credentials."""


class PermissionDenied(ServiceError):
    """The actor's role or ownership does not allow this action (NFR-3)."""


class NotFound(ServiceError):
    """The requested record does not exist."""


class ConflictError(ServiceError):
    """The action conflicts with current data (double booking, overlap, booked slot…)."""
