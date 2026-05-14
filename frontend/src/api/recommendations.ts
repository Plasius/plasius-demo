import client from './client'
import type { Recommendation } from '../types'

export async function fetchRecommendations(limit = 30, recommendation?: string): Promise<Recommendation[]> {
  const { data } = await client.get<Recommendation[]>('/recommendations', {
    params: { limit, ...(recommendation ? { recommendation } : {}) },
  })
  return data
}
