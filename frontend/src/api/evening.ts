import { useQuery } from '@tanstack/react-query'

import { api, apiGet } from './client'
import { useParentMutation } from './mutations'

/** Abendmodus: `active` gilt bis `until` (Sonnenuntergang bzw. Ende des Nachtfensters). */
export interface Evening {
  enabled: boolean
  active: boolean
  until: string
}

export const EVENING_KEY = ['evening'] as const

const MINUTE = 60 * 1000

export const useEvening = () =>
  useQuery({
    queryKey: EVENING_KEY,
    queryFn: () => apiGet<Evening>('/evening'),
    // Kurz nach dem Wechsel neu fragen, sonst alle 15 Minuten (Schalter im Elternbereich).
    refetchInterval: (query) => {
      const until = query.state.data ? Date.parse(query.state.data.until) : NaN
      if (Number.isNaN(until)) return 15 * MINUTE
      return Math.min(15 * MINUTE, Math.max(30 * 1000, until - Date.now() + 5000))
    },
  })

export const useSaveEvening = () =>
  useParentMutation(
    (enabled: boolean) => api<Evening>('PUT', '/evening', { enabled }),
    [EVENING_KEY],
  )
