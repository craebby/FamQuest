import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { ManagedFamily } from '../../api/families'
import i18n from '../../i18n'
import { makeMe, makeToday, mockApi, renderApp, setupDone } from '../../test/utils'

beforeEach(async () => {
  await i18n.changeLanguage('de')
})

afterEach(() => {
  vi.unstubAllGlobals()
})

const OURS: ManagedFamily = {
  id: 1,
  name: 'Kaufis',
  first: true,
  suspended: false,
  created_at: '2026-12-15T20:00:00Z',
  accounts: 2,
  invite_expires_at: null,
}
const GRANDMA: ManagedFamily = {
  ...OURS,
  id: 2,
  name: 'Oma und Opa',
  first: false,
  accounts: 1,
}

function mockSettings(operator: boolean, extra: Parameters<typeof mockApi>[0] = {}) {
  return mockApi({
    'GET /api/setup/status': setupDone,
    'GET /api/auth/me': Response.json(makeMe({ parent_unlocked: true, operator })),
    'GET /api/members': Response.json([]),
    'GET /api/today': Response.json(makeToday()),
    ...extra,
  })
}

async function section() {
  return within((await screen.findByRole('heading', { name: 'Familien', level: 2 })).parentElement!)
}

describe('Familien verwalten', () => {
  it('ist nur für den Betreiber zu sehen', async () => {
    mockSettings(false)
    renderApp('/parents/settings')
    expect(await screen.findByRole('heading', { name: 'Konto', level: 2 })).toBeVisible()
    expect(screen.queryByRole('heading', { name: 'Familien', level: 2 })).toBeNull()
  })

  it('legt eine Familie an und zeigt den Einladungslink', async () => {
    const user = userEvent.setup()
    let families = [OURS]
    const calls = mockSettings(true, {
      'GET /api/families': () => Response.json(families),
      'POST /api/families': (body) => {
        const created: ManagedFamily = {
          ...GRANDMA,
          id: 3,
          name: (body as { name: string }).name,
          accounts: 0,
          invite_expires_at: '2026-12-22T20:00:00Z',
        }
        families = [OURS, created]
        return Response.json(
          { family: created, invite_path: '/setup?invite=abc123' },
          { status: 201 },
        )
      },
    })
    renderApp('/parents/settings')

    const panel = await section()
    expect(await panel.findByText('Kaufis')).toBeVisible()
    expect(panel.getByText('Eingerichtet · 2 Konten')).toBeVisible()
    // Die eigene Familie lässt sich nicht sperren.
    expect(panel.queryByRole('button', { name: 'Sperren' })).toBeNull()

    await user.type(panel.getByLabelText('Name der neuen Familie'), 'Familie Muster')
    await user.click(panel.getByRole('button', { name: 'Familie anlegen' }))

    const link = await panel.findByRole('status')
    expect(link).toHaveTextContent('Einladungslink für Familie Muster')
    expect(link).toHaveTextContent(`${window.location.origin}/setup?invite=abc123`)
    expect(calls.find((c) => c.key === 'POST /api/families')?.body).toEqual({
      name: 'Familie Muster',
    })
    expect(await panel.findByText(/Wartet auf Einrichtung · Link gültig bis/)).toBeVisible()
    expect(panel.getByRole('button', { name: 'Neuer Link' })).toBeVisible()
  })

  it('sperrt eine Familie erst nach Rückfrage', async () => {
    const user = userEvent.setup()
    let families = [OURS, GRANDMA]
    const calls = mockSettings(true, {
      'GET /api/families': () => Response.json(families),
      'PUT /api/families/2/suspended': (body) => {
        const changed = { ...GRANDMA, suspended: (body as { suspended: boolean }).suspended }
        families = [OURS, changed]
        return Response.json(changed)
      },
    })
    renderApp('/parents/settings')

    const panel = await section()
    await user.click(await panel.findByRole('button', { name: 'Sperren' }))
    expect(calls.some((c) => c.key === 'PUT /api/families/2/suspended')).toBe(false)
    await user.click(panel.getByRole('button', { name: 'Oma und Opa sperren' }))

    expect(await panel.findByText('Gesperrt: niemand kann sich anmelden')).toBeVisible()
    expect(calls.find((c) => c.key === 'PUT /api/families/2/suspended')?.body).toEqual({
      suspended: true,
    })
    await user.click(panel.getByRole('button', { name: 'Entsperren' }))
    expect(await panel.findByText('Eingerichtet · 1 Konto')).toBeVisible()
  })

  it('löscht eine Familie erst, wenn ihr Name eingetippt ist', async () => {
    const user = userEvent.setup()
    let families = [OURS, GRANDMA]
    const calls = mockSettings(true, {
      'GET /api/families': () => Response.json(families),
      'DELETE /api/families/2': () => {
        families = [OURS]
        return new Response(null, { status: 204 })
      },
    })
    renderApp('/parents/settings')

    const panel = await section()
    expect(await panel.findByText('Oma und Opa')).toBeVisible()
    await user.click(panel.getByRole('button', { name: 'Löschen' }))
    expect(panel.getByText(/wird mit allen Daten endgültig gelöscht/)).toBeVisible()
    const confirm = panel.getByRole('button', { name: 'Endgültig löschen' })
    expect(confirm).toBeDisabled()

    await user.type(panel.getByLabelText('Zum Bestätigen den Namen eintippen'), 'oma und opa')
    await user.click(confirm)

    expect(calls.find((c) => c.key === 'DELETE /api/families/2')?.body).toEqual({
      name: 'oma und opa',
    })
    expect(await panel.findByText('Oma und Opa ist gelöscht.')).toBeVisible()
    expect(panel.queryByRole('button', { name: 'Löschen' })).toBeNull()
  })
})
