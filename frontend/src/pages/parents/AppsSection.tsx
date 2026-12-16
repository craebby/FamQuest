import { type FormEvent, useState } from 'react'
import { useTranslation } from 'react-i18next'
import TrashIcon from '~icons/fluent-emoji-flat/wastebasket'

import { APP_ICON_NAMES, type App, MAX_APPS, useApps, useSaveApps } from '../../api/apps'
import { Alert, Button, Section, TextField } from '../../components/ui'
import { errorMessage } from '../../errors'
import { APP_ICONS } from '../apps/icons'

/**
 * Eigene Apps und Links: Webseiten (Druckstation, Server-Übersicht, Smart Home …), die am Display
 * und in der Küchenansicht ein eigenes Symbol bekommen und sich als eigene Seite öffnen.
 */
export function AppsSection({ onSaved }: { onSaved: (message: string) => void }) {
  const { t } = useTranslation()
  const query = useApps()
  const save = useSaveApps()
  const [edited, setEdited] = useState<App[] | null>(null)
  if (!query.data) {
    return query.error ? (
      <Section title={t('apps.settings')}>
        <Alert>{errorMessage(t, query.error)}</Alert>
      </Section>
    ) : null
  }
  const apps = edited ?? query.data
  const change = (index: number, patch: Partial<App>) =>
    setEdited(apps.map((app, i) => (i === index ? { ...app, ...patch } : app)))

  const submit = (event: FormEvent) => {
    event.preventDefault()
    save.mutate(
      // Leere Zeilen (ohne Adresse) fallen weg.
      apps
        .map((app) => ({
          ...app,
          name: app.name.trim() || t('apps.default_name'),
          url: app.url.trim(),
        }))
        .filter((app) => app.url),
      {
        onSuccess: () => {
          setEdited(null)
          onSaved(t('apps.saved'))
        },
      },
    )
  }

  return (
    <Section title={t('apps.settings')}>
      <form className="flex flex-col gap-4" onSubmit={submit} noValidate>
        <p className="-mt-1 text-base text-slate-500">{t('apps.settings_hint')}</p>
        {save.error ? <Alert>{errorMessage(t, save.error)}</Alert> : null}
        <ul className="flex flex-col gap-4">
          {apps.map((app, index) => (
            <li
              key={index}
              className="flex flex-col gap-3 rounded-3xl border-2 border-slate-200 p-4"
            >
              <div className="grid gap-3 sm:grid-cols-2">
                <TextField
                  label={t('apps.name')}
                  value={app.name}
                  maxLength={60}
                  onChange={(event) => change(index, { name: event.target.value })}
                />
                <TextField
                  label={t('apps.url')}
                  type="url"
                  inputMode="url"
                  placeholder="http://homeassistant.local:8123/"
                  value={app.url}
                  maxLength={300}
                  autoComplete="off"
                  onChange={(event) => change(index, { url: event.target.value })}
                />
              </div>
              <fieldset>
                <legend className="mb-2 text-lg font-bold text-slate-700">{t('apps.icon')}</legend>
                <div className="flex flex-wrap gap-2">
                  {APP_ICON_NAMES.map((icon) => {
                    const Icon = APP_ICONS[icon]
                    return (
                      <label key={icon} className="cursor-pointer">
                        <input
                          type="radio"
                          name={`app-icon-${index}`}
                          checked={app.icon === icon}
                          onChange={() => change(index, { icon })}
                          className="peer sr-only"
                          aria-label={t(`apps.icons.${icon}`)}
                        />
                        <span className="flex size-16 items-center justify-center rounded-2xl border-2 border-slate-200 peer-checked:border-orange-500 peer-checked:bg-orange-50 peer-focus-visible:outline-4 peer-focus-visible:outline-orange-400">
                          <Icon className="size-10" aria-hidden="true" />
                        </span>
                      </label>
                    )
                  })}
                </div>
              </fieldset>
              <Button
                variant="secondary"
                className="self-start"
                onClick={() => setEdited(apps.filter((_, i) => i !== index))}
              >
                <TrashIcon className="size-6" aria-hidden="true" />
                {t('apps.remove')}
              </Button>
            </li>
          ))}
        </ul>
        <div className="flex flex-wrap gap-3">
          {apps.length < MAX_APPS && (
            <Button
              variant="secondary"
              onClick={() =>
                setEdited([...apps, { name: '', url: '', icon: 'globe-with-meridians' }])
              }
            >
              {t('apps.add')}
            </Button>
          )}
          <Button type="submit" disabled={save.isPending || edited === null}>
            {t('actions.save')}
          </Button>
        </div>
      </form>
    </Section>
  )
}
