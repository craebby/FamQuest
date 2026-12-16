import { useSyncExternalStore } from 'react'

/**
 * Abendmodus auf diesem Gerät: Standard an; ausschalten lässt er sich je Gerät (z. B. am
 * Eltern-Handy, das ohnehin einen eigenen Nachtmodus hat). Gespeichert nur in diesem Browser.
 */
export const EVENING_STORAGE_KEY = 'famquest.eveningOff'

const listeners = new Set<() => void>()

export function getEveningOnDevice(): boolean {
  try {
    return localStorage.getItem(EVENING_STORAGE_KEY) === null
  } catch {
    return true
  }
}

export function setEveningOnDevice(on: boolean) {
  try {
    if (on) localStorage.removeItem(EVENING_STORAGE_KEY)
    else localStorage.setItem(EVENING_STORAGE_KEY, '1')
  } catch {
    // Ohne localStorage (z. B. privater Modus) bleibt der Abendmodus an.
  }
  listeners.forEach((listener) => listener())
}

const subscribe = (listener: () => void) => {
  listeners.add(listener)
  return () => listeners.delete(listener)
}

export const useEveningOnDevice = () => useSyncExternalStore(subscribe, getEveningOnDevice)
