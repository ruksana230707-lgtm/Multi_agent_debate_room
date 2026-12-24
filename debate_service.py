
import math

from database.models import (
    Debate,
    DebateRound,
    Verdict,
    DebateParticipant,
    DebateSubmission
)

from agents.round_agents import (
    generate_full_round,
    generate_human_ai_round,
    evaluate_human_round
)


# ---------------------------------
# CREATE DEBATE
# ---------------------------------

def create_debate(
    db,
    user_id,
    topic,
    language,
    debate_mode,
    number_of_rounds
):
    try:
        if not isinstance(topic, str) or not topic.strip():
            raise ValueError("A debate topic is required.")

        if not isinstance(number_of_rounds, int) or not (
            1 <= number_of_rounds <= 10
        ):
            raise ValueError("Invalid number of rounds.")

        debate = Debate(
            user_id=user_id,
            topic=topic.strip(),
            language=language,
            debate_mode=debate_mode,
            number_of_rounds=number_of_rounds,
            status="in_progress"
        )

        db.add(debate)
        db.commit()
        db.refresh(debate)

        return debate

    except Exception:
        db.rollback()
        raise


# ---------------------------------
# PREVIOUS ARGUMENTS
# ---------------------------------

def _get_previous_arguments(rounds):

    arguments = []

    for item in rounds:

        if item.pro_argument:
            arguments.append(
                f"Round {item.round_number} PRO: "
                f"{item.pro_argument}"
            )

        if item.con_argument:
            arguments.append(
                f"Round {item.round_number} CON: "
                f"{item.con_argument}"
            )

    return arguments


def get_user_previous_topic_arguments(
    db,
    user_id,
    topic,
    exclude_debate_id=None
):
    """Retrieve a limited history for the same user's topic."""

    query = db.query(Debate).filter(
        Debate.user_id == user_id,
        Debate.topic.ilike(topic.strip())
    )

    if exclude_debate_id is not None:
        query = query.filter(
            Debate.id != exclude_debate_id
        )

    previous_debates = query.order_by(
        Debate.created_at.desc()
    ).limit(3).all()

    previous_arguments = []

    for previous_debate in previous_debates:

        previous_rounds = db.query(
            DebateRound
        ).filter(
            DebateRound.debate_id == previous_debate.id
        ).order_by(
            DebateRound.round_number.desc()
        ).limit(3).all()

        previous_arguments.extend(
            _get_previous_arguments(
                list(reversed(previous_rounds))
            )
        )

    return previous_arguments[-6:]


# ---------------------------------
# HUMAN SUBMISSIONS
# ---------------------------------

def _get_human_submission(
    db,
    participant,
    round_number
):

    return db.query(DebateSubmission).filter(
        DebateSubmission.participant_id == participant.id,
        DebateSubmission.round_number == round_number
    ).first()


# ---------------------------------
# PARTICIPANT NAMES
# ---------------------------------

def _get_participant_names(db, debate_id):

    participants = db.query(
        DebateParticipant
    ).filter(
        DebateParticipant.debate_id == debate_id
    ).all()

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
        if pro_participant else "Pro"
    )

    con_name = (
        con_participant.participant_name
        if con_participant else "Con"
    )

    return pro_name, con_name


# ---------------------------------
# VALIDATE AGENT RESPONSE
# ---------------------------------

def _validate_agent_result(result):

    if not isinstance(result, dict):
        return None, "The debate agent returned an invalid response."

    # Preserve actual Gemini/API error messages.
    if result.get("error"):
        return None, str(result["error"])

    required_fields = [
        "pro_argument",
        "con_argument",
        "pro_score",
        "con_score",
        "judge_feedback"
    ]

    for field in required_fields:
        value = result.get(field)

        if value is None or not str(value).strip():
            return None, (
                "The debate agent returned an incomplete response. "
                "Please try again."
            )

    try:
        pro_score = float(result["pro_score"])
        con_score = float(result["con_score"])

        if not (
            math.isfinite(pro_score)
            and math.isfinite(con_score)
            and 0 <= pro_score <= 10
            and 0 <= con_score <= 10
        ):
            raise ValueError

    except (ValueError, TypeError):
        return None, "The Judge returned invalid scores."

    validated = {
        "pro_argument": str(result["pro_argument"]).strip(),
        "con_argument": str(result["con_argument"]).strip(),
        "pro_score": pro_score,
        "con_score": con_score,
        "judge_feedback": str(result["judge_feedback"]).strip()
    }

    return validated, None


