"""FastAPI routes for MovieMeet."""

import random
import string
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from backend.database import get_db
from backend.models import Movie, MovieNight, Participant, ParticipantPreference, Vote
from backend.schemas import (
    MovieOut, MovieNightCreate, MovieNightOut, JoinRoomRequest,
    ParticipantOut, PreferenceSubmit, PreferenceOut,
    RecommendationResponse, MovieRecommendation, ParticipantScore,
    VoteRequest, VoteOut, VotingResultsOut
)
from backend.recommendation_engine import generate_recommendations

router = APIRouter()


def _generate_room_code() -> str:
    """Generate a unique 6-character room code."""
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))


# --- Health Check ---

@router.get("/health")
def health_check():
    return {"status": "ok", "service": "MovieMeet API"}


# --- Movies ---

@router.get("/movies", response_model=list[MovieOut])
def list_movies(skip: int = 0, limit: int = 50, db: Session = Depends(get_db)):
    """List all movies in the catalogue."""
    movies = db.query(Movie).offset(skip).limit(limit).all()
    return movies


@router.get("/movies/{movie_id}", response_model=MovieOut)
def get_movie(movie_id: int, db: Session = Depends(get_db)):
    """Get movie details by ID."""
    movie = db.query(Movie).filter(Movie.id == movie_id).first()
    if not movie:
        raise HTTPException(status_code=404, detail="Movie not found")
    return movie


# --- Movie Nights ---

@router.post("/movie-nights", response_model=MovieNightOut, status_code=201)
def create_movie_night(data: MovieNightCreate, db: Session = Depends(get_db)):
    """Create a new movie night room."""
    # Generate unique room code
    for _ in range(10):
        code = _generate_room_code()
        if not db.query(MovieNight).filter(MovieNight.room_code == code).first():
            break
    else:
        raise HTTPException(status_code=500, detail="Could not generate unique room code")

    room = MovieNight(name=data.name, room_code=code)
    db.add(room)
    db.flush()

    # Add creator as first participant
    creator = Participant(display_name=data.creator_name, movie_night_id=room.id)
    db.add(creator)
    db.commit()
    db.refresh(room)

    return room


@router.get("/movie-nights/{room_code}", response_model=MovieNightOut)
def get_movie_night(room_code: str, db: Session = Depends(get_db)):
    """Get movie night details by room code."""
    room = db.query(MovieNight).options(
        joinedload(MovieNight.participants)
    ).filter(MovieNight.room_code == room_code.upper()).first()
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")
    return room


@router.patch("/movie-nights/{room_code}/status")
def update_room_status(room_code: str, status: str, db: Session = Depends(get_db)):
    """Update room status."""
    valid_statuses = ["waiting", "preferences", "recommending", "voting", "completed"]
    if status not in valid_statuses:
        raise HTTPException(status_code=400, detail=f"Invalid status. Must be one of: {valid_statuses}")

    room = db.query(MovieNight).filter(MovieNight.room_code == room_code.upper()).first()
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")

    room.status = status
    db.commit()
    return {"status": room.status}


# --- Participants ---

@router.post("/movie-nights/join", response_model=ParticipantOut, status_code=201)
def join_movie_night(data: JoinRoomRequest, db: Session = Depends(get_db)):
    """Join an existing movie night room."""
    room = db.query(MovieNight).filter(
        MovieNight.room_code == data.room_code.upper()
    ).first()
    if not room:
        raise HTTPException(status_code=404, detail="Room not found. Please check the room code.")

    # Check for duplicate display name in this room
    existing = db.query(Participant).filter(
        Participant.movie_night_id == room.id,
        Participant.display_name == data.display_name
    ).first()
    if existing:
        # Return existing participant instead of error (rejoin)
        return existing

    participant = Participant(display_name=data.display_name, movie_night_id=room.id)
    db.add(participant)
    db.commit()
    db.refresh(participant)
    return participant


@router.get("/movie-nights/{room_code}/participants", response_model=list[ParticipantOut])
def get_participants(room_code: str, db: Session = Depends(get_db)):
    """Get all participants in a room."""
    room = db.query(MovieNight).filter(MovieNight.room_code == room_code.upper()).first()
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")

    participants = db.query(Participant).filter(
        Participant.movie_night_id == room.id
    ).all()
    return participants


# --- Preferences ---

@router.post("/participants/{participant_id}/preferences", response_model=PreferenceOut)
def submit_preferences(participant_id: int, data: PreferenceSubmit, db: Session = Depends(get_db)):
    """Submit or update participant preferences."""
    participant = db.query(Participant).filter(Participant.id == participant_id).first()
    if not participant:
        raise HTTPException(status_code=404, detail="Participant not found")

    # Check if preferences already exist (update case)
    existing = db.query(ParticipantPreference).filter(
        ParticipantPreference.participant_id == participant_id
    ).first()

    if existing:
        # Update existing preferences
        existing.preferred_genres = data.preferred_genres
        existing.avoided_genres = data.avoided_genres
        existing.preferred_languages = data.preferred_languages
        existing.preferred_moods = data.preferred_moods
        existing.max_runtime = data.max_runtime
        existing.min_rating = data.min_rating
        pref = existing
    else:
        # Create new preferences
        pref = ParticipantPreference(
            participant_id=participant_id,
            preferred_genres=data.preferred_genres,
            avoided_genres=data.avoided_genres,
            preferred_languages=data.preferred_languages,
            preferred_moods=data.preferred_moods,
            max_runtime=data.max_runtime,
            min_rating=data.min_rating
        )
        db.add(pref)

    participant.has_submitted_preferences = 1
    db.commit()
    db.refresh(pref)
    return pref


