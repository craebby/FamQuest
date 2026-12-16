import PaletteIcon from '~icons/fluent-emoji-flat/artist-palette'
import ChartIcon from '~icons/fluent-emoji-flat/bar-chart'
import BooksIcon from '~icons/fluent-emoji-flat/books'
import ClapperIcon from '~icons/fluent-emoji-flat/clapper-board'
import CookIcon from '~icons/fluent-emoji-flat/cook'
import ComputerIcon from '~icons/fluent-emoji-flat/desktop-computer'
import GlobeIcon from '~icons/fluent-emoji-flat/globe-with-meridians'
import HouseIcon from '~icons/fluent-emoji-flat/house'
import MusicIcon from '~icons/fluent-emoji-flat/musical-notes'
import PuzzleIcon from '~icons/fluent-emoji-flat/puzzle-piece'
import RobotIcon from '~icons/fluent-emoji-flat/robot'
import TelevisionIcon from '~icons/fluent-emoji-flat/television'
import GameIcon from '~icons/fluent-emoji-flat/video-game'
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

import type { AppIcon } from '../../api/apps'

/** Symbol einer App: am Display erkennen Kinder sie daran (z. B. Pferd für Pferdekarten). */
export const APP_ICONS: Record<AppIcon, ComponentType<SVGProps<SVGSVGElement>>> = {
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
  'globe-with-meridians': GlobeIcon,
  house: HouseIcon,
  'desktop-computer': ComputerIcon,
  'bar-chart': ChartIcon,
  cook: CookIcon,
  books: BooksIcon,
  'clapper-board': ClapperIcon,
  television: TelevisionIcon,
  'musical-notes': MusicIcon,
  'video-game': GameIcon,
  'puzzle-piece': PuzzleIcon,
  robot: RobotIcon,
}

/** Adresse der Seite einer App (gezählt ab 1). */
export const appPath = (index: number) => `/apps/${index + 1}`
