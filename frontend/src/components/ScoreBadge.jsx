function ScoreBadge({ score, size = 48 }) {
  const level = score >= 70 ? 'high' : score >= 40 ? 'medium' : 'low'
  return (
    <div
      className={`score-badge score-${level}`}
      style={{ width: size, height: size, fontSize: size * 0.35 }}
      title={`Score: ${Math.round(score)}`}
    >
      {Math.round(score)}
    </div>
  )
}

export default ScoreBadge
