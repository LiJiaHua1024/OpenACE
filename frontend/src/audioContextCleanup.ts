export type AudioContextRefLike = {
  current: Pick<AudioContext, 'state' | 'close'> | null
}

export function closeAudioContextRef(ref: AudioContextRefLike): void {
  const context = ref.current
  ref.current = null
  if (context && context.state !== 'closed') void context.close().catch(() => {})
}
