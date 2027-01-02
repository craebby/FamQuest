import { useEffect, useRef } from 'react'

// `blur`: Ein Tipp in eine eingebettete Seite (Druck-App, Mealie) nimmt dem Fenster den Fokus; mehr
// verrät der Rahmen nicht, es zählt aber als Eingabe.
const ACTIVITY_EVENTS = ['pointerdown', 'keydown', 'wheel', 'touchstart', 'blur'] as const

/** Ruft `onIdle` auf, wenn so lange keine Eingabe erfolgt ist; `null` schaltet das ab. */
export function useIdleTimeout(timeoutMs: number | null, onIdle: () => void) {
  const onIdleRef = useRef(onIdle)
  useEffect(() => {
    onIdleRef.current = onIdle
  })

  useEffect(() => {
    if (timeoutMs === null) return
    let timer = window.setTimeout(() => onIdleRef.current(), timeoutMs)
    const reset = () => {
      window.clearTimeout(timer)
      timer = window.setTimeout(() => onIdleRef.current(), timeoutMs)
    }
    for (const event of ACTIVITY_EVENTS) window.addEventListener(event, reset, { passive: true })
    return () => {
      window.clearTimeout(timer)
      for (const event of ACTIVITY_EVENTS) window.removeEventListener(event, reset)
    }
  }, [timeoutMs])
}
