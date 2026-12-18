from uuid import UUID

from core.business.messaging.save_follow_port import SaveFollowPort
from core.context import Context
from core.persistence.match.match_repository_port import MatchRepositoryPort
from core.persistence.messaging.follow_repository_port import FollowRepositoryPort
from core.persistence.team.team_repository_port import TeamRepositoryPort
from domain.enums.follow_target import FollowTarget
from domain.exceptions.business_exception import BusinessException
from domain.messaging.follow import Follow


class SaveFollowAdapter(SaveFollowPort):
    def __init__(
        self,
        follow_repository: FollowRepositoryPort,
        match_repository: MatchRepositoryPort,
        team_repository: TeamRepositoryPort,
    ):
        self.follow_repository = follow_repository
        self.match_repository = match_repository
        self.team_repository = team_repository

    async def execute(self, context: Context) -> Follow:
        user_id = context.get_property("user_id", UUID)
        target_type = context.get_property("target_type", FollowTarget)
        target_id = context.get_property("target_id", UUID)

        follow = await self.follow_repository.find(user_id, target_type, target_id)
        if follow is None:
            repository = self.match_repository if target_type == FollowTarget.MATCH else self.team_repository
            if await repository.get(target_id) is None:
                raise BusinessException("Jogo ou equipe não encontrado")
            follow = Follow(user_id=user_id, target_type=target_type, target_id=target_id)

        follow.notify_start = context.get_property("notify_start", bool)
        follow.notify_score = context.get_property("notify_score", bool)
        follow.notify_result = context.get_property("notify_result", bool)
        return await self.follow_repository.save(follow)
