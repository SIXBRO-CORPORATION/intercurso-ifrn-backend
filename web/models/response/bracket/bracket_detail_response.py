from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from web.models.response.bracket.bracket_match_response import BracketMatchResponse
from web.models.response.bracket.bracket_summary_response import BracketSummaryResponse


class BracketGroupTeamResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    team_id: UUID = Field()
    team_name: Optional[str] = Field(default=None)
    points: int = Field(default=0)
    wins: int = Field(default=0)
    draws: int = Field(default=0)
    losses: int = Field(default=0)
    goals_for: int = Field(default=0)
    goals_against: int = Field(default=0)
    goals_difference: int = Field(default=0)
    best_position: Optional[int] = Field(
        default=None, description="Melhor posição que a equipe ainda pode alcançar"
    )
    worst_position: Optional[int] = Field(
        default=None, description="Pior posição que a equipe ainda pode alcançar"
    )
    tiebreak_criterion: Optional[str] = Field(
        default=None,
        description=(
            "Critério do Art. 28 que põe a equipe à frente da seguinte, quando "
            "as duas têm os mesmos pontos"
        ),
    )


class BracketGroupResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    group_id: UUID = Field()
    name: str = Field()
    display_order: Optional[int] = Field(default=None)
    teams: List[BracketGroupTeamResponse] = Field(default_factory=list)


class BracketDetailResponse(BracketSummaryResponse):

    configuration: Dict[str, Any] = Field(default_factory=dict)
    classified_per_group: Optional[int] = Field(
        default=None,
        description=(
            "Número de times classificados por grupo para o mata-mata. "
            "Campo tipado equivalente a configuration['classified_per_group'] "
            "(ver docs/qa/a03-chaves.md, Fase 2, achado #2)."
        ),
    )
    groups: List[BracketGroupResponse] = Field(default_factory=list)
    matches: List[BracketMatchResponse] = Field(default_factory=list)
