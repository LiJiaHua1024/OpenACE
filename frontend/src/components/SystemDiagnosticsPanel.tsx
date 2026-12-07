import { useCallback, useEffect, useState } from 'react'
import { AlertTriangle, Check, Copy, Cpu, Film, HardDrive, RefreshCw, Terminal } from 'lucide-react'
import { api } from '../api'
import { useI18n } from '../i18n'
import type { RuntimeDiagnostics, RuntimeModelStatus } from '../types'

async function copyText(value: string): Promise<void> {
  if (navigator.clipboard?.writeText) {
    try {
      await navigator.clipboard.writeText(value)
      return
    } catch {
      // Fallback below handles non-secure contexts cleanly.
    }
  }
  const textarea = document.createElement('textarea')
  textarea.value = value
  textarea.setAttribute('readonly', '')
  textarea.style.position = 'fixed'
  textarea.style.left = '-9999px'
  document.body.appendChild(textarea)
  textarea.select()
  document.execCommand('copy')
  document.body.removeChild(textarea)
}

function overallBadgeClass(status: RuntimeDiagnostics['overall_status']): string {
  if (status === 'ready') return 'is-ok'
  if (status === 'missing_required') return 'is-err'
  return 'is-warn'
}

function componentDotClass(status: string): string {
  if (status === 'ok' || status === 'ready') return 'is-ok'
  if (status === 'missing' || status === 'unavailable') {
    return status === 'missing' ? 'is-err' : 'is-warn'
  }
  return 'is-warn'
}

