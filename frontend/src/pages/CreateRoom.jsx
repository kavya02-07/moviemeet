import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { createMovieNight } from '../services/api'

function CreateRoom() {
  const [roomName, setRoomName] = useState('')
  const [creatorName, setCreatorName] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const navigate = useNavigate()

  const handleCreate = async (e) => {
    e.preventDefault()
    if (!roomName.trim() || !creatorName.trim()) {
      setError('Please fill in all fields')
      return
    }
    setLoading(true)
    setError('')
    try {
      const data = await createMovieNight(roomName.trim(), creatorName.trim())
      // Store participant info in sessionStorage
      sessionStorage.setItem(`participant_${data.room_code}`, JSON.stringify({
        id: data.participants[0].id,
        name: data.participants[0].display_name,
        isCreator: true
      }))
      navigate(`/room/${data.room_code}`)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="center-container">
      <div className="page-header">
        <h1>🎬 Create Movie Night</h1>
        <p>Set up a room and invite your friends</p>
      </div>

      <div className="card">
        {error && <div className="error-message">{error}</div>}
        <form onSubmit={handleCreate}>
          <div className="form-group">
            <label className="form-label">Room Name</label>
            <input
              className="form-input"
              type="text"
              placeholder="e.g., Friday Night Movies"
              value={roomName}
              onChange={(e) => setRoomName(e.target.value)}
              maxLength={100}
            />
          </div>
          <div className="form-group">
            <label className="form-label">Your Display Name</label>
            <input
              className="form-input"
              type="text"
              placeholder="e.g., Alice"
              value={creatorName}
              onChange={(e) => setCreatorName(e.target.value)}
              maxLength={50}
            />
          </div>
          <button
            type="submit"
            className="btn btn-primary btn-lg"
            disabled={loading}
            style={{ width: '100%' }}
          >
            {loading ? 'Creating...' : '🚀 Create Room'}
          </button>
        </form>
      </div>
    </div>
  )
}

export default CreateRoom
