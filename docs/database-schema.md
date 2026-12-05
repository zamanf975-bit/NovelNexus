# NovelNexus database schema

This document describes the schema represented by SQLAlchemy models and Alembic
revisions `0001_baseline` through `0003_structured_book_metadata`. It contains
11 application tables and Alembic's `alembic_version` table, for 12 tables
managed in the current database.

The column types below use SQLAlchemy names (`Integer`, `String`, `DateTime`,
and so on). On MySQL, these map to integer, `VARCHAR`, `DATETIME`, `TEXT`,
`JSON`, and related MySQL types. Primary-key integer identifiers use
auto-increment where shown. `NULL` indicates a nullable column. Unless marked
as a server default, defaults such as `is_active`, `preferred_language`, and
`books.source` are applied by the Python/SQLAlchemy application, not by MySQL.

## Tables

### `users`

Account identity and authentication records. Passwords are stored as hashes.

| Column | Type | Null | Key / default / constraint |
| --- | --- | --- | --- |
| `id` | Integer | No | Primary key; auto-increment |
| `username` | String(50) | No | Unique index `ix_users_username` |
| `email` | String(255) | No | Unique index `ix_users_email` |
| `hashed_password` | String(255) | No | Password hash |
| `is_active` | Boolean | No | SQLAlchemy application default `True`; **no server default** |
| `created_at` | DateTime | No | Server default `CURRENT_TIMESTAMP` |

### `user_profiles`

At most one profile per user. Preferred genres are normalized through
`user_preferred_genres`; other structured preferences are kept as JSON.

| Column | Type | Null | Key / default / constraint |
| --- | --- | --- | --- |
| `user_id` | Integer | No | Primary key; FK to `users.id`, `ON DELETE CASCADE` |
| `display_name` | String(100) | Yes | — |
| `bio` | Text | Yes | — |
| `preferred_language` | String(10) | No | SQLAlchemy application default `en`; no server default |
| `reading_preferences` | JSON | Yes | Themes, tones, pacing, length, and content-to-avoid preferences |
| `created_at` | DateTime | No | Server default `CURRENT_TIMESTAMP` |
| `updated_at` | DateTime | No | Server default `CURRENT_TIMESTAMP`; SQLAlchemy updates it on ORM updates |

### `books`

The shared catalog record. User-specific reading state belongs in
`user_library_entries`, not in the legacy `books.status` column.

| Column | Type | Null | Key / default / constraint |
| --- | --- | --- | --- |
| `id` | Integer | No | Primary key; auto-increment; index `ix_books_id` |
| `title` | String(255) | No | Index `ix_books_title` |
| `author` | String(255) | Yes | — |
| `description` | Text | Yes | — |
| `source` | String(100) | No | SQLAlchemy application default `manual`; no server default |
| `external_id` | String(255) | Yes | — |
| `cover_url` | String(500) | Yes | — |
| `status` | String(30) | Yes | Legacy value retained; not personal reading state |
| `created_at` | DateTime | No | Server default `CURRENT_TIMESTAMP` |
| `updated_at` | DateTime | No | Server default `CURRENT_TIMESTAMP`; SQLAlchemy updates it on ORM updates |
| `tone` | String(60) | Yes | Added by revision 0003 |
| `pacing` | String(20) | Yes | Added by revision 0003 |
| `length_category` | String(20) | Yes | Added by revision 0003 |

Constraint: unique pair `uq_book_source_external_id` on (`source`,
`external_id`). MySQL permits multiple `NULL` external IDs under this unique
constraint.

### `user_library_entries`

One user's private reading state for one shared book. Multiple users can have
separate entries for the same catalog book.

| Column | Type | Null | Key / default / constraint |
| --- | --- | --- | --- |
| `user_id` | Integer | No | Composite primary key; FK to `users.id`, `ON DELETE CASCADE` |
| `book_id` | Integer | No | Composite primary key; FK to `books.id`, `ON DELETE CASCADE`; index `ix_user_library_entries_book_id` |
| `status` | String(30) | No | Server default `Want to Read`; allowed values enforced by `ck_user_library_entries_status` |
| `rating` | SmallInteger | Yes | `NULL` or 1–5, enforced by `ck_user_library_entries_rating` |
| `chapters_read` | Integer | Yes | `NULL` or nonnegative, enforced by `ck_user_library_entries_chapters_read` |
| `date_added` | DateTime | No | Server default `CURRENT_TIMESTAMP` |
| `updated_at` | DateTime | No | Server default `CURRENT_TIMESTAMP`; SQLAlchemy updates it on ORM updates |
| `personal_notes` | Text | Yes | Private to the owning user |

