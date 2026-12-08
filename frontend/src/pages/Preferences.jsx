import { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { submitPreferences, getPreferences } from '../services/api'
import LoadingSpinner from '../components/LoadingSpinner'

const GENRES = [
  'Action', 'Adventure', 'Animation', 'Biography', 'Comedy', 'Crime',
  'Drama', 'Fantasy', 'Horror', 'Musical', 'Music', 'Mystery',
  'Romance', 'Sci-Fi', 'Sport', 'Thriller'
]

const LANGUAGES = ['English', 'Hindi', 'Korean', 'Japanese', 'French', 'Spanish', 'Italian', 'Portuguese', 'Telugu']

const MOODS = [
  'Fun', 'Thrilling', 'Romantic', 'Dark', 'Inspiring', 'Emotional',
  'Mind-bending', 'Heartwarming', 'Intense', 'Adventurous', 'Quirky',
  'Scary', 'Suspenseful', 'Epic', 'Thought-provoking', 'Lighthearted',
  'Magical', 'Bittersweet'
]

function Preferences() {
  const { roomCode, participantId } = useParams()
  const navigate = useNavigate()
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const [preferredGenres, setPreferredGenres] = useState([])
  const [avoidedGenres, setAvoidedGenres] = useState([])
  const [preferredLanguages, setPreferredLanguages] = useState([])
  const [preferredMoods, setPreferredMoods] = useState([])
  const [maxRuntime, setMaxRuntime] = useState(180)
  const [minRating, setMinRating] = useState(6.0)

  useEffect(() => {
    // Try to load existing preferences
    getPreferences(participantId)
      .then(data => {
        if (data.preferred_genres) setPreferredGenres(data.preferred_genres)
        if (data.avoided_genres) setAvoidedGenres(data.avoided_genres)
        if (data.preferred_languages) setPreferredLanguages(data.preferred_languages)
        if (data.preferred_moods) setPreferredMoods(data.preferred_moods)
        if (data.max_runtime) setMaxRuntime(data.max_runtime)
        if (data.min_rating !== null && data.min_rating !== undefined) setMinRating(data.min_rating)
      })
      .catch(() => { /* No existing preferences, use defaults */ })
      .finally(() => setLoading(false))
  }, [participantId])

  const toggleGenre = (genre) => {
    // If it's in avoided, remove from there
    if (avoidedGenres.includes(genre)) {
      setAvoidedGenres(avoidedGenres.filter(g => g !== genre))
      return
    }
    // If it's in preferred, move to avoided
    if (preferredGenres.includes(genre)) {
      setPreferredGenres(preferredGenres.filter(g => g !== genre))
      setAvoidedGenres([...avoidedGenres, genre])
      return
    }
    // Otherwise add to preferred
    setPreferredGenres([...preferredGenres, genre])
  }

  const toggleItem = (item, list, setList) => {
    if (list.includes(item)) {
      setList(list.filter(i => i !== item))
    } else {
      setList([...list, item])
    }
  }

  const handleSubmit = async () => {
    setSaving(true)
    setError('')
    setSuccess('')
    try {
      await submitPreferences(participantId, {
        preferred_genres: preferredGenres.length > 0 ? preferredGenres : null,
        avoided_genres: avoidedGenres.length > 0 ? avoidedGenres : null,
        preferred_languages: preferredLanguages.length > 0 ? preferredLanguages : null,
        preferred_moods: preferredMoods.length > 0 ? preferredMoods : null,
        max_runtime: maxRuntime,
        min_rating: minRating
      })
      setSuccess('Preferences saved successfully!')
      setTimeout(() => navigate(`/room/${roomCode}`), 1500)
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  if (loading) return <LoadingSpinner message="Loading preferences..." />

  return (
    <div style={{ maxWidth: '700px', margin: '0 auto' }}>
      <div className="page-header">
        <h1>🎯 Your Preferences</h1>
        <p>Tell us what you like — we'll find the best movie for everyone</p>
      </div>

      {error && <div className="error-message">{error}</div>}
      {success && <div className="success-message">{success}</div>}

      {/* Genre Selection */}
      <div className="card" style={{ marginBottom: '1.5rem' }}>
        <h3 className="card-title">🎭 Genres</h3>
        <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem', marginBottom: '0.75rem' }}>
          Click once to select ✅ · Click again to avoid ❌ · Click again to clear
        </p>
        <div className="chip-group">
          {GENRES.map(genre => (
            <button
              key={genre}
              className={`chip ${preferredGenres.includes(genre) ? 'selected' : ''} ${avoidedGenres.includes(genre) ? 'avoided' : ''}`}
              onClick={() => toggleGenre(genre)}
            >
              {avoidedGenres.includes(genre) && '❌ '}
              {preferredGenres.includes(genre) && '✅ '}
              {genre}
            </button>
          ))}
        </div>
      </div>

      {/* Language Selection */}
      <div className="card" style={{ marginBottom: '1.5rem' }}>
        <h3 className="card-title">🌍 Languages</h3>
        <div className="chip-group">
          {LANGUAGES.map(lang => (
            <button
              key={lang}
              className={`chip ${preferredLanguages.includes(lang) ? 'selected' : ''}`}
              onClick={() => toggleItem(lang, preferredLanguages, setPreferredLanguages)}
            >
              {lang}
            </button>
          ))}
        </div>
      </div>

      {/* Mood Selection */}
      <div className="card" style={{ marginBottom: '1.5rem' }}>
        <h3 className="card-title">💫 Mood</h3>
        <div className="chip-group">
          {MOODS.map(mood => (
            <button
              key={mood}
              className={`chip ${preferredMoods.includes(mood) ? 'selected' : ''}`}
              onClick={() => toggleItem(mood, preferredMoods, setPreferredMoods)}
            >
              {mood}
            </button>
          ))}
        </div>
      </div>

      {/* Runtime Slider */}
      <div className="card" style={{ marginBottom: '1.5rem' }}>
        <h3 className="card-title">⏱️ Maximum Runtime</h3>
        <div className="slider-container">
          <span style={{ color: 'var(--text-muted)', fontSize: '0.85rem' }}>30 min</span>
          <input
            type="range"
            className="slider"
            min="30"
            max="300"
            step="10"
            value={maxRuntime}
            onChange={(e) => setMaxRuntime(parseInt(e.target.value))}
          />
          <span className="slider-value">{maxRuntime} min</span>
        </div>
      </div>

      {/* Rating Slider */}
      <div className="card" style={{ marginBottom: '1.5rem' }}>
        <h3 className="card-title">⭐ Minimum Rating</h3>
        <div className="slider-container">
          <span style={{ color: 'var(--text-muted)', fontSize: '0.85rem' }}>0</span>
          <input
            type="range"
            className="slider"
            min="0"
            max="10"
            step="0.5"
            value={minRating}
            onChange={(e) => setMinRating(parseFloat(e.target.value))}
          />
          <span className="slider-value">{minRating} / 10</span>
        </div>
      </div>

      {/* Submit */}
      <button
        className="btn btn-primary btn-lg"
        onClick={handleSubmit}
        disabled={saving}
        style={{ width: '100%' }}
      >
        {saving ? 'Saving...' : '💾 Save Preferences'}
      </button>
    </div>
  )
}

export default Preferences
