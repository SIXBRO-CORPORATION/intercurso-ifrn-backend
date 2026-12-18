from core.persistence.messaging.follow_repository_port import FollowRepositoryPort
from persistence.adapters.messaging.follow_repository_adapter import FollowRepositoryAdapter
from persistence.mappers.messaging.follow_mapper import FollowMapper
from typing import Annotated
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

from core.persistence.match.match_set_repository_port import MatchSetRepositoryPort
from core.persistence.modality.volleyball_modality_configuration_repository_port import \
    VolleyballModalityConfigurationRepositoryPort
from persistence.adapters.match.match_set_repository_adapter import MatchSetRepositoryAdapter
from persistence.adapters.user.user_repository_adapter import UserRepositoryAdapter
from persistence.adapters.team.team_repository_adapter import TeamRepositoryAdapter
from persistence.adapters.team.team_member_repository_adapter import (
    TeamMemberRepositoryAdapter,
)
from persistence.adapters.season.season_repository_adapter import SeasonRepositoryAdapter
from persistence.adapters.season.season_modality_repository_adapter import (
    SeasonModalityRepositoryAdapter,
)
from persistence.adapters.modality.modality_repository_adapter import ModalityRepositoryAdapter
from persistence.adapters.auth.refresh_token_adapter import RefreshTokenRepositoryAdapter
from persistence.adapters.bracket.bracket_repository_adapter import BracketRepositoryAdapter
from persistence.adapters.bracket.bracket_group_repository_adapter import (
    BracketGroupRepositoryAdapter,
)
from persistence.adapters.bracket.bracket_group_team_repository_adapter import (
    BracketGroupTeamRepositoryAdapter,
)
from persistence.adapters.match.match_repository_adapter import MatchRepositoryAdapter
from persistence.adapters.match.match_event_repository_adapter import (
    MatchEventRepositoryAdapter,
)
from persistence.adapters.modality.modality_configuration_repository_adapter import (
    ModalityConfigurationRepositoryAdapter,
)
from persistence.adapters.audit.audit_log_repository_adapter import (
    AuditLogRepositoryAdapter,
)
from persistence.adapters.messaging.device_token_repository_adapter import (
    DeviceTokenRepositoryAdapter,
)
from core.persistence.user.user_repository_port import UserRepositoryPort
from core.persistence.team.team_repository_port import TeamRepositoryPort
from core.persistence.team.team_member_repository_port import TeamMemberRepositoryPort
from core.persistence.season.season_repository_port import SeasonRepositoryPort
from core.persistence.season.season_modality_repository_port import (
    SeasonModalityRepositoryPort,
)
from core.persistence.modality.modality_repository_port import ModalityRepositoryPort
from core.persistence.auth.refresh_token_repository_port import RefreshTokenRepositoryPort
from core.persistence.bracket.bracket_repository_port import BracketRepositoryPort
from core.persistence.bracket.bracket_group_repository_port import BracketGroupRepositoryPort
from core.persistence.bracket.bracket_group_team_repository_port import (
    BracketGroupTeamRepositoryPort,
)
from core.persistence.match.match_repository_port import MatchRepositoryPort
from core.persistence.match.match_event_repository_port import MatchEventRepositoryPort
from core.persistence.modality.modality_configuration_repository_port import (
    ModalityConfigurationRepositoryPort,
)
from core.persistence.audit.audit_log_repository_port import AuditLogRepositoryPort
from core.persistence.messaging.device_token_repository_port import (
    DeviceTokenRepositoryPort,
)
from persistence.adapters.modality.volleyball_modality_configuration_repository_adapter import \
    VolleyballModalityConfigurationRepositoryAdapter
