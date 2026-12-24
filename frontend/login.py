
import re
import streamlit as st

from database.db import SessionLocal
from backend.auth import authenticate_user
from backend.user_service import get_user_interests
from frontend.components import hero


def is_valid_email(email):
    pattern = r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"
    return re.fullmatch(pattern, email) is not None


def clear_previous_session():
    """Clear temporary data belonging to a previous account."""

    keys_to_clear = [
        "user_id",
        "username",
        "selected_interests",
        "debate_id",
        "debate_topic",
        "debate_language",
        "debate_mode",
        "number_of_rounds",
        "current_round",
        "selected_topic",
        "debate_topic_input",
        "viewing_reused_debate",
        "reuse_debate_id",
        "participant_name",
        "pro_participant_name",
        "con_participant_name",
        "online_room_code",
    ]

    for key in keys_to_clear:
        st.session_state.pop(key, None)


def show_login():

    _, centre, _ = st.columns([1, 1.4, 1])

    with centre:

        hero()

        with st.form("login_form"):

            st.markdown("### Welcome Back!")
            st.caption("Log in to continue your debate journey")

            login_input = st.text_input(
                "Username or Email"
            ).strip()

            password = st.text_input(
                "Password",
                type="password"
            )

            submitted = st.form_submit_button(
                "Log In",
                use_container_width=True,
                type="primary"
            )

            if submitted:

                if not login_input or not password:
                    st.error(
                        "Please enter your username/email and password."
                    )

                elif "@" in login_input and not is_valid_email(login_input):
                    st.error(
                        "Please enter a valid email address. "
                        "Example: student@gmail.com"
                    )

                else:

                    db = SessionLocal()

                    try:

                        user = authenticate_user(
                            db,
                            login_input,
                            password
                        )

                        if user:

                            has_interests = get_user_interests(
                                db,
                                user.id
                            )

                            clear_previous_session()

                            st.session_state["user_id"] = user.id
                            st.session_state["username"] = user.username
                            st.session_state["logged_in"] = True

                            st.session_state["selected_interests"] = set(
                                has_interests or []
                            )

                            st.session_state["page"] = (
                                "dashboard"
                                if has_interests
                                else "interests"
                            )

                            st.success("Login successful!")
                            st.rerun()

                        else:
                            st.error("Invalid username or password.")

                    except Exception as error:
                        st.error(
                            f"Unable to log in right now: {error}"
                        )

                    finally:
                        db.close()

        st.caption("Don't have an account?")

        if st.button(
            "Create an Account",
            use_container_width=True
        ):
            st.session_state["page"] = "signup"
            st.rerun()
