import { act, fireEvent, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { App } from '../api/apps'
import i18n from '../i18n'
import { APP_IDLE_MS } from './AppsPage'
import { makeMe, makeToday, mockApi, renderApp, setupDone } from '../test/utils'

beforeEach(async () => {
  await i18n.changeLanguage('de')
})

afterEach(() => {
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

const LABELS: App = {
  name: 'Etiketten',
  url: 'https://druck.example.de/?key=x',
  icon: 'label',
}
const HORSES: App = {
  name: 'Pferdekarten',
  url: 'https://druck.example.de/pferd?key=x',
  icon: 'horse-face',
}

function mockApps(apps: App[]) {
  return mockApi({
    'GET /api/setup/status': setupDone,
    'GET /api/auth/me': Response.json(makeMe()),
    'GET /api/today': Response.json(makeToday()),
    'GET /api/apps': Response.json(apps),
  })
}

describe('Eigene Apps', () => {
  it('hat bei einer App deren Symbol und Namen in der Leiste und bettet sie ein', async () => {
    const user = userEvent.setup()
    mockApps([HORSES])
    renderApp('/')

    await user.click(await screen.findByRole('link', { name: 'Pferdekarten' }))
    // Eine eigene Seite statt eines Pop-ups: Fully Kiosk öffnet keine neuen Fenster.
    expect(await screen.findByTitle('Pferdekarten')).toHaveAttribute('src', HORSES.url)
    expect(screen.getByRole('link', { name: 'Pferdekarten' })).toHaveAttribute(
      'aria-current',
      'page',
    )
  })

  it('zeigt bei mehreren Apps erst die Auswahl, dann oben die Symbole zum Wechseln', async () => {
    const user = userEvent.setup()
    mockApps([LABELS, HORSES])
    renderApp('/')

    await user.click(await screen.findByRole('link', { name: 'Apps' }))
    expect(await screen.findByRole('heading', { name: 'Apps' })).toBeVisible()
    await user.click(screen.getByRole('link', { name: 'Etiketten' }))
    expect(await screen.findByTitle('Etiketten')).toHaveAttribute('src', LABELS.url)

    const switcher = within(screen.getByRole('navigation', { name: 'Apps' }))
    await user.click(switcher.getByRole('link', { name: 'Pferdekarten' }))
    expect(await screen.findByTitle('Pferdekarten')).toHaveAttribute('src', HORSES.url)
    expect(switcher.getByRole('link', { name: 'Pferdekarten' })).toHaveAttribute(
      'aria-current',
      'page',
    )
  })

  it('geht nach fünf Minuten Ruhe zurück zu „Heute“, ein Tipp in die App zählt als Eingabe', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    mockApps([HORSES])
    renderApp('/apps/1')
    await screen.findByTitle('Pferdekarten')

    await act(() => vi.advanceTimersByTimeAsync(APP_IDLE_MS - 60 * 1000))
    // Ein Tipp in den Rahmen nimmt dem Fenster den Fokus; mehr verrät die eingebettete Seite nicht.
    fireEvent.blur(window)
    await act(() => vi.advanceTimersByTimeAsync(APP_IDLE_MS - 60 * 1000))
    expect(screen.getByTitle('Pferdekarten')).toBeInTheDocument()

    await act(() => vi.advanceTimersByTimeAsync(60 * 1000 + 100))
    expect(screen.queryByTitle('Pferdekarten')).toBeNull()
    expect(screen.getByRole('link', { name: 'Heute' })).toHaveAttribute('aria-current', 'page')
  })

  it('fehlt in der Leiste ohne App', async () => {
    mockApps([])
    renderApp('/')
    await screen.findByRole('link', { name: 'Einkauf' })
    expect(screen.queryByRole('link', { name: 'Apps' })).toBeNull()
  })

  it('führt bei einer unbekannten Nummer zur Auswahl', async () => {
    mockApps([LABELS, HORSES])
    renderApp('/apps/9')
    expect(await screen.findByRole('heading', { name: 'Apps' })).toBeVisible()
  })
})
