import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { Calendar, CalendarSettings } from '../../api/calendar'
import i18n from '../../i18n'
import { makeMe, makeMember, makeToday, mockApi, renderApp, setupDone } from '../../test/utils'

beforeEach(async () => {
  await i18n.changeLanguage('de')
})

afterEach(() => {
  vi.unstubAllGlobals()
})

const NO_HOLIDAYS = { region: null, public: false, school: false }

const REDIRECT_URI = 'https://familie.example.com/api/calendar/google/callback'

function mockParents(settings: CalendarSettings, extra: Parameters<typeof mockApi>[0] = {}) {
  return mockApi({
    'GET /api/setup/status': setupDone,
    'GET /api/auth/me': Response.json(makeMe({ parent_unlocked: true })),
    'GET /api/members': Response.json([]),
    'GET /api/tasks': Response.json([]),
    'GET /api/rewards': Response.json([]),
    'GET /api/approvals': Response.json([]),
    'GET /api/today': Response.json(makeToday()),
    'GET /api/calendar/settings': Response.json(settings),
    ...extra,
  })
}

async function calendarSection() {
  return within((await screen.findByRole('heading', { name: 'Kalender', level: 2 })).parentElement!)
}

describe('Kalender im Elternbereich', () => {
  it('erklärt die fehlende Einrichtung und zeigt die Weiterleitungs-URI', async () => {
    mockParents({
      configured: false,
      redirect_uri: REDIRECT_URI,
      feeds_configured: true,
      family_color: 'pink',
      holidays: NO_HOLIDAYS,
      connections: [],
    })
    renderApp('/parents/connections')

    const section = await calendarSection()
    expect(await section.findByText(/noch nicht eingerichtet/)).toBeVisible()
    expect(section.getByText(REDIRECT_URI)).toBeVisible()
    expect(section.queryByRole('button', { name: /verbinden/ })).toBeNull()
  })

  it('startet die Anmeldung bei Google', async () => {
    const user = userEvent.setup()
    const assign = vi.fn()
    vi.stubGlobal('location', { ...window.location, assign })
    const calls = mockParents(
      {
        configured: true,
        redirect_uri: REDIRECT_URI,
        feeds_configured: true,
        family_color: 'pink',
        holidays: NO_HOLIDAYS,
        connections: [],
      },
      {
        'POST /api/calendar/google/connect': Response.json({
          url: 'https://accounts.google.com/o/oauth2/v2/auth?state=abc',
        }),
      },
    )
    renderApp('/parents/connections')

    const section = await calendarSection()
    await user.click(await section.findByRole('button', { name: 'Google-Konto verbinden' }))

    expect(calls.some((call) => call.key === 'POST /api/calendar/google/connect')).toBe(true)
    expect(assign).toHaveBeenCalledWith('https://accounts.google.com/o/oauth2/v2/auth?state=abc')
  })

  it('zeigt Verbindungen, markiert abgelaufene und trennt nach Rückfrage', async () => {
    const user = userEvent.setup()
    const calls = mockParents(
      {
        configured: true,
        redirect_uri: REDIRECT_URI,
        feeds_configured: true,
        family_color: 'pink',
        holidays: NO_HOLIDAYS,
        connections: [
          {
            id: 1,
            provider: 'google',
            account_email: 'mama@gmail.com',
            status: 'ok',
            can_write: true,
            created_at: '2026-09-25T10:00:00Z',
            calendars: [],
          },
          {
            id: 2,
            provider: 'google',
            account_email: 'papa@gmail.com',
            status: 'reconnect',
            can_write: true,
            created_at: '2026-09-25T10:00:00Z',
            calendars: [],
          },
        ],
      },
      { 'DELETE /api/calendar/connections/1': new Response(null, { status: 204 }) },
    )
    renderApp('/parents/connections')

    const section = await calendarSection()
    const [mama, papa] = await section.findAllByTestId('calendar-connection')
    expect(within(mama!).getByText('Verbunden')).toBeVisible()
    expect(within(papa!).getByText(/Bitte neu verbinden/)).toBeVisible()
    expect(within(papa!).getByRole('button', { name: 'Neu verbinden' })).toBeVisible()

    await user.click(within(mama!).getByRole('button', { name: 'Trennen' }))
    expect(within(mama!).getByText(/wirklich trennen/)).toBeVisible()
    await user.click(within(mama!).getByRole('button', { name: 'Trennen' }))

    expect(await screen.findByRole('status')).toHaveTextContent('mama@gmail.com wurde getrennt')
    expect(calls.some((call) => call.key === 'DELETE /api/calendar/connections/1')).toBe(true)
  })

  it('meldet das Ergebnis nach der Rückkehr von Google', async () => {
    mockParents({
      configured: true,
      redirect_uri: REDIRECT_URI,
      feeds_configured: true,
      family_color: 'pink',
      holidays: NO_HOLIDAYS,
      connections: [],
    })
    renderApp('/parents/connections?calendar_error=calendar.scope_missing')

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Der Zugriff auf den Kalender wurde nicht erlaubt',
    )
  })

  it('bestätigt eine erfolgreiche Verbindung', async () => {
    mockParents({
      configured: true,
      redirect_uri: REDIRECT_URI,
      feeds_configured: true,
      family_color: 'pink',
      holidays: NO_HOLIDAYS,
      connections: [],
    })
    renderApp('/parents/connections?calendar=connected')

    expect(await screen.findByText('Google-Konto verbunden')).toBeVisible()
  })

  it('wählt Kalender aus und ordnet sie einer Person oder der Familie zu', async () => {
    const user = userEvent.setup()
    const settings = withCalendars([
      makeCalendar({ id: 1, name: 'Lena', selected: true, member_id: 1 }),
      makeCalendar({ id: 2, name: 'Allgemein', primary: false, synced_at: null }),
    ])
    const calls = mockParents(settings, {
      'GET /api/members': Response.json([
        makeMember(),
        makeMember({ id: 2, name: 'Papa', role: 'parent', color: 'blue' }),
      ]),
      'PUT /api/calendar/calendars/2': Response.json(settings),
      'PUT /api/calendar/calendars/1': Response.json(settings),
    })
    renderApp('/parents/connections')

    const section = await calendarSection()
    const [lena, general] = await section.findAllByTestId('calendar')
    expect(within(lena!).getByRole('radio', { name: 'Lena' })).toBeChecked()
    expect(within(lena!).getByText(/Aktualisiert/)).toBeVisible()
    // Nicht ausgewählt: keine Zuordnung.
    expect(within(general!).queryByRole('radio')).toBeNull()

    await user.click(within(general!).getByRole('switch', { name: 'Allgemein anzeigen' }))
    expect(calls.find((call) => call.key === 'PUT /api/calendar/calendars/2')?.body).toEqual({
      selected: true,
      member_id: null,
    })

    await user.click(within(lena!).getByRole('radio', { name: 'Familie' }))
    expect(calls.find((call) => call.key === 'PUT /api/calendar/calendars/1')?.body).toEqual({
      selected: true,
      member_id: null,
    })
  })

  it('ordnet Farben Personen zu und blendet sie aus', async () => {
    const user = userEvent.setup()
    const settings = withCalendars([
      makeCalendar({
        id: 1,
        name: 'Quelle',
        selected: true,
        color_rules: [{ color_id: '7', member_id: 2 }],
      }),
    ])
    const calls = mockParents(settings, {
      'GET /api/members': Response.json([
        makeMember(),
        makeMember({ id: 2, name: 'Papa', role: 'parent', color: 'blue' }),
      ]),
      'PUT /api/calendar/calendars/1/colors': Response.json(settings),
    })
    renderApp('/parents/connections')

    const section = await calendarSection()
    await user.click(await section.findByText('Farben zuordnen'))
    const tomato = section.getByRole('combobox', { name: 'Tomate in Quelle' })
    expect(tomato).toHaveValue('')
    expect(section.getByRole('combobox', { name: 'Pfau in Quelle' })).toHaveValue('2')

    await user.selectOptions(tomato, 'Ausblenden')

    expect(calls.find((call) => call.key === 'PUT /api/calendar/calendars/1/colors')?.body).toEqual(
      {
        rules: [
          { color_id: '7', member_id: 2 },
          { color_id: '11', member_id: null },
        ],
      },
    )
  })

  it('zeigt Fehler der Synchronisation am Kalender', async () => {
    mockParents(
      withCalendars([
        makeCalendar({ selected: true, member_id: null, sync_error: 'calendar.rate_limited' }),
      ]),
    )
    renderApp('/parents/connections')

    const [calendar] = await (await calendarSection()).findAllByTestId('calendar')
    expect(within(calendar!).getByText(/Google bremst gerade/)).toBeVisible()
  })

  it('ändert die Farbe der Familie, vergebene Farben sind gesperrt', async () => {
    const user = userEvent.setup()
    const settings = withCalendars([makeCalendar()])
    const calls = mockParents(settings, {
      'GET /api/members': Response.json([makeMember()]),
      'PUT /api/calendar/family-color': Response.json({ ...settings, family_color: 'slate' }),
    })
    renderApp('/parents/connections')

    const section = await calendarSection()
    expect(await section.findByRole('radio', { name: 'Lila (gehört Lena)' })).toBeDisabled()
    expect(section.getByRole('radio', { name: 'Rosa' })).toBeChecked()

    await user.click(section.getByRole('radio', { name: 'Grau' }))

    expect(calls.find((call) => call.key === 'PUT /api/calendar/family-color')?.body).toEqual({
      color: 'slate',
    })
    expect(await section.findByRole('radio', { name: 'Grau' })).toBeChecked()
  })

  it('aktualisiert auf Wunsch sofort', async () => {
    const user = userEvent.setup()
    const settings = withCalendars([makeCalendar({ selected: true })])
    const calls = mockParents(settings, { 'POST /api/calendar/sync': Response.json(settings) })
    renderApp('/parents/connections')

    await user.click(
      await (await calendarSection()).findByRole('button', { name: 'Jetzt aktualisieren' }),
    )

    expect(calls.some((call) => call.key === 'POST /api/calendar/sync')).toBe(true)
  })
})

