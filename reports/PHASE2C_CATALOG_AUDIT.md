# Phase 2C — Verified Catalog Seed Dataset Audit

**Date:** 2026-12-10
**Scope:** Acquire a verified, distinct-novel seed dataset (JSON + CSV) outside
MySQL for human review. No database import, schema change, scoring change,
`.env` change, dependency change, or live metered API call was made in this
phase. Work stops here for approval before any import.

**Deliverables**

| File | Contents |
|---|---|
| `data/catalog_seed_50.json` | 50 records (46 verified, 4 partially verified) |
| `data/catalog_seed_50.csv` | Same 50 records, list fields `; `-joined |
| `reports/PHASE2C_CATALOG_AUDIT.md` | This report |

> ⚠️ `data/` is listed in `.gitignore` (line 40). Both dataset files exist on
> disk but are currently git-ignored and would **not** be committed by a normal
> `git add`. Whether to force-add them, move them, or amend `.gitignore` is a
> human decision (see §9).

---

## 1. Executive summary

- **50 distinct novels** acquired, each verified against a fetched Open
  Library record: **46 fully verified** (title + author + synopsis +
  canonical source URL) and **4 partially verified** (title + author +
  canonical URL verified; no usable synopsis exists in Open Library).
- Target of ≥40 fully verified records is met (46).
- None of the records duplicates the two works already in MySQL
  (*Sky Pride*, *Cradle*); no *Cradle*-series volumes are included.
- Every field in the dataset is either copied from a fetched Open Library
  work/edition record or curated strictly from that record's synopsis text
  and subjects. Anything not supported by fetched evidence is recorded as
  `unknown` / `null` / empty — most notably publication status (49/50
  `unknown`), original language (49/50 `unknown`), and platform (48/50
  `unknown`).
- **Recommendation: approve the 46 verified records for a future controlled
  import; hold the 4 partial records until a human supplies synopses from a
  permitted source.** No import was performed in this phase.

## 2. Existing catalog audit (read-only)

Verified by direct read-only inspection (SELECT only; no writes):

- **Live catalog:** 3 rows / 2 distinct works —
  `SKY PRIDE` (id 1, Warby Picus, source `royalroad`, external_id `107917`),
  `Sky Pride` (id 7, Warby Picus, source `manual`, duplicate edition of the
  same work), and `Cradle` (id 8, Will Wight, source `manual`).
  All three rows have author + description; genres/themes/tags/tone/pacing/
  length are empty on all rows (carried over from the Phase 2A audit).
- **Schema** (`database/models/book.py`): `books` has `title`, `author`
  (nullable), `description` (nullable), `source` (default `manual`),
  `external_id`, `cover_url`, `tone`, `pacing`, `length_category`,
  legacy `status`, timestamps; many-to-many `genres`/`themes`/`tags`
  (`database/models/catalog_metadata.py`).
  Unique constraint: `(source, external_id)`.
  **There are no protagonist, power-system, original-language,
  publication-status, platform, canonical-URL, or verification columns.**
- **Import path** (`backend/api/books.py`, `backend/services/book_service.py`,
  `backend/services/royalroad_service.py`): `POST /books/` and
  `POST /books/import/royalroad` (single-URL Royal Road scrape). Duplicate
  check in `create_book` is **same-source only** (normalized title+author, or
  same-source external_id) — the same work arriving from two different
  sources can (and did: *Sky Pride*) create duplicate rows. There is no
  bulk-import endpoint and no provenance/verification modeling.
- **Fields the recommender actually uses** (`backend/services/novel_evaluation.py`,
  `backend/services/recommendation_scoring.py`): title, description (text
  evidence), genres, themes, tags, tone, pacing, length_category; author/
  source/external_id for identity and provenance display. Protagonist and
  power-system concepts exist only in the external-candidate path
  (`backend/services/external_book_source.py`), not on local `Book` rows.
- **Seed mapping implication:** the Phase 2C fields `protagonist_gender`,
  `protagonist_characteristics`, `power_system`, `original_language`,
  `publication_status`, `platform`, `alternative_titles`, `canonical_url`,
  `metadata_url`, `verification_status`, `confidence`, `source_name`,
  `source_id` have **no columns today**. At import time they must either be
  encoded into existing fields (e.g. verified gender → tag
  `female protagonist`/`male protagonist`; power system → tag/theme text) or
  deferred to a future schema decision. This phase makes no such change.

## 3. Source evaluation

Five candidate sources were evaluated. Only free, legitimate public access
was used; no authentication/CAPTCHA/paywall/robots/anti-bot circumvention,
no bulk scraping of restrictive sites, no metered API (no Tavily, Exa,
API.SH, or Royal Road API key calls).

