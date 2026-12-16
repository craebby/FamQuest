import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { App } from '../api/apps'
import i18n from '../i18n'
import { makeMe, makeToday, mockApi, renderApp, setupDone } from '../test/utils'

beforeEach(async () => {
  await i18n.changeLanguage('de')
})

afterEach(() => {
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
