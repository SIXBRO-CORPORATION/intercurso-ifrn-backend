from business.retrospective.season_stats import SeasonData
from core.persistence.bracket.bracket_repository_port import BracketRepositoryPort
from core.persistence.match.match_event_repository_port import MatchEventRepositoryPort
from core.persistence.match.match_repository_port import MatchRepositoryPort
from core.persistence.match.match_view_repository_port import MatchViewRepositoryPort
from core.persistence.modality.modality_repository_port import ModalityRepositoryPort
from core.persistence.season.season_repository_port import SeasonRepositoryPort
from core.persistence.team.team_member_repository_port import TeamMemberRepositoryPort
from core.persistence.team.team_repository_port import TeamRepositoryPort
from core.persistence.user.user_repository_port import UserRepositoryPort
from domain.enums.season_status import SeasonStatus
from domain.enums.team_status import TeamStatus


class SeasonLoader:
    """Monta os dados das temporadas encerradas.

    shortcut: recalcula a cada pedido, uma consulta por partida e por equipe; guardar o
    resultado quando o encerramento tiver muito acesso.
    """

    def __init__(
        self,
        season_repository: SeasonRepositoryPort,
        bracket_repository: BracketRepositoryPort,
        match_repository: MatchRepositoryPort,
        match_event_repository: MatchEventRepositoryPort,
        match_view_repository: MatchViewRepositoryPort,
        team_repository: TeamRepositoryPort,
        team_member_repository: TeamMemberRepositoryPort,
        user_repository: UserRepositoryPort,
        modality_repository: ModalityRepositoryPort,
    ):
        self.seasons = season_repository
        self.brackets = bracket_repository
        self.matches = match_repository
        self.events = match_event_repository
        self.views = match_view_repository
        self.teams = team_repository
        self.members = team_member_repository
        self.users = user_repository
        self.modalities = modality_repository

    async def finished_seasons(self) -> list:
        """Da mais antiga para a mais recente."""
        seasons = await self.seasons.find_by_status(SeasonStatus.FINISHED)
        return sorted(seasons, key=lambda s: (s.year or 0, s.name or ""))

    async def latest(self) -> SeasonData | None:
        seasons = await self.finished_seasons()
        return await self.load(seasons[-1]) if seasons else None

    async def load(self, season) -> SeasonData:
        teams = await self.teams.find_by_status_and_season_id(TeamStatus.APPROVED, season.id)
        brackets = await self.brackets.find_by_season(season.id)
        matches = await self.matches.find_by_brackets([b.id for b in brackets]) if brackets else []
        members = {t.id: await self.members.find_members_by_team_id(t.id) for t in teams}
        views = await self.views.find_by_matches([m.id for m in matches])
        user_ids = {m.user_id for group in members.values() for m in group} | {user for user, _ in views}
        users = await self.users.find_by_ids(list(user_ids)) if user_ids else []
        modalities = await self.modalities.find_by_ids(list({t.modality_id for t in teams})) if teams else []
        return SeasonData(
            season=season,
            modalities={m.id: m for m in modalities},
            teams={t.id: t for t in teams},
            members=members,
            users={u.id: u for u in users},
            matches=matches,
            events={m.id: await self.events.find_active_by_match(m.id) for m in matches},
            views=views,
        )
