
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.api.dependencies import require_roles
from app.core.roles import UserRole


@pytest.mark.parametrize(
    ("user_role", "allowed_role", "expected_status"),
    [
        ("member", UserRole.MEMBER, 200),
        ("member", UserRole.REVIEWER, 403),
        ("member", UserRole.ADMIN, 403),
        ("reviewer", UserRole.MEMBER, 403),
        ("reviewer", UserRole.REVIEWER, 200),
        ("reviewer", UserRole.ADMIN, 403),
        ("admin", UserRole.MEMBER, 403),
        ("admin", UserRole.REVIEWER, 403),
        ("admin", UserRole.ADMIN, 200),
    ],
)
def test_rbac_role_access_matrix(
    user_role,
    allowed_role,
    expected_status,
):
    """Verify that each role only receives explicitly allowed access."""

    checker = require_roles(allowed_role)

    user = SimpleNamespace(role=user_role)

    if expected_status == 200:
        result = checker(user)
        assert result is user

    else:
        with pytest.raises(HTTPException) as exc_info:
            checker(user)

        assert exc_info.value.status_code == expected_status


def test_unknown_role_is_rejected():
    """Verify that unknown roles cannot access protected resources."""

    checker = require_roles(UserRole.ADMIN)

    user = SimpleNamespace(role="superuser")

    with pytest.raises(HTTPException) as exc_info:
        checker(user)

    assert exc_info.value.status_code == 403


def test_require_roles_rejects_empty_role_list():
    """Verify that role restrictions require at least one allowed role."""

    with pytest.raises(ValueError):
        require_roles()
