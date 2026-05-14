import { formatDistanceToNow } from 'date-fns'
import { ExternalLink } from 'lucide-react'
import type { NewsItem } from '../types'

interface Props {
  items: NewsItem[]
}

export default function NewsFeed({ items }: Props) {
  if (items.length === 0) {
    return <p className="text-sm text-slate-500 py-4 text-center">No recent news.</p>
  }

  return (
    <ul className="divide-y divide-slate-800">
      {items.map((item) => (
        <li key={item.id} className="py-3">
          <div className="flex items-start justify-between gap-2">
            <div className="flex-1 min-w-0">
              <a
                href={item.url}
                target="_blank"
                rel="noopener noreferrer"
                className="text-sm font-medium text-slate-200 hover:text-white line-clamp-2 transition-colors"
              >
                {item.headline}
              </a>
              <div className="mt-1 flex items-center gap-2 text-xs text-slate-500">
                <span className="font-semibold text-slate-400">{item.ticker}</span>
                <span>·</span>
                <span>{item.source}</span>
                <span>·</span>
                <span>{formatDistanceToNow(new Date(item.published_at), { addSuffix: true })}</span>
              </div>
            </div>
            <div className="flex flex-col items-end gap-1 flex-shrink-0">
              <SentimentBadge score={item.sentiment_score} />
              {item.url && (
                <a href={item.url} target="_blank" rel="noopener noreferrer" className="text-slate-600 hover:text-slate-400">
                  <ExternalLink size={12} />
                </a>
              )}
            </div>
          </div>
        </li>
      ))}
    </ul>
  )
}

function SentimentBadge({ score }: { score: number }) {
  if (score > 0.15) return <span className="rounded px-1.5 py-0.5 text-xs bg-emerald-400/10 text-emerald-400">+</span>
  if (score < -0.15) return <span className="rounded px-1.5 py-0.5 text-xs bg-red-400/10 text-red-400">−</span>
  return <span className="rounded px-1.5 py-0.5 text-xs bg-slate-700 text-slate-400">~</span>
}
