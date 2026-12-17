from typing import Dict, List
from uuid import UUID

from core.business.team.list_teams_port import ListTeamsPort
from core.context import Context
from core.persistence.modality.modality_repository_port import ModalityRepositoryPort
from core.persistence.team.team_member_repository_port import TeamMemberRepositoryPort
from core.persistence.team.team_repository_port import TeamRepositoryPort
from core.persistence.user.user_repository_port import UserRepositoryPort
from domain.enums.team_status import TeamStatus
from domain.enums.user_role import UserRole
from domain.exceptions.business_exception import BusinessException
from domain.team.team import Team


class ListTeamsAdapter(ListTeamsPort):
    def __init__(
        self,
        team_repository: TeamRepositoryPort,
        team_member_repository: TeamMemberRepositoryPort,
        user_repository: UserRepositoryPort,
        modality_repository: ModalityRepositoryPort,
    ):
        self.team_repository = team_repository
        self.team_member_repository = team_member_repository
        self.user_repository = user_repository
        self.modality_repository = modality_repository

    async def execute(self, context: Context) -> List[Team]:
        requesting_user_id = context.get_property("requesting_user_id", UUID)
        if requesting_user_id is None:
            raise BusinessException("Usuário é obrigatório")

        requesting_role = context.get_property("requesting_user_role", UserRole)
        only_mine = context.get_property("mine", bool) is True
        is_monitor_operation = (
            requesting_role in (UserRole.MONITOR, UserRole.ADMIN) and not only_mine
        )

        status_filter = context.get_property("status", TeamStatus)
        season_id_filter = context.get_property("season_id", UUID)
        modality_id_filter = context.get_property("modality_id", UUID)

        if is_monitor_operation:
            teams = await self._find_teams_for_monitor(status_filter, season_id_filter)
        else:
            teams = await self.team_repository.find_teams_by_user_id_with_filters(
                requesting_user_id, season_id_filter, status_filter
            )
            if season_id_filter is not None:
                teams = [t for t in teams if t.season_id == season_id_filter]
            if status_filter is not None:
                teams = [t for t in teams if t.status == status_filter]

        if modality_id_filter is not None:
            teams = [t for t in teams if t.modality_id == modality_id_filter]

        team_extra_info = await self._build_extra_info_by_team(teams)

        context.put_property("team_extra_info", team_extra_info)

        return teams

    async def _find_teams_for_monitor(
        self, status_filter, season_id_filter
    ) -> List[Team]:
        if status_filter == TeamStatus.DRAFT:
            return []

        if status_filter is not None and season_id_filter is not None:
            teams = await self.team_repository.find_by_status_and_season_id(
                status_filter, season_id_filter
            )
        elif status_filter is not None:
            teams = await self.team_repository.find_teams_by_status(status_filter)
        elif season_id_filter is not None:
            teams = await self.team_repository.find_by_season_id(season_id_filter)
        else:
            teams = await self.team_repository.find_all()

        return [t for t in teams if t.status != TeamStatus.DRAFT]

    async def _build_extra_info_by_team(self, teams: List[Team]) -> Dict[UUID, dict]:
        if not teams:
            return {}

        team_ids = [team.id for team in teams]
        modality_ids = list({team.modality_id for team in teams if team.modality_id})
        owner_ids = list({team.owner_id for team in teams if team.owner_id})

        modalities = await self.modality_repository.find_by_ids(modality_ids)
        owners = await self.user_repository.find_by_ids(owner_ids)
        members_count_by_team = await self.team_member_repository.count_by_teams(
            team_ids
        )
        pending_by_team = (
            await self.team_member_repository.count_pending_donations_by_teams(
                team_ids
            )
        )

        modality_names = {modality.id: modality.name for modality in modalities}
        owner_names = {owner.id: owner.name for owner in owners}

        modality_max_members = {
            modality.id: modality.max_members for modality in modalities
        }

        extra_info: Dict[UUID, dict] = {}
        for team in teams:
            members_count = members_count_by_team.get(team.id, 0)
            pending_donations = pending_by_team.get(team.id, 0)
            extra_info[team.id] = {
                "modality_name": modality_names.get(team.modality_id),
                "owner_name": owner_names.get(team.owner_id) if team.owner_id else None,
                "max_members": modality_max_members.get(team.modality_id),
                "members_count": members_count,
                "donations_confirmed": members_count - pending_donations,
                "donations_total": members_count,
            }
        return extra_info
