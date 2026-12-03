# Kurisu Live — local interactive companion

Kurisu Live adds a local conversation layer to the Standby model and speech services. It runs the portrait animation in the browser and keeps the portrait on the user's device.

## Requirements

Start the existing local services first:

1. Standby's llama.cpp server at `http://127.0.0.1:8080/v1`.
2. The local Whisper/Kokoro service at `http://127.0.0.1:8766/v1` (start it with `bash media/speech.sh` from the repository checkout after the media bundle has been prepared).
3. The avatar Python environment created by `bash avatar/prepare.sh cpu`.

## Launch

From the repository root:

    bash avatar/live.sh

Open `http://127.0.0.1:8772`. Upload a clear, front-facing portrait. Calibrate the left eye, right eye, and mouth by selecting each anchor button and clicking the corresponding feature on the portrait. Choose a local voice and use **Talk**, or type a message.

The 2D portrait rig provides:
- Automatic blinking with randomized intervals.
- Adjustable horizontal gaze and subtle idle movement.
- Neutral, curious, amused, skeptical, and surprised expression overlays.
- Mouth movement driven by speech playback amplitude, with adjustable scale.
- Per-portrait eye/mouth anchor calibration and reset.

The portrait is not sent to the Flask service; rendering and calibration stay in the browser. Conversation history is held in browser memory only and clears on refresh. No cloud API is used after local models and dependencies are installed. Microphone permission is required for voice input.

## Configuration

- `KURISU_PORT` (default `8772`)
- `KURISU_LLM_URL` (default `http://127.0.0.1:8080/v1`)
- `KURISU_SPEECH_URL` (default `http://127.0.0.1:8766/v1`)
- `AVATAR_PYTHON` (optional explicit Python executable)

Kokoro voices are synthetic local voices, not the original Japanese voice actor's voice.

## Animation limitations

This is a manually calibrated 2D overlay rig, not a trained Live2D/3D character model. Eye overlays and sampled eyelid colors may need adjustment for each portrait. Mouth movement follows audio amplitude and is not phoneme-accurate lip sync. For deformable hair, head turns, accurate facial tracking, and phoneme-timed visemes, the next step is a dedicated Live2D model/rig or a locally installed facial-animation stack. SadTalker remains available separately for prerecorded clips.
