import { useState, useEffect, useCallback } from 'react'
import { useParams, useNavigate, Link } from 'react-router-dom'
import { getMovieNight, getParticipants } from '../services/api'
import LoadingSpinner from '../components/LoadingSpinner'

function MovieRoom() {
  const { roomCode } = useParams()
  const navigate = useNavigate()
  const [room, setRoom] = useState(null)
  const [participants, setParticipants] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [copied, setCopied] = useState(false)

  // Get current participant from session
  const stored = sessionStorage.getItem(`participant_${roomCode}`)
  const currentParticipant = stored ? JSON.parse(stored) : null

  const fetchRoom = useCallback(async () => {
    try {
      const data = await getMovieNight(roomCode)
      setRoom(data)
      setParticipants(data.participants || [])
      setError('')
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [roomCode])

  useEffect(() => {
    fetchRoom()
    // Poll for new participants every 5 seconds
    const interval = setInterval(fetchRoom, 5000)
    return () => clearInterval(interval)
  }, [fetchRoom])

  const copyCode = () => {
    navigator.clipboard.writeText(roomCode).then(() => {
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    })
  }

  if (loading) return <LoadingSpinner message="Loading room..." />
  if (error) return (
    <div className="center-container">
      <div className="error-message">{error}</div>
      <Link to="/" className="btn btn-secondary">← Back to Home</Link>
    </div>
  )

  const allSubmitted = participants.length > 0 && participants.every(p => p.has_submitted_preferences)

  return (
    <div>
      <div className="page-header">
        <h1>🏠 {room.name}</h1>
        <p>Share the code below with your friends</p>
      </div>

      {/* Room Code */}
      <div style={{ textAlign: 'center', marginBottom: '2rem' }}>
        <div className="room-code-display" onClick={copyCode} title="Click to copy">
          {roomCode}
          <span style={{ fontSize: '1rem' }}>{copied ? '✅' : '📋'}</span>
        </div>
        <p className="copy-hint" style={{ marginTop: '0.5rem' }}>
          {copied ? 'Copied to clipboard!' : 'Click to copy room code'}
        </p>
      </div>

      <div className="grid-2">
        {/* Participants */}
        <div className="card">
          <h2 className="card-title">👥 Participants ({participants.length})</h2>
          {participants.length === 0 ? (
            <div className="empty-state">
              <div className="icon">👻</div>
              <p>No one has joined yet</p>
            </div>
          ) : (
            participants.map(p => (
              <div key={p.id} className="participant-item">
                <span className="participant-name">
                  {p.display_name}
                  {currentParticipant && currentParticipant.id === p.id && ' (You)'}
                </span>
                <span className={`participant-status ${p.has_submitted_preferences ? 'status-ready' : 'status-pending'}`}>
                  {p.has_submitted_preferences ? '✅ Ready' : '⏳ Waiting'}
                </span>
              </div>
            ))
          )}
        </div>

        {/* Actions */}
        <div className="card">
          <h2 className="card-title">🎯 Actions</h2>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
            {currentParticipant && (
              <Link
                to={`/room/${roomCode}/preferences/${currentParticipant.id}`}
                className="btn btn-primary btn-lg"
                style={{ textAlign: 'center' }}
              >
                🎯 Set My Preferences
              </Link>
            )}

            <button
              className="btn btn-accent btn-lg"
              onClick={() => navigate(`/room/${roomCode}/recommendations`)}
              disabled={participants.length === 0}
            >
              🤖 Get Recommendations
            </button>

            {room.status === 'voting' && (
              <Link
                to={`/room/${roomCode}/results`}
                className="btn btn-gold btn-lg"
                style={{ textAlign: 'center' }}
              >
                🏆 View Results & Vote
              </Link>
            )}

            {!allSubmitted && participants.length > 0 && (
              <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem', textAlign: 'center' }}>
                💡 Tip: Better recommendations when everyone submits preferences
              </p>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}

export default MovieRoom
