import { type ComponentType, type SVGProps, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link, Outlet, useLocation, useNavigate } from 'react-router'
import BroomIcon from '~icons/fluent-emoji-flat/broom'
import GearIcon from '~icons/fluent-emoji-flat/gear'
import CalendarIcon from '~icons/fluent-emoji-flat/spiral-calendar'
import PhotoIcon from '~icons/fluent-emoji-flat/framed-picture'
import StarIcon from '~icons/fluent-emoji-flat/glowing-star'
import GiftIcon from '~icons/fluent-emoji-flat/wrapped-gift'
import HouseIcon from '~icons/fluent-emoji-flat/house-with-garden'
import MealIcon from '~icons/fluent-emoji-flat/fork-and-knife-with-plate'
import CartIcon from '~icons/fluent-emoji-flat/shopping-cart'
import CookIcon from '~icons/fluent-emoji-flat/cook'
import PawIcon from '~icons/fluent-emoji-flat/paw-prints'
import BackpackIcon from '~icons/fluent-emoji-flat/backpack'
import PuzzleIcon from '~icons/fluent-emoji-flat/puzzle-piece'

import { useCalendarStatus } from '../api/calendar'
import { useApps } from '../api/apps'
import { mealieUrl, useMealie } from '../api/mealie'
import { APP_ICONS } from '../pages/apps/icons'
import { childrenOf, useMembers } from '../api/members'
import { usePhotos } from '../api/photos'
import { useToday } from '../api/today'
import { getFrameIdleMinutes } from '../frameIdle'
import { useIdleTimeout } from '../useIdleTimeout'

interface NavItemProps {
  to: string
  label: string
  icon: ComponentType<SVGProps<SVGSVGElement>>
  active: boolean
  className?: string
  /** Zahl im roten Kreis, z. B. wartende Kontrollen (0 = keine). */
  badge?: number
  badgeLabel?: string
}

function NavItem({
  to,
  label,
  icon: Icon,
  active,
  className = '',
  badge = 0,
  badgeLabel,
}: NavItemProps) {
  return (
    <Link
      to={to}
      aria-current={active ? 'page' : undefined}
      aria-label={badge > 0 && badgeLabel ? `${label}, ${badgeLabel}` : undefined}
      className={`flex min-h-20 min-w-0 flex-1 flex-col items-center justify-center gap-1 rounded-3xl px-1 py-2 text-center text-xs leading-tight font-bold hyphens-auto sm:min-w-20 sm:hyphens-manual sm:flex-none sm:px-2 sm:text-sm focus-visible:outline-4 focus-visible:outline-orange-400 ${active ? 'bg-orange-100 text-orange-800' : 'text-slate-600 hover:bg-orange-50'} ${className}`}
    >
      <span className="relative">
        <Icon className="size-10" aria-hidden="true" />
        {badge > 0 && (
          <span
            aria-hidden="true"
            className="absolute -top-2 -right-3 flex min-w-7 items-center justify-center rounded-full bg-red-600 px-1.5 text-base leading-7 font-extrabold text-white ring-2 ring-white"
          >
            {badge}
          </span>
        )}
      </span>
      {label}
    </Link>
  )
}

/**
 * Rahmen des Alltagsbereichs: feste Navigationsleiste mit großen Symbolen,
 * links auf größeren Bildschirmen, unten am Smartphone (dort teilen sich die Symbole die Breite).
 */
