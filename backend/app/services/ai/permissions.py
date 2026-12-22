from app.models.enums import Role

def role_name(user) -> str:
    return user.role.value if hasattr(user.role, "value") else str(user.role)

def can_use_broad_sql(user) -> bool:
    return role_name(user) in {Role.ADMIN.value, Role.MANAGER.value}

def can_approve_leave(user) -> bool:
    return role_name(user) in {Role.ADMIN.value, Role.MANAGER.value}

def can_create_announcement(user) -> bool:
    return role_name(user) in {Role.ADMIN.value, Role.MANAGER.value}


def is_admin(user) -> bool:
    return role_name(user) == Role.ADMIN.value
