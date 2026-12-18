import asyncio
import logging
from datetime import datetime, time
from typing import Awaitable, Callable, Optional, Sequence
from zoneinfo import ZoneInfo

from core.messaging.push_sender_port import PushSenderPort
from core.persistence.messaging.device_token_repository_port import DeviceTokenRepositoryPort
from core.persistence.messaging.follow_repository_port import FollowRepositoryPort
from core.persistence.team.team_member_repository_port import TeamMemberRepositoryPort
from domain.enums.device_platform import DevicePlatform
from domain.enums.follow_target import FollowTarget
from domain.match.match import Match

logger = logging.getLogger(__name__)

_TIMEZONE = ZoneInfo("America/Fortaleza")
_CLASS_HOURS = (time(7), time(12))
_BATCH = 500  # limite do FCM por envio


def _during_class(moment: datetime) -> bool:
    return moment.weekday() < 5 and _CLASS_HOURS[0] <= moment.time() < _CLASS_HOURS[1]


class FollowNotifier:
    """Avisa no navegador quem segue a partida ou uma das equipes.

    No celular o app já recebe pelo tópico público (ADR 0005), então só WEB.
    """

    def __init__(
        self,
        follow_repository: FollowRepositoryPort,
        device_token_repository: DeviceTokenRepositoryPort,
        team_member_repository: TeamMemberRepositoryPort,
        push_sender: PushSenderPort,
        deactivate_tokens: Optional[Callable[[list], Awaitable[None]]] = None,
    ):
        self._follows = follow_repository
        self._tokens = device_token_repository
        self._members = team_member_repository
        self._push_sender = push_sender
        self._deactivate_tokens = deactivate_tokens
        self._tasks: set = set()

    async def notify(
        self,
        match: Match,
        event_types: Sequence[str],
        team1_name: str,
        team2_name: str,
        moment: Optional[datetime] = None,
        content: Optional[tuple] = None,
    ) -> None:
        kind, content = self._describe(match, event_types, team1_name, team2_name, content)
        if kind is None:
            return
        try:
            # As consultas ficam na requisição; só o envio vai para segundo plano.
            user_ids = await self._recipients(match, kind, moment or datetime.now(_TIMEZONE))
            if not user_ids:
                return
            devices = await self._tokens.find_active_by_users(user_ids)
            tokens = [d.token for d in devices if d.platform == DevicePlatform.WEB]
            if not tokens:
                return
            data = {"match_id": str(match.id), "event": event_types[0]}
            task = asyncio.create_task(self._send(tokens, content, data))
            self._tasks.add(task)
            task.add_done_callback(self._tasks.discard)
        except Exception:
            logger.exception("Falha ao avisar seguidores da partida %s", match.id)

    async def drain(self) -> None:
        await asyncio.gather(*self._tasks)

    async def _send(self, tokens, content, data) -> None:
        for start in range(0, len(tokens), _BATCH):
            try:
                result = await self._push_sender.send(tokens[start : start + _BATCH], content[0], content[1], data)
                if self._deactivate_tokens and result.invalid_tokens:
                    await self._deactivate_tokens(result.invalid_tokens)
            except Exception:
                logger.exception("Falha ao enviar aviso aos seguidores")

    @staticmethod
    def _describe(match, event_types, team1_name, team2_name, content):
        sets = match.team1_sets_won is not None
        if "match_started" in event_types:
            return "notify_start", content or ("Partida começou!", f"{team1_name} x {team2_name}")
        if "match_finished" in event_types:
            score1, score2 = match.result_score()
            return "notify_result", ("Partida encerrada", f"{team1_name} {score1} x {score2} {team2_name}")
        if "set_finished" in event_types and sets:
            score1, score2 = match.result_score()
            return "notify_score", ("Fim de set", f"{team1_name} {score1} x {score2} {team2_name}")
        if "goal_scored" in event_types and not sets:
            return "notify_score", content or ("Placar", f"{team1_name} x {team2_name}")
        if "card_issued" in event_types and content:
            return "notify_score", content
        return None, None

    async def _recipients(self, match: Match, kind: str, moment: datetime) -> list:
        targets = [t for t in (match.id, match.team1_id, match.team2_id) if t]
        follows = await self._follows.find_by_targets(targets)
        # A escolha feita no próprio jogo vale mais que a herdada da equipe.
        own_choice = {f.user_id: f for f in follows if f.target_type == FollowTarget.MATCH}
        user_ids = list({f.user_id for f in follows if getattr(own_choice.get(f.user_id, f), kind)})
        if not user_ids or not _during_class(moment):
            return user_ids

        quiet = {p.user_id for p in await self._follows.find_preferences(user_ids) if p.quiet_during_class}
        if not quiet:
            return user_ids
        own = set()
        for team_id in (match.team1_id, match.team2_id):
            if team_id:
                own |= {m.user_id for m in await self._members.find_members_by_team_id(team_id)}
        return [u for u in user_ids if u not in quiet or u in own]
