import streamlit as st

from database.db import SessionLocal
from backend.user_service import save_user_interests, get_user_interests
from frontend.components import page_header


INTEREST_OPTIONS = {
    "Technology": "devices",
    "Education": "school",
    "Science": "science",
    "Politics": "account_balance",
    "Environment": "eco",
    "Business": "business_center",
    "Health": "health_and_safety",
    "Sports": "sports_soccer",
    "Entertainment": "movie",
    "Social Issues": "groups",
    "Artificial Intelligence": "smart_toy",
    "History": "history_edu"
}


def show_interests():

    page_header(
        "Your Interests",
        "Select the topics you enjoy discussing. You can choose more than one.",
        icon="favorite"
    )

    user_id = st.session_state.get("user_id")

    if not user_id:
        st.error("Please log in first.")
        st.session_state["page"] = "login"
        st.rerun()
        return

    db = SessionLocal()

    try:
        existing_interests = get_user_interests(db, user_id)
    except Exception as error:
        st.error(f"Unable to load interests: {error}")
        existing_interests = []
    finally:
        db.close()

    if "selected_interests" not in st.session_state:
        st.session_state["selected_interests"] = set(
            existing_interests or []
        )

    selected = st.session_state["selected_interests"]

    st.markdown("### Select the topics you are interested in")

    columns = st.columns(4, gap="small")

    for index, (interest, icon_name) in enumerate(
        INTEREST_OPTIONS.items()
    ):

        with columns[index % 4]:

            is_selected = interest in selected

            label = (
                f":material/{icon_name}:  "
                f"{interest}  {'✓' if is_selected else '+'}"
            )

            if st.button(
                label,
                key=f"interest_card_{index}",
                use_container_width=True,
                type="primary" if is_selected else "secondary"
            ):

                updated = set(selected)

                if interest in updated:
                    updated.remove(interest)
                else:
                    updated.add(interest)

                st.session_state["selected_interests"] = updated
                st.rerun()

    st.divider()

    selected = st.session_state["selected_interests"]

    st.markdown(
        f'<div class="dr-count">'
        f'{len(selected)} selected'
        f'</div>',
        unsafe_allow_html=True
    )

    if selected:
        st.caption("Selected: " + "  •  ".join(sorted(selected)))

    st.write("")

    if st.button(
        ":material/check_circle: Save Interests and Continue",
        use_container_width=True,
        type="primary"
    ):

        if not selected:
            st.warning("Please select at least one interest.")

        else:
            db = SessionLocal()

            try:
                success, message = save_user_interests(
                    db,
                    user_id,
                    sorted(selected)
                )

                if success:
                    st.session_state["page"] = "dashboard"
                    st.rerun()
                else:
                    st.error(message)

            except Exception as error:
                db.rollback()
                st.error(f"Unable to save interests: {error}")

            finally:
                db.close()

    if st.button("Back to Dashboard", use_container_width=True):
        st.session_state["page"] = "dashboard"
        st.rerun()
