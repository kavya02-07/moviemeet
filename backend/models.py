"""SQLAlchemy models for MovieMeet."""

from sqlalchemy import Column, Integer, String, Float, Text, ForeignKey, DateTime, JSON
from sqlalchemy.orm import relationship
from datetime import datetime, timezone

from backend.database import Base


class Movie(Base):
    __tablename__ = "movies"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    genres = Column(JSON, nullable=False)  # List of genre strings
    language = Column(String(50), nullable=False)
    runtime = Column(Integer, nullable=False)  # minutes
    rating = Column(Float, nullable=False)
    release_year = Column(Integer, nullable=True)
    mood_tags = Column(JSON, nullable=True)  # List of mood strings
    poster_url = Column(String(500), nullable=True)

    votes = relationship("Vote", back_populates="movie")


class MovieNight(Base):
    __tablename__ = "movie_nights"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    room_code = Column(String(10), unique=True, nullable=False, index=True)
    status = Column(String(20), nullable=False, default="waiting")
    # Status: waiting -> preferences -> recommending -> voting -> completed
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc),
                        onupdate=lambda: datetime.now(timezone.utc))

    participants = relationship("Participant", back_populates="movie_night", cascade="all, delete-orphan")


class Participant(Base):
    __tablename__ = "participants"

    id = Column(Integer, primary_key=True, index=True)
    display_name = Column(String(100), nullable=False)
    movie_night_id = Column(Integer, ForeignKey("movie_nights.id"), nullable=False)
    has_submitted_preferences = Column(Integer, default=0)  # 0=False, 1=True (SQLite compat)
    joined_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    movie_night = relationship("MovieNight", back_populates="participants")
    preferences = relationship("ParticipantPreference", back_populates="participant",
                               uselist=False, cascade="all, delete-orphan")
    votes = relationship("Vote", back_populates="participant", cascade="all, delete-orphan")


class ParticipantPreference(Base):
    __tablename__ = "participant_preferences"

    id = Column(Integer, primary_key=True, index=True)
    participant_id = Column(Integer, ForeignKey("participants.id"), unique=True, nullable=False)
    preferred_genres = Column(JSON, nullable=True)       # List of genre strings
    avoided_genres = Column(JSON, nullable=True)         # List of genre strings
    preferred_languages = Column(JSON, nullable=True)    # List of language strings
    preferred_moods = Column(JSON, nullable=True)        # List of mood strings
    max_runtime = Column(Integer, nullable=True)         # minutes, null = no limit
    min_rating = Column(Float, nullable=True)            # 0-10, null = no minimum

    participant = relationship("Participant", back_populates="preferences")


class Vote(Base):
    __tablename__ = "votes"

    id = Column(Integer, primary_key=True, index=True)
    participant_id = Column(Integer, ForeignKey("participants.id"), nullable=False)
    movie_id = Column(Integer, ForeignKey("movies.id"), nullable=False)
    movie_night_id = Column(Integer, ForeignKey("movie_nights.id"), nullable=False)
    voted_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    participant = relationship("Participant", back_populates="votes")
    movie = relationship("Movie", back_populates="votes")
