let auditionContext: AudioContext | null = null

export function auditionNotePitch(pitch: number) {
  const AudioContextClass = window.AudioContext || (window as any).webkitAudioContext
  if (!AudioContextClass) return
  if (!auditionContext || auditionContext.state === 'closed') auditionContext = new AudioContextClass() as AudioContext
  if (auditionContext.state === 'suspended') void auditionContext.resume().catch(() => {})
  const now = auditionContext.currentTime
  const osc = auditionContext.createOscillator()
  const gain = auditionContext.createGain()
  osc.type = 'triangle'
  osc.frequency.setValueAtTime(440 * Math.pow(2, (pitch - 69) / 12), now)
  gain.gain.setValueAtTime(0.0001, now)
  gain.gain.exponentialRampToValueAtTime(0.075, now + 0.012)
  gain.gain.exponentialRampToValueAtTime(0.0001, now + 0.22)
  osc.connect(gain).connect(auditionContext.destination)
  osc.start(now)
  osc.stop(now + 0.24)
  osc.onended = () => {
    osc.disconnect()
    gain.disconnect()
  }
}
