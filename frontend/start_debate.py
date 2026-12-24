
import re
import math
import streamlit as st

from database.db import SessionLocal
from database.models import (
    Debate,
    DebateRound,
    DebateParticipant
)

from backend.debate_service import create_debate
from backend.user_service import get_user_interests

from backend.participant_service import (
    create_local_participants,
    create_online_room,
    join_online_room
)

from frontend.dashboard import get_personalised_topics


def choose_topic(suggestion):
    st.session_state["debate_topic_input"] = suggestion
    st.session_state["selected_topic"] = suggestion


def validate_topic(topic):
    """Basic local topic validation without using Gemini."""

    topic = topic.strip()

    if not topic:
        return False, "Please enter or select a debate topic."

    words = topic.split()

    if len(words) < 3:
        return False, "Please enter a meaningful topic using at least three words."

    if not re.search(r"[A-Za-z\u0B80-\u0BFF]", topic):
        return False, "Please enter a valid topic using words."

    if re.search(r"(.)\1{4,}", topic, re.IGNORECASE):
        return False, "Your topic contains repeated characters."

    tokens = re.findall(r"[A-Za-z\u0B80-\u0BFF]+", topic)

    if len(tokens) < 3:
        return False, "Please enter at least three meaningful words."

    keyboard_patterns = [
        "asdfghjkl",
        "qwertyuiop",
        "zxcvbnm",
        "poiuytrewq",
        "lkjhgfdsa",
        "mnbvcxz"
    ]

    normalised = re.sub(r"[^a-z]", "", topic.lower())

    if any(pattern in normalised for pattern in keyboard_patterns):
        return False, "This doesn't look like a valid debate topic."

    english_words = [
        word for word in tokens
        if re.fullmatch(r"[A-Za-z]+", word)
    ]

    for word in english_words:
        if len(word) >= 5:
            vowel_count = sum(
                character in "aeiou"
                for character in word.lower()
            )

            if vowel_count == 0:
                return False, "Please enter meaningful words instead of random characters."

    normalised_words = [word.lower() for word in tokens]

    if len(normalised_words) >= 3:
        unique_ratio = len(set(normalised_words)) / len(normalised_words)

        if unique_ratio < 0.5:
            return False, "Your topic repeats the same words."

    return True, ""


def normalise_topic(topic):
    """Make topic comparison case-insensitive and whitespace-insensitive."""

    return " ".join((topic or "").strip().lower().split())


def find_previous_debate(
    db,
    user_id,
    topic,
    language,
    debate_mode,
    number_of_rounds
):
    """Find a complete saved debate matching the selected settings."""

    target_topic = normalise_topic(topic)

    previous_debates = (
        db.query(Debate)
        .filter(
            Debate.user_id == user_id,
            Debate.language == language,
            Debate.debate_mode == debate_mode,
            Debate.number_of_rounds == number_of_rounds
        )
        .order_by(Debate.created_at.desc())
        .all()
    )

    for previous_debate in previous_debates:

        if normalise_topic(previous_debate.topic) != target_topic:
            continue

        saved_rounds = (
            db.query(DebateRound)
            .filter(
                DebateRound.debate_id == previous_debate.id
            )
            .order_by(DebateRound.round_number)
            .all()
        )

        rounds_by_number = {
            item.round_number: item
            for item in saved_rounds
        }

        all_rounds_complete = True

        for round_number in range(1, number_of_rounds + 1):

            saved_round = rounds_by_number.get(round_number)

            if not saved_round:
                all_rounds_complete = False
                break

            if not saved_round.pro_argument or not saved_round.con_argument:
                all_rounds_complete = False
                break

            if not saved_round.judge_feedback:
                all_rounds_complete = False
                break

            if saved_round.pro_score is None or saved_round.con_score is None:
                all_rounds_complete = False
                break

            try:
                pro_score = float(saved_round.pro_score)
                con_score = float(saved_round.con_score)

                if not (
                    math.isfinite(pro_score)
                    and math.isfinite(con_score)
                    and 0 <= pro_score <= 10
                    and 0 <= con_score <= 10
                ):
                    all_rounds_complete = False
                    break

            except (TypeError, ValueError):
                all_rounds_complete = False
                break

        if all_rounds_complete:
            return previous_debate

    return None


