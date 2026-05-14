import client from './client'

export interface StatusData {
  stocks: number
  price_bars: number
  scored: number
  news_items: number
  earnings_events: number
  last_scored_at: string | null
  last_price_bar: string | null
  last_fundamentals_at: string | null
  last_news_at: string | null
}

export async function fetchStatus(): Promise<StatusData> {
  const { data } = await client.get<StatusData>('/status')
  return data
}