# ---------------------------------
# RUN DEBATE ROUND
# ---------------------------------

def run_debate_round(db, debate_id):

    try:
        debate = db.query(Debate).filter(
            Debate.id == debate_id
        ).first()

        if not debate:
            return {
                "success": False,
                "error": "Debate not found."
            }

        if debate.status != "in_progress":
            return {
                "success": False,
                "error": "This debate is not active."
            }

        if not isinstance(debate.number_of_rounds, int) or not (
            1 <= debate.number_of_rounds <= 10
        ):
            return {
                "success": False,
                "error": "Invalid debate round configuration."
            }

        previous_rounds = db.query(
            DebateRound
        ).filter(
            DebateRound.debate_id == debate_id
        ).order_by(
            DebateRound.round_number
        ).all()

        existing_numbers = [
            item.round_number
            for item in previous_rounds
        ]

        if len(existing_numbers) != len(set(existing_numbers)):
            return {
                "success": False,
                "error": "Duplicate debate rounds were detected."
            }

        existing_numbers = set(existing_numbers)

        round_number = next(
            (
                number
                for number in range(
                    1,
                    debate.number_of_rounds + 1
                )
                if number not in existing_numbers
            ),
            None
        )

        if round_number is None:
            return {
                "success": False,
                "error": "All debate rounds are already completed."
            }

        previous_arguments = _get_previous_arguments(
            previous_rounds
        )

        old_topic_arguments = get_user_previous_topic_arguments(
            db=db,
            user_id=debate.user_id,
            topic=debate.topic,
            exclude_debate_id=debate.id
        )

        # Keep prompt history short to reduce unnecessary tokens.
        combined_history = (
            old_topic_arguments + previous_arguments
        )[-8:]

        # ---------------------------------
        # AI VS AI
        # ---------------------------------

        if debate.debate_mode == "AI vs AI":

            result = generate_full_round(
                topic=debate.topic,
                language=debate.language,
                round_number=round_number,
                previous_arguments=combined_history
            )

        else:

            participants = db.query(
                DebateParticipant
            ).filter(
                DebateParticipant.debate_id == debate_id
            ).all()

            pro_participant = next(
                (p for p in participants if p.side == "Pro"),
                None
            )

            con_participant = next(
                (p for p in participants if p.side == "Con"),
                None
            )

            # ---------------------------------
            # HUMAN VS AI
            # ---------------------------------

            if debate.debate_mode == "Human vs AI":

                human_participant = next(
                    (
                        p for p in participants
                        if p.side in ("Pro", "Con")
                    ),
                    None
                )

                if not human_participant:
                    return {
                        "success": False,
                        "error": "Human participant has not been registered."
                    }

                submission = _get_human_submission(
                    db,
                    human_participant,
                    round_number
                )

                if not submission:
                    return {
                        "success": False,
                        "error": (
                            f"Submit your Round {round_number} "
                            "argument before continuing."
                        )
                    }

                result = generate_human_ai_round(
                    topic=debate.topic,
                    human_side=human_participant.side,
                    human_argument=submission.argument,
                    language=debate.language,
                    round_number=round_number,
                    previous_arguments=combined_history
                )

            # ---------------------------------
            # HUMAN VS HUMAN
            # ---------------------------------

            elif debate.debate_mode == "Human vs Human":

                if not pro_participant or not con_participant:
                    return {
                        "success": False,
                        "error": "Both participants must join first."
                    }

                pro_submission = _get_human_submission(
                    db,
                    pro_participant,
                    round_number
                )

                con_submission = _get_human_submission(
                    db,
                    con_participant,
                    round_number
                )

                if not pro_submission or not con_submission:
                    return {
                        "success": False,
                        "error": (
                            "Both participants must submit their "
                            "arguments before judging."
                        )
                    }

                result = evaluate_human_round(
                    topic=debate.topic,
                    pro_argument=pro_submission.argument,
                    con_argument=con_submission.argument,
                    language=debate.language,
                    round_number=round_number,
                    previous_arguments=combined_history
                )

            else:
                return {
                    "success": False,
                    "error": "Unsupported debate mode."
                }

        # ---------------------------------
        # VALIDATE RESULT
        # ---------------------------------

        validated, validation_error = _validate_agent_result(
            result
        )

        if validation_error:
            return {
                "success": False,
                "error": validation_error
            }

        # Check again before inserting.
        existing_round = db.query(DebateRound).filter(
            DebateRound.debate_id == debate_id,
            DebateRound.round_number == round_number
        ).first()

        if existing_round:
            return {
                "success": False,
                "error": "This round has already been saved."
            }

        debate_round = DebateRound(
            debate_id=debate_id,
            round_number=round_number,
            pro_argument=validated["pro_argument"],
            con_argument=validated["con_argument"],
            pro_score=validated["pro_score"],
            con_score=validated["con_score"],
            judge_feedback=validated["judge_feedback"]
        )

        db.add(debate_round)
        db.flush()

        if round_number == debate.number_of_rounds:
            verdict = finalize_debate(db, debate_id)

            if verdict is None:
                db.rollback()

                return {
                    "success": False,
                    "error": "Unable to finalize the debate."
                }

        db.commit()

        pro_score = validated["pro_score"]
        con_score = validated["con_score"]

        return {
            "success": True,
            "round_number": round_number,
            "pro_argument": validated["pro_argument"],
            "con_argument": validated["con_argument"],
            "pro_score": pro_score,
            "con_score": con_score,
            "round_winner": (
                "Pro" if pro_score > con_score
                else "Con" if con_score > pro_score
                else "Tie"
            ),
            "judge_feedback": validated["judge_feedback"]
        }

    except Exception:
        db.rollback()

        return {
            "success": False,
            "error": (
                "Unable to complete this debate round. "
                "Please try again."
            )
        }


