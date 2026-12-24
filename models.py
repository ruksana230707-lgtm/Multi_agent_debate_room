
from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    ForeignKey,
    Float,
    UniqueConstraint
)
from sqlalchemy.orm import relationship

from database.db import Base


# 1. USERS

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False)
    email = Column(String(120), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)

    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc)
    )

    interests = relationship(
        "UserInterest",
        back_populates="user",
        cascade="all, delete-orphan"
    )

    debates = relationship(
        "Debate",
        back_populates="user",
        cascade="all, delete-orphan"
    )


# 2. USER INTERESTS

class UserInterest(Base):
    __tablename__ = "user_interests"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    interest = Column(String(100), nullable=False)

    user = relationship(
        "User",
        back_populates="interests"
    )


# 3. DEBATES

class Debate(Base):
    __tablename__ = "debates"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    topic = Column(String(500), nullable=False)
    language = Column(String(50), default="English")
    debate_mode = Column(String(50), default="AI vs AI")
    number_of_rounds = Column(Integer, default=3)
    status = Column(String(30), default="in_progress")

    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc)
    )

    user = relationship(
        "User",
        back_populates="debates"
    )

    rounds = relationship(
        "DebateRound",
        back_populates="debate",
        cascade="all, delete-orphan"
    )

    verdict = relationship(
        "Verdict",
        back_populates="debate",
        uselist=False,
        cascade="all, delete-orphan"
    )

    room = relationship(
        "DebateRoom",
        back_populates="debate",
        uselist=False,
        cascade="all, delete-orphan"
    )

    participants = relationship(
        "DebateParticipant",
        back_populates="debate",
        cascade="all, delete-orphan"
    )


# 4. DEBATE ROUNDS

class DebateRound(Base):
    __tablename__ = "debate_rounds"

    id = Column(Integer, primary_key=True, index=True)

    debate_id = Column(
        Integer,
        ForeignKey("debates.id"),
        nullable=False
    )

    round_number = Column(Integer, nullable=False)

    pro_argument = Column(Text, nullable=True)
    con_argument = Column(Text, nullable=True)

    pro_score = Column(Float, default=0)
    con_score = Column(Float, default=0)

    judge_feedback = Column(Text, nullable=True)

    debate = relationship(
        "Debate",
        back_populates="rounds"
    )


# 5. VERDICTS

class Verdict(Base):
    __tablename__ = "verdicts"

    id = Column(Integer, primary_key=True, index=True)

    debate_id = Column(
        Integer,
        ForeignKey("debates.id"),
        unique=True,
        nullable=False
    )

    winner = Column(String(30), nullable=True)

    pro_total_score = Column(Float, default=0)
    con_total_score = Column(Float, default=0)

    strongest_pro_argument = Column(Text, nullable=True)
    strongest_con_argument = Column(Text, nullable=True)
    judge_explanation = Column(Text, nullable=True)

    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc)
    )

    debate = relationship(
        "Debate",
        back_populates="verdict"
    )


# 6. DEBATE ROOMS

class DebateRoom(Base):
    __tablename__ = "debate_rooms"

    id = Column(Integer, primary_key=True, index=True)

    debate_id = Column(
        Integer,
        ForeignKey("debates.id"),
        unique=True,
        nullable=False
    )

    room_code = Column(
        String(12),
        unique=True,
        nullable=False,
        index=True
    )

    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc)
    )

    debate = relationship(
        "Debate",
        back_populates="room"
    )


# 7. DEBATE PARTICIPANTS

class DebateParticipant(Base):
    __tablename__ = "debate_participants"

    id = Column(Integer, primary_key=True, index=True)

    debate_id = Column(
        Integer,
        ForeignKey("debates.id"),
        nullable=False
    )

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=True
    )

    participant_name = Column(
        String(100),
        nullable=False
    )

    side = Column(
        String(10),
        nullable=False
    )

    joined_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc)
    )

    debate = relationship(
        "Debate",
        back_populates="participants"
    )

    submissions = relationship(
        "DebateSubmission",
        back_populates="participant",
        cascade="all, delete-orphan"
    )

    __table_args__ = (
        UniqueConstraint(
            "debate_id",
            "side",
            name="unique_debate_side"
        ),
    )


# 8. HUMAN ARGUMENT SUBMISSIONS

class DebateSubmission(Base):
    __tablename__ = "debate_submissions"

    id = Column(Integer, primary_key=True, index=True)

    participant_id = Column(
        Integer,
        ForeignKey("debate_participants.id"),
        nullable=False
    )

    round_number = Column(Integer, nullable=False)

    argument = Column(Text, nullable=False)

    submitted_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc)
    )

    participant = relationship(
        "DebateParticipant",
        back_populates="submissions"
    )

    __table_args__ = (
        UniqueConstraint(
            "participant_id",
            "round_number",
            name="unique_participant_round"
        ),
    )
