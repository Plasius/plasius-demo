import client from './client'
import type { NewsItem } from '../types'

export async function fetchNews(ticker?: string, limit = 20): Promise<NewsItem[]> {
  const { data } = await client.get<NewsItem[]>('/news', { params: { ticker, limit } })
  return data
}
