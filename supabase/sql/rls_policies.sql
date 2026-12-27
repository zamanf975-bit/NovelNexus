-- NovelNexus Supabase RLS Policies
-- READ-ONLY preparation: does not execute against production.
-- Execute only after explicit approval, in this order:
--   1. Create user_auth_mapping table (see user_auth_mapping.sql)
--   2. Enable RLS on each table
--   3. Create policies
--   4. Create public_users view (column-restricted read for users table)
--
-- Security model:
-- - Supabase Auth uses UUID identities (auth.uid()).
-- - Legacy users table uses integer IDs.
-- - user_auth_mapping links the two. RLS policies resolve auth.uid()
--   to the legacy integer ID via this mapping table.
-- - RLS is ROW-LEVEL only. It cannot restrict columns.
-- - The users table contains hashed_password, google_sub, auth_provider.
--   These must NEVER be readable via the anon key. A public_users view
--   exposes only legacy_user_id + username.
-- - Service-role key (Edge Functions only) bypasses all RLS. Never expose
--   it to the frontend (NEXT_PUBLIC_* vars).

-- ============================================================
-- 1. Enable RLS on all user-owned and catalog tables
-- ============================================================

ALTER TABLE books ENABLE ROW LEVEL SECURITY;
ALTER TABLE genres ENABLE ROW LEVEL SECURITY;
ALTER TABLE tags ENABLE ROW LEVEL SECURITY;
ALTER TABLE themes ENABLE ROW LEVEL SECURITY;
ALTER TABLE book_details ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_library_entries ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_preferred_genres ENABLE ROW LEVEL SECURITY;
ALTER TABLE users ENABLE ROW LEVEL SECURITY;

-- Junction tables are catalog metadata; public read is safe.
ALTER TABLE book_genres ENABLE ROW LEVEL SECURITY;
ALTER TABLE book_tags ENABLE ROW LEVEL SECURITY;
ALTER TABLE book_themes ENABLE ROW LEVEL SECURITY;

-- user_auth_mapping has its own policy (see user_auth_mapping.sql).

-- ============================================================
-- 2. Helper: current legacy user ID
-- ============================================================
-- RLS policies cannot call functions directly in USING clauses in some
-- PostgreSQL versions, so we inline the EXISTS subquery against
-- user_auth_mapping. This resolves auth.uid() (UUID) to legacy_user_id
-- (integer) for ownership checks.

-- ============================================================
-- 3. Public catalog tables — SELECT only, all rows
-- ============================================================

CREATE POLICY "books_public_select" ON books
    FOR SELECT USING (true);

CREATE POLICY "genres_public_select" ON genres
    FOR SELECT USING (true);

CREATE POLICY "tags_public_select" ON tags
    FOR SELECT USING (true);

CREATE POLICY "themes_public_select" ON themes
    FOR SELECT USING (true);

CREATE POLICY "book_details_public_select" ON book_details
    FOR SELECT USING (true);

CREATE POLICY "book_genres_public_select" ON book_genres
    FOR SELECT USING (true);

CREATE POLICY "book_tags_public_select" ON book_tags
    FOR SELECT USING (true);

CREATE POLICY "book_themes_public_select" ON book_themes
    FOR SELECT USING (true);

-- ============================================================
-- 4. users table — base table is NOT publicly readable.
--    Owner (resolved via mapping) can SELECT/UPDATE their own row.
--    No DELETE allowed.
--    hashed_password, google_sub, auth_provider are never exposed
--    via anon key because there is no public SELECT policy.
-- ============================================================

-- No public SELECT policy on base users table → default-deny.

CREATE POLICY "users_owner_select" ON users
    FOR SELECT USING (
        EXISTS (
            SELECT 1 FROM user_auth_mapping uam
            WHERE uam.supabase_auth_user_id = auth.uid()
              AND uam.legacy_user_id = users.id
        )
    );

CREATE POLICY "users_owner_update" ON users
    FOR UPDATE USING (
        EXISTS (
            SELECT 1 FROM user_auth_mapping uam
            WHERE uam.supabase_auth_user_id = auth.uid()
              AND uam.legacy_user_id = users.id
        )
    );

-- ============================================================
-- 5. Public column-restricted view for users (legacy id + username only)
-- ============================================================

