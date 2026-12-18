from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from domain.abstract_domain import AbstractDomain
from domain.enums.match_category import MatchCategory
from domain.enums.match_status import MatchStatus
from domain.enums.match_type import MatchType


@dataclass
class Match(AbstractDomain):

    bracket_id: UUID = None
    bracket_group_id: UUID = None
    team1_id: UUID = None
    team2_id: UUID = None
    monitor_id: UUID = None
    match_type: MatchType = None
    match_category: MatchCategory = None
    status: MatchStatus = None
    scheduled_date: datetime = None
    location: str = None
    started_at: datetime = None
    finished_at: datetime = None
    team1_score: int = None
    team2_score: int = None
    penality_result: dict = field(default_factory=dict)
    winner_id: UUID = None
    next_match_id: UUID = None
    clock_seconds: int = None
    clock_running: bool = None
    current_period: int = None
    is_bye: bool = None
    metadata_json: dict = field(default_factory=dict)
    team1_sets_won: int = None
    team2_sets_won: int = None
    penalty_shootout_active: bool = False
    team1_penalty_score: int = None
    team2_penalty_score: int = None

    def result_score(self) -> tuple:
        """Placar que decide a partida: sets no vôlei (team_score é o set em andamento)."""
        if self.team1_sets_won is not None:
            return self.team1_sets_won, self.team2_sets_won or 0
        return self.team1_score or 0, self.team2_score or 0

    def current_clock_seconds(self, now: datetime = None) -> int:
        base = self.clock_seconds or 0
        if self.clock_running and self.modified_at:
            reference = now or datetime.now()
            elapsed = (reference - self.modified_at).total_seconds()
            if elapsed > 0:
                return base + int(elapsed)
        return base

    def sync_clock(self, now: datetime = None) -> None:
        self.clock_seconds = self.current_clock_seconds(now)
