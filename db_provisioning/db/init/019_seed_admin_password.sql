-- ============================================================
-- 019_seed_admin_password.sql
-- ============================================================
-- 015 saved a bcrypt password, which the sign-in service can't read, so the admin login
-- failed. auth-service/src/seed.ts sets every demo password in the right format.
DELETE FROM auth.account WHERE id = 'seed_admin_account_001';
