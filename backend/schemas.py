"""Pydantic schemas for request/response validation."""

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


# --- Movie Schemas ---

class MovieOut(BaseModel):
    id: int
    title: str
    description: Optional[str] = None
    genres: list[str]
    language: str
    runtime: int
    rating: float
    release_year: Optional[int] = None
    mood_tags: Optional[list[str]] = None
    poster_url: Optional[str] = None

    model_config = {"from_attributes": True}


# --- Movie Night Schemas ---

class MovieNightCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    creator_name: str = Field(..., min_length=1, max_length=100)


class MovieNightOut(BaseModel):
    id: int
    name: str
    room_code: str
    status: str
    created_at: datetime
    participants: list["ParticipantOut"] = []

    model_config = {"from_attributes": True}


# --- Participant Schemas ---

class JoinRoomRequest(BaseModel):
    room_code: str = Field(..., min_length=1, max_length=10)
    display_name: str = Field(..., min_length=1, max_length=100)


class ParticipantOut(BaseModel):
    id: int
    display_name: str
    has_submitted_preferences: bool
    joined_at: datetime

    model_config = {"from_attributes": True}


# --- Preference Schemas ---

class PreferenceSubmit(BaseModel):
    preferred_genres: Optional[list[str]] = None
    avoided_genres: Optional[list[str]] = None
    preferred_languages: Optional[list[str]] = None
    preferred_moods: Optional[list[str]] = None
    max_runtime: Optional[int] = Field(None, ge=30, le=300)
    min_rating: Optional[float] = Field(None, ge=0, le=10)


class PreferenceOut(BaseModel):
    id: int
    participant_id: int
    preferred_genres: Optional[list[str]] = None
    avoided_genres: Optional[list[str]] = None
    preferred_languages: Optional[list[str]] = None
    preferred_moods: Optional[list[str]] = None
    max_runtime: Optional[int] = None
    min_rating: Optional[float] = None

    model_config = {"from_attributes": True}


# --- Recommendation Schemas ---

class ParticipantScore(BaseModel):
    participant_id: int
    participant_name: str
    score: float
    reasons: list[str]


class MovieRecommendation(BaseModel):
    movie: MovieOut
    group_score: float
    average_score: float
    min_score: float
    participant_scores: list[ParticipantScore]
    trade_offs: list[str]


class RecommendationResponse(BaseModel):
    room_code: str
    total_participants: int
    participants_with_preferences: int
    recommendations: list[MovieRecommendation]


# --- Vote Schemas ---

class VoteRequest(BaseModel):
    participant_id: int
    movie_id: int


class VoteOut(BaseModel):
    movie_id: int
    movie_title: str
    vote_count: int
    voters: list[str]


class VotingResultsOut(BaseModel):
    room_code: str
    total_votes: int
    results: list[VoteOut]
    winner: Optional[VoteOut] = None
