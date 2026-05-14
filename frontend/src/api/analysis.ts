import client from './client'
import type { AIAnalysis } from '../types'

export async function runAnalysis(ticker: string): Promise<AIAnalysis> {
  const { data } = await client.post<AIAnalysis>(`/analysis/${ticker}`)
  return data
}