| Source | Metadata available | Access used | Reliability | Restrictions observed | Bulk feasible? | Attribution |
|---|---|---|---|---|---|---|
| **Open Library** (`openlibrary.org`) | Title, author, subjects, description (work and/or edition level), cover IDs, languages, first-publish data | Public JSON API (`/search.json`, `/works/{key}.json`, `/works/{key}/editions.json`) with identifying User-Agent | High for traditionally published works; descriptions absent for some web-serial print editions; occasional bundle/omnibus records and noisy subjects | API designed for public programmatic use; no key required | **Yes** — used as primary source for all 50 records | Record-level `source_name`/`source_id` + canonical/metadata URLs retained per record |
| **Royal Road** (`royalroad.com`) | Title, author, synopsis, cover, tags (via existing importer) | Existing single-URL importer logic exists in-app; a live probe fetch on 2026-12-10 returned **HTTP 403 anti-bot challenge** | High when fetchable (author-published pages) | `robots.txt` permits `/fiction/` pages, but live fetches are bot-managed; existing importer would fail the same way today | **No (currently)** — 403 was not bypassed; titles known only via Royal Road were not recorded from memory | n/a — no RR data taken this phase |
| **Scribble Hub** (`scribblehub.com`) | Series title/author/synopsis/tags | Probe fetch returned **HTTP 403** Cloudflare challenge (`robots.txt` itself 403) | n/a (unreachable without bypass) | Anti-bot protection; bypass prohibited by phase rules | **No** | n/a — no data taken |
| **Novel Updates** (`novelupdates.com`) | Directory metadata for translated novels | Homepage returned 200; `robots.txt` permits most paths, but there is **no official public API** and site terms restrict automated extraction | Directory-grade when manually browsed | No public API; bulk automated extraction not permitted/appropriate | **No** for bulk; manual single-title entry by a human remains possible later | n/a — no data taken this phase |
| **Goodreads** (`goodreads.com`) | Book metadata/reviews | Probe returned HTTP 200 but a bot-variant page (no usable book metadata in fetched HTML); `robots.txt` restricts several crawlers | Not usable via anonymous fetch in practice | Scraping-restrictive; API formerly public is deprecated | **No** | n/a — no data taken |

**Conclusion:** Open Library was the only source that simultaneously offers
legitimate bulk programmatic access, per-record canonical URLs, and
fetchable synopses within this phase's rules. Royal Road remains valuable
for web-serial coverage later, but only via human-supplied URLs/content or
a future permitted access method — its current 403 must not be circumvented.

## 4. Acquisition method and compliance

- Candidates (69 unique titles probed across two Open Library rounds,
  selected for progression/LitRPG/academy/mystery/political/sci-fi/fantasy
  diversity) were matched by **exact normalized title + author surname**
  against Open Library search results; the matched work record was fetched,
  and if its description was missing/short, up to 15 edition records were
  checked for a description. Title-only fallbacks were accepted only when
  the author also matched; near-miss wrong-author matches were rejected
  (see §8).
- Requests were sequential, low-rate (one identifying User-Agent:
  `NovelNexusCatalogResearch/0.1`), and read-only. No server was run, no
  scraper service was built, and no paid/credit API was called.
- **No MySQL writes** (catalog audit was SELECT-only), **no schema or
  migration changes, no `.env` edits** (file contents were never read for
  values in this phase; note the `.env` file hash at phase end differs from
  an earlier-phase recorded hash, indicating an intervening change outside
  Phase 2C — Phase 2C scripts only read it indirectly via app settings at
  import time and never wrote to it), **no dependency installs**, **no
  scoring/code changes**, **no commits**.
- Synopses are the fetched Open Library blurbs with markdown emphasis (`**`)
  stripped and whitespace collapsed; wording is otherwise verbatim. Review
  quotes that Open Library itself embeds in blurbs remain part of the text.

## 5. Dataset construction and curation rules

Record schema (22 fields): `work_id`, `canonical_title`,
`alternative_titles`, `author`, `original_language`, `publication_status`,
`genres`, `themes`, `synopsis`, `protagonist_gender`,
`protagonist_characteristics`, `power_system`, `platform`, `canonical_url`,
`metadata_url`, `cover_url`, `verification_status`, `confidence`,
`source_name`, `source_id`, `verified_at`, `notes`.

Curation rules applied uniformly:

