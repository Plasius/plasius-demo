export interface Recommendation {
  ticker: string
  name: string
  sector: string
  industry: string
  in_watchlist: boolean
  current_price: number
  composite_score: number
  trend_score: number
  valuation_score: number
  news_score: number
  filing_score: number
  recommendation: 'strong_buy' | 'buy' | 'watch' | 'not_recommended'
  is_overvalued: boolean
  has_upcoming_earnings: boolean
  earnings_date: string | null
  earnings_time: string | null
  pe_ttm: number
  ps_ttm: number
  eps_ttm: number
  market_cap: number
  sma50: number
  sma200: number
  golden_cross: boolean
  golden_cross_days: number
  is_trending_up: boolean
  computed_at: string
}

export interface OHLCVBar {
  bar_date: string
  open: number
  high: number
  low: number
  close: number
  volume: number
}

export interface SMAPoint {
  date: string
  value: number
}

export interface ChartData {
  ticker: string
  ohlcv: OHLCVBar[]
  sma50: SMAPoint[]
  sma200: SMAPoint[]
}

export interface NewsItem {
  id: number
  ticker: string
  headline: string
  summary: string
  url: string
  source: string
  sentiment_score: number
  relevance_score: number
  published_at: string
}

export interface Alert {
  id: number
  ticker: string | null
  alert_type: 'earnings' | 'fomc' | 'news'
  message: string
  created_at: string
  expires_at: string
  dismissed: boolean
}

export interface MacroEvent {
  id: number
  event_date: string
  event_type: 'fomc' | 'fomc_minutes' | 'cpi' | 'ppi' | 'nfp' | 'pce' | 'gdp' | 'retail_sales'
  title: string
  description: string
  impact: 'high' | 'medium'
}

export interface EventsData {
  events: MacroEvent[]
}

export interface Filing {
  id: number
  ticker: string
  accession_number: string
  form_type: string
  filed_date: string
  period_of_report: string
  summary: string | null
  key_risks: string | null
  revenue_trend: string | null
  guidance: string | null
  investment_relevance: string | null
}

export interface AIAnalysis {
  ticker: string
  bull_case: string
  bear_case: string
  thesis: string
  key_catalysts: string[]
  key_risks: string[]
  time_horizon: string
  confidence: 'low' | 'medium' | 'high'
  generated_at: string
}

export interface WSMessage {
  type: 'alert' | 'price_update' | 'score_update' | 'news_item' | 'subscribed'
  payload: Record<string, unknown>
}
