import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link, Navigate, useNavigate, useParams } from 'react-router'
import BackpackIcon from '~icons/fluent-emoji-flat/backpack'
import BackIcon from '~icons/fluent-emoji-flat/left-arrow'
import LeftIcon from '~icons/fluent-emoji-flat/left-arrow'
import RightIcon from '~icons/fluent-emoji-flat/right-arrow'

import { useCalendarStatus } from '../api/calendar'
import { type Member, useMembers } from '../api/members'
import { type Lesson, type Timetable, useTimetable } from '../api/timetable'
import { Avatar } from '../components/Avatar'
import { TaskIcon } from '../components/TaskIcon'
import { Alert, Button } from '../components/ui'
import { errorMessage } from '../errors'
import { colorTokens } from '../memberColors'
import { useIdleTimeout } from '../useIdleTimeout'
import { useNow } from '../useNow'
import { formatDate, weekdayName } from '../weekdays'
import { PERSON_IDLE_TIMEOUT_MS } from './PersonPage'

/**
 * Stundenplan: Rucksack in der Navigation, bei mehreren Kindern mit Stundenplan erst das Kind
 * antippen. Die Woche Montag bis Freitag (Wochenende nur, wenn dort etwas steht), Fächer mit Symbol,
 * Uhrzeit und Raum; heute und die laufende Stunde sind hervorgehoben.
 */
