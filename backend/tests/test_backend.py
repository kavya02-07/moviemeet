"""Comprehensive tests for MovieMeet backend.

Tests:
- Recommendation scoring (weights, components, penalties)
- Group aggregation & fairness calculation
- Runtime constraints & partial penalties
- Language compatibility
- Excluded genres (hard penalty)
- Empty & missing preferences
- Room creation & unique code generation
- Joining rooms (valid, invalid, duplicate/rejoin)
- Preference submission & updating
- Group recommendation generation
- Voting (cast, update, duplicate prevention, winner)
- Database persistence across operations
"""

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.database import Base
from backend.models import Movie, MovieNight, Participant, ParticipantPreference, Vote
from backend.schemas import (
    MovieNightCreate, JoinRoomRequest, PreferenceSubmit, VoteRequest
)
from backend.routes import (
    list_movies, get_movie, create_movie_night, join_movie_night,
    get_movie_night, get_participants, submit_preferences, get_preferences,
    get_recommendations, cast_vote, get_voting_results, finalize_movie_night,
    health_check, update_room_status
)
from backend.recommendation_engine import (
    score_movie_for_participant, generate_recommendations,
    WEIGHT_GENRE, WEIGHT_LANGUAGE, WEIGHT_MOOD, WEIGHT_RUNTIME, WEIGHT_RATING
)
from backend.seed_data import SEED_MOVIES

# Test database setup
TEST_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture
def db():
    """Create fresh in-memory database for each test."""
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    # Seed sample movies
    for movie_data in SEED_MOVIES[:10]:
        session.add(Movie(**movie_data))
    session.commit()
    yield session
    session.close()
    Base.metadata.drop_all(bind=engine)


# ==========================================
# 1. RECOMMENDATION ENGINE TESTS
# ==========================================

