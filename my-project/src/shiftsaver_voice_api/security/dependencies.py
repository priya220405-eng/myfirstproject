import hmac
from typing import Literal

from fastapi import Depends, Header, Request

from shiftsaver_voice_api.config import Settings
from shiftsaver_voice_api.errors import APIError

ActorRole = Literal["service", "administrator"]


def authenticate_api_key(
    candidate: str | None, settings: Settings
) -> ActorRole:
    if candidate is None:
        raise APIError(401, "unauthorized", "Missing or invalid API key.")
    candidate_bytes = candidate.encode("utf-8")
    if hmac.compare_digest(
        candidate_bytes, settings.administrator_api_key.encode("utf-8")
    ):
        return "administrator"
    if hmac.compare_digest(candidate_bytes, settings.service_api_key.encode("utf-8")):
        return "service"
    raise APIError(401, "unauthorized", "Missing or invalid API key.")


def current_actor(
    request: Request,
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
) -> ActorRole:
    settings: Settings = request.app.state.settings
    return authenticate_api_key(x_api_key, settings)


def require_service_or_administrator(
    actor_role: ActorRole = Depends(current_actor),
) -> ActorRole:
    return actor_role


def require_administrator(
    actor_role: ActorRole = Depends(current_actor),
) -> Literal["administrator"]:
    if actor_role != "administrator":
        raise APIError(403, "forbidden", "Administrator access is required.")
    return "administrator"
