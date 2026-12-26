import { useQuery } from '@tanstack/react-query'

import { api, apiGet } from './client'
import { useParentMutation } from './mutations'

/** Eine Familie dieser Installation (nur für den Betreiber, MULTI_FAMILY). */
export interface ManagedFamily {
  id: number
  name: string
  /** Die erste Familie: die des Betreibers, lässt sich nicht sperren. */
  first: boolean
  suspended: boolean
  created_at: string
  /** Konten der Familie; 0 = noch nicht eingerichtet. */
  accounts: number
  /** Offener Einladungslink gültig bis; null = keiner oder abgelaufen. */
  invite_expires_at: string | null
}

export interface FamilyInvite {
  family: ManagedFamily
  /** `/setup?invite=…`; die eigene Adresse davor ergänzt `inviteUrl`. */
  invite_path: string
}

export const FAMILIES_KEY = ['families'] as const

export const inviteUrl = (invite: FamilyInvite) => `${window.location.origin}${invite.invite_path}`

export const useFamilies = (enabled: boolean) =>
  useQuery({
    queryKey: FAMILIES_KEY,
    queryFn: () => apiGet<ManagedFamily[]>('/families'),
    enabled,
  })

export const useCreateFamily = () =>
  useParentMutation(
    (name: string) => api<FamilyInvite>('POST', '/families', { name }),
    [FAMILIES_KEY],
  )

export const useRenewInvite = () =>
  useParentMutation(
    (id: number) => api<FamilyInvite>('POST', `/families/${id}/invite`),
    [FAMILIES_KEY],
  )

export const useSuspendFamily = () =>
  useParentMutation(
    ({ id, suspended }: { id: number; suspended: boolean }) =>
      api<ManagedFamily>('PUT', `/families/${id}/suspended`, { suspended }),
    [FAMILIES_KEY],
  )

/** Familie mit allen Daten endgültig löschen; zur Sicherheit mit ihrem Namen. */
export const useDeleteFamily = () =>
  useParentMutation(
    ({ id, name }: { id: number; name: string }) =>
      api<void>('DELETE', `/families/${id}`, { name }),
    [FAMILIES_KEY],
  )
