import type { Species, Stage } from '../../api/companions'
import data from './pixel/animals.json'

/**
 * Pixel-Tiere aus „Cozy Pixel Animals“ (CC0, scripts/pixel_animals.py): je Tier ein Sheet mit
 * Spalten = Einzelbilder, Zeilen = Animation × Richtung. Baby und Kind nutzen ein Jungtier, wo das
 * Pack eines hat (z. B. Pony fürs Pferd, Küken für den Pinguin).
 */
export const PIXEL = data
export type PixelAnimation = keyof typeof PIXEL.animations
export type Facing = 'down' | 'left' | 'right' | 'up'

const SHEETS = import.meta.glob<string>('./pixel/*.png', { eager: true, import: 'default' })
const ANIMALS: Record<string, { adult: Sheet; young?: Sheet }> = PIXEL.animals
export const ROWS = Object.keys(PIXEL.animations).length * PIXEL.directions.length

interface Sheet {
  frame: number
}

/** Diese Tiere wirken von vorn besser; beim Laufen sieht man sie trotzdem von der Seite. */
const FRONT: ReadonlySet<Species> = new Set<Species>(['penguin', 'owl', 'koala'])

/** Blickrichtung im Stand: von vorn oder von der Seite, je nachdem, wie das Tier am besten wirkt. */
export function restingFacing(species: Species, side: Facing): Facing {
  return FRONT.has(species) ? 'down' : side
}

export function hasPixel(species: Species): boolean {
  return species in ANIMALS
}

/** Sheet für die Stufe: Baby und Kind als Jungtier, sonst das ausgewachsene Tier. */
export function sheetFor(species: Species, stage: Stage): { url: string; frame: number } | null {
  const animal = ANIMALS[species]
  if (!animal) return null
  const young = (stage === 'baby' || stage === 'kid') && animal.young
  const url = SHEETS[`./pixel/${species}${young ? '-young' : ''}.png`]
  return url ? { url, frame: (young ? animal.young! : animal.adult).frame } : null
}

/** Ein großes Tier (64 px) wirkt neben einem kleinen (48 px) im Pack richtig groß. */
export function pixelScale(species: Species, stage: Stage): number {
  return (sheetFor(species, stage)?.frame ?? 64) / 64
}

export function reducedMotion(): boolean {
  return typeof window.matchMedia === 'function'
    ? window.matchMedia('(prefers-reduced-motion: reduce)').matches
    : false
}