function makeCalendar(overrides: Partial<Calendar> = {}): Calendar {
  return {
    id: 1,
    name: 'mama@gmail.com',
    primary: true,
    selected: false,
    member_id: null,
    timetable: false,
    writable: true,
    color_rules: [],
    synced_at: '2026-09-25T10:00:00Z',
    sync_error: null,
    ...overrides,
  }
}

function withCalendars(calendars: Calendar[]): CalendarSettings {
  return {
    configured: true,
    redirect_uri: REDIRECT_URI,
    feeds_configured: true,
    family_color: 'pink',
    holidays: NO_HOLIDAYS,
    connections: [
      {
        id: 1,
        provider: 'google',
        account_email: 'mama@gmail.com',
        status: 'ok',
        can_write: true,
        created_at: '2026-09-25T10:00:00Z',
        calendars,
      },
    ],
  }
}

describe('Feiertage und Ferien im Elternbereich', () => {
  it('wählt Bundesland und schaltet Feiertage und Ferien ein, auch ohne Google', async () => {
    const user = userEvent.setup()
    const base: CalendarSettings = {
      configured: false,
      redirect_uri: REDIRECT_URI,
      feeds_configured: true,
      family_color: 'pink',
      holidays: NO_HOLIDAYS,
      connections: [],
    }
    const withRegion = {
      ...base,
      holidays: { region: 'NW' as const, public: false, school: false },
    }
    const calls = mockParents(base, {
      'PUT /api/calendar/holidays': (body) => Response.json({ ...base, holidays: body }),
    })
    renderApp('/parents/connections')

    const settings = within(await screen.findByTestId('holiday-settings'))
    expect(settings.queryByRole('switch')).toBeNull()
    await user.selectOptions(settings.getByLabelText('Bundesland'), 'Nordrhein-Westfalen')
    expect(calls.find((call) => call.key === 'PUT /api/calendar/holidays')?.body).toEqual(
      withRegion.holidays,
    )

    await user.click(await settings.findByRole('switch', { name: 'Schulferien anzeigen' }))
    expect(calls.filter((call) => call.key === 'PUT /api/calendar/holidays')[1]?.body).toEqual({
      region: 'NW',
      public: false,
      school: true,
    })
  })

  it('gibt es nur bei deutscher Familiensprache', async () => {
    mockParents(
      {
        configured: true,
        redirect_uri: REDIRECT_URI,
        feeds_configured: true,
        family_color: 'pink',
        holidays: NO_HOLIDAYS,
        connections: [],
      },
      {
        'GET /api/auth/me': Response.json(
          makeMe({ parent_unlocked: true, family: { ...makeMe().family, default_language: 'en' } }),
        ),
      },
    )
    renderApp('/parents/connections')

    await screen.findByRole('heading', { name: 'Calendar', level: 2 })
    expect(screen.queryByTestId('holiday-settings')).toBeNull()
  })
})

