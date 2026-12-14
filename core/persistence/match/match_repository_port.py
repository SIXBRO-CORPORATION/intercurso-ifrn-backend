from abc import abstractmethod
from datetime import datetime
from typing import List, Optional, Tuple
from uuid import UUID

from core.persistence.commons.base_repository_port import BaseRepositoryPort
from domain.enums.match_status import MatchStatus
from domain.enums.match_type import MatchType
from domain.match.match import Match


class MatchRepositoryPort(BaseRepositoryPort[Match]):
    @abstractmethod
    async def find_by_bracket(self, bracket_id: UUID) -> List[Match]:
        pass

    @abstractmethod
    async def find_by_brackets(self, bracket_ids: List[UUID]) -> List[Match]:
        pass

    @abstractmethod
    async def find_by_team(self, team_id: UUID) -> List[Match]:
        pass

    @abstractmethod
    async def find_next_match_by_team(self, team_id: UUID) -> Optional[Match]:
        pass

    @abstractmethod
    async def find_by_status(self, status: MatchStatus) -> List[Match]:
        pass

    @abstractmethod
    async def find_in_progress_matches(self) -> List[Match]:
        pass

    @abstractmethod
    async def find_in_progress_by_monitor(self, monitor_id: UUID) -> Optional[Match]:
        pass

    @abstractmethod
    async def find_scheduled_by_date(
        self, start_date: datetime, end_date: datetime
    ) -> List[Match]:
        pass

    @abstractmethod
    async def find_by_bracket_group(self, bracket_group_id: UUID) -> List[Match]:
        pass

    @abstractmethod
    async def exists_non_scheduled_by_bracket(self, bracket_id: UUID) -> bool:
        pass

    @abstractmethod
    async def delete_by_bracket(self, bracket_id: UUID) -> int:
        pass

    @abstractmethod
    async def delete(self, match_id: UUID) -> int:
        pass

    @abstractmethod
    async def find_tbd_matches_by_bracket(self, bracket_id: UUID) -> List[Match]:
        pass

    @abstractmethod
    async def lock_for_update(self, match_id: UUID) -> Optional[Match]:
        pass

    @abstractmethod
    async def find_by_bracket_and_type(
        self, bracket_id: UUID, match_type: MatchType
    ) -> Optional[Match]:
        pass

    @abstractmethod
    async def find_unfinished_by_season(self, season_id: UUID) -> List[Match]:
        pass

    @abstractmethod
    async def search_by_season(
        self,
        season_id: UUID,
        modality_id: Optional[UUID],
        status: Optional[MatchStatus],
        date_from: Optional[datetime],
        date_to: Optional[datetime],
        offset: int,
        limit: int,
        match_type: Optional[MatchType] = None,
    ) -> Tuple[List[Match], int]:
        pass

    @abstractmethod
    async def insert_all(self, models: List[Match]) -> List[Match]:
        pass
