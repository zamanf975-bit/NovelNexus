"""Pre-create Supabase Auth users for NovelNexus legacy users.

One-time migration step (N6.11 Option B, Step 1): for every row in the
PostgreSQL `users` table, ensure a corresponding `auth.users` row exists
via the Supabase Admin API and link it in the `user_auth_mapping` table.

Default mode is DRY RUN: reports what would happen, writes nothing.
Writes require --execute.

Boundaries:
- Does not modify .env, schema, or any existing source files.
- Does not send emails or set real passwords (users set their own via recovery).
- Does not auto-link existing auth users by email alone (email match alone
  does not prove ownership; existing identities are left to
  edge-map-google-user or manual verification).
- Never logs the service-role key, any password, or full emails by default
  (emails are masked; use --show-emails to print them).
- No Git operations. No package installations.

Required environment variables:
    PG_USER, PG_PASSWORD, PG_HOST, PG_PORT, PG_DBNAME, PG_SSLMODE,
        PG_CONNECT_TIMEOUT  (PostgreSQL, same as database_postgres.py)

Auth lookup (default): read-only SELECT on auth.users through the
PostgreSQL connection. A dry-run needs only the PG credentials above and no
Supabase secret key.

    --auth-lookup admin   (optional) Read existing auth users via the
        Supabase Admin API instead. Requires additionally:
        SUPABASE_URL               (e.g. https://<project>.supabase.co)
        SUPABASE_SERVICE_ROLE_KEY  (service-role key; secret)

Usage:
    # Dry run (default) - reports, no writes (read-only auth.users via PG):
    python scripts/pre_create_supabase_users.py

    # Dry run using the Admin API instead (needs SUPABASE_*):
    python scripts/pre_create_supabase_users.py --auth-lookup admin

    # Execute (writes; uses the Admin API, needs SUPABASE_*):
    python scripts/pre_create_supabase_users.py --execute

Notes:
- New auth users are created with email_confirm: false and a random,
  discarded password. The user sets their real password via the native
  Supabase recovery flow (resetPasswordForEmail -> updateUser).
- Users without a usable email are skipped (cannot recover via email).
- Duplicate emails within the legacy users table are reported and skipped
  (the users table is expected to enforce email UNIQUE, but this guards
  against data issues).
"""

from __future__ import annotations

import argparse
import os
import re
import secrets
import sys
from typing import Any

PROJECT_ROOT = r"C:\Users\USER\Desktop\NovelNexus"
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import requests
from sqlalchemy import text

from backend.core.database_postgres import get_engine

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
SUPABASE_ADMIN_TIMEOUT = 30
PER_PAGE = 1000


def mask_email(email: str) -> str:
    """Mask the local part of an email for safe console output."""
    if "@" not in email:
        return "***"
    local, domain = email.split("@", 1)
    if len(local) <= 2:
        masked_local = local[0] + "***"
    else:
        masked_local = local[0] + "*" * (len(local) - 1)
    return f"{masked_local}@{domain}"


def load_legacy_users(engine) -> list[dict[str, Any]]:
    """Read all legacy users from PostgreSQL (ordered by id)."""
    with engine.connect() as conn:
        result = conn.execute(
            text(
                "SELECT id, username, email, auth_provider, is_active "
                "FROM users ORDER BY id"
            )
        )
        return [dict(row) for row in result.mappings()]


def load_existing_mappings(engine) -> dict[int, str]:
    """Read existing user_auth_mapping rows: legacy_id -> supabase uuid."""
    with engine.connect() as conn:
        result = conn.execute(
            text(
                "SELECT legacy_user_id, supabase_auth_user_id "
                "FROM user_auth_mapping"
            )
        )
        return {
            int(row["legacy_user_id"]): str(row["supabase_auth_user_id"])
            for row in result.mappings()
        }


