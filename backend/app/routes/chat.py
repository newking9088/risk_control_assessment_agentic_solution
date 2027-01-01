import asyncio
import json
import logging
import uuid

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from starlette.concurrency import iterate_in_threadpool

from app.config.settings import get_settings
from app.infra.db import get_tenant_cursor
from app.limits import model_limit
from app.llm_client import get_client

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/chat", tags=["chat"])
settings = get_settings()


class ChatMessage(BaseModel):
    session_id: str
    message: str
    assessment_id: str | None = None


async def _about(assessment_id: str, tenant_id: str) -> str:
    """Return what the assessment holds so far, for the model to answer from."""
    async with get_tenant_cursor(tenant_id) as cur:
        await cur.execute(
            "SELECT a.title, s.ao_summary FROM app.assessments a "
            "LEFT JOIN app.ao_snapshots s ON s.assessment_id = a.id WHERE a.id = %s",
            (assessment_id,),
        )
        found = await cur.fetchone()
        await cur.execute(
            "SELECT name, inherent_impact, residual_impact, rationale FROM app.assessment_risks "
            "WHERE assessment_id = %s AND applicable ORDER BY name",
            (assessment_id,),
        )
        risks = await cur.fetchall()
    if not found:
        return ""
    lines = [f"\n\nASSESSMENT: {found[0]}", f"SUMMARY: {found[1] or 'not written yet'}", "RISKS:"]
    lines += [f"- {n}. Inherent: {i}. Residual: {r}. {why or ''}" for n, i, r, why in risks]
    return "\n".join(lines)


@router.post("", dependencies=model_limit)
async def chat_stream(body: ChatMessage, request: Request):
    user = request.state.user
    tenant_id = user["tenantId"]

    about = await _about(body.assessment_id, tenant_id) if body.assessment_id else ""

    async def event_generator():
        client = get_client()
        messages = [
            {
                "role": "system",
                "content": "You are an AI assistant helping with risk and control assessments. "
                "Be precise, professional, and concise. If the details below do not answer the "
                "question, say so." + about,
            },
            {"role": "user", "content": body.message},
        ]
        try:
            stream = await asyncio.to_thread(
                client.chat.completions.create,
                model=settings.openai_model,
                messages=messages,
                stream=True,
                temperature=0.3,
            )
            full_response = ""
            async for chunk in iterate_in_threadpool(stream):
                delta = (chunk.choices and chunk.choices[0].delta.content) or ""
                if delta:
                    full_response += delta
                    yield f"data: {json.dumps({'type': 'chat:token', 'token': delta})}\n\n"

            yield f"data: {json.dumps({'type': 'chat:done'})}\n\n"

            async with get_tenant_cursor(tenant_id) as cur:
                await cur.execute(
                    "INSERT INTO app.chat_messages (id, session_id, role, content) VALUES (%s, %s, %s, %s)",
                    (str(uuid.uuid4()), body.session_id, "user", body.message),
                )
                await cur.execute(
                    "INSERT INTO app.chat_messages (id, session_id, role, content) VALUES (%s, %s, %s, %s)",
                    (str(uuid.uuid4()), body.session_id, "assistant", full_response),
                )
        except Exception:
            logger.exception("Chat failed")
            message = "The assistant could not answer. Try again in a minute."
            yield f"data: {json.dumps({'type': 'chat:error', 'message': message})}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.get("/{session_id}/history")
async def get_chat_history(session_id: str, request: Request):
    user = request.state.user
    tenant_id = user["tenantId"]
    async with get_tenant_cursor(tenant_id) as cur:
        await cur.execute(
            "SELECT role, content, timestamp FROM app.chat_messages "
            "WHERE session_id = %s ORDER BY timestamp ASC",
            (session_id,),
        )
        rows = await cur.fetchall()
    return [{"role": r[0], "content": r[1], "timestamp": r[2].isoformat()} for r in rows]
