from dataclasses import dataclass
from uuid import UUID

from domain.abstract_domain import AbstractDomain


@dataclass
class NotificationPreference(AbstractDomain):
    user_id: UUID = None
    quiet_during_class: bool = False
    team_updates: bool = True
