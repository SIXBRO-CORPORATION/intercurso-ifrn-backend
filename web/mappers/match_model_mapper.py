from datetime import datetime
from typing import Dict, List, Optional, Tuple
from uuid import UUID

from core.storage.file_storage_port import FileStoragePort
from domain.enums.event_type import EventType
from domain.match.match import Match
from domain.match.match_event import MatchEvent
from domain.match.match_set import MatchSet
from domain.modality.modality import Modality
from domain.modality.modality_configuration import ModalityConfiguration
from domain.modality.volleyball_modality_configuration import (
    VolleyballModalityConfiguration,
)
from domain.team.team import Team
from domain.team.team_member import TeamMember
from domain.user.user import User
from web.models.response.match.match_list_response import (
    MatchListItemResponse,
    MatchListResponse,
)
from web.models.response.match.match_management_response import (
    MatchCardSummaryResponse,
    MatchManagementResponse,
    MatchModalityConfigurationResponse,
    MatchPenaltyShootoutKickResponse,
    MatchPenaltyShootoutResponse,
    MatchPlayerResponse,
    MatchSetResponse,
    MatchTeamResponse,
    MatchTimelineEventResponse,
    MatchTopScorerResponse,
)


class MatchModelMapper:
    def __init__(self, file_storage: FileStoragePort):
        self.file_storage = file_storage

    def _resolve_photo_url(self, photo_object_key: Optional[str]) -> Optional[str]:
        if not photo_object_key:
            return None
        return self.file_storage.generate_presigned_url(photo_object_key)

    def to_list_response(
        self,
        matches: List[Match],
        teams: Dict[UUID, Team],
        group_names: Dict[UUID, str],
        bracket_modalities: Dict[UUID, Modality],
        total: int,
        page: int,
        size: int,
    ) -> MatchListResponse:
        def team(team_id, score, sets_won, penalty_score):
            found = teams.get(team_id)
            if found is None:
                return None
            return self._to_team_response(found, score or 0, sets_won, penalty_score)

        items = []
        for m in matches:
            modality = bracket_modalities.get(m.bracket_id)
            items.append(
                MatchListItemResponse(
                    match_id=m.id,
                    bracket_id=m.bracket_id,
                    modality_id=modality.id if modality else None,
                    modality_name=modality.name if modality else None,
                    group_name=group_names.get(m.bracket_group_id),
                    match_type=m.match_type.value,
                    match_category=m.match_category.value,
                    status=m.status.value,
                    scheduled_date=m.scheduled_date,
                    location=m.location,
                    team1=team(m.team1_id, m.team1_score, m.team1_sets_won, m.team1_penalty_score),
                    team2=team(m.team2_id, m.team2_score, m.team2_sets_won, m.team2_penalty_score),
                    winner_id=m.winner_id,
                    clock_seconds=m.clock_seconds or 0,
                    clock_running=bool(m.clock_running),
                    current_period=m.current_period or 1,
                )
            )
        return MatchListResponse(items=items, total=total, page=page, size=size)

    def _to_team_response(
        self,
        team: Optional[Team],
        score: int,
        sets_won: Optional[int] = None,
        penalty_score: Optional[int] = None,
    ) -> Optional[MatchTeamResponse]:
        if team is None:
            return None
        return MatchTeamResponse(
            team_id=team.id,
            name=team.name,
            photo=self._resolve_photo_url(team.photo),
            score=score,
            sets_won=sets_won,
            penalty_score=penalty_score,
        )

    def _to_players_response(
        self, players: List[Tuple[TeamMember, User]]
    ) -> List[MatchPlayerResponse]:
        return [
            MatchPlayerResponse(
                user_id=user.id,
                name=user.name,
                matricula=user.matricula,
                role=member.role.value if member.role else "",
            )
            for member, user in players
        ]

    def _to_modality_configuration_response(
        self,
        modality_configuration: Optional[ModalityConfiguration],
        volleyball_configuration: Optional[VolleyballModalityConfiguration] = None,
    ) -> Optional[MatchModalityConfigurationResponse]:
        if modality_configuration is None:
            return None

        return MatchModalityConfigurationResponse(
            num_periods=modality_configuration.num_periods,
            period_duration_minutes=modality_configuration.period_durations_minutes,
            score_type=(
                modality_configuration.score_type.value
                if modality_configuration.score_type
                else None
            ),
            tiebreak_mode=(
                modality_configuration.tiebreak_mode.value
                if modality_configuration.tiebreak_mode
                else None
            ),
            overtime_duration_minutes=modality_configuration.overtime_duration_minutes,
            points_per_set=(
                volleyball_configuration.points_per_set
                if volleyball_configuration
                else None
            ),
            final_set_points=(
                volleyball_configuration.final_set_points
                if volleyball_configuration
                else None
            ),
            sets_to_win=(
                volleyball_configuration.sets_to_win
                if volleyball_configuration
                else None
            ),
        )

    def _to_timeline_response(
        self, events: List[MatchEvent]
    ) -> List[MatchTimelineEventResponse]:
        return [
            MatchTimelineEventResponse(
                event_id=event.id,
                event_type=event.event_type.value if event.event_type else "",
                clock_seconds=event.clock_seconds,
                team_id=event.team_id,
                player_id=event.player_id,
                created_at=event.created_at,
                metadata=event.metadata_json,
            )
            for event in events
        ]

    def _chronological(self, events: List[MatchEvent]) -> List[MatchEvent]:
        return sorted(
            events,
            key=lambda event: (
                event.clock_seconds if event.clock_seconds is not None else 0,
                event.created_at or datetime.min,
            ),
        )

    def _to_top_scorers(
        self,
        events: List[MatchEvent],
        players_by_user_id: Dict[UUID, User],
    ) -> List[MatchTopScorerResponse]:
        goals_by_player: Dict[UUID, int] = {}
        team_by_player: Dict[UUID, Optional[UUID]] = {}

        for event in self._chronological(events):
            if event.event_type != EventType.GOAL or event.player_id is None:
                continue
            goals_by_player[event.player_id] = goals_by_player.get(event.player_id, 0) + 1
            team_by_player.setdefault(event.player_id, event.team_id)

        ordered_player_ids = sorted(
            goals_by_player.keys(), key=lambda player_id: goals_by_player[player_id], reverse=True
        )

        top_scorers: List[MatchTopScorerResponse] = []
        for player_id in ordered_player_ids:
            user = players_by_user_id.get(player_id)
            if user is None:
                continue
            top_scorers.append(
                MatchTopScorerResponse(
                    player_id=player_id,
                    name=user.name,
                    team_id=team_by_player.get(player_id),
                    goals=goals_by_player[player_id],
                )
            )
        return top_scorers

    def _to_card_summary(self, events: List[MatchEvent]) -> MatchCardSummaryResponse:
        yellow = sum(1 for event in events if event.event_type == EventType.CARD_YELLOW)
        red = sum(1 for event in events if event.event_type == EventType.CARD_RED)
        return MatchCardSummaryResponse(yellow=yellow, red=red)

    def _to_penalty_shootout(
        self,
        events: List[MatchEvent],
        team1_id: Optional[UUID],
        team2_id: Optional[UUID],
    ) -> Optional[MatchPenaltyShootoutResponse]:
        kick_types = (EventType.PENALTY_GOAL, EventType.PENALTY_MISS)
        kicks = [event for event in self._chronological(events) if event.event_type in kick_types]
        if not kicks:
            return None

        team1_kicks: List[MatchPenaltyShootoutKickResponse] = []
        team2_kicks: List[MatchPenaltyShootoutKickResponse] = []
        for event in kicks:
            result = "GOAL" if event.event_type == EventType.PENALTY_GOAL else "MISS"
            kick = MatchPenaltyShootoutKickResponse(player_id=event.player_id, result=result)
            if event.team_id == team1_id:
                team1_kicks.append(kick)
            elif event.team_id == team2_id:
                team2_kicks.append(kick)

        return MatchPenaltyShootoutResponse(team1=team1_kicks, team2=team2_kicks)

    def _to_sets_response(
        self, match_sets: List[MatchSet]
    ) -> List[MatchSetResponse]:
        return [
            MatchSetResponse(
                set_number=match_set.set_number,
                team1_points=match_set.team1_points,
                team2_points=match_set.team2_points,
                winner_team_id=match_set.winner_team_id,
            )
            for match_set in match_sets
        ]

    def to_management_response(
        self,
        match: Match,
        team1: Optional[Team],
        team2: Optional[Team],
        team1_players: List[Tuple[TeamMember, User]],
        team2_players: List[Tuple[TeamMember, User]],
        modality: Optional[Modality],
        modality_configuration: Optional[ModalityConfiguration],
        timeline_events: List[MatchEvent],
        volleyball_configuration: Optional[VolleyballModalityConfiguration] = None,
        match_sets: Optional[List[MatchSet]] = None,
        match_point_reached: Optional[bool] = None,
        reactivated_player_id: Optional[UUID] = None,
        correction_alert: Optional[dict] = None,
    ) -> MatchManagementResponse:
        match_sets = match_sets or []

        players_by_user_id: Dict[UUID, User] = {
            user.id: user for _, user in [*team1_players, *team2_players]
        }

        return MatchManagementResponse(
            match_id=match.id,
            bracket_id=match.bracket_id,
            modality_id=modality.id if modality else None,
            modality_name=modality.name if modality else None,
            match_type=match.match_type.value,
            match_category=match.match_category.value,
            status=match.status.value,
            scheduled_date=match.scheduled_date,
            location=match.location,
            started_at=match.started_at,
            finished_at=match.finished_at,
            monitor_id=match.monitor_id,
            winner_id=match.winner_id,
            penalty_result=match.penality_result or None,
            team1=self._to_team_response(
                team1, match.team1_score, match.team1_sets_won, match.team1_penalty_score
            ),
            team2=self._to_team_response(
                team2, match.team2_score, match.team2_sets_won, match.team2_penalty_score
            ),
            team1_players=self._to_players_response(team1_players),
            team2_players=self._to_players_response(team2_players),
            clock_seconds=match.clock_seconds,
            clock_running=match.clock_running,
            current_period=match.current_period,
            penalty_shootout_active=bool(match.penalty_shootout_active),
            modality_configuration=self._to_modality_configuration_response(
                modality_configuration, volleyball_configuration
            ),
            timeline=self._to_timeline_response(timeline_events),
            top_scorers=self._to_top_scorers(timeline_events, players_by_user_id),
            card_summary=self._to_card_summary(timeline_events),
            penalty_shootout=self._to_penalty_shootout(
                timeline_events, match.team1_id, match.team2_id
            ),
            sets=self._to_sets_response(match_sets),
            metadata=match.metadata_json,
            match_point_reached=match_point_reached,
            reactivated_player_id=reactivated_player_id,
            correction_alert=correction_alert,
        )
