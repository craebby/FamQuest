import { type FormEvent, useState } from 'react'
import { useTranslation } from 'react-i18next'

import { useChangePassword } from '../../api/auth'
import { Alert, Button, Switch, TextField } from '../../components/ui'
import { errorMessage } from '../../errors'
import { PASSWORD_MIN_LENGTH } from '../../validation'

/** „Passwort ändern“ im Abschnitt Konto: bisheriges Passwort, neues zweimal. */
export function PasswordForm({ onSaved }: { onSaved: (message: string) => void }) {
  const { t } = useTranslation()
  const change = useChangePassword()
  const [open, setOpen] = useState(false)
  const [current, setCurrent] = useState('')
  const [next, setNext] = useState('')
  const [repeat, setRepeat] = useState('')
  const [logoutOthers, setLogoutOthers] = useState(false)
  const [checked, setChecked] = useState(false)

  const tooShort = next.length < PASSWORD_MIN_LENGTH
  const mismatch = next !== repeat

  const close = () => {
    setOpen(false)
    setCurrent('')
    setNext('')
    setRepeat('')
    setLogoutOthers(false)
    setChecked(false)
    change.reset()
  }

  if (!open) {
    return (
      <Button variant="secondary" className="self-start" onClick={() => setOpen(true)}>
        {t('parents.change_password')}
      </Button>
    )
  }

  const submit = (event: FormEvent) => {
    event.preventDefault()
    setChecked(true)
    if (tooShort || mismatch) return
    change.mutate(
      { current_password: current, new_password: next, logout_others: logoutOthers },
      {
        onSuccess: () => {
          close()
          onSaved(t('parents.password_saved'))
        },
      },
    )
  }

  return (
    <form className="flex flex-col gap-4 rounded-2xl bg-slate-50 p-4" onSubmit={submit}>
      <p className="text-lg font-bold text-slate-800">{t('parents.change_password')}</p>
      {change.isError && <Alert>{errorMessage(t, change.error)}</Alert>}
      <TextField
        label={t('parents.current_password')}
        type="password"
        autoComplete="current-password"
        required
        value={current}
        onChange={(event) => setCurrent(event.target.value)}
      />
      <TextField
        label={t('parents.new_password')}
        type="password"
        autoComplete="new-password"
        required
        value={next}
        hint={t('setup.password_hint', { min: PASSWORD_MIN_LENGTH })}
        error={
          checked && tooShort
            ? t('errors.validation.password_length', { min: PASSWORD_MIN_LENGTH })
            : undefined
        }
        onChange={(event) => setNext(event.target.value)}
      />
      <TextField
        label={t('parents.repeat_password')}
        type="password"
        autoComplete="new-password"
        required
        value={repeat}
        error={
          checked && !tooShort && mismatch ? t('errors.validation.password_mismatch') : undefined
        }
        onChange={(event) => setRepeat(event.target.value)}
      />
      <div className="flex flex-col gap-1">
        <Switch
          checked={logoutOthers}
          onChange={setLogoutOthers}
          label={t('parents.logout_others')}
          showLabel
        />
        <p className="text-base text-slate-500">{t('parents.logout_others_hint')}</p>
      </div>
      <div className="flex flex-wrap gap-3">
        <Button type="submit" disabled={change.isPending}>
          {t('parents.change_password')}
        </Button>
        <Button variant="secondary" onClick={close}>
          {t('actions.cancel')}
        </Button>
      </div>
    </form>
  )
}