describe('Schreibzugriff im Elternbereich', () => {
  it('bietet älteren Verbindungen das Neu-Verbinden an', async () => {
    const settings = withCalendars([])
    settings.connections[0].can_write = false
    mockParents(settings)
    renderApp('/parents/connections')

    const section = await calendarSection()
    expect(await section.findByText(/Neu verbinden, damit sich Termine/)).toBeVisible()
    expect(section.getByRole('button', { name: 'Neu verbinden' })).toBeVisible()
  })
})

describe('Kalender per Link im Elternbereich', () => {
  const FEED_URL = 'webcal://p42-caldav.icloud.com/published/2/GEHEIM'

  it('abonniert einen Link, auch ohne Google', async () => {
    const user = userEvent.setup()
    const empty: CalendarSettings = {
      configured: false,
      redirect_uri: REDIRECT_URI,
      feeds_configured: true,
      family_color: 'pink',
      holidays: NO_HOLIDAYS,
      connections: [],
    }
    const subscribed: CalendarSettings = {
      ...empty,
      connections: [
        {
          id: 3,
          provider: 'ics',
          account_email: 'p42-caldav.icloud.com',
          status: 'ok',
          can_write: false,
          created_at: '2026-12-18T10:00:00Z',
          calendars: [makeCalendar({ id: 7, name: 'Stundenplan', primary: false, selected: true })],
        },
      ],
    }
    const calls = mockParents(empty, {
      'POST /api/calendar/feeds': Response.json(subscribed),
    })
    renderApp('/parents/connections')

    const section = await calendarSection()
    await user.type(await section.findByLabelText('Link zum Kalender'), FEED_URL)
    const [form] = section.getAllByRole('button', { name: 'Abonnieren' })
    const feedForm = within(form!.closest('form')!)
    await user.type(feedForm.getByLabelText('Name (optional)'), 'Stundenplan')
    await user.click(form!)

    const post = calls.find((call) => call.key === 'POST /api/calendar/feeds')
    expect(post?.body).toEqual({
      url: FEED_URL,
      name: 'Stundenplan',
      member_id: null,
      timetable: false,
    })
    const [connection] = await section.findAllByTestId('calendar-connection')
    expect(within(connection!).getByText('Abo per Link, nur lesen')).toBeVisible()
    // Abos haben keine Terminfarben und kein Neu-Verbinden.
    expect(within(connection!).queryByText(/Farben/)).toBeNull()
    expect(within(connection!).queryByRole('button', { name: 'Neu verbinden' })).toBeNull()
    expect(within(connection!).getByRole('button', { name: 'Abo entfernen' })).toBeVisible()
    expect(section.getByLabelText('Link zum Kalender')).toHaveValue('')
  })

  it('erklärt, dass der Schlüssel fehlt', async () => {
    mockParents({
      configured: false,
      redirect_uri: REDIRECT_URI,
      feeds_configured: false,
      family_color: 'pink',
      holidays: NO_HOLIDAYS,
      connections: [],
    })
    renderApp('/parents/connections')

    const section = await calendarSection()
    // Für iCloud, Kalender- und Stundenplan-Abos.
    expect(
      await section.findAllByText(/braucht die Konfiguration \(\.env\) TOKEN_ENCRYPTION_KEY/),
    ).toHaveLength(3)
    expect(section.queryByRole('button', { name: 'Abonnieren' })).toBeNull()
  })
})

