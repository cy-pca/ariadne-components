# Speech components: plan

Two components and an app for this library: **Transcribe**, speech to text from the microphone,
live, or from a recording (a sound file, or a video file's sound), and **Speak**, text to speech
from a prompt that is typed or filled from a file. Both let the user choose the model.

They are documents, as the earth is: no compiled code. Everything they stand on is libcvc's
speech service ([ARIADNE_SPEECH.md](https://github.com/transfix/libcvc/blob/master/docs/roadmap/ARIADNE_SPEECH.md),
phase SP8 there; the roadmap is in transfix/libcvc#2037 until it merges) and the engines and
models in cvcpkg (`audio-cpp`, `whisper-cpp`, their CUDA builds and model packages).

Status: checked against libcvc master with SP0 (transfix/libcvc#2068) on 2026-12-26; every
statement about libcvc below was read in its source. Phase C0 is being written.

## 1. The ask

- **Mic to text, live,** through the path cyprty already uses for the microphone: the conference
  component's mic stream, not a capture of the speech service's own.
- **Recordings to text:** a sound file, a video file with sound, or sound held by a program (an
  object or blob: an HTTP reply's body, a clip another component made).
- **Text to speech from a prompt:** typed by hand, or filled from a dropped or picked file (text,
  Markdown, PDF, and other document types).
- **The model is the user's choice,** in both directions.

## 2. What it stands on

libcvc's SP0 (transfix/libcvc#2068) adds the speech service, its forms and a fake provider for
tests. The components use these forms and nothing else of the service:

| Form | Used by | For |
|---|---|---|
| `speech-listen SOURCE TARGET [params]`, `speech-stop TARGET` | Transcribe | live text from a stream: `TARGET.partial`, `.final` (one final a line), `.finals`, `.heard`, `.segments` (data), the job keys, and the choice at `.provider`, `.where`, `.model`, `.why` |
| `speech.transcribe-start SOURCE [params] TARGET` | Transcribe | a recording to text, as a job |
| `speech.say-start TEXT [params] TARGET` | Speak | text to speech, as a job; `to` is `"local"` (the speakers), `"clip"` (kept, `result.uri` a `speech://clip/N`) or `(dict "stream" TOKEN)` |
| `speech.text-of-start FILE [params] TARGET` | Speak | a picked file's text, for the prompt: `{text type name chars pages title}` |
| `speech.models [task]` | both | the model pickers; mirrored at `speech.models.<asr\|tts\|all>` (data) and `.count` |
| `speech.voices MODEL` | Speak | the voice picker; returns a list and mirrors nothing, so an action writes the options |
| `speech.prefs`, `speech.prefs-set` | both | the user's choices (`asr_model`, `tts_model`, `voice`, `language`, `placement`, `server_audio`) |
| `speech.caps` | both | what this host can do: `providers`, `asr`, `tts`, `live`, `output`, and a dict per provider; mirrored at `speech.caps.*` (true and false as `1` and `0`, providers joined by commas) |
| `speech.forget URI` | Speak | lets a clip go |
| `job.cancel` | both | Stop |

**Jobs.** A `-start` form writes, under its target, `busy`, `stoppable`, `progress` (an integer, 0
to 100, so a `progress:` bar needs `hi: 100`), `status`, `phase`, `pid`, `stats.work_ms` and
`result`. `result` is on the data channel: read it with `state-data-get`.

**Errors come two ways.**
- **Raised at the call** (a `ValueError`), so every `-start` is wrapped in `try`:
  - bad parameters, an empty text, a text over 4 MiB;
  - a model no provider has: "speech.transcribe: no provider here has M: install it (cvcpkg
    install whisper-cpp-model-...), or pick one (speech.models asr)" (`audio-cpp-model-...` for
    TTS), with "(your choice in speech.prefs)" when the model came from the user's choice;
  - a voice the model lacks;
  - `to "local"` where the host has no audio output.
- **Ending the job** with `status` "failed: MESSAGE": a recording that isn't WAV, unreadable
  text, an engine error.

There is no `error` key.

**The user's choices** are kept by the host's settings store, for every document. `arigl` has one
only for `run` with saved settings; under `arigl test` they live in memory. A manual run with
`CVC_SPEECH_FAKE=1` should pass `--no-saved-settings`, or a pick of the fake model is saved into
the user's real choices.

**`speech.caps.output`** says the host installed an audio output, not that its device will open:
`to "local"` can still fail where it is `1`.

What SP0 does not do yet, and where it comes from:

| Missing | Comes with |
|---|---|
| Any real engine: SP0's only provider is the fake one (`CVC_SPEECH_FAKE=1`, read by the host when it starts; a document can't set it) | SP1 (the engine on this device), SP2 (the room's server), SP4 (the browser) |
| Recordings other than WAV, video files among them | SP1 (FFmpeg's decoder natively), SP4 (`decodeAudioData` in a page); see G1 |
| PDF, HTML, DOCX, ODT, EPUB for the prompt (SP0 reads plain text and Markdown as text) | SP11 |
| Dropping a file on a window | SP9 |
| Room on the conference mic for the tap (it opens the mic with 2 subscribers) | D13 in ARIADNE_SPEECH.md |

### The hosts

What each stock host gives the components (SP0's forms are registered by `ari` and by the hosts
built on cvcGL's `AriRuntime`):

| Host | Speech forms | Microphone (`stream-open`, `stream-capture-audio`) | Audio output (`to "local"`) | Player (`audio:`, `video:`) | Clipboard |
|---|---|---|---|---|---|
| `arigl` in a window | yes | yes | yes | yes (FFmpeg) | yes (ImGui) |
| `arigl test` | yes | yes | **no** | yes (FFmpeg) | yes |
| `arigl --terminal` | **no** (L1) | yes | no | yes (FFmpeg) | yes |
| `ariglx` | yes | yes | yes | yes | yes |
| arigl-web (a page) | yes | yes, after the permission prompt and a first gesture | yes | yes (the browser's) | yes (`writeText`) |
| `ari` (FTXUI, tvision) | yes | **no** | no | no | yes (OSC 52; TClipboard) |
| `ari-media` | yes | no | no | yes (FFmpeg) | yes |
| pycvc_gl | yes | once streaming is on | no | yes | backend's |
| an application the shell runs in a process of its own | **no**: each call goes to the shell, which refuses a form it was not granted (L6) | no | no | PNG, JPEG and MP4 only | no |

So the microphone works only in `arigl` and `ariglx` windows, `arigl test`, arigl-web and pycvc_gl,
and the speakers only in `arigl` and `ariglx` windows and arigl-web.

## 3. Transcribe (`components/speech_transcribe.ari`)

Loaded as `cvc://components/ariadne-components/speech_transcribe.ari`, in a viewer window or a
shell, as the earth is. One window, top to bottom:

1. **Source**: *Microphone* or *Recording*; *Microphone* only where the host can capture and
   listen (`has?` of `stream-open`, `stream-capture-audio` and `speech-listen`, and
   `speech.caps.live`), with a line saying why not elsewhere.
   - *Microphone*: an input combo, a mute toggle, Start and Stop.
   - *Recording*: Open (a `file-pick`), a URL field with Fetch, and the recording's name, type and
     size.
2. **Model**: the ASR model combo (from `speech.models.asr`), the language (*auto* or one the
   model lists), and a line showing where the last request ran and why.
3. **Transcript**: a `text_view:` with the final text and the partial line under it while live; a
   `progress:` bar with Stop for a recording; a table of segments with their times.
4. **Actions**: Copy (`clipboard-set`, where the host has a clipboard) and Clear. Save as text and
   as subtitles wait for G3.

### The microphone

The component uses the conference's way of opening a mic, so the device choice, echo
cancellation and mute are the same as in a call:

- **In a room** the host document already has the conference's `mic_token`. It hands the token
  over (`--stream TOKEN` in the `load:`'s `argv:`), and Transcribe calls
  `(speech-listen (dict "stream" TOKEN) "transcribe.live" params)`. It opens no mic of its own.
  Muting the conference's mic silences the transcript too. This needs the conference to open its
  mic with room for one more subscriber (D13); when there is none, `speech-listen` raises a
  `RuntimeError` ("takes no more subscribers") and the component shows it.
- **On its own** (the Speech app, or a document with no conference) it opens the mic as
  `conference-media-open` does, with one difference: `speech-listen` subscribes a ring 8 chunks
  deep, so the stream needs `subscriber_depth` 8 (the default of 3 is refused):
  `(stream-open (dict "id" "speech_mic" "codec" "f32" "rate" 48000 "ch" 1 "frames_per_chunk" 1024
  "subscriber_depth" 8 "expected_subscribers" 1))`, then `(stream-capture-audio token (dict
  "device" N "rate" 48000 "ch" 1 "frames" 1024))`. Stop calls `speech-stop` and `stream-close`.
- **The input combo** is an index into the system's capture devices (G2: no verb lists them), plus
  a test tone, the capture graph `(dict "rate" 48000 "ch" 1 "frames" 1024 "tone" (dict "hz" 440))`
  as `conference.ari`'s synthetic camera uses. The tone's `rate`, `ch` and `frames` must match the
  stream's; a larger chunk is dropped without a word.
- **Nothing heard.** A page reports a refused microphone only on its console (L7), so the
  component says "no audio heard" when `transcribe.live.heard` stays 0 a few seconds after Start.

### Recordings

Each source ends as one of SP0's `SOURCE` shapes, passed to `speech.transcribe-start`:

| What the user does | `SOURCE` |
|---|---|
| Opens a sound or video file | `(dict "file" HANDLE)`, the `file-pick` handle |
| Drops one on the window (SP9) | the same handle, from `on_drop:` |
| Gives a URL | `(dict "bytes" BODY "type" MIME "name" NAME)`, from `http-request` with `max_bytes` (SP0 refuses `http:` and `https:` URIs as a `SOURCE`; the host must allow the origin, `--net-allow`) |
| Another component's sound | `(dict "bytes" B "type" T)`, or `(dict "uri" "speech://clip/N")` for a clip Speak kept |

- **A `uri` source** is resolved without the document's directory and through the 16 MiB file
  reader (L5), so the components pass bytes for files and use `uri` only for clips.
- **Video files** go the same way as sound files: the host decodes the file's sound and drops the
  pictures. Natively that is libcvc's `media_decoder`, which already opens whole media files and
  gives their sound as 48 kHz float, linked against cvcpkg's `ffmpeg-lgpl` (FFmpeg's own decoders,
  AAC among them, with Opus, MP3 and Vorbis). In a page it is `decodeAudioData`. SP0 reads WAV
  only, and a recording that isn't WAV ends the job with "failed: ... is not a WAV file"; G1 asks
  SP1 and SP4 to take the common video containers (MP4/M4A, MOV, WebM, MKV) from the start.
- **Showing a video beside its transcript** needs a URI for the picked file (G7): `video:` takes
  a URI, and a `file-pick` handle has none. Seeking works: with `bind: transcribe.player`, writing
  `transcribe.player.seek` (seconds) seeks and `transcribe.player.playing` "1" plays from there, so
  a click on a segment (a `table:` row, or a `chart:`'s `pick:`) can jump the video. The widget
  must be drawn; a player that isn't drawn is paused and closed.
- **Long recordings** show progress through the file and can be stopped; the text so far stays.

### What it writes

Under `transcribe.*` in its scope, so a host document can read it: `live.*` (the `speech-listen`
keys), `job.*` (the recording's job keys), `text` (the transcript so far), `segments` (data),
`rows` (the table), `source.*`, `mic.*`, `model`, `language`, and `error`. A host document can
drive it through `transcribe.request` (`mic-start`, `mic-stop`, `transcribe-uri`, `cancel`,
`clear`).

## 4. Speak (`components/speech_speak.ari`)

One window, top to bottom:

1. **Prompt**: a `message_input:` with `live: true` (without it the draft reaches its key only
   when the field loses focus), multi-line, `send:` "Speak" (Enter speaks, Shift+Enter adds a
   line), `max_length:` 4 MiB. Its `on:` reads the text as `(get-attr event "text")`, and the
   field empties itself after a send, so the component keeps the last text. Open picks a file and
   runs `speech.text-of-start`; the text it returns **fills the prompt** (it shows while the field
   isn't being edited), where the user reads and edits it before speaking. Dropping a file does
   the same (SP9). Under the prompt: its length in characters; how long it would take to speak
   waits for G5.
2. **Voice**: the TTS model combo, the voice combo (from `speech.voices`, written by an action),
   the language, and a speed slider (0.25 to 4).
3. **Output**: *Keep as a clip* (`to "clip"`) everywhere, and *Speakers* (`to "local"`) where
   `speech.caps.output` is `1`; the component starts on the clip where there is no output. Later,
   in a room, *Into the call* (`to (dict "stream" TOKEN)`, SP6).
4. **Controls**: Speak, Stop (`job.cancel`, quiet at once), a `progress:` bar over the pieces
   spoken, and the choice line.
5. **The clip**, when one was kept: an `audio:` widget playing its `speech://clip/N` where the host
   has a player, and Forget (`speech.forget`). Every speech host already resolves `speech://`
   (SP0 registers the scheme and serves a clip as 16-bit PCM WAV), so `audio:` can play it; that
   cvcpkg's FFmpeg demuxes WAV, and that a page's player takes the untyped data, are still to be
   seen (G11). Save as WAV waits for G4: `save-url` refuses `speech://`.

Long text is spoken sentence by sentence (SP0 splits it into pieces of at most 400 characters),
so playback starts with the first sentence and Stop is quick. An application keeps at most 64
clips, so a new clip forgets the last one.

What it writes, under `speak.*`: `prompt`, `last`, `file.*` (the text-of job),
`job.*`, `clip` (the last clip's URI), `model`, `voice`, `language`, `speed`, `output`, and
`error`. It takes `speak.request` (`speak`, `cancel`, `forget`, `read-uri`).

## 5. The pickers, and the user's choice

- **The model combo** lists the ids of `speech.models` for its task, with "auto" first; a line
  under it shows the chosen model's `where`, `tier`, size (`bytes`) and whether it is `installed`.
  A combo with computed options stores the option's text, so the options are the ids.
- **Picking one** calls `speech.prefs-set` (`asr_model`, `tts_model` or `voice`), so every
  component and every run gets it. The components never call it at start-up, only on a pick.
- **A model that can't run here** is not swapped for another: the `-start` call raises with how
  to get it (§2), and the component shows that text.
- **Where it runs** (`speech.provider`, `speech.where`, `speech.why`, written at the document's
  root by each job) is always shown, since a server provider sends the user's audio off the
  device.

The two components each carry their own pickers; with a third speech component, the pickers move
to a shared `components/speech_models.ari` (CD3).

## 6. The Speech app

- `apps/speech/main.ari`: Transcribe and Speak, each in its own window, with a menu to show
  either. They are mounted as the app's own (`catalog` "1"), so they run in its process with its
  grants and share its clips: a file mount would be sandboxed, and every speech, stream and file
  form would be refused there.
- `bin/speech`, `bin/speech.cmd`: the launchers. On a desktop they run `arigl run`; in a terminal
  they run `ari run`, which has the speech forms but no microphone, and never
  `arigl run --terminal`, which has a microphone but no speech forms (L1).
- `apps/catalog.json` and `site/components.json`: the shell's *Apps > Speech* and a gallery card
  (C6).
- `web/`: a page config of its own (the earth's serves only the earth), with the speech worker and
  the operator's model manifest when SP4 lands, and `--net-allow` for the operator's server when
  SP2 does.
- The `ariadne-components` package does not depend on the engines or the models: a component asks
  the host what it can do. The components' page, `docs/speech.md`, says which cvcpkg packages
  give a host real speech.

## 7. Tests

All of them run against SP0's fake provider, so they need no model and no GPU. The fake hears
each sound in a recording as "sound N" (a sound ends at 0.2 s below -40 dBFS) and speaks each
piece of text as a tone, 0.06 s a character with 0.2 s of quiet after it.

- **Each document's `tests:` block**, run by `arigl test` and `ari test`. `arigl test` plays no
  scripted input, so the tests are programs that call the components' functions and requests,
  not clicks; each starts with a guard that skips it where `speech.caps` is missing or the fake
  provider isn't there.
  - Transcribe hears a fixture WAV (read with `data-load ... "bytes"` and passed as bytes) as
    "sound 1 sound 2" (a recording's text joins finals with a space; `speech-listen`'s `final`
    puts one a line), with two segments at 0 and 1.0 s; a missing model gives the install
    message; a file that isn't WAV fails; Stop cancels.
  - Speak turns "Hello there. How are you?" into a clip of two pieces, 1.84 s; reads a Markdown
    file into the prompt; lists the fake voices; refuses the speakers where there is no output.
  - The app speaks a prompt into a clip and transcribes the clip.
- **The microphone without a device** (`arigl test` only): the capture tone feeds the stream, and
  the fake hears it. A steady tone is one sound, so the test mutes the stream for half a second
  (muting sends silence) to end it, which gives a final.
- **Fixture:** `tests/fixtures/two_sounds.wav`, made by `tools/make_speech_fixture.py` (16 kHz
  mono, 16-bit: 0.5 s of tone, 0.5 s quiet, 0.3 s tone, 0.3 s quiet), as libcvc's own speech test
  makes it. When G1 lands, a short MP4 (AAC) and a WebM (Opus) with sound join it; cvcpkg's
  `ffmpeg-cli` has no audio codecs, so they are made once with an FFmpeg that encodes audio, and
  the script records the command.
- **`tests/speech.sh`** runs the checks, both hosts' tests with and without the fake, snapshots
  and the launchers' dry runs. It skips, saying why, when `arigl info --functions` lists no
  `speech.caps`: no published host carries SP0 yet, and SP0 still reports libcvc 4.0.23 (L2), so
  CI skips it until a release with SP0 is on cvcpkg.org. Until then it runs against a local SP0
  build (`docs/development.md`).
- **Snapshots** of both windows in `arigl` and `ari`; the web page's wait for its own config (C3).
- **Document coverage** joins the existing lane (`ci/ari_coverage`).
- **By hand:** the real microphone (`CVC_SPEECH_FAKE=1 arigl run --no-saved-settings
  apps/speech/main.ari`, Microphone, input 0: speaking gives "sound N" lines) and the clip's
  playback.

## 8. Gaps this plan adds to libcvc and cvcpkg

| # | Gap | Proposal |
|---|---|---|
| G1 | Video files' sound | **Done natively in SP1:** cvcMedia's decoder (`register_speech_decoder`, in arigl, ariglx and ari-media) opens a recording for its sound alone: MP3, Ogg, Opus, FLAC, AAC/M4A, and MP4, MOV, MKV and WebM, checked with real speech in each. `ari`, with no FFmpeg, reads WAV only. SP4 still has to do the same with `decodeAudioData` |
| G2 | The microphone list | A verb, for example `(stream-capture-devices)` → `{audio video}`, in every host that captures; arigl's own `<prefix>.mic.devices` stays for its window |
| G3 | Saving text a document made (a transcript, subtitles) | `save-url` takes http(s), file, cvc and state URLs and refuses `data:` and `speech:`; `state:` has no handler in any stock host; `data-save` writes only beside the calling document. A `save-text` verb (name, text, MIME), a save dialog natively and a download in a page |
| G4 | Saving a clip | `save-url` refuses `speech://`: let it take URI schemes the app registered |
| G5 | How long a prompt will take to speak | `speech.models` gives each TTS model a measured `chars_per_second` (or the provider reports it after the first piece) |
| G6 | Drops, and documents for the prompt | SP9 and SP11, as planned |
| G7 | Showing a picked file | **Done natively in SP1:** `file-pick` gives each file a `uri`, `picked://N/<name>`, which the app's `picked` scheme reads while it holds the handle (a `video:` or `audio:` widget, `speech.transcribe`). A page's picked file has none yet |
| G8 | Speech in `arigl --terminal` (L1) | Register the speech forms there, or in `AppRuntime` for every host; fix the spec's "Registered" line |
| G9 | Telling an SP0 host apart (L2) | The release with SP0 above 4.0.23, and speech listed in `ari info` and `arigl info` |
| G10 | A document-level speech test in libcvc (L3) | A `.ari` with a `tests:` block under `ari test` and `arigl test` with the fake: job keys, mirrors, `speech-listen` on a capture tone, a clip in `audio:` |
| G11 | Clips end to end (L4) | A cvcMedia test that ffmpeg-lgpl plays 16-bit PCM WAV; the `speech` handler reports `audio/wav` so a page gets a typed blob; WAV in the sandbox's media check |
| G12 | `uri` sources (L5) | Resolve them against the calling document's directory, under SP0's 512 MiB cap rather than the file reader's 16 MiB |
| G13 | Speech in a shell application's own process (L6) | A grant of a job verb covers its `-start` form, as it covers `-async`; say in the spec that the forms aren't sandbox-safe and that arguments over 64 KiB fail there |
| G14 | Microphone state (L7) | `stream-capture-audio` writes the capture's state (asking, live, denied, failed); an `audio.in` capability for `requires:` |
| G15 | Speakers in tests (L8) | A null audio output for `arigl test` (for example `--audio null`), so `to "local"` and playback can be tested headless |
| G16 | Formatting (L9) | `string.pad-start` or a number format with fixed decimals; optionally `(speech.subtitles SEGMENTS "srt"\|"vtt")` |
| G17 | Voices for a combo (L10) | Mirror `speech.voices` at `speech.voices.<model>` as `speech.models` is mirrored |
| G18 | Misspelled HTTP options (L12) | The http verbs reject unknown option keys, as `file-pick` and `save-url` do |
| G19 | Spec fixes (L13) | The worker-group `NameError` happens only on late registration; `speech.text-of`'s bad text fails the job rather than raising; ARIADNE.md 6.4's `state://` is opt-in |

G8, G9, G12, G13, G17 and G19 are follow-ups to SP0 itself; the rest join the roadmap's phases.

## 9. Phases here

| Phase | What | Needs |
|---|---|---|
| C0 | Both components and the app against the fake provider: Transcribe with the mic (its own stream, where the host captures) and WAV recordings (file, URL, clip), Speak with typed and text prompts to a clip everywhere and to the speakers where there is an output; the tests of §7, the launchers and `docs/speech.md` | SP0; tested locally on an SP0 build until a release carries it |
| C1 | Real speech on the desktop: `docs/speech.md`'s install line (`cvcpkg install audio-cpp-cuda audio-cpp-model-...`), other sound formats and video files, a video shown beside its transcript. **Built** on SP1's branch (`feat/speech-sp1`): the native provider runs whisper.cpp and audio.cpp; Transcribe opens sound and video files and plays the file above its transcript, a segment's row seeking it; real-engine tests in both components and `tests/speech.sh`'s `SPEECH_PREFIX` lane | SP1, G1, G7 |
| C2 | Save as text and as subtitles; save a clip | G3, G4, G16 |
| C3 | The web page: its own config, the browser or the server provider | SP4 or SP2 |
| C4 | Drops and documents | SP9, SP11 |
| C5 | In a room: Transcribe on the conference's `mic_token`; Speak into the call | D13, then SP6 |
| C6 | The package's next release, the shell's catalog entry and the site's card | a libcvc release with SP0 |

## 10. Decisions (open)

| # | Question | Recommendation |
|---|---|---|
| D1 | What the first speech component in an application is for (ARIADNE_SPEECH.md's D1) | The owner's call; these two components serve captions and read-aloud first |
| CD1 | One app with both, or two apps | **One app, two windows**: they share the model choice, and a clip Speak keeps can be transcribed |
| CD2 | Transcript formats | **Text, SRT and WebVTT**; JSON of the segments only if a host document asks for it |
| CD3 | Shared pickers | **Each component carries its own** until a third component needs them |
| CD4 | Transcribe outside a room | **It opens its own mic, the conference's way**; in a room it only takes the conference's token |
| CD5 | `min_libcvc` | **"4.0.21", the earth's, with every speech, stream, file and net name the documents call listed in `requires:` as optional.** A host refuses a document whose `min_libcvc` is newer than itself, so naming the SP0 release would make older hosts refuse the components instead of showing what is missing. The components check for the forms at run time with `has?` |

## 11. What was checked (2026-12-26)

1. **SP0 in a release**: not yet. #2068 is open, and SP0 still reports 4.0.23 (G9).
2. **Seeking `video:` from state**: yes, through `<bind>.seek` and `<bind>.playing` (§3). Showing
   a picked file needs G7.
3. **`save-url` and text a document made**: no route (G3).
4. **Which hosts capture, play, speak and copy**: the table in §2.

Still to see, on a local SP0 build of `arigl` and `ari`: a capture tone feeding `speech-listen`
inside `arigl test`; `data-load` of a WAV as bytes inside a test; an immediate cancel ending as
"cancelled"; and a clip playing in `audio:` (G11).