def fetch_supabase_users(session: requests.Session, supabase_url: str) -> dict[str, str]:
    """Fetch all Supabase auth users and map lowercased email -> uuid.

    Paginates through the Admin API. Raises RuntimeError on HTTP errors
    (including credential problems, which abort the run early in main()).
    """
    base = supabase_url.rstrip("/")
    index: dict[str, str] = {}
    page = 1
    while True:
        resp = session.get(
            f"{base}/auth/v1/admin/users",
            params={"page": page, "per_page": PER_PAGE},
            timeout=SUPABASE_ADMIN_TIMEOUT,
        )
        if resp.status_code != 200:
            raise RuntimeError(
                f"Supabase Admin list users failed: HTTP {resp.status_code}: "
                f"{resp.text[:200]}"
            )
        payload = resp.json()
        if isinstance(payload, list):
            users = payload
            total = None
        else:
            users = payload.get("users") or payload.get("data") or []
            total = payload.get("total")
        for user in users:
            email = (user.get("email") or "").strip().lower()
            uid = user.get("id")
            if email and uid:
                index[email] = str(uid)
        if total is not None and page * PER_PAGE >= total:
            break
        if len(users) < PER_PAGE:
            break
        page += 1
    return index


def fetch_supabase_users_from_db(engine) -> dict[str, str]:
    """Read-only lookup of existing Supabase auth users via PostgreSQL
    (SELECT on auth.users). Maps lowercased email -> uuid.

    Avoids needing the Supabase service-role key for dry-runs. Creates,
    modifies, and deletes nothing.
    """
    index: dict[str, str] = {}
    with engine.connect() as conn:
        result = conn.execute(text("SELECT id, email FROM auth.users"))
        for row in result.mappings():
            email = (row["email"] or "").strip().lower()
            uid = row["id"]
            if email and uid:
                index[email] = str(uid)
    return index


def create_supabase_user(
    session: requests.Session, supabase_url: str, email: str
) -> str:
    """Create a Supabase auth user with email_confirm false and a random
    discarded password. Returns the new user id."""
    base = supabase_url.rstrip("/")
    random_password = secrets.token_urlsafe(32)
    resp = session.post(
        f"{base}/auth/v1/admin/users",
        json={
            "email": email,
            "password": random_password,
            "email_confirm": False,
        },
        timeout=SUPABASE_ADMIN_TIMEOUT,
    )
    if resp.status_code not in (200, 201):
        raise RuntimeError(
            f"Supabase Admin create user failed: HTTP {resp.status_code}: "
            f"{resp.text[:200]}"
        )
    user = resp.json()
    uid = user.get("id")
    if not uid:
        raise RuntimeError("Supabase Admin create user response missing 'id'")
    return str(uid)


def delete_supabase_user(
    session: requests.Session, supabase_url: str, user_id: str
) -> None:
    """Delete a Supabase auth user (best-effort orphan cleanup)."""
    base = supabase_url.rstrip("/")
    resp = session.delete(
        f"{base}/auth/v1/admin/users/{user_id}",
        timeout=SUPABASE_ADMIN_TIMEOUT,
    )
    if resp.status_code not in (200, 204):
        raise RuntimeError(
            f"Supabase Admin delete user failed: HTTP {resp.status_code}: "
            f"{resp.text[:200]}"
        )


def insert_mapping(engine, legacy_id: int, supabase_uid: str) -> bool:
    """Insert a mapping row. Returns True if inserted, False if it already
    existed (ON CONFLICT DO NOTHING)."""
    with engine.begin() as conn:
        result = conn.execute(
            text(
                "INSERT INTO user_auth_mapping "
                "(legacy_user_id, supabase_auth_user_id) "
                "VALUES (:legacy_id, :supabase_uid) "
                "ON CONFLICT DO NOTHING"
            ),
            {"legacy_id": legacy_id, "supabase_uid": supabase_uid},
        )
        return result.rowcount > 0


