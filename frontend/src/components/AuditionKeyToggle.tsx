import { useI18n } from '../i18n'

interface Props {
  enabled: boolean
  onToggle(): void
}

export default function AuditionKeyToggle(props: Props) {
  const { t } = useI18n()
  return (
    <button type="button" aria-label={t('Toggle note audition preview')} className={props.enabled ? 'audition-key-toggle active' : 'audition-key-toggle'} title={t('Editor audition preview; simple reference tone, not synthesis or proprietary instrument audio')} onClick={props.onToggle}>
      <svg viewBox="0 0 16 16" aria-hidden="true"><path d="M2 6h3l4-3v10L5 10H2z" fill="currentColor"/><path d="M10.5 5.2c1 .7 1.6 1.6 1.6 2.8s-.6 2.1-1.6 2.8" fill="none" stroke="currentColor" strokeWidth="1.2" strokeLinecap="round"/>{!props.enabled && <path d="M3 13 13 3" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round"/>}</svg>
    </button>
  )
}
