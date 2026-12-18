from datetime import datetime
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from domain.enums.device_platform import DevicePlatform
from domain.enums.follow_target import FollowTarget
from domain.match.match import Match
from domain.messaging.device_token import DeviceToken
from domain.messaging.follow import Follow
from domain.messaging.notification_preference import NotificationPreference
from domain.messaging.push_send_result import PushSendResult
from domain.team.team_member import TeamMember
from messaging.services.follow_notifier import FollowNotifier

MONDAY_9H = datetime(2026, 12, 14, 9, 0)
SATURDAY_9H = datetime(2026, 12, 19, 9, 0)


def setup(follow_flags=None, preference=None, members=()):
    user_id = uuid4()
    match = Match(id=uuid4(), team1_id=uuid4(), team2_id=uuid4())
    follows, tokens, team_members, sender = (AsyncMock() for _ in range(4))
    follows.find_by_targets.return_value = [
        Follow(user_id=user_id, target_type=FollowTarget.MATCH, target_id=match.id, **(follow_flags or {}))
    ]
    follows.find_preferences.return_value = [preference] if preference else []
    if preference:
        preference.user_id = user_id
    tokens.find_active_by_users.return_value = [
        DeviceToken(token="navegador", platform=DevicePlatform.WEB),
        DeviceToken(token="celular", platform=DevicePlatform.ANDROID),
    ]
    team_members.find_members_by_team_id.return_value = [TeamMember(user_id=user_id)] if members else []
    return FollowNotifier(follows, tokens, team_members, sender), match, sender, tokens


@pytest.mark.unit
class TestFollowNotifier:
    async def test_sends_the_start_to_followers_browsers_only(self):
        notifier, match, sender, _ = setup()

        await notifier.notify(match, ("match_started",), "Química", "Geologia", SATURDAY_9H)
        await notifier.drain()

        assert sender.send.await_args.args[0] == ["navegador"]
        assert sender.send.await_args.args[3]["match_id"] == str(match.id)

    async def test_respects_the_follow_choices(self):
        notifier, match, sender, _ = setup({"notify_score": False})

        await notifier.notify(match, ("score_update", "goal_scored"), "Química", "Geologia", SATURDAY_9H)
        await notifier.drain()

        sender.send.assert_not_called()

    async def test_is_silent_during_class(self):
        notifier, match, sender, _ = setup(preference=NotificationPreference(quiet_during_class=True))

        await notifier.notify(match, ("match_started",), "Química", "Geologia", MONDAY_9H)
        await notifier.drain()

        sender.send.assert_not_called()

    async def test_own_team_rings_even_during_class(self):
        notifier, match, sender, _ = setup(
            preference=NotificationPreference(quiet_during_class=True), members=True
        )

        await notifier.notify(match, ("match_started",), "Química", "Geologia", MONDAY_9H)
        await notifier.drain()

        sender.send.assert_awaited_once()

    async def test_volleyball_notifies_sets_instead_of_every_point(self):
        notifier, match, sender, _ = setup()
        match.team1_sets_won, match.team2_sets_won = 1, 0

        await notifier.notify(match, ("goal_scored",), "Química", "Geologia", SATURDAY_9H)
        await notifier.drain()
        sender.send.assert_not_called()

        await notifier.notify(match, ("set_finished",), "Química", "Geologia", SATURDAY_9H)
        await notifier.drain()
        assert sender.send.await_args.args[2] == "Química 1 x 0 Geologia"

    async def test_failure_never_reaches_the_match_flow(self):
        notifier, match, sender, tokens = setup()
        tokens.find_active_by_users.side_effect = RuntimeError("banco fora")

        await notifier.notify(match, ("match_started",), "Química", "Geologia", SATURDAY_9H)

    async def test_the_match_choice_wins_over_the_team_follow(self):
        notifier, match, sender, _ = setup({"notify_score": False})
        match_follow = notifier._follows.find_by_targets.return_value[0]
        notifier._follows.find_by_targets.return_value = [
            match_follow,
            Follow(user_id=match_follow.user_id, target_type=FollowTarget.TEAM, target_id=match.team1_id),
        ]

        await notifier.notify(match, ("goal_scored",), "Química", "Geologia", SATURDAY_9H)
        await notifier.drain()

        sender.send.assert_not_called()

    async def test_sends_in_batches_the_provider_accepts(self):
        notifier, match, sender, tokens = setup()
        tokens.find_active_by_users.return_value = [
            DeviceToken(token=f"t{i}", platform=DevicePlatform.WEB) for i in range(501)
        ]

        await notifier.notify(match, ("match_started",), "Química", "Geologia", SATURDAY_9H)
        await notifier.drain()

        assert [len(call.args[0]) for call in sender.send.await_args_list] == [500, 1]

    async def test_deactivates_the_tokens_the_provider_no_longer_knows(self):
        notifier, match, sender, _ = setup()
        sender.send.return_value = PushSendResult(failure_count=1, invalid_tokens=["navegador"])
        notifier._deactivate_tokens = AsyncMock()

        await notifier.notify(match, ("match_started",), "Química", "Geologia", SATURDAY_9H)
        await notifier.drain()

        notifier._deactivate_tokens.assert_awaited_once_with(["navegador"])
