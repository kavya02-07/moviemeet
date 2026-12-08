"""
MovieMeet Recommendation Engine
================================

Explainable, group-aware movie recommendation with fairness across participants.

SCORING APPROACH
-----------------
Each movie is scored against each participant's preferences individually.
Individual scores are then aggregated into a group score.

INDIVIDUAL SCORING (per participant, per movie):
  - Genre Match:    0-30 points (weight: 30%)
  - Language Match:  0-20 points (weight: 20%)
  - Mood Match:     0-15 points (weight: 15%)
  - Runtime Fit:    0-15 points (weight: 15%)
  - Rating Fit:     0-20 points (weight: 20%)
  - Avoided Genre:  HARD PENALTY (-100 if movie has an avoided genre)

  Total individual score = sum of component scores (0-100 scale)
  If avoided genre is present, score is clamped to 0.

GROUP AGGREGATION:
  group_score = 0.6 * average(individual_scores) + 0.4 * min(individual_scores)

  This ensures that:
  - Movies liked by most people rank high (average component)
  - Movies hated by even one person are penalized (min component / fairness)

EDGE CASES:
  - No preferences submitted: participant gets neutral score of 50 for all movies
  - Single participant: group_score = individual_score
  - No eligible movies: empty recommendations returned
  - Conflicting preferences: algorithm finds best compromise via aggregation
"""

from dataclasses import dataclass, field
from backend.models import Movie, Participant, ParticipantPreference


# --- Weight Configuration ---
WEIGHT_GENRE = 30
WEIGHT_LANGUAGE = 20
WEIGHT_MOOD = 15
WEIGHT_RUNTIME = 15
WEIGHT_RATING = 20

# Group aggregation weights
GROUP_AVG_WEIGHT = 0.6
GROUP_MIN_WEIGHT = 0.4

# Penalty for avoided genres
AVOIDED_GENRE_PENALTY = -100


@dataclass
class ScoreBreakdown:
    """Detailed scoring for one participant against one movie."""
    participant_id: int
    participant_name: str
    genre_score: float = 0.0
    language_score: float = 0.0
    mood_score: float = 0.0
    runtime_score: float = 0.0
    rating_score: float = 0.0
    avoided_genre_hit: bool = False
    total_score: float = 0.0
    reasons: list[str] = field(default_factory=list)


@dataclass
class MovieScore:
    """Aggregated group score for a movie."""
    movie: Movie
    group_score: float = 0.0
    average_score: float = 0.0
    min_score: float = 0.0
    participant_scores: list[ScoreBreakdown] = field(default_factory=list)
    trade_offs: list[str] = field(default_factory=list)


def _score_genre(movie_genres: list[str], preferred: list[str] | None,
                 avoided: list[str] | None) -> tuple[float, bool, list[str]]:
    """Score genre compatibility. Returns (score, avoided_hit, reasons)."""
    reasons = []
    movie_genres_lower = [g.lower() for g in movie_genres]

    # Check avoided genres first (hard exclusion)
    if avoided:
        avoided_lower = [g.lower() for g in avoided]
        hits = [g for g in movie_genres if g.lower() in avoided_lower]
        if hits:
            reasons.append(f"❌ Has avoided genre(s): {', '.join(hits)}")
            return 0.0, True, reasons

    # Score preferred genre overlap
    if not preferred:
        reasons.append("ℹ️ No genre preference — neutral score")
        return WEIGHT_GENRE * 0.5, False, reasons  # Neutral

    preferred_lower = [g.lower() for g in preferred]
    matches = [g for g in movie_genres if g.lower() in preferred_lower]
    overlap = len(matches) / max(len(preferred_lower), 1)
    score = WEIGHT_GENRE * min(overlap * 1.5, 1.0)  # Boost partial matches

    if matches:
        reasons.append(f"✅ Genre match: {', '.join(matches)}")
    else:
        reasons.append(f"⚠️ No genre overlap (wanted: {', '.join(preferred)})")

    return score, False, reasons


