
import secrets
import string

from database.models import (
    Debate,
    DebateRoom,
    DebateParticipant,
    DebateSubmission
)


# ---------------------------------
# ROOM CODE GENERATION
# ---------------------------------

def generate_room_code(db):
    """Generate a unique 8-character room code."""

    characters = string.ascii_uppercase + string.digits

    for _ in range(20):
        code = "".join(
            secrets.choice(characters)
            for _ in range(8)
        )

        existing = db.query(DebateRoom).filter(
            DebateRoom.room_code == code
        ).first()

        if not existing:
            return code

    raise RuntimeError("Unable to generate a unique room code.")


# ---------------------------------
# CREATE ONLINE ROOM
# ---------------------------------

def create_online_room(
    db,
    debate_id,
    user_id,
    username,
    selected_side="Pro"
):
    """Create an online room with the creator's chosen side."""

    try:

        username = username.strip() if isinstance(username, str) else ""

        selected_side = (
            selected_side.strip().title()
            if isinstance(selected_side, str)
            else ""
        )

        if not username:
            return {
                "success": False,
                "error": "A participant name is required."
            }

        if selected_side not in ("Pro", "Con"):
            return {
                "success": False,
                "error": "Please select Pro or Con."
            }

        debate = db.query(Debate).filter(
            Debate.id == debate_id
        ).first()

        if not debate:
            return {
                "success": False,
                "error": "Debate not found."
            }

        if debate.debate_mode != "Human vs Human":
            return {
                "success": False,
                "error": "This is not a Human vs Human debate."
            }

        if debate.status != "in_progress":
            return {
                "success": False,
                "error": "This debate is no longer active."
            }

        existing_room = db.query(DebateRoom).filter(
            DebateRoom.debate_id == debate_id
        ).first()

        if existing_room:
            return {
                "success": False,
                "error": "A room already exists for this debate."
            }

        existing_participant = db.query(
            DebateParticipant
        ).filter(
            DebateParticipant.debate_id == debate_id
        ).first()

        if existing_participant:
            return {
                "success": False,
                "error": "Participants are already registered."
            }

        room_code = generate_room_code(db)

        opponent_side = (
            "Con" if selected_side == "Pro"
            else "Pro"
        )

        room = DebateRoom(
            debate_id=debate_id,
            room_code=room_code
        )

        participant = DebateParticipant(
            debate_id=debate_id,
            user_id=user_id,
            participant_name=username,
            side=selected_side
        )

        db.add_all([room, participant])
        db.commit()

        db.refresh(room)
        db.refresh(participant)

        return {
            "success": True,
            "room_code": room.room_code,
            "participant_id": participant.id,
            "side": selected_side,
            "opponent_side": opponent_side
        }

    except Exception:
        db.rollback()

        return {
            "success": False,
            "error": "Unable to create the debate room. Please try again."
        }


# ---------------------------------
# JOIN ONLINE ROOM
# ---------------------------------

def join_online_room(
    db,
    room_code,
    user_id,
    username
):
    """Join using the side opposite to the room creator."""

    try:

        if not isinstance(room_code, str):
            return {
                "success": False,
                "error": "Please enter a valid room code."
            }

        code = room_code.strip().upper()

        username = username.strip() if isinstance(username, str) else ""

        if len(code) != 8:
            return {
                "success": False,
                "error": "Invalid room code."
            }

        if not username:
            return {
                "success": False,
                "error": "A participant name is required."
            }

        room = db.query(DebateRoom).filter(
            DebateRoom.room_code == code
        ).first()

        if not room:
            return {
                "success": False,
                "error": "Invalid room code."
            }

        debate = db.query(Debate).filter(
            Debate.id == room.debate_id
        ).first()

        if not debate or debate.status != "in_progress":
            return {
                "success": False,
                "error": "This debate is no longer available."
            }

        existing_participants = db.query(
            DebateParticipant
        ).filter(
            DebateParticipant.debate_id == debate.id
        ).all()

        if user_id is not None and any(
            participant.user_id == user_id
            for participant in existing_participants
        ):
            return {
                "success": False,
                "error": "You are already a participant in this debate."
            }

        if len(existing_participants) >= 2:
            return {
                "success": False,
                "error": "This debate room is already full."
            }

        if len(existing_participants) != 1:
            return {
                "success": False,
                "error": "The room creator has not registered correctly."
            }

        creator = existing_participants[0]

        if creator.side not in ("Pro", "Con"):
            return {
                "success": False,
                "error": "The creator's debate side is invalid."
            }

        opponent_side = (
            "Con" if creator.side == "Pro"
            else "Pro"
        )

        participant = DebateParticipant(
            debate_id=debate.id,
            user_id=user_id,
            participant_name=username,
            side=opponent_side
        )

        db.add(participant)
        db.commit()
        db.refresh(participant)

        return {
            "success": True,
            "debate_id": debate.id,
            "participant_id": participant.id,
            "side": opponent_side
        }

    except Exception:
        db.rollback()

        return {
            "success": False,
            "error": "Unable to join the debate room. Please try again."
        }


