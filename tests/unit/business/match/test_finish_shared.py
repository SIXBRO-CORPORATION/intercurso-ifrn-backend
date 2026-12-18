from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from business.match._finish_shared import finalize_match
from domain.bracket.bracket_group_team import BracketGroupTeam
from domain.enums.match_category import MatchCategory
from tests.unit.business.match._helpers import make_in_progress_match


def volleyball_match(category):
    """Depois do último set o placar corrente volta a 0x0: o resultado são os sets."""
    match = make_in_progress_match()
    match.match_category = category
    match.team1_sets_won, match.team2_sets_won = 1, 3
    return match


async def finalize(match, standings_repository):
    matches = AsyncMock()
    matches.save.side_effect = lambda saved: saved
    return await finalize_match(
        match, match.monitor_id, matches, AsyncMock(), standings_repository, AsyncMock()
    )


@pytest.mark.unit
class TestFinalizeVolleyball:
    async def test_knockout_winner_comes_from_sets(self):
        match = volleyball_match(MatchCategory.KNOCKOUT)

        result = await finalize(match, AsyncMock())

        assert result.winner_id == match.team2_id

    async def test_group_standings_count_the_win_and_the_sets(self):
        match = volleyball_match(MatchCategory.GROUP)
        match.bracket_group_id = uuid4()
        rows = {
            team_id: BracketGroupTeam(team_id=team_id)
            for team_id in (match.team1_id, match.team2_id)
        }
        repository = AsyncMock()
        repository.find_by_bracket_group_and_team.side_effect = (
            lambda _, team_id: rows[team_id]
        )

        await finalize(match, repository)

        winner = rows[match.team2_id]
        assert (winner.points, winner.wins) == (3, 1)
        assert (winner.goals_for, winner.goals_against) == (3, 1)
