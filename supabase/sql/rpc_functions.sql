-- NovelNexus Supabase PostgreSQL Functions (RPC)
-- READ-ONLY preparation: does not execute against production.
-- Execute only after explicit approval, after user_auth_mapping.sql and
-- rls_policies.sql have been applied.
--
-- Security model:
-- - Read-only functions use SECURITY INVOKER (respect RLS) and derive
--   user identity from auth.uid() resolved through user_auth_mapping.
--   EXECUTE is granted to PUBLIC (needed for anon/authenticated roles).
-- - Write functions use SECURITY DEFINER only where the anon key cannot
--   write directly. They explicitly check auth.uid() maps to p_user_id
--   before mutating data. EXECUTE is REVOKED from PUBLIC/anon/authenticated;
--   only service-role (Edge Functions) can call them.
-- - All functions set search_path = '' (empty) and fully qualify all
--   database objects to prevent search_path hijacking.
-- - Recommendation scoring stays in Edge Functions (TypeScript).

-- ============================================================
-- Helper: resolve current Supabase Auth user to legacy integer ID
-- ============================================================

CREATE OR REPLACE FUNCTION public.fn_current_legacy_user_id()
RETURNS INTEGER
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $$
DECLARE
    v_legacy_id INTEGER;
BEGIN
    SELECT uam.legacy_user_id INTO v_legacy_id
    FROM public.user_auth_mapping uam
    WHERE uam.supabase_auth_user_id = auth.uid();

    IF v_legacy_id IS NULL THEN
        RAISE EXCEPTION 'No legacy user mapping found for current Supabase Auth user';
    END IF;

    RETURN v_legacy_id;
END;
$$;

-- ============================================================
-- 1. fn_get_user_library — caller's own library (SECURITY INVOKER)
-- ============================================================

CREATE OR REPLACE FUNCTION public.fn_get_user_library()
RETURNS TABLE (
    book_id integer,
    status text,
    rating smallint,
    chapters_read integer,
    date_added timestamptz,
    updated_at timestamptz,
    personal_notes text,
    book_id_out integer,
    title text,
    author text,
    description text,
    source text,
    external_id text,
    cover_url text,
    tone text,
    pacing text,
    length_category text,
    genres text[],
    themes text[],
    tags text[]
)
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $$
DECLARE
    v_legacy_id INTEGER := public.fn_current_legacy_user_id();
BEGIN
    RETURN QUERY
    SELECT
        ule.book_id,
        ule.status,
        ule.rating,
        ule.chapters_read,
        ule.date_added,
        ule.updated_at,
        ule.personal_notes,
        b.id,
        b.title,
        b.author,
        b.description,
        b.source,
        b.external_id,
        b.cover_url,
        b.tone,
        b.pacing,
        b.length_category,
        COALESCE(
            (SELECT array_agg(g.name) FROM public.book_genres bg
             JOIN public.genres g ON g.id = bg.genre_id
             WHERE bg.book_id = b.id), ARRAY[]::text[]
        ) AS genres,
        COALESCE(
            (SELECT array_agg(t.name) FROM public.book_themes bt
             JOIN public.themes t ON t.id = bt.theme_id
             WHERE bt.book_id = b.id), ARRAY[]::text[]
        ) AS themes,
        COALESCE(
            (SELECT array_agg(tg.name) FROM public.book_tags btg
             JOIN public.tags tg ON tg.id = btg.tag_id
             WHERE btg.book_id = b.id), ARRAY[]::text[]
        ) AS tags
    FROM public.user_library_entries ule
    JOIN public.books b ON b.id = ule.book_id
    WHERE ule.user_id = v_legacy_id
    ORDER BY ule.date_added DESC;
END;
$$;

-- ============================================================
-- 2. fn_search_books — full-text search (SECURITY INVOKER)
--    personal_status derived from caller's legacy user ID
-- ============================================================

CREATE OR REPLACE FUNCTION public.fn_search_books(
    p_query text,
    p_limit integer DEFAULT 20
)
RETURNS TABLE (
    id integer,
    title text,
    author text,
    description text,
    source text,
    external_id text,
    cover_url text,
    tone text,
    pacing text,
    length_category text,
    genres text[],
    themes text[],
    tags text[],
    personal_status text,
    rank float8
)
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $$
DECLARE
    v_legacy_id INTEGER := public.fn_current_legacy_user_id();
