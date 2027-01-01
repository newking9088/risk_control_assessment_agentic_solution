"""Integration: one tenant can't read or write another's rows.

These tests use get_tenant_cursor(), as the application does. No query below
filters by tenant, so only the database can keep the tenants apart.
"""

import uuid

import psycopg
import pytest

from app.infra import db
from app.infra.db import get_tenant_cursor
from tests.conftest import TEST_TENANT_ID

OTHER_TENANT_ID = "00000000-0000-0000-0000-0000000000ff"


@pytest.fixture
async def pool():
    previous, db._pool = db._pool, None
    await db.init_db_pool()
    async with db.get_conn() as conn:
        await conn.execute(
            "INSERT INTO app.tenants (id, name, slug) VALUES (%s, 'Other', 'other') ON CONFLICT DO NOTHING",
            (OTHER_TENANT_ID,),
        )
    yield
    async with db.get_conn() as conn:
        await conn.execute("DELETE FROM app.tenants WHERE id = %s", (OTHER_TENANT_ID,))
    await db.close_db_pool()
    db._pool = previous


@pytest.fixture
async def assessment(pool):
    row_id = str(uuid.uuid4())
    async with get_tenant_cursor(TEST_TENANT_ID) as cur:
        await cur.execute(
            "INSERT INTO app.assessments (id, tenant_id, title, created_by) VALUES (%s, %s, %s, %s)",
            (row_id, TEST_TENANT_ID, "First tenant", "test-user"),
        )
    yield row_id
    async with get_tenant_cursor(TEST_TENANT_ID) as cur:
        await cur.execute("DELETE FROM app.assessments WHERE id = %s", (row_id,))


async def _titles(tenant_id: str, row_id: str) -> list:
    async with get_tenant_cursor(tenant_id) as cur:
        await cur.execute("SELECT title FROM app.assessments WHERE id = %s", (row_id,))
        return [row[0] for row in await cur.fetchall()]


@pytest.mark.asyncio
async def test_application_queries_do_not_run_as_a_superuser(pool):
    async with get_tenant_cursor(TEST_TENANT_ID) as cur:
        await cur.execute(
            "SELECT rolsuper OR rolbypassrls FROM pg_roles WHERE rolname = current_user"
        )
        assert await cur.fetchone() == (False,)


@pytest.mark.asyncio
async def test_a_tenant_reads_only_its_own_rows(assessment):
    assert await _titles(TEST_TENANT_ID, assessment) == ["First tenant"]
    assert await _titles(OTHER_TENANT_ID, assessment) == []


@pytest.mark.asyncio
async def test_a_tenant_can_not_change_or_delete_the_rows_of_another(assessment):
    async with get_tenant_cursor(OTHER_TENANT_ID) as cur:
        await cur.execute("UPDATE app.assessments SET title = 'x' WHERE id = %s", (assessment,))
        assert cur.rowcount == 0
        await cur.execute("DELETE FROM app.assessments WHERE id = %s", (assessment,))
        assert cur.rowcount == 0
    assert await _titles(TEST_TENANT_ID, assessment) == ["First tenant"]


@pytest.mark.asyncio
async def test_a_tenant_can_not_add_rows_for_another(pool):
    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        async with get_tenant_cursor(OTHER_TENANT_ID) as cur:
            await cur.execute(
                "INSERT INTO app.assessments (tenant_id, title, created_by) VALUES (%s, 'x', 'x')",
                (TEST_TENANT_ID,),
            )


@pytest.mark.asyncio
async def test_chat_messages_belong_to_the_tenant_that_wrote_them(pool):
    session = str(uuid.uuid4())
    async with get_tenant_cursor(TEST_TENANT_ID) as cur:
        await cur.execute(
            "INSERT INTO app.chat_messages (session_id, role, content) VALUES (%s, 'user', 'hello')",
            (session,),
        )
    query = "SELECT content FROM app.chat_messages WHERE session_id = %s"
    async with get_tenant_cursor(OTHER_TENANT_ID) as cur:
        await cur.execute(query, (session,))
        assert await cur.fetchall() == []
    async with get_tenant_cursor(TEST_TENANT_ID) as cur:
        await cur.execute(query, (session,))
        assert await cur.fetchall() == [("hello",)]
        await cur.execute("DELETE FROM app.chat_messages WHERE session_id = %s", (session,))


@pytest.mark.asyncio
async def test_every_table_has_a_forced_policy(pool):
    async with db.get_conn() as conn:
        cur = await conn.execute("""
            SELECT c.relname FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = 'app' AND c.relkind = 'r'
              AND NOT (c.relrowsecurity AND c.relforcerowsecurity
                       AND EXISTS (SELECT 1 FROM pg_policy p WHERE p.polrelid = c.oid))
            """)
        assert await cur.fetchall() == []


@pytest.mark.asyncio
async def test_settings_are_saved(pool):
    from types import SimpleNamespace

    from app.routes.settings import SettingsUpsert, get_settings, upsert_settings

    request = SimpleNamespace(
        state=SimpleNamespace(user={"tenantId": OTHER_TENANT_ID, "role": "admin"})
    )
    await upsert_settings(SettingsUpsert(settings={"rating_tier": "5tier"}), request)
    assert (await get_settings(request))["rating_tier"] == "5tier"
