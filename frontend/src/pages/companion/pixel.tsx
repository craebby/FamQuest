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

const MUNCH = 'animate-pet-munch'

interface PetProps {
  species: Species
  stage: Exclude<Stage, 'egg'>
  mood: 'sleepy' | 'hungry' | 'happy' | 'party'
  /** Moment-Bewegung wie beim Emoji-Tier (Fressen, Kunststück, Streicheln); wechselt mit actionKey. */
  motion?: string
  actionKey?: number
  /** Lieblingsfutter, das beim Fressen vor dem Maul liegt. */
  food: ComponentType<SVGProps<SVGSVGElement>>
}

/**
 * Das Pixel-Tier auf seiner Wiese: Immer von der Seite gesehen, so wirken die Tiere des
 * Packs am besten. Es spaziert herum und setzt sich zwischendurch hin, wartet still, wenn es Hunger
 * hat, schläft, wenn heute nichts zu tun ist, und tanzt vor Freude, wenn
 * alles erledigt ist. Fressen, Streicheln und Kunststücke spielen die passende Animation.
 */
export function PixelPet({ species, stage, mood, motion, actionKey, food: Food }: PetProps) {
  const [x, setX] = useState(50)
  const [facing, setFacing] = useState<Facing>('right')
  const [walkMs, setWalkMs] = useState(0)
  const [resting, setResting] = useState<'idle' | 'sit'>('idle')
  // Die Moment-Bewegung läuft, bis ihr Zeitgeber sie als erledigt markiert.
  const [doneKey, setDoneKey] = useState<number | undefined>(undefined)
  const acting: PixelAnimation | null =
    motion && doneKey !== actionKey ? (motion === MUNCH ? 'eat' : 'happy') : null
  const roams = mood === 'happy' && acting === null

  // Moment-Bewegung: Fressen bzw. Freuen, danach wieder wie vorher.
  useEffect(() => {
    if (!motion) return
    const timer = window.setTimeout(() => setDoneKey(actionKey), motion === MUNCH ? 2000 : 1500)
    return () => window.clearTimeout(timer)
  }, [motion, actionKey])

  // Spazieren: alle paar Sekunden ein neues Ziel auf der Wiese.
  const position = useRef(50)
  useEffect(() => {
    if (!roams || reducedMotion()) return
    let timer: number
    const step = () => {
      const target = 28 + Math.random() * 44
      const ms = Math.abs(target - position.current) * 70
      setFacing(target < position.current ? 'left' : 'right')
      position.current = target
      setWalkMs(ms)
      setX(target)
      timer = window.setTimeout(() => {
        setWalkMs(0)
        setResting(Math.random() < 0.35 ? 'sit' : 'idle')
        timer = window.setTimeout(step, 3000 + Math.random() * 4000)
      }, ms)
    }
    timer = window.setTimeout(step, 2500)
    return () => {
      window.clearTimeout(timer)
      // Unterbrochen (z. B. zum Fressen): stehen bleiben statt weiterzulaufen.
      setWalkMs(0)
    }
  }, [roams])

  const animation: PixelAnimation =
    acting ??
    (mood === 'sleepy'
      ? 'sleep'
      : mood === 'party'
        ? 'happy'
        : mood === 'hungry'
          ? 'idle'
          : walkMs > 0
            ? 'walk'
            : resting)
  const look: Facing = animation === 'walk' ? facing : restingFacing(species, facing)
  const width = PIXEL_SIZE[stage] * pixelScale(species, stage)
  const trick = motion && motion !== MUNCH ? motion : ''

  return (
    <div
      data-testid="pixel-pet"
      data-animation={animation}
      className="absolute bottom-[6%]"
      style={{
        left: `${x}%`,
        width: `${width}%`,
        transform: 'translate(-50%, 24%)',
        transition: walkMs > 0 ? `left ${walkMs}ms linear` : undefined,
      }}
    >
      <div key={actionKey} className={`relative origin-bottom ${trick}`}>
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
