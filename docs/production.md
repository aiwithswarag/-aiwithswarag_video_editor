# Production projects

Swarag Video Director v2 runs on this computer. The Codex skill directs the edit;
the Python, FFmpeg, Chromium and optional FFrames workers produce the files.
The browser studio is at `http://127.0.0.1:7860`. Open `Open-Studio.cmd` to launch it.

## Choose the right workflow

- **Existing footage:** the version 1 edit plan remains supported, with all 51
  named effects. See [plan.md](plan.md) and [effects.md](effects.md).
- **Several scenes or formats:** use a version 2 production project. Each format
  gets its own composition. Original video can be contained or cropped explicitly.
- **Motion timeline:** open Motion timeline from the studio. Arrange cards on
  tracks, adjust timing and properties, save/load its JSON, then export locally.
  The imported demo shots are examples; many contain fixed demonstration text.
  Use editable text cards or an adapted composition for final project content.
- **Long recording to shorts:** use the `shorts` job. Explicit source ranges give
  editorial control; automatic candidates preserve complete punctuated sentences.
  They are suggestions, not a claim that every candidate is a compelling clip.
- **Web/product links:** capture the real page, then use it in a web scene. Imports
  need network access; rendering the captured material is local.
- **Figma:** import an exported PNG/SVG as an image scene, or use the `figma` job
  with a frame URL and authorized `FIGMA_ACCESS_TOKEN` in the worker environment.
  The importer downloads the actual frame. It does not invent access or reconstruct
  interactive Figma prototypes automatically.
- **3D footage:** use the `blender` job for checked product stages, device shots,
  logo reveals and procedural character scenes. See [local 3D production](blender.md).
  Add its verified clips to video scenes for final captions, audio and exports.

## Version 2 schema

```json
{
  "version": 2,
  "title": "My production",
  "output_dir": "../deliverables/my-production",
  "formats": ["vertical", "landscape", "square", "portrait"],
  "resolution": 1080,
  "fps": 30,
  "captions": {"enabled": true, "style": "emphasis", "model": "small"},
  "audio": {"lufs": -16},
  "scenes": [
    {"kind": "video", "source": "../private-media/camera.mp4", "fit": "contain"},
    {"kind": "title", "title": "A clear next step", "narration": {"text": "Your approved spoken script.", "voice": "am_michael"}}
  ]
}
```

`resolution` is the short edge. `formats` supports 9:16, 16:9, 1:1 and 4:5 using
the names above. Scene types: `video`, `title`, `quote`, `steps`, `image`, `web`,
`figma`, `shot`. A `steps` scene has 1–6 `items`; an image has a local `source`; a web scene
has a `url` and optional CSS `selector`; a shot has a catalogue `shot` ID and
optional exact-string `replacements`. Motion scenes accept `title`, `subtitle`,
`eyebrow`, `footer`, and `duration`. Narration determines duration when omitted.
A `figma` scene takes the selected frame's `url` and uses the same caption and
narration options as an image scene. It needs authorized access on its first import.

A video scene accepts source-coordinate `start`/`end`, `effects`, `trim`, `grade`,
`captions`, `fit` (`contain` or `cover`), and horizontal `focus` (0–1). Explicit
`trim` ranges take precedence over start/end. Recorded video keeps its authentic
audio. Use a separate motion/image scene for synthetic narration or a recorded
`voiceover` file. A scene duration shorter than its voiceover is rejected.

Caption options merge project defaults with scene overrides. Supply reviewed
`words` JSON to reuse exact timings. Otherwise local transcription runs. Available
styles: clean, boxed, emphasis, editorial-highlight, pop-sticker, paper-plane,
smoke-exit, explosive-breakup, rolodex-flip, retro-typer. Automatic face placement
requires visual review, particularly for moving speakers and animated styles.

Use the version 1 audio options for licensed music and cue sound design. These
project-level audio cue times refer to the **combined output** timeline.
Final dialogue normalization defaults to −16 LUFS. No music is downloaded or
licensed automatically.

## Jobs and repeatable use

`python -m swarag project PROJECT.json` renders a project. Jobs can be submitted
through the studio, CLI or the local stdio MCP server (`python -m swarag mcp`).
Supported job operations are project, edit, timeline, transcribe, capture, narrate,
shorts, highlights, figma, native and blender. Each uses structured JSON, never an arbitrary shell
command. The Codex skill prepares this data for the user.

The optional native FFrames backend is built with `Setup.ps1 -Native`. Its
`native` job accepts `output`, `title`, `subtitle`, `format`, `duration` and `scale`.
The supplied composition renders branded title motion on the CPU. The FFrames
framework's additional primitives are available for code-authored compositions;
this is not a claim of an automatic 3D scene generator or GPU acceleration.

Jobs use a persistent local SQLite queue and one expensive worker at a time.
The studio supports cancel and resume. Completed project scenes are reused only
when their settings, source identity and rendering code match. Final files are
published after decode checks; failed stages remain private. Resume after a
machine restart can take up to 30 seconds to recognize a stopped worker.
Project exports also record checksums before final publication, allowing a resume
to finish an interrupted group of exports or recognize already completed files.
Changed inputs, rendering code or published files require a new revision.
Existing transcripts and subtitles are protected. Explicit overwrite never
permits replacing an input; disabling captions removes the workflow's obsolete
generated sidecars rather than leaving misleading subtitles beside the new MP4.

The motion timeline uses its own frame-based track JSON. Project and timeline
JSON are distinct formats. Exporting a timeline renders its explicit dimensions;
use production projects for independently composed aspect ratios.

## Privacy, access and quality

User footage, scripts, transcripts, imported assets and outputs belong outside
tracked source directories. Default outputs live in the adjacent `deliverables`
folder. No social posting is automatic. Capturing a website contacts that website;
Figma imports contact Figma. Initial setup downloads public packages and models.
Editing, captions, local voice generation and exports run on this computer.
ChatGPT's online conversation is separate from this local media pipeline.

Kokoro narration is a synthetic stock voice, not a clone of Swarag. Whisper word
timings can drift and must be checked against the recording. Tracking can lose
faces. Generated suggestions need editorial review. A successful encode does not
prove good composition: inspect the final MP4 at every important cue.

Not included as automatic services: cloud video generation, automatic publication,
third-party paid asset libraries, voice cloning, unrestricted private-site access,
and automatic generation of arbitrary 3D models. Selected upstream source/reference utilities
remain available under `vendor/`, but their presence is not a claim that every
upstream CLI is a supported studio feature.

Public motion textures and additional fonts are installed from pinned URLs with
SHA-256 checks in `assets/vendor-downloads.lock.json` and `assets/downloads.lock.json`.
Their notices remain in source. After setup these assets are available offline;
user media is never part of the asset downloader or source release.