class TestRecommendationEngine:
    """Tests for the core recommendation algorithm."""

    def _make_movie(self, **kwargs):
        defaults = {
            "id": 1, "title": "Test Movie", "genres": ["Action"],
            "language": "English", "runtime": 120, "rating": 8.0,
            "mood_tags": ["Thrilling"], "description": "A test movie",
            "release_year": 2020, "poster_url": None
        }
        defaults.update(kwargs)
        m = Movie()
        for k, v in defaults.items():
            setattr(m, k, v)
        return m

    def _make_participant(self, pref_kwargs=None, **kwargs):
        defaults = {"id": 1, "display_name": "Alice", "has_submitted_preferences": 1}
        defaults.update(kwargs)
        p = Participant()
        for k, v in defaults.items():
            setattr(p, k, v)

        if pref_kwargs is not None:
            pref = ParticipantPreference()
            pref.participant_id = p.id
            for k, v in pref_kwargs.items():
                setattr(pref, k, v)
            p.preferences = pref
        else:
            p.preferences = None

        return p

    def test_perfect_match_gives_high_score(self):
        """A movie matching all preferences should score near 100."""
        movie = self._make_movie(
            genres=["Action", "Thriller"], language="English",
            runtime=100, rating=9.0, mood_tags=["Thrilling"]
        )
        participant = self._make_participant(pref_kwargs={
            "preferred_genres": ["Action", "Thriller"],
            "avoided_genres": [],
            "preferred_languages": ["English"],
            "preferred_moods": ["Thrilling"],
            "max_runtime": 150,
            "min_rating": 7.0
        })
        score = score_movie_for_participant(movie, participant)
        assert score.total_score >= 85, f"Perfect match should score >= 85, got {score.total_score}"
        assert not score.avoided_genre_hit

    def test_avoided_genre_gives_zero(self):
        """A movie with an avoided genre should score 0 (hard exclusion)."""
        movie = self._make_movie(genres=["Horror", "Thriller"])
        participant = self._make_participant(pref_kwargs={
            "preferred_genres": ["Comedy"],
            "avoided_genres": ["Horror"],
            "preferred_languages": None,
            "preferred_moods": None,
            "max_runtime": None,
            "min_rating": None
        })
        score = score_movie_for_participant(movie, participant)
        assert score.total_score == 0, f"Avoided genre should give 0, got {score.total_score}"
        assert score.avoided_genre_hit

    def test_no_preferences_gives_neutral_score(self):
        """Participant with no preferences gets neutral score of 50."""
        movie = self._make_movie()
        participant = self._make_participant()  # No preferences
        score = score_movie_for_participant(movie, participant)
        assert score.total_score == 50.0

    def test_runtime_exceeds_max(self):
        """Movie far exceeding max runtime should score 0 for runtime."""
        movie = self._make_movie(runtime=180)
        participant = self._make_participant(pref_kwargs={
            "preferred_genres": None, "avoided_genres": None,
            "preferred_languages": None, "preferred_moods": None,
            "max_runtime": 120, "min_rating": None
        })
        score = score_movie_for_participant(movie, participant)
        assert score.runtime_score == 0, f"Far-exceeding runtime should score 0, got {score.runtime_score}"

    def test_slight_runtime_overage_partial_score(self):
        """Movie slightly over max runtime (within 30m) gets partial score."""
        movie = self._make_movie(runtime=135)
        participant = self._make_participant(pref_kwargs={
            "preferred_genres": None, "avoided_genres": None,
            "preferred_languages": None, "preferred_moods": None,
            "max_runtime": 120, "min_rating": None
        })
        score = score_movie_for_participant(movie, participant)
        assert 0 < score.runtime_score < WEIGHT_RUNTIME

    def test_language_match(self):
        """Language match gives full language weight."""
        movie = self._make_movie(language="Hindi")
        participant = self._make_participant(pref_kwargs={
            "preferred_genres": None, "avoided_genres": None,
            "preferred_languages": ["Hindi", "English"],
            "preferred_moods": None, "max_runtime": None, "min_rating": None
        })
        score = score_movie_for_participant(movie, participant)
        assert score.language_score == WEIGHT_LANGUAGE

    def test_language_mismatch(self):
        """Language mismatch gives zero language weight."""
        movie = self._make_movie(language="Korean")
        participant = self._make_participant(pref_kwargs={
            "preferred_genres": None, "avoided_genres": None,
            "preferred_languages": ["English"],
            "preferred_moods": None, "max_runtime": None, "min_rating": None
        })
        score = score_movie_for_participant(movie, participant)
        assert score.language_score == 0

    def test_rating_below_minimum(self):
        """Movie well below min rating scores 0 for rating."""
        movie = self._make_movie(rating=5.0)
        participant = self._make_participant(pref_kwargs={
            "preferred_genres": None, "avoided_genres": None,
            "preferred_languages": None, "preferred_moods": None,
            "max_runtime": None, "min_rating": 8.0
        })
        score = score_movie_for_participant(movie, participant)
        assert score.rating_score == 0

    def test_group_fairness_aggregation(self):
        """Group score penalizes movies disliked by even one participant."""
        movie = self._make_movie(
            genres=["Action"], language="English", runtime=120, rating=8.0,
            mood_tags=["Thrilling"]
        )

        # Alice loves it
        alice = self._make_participant(id=1, display_name="Alice", pref_kwargs={
            "preferred_genres": ["Action"], "avoided_genres": [],
            "preferred_languages": ["English"], "preferred_moods": ["Thrilling"],
            "max_runtime": 150, "min_rating": 7.0
        })

        # Bob hates it (avoided genre)
        bob = self._make_participant(id=2, display_name="Bob", pref_kwargs={
            "preferred_genres": ["Comedy"], "avoided_genres": ["Action"],
            "preferred_languages": ["English"], "preferred_moods": None,
            "max_runtime": None, "min_rating": None
        })

        results = generate_recommendations([movie], [alice, bob])
        assert len(results) == 1

        # Bob's score should be 0 (avoided genre), so group score should be penalized
        group_score = results[0].group_score
        assert group_score < 55, f"Group score should be low when one person hates it, got {group_score}"
        assert any("Blocked by Bob" in t for t in results[0].trade_offs)

    def test_multiple_participants_scoring(self):
        """Multiple participants all contribute to group score."""
        movie = self._make_movie(
            genres=["Comedy", "Drama"], language="English", runtime=100,
            rating=8.0, mood_tags=["Fun"]
        )

        participants = [
            self._make_participant(id=i, display_name=f"P{i}", pref_kwargs={
                "preferred_genres": ["Comedy"], "avoided_genres": [],
                "preferred_languages": ["English"], "preferred_moods": ["Fun"],
                "max_runtime": 120, "min_rating": 7.0
            })
            for i in range(1, 5)
        ]

        results = generate_recommendations([movie], participants)
        assert len(results) == 1
        assert len(results[0].participant_scores) == 4

    def test_empty_movie_list(self):
        """No movies returns empty recommendations."""
        participant = self._make_participant()
        results = generate_recommendations([], [participant])
        assert results == []

    def test_empty_participants(self):
        """No participants returns empty recommendations."""
        movie = self._make_movie()
        results = generate_recommendations([movie], [])
        assert results == []

    def test_single_participant(self):
        """Single participant: group score = individual score."""
        movie = self._make_movie(
            genres=["Comedy"], language="English", runtime=100,
            rating=8.0, mood_tags=["Fun"]
        )
        participant = self._make_participant(pref_kwargs={
            "preferred_genres": ["Comedy"], "avoided_genres": [],
            "preferred_languages": ["English"], "preferred_moods": ["Fun"],
            "max_runtime": 120, "min_rating": 7.0
        })
        results = generate_recommendations([movie], [participant])
        assert len(results) == 1
        assert results[0].average_score == results[0].min_score

    def test_recommendations_sorted_by_group_score(self):
        """Results are sorted by group_score descending."""
        movies = [
            self._make_movie(id=1, title="Bad", genres=["Horror"], rating=5.0),
            self._make_movie(id=2, title="Good", genres=["Comedy"], rating=9.0),
            self._make_movie(id=3, title="OK", genres=["Comedy"], rating=7.0),
        ]
        participant = self._make_participant(pref_kwargs={
            "preferred_genres": ["Comedy"], "avoided_genres": ["Horror"],
            "preferred_languages": None, "preferred_moods": None,
            "max_runtime": None, "min_rating": 7.0
        })
        results = generate_recommendations(movies, [participant])
        scores = [r.group_score for r in results]
        assert scores == sorted(scores, reverse=True), "Results not sorted by group_score"


