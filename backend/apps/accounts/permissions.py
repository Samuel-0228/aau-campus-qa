"""Role-based access control permissions for DRF views (FR-02, NFR-10)."""
from rest_framework.permissions import BasePermission

from .models import AccountStatus, UserRole


class IsActiveAppUser(BasePermission):
    """Require an authenticated user whose account_status is ACTIVE."""

    def has_permission(self, request, view) -> bool:
        user = getattr(request, "user", None)
        return bool(
            user
            and getattr(user, "is_authenticated", False)
            and getattr(user, "account_status", None) == AccountStatus.ACTIVE
        )


class HasRole(BasePermission):
    """Base permission checking request.user.role against allowed_roles."""

    allowed_roles: tuple[str, ...] = ()

    def has_permission(self, request, view) -> bool:
        user = getattr(request, "user", None)
        return bool(
            user
            and getattr(user, "is_authenticated", False)
            and getattr(user, "account_status", None) == AccountStatus.ACTIVE
            and getattr(user, "role", None) in self.allowed_roles
        )


class IsInstructorOrAdmin(HasRole):
    allowed_roles = (UserRole.INSTRUCTOR, UserRole.DEPT_ADMIN, UserRole.SYSTEM_ADMIN)


class IsDeptOrSystemAdmin(HasRole):
    allowed_roles = (UserRole.DEPT_ADMIN, UserRole.SYSTEM_ADMIN)


class IsSystemAdmin(HasRole):
    allowed_roles = (UserRole.SYSTEM_ADMIN,)
