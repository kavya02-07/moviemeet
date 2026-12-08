const POSTER_EMOJIS = ['🎬', '🎥', '🎞️', '🍿', '📽️', '🎭', '🌟', '✨'];

function MoviePoster({ title, posterUrl }) {
  if (posterUrl) {
    return <img src={posterUrl} alt={title} className="movie-poster" />;
  }

  // Generate a consistent emoji based on title
  const idx = title.split('').reduce((a, c) => a + c.charCodeAt(0), 0) % POSTER_EMOJIS.length;
  const gradients = [
    'linear-gradient(135deg, #e94560, #533483)',
    'linear-gradient(135deg, #533483, #0f3460)',
    'linear-gradient(135deg, #f0a500, #e94560)',
    'linear-gradient(135deg, #0f3460, #16213e)',
    'linear-gradient(135deg, #e94560, #0f3460)',
    'linear-gradient(135deg, #533483, #e94560)',
    'linear-gradient(135deg, #f0a500, #533483)',
    'linear-gradient(135deg, #16213e, #533483)',
  ];

  return (
    <div
      className="movie-poster"
      style={{ background: gradients[idx] }}
    >
      {POSTER_EMOJIS[idx]}
    </div>
  );
}

export default MoviePoster
