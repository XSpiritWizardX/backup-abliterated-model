# Kurisu Live — local interactive companion

This adds a live conversation layer to the existing Standby model and speech services. It does **not** render a new SadTalker MP4 for every answer: that renderer is too slow for turn-by-turn conversation on the recorded CPU setup. Instead, the browser animates a mouth overlay on the portrait in sync with locally generated speech. The portrait never leaves the browser.

## Requirements

Start the existing local services first:

1. Standby's llama.cpp server at \`http://127.0.0.1:8080/v1\` (the existing \`standby/start.sh\` launcher starts it).
2. The local Whisper/Kokoro service at \`http://127.0.0.1:8766/v1\` (start it with \`bash media/speech.sh\` from the repository checkout after the media bundle has been prepared).
3. The avatar Python environment created by \`bash avatar/prepare.sh cpu\`.

## Launch

From the repository root:

    bash avatar/live.sh

Open \`http://127.0.0.1:8772\`. Upload a front-facing Kurisu portrait, then click the mouth location on the portrait to position the animated mouth overlay. Choose an installed voice and press **Talk**. The browser records up to 20 seconds, sends the recording to local Whisper, sends the transcript and recent conversation to the local Qwen model, then requests a WAV from local Kokoro. The mouth animation follows the actual audio playback level.

The companion keeps the current conversation in browser memory only. Refreshing the page clears it. No API key, cloud endpoint, external account, or internet connection is used after the models and dependencies have been installed. Microphone permission is required. The portrait is not uploaded to the Python service.

## Configuration

Environment variables:

- \`KURISU_PORT\` (default \`8772\`)
- \`KURISU_LLM_URL\` (default \`http://127.0.0.1:8080/v1\`)
- \`KURISU_SPEECH_URL\` (default \`http://127.0.0.1:8766/v1\`)
- \`AVATAR_PYTHON\` (optional explicit Python executable)

The installed Kokoro voices are synthetic local voices, not the original Japanese voice actor's voice. The app lists voices returned by the local speech service and only enables those actually installed.

## Current scope and limitations

- English transcription is provided by the existing \`base.en\` Whisper model.
- Kurisu's personality is a local system prompt; it is not a claim of identity or an official character implementation.
- Mouth movement is a lightweight 2D overlay, not phoneme-perfect lip sync or a Live2D/3D rig.
- SadTalker remains available separately for higher-quality prerecorded clips.
- The backend binds only to loopback and rejects non-local requests. Chat history stays in the browser and is not written to disk.