def open_previous_debate(debate):
    """Open saved debate data without generating new AI content."""

    st.session_state["debate_id"] = debate.id
    st.session_state["debate_topic"] = debate.topic
    st.session_state["debate_language"] = debate.language
    st.session_state["debate_mode"] = debate.debate_mode
    st.session_state["number_of_rounds"] = debate.number_of_rounds

    st.session_state["current_round"] = debate.number_of_rounds
    st.session_state["debate_results"] = []

    st.session_state["viewing_reused_debate"] = True
    st.session_state["reuse_debate_id"] = debate.id

    st.session_state.pop("participant_id", None)
    st.session_state.pop("participant_side", None)
    st.session_state.pop("pro_participant_id", None)
    st.session_state.pop("con_participant_id", None)
    st.session_state.pop("room_code", None)

    st.session_state["page"] = "debate_room"
    st.rerun()


def show_start_debate():

    st.markdown("""
    <style>
    .block-container {
        max-width: 1100px;
        padding-top: 1rem;
    }

    .start-heading {
        color: #713D55;
        font-size: 30px;
        font-weight: 800;
    }

    .start-subtitle {
        color: #90647A;
        font-size: 16px;
        margin-bottom: 18px;
    }

    .topic-card-title {
        color: #713D55;
        font-size: 16px;
        font-weight: 700;
        min-height: 65px;
    }

    [data-testid="stVerticalBlockBorderWrapper"] {
        background: #FFFFFF !important;
        border: 1px solid #F0CEDC !important;
        border-radius: 14px !important;
        padding: 12px !important;
    }

    .stButton > button {
        border-radius: 10px !important;
        min-height: 42px;
        font-size: 14px !important;
    }

    [data-baseweb="select"] > div {
        background: white;
        border-radius: 9px;
    }
    </style>
    """, unsafe_allow_html=True)

    st.markdown(
        '<div class="start-heading">Start a Debate</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="start-subtitle">'
        'Configure your debate settings and challenge different perspectives.'
        '</div>',
        unsafe_allow_html=True
    )

    user_id = st.session_state.get("user_id")
    username = st.session_state.get("username", "User")

    db = SessionLocal()

    try:
        interests = get_user_interests(db, user_id) if user_id else []
    except Exception as error:
        st.error(f"Unable to load your interests: {error}")
        interests = []
    finally:
        db.close()

    # DEBATE CONFIGURATION

    st.markdown("### Debate Configuration")

    col1, col2, col3 = st.columns(3)

    with col1:
        language = st.selectbox(
            ":material/language: Language",
            ["English", "Tamil", "Hindi"]
        )

    with col2:
        debate_mode = st.selectbox(
            ":material/groups: Debate Mode",
            ["AI vs AI", "Human vs AI", "Human vs Human"]
        )

    with col3:
        number_of_rounds = st.selectbox(
            ":material/replay: Number of Rounds",
            [1, 2, 3, 4, 5],
            index=2,
            format_func=lambda x: (
                f"{x} Round{'s' if x > 1 else ''}"
            )
        )

    # HUMAN VS AI SETTINGS

    human_side = "Pro"

    if debate_mode == "Human vs AI":

        st.divider()
        st.markdown("### Human vs AI Setup")

        human_side = st.radio(
            "Choose your debate side",
            ["Pro", "Con"],
            horizontal=True,
            key="human_ai_side"
        )

        st.info(
            f"You will argue on the {human_side} side. "
            f"The AI will automatically take the "
            f"{'Con' if human_side == 'Pro' else 'Pro'} side."
        )

    # HUMAN VS HUMAN SETTINGS

    human_setup = None
    pro_name = ""
    con_name = ""
    room_action = None
    room_code_input = ""
    online_creator_side = "Pro"

    if debate_mode == "Human vs Human":

        st.divider()
        st.markdown("### Human vs Human Setup")

        human_setup = st.radio(
            "How would you like to play?",
            [
                "Same Device",
                "Different Devices (Online Room)"
            ],
            horizontal=True,
            key="human_setup_choice"
        )

        if human_setup == "Same Device":

            pro_name = st.text_input(
                "Pro participant name",
                value=username,
                key="local_pro_name"
            )

            con_name = st.text_input(
                "Con participant name",
                placeholder="Enter second participant name",
                key="local_con_name"
            )

            st.info(
                "Both participants will take turns submitting "
                "their arguments on this device."
            )

        else:

            room_action = st.radio(
                "Online room",
                ["Create a Room", "Join a Room"],
                horizontal=True,
                key="online_room_action"
            )

            if room_action == "Join a Room":

                room_code_input = st.text_input(
                    "Enter room code",
                    placeholder="Example: AB12CD34",
                    max_chars=12,
                    key="join_room_code"
                )

                st.info(
                    "Enter the room code shared by the room creator. "
                    "You will automatically receive the opposite debate side."
                )

            else:

                st.markdown("#### Choose Your Debate Side")

                online_creator_side = st.radio(
                    "Select the side you want to argue",
                    ["Pro", "Con"],
                    horizontal=True,
                    key="online_creator_side"
                )

                opponent_side = (
                    "Con" if online_creator_side == "Pro" else "Pro"
                )

                st.info(
                    f"You will be assigned **{online_creator_side}**. "
                    f"Your opponent will automatically be assigned **{opponent_side}** "
                    f"when they join using your room code."
                )

    # DETERMINE WHETHER THIS USER IS JOINING A ROOM

    joining_online_room = (
        debate_mode == "Human vs Human"
        and human_setup == "Different Devices (Online Room)"
        and room_action == "Join a Room"
    )

    # TOPIC SELECTION

    final_topic = ""

    if not joining_online_room:

        st.divider()
        st.markdown("### Enter Topic or Choose from Suggestions")

        if "selected_topic" not in st.session_state:
            st.session_state["selected_topic"] = ""

        if "debate_topic_input" not in st.session_state:
            st.session_state["debate_topic_input"] = (
                st.session_state["selected_topic"]
            )

        topic = st.text_input(
            "Debate topic",
            placeholder="Enter a debate topic...",
            key="debate_topic_input"
        )

        st.session_state["selected_topic"] = topic
        final_topic = topic.strip()

        st.markdown("### Suggested Topics for You")

        if interests:
            st.caption(
                "Based on your interests: " + ", ".join(interests)
            )
        else:
            st.caption("Explore these suggested debate topics.")

        suggestions = get_personalised_topics(interests)

        topic_columns = st.columns(3, gap="small")

        for index, suggestion in enumerate(suggestions):

            with topic_columns[index % 3]:

                with st.container(border=True):

                    st.markdown(
                        f'<div class="topic-card-title">'
                        f'{suggestion}</div>',
                        unsafe_allow_html=True
                    )

                    st.button(
                        "Choose Topic",
                        key=f"choose_topic_{index}",
                        use_container_width=True,
                        on_click=choose_topic,
                        args=(suggestion,)
                    )

    st.divider()

    # START DEBATE

    if st.button(
        ":material/play_arrow: Start Debate",
        use_container_width=True,
        type="primary",
        key="start_debate_button"
    ):

        if not user_id:
            st.error("Please log in before starting a debate.")

        elif joining_online_room and not room_code_input.strip():
            st.warning("Please enter the room code.")

        elif (
            not joining_online_room
            and not validate_topic(final_topic)[0]
        ):
            st.error(validate_topic(final_topic)[1])

        else:

            db = SessionLocal()

            try:

                with st.spinner("Preparing your debate..."):

                    # JOIN AN EXISTING ONLINE ROOM

                    if joining_online_room:

                        result = join_online_room(
                            db=db,
                            room_code=room_code_input.strip(),
                            user_id=user_id,
                            username=username
                        )

                        if not result.get("success"):
                            st.error(
                                result.get("error", "Unable to join the room.")
                            )

                        else:

                            debate = db.query(Debate).filter(
                                Debate.id == result["debate_id"]
                            ).first()

                            if not debate:
                                st.error("The debate could not be found.")

                            else:

                                st.session_state["debate_id"] = debate.id
                                st.session_state["debate_topic"] = debate.topic
                                st.session_state["debate_language"] = debate.language
                                st.session_state["debate_mode"] = debate.debate_mode
                                st.session_state["number_of_rounds"] = debate.number_of_rounds

                                st.session_state["current_round"] = 1
                                st.session_state["debate_results"] = []

                                st.session_state["viewing_reused_debate"] = False
                                st.session_state["reuse_debate_id"] = None

                                st.session_state["participant_id"] = result["participant_id"]
                                st.session_state["participant_side"] = result["side"]
                                st.session_state["human_setup"] = "Online"

                                st.session_state.pop("pro_participant_id", None)
                                st.session_state.pop("con_participant_id", None)
                                st.session_state.pop("room_code", None)

                                st.session_state["page"] = "debate_room"

                                st.rerun()

                    else:

                        valid, message = validate_topic(final_topic)

                        if not valid:
                            st.error(message)

                        else:

                            # CHECK FOR A PREVIOUS DEBATE

                            previous_debate = find_previous_debate(
                                db=db,
                                user_id=user_id,
                                topic=final_topic,
                                language=language,
                                debate_mode=debate_mode,
                                number_of_rounds=number_of_rounds
                            )

                            if previous_debate:

                                st.session_state["reuse_notice"] = True

                                open_previous_debate(previous_debate)

                            else:

                                # CHECK PARTICIPANT NAMES

                                if (
                                    debate_mode == "Human vs Human"
                                    and human_setup == "Same Device"
                                    and (
                                        not pro_name.strip()
                                        or not con_name.strip()
                                    )
                                ):
                                    st.warning(
                                        "Please enter both participant names."
                                    )

                                else:

                                    # CREATE A NEW DEBATE

                                    debate = create_debate(
                                        db=db,
                                        user_id=user_id,
                                        topic=final_topic,
                                        language=language,
                                        debate_mode=debate_mode,
                                        number_of_rounds=number_of_rounds
                                    )

                                    st.session_state["debate_id"] = debate.id
                                    st.session_state["debate_topic"] = final_topic
                                    st.session_state["debate_language"] = language
                                    st.session_state["debate_mode"] = debate_mode
                                    st.session_state["number_of_rounds"] = number_of_rounds

                                    st.session_state["current_round"] = 1
                                    st.session_state["debate_results"] = []

                                    st.session_state["viewing_reused_debate"] = False
                                    st.session_state["reuse_debate_id"] = None

                                    # CLEAR OLD PARTICIPANT DETAILS

                                    st.session_state.pop("participant_id", None)
                                    st.session_state.pop("participant_side", None)
                                    st.session_state.pop("pro_participant_id", None)
                                    st.session_state.pop("con_participant_id", None)
                                    st.session_state.pop("room_code", None)

                                    # HUMAN VS AI

                                    if debate_mode == "Human vs AI":

                                        participant = DebateParticipant(
                                            debate_id=debate.id,
                                            user_id=user_id,
                                            participant_name=username,
                                            side=human_side
                                        )

                                        db.add(participant)
                                        db.commit()
                                        db.refresh(participant)

                                        st.session_state["participant_id"] = participant.id
                                        st.session_state["participant_side"] = human_side

                                    # SAME DEVICE HUMAN VS HUMAN

                                    elif (
                                        debate_mode == "Human vs Human"
                                        and human_setup == "Same Device"
                                    ):

                                        result = create_local_participants(
                                            db=db,
                                            debate_id=debate.id,
                                            pro_name=pro_name,
                                            con_name=con_name
                                        )

                                        if not result.get("success"):
                                            raise ValueError(result.get("error"))

                                        st.session_state["pro_participant_id"] = result["pro_id"]
                                        st.session_state["con_participant_id"] = result["con_id"]
                                        st.session_state["human_setup"] = "Same Device"

                                    # CREATE ONLINE ROOM

                                    elif (
                                        debate_mode == "Human vs Human"
                                        and human_setup == "Different Devices (Online Room)"
                                    ):

                                        result = create_online_room(
                                            db=db,
                                            debate_id=debate.id,
                                            user_id=user_id,
                                            username=username,
                                            selected_side=online_creator_side
                                        )

                                        if not result.get("success"):
                                            raise ValueError(result.get("error"))

                                        st.session_state["participant_id"] = result["participant_id"]
                                        st.session_state["participant_side"] = result["side"]
                                        st.session_state["room_code"] = result["room_code"]
                                        st.session_state["human_setup"] = "Online"

                                    st.session_state["page"] = "debate_room"

                                    st.rerun()

            except Exception as error:

                db.rollback()

                st.error(
                    f"Unable to start debate: {error}"
                )

            finally:
                db.close()

    if st.button("Back to Dashboard"):
        st.session_state["page"] = "dashboard"
        st.rerun()
