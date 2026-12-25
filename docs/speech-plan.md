# Speech components: plan

Two components and an app for this library: **Transcribe**, speech to text from the microphone,
live, or from a recording (a sound file, or a video file's sound), and **Speak**, text to speech
from a prompt that is typed or filled from a file. Both let the user choose the model.

They are documents, as the earth is: no compiled code. Everything they stand on is libcvc's
speech service ([ARIADNE_SPEECH.md](https://github.com/transfix/libcvc/blob/master/docs/roadmap/ARIADNE_SPEECH.md),
phase SP8 there; the roadmap is in transfix/libcvc#2037 until it merges) and the engines and models in cvcpkg (`audio-cpp`, `whisper-cpp`, their CUDA
builds and model packages).

Status: a plan. Nothing here is built yet.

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
| `speech-listen SOURCE TARGET [params]`, `speech-stop TARGET` | Transcribe | live text from a stream: `TARGET.partial`, `.final`, `.finals`, `.heard`, `.segments`, and the choice at `.provider`, `.where`, `.model`, `.why` |
| `speech.transcribe-start SOURCE [params] TARGET` | Transcribe | a recording to text, as a job: `busy`, `progress`, `status`, `result` (`{text segments language duration model provider where why}`) |
| `speech.say-start TEXT [params] TARGET` | Speak | text to speech, as a job; `to` is `"local"` (the speakers), `"clip"` (kept, `result.uri` a `speech://clip/N`) or `(dict "stream" TOKEN)` |
| `speech.text-of-start FILE [params] TARGET` | Speak | a picked file's text, for the prompt: `{text type name chars pages title}` |
| `speech.models [task]`, `speech.voices MODEL` | both | the pickers; mirrored at `speech.models.<asr\|tts\|all>` |
| `speech.prefs`, `speech.prefs-set` | both | the user's choices (`asr_model`, `tts_model`, `voice`, `language`, `placement`), kept by the host for every document |
| `speech.caps` | both | what this host can do: providers, `asr`, `tts`, `live`, `output`; mirrored at `speech.caps.*` |
| `speech.forget URI` | Speak | lets a clip go |
| `job.cancel` | both | Stop |

And these, already in libcvc: `stream-open`, `stream-capture-audio` and `stream-set-muted` (the
mic, as `conference.ari` opens it), `file-pick` (handles `{handle name size type}`),
`http-request` (a URL's bytes), `save-url`, `clipboard-set`, and the widgets `message_input:`,
`text_view:`, `combo:`, `progress:`, `audio:` and `video:`.

What SP0 does not do yet, and where it comes from:

| Missing | Comes with |
|---|---|
| Any real engine: SP0's only provider is the fake one (`CVC_SPEECH_FAKE=1`) | SP1 (the engine on this device), SP2 (the room's server), SP4 (the browser) |
| Recordings other than WAV, video files among them | SP1 (FFmpeg's decoder natively), SP4 (`decodeAudioData` in a page); see G1 |
| PDF, HTML, DOCX, ODT, EPUB for the prompt (SP0 reads plain text and Markdown as text) | SP11 |
| Dropping a file on a window | SP9 |
| Room on the conference mic for the tap (it opens the mic with 2 subscribers) | D13 in ARIADNE_SPEECH.md |

## 3. Transcribe (`components/speech_transcribe.ari`)

Loaded as `cvc://components/ariadne-components/speech_transcribe.ari`, in a viewer window or a
shell, as the earth is. One window, top to bottom:

1. **Source**: a choice of *Microphone* or *Recording*.
   - *Microphone*: a microphone combo, a mute toggle, Start and Stop.
   - *Recording*: Open (a `file-pick` for sound and video files), a URL field with Fetch, and the
     recording's name, type and length once it is read.
2. **Model**: the ASR model combo (from `speech.models.asr`, grouped by where it runs: this
   device, this browser, the server), the language (*auto* or one the model lists), and a line
   showing where the last request ran and why (`speech.where`, `speech.why`).
3. **Transcript**: a `text_view:` with the final text, the partial line under it while live, and
   for a recording a `progress:` bar with Stop.
4. **Actions**: Copy (`clipboard-set`, where the host has a clipboard), Save as text, Save as
   subtitles (SRT or WebVTT, from the segments' times), Clear.

### The microphone

The component uses the conference's way of opening a mic, so the device choice, echo
cancellation and mute are the same as in a call:

- **In a room** the host document already has the conference's `mic_token`. It hands the token
  over (`--stream TOKEN` in the `load:`'s `argv:`, or `transcribe.source.stream` in state), and
  Transcribe calls `(speech-listen (dict "stream" TOKEN) "transcribe.live" params)`. It opens no
  mic of its own. Muting the conference's mic silences the transcript too. This needs the
  conference to open its mic with room for one more subscriber (D13); when there is none,
  `speech-listen` raises a `RuntimeError` and the component shows it.
- **On its own** (the Speech app, or a document with no conference) it opens the mic exactly as
  `conference-media-open` does: `(stream-open (dict "id" "mic" "codec" "f32" "rate" 48000 "ch" 1
  "frames_per_chunk" 1024 "subscriber_depth" 8 "expected_subscribers" 1))`, then
  `(stream-capture-audio token (dict "device" N "rate" 48000 "ch" 1 "frames" 1024))`, and listens
  on that stream. Stop calls `speech-stop` and closes the stream.
- **The device list** is a gap (G2): arigl writes `<prefix>.mic.devices` for its own conference
  window only, and there is no verb a document can call for it.
- **Hosts without capture** (`stream-capture-audio` missing: `ari` without media, a terminal)
  grey out *Microphone* and say why; *Recording* still works.

### Recordings

Each source ends as one of SP0's `SOURCE` shapes, passed to `speech.transcribe-start`:

| What the user does | `SOURCE` |
|---|---|
| Opens a sound or video file | `(dict "file" HANDLE)`, the `file-pick` handle |
| Drops one on the window (SP9) | the same handle, from `on_drop:` |
| Gives a URL | `(dict "bytes" BODY "type" MIME "name" NAME)`, from `http-request` (SP0 refuses `http:` and `https:` URIs as a `SOURCE`) |
| Another component's sound (a blob) | `(dict "bytes" B "type" T)`, or `(dict "uri" "speech://clip/N")` for a clip Speak kept |

- **Video files** go the same way as sound files: the host decodes the file's sound and drops the
  pictures. Natively that is libcvc's `media_decoder`, which already opens whole media files and
  gives their sound as 48 kHz float, linked against cvcpkg's `ffmpeg-lgpl` (FFmpeg's own decoders,
  AAC among them, with Opus, MP3 and Vorbis). In a page it is `decodeAudioData`. SP0 reads WAV only;
  G1 asks SP1 and SP4 to take the common video containers (MP4/M4A, MOV, WebM, MKV) from the start.
- **A video file can be shown** in a `video:` widget beside its transcript, the segments listed with
  their times. Seeking the video by clicking a segment depends on `video:` taking a position from
  state (to be checked).
- **Long recordings** show progress through the file and can be stopped; the text so far stays.

### What it writes

Under `transcribe.*` in its scope, so a host document can read it: `live.*` (the `speech-listen`
keys), `job.*` (the recording's job keys), `text` (the transcript so far, final lines only),
`segments` (data), `source.*` (what was transcribed), and `error`.

## 4. Speak (`components/speech_speak.ari`)

One window, top to bottom:

1. **Prompt**: a `message_input:` (multi-line, `send:` "Speak"; Enter speaks, Shift+Enter adds a
   line), with Open beside it. Open picks a file and runs `speech.text-of-start`; the text it returns
   **fills the prompt**, where the user reads and edits it before speaking. Dropping a file on the
   window does the same (SP9). Under the prompt: its length in characters, and how long it would take
   to speak (G5).
2. **Voice**: the TTS model combo (from `speech.models.tts`), the voice combo (`speech.voices`),
   the language, and a speed slider (0.25 to 4).
3. **Output**: *Speakers* (`to "local"`), or *Keep as a clip* (`to "clip"`). Later, in a room,
   *Into the call* (`to (dict "stream" TOKEN)`, SP6).
4. **Controls**: Speak, Stop (`job.cancel`, quiet at once), a `progress:` bar over the pieces
   spoken, and the choice line (where it ran, and why).
5. **The clip**, when one was kept: an `audio:` widget playing its `speech://clip/N`, Save as WAV
   (`save-url`), and Forget (`speech.forget`). Both depend on the hosts resolving `speech://` (G4).

Long text is spoken sentence by sentence (SP0 splits it into pieces of at most 400 characters),
so playback starts with the first sentence and Stop is quick. A prompt over SP0's 4 MiB cap is
refused before Speak.

What it writes, under `speak.*`: `prompt` (the draft), `file.*` (the file the prompt came from),
`job.*`, `clip` (the last clip's URI), and `error`.

## 5. The pickers, and the user's choice

Both components show the same three things the same way:

- **The model combo** lists `speech.models` for its task, each entry as *name: where, tier, size*,
  marked when it is not installed or not cached. Picking one writes `speech.prefs-set` (`asr_model`
  or `tts_model`), so every component and every run gets it.
- **A model that can't run here** is not swapped for another. The service fails with how to get
  it (`cvcpkg install audio-cpp-model-...`), and the component shows that text.
- **Where it runs** (`speech.where`, `speech.why`) is always shown, since a server provider sends
  the user's audio off the device.

The two components each carry their own pickers; with a third speech component, the pickers move
to a shared `components/speech_models.ari` (CD3).

## 6. The Speech app

- `apps/speech/main.ari`: Transcribe and Speak, each in its own window, with a menu to show
  either or both.
- `apps/catalog.json`: *Apps > Speech* in the shell.
- `bin/speech`, `bin/speech.cmd`: the launchers, as `bin/earth`'s.
- `web/`: the page's config grows the speech worker and the operator's model manifest when SP4
  lands, and `--net-allow` for the operator's server when SP2 does.
- `site/components.json`: a card on the gallery with its pictures.
- The `ariadne-components` package does not depend on the engines or the models: a component asks
  the host what it can do. The components' page, `docs/speech.md` (linked from the README's
  table as `docs/earth.md` is), says which cvcpkg packages give a host real speech.

## 7. Tests

All of them run against SP0's fake provider (`CVC_SPEECH_FAKE=1`), so CI needs no model and no
GPU:

- **Each document's `tests:` block** (`arigl test`, as the earth's): Transcribe hears a fixture WAV
  as "sound 1 / sound 2 / ..."; Speak turns a prompt into a clip of the expected length; a
  missing model gives the install message; Stop cancels.
- **The microphone without a device:** `stream-capture-audio`'s tone graph (as
  `conference.ari`'s `cam_synthetic` does) feeds the stream, and the fake hears it.
- **Fixtures:** a two-tone WAV made by a small `tools/` script, checked in; when G1 lands, a short
  MP4 (AAC) and a WebM (Opus) with sound, a few KB each, checked in. cvcpkg's `ffmpeg-cli` has no
  audio codecs, so they are made once with an FFmpeg that encodes audio, and the script records
  the command.
- **Snapshots** of both windows in each host `tests/run.sh` already covers, and in the web page
  (`tests/web.sh`); `docs/development.md` lists them with the earth's.
- **Document coverage** joins the existing lane (`ci/ari_coverage`).

## 8. Gaps this plan adds to libcvc and cvcpkg

| # | Gap | Proposal |
|---|---|---|
| G1 | Video files' sound | SP1's decoder opens a file for its audio only and takes MP4/M4A, MOV, WebM and MKV as well as the sound formats; SP4 does the same with `decodeAudioData` and says which file a browser can't decode. Tests with fixtures of each |
| G2 | The microphone list | A verb, for example `(stream-capture-devices)` → `{audio video}`, lists the devices in every host that captures; arigl's own `<prefix>.mic.devices` stays for its window |
| G3 | Saving text a document made (a transcript, subtitles) | Check whether `save-url` takes a `state:` URI; if not, a `save-text` verb (name, text, mime), a download in a page |
| G4 | `speech://` clips in `audio:` and `save-url` | D16 in ARIADNE_SPEECH.md: each host resolves the scheme. Until then Speak offers *Speakers* only |
| G5 | How long a prompt will take to speak | `speech.models` gives each TTS model a measured `chars_per_second` (or the provider reports it after the first piece) |
| G6 | Drops, and documents for the prompt | SP9 and SP11, as planned |

## 9. Phases here

| Phase | What | Needs |
|---|---|---|
| C0 | Both components and the app against the fake provider: Transcribe with the mic (own stream) and WAV files, Speak with typed and plain-text prompts to the speakers; the tests of §7 | a libcvc release with SP0 (after 4.0.23) |
| C1 | Real speech on the desktop: `docs/speech.md`'s install line (`cvcpkg install audio-cpp-cuda audio-cpp-model-...`), other sound formats and video files | SP1, G1 |
| C2 | Clips: keep, play, save, forget; Save as text and as subtitles | G3, G4 |
| C3 | The web page: the browser or the server provider | SP4 or SP2 |
| C4 | Drops and documents | SP9, SP11 |
| C5 | In a room: Transcribe on the conference's `mic_token`; Speak into the call | D13, then SP6 |
| C6 | The package's next release, the site's card, the catalog entry | C0 at least |

C0 can start as soon as SP0 is in a release; it is the components' whole shape, and the later
phases only light up what the hosts add.

## 10. Decisions (open)

| # | Question | Recommendation |
|---|---|---|
| D1 | What the first speech component in an application is for (ARIADNE_SPEECH.md's D1) | The owner's call; these two components serve captions and read-aloud first |
| CD1 | One app with both, or two apps | **One app, two windows**: they share the model choice and a clip Speak keeps can be transcribed |
| CD2 | Transcript formats | **Text, SRT and WebVTT**; JSON of the segments only if a host document asks for it |
| CD3 | Shared pickers | **Each component carries its own** until a third component needs them |
| CD4 | Transcribe outside a room | **It opens its own mic, the conference's way**; in a room it only takes the conference's token |
| CD5 | `min_libcvc` | **The first release with SP0**, with `requires:` for the speech forms marked optional, so an older host loads the components and says what is missing |

## 11. Checks before C0

1. SP0 (#2068) merged and in a libcvc release that cvcpkg's `arigl` and `ari` packages carry.
2. Whether `video:` can be sought from state (for clicking a segment).
3. Whether `save-url` takes a `state:` URI (G3).
4. Which hosts bind `stream-capture-audio` and `clipboard-set` (arigl, arigl-web, ari-media, ari).
