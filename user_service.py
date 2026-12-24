
from sqlalchemy.orm import Session

from database.models import User, UserInterest


# ---------------------------------
# SAVE USER INTERESTS
# ---------------------------------

def save_user_interests(
    db: Session,
    user_id: int,
    interests: list
):
    try:
        user = db.query(User).filter(
            User.id == user_id
        ).first()

        if not user:
            return False, "User not found."

        # Clean and remove duplicate interests
        cleaned_interests = {}

        for interest in interests or []:
            if not isinstance(interest, str):
                continue

            interest = interest.strip()

            if interest:
                cleaned_interests[interest.casefold()] = interest

        # Replace previous interests
        db.query(UserInterest).filter(
            UserInterest.user_id == user_id
        ).delete(synchronize_session=False)

        for interest in cleaned_interests.values():
            db.add(
                UserInterest(
                    user_id=user_id,
                    interest=interest
                )
            )

        db.commit()

        return True, "Interests saved successfully."

    except Exception:
        db.rollback()
        return False, "Unable to save interests."


# ---------------------------------
# GET USER INTERESTS
# ---------------------------------

def get_user_interests(
    db: Session,
    user_id: int
):
    return [
        item.interest
        for item in db.query(UserInterest).filter(
            UserInterest.user_id == user_id
        ).all()
    ]


# ---------------------------------
# GET USER PROFILE
# ---------------------------------

def get_user_profile(
    db: Session,
    user_id: int
):
    user = db.query(User).filter(
        User.id == user_id
    ).first()

    if not user:
        return None

    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "created_at": user.created_at
    }