def build_plan(
    legacy_users: list[dict[str, Any]],
    auth_index: dict[str, str],
    existing_mappings: dict[int, str],
) -> list[dict[str, Any]]:
    """Build a pure list of planned actions per legacy user.

    Action types:
      create             - auth user missing, safe to create + map
      already_mapped     - auth user exists and mapping exists (no-op)
      needs_link         - auth user exists, no mapping (manual/Google only)
      skip_no_email      - legacy user has no usable email
      skip_duplicate     - duplicate email within legacy users table
    """
    plan: list[dict[str, Any]] = []
    seen_emails: set[str] = set()

    for user in legacy_users:
        legacy_id = int(user["id"])
        raw_email = user.get("email")
        email = (raw_email or "").strip()
        email_key = email.lower()

        if not email or not EMAIL_RE.match(email):
            plan.append(
                {
                    "type": "skip_no_email",
                    "legacy_id": legacy_id,
                    "username": user.get("username"),
                    "email": email or None,
                    "auth_provider": user.get("auth_provider"),
                    "reason": "no usable email for password recovery",
                }
            )
            continue

        if email_key in seen_emails:
            plan.append(
                {
                    "type": "skip_duplicate",
                    "legacy_id": legacy_id,
                    "username": user.get("username"),
                    "email": email,
                    "auth_provider": user.get("auth_provider"),
                    "reason": "duplicate email within legacy users table",
                }
            )
            continue
        seen_emails.add(email_key)

        if legacy_id in existing_mappings:
            plan.append(
                {
                    "type": "already_mapped",
                    "legacy_id": legacy_id,
                    "email": email,
                    "auth_provider": user.get("auth_provider"),
                    "supabase_uid": existing_mappings[legacy_id],
                }
            )
            continue

        if email_key in auth_index:
            plan.append(
                {
                    "type": "needs_link",
                    "legacy_id": legacy_id,
                    "email": email,
                    "auth_provider": user.get("auth_provider"),
                    "supabase_uid": auth_index[email_key],
                    "reason": (
                        "auth user exists but is not mapped; "
                        "manual or Google linking required (no auto-link)"
                    ),
                }
            )
            continue

        plan.append(
            {
                "type": "create",
                "legacy_id": legacy_id,
                "username": user.get("username"),
                "email": email,
                "auth_provider": user.get("auth_provider"),
                "is_active": user.get("is_active"),
            }
        )

    return plan


def print_plan(plan: list[dict[str, Any]], show_emails: bool) -> None:
    """Print the plan to stdout."""
    counts: dict[str, int] = {}
    for action in plan:
        kind = action["type"]
        counts[kind] = counts.get(kind, 0) + 1

        email = action.get("email")
        display_email = email if (show_emails and email) else (
            mask_email(email) if email else "<none>"
        )
        legacy_id = action["legacy_id"]
        provider = action.get("auth_provider") or "-"

        if kind == "create":
            print(
                f"[CREATE]   legacy_id={legacy_id} "
                f"email={display_email} (provider={provider}) "
                f"-> would create auth user + mapping"
            )
        elif kind == "already_mapped":
            print(
                f"[MAPPED]   legacy_id={legacy_id} "
                f"email={display_email} (provider={provider}) "
                f"-> already mapped to {action['supabase_uid']}"
            )
        elif kind == "needs_link":
            print(
                f"[LINK]     legacy_id={legacy_id} "
                f"email={display_email} (provider={provider}) "
                f"-> auth user exists, NOT mapped; needs manual/Google link"
            )
        elif kind == "skip_no_email":
            print(
                f"[SKIP]     legacy_id={legacy_id} "
                f"username={action.get('username')} "
                f"-> no usable email"
            )
        elif kind == "skip_duplicate":
            print(
                f"[SKIP]     legacy_id={legacy_id} "
                f"email={display_email} "
                f"-> duplicate email within legacy users table"
            )

    print()
    print("Summary:")
    for kind in (
        "create",
        "already_mapped",
        "needs_link",
        "skip_no_email",
        "skip_duplicate",
    ):
        if kind in counts:
            print(f"  {kind}: {counts[kind]}")
    print(f"  total planned: {len(plan)}")


