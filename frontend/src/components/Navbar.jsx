import { Link } from 'react-router-dom'

function Navbar() {
  return (
    <nav className="navbar">
      <Link to="/" className="navbar-brand">
        <span className="icon">🎬</span>
        Movie<span className="accent">Meet</span>
      </Link>
      <div className="navbar-links">
        <Link to="/create">Create Night</Link>
        <Link to="/join">Join Night</Link>
      </div>
    </nav>
  )
}

export default Navbar
