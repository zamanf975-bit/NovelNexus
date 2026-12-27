
import logging
import os
import sys

# Ensure the repository root and this app's directory are importable when
# Streamlit runs frontend/app.py. Streamlit normally adds the script directory
# to sys.path, but hosting/AppTest setups do not always, and the app imports
# top-level modules (components, config, services) that live in frontend/.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import requests
import streamlit as st
from html import escape

from components.book_covers import resolve_cover_url
from components.styles import load_css
from config import API_BASE_URL
from backend.core.logging_config import configure_logging, get_logger

from services.api_client import (
    APIError,
    register_user,
    login_user,
    google_session,
    get_current_user,
    get_books,
    get_recommendations,
    search_recommendations,
    create_book,
    update_book_metadata,
    import_royalroad_book,
    get_library,
    add_book_to_library,
    update_library_entry,
    remove_library_entry,
    get_profile,
    update_profile,
)
from services.auth_store import create_session, destroy_session, restore_token

configure_logging()
logger = get_logger("novelnexus.frontend")

GENRE_OPTIONS = [
    "Fantasy", "Progression Fantasy", "LitRPG", "Academy", "Mystery",
    "Science Fiction", "Romance", "Adventure", "Horror", "Historical",
]
THEME_OPTIONS = [
    "Survival", "Revenge", "Family", "Friendship", "Found Family",
    "Political Intrigue", "Coming of Age", "Redemption", "Competition",
]
TONE_OPTIONS = [
    "Not specified", "Dark", "Humorous", "Hopeful", "Grim", "Lighthearted",
    "Serious", "Other",
]
PACING_OPTIONS = ["Not specified", "Slow", "Moderate", "Fast"]
LENGTH_OPTIONS = ["Not specified", "Short", "Medium", "Long", "Epic"]


def _split_metadata_input(value: str) -> list[str]:
    return [part.strip() for part in value.split(",") if part.strip()]


def _merge_metadata_names(selected: list[str], additional: str = "") -> list[str]:
    result = []
    seen = set()
    for name in [*selected, *_split_metadata_input(additional)]:
        key = " ".join(name.casefold().split())
        if key and key not in seen:
            result.append(name.strip())
            seen.add(key)
    return result


# =========================================================
# SHARED UI HELPERS
# =========================================================

def friendly_error(exc: Exception) -> str:
    """Translate technical API errors into calm, user-facing messages."""
    message = str(exc)
    low = message.lower()
    if "connect" in low or "cannot reach" in low:
        return "Cannot reach the NovelNexus server. Make sure the backend is running."
    if "too long" in low or "timed out" in low or "timeout" in low:
        return "That took longer than expected. Please try again."
    if "incorrect" in low or "invalid credentials" in low or "unauthorized" in low:
        return "The email or password you entered is incorrect."
    if "already" in low and ("exist" in low or "registered" in low):
        return "An account with that email or username already exists."
    if "not found" in low:
        return "We couldn't find what you were looking for."
    return message


def book_badge(book: dict) -> str:
    source = (book.get("source") or "novel").replace("_", " ").upper()
    return escape(source)


def render_cover(book: dict, cover_slot: str = "cover-1") -> None:
    """Render a cover image, or a graceful typographic fallback (never broken)."""
    title = book.get("title") or "Untitled book"
    author = book.get("author") or "Unknown author"
    cover_url = resolve_cover_url(
        book.get("cover_url"), title, author, get_google_books_cover
    )
    if cover_url:
        st.image(cover_url, width="stretch")
    else:
        st.html(
            f"""
            <div class="book-cover {cover_slot}">
                <div class="cover-title">{escape(title)}</div>
                <div class="cover-author">{escape(author)}</div>
            </div>
            """
        )


def empty_state(title: str, detail: str = "") -> None:
    st.html(
        f"""
        <div class="empty-state">
            <div class="es-title">{escape(title)}</div>
            <div>{escape(detail)}</div>
        </div>
        """
    )


# =========================================================
# NAVIGATION STATE (widget-safe)
# =========================================================

def request_navigation(target: str, genre: str | None = None, query: str | None = None) -> None:
    """Queue a navigation change, then rerun.

    The pending value is applied *before* the navigation widget is created on
    the next run, so we never mutate widget-backed session state after the
    widget exists (which raises StreamlitWidgetAlreadyInstantiatedError).
    """
    st.session_state["_pending_nav"] = (target, genre, query)
    st.rerun()


def apply_pending_navigation() -> None:
    """Apply any queued navigation change before the nav widget is built."""
    pending = st.session_state.pop("_pending_nav", None)
    if not pending:
        return
    target, genre, query = pending
    st.session_state["main_navigation"] = target
    if genre is not None:
        st.session_state["discover_genre"] = genre
    if query is not None:
        st.session_state["search_query"] = query


# =========================================================
# PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="NovelNexus | Discover Your Next Story",
    page_icon=":material/menu_book:",
    layout="wide",
    initial_sidebar_state="expanded",
)


# =========================================================
# GOOGLE OAUTH CALLBACK BOOTSTRAP
# =========================================================

_session_code = st.query_params.get("sess")
_gauth_error = st.query_params.get("gauth_error")

if _session_code:
    try:
        _google_token = google_session(_session_code)["access_token"]
        st.query_params.clear()
        st.session_state.access_token = _google_token
        st.session_state.current_user = get_current_user(_google_token)
        persist_session(_google_token)
        st.rerun()
    except APIError:
        st.query_params.clear()
        st.error("Google sign-in could not be completed. Please try again.")
elif _gauth_error:
    st.query_params.clear()
    st.error("Google sign-in was cancelled or could not be verified.")


