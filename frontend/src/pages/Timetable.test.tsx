import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { Timetable } from '../api/timetable'
import i18n from '../i18n'
import { makeMe, makeMember, makeToday, mockApi, renderApp, setupDone } from '../test/utils'

const lena = makeMember({ id: 1, name: 'Lena', color: 'purple' })
const tom = makeMember({ id: 2, name: 'Tom', color: 'blue' })

function plan(memberId: number, start = '2026-10-05'): Timetable {
  const day = (date: string, lessons: Timetable['days'][number]['lessons']) => ({ date, lessons })
  return {
    member_id: memberId,
    start,
    today: '2026-10-06',
    timezone: 'Europe/Berlin',
    days: [
      day('2026-10-05', [
        {
          key: '1',
          title: 'Mathe',
          location: 'Raum 12',
          all_day: false,
          start: '2026-10-05T06:00:00Z',
          end: '2026-10-05T06:45:00Z',
          icon: 'fluent-emoji-flat:abacus',
        },
      ]),
      day('2026-10-06', [
        {
          key: '2',
          title: 'Sport',
          location: null,
          all_day: false,
          start: '2026-10-06T08:00:00Z',
          end: '2026-10-06T09:30:00Z',
          icon: null,
        },
      ]),
      day('2026-10-07', []),
      day('2026-10-08', []),
      day('2026-10-09', []),
      day('2026-10-10', []),
      day('2026-10-11', []),
    ],
  }
}

function routes(ids: number[], extra: Parameters<typeof mockApi>[0] = {}) {
  return {
    'GET /api/setup/status': setupDone,
    'GET /api/auth/me': Response.json(makeMe()),
    'GET /api/members': Response.json([lena, tom]),
    'GET /api/today': Response.json(makeToday()),
    'GET /api/calendar/status': Response.json({ enabled: true, timetable_member_ids: ids }),
    ...extra,
  }
}

beforeEach(async () => {
  await i18n.changeLanguage('de')
  vi.useFakeTimers({ shouldAdvanceTime: true })
  // Dienstag, 6.10.2026, 10:15 in Berlin: Sport läuft gerade.
  vi.setSystemTime(new Date('2026-10-06T08:15:00Z'))
})

afterEach(() => {
  vi.useRealTimers()
})

describe('Stundenplan', () => {
  it('hat einen Rucksack in der Navigation und zeigt die Woche des einzigen Kindes', async () => {
    const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime })
    mockApi(
      routes([1], {
        'GET /api/timetable/1': Response.json(plan(1)),
      }),
    )
    renderApp('/')

    const nav = await screen.findByRole('navigation', { name: 'Hauptnavigation' })
    await user.click(await within(nav).findByRole('link', { name: 'Stundenplan' }))

    expect(await screen.findByRole('heading', { name: 'Stundenplan von Lena' })).toBeVisible()
    const lessons = await screen.findAllByTestId('lesson')
    expect(lessons).toHaveLength(2)
    expect(within(lessons[0]).getByText('Mathe')).toBeVisible()
    expect(within(lessons[0]).getByText('08:00–08:45')).toBeVisible()
    expect(within(lessons[0]).getByText('Raum 12')).toBeVisible()
    // Die laufende Stunde ist markiert, heute hervorgehoben, das Wochenende fehlt.
    expect(lessons[1]).toHaveAttribute('aria-current', 'true')
    expect(within(lessons[1]).getByText('Jetzt')).toBeVisible()
    expect(screen.getAllByRole('listitem', { current: 'date' })).toHaveLength(1)
    expect(screen.queryByRole('listitem', { name: /Samstag/ })).toBeNull()

    await user.click(screen.getByRole('button', { name: 'Nächste Woche' }))
    const urls = vi.mocked(fetch).mock.calls.map(([input]) => String(input))
    expect(urls.some((url) => url.includes('/api/timetable/1?offset=1'))).toBe(true)
  })

  it('lässt bei mehreren Kindern erst das Kind wählen', async () => {
    const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime })
    mockApi(routes([1, 2], { 'GET /api/timetable/2': Response.json(plan(2)) }))
    renderApp('/timetable')

    await user.click(await screen.findByRole('link', { name: 'Stundenplan von Tom' }))

    expect(await screen.findByRole('heading', { name: 'Stundenplan von Tom' })).toBeVisible()
    expect(screen.getByRole('link', { name: 'Zurück zur Auswahl' })).toBeVisible()
  })

  it('fehlt in der Navigation ohne Stundenplan', async () => {
    mockApi(routes([]))
    renderApp('/')

    const nav = await screen.findByRole('navigation', { name: 'Hauptnavigation' })
    expect(await within(nav).findByRole('link', { name: 'Kalender' })).toBeVisible()
    expect(within(nav).queryByRole('link', { name: 'Stundenplan' })).toBeNull()
  })
})