Allowed status values are `Want to Read`, `Reading`, `Completed`, `On Hold`,
and `Dropped`. Composite primary key (`user_id`, `book_id`) enforces one entry
per user/book pair.

### `genres`

Shared normalized genre vocabulary used by both book metadata and user genre
preferences.

| Column | Type | Null | Key / default / constraint |
| --- | --- | --- | --- |
| `id` | Integer | No | Primary key; auto-increment |
| `name` | String(80) | No | Unique (`uq_genres_name`) |
| `slug` | String(100) | No | Unique (`uq_genres_slug`) |
| `created_at` | DateTime | No | Server default `CURRENT_TIMESTAMP` |

### `user_preferred_genres`

Join table connecting profiles to normalized genres.

| Column | Type | Null | Key / default / constraint |
| --- | --- | --- | --- |
| `user_id` | Integer | No | Composite primary key; FK to `user_profiles.user_id`, `ON DELETE CASCADE` |
| `genre_id` | Integer | No | Composite primary key; FK to `genres.id`, `ON DELETE CASCADE`; index `ix_user_preferred_genres_genre_id` |

The composite primary key prevents duplicate genre preferences for a profile.

### `themes`

Shared normalized book-theme vocabulary.

| Column | Type | Null | Key / default / constraint |
| --- | --- | --- | --- |
| `id` | Integer | No | Primary key; auto-increment |
| `name` | String(80) | No | Unique (`uq_themes_name`) |
| `slug` | String(100) | No | Unique (`uq_themes_slug`) |
| `created_at` | DateTime | No | Server default `CURRENT_TIMESTAMP` |

### `tags`

Shared normalized book-tag vocabulary.

| Column | Type | Null | Key / default / constraint |
| --- | --- | --- | --- |
| `id` | Integer | No | Primary key; auto-increment |
| `name` | String(80) | No | Unique (`uq_tags_name`) |
| `slug` | String(100) | No | Unique (`uq_tags_slug`) |
| `created_at` | DateTime | No | Server default `CURRENT_TIMESTAMP` |

### `book_genres`

| Column | Type | Null | Key / default / constraint |
| --- | --- | --- | --- |
| `book_id` | Integer | No | Composite primary key; FK to `books.id`, `ON DELETE CASCADE` |
| `genre_id` | Integer | No | Composite primary key; FK to `genres.id`, `ON DELETE CASCADE`; index `ix_book_genres_genre_id` |

### `book_themes`

| Column | Type | Null | Key / default / constraint |
| --- | --- | --- | --- |
| `book_id` | Integer | No | Composite primary key; FK to `books.id`, `ON DELETE CASCADE` |
| `theme_id` | Integer | No | Composite primary key; FK to `themes.id`, `ON DELETE CASCADE`; index `ix_book_themes_theme_id` |

### `book_tags`

| Column | Type | Null | Key / default / constraint |
| --- | --- | --- | --- |
| `book_id` | Integer | No | Composite primary key; FK to `books.id`, `ON DELETE CASCADE` |
| `tag_id` | Integer | No | Composite primary key; FK to `tags.id`, `ON DELETE CASCADE`; index `ix_book_tags_tag_id` |

Each book-to-metadata join table uses its pair of IDs as a composite primary
key, preventing duplicate links.

### `alembic_version`

Alembic-managed migration tracking table; it is created and maintained by
Alembic rather than declared as an application SQLAlchemy model.

| Column | Type | Null | Key / default / constraint |
| --- | --- | --- | --- |
| `version_num` | String(32) | No | Primary key; current Alembic revision identifier |

## Relationships and deletion behavior

- `users` to `user_profiles` is one-to-zero-or-one. The profile's `user_id`
  primary key is also a cascading foreign key to its user.
- `users` to `user_library_entries` is one-to-many. Deleting a user removes
  that user's profile and library entries through cascading foreign keys.
- `books` to `user_library_entries` is one-to-many. Deleting a book removes
  library entries for it.
- `books` to `genres`, `themes`, and `tags` are many-to-many through the three
  book join tables. Deleting a book or a vocabulary term removes only join
  rows; it does not delete shared genre, theme, or tag records because a book
  relationship was removed.
- `user_profiles` to `genres` is many-to-many through
  `user_preferred_genres`. Deleting a profile or genre removes its join rows.
- `reading_preferences` is a nullable JSON object on the profile; it is
  separate from the normalized preferred-genre relation.

The schema intentionally separates the shared catalog from private user
libraries. Catalog titles and metadata are shared; status, rating, progress,
and notes are held per user in `user_library_entries`. The legacy nullable
`books.status` remains historical catalog data and is not used to populate
personal library entries.

## Entity relationship diagram