describe('iCloud per CalDAV im Elternbereich', () => {
  const empty: CalendarSettings = {
    configured: false,
    redirect_uri: REDIRECT_URI,
    feeds_configured: true,
    family_color: 'pink',
    holidays: NO_HOLIDAYS,
    connections: [],
  }

  it('verbindet iCloud mit Apple-ID und app-spezifischem Passwort', async () => {
    const user = userEvent.setup()
    const connected: CalendarSettings = {
      ...empty,
      connections: [
        {
          id: 4,
          provider: 'caldav',
          account_email: 'mama@icloud.com',
          server_url: 'https://caldav.icloud.com/',
          status: 'ok',
          can_write: true,
          created_at: '2026-12-19T10:00:00Z',
          calendars: [makeCalendar({ id: 9, name: 'Familie', primary: false })],
        },
      ],
    }
    const calls = mockParents(empty, { 'POST /api/calendar/caldav': Response.json(connected) })
    renderApp('/parents/connections')

    const section = await calendarSection()
    await user.type(await section.findByLabelText('Apple-ID (E-Mail)'), ' mama@icloud.com ')
    await user.type(section.getByLabelText('App-spezifisches Passwort'), 'abcd-efgh-ijkl-mnop')
    await user.click(section.getByRole('button', { name: 'Verbinden' }))

    expect(calls.find((call) => call.key === 'POST /api/calendar/caldav')?.body).toEqual({
      url: 'https://caldav.icloud.com/',
      username: 'mama@icloud.com',
      password: 'abcd-efgh-ijkl-mnop',
    })
    const [connection] = await section.findAllByTestId('calendar-connection')
    expect(within(connection!).getByText('mama@icloud.com')).toBeVisible()
    // Keine Terminfarben wie bei Google.
    expect(within(connection!).queryByText(/Farben/)).toBeNull()
    expect(section.getByLabelText('App-spezifisches Passwort')).toHaveValue('')
  })

  it('bittet bei abgelaufener Anmeldung um ein neues Passwort', async () => {
    const user = userEvent.setup()
    const expired: CalendarSettings = {
      ...empty,
      connections: [
        {
          id: 4,
          provider: 'caldav',
          account_email: 'mama@icloud.com',
          server_url: 'https://caldav.icloud.com/',
          status: 'reconnect',
          can_write: true,
          created_at: '2026-12-19T10:00:00Z',
          calendars: [],
        },
      ],
    }
    const calls = mockParents(expired, { 'POST /api/calendar/caldav': Response.json(expired) })
    renderApp('/parents/connections')

    const section = await calendarSection()
    const [connection] = await section.findAllByTestId('calendar-connection')
    expect(within(connection!).getByText(/Die Anmeldung gilt nicht mehr/)).toBeVisible()
    await user.click(within(connection!).getByRole('button', { name: 'Neues Passwort eingeben' }))
    await user.type(within(connection!).getByLabelText('App-spezifisches Passwort'), 'neu-neu')
    await user.click(within(connection!).getByRole('button', { name: 'Verbinden' }))

    expect(calls.find((call) => call.key === 'POST /api/calendar/caldav')?.body).toEqual({
      url: 'https://caldav.icloud.com/',
      username: 'mama@icloud.com',
      password: 'neu-neu',
    })
  })
})