BEGIN
    RETURN QUERY
    SELECT
        b.id,
        b.title,
        b.author,
        b.description,
        b.source,
        b.external_id,
        b.cover_url,
        b.tone,
        b.pacing,
        b.length_category,
        COALESCE(
            (SELECT array_agg(g.name) FROM public.book_genres bg
             JOIN public.genres g ON g.id = bg.genre_id
             WHERE bg.book_id = b.id), ARRAY[]::text[]
        ) AS genres,
        COALESCE(
            (SELECT array_agg(t.name) FROM public.book_themes bt
             JOIN public.themes t ON t.id = bt.theme_id
             WHERE bt.book_id = b.id), ARRAY[]::text[]
        ) AS themes,
        COALESCE(
            (SELECT array_agg(tg.name) FROM public.book_tags btg
             JOIN public.tags tg ON tg.id = btg.tag_id
             WHERE btg.book_id = b.id), ARRAY[]::text[]
        ) AS tags,
        ule.status AS personal_status,
        ts_rank_cd(to_tsvector('english', coalesce(b.title, '') || ' ' ||
                               coalesce(b.author, '') || ' ' ||
                               coalesce(b.description, '')),
                   plainto_tsquery('english', p_query)) AS rank
    FROM public.books b
    LEFT JOIN public.user_library_entries ule
        ON ule.book_id = b.id AND ule.user_id = v_legacy_id
    WHERE to_tsvector('english', coalesce(b.title, '') || ' ' ||
                       coalesce(b.author, '') || ' ' ||
                       coalesce(b.description, ''))
          @@ plainto_tsquery('english', p_query)
    ORDER BY rank DESC, b.id DESC
    LIMIT p_limit;
END;
$$;

-- ============================================================
-- 3. fn_get_user_preferences — caller's own preferences (SECURITY INVOKER)
-- ============================================================

CREATE OR REPLACE FUNCTION public.fn_get_user_preferences()
RETURNS TABLE (
    user_id integer,
    preferred_language text,
    reading_preferences jsonb,
    preferred_genres text[]
)
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = ''
AS $$
DECLARE
    v_legacy_id INTEGER := public.fn_current_legacy_user_id();
BEGIN
    RETURN QUERY
    SELECT
        up.user_id,
        up.preferred_language,
        up.reading_preferences,
        COALESCE(
            (SELECT array_agg(g.name) FROM public.user_preferred_genres upg
             JOIN public.genres g ON g.id = upg.genre_id
             WHERE upg.user_id = up.user_id), ARRAY[]::text[]
        ) AS preferred_genres
    FROM public.user_profiles up
    WHERE up.user_id = v_legacy_id;
END;
$$;

-- ============================================================
-- 4. fn_create_profile — create/update caller's profile (SECURITY DEFINER)
--    Writes to user_profiles which the anon key cannot write directly.
--    Explicitly checks auth.uid() maps to p_user_id before mutating.
--    EXECUTE revoked from PUBLIC/anon/authenticated; service-role only.
-- ============================================================

CREATE OR REPLACE FUNCTION public.fn_create_profile(
    p_user_id integer,
    p_preferred_language text DEFAULT 'en',
    p_display_name text DEFAULT NULL,
    p_bio text DEFAULT NULL
)
RETURNS TABLE (
    user_id integer,
    preferred_language text,
    display_name text,
    bio text,
    created_at timestamptz
)
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $$
DECLARE
    v_legacy_id INTEGER := public.fn_current_legacy_user_id();
BEGIN
    -- Explicit ownership check: client cannot create another user's profile.
    IF p_user_id <> v_legacy_id THEN
        RAISE EXCEPTION 'Cannot create profile for another user';
    END IF;

    INSERT INTO public.user_profiles (user_id, preferred_language, display_name, bio)
    VALUES (p_user_id, p_preferred_language, p_display_name, p_bio)
    ON CONFLICT (user_id) DO UPDATE
        SET preferred_language = COALESCE(EXCLUDED.preferred_language, public.user_profiles.preferred_language),
            display_name = COALESCE(EXCLUDED.display_name, public.user_profiles.display_name),
            bio = COALESCE(EXCLUDED.bio, public.user_profiles.bio),
            updated_at = now()
    RETURNING user_id, preferred_language, display_name, bio, created_at;
END;
$$;

-- ============================================================
-- 5. fn_add_preferred_genre — add genre to caller's preferences (SECURITY DEFINER)
--    Writes to user_preferred_genres which the anon key cannot write directly.
--    Explicitly checks auth.uid() maps to p_user_id before mutating.
--    EXECUTE revoked from PUBLIC/anon/authenticated; service-role only.
-- ============================================================

CREATE OR REPLACE FUNCTION public.fn_add_preferred_genre(p_user_id integer, p_genre_name text)
RETURNS TABLE (
    user_id integer,
    genre_id integer,
    genre_name text
)
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $$
DECLARE
    v_genre_id integer;
    v_legacy_id INTEGER := public.fn_current_legacy_user_id();
