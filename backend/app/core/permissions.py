from typing import Dict, Any
from app.core.exceptions import PermissionDeniedException

# Authoritative backend permissions mapping
ROLE_PERMISSIONS: Dict[str, Dict[str, bool]] = {
    "admin": {
        "canEditMetadata": True,
        "canReviewTags": True,
        "canVerifyRights": True,
        "canApproveExternalUse": True,
        "canAddFacts": True,
        "canApproveFacts": True,
        "canSyncDrive": True,
        "canManageSettings": True,
        "canManageUsers": True,
    },
    "reviewer": {
        "canEditMetadata": True,
        "canReviewTags": True,
        "canVerifyRights": True,
        "canApproveExternalUse": True,
        "canAddFacts": True,
        "canApproveFacts": True,
        "canSyncDrive": False,
        "canManageSettings": False,
        "canManageUsers": False,
    },
    "editor": {
        "canEditMetadata": True,
        "canReviewTags": False,
        "canVerifyRights": False,
        "canApproveExternalUse": False,
        "canAddFacts": True,
        "canApproveFacts": False,
        "canSyncDrive": True,
        "canManageSettings": False,
        "canManageUsers": False,
    },
    "viewer": {
        "canEditMetadata": False,
        "canReviewTags": False,
        "canVerifyRights": False,
        "canApproveExternalUse": False,
        "canAddFacts": False,
        "canApproveFacts": False,
        "canSyncDrive": False,
        "canManageSettings": False,
        "canManageUsers": False,
    },
}


def get_permissions_for_role(role: str) -> Dict[str, bool]:
    return ROLE_PERMISSIONS.get(
        role.lower(),
        ROLE_PERMISSIONS["viewer"],
    )


def check_role_access(user_role: str, allowed_roles: list[str], action: str = "perform this operation") -> None:
    if user_role.lower() not in [r.lower() for r in allowed_roles]:
        raise PermissionDeniedException(action=action)


def check_permission(user_role: str, permission_key: str, action: str = "perform this operation") -> None:
    perms = get_permissions_for_role(user_role)
    if not perms.get(permission_key, False):
        raise PermissionDeniedException(action=action)
