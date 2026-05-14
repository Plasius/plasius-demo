import client from './client'
import type { Alert } from '../types'

export async function fetchAlerts(): Promise<Alert[]> {
  const { data } = await client.get<Alert[]>('/alerts')
  return data
}

export async function dismissAlert(id: number): Promise<void> {
  await client.post(`/alerts/${id}/dismiss`)
}
