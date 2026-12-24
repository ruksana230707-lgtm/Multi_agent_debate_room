
import html
import math
import streamlit as st

from database.db import SessionLocal
from database.models import (
    Debate,
    DebateRound,
    Verdict,
    DebateParticipant
)
from frontend.components import page_header


def show_verdict():

    page_header(
        "Final Verdict",
        "The final evaluation of both debating sides",
        icon="gavel"
    )

    db = SessionLocal()

    try:
        debate_id = st.session_state.get("debate_id")

        # Recover the debate ID using the participant session
        # if it is missing in this browser.
        participant_id = st.session_state.get("participant_id")

        if not debate_id and participant_id:
            participant = db.query(
                DebateParticipant
            ).filter(
                DebateParticipant.id == participant_id
            ).first()

            if participant:
                debate_id = participant.debate_id
                st.session_state["debate_id"] = debate_id

        if not debate_id:
            st.error(
                "No debate found. Please return to your debate room."
            )
            return

        debate = db.query(Debate).filter(
            Debate.id == debate_id
        ).first()

        if not debate:
            st.error("Debate not found.")
            return

        expected_rounds = debate.number_of_rounds or 0

        if expected_rounds <= 0:
            st.error("Invalid debate round configuration.")
            return

        rounds = (
            db.query(DebateRound)
            .filter(
                DebateRound.debate_id == debate_id
            )
            .order_by(DebateRound.round_number)
            .all()
        )

        rounds_by_number = {}

        for round_data in rounds:
            if 1 <= round_data.round_number <= expected_rounds:
                rounds_by_number[round_data.round_number] = round_data

        completed_rounds = []

        for round_number in range(1, expected_rounds + 1):

            round_data = rounds_by_number.get(round_number)

            if not round_data:
                st.warning(
                    f"Round {round_number} has not been completed yet."
                )
                return

            if not (
                round_data.pro_argument
                and round_data.con_argument
                and round_data.judge_feedback
            ):
                st.warning(
                    f"Round {round_number} contains incomplete data."
                )
                return

            try:
                pro_score = float(round_data.pro_score)
                con_score = float(round_data.con_score)

                if not (
                    math.isfinite(pro_score)
                    and math.isfinite(con_score)
                    and 0 <= pro_score <= 10
                    and 0 <= con_score <= 10
                ):
                    st.error(
                        f"Round {round_number} has invalid scores."
                    )
                    return

            except (TypeError, ValueError):
                st.error(
                    f"Round {round_number} has invalid scores."
                )
                return

            completed_rounds.append(round_data)

        participants = (
            db.query(DebateParticipant)
            .filter(
                DebateParticipant.debate_id == debate_id
            )
            .all()
        )

        pro_participant = next(
            (p for p in participants if p.side == "Pro"),
            None
        )

        con_participant = next(
            (p for p in participants if p.side == "Con"),
            None
        )

        pro_name = (
            pro_participant.participant_name
            if pro_participant
            and pro_participant.participant_name
            else "Pro Agent"
        )

        con_name = (
            con_participant.participant_name
            if con_participant
            and con_participant.participant_name
            else "Con Agent"
        )

        # Calculate scores from saved rounds.
        pro_total = sum(
            float(r.pro_score)
            for r in completed_rounds
        )

        con_total = sum(
            float(r.con_score)
            for r in completed_rounds
        )

        if pro_total > con_total:
            winner_name = pro_name
        elif con_total > pro_total:
            winner_name = con_name
        else:
            winner_name = "It's a Tie!"

        strongest_pro = max(
            completed_rounds,
            key=lambda r: float(r.pro_score)
        )

        strongest_con = max(
            completed_rounds,
            key=lambda r: float(r.con_score)
        )

        judge_explanation = "\n\n".join(
            f"Round {r.round_number}:\n{r.judge_feedback}"
            for r in completed_rounds
        )

        # Save or update the verdict once.
        verdict = db.query(Verdict).filter(
            Verdict.debate_id == debate_id
        ).first()

        if verdict is None:
            verdict = Verdict(
                debate_id=debate_id,
                winner=winner_name,
                pro_total_score=pro_total,
                con_total_score=con_total,
                strongest_pro_argument=strongest_pro.pro_argument,
                strongest_con_argument=strongest_con.con_argument,
                judge_explanation=judge_explanation
            )
            db.add(verdict)

        else:
            verdict.winner = winner_name
            verdict.pro_total_score = pro_total
            verdict.con_total_score = con_total
            verdict.strongest_pro_argument = strongest_pro.pro_argument
            verdict.strongest_con_argument = strongest_con.con_argument
            verdict.judge_explanation = judge_explanation

        debate.status = "completed"
        db.commit()

        max_score = expected_rounds * 10

        st.markdown(
            f"""
            <div class="dr-winner">
                <div class="label">OVERALL WINNER</div>
                <div class="name">{html.escape(winner_name)}</div>
            </div>
            """,
            unsafe_allow_html=True
        )

        st.caption(f"Debate mode: {debate.debate_mode}")

        st.subheader("Final Scores")

        pro_col, con_col = st.columns(2, gap="small")

        with pro_col:
            with st.container(key="pro_card_score"):
                st.markdown(f"**{pro_name}**")
                st.metric(
                    "Pro Score",
                    f"{pro_total:g} / {max_score}"
                )
                st.progress(min(pro_total / max_score, 1.0))

        with con_col:
            with st.container(key="con_card_score"):
                st.markdown(f"**{con_name}**")
                st.metric(
                    "Con Score",
                    f"{con_total:g} / {max_score}"
                )
                st.progress(min(con_total / max_score, 1.0))

        st.divider()

        st.subheader("Strongest Arguments")

        pro_col, con_col = st.columns(2, gap="small")

        with pro_col:
            with st.container(key="pro_card_best"):
                st.markdown(f"### {pro_name}")
                st.caption(
                    f"Strongest round: {strongest_pro.round_number}"
                )
                st.divider()
                st.write(strongest_pro.pro_argument)
                st.metric(
                    "Argument Score",
                    f"{float(strongest_pro.pro_score):g}/10"
                )

        with con_col:
            with st.container(key="con_card_best"):
                st.markdown(f"### {con_name}")
                st.caption(
                    f"Strongest round: {strongest_con.round_number}"
                )
                st.divider()
                st.write(strongest_con.con_argument)
                st.metric(
                    "Argument Score",
                    f"{float(strongest_con.con_score):g}/10"
                )

        st.divider()

        st.subheader("Judge's Explanation")

        with st.container(key="judge_card_verdict"):
            st.write(judge_explanation)

        st.divider()

        st.success(
            "The final verdict is available to both debate participants."
        )

        col1, col2 = st.columns(2)

        with col1:
            if st.button(
                "Start Another Debate",
                use_container_width=True,
                type="primary"
            ):
                for key in (
                    "debate_id",
                    "participant_id",
                    "participant_side",
                    "room_code",
                    "human_setup",
                    "viewing_reused_debate",
                    "reuse_debate_id"
                ):
                    st.session_state.pop(key, None)

                st.session_state["selected_topic"] = ""
                st.session_state["debate_topic_input"] = ""
                st.session_state["page"] = "start_debate"
                st.rerun()

        with col2:
            if st.button(
                "Back to Dashboard",
                use_container_width=True
            ):
                st.session_state["viewing_reused_debate"] = False
                st.session_state["reuse_debate_id"] = None
                st.session_state["page"] = "dashboard"
                st.rerun()

    except Exception as error:

        db.rollback()

        st.error(
            f"Unable to display the verdict: {error}"
        )

    finally:
        db.close()
