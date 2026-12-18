import { keepPreviousData, useQuery } from '@tanstack/react-query'

import { apiGet } from './client'

export interface Lesson {
  key: string
  title: string | null
  location: string | null
  all_day: boolean
  /** Ganztägig: `YYYY-MM-DD` (Ende exklusiv); sonst ISO-Zeitpunkt. */
  start: string
  end: string
  /** Symbol zum Fach (Symbole für Termine), sonst `null`. */
  icon: string | null
}

export interface TimetableDay {
  date: string
  lessons: Lesson[]
}

export interface Timetable {
  member_id: number
  start: string
  today: string
  timezone: string
  /** Montag bis Sonntag. */
  days: TimetableDay[]
}

export const TIMETABLE_KEY = ['timetable'] as const

/** Stundenplan eines Kindes für eine Woche; `offset` 0 = aktuelle Woche. */
export function useTimetable(memberId: number, offset: number) {
  return useQuery({
    queryKey: [...TIMETABLE_KEY, memberId, offset],
    queryFn: () => apiGet<Timetable>(`/timetable/${memberId}?offset=${offset}`),
    refetchInterval: 60 * 1000,
    placeholderData: keepPreviousData,
  })
}
