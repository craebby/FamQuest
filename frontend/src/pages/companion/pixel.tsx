import {
  type ComponentType,
  type CSSProperties,
  type SVGProps,
  useEffect,
  useRef,
  useState,
} from 'react'

import type { Species, Stage } from '../../api/companions'
import { SPECIES_ICONS, SPECIES_STYLE } from './icons'
import {
  type Facing,
  hasPixel,
  type PixelAnimation,
  PIXEL,
  pixelScale,
  restingFacing,
  reducedMotion,
  ROWS,
  sheetFor,
} from './pixelSheets'

/** Aktuelles Einzelbild einer Animation; bei „Bewegung reduzieren“ steht das erste still. */
function useFrame(animation: PixelAnimation, still: boolean): number {
  const { frames, ms } = PIXEL.animations[animation]
  const [frame, setFrame] = useState(0)
  useEffect(() => {
    if (still || reducedMotion()) return
    const timer = window.setInterval(() => setFrame((value) => (value + 1) % frames), ms)
    return () => window.clearInterval(timer)
  }, [animation, frames, ms, still])
  return frame % frames
}

interface SpriteProps {
  species: Species
  stage: Stage
  animation?: PixelAnimation
  facing?: Facing
  still?: boolean
  className?: string
  style?: CSSProperties
}

/** Das Tier als Pixel-Animation; füllt die Breite seines Platzes, quadratisch. */
export function PixelSprite({
  species,
  stage,
  animation = 'idle',
  facing = 'right',
  still = false,
  className = 'aspect-square w-full',
  style,
}: SpriteProps) {
  const frame = useFrame(animation, still)
  const sheet = sheetFor(species, stage)
  if (!sheet) return null
  const row =
    PIXEL.animations[animation].row * PIXEL.directions.length + PIXEL.directions.indexOf(facing)
  return (
    <div
      aria-hidden="true"
      className={className}
      style={{
        backgroundImage: `url(${sheet.url})`,
        backgroundSize: `${PIXEL.columns * 100}% ${ROWS * 100}%`,
        backgroundPosition: `${(frame / (PIXEL.columns - 1)) * 100}% ${(row / (ROWS - 1)) * 100}%`,
        imageRendering: 'pixelated',
        ...style,
      }}
    />
  )
}

/**
 * Das Tier als kleines Bild (Auswahl, Elternbereich, neben dem Kind): Pixel-Tier im Stand, für
 * Drache und Einhorn aus 1.6 weiter das Emoji. Das Pixel-Tier füllt sein Bild nicht ganz aus,
 * deshalb etwas größer gezeichnet.
 */
export function SpeciesIcon({
  species,
  stage = 'grown',
  animated = false,
  className = '',
}: {
  species: Species
  stage?: Stage
  animated?: boolean
  className?: string
}) {
  if (hasPixel(species)) {
    return (
      <span aria-hidden="true" className={`relative inline-block ${className}`}>
        <PixelSprite
          species={species}
          stage={stage === 'egg' ? 'baby' : stage}
          facing={restingFacing(species, 'right')}
          still={!animated}
          className="absolute"
          style={{ left: '-30%', top: '-45%', width: '160%', height: '160%' }}
        />
      </span>
    )
  }
  const Animal = SPECIES_ICONS[species as keyof typeof SPECIES_ICONS]
  return Animal ? (
    <Animal aria-hidden="true" className={className} style={SPECIES_STYLE[species]} />
  ) : null
}

/** Größe des Pixel-Tiers je Stufe (Breite des Bilds in Prozent der Bühne, für ein 64-px-Tier). */
const PIXEL_SIZE: Record<Exclude<Stage, 'egg'>, number> = {
  baby: 50,
  kid: 64,
  teen: 80,
  grown: 96,
}

/** Was das Pixel-Tier bei einer Moment-Bewegung tut: Animation, Bewegung des Bilds, Dauer. */
interface Choreo {
  animation: PixelAnimation
  /** CSS-Bewegung des ganzen Bilds (Hüpfen, Springen …), aus index.css. */
  css?: string
  /** Schnell hin und her drehen, alle so viele Millisekunden. */
  flip?: number
  /** Einmal quer über die Wiese rennen und zurück. */
  race?: boolean
  ms: number
}