# =========================================================
# GOOGLE BOOKS COVER LOOKUP
# =========================================================

@st.cache_data(ttl=86400, show_spinner=False)
def get_google_books_cover(title: str, author: str) -> str | None:

    try:
        response = requests.get(
            "https://www.googleapis.com/books/v1/volumes",
            params={
                "q": f'intitle:{title} inauthor:{author}',
                "maxResults": 1,
            },
            timeout=8,
        )

        response.raise_for_status()

        items = response.json().get("items", [])

        if not items:
            return None

        image_links = items[0].get("volumeInfo", {}).get("imageLinks", {})

        for size in (
            "extraLarge",
            "large",
            "medium",
            "thumbnail",
            "smallThumbnail",
        ):
            if image_links.get(size):
                return image_links[size].replace("http://", "https://")

        return None

    except (requests.RequestException, ValueError, KeyError) as exc:
        logger.warning(
            "Google Books cover lookup failed error_type=%s",
            type(exc).__name__,
        )
        return None


# =========================================================
# SESSION STATE
# =========================================================

if "access_token" not in st.session_state:
    st.session_state.access_token = None

if "current_user" not in st.session_state:
    st.session_state.current_user = None


# =========================================================
# AUTH PERSISTENCE HELPERS
# =========================================================

def persist_session(token: str) -> None:
    """Store the JWT server-side and carry only an opaque id in the URL."""
    st.query_params["sid"] = create_session(token)


def clear_persisted_session() -> None:
    """Forget the persisted session and remove the id from the URL."""
    sid = st.query_params.get("sid")
    destroy_session(sid)
    if "sid" in st.query_params:
        del st.query_params["sid"]


# Restore a persisted session after a browser refresh (new Streamlit session).
if not st.session_state.access_token:
    _restored_token, _restored_user = restore_token(
        st.query_params.get("sid"), get_current_user
    )
    if _restored_token:
        st.session_state.access_token = _restored_token
        st.session_state.current_user = _restored_user
    elif "sid" in st.query_params:
        # Unknown/expired session id: drop it so the user lands on login.
        clear_persisted_session()


# =========================================================
# STYLING
# =========================================================

load_css()


# =========================================================
# AUTHENTICATION
# =========================================================

def authenticate_user():

    token = st.session_state.access_token

    if not token:
        return

    try:
        user = get_current_user(token)
        st.session_state.current_user = user

    except APIError:
        st.session_state.access_token = None
        st.session_state.current_user = None
        clear_persisted_session()


if st.session_state.access_token and not st.session_state.current_user:
    authenticate_user()


# =========================================================
# SIDEBAR
# =========================================================

with st.sidebar:

    st.html("""
    <div class="brand">NOVEL<span>NEXUS</span></div>
    <p class="muted">A universe of stories awaits.</p>
    """)

    st.divider()

    apply_pending_navigation()

    page = st.radio(
        "NAVIGATION",
        [
            "Home",
            "Discover",
            "Recommendations",
            "My Library",
            "Profile",
        ],
        key="main_navigation",
    )

    st.divider()

    st.markdown("### Account")

    if st.session_state.current_user:

        user = st.session_state.current_user

        st.success(f"Signed in as {user['username']}")
        st.caption(user["email"])

        if st.button("Log out", width="stretch"):

            st.session_state.access_token = None
            st.session_state.current_user = None

            clear_persisted_session()

            st.rerun()

    else:

        auth_mode = st.radio(
            "Account access",
            ["Login", "Register"],
            horizontal=True,
            label_visibility="collapsed",
            key="auth_mode",
        )

        # -------------------------------------------------
        # CONTINUE WITH GOOGLE
        # -------------------------------------------------

        st.link_button(
            "Continue with Google",
            f"{API_BASE_URL}/auth/google/authorize",
            width="stretch",
        )
        st.caption(
            "You'll be redirected to Google to choose your account, then "
            "returned here securely."
        )

        # -------------------------------------------------
        # LOGIN
        # -------------------------------------------------

        if auth_mode == "Login":

            with st.form("login_form"):

                email = st.text_input("Email")

                password = st.text_input(
                    "Password",
                    type="password",
                )

                submitted = st.form_submit_button(
                    "Login",
                    width="stretch",
                )

                if submitted:

                    if not email.strip() or not password:

                        st.warning("Enter your email and password.")

                    else:

                        try:

                            result = login_user(
                                email.strip(),
                                password,
                            )

                            token = result["access_token"]

                            user = get_current_user(token)

                            st.session_state.access_token = token
                            st.session_state.current_user = user

                            persist_session(token)

                            st.success("Login successful!")

                            st.rerun()

                        except APIError as exc:

                            st.error(friendly_error(exc))

        # -------------------------------------------------
        # REGISTRATION
        # -------------------------------------------------

        else:

            with st.form("register_form"):

                username = st.text_input("Username")
                email = st.text_input("Email")

                password = st.text_input(
                    "Password",
                    type="password",
                )

                submitted = st.form_submit_button(
                    "Create account",
                    width="stretch",
                )

                if submitted:

                    if (
                        not username.strip()
                        or not email.strip()
                        or not password
                    ):

                        st.warning("Complete all fields.")

                    else:

                        try:

                            register_user(
                                username.strip(),
                                email.strip(),
                                password,
                            )

                            result = login_user(
                                email.strip(),
                                password,
                            )

                            token = result["access_token"]

                            user = get_current_user(token)

                            st.session_state.access_token = token
                            st.session_state.current_user = user

                            persist_session(token)

                            st.success("Account created successfully!")

                            st.rerun()

                        except APIError as exc:

                            st.error(friendly_error(exc))

    st.divider()

    st.html("""
    <p class="muted">YOUR PERSONAL READING UNIVERSE</p>
    <p style="font-size:12px;color:#c9a96e;">
        Discover stories beyond your imagination.
    </p>
    """)

    st.divider()

    st.caption("NOVELNEXUS | VERSION 0.1.0")


