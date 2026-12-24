"""Global rose-pink theme for Debate Room.

All styling lives here. Call apply_theme() once, in app.py.
Pages should not carry their own <style> blocks.
"""
import streamlit as st

_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@600;700&family=Nunito:wght@400;600;700;800&display=swap');

:root {
  --rose: #B03A6F; --plum: #7A2A52; --blush: #F9DCE8; --page: #FDF0F5;
  --ink: #4A1D35; --line: #F0CEDC; --con: #E9E4F5; --con-line: #D9D0EE;
}

html, body, .stApp, [class*="css"] { font-family: 'Nunito', sans-serif; }
.stApp {
  color: var(--ink);
  background:
    radial-gradient(900px 420px at 100% 0%, #F8D3E3 0%, transparent 60%),
    radial-gradient(800px 420px at 0% 100%, #FADDE9 0%, transparent 60%),
    var(--page);
}
[data-testid="stAlert"], [data-testid="stAlertContainer"], [data-testid="stAlert"] [data-baseweb="notification"] { background: #FFF3F8 !important; border: 1px solid #F0CEDC !important; border-radius: 14px; }
[data-testid="stAlert"] *, [data-testid="stAlertContainer"] * { color: #4A1D35 !important; }
.block-container { max-width: 1100px; padding-top: 1rem; padding-bottom: 2.5rem; }

/* ---------- typography ---------- */
h1, h2, h3, .dr-serif { font-family: 'Playfair Display', serif !important; color: var(--plum) !important; letter-spacing: .2px; }
h1 { font-size: 2rem !important; padding-bottom: .1rem; }
h3 { font-size: 1.25rem !important; }
h1 a, h2 a, h3 a { display: none !important; }
[data-testid="stCaptionContainer"] { color: #8A5A73; }

/* ---------- brand bar ---------- */
.dr-brand { display: flex; align-items: center; gap: .6rem; padding: .3rem 0 .9rem; border-bottom: 1px solid var(--line); margin-bottom: 1.1rem; }
.dr-brand svg { width: 30px; height: 30px; }
.dr-brand-name { font-family: 'Playfair Display', serif; font-weight: 700; font-size: 1.15rem; color: var(--plum); }
.dr-avatar { margin-left: auto; width: 32px; height: 32px; border-radius: 50%; background: var(--plum); color: #fff;
  display: flex; align-items: center; justify-content: center; font-weight: 800; }

/* ---------- hero (login / signup) ---------- */
.dr-hero { text-align: center; padding: 1rem 0 .6rem; }
.dr-hero svg { width: 96px; height: 96px; }
.dr-hero h1 { font-size: 2.6rem !important; margin: .2rem 0 0; }
.dr-hero p { margin: 0; letter-spacing: 2px; color: #8A5A73; font-weight: 600; }

/* ---------- headers ---------- */
[class*="st-key-page_header_center"] { text-align: center; }
[class*="st-key-page_header_center"] [data-testid="stCaptionContainer"] { justify-content: center; text-align: center; }

/* ---------- cards ---------- */
[data-testid="stForm"], [data-testid="stVerticalBlockBorderWrapper"] {
  background: rgba(255,255,255,.88); border: 1px solid var(--line) !important;
  border-radius: 20px; padding: 1.1rem 1.3rem; box-shadow: 0 8px 24px rgba(176,58,111,.09);
}
[data-testid="stMetric"] { background: #FFF3F8; border: 1px solid var(--line); border-radius: 14px; padding: .7rem .9rem; }
[data-testid="stMetricValue"] { color: var(--plum); }
[data-testid="stAlert"] { border-radius: 14px; }
hr { border-color: var(--line) !important; }

.dr-banner { background: linear-gradient(110deg, #F8D6E4, #FCECF2); border: 1px solid #EFC3D5; border-radius: 22px;
  padding: 1.3rem 1.5rem; margin-bottom: 1.1rem; }
.dr-banner h2 { margin: 0; font-size: 1.7rem; }
.dr-banner p { margin: .3rem 0 0; color: #7E4F67; }

.dr-chip { display: inline-block; background: var(--blush); color: var(--plum); border: 1px solid #F0C3D6;
  border-radius: 999px; padding: .28rem .95rem; margin: 0 .4rem .4rem 0; font-weight: 700; font-size: .88rem; }
.dr-count { text-align: center; font-weight: 800; color: var(--plum); background: var(--blush);
  border: 1px solid #F0C3D6; border-radius: 14px; padding: .6rem; }
.dr-topic { font-weight: 700; min-height: 2.6rem; }
.dr-caption-center { text-align: center; color: #8A5A73; font-weight: 600; font-size: .9rem; }
.dr-round-title { text-align: center; font-family: 'Playfair Display', serif; font-weight: 700; font-size: 1.35rem; color: var(--plum); margin: .4rem 0 .6rem; }
.dr-topic-line { text-align: center; font-family: 'Playfair Display', serif; font-weight: 700; font-size: 1.5rem; color: var(--ink); margin: .8rem 0 .3rem; }

/* ---------- verdict ---------- */
.dr-winner { text-align: center; background: linear-gradient(110deg, #F9D3E3, #FCEAF1); border: 1px solid #EDBED0;
  border-radius: 22px; padding: 1.3rem; margin: .6rem 0 1.2rem; }
.dr-winner .trophy { font-size: 2.6rem; line-height: 1; }
.dr-winner .label { color: #94506D; font-weight: 800; letter-spacing: 1px; font-size: .8rem; margin-top: .3rem; }
.dr-winner .name { font-family: 'Playfair Display', serif; font-weight: 700; font-size: 2rem; color: var(--plum); }

/* ---------- pro / con / judge cards (keyed containers) ---------- */
[class*="st-key-pro_card"], [class*="st-key-con_card"], [class*="st-key-judge_card"] {
  border-radius: 20px; padding: 1.1rem 1.3rem; border: 1px solid var(--line);
}
[class*="st-key-pro_card"]   { background: #FBDCE8; }
[class*="st-key-con_card"]   { background: var(--con); border-color: var(--con-line); }
[class*="st-key-judge_card"] { background: #FFF6FA; border: 1px dashed #E3A9C3; }
[class*="st-key-pro_card"] p, [class*="st-key-con_card"] p, [class*="st-key-judge_card"] p { line-height: 1.65; }
.dr-side { text-align: center; font-weight: 800; letter-spacing: .5px; font-size: .78rem; opacity: .75; margin-bottom: .3rem; }

/* ---------- history badges ---------- */
.dr-badge { display: inline-block; border-radius: 999px; padding: .12rem .8rem; font-weight: 800; font-size: .8rem; }
.dr-badge-pro { background: #FBDCE8; color: var(--plum); }
.dr-badge-con { background: var(--con); color: #4B3A86; }
.dr-badge-tie { background: #FFF1C9; color: #7A5A00; }
.dr-badge-pending { background: #ECE7EA; color: #6E5A66; }
.dr-th { font-weight: 800; color: var(--plum); }

/* ---------- buttons ---------- */
button[data-testid^="stBaseButton-primary"], button[data-testid^="stBaseButton-secondary"] {
  border-radius: 999px; font-weight: 700; min-height: 2.6rem; transition: transform .12s ease, box-shadow .12s ease;
}
button[data-testid^="stBaseButton-primary"] {
  background: linear-gradient(135deg, #C4568A, var(--rose)); border: none; box-shadow: 0 4px 14px rgba(176,58,111,.28);
}
button[data-testid^="stBaseButton-primary"], button[data-testid^="stBaseButton-primary"] * { color: #fff !important; }
button[data-testid^="stBaseButton-primary"]:hover { transform: translateY(-1px); box-shadow: 0 6px 18px rgba(176,58,111,.36); }
button[data-testid^="stBaseButton-secondary"] { border-color: #D88BB0 !important; }
button[data-testid^="stBaseButton-secondary"] p { font-weight: 800; color: #5E1F40 !important; }
button[data-testid^="stBaseButton-secondary"] { background: #fff; border: 1px solid #EBC3D5; }
button[data-testid^="stBaseButton-secondary"], button[data-testid^="stBaseButton-secondary"] * { color: var(--plum) !important; }
button[data-testid^="stBaseButton-secondary"]:hover { background: var(--blush); border-color: var(--rose); }
button:focus-visible { outline: 3px solid var(--plum) !important; outline-offset: 2px; }

/* interest cards */
[class*="st-key-interest_card_"] button { min-height: 5.2rem; border-radius: 18px; }

/* ---------- inputs ---------- */
.stTextInput input, .stTextArea textarea { background: #fff; color: #4A1D35; -webkit-text-fill-color: #4A1D35; border-radius: 12px; }
.stTextInput input::placeholder, .stTextArea textarea::placeholder { color: #A98598; -webkit-text-fill-color: #A98598; }
[data-baseweb="select"] * { color: #4A1D35; }
[data-baseweb="input"], [data-baseweb="select"] > div { border-radius: 12px !important; }
.stProgress > div > div > div > div { background: linear-gradient(90deg, #E58BB0, var(--rose)); }

/* ---------- sidebar (dashboard look) ---------- */
section[data-testid="stSidebar"] { background: linear-gradient(180deg, #B03A6F, #8A2B59); }
section[data-testid="stSidebar"] * { color: #fff; }
section[data-testid="stSidebar"] button[data-testid^="stBaseButton-secondary"] {
  background: transparent; border: none; box-shadow: none; justify-content: flex-start; border-radius: 12px; }
section[data-testid="stSidebar"] button[data-testid^="stBaseButton-secondary"] * { color: #fff !important; }
section[data-testid="stSidebar"] button[data-testid^="stBaseButton-secondary"]:hover { background: rgba(255,255,255,.14); }
section[data-testid="stSidebar"] button[data-testid^="stBaseButton-primary"] {
  background: rgba(255,255,255,.24); box-shadow: none; justify-content: flex-start; border-radius: 12px; }
.dr-side-brand { display: flex; align-items: center; gap: .5rem; padding: .2rem .4rem 1rem; font-family: 'Playfair Display', serif; font-weight: 700; font-size: 1.1rem; }
.dr-side-brand svg { width: 26px; height: 26px; }
.dr-side-brand svg * { stroke: #fff; }

@media (max-width: 640px) {
  .block-container { padding: .8rem .8rem 2rem; }
  h1 { font-size: 1.55rem !important; }
  .dr-hero h1 { font-size: 2rem !important; }
}
@media (prefers-reduced-motion: reduce) { * { transition: none !important; } }
:root { color-scheme: light; }
.stApp, .stApp p, .stApp label, .stApp li { color: #4A1D35; }
[data-testid="stWidgetLabel"] p, [data-testid="stWidgetLabel"] label { color: #4A1D35 !important; font-weight: 700; }
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p { color: #7E4F67 !important; opacity: 1 !important; }
[data-baseweb="input"], [data-baseweb="base-input"], [data-baseweb="input"] input { background: #fff !important; color: #4A1D35 !important; -webkit-text-fill-color: #4A1D35 !important; }
input:-webkit-autofill { -webkit-box-shadow: 0 0 0 1000px #fff inset !important; -webkit-text-fill-color: #4A1D35 !important; }
section[data-testid="stSidebar"], section[data-testid="stSidebar"] p, section[data-testid="stSidebar"] span { color: #fff !important; }
[data-baseweb="select"] > div { background: #fff !important; border: 1px solid #EBC3D5 !important; }
[data-baseweb="select"] * { color: #4A1D35 !important; }
[data-baseweb="select"] svg { fill: #7A2A52 !important; }
[data-baseweb="popover"] ul, [data-baseweb="menu"] { background: #fff !important; }
[data-baseweb="popover"] li, [data-baseweb="popover"] li * { color: #4A1D35 !important; }
[data-baseweb="popover"] li:hover { background: #F9DCE8 !important; }
[data-testid="stAlert"] { background: #FFF3F8 !important; border: 1px solid #F0CEDC !important; }
[data-testid="stAlert"], [data-testid="stAlert"] * { color: #4A1D35 !important; }
header[data-testid="stHeader"] { background: transparent !important; box-shadow: none !important; }
[data-testid="stHeader"] * { color: #7A2A52 !important; }
.block-container { padding-top: 3.2rem !important; }
</style>
"""


def apply_theme() -> None:
    """Inject the shared CSS. Call once per run from app.py."""
    st.markdown(_CSS, unsafe_allow_html=True)


## 7. `frontend/components.py` (NEW)


"""Small reusable UI pieces shared by every page."""
import html

import streamlit as st

LOGO_SVG = (
    '<svg viewBox="0 0 64 64" fill="none" stroke="#7A2A52" stroke-width="3" '
    'stroke-linecap="round" stroke-linejoin="round" xmlns="http://www.w3.org/2000/svg">'
    '<path d="M32 8v44M20 52h24M12 18h40"/>'
    '<path d="M12 18 4 36h16L12 18Zm40 0-8 18h16l-8-18Z"/>'
    '<path d="M4 36c0 5 4 8 8 8s8-3 8-8M44 36c0 5 4 8 8 8s8-3 8-8"/>'
    '</svg>'
)

# Which sidebar item stays highlighted on each page.
_NAV_ITEMS = [
    ("dashboard", "Dashboard", "home"),
    ("start_debate", "Start Debate", "play_arrow"),
    ("history", "My History", "history"),
    ("interests", "My Interests", "favorite"),
]
_NAV_ACTIVE = {
    "debate_room": "start_debate",
    "verdict": "start_debate",
}


def brand_bar(username: str | None = None) -> None:
    """Top bar with the logo, and the user's initial when logged in."""
    avatar = ""
    if username:
        avatar = f'<div class="dr-avatar">{html.escape(username[:1].upper())}</div>'
    st.markdown(
        f'<div class="dr-brand">{LOGO_SVG}'
        f'<span class="dr-brand-name">Debate Room</span>{avatar}</div>',
        unsafe_allow_html=True,
    )


def hero(tagline: str = "Think • Debate • Decide") -> None:
    """Big centred logo used on the login and sign-up screens."""
    st.markdown(
        f'<div class="dr-hero">{LOGO_SVG}<h1>Debate Room</h1><p>{tagline}</p></div>',
        unsafe_allow_html=True,
    )


def page_header(title: str, subtitle: str = "", icon: str | None = None,
                align: str = "center") -> None:
    """Page title + subtitle. Use once per page."""
    with st.container(key=f"page_header_{align}"):
        prefix = f":material/{icon}: " if icon else ""
        st.markdown(f"# {prefix}{title}")
        if subtitle:
            st.caption(subtitle)


def chips(items) -> None:
    """Pink pills, e.g. a user's interests."""
    pills = "".join(f'<span class="dr-chip">{html.escape(str(i))}</span>' for i in items)
    st.markdown(pills, unsafe_allow_html=True)


def winner_badge(winner: str) -> str:
    """HTML for the Pro / Con / Tie / Pending pill."""
    safe = html.escape(winner)
    return f'<span class="dr-badge dr-badge-{safe.lower()}">{safe}</span>'


def open_debate(debate) -> None:
    """Load a saved debate into session state and jump to its page."""
    st.session_state["debate_id"] = debate.id
    st.session_state["debate_topic"] = debate.topic
    st.session_state["debate_language"] = debate.language
    st.session_state["debate_mode"] = debate.debate_mode
    st.session_state["number_of_rounds"] = debate.number_of_rounds
    st.session_state["page"] = (
        "verdict" if debate.status == "completed" else "debate_room"
    )
    st.rerun()


def sidebar_nav(current_page: str) -> None:
    """Plum sidebar shown after login."""
    active = _NAV_ACTIVE.get(current_page, current_page)
    with st.sidebar:
        st.markdown(
            f'<div class="dr-side-brand">{LOGO_SVG}<span>Debate Room</span></div>',
            unsafe_allow_html=True,
        )
        for page_key, label, icon in _NAV_ITEMS:
            if st.button(
                f":material/{icon}: {label}",
                key=f"nav_{page_key}",
                use_container_width=True,
                type="primary" if page_key == active else "secondary",
            ):
                if page_key == "start_debate":
                    st.session_state["selected_topic"] = ""
                st.session_state["page"] = page_key
                st.rerun()

        st.write("")
        if st.button(":material/logout: Log Out", key="nav_logout",
                     use_container_width=True):
            st.session_state.clear()
            st.session_state["page"] = "login"
            st.rerun()
