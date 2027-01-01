import json
import uuid

from fastapi import APIRouter, Depends, Request
from psycopg.rows import dict_row
from pydantic import BaseModel

from app.errors import NotFoundError
from app.infra.db import get_tenant_cursor
from app.infra.live import live_updates
from app.infra.redis_client import get_redis
from app.middleware.permissions import require_minimum_role

router = APIRouter(prefix="/v1/assessments", tags=["collaborators"])
analyst_gate = Depends(require_minimum_role("analyst"))


class CollaboratorAdd(BaseModel):
    user_email: str
    display_name: str | None = None
    role: str = "editor"


class CollaboratorPatch(BaseModel):
    role: str


class HeartbeatBody(BaseModel):
    display_name: str | None = None
    role: str = "reader"


# ── Collaborators CRUD ────────────────────────────────────────────


@router.get("/{assessment_id}/collaborators")
async def list_collaborators(assessment_id: str, request: Request):
    user = request.state.user
    tenant_id = user["tenantId"]

    async with get_tenant_cursor(tenant_id, row_factory=dict_row) as cur:
        await cur.execute(
            "SELECT id, user_id, user_email, display_name, role, invited_by, created_at "
            "FROM app.assessment_collaborators "
            "WHERE assessment_id = %s ORDER BY created_at",
            (assessment_id,),
        )
        return await cur.fetchall()


@router.post("/{assessment_id}/collaborators", status_code=201, dependencies=[analyst_gate])
async def add_collaborator(assessment_id: str, body: CollaboratorAdd, request: Request):
    user = request.state.user
    tenant_id = user["tenantId"]
    collab_id = str(uuid.uuid4())
    notif_id = str(uuid.uuid4())

    # Use email as user_id placeholder when real user lookup isn't available
    target_user_id = body.user_email

    async with get_tenant_cursor(tenant_id) as cur:
        await cur.execute(
            "INSERT INTO app.assessment_collaborators "
            "(id, tenant_id, assessment_id, user_id, user_email, display_name, role, invited_by) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s) "
            "ON CONFLICT (assessment_id, user_id) DO NOTHING",
            (
                collab_id,
                tenant_id,
                assessment_id,
                target_user_id,
                body.user_email,
                body.display_name or body.user_email.split("@")[0],
                body.role,
                user.get("id"),
            ),
        )
        # Create collab_invite notification
        await cur.execute(
            "INSERT INTO app.notifications "
            "(id, tenant_id, user_id, type, body, assessment_id, actor_id, actor_name) "
            "VALUES (%s, %s, %s, 'collab_invite', %s, %s, %s, %s)",
            (
                notif_id,
                tenant_id,
                target_user_id,
                f"You have been invited to collaborate on an assessment as {body.role}.",
                assessment_id,
                user.get("id"),
                user.get("name", user.get("email", "Someone")),
            ),
        )

    # Push notification via Redis
    try:
        r = get_redis()
        notif_payload = json.dumps(
            {
                "type": "collab_invite",
                "body": f"You were invited to collaborate as {body.role}.",
                "assessment_id": assessment_id,
            }
        )
        await r.publish(f"rcanotify:{target_user_id}", notif_payload)
    except Exception:
        pass

    return {"id": collab_id}


@router.patch("/{assessment_id}/collaborators/{collab_id}", dependencies=[analyst_gate])
async def update_collaborator(
    assessment_id: str, collab_id: str, body: CollaboratorPatch, request: Request
):
    user = request.state.user
    tenant_id = user["tenantId"]

    async with get_tenant_cursor(tenant_id) as cur:
        await cur.execute(
            "UPDATE app.assessment_collaborators SET role = %s "
            "WHERE id = %s AND assessment_id = %s",
            (body.role, collab_id, assessment_id),
        )
        if cur.rowcount == 0:
            raise NotFoundError("collaborator")
    return {"id": collab_id}


@router.delete(
    "/{assessment_id}/collaborators/{collab_id}", status_code=204, dependencies=[analyst_gate]
)
async def remove_collaborator(assessment_id: str, collab_id: str, request: Request):
    user = request.state.user
    tenant_id = user["tenantId"]

    async with get_tenant_cursor(tenant_id) as cur:
        await cur.execute(
            "DELETE FROM app.assessment_collaborators WHERE id = %s AND assessment_id = %s",
            (collab_id, assessment_id),
        )
        if cur.rowcount == 0:
            raise NotFoundError("collaborator")


# ── Presence ──────────────────────────────────────────────────────


@router.get("/{assessment_id}/presence")
async def list_presence(assessment_id: str, request: Request):
    user = request.state.user
    tenant_id = user["tenantId"]
    stale_cutoff = "NOW() - INTERVAL '5 minutes'"

    async with get_tenant_cursor(tenant_id, row_factory=dict_row) as cur:
        # Prune stale rows first
        await cur.execute(
            f"DELETE FROM app.presence WHERE assessment_id = %s AND last_heartbeat < {stale_cutoff}",
            (assessment_id,),
        )
        await cur.execute(
            "SELECT user_id, display_name, role, last_heartbeat "
            "FROM app.presence WHERE assessment_id = %s ORDER BY last_heartbeat DESC",
            (assessment_id,),
        )
        return await cur.fetchall()


@router.post("/{assessment_id}/presence")
async def heartbeat(assessment_id: str, body: HeartbeatBody, request: Request):
    user = request.state.user
    tenant_id = user["tenantId"]
    user_id = user.get("id", "anon")
    display_name = body.display_name or user.get("email", "Anonymous")
    stale_cutoff = "NOW() - INTERVAL '5 minutes'"

    async with get_tenant_cursor(tenant_id, row_factory=dict_row) as cur:
        # Upsert presence
        await cur.execute(
            "INSERT INTO app.presence (id, tenant_id, assessment_id, user_id, display_name, role) "
            "VALUES (%s, %s, %s, %s, %s, %s) "
            "ON CONFLICT (assessment_id, user_id) DO UPDATE "
            "SET last_heartbeat = NOW(), display_name = EXCLUDED.display_name, role = EXCLUDED.role",
            (str(uuid.uuid4()), tenant_id, assessment_id, user_id, display_name, body.role),
        )
        # Prune stale and return active
        await cur.execute(
            f"DELETE FROM app.presence WHERE assessment_id = %s AND last_heartbeat < {stale_cutoff}",
            (assessment_id,),
        )
        await cur.execute(
            "SELECT user_id, display_name, role, last_heartbeat "
            "FROM app.presence WHERE assessment_id = %s ORDER BY last_heartbeat DESC",
            (assessment_id,),
        )
        return await cur.fetchall()


# ── SSE Event Stream ──────────────────────────────────────────────


@router.get("/{assessment_id}/events")
async def assessment_events(assessment_id: str, request: Request):
    # Redis knows nothing about tenants, so check here that this one is the person's own.
    async with get_tenant_cursor(request.state.user["tenantId"]) as cur:
        await cur.execute("SELECT 1 FROM app.assessments WHERE id = %s", (assessment_id,))
        if not await cur.fetchone():
            raise NotFoundError("assessment")
    return live_updates(request, f"assessments:{assessment_id}:events")