1. **Canonical title** = Open Library work title (case-normalized only,
   e.g. `The warded man` → `The Warded Man`). Alternative titles are
   recorded **only** when present in fetched evidence (edition titles or
   the synopsis itself): *Mistborn: The Final Empire* (bundle record),
   *Harry Potter and the Sorcerer's Stone* (edition title),
   *The Kingkiller Chronicle: Day One* (stated in synopsis).
2. **Author** = primary Open Library author. Where Open Library lists an
   illustrator/translator or a typo-duplicate alongside the author
   (*The Name of the Wind*, *Babel*, *The Sword of Shannara*), only the
   primary author — confirmed in the synopsis where possible — is kept and
   the reduction is noted. *Overlord* keeps the romanized pen name
   (Kugane Maruyama) with the Japanese Open Library form noted.
3. **Protagonist gender** (`male`/`female`/`ensemble`/`unknown`) is set
   **only** when the fetched synopsis pronouns/descriptors unambiguously
   identify the protagonist's gender. First-person narrators without
   pronouns (*The Will of the Many*), name-only protagonists (*Simon* in
   *The Dragonbone Chair*, narrator of *Uprooted*), and dual/ensemble casts
   are **not** guessed. `protagonist_characteristics` quotes or tightly
   paraphrases only synopsis-stated facts (occupation, origin, quest).
4. **Power system** is recorded only when the synopsis explicitly names or
   describes the mechanic (e.g. LitRPG/System, CAD device, time save-point,
   demon summoning, powder mages, Shardblades, dragon bonding, Will
   leeching, magical wards). Generic "magic exists" blurbs are recorded as
   `unknown` or explicitly marked generic. 21 of 46 verified records remain
   `unknown` by this rule.
5. **Genres/themes** are curator-assigned only from genre words present in
   Open Library subjects or the synopsis (fantasy, science fiction, LitRPG,
   mystery, romance, …). No genre was assigned from outside knowledge.
