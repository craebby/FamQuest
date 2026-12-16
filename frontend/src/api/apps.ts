import { api, apiGet } from './client'
import { useParentMutation } from './mutations'
import { useQuery } from '@tanstack/react-query'

/** Symbole für eigene Apps (wie AppIcon in backend/app/api/apps.py). */
export const APP_ICON_NAMES = [
  'globe-with-meridians',
  'house',
  'desktop-computer',
  'bar-chart',
  'cook',
  'books',
  'clapper-board',
  'television',
  'musical-notes',
  'video-game',
  'puzzle-piece',
  'robot',
  'printer',
  'label',
  'receipt',
  'horse-face',
  'unicorn',
  'teddy-bear',
  'artist-palette',
  'camera',
  'memo',
  'sparkles',
] as const
export type AppIcon = (typeof APP_ICON_NAMES)[number]
export const MAX_APPS = 8

/** Eigene App: eine Webseite (Druckstation, Server-Übersicht …), am Display unter `/apps/1` … */
export interface App {
  name: string
  url: string
  icon: AppIcon
}

export const APPS_KEY = ['apps'] as const

export const useApps = () =>
  useQuery({
    queryKey: APPS_KEY,
    queryFn: () => apiGet<App[]>('/apps'),
    // Tragen die Eltern am Handy eine App ein, erscheint ihr Symbol auch am Display.
    refetchInterval: 10 * 60 * 1000,
  })

export const useSaveApps = () =>
  useParentMutation((apps: App[]) => api<App[]>('PUT', '/apps', { apps }), [APPS_KEY])
