
import re
import streamlit as st

from database.db import SessionLocal
from backend.auth import register_user
from frontend.components import hero


def is_valid_email(email):
    pattern = r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"
    return re.fullmatch(pattern, email) is not None


def clear_previous_session():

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


def show_signup():

    _, centre, _ = st.columns([1, 1.4, 1])

    with centre:

        hero()

        with st.form("signup_form"):

            st.markdown("### Create Your Account")
            st.caption("Join the debate community!")

            username = st.text_input("Username").strip()
            email = st.text_input("Email Address").strip()

            password = st.text_input(
                "Password",
                type="password"
            )

            confirm_password = st.text_input(
                "Confirm Password",
                type="password"
            )

            submitted = st.form_submit_button(
                "Create Account",
                use_container_width=True,
                type="primary"
            )

            if submitted:

                if not username or not email or not password or not confirm_password:
                    st.error("Please fill in all fields.")

                elif not is_valid_email(email):
                    st.error(
                        "Please enter a valid email address. "
                        "Example: student@gmail.com"
                    )

                elif password != confirm_password:
                    st.error("Passwords do not match.")

                elif len(password) < 8:
                    st.error(
                        "Password must contain at least 8 characters."
                    )

                else:

                    db = SessionLocal()

                    try:

                        user, message = register_user(
                            db,
                            username,
                            email,
                            password
                        )

                        if user:

                            clear_previous_session()

                            st.session_state["user_id"] = user.id
                            st.session_state["username"] = user.username
                            st.session_state["logged_in"] = True

                            st.session_state["selected_interests"] = set()

                            st.session_state["page"] = "interests"

                            st.success("Account created successfully!")
                            st.rerun()

                        else:
                            st.error(message)

                    except Exception as error:
                        db.rollback()
                        st.error(
                            f"Unable to create your account: {error}"
                        )

                    finally:
                        db.close()

        if st.button(
            "Already have an account? Log In",
            use_container_width=True
        ):
            st.session_state["page"] = "login"
            st.rerun()
