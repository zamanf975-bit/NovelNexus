-- NovelNexus Supabase Identity Mapping
-- READ-ONLY preparation: does not execute against production.
-- Execute only after explicit approval.
--
-- Problem: Supabase Auth uses UUID identities (auth.users.id), but the
-- legacy NovelNexus users table uses integer IDs. All foreign keys
-- (user_profiles.user_id, user_library_entries.user_id, etc.) reference
-- the integer legacy users.id.
--
-- Solution: A mapping table linking auth.users.id (UUID) to legacy
-- users.id (integer). This is the single source of truth for resolving
-- the current Supabase Auth user to their legacy records.

-- ============================================================
-- 1. user_auth_mapping table
-- ============================================================

CREATE TABLE IF NOT EXISTS user_auth_mapping (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    legacy_user_id INTEGER NOT NULL UNIQUE,
    supabase_auth_user_id UUID NOT NULL UNIQUE,
    migration_jti TEXT DEFAULT NULL,
    migration_expires_at TIMESTAMPTZ DEFAULT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Index for fast lookup by Supabase Auth UUID (used in RLS policies)
CREATE INDEX IF NOT EXISTS idx_user_auth_mapping_auth_id
    ON user_auth_mapping(supabase_auth_user_id);

-- Index for fast lookup by legacy integer ID
CREATE INDEX IF NOT EXISTS idx_user_auth_mapping_legacy_id
    ON user_auth_mapping(legacy_user_id);

-- Index for fast lookup by migration JTI (single-use token replay prevention).
-- UNIQUE to prevent duplicate JTIs at the database level (defense in depth).
-- Partial index: only non-null JTIs are indexed.
CREATE UNIQUE INDEX IF NOT EXISTS idx_user_auth_mapping_migration_jti_unique
    ON user_auth_mapping(migration_jti)
    WHERE migration_jti IS NOT NULL;

-- ============================================================
-- 2. Enable RLS on mapping table
-- ============================================================

ALTER TABLE user_auth_mapping ENABLE ROW LEVEL SECURITY;

-- Owner can read their own mapping (by supabase_auth_user_id = auth.uid())
CREATE POLICY "user_auth_mapping_owner_select" ON user_auth_mapping
    FOR SELECT USING (supabase_auth_user_id = auth.uid());

-- No INSERT/UPDATE/DELETE via anon key. Edge Functions (service-role)
-- manage this table directly.

-- ============================================================
-- 3. notes
-- ============================================================
-- - legacy_user_id is the integer PK from the legacy users table.
-- - supabase_auth_user_id is auth.users.id (UUID) from Supabase Auth.
-- - migration_jti / migration_expires_at support single-use migration tokens
--   for legacy password migration (see edge-auth-verify / edge-complete-migration).
-- - This table must be populated as legacy users complete migration:
--   insert one row per migrated user linking their legacy id to their
--   Supabase Auth uuid.
