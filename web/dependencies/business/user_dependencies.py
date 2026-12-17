from typing import Annotated
from fastapi import Depends

from core.business.audit.audit_logger import AuditLogger
from core.business.users.create_user_port import CreateUserPort
from core.business.users.get_user_profile_port import GetUserProfilePort
from core.business.users.create_user_by_admin_port import CreateUserByAdminPort
from core.business.users.update_user_by_admin_port import UpdateUserByAdminPort
from core.business.users.list_users_port import ListUsersPort
from core.business.users.get_user_by_admin_port import GetUserByAdminPort
from core.persistence.user.user_repository_port import UserRepositoryPort
from business.users.create_user_adapter import CreateUserAdapter
from business.users.get_user_profile_adapter import GetUserProfileAdapter
from business.users.create_user_by_admin_adapter import CreateUserByAdminAdapter
from business.users.update_user_by_admin_adapter import UpdateUserByAdminAdapter
from business.users.list_users_adapter import ListUsersAdapter
from business.users.get_user_by_admin_adapter import GetUserByAdminAdapter
from web.dependencies.commons_dependencies import get_audit_logger
from web.dependencies.persistence_dependencies import get_user_repository


def create_user_port(
    user_repository: Annotated[UserRepositoryPort, Depends(get_user_repository)],
) -> CreateUserPort:
    return CreateUserAdapter(user_repository)


def get_user_profile_port(
    user_repository: Annotated[UserRepositoryPort, Depends(get_user_repository)],
) -> GetUserProfilePort:
    return GetUserProfileAdapter(user_repository)


def get_create_user_by_admin_port(
    user_repository: Annotated[UserRepositoryPort, Depends(get_user_repository)],
    audit_logger: Annotated[AuditLogger, Depends(get_audit_logger)],
) -> CreateUserByAdminPort:
    return CreateUserByAdminAdapter(user_repository, audit_logger)


def get_update_user_by_admin_port(
    user_repository: Annotated[UserRepositoryPort, Depends(get_user_repository)],
    audit_logger: Annotated[AuditLogger, Depends(get_audit_logger)],
) -> UpdateUserByAdminPort:
    return UpdateUserByAdminAdapter(user_repository, audit_logger)

def get_list_users_port(
    user_repository: Annotated[UserRepositoryPort, Depends(get_user_repository)],
) -> ListUsersPort:
    return ListUsersAdapter(user_repository)


def get_get_user_by_admin_port(
    user_repository: Annotated[UserRepositoryPort, Depends(get_user_repository)],
) -> GetUserByAdminPort:
    return GetUserByAdminAdapter(user_repository)
