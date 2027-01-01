-- ============================================================
-- 017_tenant_isolation.sql: one role and one rule for all tenant data
-- ============================================================
-- PostgreSQL skips row-level security for superusers, and the default database
-- user is one. get_tenant_cursor() therefore switches to rca_app for each
-- transaction. rca_app can't log in, and row-level security applies to it.

DO $$
BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'rca_app') THEN
    CREATE ROLE rca_app NOLOGIN;
  END IF;
  EXECUTE format('GRANT rca_app TO %I', current_user);
END
$$;

CREATE TABLE IF NOT EXISTS app.tenant_settings (
    tenant_id   UUID PRIMARY KEY REFERENCES app.tenants(id) ON DELETE CASCADE,
    settings    JSONB NOT NULL DEFAULT '{}',
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Chat rows take the tenant of the transaction that writes them. Rows written
-- before this script have no tenant, so nobody can read them through the app.
ALTER TABLE app.chat_messages ADD COLUMN IF NOT EXISTS tenant_id UUID
    DEFAULT NULLIF(current_setting('app.current_tenant_id', true), '')::UUID;
ALTER TABLE app.chat_telemetry ADD COLUMN IF NOT EXISTS tenant_id UUID
    DEFAULT NULLIF(current_setting('app.current_tenant_id', true), '')::UUID;

-- Tables with a tenant_id get the same policy. The others that hold tenant data
-- already have a policy that checks the assessment they belong to.
DO $$
DECLARE
  name TEXT;
BEGIN
  FOR name IN
    SELECT c.table_name
    FROM information_schema.columns c
    JOIN information_schema.tables t USING (table_schema, table_name)
    WHERE c.table_schema = 'app' AND c.column_name = 'tenant_id' AND t.table_type = 'BASE TABLE'
  LOOP
    EXECUTE format('ALTER TABLE app.%I ENABLE ROW LEVEL SECURITY', name);
    EXECUTE format('ALTER TABLE app.%I FORCE ROW LEVEL SECURITY', name);
    EXECUTE format('DROP POLICY IF EXISTS tenant_isolation ON app.%I', name);
    EXECUTE format(
      'CREATE POLICY tenant_isolation ON app.%I USING '
      '(tenant_id = NULLIF(current_setting(''app.current_tenant_id'', true), '''')::UUID)', name);
  END LOOP;
END
$$;

ALTER TABLE app.tenants ENABLE ROW LEVEL SECURITY;
ALTER TABLE app.tenants FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_isolation ON app.tenants;
CREATE POLICY tenant_isolation ON app.tenants
    USING (id = NULLIF(current_setting('app.current_tenant_id', true), '')::UUID);

GRANT USAGE ON SCHEMA app TO rca_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA app TO rca_app;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA app TO rca_app;
