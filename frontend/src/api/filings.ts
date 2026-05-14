import client from './client'
import type { Filing } from '../types'

export async function fetchFilings(ticker: string): Promise<Filing[]> {
  const { data } = await client.get<Filing[]>(`/filings/${ticker}`)
  return data
}
