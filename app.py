import streamlit as st
from dotenv import load_dotenv

# Load environment variables before importing project modules
load_dotenv()

from database.db import init_db

from frontend.theme import apply_theme
from frontend.components import brand_bar, sidebar_nav
from frontend.login import show_login
from frontend.signup import show_signup
from frontend.interests import show_interests
from frontend.dashboard import show_dashboard
from frontend.start_debate import show_start_debate
from frontend.debate_room import show_debate_room
from frontend.verdict import show_verdict
from frontend.history import show_history


st.set_page_config(
    page_title="Debate Room",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded",
)

apply_theme()

try:
    init_db()
except Exception as error:
    st.error(f"Database initialisation failed: {error}")
    st.stop()

# ---------- session state ----------
st.session_state.setdefault("page", "login")
st.session_state.setdefault("logged_in", False)

# page name -> (render function, requires login)
PAGES = {
    "login": (show_login, False),
    "signup": (show_signup, False),
    "interests": (show_interests, True),
    "dashboard": (show_dashboard, True),
    "start_debate": (show_start_debate, True),
    "debate_room": (show_debate_room, True),
    "verdict": (show_verdict, True),
    "history": (show_history, True),
}

page = st.session_state["page"]

if page not in PAGES:
    st.session_state["page"] = "login"
    st.rerun()

render, needs_login = PAGES[page]

if needs_login and not st.session_state.get("logged_in"):
    st.session_state["page"] = "login"
    st.rerun()

if st.session_state.get("logged_in"):
    sidebar_nav(page)
    brand_bar(st.session_state.get("username"))
else:
    brand_bar()

render()