export default function SystemDiagnosticsPanel() {
  const { t } = useI18n()
  const [data, setData] = useState<RuntimeDiagnostics | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [copiedKey, setCopiedKey] = useState<string | null>(null)

  const refresh = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const next = await api.systemDiagnostics()
      setData(next)
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void refresh()
  }, [refresh])

  const handleCopy = async (key: string, command: string) => {
    await copyText(command)
    setCopiedKey(key)
    window.setTimeout(() => {
      setCopiedKey(current => (current === key ? null : current))
    }, 1800)
  }

  const overallLabel = (status: RuntimeDiagnostics['overall_status']): string => {
    if (status === 'ready') return t('All Engines Ready')
    if (status === 'missing_required') return t('Action Needed')
    return t('Partial / CPU Mode')
  }

  const modelBadgeText = (model: RuntimeModelStatus): string => {
    if (model.status === 'ready') return t('Ready')
    if (model.status === 'partial') return t('Partial')
    return t('Not Installed')
  }

  const setupEntries = data
    ? [
        { key: 'official', label: t('Official Bootstrap'), cmd: data.setup_commands.official },
        { key: 'china_mirror', label: t('China Mirror (HF-Mirror + Tsinghua PyPI)'), cmd: data.setup_commands.china_mirror },
        { key: 'ffmpeg_install', label: t('Install FFmpeg'), cmd: data.setup_commands.ffmpeg_install },
        ...(data.setup_commands.windows_msvc
          ? [{ key: 'windows_msvc', label: t('Windows MSVC Build Tools'), cmd: data.setup_commands.windows_msvc }]
          : []),
      ]
    : []

  return (
    <section id="inspector-system" className="side-section sys-diag-panel">
      <div className="panel-title sys-diag-title-row">
        <span>{t('Runtime Diagnostics')}</span>
        <button
          type="button"
          className="sys-diag-refresh-btn"
          onClick={() => void refresh()}
          disabled={loading}
          aria-label={t('Refresh')}
        >
          <RefreshCw size={12} className={loading ? 'spin' : ''} aria-hidden="true" />
          <span>{t('Refresh')}</span>
        </button>
      </div>

      {loading && !data && <div className="sys-diag-muted">{t('Checking environment…')}</div>}
      {error && (
        <div className="error-banner">{t('Failed to load runtime diagnostics: {error}', { error })}</div>
      )}

      {data && (
        <>
          <div className="sys-diag-badges">
            <span className={`sys-diag-pill ${overallBadgeClass(data.overall_status)}`}>
              <span className="sys-diag-dot" aria-hidden="true" />
              {overallLabel(data.overall_status)}
            </span>
            {data.fixture_mode && <span className="sys-diag-pill is-info">{t('Fixture Mode')}</span>}
          </div>

          <div className="sys-diag-grid">
            <div className="sys-diag-card">
              <div className="sys-diag-card-head">
                <Cpu size={13} aria-hidden="true" />
                <strong>{t('GPU & CUDA')}</strong>
                <span className={`sys-diag-dot ${data.gpu.status === 'ok' ? 'is-ok' : data.gpu.status === 'warning' ? 'is-warn' : 'is-muted'}`} />
              </div>
              <div className="sys-diag-kv">
                <span>
                  {data.gpu.name
                    ? t('{name} · {free}/{total} GB free', {
                        name: data.gpu.name,
                        free: (data.gpu.free_gb ?? 0).toFixed(1),
                        total: (data.gpu.total_gb ?? 0).toFixed(1),
                      })
                    : t('No NVIDIA GPU (CPU mode)')}
                </span>
                <span className="sys-diag-sub">
                  {t('VRAM Budget')}: {data.gpu.vram_budget_gb.toFixed(1)} GB · {t('Torch')}:{' '}
                  {data.gpu.torch_installed
                    ? `${data.gpu.torch_version || 'ok'}${data.gpu.torch_cuda_version ? ` (CUDA ${data.gpu.torch_cuda_version})` : ' (CPU)'}`
                    : t('Not installed')}
                </span>
              </div>
            </div>

            <div className="sys-diag-card">
              <div className="sys-diag-card-head">
                <Film size={13} aria-hidden="true" />
                <strong>{t('FFmpeg')}</strong>
                <span className={`sys-diag-dot ${data.ffmpeg.status === 'ok' ? 'is-ok' : data.ffmpeg.status === 'warning' ? 'is-warn' : 'is-err'}`} />
              </div>
              <div className="sys-diag-kv">
                <span>
                  {data.ffmpeg.ffmpeg_path && data.ffmpeg.ffprobe_path
                    ? data.ffmpeg.status === 'ok'
                      ? t('Found')
                      : t('Missing librubberband or libass filter')
                    : t('Missing required FFmpeg binary')}
                </span>
                <div className="sys-diag-tags">
                  <span className={`sys-diag-tag ${data.ffmpeg.has_rubberband ? 'is-ok' : 'is-err'}`}>librubberband</span>
                  <span className={`sys-diag-tag ${data.ffmpeg.has_subtitles ? 'is-ok' : 'is-err'}`}>libass</span>
                </div>
              </div>
            </div>

            <div className="sys-diag-card">
              <div className="sys-diag-card-head">
                <HardDrive size={13} aria-hidden="true" />
                <strong>{t('Memory & Pagefile')}</strong>
                <span className={`sys-diag-dot ${data.memory.status === 'ok' ? 'is-ok' : data.memory.status === 'warning' ? 'is-warn' : 'is-muted'}`} />
              </div>
              <div className="sys-diag-kv">
                <span>
                  {t('System RAM')}: {data.memory.physical_total_gb !== null ? `${data.memory.physical_total_gb.toFixed(1)} GB` : '-'}
                  {data.memory.is_windows && data.memory.pagefile_headroom_gb !== null
                    ? ` · ${t('Pagefile Headroom')}: ${data.memory.pagefile_headroom_gb.toFixed(1)} GB`
                    : ''}
                </span>
                <span className="sys-diag-sub">
                  {t('Platform')}: {data.platform.system} ({data.platform.machine}) · Python {data.platform.python_version}
                </span>
              </div>
            </div>
          </div>

          <div className="sys-diag-section">
            <div className="sys-diag-section-title">{t('AI Models & Engines')}</div>
            <div className="sys-diag-model-list">
              {data.models.map(model => (
                <div key={model.id} className="sys-diag-model-row">
                  <div className="sys-diag-model-top">
                    <span className="sys-diag-model-name">
                      <span className={`sys-diag-dot ${componentDotClass(model.status)}`} aria-hidden="true" />
                      {t(model.name)}
                    </span>
                    <span className={`sys-diag-status-chip is-${model.status}`}>{modelBadgeText(model)}</span>
                  </div>
                  {model.installed_voices && model.installed_voices.length > 0 && (
                    <div className="sys-diag-sub">
                      {t('{count} cached voices', { count: model.installed_voices.length })}
                    </div>
                  )}
                  {model.missing.length > 0 && (
                    <div className="sys-diag-sub">
                      {t('Missing: {items}', { items: model.missing.join(', ') })}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>

          {data.warnings.length > 0 && (
            <div className="sys-diag-section">
              <div className="sys-diag-section-title">
                <AlertTriangle size={12} aria-hidden="true" />
                <span>{t('Warnings')}</span>
              </div>
              <ul className="sys-diag-warnings">
                {data.warnings.map((warning, idx) => (
                  <li key={idx}>{warning}</li>
                ))}
              </ul>
            </div>
          )}

          <div className="sys-diag-section">
            <div className="sys-diag-section-title">
              <Terminal size={12} aria-hidden="true" />
              <span>{t('Quick Setup Commands')}</span>
            </div>
            <div className="sys-diag-cmd-list">
              {setupEntries.map(entry => (
                <div key={entry.key} className="sys-diag-cmd-card">
                  <div className="sys-diag-cmd-head">
                    <span>{entry.label}</span>
                    <button
                      type="button"
                      className="sys-diag-copy-btn"
                      onClick={() => void handleCopy(entry.key, entry.cmd)}
                    >
                      {copiedKey === entry.key ? (
                        <>
                          <Check size={11} aria-hidden="true" />
                          <span>{t('Copied')}</span>
                        </>
                      ) : (
                        <>
                          <Copy size={11} aria-hidden="true" />
                          <span>{t('Copy')}</span>
                        </>
                      )}
                    </button>
                  </div>
                  <code className="sys-diag-cmd-code">{entry.cmd}</code>
                </div>
              ))}
            </div>
          </div>
        </>
      )}
    </section>
  )
}
