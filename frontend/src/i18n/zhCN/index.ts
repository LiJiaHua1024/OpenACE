import { EDITORS_ZH_CN } from './editors'
import { SHELL_ZH_CN } from './shell'
import { STUDIO_INSPECTOR_ZH_CN } from './studioInspector'
import { TRACKS_MIXER_ZH_CN } from './tracksMixer'

export const ZH_CN_MESSAGES: Record<string, string> = {
  ...SHELL_ZH_CN,
  ...TRACKS_MIXER_ZH_CN,
  ...EDITORS_ZH_CN,
  ...STUDIO_INSPECTOR_ZH_CN,
}

type DynamicRule = readonly [RegExp, (...args: string[]) => string]

const DYNAMIC_ZH_RULES: readonly DynamicRule[] = [
  [/^(\d+) selected$/, (_m, n) => `已选 ${n} 项`],
  [/^(\d+) selected · (\d+)\/(\d+) tracks$/, (_m, s, a, t) => `已选 ${s} 项 · ${a}/${t} 轨`],
  [/^(\d+) selected clip(?:s)?$/, (_m, n) => `已选 ${n} 个片段`],
  [/^(\d+) note(?:s)?$/, (_m, n) => `${n} 个音符`],
  [/^(\d+) track(?:s)?$/, (_m, n) => `${n} 条轨道`],
  [/^(\d+) clip(?:s)?$/, (_m, n) => `${n} 个片段`],
  [/^Saved local template “(.+)”$/, (_m, name) => `已保存本地模板「${name}」`],
  [/^(.+) timed out$/, (_m, label) => `${label} 已超时`],
]

export function translateDynamicZh(text: string): string | null {
  for (const [pattern, formatter] of DYNAMIC_ZH_RULES) {
    const match = text.match(pattern)
    if (match) {
      return formatter(...match)
    }
  }
  return null
}
