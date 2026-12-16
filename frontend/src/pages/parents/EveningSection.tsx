import { useTranslation } from 'react-i18next'
import SunsetIcon from '~icons/fluent-emoji-flat/sunset'

import { useMe } from '../../api/auth'
import { useEvening, useSaveEvening } from '../../api/evening'
import { Alert, Section, Switch } from '../../components/ui'
import { errorMessage } from '../../errors'

/** Abendmodus für die ganze Familie: ab Sonnenuntergang wärmer und gedimmt, jede Änderung sofort. */
export function EveningSection() {
  const { t, i18n } = useTranslation()
  const evening = useEvening()
  const save = useSaveEvening()
  const timeZone = useMe().data?.family.timezone
  const data = evening.data
  const time = (iso: string) =>
    new Intl.DateTimeFormat(i18n.resolvedLanguage ?? i18n.language, {
      hour: 'numeric',
      minute: '2-digit',
      timeZone,
    }).format(new Date(iso))

  return (
    <Section title={t('evening.section')}>
      <p className="-mt-1 text-base text-slate-500">{t('evening.hint')}</p>
      {evening.error ? <Alert>{errorMessage(t, evening.error)}</Alert> : null}
      {save.error ? <Alert>{errorMessage(t, save.error)}</Alert> : null}
      {data && (
        <div className="flex flex-col gap-2">
          <div className="flex items-center gap-3">
            <SunsetIcon className="size-8 shrink-0" aria-hidden="true" />
            <Switch
              checked={data.enabled}
              disabled={save.isPending}
              onChange={(enabled) => save.mutate(enabled)}
              label={t('evening.switch')}
              showLabel
            />
          </div>
          {data.enabled && (
            <p className="text-base text-slate-600">
              {data.active
                ? t('evening.active_until', { time: time(data.until) })
                : t('evening.starts_at', { time: time(data.until) })}
            </p>
          )}
        </div>
      )}
    </Section>
  )
}
