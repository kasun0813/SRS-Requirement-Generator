// The review score as a ring that fills when the page opens
export default function ScoreRing({ score }: { score: number }) {
  return (
    <div className="relative size-20 shrink-0">
      <svg
        viewBox="0 0 80 80"
        fill="none"
        strokeWidth={6}
        aria-hidden="true"
        className="-rotate-90"
      >
        <circle cx="40" cy="40" r="35" className="stroke-badge" />
        <circle
          cx="40"
          cy="40"
          r="35"
          pathLength={10}
          strokeDasharray={`${score} 10`}
          className="ring-fill stroke-brand-text"
        />
      </svg>
      <p className="absolute inset-0 flex items-center justify-center text-xs text-muted">
        <span className="font-heading text-2xl font-semibold text-ink">{score}</span>/10
      </p>
    </div>
  );
}
