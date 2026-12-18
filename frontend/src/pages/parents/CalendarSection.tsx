import { useState, type ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import CheckIcon from '~icons/fluent-emoji-flat/check-mark-button'
import RefreshIcon from '~icons/fluent-emoji-flat/counterclockwise-arrows-button'
import BeachIcon from '~icons/fluent-emoji-flat/beach-with-umbrella'
import CalendarIcon from '~icons/fluent-emoji-flat/spiral-calendar'
import LinkIcon from '~icons/fluent-emoji-flat/link'
import AppleIcon from '~icons/fluent-emoji-flat/green-apple'
import BackpackIcon from '~icons/fluent-emoji-flat/backpack'
import WarningIcon from '~icons/fluent-emoji-flat/warning'

import {
  type Calendar,
  type CalendarConnection,
  type ColorRule,
  HOLIDAY_REGIONS,
  type HolidayRegion,
  type HolidaySettings,
  useAddFeed,
  useCalendarSettings,
  useConnectCalDav,
  useConnectGoogle,
  useDisconnectCalendar,
  useSetColorRules,
  useSetFamilyColor,
  useSetHolidays,
  useSyncCalendars,
  useUpdateCalendar,
} from '../../api/calendar'
import { type Member, useMembers } from '../../api/members'
import { Avatar } from '../../components/Avatar'
import { FamilyAvatar } from '../../components/FamilyAvatar'
import { Alert, Button, Section, Switch } from '../../components/ui'
import { errorMessage } from '../../errors'
import { COLOR_TOKENS, FAMILY_COLORS, type FamilyColor } from '../../memberColors'
import { GOOGLE_COLORS } from '../calendar/googleColors'
import { OwnerOption } from '../calendar/OwnerOption'

// Werte der Auswahl je Farbe; alle anderen sind Personen-Ids.
const DEFAULT_RULE = ''
const HIDE_RULE = 'hide'

/**
 * Google-Konten verbinden und trennen, Kalender per Link (ICS) abonnieren, Kalender auswählen und
 * einer Person oder der ganzen Familie zuordnen.
 */
export function CalendarSection({
  familyLanguage,
  onDisconnected,
}: {
  familyLanguage: string
  onDisconnected: (email: string) => void
}) {
  const { t } = useTranslation()
  const settings = useCalendarSettings()
  const members = useMembers().data ?? []
  const connect = useConnectGoogle()
  const disconnect = useDisconnectCalendar()
  const update = useUpdateCalendar()
  const setColorRules = useSetColorRules()
  const setFamilyColor = useSetFamilyColor()
  const sync = useSyncCalendars()
  const setHolidays = useSetHolidays()
  const addFeed = useAddFeed()
  const connectCalDav = useConnectCalDav()
  // Bundesländer gibt es nur für Deutschland; die Einstellung erscheint bei deutscher Familie.
  const german = familyLanguage === 'de'

  const data = settings.data
  // Abonnierte Stundenpläne stehen unter ihrem eigenen Kasten, nicht bei den Kalendern.
  const isTimetableFeed = (connection: CalendarConnection) =>
    connection.provider === 'ics' &&
    connection.calendars.length > 0 &&
    connection.calendars.every((calendar) => calendar.timetable)
  const calendarConnections = data?.connections.filter((c) => !isTimetableFeed(c)) ?? []
  const timetableFeeds = data?.connections.filter(isTimetableFeed) ?? []
  const connectionRow = (connection: CalendarConnection) => (
    <ConnectionRow
      key={connection.id}
      connection={connection}
      members={members}
      familyColor={data!.family_color}
      busy={connect.isPending || disconnect.isPending}
      updating={update.isPending || setColorRules.isPending}
      onReconnect={() => connect.mutate()}
      onDisconnect={() =>
        disconnect.mutate(connection.id, {
          onSuccess: () => onDisconnected(connection.account_email),
        })
      }
      onChange={(calendar, selected, memberId, timetable) =>
        update.mutate({ id: calendar.id, selected, memberId, timetable })
      }
      caldavBusy={connectCalDav.isPending}
      onCalDav={(input, done) => connectCalDav.mutate(input, { onSuccess: done })}
      onColorRules={(calendar, rules) => setColorRules.mutate({ id: calendar.id, rules })}
    />
  )
  const anySelected = data?.connections.some((c) => c.calendars.some((cal) => cal.selected))
  const errors = [
    settings,
    connect,
    disconnect,
    update,
    setColorRules,
    setFamilyColor,
    sync,
    setHolidays,
    addFeed,
    connectCalDav,
  ].filter((request) => request.isError)
  return (
    <Section title={t('calendar.section')}>
      {errors.map((request, index) => (
        <Alert key={index}>{errorMessage(t, request.error)}</Alert>
      ))}
      {data && german && (
        <HolidaySettingsForm
          value={data.holidays}
          disabled={setHolidays.isPending}
          onChange={(holidays) => setHolidays.mutate(holidays)}
        />
      )}
      {data && !data.configured && (
        <div className="flex flex-col gap-3">
          <p className="flex items-center gap-3 text-lg text-slate-600">
            <WarningIcon className="size-10 shrink-0" aria-hidden="true" />
            {t('calendar.not_configured')}
          </p>
          <RedirectUri uri={data.redirect_uri} />
        </div>
      )}
      {data?.configured && <p className="text-lg text-slate-600">{t('calendar.intro')}</p>}
      {data && calendarConnections.length > 0 && (
        <>
          <p className="text-lg font-bold text-slate-700">{t('calendar.calendars')}</p>
          <ul className="flex flex-col gap-4">{calendarConnections.map(connectionRow)}</ul>
          <FamilyColorPicker
            color={data.family_color}
            members={members}
            disabled={setFamilyColor.isPending}
            onChange={(color) => setFamilyColor.mutate(color)}
          />
        </>
      )}
      {data && (
        <div className="flex flex-wrap gap-3">
          {data.configured && (
            <Button disabled={connect.isPending} onClick={() => connect.mutate()}>
              <CalendarIcon className="size-8" aria-hidden="true" />
              {t('calendar.connect')}
            </Button>
          )}
          {anySelected && (
            <Button
              variant="secondary"
              disabled={sync.isPending}
              onClick={() => sync.mutate(undefined)}
            >
              <RefreshIcon className="size-8" aria-hidden="true" />
              {t('calendar.sync_now')}
            </Button>
          )}
        </div>
      )}
      {data && (
        <CalDavForm
          configured={data.feeds_configured}
          busy={connectCalDav.isPending}
          onConnect={(input, done) => connectCalDav.mutate(input, { onSuccess: done })}
        />
      )}
      {data && (
        <FeedForm
          configured={data.feeds_configured}
          members={members}
          familyColor={data.family_color}
          busy={addFeed.isPending}
          onAdd={(input, done) => addFeed.mutate(input, { onSuccess: done })}
        />
      )}
      {data && (
        <FeedForm
          timetable
          configured={data.feeds_configured}
          members={members}
          familyColor={data.family_color}
          busy={addFeed.isPending}
          onAdd={(input, done) => addFeed.mutate(input, { onSuccess: done })}
        >
          {timetableFeeds.length > 0 && (
            <ul className="flex flex-col gap-4" aria-label={t('calendar.timetable_feeds')}>
              {timetableFeeds.map(connectionRow)}
            </ul>
          )}
        </FeedForm>
      )}
      {data?.configured && (
        <details className="text-base text-slate-500">
          <summary className="cursor-pointer py-2">{t('calendar.setup_details')}</summary>
          <RedirectUri uri={data.redirect_uri} />
        </details>
      )}
    </Section>
  )
}

interface CalDavInput {
  url: string
  username: string
  password: string
}

const ICLOUD = 'https://caldav.icloud.com/'
const INPUT = 'min-h-12 rounded-xl border-2 border-slate-200 bg-white px-3 text-lg font-normal'

/**
 * iCloud verbinden: Apple-ID und ein app-spezifisches Passwort; unter „Anderer Server“ auch
 * Nextcloud und Co. Mit `fixedUser` nur ein neues Passwort für eine bestehende Verbindung.
 */
function CalDavForm({
  configured,
  busy,
  onConnect,
  fixedUser,
  serverUrl,
  onCancel,
}: {
  configured: boolean
  busy: boolean
  onConnect: (input: CalDavInput, done: () => void) => void
  fixedUser?: string
  serverUrl?: string | null
  onCancel?: () => void
}) {
  const { t } = useTranslation()
  const [username, setUsername] = useState(fixedUser ?? '')
  const [password, setPassword] = useState('')
  const [url, setUrl] = useState(serverUrl ?? ICLOUD)
  const renew = fixedUser !== undefined

  return (
    <form
      className="flex flex-col gap-4 rounded-2xl bg-slate-50 p-4"
      onSubmit={(event) => {
        event.preventDefault()
        onConnect({ url: url.trim(), username: username.trim(), password }, () => {
          setPassword('')
          if (!renew) setUsername('')
        })
      }}
    >
      {!renew && (
        <>
          <div className="flex items-center gap-3">
            <AppleIcon className="size-10 shrink-0" aria-hidden="true" />
            <p className="text-lg font-bold text-slate-800">{t('calendar.caldav_title')}</p>
          </div>
          <p className="text-base text-slate-600">{t('calendar.caldav_intro')}</p>
        </>
      )}
      {!configured ? (
        <p className="flex items-center gap-3 text-base font-semibold text-amber-800">
          <WarningIcon className="size-8 shrink-0" aria-hidden="true" />
          {t('calendar.feed_not_configured')}
        </p>
      ) : (
        <>
          {!renew && (
            <label className="flex flex-col gap-1.5 text-base font-bold text-slate-700">
              {t('calendar.caldav_user')}
              <input
                type="text"
                inputMode="email"
                required
                autoComplete="off"
                value={username}
                onChange={(event) => setUsername(event.target.value)}
                className={INPUT}
              />
            </label>
          )}
          <label className="flex flex-col gap-1.5 text-base font-bold text-slate-700">
            {t('calendar.caldav_password')}
            <input
              type="password"
              required
              autoComplete="new-password"
              value={password}
              placeholder="xxxx-xxxx-xxxx-xxxx"
              onChange={(event) => setPassword(event.target.value)}
              className={INPUT}
            />
          </label>
          {!renew && (
            <details className="text-base text-slate-600">
              <summary className="cursor-pointer py-2 font-bold">
                {t('calendar.caldav_other_server')}
              </summary>
              <label className="flex flex-col gap-1.5 font-bold text-slate-700">
                {t('calendar.caldav_url')}
                <input
                  type="text"
                  inputMode="url"
                  autoComplete="off"
                  spellCheck={false}
                  value={url}
                  onChange={(event) => setUrl(event.target.value)}
                  className={INPUT}
                />
              </label>
              <p className="mt-2">{t('calendar.caldav_other_hint')}</p>
            </details>
          )}
          <div className="flex flex-wrap gap-3">
            <Button type="submit" disabled={busy || password === '' || username.trim() === ''}>
              {!renew && <AppleIcon className="size-8" aria-hidden="true" />}
              {busy ? t('calendar.caldav_checking') : t('calendar.caldav_connect')}
            </Button>
            {onCancel && (
              <Button variant="secondary" onClick={onCancel}>
                {t('actions.cancel')}
              </Button>
            )}
          </div>
        </>
      )}
      {!renew && (
        <details className="text-base text-slate-600">
          <summary className="cursor-pointer py-2 font-bold">{t('calendar.caldav_help')}</summary>
          <p>{t('calendar.caldav_help_text')}</p>
        </details>
      )}
    </form>
  )
}

/**
 * Kalender per Link abonnieren. Mit `timetable` als Stundenplan eines Kindes: dann ohne
 * „Familie“, und die abonnierten Stundenpläne stehen als `children` darunter.
 */
function FeedForm({
  configured,
  members,
  familyColor,
  busy,
  onAdd,
  timetable = false,
  children,
}: {
  configured: boolean
  members: Member[]
  familyColor: FamilyColor
  busy: boolean
  onAdd: (
    input: { url: string; name: string; member_id: number | null; timetable: boolean },
    done: () => void,
  ) => void
  timetable?: boolean
  children?: ReactNode
}) {
  const { t } = useTranslation()
  const [url, setUrl] = useState('')
  const [name, setName] = useState('')
  // Beim Stundenplan zuerst die Kinder, vorgewählt das erste.
  const owners = timetable
    ? [...members].sort((a, b) => Number(b.role === 'child') - Number(a.role === 'child'))
    : members
  const firstOwner = timetable ? (owners[0]?.id ?? null) : null
  const [chosen, setOwner] = useState<number | null | undefined>(undefined)
  const owner = chosen === undefined ? firstOwner : chosen
  const prefix = timetable ? 'timetable_feed' : 'feed'
  const Icon = timetable ? BackpackIcon : LinkIcon

  return (
    <form
      className="flex flex-col gap-4 rounded-2xl bg-slate-50 p-4"
      onSubmit={(event) => {
        event.preventDefault()
        onAdd({ url: url.trim(), name: name.trim(), member_id: owner, timetable }, () => {
          setUrl('')
          setName('')
          setOwner(undefined)
        })
      }}
    >
      <div className="flex items-center gap-3">
        <Icon className="size-10 shrink-0" aria-hidden="true" />
        <p className="text-lg font-bold text-slate-800">{t(`calendar.${prefix}_title`)}</p>
      </div>
      <p className="text-base text-slate-600">{t(`calendar.${prefix}_intro`)}</p>
      {!configured ? (
        <p className="flex items-center gap-3 text-base font-semibold text-amber-800">
          <WarningIcon className="size-8 shrink-0" aria-hidden="true" />
          {t('calendar.feed_not_configured')}
        </p>
      ) : (
        <>
          <label className="flex flex-col gap-1.5 text-base font-bold text-slate-700">
            {t(`calendar.${prefix}_url`)}
            <input
              type="text"
              inputMode="url"
              required
              autoComplete="off"
              spellCheck={false}
              value={url}
              placeholder="webcal://…"
              onChange={(event) => setUrl(event.target.value)}
              className="min-h-12 rounded-xl border-2 border-slate-200 bg-white px-3 text-lg font-normal"
            />
          </label>
          <label className="flex flex-col gap-1.5 text-base font-bold text-slate-700">
            {t('calendar.feed_name')}
            <input
              type="text"
              maxLength={255}
              value={name}
              placeholder={t(`calendar.${prefix}_name_placeholder`)}
              onChange={(event) => setName(event.target.value)}
              className="min-h-12 rounded-xl border-2 border-slate-200 bg-white px-3 text-lg font-normal"
            />
          </label>
          <fieldset className="flex flex-col gap-2">
            <legend className="mb-1.5 text-base font-bold text-slate-700">
              {t(timetable ? 'calendar.timetable_feed_for' : 'calendar.belongs_to')}
            </legend>
            <div className="flex flex-wrap gap-2">
              {!timetable && (
                <OwnerOption
                  name={`${prefix}-owner`}
                  label={t('calendar.family')}
                  checked={owner === null}
                  onSelect={() => setOwner(null)}
                >
                  <FamilyAvatar color={familyColor} size="xs" />
                </OwnerOption>
              )}
              {owners.map((member) => (
                <OwnerOption
                  key={member.id}
                  name={`${prefix}-owner`}
                  label={member.name}
                  checked={owner === member.id}
                  onSelect={() => setOwner(member.id)}
                >
                  <Avatar
                    name={member.name}
                    color={member.color}
                    src={member.avatar_url}
                    size="xs"
                  />
                </OwnerOption>
              ))}
            </div>
          </fieldset>
          <div>
            <Button
              type="submit"
              disabled={busy || url.trim() === '' || (timetable && owner === null)}
            >
              <Icon className="size-8" aria-hidden="true" />
              {busy ? t('calendar.feed_adding') : t('calendar.feed_add')}
            </Button>
          </div>
        </>
      )}
      <details className="text-base text-slate-600">
        <summary className="cursor-pointer py-2 font-bold">{t('calendar.feed_help')}</summary>
        {timetable ? (
          <p>
            <strong>Untis:</strong> {t('calendar.feed_help_untis')}
          </p>
        ) : (
          <p>
            <strong>iCloud:</strong> {t('calendar.feed_help_icloud')}
          </p>
        )}
      </details>
      {children}
    </form>
  )
}

function RedirectUri({ uri }: { uri: string }) {
  const { t } = useTranslation()
  return (
    <p className="text-base text-slate-500">
      {t('calendar.redirect_uri')}{' '}
      <code className="rounded-lg bg-slate-100 px-2 py-1 break-all text-slate-700">{uri}</code>
    </p>
  )
}

function ConnectionRow({
  connection,
  members,
  familyColor,
  busy,
  updating,
  onReconnect,
  onDisconnect,
  onChange,
  onColorRules,
  caldavBusy,
  onCalDav,
}: {
  connection: CalendarConnection
  members: Member[]
  familyColor: FamilyColor
  busy: boolean
  updating: boolean
  onReconnect: () => void
  onDisconnect: () => void
  onChange: (
    calendar: Calendar,
    selected: boolean,
    memberId: number | null,
    timetable?: boolean,
  ) => void
  onColorRules: (calendar: Calendar, rules: ColorRule[]) => void
  caldavBusy: boolean
  onCalDav: (input: CalDavInput, done: () => void) => void
}) {
  const { t } = useTranslation()
  const [confirming, setConfirming] = useState(false)
  const [renewing, setRenewing] = useState(false)
  const ok = connection.status === 'ok'
  const feed = connection.provider === 'ics'
  const dav = connection.provider === 'caldav'
  const google = connection.provider === 'google'
  const StatusIcon = !ok ? WarningIcon : feed ? LinkIcon : dav ? AppleIcon : CheckIcon

  return (
    <li
      className={`flex flex-col gap-3 rounded-2xl p-4 ${ok ? 'bg-slate-50' : 'bg-amber-50'}`}
      data-testid="calendar-connection"
    >
      <div className="flex items-center gap-3">
        <StatusIcon className="size-10 shrink-0" aria-hidden="true" />
        <div className="min-w-0">
          <p className="truncate text-lg font-semibold text-slate-800">
            {connection.account_email}
          </p>
          <p className={`text-base ${ok ? 'text-slate-500' : 'font-semibold text-amber-800'}`}>
            {t(
              !ok
                ? dav
                  ? 'calendar.caldav_reconnect'
                  : 'calendar.status_reconnect'
                : feed
                  ? connection.calendars.every((calendar) => calendar.timetable) &&
                    connection.calendars.length > 0
                    ? 'calendar.timetable_feed_status'
                    : 'calendar.feed_status'
                  : 'calendar.status_ok',
            )}
          </p>
        </div>
      </div>
      {connection.calendars.length === 0 ? (
        ok && <p className="text-base text-slate-500">{t('calendar.no_calendars')}</p>
      ) : (
        <ul className="flex flex-col gap-3">
          {connection.calendars.map((calendar) => (
            <CalendarRow
              key={calendar.id}
              calendar={calendar}
              members={members}
              familyColor={familyColor}
              disabled={updating}
              colors={google}
              onChange={(selected, memberId, timetable) =>
                onChange(calendar, selected, memberId, timetable)
              }
              onColorRules={(rules) => onColorRules(calendar, rules)}
            />
          ))}
        </ul>
      )}
      {ok && google && !connection.can_write && (
        <p className="text-base font-semibold text-amber-800">{t('calendar.write_missing')}</p>
      )}
      {dav && renewing && (
        <CalDavForm
          configured
          busy={caldavBusy}
          fixedUser={connection.account_email}
          serverUrl={connection.server_url}
          onConnect={(input, done) =>
            onCalDav(input, () => {
              setRenewing(false)
              done()
            })
          }
          onCancel={() => setRenewing(false)}
        />
      )}
      {confirming ? (
        <div className="flex flex-col gap-3 rounded-2xl bg-red-50 p-4">
          <p className="text-lg font-semibold text-red-800">
            {t(feed ? 'calendar.feed_remove_confirm' : 'calendar.disconnect_confirm', {
              email: connection.account_email,
            })}
          </p>
          <div className="flex flex-wrap gap-3">
            <Button variant="danger" disabled={busy} onClick={onDisconnect}>
              {t(feed ? 'calendar.feed_remove' : 'calendar.disconnect')}
            </Button>
            <Button variant="secondary" onClick={() => setConfirming(false)}>
              {t('actions.cancel')}
            </Button>
          </div>
        </div>
      ) : (
        <div className="flex flex-wrap gap-3">
          {google && (!ok || !connection.can_write) && (
            <Button disabled={busy} onClick={onReconnect}>
              {t('calendar.reconnect')}
            </Button>
          )}
          {dav && !renewing && (
            <Button variant={ok ? 'secondary' : 'primary'} onClick={() => setRenewing(true)}>
              {t('calendar.caldav_new_password')}
            </Button>
          )}
          <Button variant="secondary" disabled={busy} onClick={() => setConfirming(true)}>
            {t(feed ? 'calendar.feed_remove' : 'calendar.disconnect')}
          </Button>
        </div>
      )}
    </li>
  )
}

function CalendarRow({
  calendar,
  members,
  familyColor,
  disabled,
  colors,
  onChange,
  onColorRules,
}: {
  calendar: Calendar
  members: Member[]
  familyColor: FamilyColor
  disabled: boolean
  /** Terminfarben gibt es nur bei Google, nicht bei Abos. */
  colors: boolean
  onChange: (selected: boolean, memberId: number | null, timetable?: boolean) => void
  onColorRules: (rules: ColorRule[]) => void
}) {
  const { t } = useTranslation()
  const owner = members.find((member) => member.id === calendar.member_id)
  const ownerColor = owner?.color ?? familyColor

  return (
    <li
      className="flex flex-col gap-3 rounded-2xl bg-white p-4 ring-2 ring-slate-100"
      style={
        calendar.selected ? { boxShadow: `inset 6px 0 0 ${COLOR_TOKENS[ownerColor].main}` } : {}
      }
      data-testid="calendar"
    >
      <div className="flex items-center gap-3">
        <Switch
          checked={calendar.selected}
          disabled={disabled}
          label={t('calendar.show', { name: calendar.name })}
          onChange={(selected) => onChange(selected, calendar.member_id)}
        />
        <div className="min-w-0">
          <p className="text-lg font-semibold break-words text-slate-800">{calendar.name}</p>
          {calendar.primary && <p className="text-base text-slate-500">{t('calendar.primary')}</p>}
        </div>
      </div>
      {calendar.selected && (
        <>
          <fieldset className="flex flex-col gap-2">
            <legend className="mb-1.5 text-base font-bold text-slate-700">
              {t('calendar.belongs_to')}
            </legend>
            <div className="flex flex-wrap gap-2">
              <OwnerOption
                name={`owner-${calendar.id}`}
                label={t('calendar.family')}
                checked={calendar.member_id === null}
                disabled={disabled}
                onSelect={() => onChange(true, null)}
              >
                <FamilyAvatar color={familyColor} size="xs" />
              </OwnerOption>
              {members.map((member) => (
                <OwnerOption
                  key={member.id}
                  name={`owner-${calendar.id}`}
                  label={member.name}
                  checked={calendar.member_id === member.id}
                  disabled={disabled}
                  onSelect={() => onChange(true, member.id)}
                >
                  <Avatar
                    name={member.name}
                    color={member.color}
                    src={member.avatar_url}
                    size="xs"
                  />
                </OwnerOption>
              ))}
            </div>
          </fieldset>
          {calendar.member_id !== null && (
            <div className="flex items-center gap-3">
              <Switch
                checked={calendar.timetable}
                disabled={disabled}
                label={t('calendar.timetable_switch', { name: calendar.name })}
                onChange={(timetable) => onChange(true, calendar.member_id, timetable)}
              />
              <BackpackIcon className="size-8 shrink-0" aria-hidden="true" />
              <div className="min-w-0">
                <p className="text-base font-bold text-slate-700">{t('calendar.timetable')}</p>
                <p className="text-base text-slate-500">{t('calendar.timetable_hint')}</p>
              </div>
            </div>
          )}
          {colors && (
            <ColorRules
              calendar={calendar}
              members={members}
              disabled={disabled}
              onChange={onColorRules}
            />
          )}
          <SyncState calendar={calendar} />
        </>
      )}
    </li>
  )
}

function ColorRules({
  calendar,
  members,
  disabled,
  onChange,
}: {
  calendar: Calendar
  members: Member[]
  disabled: boolean
  onChange: (rules: ColorRule[]) => void
}) {
  const { t } = useTranslation()
  const rules = new Map(calendar.color_rules.map((rule) => [rule.color_id, rule.member_id]))

  const change = (colorId: string, value: string) => {
    const others = calendar.color_rules.filter((rule) => rule.color_id !== colorId)
    if (value === DEFAULT_RULE) return onChange(others)
    const memberId = value === HIDE_RULE ? null : Number(value)
    onChange([...others, { color_id: colorId, member_id: memberId }])
  }

  return (
    <details className="text-base text-slate-700">
      <summary className="cursor-pointer py-2 font-bold">{t('calendar.colors_title')}</summary>
      <p className="mb-3 text-slate-500">{t('calendar.colors_hint')}</p>
      <ul className="flex flex-col gap-2">
        {GOOGLE_COLORS.map(({ id, hex }) => {
          const name = t(`calendar.google_colors.${id}`)
          const rule = rules.get(id)
          return (
            <li key={id} className="flex items-center gap-3">
              <span
                className="size-8 shrink-0 rounded-full"
                style={{ backgroundColor: hex }}
                aria-hidden="true"
              />
              <span className="min-w-28 font-semibold">{name}</span>
              <select
                aria-label={t('calendar.color_for', { color: name, name: calendar.name })}
                value={rule === undefined ? DEFAULT_RULE : rule === null ? HIDE_RULE : rule}
                disabled={disabled}
                onChange={(event) => change(id, event.target.value)}
                className="min-h-12 min-w-0 flex-1 rounded-2xl border-2 border-slate-200 bg-white px-3 text-base outline-none focus:border-orange-400"
              >
                <option value={DEFAULT_RULE}>{t('calendar.color_default')}</option>
                {members.map((member) => (
                  <option key={member.id} value={member.id}>
                    {member.name}
                  </option>
                ))}
                <option value={HIDE_RULE}>{t('calendar.color_hide')}</option>
              </select>
            </li>
          )
        })}
      </ul>
    </details>
  )
}

function SyncState({ calendar }: { calendar: Calendar }) {
  const { t, i18n } = useTranslation()
  if (calendar.sync_error) {
    return (
      <p className="flex items-center gap-2 text-base font-semibold text-amber-800">
        <WarningIcon className="size-6 shrink-0" aria-hidden="true" />
        {errorMessage(t, calendar.sync_error)}
      </p>
    )
  }
  if (!calendar.synced_at) {
    return (
      <p role="status" className="text-base text-slate-500">
        {t('calendar.loading')}
      </p>
    )
  }
  const time = new Intl.DateTimeFormat(i18n.resolvedLanguage ?? i18n.language, {
    dateStyle: 'short',
    timeStyle: 'short',
  }).format(new Date(calendar.synced_at))
  return <p className="text-base text-slate-500">{t('calendar.synced_at', { time })}</p>
}

function FamilyColorPicker({
  color,
  members,
  disabled,
  onChange,
}: {
  color: FamilyColor
  members: Member[]
  disabled: boolean
  onChange: (color: FamilyColor) => void
}) {
  const { t } = useTranslation()
  const takenBy = new Map<string, string>(members.map((member) => [member.color, member.name]))
  return (
    <fieldset className="flex flex-col gap-2">
      <legend className="mb-1.5 flex items-center gap-3 text-base font-bold text-slate-700">
        <FamilyAvatar color={color} size="sm" />
        <span>
          {t('calendar.family_color')}
          <span className="block font-normal text-slate-500">
            {t('calendar.family_color_hint')}
          </span>
        </span>
      </legend>
      <div className="flex flex-wrap gap-3">
        {FAMILY_COLORS.map((value) => {
          const owner = takenBy.get(value)
          const tokens = COLOR_TOKENS[value]
          const colorName = t(`colors.${value}`)
          const label = owner
            ? t('calendar.color_taken_by', { color: colorName, name: owner })
            : colorName
          return (
            <label key={value} className={owner ? 'cursor-not-allowed' : 'cursor-pointer'}>
              <input
                type="radio"
                name="family-color"
                value={value}
                checked={color === value}
                disabled={disabled || owner !== undefined}
                onChange={() => onChange(value)}
                aria-label={label}
                className="peer sr-only"
              />
              <span
                className="flex size-14 items-center justify-center rounded-full ring-offset-4 peer-checked:ring-4 peer-checked:ring-slate-800 peer-focus-visible:outline-4 peer-focus-visible:outline-offset-8 peer-focus-visible:outline-orange-400 peer-disabled:opacity-25"
                style={{ backgroundColor: tokens.main, color: tokens.onMain }}
                title={label}
              >
                {color === value && <CheckIcon className="size-7" aria-hidden="true" />}
              </span>
            </label>
          )
        })}
      </div>
    </fieldset>
  )
}

function HolidaySettingsForm({
  value,
  disabled,
  onChange,
}: {
  value: HolidaySettings
  disabled: boolean
  onChange: (value: HolidaySettings) => void
}) {
  const { t } = useTranslation()
  const regionId = 'holiday-region'
  return (
    <div className="flex flex-col gap-3 rounded-2xl bg-stone-50 p-4" data-testid="holiday-settings">
      <p className="flex items-center gap-3 text-lg font-bold text-slate-700">
        <BeachIcon className="size-8 shrink-0" aria-hidden="true" />
        {t('calendar.holidays_title')}
      </p>
      <p className="text-base text-slate-500">{t('calendar.holidays_intro')}</p>
      <div className="flex flex-col gap-1.5">
        <label htmlFor={regionId} className="text-base font-bold text-slate-700">
          {t('calendar.region')}
        </label>
        <select
          id={regionId}
          value={value.region ?? ''}
          disabled={disabled}
          onChange={(event) =>
            onChange({ ...value, region: (event.target.value || null) as HolidayRegion | null })
          }
          className="min-h-14 rounded-2xl border-2 border-slate-200 bg-white px-4 text-lg outline-none focus:border-orange-400"
        >
          <option value="">{t('calendar.region_none')}</option>
          {[...HOLIDAY_REGIONS]
            .map((code) => ({ code, name: t(`regions.${code}`) }))
            .sort((a, b) => a.name.localeCompare(b.name))
            .map(({ code, name }) => (
              <option key={code} value={code}>
                {name}
              </option>
            ))}
        </select>
      </div>
      {value.region && (
        <div className="flex flex-col gap-1">
          <Switch
            checked={value.public}
            disabled={disabled}
            showLabel
            label={t('calendar.show_public_holidays')}
            onChange={(checked) => onChange({ ...value, public: checked })}
          />
          <Switch
            checked={value.school}
            disabled={disabled}
            showLabel
            label={t('calendar.show_school_holidays')}
            onChange={(checked) => onChange({ ...value, school: checked })}
          />
        </div>
      )}
    </div>
  )
}
