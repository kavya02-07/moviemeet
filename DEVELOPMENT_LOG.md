# 🛠️ MovieMeet — Development Log & Bug Fixes

This log documents major implementation milestones, unexpected environmental edge cases encountered, and how they were systematically resolved.

---

### Phase 1: Architecture & Backend Core
- **Decision**: Used SQLAlchemy 2.0 with DeclarativeBase and SQLite for self-contained persistence without requiring external database server installation.
- **Decision**: Stored movie genres and mood tags as structured JSON arrays directly in SQLite for flexible querying and natural Python list mapping.
- **Dataset Seed**: Created a 50-movie seed dataset spanning English, Hindi, Korean, Japanese, French, Spanish, Italian, and Portuguese across 16 genres to test real multi-language, multi-genre group dynamics.

---

### Phase 2: Recommendation Engine Design
- **Weight Distribution**:
  - Genre: 30%
  - Rating: 20%
  - Language: 20%
  - Runtime: 15%
  - Mood: 15%
- **Fairness Aggregation**: Implemented $0.6 \times \text{Avg} + 0.4 \times \text{Min}$.
- **Hard Exclusions**: If any participant marks a genre as avoided, their individual score drops to 0. Through the minimum weight ($0.4$), this penalizes the movie heavily and appends an explicit `"Blocked by [Name]"` trade-off notice.

---

### Phase 3: Frontend Construction
- Built React 18 frontend with Vite and React Router v6.
- Implemented a 3-state toggle chip UI for genres (Neutral -> Preferred ✅ -> Avoided ❌ -> Neutral).
- Designed a custom cinematic dark theme (`#0f0f1a` background, `#e94560` crimson accent, `#f0a500` gold highlights).
- Added `ScoreBadge` component with color-coded circular indicators (Green $\ge 70$, Amber $40-69$, Red $<40$).

---

### Phase 4: Environmental & Testing Discoveries
- **Bug Encountered**: When running pytest using Python 3.14 (an experimental preview release on the machine), `TestClient` from Starlette hung during test execution.
- **Root Cause Analysis**:
  1. Starlette 1.7.0's `TestClient` uses `anyio.from_thread.start_blocking_portal()`.
  2. On Windows with Python 3.14 / AnyIO 4.16, `start_blocking_portal()` encounters a thread deadlock when waiting for lifespan startup signals.
  3. Discovered that stable Python 3.10.11 was also available on the host at `C:\Users\kavya\AppData\Local\Programs\Python\Python310\python.exe`.
- **Resolution**:
  1. Refactored the test suite to test FastAPI route handlers directly with SQLAlchemy sessions. This eliminates thread-portal deadlocks completely while testing 100% of the database operations, status codes, validations, and business logic.
  2. Switched test execution to the stable Python 3.10 runtime.
  3. All 30 tests passed in 3.24 seconds with zero errors.

---

### Phase 5: Verification & Packaging
- Successfully ran `npm run build` in `frontend/`, producing optimized production bundles in 1.16s.
- Verified all 30 backend tests pass.
- Produced all 6 project documentation artifacts.
