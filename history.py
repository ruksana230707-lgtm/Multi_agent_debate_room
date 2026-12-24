
import streamlit as st

from sqlalchemy import or_

from database.db import SessionLocal
from database.models import (
    Debate,
    DebateParticipant,
    Verdict
)
from frontend.components import (
    page_header,
    winner_badge,
    open_debate
)


def show_history():

    page_header(
        "Your Debate History",
        "View your past debates and results",
        icon="history"
    )

    user_id = st.session_state.get("user_id")

    if not user_id:
        st.error("Please log in first.")
        st.session_state["page"] = "login"
        st.rerun()
        return

    db = SessionLocal()

    try:

        debates = (
            db.query(Debate)
            .filter(
                or_(
                    Debate.user_id == user_id,
                    Debate.participants.any(
                        DebateParticipant.user_id == user_id
                    )
                )
            )
            .order_by(Debate.created_at.desc())
            .all()
        )

        if not debates:

            st.info(
                "No debates yet. Start your first debate!"
            )

        else:

            search_text = st.text_input(
                "Search topics",
                placeholder="Search your debate topics...",
                key="history_search"
            )

            filtered_debates = [
                debate for debate in debates
                if search_text.strip().lower()
                in (debate.topic or "").lower()
            ]

            st.caption(
                f"Showing {len(filtered_debates)} of "
                f"{len(debates)} debates"
            )

            st.markdown("### Previous Debates")

            if filtered_debates:

                header = st.columns([3, 2, 1, 2, 1])

                for column, title in zip(
                    header,
                    ["Topic & Mode", "Date", "Rounds", "Winner", ""]
                ):
                    column.markdown(
                        f'<span class="dr-th">{title}</span>',
                        unsafe_allow_html=True
                    )

                st.divider()

                for debate in filtered_debates:

                    date_text = (
                        debate.created_at.strftime("%d %b %Y")
                        if debate.created_at
                        else "Unavailable"
                    )

                    rounds = sorted(
                        debate.rounds,
                        key=lambda item: item.round_number
                    )

                    expected_rounds = (
                        debate.number_of_rounds or 0
                    )

                    completed_round_numbers = {
                        r.round_number
                        for r in rounds
                        if (
                            r.pro_argument
                            and r.con_argument
                            and r.judge_feedback
                            and r.pro_score is not None
                            and r.con_score is not None
                        )
                    }

                    completed_count = len(
                        completed_round_numbers
                    )

                    is_complete = (
                        expected_rounds > 0
                        and all(
                            number in completed_round_numbers
                            for number in range(
                                1,
                                expected_rounds + 1
                            )
                        )
                    )

                    # Read the saved verdict.
                    verdict = db.query(Verdict).filter(
                        Verdict.debate_id == debate.id
                    ).first()

                    if is_complete and verdict:

                        winner = verdict.winner or "Pending"

                    elif is_complete:

                        # Fallback for debates whose verdict
                        # has not yet been generated.
                        pro_total = sum(
                            float(r.pro_score or 0)
                            for r in rounds
                            if r.round_number in range(
                                1,
                                expected_rounds + 1
                            )
                        )

                        con_total = sum(
                            float(r.con_score or 0)
                            for r in rounds
                            if r.round_number in range(
                                1,
                                expected_rounds + 1
                            )
                        )

                        if pro_total > con_total:
                            winner = "Pro"
                        elif con_total > pro_total:
                            winner = "Con"
                        else:
                            winner = "Tie"

                    else:
                        winner = "Pending"

                    participants = getattr(
                        debate,
                        "participants",
                        []
                    )

                    pro_participant = next(
                        (
                            p for p in participants
                            if p.side == "Pro"
                        ),
                        None
                    )

                    con_participant = next(
                        (
                            p for p in participants
                            if p.side == "Con"
                        ),
                        None
                    )

                    row = st.columns([3, 2, 1, 2, 1])

                    with row[0]:

                        st.markdown(
                            f"**{debate.topic}**"
                        )

                        st.caption(
                            debate.debate_mode or "Debate"
                        )

                        if pro_participant or con_participant:

                            pro_name = (
                                pro_participant.participant_name
                                if pro_participant
                                else "Pro Agent"
                            )

                            con_name = (
                                con_participant.participant_name
                                if con_participant
                                else "Con Agent"
                            )

                            st.caption(
                                f"Pro: {pro_name} | Con: {con_name}"
                            )

                    row[1].write(date_text)

                    row[2].write(
                        f"{completed_count}/{expected_rounds}"
                    )

                    row[3].markdown(
                        winner_badge(winner),
                        unsafe_allow_html=True
                    )

                    if row[4].button(
                        "View",
                        key=f"view_debate_{debate.id}"
                    ):

                        open_debate(debate)

                    st.divider()

            else:

                st.info(
                    "No matching debate topics found."
                )

    except Exception as error:

        st.error(
            f"Unable to load debate history: {error}"
        )

    finally:
        db.close()

    st.divider()

    if st.button(
        "Start a New Debate",
        type="primary",
        use_container_width=True
    ):

        st.session_state["selected_topic"] = ""
        st.session_state["debate_topic_input"] = ""

        st.session_state["viewing_reused_debate"] = False
        st.session_state["reuse_debate_id"] = None

        st.session_state["page"] = "start_debate"
        st.rerun()

    if st.button(
        "Back to Dashboard",
        use_container_width=True
    ):

        st.session_state["page"] = "dashboard"
        st.rerun()
