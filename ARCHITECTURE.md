# 🏗️ MovieMeet — System Architecture

This document describes the architectural layout, data flow, communication boundaries, and database design of the MovieMeet application.

---

## 1. High-Level Architecture Diagram

```mermaid
graph TD
    Client["React Frontend (Vite on :5173)"]
    API["FastAPI Backend (Uvicorn on :8000)"]
    DB[("SQLite Database (moviemeet.db)")]
    Engine["Recommendation Engine (Python)"]

    Client -->|REST API Calls (JSON)| API
    API -->|SQLAlchemy ORM| DB
    API -->|Fetch preferences & catalogue| Engine
    Engine -->|Ranked scores, reasons & trade-offs| API
    API -->|Ranked response| Client
```

---

## 2. Directory Structure

```
C:\moviemeet
├── backend/
│   ├── database.py              # SQLite engine, DeclarativeBase, session generator
│   ├── models.py                # SQLAlchemy ORM models (Movie, MovieNight, Participant, etc.)
│   ├── schemas.py               # Pydantic v2 validation models
│   ├── seed_data.py             # 50 curated realistic movies
│   ├── recommendation_engine.py # Core algorithm with fairness aggregation
│   ├── routes.py                # FastAPI route endpoints
│   ├── main.py                  # App entry point, CORS, and automatic DB seeder
│   ├── requirements.txt         # Python dependencies
│   └── tests/
│       └── test_backend.py      # Comprehensive 30-test suite
├── frontend/
│   ├── index.html
│   ├── vite.config.js           # Vite dev server + proxy to backend
│   ├── package.json
│   └── src/
│       ├── main.jsx             # React DOM root
│       ├── App.jsx              # Client router
│       ├── services/api.js      # Typed API client wrapper
│       ├── styles/global.css    # Cinematic dark theme styling
│       ├── components/          # Reusable Navbar, Poster, ScoreBadge, LoadingSpinner
│       └── pages/               # Dashboard, CreateRoom, JoinRoom, MovieRoom, Preferences, Recommendations, Results
├── README.md
├── ARCHITECTURE.md
├── RECOMMENDATION_ALGORITHM.md
├── API_DOCUMENTATION.md
├── PROJECT_STATUS.md
└── DEVELOPMENT_LOG.md
```

---

## 3. Database Schema

The SQLite database is normalized into 5 tables:

```mermaid
erDiagram
    MovieNight ||--o{ Participant : "has"
    Participant ||--o| ParticipantPreference : "submits"
    MovieNight ||--o{ Vote : "hosts"
    Participant ||--o{ Vote : "casts"
    Movie ||--o{ Vote : "receives"

    MovieNight {
        int id PK
        string name
        string room_code UK
        string status
        datetime created_at
    }

    Participant {
        int id PK
        string display_name
        int movie_night_id FK
        int has_submitted_preferences
        datetime joined_at
    }

    ParticipantPreference {
        int id PK
        int participant_id FK,UK
        json preferred_genres
        json avoided_genres
        json preferred_languages
        json preferred_moods
        int max_runtime
        float min_rating
    }

    Movie {
        int id PK
        string title
        text description
        json genres
        string language
        int runtime
        float rating
        int release_year
        json mood_tags
        string poster_url
    }

    Vote {
        int id PK
        int participant_id FK
        int movie_id FK
        int movie_night_id FK
        datetime voted_at
    }
```

---

## 4. Frontend-Backend Communication Flow

1. **Room Creation / Joining**:
   - Creator posts to `/api/movie-nights`. Backend creates `MovieNight` and creator `Participant`, returning a generated 6-character room code.
   - Other users enter room code and display name via `/api/movie-nights/join`.
   - The participant's identity is maintained in browser `sessionStorage` (`participant_{roomCode}`).

2. **Preference Collection**:
   - Each participant submits their constraints via `/api/participants/{id}/preferences`.
   - Submissions can be updated anytime before or during recommendations.

3. **Recommendation Generation**:
   - Triggered via `/api/movie-nights/{room_code}/recommendations`.
   - Backend queries all movies and room participants with their stored preferences.
   - Passes data into `generate_recommendations()`.
   - Returns top 10 movies sorted by group score, along with individual participant breakdowns and trade-off summaries.

4. **Group Voting & Finalization**:
   - Participants click "Vote" on any recommendation. POST to `/api/movie-nights/{room_code}/vote`.
   - Backend enforces one vote per participant per room (updates existing vote on change).
   - Results page polls `/api/movie-nights/{room_code}/votes` to show live vote counts, percentage bars, and the leader.
   - Room creator/participants can finalize the night via `/api/movie-nights/{room_code}/finalize`.