# ---------------------------------
# CREATE LOCAL PARTICIPANTS
# ---------------------------------

def create_local_participants(
    db,
    debate_id,
    pro_name,
    con_name
):
    """Register two participants using the same device."""

    try:

        pro_name = pro_name.strip() if isinstance(pro_name, str) else ""
        con_name = con_name.strip() if isinstance(con_name, str) else ""

        if not pro_name or not con_name:
            return {
                "success": False,
                "error": "Both participant names are required."
            }

        debate = db.query(Debate).filter(
            Debate.id == debate_id
        ).first()

        if not debate:
            return {
                "success": False,
                "error": "Debate not found."
            }

        if debate.debate_mode != "Human vs Human":
            return {
                "success": False,
                "error": "This is not a Human vs Human debate."
            }

        if debate.status != "in_progress":
            return {
                "success": False,
                "error": "This debate is no longer active."
            }

        existing = db.query(
            DebateParticipant
        ).filter(
            DebateParticipant.debate_id == debate_id
        ).first()

        if existing:
            return {
                "success": False,
                "error": "Participants are already registered."
            }

        pro = DebateParticipant(
            debate_id=debate_id,
            participant_name=pro_name,
            side="Pro"
        )

        con = DebateParticipant(
            debate_id=debate_id,
            participant_name=con_name,
            side="Con"
        )

        db.add_all([pro, con])
        db.commit()

        db.refresh(pro)
        db.refresh(con)

        return {
            "success": True,
            "pro_id": pro.id,
            "con_id": con.id
        }

    except Exception:
        db.rollback()

        return {
            "success": False,
            "error": "Unable to register participants. Please try again."
        }


# ---------------------------------
# SUBMIT HUMAN ARGUMENT
# ---------------------------------

def submit_human_argument(
    db,
    participant_id,
    round_number,
    argument
):
    """Save one participant's argument for a debate round."""

    try:

        participant = db.query(
            DebateParticipant
        ).filter(
            DebateParticipant.id == participant_id
        ).first()

        if not participant:
            return {
                "success": False,
                "error": "Participant not found."
            }

        debate = db.query(Debate).filter(
            Debate.id == participant.debate_id
        ).first()

        if not debate or debate.status != "in_progress":
            return {
                "success": False,
                "error": "This debate is not active."
            }

        if (
            not isinstance(round_number, int)
            or isinstance(round_number, bool)
            or not (1 <= round_number <= debate.number_of_rounds)
        ):
            return {
                "success": False,
                "error": "Invalid round number."
            }

        if not isinstance(argument, str):
            return {
                "success": False,
                "error": "Please enter a valid argument."
            }

        argument = argument.strip()

        if not argument:
            return {
                "success": False,
                "error": "Please enter your argument."
            }

        existing = db.query(DebateSubmission).filter(
            DebateSubmission.participant_id == participant_id,
            DebateSubmission.round_number == round_number
        ).first()

        if existing:
            return {
                "success": False,
                "error": "You have already submitted this round."
            }

        submission = DebateSubmission(
            participant_id=participant_id,
            round_number=round_number,
            argument=argument
        )

        db.add(submission)
        db.commit()
        db.refresh(submission)

        return {
            "success": True,
            "submission_id": submission.id
        }

    except Exception:
        db.rollback()

        return {
            "success": False,
            "error": "Unable to save your argument. Please try again."
        }
