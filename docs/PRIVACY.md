# Privacy

RTAI Jingle is designed for local processing.

## Data that stays on the computer

- Narration scripts and tone instructions
- Pronunciation replacements
- Imported music paths
- Generated voice, temporary premaster audio, and final outputs
- Model/output folder preferences and optional fixed seed

The application does not provide accounts, analytics, advertising identifiers,
crash reporting, or telemetry. It does not upload narration text or generated
audio to an RTAI or RadioTEDU server.

## Network access

The only application-initiated network operation is the model download that a
user explicitly starts. The Hugging Face client connects to Hugging Face services
to retrieve `Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign`. Hugging Face may receive the
IP address and ordinary HTTP metadata associated with that request under its own
privacy terms.

Opening repository, license, or source links in a browser is a user action and is
governed by the destination website. Once the model is installed, synthesis and
mixing can be performed offline.

## Local retention

Settings are stored under the current Windows user's application-data folder.
Model files stay in the chosen model folder. Outputs stay in the chosen output
folder. Temporary per-generation files are deleted after completion,
cancellation, or error. Uninstalling the program may intentionally leave the
large model and user-created outputs in place so user data is not destroyed;
they can be removed manually.

## User responsibility

Users are responsible for the lawful handling of scripts, personal information,
voice likenesses, brands, and imported audio. Do not enter information that you
are not authorized to process.

