# 🎬 MovieMeet — Intelligent Group Movie Recommendation & Matching System

> **Find the perfect movie for your entire group — with explainable, fairness-aware recommendations.**

MovieMeet solves the classic group dilemma: friends want to watch a movie together, but everyone has conflicting tastes. One loves thrillers, another wants a comedy, someone can't stay up past 2 hours, and someone else refuses to watch horror.

Instead of defaulting to the highest-rated movie or letting one loud voice decide, MovieMeet aggregates individual preferences using a **fairness-weighted recommendation engine**, provides **human-readable explanations** for each match, and enables **group voting** to declare a consensus winner.

---

## 🌟 Key Features

- **🏠 Movie Night Rooms**: Create a shared room, receive a unique 6-character room code, and share with friends. No complex registration required.
- **🎯 Expressive Preferences**:
  - Preferred genres & avoided genres (hard veto)
  - Language preferences
  - Desired mood tags (e.g. *Heartwarming*, *Mind-bending*, *Thrilling*)
  - Maximum runtime limit (with soft penalty threshold)
  - Minimum acceptable IMDb/critics rating
- **🤖 Explainable Group Recommendation Engine**:
  - Mathematical multi-attribute scoring per participant (0–100 scale).
  - Group score aggregation combining average satisfaction with the minimum satisfaction ($0.6 \times \text{Avg} + 0.4 \times \text{Min}$) to protect against compromise neglect.
  - Transparent reasons breakdown and trade-off alerts (e.g., *“Low compatibility for Bob despite high group average”*).
- **🗳️ Live Voting & Winner**:
  - One active vote per participant per room (updates dynamically).
  - Visual vote distribution bar chart.
  - Instant winner declaration and room finalization.
- **🎨 Dark Cinematic UI**:
  - Styled with deep charcoals, crimson accents, and gold awards.
  - Fully responsive for mobile and desktop screens.

---

## 🛠️ Technology Stack

| Layer | Technologies |
|---|---|
| **Frontend** | React 18, Vite 6, React Router DOM v6, Custom Dark Cinematic CSS |
| **Backend** | Python 3.10+, FastAPI, SQLAlchemy 2.0, SQLite, Pydantic v2 |
| **Testing** | Pytest, In-memory SQLite fixtures |
| **Data** | 50 curated international & Hollywood movies across 16 genres and 9 languages |

---

## 🚀 Quickstart & How to Run

### Prerequisites
- Python 3.10+
- Node.js 18+ and npm

### 1. Backend Setup
```bash
# Navigate to project root
cd C:\moviemeet

# Install backend dependencies
python -m pip install -r backend/requirements.txt

# Start FastAPI server
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```
The API and Swagger docs will be live at:
- **API URL**: [http://127.0.0.1:8000](http://127.0.0.1:8000)
- **Interactive Swagger Docs**: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

### 2. Frontend Setup
```bash
# In a separate terminal
cd C:\moviemeet\frontend

# Install dependencies (if not already done)
npm install

# Start Vite development server
npm run dev
```
- **Frontend App**: [http://localhost:5173](http://localhost:5173)

---

## 🧪 Running Tests

The test suite covers recommendation scoring, fairness calculations, exclusions, API endpoints, voting constraints, and persistence:

```bash
cd C:\moviemeet
python -m pytest backend/tests/test_backend.py -v
```

---

## 📖 Documentation Index

- [Architecture Guide](ARCHITECTURE.md)
- [Recommendation Algorithm Specification](RECOMMENDATION_ALGORITHM.md)
- [API Documentation](API_DOCUMENTATION.md)
- [Project Status & Roadmap](PROJECT_STATUS.md)
- [Development Log & Bug Fixes](DEVELOPMENT_LOG.md)
