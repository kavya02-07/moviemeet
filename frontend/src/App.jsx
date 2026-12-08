import { Routes, Route } from 'react-router-dom'
import Dashboard from './pages/Dashboard'
import CreateRoom from './pages/CreateRoom'
import JoinRoom from './pages/JoinRoom'
import MovieRoom from './pages/MovieRoom'
import Preferences from './pages/Preferences'
import Recommendations from './pages/Recommendations'
import Results from './pages/Results'
import Navbar from './components/Navbar'

function App() {
  return (
    <div className="app">
      <Navbar />
      <main className="main-content">
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/create" element={<CreateRoom />} />
          <Route path="/join" element={<JoinRoom />} />
          <Route path="/room/:roomCode" element={<MovieRoom />} />
          <Route path="/room/:roomCode/preferences/:participantId" element={<Preferences />} />
          <Route path="/room/:roomCode/recommendations" element={<Recommendations />} />
          <Route path="/room/:roomCode/results" element={<Results />} />
        </Routes>
      </main>
    </div>
  )
}

export default App
