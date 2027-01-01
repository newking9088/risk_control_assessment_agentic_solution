"""Write one audit row for every change a signed-in person makes.

The middleware covers every route, so a new route is logged without extra code. A route
that knows more, such as the old and new rating, writes its own row with log_event() and
sets request.state.audited.
"""

import logging

from starlette.requests import Request
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.infra.db import get_tenant_cursor

logger = logging.getLogger(__name__)

_CHANGES = {"POST", "PUT", "PATCH", "DELETE"}
# A page sends these on its own, so they say nothing about what a person did.
_MODEL_STEPS = ("risk-applicability", "inherent-risk-ratings", "controls-effectiveness")
MODEL_ROUTES = {
    "/api/v1/chat",
    "/api/v1/assessments/{assessment_id}/ao-overview",
    "/api/v1/assessments/{assessment_id}/qa-run",
    *(f"/api/v1/agent/{step}" for step in _MODEL_STEPS),
}
_IGNORED = ("/presence", "/read", "/read-all")
_NAMES = {
    ("POST", "/api/v1/assessments"): "assessment_created",
    ("PATCH", "/api/v1/assessments/{assessment_id}"): "assessment_saved",
    ("DELETE", "/api/v1/assessments/{assessment_id}"): "assessment_archived",
    ("POST", "/api/v1/upload"): "document_uploaded",
    ("POST", "/api/v1/taxonomy/{taxonomy_id}/upload"): "taxonomy_uploaded",
    ("POST", "/api/v1/controls/upload"): "controls_uploaded",
    ("POST", "/api/v1/admin/users"): "user_created",
    ("PATCH", "/api/v1/admin/users/{user_id}"): "user_updated",
    ("PUT", "/api/v1/admin/roles/{role}"): "role_changed",
    ("POST", "/api/v1/admin/approvals"): "approval_submitted",
    ("POST", "/api/v1/settings/clear-cache"): "cache_cleared",
}


async def log_event(
    user: dict,
    event_type: str,
    entity_type: str | None = None,
    entity_id: str | None = None,
    detail: dict | None = None,
) -> None:
    tenant_id = user["tenantId"]
    async with get_tenant_cursor(tenant_id) as cur:
        await cur.execute(
            "INSERT INTO app.audit_logs "
            "(tenant_id, event_type, actor_id, actor_name, entity_type, entity_id, detail) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s)",
            (
                tenant_id,
                event_type,
                user.get("id"),
                user.get("name") or user.get("email"),
                entity_type,
                entity_id,
                detail or {},
            ),
        )


def describe(method: str, route: str, params: dict) -> tuple[str, str | None, str | None]:
    """Return the event name, and the type and ID of the last thing named in the path."""
    parts = [part for part in route.split("/") if part not in ("", "api", "v1", "admin")]
    words = [part for part in parts if not part.startswith("{")]
    name = "llm_call" if route in MODEL_ROUTES else _NAMES.get((method, route))
    name = name or f"{method.lower()}_{'_'.join(words)}".replace("-", "_")
    entity_id = next(reversed(params.values()), None)
    entity_type = None
    for before, part in zip(parts, parts[1:], strict=False):
        if part.startswith("{"):
            entity_type = before.rstrip("s").replace("-", "_")
    return name, entity_type or (words[0].rstrip("s") if words else None), entity_id


class AuditMiddleware:
    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["method"] not in _CHANGES:
            await self.app(scope, receive, send)
            return

        status = 500

        async def watch(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
            await send(message)

        await self.app(scope, receive, watch)

        request = Request(scope)
        user = getattr(request.state, "user", None)
        if not user or status >= 400 or getattr(request.state, "audited", False):
            return
        route = str(getattr(scope.get("route"), "path", scope["path"]))
        if not route.startswith("/api"):
            route = "/api" + route
        if route.endswith(_IGNORED):
            return
        params = dict(scope.get("path_params") or {})
        event, entity_type, entity_id = describe(scope["method"], route, params)
        assessment_id = params.get("assessment_id") or request.query_params.get("assessment_id")
        try:
            await log_event(
                user,
                event,
                entity_type,
                entity_id,
                {"assessment_id": assessment_id} if assessment_id else None,
            )
        except Exception:
            # The change is already saved, so the person must not be told that it failed.
            logger.exception("Audit row not written for %s", event)
