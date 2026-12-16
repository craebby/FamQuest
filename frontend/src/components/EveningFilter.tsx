import { useEvening } from '../api/evening'
import { useEveningOnDevice } from '../evening'

/**
 * Abendmodus: eine warme, leicht dunkle Ebene über allem (auch über eingebetteten Seiten und
 * Fotos). Multiplizieren mit Orange nimmt vor allem Blau heraus; Tippen geht durch die Ebene.
 */
export function EveningFilter() {
  const evening = useEvening().data
  const onDevice = useEveningOnDevice()
  if (!evening?.enabled || !evening.active || !onDevice) return null
  return (
    <div
      aria-hidden="true"
      data-testid="evening-filter"
      className="pointer-events-none fixed inset-0 z-[100]"
    >
      <div className="absolute inset-0 bg-[rgb(255,138,40)] opacity-30 mix-blend-multiply" />
      <div className="absolute inset-0 bg-black opacity-15" />
    </div>
  )
}