BEGIN
    -- Explicit ownership check.
    IF p_user_id <> v_legacy_id THEN
        RAISE EXCEPTION 'Cannot add preferred genre for another user';
    END IF;

    -- Look up or create the genre term
    SELECT id INTO v_genre_id FROM public.genres WHERE name = p_genre_name;
    IF v_genre_id IS NULL THEN
        INSERT INTO public.genres (name, slug)
        VALUES (p_genre_name, lower(regexp_replace(p_genre_name, '[^\w-]+', '-', 'g')))
        RETURNING id INTO v_genre_id;
    END IF;

    INSERT INTO public.user_preferred_genres (user_id, genre_id)
    VALUES (p_user_id, v_genre_id)
    ON CONFLICT (user_id, genre_id) DO NOTHING
    RETURNING p_user_id AS user_id, v_genre_id AS genre_id, p_genre_name AS genre_name;
END;
$$;

-- ============================================================
-- 6. fn_consume_migration_token — atomic single-use token consumption
--    Validates JTI, checks expiry, consumes it atomically, returns
--    legacy_user_id and supabase_auth_user_id.
--    Uses UPDATE ... RETURNING to prevent concurrent replay.
--    EXECUTE revoked from PUBLIC/anon/authenticated; service-role only.
-- ============================================================

CREATE OR REPLACE FUNCTION public.fn_consume_migration_token(p_jti text)
RETURNS TABLE (
    legacy_user_id integer,
    supabase_auth_user_id uuid
)
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = ''
AS $$
BEGIN
    -- Atomic consume: lock the row, verify JTI is active and not expired,
    -- then clear it in the same transaction. Prevents concurrent replay.
    UPDATE public.user_auth_mapping
    SET migration_jti = NULL,
        migration_expires_at = NULL
    WHERE migration_jti = p_jti
      AND migration_jti IS NOT NULL
      AND migration_expires_at > now()
    RETURNING legacy_user_id, supabase_auth_user_id
    INTO legacy_user_id, supabase_auth_user_id;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Invalid, expired, or already-used migration token';
    END IF;

    RETURN;
END;
$$;

-- ============================================================
-- Permissions: SECURITY INVOKER functions are callable by anon/authenticated
-- via the Data API / RPC (EXECUTE granted to PUBLIC by default).
-- SECURITY DEFINER functions are restricted to service-role only.
-- ============================================================

REVOKE EXECUTE ON FUNCTION public.fn_create_profile(integer, text, text, text) FROM PUBLIC;
REVOKE EXECUTE ON FUNCTION public.fn_create_profile(integer, text, text, text) FROM anon;
REVOKE EXECUTE ON FUNCTION public.fn_create_profile(integer, text, text, text) FROM authenticated;

REVOKE EXECUTE ON FUNCTION public.fn_add_preferred_genre(integer, text) FROM PUBLIC;
REVOKE EXECUTE ON FUNCTION public.fn_add_preferred_genre(integer, text) FROM anon;
REVOKE EXECUTE ON FUNCTION public.fn_add_preferred_genre(integer, text) FROM authenticated;

REVOKE EXECUTE ON FUNCTION public.fn_consume_migration_token(text) FROM PUBLIC;
REVOKE EXECUTE ON FUNCTION public.fn_consume_migration_token(text) FROM anon;
REVOKE EXECUTE ON FUNCTION public.fn_consume_migration_token(text) FROM authenticated;

-- ============================================================
-- Notes
-- ============================================================
-- - SECURITY INVOKER functions respect RLS; the caller (anon key) is
--   subject to the same row-level restrictions as a direct query.
-- - SECURITY DEFINER functions are used only for writes that bypass RLS.
--   Each one checks auth.uid() = p_user_id before mutating data.
-- - search_path is set to '' (empty) to prevent function hijacking via
--   temporary objects in pg_temp or other schemas.
-- - All database objects are fully qualified (public.table_name).
-- - No function accepts a client-supplied user_id without an ownership
--   check. This prevents cross-user data access.
-- - fn_current_legacy_user_id raises an exception if no mapping exists,
--   which correctly blocks unmigrated users from accessing their data
--   until they complete the password migration flow.
-- - fn_consume_migration_token uses UPDATE ... RETURNING with a WHERE
--   clause that checks JTI presence and expiry in a single atomic
--   operation, preventing concurrent replay attacks.
-- - EXECUTE on all SECURITY DEFINER functions is revoked from PUBLIC,
--   anon, and authenticated. Only service-role (Edge Functions) can call
--   them.
-- - A failed password update does not leave the account unusable: the
--   JTI is consumed atomically, but the user can request a new migration
--   token by re-verifying their legacy email via edge-auth-verify.
