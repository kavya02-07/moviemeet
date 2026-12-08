import { Link } from 'react-router-dom'

function Dashboard() {
  return (
    <div>
      {/* Hero Section */}
      <section className="hero">
        <h1>
          Find the <span className="accent">Perfect Movie</span><br />
          for Your Group
        </h1>
        <p>
          Everyone has different tastes. MovieMeet finds the movie that works for
          the whole group — with explainable, fair recommendations.
        </p>
        <div className="hero-actions">
          <Link to="/create" className="btn btn-primary btn-lg">
            🎬 Create Movie Night
          </Link>
          <Link to="/join" className="btn btn-secondary btn-lg">
            🎟️ Join Movie Night
          </Link>
        </div>
      </section>

      {/* How It Works */}
      <section className="features">
        <h2>How It Works</h2>
        <div className="grid-3">
          <div className="card feature-card">
            <div className="feature-icon">🏠</div>
            <h3>Create a Room</h3>
            <p>Start a movie night and share the room code with your friends.</p>
          </div>
          <div className="card feature-card">
            <div className="feature-icon">🎯</div>
            <h3>Set Preferences</h3>
            <p>Everyone picks their favorite genres, languages, moods, and more.</p>
          </div>
          <div className="card feature-card">
            <div className="feature-icon">🤖</div>
            <h3>Smart Matching</h3>
            <p>Our algorithm finds the best compromise for the whole group.</p>
          </div>
          <div className="card feature-card">
            <div className="feature-icon">📊</div>
            <h3>See Why</h3>
            <p>Transparent scoring explains why each movie was recommended.</p>
          </div>
          <div className="card feature-card">
            <div className="feature-icon">🗳️</div>
            <h3>Vote Together</h3>
            <p>Cast your vote for the movie you want to watch most.</p>
          </div>
          <div className="card feature-card">
            <div className="feature-icon">🏆</div>
            <h3>Pick a Winner</h3>
            <p>See the final results and start your movie night!</p>
          </div>
        </div>
      </section>
    </div>
  )
}

export default Dashboard