def _score_language(movie_lang: str, preferred: list[str] | None) -> tuple[float, list[str]]:
    """Score language compatibility."""
    reasons = []
    if not preferred:
        reasons.append("ℹ️ No language preference — neutral score")
        return WEIGHT_LANGUAGE * 0.5, reasons

    if movie_lang.lower() in [l.lower() for l in preferred]:
        reasons.append(f"✅ Language match: {movie_lang}")
        return WEIGHT_LANGUAGE, reasons
    else:
        reasons.append(f"⚠️ Language mismatch (movie: {movie_lang}, wanted: {', '.join(preferred)})")
        return 0.0, reasons


def _score_mood(movie_moods: list[str] | None, preferred: list[str] | None) -> tuple[float, list[str]]:
    """Score mood compatibility."""
    reasons = []
    if not preferred or not movie_moods:
        reasons.append("ℹ️ No mood preference or data — neutral score")
        return WEIGHT_MOOD * 0.5, reasons

    movie_moods_lower = [m.lower() for m in movie_moods]
    preferred_lower = [m.lower() for m in preferred]
    matches = [m for m in movie_moods if m.lower() in preferred_lower]
    overlap = len(matches) / max(len(preferred_lower), 1)
    score = WEIGHT_MOOD * min(overlap * 1.5, 1.0)

    if matches:
        reasons.append(f"✅ Mood match: {', '.join(matches)}")
    else:
        reasons.append(f"⚠️ No mood overlap")

    return score, reasons


def _score_runtime(movie_runtime: int, max_runtime: int | None) -> tuple[float, list[str]]:
    """Score runtime fit."""
    reasons = []
    if max_runtime is None:
        reasons.append("ℹ️ No runtime limit — full score")
        return WEIGHT_RUNTIME, reasons

    if movie_runtime <= max_runtime:
        reasons.append(f"✅ Runtime {movie_runtime}min fits within {max_runtime}min limit")
        return WEIGHT_RUNTIME, reasons
    else:
        # Gradual penalty: up to 30min over gets partial score, beyond that 0
        overage = movie_runtime - max_runtime
        if overage <= 30:
            score = WEIGHT_RUNTIME * (1 - overage / 30)
            reasons.append(f"⚠️ Runtime {movie_runtime}min slightly exceeds {max_runtime}min limit")
            return score, reasons
        else:
            reasons.append(f"❌ Runtime {movie_runtime}min far exceeds {max_runtime}min limit")
            return 0.0, reasons


def _score_rating(movie_rating: float, min_rating: float | None) -> tuple[float, list[str]]:
    """Score rating compatibility."""
    reasons = []
    if min_rating is None:
        reasons.append("ℹ️ No minimum rating — full score")
        return WEIGHT_RATING, reasons

    if movie_rating >= min_rating:
        reasons.append(f"✅ Rating {movie_rating} meets minimum {min_rating}")
        return WEIGHT_RATING, reasons
    else:
        gap = min_rating - movie_rating
        if gap <= 1.0:
            score = WEIGHT_RATING * (1 - gap)
            reasons.append(f"⚠️ Rating {movie_rating} slightly below minimum {min_rating}")
            return score, reasons
        else:
            reasons.append(f"❌ Rating {movie_rating} well below minimum {min_rating}")
            return 0.0, reasons


