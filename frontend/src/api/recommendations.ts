import client from './client'
import type { Recommendation } from '../types'

export async function fetchRecommendations(limit = 30): Promise<Recommendation[]> {
  const { data } = await client.get<Recommendation[]>('/recommendations', { params: { limit } })
  return data
}
