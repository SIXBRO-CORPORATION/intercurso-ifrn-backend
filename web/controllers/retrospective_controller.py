from typing import Annotated, List
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from business.retrospective.get_badges_adapter import GetBadgesAdapter
from business.retrospective.get_campus_retrospective_adapter import GetCampusRetrospectiveAdapter
from business.retrospective.get_my_retrospective_adapter import GetMyRetrospectiveAdapter
from business.retrospective.get_team_retrospective_adapter import GetTeamRetrospectiveAdapter
from business.retrospective.record_match_views_adapter import RecordMatchViewsAdapter
from business.retrospective.season_loader import SeasonLoader
from core.context import Context
from domain.user.user import User
from persistence.adapters.match.match_view_repository_adapter import MatchViewRepositoryAdapter
from persistence.database import get_db
from web.commons.api_response import ApiResponse
from web.dependencies import require_authenticated_user
from web.dependencies.persistence_dependencies import (
    get_bracket_repository,
    get_match_event_repository,
    get_match_repository,
    get_modality_repository,
    get_season_repository,
    get_team_member_repository,
    get_team_repository,
    get_user_repository,
)

router = APIRouter(prefix="/api/retrospective", tags=["retrospective"])

CurrentUser = Annotated[User, Depends(require_authenticated_user)]


class MatchViewsRequest(BaseModel):
    match_ids: List[UUID] = Field(max_length=200)


def get_season_loader(session: AsyncSession = Depends(get_db)) -> SeasonLoader:
    return SeasonLoader(
        get_season_repository(session),
        get_bracket_repository(session),
        get_match_repository(session),
        get_match_event_repository(session),
        MatchViewRepositoryAdapter(session),
        get_team_repository(session),
        get_team_member_repository(session),
        get_user_repository(session),
        get_modality_repository(session),
    )


Loader = Annotated[SeasonLoader, Depends(get_season_loader)]


def _context(user: User | None = None, **properties) -> Context:
    context = Context()
    if user is not None:
        context.put_property("user_id", user.id)
    for key, value in properties.items():
        context.put_property(key, value)
    return context


@router.get("", response_model=ApiResponse[dict])
async def campus(loader: Loader):
    return ApiResponse.success(data=await GetCampusRetrospectiveAdapter(loader).execute(_context()))


@router.get("/me", response_model=ApiResponse[dict])
async def mine(user: CurrentUser, loader: Loader):
    return ApiResponse.success(data=await GetMyRetrospectiveAdapter(loader).execute(_context(user)))


@router.get("/badges", response_model=ApiResponse[dict])
async def badges(user: CurrentUser, loader: Loader):
    return ApiResponse.success(data=await GetBadgesAdapter(loader).execute(_context(user)))


@router.get("/teams/{team_id}", response_model=ApiResponse[dict])
async def team(team_id: UUID, user: CurrentUser, loader: Loader):
    return ApiResponse.success(data=await GetTeamRetrospectiveAdapter(loader).execute(_context(user, team_id=team_id)))


@router.post("/views", response_model=ApiResponse[dict])
async def record_views(request: MatchViewsRequest, user: CurrentUser, session: AsyncSession = Depends(get_db)):
    adapter = RecordMatchViewsAdapter(get_match_repository(session), MatchViewRepositoryAdapter(session))
    await adapter.execute(_context(user, match_ids=request.match_ids))
    return ApiResponse.success(message="Visualizações registradas")
