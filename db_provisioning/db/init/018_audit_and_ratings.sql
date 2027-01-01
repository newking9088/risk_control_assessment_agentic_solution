-- ============================================================
-- 018_audit_and_ratings.sql
-- ============================================================
-- The sign-in service gives people text IDs, not UUIDs.
ALTER TABLE app.audit_logs ALTER COLUMN actor_id TYPE TEXT;
ALTER TABLE app.approvals  ALTER COLUMN requested_by TYPE TEXT;
ALTER TABLE app.approvals  ALTER COLUMN reviewed_by TYPE TEXT;

-- Step 4 explains its rating here. It used to replace the risk statement from step 3.
ALTER TABLE app.assessment_risks ADD COLUMN IF NOT EXISTS inherent_rationale TEXT;

-- The application can add to the audit log and read it, but not change or remove a row.
REVOKE UPDATE, DELETE ON app.audit_logs FROM rca_app;
