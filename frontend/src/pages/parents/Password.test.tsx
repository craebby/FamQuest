import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import i18n from '../../i18n'
import { makeMe, makeToday, mockApi, renderApp, setupDone } from '../../test/utils'

beforeEach(async () => {
  await i18n.changeLanguage('de')
})

afterEach(() => {
  vi.unstubAllGlobals()
})

function mockSettings(extra: Parameters<typeof mockApi>[0] = {}) {
  return mockApi({
    'GET /api/setup/status': setupDone,
    'GET /api/auth/me': Response.json(makeMe({ parent_unlocked: true })),
    'GET /api/members': Response.json([]),
    'GET /api/today': Response.json(makeToday()),
    ...extra,
  })
}

async function accountSection() {
  return within((await screen.findByRole('heading', { name: 'Konto', level: 2 })).parentElement!)
}

describe('Passwort ändern', () => {
  it('ändert das Passwort und meldet auf Wunsch andere Geräte ab', async () => {
    const user = userEvent.setup()
    const calls = mockSettings({ 'PUT /api/parent/password': new Response(null, { status: 204 }) })
    renderApp('/parents/settings')

    const section = await accountSection()
    await user.click(section.getByRole('button', { name: 'Passwort ändern' }))
    await user.type(section.getByLabelText('Bisheriges Passwort'), 'sehr-geheim-123')
    await user.type(section.getByLabelText('Neues Passwort'), 'ganz-neu-4567')
    await user.type(section.getByLabelText('Neues Passwort wiederholen'), 'ganz-neu-4567')
    await user.click(section.getByRole('switch', { name: 'Auf allen anderen Geräten abmelden' }))
    await user.click(section.getByRole('button', { name: 'Passwort ändern' }))

    expect(calls.find((call) => call.key === 'PUT /api/parent/password')?.body).toEqual({
      current_password: 'sehr-geheim-123',
      new_password: 'ganz-neu-4567',
      logout_others: true,
    })
    expect(await screen.findByText('Das neue Passwort ist gespeichert.')).toBeVisible()
    expect(section.queryByLabelText('Bisheriges Passwort')).toBeNull()
  })

  it('prüft Länge und Wiederholung vor dem Senden', async () => {
    const user = userEvent.setup()
    const calls = mockSettings()
    renderApp('/parents/settings')

    const section = await accountSection()
    await user.click(section.getByRole('button', { name: 'Passwort ändern' }))
    await user.type(section.getByLabelText('Bisheriges Passwort'), 'sehr-geheim-123')
    await user.type(section.getByLabelText('Neues Passwort'), 'kurz')
    await user.type(section.getByLabelText('Neues Passwort wiederholen'), 'kurz')
    await user.click(section.getByRole('button', { name: 'Passwort ändern' }))
    expect(section.getByText('Mindestens 10 Zeichen', { selector: '[id$="-error"]' })).toBeVisible()

    await user.type(section.getByLabelText('Neues Passwort'), '-und-lang')
    await user.click(section.getByRole('button', { name: 'Passwort ändern' }))
    expect(section.getByText('Die Passwörter stimmen nicht überein')).toBeVisible()
    expect(calls.some((call) => call.key === 'PUT /api/parent/password')).toBe(false)
  })

  it('meldet ein falsches bisheriges Passwort', async () => {
    const user = userEvent.setup()
    mockSettings({
      'PUT /api/parent/password': Response.json({ code: 'auth.wrong_password' }, { status: 403 }),
    })
    renderApp('/parents/settings')

    const section = await accountSection()
    await user.click(section.getByRole('button', { name: 'Passwort ändern' }))
    await user.type(section.getByLabelText('Bisheriges Passwort'), 'falsch-falsch')
    await user.type(section.getByLabelText('Neues Passwort'), 'ganz-neu-4567')
    await user.type(section.getByLabelText('Neues Passwort wiederholen'), 'ganz-neu-4567')
    await user.click(section.getByRole('button', { name: 'Passwort ändern' }))

    expect(await section.findByText('Das bisherige Passwort stimmt nicht')).toBeVisible()
  })
})
