import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { joinMovieNight } from '../services/api'

function JoinRoom() {
  const [roomCode, setRoomCode] = useState('')
  const [displayName, setDisplayName] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const navigate = useNavigate()

  const handleJoin = async (e) => {
    e.preventDefault()
    if (!roomCode.trim() || !displayName.trim()) {
      setError('Please fill in all fields')
      return
    }
    setLoading(true)
    setError('')
    try {
      const code = roomCode.trim().toUpperCase()
      const data = await joinMovieNight(code, displayName.trim())
      sessionStorage.setItem(`participant_${code}`, JSON.stringify({
        id: data.id,
        name: data.display_name,
        isCreator: false
      }))
      navigate(`/room/${code}`)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="center-container">
      <div className="page-header">
        <h1>🎟️ Join Movie Night</h1>
        <p>Enter the room code shared by your friend</p>
      </div>

      <div className="card">
        {error && <div className="error-message">{error}</div>}
        <form onSubmit={handleJoin}>
          <div className="form-group">
            <label className="form-label">Room Code</label>
            <input
              className="form-input"
              type="text"
              placeholder="e.g., ABC123"
              value={roomCode}
              onChange={(e) => setRoomCode(e.target.value.toUpperCase())}
              maxLength={6}
              style={{ letterSpacing: '0.2em', textAlign: 'center', fontSize: '1.5rem', fontWeight: '700' }}
            />
          </div>
          <div className="form-group">
            <label className="form-label">Your Display Name</label>
            <input
              className="form-input"
              type="text"
              placeholder="e.g., Bob"
              value={displayName}
              onChange={(e) => setDisplayName(e.target.value)}
              maxLength={50}
            />
          </div>
          <button
            type="submit"
            className="btn btn-accent btn-lg"
            disabled={loading}
            style={{ width: '100%' }}
          >
            {loading ? 'Joining...' : '🎟️ Join Room'}
          </button>
        </form>
      </div>
    </div>
  )
}

export default JoinRoom
