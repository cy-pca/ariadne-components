# Speech

`components/speech_transcribe.ari` and `components/speech_speak.ari`: speech to text and text to
speech, through the speech service the host has, each in a window of its own. **Transcribe** turns
the microphone, live, or a recording into text, with each segment's times. **Speak** reads a typed
prompt, or a text file, aloud through the speakers or into a clip. In both the user picks the
model, and each request shows which provider ran it, where, and why.

They stand on libcvc's speech service, SP0
([transfix/libcvc#2068](https://github.com/transfix/libcvc/pull/2068)), and its engines on this
device, SP1: whisper.cpp hears and audio.cpp speaks, each run by the host from cvcpkg packages
(*Real speech*). No released host has either yet: in every host so far the components load, say
the host has no speech service, and grey their controls out. A fake provider for tests needs no
engine (*Trying it*). This is the components' second phase, C1: what is still left out is under
*Limits*.

| | |
|---|---|
| `components/speech_transcribe.ari` | Transcribe: the source (the microphone or a recording), the model and the language, the transcript and its segments |
| `components/speech_speak.ari` | Speak: the prompt, the model, voice, language and speed, the output, and the last clip kept |
| `apps/speech/main.ari` | the Speech app: both, each in its own window, with a View menu that opens either again |
| `bin/speech`, `bin/speech.cmd` | the launcher (POSIX sh; Windows cmd) |
| `tests/speech.sh`, `tests/fixtures/two_sounds.wav` | the tests, against the fake provider and, where the engines are installed, the real ones ([development.md](development.md#speech)); `tools/make_speech_fixture.py` makes the recording |

## Running it

```sh
bin/speech                                          # arigl: both windows on the desktop
bin/speech --terminal                               # ari, in the terminal: no microphone
bin/speech --backend tvision                        # the same, with tvision
bin/speech --net-allow https://example.org          # Fetch may reach that origin
CVC_SPEECH_PREFIX=~/deps bin/speech                 # the engines and models installed in ~/deps
CVC_SPEECH_FAKE=1 bin/speech --no-saved-settings    # libcvc's fake provider, to try it
```

On a desktop the launcher runs `arigl run apps/speech/main.ari`. In a terminal (`--terminal`,
`--backend`, or no display) it runs `ari run apps/speech/main.ari`, never `arigl run --terminal`
as `bin/earth` does: that host has no speech service. Other options go to the host before the
document, and `--dry-run` prints the command instead of running it. `SPEECH_ARI` and
`SPEECH_ARIGL` name other hosts (a libcvc build). On Windows, `bin\speech.cmd` does the same
(`set CVC_SPEECH_FAKE=1` first, for the fake).

On a desktop the two windows open side by side. In a terminal they open one over the other,
Transcribe in front: *View > Speak* brings Speak forward.

The host gets no network unless it is asked for: `--net-allow ORIGIN` lets Transcribe's Fetch
reach ORIGIN, and Fetch is hidden without it. Natively `--net-allow 'https://*'` reaches any public
https address.

The bell starts with a warning for each optional verb the host lacks, which the components list
in their `requires:`: in arigl the network's three (`http-request`, `net-allowed?` and `net`)
unless it is given `--net-allow`, and in ari also the microphone's stream verbs, `audio.out` and
`media.player`, nine in all. They are expected: what needs a missing verb is hidden, or a line
says why.

The app mounts both components as local applications of its own (`app.apps.transcribe` and
`app.apps.speak`, each marked `catalog`), so both have the host's verbs and share its speech
service: a clip Speak keeps can be transcribed by its URI. The app is not in the shell's catalog
(`apps/catalog.json`) or on the site yet.

## Transcribe

One window, top to bottom:

- **Source**: *Microphone* or *Recording*. *Microphone* is offered only where the host captures
  sound and a provider listens live (*Hosts*, below); otherwise a line says why.
  - *Microphone*: the input (the first to the fourth of the system's capture devices, or a 440 Hz
    test tone), Mute, Start and Stop, and the listener's status, with a note when no sound has
    come in a few seconds after Start. What is being said shows as a partial line under the text,
    and becomes a final line as each phrase ends.
  - *Recording*: Open (a sound or video file: WAV, MP3, Ogg, Opus, FLAC, AAC/M4A, MP4, MOV, MKV
    or WebM), a URL and Fetch where the host has a network, and the recording's name, type and
    size.
- **Model**: *auto* or a model a provider here has, a line with the model's details (where it
  runs, its tier, its size where the provider gives one, and whether it is installed), the
  language (*auto*, which sends none, or one the model lists), and the choice line: the provider,
  where it ran, the model and why.
- **Transcript**: the file opened, playing above it where the host has a player (a video with its
  picture, a sound with the player's controls only); the text, a progress bar and Stop while a
  recording is read, the job's status (a failure is shown once, as the error), and the segments,
  each with its start, its end (`M:SS.T`) and its text. A click on a segment plays the file from
  its start.
- Errors, in red; Copy (where the host has a clipboard) and Clear.

A model the user picks is the host's choice for every document (`speech.prefs`), kept across runs
where the host keeps settings, and it is never swapped for another: a model no provider here has
is still the one the Model combo shows, the line under it says the host lacks it, and a request is
an error that says which package to install, for example
`speech.transcribe: no provider here has M: install it (cvcpkg install whisper-cpp-model-...), or
pick one (speech.models asr)`.

## Speak

- **Prompt**: a field of several lines (Enter speaks it and empties the field, Shift+Enter adds a
  line; a terminal may need Alt+Enter or Ctrl+J), Open (a `.txt` or `.md` file, whose text fills
  the prompt, to read and edit before speaking), the prompt's length in characters, and the file's
  name, type and length.
- **Voice**: the model and its details, the voice (*auto*, or one of the model's), the language
  (*auto*, or one the model lists) and the speed (0.25 to 4).
- **Output**: *Speakers* or *Keep as a clip*. Where the host has no audio output it keeps clips:
  picking *Speakers* goes back to the clip, and a line says why.
- Speak (the prompt, which it leaves in the field, or the text last spoken when the field is empty)
  and Stop; while it speaks, a progress bar over the pieces; then the job's status and the choice
  line.
- **The clip**, once one is kept: a player where the host has one, its URI (`speech://clip/N`) and
  its length, and Forget. Speak keeps one clip at a time: a new one forgets the last.
- Errors, in red.

Text is spoken piece by piece: the service splits it into sentences and lines of at most 400
characters. A prompt holds at most 4 MiB.

## Hosts

What each host can do, given a libcvc with SP0 (no released one has it yet). A host has the
service when `arigl info --functions` (or `ari info --functions`) lists `speech.caps`.

| Host | Speech service | Microphone | Speakers | Clip player | Copy (clipboard) |
|---|---|---|---|---|---|
| `arigl`, `ariglx` (a window) | yes | yes: a capture device by its index, or the test tone | yes | yes | yes |
| arigl-web (a browser) | yes | the browser's microphone, the first input only, after its permission prompt and a first click or key | yes | yes, the browser's | yes |
| `arigl test` | yes | the test tone, or a device | no: clips | yes | yes |
| `ari` (FTXUI, tvision) | yes | no | no: clips | no | yes: OSC 52 under FTXUI, where the terminal takes it; tvision's clipboard |
| `ari-media` | yes | no | no: clips | yes | as `ari` |
| `arigl --terminal` | **no**: libcvc registers none there yet | | | | |
| every released host so far (4.0.23 and older) | **no**: the components load and say so | | | | |

- **The microphone** needs the stream verbs (`stream-open`, `stream-capture-audio`), which only
  the cvcGL hosts have, and a provider that listens live (`speech.caps.live`). An input is an index
  into the capture devices as SDL lists them, not the system's default device; a missing one gives
  the test tone. In a browser a denied permission reaches only the console: Transcribe can only
  note that no sound has come in.
- **Speakers** need an audio output (`speech.caps.output`, the `audio.out` token): only arigl's and
  ariglx's windows and a browser install one. Even there the device may fail to open, and Speak
  then shows the error. Elsewhere Speak keeps clips.
- **A clip's player** is the `audio:` widget, shown where the host has a player (`media.player`).
  Every host with SP0 serves a clip as a WAV file at its URI, but no test plays one yet: the native
  player needs FFmpeg to read WAV, and a browser gets the clip without a type. A clip is kept, and
  can be transcribed, either way.
- **In the Ariadne shell**, a component opened from the catalog or by a `cvc://` URI runs with the
  shell host's verbs. Opened from a file it runs sandboxed: the speech, stream, file and clipboard
  verbs are refused until the shell grants them (`shell.apps.<id>.verbs`, or the user's Allow),
  each `-start` form by its own name. In an application the shell runs in a process of its own,
  each of those calls goes through the shell with at most 64 KiB of arguments, so a recording or a
  prompt given as bytes over that fails there.

## Real speech

The engines and their models are cvcpkg packages: `whisper-cpp` (`whisper-cpp-cuda` with CUDA) to
hear, `audio-cpp` (`audio-cpp-cuda`) to speak, and a package for each model
(`whisper-cpp-model-...`, `audio-cpp-model-...`). Install them beside the host, or anywhere:

```sh
cvcpkg install whisper-cpp-cuda whisper-cpp-model-large-v3-turbo-q5-0 --prefix ~/deps
cvcpkg install audio-cpp-cuda audio-cpp-model-kokoro-82m-q8-0 --prefix ~/deps
# without CUDA:
cvcpkg install whisper-cpp whisper-cpp-model-base-en audio-cpp audio-cpp-model-kokoro-82m-q8-0 --prefix ~/deps
```

`whisper-cpp-cuda` needs cvcpkg 2.5.18 or later and `audio-cpp-cuda` 2.5.20 or later. A host with
SP1 has the `native` provider, *this device*, when it finds an engine with a model: it looks in
the prefixes `CVC_SPEECH_PREFIX` names (`;` between them on Windows, `:` elsewhere), then in its
own cvcpkg prefix, and takes each engine from the first that has it and models from all. Each engine is a program of its own, `whisper-server` and `audiocpp_server`,
which the host starts on the first request, listening on this machine only, and stops when it has
been idle for five minutes or the host ends; their logs are in the system's temporary folder,
under `cvc-speech`. `speech.caps` says which engine and prefix it found, and whether it runs on
the GPU.

- **Models** are named by their packages: `whisper-cpp-model-large-v3-turbo-q5-0` is
  `large-v3-turbo-q5-0`, `audio-cpp-model-kokoro-82m-q8-0` is `kokoro-82m-q8-0`. *auto* is, to
  hear, `large-v3-turbo` with CUDA and the smallest model without it; to speak, the first voice
  model installed, Kokoro first. The `.en` models hear English only, and say so.
- **Voices**: Kokoro (`af_heart`, `bm_george` ... in eight languages), Kitten TTS, Supertonic
  (`M1` to `F5`), Pocket TTS (`alba`) and Qwen3-TTS CustomVoice (`vivian`, `ryan` ...) have
  built-in voices; Chatterbox and VoxCPM2 speak in their own.
- **Live**: the microphone's speech is cut at its pauses, and each phrase is sent to
  whisper-server as it ends, with a partial line every second while it goes on.
- **Formats**: arigl, ariglx and ari-media decode a recording that is not WAV, or a video's
  sound, with cvcMedia's FFmpeg before sending it on; `ari`, which has no FFmpeg, reads WAV only.

`CVC_SPEECH_NATIVE=0` in the host's environment turns the provider off. The `ariadne-components`
package depends on no engine or model: each component asks the host what it can do
(`speech.caps`, `speech.models`).

## Trying it: the fake provider

```sh
CVC_SPEECH_FAKE=1 bin/speech --no-saved-settings
```

With `CVC_SPEECH_FAKE=1` in its environment, a host with SP0 adds libcvc's fake provider, `fake`,
on *this device*, with two models:

- `fake-asr` hears each sound as `sound N`. A sound is anything louder than -40 dBFS, and it ends
  after 0.2 s of quiet. A recording's text is its sounds joined by spaces (`sound 1 sound 2`); live,
  each is a final line, and a steady tone stays one partial (`sound 1...`) until it stops, or Mute
  is held for 0.2 s. The microphone's *Test tone (440 Hz)* input needs no device.
- `fake-tts` speaks each piece as a tone, 0.06 s a character with 0.2 s of quiet after each piece,
  in the voice `high` (440 Hz) or `low` (220 Hz).

The host reads the variable once, as it starts: a document cannot turn it on. Pass
`--no-saved-settings` with it. The models and the voice the user picks are the application's, kept
across runs in the host's settings store (`arigl run` and `ari run` keep one), so a pick of
`fake-asr` would be saved and asked for again in a later run without the fake, where it is an
error, not swapped for another model.

## In another document

Installed (once the package carries them, with its next release), the components are
`cvc://components/ariadne-components/speech_transcribe.ari` and `.../speech_speak.ari`; from a
checkout, load them by their relative paths:

```yaml
root:
  - load: cvc://components/ariadne-components/speech_transcribe.ari
    as: transcribe
  - load: cvc://components/ariadne-components/speech_speak.ari
    as: speak
```

A mount's scope is `includes.<as>`, so the keys below are under `includes.transcribe.` and
`includes.speak.` in the loading document's scope (for example
`includes.transcribe.transcribe.text`). Every speech form, stream verb and file verb they call is
listed in their `requires:` as optional, so a host without them loads them, and they say what is
missing.

### Options

Transcribe takes one, on its command line or a `load:`'s `argv:`:

| Option | What | Default |
|---|---|---|
| `--stream TOKEN` | listen on this audio stream (a `stream-open` token, f32) instead of opening a microphone of its own. The stream needs a place for the listener: opened with one more `expected_subscribers` than its other readers, and a `subscriber_depth` of 8, as Transcribe opens its own. Listening to the conference component's microphone in a call is for later | none |

Speak takes none.

### What they write, and what they take

Transcribe, under `transcribe.`:

| Key | What |
|---|---|
| `has_speech` | `1` where the host has the speech forms, else `0` |
| `no_speech`, `no_provider` | the line that says the host has no speech service, or no provider |
| `can_mic` | `1` where it can listen to a microphone; `mic_why` says why not |
| `text` | the transcript: a recording's text, or the final lines heard live |
| `segments` | the segments, as data: a list of `{start end text}`, in seconds |
| `rows`, `rows.<i>.0`, `.1`, `.2` | the segments as the table shows them: their count, and each one's start, end and text |
| `source.kind` | `Microphone` or `Recording` |
| `source.url`, `source.uri` | the URL Fetch reads; a URI to transcribe (`transcribe-uri`, below) |
| `source.stream` | a stream to listen to in place of the microphone, as `--stream` |
| `mic.device`, `mic.muted`, `mic.open` | the input (`0` to `3`, or `tone`), whether it is muted, whether it is open |
| `model`, `language` | the model picked (`auto`, or an id) and the language (`auto`, or a code) |
| `live.*` | the listener's keys (`speech-listen`): `partial`, `final`, `finals`, `heard`, `segments`, `busy`, `status` |
| `job.*` | a recording's job keys: `busy`, `stoppable`, `progress` (0 to 100), `phase`, `status` (`done`, `cancelled` or `failed: ...` once it ends), `pid`, and `result`, on the data channel (`state-data-get`) |
| `error` | the last error, or empty |

Speak, under `speak.`:

| Key | What |
|---|---|
| `has_speech` | as Transcribe's |
| `prompt`, `last` | the prompt, and the text last spoken |
| `model`, `voice`, `language`, `speed` | the choices, as the window shows them |
| `output` | `local` (the speakers) or `clip`; `output_why` says why the speakers are not offered |
| `clip`, `clip_label` | the last clip kept (`speech://clip/N`), and its URI and length |
| `file.*`, `file.label` | the job that read a text file into the prompt, and the file's name, type and length |
| `file.uri` | a text file to read into the prompt (`read-uri`, below) |
| `job.*` | the speaking job's keys, as Transcribe's |
| `error` | the last error, or empty |

Each request writes the choice at the component's root, beside these: `speech.provider`,
`speech.where`, `speech.model` and `speech.why` (for example `includes.speak.speech.where`), and
`speech.caps.*` and `speech.models.*` mirror what the host has.

A document drives either one by writing its `request` key, which the component reads and empties on
its next tick:

| Key | Value | What it does |
|---|---|---|
| `transcribe.request` | `mic-start`, `mic-stop` | Start and Stop, on the input in `mic.device` |
| | `transcribe-uri` | transcribes `transcribe.source.uri`: a clip Speak kept, or another URI the service reads. It refuses `http:` and `https:` (Fetch reads those); a `file://` URI is read up to 16 MiB, and a relative one from the host's working directory |
| | `cancel` | Stop |
| | `clear` | Clear |
| `speak.request` | `speak` | speaks `speak.prompt`, or else `speak.last` |
| | `cancel` | Stop |
| | `forget` | Forget: lets the clip go |
| | `read-uri` | reads the text file at `speak.file.uri` into the prompt, as Open does a picked one: a path relative to the component, or a `file://`, `cvc://` or `http(s)` URI the host can reach |

The Speech app's own tests do this across its two mounts: Speak keeps a clip of a prompt, and
Transcribe transcribes it (`apps/speech/main.ari`).

## Limits

What C1 leaves out, and what it waits for:

- **Recordings** are WAV (8-, 16-, 24- or 32-bit PCM, or 32-bit float; the channels averaged)
  everywhere, up to 512 MiB, and in arigl, ariglx and ari-media also the other sound formats and
  video files FFmpeg reads, up to four hours of sound. A host without cvcMedia's decoder (`ari`,
  a page) ends any other file with `failed: ... is not a WAV file`.
- **No saving**: no Save as text or as subtitles, and no Save as WAV for a clip. libcvc has no verb
  yet that saves a document's text where the user chooses (`data-save` writes only beside the
  document), and `save-url` refuses `speech://`. Copy takes the transcript out. A clip lives in
  the host's memory (at most 64 of them, 256 MiB in all) until it is forgotten or the app ends.
- **The player** plays a file opened with Open, natively: a page's picked file has no URI the
  player reads (`picked://` is native only), nor has a fetched recording.
- **No drops**: a file is opened with Open. Dropping one on a window comes with libcvc's SP9.
- **Prompt files** are plain text and Markdown (UTF-8, or UTF-16 with a byte-order mark). PDF,
  HTML, DOCX, ODT and EPUB come with libcvc's SP11.
- **In a terminal a long prompt fills Speak's window**: ari draws every line of the field (it does
  not yet stop at `max_lines:` and scroll, as arigl does), so after Open of a long file, scroll the
  window (the wheel, or Tab to a control) to reach the controls.
- **The microphone is picked by index**, since no host lists its capture devices to a document yet.
- **Fetch** reads at most 1 MiB, from the origins the host allows: the recording passes through
  one of the document's actions, whose memory is 4 MiB, on its way to the service, which takes no
  `http(s)` URI. A larger one says so.
- **No web page**, catalog entry or card on the site for the app yet.