# =========================================================
# HOME PAGE
# =========================================================

if page == "Home":

    st.html("""
    <div class="hero">
        <div class="eyebrow">BEYOND THE LAST PAGE</div>

        <h1>Find your next<br>obsession.</h1>

        <p>
            Not just another book recommendation.
            Discover stories that match your imagination,
            your curiosity, and the kind of adventures
            you never want to end.
        </p>

        <div class="hero-note">
            DISCOVER. EXPLORE. GET LOST IN A STORY.
        </div>
    </div>
    """)

    st.html("""
    <div class="section-heading">
        What kind of story are you craving?
    </div>

    <p class="muted">
        Describe your ideal story and let discovery begin.
    </p>
    """)

    search_col, button_col = st.columns([5, 1])

    with search_col:

        search_query = st.text_input(
            "Story search",
            placeholder="A clever protagonist, mysterious magic, academy setting...",
            label_visibility="collapsed",
        )

    with button_col:

        search_clicked = st.button(
            "Discover",
            icon=":material/arrow_forward:",
            width="stretch",
        )

    if search_clicked:

        if search_query.strip():

            request_navigation("Discover", query=search_query)

        else:

            st.warning("Tell us what kind of story you're looking for.")

    # -----------------------------------------------------
    # GENRES
    # -----------------------------------------------------

    st.html('<div class="section-heading">Explore by genre</div>')
    st.html('<p class="section-sub">Pick a genre to browse matching titles in Discover.</p>')

    categories = [
        (":material/swords:", "Progression Fantasy"),
        (":material/castle:", "Epic Fantasy"),
        (":material/auto_awesome:", "Mystery & Magic"),
        (":material/school:", "Academy"),
    ]

    category_columns = st.columns(4)

    for column, (icon, name) in zip(category_columns, categories):

        with column:

            if st.button(
                name,
                icon=icon,
                key=f"genre_{name}",
                width="stretch",
            ):
                request_navigation("Discover", genre=name)

    # -----------------------------------------------------
    # FEATURED / RECENTLY ADDED
    # -----------------------------------------------------

    st.html("""
    <div class="section-heading">Featured & recently added</div>
    <p class="section-sub">
        A glimpse of the stories waiting in the NovelNexus catalog.
    </p>
    """)

    token = st.session_state.access_token

    featured_books = []
    try:
        featured_books = get_books(token, limit=4)
    except APIError:
        featured_books = []

    if not featured_books:

        empty_state(
            "The catalog is waiting for its first story",
            "Add a book from Discover to start building your reading universe.",
        )

    else:

        book_columns = st.columns(4)

        for index, (column, book) in enumerate(zip(book_columns, featured_books)):

            with column:

                with st.container(border=True):

                    render_cover(book, f"cover-{(index % 4) + 1}")

                    st.html(f"""
                    <div class="book-title">{escape(book.get('title') or 'Untitled book')}</div>
                    <div class="book-author">{escape(book.get('author') or 'Unknown author')}</div>
                    <div class="book-tag">{book_badge(book)}</div>
                    """)


# =========================================================
# DISCOVER PAGE
# =========================================================