const CHOREO: Record<string, Choreo> = {
  'animate-pet-munch': { animation: 'eat', ms: 2000 },
  // Pirouette: blitzschnell links, rechts, links …
  'animate-pet-spin': { animation: 'idle', flip: 140, ms: 1100 },
  'animate-pet-jump': { animation: 'happy', css: 'animate-pet-jump', ms: 1200 },
  // Tanzen zur Musik: freuen und im Takt umdrehen.
  'animate-pet-dance': { animation: 'happy', flip: 400, ms: 2400 },
  // Raketenflug wird zum Wettrennen über die Wiese.
  'animate-pet-rocket': { animation: 'run', race: true, ms: 2300 },
  'animate-pet-hop': { animation: 'happy', css: 'animate-pet-hop', ms: 1500 },
  'animate-pet-wiggle': { animation: 'happy', css: 'animate-pet-wiggle', ms: 1500 },
  'animate-pet-magic': { animation: 'happy', css: 'animate-pet-magic', ms: 2000 },
  'animate-pet-grow': { animation: 'happy', css: 'animate-pet-grow', ms: 1600 },
}
const DEFAULT_CHOREO: Choreo = { animation: 'happy', ms: 1500 }

/** Wo Spielzeug und Schlafplatz liegen (Mitte des Tiers, wenn es dort ist). */
const TOY_X = 24
const BED_X = 27

interface PetProps {
  species: Species
  stage: Exclude<Stage, 'egg'>
  mood: 'sleepy' | 'hungry' | 'happy' | 'party'
  /** Moment-Bewegung wie beim Emoji-Tier (Fressen, Kunststück, Streicheln); wechselt mit actionKey. */
  motion?: string
  actionKey?: number
  /** Lieblingsfutter, das beim Fressen vor dem Maul liegt. */
  food: ComponentType<SVGProps<SVGSVGElement>>
  /** Spielzeug liegt links auf der Wiese: Das Tier läuft ab und zu hin und spielt. */
  toy?: boolean
  onPlay?: () => void
  /** Schlafplatz links auf der Wiese: Dort schläft das Tier. */
  bed?: boolean
}

/**
 * Das Pixel-Tier auf seiner Wiese, meist von der Seite gesehen. Es spaziert herum, setzt sich
 * zwischendurch hin und spielt mit seinem Spielzeug, wartet still, wenn es Hunger hat, schläft
 * (auf seinem Schlafplatz), wenn heute nichts zu tun ist, und freut sich, wenn alles erledigt ist.
 * Fressen, Streicheln und Kunststücke haben je eine eigene Choreografie.
 */
