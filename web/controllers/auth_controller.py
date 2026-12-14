import logging
from typing import Optional
from urllib.parse import urlencode

from fastapi import APIRouter, Cookie, Depends, HTTPException, Query, Response, status
from fastapi.responses import RedirectResponse

from core.security.login_with_suap_port import LoginWithSuapPort
from core.security.logout_port import LogoutPort
from core.security.refresh_access_token_port import RefreshAccessTokenPort
from core.context import Context
from core.security.oauth_provider_port import OAuthProviderPort
from domain.exceptions.business_exception import BusinessException
from domain.user.user import User
from security.config import settings
from security.utils.oauth_state import (
    OAUTH_STATE_COOKIE_NAME,
    generate_oauth_state,
    get_platform_from_state,
    is_valid_oauth_state,
)
from web.commons.api_response import ApiResponse
from web.dependencies import (
    get_login_with_suap_port,
    get_logout_port,
    get_oauth_provider,
    get_optional_current_user,
    get_refresh_access_token_port,
    get_user_model_mapper,
)
from web.mappers.user_model_mapper import UserModelMapper
from web.models.request.auth.refresh_token_request import RefreshTokenRequest
from web.models.response.user.user_response import UserResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

REFRESH_TOKEN_COOKIE_NAME = "refresh_token"
_REFRESH_TOKEN_MAX_AGE_SECONDS = 30 * 24 * 60 * 60  # 30 dias, igual ao RefreshTokenService
_OAUTH_STATE_MAX_AGE_SECONDS = 10 * 60  # 10 minutos


def _set_refresh_token_cookie(response: Response, refresh_token: str) -> None:
    response.set_cookie(
        key=REFRESH_TOKEN_COOKIE_NAME,
        value=refresh_token,
        httponly=True,
        secure=not settings.debug,
        samesite="lax",
        max_age=_REFRESH_TOKEN_MAX_AGE_SECONDS,
        path="/api/auth",
    )


def _redirect_uri(platform: str) -> str:
    if platform == "mobile":
        return settings.suap_redirect_uri_mobile
    return settings.suap_redirect_uri_web


def _mobile_deep_link(params: dict[str, str]) -> str:
    return (
        f"{settings.mobile_deep_link_scheme}://{settings.mobile_deep_link_path}"
        f"?{urlencode(params)}"
    )


def _login_error_redirect(code: str, platform: str = "web") -> RedirectResponse:
    query = {"erro": code}
    url = (
        _mobile_deep_link(query)
        if platform == "mobile"
        else f"{settings.frontend_url}/login?{urlencode(query)}"
    )
    response = RedirectResponse(url=url)
    response.delete_cookie(OAUTH_STATE_COOKIE_NAME, path="/api/auth")
    return response


@router.get("/login/suap")
async def login_with_suap(
    platform: str = Query(
        "web", pattern="^(web|mobile)$", description="Plataforma de origem do login"
    ),
    oauth_provider: OAuthProviderPort = Depends(get_oauth_provider),
):
    state = generate_oauth_state(platform=platform)
    authorization_url = oauth_provider.get_authorization_url(
        redirect_uri=_redirect_uri(platform), state=state
    )

    response = RedirectResponse(url=authorization_url)
    response.set_cookie(
        key=OAUTH_STATE_COOKIE_NAME,
        value=state,
        httponly=True,
        secure=not settings.debug,
        samesite="lax",
        max_age=_OAUTH_STATE_MAX_AGE_SECONDS,
        path="/api/auth",
    )

    return response


@router.get("/callback")
async def auth_callback(
    code: Optional[str] = Query(None, description="Authorization code from SUAP"),
    state: str = Query(..., description="State retornado pelo SUAP"),
    oauth_state_cookie: Optional[str] = Cookie(None, alias=OAUTH_STATE_COOKIE_NAME),
    login_with_suap_port: LoginWithSuapPort = Depends(get_login_with_suap_port),
):
    platform = get_platform_from_state(state)

    if not is_valid_oauth_state(state, oauth_state_cookie):
        return _login_error_redirect("state_invalido", platform)

    if not code:
        return _login_error_redirect("login_falhou", platform)

    context = Context()
    context.put_property("authorization_code", code)
    context.put_property("redirect_uri", _redirect_uri(platform))

    try:
        access_token = await login_with_suap_port.execute(context)
    except BusinessException as e:
        logger.warning("Falha no login via SUAP: %s", e)
        return _login_error_redirect("login_falhou", platform)

    refresh_token = context.get_property("refresh_token", str)

    if platform == "mobile":
        params = {"token": access_token.access_token}
        if refresh_token:
            params["refresh_token"] = refresh_token

        response = RedirectResponse(url=_mobile_deep_link(params))
        response.delete_cookie(OAUTH_STATE_COOKIE_NAME, path="/api/auth")
        return response

    # Web: o access token NUNCA vai na URL (histórico, logs, Referer). O front
    # recupera a sessão chamando POST /refresh, que usa o cookie definido abaixo.
    response = RedirectResponse(url=f"{settings.frontend_url}/auth/callback")
    response.delete_cookie(OAUTH_STATE_COOKIE_NAME, path="/api/auth")

    if refresh_token:
        _set_refresh_token_cookie(response, refresh_token)

    return response


@router.get("/me", response_model=ApiResponse[UserResponse])
async def get_current_user_info(
    user: User = Depends(get_optional_current_user),
    mapper: UserModelMapper = Depends(get_user_model_mapper),
):
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Não autenticado"
        )

    user_response = mapper.to_response(user)

    return ApiResponse.success(
        data=user_response, message="User retrieved successfully"
    )


@router.post("/refresh")
async def refresh_token(
    response: Response,
    body: Optional[RefreshTokenRequest] = None,
    refresh_token_cookie: Optional[str] = Cookie(None, alias=REFRESH_TOKEN_COOKIE_NAME),
    refresh_access_token_port: RefreshAccessTokenPort = Depends(
        get_refresh_access_token_port
    ),
):
    refresh_token_value = refresh_token_cookie or (body.refresh_token if body else None)

    if not refresh_token_value:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token ausente",
        )

    context = Context()
    context.put_property("refresh_token", refresh_token_value)

    try:
        new_access_token = await refresh_access_token_port.execute(context)
    except BusinessException as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e))

    new_refresh_token = context.get_property("new_refresh_token", str)

    if new_refresh_token and refresh_token_cookie:
        _set_refresh_token_cookie(response, new_refresh_token)

    return ApiResponse.success(
        data={
            "access_token": new_access_token.access_token,
            "refresh_token": new_refresh_token if not refresh_token_cookie else None,
            "token_type": new_access_token.token_type,
            "expires_at": new_access_token.expires_at,
        },
        message="Token refreshed successfully",
    )


@router.post("/logout")
async def logout(
    response: Response,
    body: Optional[RefreshTokenRequest] = None,
    refresh_token_cookie: Optional[str] = Cookie(None, alias=REFRESH_TOKEN_COOKIE_NAME),
    user: Optional[User] = Depends(get_optional_current_user),
    logout_port: LogoutPort = Depends(get_logout_port),
):
    refresh_token_value = refresh_token_cookie or (body.refresh_token if body else None)

    context = Context()

    if refresh_token_value:
        context.put_property("refresh_token", refresh_token_value)
    elif user:
        context.put_property("user_id", user.id)

    await logout_port.execute(context)

    response.delete_cookie(REFRESH_TOKEN_COOKIE_NAME, path="/api/auth")

    return ApiResponse.success(message="Logged out successfully")
