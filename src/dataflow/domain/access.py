"""Workspace role and permission policy."""

from enum import StrEnum


class Role(StrEnum):
    OWNER = "owner"
    ADMIN = "admin"
    EDITOR = "editor"
    VIEWER = "viewer"


class Permission(StrEnum):
    READ = "read"
    WRITE = "write"
    MANAGE = "manage"


def permits(role: Role, permission: Permission) -> bool:
    if permission is Permission.READ:
        return True
    if permission is Permission.WRITE:
        return role in {Role.OWNER, Role.ADMIN, Role.EDITOR}
    return role in {Role.OWNER, Role.ADMIN}
