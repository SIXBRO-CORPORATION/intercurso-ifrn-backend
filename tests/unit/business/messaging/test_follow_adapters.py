from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from business.messaging.list_activity_adapter import ListActivityAdapter
from business.messaging.save_follow_adapter import SaveFollowAdapter
from business.messaging.send_test_push_adapter import SendTestPushAdapter
from core.context import Context
from domain.enums.device_platform import DevicePlatform
from domain.enums.follow_target import FollowTarget
from domain.enums.match_status import MatchStatus
from domain.exceptions.business_exception import BusinessException
from domain.match.match import Match
from domain.messaging.device_token import DeviceToken
from domain.messaging.follow import Follow
from domain.messaging.push_send_result import PushSendResult
from domain.team.team import Team
from domain.team.team_member import TeamMember


def context(**properties):
    ctx = Context()
    for key, value in properties.items():
        ctx.put_property(key, value)
    return ctx


def follow_context(user_id, target_id, **flags):
    values = {"notify_start": True, "notify_score": True, "notify_result": True, **flags}
    return context(user_id=user_id, target_type=FollowTarget.MATCH, target_id=target_id, **values)


@pytest.mark.unit
class TestSaveFollow:
    async def test_rejects_unknown_target(self):
        follows, matches = AsyncMock(), AsyncMock()
        follows.find.return_value = None
        matches.get.return_value = None
        adapter = SaveFollowAdapter(follows, matches, AsyncMock())

        with pytest.raises(BusinessException):
            await adapter.execute(follow_context(uuid4(), uuid4()))

    async def test_updates_the_existing_follow_instead_of_duplicating(self):
        user_id, target_id = uuid4(), uuid4()
        existing = Follow(id=uuid4(), user_id=user_id, target_type=FollowTarget.MATCH, target_id=target_id)
        follows = AsyncMock()
        follows.find.return_value = existing
        follows.save.side_effect = lambda follow: follow
        adapter = SaveFollowAdapter(follows, AsyncMock(), AsyncMock())

        saved = await adapter.execute(follow_context(user_id, target_id, notify_score=False))

        assert saved.id == existing.id
        assert saved.notify_score is False


@pytest.mark.unit
class TestSendTestPush:
    async def test_needs_a_browser_registered(self):
        tokens = AsyncMock()
        tokens.find_active_by_user.return_value = [
            DeviceToken(token="celular", platform=DevicePlatform.ANDROID)
        ]
        adapter = SendTestPushAdapter(tokens, AsyncMock())

        with pytest.raises(BusinessException):
            await adapter.execute(context(user_id=uuid4()))

    async def test_sends_only_to_browsers(self):
        tokens, sender = AsyncMock(), AsyncMock()
        tokens.find_active_by_user.return_value = [
            DeviceToken(token="celular", platform=DevicePlatform.ANDROID),
            DeviceToken(token="navegador", platform=DevicePlatform.WEB),
        ]
        sender.send.return_value = PushSendResult(success_count=1)
        adapter = SendTestPushAdapter(tokens, sender)

        await adapter.execute(context(user_id=uuid4()))

        assert sender.send.await_args.args[0] == ["navegador"]

    async def test_does_not_confirm_a_test_that_was_not_delivered(self):
        tokens, sender = AsyncMock(), AsyncMock()
        tokens.find_active_by_user.return_value = [
            DeviceToken(token="vencido", platform=DevicePlatform.WEB)
        ]
        sender.send.return_value = PushSendResult(failure_count=1)
        adapter = SendTestPushAdapter(tokens, sender)

        with pytest.raises(BusinessException):
            await adapter.execute(context(user_id=uuid4()))


@pytest.mark.unit
class TestListActivity:
    async def test_lists_followed_and_own_team_events_newest_first(self):
        user_id, now = uuid4(), datetime.now()
        team = Team(id=uuid4(), name="Química", approved_at=now - timedelta(days=1))
        rival = Team(id=uuid4(), name="Geologia")
        live = Match(
            id=uuid4(), team1_id=team.id, team2_id=rival.id, status=MatchStatus.IN_PROGRESS,
            started_at=now, team1_score=14, team2_score=11,
        )
        old = Match(
            id=uuid4(), team1_id=team.id, team2_id=rival.id, status=MatchStatus.FINISHED,
            finished_at=now - timedelta(days=30), team1_score=1, team2_score=0,
        )

        follows, matches, teams, members, users = (AsyncMock() for _ in range(5))
        follows.list_by_user.return_value = []
        teams.find_teams_by_user_id.return_value = [team]
        teams.find_by_ids.return_value = [team, rival]
        matches.find_by_team.return_value = [live, old]
        members.find_members_by_team_id.return_value = [
            TeamMember(user_id=user_id, joined_at=now)
        ]
        adapter = ListActivityAdapter(follows, matches, teams, members, users)

        items = await adapter.execute(context(user_id=user_id))

        assert [item["type"] for item in items] == ["MATCH_LIVE", "TEAM_APPROVED"]
        assert items[0]["title"] == "Química 14 x 11 Geologia"
        assert items[0]["match_id"] == live.id

    async def test_reads_timezone_aware_dates_from_the_database(self):
        user_id, now = uuid4(), datetime.now(timezone.utc)
        team = Team(id=uuid4(), name="Química", approved_at=now - timedelta(days=1))
        undated = Match(id=uuid4(), team1_id=team.id, status=MatchStatus.IN_PROGRESS)
        done = Match(
            id=uuid4(), team1_id=team.id, team2_id=uuid4(), status=MatchStatus.FINISHED,
            finished_at=now - timedelta(hours=1), team1_score=1, team2_score=0,
        )

        follows, matches, teams, members, users = (AsyncMock() for _ in range(5))
        follows.list_by_user.return_value = []
        teams.find_teams_by_user_id.return_value = [team]
        teams.find_by_ids.return_value = [team]
        matches.find_by_team.return_value = [undated, done]
        members.find_members_by_team_id.return_value = []
        adapter = ListActivityAdapter(follows, matches, teams, members, users)

        items = await adapter.execute(context(user_id=user_id))

        assert [item["type"] for item in items] == ["MATCH_FINISHED", "TEAM_APPROVED", "MATCH_LIVE"]
