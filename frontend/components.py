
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
        avatar = (
            f'<div class="dr-avatar">'
            f'{html.escape(username[:1].upper())}'
            f'</div>'
        )

    st.markdown(
        f'<div class="dr-brand">{LOGO_SVG}'
        f'<span class="dr-brand-name">Debate Room</span>{avatar}</div>',
        unsafe_allow_html=True,
    )


def hero(tagline: str = "Think • Debate • Decide") -> None:
    """Big centred logo used on the login and sign-up screens."""
    st.markdown(
        f'<div class="dr-hero">{LOGO_SVG}'
        f'<h1>Debate Room</h1><p>{tagline}</p></div>',
        unsafe_allow_html=True,
    )


def page_header(
    title: str,
    subtitle: str = "",
    icon: str | None = None,
    align: str = "center",
) -> None:
    """Page title + subtitle. Use once per page."""
    with st.container(key=f"page_header_{align}"):
        st.markdown(f"# {title}")

        if subtitle:
            st.caption(subtitle)


def chips(items) -> None:
    """Pink pills, e.g. a user's interests."""
    pills = "".join(
        f'<span class="dr-chip">{html.escape(str(i))}</span>'
        for i in items
    )

    st.markdown(pills, unsafe_allow_html=True)


def winner_badge(winner: str) -> str:
    """HTML for the Pro / Con / Tie / Pending pill."""
    safe = html.escape(winner)

    return (
        f'<span class="dr-badge dr-badge-{safe.lower()}">'
        f'{safe}</span>'
    )


def open_debate(debate) -> None:
    """
    Load a saved debate and open its debate room.

    Complete debates are opened in read-only reuse mode.
    Incomplete debates remain available for normal continuation.
    """

    st.session_state["debate_id"] = debate.id
    st.session_state["debate_topic"] = debate.topic
    st.session_state["debate_language"] = debate.language
    st.session_state["debate_mode"] = debate.debate_mode
    st.session_state["number_of_rounds"] = debate.number_of_rounds
    st.session_state["current_round"] = 1

    # Check whether every expected round has saved arguments
    # and Judge feedback.
    saved_rounds = {
        round_data.round_number: round_data
        for round_data in (debate.rounds or [])
    }

    expected_rounds = range(1, debate.number_of_rounds + 1)

    is_complete = all(
        round_number in saved_rounds
        and bool(saved_rounds[round_number].pro_argument)
        and bool(saved_rounds[round_number].con_argument)
        and bool(saved_rounds[round_number].judge_feedback)
        for round_number in expected_rounds
    )

    if is_complete:
        # Show the saved debate without generating new AI responses.
        st.session_state["viewing_reused_debate"] = True
        st.session_state["reuse_debate_id"] = debate.id
    else:
        # Allow an incomplete debate to continue normally.
        st.session_state["viewing_reused_debate"] = False
        st.session_state["reuse_debate_id"] = None

    st.session_state["page"] = "debate_room"
    st.rerun()


def sidebar_nav(current_page: str) -> None:
    """Plum sidebar shown after login."""
    active = _NAV_ACTIVE.get(current_page, current_page)

    with st.sidebar:
        st.markdown(
            f'<div class="dr-side-brand">{LOGO_SVG}'
            f'<span>Debate Room</span></div>',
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

                    st.session_state["viewing_reused_debate"] = False
                    st.session_state["reuse_debate_id"] = None

                st.session_state["page"] = page_key
                st.rerun()

        st.write("")

        if st.button(
            ":material/logout: Log Out",
            key="nav_logout",
            use_container_width=True,
        ):
            st.session_state.clear()
            st.session_state["page"] = "login"
            st.rerun()