elif page == "Discover":

    st.title("Discover Books")

    st.write(
        "Explore books stored in the NovelNexus database."
    )

    token = st.session_state.access_token

    if not token:

        st.caption(
            "You're browsing as a guest. Sign in to import books, add to your "
            "library, and get personalized recommendations."
        )

        # Public catalog browsing (read-only, no account required).
        try:

            guest_query = st.text_input(
                "Search by title or author",
                key="guest_search",
            )

            guest_books = get_books(None, q=guest_query or None)

            guest_genre = st.selectbox(
                "Filter by genre",
                ["All genres", *GENRE_OPTIONS],
                index=(
                    ["All genres", *GENRE_OPTIONS].index(
                        st.session_state.get("discover_genre", "All genres")
                    )
                    if st.session_state.get("discover_genre", "All genres")
                    in ["All genres", *GENRE_OPTIONS]
                    else 0
                ),
                key="guest_genre_filter",
            )

            if guest_genre and guest_genre != "All genres":
                guest_books = [
                    book
                    for book in guest_books
                    if guest_genre in (book.get("genres") or [])
                ]

            if not guest_books:
                empty_state(
                    "No books found",
                    "Check back soon or sign in to add the first title.",
                )
            else:
                st.write(f"**{len(guest_books)} books found**")
                for book in guest_books:
                    with st.container(border=True):
                        gcol1, gcol2 = st.columns([1, 4])
                        with gcol1:
                            render_cover(book, "cover-3")
                        with gcol2:
                            st.subheader(book["title"])
                            st.caption(
                                f"By {book.get('author') or 'Unknown author'}"
                            )
                            if book.get("description"):
                                st.write(book["description"])
                            if book.get("genres"):
                                st.caption(f"Genres: {', '.join(book['genres'])}")
                            st.caption(f"Source: {book['source']} | ID: {book['id']}")
                            if st.button(
                                "Sign in to add to your library",
                                key=f"guest_add_{book['id']}",
                            ):
                                st.info("Please sign in to add books to your library.")

        except APIError as exc:
            st.error(friendly_error(exc))

    else:

        # =================================================
        # ROYAL ROAD IMPORTER
        # =================================================

        with st.expander("Import from Royal Road"):

            st.write(
                "Paste a Royal Road fiction URL to automatically "
                "retrieve its book information."
            )

            with st.form("royalroad_import_form"):

                royalroad_url = st.text_input(
                    "Royal Road fiction URL",
                    placeholder=(
                        "https://www.royalroad.com/fiction/107917/sky-pride"
                    ),
                )

                submitted = st.form_submit_button(
                    "Import Book",
                    width="stretch",
                )

                if submitted:

                    if not royalroad_url.strip():

                        st.warning("Enter a Royal Road URL.")

                    else:

                        try:

                            with st.spinner(
                                "Fetching book information from Royal Road..."
                            ):

                                imported_book = import_royalroad_book(
                                    token,
                                    royalroad_url.strip(),
                                )

                            st.success(
                                f"Successfully imported: "
                                f"{imported_book['title']}"
                            )

                            st.rerun()

                        except APIError as exc:

                            st.error(friendly_error(exc))

        # =================================================
        # MANUAL BOOK ADDITION
        # =================================================

        with st.expander("+ Add a new book"):

            with st.form("add_book_form"):

                title = st.text_input("Book title")

                author = st.text_input("Author")

                description = st.text_area("Description")

                cover_url = st.text_input("Cover image URL")

                selected_genres = st.multiselect("Genres", GENRE_OPTIONS)
                additional_genres = st.text_input("Additional genres (comma separated)")
                selected_themes = st.multiselect("Themes", THEME_OPTIONS)
                additional_themes = st.text_input("Additional themes (comma separated)")
                selected_tags = st.multiselect(
                    "Tags",
                    ["Progression", "Slow Burn", "Academy", "Found Family", "Portal Fantasy"],
                )
                additional_tags = st.text_input("Additional tags (comma separated)")
                tone_choice = st.selectbox("Tone", TONE_OPTIONS)
                custom_tone = (
                    st.text_input("Custom tone") if tone_choice == "Other" else ""
                )
                pacing_choice = st.selectbox("Pacing", PACING_OPTIONS)
                length_choice = st.selectbox("Length", LENGTH_OPTIONS)

                status = st.selectbox(
                    "Reading status",
                    [
                        "Want to Read",
                        "Reading",
                        "Completed",
                        "On Hold",
                        "Dropped",
                    ],
                )

                submitted = st.form_submit_button(
                    "Add book",
                    width="stretch",
                )

                if submitted:

                    if not title.strip():

                        st.warning("Book title is required.")

                    else:

                        book_data = {
                            "title": title.strip(),
                            "author": author.strip() or None,
                            "description": description.strip() or None,
                            "source": "manual",
                            "external_id": None,
                            "cover_url": cover_url.strip() or None,
                            "genres": _merge_metadata_names(
                                selected_genres, additional_genres
                            ),
                            "themes": _merge_metadata_names(
                                selected_themes, additional_themes
                            ),
                            "tags": _merge_metadata_names(
                                selected_tags, additional_tags
                            ),
                            "tone": (
                                custom_tone.strip()
                                if tone_choice == "Other"
                                else None if tone_choice == "Not specified" else tone_choice
                            ),
                            "pacing": (
                                None if pacing_choice == "Not specified" else pacing_choice
                            ),
                            "length_category": (
                                None if length_choice == "Not specified" else length_choice
                            ),
                            "status": status,
                        }

                        try:

                            create_book(token, book_data)

                            st.success("Book added successfully!")

                            st.rerun()

                        except APIError as exc:

                            st.error(friendly_error(exc))

        st.divider()

        # =================================================
        # PERSONALIZED RECOMMENDATIONS
        # =================================================

        st.subheader("Find a novel by description")
        st.caption(
            "Describe the story you want. Search uses catalog descriptions and "
            "metadata; it does not use chapter text."
        )
        with st.form("semantic_novel_search_form"):
            search_query = st.text_area(
                "What would you like to read?",
                max_chars=1000,
                height=90,
                placeholder="For example: a hopeful progression fantasy with found family and a clever protagonist",
                key="semantic_novel_search_query",
            )
            search_submitted = st.form_submit_button("Search novels")

        if search_submitted:
            if not search_query.strip():
                st.warning("Describe the kind of novel you want to find.")
            else:
                try:
                    with st.spinner("Searching the catalog and building recommendations..."):
                        st.session_state.semantic_novel_search_result = {
                            "owner_id": (st.session_state.current_user or {}).get("id"),
                            "response": search_recommendations(
                                token, search_query.strip(), limit=4
                            ),
                        }
                except APIError as exc:
                    st.session_state.semantic_novel_search_result = None
                    st.error(friendly_error(exc))

        stored_search = st.session_state.get("semantic_novel_search_result")
        current_user_id = (st.session_state.current_user or {}).get("id")
        if stored_search and stored_search.get("owner_id") == current_user_id:
            search_response = stored_search["response"]
            if search_response.get("mode") == "agentic":
                st.caption("Local AI-assisted discovery with verified catalog evidence.")
            if search_response.get("message"):
                st.info(search_response["message"])
            search_results = search_response.get("recommendations") or []
            if not search_results:
                empty_state(
                    "No matches found",
                    "Try describing a different kind of story or adjusting your preferences.",
                )
            for recommendation in search_results:
                book = recommendation.get("book") or recommendation.get("external_book")
                with st.container(border=True):
                    col1, col2 = st.columns([1, 4])
                    with col1:
                        render_cover(book, "cover-1")
                    with col2:
                        st.subheader(book["title"])
                        st.caption(f"By {book.get('author') or 'Unknown author'}")
                        if book.get("discovery_provider") or book.get("source_domain"):
                            st.caption(
                                "External web discovery via "
                                f"{book.get('discovery_provider') or 'direct'}"
                                + (
                                    f" Â· {book['source_domain']}"
                                    if book.get("source_domain")
                                    else ""
                                )
                            )
                        # Render all source URLs for external candidates
                        source_urls = book.get("source_urls") or []
                        source_reference = recommendation.get("source_reference") or {}
                        primary_url = source_reference.get("url") or book.get("source_url")
                        all_urls = []
                        if primary_url:
                            all_urls.append(primary_url)
                        for url in source_urls:
                            if url not in all_urls:
                                all_urls.append(url)
                        if all_urls:
                            if len(all_urls) == 1:
                                st.markdown(f"[Open source record]({all_urls[0]})")
                            else:
                                st.markdown("**Source records:**")
                                for i, url in enumerate(all_urls, 1):
                                    st.markdown(f"{i}. [{url}]({url})")
                        # Render review source domains if available
                        review_domains = book.get("review_source_domains") or []
                        review_count = book.get("review_count", 0)
                        if review_domains:
                            st.caption(
                                f"Review sources: {', '.join(review_domains)} "
                                f"({review_count} review snippets)"
                            )
                        st.caption(
                            f"Hybrid relevance: {recommendation['score']:.0f}/100 (not a probability)"
                        )
                        if recommendation.get("analyst_rank"):
                            st.caption(
                                f"Recommendation Analyst personal-fit rank: "
                                f"{recommendation['analyst_rank']}"
                            )
                        st.write(recommendation["explanation"])
                        evaluation = recommendation.get("evaluation")
                        if evaluation:
                            with st.expander("Suitability and evidence"):
                                st.write(
                                    f"Suitability assessment: "
                                    f"{evaluation['suitability'].title()}"
                                )
                                if evaluation.get("description_assessment"):
                                    st.write(
                                        "Description evidence: "
                                        + evaluation["description_assessment"]
                                    )
                                if evaluation.get("metadata_assessment"):
                                    st.write(
                                        "Structured metadata evidence: "
                                        + evaluation["metadata_assessment"]
                                    )
                                if evaluation.get("rating_evidence_status") == "available":
                                    st.caption("Source ratings (popularity context, not personal fit):")
                                    for rating in evaluation.get("ratings", []):
                                        st.caption(
                                            f"{rating['source']}: "
                                            f"{rating['average_rating']}/"
                                            f"{rating['rating_scale']} from "
                                            f"{rating['rating_count']} ratings"
                                        )
                                    if evaluation.get("rating_interpretation"):
                                        st.write(evaluation["rating_interpretation"])
                                else:
                                    st.caption("Source rating evidence unavailable.")
                                if evaluation.get("review_evidence_status") == "available":
                                    review_domains = evaluation.get("review_source_domains") or []
                                    review_count = evaluation.get("review_count_assessed", 0)
                                    independent_count = len(set(review_domains)) if review_domains else 0
                                    st.caption(
                                        "Review evidence analyzed: "
                                        f"{review_count} snippets from {independent_count} "
                                        f"independent domain{'s' if independent_count != 1 else ''}"
                                    )
                                    if review_domains:
                                        st.caption(f"Sources: {', '.join(review_domains)}")
                                    if evaluation.get("review_sentiment"):
                                        st.caption(
                                            "Review sentiment: "
                                            f"{evaluation['review_sentiment']}"
                                        )
                                    for finding in evaluation.get(
                                        "recurring_review_findings", []
                                    ):
                                        st.write(
                                            f"Recurring {finding['kind']}: "
                                            f"{finding['finding']} "
                                            f"({finding['review_count']} cited reviews, "
                                            f"{finding.get('source_count', finding['review_count'])} independent)"
                                        )
                                else:
                                    st.caption("Reader review evidence unavailable.")
                                for missing in evaluation.get("missing_data", []):
                                    st.caption(f"Missing data: {missing}")

        st.subheader("Personalized recommendations")
        st.caption(
            "Ranked from your saved preferences and structured catalog details. "
            "Books already in your library are excluded."
        )

        try:
            recommendations = get_recommendations(token, limit=4)
            if not recommendations:
                st.info(
                    "No matches yet. Add preferred genres or reading "
                    "preferences to your profile, and add matching metadata "
                    "or descriptions to catalog books."
                )
            else:
                for recommendation in recommendations:
                    book = recommendation.get("book") or recommendation.get("external_book")
                    with st.container(border=True):
                        col1, col2 = st.columns([1, 4])
                        with col1:
                            render_cover(book, "cover-2")
                        with col2:
                            st.subheader(book["title"])
                            st.caption(f"By {book.get('author') or 'Unknown author'}")
                            st.caption(f"Relevance: {recommendation['score']:.0f}/100")
                            st.write(recommendation["explanation"])
                            st.caption(f"Source: {book['source']} | ID: {book['id']}")
        except APIError as exc:
            st.error(friendly_error(exc))

        st.divider()

        # =================================================
        # DATABASE BOOK CATALOG
        # =================================================

        try:

            books = get_books(token)

            genre_filter = st.selectbox(
                "Filter by genre",
                ["All genres", *GENRE_OPTIONS],
                index=(
                    ["All genres", *GENRE_OPTIONS].index(
                        st.session_state.get("discover_genre", "All genres")
                    )
                    if st.session_state.get("discover_genre", "All genres")
                    in ["All genres", *GENRE_OPTIONS]
                    else 0
                ),
                key="discover_genre_filter",
            )

            if genre_filter and genre_filter != "All genres":
                books = [
                    book
                    for book in books
                    if genre_filter in (book.get("genres") or [])
                ]

            if not books:

                st.info(
                    "No books found. Import a Royal Road book "
                    "or add your first book."
                )

            else:

                st.write(f"**{len(books)} books found**")

                for book in books:

                    with st.container(border=True):

                        col1, col2 = st.columns([1, 4])

                        with col1:

                            render_cover(book, "cover-3")

                        with col2:

                            st.subheader(book["title"])

                            st.caption(
                                f"By {book.get('author') or 'Unknown author'}"
                            )

                            if book.get("description"):

                                st.write(book["description"])

                            st.caption(f"Source: {book['source']} | ID: {book['id']}")
                            if book.get("status"):
                                st.caption(f"Your status: {book['status']}")
                            elif st.button(
                                "Add to My Library",
                                key=f"add_catalog_book_{book['id']}",
                            ):
                                try:
                                    add_book_to_library(
                                        token,
                                        book["id"],
                                        {"status": "Want to Read"},
                                    )
                                    st.success("Added to your library.")
                                    st.rerun()
                                except APIError as exc:
                                    st.error(friendly_error(exc))

                    with st.expander(f"Edit metadata for {book['title']}"):
                        with st.form(f"book_metadata_form_{book['id']}"):
                            existing_genres = book.get("genres") or []
                            existing_themes = book.get("themes") or []
                            existing_tags = book.get("tags") or []
                            genre_choices = list(dict.fromkeys([*GENRE_OPTIONS, *existing_genres]))
                            theme_choices = list(dict.fromkeys([*THEME_OPTIONS, *existing_themes]))
                            tag_choices = list(dict.fromkeys([
                                "Progression", "Slow Burn", "Academy", "Found Family",
                                "Portal Fantasy", *existing_tags,
                            ]))
                            edit_genres = st.multiselect(
                                "Genres", genre_choices, default=existing_genres
                            )
                            edit_additional_genres = st.text_input(
                                "Additional genres (comma separated)", key=f"book_genres_extra_{book['id']}"
                            )
                            edit_themes = st.multiselect(
                                "Themes", theme_choices, default=existing_themes
                            )
                            edit_additional_themes = st.text_input(
                                "Additional themes (comma separated)", key=f"book_themes_extra_{book['id']}"
                            )
                            edit_tags = st.multiselect(
                                "Tags", tag_choices, default=existing_tags
                            )
                            edit_additional_tags = st.text_input(
                                "Additional tags (comma separated)", key=f"book_tags_extra_{book['id']}"
                            )
                            current_tone = book.get("tone")
                            tone_choices = list(dict.fromkeys([
                                *TONE_OPTIONS,
                                *([current_tone] if current_tone and current_tone not in TONE_OPTIONS else []),
                            ]))
                            tone_default = current_tone if current_tone in tone_choices else "Not specified"
                            edit_tone = st.selectbox(
                                "Tone", tone_choices, index=tone_choices.index(tone_default)
                            )
                            edit_custom_tone = (
                                st.text_input("Custom tone", value=current_tone or "")
                                if edit_tone == "Other" else ""
                            )
                            current_pacing = book.get("pacing") or "Not specified"
                            edit_pacing = st.selectbox(
                                "Pacing", PACING_OPTIONS,
                                index=PACING_OPTIONS.index(current_pacing),
                            )
                            current_length = book.get("length_category") or "Not specified"
                            edit_length = st.selectbox(
                                "Length", LENGTH_OPTIONS,
                                index=LENGTH_OPTIONS.index(current_length),
                            )
                            save_metadata = st.form_submit_button("Save metadata")

                        if save_metadata:
                            tone_value = (
                                edit_custom_tone.strip()
                                if edit_tone == "Other"
                                else None if edit_tone == "Not specified" else edit_tone
                            )
                            try:
                                update_book_metadata(
                                    token,
                                    book["id"],
                                    {
                                        "genres": _merge_metadata_names(
                                            edit_genres, edit_additional_genres
                                        ),
                                        "themes": _merge_metadata_names(
                                            edit_themes, edit_additional_themes
                                        ),
                                        "tags": _merge_metadata_names(
                                            edit_tags, edit_additional_tags
                                        ),
                                        "tone": tone_value,
                                        "pacing": None if edit_pacing == "Not specified" else edit_pacing,
                                        "length_category": (
                                            None if edit_length == "Not specified" else edit_length
                                        ),
                                    },
                                )
                                st.success("Book metadata saved.")
                                st.rerun()
                            except APIError as exc:
                                st.error(friendly_error(exc))

        except APIError as exc:

            st.error(friendly_error(exc))