from persistence.database import get_db
from persistence.mappers.match.match_set_mapper import MatchSetMapper
from persistence.mappers.team.team_mapper import TeamMapper
from persistence.mappers.team.team_member_mapper import TeamMemberMapper
from persistence.mappers.user.user_mapper import UserMapper
from persistence.mappers.season.season_mapper import SeasonMapper
from persistence.mappers.season.season_modality_mapper import SeasonModalityMapper
from persistence.mappers.modality.modality_mapper import ModalityMapper
from persistence.mappers.auth.refresh_token_mapper import RefreshTokenMapper
from persistence.mappers.bracket.bracket_mapper import BracketMapper
from persistence.mappers.bracket.bracket_group_mapper import BracketGroupMapper
from persistence.mappers.bracket.bracket_group_team_mapper import BracketGroupTeamMapper
from persistence.mappers.match.match_mapper import MatchMapper
from persistence.mappers.match.match_event_mapper import MatchEventMapper
from persistence.mappers.modality.modality_configuration_mapper import (
    ModalityConfigurationMapper,
)
from persistence.mappers.audit.audit_log_mapper import AuditLogMapper
from persistence.mappers.messaging.device_token_mapper import DeviceTokenMapper
from persistence.mappers.modality.volleyball_modality_configuration_mapper import VolleyballModalityConfigurationMapper


def get_user_repository(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> UserRepositoryPort:
    mapper = UserMapper()

    return UserRepositoryAdapter(session, mapper)


def get_team_repository(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> TeamRepositoryPort:
    mapper = TeamMapper()

    return TeamRepositoryAdapter(session, mapper)


def get_team_member_repository(
    session: Annotated[Session, Depends(get_db)],
) -> TeamMemberRepositoryPort:
    team_member_mapper = TeamMemberMapper()
    user_mapper = UserMapper()

    return TeamMemberRepositoryAdapter(session, team_member_mapper, user_mapper)


def get_season_repository(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> SeasonRepositoryPort:
    mapper = SeasonMapper()

    return SeasonRepositoryAdapter(session, mapper)


def get_season_modality_repository(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> SeasonModalityRepositoryPort:
    mapper = SeasonModalityMapper()

    return SeasonModalityRepositoryAdapter(session, mapper)


def get_modality_repository(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ModalityRepositoryPort:
    mapper = ModalityMapper()

    return ModalityRepositoryAdapter(session, mapper)


def get_refresh_token_repository(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> RefreshTokenRepositoryPort:
    mapper = RefreshTokenMapper()

    return RefreshTokenRepositoryAdapter(session, mapper)


def get_device_token_repository(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> DeviceTokenRepositoryPort:
    mapper = DeviceTokenMapper()

    return DeviceTokenRepositoryAdapter(session, mapper)


def get_follow_repository(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> FollowRepositoryPort:
    return FollowRepositoryAdapter(session, FollowMapper())


def get_bracket_repository(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> BracketRepositoryPort:
    mapper = BracketMapper()

    return BracketRepositoryAdapter(session, mapper)


def get_bracket_group_repository(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> BracketGroupRepositoryPort:
    mapper = BracketGroupMapper()

    return BracketGroupRepositoryAdapter(session, mapper)


def get_bracket_group_team_repository(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> BracketGroupTeamRepositoryPort:
    mapper = BracketGroupTeamMapper()

    return BracketGroupTeamRepositoryAdapter(session, mapper)


def get_match_repository(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> MatchRepositoryPort:
    mapper = MatchMapper()

    return MatchRepositoryAdapter(session, mapper)


def get_match_event_repository(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> MatchEventRepositoryPort:
    mapper = MatchEventMapper()

    return MatchEventRepositoryAdapter(session, mapper)


def get_modality_configuration_repository(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ModalityConfigurationRepositoryPort:
    mapper = ModalityConfigurationMapper()

    return ModalityConfigurationRepositoryAdapter(session, mapper)


def get_audit_log_repository(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> AuditLogRepositoryPort:
    mapper = AuditLogMapper()

    return AuditLogRepositoryAdapter(session, mapper)

def get_volleyball_modality_configuration_repository(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> VolleyballModalityConfigurationRepositoryPort:
    mapper = VolleyballModalityConfigurationMapper()

    return VolleyballModalityConfigurationRepositoryAdapter(session, mapper)


def get_match_set_repository(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> MatchSetRepositoryPort:
    mapper = MatchSetMapper()

    return MatchSetRepositoryAdapter(session, mapper)
