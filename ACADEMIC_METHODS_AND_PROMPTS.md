# RadioTEDU-Imaging: Methods, Prompts, and Reproducibility Record

**Document language:** English  
**Project:** RadioTEDU-Imaging  
**Application:** Automated station imaging for a stream-only university radio service in Ankara, Türkiye  
**Recorded implementation date:** 11 July 2026

## 1. Purpose and evidence status

This document records the methods used to create RadioTEDU station-identification jingles in four formats: Classical, Jazz, Pop, and Rock. It is intended to support an academic Methods section, reproducibility statement, and prompt appendix.

The document separates three kinds of information:

1. **Implemented inputs and procedures:** model settings, prompts, narratives, music-selection rules, and audio-processing parameters used by the Python pipeline.
2. **Observed engineering measurements:** codec, duration, loudness, and true-peak measurements made on the rendered files.
3. **Proposed research evaluation:** perceptual experiments that have not yet been conducted.

Engineering checks do not prove subjective naturalness, professional quality, correct pronunciation, genre suitability, or listener preference. Those outcomes require a controlled listening study.

## 2. Generated artifact set

The numbered corpus contains 36 independently rendered MP3 files:

| Language | Format | Variants |
|---|---|---:|
| English | Classical | 6 |
| English | Jazz | 6 |
| English | Pop | 6 |
| English | Rock | 6 |
| French | Classical | 6 |
| French | Jazz | 6 |

French Pop and Rock narratives were not implemented in this artifact set. An unnumbered operational alias points to variant 01 for each generated language/format pair; aliases are not independent research artifacts.

## 3. End-to-end architecture

The automated pipeline performs the following sequence:

```text
Language and format selection
  -> narrative selection
  -> RadioTEDU pronunciation normalization
  -> Qwen3-TTS VoiceDesign synthesis
  -> deterministic local music-bed selection
  -> 10-second music extraction beginning at source time 10 seconds
  -> voice denoising and dynamic-range processing
  -> speech-keyed sidechain compression of the music
  -> voice/music summation and limiting
  -> lossless 24-bit PCM premaster
  -> measured two-pass loudness normalization
  -> 48 kHz stereo, 320 kbps MP3 output
```

The Qwen model is loaded once and reused during a batch. Each narrative is synthesized independently. No reference-speaker audio, voice clone, or persistent speaker embedding is used.

## 4. Qwen3-TTS configuration

