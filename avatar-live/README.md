# Christina · Standby Live

An unofficial, Kurisu-inspired 2D talking avatar for your local Standby stack. In
your browser, speak or type to Christina. The local model replies in English and
the 2D mouth follows the actual volume of the audio being played. This is
amplitude-driven animation, not phoneme-accurate animation or a voice clone.
The optional blinking stops when your OS requests reduced motion.

1. Start [Standby Chat](../standby/README.md) normally. Keep its model service
   running (default port 8080).
2. Start [local speech](../media/README.md): `bash media/speech.sh`.
3. From this repository root, run `python3 avatar-live/app.py`, then open
   http://127.0.0.1:8772 in your browser. Select a model and one of the included
   English voices. Try Shimmer first.
4. Type and select **Send**, or use **Start mic**, talk, then **Stop & send**.
   The mic also stops automatically after 25 seconds. The **Stop reply** button
   stops playback.

This page is turn-based: it generates a reply before playing it, then waits for
your next turn. The separate [MP4 renderer](../avatar/README.md) is unchanged.
No extra Python packages or GPU are needed by this page; the usual Standby model
and speech setup is still required. Requests stay on loopback, and the page
does not save chat or recordings. It talks directly to the local model, so this
page does not inherit your Open WebUI chats, tools, or settings.

If the browser blocks microphone access, allow it for this localhost page or use
typed messages. If the model or speech services run on nondefault local ports,
pass `--model-port` or `--speech-port` when starting the app.
