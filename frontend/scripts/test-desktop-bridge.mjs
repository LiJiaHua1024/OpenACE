import assert from 'node:assert/strict'
import { mkdtempSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { execFileSync } from 'node:child_process'
import { createRequire } from 'node:module'
import test from 'node:test'

const require = createRequire(import.meta.url)
const outDir = mkdtempSync(join(tmpdir(), 'openace-desktop-bridge-'))
execFileSync(process.execPath, [
  new URL('../node_modules/typescript/bin/tsc', import.meta.url).pathname,
  'src/desktopBridge.ts',
  '--outDir', outDir,
  '--module', 'commonjs',
  '--target', 'es2020',
  '--skipLibCheck',
  '--ignoreConfig',
], { cwd: new URL('..', import.meta.url).pathname, stdio: 'inherit' })

const {
  parseSubWindowParams,
  subWindowUrl,
  shouldSuppressDesktopShortcut,
} = require(join(outDir, 'desktopBridge.js'))

test('parseSubWindowParams extracts desktop flag, allowed subwindow kind, and project id', () => {
  assert.deepEqual(parseSubWindowParams('?desktop=1&window=mixer&project=proj_abc'), {
    kind: 'mixer',
    projectId: 'proj_abc',
    isDesktop: true,
  })
  assert.deepEqual(parseSubWindowParams('?window=unknown&project=proj_abc'), {
    kind: null,
    projectId: 'proj_abc',
    isDesktop: false,
  })
  assert.deepEqual(parseSubWindowParams(''), {
    kind: null,
    projectId: null,
    isDesktop: false,
  })
})

test('subWindowUrl encodes standalone subwindow URLs cleanly', () => {
  assert.equal(subWindowUrl('mixer', 'p 1', true), '/?desktop=1&window=mixer&project=p+1')
  assert.equal(subWindowUrl('setup', null, false), '/?window=setup')
})

test('shouldSuppressDesktopShortcut blocks accidental browser reloads/prints while sparing studio chords', () => {
  assert.equal(shouldSuppressDesktopShortcut({ key: 'F5' }), true)
  assert.equal(shouldSuppressDesktopShortcut({ key: 'r', ctrlKey: true }), true)
  assert.equal(shouldSuppressDesktopShortcut({ key: 'R', metaKey: true }), true)
  assert.equal(shouldSuppressDesktopShortcut({ key: 'p', ctrlKey: true }), true)
  assert.equal(shouldSuppressDesktopShortcut({ key: 'r', ctrlKey: true, altKey: true }), false)
  assert.equal(shouldSuppressDesktopShortcut({ key: ' ' }), false)
  assert.equal(shouldSuppressDesktopShortcut({ key: 'z', ctrlKey: true }), false)
})