export function PixelPet({
  species,
  stage,
  mood,
  motion,
  actionKey,
  food: Food,
  toy = false,
  onPlay,
  bed = false,
}: PetProps) {
  const [x, setX] = useState(50)
  const [facing, setFacing] = useState<Facing>('right')
  const [walkMs, setWalkMs] = useState(0)
  const [resting, setResting] = useState<'idle' | 'sit' | 'play'>('idle')
  const [flips, setFlips] = useState(0)
  // Die Moment-Bewegung läuft, bis ihr Zeitgeber sie als erledigt markiert.
  const [doneKey, setDoneKey] = useState<number | undefined>(undefined)
  const choreo = motion && doneKey !== actionKey ? (CHOREO[motion] ?? DEFAULT_CHOREO) : null
  const roams = mood === 'happy' && choreo === null
  const playRef = useRef(onPlay)
  useEffect(() => {
    playRef.current = onPlay
  }, [onPlay])

  // Moment-Bewegung: so lange wie ihre Choreografie, danach wieder wie vorher.
  useEffect(() => {
    if (!motion) return
    const ms = (CHOREO[motion] ?? DEFAULT_CHOREO).ms
    const timer = window.setTimeout(() => setDoneKey(actionKey), ms)
    return () => window.clearTimeout(timer)
  }, [motion, actionKey])

  // Umdrehen im Takt (Pirouette, Tanzen).
  const flip = choreo?.flip
  useEffect(() => {
    if (!flip || reducedMotion()) return
    const timer = window.setInterval(() => setFlips((value) => value + 1), flip)
    return () => window.clearInterval(timer)
  }, [flip, actionKey])

  // Spazieren: alle paar Sekunden ein neues Ziel auf der Wiese, ab und zu zum Spielzeug.
  const position = useRef(50)
  const race = choreo?.race ?? false
  useEffect(() => {
    if (!race || reducedMotion()) return
    // Wettrennen: nach rechts, ganz nach links, zurück zum Platz.
    const home = position.current
    const legs: [number, Facing, number][] = [
      [88, 'right', 0],
      [12, 'left', 600],
      [home, 'right', 1700],
    ]
    const timers = legs.map(([target, side, at], index) =>
      window.setTimeout(() => {
        const from = index === 0 ? home : legs[index - 1][0]
        setFacing(side)
        setWalkMs(Math.abs(target - from) * 14)
        setX(target)
      }, at),
    )
    timers.push(window.setTimeout(() => setWalkMs(0), 2300))
    return () => timers.forEach((timer) => window.clearTimeout(timer))
  }, [race, actionKey])

  useEffect(() => {
    if (!roams || reducedMotion()) return
    let timer: number
    const step = () => {
      const toToy = toy && Math.random() < 0.3
      const target = toToy ? TOY_X : 28 + Math.random() * 44
      const ms = Math.abs(target - position.current) * 70
      setFacing(toToy || target < position.current ? 'left' : 'right')
      position.current = target
      setWalkMs(ms)
      setX(target)
      timer = window.setTimeout(() => {
        setWalkMs(0)
        if (toToy) playRef.current?.()
        setResting(toToy ? 'play' : Math.random() < 0.35 ? 'sit' : 'idle')
        timer = window.setTimeout(
          () => {
            setResting('idle')
            step()
          },
          toToy ? 2500 : 3000 + Math.random() * 4000,
        )
      }, ms)
    }
    timer = window.setTimeout(step, 2500)
    return () => {
      window.clearTimeout(timer)
      // Unterbrochen (z. B. zum Fressen): stehen bleiben statt weiterzulaufen.
      setWalkMs(0)
      setResting('idle')
    }
  }, [roams, toy])

  const sleeping = choreo === null && mood === 'sleepy'
  const animation: PixelAnimation =
    choreo?.animation ??
    (sleeping
      ? 'sleep'
      : mood === 'party'
        ? 'happy'
        : mood === 'hungry'
          ? 'idle'
          : walkMs > 0
            ? 'walk'
            : resting === 'play'
              ? 'happy'
              : resting)
  const look: Facing = flip
    ? flips % 2 === 0
      ? 'left'
      : 'right'
    : animation === 'walk' || animation === 'run' || resting === 'play'
      ? facing
      : restingFacing(species, facing)
  const width = PIXEL_SIZE[stage] * pixelScale(species, stage)
  const left = sleeping && bed ? BED_X : x

  return (
    <div
      data-testid="pixel-pet"
      data-animation={animation}
      className="absolute bottom-[6%]"
      style={{
        left: `${left}%`,
        width: `${width}%`,
        transform: 'translate(-50%, 24%)',
        transition: walkMs > 0 ? `left ${walkMs}ms linear` : undefined,
      }}
    >
      <div key={actionKey} className={`relative origin-bottom ${choreo?.css ?? ''}`}>
        <PixelSprite species={species} stage={stage} animation={animation} facing={look} />
        {animation === 'eat' && (
          <Food
            aria-hidden="true"
            data-testid="pet-food"
            className="absolute bottom-[22%] w-[22%] animate-pop"
            style={{
              height: 'auto',
              ...(look === 'left'
                ? { left: '12%' }
                : look === 'right'
                  ? { right: '12%' }
                  : { left: '39%' }),
            }}
          />
        )}
      </div>
    </div>
  )
}

/** Ei im Pixel-Stil der Tiere; mit Rissen, sobald es versorgt wurde. */
const EGG = [
  '....oooo....',
  '...owwwwo...',
  '..owhwwwwo..',
  '.owhwwwwwwo.',
  '.owwwwwswwo.',
  'owwwwwwwwwwo',
  'owwswwwwwwwo',
  'owwwwwwwwswo',
  'owwwwwwwwwwo',
  'osswwwwwwwso',
  '.osswwwwwso.',
  '.ossswwssso.',
  '..oossssoo..',
  '....oooo....',
]
const EGG_COLORS: Record<string, string> = {
  o: '#6b4f3a',
  w: '#fdf4e3',
  h: '#ffffff',
  s: '#e8cfa6',
}
const CRACKS: [number, number][] = [
  [3, 6],
  [4, 7],
  [5, 6],
  [6, 7],
  [7, 6],
  [8, 7],
  [5, 5],
]

export function PixelEgg({ cracked, className = '' }: { cracked: boolean; className?: string }) {
  return (
    <svg
      viewBox={`0 0 ${EGG[0].length} ${EGG.length}`}
      shapeRendering="crispEdges"
      aria-hidden="true"
      data-testid="pixel-egg"
      className={className}
    >
      {EGG.flatMap((row, y) =>
        [...row].map((cell, x) =>
          EGG_COLORS[cell] ? (
            <rect key={`${x}-${y}`} x={x} y={y} width="1" height="1" fill={EGG_COLORS[cell]} />
          ) : null,
        ),
      )}
      {cracked &&
        CRACKS.map(([x, y]) => (
          <rect key={`c${x}-${y}`} x={x} y={y} width="1" height="1" fill={EGG_COLORS.o} />
        ))}
    </svg>
  )
}
