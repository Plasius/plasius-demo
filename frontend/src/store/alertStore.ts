import { create } from 'zustand'
import type { Alert } from '../types'

interface AlertStore {
  alerts: Alert[]
  setAlerts: (alerts: Alert[]) => void
  addAlert: (alert: Alert) => void
  dismissAlert: (id: number) => void
  pruneExpired: () => void
}

export const useAlertStore = create<AlertStore>((set) => ({
  alerts: [],
  setAlerts: (alerts) => set({ alerts }),
  addAlert: (alert) =>
    set((state) => {
      if (state.alerts.find((a) => a.id === alert.id)) return state
      return { alerts: [alert, ...state.alerts] }
    }),
  dismissAlert: (id) =>
    set((state) => ({ alerts: state.alerts.filter((a) => a.id !== id) })),
  pruneExpired: () =>
    set((state) => ({
      alerts: state.alerts.filter((a) => new Date(a.expires_at) > new Date()),
    })),
}))