```mermaid
erDiagram
    USERS ||--o| USER_PROFILES : owns
    USERS ||--o{ USER_LIBRARY_ENTRIES : tracks
    BOOKS ||--o{ USER_LIBRARY_ENTRIES : appears_in
    USER_PROFILES ||--o{ USER_PREFERRED_GENRES : chooses
    GENRES ||--o{ USER_PREFERRED_GENRES : selected_as
    BOOKS ||--o{ BOOK_GENRES : classified_by
    GENRES ||--o{ BOOK_GENRES : classifies
    BOOKS ||--o{ BOOK_THEMES : explores
    THEMES ||--o{ BOOK_THEMES : labels
    BOOKS ||--o{ BOOK_TAGS : carries
    TAGS ||--o{ BOOK_TAGS : labels

    USERS {
        int id PK
        varchar username UK
        varchar email UK
        varchar hashed_password
        boolean is_active
        datetime created_at
    }
    USER_PROFILES {
        int user_id PK, FK
        varchar display_name
        text bio
        varchar preferred_language
        json reading_preferences
        datetime created_at
        datetime updated_at
    }
    BOOKS {
        int id PK
        varchar title
        varchar author
        text description
        varchar source
        varchar external_id
        varchar cover_url
        varchar status
        varchar tone
        varchar pacing
        varchar length_category
        datetime created_at
        datetime updated_at
    }
    USER_LIBRARY_ENTRIES {
        int user_id PK, FK
        int book_id PK, FK
        varchar status
        smallint rating
        int chapters_read
        datetime date_added
        datetime updated_at
        text personal_notes
    }
    GENRES {
        int id PK
        varchar name UK
        varchar slug UK
        datetime created_at
    }
    USER_PREFERRED_GENRES {
        int user_id PK, FK
        int genre_id PK, FK
    }
    THEMES {
        int id PK
        varchar name UK
        varchar slug UK
        datetime created_at
    }
    TAGS {
        int id PK
        varchar name UK
        varchar slug UK
        datetime created_at
    }
    BOOK_GENRES {
        int book_id PK, FK
        int genre_id PK, FK
    }
    BOOK_THEMES {
        int book_id PK, FK
        int theme_id PK, FK
    }
    BOOK_TAGS {
        int book_id PK, FK
        int tag_id PK, FK
    }
    ALEMBIC_VERSION {
        varchar version_num PK
    }
```

Diagram notes:

- `USERS ||--o| USER_PROFILES` means a user has zero or one profile; the
  profile's `user_id` is both its primary key and a cascading foreign key.
- `USER_LIBRARY_ENTRIES` is the user-specific association between a user and a
  shared catalog book. Its (`user_id`, `book_id`) composite primary key allows
  one entry per user/book pair while allowing different users to track the same
  book independently.
- `USER_PREFERRED_GENRES` records a profile's preferences. `BOOK_GENRES`
  separately associates shared catalog books with genres; neither association
  substitutes for the other.
- `BOOK_THEMES` and `BOOK_TAGS` connect catalog books to shared theme and tag
  vocabularies. Their composite keys prevent duplicate links. Cascades remove
  association rows, not other shared vocabulary records.
- `UK` marks individually unique username, email, genre/theme/tag name, or
  slug fields. `books` also has a composite unique constraint on (`source`,
  `external_id`). The field types in this diagram omit lengths for readability;
  exact SQLAlchemy types, lengths, nullability, and constraints are listed in
  the table definitions above.
- `ALEMBIC_VERSION` tracks schema revision and has no foreign-key relationship
  to application tables.

## FastAPI, SQLAlchemy, and MySQL

FastAPI routes obtain a SQLAlchemy `Session` through the shared `get_db`
dependency. Services use that session to query or update SQLAlchemy models;
Pydantic schemas validate request data and serialize responses. The SQLAlchemy
engine uses the PyMySQL driver to connect to the configured MySQL database.
Tests override the database dependency with isolated temporary SQLite
databases; this does not change the application's MySQL architecture.

## Alembic migrations

The migration chain is:

1. `0001_baseline` describes the pre-Alembic `users`, `user_profiles`, and
   `books` schema. It is a baseline, not a data-copy operation.
2. `0002_library_preferences` adds nullable
   `user_profiles.reading_preferences`, creates `genres`,
   `user_preferred_genres`, and `user_library_entries`.
3. `0003_structured_book_metadata` adds nullable `books.tone`, `books.pacing`,
   and `books.length_category`, and creates `themes`, `tags`, `book_genres`,
   `book_themes`, and `book_tags`.

Alembic records the active revision in `alembic_version`. Revisions 0002 and
0003 add structures and do not backfill inferred book metadata. Their downgrade
functions intentionally refuse to run because downgrading would discard
library, preference, or structured metadata data. Schema changes should be
made in new revisions and applied only after the appropriate backup and
deployment review.