def execute_plan(
    engine,
    session: requests.Session,
    supabase_url: str,
    plan: list[dict[str, Any]],
) -> dict[str, int]:
    """Execute only the 'create' actions. Other actions are no-ops here
    (needs_link is reported for manual handling, never auto-linked).

    Returns per-action-type counts, including 'created', 'mapping_exists',
    'created_failed', and 'cleanup_failed'.
    """
    counts = {
        "created": 0,
        "mapping_exists": 0,
        "created_failed": 0,
        "cleanup_failed": 0,
        "skipped_non_create": 0,
    }

    for action in plan:
        kind = action["type"]
        if kind != "create":
            counts["skipped_non_create"] += 1
            continue

        legacy_id = action["legacy_id"]
        email = action["email"]

        try:
            supabase_uid = create_supabase_user(session, supabase_url, email)
        except Exception as exc:  # noqa: BLE001 - report and continue
            print(f"[FAIL]     legacy_id={legacy_id} create auth user: {exc}")
            counts["created_failed"] += 1
            continue

        try:
            inserted = insert_mapping(engine, legacy_id, supabase_uid)
        except Exception as exc:  # noqa: BLE001 - report and clean up
            print(
                f"[FAIL]     legacy_id={legacy_id} insert mapping: {exc} "
                f"(cleaning up created auth user {supabase_uid})"
            )
            counts["created_failed"] += 1
            try:
                delete_supabase_user(session, supabase_url, supabase_uid)
            except Exception as cleanup_exc:  # noqa: BLE001
                print(
                    f"[WARN]     legacy_id={legacy_id} cleanup failed: "
                    f"{cleanup_exc} (orphan auth user {supabase_uid})"
                )
                counts["cleanup_failed"] += 1
            continue

        if inserted:
            print(
                f"[CREATED]  legacy_id={legacy_id} "
                f"email={mask_email(email)} -> auth user {supabase_uid} + mapping"
            )
            counts["created"] += 1
        else:
            # Mapping already existed (race or prior partial run). The created
            # auth user is an orphan; remove it to keep state consistent.
            print(
                f"[CONFLICT] legacy_id={legacy_id} mapping already exists; "
                f"removing orphan auth user {supabase_uid}"
            )
            counts["mapping_exists"] += 1
            try:
                delete_supabase_user(session, supabase_url, supabase_uid)
            except Exception as cleanup_exc:  # noqa: BLE001
                print(
                    f"[WARN]     legacy_id={legacy_id} cleanup failed: "
                    f"{cleanup_exc} (orphan auth user {supabase_uid})"
                )
                counts["cleanup_failed"] += 1

    return counts


