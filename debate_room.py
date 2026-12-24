
import streamlit as st

from database.db import SessionLocal
from database.models import (
    Debate,
    DebateRound,
    DebateParticipant,
    DebateSubmission
)

from backend.debate_service import run_debate_round
from backend.participant_service import submit_human_argument


def display_round(round_data, debate_mode):

    st.divider()

    st.markdown(
        f'<div class="debate-title" style="font-size:21px;">'
        f'Round {round_data.round_number}</div>',
        unsafe_allow_html=True
    )

    pro_col, con_col = st.columns(2, gap="small")

    pro_name = (
        "Pro Agent" if debate_mode == "AI vs AI"
        else "Pro Participant"
    )

    con_name = (
        "Con Agent" if debate_mode == "AI vs AI"
        else "Con Participant"
    )

    with pro_col:
        with st.container(border=True):
            st.markdown(f"### :material/thumb_up: {pro_name}")
            st.caption("SUPPORTING THE TOPIC")
            st.divider()
            st.markdown(
                round_data.pro_argument or "Argument unavailable."
            )

    with con_col:
        with st.container(border=True):
            st.markdown(f"### :material/thumb_down: {con_name}")
            st.caption("OPPOSING THE TOPIC")
            st.divider()
            st.markdown(
                round_data.con_argument or "Argument unavailable."
            )

    with st.container(border=True):

        st.markdown("### :material/gavel: Judge Agent")
        st.caption("ROUND EVALUATION")

        judge_col, score_col = st.columns([3, 1])

        with judge_col:
            st.write(
                round_data.judge_feedback
                or "Judge feedback unavailable."
            )

        with score_col:

            st.metric(
                "Pro Score",
                f"{float(round_data.pro_score or 0):g}/10"
            )

            st.metric(
                "Con Score",
                f"{float(round_data.con_score or 0):g}/10"
            )

            pro_score = float(round_data.pro_score or 0)
            con_score = float(round_data.con_score or 0)

            if pro_score > con_score:
                st.success("Pro wins")
            elif con_score > pro_score:
                st.success("Con wins")
            else:
                st.info("Round tied")


def save_submission(db, participant_id, round_number, argument):

    result = submit_human_argument(
        db,
        participant_id,
        round_number,
        argument
    )

    if result.get("success"):
        st.success("Your argument has been submitted!")
        st.rerun()
    else:
        st.error(
            result.get("error", "Unable to submit argument.")
        )


def show_submission_form(
    db,
    participant,
    round_number,
    label,
    key
):

    existing = db.query(DebateSubmission).filter(
        DebateSubmission.participant_id == participant.id,
        DebateSubmission.round_number == round_number
    ).first()

    if existing:

        st.success(f"{label}: Argument submitted")

        with st.expander("View submitted argument"):
            st.write(existing.argument)

        return True

    st.markdown(f"### {label}")

    with st.form(f"argument_form_{key}_{round_number}"):

        argument = st.text_area(
            "Write your five-point debate argument",
            height=180,
            placeholder=(
                "1. First argument...\n"
                "2. Second argument...\n"
                "3. Third argument...\n"
                "4. Fourth argument...\n"
                "5. Fifth argument..."
            ),
            key=f"argument_text_{key}_{round_number}"
        )

        submitted = st.form_submit_button(
            "Submit Argument",
            use_container_width=True,
            type="primary"
        )

        if submitted:

            if not argument.strip():
                st.error("Please enter your argument.")
            else:
                save_submission(
                    db,
                    participant.id,
                    round_number,
                    argument
                )

    return False


