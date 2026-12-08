import { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { generateRecommendations, castVote, getVotingResults } from '../services/api'
import LoadingSpinner from '../components/LoadingSpinner'
import ScoreBadge from '../components/ScoreBadge'

function Recommendations() {
  const { roomCode } = useParams()
  const navigate = useNavigate()
  const [recommendations, setRecommendations] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [votedMovieId, setVotedMovieId] = useState(null)
  const [votingResults, setVotingResults] = useState(null)
  const [expandedReasons, setExpandedReasons] = useState({})

  const stored = sessionStorage.getItem(`participant_${roomCode}`)
  const currentParticipant = stored ? JSON.parse(stored) : null

  useEffect(() => {
    const fetchRecs = async () => {
      try {
        const data = await generateRecommendations(roomCode)
        setRecommendations(data)

        // Also fetch current voting results
        try {
          const votes = await getVotingResults(roomCode)
          setVotingResults(votes)
          // Check if current user already voted
          if (currentParticipant) {
            for (const r of votes.results) {
              if (r.voters.includes(currentParticipant.name)) {
                setVotedMovieId(r.movie_id)
                break
              }
            }
          }
        } catch {}
      } catch (err) {
        setError(err.message)
      } finally {
        setLoading(false)
      }
    }
    fetchRecs()
  }, [roomCode])

  const handleVote = async (movieId) => {
    if (!currentParticipant) {
      setError('Please join the room first to vote')
      return
    }
    try {
      await castVote(roomCode, currentParticipant.id, movieId)
      setVotedMovieId(movieId)
      // Refresh voting results
      const votes = await getVotingResults(roomCode)
      setVotingResults(votes)
    } catch (err) {
      setError(err.message)
    }
  }

  const toggleReasons = (key) => {
    setExpandedReasons(prev => ({ ...prev, [key]: !prev[key] }))
  }

  const getVoteCount = (movieId) => {
    if (!votingResults) return 0
    const r = votingResults.results.find(v => v.movie_id === movieId)
    return r ? r.vote_count : 0
  }

  if (loading) return <LoadingSpinner message="Generating group recommendations..." />
  if (error) return (
    <div className="center-container">
      <div className="error-message">{error}</div>
      <button className="btn btn-secondary" onClick={() => navigate(`/room/${roomCode}`)}>
        ← Back to Room
      </button>
    </div>
  )

  return (
    <div>
      <div className="page-header">
        <h1>🤖 Group Recommendations</h1>
        <p>
          {recommendations.total_participants} participant(s) · {recommendations.participants_with_preferences} with preferences
        </p>
      </div>

      {/* Action bar */}
      <div style={{ display: 'flex', gap: '1rem', marginBottom: '1.5rem', justifyContent: 'center', flexWrap: 'wrap' }}>
        <button className="btn btn-secondary" onClick={() => navigate(`/room/${roomCode}`)}>
          ← Back to Room
        </button>
        <button className="btn btn-gold" onClick={() => navigate(`/room/${roomCode}/results`)}>
          🏆 View Final Results
        </button>
      </div>

      {recommendations.recommendations.length === 0 ? (
        <div className="empty-state">
          <div className="icon">🤔</div>
          <h3>No matching movies found</h3>
          <p>Try adjusting your group's preferences</p>
        </div>
      ) : (
        recommendations.recommendations.map((rec, index) => (
          <div key={rec.movie.id} className={`rec-card ${index === 0 ? 'winner-card' : ''}`}>
            <div className="rec-header">
              <span className="rec-rank">#{index + 1}</span>
              <div className="rec-title-section">
                <div className="rec-movie-title">
                  {rec.movie.title}
                  {index === 0 && <span className="winner-badge" style={{ marginLeft: '0.5rem' }}>🏆 Top Pick</span>}
                </div>
                <div className="rec-movie-meta">
                  {rec.movie.genres.join(', ')} · {rec.movie.language} · {rec.movie.runtime}min · ⭐ {rec.movie.rating} · {rec.movie.release_year}
                </div>
              </div>
              <div className="rec-scores">
                <div className="rec-score-item">
                  <span className="rec-score-label">GROUP</span>
                  <ScoreBadge score={rec.group_score} />
                </div>
                <div className="rec-score-item">
                  <span className="rec-score-label">AVG</span>
                  <ScoreBadge score={rec.average_score} size={40} />
                </div>
                <div className="rec-score-item">
                  <span className="rec-score-label">MIN</span>
                  <ScoreBadge score={rec.min_score} size={40} />
                </div>
              </div>
            </div>

            {/* Movie description */}
            {rec.movie.description && (
              <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem', marginBottom: '0.75rem' }}>
                {rec.movie.description}
              </p>
            )}

            {/* Trade-offs */}
            {rec.trade_offs.length > 0 && (
              <div className="trade-offs">
                {rec.trade_offs.map((t, i) => (
                  <div key={i} className="trade-off-item">{t}</div>
                ))}
              </div>
            )}

            {/* Participant scores */}
            <div className="participant-scores-grid">
              {rec.participant_scores.map(ps => (
                <div key={ps.participant_id} className="p-score-item">
                  <div className="p-score-name">{ps.participant_name}</div>
                  <div className="p-score-value" style={{
                    color: ps.score >= 70 ? 'var(--success)' : ps.score >= 40 ? 'var(--warning)' : 'var(--error)'
                  }}>
                    {Math.round(ps.score)}%
                  </div>
                  <button
                    className="reasons-toggle"
                    onClick={() => toggleReasons(`${rec.movie.id}-${ps.participant_id}`)}
                  >
                    {expandedReasons[`${rec.movie.id}-${ps.participant_id}`] ? 'Hide details ▴' : 'Show details ▾'}
                  </button>
                  {expandedReasons[`${rec.movie.id}-${ps.participant_id}`] && (
                    <ul className="reasons-list">
                      {ps.reasons.map((r, i) => <li key={i}>{r}</li>)}
                    </ul>
                  )}
                </div>
              ))}
            </div>

            {/* Vote section */}
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginTop: '1rem', paddingTop: '0.75rem', borderTop: '1px solid var(--border-color)' }}>
              <div className="vote-count">
                🗳️ {getVoteCount(rec.movie.id)} vote(s)
              </div>
              {currentParticipant && (
                <button
                  className={`vote-btn ${votedMovieId === rec.movie.id ? 'voted' : ''}`}
                  onClick={() => handleVote(rec.movie.id)}
                >
                  {votedMovieId === rec.movie.id ? '✅ Voted' : '🗳️ Vote'}
                </button>
              )}
            </div>
          </div>
        ))
      )}
    </div>
  )
}

export default Recommendations
