import client from './client'
import type { ChartData } from '../types'

export async function fetchChart(ticker: string, resolution = 'D'): Promise<ChartData> {
  const { data } = await client.get<ChartData>(`/stocks/${ticker}/chart`, { params: { resolution } })
  return data
}

export async function fetchFundamentals(ticker: string) {
  const { data } = await client.get(`/stocks/${ticker}/fundamentals`)
  return data
}

export async function addToWatchlist(ticker: string) {
  const { data } = await client.post('/watchlist', { ticker })
  return data
}

export async function removeFromWatchlist(ticker: string) {
  const { data } = await client.delete(`/watchlist/${ticker}`)
  return data
}

export async function fetchWatchlist() {
  const { data } = await client.get('/watchlist')
  return data
}
