export const GM_CONTROLLER_LAYOUT_METADATA_KEY = 'gm_controller_lane_layout'
export const DEFAULT_CONTROLLER_LANE_HEIGHT = 78
export const MIN_CONTROLLER_LANE_HEIGHT = 52
export const MAX_CONTROLLER_LANE_HEIGHT = 120

export interface ControllerLaneState {
  id: string
  key: string
  height?: number
}

export interface ControlClipboardItem {
  tick: number
  value: number
}

export type GeneralMidiControllerLayerClipboard = { key: string; points: ControlClipboardItem[] }
export type GeneralMidiControllerClipboard = { key: string; points: ControlClipboardItem[]; spanTicks: number; layers?: GeneralMidiControllerLayerClipboard[] }

export function validControllerKey(key: unknown) {
  return key === 'velocity' || key === 'pitch_bend' || key === 'vibrato' || key === 'brightness' || key === 'volume' || key === 'attack' || /^cc(?:[0-9]|[1-9][0-9]|1[01][0-9]|12[0-7])$/.test(String(key || ''))
}

export function controllerLaneHeight(value: unknown) {
  const numeric = Number(value)
  if (!Number.isFinite(numeric)) return DEFAULT_CONTROLLER_LANE_HEIGHT
  return Math.max(MIN_CONTROLLER_LANE_HEIGHT, Math.min(MAX_CONTROLLER_LANE_HEIGHT, Math.round(numeric)))
}

export function normalizeControllerLanes(value: unknown): ControllerLaneState[] | null {
  if (!Array.isArray(value)) return null
  const lanes = value.slice(0, 3).map((lane, index) => ({
    id: typeof lane?.id === 'string' && lane.id ? lane.id : `lane_${index + 1}`,
    key: validControllerKey(lane?.key) ? String(lane.key) : 'velocity',
    height: controllerLaneHeight(lane?.height),
  }))
  return lanes.length ? lanes : null
}

export function serializedControllerLanes(lanes: ControllerLaneState[]) {
  return JSON.stringify(lanes.map(lane => ({ id: lane.id, key: lane.key, height: controllerLaneHeight(lane.height) })))
}

export function buildControllerClipboard(entries: { key: string; tick: number; value: number; id?: string }[], activeKey: string): GeneralMidiControllerClipboard | null {
  if (!entries.length) return null
  const minimum = Math.min(...entries.map(entry => entry.tick))
  const maximum = Math.max(...entries.map(entry => entry.tick))
  const keys = [...new Set(entries.map(entry => entry.key))]
  const layers = keys.map(key => ({
    key,
    points: entries
      .filter(entry => entry.key === key)
      .sort((a, b) => a.tick - b.tick || String(a.id || '').localeCompare(String(b.id || '')))
      .map(entry => ({ tick: entry.tick - minimum, value: entry.value })),
  }))
  const primary = layers.find(layer => layer.key === activeKey) || layers[0]
  return { key: primary.key, points: primary.points, spanTicks: maximum - minimum, layers }
}

export function controllerClipboardLayers(clipboard: GeneralMidiControllerClipboard) {
  return clipboard.layers?.length ? clipboard.layers : [{ key: clipboard.key, points: clipboard.points }]
}

export function lanesWithControllerKeysVisible(current: ControllerLaneState[], keys: string[], activeLaneId: string, makeId: () => string): ControllerLaneState[] {
  const wanted = [...new Set(keys.filter(key => key !== 'velocity'))]
  const next = [...current]
  for (const key of wanted) {
    if (next.some(lane => lane.key === key)) continue
    if (next.length < 3) {
      next.push({ id: makeId(), key, height: DEFAULT_CONTROLLER_LANE_HEIGHT })
      continue
    }
    const activeIndex = next.findIndex(lane => lane.id === activeLaneId)
    const replaceIndex = next.findIndex((lane, index) => index !== activeIndex && !wanted.includes(lane.key))
    const index = replaceIndex >= 0 ? replaceIndex : next.findIndex(lane => !wanted.includes(lane.key))
    if (index < 0) break
    next[index] = { ...next[index], key }
  }
  return next
}
