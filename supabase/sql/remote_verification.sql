-- ============================================================================
-- NovelNexus Supabase Remote Database Read-Only Verification Script
-- For use in Supabase Dashboard SQL Editor only.
-- All queries are SELECT-only. No database changes are made.
-- ============================================================================

-- 1. Applied migration history (Alembic)
SELECT version_num FROM alembic_version;

-- 2. Required catalog tables and columns
SELECT
  table_name,
  column_name,
  data_type,
  is_nullable,
  column_default
FROM information_schema.columns
WHERE table_schema = 'public'
ORDER BY table_name, ordinal_position;

-- 3. Confirm user_auth_mapping existence
SELECT to_regclass('public.user_auth_mapping') AS user_auth_mapping_exists;

-- 4. RLS enabled status per table
SELECT
  relname AS table_name,
  relrowsecurity AS rls_enabled,
  relforcerowsecurity AS rls_forced
FROM pg_class
WHERE relnamespace = 'public'::regnamespace
  AND relkind = 'r'
ORDER BY relname;

-- 5. All RLS policies (catalog + user-owned tables)
SELECT
  polname AS policy_name,
  polrelid::regclass AS table_name,
  CASE polcmd
    WHEN 'r' THEN 'SELECT'
    WHEN 'a' THEN 'INSERT'
    WHEN 'w' THEN 'UPDATE'
    WHEN 'd' THEN 'DELETE'
    ELSE polcmd::text
  END AS command,
  pg_get_expr(polqual, polrelid) AS using_expression,
  pg_get_expr(polwithcheck, polrelid) AS with_check_expression
FROM pg_policy
WHERE polrelid::regclass::text LIKE 'public.%'
ORDER BY polrelid::regclass::text, polname;

-- 6. Table grants for anon and authenticated roles
SELECT
  grantee,
  table_name,
  privilege_type
FROM information_schema.role_table_grants
WHERE table_schema = 'public'
  AND grantee IN ('anon', 'authenticated')
ORDER BY grantee, table_name, privilege_type;

-- 7. fn_search_books existence and security mode
SELECT
  proname AS function_name,
  prosecdef AS security_definer,
  proconfig AS config
FROM pg_proc
WHERE proname = 'fn_search_books'
  AND pronamespace = 'public'::regnamespace;

-- 8. All public functions and their security mode
SELECT
  proname AS function_name,
  prosecdef AS security_definer
FROM pg_proc
WHERE pronamespace = 'public'::regnamespace
ORDER BY proname;

-- ============================================================================
-- End of verification script (read-only)
-- ============================================================================