-- CREATE VIEW public.users_public AS
--   SELECT id AS legacy_user_id, username FROM users;
--
-- GRANT SELECT ON public.users_public TO anon, authenticated;
--
-- Frontend lookups (e.g. "show username for book author") query the view,
-- never the base users table. hashed_password, google_sub, auth_provider
-- remain inaccessible via the anon key.

-- ============================================================
-- 6. User-owned tables — owner (auth.uid() → legacy_user_id) only
-- ============================================================

CREATE POLICY "user_profiles_owner_select" ON user_profiles
    FOR SELECT USING (
        EXISTS (
            SELECT 1 FROM user_auth_mapping uam
            WHERE uam.supabase_auth_user_id = auth.uid()
              AND uam.legacy_user_id = user_profiles.user_id
        )
    );

CREATE POLICY "user_profiles_owner_insert" ON user_profiles
    FOR INSERT WITH CHECK (
        EXISTS (
            SELECT 1 FROM user_auth_mapping uam
            WHERE uam.supabase_auth_user_id = auth.uid()
              AND uam.legacy_user_id = user_profiles.user_id
        )
    );

CREATE POLICY "user_profiles_owner_update" ON user_profiles
    FOR UPDATE USING (
        EXISTS (
            SELECT 1 FROM user_auth_mapping uam
            WHERE uam.supabase_auth_user_id = auth.uid()
              AND uam.legacy_user_id = user_profiles.user_id
        )
    );

CREATE POLICY "user_profiles_owner_delete" ON user_profiles
    FOR DELETE USING (
        EXISTS (
            SELECT 1 FROM user_auth_mapping uam
            WHERE uam.supabase_auth_user_id = auth.uid()
              AND uam.legacy_user_id = user_profiles.user_id
        )
    );

CREATE POLICY "user_library_entries_owner_select" ON user_library_entries
    FOR SELECT USING (
        EXISTS (
            SELECT 1 FROM user_auth_mapping uam
            WHERE uam.supabase_auth_user_id = auth.uid()
              AND uam.legacy_user_id = user_library_entries.user_id
        )
    );

CREATE POLICY "user_library_entries_owner_insert" ON user_library_entries
    FOR INSERT WITH CHECK (
        EXISTS (
            SELECT 1 FROM user_auth_mapping uam
            WHERE uam.supabase_auth_user_id = auth.uid()
              AND uam.legacy_user_id = user_library_entries.user_id
        )
    );

CREATE POLICY "user_library_entries_owner_update" ON user_library_entries
    FOR UPDATE USING (
        EXISTS (
            SELECT 1 FROM user_auth_mapping uam
            WHERE uam.supabase_auth_user_id = auth.uid()
              AND uam.legacy_user_id = user_library_entries.user_id
        )
    );

CREATE POLICY "user_library_entries_owner_delete" ON user_library_entries
    FOR DELETE USING (
        EXISTS (
            SELECT 1 FROM user_auth_mapping uam
            WHERE uam.supabase_auth_user_id = auth.uid()
              AND uam.legacy_user_id = user_library_entries.user_id
        )
    );

CREATE POLICY "user_preferred_genres_owner_select" ON user_preferred_genres
    FOR SELECT USING (
        EXISTS (
            SELECT 1 FROM user_auth_mapping uam
            WHERE uam.supabase_auth_user_id = auth.uid()
              AND uam.legacy_user_id = user_preferred_genres.user_id
        )
    );

CREATE POLICY "user_preferred_genres_owner_insert" ON user_preferred_genres
    FOR INSERT WITH CHECK (
        EXISTS (
            SELECT 1 FROM user_auth_mapping uam
            WHERE uam.supabase_auth_user_id = auth.uid()
              AND uam.legacy_user_id = user_preferred_genres.user_id
        )
    );

CREATE POLICY "user_preferred_genres_owner_delete" ON user_preferred_genres
    FOR DELETE USING (
        EXISTS (
            SELECT 1 FROM user_auth_mapping uam
            WHERE uam.supabase_auth_user_id = auth.uid()
              AND uam.legacy_user_id = user_preferred_genres.user_id
        )
    );

-- ============================================================
-- 7. Default-deny reminder
-- ============================================================
-- With RLS enabled and no matching policy, ALL access is denied.
-- Tables not listed above (e.g. alembic_version) have no policies
-- and are therefore inaccessible via the anon key by default.
