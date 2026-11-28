# Voice, vision and personality for Standby Chat

Download both archive parts and SHA256SUMS from the media-v1 GitHub release. On Ubuntu 24.04 or WSL2 x86-64 with Python 3.12, python3.12-venv, ffmpeg and libsndfile1 installed, run:

    cat standby-media.tar.part* > standby-media.tar
    sha256sum -c SHA256SUMS
    tar -xf standby-media.tar
    cp -r media/SmolVLM /absolute/path/to/your/existing/models/
    bash media/speech.sh

Keep the checked archive on a private backup drive. To rebuild the bundle from source while online, run bash media/prepare.sh first. The released wheelhouse is for Linux x86-64 and CPython 3.12. Start Standby Chat normally in a second terminal. Stop speech.sh with Ctrl+C when finished.

## Talk and listen

Open Admin Panel → Settings → Audio and select the OpenAI-compatible engine for **both** speech recognition and speech synthesis. For both enter http://127.0.0.1:8766/v1 as the base URL and local as the key. Set the transcription model to base.en, speech model to kokoro, and default voice to alloy. Save. This address works with the existing Linux host-network launcher.

Use the microphone in the chat composer for dictation. Use the call/headphones control for spoken conversation; allow microphone access in the browser and enable automatic response playback in Settings → Audio if needed. The read-aloud action also speaks individual replies. The engine supports English. Compare alloy, echo, fable, onyx, nova and shimmer using the same sentence. These names select local Kokoro voices.

## Personal voice

Use a clean 3–30 second WAV of yourself, or of a speaker who has explicitly agreed. Place it in ~/.local/share/standby-ai/voice/reference.wav and put its exact spoken words in transcript.txt in the same folder (use XDG_DATA_HOME if set). The personal voice runs ZipVoice with this reference. Choose or type personal as the TTS voice in Audio settings. If the picker only shows stock voices, set personal as the administrator default voice and clear the user's voice override. You can test or audition it directly while speech.sh is running:

    curl -f http://127.0.0.1:8766/v1/audio/speech -H 'Content-Type: application/json' -d '{"input":"Welcome back, Dustin. What shall we work on today?","voice":"personal","response_format":"wav"}' -o preview.wav

Keep voice files off public GitHub. No enrollment, training, or cloud upload is required. Accent, pacing, and speaker resemblance vary with the sample. Remove the two files to remove that reference.

## Describe a picture

After adding the SmolVLM folder, restart Standby Chat, select SmolVLM, attach a JPG or PNG and ask what is visible. If Open WebUI treats the image as a document, enable Vision for this model in Workspace → Models → model settings → Capabilities. Both GGUF files must stay together. The original six models are text models. For follow-up reasoning with a text model, paste the caption into that chat. SmolVLM is small; check fine print and exact counts yourself.

## Save a personality

In Workspace → Models, create a custom model called Studio Copilot, choose your preferred local base model, and put this in System Prompt:

> You are Dustin’s practical studio collaborator. Speak warmly and directly. For coding, lead with the next runnable step. For tradeoffs, name the deciding factor. If evidence is missing, say what you would check. In spoken conversation, keep the first answer to two or three sentences unless Dustin asks for more.

Save and select Studio Copilot in a new chat. Choose SmolVLM as the base and enable Vision for a personality that can see images. The personality changes language and behavior; Audio settings choose its sound. Back up the standby-ai state folder to preserve both settings and your private voice reference.