# ---------------------------------
# FINALIZE DEBATE
# ---------------------------------

def finalize_debate(db, debate_id):

    debate = db.query(Debate).filter(
        Debate.id == debate_id
    ).first()

    if not debate:
        return None

    rounds = db.query(
        DebateRound
    ).filter(
        DebateRound.debate_id == debate_id
    ).order_by(
        DebateRound.round_number
    ).all()

    expected_numbers = set(
        range(1, debate.number_of_rounds + 1)
    )

    actual_numbers = [
        item.round_number
        for item in rounds
    ]

    # Reject missing or duplicate rounds.
    if (
        len(actual_numbers) != debate.number_of_rounds
        or set(actual_numbers) != expected_numbers
    ):
        return None

    # Validate all saved round data.
    for item in rounds:

        if not (
            item.pro_argument
            and item.con_argument
            and item.judge_feedback
        ):
            return None

        try:
            pro_score = float(item.pro_score)
            con_score = float(item.con_score)

            if not (
                math.isfinite(pro_score)
                and math.isfinite(con_score)
                and 0 <= pro_score <= 10
                and 0 <= con_score <= 10
            ):
                return None

        except (ValueError, TypeError):
            return None

    pro_total = sum(
        float(item.pro_score)
        for item in rounds
    )

    con_total = sum(
        float(item.con_score)
        for item in rounds
    )

    pro_name, con_name = _get_participant_names(
        db,
        debate_id
    )

    if debate.debate_mode == "AI vs AI":
        pro_name = "Pro Agent"
        con_name = "Con Agent"

    if pro_total > con_total:
        winner = pro_name

    elif con_total > pro_total:
        winner = con_name

    else:
        winner = "It's a Tie!"

    strongest_pro = max(
        rounds,
        key=lambda item: float(item.pro_score)
    )

    strongest_con = max(
        rounds,
        key=lambda item: float(item.con_score)
    )

    judge_explanation = "\n\n".join(
        f"Round {item.round_number}:\n"
        f"{item.judge_feedback}"
        for item in rounds
    )

    verdict = db.query(Verdict).filter(
        Verdict.debate_id == debate_id
    ).first()

    if verdict is None:
        verdict = Verdict(
            debate_id=debate_id
        )
        db.add(verdict)

    verdict.winner = winner
    verdict.pro_total_score = pro_total
    verdict.con_total_score = con_total

    verdict.strongest_pro_argument = (
        strongest_pro.pro_argument
    )

    verdict.strongest_con_argument = (
        strongest_con.con_argument
    )

    verdict.judge_explanation = judge_explanation

    debate.status = "completed"

    db.flush()

    return verdict
