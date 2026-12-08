# 🧮 MovieMeet — Recommendation Algorithm Specification

The core differentiator of MovieMeet is its **transparent, explainable, and fairness-aware group recommendation engine**.

---

## 1. Mathematical Formulation

Let:
- $M$ be a candidate movie.
- $P = \{p_1, p_2, \dots, p_N\}$ be the set of participants in the room.
- $S(p_i, M) \in [0, 100]$ be the individual compatibility score of participant $p_i$ for movie $M$.

---

## 2. Individual Scoring Formula: $S(p_i, M)$

Each individual score is computed across 5 weighted dimensions:

| Component | Weight | Max Points | Description |
|---|---|---|---|
| **Genre Compatibility** | $30\%$ | 30 | Ratio of matched genres to preferred genres ($\text{overlap} \times 1.5$ clamped to $1.0$). Neutral 15 pts if no preference. |
| **Language Match** | $20\%$ | 20 | Full 20 pts if movie language is in preferred languages; 0 pts if not; 10 pts if no preference. |
| **Rating Acceptability** | $20\%$ | 20 | Full 20 pts if $\text{movie rating} \ge \text{min rating}$. Linear penalty for ratings within 1.0 of min; 0 pts if $>1.0$ below. |
| **Mood Compatibility** | $15\%$ | 15 | Overlap with movie mood tags. Neutral 7.5 pts if no preference. |
| **Runtime Fit** | $15\%$ | 15 | Full 15 pts if $\text{runtime} \le \text{max runtime}$. Partial credit within $+30\text{ min}$; 0 pts if over by $>30\text{ min}$. |
| **Total** | **100%** | **100** | Sum of component points. |

### Hard Veto: Avoided Genres
If $M$ contains **any** genre listed in participant $p_i$'s `avoided_genres`:
$$\text{Has Avoided Genre} \implies S(p_i, M) = 0$$
This is a strict exclusion: a horror movie will receive an individual score of 0 for anyone who checked "Avoid Horror", regardless of high IMDb rating or stellar runtime.

---

## 3. Group Aggregation & Fairness Metric

In a group setting, simply taking the average score creates the **dictatorship of the majority** or the **unhappy outlier problem**: 3 people might score a movie 90/100, while 1 person scores it 0/100 because they can't stand gore or subtitles. An average of 67.5 would rank it high, leaving one person miserable.

MovieMeet applies a **fairness-weighted blend**:

$$\text{GroupScore}(M) = 0.6 \times \text{Average}(S(P, M)) + 0.4 \times \min_{p \in P}(S(p, M))$$

Where:
$$\text{Average}(S(P, M)) = \frac{1}{N} \sum_{i=1}^{N} S(p_i, M)$$

### Why $0.6 \times \text{Avg} + 0.4 \times \text{Min}$?
- The **Average** component ($60\%$) ensures the movie reflects broad group satisfaction.
- The **Minimum** component ($40\%$) serves as a protective floor. If even one participant has an extremely low score (e.g. 0), the group score suffers a heavy penalty, naturally promoting compromise choices where everyone is reasonably satisfied (e.g., all 75s beat three 95s and a 10).

---

## 4. Trade-off Detection & Explainability

The algorithm automatically analyzes the score distribution and attaches human-readable diagnostic notes:

1. **Polarization Warning**:
   If $\max(S) - \min(S) > 40$, outputs:
   > ⚠️ *Large score spread (X points) — polarizing choice*

2. **Outlier Discontent Alert**:
   If $\min(S) < 30$ while $\text{Average}(S) > 60$, outputs:
   > ⚠️ *Low compatibility for [Name] despite high group average*

3. **Solid Compromise Recognition**:
   If all $S(p_i, M) \ge 60$, outputs:
   > ✅ *Good match for everyone — solid compromise*

4. **Hard Veto Notification**:
   If any $p_i$ triggered an avoided genre, outputs:
   > 🚫 *Blocked by [Name] (avoided genre)*

---

## 5. Walkthrough Example

Consider 2 participants choosing between **"Inception"** (Sci-Fi/Action, 148 min, Rating 8.8) and **"The Grand Budapest Hotel"** (Comedy/Drama, 99 min, Rating 8.1):

- **Alice**: Wants Sci-Fi/Action, max runtime 160 min.
  - Inception: 95/100
  - Grand Budapest: 45/100
- **Bob**: Wants Comedy, dislikes Action (Avoid: Action), max runtime 120 min.
  - Inception: 0/100 (Hard Veto on Action)
  - Grand Budapest: 85/100

### Group Scores:
- **Inception**:
  - $\text{Avg} = (95 + 0) / 2 = 47.5$
  - $\min = 0$
  - $\text{GroupScore} = (0.6 \times 47.5) + (0.4 \times 0) = \mathbf{28.5}$
  - Note: *Blocked by Bob (avoided genre)*

- **The Grand Budapest Hotel**:
  - $\text{Avg} = (45 + 85) / 2 = 65.0$
  - $\min = 45$
  - $\text{GroupScore} = (0.6 \times 65.0) + (0.4 \times 45) = 39.0 + 18.0 = \mathbf{57.0}$

**Result**: "The Grand Budapest Hotel" wins cleanly as the fair compromise, preventing Bob from being forced into an excluded genre.
