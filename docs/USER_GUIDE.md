# RTAI Jingle user guide

RTAI Jingle creates a narrated, mastered audio piece from text and music. It is
general-purpose: no station, organization, script, or pronunciation is forced.

## First launch

The app checks only whether the local Qwen voice model is present. It does not
download anything automatically.

1. Read the model name, estimated storage, and privacy explanation.
2. Choose a model folder or keep the suggested per-user folder.
3. Select **Download model** to consent, or **Not now** to use the interface
   without downloading.
4. An interrupted download can be resumed from the same folder.

At least 8 GB of free disk space is required. Version 1.0 Windows release builds
use the portable CPU runtime, so synthesis may take several minutes on slower
computers. Advanced source builds can use a compatible GPU-enabled PyTorch setup.

## Create a jingle

1. Enter any lawful narration in **Narration**. The limit is 5,000 characters.
2. Select a language. **Auto** lets Qwen infer it from the text.
3. Describe the performance in **Open-ended tone**, for example `warm,
   authoritative, modern documentary voice`.
4. Adjust **Warmth**, **Energy**, and **Pace**. The preview shows the exact voice
   direction that will be sent to the local model.
5. Select a built-in bed, or choose **Import** to use your own audio.
6. Pick a mix preset, then optionally refine timing and gain.
7. Choose MP3 or WAV and a new output filename.
8. Select **Generate jingle**. Model inference and mastering happen in a worker
   thread so the window remains responsive.
9. Play the finished result or reveal it in File Explorer.

## Pronunciation

Pronunciation replacement is disabled and blank by default. Enable it only when
a name or brand needs help. Enter the exact written form on the left and a
phonetic-friendly replacement on the right. For example, `TEDU` could be replaced
with `TED U` when that is the intended spoken form. The replacement affects the
spoken copy for that generation; it does not create a permanent global brand rule.

## Music and mixing

Built-in beds include Classical, Jazz, Pop, and Rock. Their licensing and
attribution are shown in the interface. Imported music remains in its original
location and is not copied by the app. You are responsible for permission to use
imported audio.

The mix controls mean:

- **Music source offset:** where playback begins inside the selected track.
- **Music-only intro:** how long music plays before narration begins.
- **Music-only outro:** how long music continues after narration ends.
- **Fade in/out:** the music envelope at the beginning and end.
- **Ducking under voice:** the nominal attenuation created by sidechain
  compression while speech is present. A more negative value means deeper ducking.
- **Music/voice gain:** pre-master balance adjustments.

The app shows the sequence as music in → ducked narration → music out. The final
two-pass master targets −16 LUFS and a −2 dBTP ceiling.

## Presets

- **Balanced:** general narration, promos, station IDs, and podcast bumpers.
- **Fast Hit:** short, high-energy imaging with quick transitions.
- **Cinematic:** longer swells, deep ducking, and slower fades.
- **Custom:** begins from Balanced values and keeps manual refinements visible.

## Output formats

- **MP3:** 48 kHz stereo, constant 320 kbps. Best for playout and sharing.
- **WAV:** 48 kHz stereo, 24-bit PCM. Best for further editing and archiving.

RTAI Jingle never overwrites an existing result. Choose a new filename when a
file already exists. Temporary narration and premaster files are removed after
success, cancellation, or error.

## Settings

Use **Tools → Settings** to change the model folder, default output folder, or a
fixed random seed. A fixed seed helps compare voice-control changes; **Random**
allows natural variation between generations.

## Troubleshooting

**Model not installed**  
Use **Tools → Install / verify voice model** and select the folder containing the
download. If the download was interrupted, choose the same folder to resume.

**Not enough disk space**  
Choose another model folder with at least 8 GB free.

**Generation is slow**  
The first run loads the model into memory. The public version 1.0 package uses
CPU synthesis and can take several minutes. FFmpeg mastering begins only after
the voice pass finishes.

**A name is pronounced incorrectly**  
Use the optional pronunciation replacement and provide a spaced or phonetic form.

**Music is too loud below speech**  
Choose Cinematic or make **Ducking under voice** more negative. Adjust music gain
in small 1–2 dB steps.

**The app reports a missing audio tool**  
Use the official release build, which bundles FFmpeg and FFprobe. Source builds
require both executables on `PATH`.

## Privacy and safety

No account or telemetry is used. Your copy and generated files stay local. See
[PRIVACY.md](PRIVACY.md) for the exact network boundary and the project
[SECURITY.md](../SECURITY.md) for responsible disclosure.