describe('Stundenplan im Elternbereich', () => {
  it('abonniert einen Stundenplan per Link für ein Kind, eigener Kasten', async () => {
    const user = userEvent.setup()
    const URL = 'https://ajax.webuntis.com/WebUntis/Ical.do?school=x&key=GEHEIM'
    const base: CalendarSettings = {
      configured: false,
      redirect_uri: REDIRECT_URI,
      feeds_configured: true,
      family_color: 'pink',
      holidays: NO_HOLIDAYS,
      connections: [],
    }
    const subscribed: CalendarSettings = {
      ...base,
      connections: [
        {
          id: 5,
          provider: 'ics',
          account_email: 'ajax.webuntis.com',
          status: 'ok',
          can_write: false,
          created_at: '2026-12-18T20:00:00Z',
          calendars: [
            makeCalendar({
              id: 8,
              name: 'Klasse 3b',
              selected: true,
              member_id: 2,
              timetable: true,
            }),
          ],
        },
      ],
    }
    const calls = mockParents(base, {
      'GET /api/members': Response.json([
        makeMember({ id: 1, name: 'Papa', role: 'parent', color: 'blue' }),
        makeMember({ id: 2, name: 'Lena', color: 'purple' }),
      ]),
      'POST /api/calendar/feeds': Response.json(subscribed),
    })
    renderApp('/parents/connections')

    const section = await calendarSection()
    const box = within(
      (await section.findByText('Stundenplan per Link abonnieren')).closest('form')!,
    )
    // Keine Familie, das Kind ist vorgewählt.
    expect(box.queryByRole('radio', { name: 'Familie' })).toBeNull()
    expect(box.getByRole('radio', { name: 'Lena' })).toBeChecked()
    await user.type(box.getByLabelText('Link zum Stundenplan'), URL)
    await user.click(box.getByRole('button', { name: 'Abonnieren' }))

    expect(calls.find((call) => call.key === 'POST /api/calendar/feeds')?.body).toEqual({
      url: URL,
      name: '',
      member_id: 2,
      timetable: true,
    })
    // Der Stundenplan steht unter seinem Kasten, nicht bei den Kalendern.
    const list = await box.findByRole('list', { name: 'Abonnierte Stundenpläne' })
    expect(within(list).getByText('Stundenplan per Link, nur lesen')).toBeVisible()
    expect(section.queryByText(/Welche Kalender sollen am Display erscheinen/)).toBeNull()
  })

  it('macht einen Kalender eines Kindes zum Stundenplan', async () => {
    const user = userEvent.setup()
    const settings = withCalendars([
      makeCalendar({ id: 1, name: 'Schule Lena', selected: true, member_id: 1 }),
      makeCalendar({ id: 2, name: 'Allgemein', primary: false, selected: true }),
    ])
    const calls = mockParents(settings, {
      'GET /api/members': Response.json([makeMember()]),
      'PUT /api/calendar/calendars/1': Response.json(settings),
    })
    renderApp('/parents/connections')

    const section = await calendarSection()
    const [school, general] = await section.findAllByTestId('calendar')
    // Nur Kalender mit einer Person können Stundenplan sein.
    expect(within(general!).queryByRole('switch', { name: /als Stundenplan/ })).toBeNull()
    await user.click(
      within(school!).getByRole('switch', { name: 'Schule Lena als Stundenplan zeigen' }),
    )
    expect(calls.find((call) => call.key === 'PUT /api/calendar/calendars/1')?.body).toEqual({
      selected: true,
      member_id: 1,
      timetable: true,
    })
  })
})
