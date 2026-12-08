"""MovieMeet FastAPI Application."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.database import init_db, SessionLocal
from backend.routes import router
from backend.models import Movie
from backend.seed_data import SEED_MOVIES

app = FastAPI(
    title="MovieMeet API",
    description="Intelligent Group Movie Recommendation & Matching System",
    version="1.0.0"
)

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")


@app.on_event("startup")
def startup():
    """Initialize database and seed movies on first run."""
    init_db()

    # Seed movies if empty
    db = SessionLocal()
    try:
        count = db.query(Movie).count()
        if count == 0:
            for movie_data in SEED_MOVIES:
                movie = Movie(**movie_data)
                db.add(movie)
            db.commit()
            print(f"Seeded {len(SEED_MOVIES)} movies into database.")
        else:
            print(f"Database already contains {count} movies.")
    finally:
        db.close()