def missing_env(use_admin: bool, env: dict[str, str] | None = None) -> list[str]:
    """Return required env var names that are missing/empty.

    PG_USER/PG_PASSWORD are always required. SUPABASE_URL and
    SUPABASE_SERVICE_ROLE_KEY are required only when use_admin is True.
    """
    env = os.environ if env is None else env
    required = ["PG_USER", "PG_PASSWORD"]
    if use_admin:
        required += ["SUPABASE_URL", "SUPABASE_SERVICE_ROLE_KEY"]
    return [name for name in required if not env.get(name)]


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Pre-create Supabase Auth users for NovelNexus legacy users"
    )
    parser.add_argument(
        "--execute",
        action="store_true",
        help="Actually create Supabase auth users and insert mapping rows "
        "(default is dry-run, no writes)",
    )
    parser.add_argument(
        "--auth-lookup",
        choices=["db", "admin"],
        default="db",
        help="How to read existing Supabase auth users: 'db' (default, "
        "read-only auth.users via PostgreSQL, needs only PG credentials) "
        "or 'admin' (Supabase Admin API, needs SUPABASE_URL + "
        "SUPABASE_SERVICE_ROLE_KEY). --execute always uses the Admin API "
        "because creating/deleting auth users requires it.",
    )
    parser.add_argument(
        "--show-emails",
        action="store_true",
        help="Print full emails (default masks the local part)",
    )
    args = parser.parse_args()

    # Execute always needs the Admin API (create/delete auth users).
    use_admin = args.execute or args.auth_lookup == "admin"

    missing = missing_env(use_admin)
    if missing:
        print("ERROR: Missing required environment variables:")
        for name in missing:
            print(f"  {name}")
        print(
            "PG_USER/PG_PASSWORD are always required (PostgreSQL). "
            "SUPABASE_URL / SUPABASE_SERVICE_ROLE_KEY are required only "
            "for --auth-lookup admin or --execute (Supabase Admin API)."
        )
        sys.exit(1)

    try:
        engine = get_engine()
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR: Failed to create PostgreSQL engine: {exc}")
        sys.exit(1)

    session = None
    supabase_url = None
    if use_admin:
        supabase_url = os.environ["SUPABASE_URL"]
        service_key = os.environ["SUPABASE_SERVICE_ROLE_KEY"]
        session = requests.Session()
        session.headers.update(
            {
                "Authorization": f"Bearer {service_key}",
                "apikey": service_key,
                "Content-Type": "application/json",
            }
        )

    try:
        legacy_users = load_legacy_users(engine)
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR: Failed to read legacy users from PostgreSQL: {exc}")
        sys.exit(1)

    existing_mappings = load_existing_mappings(engine)

    print("=== NovelNexus Supabase Auth Pre-creation ===")
    print(f"Mode: {'EXECUTE (writes)' if args.execute else 'DRY RUN (no writes)'}")
    print(f"Legacy users in PostgreSQL: {len(legacy_users)}")
    print(f"Existing mappings: {len(existing_mappings)}")
    print()

    # Fetch the full auth user index (read-only). A failure here aborts
    # before any writes, so bad credentials/permissions are caught early.
    try:
        if use_admin:
            auth_index = fetch_supabase_users(session, supabase_url)
            source = "Supabase Admin API"
        else:
            auth_index = fetch_supabase_users_from_db(engine)
            source = "auth.users (read-only PostgreSQL)"
        print(f"Supabase auth users fetched via {source}: {len(auth_index)}")
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR: Failed to fetch Supabase auth users: {exc}")
        if not use_admin:
            print(
                "Hint: if the direct auth.users read is not permitted, "
                "re-run with --auth-lookup admin and provide "
                "SUPABASE_URL / SUPABASE_SERVICE_ROLE_KEY."
            )
        sys.exit(1)
    print()

    plan = build_plan(legacy_users, auth_index, existing_mappings)
    print_plan(plan, show_emails=args.show_emails)
    print()

    if not args.execute:
        print("This was a dry run. Re-run with --execute to perform changes.")
        return

    print("EXECUTE MODE: creating auth users and inserting mapping rows...")
    print("Ensure you have a backup and understand the implications.")
    print()
    counts = execute_plan(engine, session, supabase_url, plan)
    print()
    print("Execute summary:")
    print(f"  created: {counts['created']}")
    print(f"  mapping already existed (cleaned up orphan): {counts['mapping_exists']}")
    print(f"  create failed: {counts['created_failed']}")
    print(f"  cleanup failed (orphan may remain): {counts['cleanup_failed']}")
    print(f"  skipped non-create actions: {counts['skipped_non_create']}")
    print()
    print(
        "Reminder: 'needs_link' users were not auto-linked. Link them via "
        "edge-map-google-user or manual verification."
    )


if __name__ == "__main__":
    main()