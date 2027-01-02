import { useTranslation } from 'react-i18next'
import { Link, Navigate, useNavigate, useParams } from 'react-router'
import ExternalIcon from '~icons/lucide/external-link'

import { type App, useApps } from '../api/apps'
import { opensInTab } from '../mixedContent'
import { useIdleTimeout } from '../useIdleTimeout'
import { APP_ICONS, appPath } from './apps/icons'
import { MealieFrame } from './mealie/MealieFrame'

/**
 * Nach so langer Ruhe geht es zurück zu „Heute“ (dort startet später der Bilderrahmen). Tippen in der
 * eingebetteten Seite sieht FamQuest nicht, deshalb großzügig statt der einen Minute anderer Seiten.
 */
export const APP_IDLE_MS = 5 * 60 * 1000

/**
 * Eigene Apps (Druckstation, Server-Übersicht …) als eigene Seite (`/apps/1`, …), eingebettet statt in einem neuen Fenster: Browser im
 * Kiosk-Modus (z. B. Fully Kiosk) öffnen keine Pop-ups. Bei mehreren Apps stehen oben ihre
 * Symbole zum Wechseln; `/apps` ohne Nummer zeigt sie groß zur Auswahl.
 */
export function AppsPage() {
  const { t } = useTranslation()
  const { number } = useParams()
  const query = useApps()
  const navigate = useNavigate()
  useIdleTimeout(APP_IDLE_MS, () => navigate('/'))
  if (query.isPending) {
    return (
      <p role="status" className="p-6 text-xl text-slate-600">
        {t('common.loading')}
      </p>
    )
  }
  const apps = query.data ?? []
  if (apps.length === 0) return <Navigate to="/" replace />
  if (number === undefined) {
    return apps.length === 1 ? <Navigate to={appPath(0)} replace /> : <AppChoice apps={apps} />
  }
  const index = Number(number) - 1
  const app = apps[index]
  if (!app) return <Navigate to="/apps" replace />

  return (
    <main className="flex h-[calc(100dvh-7rem)] flex-col gap-2 p-2 sm:h-dvh sm:p-3">
      <h1 className="sr-only">{app.name}</h1>
      {apps.length > 1 && <AppSwitcher apps={apps} current={index} />}
      {opensInTab(app.url) ? (
        <BlockedFrame app={app} />
      ) : (
        <MealieFrame key={app.url} src={app.url} title={app.name} />
      )}
    </main>
  )
}

/** Mehrere Apps: große Kacheln mit Symbol und Name. */
function AppChoice({ apps }: { apps: App[] }) {
  const { t } = useTranslation()
  return (
    <main className="flex flex-1 flex-col gap-6 p-4 sm:p-6">
      <h1 className="text-3xl font-extrabold text-slate-800">{t('apps.title')}</h1>
      <ul className="grid grid-cols-[repeat(auto-fill,minmax(11rem,1fr))] gap-4">
        {apps.map((app, index) => {
          const Icon = APP_ICONS[app.icon]
          return (
            <li key={index}>
              <Link
                to={appPath(index)}
                className="flex flex-col items-center gap-3 rounded-3xl bg-white p-6 text-center shadow-sm transition-transform hover:bg-orange-50 focus-visible:outline-4 focus-visible:outline-orange-400 active:scale-95 motion-reduce:active:scale-100"
              >
                <Icon className="size-24" aria-hidden="true" />
                <span className="text-2xl font-extrabold break-words text-slate-800">
                  {app.name}
                </span>
              </Link>
            </li>
          )
        })}
      </ul>
    </main>
  )
}

/** Leiste mit den Symbolen aller Apps; die gezeigte ist hervorgehoben. */
function AppSwitcher({ apps, current }: { apps: App[]; current: number }) {
  const { t } = useTranslation()
  return (
    <nav aria-label={t('apps.title')} className="flex flex-wrap gap-2">
      {apps.map((app, index) => {
        const Icon = APP_ICONS[app.icon]
        return (
          <Link
            key={index}
            to={appPath(index)}
            aria-current={index === current ? 'page' : undefined}
            className="flex min-h-14 items-center gap-2 rounded-2xl bg-white px-4 text-lg font-bold text-slate-700 shadow-sm hover:bg-orange-50 focus-visible:outline-4 focus-visible:outline-orange-400 aria-[current]:bg-orange-100 aria-[current]:text-orange-900"
          >
            <Icon className="size-9" aria-hidden="true" />
            {app.name}
          </Link>
        )
      })}
    </nav>
  )
}

/** FamQuest über https, die App über http: Der Browser lässt sie nicht in den Rahmen. */
function BlockedFrame({ app }: { app: App }) {
  const { t } = useTranslation()
  return (
    <div className="flex flex-col items-start gap-4 rounded-3xl bg-white p-6 shadow-sm">
      <p className="text-lg text-slate-700">{t('apps.blocked')}</p>
      <a
        href={app.url}
        target="_blank"
        rel="noreferrer"
        className="inline-flex min-h-14 items-center gap-2 rounded-2xl bg-orange-500 px-6 text-lg font-bold text-white hover:bg-orange-600 focus-visible:outline-4 focus-visible:outline-orange-400"
      >
        <ExternalIcon className="size-6" aria-hidden="true" />
        {t('mealie.open_browser')}
      </a>
    </div>
  )
}
