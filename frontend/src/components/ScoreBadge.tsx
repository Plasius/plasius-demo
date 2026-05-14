interface Props {
  score: number
  recommendation: string
}

const REC_CONFIG: Record<string, { label: string; color: string; bg: string }> = {
  strong_buy: { label: 'Strong Buy', color: 'text-emerald-400', bg: 'bg-emerald-400/10 border-emerald-400/30' },
  buy: { label: 'Buy', color: 'text-sky-400', bg: 'bg-sky-400/10 border-sky-400/30' },
  watch: { label: 'Watch', color: 'text-amber-400', bg: 'bg-amber-400/10 border-amber-400/30' },
  not_recommended: { label: 'Skip', color: 'text-slate-400', bg: 'bg-slate-700/30 border-slate-600/30' },
}

export default function ScoreBadge({ score, recommendation }: Props) {
  const cfg = REC_CONFIG[recommendation] ?? REC_CONFIG.not_recommended
  const pct = Math.round(score * 100)

  return (
    <div className={`flex items-center gap-2 rounded-full border px-3 py-1 ${cfg.bg}`}>
      <span className={`text-xs font-bold tabular-nums ${cfg.color}`}>{pct}</span>
      <span className={`text-xs font-semibold ${cfg.color}`}>{cfg.label}</span>
    </div>
  )
}
