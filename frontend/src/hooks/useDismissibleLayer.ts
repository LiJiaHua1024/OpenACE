import { useEffect, useRef } from 'react'
import type { RefObject } from 'react'

export const DEFAULT_DISMISS_IGNORE_SELECTORS = [
  '.oa-select-menu',
  '.oa-modal',
  '.oa-modal-backdrop',
]

export interface DismissibleContainerLike {
  contains?(node: unknown): boolean
}

export function shouldDismissOnTarget(
  target: EventTarget | null,
  containers: Array<DismissibleContainerLike | null | undefined>,
  ignoreSelectors: string[] = DEFAULT_DISMISS_IGNORE_SELECTORS,
): boolean {
  if (!target) return false
  for (const container of containers) {
    if (container && typeof container.contains === 'function' && container.contains(target)) {
      return false
    }
  }
  const element = target as { closest?: (selector: string) => unknown }
  if (typeof element.closest === 'function') {
    for (const selector of ignoreSelectors) {
      if (element.closest(selector)) return false
    }
  }
  return true
}

export interface UseDismissibleLayerOptions {
  ignoreSelectors?: string[]
  closeOnEscape?: boolean
}

export function useDismissibleLayer(
  open: boolean,
  onClose: () => void,
  containerRefs: RefObject<HTMLElement | null> | Array<RefObject<HTMLElement | null>>,
  options?: UseDismissibleLayerOptions,
): void {
  const onCloseRef = useRef(onClose)
  onCloseRef.current = onClose
  const refsRef = useRef(containerRefs)
  refsRef.current = containerRefs
  const ignoreKey = (options?.ignoreSelectors ?? DEFAULT_DISMISS_IGNORE_SELECTORS).join('\0')
  const closeOnEscape = options?.closeOnEscape !== false

  useEffect(() => {
    if (!open) return
    const ignoreSelectors = ignoreKey ? ignoreKey.split('\0') : []
    const onPointerDown = (event: PointerEvent) => {
      const refs = Array.isArray(refsRef.current) ? refsRef.current : [refsRef.current]
      const containers = refs.map(ref => ref.current)
      if (shouldDismissOnTarget(event.target, containers, ignoreSelectors)) {
        onCloseRef.current()
      }
    }
    const onKeyDown = (event: KeyboardEvent) => {
      if (!closeOnEscape || event.key !== 'Escape' || event.defaultPrevented) return
      event.preventDefault()
      onCloseRef.current()
    }
    document.addEventListener('pointerdown', onPointerDown, true)
    window.addEventListener('keydown', onKeyDown)
    return () => {
      document.removeEventListener('pointerdown', onPointerDown, true)
      window.removeEventListener('keydown', onKeyDown)
    }
  }, [open, ignoreKey, closeOnEscape])
}
