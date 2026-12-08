# 📡 MovieMeet — API Documentation

Base URL: `http://localhost:8000/api`

Interactive Swagger Docs: `http://localhost:8000/docs`

---

## 1. System

### `GET /health`
Returns service status.
- **Response** `200 OK`:
  ```json
  {
    "status": "ok",
    "service": "MovieMeet API"
  }
  ```

---

## 2. Movies Catalogue

### `GET /movies`
List movies from the local curated catalogue.
- **Query Params**: `skip` (default 0), `limit` (default 50)
- **Response** `200 OK`:
  ```json
  [
    {
      "id": 1,
      "title": "The Shawshank Redemption",
      "description": "Two imprisoned men bond over a number of years...",
      "genres": ["Drama"],
      "language": "English",
      "runtime": 142,
      "rating": 9.3,
      "release_year": 1994,
      "mood_tags": ["Inspiring", "Emotional", "Intense"],
      "poster_url": null
    }
  ]
  ```

### `GET /movies/{movie_id}`
Get details for a specific movie.
- **Response** `200 OK` or `404 Not Found`.

---

## 3. Movie Nights (Rooms)

### `POST /movie-nights`
Create a new movie night room.
- **Request Body**:
  ```json
  {
    "name": "Saturday Chill",
    "creator_name": "Alice"
  }
  ```
- **Response** `201 Created`:
  ```json
  {
    "id": 1,
    "name": "Saturday Chill",
    "room_code": "AB3C9F",
    "status": "waiting",
    "created_at": "2026-11-25T09:30:00Z",
    "participants": [
      {
        "id": 1,
        "display_name": "Alice",
        "has_submitted_preferences": false,
        "joined_at": "2026-11-25T09:30:00Z"
      }
    ]
  }
  ```

### `GET /movie-nights/{room_code}`
Fetch current room details and participants.
- **Response** `200 OK` or `404 Not Found`.

### `PATCH /movie-nights/{room_code}/status`
Update room status (`waiting`, `preferences`, `recommending`, `voting`, `completed`).

---

## 4. Participants

### `POST /movie-nights/join`
Join an existing room using a valid room code.
- **Request Body**:
  ```json
  {
    "room_code": "AB3C9F",
    "display_name": "Bob"
  }
  ```
- **Response** `201 Created`:
  ```json
  {
    "id": 2,
    "display_name": "Bob",
    "has_submitted_preferences": false,
    "joined_at": "2026-11-25T09:32:00Z"
  }
  ```
*(If a user with the same display name already joined this room, returns existing participant ID to allow seamless session reconnection).*

### `GET /movie-nights/{room_code}/participants`
List all participants in a room.

---

## 5. Preferences

### `POST /participants/{participant_id}/preferences`
Submit or update preferences for a participant.
- **Request Body**:
  ```json
  {
    "preferred_genres": ["Action", "Sci-Fi"],
    "avoided_genres": ["Horror"],
    "preferred_languages": ["English"],
    "preferred_moods": ["Mind-bending", "Thrilling"],
    "max_runtime": 150,
    "min_rating": 7.5
  }
  ```
- **Response** `200 OK`: Preference object.

### `GET /participants/{participant_id}/preferences`
Retrieve submitted preferences for a participant.

---

## 6. Recommendations

### `POST /movie-nights/{room_code}/recommendations`
Calculate group-aware recommendations based on all participants' preferences.
- **Response** `200 OK`:
  ```json
  {
    "room_code": "AB3C9F",
    "total_participants": 2,
    "participants_with_preferences": 2,
    "recommendations": [
      {
        "movie": {
          "id": 2,
          "title": "Inception",
          "genres": ["Sci-Fi", "Action", "Thriller"],
          "language": "English",
          "runtime": 148,
          "rating": 8.8,
          "release_year": 2010,
          "mood_tags": ["Mind-bending", "Thrilling"]
        },
        "group_score": 87.5,
        "average_score": 89.0,
        "min_score": 85.0,
        "participant_scores": [
          {
            "participant_id": 1,
            "participant_name": "Alice",
            "score": 90.0,
            "reasons": ["✅ Genre match: Sci-Fi, Action", "✅ Language match: English"]
          },
          {
            "participant_id": 2,
            "participant_name": "Bob",
            "score": 85.0,
            "reasons": ["✅ Genre match: Thriller", "✅ Runtime 148min fits within 150min limit"]
          }
        ],
        "trade_offs": ["✅ Good match for everyone — solid compromise"]
      }
    ]
  }
  ```

---

## 7. Voting & Finalization

### `POST /movie-nights/{room_code}/vote`
Cast or change active vote.
- **Request Body**:
  ```json
  {
    "participant_id": 1,
    "movie_id": 2
  }
  ```
- **Response** `200 OK`:
  ```json
  {
    "message": "Vote cast",
    "movie_id": 2,
    "movie_title": "Inception"
  }
  ```

### `GET /movie-nights/{room_code}/votes`
Get current vote tallies and leader.
- **Response** `200 OK`:
  ```json
  {
    "room_code": "AB3C9F",
    "total_votes": 2,
    "results": [
      {
        "movie_id": 2,
        "movie_title": "Inception",
        "vote_count": 2,
        "voters": ["Alice", "Bob"]
      }
    ],
    "winner": {
      "movie_id": 2,
      "movie_title": "Inception",
      "vote_count": 2,
      "voters": ["Alice", "Bob"]
    }
  }
  ```

### `POST /movie-nights/{room_code}/finalize`
Marks the movie night status as `completed`.
