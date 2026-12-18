from dataclasses import dataclass
from uuid import UUID

from domain.abstract_domain import AbstractDomain
from domain.enums.follow_target import FollowTarget


@dataclass
class Follow(AbstractDomain):
    user_id: UUID = None
    target_type: FollowTarget = None
    target_id: UUID = None
    notify_start: bool = True
    notify_score: bool = True
    notify_result: bool = True
