from dataclasses import dataclass
from typing import Any

from domain.abstract_domain import AbstractDomain
from uuid import UUID

from domain.enums.score_type import ScoreType
from domain.enums.tiebreak_mode import TiebreakMode


@dataclass
class ModalityConfiguration(AbstractDomain):
    modality_id: UUID = None
    num_periods: int = None
    period_durations_minutes: int = None
    score_type: ScoreType = None
    tiebreak_mode: TiebreakMode = None
    overtime_duration_minutes: int = None
    metadata: Any = None