def render_online_debate_section(
    debate_id,
    current_participant_id,
    round_number
):
    """Render live online-room status and the current round submissions."""

    db = SessionLocal()

    try:
        # Fetch the latest participant records on every fragment refresh.
        participants = (
            db.query(DebateParticipant)
            .filter(DebateParticipant.debate_id == debate_id)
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
        participant = next(
            (p for p in participants if p.id == current_participant_id),
            None
        )

        # The other participant's browser may still be displaying the previous
        # round number after the Judge has evaluated it. Check the database on
        # every fragment refresh so both participants can reach the next round
        # or the shared final verdict.
        evaluated_round = (
            db.query(DebateRound)
            .filter(
                DebateRound.debate_id == debate_id,
                DebateRound.round_number == round_number
            )
            .first()
        )

        if evaluated_round:
            debate = db.query(Debate).filter(
                Debate.id == debate_id
            ).first()

            st.markdown("### :material/groups: Online Debate Room")
            st.success(f"Round {round_number} has been evaluated.")
            display_round(
                evaluated_round,
                debate.debate_mode if debate else "Human vs Human"
            )

            if debate and round_number >= debate.number_of_rounds:
                st.success("All debate rounds are completed!")
                if st.button(
                    "View Final Verdict",
                    key=f"online_final_verdict_{debate_id}_{round_number}",
                    use_container_width=True,
                    type="primary"
                ):
                    st.session_state["page"] = "verdict"
                    st.rerun()
            else:
                st.info(
                    "This round is saved. Refreshing the debate room "
                    "will load the next round."
                )
                if st.button(
                    "Continue to Next Round",
                    key=f"online_next_round_{debate_id}_{round_number}",
                    use_container_width=True,
                    type="primary"
                ):
                    st.rerun()

            return

        st.markdown("### :material/groups: Online Debate Room")
        st.caption("Both participants can see the Pro and Con sides.")

        pro_col, con_col = st.columns(2, gap="medium")

        with pro_col:
            with st.container(border=True):
                st.markdown("### :material/thumb_up: PRO")
                if participant and participant.side == "Pro":
                    st.success("YOUR SIDE")
                elif participant and participant.side == "Con":
                    st.info("OPPONENT'S SIDE")

                if pro_participant:
                    st.markdown(f"**{pro_participant.participant_name}**")
                    st.success("Participant connected")
                else:
                    st.warning("Waiting for Pro participant")

        with con_col:
            with st.container(border=True):
                st.markdown("### :material/thumb_down: CON")
                if participant and participant.side == "Con":
                    st.success("YOUR SIDE")
                elif participant and participant.side == "Pro":
                    st.info("OPPONENT'S SIDE")

                if con_participant:
                    st.markdown(f"**{con_participant.participant_name}**")
                    st.success("Participant connected")
                else:
                    st.warning("Waiting for Con participant")

        if len(participants) < 2:
            st.info(
                "Waiting for the second participant to join. "
                "This section refreshes automatically."
            )

        if not participant:
            st.warning(
                "Your participant session could not be found. "
                "Please rejoin using the room code."
            )
            return

        st.divider()
        st.info(f"You are participating on the {participant.side} side.")

        show_submission_form(
            db,
            participant,
            round_number,
            f"{participant.side} Participant",
            "online"
        )

        # Re-read submissions so this refresh sees the opponent's latest save.
        db.expire_all()

        pro_submission = None
        con_submission = None

        if pro_participant:
            pro_submission = (
                db.query(DebateSubmission)
                .filter(
                    DebateSubmission.participant_id == pro_participant.id,
                    DebateSubmission.round_number == round_number
                )
                .first()
            )

        if con_participant:
            con_submission = (
                db.query(DebateSubmission)
                .filter(
                    DebateSubmission.participant_id == con_participant.id,
                    DebateSubmission.round_number == round_number
                )
                .first()
            )

        st.divider()
        st.markdown("### :material/checklist: Submission Status")

        status_col1, status_col2 = st.columns(2)
        with status_col1:
            if pro_submission:
                st.success("Pro argument submitted")
            else:
                st.warning("Waiting for Pro argument")

        with status_col2:
            if con_submission:
                st.success("Con argument submitted")
            else:
                st.warning("Waiting for Con argument")

        if pro_submission and con_submission:
            st.success(
                "Both participants have submitted! "
                "The Judge can now evaluate this round."
            )

            if st.button(
                "Ask Judge to Evaluate Round",
                key=f"online_judge_{debate_id}_{round_number}",
                use_container_width=True,
                type="primary"
            ):
                with st.spinner("Judge is evaluating both arguments..."):
                    result = run_debate_round(db, debate_id)

                if result.get("success"):
                    st.success("Round evaluated!")
                    st.rerun()
                else:
                    st.error(
                        result.get("error", "Unable to evaluate this round.")
                    )

    finally:
        db.close()


if hasattr(st, "fragment"):

    @st.fragment(run_every="3s")
    def show_online_debate_section(
        debate_id,
        current_participant_id,
        round_number
    ):
        render_online_debate_section(
            debate_id,
            current_participant_id,
            round_number
        )

else:

    def show_online_debate_section(
        debate_id,
        current_participant_id,
        round_number
    ):
        render_online_debate_section(
            debate_id,
            current_participant_id,
            round_number
        )

        if st.button(
            "Refresh Debate Room",
            key="refresh_online_debate"
        ):
            st.rerun()

def show_debate_room():

    st.markdown("""
    <style>
    .stApp {
        background: #FFF7FA;
    }

    .block-container {
        max-width: 1450px;
        padding-top: 1rem;
        padding-bottom: 1rem;
    }

    .debate-title {
        text-align: center;
        color: #713D55;
        font-size: 27px;
        font-weight: 750;
        margin-bottom: 3px;
    }

    .debate-topic {
        text-align: center;
        color: #513444;
        font-size: 19px;
        font-weight: 700;
        margin: 8px 0 12px 0;
    }

    .agent-caption {
        text-align: center;
        color: #8B5870;
        font-size: 13px;
        font-weight: 600;
        margin-bottom: 5px;
    }

    [data-testid="stVerticalBlockBorderWrapper"] {
        background: #FFFFFF !important;
        border: 1px solid #F0CEDC !important;
        border-radius: 15px !important;
        padding: 12px !important;
    }

    [data-testid="stVerticalBlockBorderWrapper"] p {
        color: #513444 !important;
        font-size: 16px !important;
        line-height: 1.65 !important;
    }

    [data-testid="stVerticalBlockBorderWrapper"] h3 {
        color: #713D55 !important;
        font-size: 19px !important;
    }

    [data-testid="stMetric"] {
        background: #FFF0F5;
        border: 1px solid #F2D0DE;
        border-radius: 11px;
        padding: 10px;
    }

    [data-testid="stMetricLabel"] {
        color: #85516A !important;
    }

    [data-testid="stMetricValue"] {
        color: #713D55 !important;
    }

    [data-testid="stAlert"] {
        background: #FFF0F5 !important;
        color: #713D55 !important;
        border: 1px solid #EFC8D8 !important;
    }

    .stProgress > div > div > div > div {
        background-color: #D76D98;
    }

    .stButton > button {
        border-radius: 11px !important;
        min-height: 43px;
    }
    </style>
    """, unsafe_allow_html=True)

    debate_id = st.session_state.get("debate_id")

    viewing_reused_debate = (
        st.session_state.get("viewing_reused_debate", False)
        and st.session_state.get("reuse_debate_id") == debate_id
    )

    if not debate_id:

        st.error("No active debate found.")

        if st.button("Back to Dashboard"):
            st.session_state["page"] = "dashboard"
            st.rerun()

        return

    db = SessionLocal()

    try:

        debate = db.query(Debate).filter(
            Debate.id == debate_id
        ).first()

        if not debate:
            st.error("Debate not found.")
            return

        topic = debate.topic
        language = debate.language
        debate_mode = debate.debate_mode
        total_rounds = debate.number_of_rounds

        st.markdown(
            '<div class="debate-title">'
            'Multi-Agent Debate Room</div>',
            unsafe_allow_html=True
        )

        if viewing_reused_debate:

            st.info(
                ":material/history: Viewing your previously saved debate. "
                "All arguments, Judge feedback and scores are retrieved "
                "from your database. No Gemini API calls are made."
            )

        completed_rounds = (
            db.query(DebateRound)
            .filter(DebateRound.debate_id == debate_id)
            .order_by(DebateRound.round_number)
            .all()
        )

        completed_count = len(completed_rounds)

        if total_rounds <= 0:
            st.error("This debate has an invalid round configuration.")
            return

        current_round = min(
            completed_count + 1,
            total_rounds
        )

        st.progress(
            min(completed_count / total_rounds, 1.0),
            text=f"Round {current_round} of {total_rounds}"
        )

        st.markdown(
            f'<div class="debate-topic">'
            f'Topic: {topic}</div>',
            unsafe_allow_html=True
        )

        st.markdown(
            f'<div class="agent-caption">'
            f'Language: {language} &nbsp; | &nbsp; '
            f'{completed_count} of {total_rounds} rounds completed'
            f'</div>',
            unsafe_allow_html=True
        )

        for round_data in completed_rounds:
            display_round(round_data, debate_mode)

        st.divider()

        if viewing_reused_debate:

            if completed_count < total_rounds:

                st.warning(
                    "This saved debate does not contain all expected rounds. "
                    "It is being opened in read-only mode."
                )

            else:

                st.success(
                    "All previously saved debate rounds are displayed."
                )

            if st.button(
                ":material/gavel: View Final Verdict",
                use_container_width=True,
                type="primary"
            ):

                st.session_state["page"] = "verdict"
                st.rerun()

        else:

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

            if completed_count < total_rounds:

                next_round = completed_count + 1

                st.markdown(
                    f'<div class="debate-title" '
                    f'style="font-size:22px;">'
                    f'Round {next_round}</div>',
                    unsafe_allow_html=True
                )

                if debate_mode == "AI vs AI":

                    st.caption(
                        "Both AI agents will present their arguments. "
                        "The Judge will evaluate them."
                    )

                    if st.button(
                        f"Generate Round {next_round}",
                        use_container_width=True,
                        type="primary"
                    ):

                        with st.spinner(
                            "AI agents are preparing and evaluating the round..."
                        ):

                            result = run_debate_round(
                                db,
                                debate_id
                            )

                        if result.get("success"):
                            st.success("Round completed!")
                            st.rerun()
                        else:
                            st.error(result.get("error"))

                elif debate_mode == "Human vs AI":

                    participant_id = st.session_state.get(
                        "participant_id"
                    )

                    participant = db.query(
                        DebateParticipant
                    ).filter(
                        DebateParticipant.id == participant_id,
                        DebateParticipant.debate_id == debate_id
                    ).first() if participant_id else None

                    if not participant:

                        st.warning(
                            "Your participant session could not be found. "
                            "Please return to the debate setup."
                        )

                    else:

                        st.info(
                            f"You are arguing on the "
                            f"{participant.side} side."
                        )

                        submitted = show_submission_form(
                            db,
                            participant,
                            next_round,
                            "Your Argument",
                            "human_ai"
                        )

                        if submitted:

                            st.success(
                                "Your argument is saved. "
                                "The opposing AI agent is ready to respond."
                            )

                            if st.button(
                                "Ask Judge to Evaluate Round",
                                use_container_width=True,
                                type="primary"
                            ):

                                with st.spinner(
                                    "AI is preparing the opposing argument "
                                    "and evaluating both sides..."
                                ):

                                    result = run_debate_round(
                                        db,
                                        debate_id
                                    )

                                if result.get("success"):
                                    st.success("Round evaluated!")
                                    st.rerun()
                                else:
                                    st.error(result.get("error"))

                elif debate_mode == "Human vs Human":

                    setup = st.session_state.get(
                        "human_setup",
                        "Same Device"
                    )

                    if setup == "Same Device":

                        if not pro_participant or not con_participant:

                            st.warning(
                                "Both participants must be registered first."
                            )

                        else:

                            st.info(
                                "Both participants can submit their arguments "
                                "on this device."
                            )

                            pro_col, con_col = st.columns(
                                2,
                                gap="medium"
                            )

                            with pro_col:

                                pro_submitted = show_submission_form(
                                    db,
                                    pro_participant,
                                    next_round,
                                    "Pro Participant",
                                    "local_pro"
                                )

                            with con_col:

                                con_submitted = show_submission_form(
                                    db,
                                    con_participant,
                                    next_round,
                                    "Con Participant",
                                    "local_con"
                                )

                            if pro_submitted and con_submitted:

                                st.success(
                                    "Both arguments have been submitted!"
                                )

                                if st.button(
                                    "Ask Judge to Evaluate Round",
                                    use_container_width=True,
                                    type="primary"
                                ):

                                    with st.spinner(
                                        "Judge is evaluating both arguments..."
                                    ):

                                        result = run_debate_round(
                                            db,
                                            debate_id
                                        )

                                    if result.get("success"):
                                        st.success("Round evaluated!")
                                        st.rerun()
                                    else:
                                        st.error(result.get("error"))

                    else:

                        participant_id = st.session_state.get(
                            "participant_id"
                        )

                        # Room code is shown to the creator.
                        room_code = st.session_state.get("room_code")

                        if room_code:

                            st.markdown(
                                "### :material/vpn_key: Share Your Room Code"
                            )

                            st.info(
                                "Share this code with your opponent "
                                "so they can join your online debate."
                            )

                            st.code(room_code)

                        show_online_debate_section(
                            debate_id,
                            participant_id,
                            next_round
                        )

            else:

                st.success("All debate rounds are completed!")

                if st.button(
                    "View Final Verdict",
                    use_container_width=True,
                    type="primary"
                ):

                    st.session_state["page"] = "verdict"
                    st.rerun()

    except Exception as error:

        st.error(
            f"Unable to display the debate room: {error}"
        )

    finally:

        db.close()

    st.divider()

    if st.button(
        "Back to Dashboard",
        use_container_width=True
    ):

        st.session_state["viewing_reused_debate"] = False
        st.session_state["reuse_debate_id"] = None

        st.session_state["page"] = "dashboard"
        st.rerun()