# ==========================================
# 2. MOVIE CATALOGUE ENDPOINT TESTS
# ==========================================

class TestMovieEndpoints:
    def test_list_movies(self, db):
        movies = list_movies(db=db)
        assert len(movies) == 10
        assert movies[0].title == SEED_MOVIES[0]["title"]

    def test_get_movie(self, db):
        movie = get_movie(movie_id=1, db=db)
        assert movie.id == 1
        assert movie.title == SEED_MOVIES[0]["title"]

    def test_get_nonexistent_movie(self, db):
        with pytest.raises(HTTPException) as exc_info:
            get_movie(movie_id=9999, db=db)
        assert exc_info.value.status_code == 404


# ==========================================
# 3. ROOM & PARTICIPANT ENDPOINT TESTS
# ==========================================

class TestMovieNightEndpoints:
    def test_create_room(self, db):
        data = MovieNightCreate(name="Friday Movie Night", creator_name="Alice")
        room = create_movie_night(data=data, db=db)
        assert room.id is not None
        assert room.name == "Friday Movie Night"
        assert len(room.room_code) == 6
        assert len(room.participants) == 1
        assert room.participants[0].display_name == "Alice"

    def test_join_room(self, db):
        create_data = MovieNightCreate(name="Test Room", creator_name="Host")
        room = create_movie_night(data=create_data, db=db)

        join_data = JoinRoomRequest(room_code=room.room_code, display_name="Bob")
        participant = join_movie_night(data=join_data, db=db)
        assert participant.id is not None
        assert participant.display_name == "Bob"

        # Check participants list
        participants = get_participants(room_code=room.room_code, db=db)
        assert len(participants) == 2
        names = [p.display_name for p in participants]
        assert "Host" in names
        assert "Bob" in names

    def test_join_invalid_room(self, db):
        join_data = JoinRoomRequest(room_code="NONEXIST", display_name="Nobody")
        with pytest.raises(HTTPException) as exc_info:
            join_movie_night(data=join_data, db=db)
        assert exc_info.value.status_code == 404

    def test_rejoin_same_name_returns_existing(self, db):
        room = create_movie_night(MovieNightCreate(name="Rejoin Test", creator_name="Alice"), db=db)
        p1 = join_movie_night(JoinRoomRequest(room_code=room.room_code, display_name="Bob"), db=db)
        p2 = join_movie_night(JoinRoomRequest(room_code=room.room_code, display_name="Bob"), db=db)
        assert p1.id == p2.id

    def test_get_room_by_code(self, db):
        created = create_movie_night(MovieNightCreate(name="Find Me", creator_name="Alice"), db=db)
        found = get_movie_night(room_code=created.room_code, db=db)
        assert found.id == created.id
        assert found.name == "Find Me"

    def test_update_room_status(self, db):
        room = create_movie_night(MovieNightCreate(name="Status Test", creator_name="Alice"), db=db)
        res = update_room_status(room_code=room.room_code, status="voting", db=db)
        assert res["status"] == "voting"


# ==========================================
# 4. PREFERENCE ENDPOINT TESTS
# ==========================================

class TestPreferenceEndpoints:
    def test_submit_and_get_preferences(self, db):
        room = create_movie_night(MovieNightCreate(name="Pref Room", creator_name="Alice"), db=db)
        alice_id = room.participants[0].id

        pref_data = PreferenceSubmit(
            preferred_genres=["Action", "Sci-Fi"],
            avoided_genres=["Horror"],
            preferred_languages=["English"],
            preferred_moods=["Mind-bending"],
            max_runtime=150,
            min_rating=8.0
        )
        saved = submit_preferences(participant_id=alice_id, data=pref_data, db=db)
        assert saved.preferred_genres == ["Action", "Sci-Fi"]
        assert saved.avoided_genres == ["Horror"]
        assert saved.max_runtime == 150
        assert saved.min_rating == 8.0

        # Retrieve
        fetched = get_preferences(participant_id=alice_id, db=db)
        assert fetched.preferred_genres == ["Action", "Sci-Fi"]

    def test_update_existing_preferences(self, db):
        room = create_movie_night(MovieNightCreate(name="Update Prefs", creator_name="Alice"), db=db)
        alice_id = room.participants[0].id

        # First submit
        submit_preferences(alice_id, PreferenceSubmit(preferred_genres=["Drama"]), db=db)
        # Update
        updated = submit_preferences(alice_id, PreferenceSubmit(preferred_genres=["Comedy", "Action"]), db=db)
        assert updated.preferred_genres == ["Comedy", "Action"]

        # Verify only one preference record exists for this participant
        count = db.query(ParticipantPreference).filter(
            ParticipantPreference.participant_id == alice_id
        ).count()
        assert count == 1


