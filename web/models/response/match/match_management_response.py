from datetime import datetime
from typing import Any, List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class MatchTeamResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    team_id: UUID = Field()
    name: str = Field()
    photo: Optional[str] = Field(default=None, description="Logo do time")
    score: int = Field(description="Placar atual do time (no vôlei, placar do set em andamento)")
    sets_won: Optional[int] = Field(
        default=None,
        description="Sets vencidos na partida (apenas modalidades com score_type SETS)",
    )
    penalty_score: Optional[int] = Field(
        default=None,
        description=(
            "Pênaltis convertidos na disputa de desempate (UC015, Fluxo "
            "Alternativo 1). Não soma ao placar oficial (score)."
        ),
    )


class MatchSetResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    set_number: int = Field()
    team1_points: int = Field()
    team2_points: int = Field()
    winner_team_id: UUID = Field()


class MatchPlayerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: UUID = Field()
    name: str = Field()
    matricula: str = Field()
    role: str = Field()


class MatchModalityConfigurationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    num_periods: Optional[int] = Field(default=None)
    period_duration_minutes: Optional[int] = Field(default=None)
    score_type: Optional[str] = Field(default=None)
    tiebreak_mode: Optional[str] = Field(
        default=None, description="Desempate no mata-mata: PENALTIES, OVERTIME ou NONE"
    )
    overtime_duration_minutes: Optional[int] = Field(
        default=None, description="Duração de cada prorrogação (apenas OVERTIME)"
    )
    points_per_set: Optional[int] = Field(
        default=None, description="Vôlei (ADR002): pontos necessários para vencer um set normal"
    )
    final_set_points: Optional[int] = Field(
        default=None, description="Vôlei (ADR002): pontos necessários para vencer o set decisivo"
    )
    sets_to_win: Optional[int] = Field(
        default=None, description="Vôlei (ADR002): sets necessários para vencer a partida"
    )


class MatchTopScorerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    player_id: UUID = Field()
    name: str = Field()
    team_id: Optional[UUID] = Field(default=None)
    goals: int = Field(
        description="Quantidade de eventos GOAL do jogador nesta partida"
    )


class MatchCardSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    yellow: int = Field(default=0, description="Total de eventos CARD_YELLOW na partida")
    red: int = Field(default=0, description="Total de eventos CARD_RED na partida")


class MatchPenaltyShootoutKickResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    player_id: Optional[UUID] = Field(default=None)
    result: str = Field(description='"GOAL" ou "MISS"')


class MatchPenaltyShootoutResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    team1: List[MatchPenaltyShootoutKickResponse] = Field(default_factory=list)
    team2: List[MatchPenaltyShootoutKickResponse] = Field(default_factory=list)


class MatchTimelineEventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    event_id: UUID = Field()
    event_type: str = Field()
    clock_seconds: int = Field()
    team_id: Optional[UUID] = Field(default=None)
    player_id: Optional[UUID] = Field(default=None)
    created_at: Optional[datetime] = Field(default=None)
    metadata: Optional[Any] = Field(
        default=None,
        description=(
            "Dados adicionais do evento (ex: cartões anteriores em CARD_YELLOW, "
            "motivo da EXPULSION, placar do set em SET_END)"
        ),
    )


class MatchManagementResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    match_id: UUID = Field()
    bracket_id: UUID = Field()
    modality_id: Optional[UUID] = Field(default=None)
    modality_name: Optional[str] = Field(default=None)
    match_type: str = Field()
    match_category: str = Field()
    status: str = Field()
    scheduled_date: Optional[datetime] = Field(default=None)
    location: Optional[str] = Field(default=None, description="Local da partida (quadra, ginásio)")
    started_at: Optional[datetime] = Field(default=None)
    finished_at: Optional[datetime] = Field(default=None)
    monitor_id: Optional[UUID] = Field(default=None)
    winner_id: Optional[UUID] = Field(
        default=None,
        description=(
            "Time vencedor (UC015). NULL enquanto a partida está em andamento, "
            "ou em caso de empate em partida de fase de grupos."
        ),
    )
    penalty_result: Optional[Any] = Field(
        default=None,
        description=(
            "Resultado da disputa de pênaltis (UC015, Fluxo Alternativo 1): "
            '{"team1_penalties": 5, "team2_penalties": 4, "winner_id": "..."}. '
            "O placar oficial (team1.score/team2.score) NÃO é alterado pelos pênaltis."
        ),
    )

    team1: Optional[MatchTeamResponse] = Field(
        default=None, description="Nulo enquanto o time não está definido (A definir)"
    )
    team2: Optional[MatchTeamResponse] = Field(
        default=None, description="Nulo enquanto o time não está definido (A definir)"
    )
    team1_players: List[MatchPlayerResponse] = Field(default_factory=list)
    team2_players: List[MatchPlayerResponse] = Field(default_factory=list)

    clock_seconds: int = Field()
    clock_running: bool = Field()
    current_period: int = Field()

    penalty_shootout_active: bool = Field(
        default=False,
        description=(
            "UC015, Fluxo Alternativo 1: True enquanto a interface simplificada "
            "de cobrança-a-cobrança de pênaltis está aberta para esta partida."
        ),
    )

    modality_configuration: Optional[MatchModalityConfigurationResponse] = Field(
        default=None
    )

    timeline: List[MatchTimelineEventResponse] = Field(default_factory=list)

    top_scorers: List[MatchTopScorerResponse] = Field(
        default_factory=list,
        description=(
            "Artilheiros da partida (eventos GOAL agrupados por jogador), "
            "ordenados por gols decrescente e, em caso de empate, pela "
            "ordem do primeiro gol marcado na partida. Calculado no "
            "backend para que o front (A2/M7) não precise reimplementar "
            "essa regra a partir do `timeline`."
        ),
    )
    card_summary: MatchCardSummaryResponse = Field(
        default_factory=MatchCardSummaryResponse,
        description=(
            "Contagem de cartões amarelos/vermelhos aplicados na partida "
            "(cada evento CARD_YELLOW/CARD_RED do `timeline` conta uma "
            "vez, inclusive o CARD_YELLOW gerado pelo segundo amarelo)."
        ),
    )
    penalty_shootout: Optional[MatchPenaltyShootoutResponse] = Field(
        default=None,
        description=(
            "Sequência de cobranças da disputa de pênaltis, por time, na "
            "ordem em que ocorreram (PENALTY_GOAL/PENALTY_MISS do "
            "`timeline` já agrupados por time). Nulo quando a partida não "
            "teve disputa de pênaltis."
        ),
    )

    sets: List[MatchSetResponse] = Field(
        default_factory=list,
        description="Histórico de sets já disputados (vôlei, ADR002); vazio para outras modalidades",
    )

    metadata: Optional[Any] = Field(
        default=None,
        description=(
            "Metadados livres da partida (uso genérico/futuro). Os dados de "
            "sets do vôlei NÃO ficam mais aqui: veja team1.sets_won/"
            "team2.sets_won e o campo `sets` (ADR002)."
        ),
    )
    match_point_reached: Optional[bool] = Field(
        default=None,
        description=(
            "Preenchido apenas na resposta de "
            "fim de set, indica se algum time já atingiu os sets necessários "
            "para vencer a partida (sugestão para UC015)"
        ),
    )
    reactivated_player_id: Optional[UUID] = Field(
        default=None,
        description=(
            "UC017, RN20-23: preenchido quando a correção reverteu uma "
            "expulsão (deletar EXPULSION, 2º CARD_YELLOW ou CARD_RED direto) "
            "— o jogador voltou a ficar ativo e pode marcar pontos novamente."
        ),
    )
    correction_alert: Optional[Any] = Field(
        default=None,
        description=(
            "UC017, RN29-35 e Fluxo Alternativo 7: preenchido apenas quando "
            "uma correção muda o placar de uma partida já FINISHED. "
            "winner_id NÃO é alterado automaticamente — o monitor deve "
            "verificar o chaveamento manualmente (UC012)."
        ),
    )