@router.get("/participants/{participant_id}/preferences", response_model=PreferenceOut)
def get_preferences(participant_id: int, db: Session = Depends(get_db)):
    """Get participant's preferences."""
    pref = db.query(ParticipantPreference).filter(
        ParticipantPreference.participant_id == participant_id
    ).first()
    if not pref:
        raise HTTPException(status_code=404, detail="Preferences not found")
    return pref


# --- Recommendations ---

@router.post("/movie-nights/{room_code}/recommendations", response_model=RecommendationResponse)
def get_recommendations(room_code: str, db: Session = Depends(get_db)):
    """Generate group-aware movie recommendations for a room."""
    room = db.query(MovieNight).filter(MovieNight.room_code == room_code.upper()).first()
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")

    participants = db.query(Participant).options(
        joinedload(Participant.preferences)
    ).filter(Participant.movie_night_id == room.id).all()

    if not participants:
        raise HTTPException(status_code=400, detail="No participants in this room")

    movies = db.query(Movie).all()
    if not movies:
        raise HTTPException(status_code=400, detail="No movies in catalogue")

    # Generate recommendations
    scored_movies = generate_recommendations(movies, participants, top_n=10)

    prefs_count = sum(1 for p in participants if p.has_submitted_preferences)

    # Update room status
    room.status = "voting"
    db.commit()

    # Convert to response format
    recommendations = []
    for ms in scored_movies:
        rec = MovieRecommendation(
            movie=MovieOut.model_validate(ms.movie),
            group_score=ms.group_score,
            average_score=ms.average_score,
            min_score=ms.min_score,
            participant_scores=[
                ParticipantScore(
                    participant_id=ps.participant_id,
                    participant_name=ps.participant_name,
                    score=ps.total_score,
                    reasons=ps.reasons
                )
                for ps in ms.participant_scores
            ],
            trade_offs=ms.trade_offs
        )
        recommendations.append(rec)

    return RecommendationResponse(
        room_code=room.room_code,
        total_participants=len(participants),
        participants_with_preferences=prefs_count,
        recommendations=recommendations
    )


# --- Voting ---

@router.post("/movie-nights/{room_code}/vote")
def cast_vote(room_code: str, data: VoteRequest, db: Session = Depends(get_db)):
    """Cast or update a vote for a movie."""
    room = db.query(MovieNight).filter(MovieNight.room_code == room_code.upper()).first()
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")

    # Verify participant belongs to this room
    participant = db.query(Participant).filter(
        Participant.id == data.participant_id,
        Participant.movie_night_id == room.id
    ).first()
    if not participant:
        raise HTTPException(status_code=403, detail="Participant not in this room")

    # Verify movie exists
    movie = db.query(Movie).filter(Movie.id == data.movie_id).first()
    if not movie:
        raise HTTPException(status_code=404, detail="Movie not found")

    # Check for existing vote — one vote per participant per room
    existing_vote = db.query(Vote).filter(
        Vote.participant_id == data.participant_id,
        Vote.movie_night_id == room.id
    ).first()

    if existing_vote:
        # Update existing vote
        existing_vote.movie_id = data.movie_id
        db.commit()
        return {"message": "Vote updated", "movie_id": data.movie_id, "movie_title": movie.title}
    else:
        # Create new vote
        vote = Vote(
            participant_id=data.participant_id,
            movie_id=data.movie_id,
            movie_night_id=room.id
        )
        db.add(vote)
        db.commit()
        return {"message": "Vote cast", "movie_id": data.movie_id, "movie_title": movie.title}


@router.get("/movie-nights/{room_code}/votes", response_model=VotingResultsOut)
def get_voting_results(room_code: str, db: Session = Depends(get_db)):
    """Get current voting results for a room."""
    room = db.query(MovieNight).filter(MovieNight.room_code == room_code.upper()).first()
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")

    votes = db.query(Vote).options(
        joinedload(Vote.movie),
        joinedload(Vote.participant)
    ).filter(Vote.movie_night_id == room.id).all()

    # Aggregate votes by movie
    movie_votes: dict[int, dict] = {}
    for vote in votes:
        mid = vote.movie_id
        if mid not in movie_votes:
            movie_votes[mid] = {
                "movie_id": mid,
                "movie_title": vote.movie.title,
                "vote_count": 0,
                "voters": []
            }
        movie_votes[mid]["vote_count"] += 1
        movie_votes[mid]["voters"].append(vote.participant.display_name)

    results = sorted(movie_votes.values(), key=lambda x: x["vote_count"], reverse=True)

    winner = results[0] if results else None

    return VotingResultsOut(
        room_code=room.room_code,
        total_votes=len(votes),
        results=[VoteOut(**r) for r in results],
        winner=VoteOut(**winner) if winner else None
    )


@router.post("/movie-nights/{room_code}/finalize")
def finalize_movie_night(room_code: str, db: Session = Depends(get_db)):
    """Mark movie night as completed."""
    room = db.query(MovieNight).filter(MovieNight.room_code == room_code.upper()).first()
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")

    room.status = "completed"
    db.commit()
    return {"status": "completed", "room_code": room.room_code}