# ==========================================
# 5. RECOMMENDATIONS ENDPOINT TESTS
# ==========================================

class TestRecommendationEndpoint:
    def test_generate_group_recommendations(self, db):
        room = create_movie_night(MovieNightCreate(name="Group Night", creator_name="Alice"), db=db)
        code = room.room_code
        alice_id = room.participants[0].id

        bob = join_movie_night(JoinRoomRequest(room_code=code, display_name="Bob"), db=db)

        # Set Alice's preferences (Sci-Fi, Action)
        submit_preferences(alice_id, PreferenceSubmit(
            preferred_genres=["Sci-Fi", "Action"],
            preferred_languages=["English"],
            max_runtime=160,
            min_rating=8.0
        ), db=db)

        # Set Bob's preferences (Drama, Comedy)
        submit_preferences(bob.id, PreferenceSubmit(
            preferred_genres=["Drama", "Comedy"],
            preferred_languages=["English"],
            max_runtime=150,
            min_rating=7.5
        ), db=db)

        recs = get_recommendations(room_code=code, db=db)
        assert recs.room_code == code
        assert recs.total_participants == 2
        assert recs.participants_with_preferences == 2
        assert len(recs.recommendations) > 0

        # Verify recommendation structure
        top = recs.recommendations[0]
        assert top.group_score > 0
        assert len(top.participant_scores) == 2
        assert top.movie.title is not None


# ==========================================
# 6. VOTING & RESULTS ENDPOINT TESTS
# ==========================================

class TestVotingEndpoints:
    def test_cast_and_update_vote(self, db):
        room = create_movie_night(MovieNightCreate(name="Vote Night", creator_name="Alice"), db=db)
        code = room.room_code
        alice_id = room.participants[0].id

        # Cast first vote
        res1 = cast_vote(code, VoteRequest(participant_id=alice_id, movie_id=1), db=db)
        assert res1["message"] == "Vote cast"
        assert res1["movie_id"] == 1

        # Change vote to movie 2
        res2 = cast_vote(code, VoteRequest(participant_id=alice_id, movie_id=2), db=db)
        assert res2["message"] == "Vote updated"
        assert res2["movie_id"] == 2

        # Verify only 1 active vote exists for Alice
        votes = db.query(Vote).filter(
            Vote.participant_id == alice_id,
            Vote.movie_night_id == room.id
        ).all()
        assert len(votes) == 1
        assert votes[0].movie_id == 2

    def test_vote_results_and_winner(self, db):
        room = create_movie_night(MovieNightCreate(name="Election Night", creator_name="Alice"), db=db)
        code = room.room_code
        alice_id = room.participants[0].id

        bob = join_movie_night(JoinRoomRequest(room_code=code, display_name="Bob"), db=db)
        carol = join_movie_night(JoinRoomRequest(room_code=code, display_name="Carol"), db=db)

        # Alice & Bob vote for Movie 1, Carol votes for Movie 2
        cast_vote(code, VoteRequest(participant_id=alice_id, movie_id=1), db=db)
        cast_vote(code, VoteRequest(participant_id=bob.id, movie_id=1), db=db)
        cast_vote(code, VoteRequest(participant_id=carol.id, movie_id=2), db=db)

        results = get_voting_results(room_code=code, db=db)
        assert results.total_votes == 3
        assert results.winner is not None
        assert results.winner.movie_id == 1
        assert results.winner.vote_count == 2
        assert "Alice" in results.winner.voters
        assert "Bob" in results.winner.voters

    def test_finalize_movie_night(self, db):
        room = create_movie_night(MovieNightCreate(name="Final Night", creator_name="Alice"), db=db)
        code = room.room_code
        res = finalize_movie_night(room_code=code, db=db)
        assert res["status"] == "completed"

        updated_room = get_movie_night(room_code=code, db=db)
        assert updated_room.status == "completed"


# ==========================================
# 7. HEALTH CHECK TEST
# ==========================================

class TestHealthCheck:
    def test_health(self):
        res = health_check()
        assert res["status"] == "ok"
        assert "MovieMeet" in res["service"]
