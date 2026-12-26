import { type QueryClient, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { ApiError, api, apiGet, setCsrfToken } from './client'
import { SHOPPING_ITEMS_KEY, SHOPPING_LIST_KEY } from './shopping'

export interface Me {
  user: { email: string; role: string; language: string | null }
  family: { name: string; default_language: string; timezone: string; pin_enabled: boolean }
  csrf_token: string
  parent_unlocked: boolean
  /** Betreiber einer Installation mit mehreren Familien (verwaltet die Familien). */
  operator?: boolean
}

export interface SetupData {
  language: string
  family_name: string
  email: string
  password: string
  pin: string
  timezone: string
}

/** Öffentliche Demo: Sprache der Beispielfamilie, Eltern-PIN, Minuten bis zum Zurücksetzen. */
export interface DemoInfo {
  language: string
  pin: string
  reset_minutes: number
}

export interface SetupStatus {
  setup_required: boolean
  demo: DemoInfo | null
}

/**
 * Einladungslink einer neuen Familie (mehrere Familien auf einer Installation):
 * `/setup?invite=…` richtet diese Familie ein statt der ersten.
 */
export function setupInvite(): string | null {
  return new URLSearchParams(window.location.search).get('invite')
}

export const ME_KEY = ['me'] as const
export const SETUP_STATUS_KEY = ['setup-status'] as const

export function useSetupStatus() {
  return useQuery({
    queryKey: SETUP_STATUS_KEY,
    queryFn: () => {
      const invite = setupInvite()
      return apiGet<SetupStatus>(
        invite ? `/setup/status?invite=${encodeURIComponent(invite)}` : '/setup/status',
      )
    },
    staleTime: Infinity,
  })
}

/** Demo-Angaben, sofern diese Installation die öffentliche Demo ist. */
export const useDemo = () => useSetupStatus().data?.demo ?? null

export function useMe() {
  return useQuery({
    queryKey: ME_KEY,
    queryFn: async () => {
      const me = await apiGet<Me>('/auth/me')
      setCsrfToken(me.csrf_token)
      return me
    },
    retry: (count, error) => !(error instanceof ApiError && error.status === 401) && count < 2,
  })
}

/** Mutation, deren Antwort der neue /auth/me-Stand ist. */
function useMeMutation<TVariables>(
  request: (variables: TVariables) => Promise<Me>,
  afterSuccess?: (queryClient: QueryClient) => void,
) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: request,
    onSuccess: (me) => {
      setCsrfToken(me.csrf_token)
      queryClient.setQueryData(ME_KEY, me)
      afterSuccess?.(queryClient)
    },
    onError: (error) => {
      // Abgemeldet oder Elternbereich wieder gesperrt: /auth/me neu laden.
      if (error instanceof ApiError && (error.status === 401 || error.code === 'parent.locked')) {
        void queryClient.invalidateQueries({ queryKey: ME_KEY })
      }
    },
  })
}

export const useSetup = () =>
  useMeMutation(
    (data: SetupData) => api<Me>('POST', '/setup', { ...data, invite: setupInvite() }),
    (queryClient) =>
      queryClient.setQueryData<SetupStatus>(SETUP_STATUS_KEY, (status) => ({
        demo: null,
        ...status,
        setup_required: false,
      })),
  )

export const useLogin = () =>
  useMeMutation((data: { email: string; password: string }) => api<Me>('POST', '/auth/login', data))

export const useDemoLogin = () => useMeMutation(() => api<Me>('POST', '/demo/login'))

export function useLogout() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => api<void>('POST', '/auth/logout'),
    onSuccess: () => {
      setCsrfToken(null)
      // Auch die Einkaufsliste, die für unterwegs auf dem Gerät gespeichert ist.
      for (const queryKey of [ME_KEY, SHOPPING_LIST_KEY, SHOPPING_ITEMS_KEY])
        queryClient.removeQueries({ queryKey })
    },
  })
}

export const useUnlockParent = () =>
  useMeMutation((pin: string) => api<Me>('POST', '/parent/unlock', { pin }))

export const useLockParent = () => useMeMutation(() => api<Me>('POST', '/parent/lock'))

export const useSetPin = () =>
  useMeMutation((pin: string) => api<Me>('PUT', '/parent/pin', { pin }))

export interface FamilySettings {
  name: string
  default_language: string
  timezone: string
}

/** Familienname, Sprache und Zeitzone; „heute“ und die Familienansicht laden danach neu. */
export const useUpdateFamily = () =>
  useMeMutation(
    (settings: FamilySettings) => api<Me>('PUT', '/parent/family', settings),
    (queryClient) => void queryClient.invalidateQueries({ queryKey: ['today'] }),
  )

export const useDisablePin = () => useMeMutation(() => api<Me>('DELETE', '/parent/pin'))

export const useResetPin = () =>
  useMeMutation((data: { password: string; pin: string }) =>
    api<Me>('POST', '/parent/pin/reset', data),
  )

/** Passwort des angemeldeten Kontos ändern; auf Wunsch andere Geräte abmelden. */
export const useChangePassword = () =>
  useMutation({
    mutationFn: (data: {
      current_password: string
      new_password: string
      logout_others: boolean
    }) => api<void>('PUT', '/parent/password', data),
  })
