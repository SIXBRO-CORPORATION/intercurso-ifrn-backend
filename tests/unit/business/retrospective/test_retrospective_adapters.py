from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from business.retrospective.get_campus_retrospective_adapter import GetCampusRetrospectiveAdapter
from business.retrospective.get_team_retrospective_adapter import GetTeamRetrospectiveAdapter
from business.retrospective.record_match_views_adapter import RecordMatchViewsAdapter
from business.retrospective.season_loader import SeasonLoader
from core.context import Context
from domain.enums.match_status import MatchStatus
from domain.exceptions.business_exception import BusinessException
from domain.match.match import Match


def context(**properties):
    ctx = Context()
    for key, value in properties.items():
        ctx.put_property(key, value)
    return ctx


def empty_loader():
    loader = SeasonLoader(*(AsyncMock() for _ in range(9)))
    loader.seasons.find_by_status.return_value = []
    return loader


@pytest.mark.unit
class TestRetrospectiveAdapters:
    async def test_there_is_nothing_before_a_season_ends(self):
        assert await GetCampusRetrospectiveAdapter(empty_loader()).execute(context()) is None

    async def test_only_members_read_the_team_story(self):
        with pytest.raises(BusinessException):
            await GetTeamRetrospectiveAdapter(empty_loader()).execute(context(user_id=uuid4(), team_id=uuid4()))

    async def test_records_only_matches_that_are_live(self):
        live = Match(id=uuid4(), status=MatchStatus.IN_PROGRESS)
        later = Match(id=uuid4(), status=MatchStatus.SCHEDULED)
        over = Match(id=uuid4(), status=MatchStatus.FINISHED)
        matches, views = AsyncMock(), AsyncMock()
        matches.get.side_effect = lambda match_id: {live.id: live, later.id: later, over.id: over}.get(match_id)
        user_id = uuid4()

        await RecordMatchViewsAdapter(matches, views).execute(
            context(user_id=user_id, match_ids=[live.id, later.id, over.id, uuid4(), live.id])
        )

        views.add.assert_awaited_once_with(user_id, [live.id])
