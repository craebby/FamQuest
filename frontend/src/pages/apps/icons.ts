import PaletteIcon from '~icons/fluent-emoji-flat/artist-palette'
import CameraIcon from '~icons/fluent-emoji-flat/camera'
import HorseIcon from '~icons/fluent-emoji-flat/horse-face'
import LabelIcon from '~icons/fluent-emoji-flat/label'
import MemoIcon from '~icons/fluent-emoji-flat/memo'
import PrinterIcon from '~icons/fluent-emoji-flat/printer'
import ReceiptIcon from '~icons/fluent-emoji-flat/receipt'
import SparklesIcon from '~icons/fluent-emoji-flat/sparkles'
import TeddyIcon from '~icons/fluent-emoji-flat/teddy-bear'
import UnicornIcon from '~icons/fluent-emoji-flat/unicorn'
import type { ComponentType, SVGProps } from 'react'

import type { PrintAppIcon } from '../../api/integrations'

/** Symbol einer Druck-App: am Display erkennen Kinder sie daran (z. B. Pferd für Pferdekarten). */
export const APP_ICONS: Record<PrintAppIcon, ComponentType<SVGProps<SVGSVGElement>>> = {
  printer: PrinterIcon,
  label: LabelIcon,
  receipt: ReceiptIcon,
  'horse-face': HorseIcon,
  unicorn: UnicornIcon,
  'teddy-bear': TeddyIcon,
  'artist-palette': PaletteIcon,
  camera: CameraIcon,
  memo: MemoIcon,
  sparkles: SparklesIcon,
}

/** Adresse der Seite einer Druck-App (gezählt ab 1). */
export const appPath = (index: number) => `/apps/${index + 1}`
