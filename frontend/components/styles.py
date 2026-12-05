
import streamlit as st


def load_css():
    st.html(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Playfair+Display:wght@500;600;700&display=swap');

        :root {
            --bg: #101114;
            --panel: #191a20;
            --panel-light: #22232b;
            --text: #f2efe8;
            --muted: #a09da0;
            --gold: #c9a96e;
            --border: rgba(255,255,255,0.08);
        }

        .stApp {
            background: var(--bg);
            color: var(--text);
            font-family: 'DM Sans', sans-serif;
        }

        [data-testid="stSidebar"] {
            background: #15161a;
            border-right: 1px solid var(--border);
            width: 300px;
            min-width: 300px;
            padding-top: 1.2rem;
            padding-bottom: 1.2rem;
        }

        [data-testid="stSidebar"] hr {
            margin: 0.6rem 0;
        }

        [data-testid="stSidebar"] * {
            font-family: 'DM Sans', sans-serif;
        }

        /* Hide Streamlit automatic page navigation */
        [data-testid="stSidebarNav"] {
            display: none !important;
        }


        #MainMenu, footer {
            visibility: hidden;
        }

        .block-container {
            max-width: 1450px;
            padding-top: 1.2rem;
            padding-bottom: 3rem;
        }

        h1, h2, h3 {
            color: var(--text) !important;
            font-family: 'Playfair Display', serif !important;
        }

        p, label, span {
            color: var(--text);
        }

        .brand {
            font-family: 'Playfair Display', serif;
            font-size: 27px;
            font-weight: 700;
            letter-spacing: 1px;
            color: #f3eee4;
        }

        .brand span {
            color: var(--gold);
        }

        .muted {
            color: var(--muted);
            font-size: 14px;
        }

        .eyebrow {
            color: var(--gold);
            font-size: 11px;
            font-weight: 700;
            letter-spacing: 3px;
            text-transform: uppercase;
        }

        .hero {
            background:
                radial-gradient(
                    ellipse at 85% 15%,
                    rgba(154,112,67,.24),
                    transparent 42%
                ),
                linear-gradient(
                    120deg,
                    #222129 0%,
                    #191a20 60%,
                    #29221d 100%
                );
            border: 1px solid rgba(201,169,110,.20);
            border-radius: 20px;
            padding: 34px 36px;
            min-height: 220px;
            margin: 8px 0 18px 0;
        }

        .hero h1 {
            font-family: 'Playfair Display', serif;
            font-size: clamp(34px, 4.4vw, 52px);
            line-height: 1.12;
            margin: 10px 0;
            color: #f2efe8;
        }

        .hero p {
            color: #c2bdba;
            max-width: 570px;
            line-height: 1.8;
            font-size: 15px;
        }

        .hero-note {
            color: var(--gold);
            font-size: 12px;
            letter-spacing: 1px;
            margin-top: 22px;
        }

        .section-heading {
            font-family: 'Playfair Display', serif;
            font-size: 24px;
            color: var(--text);
            margin: 22px 0 2px 0;
        }

        .category-card {
            background: var(--panel);
            border: 1px solid var(--border);
            border-radius: 13px;
            padding: 19px 14px;
            min-height: 105px;
            transition: .2s ease;
        }

        .category-card:hover {
            border-color: rgba(201,169,110,.55);
            background: var(--panel-light);
        }

        .category-icon {
            font-size: 23px;
            margin-bottom: 9px;
        }

        .category-name {
            font-weight: 600;
            font-size: 14px;
        }

        .book-cover {
            height: 260px;
            border-radius: 9px;
            display: flex;
            flex-direction: column;
            justify-content: flex-end;
            padding: 18px;
            overflow: hidden;
        }

        .cover-1 {
            background: linear-gradient(155deg, #5a382d, #1c1c25 65%, #101114);
        }

        .cover-2 {
            background: linear-gradient(155deg, #263e49, #18202d 60%, #11131b);
        }

        .cover-3 {
            background: linear-gradient(155deg, #51402b, #27202a 60%, #131319);
        }

        .cover-4 {
            background: linear-gradient(155deg, #3e304f, #22202c 60%, #101114);
        }

        .cover-title {
            font-family: 'Playfair Display', serif;
            font-size: 23px;
            line-height: 1.1;
            color: #f4ead7;
        }

        .cover-author {
            color: #d1c3aa;
            font-size: 10px;
            letter-spacing: 2px;
            margin-top: 10px;
            text-transform: uppercase;
        }

        .book-title {
            font-weight: 600;
            margin-top: 13px;
            font-size: 15px;
        }

        .book-author {
            color: var(--muted);
            font-size: 12px;
            margin-top: 4px;
        }

        .book-tag {
            display: inline-block;
            background: rgba(201,169,110,.12);
            color: var(--gold);
            padding: 5px 9px;
            border-radius: 20px;
            font-size: 10px;
            margin-top: 12px;
        }

        div[data-testid="stTextInput"] input {
            background: #22232b;
            border: 1px solid rgba(255,255,255,.12);
            border-radius: 10px;
            color: var(--text);
            min-height: 48px;
        }

        div[data-testid="stTextInput"] input:focus {
            border-color: var(--gold);
            box-shadow: 0 0 0 1px var(--gold);
        }

        div.stButton > button {
            background: var(--gold);
            color: #171717;
            border: none;
            border-radius: 9px;
            font-weight: 700;
            min-height: 43px;
            padding: 0 20px;
        }

        div.stButton > button:hover {
            background: #dfc18b;
            color: #111;
            border: none;
        }

        [data-testid="stSidebar"] div[role="radiogroup"] label {
            background: transparent;
            border-radius: 8px;
            padding: 5px 8px;
            min-height: 0;
        }

        hr {
            border-color: var(--border);
        }
        /* Restore Streamlit's sidebar reopen control */
[data-testid="stSidebarCollapsedControl"] {
    display: flex !important;
    visibility: visible !important;
    opacity: 1 !important;
    pointer-events: auto !important;
    position: fixed !important;
    top: 10px !important;
    left: 10px !important;
    z-index: 999999 !important;
}

        /* Keep the Streamlit header available */
[data-testid="stHeader"] {
    visibility: visible !important;
    display: block !important;
    opacity: 1 !important;
}

        /* ---------- Reusable book card ---------- */
        .book-card {
            background: var(--panel);
            border: 1px solid var(--border);
            border-radius: 14px;
            padding: 14px;
            height: 100%;
            transition: border-color .2s ease, background .2s ease, transform .2s ease;
        }

        .book-card:hover {
            border-color: rgba(201,169,110,.55);
            background: var(--panel-light);
            transform: translateY(-2px);
        }

        .book-card .cover-wrap {
            width: 100%;
            aspect-ratio: 2 / 3;
            border-radius: 9px;
            overflow: hidden;
            margin-bottom: 12px;
            background: #0c0d10;
        }

        .book-card .cover-wrap img {
            width: 100%;
            height: 100%;
            object-fit: cover;
            display: block;
        }

        .cover-fallback {
            width: 100%;
            height: 100%;
            display: flex;
            flex-direction: column;
            justify-content: flex-end;
            padding: 16px;
            box-sizing: border-box;
        }

        .cover-fallback .cf-title {
            font-family: 'Playfair Display', serif;
            font-size: 20px;
            line-height: 1.15;
            color: #f4ead7;
        }

        .cover-fallback .cf-author {
            color: #d1c3aa;
            font-size: 10px;
            letter-spacing: 2px;
            margin-top: 8px;
            text-transform: uppercase;
        }

        .book-card .bc-title {
            font-weight: 600;
            font-size: 15px;
            line-height: 1.3;
        }

        .book-card .bc-author {
            color: var(--muted);
            font-size: 12px;
            margin-top: 3px;
        }

        .book-card .bc-badge {
            display: inline-block;
            background: rgba(201,169,110,.12);
            color: var(--gold);
            padding: 4px 9px;
            border-radius: 20px;
            font-size: 10px;
            margin-top: 10px;
            letter-spacing: .5px;
        }

        /* ---------- Empty / info states ---------- */
        .empty-state {
            background: var(--panel);
            border: 1px dashed rgba(201,169,110,.35);
            border-radius: 14px;
            padding: 30px 22px;
            text-align: center;
            color: var(--muted);
        }

        .empty-state .es-title {
            font-family: 'Playfair Display', serif;
            font-size: 20px;
            color: var(--text);
            margin-bottom: 6px;
        }

        /* ---------- Section subtext ---------- */
        .section-sub {
            color: var(--muted);
            font-size: 14px;
            margin: 2px 0 16px 0;
            line-height: 1.6;
        }

        /* ---------- Responsive ---------- */
        @media (max-width: 900px) {
            .hero {
                padding: 32px 24px;
                min-height: 0;
            }
            .hero h1 {
                font-size: clamp(30px, 7vw, 44px);
            }
            .block-container {
                padding-top: 1.2rem;
            }
        }
        </style>
        """
    )
