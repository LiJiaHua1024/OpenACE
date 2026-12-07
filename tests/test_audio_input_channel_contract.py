from pathlib import Path

ROOT = Path(__file__).parents[1]


def test_audio_input_channel_routing_contract():
    app = (ROOT / 'frontend/src/App.tsx').read_text(encoding="utf-8")
    transport = (ROOT / 'frontend/src/components/TransportBar.tsx').read_text(encoding="utf-8")
    mixer = (ROOT / 'frontend/src/components/MixerPanel.tsx').read_text(encoding="utf-8")
    styles = (ROOT / 'frontend/src/styles.css').read_text(encoding="utf-8")

    assert 'audio_input_channels' in app
    assert 'audioInputChannelForTrack' in app
    assert 'setTrackAudioInputChannel' in app
    assert 'requestedChannel - 1, 0' in app
    assert 'recordingInputChannel' in transport
    assert 'extractAudioBufferChannel' in transport
    assert 'channelCount: { ideal: Math.max(2, requestedChannel) }' in transport
    assert 'echoCancellation: false' in transport
    assert 'Input channel ${requestedChannel} is unavailable' in transport
    assert 'mixer-audio-channel' in mixer
    assert 'audio input channel' in mixer
    assert '.mixer-input-row.audio-input' in styles
