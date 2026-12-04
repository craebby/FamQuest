import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { CalendarWeek, WeekEvent } from '../api/calendar'
import i18n from '../i18n'
import { makeMe, makeMember, makeToday, mockApi, renderApp, setupDone } from '../test/utils'

beforeEach(async () => {
  await i18n.changeLanguage('de')
  // Samstagmorgen, 3. Oktober: Die Termine des Tages liegen noch vor uns. Ohne feste Uhr hinge
  // es vom echten Datum ab, ob sie als vergangen (kleiner, ohne Symbol) erscheinen.
  vi.useFakeTimers({ toFake: ['Date'], now: new Date('2026-10-03T06:00:00Z') })
})

afterEach(() => {
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

const LENA = makeMember()
const PAPA = makeMember({ id: 2, name: 'Papa', role: 'parent', color: 'blue' })

function makeEvent(overrides: Partial<WeekEvent> = {}): WeekEvent {
  return {
    key: '1',
    title: 'Schwimmen',
    all_day: false,
    // 15:00 bis 16:00 in Berlin.
    start: '2026-10-03T13:00:00Z',
    end: '2026-10-03T14:00:00Z',
    location: null,
    description: null,
    calendars: ['Lena'],
    member_ids: [1],
    family: false,
    recurring: false,
    editable: false,
    person_choices: [],
    icon: null,
    continues_before: false,
    continues_after: false,
    ...overrides,
  }
}

function makeWeek(saturday: WeekEvent[], overrides: Partial<CalendarWeek> = {}): CalendarWeek {
  const dates = ['09-28', '09-29', '09-30', '10-01', '10-02', '10-03', '10-04']
  return {
    start: '2026-09-28',
    today: '2026-10-03',
    timezone: 'Europe/Berlin',
    family_color: 'pink',
    problem: false,
    writable_calendars: [],
    days: dates.map((date) => ({
      date: `2026-${date}`,
      holidays: [],
      events: date === '10-03' ? saturday : [],
    })),
    ...overrides,
  }
}

function mockCalendar(week: CalendarWeek | null, enabled = true, language = 'de') {
  return mockApi({
    'GET /api/setup/status': setupDone,
    'GET /api/auth/me': Response.json(
      makeMe({ family: { ...makeMe().family, default_language: language } }),
    ),
    'GET /api/today': Response.json(makeToday()),
    'GET /api/members': Response.json([LENA, PAPA]),
    'GET /api/calendar/status': Response.json({ enabled }),
    ...(week ? { 'GET /api/calendar/week': Response.json(week) } : {}),
  })
}

async function saturday() {
  return within(await screen.findByRole('region', { name: 'Samstag, 3. Oktober' }))
}

describe('Kalender (Woche)', () => {
  it('erscheint in der Navigation, sobald ein Kalender ausgewählt ist', async () => {
    mockCalendar(makeWeek([]))
    renderApp('/')

    expect(await screen.findByRole('link', { name: 'Kalender' })).toHaveAttribute(
      'href',
      '/calendar',
    )
  })

  it('fehlt in der Navigation ohne ausgewählten Kalender', async () => {
    mockCalendar(null, false)
    renderApp('/calendar')

    expect(await screen.findByText('Noch kein Kalender ausgewählt')).toBeVisible()
    expect(screen.queryByRole('link', { name: 'Kalender' })).toBeNull()
  })

  it('zeigt die Woche mit Terminen in Personenfarben', async () => {
    mockCalendar(
      makeWeek([
        makeEvent({
          key: 'a',
          title: 'Ausflug',
          all_day: true,
          start: '2026-10-03',
          end: '2026-10-04',
          member_ids: [],
          family: true,
        }),
        makeEvent({ key: 'b' }),
        makeEvent({ key: 'c', title: null, member_ids: [1, 2] }),
      ]),
    )
    renderApp('/calendar')

    expect(
      await screen.findByRole('heading', { level: 1, name: /28\. September\s*–\s*4\. Oktober/ }),
    ).toBeVisible()
    const day = await saturday()
    expect(day.getByText('Heute')).toBeVisible()
    const [trip, swimming, untitled] = day.getAllByTestId('calendar-event')
    expect(trip).toHaveTextContent('Ausflug')
    expect(trip).toHaveTextContent('Für Familie')
    expect(swimming).toHaveTextContent(/15:00\s*–\s*16:00/)
    expect(swimming).toHaveTextContent('Für Lena')
    // Ohne Titel ein Platzhalter; mehrere Personen an einem Termin.
    expect(untitled).toHaveTextContent('Termin')
    expect(untitled).toHaveTextContent('Für Lena, Papa')

    const sunday = within(screen.getByRole('region', { name: 'Sonntag, 4. Oktober' }))
    expect(sunday.getByText('Keine Termine')).toBeVisible()
  })

  it('zeigt das Symbol eines Termins vor dem Titel', async () => {
    mockCalendar(
      makeWeek([
        makeEvent({ key: 'a', title: 'Judo', icon: 'fluent-emoji-flat:martial-arts-uniform' }),
        makeEvent({ key: 'b', title: 'Elternabend' }),
      ]),
    )
    renderApp('/calendar')

    const [judo, meeting] = (await saturday()).getAllByTestId('calendar-event')
    expect(judo.querySelectorAll('svg')).toHaveLength(1)
    expect(meeting.querySelectorAll('svg')).toHaveLength(0)
  })

  it('zeigt mehrtägige Termine mit Beginn bzw. Ende', async () => {
    mockCalendar(
      makeWeek([
        makeEvent({ key: 'a', title: 'Nachtschicht', continues_after: true }),
        makeEvent({ key: 'b', title: 'Seit gestern', continues_before: true }),
      ]),
    )
    renderApp('/calendar')

    const [night, since] = (await saturday()).getAllByTestId('calendar-event')
    expect(night).toHaveTextContent('ab 15:00')
    expect(since).toHaveTextContent('bis 16:00')
  })

  it('filtert per Tipp auf einen Avatar, Familientermine bleiben sichtbar', async () => {
    const user = userEvent.setup()
    mockCalendar(
      makeWeek([
        makeEvent({ key: 'a', title: 'Ausflug', member_ids: [], family: true }),
        makeEvent({ key: 'b', title: 'Schwimmen', member_ids: [1] }),
        makeEvent({ key: 'c', title: 'Zahnarzt', member_ids: [2] }),
      ]),
    )
    renderApp('/calendar')
    const day = await saturday()
    expect(day.getAllByTestId('calendar-event')).toHaveLength(3)

    const filter = within(screen.getByRole('group', { name: 'Termine nach Person filtern' }))
    await user.click(filter.getByRole('button', { name: 'Lena' }))
    expect(day.getAllByTestId('calendar-event').map((e) => e.textContent)).toEqual([
      expect.stringContaining('Ausflug'),
      expect.stringContaining('Schwimmen'),
    ])

    await user.click(filter.getByRole('button', { name: 'Familie' }))
    expect(day.getAllByTestId('calendar-event')).toHaveLength(1)

    await user.click(filter.getByRole('button', { name: 'Familie' }))
    expect(day.getAllByTestId('calendar-event')).toHaveLength(3)
  })

  it('blättert zur nächsten Woche und zurück', async () => {
    const user = userEvent.setup()
    const calls = mockCalendar(makeWeek([]))
    renderApp('/calendar')
    await saturday()

    await user.click(screen.getByRole('button', { name: 'Nächste Woche' }))
    await user.click(await screen.findByRole('button', { name: 'Diese Woche' }))

    expect(calls.filter((call) => call.key === 'GET /api/calendar/week')).toHaveLength(3)
  })

  it('weist auf Probleme bei der Aktualisierung hin', async () => {
    mockCalendar(makeWeek([], { problem: true }))
    renderApp('/calendar')

    expect(await screen.findByText(/wird gerade nicht aktualisiert/)).toBeVisible()
  })

  it('funktioniert auf Englisch', async () => {
    await i18n.changeLanguage('en')
    mockCalendar(makeWeek([makeEvent()]), true, 'en')
    renderApp('/calendar')

    const day = within(await screen.findByRole('region', { name: 'Saturday, October 3' }))
    expect(day.getByText('Today')).toBeVisible()
    expect(day.getByTestId('calendar-event')).toHaveTextContent('For Lena')
  })

  it('öffnet die Details eines Termins und schließt sie wieder', async () => {
    const user = userEvent.setup()
    mockCalendar(
      makeWeek([
        makeEvent({
          title: 'Zahnarzt',
          location: 'Hauptstr. 1',
          description: 'Karte mitbringen',
          member_ids: [1, 2],
          calendars: ['Lena', 'Stefan'],
        }),
      ]),
    )
    renderApp('/calendar')

    await user.click((await saturday()).getByRole('button', { name: /Zahnarzt/ }))

    const dialog = within(screen.getByRole('dialog', { name: 'Zahnarzt' }))
    expect(dialog.getByText(/Samstag, 3\. Oktober/)).toHaveTextContent(/15:00\s*–\s*16:00/)
    expect(dialog.getByText('Hauptstr. 1')).toBeVisible()
    expect(dialog.getByText('Karte mitbringen')).toBeVisible()
    expect(dialog.getByText('Papa')).toBeVisible()
    expect(dialog.getByText('Aus den Kalendern Lena, Stefan')).toBeVisible()

    await user.click(dialog.getByRole('button', { name: 'Schließen' }))
    expect(screen.queryByRole('dialog')).toBeNull()
  })

  it('zeigt ganztägige Termine in einer Zeile, „Ganztägig“ nur für Screenreader', async () => {
    mockCalendar(
      makeWeek([
        makeEvent({ title: 'Ausflug', all_day: true, start: '2026-10-03', end: '2026-10-05' }),
      ]),
    )
    renderApp('/calendar')

    const event = (await saturday()).getByTestId('calendar-event')
    expect(event).toHaveTextContent('Ganztägig: Ausflug')
    expect(within(event).getByText('Ganztägig:', { exact: false })).toHaveClass('sr-only')
  })

  it('zeigt Uhrzeiten ohne „Uhr“ und vergangene Termine von heute verkleinert', async () => {
    vi.useFakeTimers({ toFake: ['Date'], now: new Date('2026-10-03T15:00:00Z') })
    mockCalendar(
      makeWeek([
        makeEvent({ key: 'a', title: 'Frühstück', icon: 'fluent-emoji-flat:bread' }),
        makeEvent({
          key: 'b',
          title: 'Kino',
          start: '2026-10-03T16:00:00Z',
          end: '2026-10-03T18:00:00Z',
        }),
      ]),
    )
    renderApp('/calendar')

    const [breakfast, cinema] = (await saturday()).getAllByTestId('calendar-event')
    vi.useRealTimers()
    expect(cinema).toHaveTextContent('18:00–20:00')
    expect(cinema).not.toHaveTextContent('Uhr')
    // Vorbei: nur Uhrzeit und Titel, ohne Symbol und Avatar.
    expect(breakfast).toHaveClass('opacity-50')
    expect(breakfast.querySelectorAll('svg, img')).toHaveLength(0)
  })

  it('zeigt Feiertage und Ferien dezent über den Terminen', async () => {
    const week = makeWeek([])
    week.days[5]!.holidays = [
      { kind: 'public', name: 'Tag der Deutschen Einheit' },
      { kind: 'school', name: 'Herbstferien' },
    ]
    mockCalendar(week)
    renderApp('/calendar')

    const day = await saturday()
    const [holiday, school] = day.getAllByTestId('holiday')
    expect(holiday).toHaveTextContent('Feiertag: Tag der Deutschen Einheit')
    expect(school).toHaveTextContent('Ferien: Herbstferien')
    expect(day.queryByText('Keine Termine')).toBeNull()
  })
})

describe('Termine ändern', () => {
  const CALENDAR = { id: 7, name: 'Lena', member_id: 1, person_choices: [] }
  const editable = () => makeEvent({ key: '5', location: 'Halle', editable: true })

  function mockWrites(week: CalendarWeek, unlocked = false) {
    return mockApi({
      'GET /api/setup/status': setupDone,
      'GET /api/auth/me': Response.json(makeMe({ parent_unlocked: unlocked })),
      'GET /api/today': Response.json(makeToday()),
      'GET /api/members': Response.json([LENA, PAPA]),
      'GET /api/calendar/status': Response.json({ enabled: true }),
      'GET /api/calendar/week': Response.json(week),
      'POST /api/parent/unlock': Response.json(makeMe({ parent_unlocked: true })),
      'POST /api/calendar/events': () => new Response(null, { status: 204 }),
      'PUT /api/calendar/events/5': () => new Response(null, { status: 204 }),
      'DELETE /api/calendar/events/5': () => new Response(null, { status: 204 }),
    })
  }

  async function enterPin(user: ReturnType<typeof userEvent.setup>) {
    for (const digit of ['1', '2', '3', '4']) {
      await user.click(await screen.findByRole('button', { name: digit }))
    }
    await user.click(screen.getByRole('button', { name: 'Bestätigen' }))
  }

  async function openEvent(user: ReturnType<typeof userEvent.setup>) {
    const day = await saturday()
    await user.click(day.getByRole('button', { name: /Schwimmen/ }))
    return within(await screen.findByRole('dialog'))
  }

  it('zeigt ohne Schreibzugriff weder Plus noch Bearbeiten', async () => {
    const user = userEvent.setup()
    mockWrites(makeWeek([makeEvent()]))
    renderApp('/calendar')

    const dialog = await openEvent(user)

    expect(dialog.queryByRole('button', { name: 'Termin bearbeiten' })).toBeNull()
    expect(dialog.queryByRole('button', { name: 'Termin löschen' })).toBeNull()
    expect(screen.queryByRole('button', { name: 'Neuer Termin' })).toBeNull()
  })

  it('fragt vor dem Anlegen die PIN ab und legt den Termin an', async () => {
    const user = userEvent.setup()
    const calls = mockWrites(makeWeek([], { writable_calendars: [CALENDAR] }))
    renderApp('/calendar')

    await user.click(await screen.findByRole('button', { name: 'Neuer Termin' }))
    await enterPin(user)
    await user.type(await screen.findByLabelText('Titel'), 'Zahnarzt')
    await user.click(screen.getByRole('button', { name: 'Speichern' }))

    await vi.waitFor(() => {
      expect(calls.find((call) => call.key === 'POST /api/calendar/events')?.body).toEqual({
        calendar_id: 7,
        title: 'Zahnarzt',
        location: null,
        description: null,
        all_day: false,
        start_date: '2026-10-03',
        end_date: '2026-10-03',
        start_time: '09:00',
        end_time: '10:00',
      })
    })
    expect(calls.some((call) => call.key === 'POST /api/parent/unlock')).toBe(true)
  })

  it('fragt in Kalendern mit Farben nach der Person', async () => {
    const user = userEvent.setup()
    const source = { id: 8, name: 'Quelle', member_id: null, person_choices: [null, 1, 2] }
    const calls = mockWrites(makeWeek([], { writable_calendars: [source] }), true)
    renderApp('/calendar')

    await user.click(await screen.findByRole('button', { name: 'Neuer Termin' }))
    await user.type(await screen.findByLabelText('Titel'), 'Zahnarzt')
    expect(screen.getByRole('radio', { name: 'Familie' })).toBeChecked()
    await user.click(screen.getByRole('radio', { name: 'Papa' }))
    await user.click(screen.getByRole('button', { name: 'Speichern' }))

    await vi.waitFor(() => {
      expect(calls.find((call) => call.key === 'POST /api/calendar/events')?.body).toMatchObject({
        calendar_id: 8,
        member_id: 2,
      })
    })
  })

  it('ändert die Person eines Termins', async () => {
    const user = userEvent.setup()
    const event = makeEvent({ key: '5', editable: true, person_choices: [null, 1, 2] })
    const calls = mockWrites(makeWeek([event]), true)
    renderApp('/calendar')

    const dialog = await openEvent(user)
    await user.click(dialog.getByRole('button', { name: 'Termin bearbeiten' }))
    expect(await screen.findByRole('radio', { name: 'Lena' })).toBeChecked()
    await user.click(screen.getByRole('radio', { name: 'Familie' }))
    await user.click(screen.getByRole('button', { name: 'Speichern' }))

    await vi.waitFor(() => {
      expect(calls.find((call) => call.key === 'PUT /api/calendar/events/5')?.body).toMatchObject({
        member_id: null,
      })
    })
  })

  it('fragt nicht erneut, wenn der Elternbereich schon entsperrt ist', async () => {
    const user = userEvent.setup()
    mockWrites(makeWeek([], { writable_calendars: [CALENDAR] }), true)
    renderApp('/calendar')

    await user.click(await screen.findByRole('button', { name: 'Neuer Termin' }))

    expect(await screen.findByLabelText('Titel')).toBeVisible()
  })

  it('sperrt Speichern, wenn das Ende vor dem Beginn liegt', async () => {
    const user = userEvent.setup()
    mockWrites(makeWeek([], { writable_calendars: [CALENDAR] }), true)
    renderApp('/calendar')

    await user.click(await screen.findByRole('button', { name: 'Neuer Termin' }))
    const end = await screen.findByLabelText('Bis')
    await user.clear(end)
    await user.type(end, '08:00')

    expect(await screen.findByText('Das Ende liegt vor dem Beginn')).toBeVisible()
    expect(screen.getByRole('button', { name: 'Speichern' })).toBeDisabled()
  })

  it('füllt beim Bearbeiten die Ortszeit der Familie ein', async () => {
    const user = userEvent.setup()
    const calls = mockWrites(makeWeek([editable()]), true)
    renderApp('/calendar')

    const dialog = await openEvent(user)
    await user.click(dialog.getByRole('button', { name: 'Termin bearbeiten' }))
    const title = await screen.findByLabelText('Titel')
    await user.clear(title)
    await user.type(title, 'Schwimmkurs')
    await user.click(screen.getByRole('button', { name: 'Speichern' }))

    await vi.waitFor(() => {
      expect(calls.find((call) => call.key === 'PUT /api/calendar/events/5')?.body).toEqual({
        title: 'Schwimmkurs',
        location: 'Halle',
        description: null,
        all_day: false,
        start_date: '2026-10-03',
        end_date: '2026-10-03',
        start_time: '15:00',
        end_time: '16:00',
      })
    })
  })

  it('löscht erst nach PIN und Rückfrage', async () => {
    const user = userEvent.setup()
    const calls = mockWrites(makeWeek([editable()]))
    renderApp('/calendar')

    const dialog = await openEvent(user)
    await user.click(dialog.getByRole('button', { name: 'Termin löschen' }))
    await enterPin(user)

    expect(await screen.findByText(/wirklich löschen/)).toBeVisible()
    expect(calls.some((call) => call.key === 'DELETE /api/calendar/events/5')).toBe(false)

    await user.click(screen.getByRole('button', { name: 'Termin löschen' }))

    await vi.waitFor(() => {
      expect(calls.some((call) => call.key === 'DELETE /api/calendar/events/5')).toBe(true)
    })
  })

  it('sagt bei Serien, dass nur dieser eine Termin gelöscht wird', async () => {
    const user = userEvent.setup()
    mockWrites(makeWeek([{ ...editable(), recurring: true }]), true)
    renderApp('/calendar')

    const dialog = await openEvent(user)
    await user.click(dialog.getByRole('button', { name: 'Termin löschen' }))

    expect(await screen.findByText(/die übrige Serie bleibt/)).toBeVisible()
  })
})

describe('Kalender drucken', () => {
  function mockPrinting(printerUrl: string | null) {
    return mockApi({
      'GET /api/setup/status': setupDone,
      'GET /api/auth/me': Response.json(makeMe()),
      'GET /api/today': Response.json(makeToday()),
      'GET /api/members': Response.json([LENA, PAPA]),
      'GET /api/calendar/status': Response.json({ enabled: true }),
      'GET /api/calendar/week': Response.json(makeWeek([])),
      'GET /api/integrations/printer': Response.json({ url: printerUrl, width: 32, apps: [] }),
      'POST /api/calendar/print': Response.json({ events: 4 }),
    })
  }

  it('schickt die gezeigte Woche an den Bon-Drucker', async () => {
    const user = userEvent.setup()
    const calls = mockPrinting('http://drucker.example/print')
    renderApp('/calendar')

    await user.click(await screen.findByRole('button', { name: 'Nächste Woche' }))
    await user.click(await screen.findByRole('button', { name: 'Woche drucken' }))

    expect(await screen.findByText('Woche mit 4 Terminen geschickt.')).toBeVisible()
    expect(calls.find((call) => call.key === 'POST /api/calendar/print')?.body).toEqual({
      offset: 1,
      lang: 'de',
    })
  })

  it('hat ohne Bon-Drucker keinen Druck-Knopf', async () => {
    mockPrinting(null)
    renderApp('/calendar')
    await screen.findByRole('button', { name: 'Nächste Woche' })
    expect(screen.queryByRole('button', { name: 'Woche drucken' })).toBeNull()
  })
})