export function TimetablePage() {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const { memberId } = useParams()
  const status = useCalendarStatus()
  const members = useMembers()
  useIdleTimeout(PERSON_IDLE_TIMEOUT_MS, () => navigate('/'))

  if (status.isPending || members.isPending) {
    return (
      <p role="status" className="p-6 text-xl text-slate-600">
        {t('common.loading')}
      </p>
    )
  }
  if (!status.data || !members.data) {
    return (
      <div className="flex flex-col items-start gap-4 p-6">
        <Alert>{errorMessage(t, status.error ?? members.error)}</Alert>
      </div>
    )
  }
  const ids = status.data.timetable_member_ids ?? []
  const children = members.data.filter((member) => ids.includes(member.id))
  const id = memberId ?? (children.length === 1 ? String(children[0].id) : undefined)
  if (id !== undefined) {
    const member = children.find((candidate) => String(candidate.id) === id)
    if (!member) return <Navigate to="/timetable" replace />
    return <ChildTimetable member={member} showBack={children.length > 1} />
  }

  return (
    <main className="flex flex-1 flex-col gap-6 p-4 sm:p-6">
      <h1 className="flex items-center gap-3 text-3xl font-extrabold text-orange-600">
        <BackpackIcon className="size-12" aria-hidden="true" />
        {t('timetable.title')}
      </h1>
      {children.length === 0 ? (
        <p className="text-xl text-slate-600">{t('timetable.none')}</p>
      ) : (
        <ul className="grid grid-cols-[repeat(auto-fill,minmax(12rem,1fr))] gap-4">
          {children.map((member) => (
            <li key={member.id}>
              <Link
                to={`/timetable/${member.id}`}
                aria-label={t('timetable.of', { name: member.name })}
                className="flex flex-col items-center gap-3 rounded-3xl bg-white p-5 shadow-sm transition-transform focus-visible:outline-4 focus-visible:outline-orange-400 active:scale-95 motion-reduce:active:scale-100"
              >
                <Avatar name={member.name} color={member.color} src={member.avatar_url} size="lg" />
                <span className="text-2xl font-extrabold break-words text-slate-800">
                  {member.name}
                </span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </main>
  )
}

function ChildTimetable({ member, showBack }: { member: Member; showBack: boolean }) {
  const { t } = useTranslation()
  const [offset, setOffset] = useState(0)
  const plan = useTimetable(member.id, offset)
  const data = plan.data

  return (
    <main className="flex flex-1 flex-col gap-4 p-4 sm:p-6">
      <header className="flex flex-wrap items-center gap-4">
        {showBack && (
          <Link
            to="/timetable"
            aria-label={t('timetable.back')}
            className="flex size-16 shrink-0 items-center justify-center rounded-3xl bg-white shadow-sm hover:bg-orange-100 focus-visible:outline-4 focus-visible:outline-orange-400"
          >
            <BackIcon className="size-10" aria-hidden="true" />
          </Link>
        )}
        <Avatar name={member.name} color={member.color} src={member.avatar_url} />
        <h1 className="flex min-w-0 flex-1 items-center gap-3 text-3xl font-extrabold break-words text-slate-800">
          <BackpackIcon className="size-10 shrink-0" aria-hidden="true" />
          {t('timetable.of', { name: member.name })}
        </h1>
        <div className="flex gap-2">
          <Button
            variant="secondary"
            aria-label={t('calendar.previous_week')}
            title={t('calendar.previous_week')}
            onClick={() => setOffset(offset - 1)}
            className="px-4"
          >
            <LeftIcon className="size-8" aria-hidden="true" />
          </Button>
          {offset !== 0 && (
            <Button variant="secondary" onClick={() => setOffset(0)}>
              {t('calendar.this_week')}
            </Button>
          )}
          <Button
            variant="secondary"
            aria-label={t('calendar.next_week')}
            title={t('calendar.next_week')}
            onClick={() => setOffset(offset + 1)}
            className="px-4"
          >
            <RightIcon className="size-8" aria-hidden="true" />
          </Button>
        </div>
      </header>
      {plan.isPending ? (
        <p role="status" className="text-xl text-slate-600">
          {t('common.loading')}
        </p>
      ) : !data ? (
        <div className="flex flex-col items-start gap-4">
          <Alert>{errorMessage(t, plan.error)}</Alert>
          <Button onClick={() => void plan.refetch()}>{t('actions.retry')}</Button>
        </div>
      ) : (
        <Week plan={data} member={member} />
      )}
    </main>
  )
}

function Week({ plan, member }: { plan: Timetable; member: Member }) {
  const { t, i18n } = useTranslation()
  const language = i18n.resolvedLanguage ?? i18n.language
  const tokens = colorTokens(member.color)
  // Montag bis Freitag; Samstag und Sonntag nur, wenn dort etwas steht.
  const days = plan.days.filter((day, index) => index < 5 || day.lessons.length > 0)
  const empty = days.every((day) => day.lessons.length === 0)
  const now = useNow(30 * 1000).getTime()

  if (empty) return <p className="text-xl text-slate-600">{t('timetable.empty')}</p>
  return (
    <div className="overflow-x-auto pb-2">
      <ol
        className="grid min-w-[44rem] gap-3"
        style={{ gridTemplateColumns: `repeat(${days.length}, minmax(0, 1fr))` }}
      >
        {days.map((day) => {
          const today = day.date === plan.today
          const weekday = (new Date(`${day.date}T12:00:00Z`).getUTCDay() + 6) % 7
          return (
            <li
              key={day.date}
              aria-label={`${weekdayName(language, weekday, 'long')}, ${formatDate(language, day.date)}`}
              aria-current={today ? 'date' : undefined}
              className="flex flex-col gap-2 rounded-3xl bg-white p-3 shadow-sm"
              style={today ? { boxShadow: `inset 0 0 0 4px ${tokens.main}` } : undefined}
            >
              <p className="text-center">
                <span className="block text-2xl font-extrabold text-slate-800">
                  {weekdayName(language, weekday, 'short')}
                </span>
                <span className="text-base text-slate-500">{formatDate(language, day.date)}</span>
              </p>
              {day.lessons.length === 0 ? (
                <p className="py-4 text-center text-base text-slate-400">{t('timetable.free')}</p>
              ) : (
                <ul className="flex flex-col gap-2">
                  {day.lessons.map((lesson) => (
                    <LessonCard
                      key={lesson.key}
                      lesson={lesson}
                      timeZone={plan.timezone}
                      current={
                        !lesson.all_day &&
                        new Date(lesson.start).getTime() <= now &&
                        now < new Date(lesson.end).getTime()
                      }
                      color={tokens.main}
                      strong={tokens.strong}
                      soft={tokens.soft}
                    />
                  ))}
                </ul>
              )}
            </li>
          )
        })}
      </ol>
    </div>
  )
}

function LessonCard({
  lesson,
  timeZone,
  current,
  color,
  strong,
  soft,
}: {
  lesson: Lesson
  timeZone: string
  current: boolean
  color: string
  strong: string
  soft: string
}) {
  const { t, i18n } = useTranslation()
  const time = new Intl.DateTimeFormat(i18n.resolvedLanguage ?? i18n.language, {
    hour: '2-digit',
    minute: '2-digit',
    timeZone,
  })
  return (
    <li
      data-testid="lesson"
      aria-current={current ? 'true' : undefined}
      className="flex flex-col gap-1 rounded-2xl p-3"
      style={{
        backgroundColor: current ? soft : '#f8fafc',
        boxShadow: current ? `inset 0 0 0 3px ${color}` : undefined,
      }}
    >
      <span className="flex items-center gap-2">
        {lesson.icon && <TaskIcon icon={lesson.icon} className="size-9 shrink-0" />}
        <span className="min-w-0 text-lg leading-tight font-bold break-words text-slate-800">
          {lesson.title ?? t('calendar.untitled')}
        </span>
      </span>
      {!lesson.all_day && (
        <span className="text-base text-slate-600 tabular-nums">
          {time.format(new Date(lesson.start))}–{time.format(new Date(lesson.end))}
        </span>
      )}
      {lesson.location && <span className="text-base text-slate-500">{lesson.location}</span>}
      {current && (
        <span className="text-base font-extrabold" style={{ color: strong }}>
          {t('timetable.now')}
        </span>
      )}
    </li>
  )
}
