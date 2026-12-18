from uuid import UUID

from core.business.messaging.remove_follow_port import RemoveFollowPort
from core.context import Context
from core.persistence.messaging.follow_repository_port import FollowRepositoryPort
from domain.enums.follow_target import FollowTarget


class RemoveFollowAdapter(RemoveFollowPort):
    def __init__(self, follow_repository: FollowRepositoryPort):
        self.follow_repository = follow_repository

    async def execute(self, context: Context) -> bool:
        await self.follow_repository.delete(
            context.get_property("user_id", UUID),
            context.get_property("target_type", FollowTarget),
            context.get_property("target_id", UUID),
        )
        return True