# =========================================================
# RECOMMENDATIONS PAGE
# =========================================================

elif page == "Recommendations":

    st.title("Your Recommendations")
    st.caption(
        "Personalized recommendations from the four-agent CrewAI workflow "
        "(Preference Analyst, Discovery Researcher, Evaluation Analyst, "
        "Recommendation Analyst). This is separate from the hybrid Discover search."
    )

    token = st.session_state.access_token

    if not token:
        st.info("Please log in to generate agentic recommendations.")
    else:
        with st.form("agentic_recommendations_form"):
            rec_query = st.text_area(
                "What would you like to read?",
                max_chars=1000,
                height=90,
                placeholder=(
                    "For example: a hopeful progression fantasy with found family "
                    "and a clever protagonist"
                ),
                key="agentic_recommendations_query",
            )
            rec_limit = st.slider(
                "Number of recommendations",
                1,
                10,
                5,
                key="agentic_recommendations_limit",
            )
            rec_submitted = st.form_submit_button("Generate recommendations")

        if rec_submitted:
            if not rec_query.strip():
                st.warning("Describe the kind of novel you want to find.")
            else:
                try:
                    with st.spinner(
                        "The four-agent workflow is reading your request and "
                        "weighing the catalog (this can take up to a minute)..."
                    ):
                        st.session_state.agentic_recommendations_result = {
                            "owner_id": (st.session_state.current_user or {}).get("id"),
                            "response": search_recommendations(
                                token, rec_query.strip(), limit=rec_limit
                            ),
                        }
                except APIError as exc:
                    st.session_state.agentic_recommendations_result = None
                    st.error(friendly_error(exc))

        stored_recommendations = st.session_state.get(
            "agentic_recommendations_result"
        )
        current_user_id = (st.session_state.current_user or {}).get("id")
        if (
            stored_recommendations
            and stored_recommendations.get("owner_id") == current_user_id
        ):
            response = stored_recommendations["response"]
            mode = response.get("mode")
            if mode == "agentic":
                st.success("Generated by the four-agent CrewAI workflow.")
            elif mode == "semantic":
                st.warning(
                    "Agentic discovery is not active, so these are semantic-search "
                    "results. Enable AGENTIC_DISCOVERY_ENABLED and run Ollama to use "
                    "the four-agent workflow."
                )
            else:
                st.warning(
                    "Agentic discovery is unavailable, so these are deterministic "
                    "results from your saved preferences. Check that Ollama is running "
                    "and AGENTIC_DISCOVERY_ENABLED is enabled."
                )
            if response.get("message"):
                st.info(response["message"])
            recommendation_results = response.get("recommendations") or []
            if not recommendation_results:
                empty_state(
                    "No eligible matches this time",
                    "Try a broader description or add more metadata to catalog books.",
                )
            for recommendation in recommendation_results:
                book = recommendation.get("book") or recommendation.get("external_book")
                with st.container(border=True):
                    col1, col2 = st.columns([1, 4])
                    with col1:
                        render_cover(book, "cover-4")
                    with col2:
                        st.subheader(book["title"])
                        st.caption(f"By {book.get('author') or 'Unknown author'}")
                        if book.get("discovery_provider") or book.get("source_domain"):
                            st.caption(
                                "External web discovery via "
                                f"{book.get('discovery_provider') or 'direct'}"
                                + (
                                    f" Â· {book['source_domain']}"
                                    if book.get("source_domain")
                                    else ""
                                )
                            )
                        # Render all source URLs for external candidates
                        source_urls = book.get("source_urls") or []
                        source_reference = recommendation.get("source_reference") or {}
                        primary_url = source_reference.get("url") or book.get("source_url")
                        all_urls = []
                        if primary_url:
                            all_urls.append(primary_url)
                        for url in source_urls:
                            if url not in all_urls:
                                all_urls.append(url)
                        if all_urls:
                            if len(all_urls) == 1:
                                st.markdown(f"[Open source record]({all_urls[0]})")
                            else:
                                st.markdown("**Source records:**")
                                for i, url in enumerate(all_urls, 1):
                                    st.markdown(f"{i}. [{url}]({url})")
                        # Render review source domains if available
                        review_domains = book.get("review_source_domains") or []
                        review_count = book.get("review_count", 0)
                        if review_domains:
                            st.caption(
                                f"Review sources: {', '.join(review_domains)} "
                                f"({review_count} review snippets)"
                            )
                        st.caption(
                            f"Hybrid relevance: {recommendation['score']:.0f}/100 "
                            "(not a probability)"
                        )
                        if recommendation.get("analyst_rank"):
                            st.caption(
                                "Recommendation Analyst personal-fit rank: "
                                f"{recommendation['analyst_rank']}"
                            )
                        st.write(recommendation["explanation"])
                        evaluation = recommendation.get("evaluation")
                        if evaluation:
                            with st.expander("Suitability and evidence"):
                                st.write(
                                    "Suitability assessment: "
                                    f"{evaluation['suitability'].title()}"
                                )
                                if evaluation.get("description_assessment"):
                                    st.write(
                                        "Description evidence: "
                                        + evaluation["description_assessment"]
                                    )
                                if evaluation.get("metadata_assessment"):
                                    st.write(
                                        "Structured metadata evidence: "
                                        + evaluation["metadata_assessment"]
                                    )
                                if (
                                    evaluation.get("rating_evidence_status")
                                    == "available"
                                ):
                                    st.caption(
                                        "Source ratings (popularity context, not "
                                        "personal fit):"
                                    )
                                    for rating in evaluation.get("ratings", []):
                                        st.caption(
                                            f"{rating['source']}: "
                                            f"{rating['average_rating']}/"
                                            f"{rating['rating_scale']} from "
                                            f"{rating['rating_count']} ratings"
                                        )
                                    if evaluation.get("rating_interpretation"):
                                        st.write(evaluation["rating_interpretation"])
                                else:
                                    st.caption("Source rating evidence unavailable.")
                                if (
                                    evaluation.get("review_evidence_status")
                                    == "available"
                                ):
                                    review_domains = evaluation.get("review_source_domains") or []
                                    review_count = evaluation.get("review_count_assessed", 0)
                                    independent_count = len(set(review_domains)) if review_domains else 0
                                    st.caption(
                                        "Review evidence analyzed: "
                                        f"{review_count} snippets from {independent_count} "
                                        f"independent domain{'s' if independent_count != 1 else ''}"
                                    )
                                    if review_domains:
                                        st.caption(f"Sources: {', '.join(review_domains)}")
                                    if evaluation.get("review_sentiment"):
                                        st.caption(
                                            "Review sentiment: "
                                            f"{evaluation['review_sentiment']}"
                                        )
                                    for finding in evaluation.get(
                                        "recurring_review_findings", []
                                    ):
                                        st.write(
                                            f"Recurring {finding['kind']}: "
                                            f"{finding['finding']} "
                                            f"({finding['review_count']} cited reviews, "
                                            f"{finding.get('source_count', finding['review_count'])} independent)"
                                        )
                                else:
                                    st.caption("Reader review evidence unavailable.")
                                for missing in evaluation.get("missing_data", []):
                                    st.caption(f"Missing data: {missing}")


