from uuid import uuid4

import pytest

from domain.enums.match_category import MatchCategory
from domain.enums.match_status import MatchStatus
from domain.enums.match_type import MatchType
from domain.match.match import Match
from web.mappers.bracket_model_mapper import BracketModelMapper


def make_match(status, **fields):
    return Match(
        id=uuid4(),
        bracket_id=uuid4(),
        team1_id=uuid4(),
        team2_id=uuid4(),
        status=status,
        match_type=MatchType.FINAL,
        match_category=MatchCategory.KNOCKOUT,
        **fields,
    )


def to_response(match):
    return BracketModelMapper().to_bracket_match_response(match, {}, {})


@pytest.mark.unit
class TestBracketMatchResult:
    def test_finished_match_carries_score_penalties_winner_and_next(self):
        winner, next_id = uuid4(), uuid4()
        response = to_response(
            make_match(
                MatchStatus.FINISHED,
                team1_score=2,
                team2_score=2,
                team1_penalty_score=4,
                team2_penalty_score=3,
                winner_id=winner,
                next_match_id=next_id,
            )
        )

        assert (response.team1_score, response.team2_score) == (2, 2)
        assert (response.team1_penalty_score, response.team2_penalty_score) == (4, 3)
        assert response.winner_id == winner
        assert response.next_match_id == next_id

    def test_volleyball_score_is_sets_won(self):
        response = to_response(
            make_match(
                MatchStatus.FINISHED,
                team1_score=0,
                team2_score=0,
                team1_sets_won=3,
                team2_sets_won=1,
            )
        )

        assert (response.team1_score, response.team2_score) == (3, 1)

    def test_scheduled_match_has_no_score(self):
        response = to_response(make_match(MatchStatus.SCHEDULED, team1_score=0, team2_score=0))

        assert response.team1_score is None and response.team2_score is None
