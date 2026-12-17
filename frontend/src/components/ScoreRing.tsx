import { scoreTone } from "../util";

export function ScoreRing({ score, size = 140 }: { score: number; size?: number }) {
  const r = 54, c = 2 * Math.PI * r;
  const pct = Math.max(0, Math.min(100, score));
  return (
    <div className={`ring ${scoreTone(score)}`} style={{ width: size, height: size }}
         role="img" aria-label={`Match score ${score} out of 100`}>
      <svg viewBox="0 0 120 120" width={size} height={size}>
        <circle cx="60" cy="60" r={r} className="ring-bg" />
        <circle cx="60" cy="60" r={r} className="ring-fg" strokeDasharray={`${(pct / 100) * c} ${c}`}
                transform="rotate(-90 60 60)" />
      </svg>
      <div className="ring-label"><strong>{score}</strong><span>out of 100</span></div>
    </div>
  );
}
