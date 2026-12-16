import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { App } from '../../api/apps'
import type { Evening } from '../../api/evening'
import { EVENING_STORAGE_KEY } from '../../evening'
import i18n from '../../i18n'
import { makeMe, makeToday, mockApi, renderApp, setupDone } from '../../test/utils'

beforeEach(async () => {
  await i18n.changeLanguage('de')
  localStorage.clear()
})

afterEach(() => {
  vi.unstubAllGlobals()
  localStorage.clear()
})

const EVENING_OFF: Evening = { enabled: false, active: true, until: '2026-10-04T04:00:00Z' }

function mockSettings(apps: App[], evening: Evening, extra: Parameters<typeof mockApi>[0] = {}) {
  return mockApi({
    'GET /api/setup/status': setupDone,
    'GET /api/auth/me': Response.json(makeMe({ parent_unlocked: true })),
    'GET /api/members': Response.json([]),
    'GET /api/today': Response.json(makeToday()),
    'GET /api/apps': Response.json(apps),
    'GET /api/evening': Response.json(evening),
    ...extra,
  })
}

async function section(name: string) {
  return within((await screen.findByRole('heading', { name, level: 2 })).parentElement!)
}

describe('Apps & Links im Elternbereich', () => {
  it('legt eine App mit Symbol an; leere Zeilen fallen weg', async () => {
    const user = userEvent.setup()
    const calls = mockSettings([], EVENING_OFF, {
      'PUT /api/apps': (body) => Response.json((body as { apps: App[] }).apps),
    })
    renderApp('/parents/settings')

    const apps = await section('Apps & Links')
    await user.click(apps.getByRole('button', { name: 'App hinzufügen' }))
    await user.type(apps.getByLabelText('Name'), 'Server')
    await user.type(apps.getByLabelText('Adresse'), 'https://homelab.fritz.box/')
    await user.click(apps.getByRole('radio', { name: 'Computer' }))
    await user.click(apps.getByRole('button', { name: 'App hinzufügen' }))
    await user.click(apps.getByRole('button', { name: 'Speichern' }))

    expect(await screen.findByText('Apps gespeichert.')).toBeVisible()
    expect(calls.find((call) => call.key === 'PUT /api/apps')?.body).toEqual({
      apps: [{ name: 'Server', url: 'https://homelab.fritz.box/', icon: 'desktop-computer' }],
    })
  })
})

describe('Abendmodus', () => {
  it('lässt sich für die Familie einschalten', async () => {
    const user = userEvent.setup()
    let state = EVENING_OFF
    const calls = mockSettings([], EVENING_OFF, {
      'GET /api/evening': () => Response.json(state),
      'PUT /api/evening': (body) => {
        state = { ...state, ...(body as { enabled: boolean }) }
        return Response.json(state)
      },
    })
    renderApp('/parents/settings')

    const evening = await section('Abendmodus')
    await user.click(await evening.findByRole('switch', { name: 'Abendmodus' }))
    expect(calls.find((call) => call.key === 'PUT /api/evening')?.body).toEqual({ enabled: true })
    expect(await evening.findByText(/Gerade ist Abend, bis/)).toBeVisible()
  })

  it('legt abends eine warme Ebene über die Anzeige', async () => {
    mockSettings([], { ...EVENING_OFF, enabled: true })
    renderApp('/')
    expect(await screen.findByTestId('evening-filter')).toBeInTheDocument()
  })

  it('zeigt tagsüber keine Ebene', async () => {
    mockSettings([], { ...EVENING_OFF, enabled: true, active: false })
    renderApp('/')
    await screen.findByRole('link', { name: 'Einkauf' })
    expect(screen.queryByTestId('evening-filter')).toBeNull()
  })

  it('lässt sich je Gerät ausschalten', async () => {
    const user = userEvent.setup()
    mockSettings([], { ...EVENING_OFF, enabled: true })
    renderApp('/parents/settings')

    expect(await screen.findByTestId('evening-filter')).toBeInTheDocument()
    const device = await section('Dieses Gerät')
    await user.click(device.getByRole('switch', { name: 'Auf diesem Gerät' }))
    expect(screen.queryByTestId('evening-filter')).toBeNull()
    expect(localStorage.getItem(EVENING_STORAGE_KEY)).toBe('1')
  })
})
