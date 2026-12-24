
import bcrypt

from sqlalchemy.orm import Session
from database.models import User


# ---------------------------------
# PASSWORD HASHING
# ---------------------------------

def hash_password(password: str) -> str:
    password_bytes = password.encode("utf-8")

    if len(password_bytes) > 72:
        raise ValueError("Password is too long.")

    hashed = bcrypt.hashpw(
        password_bytes,
        bcrypt.gensalt()
    )

    return hashed.decode("utf-8")


# ---------------------------------
# PASSWORD VERIFICATION
# ---------------------------------

def verify_password(password: str, hashed_password: str) -> bool:
    try:
        password_bytes = password.encode("utf-8")
        hashed_bytes = hashed_password.encode("utf-8")

        if len(password_bytes) > 72:
            return False

        return bcrypt.checkpw(
            password_bytes,
            hashed_bytes
        )

    except (ValueError, TypeError, UnicodeError):
        return False


# ---------------------------------
# USER REGISTRATION
# ---------------------------------

def register_user(
    db: Session,
    username: str,
    email: str,
    password: str
):
    username = username.strip()
    email = email.strip().lower()

    if not username or not email or not password:
        return None, "All fields are required."

    if len(password.encode("utf-8")) > 72:
        return None, "Password is too long."

    existing_user = db.query(User).filter(
        (User.username == username) |
        (User.email == email)
    ).first()

    if existing_user:
        return None, "Username or email already exists."

    new_user = User(
        username=username,
        email=email,
        password_hash=hash_password(password)
    )

    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)

        return new_user, "Account created successfully."

    except Exception:
        db.rollback()
        return None, "Unable to create account."


# ---------------------------------
# USER LOGIN
# ---------------------------------

def authenticate_user(
    db: Session,
    login_input: str,
    password: str
):
    login_input = login_input.strip()

    if not login_input or not password:
        return None

    user = db.query(User).filter(
        (User.email == login_input.lower()) |
        (User.username == login_input)
    ).first()

    if user is None:
        return None

    if verify_password(password, user.password_hash):
        return user

    return None
