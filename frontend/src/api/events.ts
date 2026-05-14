import client from './client'
import type { EventsData } from '../types'

export async function fetchEvents(daysAhead = 90): Promise<EventsData> {
  const { data } = await client.get<EventsData>('/events', { params: { days_ahead: daysAhead } })
  return data
}