The pipeline uses the instruction-controlled VoiceDesign checkpoint described by the [official Qwen3-TTS repository](https://github.com/QwenLM/Qwen3-TTS) and [VoiceDesign model card](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign).

| Parameter | Implemented value |
|---|---|
| Model ID | `Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign` |
| Device setting | `auto` |
| Data type setting | `auto` |
| Attention implementation | `sdpa` |
| Default language | `English` |
| French-run language override | `French` |
| PyTorch random seed | `20260710` |
| Intermediate voice format | 24-bit PCM WAV |

Automatic device selection checks CUDA first, Apple MPS second, and CPU last. Automatic precision resolves to bfloat16 on CUDA, float16 on MPS, and float32 on CPU. The documented French production run resolved to CPU and `torch.float32`.

The synthesis call is structurally equivalent to:

```python
wavs, sample_rate = model.generate_voice_design(
    text=profile.tts_script(narrative),
    language=selected_language,
    instruct=f"{profile.tts_prompt} {pronunciation_instruction}",
)
```

## 5. Pronunciation control

The public brand is written as **RadioTEDU**. Before synthesis, every occurrence is replaced with **Radio Ted You**. The normalized spelling is used only for Qwen's `text` input; filenames, public copy, and MP3 metadata retain the RadioTEDU spelling.

The exact instruction appended to every genre prompt is:

> Say the station name as two separate English words: 'Ted', rhyming with 'bed', followed by the pronoun 'you'. Never say 'tee-doo', 'tiidu', or spell individual letters.

This is natural-language and orthographic control, not phoneme-level SSML enforcement. Actual pronunciation accuracy should therefore be measured using listener transcription or phonetic analysis.

## 6. Exact Qwen VoiceDesign prompts

The final `instruct` value consists of the genre prompt below, one space, and the pronunciation instruction in Section 5.

| Format | Exact performance prompt |
|---|---|
| Classical | `Sophisticated, calm, deep, highly articulated, professional radio cadence.` |
| Jazz | `Smooth, late-night, relaxed, smoky baritone with rhythmic pacing.` |
| Pop | `High-energy, bright, fast-paced, ultra-dynamic adult radio presenter in their late twenties, confident and contemporary, with a mature adult vocal timbre; never childlike.` |
| Rock | `Gritty edge, powerful, raw, highly compressed, high-impact rock presentation.` |

The Pop prompt explicitly specifies an adult presenter and prohibits a childlike timbre. The performance instructions remain in English during French generation; the narrative and Qwen `language` argument change to French.

## 7. English narrative corpus

The **editorial text** uses the public brand spelling. The **Qwen text** is the exact normalized string submitted for synthesis.

### 7.1 Classical

| Version | Editorial text | Qwen text |
|---:|---|---|
| 01 | From Ankara, timeless masterpieces find their voice. You are listening to RadioTEDU Classical. | From Ankara, timeless masterpieces find their voice. You are listening to Radio Ted You Classical. |
| 02 | Broadcasting from Ankara, where every movement tells a story. This is RadioTEDU Classical. | Broadcasting from Ankara, where every movement tells a story. This is Radio Ted You Classical. |
| 03 | Ankara's home for symphonies, concertos, and quiet reflection. Stay with RadioTEDU Classical. | Ankara's home for symphonies, concertos, and quiet reflection. Stay with Radio Ted You Classical. |
| 04 | From the heart of Ankara, the world's great composers live on. RadioTEDU Classical. | From the heart of Ankara, the world's great composers live on. Radio Ted You Classical. |
| 05 | Elegant sound, enduring beauty, broadcasting from Ankara. You are with RadioTEDU Classical. | Elegant sound, enduring beauty, broadcasting from Ankara. You are with Radio Ted You Classical. |
| 06 | Ankara, take a breath and enter a world of timeless music. RadioTEDU Classical. | Ankara, take a breath and enter a world of timeless music. Radio Ted You Classical. |

### 7.2 Jazz

| Version | Editorial text | Qwen text |
|---:|---|---|
| 01 | From Ankara, unwind your mind. The campus meets the soul of improvisation. RadioTEDU Jazz. | From Ankara, unwind your mind. The campus meets the soul of improvisation. Radio Ted You Jazz. |
| 02 | Late nights, warm grooves, and open possibilities, broadcasting from Ankara. RadioTEDU Jazz. | Late nights, warm grooves, and open possibilities, broadcasting from Ankara. Radio Ted You Jazz. |
| 03 | Ankara swings differently after dark. Follow the rhythm on RadioTEDU Jazz. | Ankara swings differently after dark. Follow the rhythm on Radio Ted You Jazz. |
| 04 | From Ankara, brushed drums, blue notes, and music without limits. RadioTEDU Jazz. | From Ankara, brushed drums, blue notes, and music without limits. Radio Ted You Jazz. |
| 05 | The sound of improvisation, live from the heart of Ankara. This is RadioTEDU Jazz. | The sound of improvisation, live from the heart of Ankara. This is Radio Ted You Jazz. |
| 06 | Ankara, settle in and let the next solo take over. RadioTEDU Jazz. | Ankara, settle in and let the next solo take over. Radio Ted You Jazz. |

### 7.3 Pop

| Version | Editorial text | Qwen text |
|---:|---|---|
| 01 | From Ankara. Non-stop hits, zero filler. Your campus, your soundtrack. RadioTEDU Pop! | From Ankara. Non-stop hits, zero filler. Your campus, your soundtrack. Radio Ted You Pop! |
| 02 | Ankara, your day just found its soundtrack. Turn it up with RadioTEDU Pop! | Ankara, your day just found its soundtrack. Turn it up with Radio Ted You Pop! |
| 03 | Fresh hits, bright energy, and the sound of campus, live from Ankara. RadioTEDU Pop! | Fresh hits, bright energy, and the sound of campus, live from Ankara. Radio Ted You Pop! |
| 04 | From Ankara to your headphones, the biggest songs keep moving. RadioTEDU Pop! | From Ankara to your headphones, the biggest songs keep moving. Radio Ted You Pop! |
| 05 | Your city, your campus, your music, broadcasting from Ankara. This is RadioTEDU Pop! | Your city, your campus, your music, broadcasting from Ankara. This is Radio Ted You Pop! |
| 06 | Ankara, stay loud, stay current, and keep the hits coming. RadioTEDU Pop! | Ankara, stay loud, stay current, and keep the hits coming. Radio Ted You Pop! |

### 7.4 Rock

| Version | Editorial text | Qwen text |
|---:|---|---|
| 01 | From Ankara. Amplifying TED University. Turn it loud, rock it hard. RadioTEDU Rock. | From Ankara. Amplifying TED University. Turn it loud, rock it hard. Radio Ted You Rock. |
| 02 | Ankara, plug in and push the volume higher. This is RadioTEDU Rock. | Ankara, plug in and push the volume higher. This is Radio Ted You Rock. |
| 03 | Big riffs, hard drums, and zero compromise, broadcasting from Ankara. RadioTEDU Rock. | Big riffs, hard drums, and zero compromise, broadcasting from Ankara. Radio Ted You Rock. |
| 04 | From the heart of Ankara, guitars up and limits off. RadioTEDU Rock. | From the heart of Ankara, guitars up and limits off. Radio Ted You Rock. |
| 05 | Ankara's loudest campus signal is alive. Turn it up on RadioTEDU Rock. | Ankara's loudest campus signal is alive. Turn it up on Radio Ted You Rock. |
| 06 | Raw energy, real guitars, broadcasting from Ankara. You are listening to RadioTEDU Rock. | Raw energy, real guitars, broadcasting from Ankara. You are listening to Radio Ted You Rock. |

## 8. French narrative corpus

French was implemented for Classical and Jazz only.

### 8.1 Classical

| Version | Editorial text | Qwen text |
|---:|---|---|
| 01 | Depuis Ankara, les chefs-d'œuvre intemporels trouvent leur voix. Vous écoutez RadioTEDU Classique. | Depuis Ankara, les chefs-d'œuvre intemporels trouvent leur voix. Vous écoutez Radio Ted You Classique. |
| 02 | Depuis Ankara, où chaque mouvement raconte une histoire. Ici RadioTEDU Classique. | Depuis Ankara, où chaque mouvement raconte une histoire. Ici Radio Ted You Classique. |
| 03 | À Ankara, votre rendez-vous avec les symphonies, les concertos et la sérénité. Restez sur RadioTEDU Classique. | À Ankara, votre rendez-vous avec les symphonies, les concertos et la sérénité. Restez sur Radio Ted You Classique. |
| 04 | Au cœur d'Ankara, les grands compositeurs du monde continuent de vivre. RadioTEDU Classique. | Au cœur d'Ankara, les grands compositeurs du monde continuent de vivre. Radio Ted You Classique. |
| 05 | Élégance sonore, beauté éternelle, depuis Ankara. Vous êtes sur RadioTEDU Classique. | Élégance sonore, beauté éternelle, depuis Ankara. Vous êtes sur Radio Ted You Classique. |
| 06 | Ankara, respirez et entrez dans un monde de musique intemporelle. RadioTEDU Classique. | Ankara, respirez et entrez dans un monde de musique intemporelle. Radio Ted You Classique. |

### 8.2 Jazz

| Version | Editorial text | Qwen text |
|---:|---|---|
| 01 | Depuis Ankara, détendez-vous. Le campus rencontre l'âme de l'improvisation. RadioTEDU Jazz. | Depuis Ankara, détendez-vous. Le campus rencontre l'âme de l'improvisation. Radio Ted You Jazz. |
| 02 | Nuits tardives, grooves chaleureux et horizons ouverts, depuis Ankara. RadioTEDU Jazz. | Nuits tardives, grooves chaleureux et horizons ouverts, depuis Ankara. Radio Ted You Jazz. |
| 03 | À Ankara, le swing change de couleur après la tombée de la nuit. Suivez le rythme sur RadioTEDU Jazz. | À Ankara, le swing change de couleur après la tombée de la nuit. Suivez le rythme sur Radio Ted You Jazz. |
| 04 | Depuis Ankara, balais, notes bleues et musique sans limites. RadioTEDU Jazz. | Depuis Ankara, balais, notes bleues et musique sans limites. Radio Ted You Jazz. |
| 05 | Le son de l'improvisation, au cœur d'Ankara. Ici RadioTEDU Jazz. | Le son de l'improvisation, au cœur d'Ankara. Ici Radio Ted You Jazz. |
| 06 | Ankara, installez-vous et laissez le prochain solo vous emporter. RadioTEDU Jazz. | Ankara, installez-vous et laissez le prochain solo vous emporter. Radio Ted You Jazz. |

## 9. Music-bed selection and licensing

The application scans the top level of `music_pool/{genre}/` for `.mp3` and `.wav` files. Filenames are sorted deterministically. A multi-version run uses the first *n* unique candidates and fails when fewer than *n* beds exist.

Each recording must be at least 20 seconds long. FFmpeg extracts a 10-second segment beginning at source time 10.000 seconds. This is deterministic selection, not automatic energy, beat, chorus, onset, or semantic-content detection. “High energy” was a source-curation objective rather than a computed metric.

The 24 documented beds are recordings by Kevin MacLeod ([incompetech.com](https://incompetech.com)) licensed under [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/).

**Required attribution:** Music by Kevin MacLeod (incompetech.com), licensed under CC BY 4.0.

| Format | Version | Recording |
|---|---:|---|
| Classical | 01 | Egmont Overture |
| Classical | 02 | Brandenburg Concerto No. 4 in G, Movement I |
| Classical | 03 | Aquarium |
| Classical | 04 | Hall of the Mountain King |
| Classical | 05 | Danse Macabre |
| Classical | 06 | Fox Tale Waltz Part 1 Instrumental |
| Jazz | 01 | George Street Shuffle |
| Jazz | 02 | Apero Hour |
| Jazz | 03 | Backbay Lounge |
| Jazz | 04 | Deuces |
| Jazz | 05 | Jazz Brunch |
| Jazz | 06 | Night in Venice |
| Pop | 01 | Happy Alley |
| Pop | 02 | Blown Away |
| Pop | 03 | Glitter Blast |
| Pop | 04 | Life of Riley |
| Pop | 05 | Werq |
| Pop | 06 | Aerosol of My Love |
| Rock | 01 | Big Rock |
| Rock | 02 | Burn the World Waltz |
| Rock | 03 | Cool Rock |
| Rock | 04 | Exhilarate |
| Rock | 05 | Feral Angel Waltz |
| Rock | 06 | Metalmania |

## 10. Production matrix

| Format | Editorial FX direction | Nominal ducking | Sidechain ratio | Attack | Release | Music fades |
|---|---|---:|---:|---:|---:|---:|
| Classical | Soft orchestral swell / vinyl crackle layer | -18 dB | 4.000:1 | 45 ms | 900 ms | 2.5 s |
| Jazz | Brushed snare hit / low sub-bass drops | -15 dB | 2.667:1 | 30 ms | 650 ms | 2.0 s |
| Pop | Electronic synth risers / white noise laser sweeps | -12 dB | 2.000:1 | 8 ms | 250 ms | 1.2 s |
| Rock | Industrial guitar feedback / heavy drum slams | -10 dB | 1.714:1 | 5 ms | 180 ms | 1.0 s |

The editorial FX descriptions are profile metadata. The implemented graph does not synthesize separate vinyl-crackle, snare, sub-bass, riser, laser-sweep, feedback, or drum-slam stems. Genre character comes from the selected recordings, performance prompt, fades, and dynamics settings.

The listed ducking values are nominal design targets rather than constant attenuation. The compressor remains signal-dependent. At a reference 24 dB of detector-threshold headroom, the target magnitude \(D\) is converted to ratio \(R\) using:

\[
R = \frac{1}{1-D/24}.
\]

## 11. FFmpeg signal chain

The implementation uses FFmpeg's official [`anlmdn`](https://ffmpeg.org/ffmpeg-filters.html#anlmdn), [`sidechaincompress`](https://ffmpeg.org/ffmpeg-filters.html#sidechaincompress), and [`loudnorm`](https://ffmpeg.org/ffmpeg-filters.html#loudnorm) filters.

### 11.1 Music branch

1. `atrim=start=10.000:duration=10.000`.
2. Reset timestamps.
3. Resample to 48,000 Hz floating-point stereo.
4. Apply the genre-specific fade-in and fade-out.
5. Apply fixed pre-ducking bed gain of `0.60` linear amplitude.

### 11.2 Voice branch

| Stage | Setting |
|---|---|
| Denoising | `anlmdn=s=0.0005:p=0.002:r=0.006:o=o` |
| High-pass filter | 75 Hz |
| Low-pass filter | 16,500 Hz |
| Voice compressor | threshold `0.125`, ratio `3:1`, attack `5 ms`, release `80 ms`, makeup `1.5` |
| Resampling/layout | 48,000 Hz, floating-point stereo |
| Voice entrance delay | 350 ms |
| Duration | padded and trimmed to 10 seconds |

The conditioned voice is split into an audible voice path and a sidechain-key path.

### 11.3 Ducking and summation

The music is the processed input of `sidechaincompress`; the voice is the detector input. The detector threshold is `0.063096` linear amplitude, approximately -24 dB relative to full scale. The ducked music and audible voice are summed with `amix`. A limiter follows with linear ceiling `0.794328`, 5 ms attack, 50 ms release, and automatic level normalization disabled.

### 11.4 Two-pass mastering

The first render stage writes a 48 kHz stereo, 24-bit PCM WAV premaster. FFmpeg analyzes it using:

```text
loudnorm=I=-16:TP=-2:LRA=7:print_format=json
```

The measured integrated loudness, loudness range, true peak, threshold, and target offset are supplied to a second linear `loudnorm` pass. A final limiter follows. This performs only one lossy MP3 encode.

### 11.5 Final encoding

| Property | Value |
|---|---|
| Encoder | `libmp3lame` |
| Nominal bitrate | 320 kbps |
| Sample rate | 48,000 Hz |
| Channels | Stereo |
| Target integrated loudness | -16 LUFS |
| Target maximum true peak | -2 dBTP |
| Xing header | Disabled |
| Artist metadata | `RadioTEDU-Imaging` |

Temporary files are used during rendering. The completed MP3 replaces its destination atomically only after successful validation.

## 12. Reproduction commands

### 12.1 English, all formats, six variants

```powershell
python radio_tedu_imaging.py --root "C:\path\to\project" --versions 6
```

### 12.2 French Classical and Jazz, six variants

```powershell
python radio_tedu_imaging.py `
  --root "C:\path\to\project" `
  --language French `
  --genre classical `
  --genre jazz `
  --versions 6
```

## 13. Observed engineering QA

The 36 numbered artifacts were analyzed with FFprobe, fully decoded with FFmpeg, and measured after MP3 encoding.

| Check | Observation |
|---|---|
| Numbered artifacts | 36 |
| Full decodes | 36/36 |
| Codec/layout | MP3, 48 kHz, stereo |
| Unique file hashes | 36/36 |
| Duration range | 10.032–10.080 seconds |
| Reported bitrate range | 320,088–320,442 bit/s |
| Integrated loudness range | -17.02 to -15.94 LUFS |
| True-peak range | -6.28 to -1.95 dBTP |
| Unit tests | 19/19 passed |

These measurements demonstrate file integrity and proximity to engineering targets. They are not perceptual-quality results.

## 14. Limitations and threats to validity

1. No blinded human listening study has been conducted.
2. Pronunciation was prompted but not independently transcribed or phonetically scored.
3. A fixed random seed does not guarantee bit-identical output across hardware and software versions.
4. Each line is generated independently, so speaker identity is not explicitly locked across variants.
5. Multiple vocal attributes are combined in each genre prompt, preventing causal isolation of individual adjectives.
6. French was implemented only for Classical and Jazz.
7. The pronunciation instruction remains English during French generation.
8. Music selection is filename-based rather than content-aware.
9. Editorial FX labels are not independent effect stems.
10. Actual sidechain attenuation varies with the speech envelope.
11. Loudness statistics for approximately 10-second programs can be sensitive to content and gating.
12. Researchers redistributing the audio must preserve attribution and independently review licensing obligations.

## 15. Proposed listening-study design

The following is proposed future work and must not be described as completed research.

### 15.1 Research questions

- Does genre-specific VoiceDesign prompting improve perceived genre congruence compared with a neutral prompt?
- Does `Radio Ted You` normalization plus the pronunciation instruction improve station-name accuracy compared with literal `RadioTEDU` input?
- Do genre-specific ducking profiles improve intelligibility without reducing perceived musical impact?
- Are quality and intelligibility ratings consistent between English and French Classical/Jazz items?

### 15.2 Controlled conditions

1. Genre prompt versus neutral prompt.
2. Literal `RadioTEDU` versus `Radio Ted You` versus normalized text plus pronunciation instruction.
3. No ducking versus a common ducking profile versus genre-specific ducking.
4. Music-only, voice-only, and complete-mix reference conditions.

Narrative, music segment, loudness, and seed should be controlled within comparisons. Conditions should be randomized and concealed from participants.

### 15.3 Measures

| Construct | Suggested measure |
|---|---|
| Naturalness | Five- or seven-point mean-opinion score |
| Professional radio quality | Defined Likert-scale item |
| Genre congruence | Forced-choice format label and confidence |
| Intelligibility | Orthographic transcription and word-error rate |
| Station-name pronunciation | “Ted You,” “tee-doo/tiidu,” spelled letters, or other |
| Voice/music balance | Categorical and continuous rating |
| Listener preference | Controlled pairwise choice |
| Loudness | Integrated LUFS, LRA, and dBTP |
| Ducking behavior | Gain-reduction depth, attack, release, and recovery |

For repeated ratings, mixed-effects models with listener and item as random effects are appropriate. Report effect sizes and confidence intervals, correct for multiple comparisons, and publish anonymized data and analysis code where ethics and licensing permit.

## 16. Paper-ready Methods paragraph

> We implemented an automated station-imaging pipeline in Python using the Qwen3-TTS 1.7B VoiceDesign model for instruction-controlled speech generation and FFmpeg for deterministic audio post-production. Four genre profiles—Classical, Jazz, Pop, and Rock—specified natural-language performance instructions and six English station-identification narratives each; Classical and Jazz additionally included six French narratives each. Before synthesis, the brand form “RadioTEDU” was normalized to “Radio Ted You,” and a pronunciation instruction was appended to the genre prompt. Each voiceover was paired with a distinct locally stored CC BY 4.0 music bed. A 10-second bed excerpt beginning at source time 10 seconds was faded and compressed through a speech-keyed sidechain. The voice underwent non-local-means denoising, band limiting, and dynamic compression. A 24-bit PCM premaster was measured and normalized through a two-pass EBU R128 workflow targeting -16 LUFS integrated loudness and -2 dBTP before encoding as 48 kHz stereo MP3 at a nominal 320 kbps. The resulting corpus comprised 36 numbered jingles.

Terms such as “professional,” “natural,” and “genre appropriate” should be reported as findings only after perceptual evaluation.

## 17. Primary references

1. Hu, H., Zhu, X., He, T., Guo, D., Zhang, B., Wang, X., Guo, Z., Jiang, Z., Hao, H., Guo, Z., Zhang, X., Zhang, P., Yang, B., Xu, J., Zhou, J., & Lin, J. (2026). *Qwen3-TTS Technical Report*. arXiv:2601.15621. [Official repository](https://github.com/QwenLM/Qwen3-TTS).
2. Qwen Team. *Qwen3-TTS-12Hz-1.7B-VoiceDesign model card*. [Hugging Face](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign).
3. FFmpeg Project. *FFmpeg Filters Documentation*. [Official documentation](https://ffmpeg.org/ffmpeg-filters.html).
4. Creative Commons. *Attribution 4.0 International*. [License deed](https://creativecommons.org/licenses/by/4.0/).

```bibtex
@article{Qwen3-TTS,
  title={Qwen3-TTS Technical Report},
  author={Hangrui Hu and Xinfa Zhu and Ting He and Dake Guo and Bin Zhang and Xiong Wang and Zhifang Guo and Ziyue Jiang and Hongkun Hao and Zishan Guo and Xinyu Zhang and Pei Zhang and Baosong Yang and Jin Xu and Jingren Zhou and Junyang Lin},
  journal={arXiv preprint arXiv:2601.15621},
  year={2026}
}
```

## 18. Reproducibility checklist

- [x] Model identifier, language, seed, and inference settings recorded.
- [x] Exact genre prompts recorded.
- [x] Exact pronunciation instruction recorded.
- [x] Editorial and synthesis-normalized narratives recorded.
- [x] Music-selection method and license attribution recorded.
- [x] DSP, ducking, mastering, and encoding settings recorded.
- [x] Artifact counts and engineering QA recorded.
- [x] Limitations separated from verified results.
- [ ] Controlled listening study completed.
- [ ] Pronunciation independently annotated.
- [ ] Statistical analysis and evaluation dataset published.

The unchecked items are proposed research activities, not missing implementation documentation.