def score_movie_for_participant(movie: Movie, participant: Participant) -> ScoreBreakdown:
    """Calculate how well a movie matches one participant's preferences."""
    pref = participant.preferences
    breakdown = ScoreBreakdown(
        participant_id=participant.id,
        participant_name=participant.display_name
    )

    if pref is None:
        # No preferences submitted — give neutral score
        breakdown.total_score = 50.0
        breakdown.genre_score = WEIGHT_GENRE * 0.5
        breakdown.language_score = WEIGHT_LANGUAGE * 0.5
        breakdown.mood_score = WEIGHT_MOOD * 0.5
        breakdown.runtime_score = WEIGHT_RUNTIME * 0.5
        breakdown.rating_score = WEIGHT_RATING * 0.5
        breakdown.reasons = ["ℹ️ No preferences submitted — using neutral score (50)"]
        return breakdown

    # Genre scoring
    genre_score, avoided_hit, genre_reasons = _score_genre(
        movie.genres or [], pref.preferred_genres, pref.avoided_genres
    )
    breakdown.genre_score = genre_score
    breakdown.avoided_genre_hit = avoided_hit
    breakdown.reasons.extend(genre_reasons)

    if avoided_hit:
        # Hard exclusion — score is 0
        breakdown.total_score = 0.0
        return breakdown

    # Language scoring
    lang_score, lang_reasons = _score_language(movie.language, pref.preferred_languages)
    breakdown.language_score = lang_score
    breakdown.reasons.extend(lang_reasons)

    # Mood scoring
    mood_score, mood_reasons = _score_mood(movie.mood_tags, pref.preferred_moods)
    breakdown.mood_score = mood_score
    breakdown.reasons.extend(mood_reasons)

    # Runtime scoring
    runtime_score, runtime_reasons = _score_runtime(movie.runtime, pref.max_runtime)
    breakdown.runtime_score = runtime_score
    breakdown.reasons.extend(runtime_reasons)

    # Rating scoring
    rating_score, rating_reasons = _score_rating(movie.rating, pref.min_rating)
    breakdown.rating_score = rating_score
    breakdown.reasons.extend(rating_reasons)

    # Total
    breakdown.total_score = round(
        breakdown.genre_score + breakdown.language_score +
        breakdown.mood_score + breakdown.runtime_score +
        breakdown.rating_score, 2
    )

    return breakdown


def generate_recommendations(
    movies: list[Movie],
    participants: list[Participant],
    top_n: int = 10
) -> list[MovieScore]:
    """
    Generate group-aware movie recommendations.

    For each movie, scores it against every participant, then aggregates
    using a fairness-weighted formula:
      group_score = 0.6 * avg(scores) + 0.4 * min(scores)

    Returns movies ranked by group_score descending.
    """
    if not movies or not participants:
        return []

    movie_scores: list[MovieScore] = []

    for movie in movies:
        ms = MovieScore(movie=movie)

        # Score for each participant
        for participant in participants:
            breakdown = score_movie_for_participant(movie, participant)
            ms.participant_scores.append(breakdown)

        # Aggregate individual scores
        individual_totals = [ps.total_score for ps in ms.participant_scores]

        ms.average_score = round(sum(individual_totals) / len(individual_totals), 2)
        ms.min_score = round(min(individual_totals), 2)

        # Group score with fairness weighting
        ms.group_score = round(
            GROUP_AVG_WEIGHT * ms.average_score + GROUP_MIN_WEIGHT * ms.min_score, 2
        )

        # Generate trade-off notes
        if ms.min_score < 30 and ms.average_score > 60:
            low_scorers = [ps.participant_name for ps in ms.participant_scores if ps.total_score < 30]
            ms.trade_offs.append(
                f"⚠️ Low compatibility for {', '.join(low_scorers)} despite high group average"
            )

        score_range = max(individual_totals) - min(individual_totals)
        if score_range > 40:
            ms.trade_offs.append(
                f"⚠️ Large score spread ({score_range:.0f} points) — polarizing choice"
            )

        if all(ps.total_score >= 60 for ps in ms.participant_scores):
            ms.trade_offs.append("✅ Good match for everyone — solid compromise")

        if any(ps.avoided_genre_hit for ps in ms.participant_scores):
            blockers = [ps.participant_name for ps in ms.participant_scores if ps.avoided_genre_hit]
            ms.trade_offs.append(
                f"🚫 Blocked by {', '.join(blockers)} (avoided genre)"
            )

        movie_scores.append(ms)

    # Sort by group score descending
    movie_scores.sort(key=lambda m: m.group_score, reverse=True)

    return movie_scores[:top_n]
