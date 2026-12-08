const API_BASE = '/api';

async function request(url, options = {}) {
  const response = await fetch(`${API_BASE}${url}`, {
    headers: { 'Content-Type': 'application/json', ...options.headers },
    ...options,
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Request failed' }));
    throw new Error(error.detail || `HTTP ${response.status}`);
  }

  return response.json();
}

// Movies
export const getMovies = () => request('/movies');
export const getMovie = (id) => request(`/movies/${id}`);

// Movie Nights
export const createMovieNight = (name, creatorName) =>
  request('/movie-nights', {
    method: 'POST',
    body: JSON.stringify({ name, creator_name: creatorName }),
  });

export const getMovieNight = (roomCode) => request(`/movie-nights/${roomCode}`);

export const updateRoomStatus = (roomCode, status) =>
  request(`/movie-nights/${roomCode}/status?status=${status}`, { method: 'PATCH' });

// Participants
export const joinMovieNight = (roomCode, displayName) =>
  request('/movie-nights/join', {
    method: 'POST',
    body: JSON.stringify({ room_code: roomCode, display_name: displayName }),
  });

export const getParticipants = (roomCode) => request(`/movie-nights/${roomCode}/participants`);

// Preferences
export const submitPreferences = (participantId, preferences) =>
  request(`/participants/${participantId}/preferences`, {
    method: 'POST',
    body: JSON.stringify(preferences),
  });

export const getPreferences = (participantId) =>
  request(`/participants/${participantId}/preferences`);

// Recommendations
export const generateRecommendations = (roomCode) =>
  request(`/movie-nights/${roomCode}/recommendations`, { method: 'POST' });

// Voting
export const castVote = (roomCode, participantId, movieId) =>
  request(`/movie-nights/${roomCode}/vote`, {
    method: 'POST',
    body: JSON.stringify({ participant_id: participantId, movie_id: movieId }),
  });

export const getVotingResults = (roomCode) => request(`/movie-nights/${roomCode}/votes`);

// Finalize
export const finalizeMovieNight = (roomCode) =>
  request(`/movie-nights/${roomCode}/finalize`, { method: 'POST' });
