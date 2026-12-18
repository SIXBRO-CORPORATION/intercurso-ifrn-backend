from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from business.messaging.get_preferences_adapter import GetPreferencesAdapter
from business.messaging.list_activity_adapter import ListActivityAdapter
from business.messaging.list_follows_adapter import ListFollowsAdapter
from business.messaging.remove_follow_adapter import RemoveFollowAdapter
from business.messaging.save_follow_adapter import SaveFollowAdapter
from business.messaging.save_preferences_adapter import SavePreferencesAdapter
from business.messaging.send_test_push_adapter import SendTestPushAdapter
from core.context import Context
from domain.enums.follow_target import FollowTarget
from domain.user.user import User
from persistence.database import get_db
from web.commons.api_response import ApiResponse
from web.dependencies import require_authenticated_user
from web.dependencies.business.messaging_dependencies import get_push_sender
from web.dependencies.persistence_dependencies import (
    get_device_token_repository,
    get_follow_repository,
    get_match_repository,
    get_team_member_repository,
    get_team_repository,
    get_user_repository,
)

router = APIRouter(prefix="/api/messaging", tags=["messaging"])

CurrentUser = Annotated[User, Depends(require_authenticated_user)]


class FollowRequest(BaseModel):
    notify_start: bool = True
    notify_score: bool = True
    notify_result: bool = True


class PreferenceRequest(BaseModel):
    quiet_during_class: bool
    team_updates: bool


def _context(user: User, **properties) -> Context:
    context = Context()
    context.put_property("user_id", user.id)
    for key, value in properties.items():
        context.put_property(key, value)
    return context


def _follow(follow) -> dict:
    return {
        "target_type": follow.target_type.value,
        "target_id": follow.target_id,
        "notify_start": follow.notify_start,
        "notify_score": follow.notify_score,
        "notify_result": follow.notify_result,
    }


def _preference(preference) -> dict:
    return {"quiet_during_class": preference.quiet_during_class, "team_updates": preference.team_updates}


@router.get("/follows", response_model=ApiResponse[list])
async def list_follows(user: CurrentUser, session: AsyncSession = Depends(get_db)):
    adapter = ListFollowsAdapter(get_follow_repository(session), get_match_repository(session), get_team_repository(session))
    items = await adapter.execute(_context(user))
    return ApiResponse.success(
        data=[{**_follow(i["follow"]), "name": i["name"], "scheduled_date": i["scheduled_date"]} for i in items]
    )


@router.put("/follows/{target_type}/{target_id}", response_model=ApiResponse[dict])
async def save_follow(
    target_type: FollowTarget,
    target_id: UUID,
    request: FollowRequest,
    user: CurrentUser,
    session: AsyncSession = Depends(get_db),
):
    adapter = SaveFollowAdapter(get_follow_repository(session), get_match_repository(session), get_team_repository(session))
    context = _context(user, target_type=target_type, target_id=target_id, **request.model_dump())
    return ApiResponse.success(data=_follow(await adapter.execute(context)), message="Aviso ativo")


@router.delete("/follows/{target_type}/{target_id}", response_model=ApiResponse[dict])
async def remove_follow(
    target_type: FollowTarget, target_id: UUID, user: CurrentUser, session: AsyncSession = Depends(get_db)
):
    adapter = RemoveFollowAdapter(get_follow_repository(session))
    await adapter.execute(_context(user, target_type=target_type, target_id=target_id))
    return ApiResponse.success(message="Você deixou de seguir")


@router.get("/preferences", response_model=ApiResponse[dict])
async def get_preferences(user: CurrentUser, session: AsyncSession = Depends(get_db)):
    adapter = GetPreferencesAdapter(get_follow_repository(session))
    return ApiResponse.success(data=_preference(await adapter.execute(_context(user))))


@router.put("/preferences", response_model=ApiResponse[dict])
async def save_preferences(request: PreferenceRequest, user: CurrentUser, session: AsyncSession = Depends(get_db)):
    adapter = SavePreferencesAdapter(get_follow_repository(session))
    preference = await adapter.execute(_context(user, **request.model_dump()))
    return ApiResponse.success(data=_preference(preference))


@router.post("/test", response_model=ApiResponse[dict])
async def send_test(user: CurrentUser, session: AsyncSession = Depends(get_db)):
    adapter = SendTestPushAdapter(get_device_token_repository(session), get_push_sender())
    await adapter.execute(_context(user))
    return ApiResponse.success(message="Teste enviado")


@router.get("/activity", response_model=ApiResponse[list])
async def list_activity(user: CurrentUser, session: AsyncSession = Depends(get_db)):
    adapter = ListActivityAdapter(
        get_follow_repository(session),
        get_match_repository(session),
        get_team_repository(session),
        get_team_member_repository(session),
        get_user_repository(session),
    )
    return ApiResponse.success(data=await adapter.execute(_context(user)))