# =========================================================
# MY LIBRARY PAGE
# =========================================================

elif page == "My Library":

    st.title("My Library")
    token = st.session_state.access_token

    if not token:
        st.info("Please log in to view your personal library.")
    else:
        try:
            entries = get_library(token)
            if not entries:
                empty_state(
                    "Your library is empty",
                    "Add books from Discover to start tracking your reading.",
                )

            status_options = [
                "Want to Read",
                "Reading",
                "Completed",
                "On Hold",
                "Dropped",
            ]

            for entry in entries:
                book = entry["book"]
                book_id = entry["book_id"]
                with st.container(border=True):
                    lib_col1, lib_col2 = st.columns([1, 4])
                    with lib_col1:
                        render_cover(book, "cover-2")
                    with lib_col2:
                        st.subheader(book["title"])
                        st.caption(f"By {book.get('author') or 'Unknown author'}")

                    with st.form(f"library_entry_form_{book_id}"):
                        status = st.selectbox(
                            "Reading status",
                            status_options,
                            index=status_options.index(entry["status"]),
                            key=f"library_status_{book_id}",
                        )
                        rating_options = ["Not rated", 1, 2, 3, 4, 5]
                        current_rating = entry.get("rating") or "Not rated"
                        rating = st.selectbox(
                            "Personal rating",
                            rating_options,
                            index=rating_options.index(current_rating),
                            key=f"library_rating_{book_id}",
                        )
                        chapters_read = st.number_input(
                            "Chapters read",
                            min_value=0,
                            value=entry.get("chapters_read") or 0,
                            step=1,
                            key=f"library_chapters_{book_id}",
                        )
                        notes = st.text_area(
                            "Personal notes",
                            value=entry.get("personal_notes") or "",
                            key=f"library_notes_{book_id}",
                        )
                        save_entry = st.form_submit_button("Save changes")

                    if save_entry:
                        try:
                            update_library_entry(
                                token,
                                book_id,
                                {
                                    "status": status,
                                    "rating": None if rating == "Not rated" else rating,
                                    "chapters_read": chapters_read,
                                    "personal_notes": notes or None,
                                },
                            )
                            st.success("Library entry updated.")
                            st.rerun()
                        except APIError as exc:
                            st.error(friendly_error(exc))

                    if st.button("Remove from My Library", key=f"remove_library_{book_id}"):
                        try:
                            remove_library_entry(token, book_id)
                            st.success("Removed from your library.")
                            st.rerun()
                        except APIError as exc:
                            st.error(friendly_error(exc))
        except APIError as exc:
            st.error(friendly_error(exc))