export function AppShell() {
  const { t } = useTranslation()
  const { pathname } = useLocation()
  // Die Personenansicht gehört zum Aufgabenbereich.
  const onTasks = pathname.startsWith('/tasks') || pathname.startsWith('/member/')
  const pending = useToday().data?.pending_approvals ?? 0
  // Den Kalender gibt es erst, wenn im Elternbereich einer ausgewählt ist.
  const calendarStatus = useCalendarStatus().data
  const calendarEnabled = calendarStatus?.enabled ?? false
  // Den Stundenplan gibt es, sobald ein Kalender als Stundenplan eines Kindes markiert ist.
  const hasTimetable = (calendarStatus?.timetable_member_ids ?? []).length > 0
  // Den Bilderrahmen gibt es erst, wenn mindestens ein Foto sichtbar ist.
  const hasPhotos = usePhotos().data?.some((photo) => photo.visible) ?? false
  // Mealie gibt es, wenn es im Elternbereich eingeschaltet ist.
  const hasMealie = mealieUrl(useMealie().data) !== null
  const onMealie = pathname.startsWith('/mealie')
  // Eigene Apps (z. B. Etiketten, Server-Übersicht): eine mit eigenem Symbol, mehrere als Puzzle.
  const apps = useApps().data ?? []
  const onApps = pathname.startsWith('/apps')
  // Tier und Belohnungen je nach Einstellung der Kinder (ohne Kinder bleibt das Geschenk).
  const kids = childrenOf(useMembers().data ?? [])
  const hasCompanion = kids.some((kid) => kid.companion_mode !== 'rewards')
  const hasRewards = kids.length === 0 || kids.some((kid) => kid.companion_mode !== 'companion')
  // Nach Leerlauf nur, wenn es auf diesem Gerät eingeschaltet ist (gelesen beim Betreten). Nicht
  // in Mealie und den eigenen Apps: Tippen im Rahmen merkt die Seite nicht, der Bilderrahmen käme
  // mitten im Kochen oder Drucken.
  const [idleMinutes] = useState(getFrameIdleMinutes)
  const navigate = useNavigate()
  useIdleTimeout(
    hasPhotos && idleMinutes > 0 && !onMealie && !onApps ? idleMinutes * 60 * 1000 : null,
    () => navigate('/frame'),
  )

  return (
    <div className="flex min-h-dvh flex-col sm:flex-row">
      <nav
        aria-label={t('nav.label')}
        className="fixed inset-x-0 bottom-0 z-10 flex gap-2 border-t border-orange-100 bg-white/95 p-2 backdrop-blur sm:sticky sm:top-0 sm:h-dvh sm:w-28 sm:shrink-0 sm:flex-col sm:border-t-0 sm:border-r sm:p-3"
      >
        <NavItem to="/" label={t('nav.today')} icon={HouseIcon} active={pathname === '/'} />
        {/* Der Stern bleibt bei den Aufgaben: Kinder finden ihre Aufgaben wie bisher. */}
        <NavItem to="/tasks" label={t('nav.tasks')} icon={StarIcon} active={onTasks} />
        {hasCompanion && (
          <NavItem
            to="/companion"
            label={t('nav.companion')}
            icon={PawIcon}
            active={pathname.startsWith('/companion')}
          />
        )}
        {hasRewards && (
          <NavItem
            to="/rewards"
            label={t('nav.rewards')}
            icon={GiftIcon}
            active={pathname.startsWith('/rewards')}
          />
        )}
        {calendarEnabled && (
          <NavItem
            to="/calendar"
            label={t('nav.calendar')}
            icon={CalendarIcon}
            active={pathname.startsWith('/calendar')}
          />
        )}
        {hasTimetable && (
          // Am Handy ist die Leiste voll; der Stundenplan ist fürs Display gedacht.
          <NavItem
            to="/timetable"
            label={t('nav.timetable')}
            icon={BackpackIcon}
            active={pathname.startsWith('/timetable')}
            className="max-sm:hidden"
          />
        )}
        <NavItem
          to="/meals"
          label={t('nav.meals')}
          icon={MealIcon}
          active={pathname.startsWith('/meals')}
        />
        {hasMealie && (
          // Am Handy ist die Leiste voll; dort gibt es Mealie als eigene App.
          <NavItem
            to="/mealie"
            label={t('nav.mealie')}
            icon={CookIcon}
            active={onMealie}
            className="max-sm:hidden"
          />
        )}
        {apps.length > 0 && (
          // Am Handy ist die Leiste voll; die Apps sind fürs Display gedacht.
          <NavItem
            to="/apps"
            label={apps.length === 1 ? apps[0].name : t('nav.apps')}
            icon={apps.length === 1 ? APP_ICONS[apps[0].icon] : PuzzleIcon}
            active={onApps}
            className="max-sm:hidden"
          />
        )}
        <NavItem
          to="/shopping"
          label={t('nav.shopping')}
          icon={CartIcon}
          active={pathname.startsWith('/shopping')}
        />
        <NavItem
          to="/household"
          label={t('nav.household')}
          icon={BroomIcon}
          active={pathname.startsWith('/household')}
        />
        {hasPhotos && (
          <NavItem to="/frame" label={t('nav.frame')} icon={PhotoIcon} active={false} />
        )}
        {/* Einstellungen abgesetzt am Ende der Leiste. */}
        <NavItem
          to="/parents"
          label={t('nav.settings')}
          icon={GearIcon}
          active={false}
          badge={pending}
          badgeLabel={t('nav.pending', { count: pending })}
          className="ml-auto sm:mt-auto sm:ml-0"
        />
      </nav>
      <div className="flex min-w-0 flex-1 flex-col pb-28 sm:pb-0">
        <Outlet />
      </div>
    </div>
  )
}