6. **Publication status / original language / platform** are `unknown`
   unless the fetched text states them. Exceptions supported by fetched
   text: *The Name of the Wind* — `ongoing` ("first book in the ongoing
   fantasy trilogy") and `English` (American author, DAW Books);
   *Azarinth Healer* and *Defiance of the Fall* — platform `Royal Road`
   (stated in their synopses).
7. **Confidence:** `high` = work-record synopsis ≥400 chars with exact
   title+author match; `medium` = shorter synopsis, generic blurb, bundle
   record, or edition-sourced synopsis; `low` = partial records (no
   synopsis). Two edition-sourced synopses: *Azarinth Healer*,
   *The Lies of Locke Lamora*.
8. **Partial records** (4) carry `synopsis: null`, empty genres/themes,
   `confidence: low`, and an explicit hold note. They are in the dataset
   for human completion, **not** cleared for import as-is.

## 6. Validation results

Independent validator run over both files (structural + cross-file checks):

| Check | Result |
|---|---|
| Records (JSON / CSV parity) | 50 / 50 |
| Fully verified (`verified`) | **46** |
| Partially verified | **4** (all missing synopsis by design) |
| Rejected at validation | 0 (no record failed its tier's requirements) |
| Missing author | 0 |
| Missing synopsis | 4 (the 4 partials only) |
| Missing canonical URL | 0 |
| Missing cover URL | 0 |
| Duplicate `work_id` / title / title+author / `source_id` | 0 |
| Alt-title collisions with other records | 0 |
| Overlap with existing catalog (*Sky Pride*/*Cradle*) | 0 |
| Invalid status/gender/verification values | 0 |
| Malformed URLs | 0 (all `https://openlibrary.org/...` or covers host) |
| Empty genres | 6 (2 verified with no genre keyword in evidence: *Iron Prince*, *The Perfect Run*; 4 partials) |
| Empty themes | 4 (partials only) |
| Synopsis length (verified) | min 126, median 783, max 3,339 chars |
| Very short synopses (<200 chars) | 2: *The Sword of Shannara* (159), *Theft of Swords* (126) |

Distributions: protagonist gender — male 27, female 4, ensemble 9,
unknown 10 (only 6 of them verified). Confidence — high 37, medium 9,
low 4. Publication status — unknown 49, ongoing 1. Platform — Royal Road 2,
unknown 48. Original language — English 1, unknown 49. Power system —
unknown on 21/46 verified records, explicitly sourced on 25/46.

## 7. Diversity coverage

Counts overlap (a record can carry several genres); diversity was targeted,
not equalized.

- **Trad/serial fantasy & epic:** *The Way of Kings*, *A Game of Thrones*,
  *The Eye of the World*, *Mistborn*, *The Name of the Wind*, *The Hobbit*,
  *Pawn of Prophecy*, *The Dragonbone Chair*, *The Sword of Shannara*,
  *The Warded Man*, *Of Blood and Fire*, *The Black Prism*, *The Blade
  Itself*, *Prince of Thorns*, *Kings of the Wyld*, *Promise of Blood*.
- **Progression / LitRPG / game-world:** *Defiance of the Fall*,
  *Dungeon Crawler Carl*, *Azarinth Healer*, *He Who Fights With Monsters*,
  *Iron Prince*, *The Perfect Run*, *Sword Art Online*, *Overlord Vol. 1*,
  *The Wandering Inn* (rejected, §8), *Mother of Learning* + *Shadow Slave,
  Book 1* (partial), *The Will of the Many* (progression-adjacent academy).
- **Academy / school:** *Harry Potter and the Philosopher's Stone*,
  *Fourth Wing*, *A Deadly Education* (partial), *The Novice*, *The Poppy
  War*, *The Atlas Six*, *Babel*, *Iron Prince*.
- **Mystery / political / heist:** *Storm Front* (urban-fantasy mystery),
  *Mistborn* (heist + political intrigue), *The Lies of Locke Lamora*
  (heist), *The Will of the Many* (murder investigation + hierarchy),
  *A Game of Thrones* (political intrigue), *Promise of Blood* (coup
  politics), *Piranesi* (dreamlike mystery premise).
- **Science fiction:** *Dune*, *Project Hail Mary*, *The Martian*,
  *Children of Time*, *We Are Legion*, *Snow Crash*, *Ready Player One*,
  *The Three-Body Problem* (partial).
- **Romantasy / female-led:** *A Court of Thorns and Roses*, *Fourth Wing*,
  *The Priory of the Orange Tree*, *Uprooted*, *Azarinth Healer*.
  Female-protagonist records are the minority (4 single-lead + female-led
  ensembles) — a known gap to address in a later expansion round, not by
  guessing genders now.
- **Cultivation:** only *Defiance of the Fall* carries explicit cultivation
  content (sourced from its synopsis). No *Sky Pride*/*Cradle* duplication;
  *Soulsmith* (same author/series family as the existing *Cradle* row) was
  deliberately not selected.
- Genre totals (verified-led): Fantasy 36, Science Fiction 8, Epic Fantasy
  6, Epic 5, LitRPG 3, plus singletons (High Fantasy 2, Science Fantasy,
  Romance, Hard Science Fiction, Urban Fantasy, Historical, Mystery,
  Action & Adventure).

## 8. Rejected candidates, partials, and unresolved conflicts

69 unique candidate titles were probed. 50 are in the dataset; the rest
were excluded for exactly one of these reasons (evidence-based, recorded
so a human can revisit deliberately):

- **Wrong-work Open Library matches (4):** *The Malice* (match was Peter
  Newman's, not John Gwynne's), *Delve* (Dan Fitzgerald, not Semiscribe),
  *Worth the Candle* (Dot Hatfield, not Alexander Wales), *Shadow Slave*
  first match (D. I. Telbat; the Guiltythree record was then found and is
  included as a partial). Author-mismatched records were never silently
  adopted.
- **No Open Library record found (5):** *Lord of the Mysteries*,
  *Reverend Insanity*, *The Randidly Ghosthound*, *Super Supportive*,
  *Arcane Ascension* (series title; its first volume was found without a
  synopsis — see below).
- **Unreliable record (3):** *Magician* (Open Library match is the
  graphic-novel adaptation, not Feist's novel), *Log Horizon* (description
  is for a later side-story volume; record mixes manga subjects),
  *The Wandering Inn* (work **and** editions carry no author attribution,
  so the author could not be verified from fetched evidence).
- **Title+author verified but no synopsis in Open Library, partial slots
  not allocated (8):** *Furies of Calderon*, *Old Man's War*,
  *The Beginning After the End*, *The Primal Hunter*, *Mark of the Fool*,
  *Soulsmith*, *A Thousand Li* (Open Library author: Tao Wong),
  *Sufficiently Advanced Magic*. These remain valid future candidates once
  a permitted synopsis source is supplied; they were not promoted over the
  four selected partials.

**Partial records included (hold for human synopsis supply):**
*Mother of Learning* (Domagoj Kurmaic), *Shadow Slave, Book 1*
(Guiltythree), *The Three-Body Problem* (Open Library author form:
Cixin Liu), *A Deadly Education* (Naomi Novik). For *Mother of Learning*
specifically: Royal Road/RoyalRoad-adjacent pages were not fetched because
the live Royal Road probe returned HTTP 403; its canonical Royal Road URL
was therefore **not** recorded from memory.

**Known conflicts / judgments a reviewer should check:**

1. *Mistborn* — Open Library work is the trilogy bundle; canonical title
   kept as `Mistborn` with *Mistborn: The Final Empire* as alternative.
   Decide at import whether to split per-volume (needs per-volume records).
2. *Overlord Vol. 1* — author romanization (Kugane Maruyama) vs Open
   Library's Japanese form; both are documented in the record notes.
3. Author reductions (§5 rule 2) for *The Name of the Wind*, *Babel*,
   *The Sword of Shannara* — reviewer-confirm the dropped names are
   illustrator/translator/typo entries.
4. Two very short verified synopses (*The Sword of Shannara*,
   *Theft of Swords*) and one generic blurb (*The Eye of the World*, no
   protagonist named) are usable but thin evidence for ranking.
5. Gender skew (27 male / 4 female single-lead) reflects synopsis-stated
   protagonists only; several `unknown` protagonists are in fact gendered
   in their full texts, but were not guessed from outside knowledge.
6. Publication status is `unknown` for 49/50 records — Open Library work
   records do not state series completion; do not backfill from memory.

## 9. Import mapping, risks, and recommendation

**Proposed mapping to the existing `BookCreate` schema** (for a future,
separately approved import — not performed now):

| Seed field | `BookCreate` target | Notes |
|---|---|---|
| `canonical_title` | `title` | ≤255 chars ✓ |
| `author` | `author` | |
| `synopsis` | `description` | Verified records only |
| `source_name` → `openlibrary` | `source` | New source value; duplicate check is same-source, so `external_id` must be set |
| `source_id` (`/works/OL…`) | `external_id` | Enforces `(source, external_id)` uniqueness |
| `cover_url` | `cover_url` | ≤500 chars ✓ |
| `genres` / `themes` | `genres` / `themes` | Normalized by existing validators (≤30 each, ≤80 chars/name ✓) |
| `protagonist_gender` (female/male) | `tags` | e.g. `female protagonist` — creates real avoidance/matching evidence; needs human decision |
| `power_system` (when not `unknown`) | `tags` or `themes` | Needs human decision on encoding; free text is too long for tags (≤80 chars — all current values fit) |
| `publication_status`, `original_language`, `platform`, `alternative_titles`, URLs, verification fields | — (no column) | Keep in the seed file; future schema decision |

`pacing`/`length_category`/`tone` are not present in the seed and would be
imported empty — consistent with the standards applied to evidence in this
phase, though it means deterministic scoring will lean on
title/description/genres/themes/tags until a human enriches them.

**Risks**

- *Git visibility:* `data/` is gitignored — dataset files will not version
  unless force-added or `.gitignore` is amended. Deciding this is part of
  approval.
- *Duplicate-on-import:* same-source duplicate protection exists, but the
  existing *Sky Pride* cross-source duplicate shows the guard's limit;
  import must pre-check `(normalized title, author)` against all sources.
- *Thin evidence:* 2 short + 1 generic synopsis among verified records;
  title/description-only scoring for records with empty genres
  (*Iron Prince*, *The Perfect Run* genres are empty by evidence rules).
- *Partial records:* importing any of the 4 partials as-is would recreate
  the evidence-free-catalog problem Phase 2A diagnosed. Keep them held.
- *Bundle/record quirks:* Mistborn bundle record, Overlord romanization,
  and author reductions (§8) need reviewer sign-off.
- *Coverage bias:* Open Library skews traditionally published and
  English-language; web-serial coverage is thin (2 platform-verified Royal
  Road titles) because Royal Road/Scribble Hub fetches are anti-bot
  blocked and Novel Updates has no public API. A later human-supplied
  expansion round can close this without scraping.

**Human-review recommendation**

1. **Approve for future import:** the 46 `verified` records, after
   spot-checking §8 items 1–3 and deciding the protagonist/power-system
   tag encoding in the mapping table above.
2. **Hold:** the 4 `partially_verified` records until synopses are supplied
   by a human from a permitted source (re-verify then; do not copy from
   memory or blocked sites).
3. **Decide:** git handling for `data/` (force-add vs `.gitignore` change
   vs relocation) before any commit.
4. **Next step after approval:** a controlled, logged import script/test
   (separate phase) that imports verified records idempotently by
   `(source, external_id)` + title/author pre-check, followed by the
   Phase 2B-1 work-level deduplication so the imported catalog does not
   reproduce the *Sky Pride* id=1/id=7 duplication.

---

*Phase 2C stops here. No database import, schema change, scoring change,
live metered API call, `.env` edit, or commit was made. Awaiting human
approval of the dataset and the decisions in §9.*
