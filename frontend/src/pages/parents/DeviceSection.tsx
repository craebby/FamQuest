import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link } from 'react-router'
import KitchenIcon from '~icons/fluent-emoji-flat/fork-and-knife-with-plate'
import LargeIcon from '~icons/fluent-emoji-flat/magnifying-glass-tilted-right'
import NormalIcon from '~icons/fluent-emoji-flat/desktop-computer'
import SmallIcon from '~icons/fluent-emoji-flat/mobile-phone'

import { Section, Switch } from '../../components/ui'
import { DISPLAY_SIZES, type DisplaySize, getDisplaySize, setDisplaySize } from '../../displaySize'
import {
  FRAME_IDLE_OPTIONS,
  type FrameIdleMinutes,
  getFrameIdleMinutes,
  setFrameIdleMinutes,
} from '../../frameIdle'
import { setEveningOnDevice, useEveningOnDevice } from '../../evening'
import { KITCHEN_PATH } from '../KitchenPage'
import { ChoiceTile, Field } from './formParts'

const SIZE_ICONS: Record<DisplaySize, typeof NormalIcon> = {
  small: SmallIcon,
  normal: NormalIcon,
  large: LargeIcon,
}

function readDisplay() {
  return {
    width: window.innerWidth,
    height: window.innerHeight,
    ratio: window.devicePixelRatio || 1,
    font: parseFloat(getComputedStyle(document.documentElement).fontSize) || 16,
  }
}

/** Was der Browser sieht; aktualisiert sich beim Drehen oder Ändern der Fenstergröße. */
function useDisplayInfo(size: DisplaySize) {
  const [info, setInfo] = useState(readDisplay)
  useEffect(() => {
    const update = () => setInfo(readDisplay())
    update()
    window.addEventListener('resize', update)
    return () => window.removeEventListener('resize', update)
  }, [size])
  return info
}

/**
 * Einstellungen, die nur für dieses Gerät gelten: Anzeigegröße, Bilderrahmen, Anzeige-Info; dazu
 * der Weg in die Küchenansicht.
 */
export function DeviceSection() {
  const { t, i18n } = useTranslation()
  const language = i18n.resolvedLanguage ?? i18n.language
  const [size, setSize] = useState<DisplaySize>(getDisplaySize)
  const info = useDisplayInfo(size)
  const [frameIdle, setFrameIdle] = useState<FrameIdleMinutes>(getFrameIdleMinutes)
  const evening = useEveningOnDevice()
  const number = (value: number) =>
    new Intl.NumberFormat(language, { maximumFractionDigits: 2 }).format(value)

  return (
    <Section title={t('device.section')}>
      <Field label={t('device.size')}>
        <p className="-mt-1 text-base text-slate-500">{t('device.size_hint')}</p>
        <div className="grid grid-cols-3 gap-3 sm:max-w-lg">
          {DISPLAY_SIZES.map((value) => {
            const Icon = SIZE_ICONS[value]
            return (
              <ChoiceTile
                key={value}
                name="display-size"
                checked={size === value}
                onChange={() => {
                  setDisplaySize(value)
                  setSize(value)
                }}
              >
                <Icon className="size-9" aria-hidden="true" />
                {t(`device.size_${value}`)}
              </ChoiceTile>
            )
          })}
        </div>
      </Field>
      <Field label={t('device.frame_idle')}>
        <p className="-mt-1 text-base text-slate-500">{t('device.frame_idle_hint')}</p>
        <div className="grid grid-cols-3 gap-3 sm:max-w-2xl sm:grid-cols-5">
          {FRAME_IDLE_OPTIONS.map((minutes) => (
            <ChoiceTile
              key={minutes}
              name="frame-idle"
              checked={frameIdle === minutes}
              onChange={() => {
                setFrameIdleMinutes(minutes)
                setFrameIdle(minutes)
              }}
            >
              {minutes === 0
                ? t('device.frame_idle_off')
                : t('device.frame_idle_minutes', { count: minutes })}
            </ChoiceTile>
          ))}
        </div>
      </Field>
      <Field label={t('evening.section')}>
        <p className="-mt-1 text-base text-slate-500">{t('device.evening_hint')}</p>
        <Switch
          checked={evening}
          onChange={setEveningOnDevice}
          label={t('device.evening')}
          showLabel
        />
      </Field>
      <Field label={t('kitchen.title')}>
        <p className="-mt-1 text-base text-slate-500">
          {t('kitchen.hint', { path: KITCHEN_PATH })}
        </p>
        <Link
          to={KITCHEN_PATH}
          className="inline-flex min-h-14 items-center gap-2 self-start rounded-2xl bg-orange-100 px-4 py-2 text-lg font-bold text-orange-800 hover:bg-orange-200 focus-visible:outline-4 focus-visible:outline-orange-400"
        >
          <KitchenIcon className="size-8" aria-hidden="true" />
          {t('kitchen.open')}
        </Link>
      </Field>
      <p className="text-base text-slate-600" data-testid="display-info">
        {t('device.info', {
          width: info.width,
          height: info.height,
          ratio: number(info.ratio),
          font: number(info.font),
        })}
      </p>
    </Section>
  )
}
