import client from './client'
import type { AIAnalysis } from '../types'

/** Load persisted analysis from DB (may 404 if none exists yet). */
export async function fetchAnalysis(ticker: string): Promise<AIAnalysis | null> {
  try {
    const { data } = await client.get<AIAnalysis>(`/analysis/${ticker}`)
    return data
  } catch {
    return null
  }
}

/** Trigger a fresh Gemini analysis. Rate-limited to 1/24h per ticker. */
export async function runAnalysis(ticker: string): Promise<AIAnalysis> {
  const { data } = await client.post<AIAnalysis>(`/analysis/${ticker}`)
  return data
}