# =========================================================
# PROFILE PAGE
# =========================================================

elif page == "Profile":

    st.title("Your Profile")

    user = st.session_state.current_user

    if not user:

        st.info("Please log in to view your profile.")

    else:

        st.subheader(user["username"])

        st.write(f"**Email:** {user['email']}")

        st.write(f"**User ID:** {user['id']}")

        st.write(
            f"**Account active:** {user['is_active']}"
        )

        token = st.session_state.access_token
        try:
            saved_profile = get_profile(token)
        except APIError:
            saved_profile = {}

        preferences = saved_profile.get("reading_preferences") or {}
        with st.form("profile_preferences_form"):
            display_name = st.text_input(
                "Display name",
                value=saved_profile.get("display_name") or "",
            )
            bio = st.text_area("Bio", value=saved_profile.get("bio") or "")
            preferred_language = st.text_input(
                "Preferred language",
                value=saved_profile.get("preferred_language") or "en",
                max_chars=10,
            )
            preferred_genres = st.text_input(
                "Preferred genres (comma separated)",
                value=", ".join(saved_profile.get("preferred_genres") or []),
            )
            preferred_themes = st.text_input(
                "Themes you enjoy (comma separated)",
                value=", ".join(preferences.get("preferred_themes") or []),
            )
            preferred_tones = st.text_input(
                "Tones you enjoy (comma separated)",
                value=", ".join(preferences.get("preferred_tones") or []),
            )
            pacing = st.text_input("Preferred pacing", value=preferences.get("pacing") or "")
            desired_length = st.text_input(
                "Preferred story length",
                value=preferences.get("desired_length") or "",
            )
            content_to_avoid = st.text_input(
                "Content to avoid (comma separated)",
                value=", ".join(preferences.get("content_to_avoid") or []),
            )
            save_profile = st.form_submit_button("Save profile")

        if save_profile:
            split_values = lambda value: [item.strip() for item in value.split(",") if item.strip()]
            try:
                update_profile(
                    token,
                    {
                        "display_name": display_name or None,
                        "bio": bio or None,
                        "preferred_language": preferred_language or "en",
                        "preferred_genres": split_values(preferred_genres),
                        "reading_preferences": {
                            "preferred_themes": split_values(preferred_themes),
                            "preferred_tones": split_values(preferred_tones),
                            "pacing": pacing or None,
                            "desired_length": desired_length or None,
                            "content_to_avoid": split_values(content_to_avoid),
                        },
                    },
                )
                st.success("Profile preferences saved.")
                st.rerun()
            except APIError as exc:
                st.error(friendly_error(exc))
