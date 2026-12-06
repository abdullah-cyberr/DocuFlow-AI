
from enum import StrEnum


class UserRole(StrEnum):
    """Supported user roles in DocuFlow AI."""

    MEMBER = "member"
    REVIEWER = "reviewer"
    ADMIN = "admin"
