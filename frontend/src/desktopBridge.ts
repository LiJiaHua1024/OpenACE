import { api } from './api'
import type { DesktopCapabilities, SubWindowKind } from './types'

const VALID_SUBWINDOW_KINDS: ReadonlySet<string> = new Set(['mixer', 'video', 'setup', 'jobs'])

export interface ParsedSubWindowParams {
  kind: SubWindowKind | null
  projectId: string | null
  isDesktop: boolean
}

export function parseSubWindowParams(search: string): ParsedSubWindowParams {
  const params = new URLSearchParams(search.startsWith('?') ? search.slice(1) : search)
  const rawKind = (params.get('window') || '').trim().toLowerCase()
  const kind = VALID_SUBWINDOW_KINDS.has(rawKind) ? (rawKind as SubWindowKind) : null
  const rawProject = (params.get('project') || '').trim()
  return {
    kind,
    projectId: rawProject || null,
    isDesktop: params.get('desktop') === '1',
  }
}

export function subWindowUrl(
  kind: SubWindowKind,
  projectId?: string | null,
  isDesktop = false,
): string {
  const params = new URLSearchParams()
  if (isDesktop) params.set('desktop', '1')
  params.set('window', kind)
  if (projectId) params.set('project', projectId)
  return `/?${params.toString()}`
}

export function shouldSuppressDesktopShortcut(event: {
  key: string
  ctrlKey?: boolean
  metaKey?: boolean
  shiftKey?: boolean
  altKey?: boolean
}): boolean {
  const key = (event.key || '').toLowerCase()
  if (key === 'f5') return true
  if ((event.ctrlKey || event.metaKey) && !event.altKey) {
    if (key === 'r' || key === 'p') return true
  }
  return false
}

export function isDesktopWebView(): boolean {
  if (typeof window === 'undefined') return false
  if (parseSubWindowParams(window.location.search).isDesktop) return true
  return Boolean((window as any).pywebview?.api)
}

const BROWSER_POPUP_SIZES: Record<SubWindowKind, string> = {
  mixer: 'popup,width=980,height=560',
  video: 'popup,width=860,height=620',
  setup: 'popup,width=560,height=680',
  jobs: 'popup,width=540,height=620',
}

export async function openSubWindow(
  kind: SubWindowKind,
  projectId?: string | null,
  capabilities?: DesktopCapabilities | null,
): Promise<boolean> {
  if (typeof window === 'undefined') return false
  const pywebviewApi = (window as any).pywebview?.api
  if (pywebviewApi && typeof pywebviewApi.open_window === 'function') {
    try {
      await pywebviewApi.open_window(kind, projectId || null)
      return true
    } catch {
      // Fall through to HTTP desktop API or browser popup fallback cleanly.
    }
  }
  if (capabilities?.supports_subwindows) {
    try {
      await api.openDesktopWindow(kind, projectId)
      return true
    } catch {
      return false
    }
  }
  const url = subWindowUrl(kind, projectId, false)
  const opened = window.open(url, `openace_${kind}`, BROWSER_POPUP_SIZES[kind])
  return Boolean(opened)
}

export async function closeSubWindow(kind: SubWindowKind): Promise<void> {
  if (typeof window === 'undefined') return
  const pywebviewApi = (window as any).pywebview?.api
  if (pywebviewApi && typeof pywebviewApi.close_window === 'function') {
    try {
      await pywebviewApi.close_window(kind)
      return
    } catch {
      // Fall through to HTTP desktop API or window.close().
    }
  }
  if (isDesktopWebView()) {
    try {
      await api.closeDesktopWindow(kind)
      return
    } catch {
      // Fall through to window.close().
    }
  }
  window.close()
}

export function updateNativeTitle(
  title: string,
  capabilities?: DesktopCapabilities | null,
): void {
  if (typeof document !== 'undefined') {
    document.title = title
  }
  if (typeof window === 'undefined') return
  const pywebviewApi = (window as any).pywebview?.api
  if (pywebviewApi && typeof pywebviewApi.set_title === 'function') {
    try {
      void Promise.resolve(pywebviewApi.set_title(title)).catch(() => {})
      return
    } catch {
      // Ignore bridge errors cleanly.
    }
  }
  if (capabilities?.desktop_mode) {
    api.setDesktopTitle(title).catch(() => {})
  }
}

export type StudioSyncMessage =
  | {
      type: 'transport'
      projectId: string
      playing: boolean
      playheadTicks: number
      loopRange: { start: number; end: number } | null
    }
  | {
      type: 'selection'
      projectId: string
      selectedTrackId?: string
    }
  | {
      type: 'project_switch'
      projectId: string
    }

export interface StudioSyncChannel {
  post(message: StudioSyncMessage): void
  subscribe(listener: (message: StudioSyncMessage) => void): () => void
  close(): void
}

export function createStudioSyncChannel(): StudioSyncChannel {
  const ChannelClass = typeof BroadcastChannel !== 'undefined' ? BroadcastChannel : null
  const channel = ChannelClass ? new ChannelClass('openace-studio-sync') : null
  return {
    post(message: StudioSyncMessage) {
      try {
        channel?.postMessage(message)
      } catch {
        // Ignore closed-channel races during teardown.
      }
    },
    subscribe(listener: (message: StudioSyncMessage) => void) {
      if (!channel) return () => {}
      const onMessage = (event: MessageEvent) => {
        if (event.data && typeof event.data === 'object' && 'type' in event.data) {
          listener(event.data as StudioSyncMessage)
        }
      }
      channel.addEventListener('message', onMessage)
      return () => channel.removeEventListener('message', onMessage)
    },
    close() {
      try {
        channel?.close()
      } catch {
        // Ignore duplicate closes.
      }
    },
  }
}
