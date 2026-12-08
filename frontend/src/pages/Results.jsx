import { useState, useEffect, useCallback } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { getVotingResults, finalizeMovieNight, getMovieNight } from '../services/api'
import LoadingSpinner from '../components/LoadingSpinner'

function Results() {
  const { roomCode } = useParams()
  const navigate = useNavigate()
  const [results, setResults] = useState(null)
  const [room, setRoom] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [finalized, setFinalized] = useState(false)

  const stored = sessionStorage.getItem(`participant_${roomCode}`)
  const currentParticipant = stored ? JSON.parse(stored) : null

  const fetchResults = useCallback(async () => {
    try {
      const [votesData, roomData] = await Promise.all([
        getVotingResults(roomCode),
        getMovieNight(roomCode)
      ])
      setResults(votesData)
      setRoom(roomData)
      setFinalized(roomData.status === 'completed')
      setError('')
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [roomCode])

  useEffect(() => {
    fetchResults()
    const interval = setInterval(fetchResults, 5000)
    return () => clearInterval(interval)
  }, [fetchResults])

  const handleFinalize = async () => {
    try {
      await finalizeMovieNight(roomCode)
      setFinalized(true)
    } catch (err) {
      setError(err.message)
    }
  }

  if (loading) return <LoadingSpinner message="Loading results..." />
  if (error) return (
    <div className="center-container">
      <div className="error-message">{error}</div>
      <button className="btn btn-secondary" onClick={() => navigate(`/room/${roomCode}`)}>
        ← Back to Room
      </button>
    </div>
  )

  const maxVotes = results.results.length > 0 ? Math.max(...results.results.map(r => r.vote_count)) : 0

  return (
    <div>
      <div className="page-header">
        <h1>{finalized ? '🏆 Final Results' : '🗳️ Voting Results'}</h1>
        <p>{results.total_votes} total vote(s) cast</p>
      </div>

      {/* Winner display */}
      {results.winner && (
        <div className="results-winner">
          <h2>{finalized ? '🎉 The Winner Is...' : '🏆 Currently Leading'}</h2>
          <div className="movie-name">{results.winner.movie_title}</div>
          <p style={{ color: 'var(--text-secondary)', marginTop: '0.5rem' }}>
            {results.winner.vote_count} vote(s) from {results.winner.voters.join(', ')}
          </p>
        </div>
      )}

      {results.results.length === 0 ? (
        <div className="empty-state">
          <div className="icon">🗳️</div>
          <h3>No votes yet</h3>
          <p>Go to the recommendations page to cast your vote</p>
          <button className="btn btn-primary" style={{ marginTop: '1rem' }}
            onClick={() => navigate(`/room/${roomCode}/recommendations`)}>
            🤖 View Recommendations
          </button>
        </div>
      ) : (
        <div className="card" style={{ marginBottom: '2rem' }}>
          <h3 className="card-title">📊 Vote Distribution</h3>
          {results.results.map((r, index) => (
            <div key={r.movie_id} className="vote-bar">
              <div className="vote-bar-label">
                {index === 0 && '🏆 '}{r.movie_title}
              </div>
              <div className="vote-bar-track">
                <div
                  className="vote-bar-fill"
                  style={{ width: maxVotes > 0 ? `${Math.max((r.vote_count / maxVotes) * 100, 10)}%` : '0%' }}
                >
                  {r.vote_count}
                </div>
              </div>
              <div style={{ minWidth: '100px', fontSize: '0.85rem', color: 'var(--text-muted)' }}>
                {r.voters.join(', ')}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Actions */}
      <div style={{ display: 'flex', gap: '1rem', justifyContent: 'center', flexWrap: 'wrap' }}>
        <button className="btn btn-secondary" onClick={() => navigate(`/room/${roomCode}`)}>
          ← Back to Room
        </button>
        <button className="btn btn-accent" onClick={() => navigate(`/room/${roomCode}/recommendations`)}>
          🤖 Recommendations
        </button>
        {!finalized && currentParticipant && (
          <button className="btn btn-gold" onClick={handleFinalize}>
            🎬 Finalize Movie Night
          </button>
        )}
      </div>

      {finalized && (
        <div className="success-message" style={{ textAlign: 'center', marginTop: '2rem' }}>
          🎉 Movie night has been finalized! Enjoy your movie!
        </div>
      )}
    </div>
  )
}

export default Results
