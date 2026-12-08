# Third-party notices

Swarag Video Director is maintained and extended by Swarag Ravikumar (@aiwithSwarag).

The 51-effect implementation in `scripts/fx.py` is adapted from
[Vibha Ramprakash's claude-video-effects](https://github.com/Vibha-Ramprakash/claude-video-effects),
provided under the MIT license. Copyright (c) 2026 Vibha Ramprakash.
The original license is preserved in `LICENSE`. Changes include Swarag branding,
local workflow integration, input validation, face-aware layout fixes, bounded
mask storage, checked output handling, and audio-driven waveform data.
The red-collage adaptation measures its full text block and keeps it within
the frame without masking letters against the speaker's shirt.

New workflow code, tests, and documentation: Copyright (c) 2026 Swarag Ravikumar,
also offered under the MIT license in `LICENSE`.

Bundled fonts retain their licenses in `fonts/`. YuNet and MediaPipe model notices
are in `models/NOTICE.md`; model license texts are distributed in `models/`.
Python dependencies retain their individual licenses in their installed packages.

The v2 production studio integrates these additional sources. Original license
texts are retained under the corresponding `vendor/` folders; exact source
commits and original file checksums are recorded in `vendor/manifest.json`.

| Source | License | Integration and modifications |
| --- | --- | --- |
| [Vibha Ramprakash — claude-caption-styles](https://github.com/Vibha-Ramprakash/claude-caption-styles) | MIT | Seven caption animations, local fonts, frame rendering, final-word grouping fix |
| [haidrrrry — claude-remotion-skill](https://github.com/haidrrrry/claude-remotion-skill) | MIT | Motion primitives, adapted brand theme, local multi-scene compositions |
| [V413havai — vaibhav-video-editor](https://github.com/V413havai/vaibhav-video-editor) | MIT | Directing/finishing references, timing checks and anti-click cut technique |
| [Digital Samba — claude-code-video-toolkit](https://github.com/digitalsamba/claude-code-video-toolkit) | MIT | Cutdowns, tracking, highlight ranking, Blender scene compiler and production utilities |
| [Dmitriy Kovalenko — FFrames](https://github.com/dmtrKovalenko/fframes) | MIT | Native renderer framework, reference materials and adapted title composition |
| [Vincentwei1021 — video-shotcraft](https://github.com/Vincentwei1021/video-shotcraft) | Apache-2.0 | Current shot components, compatibility components and adapted timeline workbench |

ShotCraft modifications include Swarag product branding, local build paths,
registry generation, persistent export jobs and explicit unknown-card failures.
Sample text in third-party demo shots remains demonstration content. Replace it
with verified project content before publication. No third-party commercial
sound library or presenter footage is bundled.

The DroneDiveLanding adaptation composites its large ground once and samples only
the moving page, reducing GPU memory use while retaining the camera movement.
DeckDealFlyin composites its brushed tabletop in viewport space instead of a
large masked plane, preventing GPU exhaustion while retaining 3D card motion.
The Blender adapter adds local queue integration, source/output protection and
BT.709 finishing. Its CLI disables auto-execution embedded in imported assets.
The toolkit cutdown adaptation also supports landscape (16:9) exports.
Public image textures and template fonts are installed from pinned upstream URLs
with recorded checksums instead of being republished in this source release.

Remotion is separately licensed by Remotion AG under its
[published license](https://www.remotion.dev/docs/license); it is not relicensed
by this repository's MIT license. Its installed package license is authoritative.
Kokoro-82M model weights retain Apache-2.0; the kokoro-onnx wrapper is MIT.
Weights are downloaded separately. Synthetic narration is not Swarag's recorded
voice. Clang/LLVM, Rust, GCC, FFmpeg and all downloaded toolchains retain their
respective upstream notices in their packages and are excluded from source ZIPs.

FFmpeg is downloaded separately by setup, not committed in this repository.
The selected Gyan Windows build includes its own license and build information.
The speech recognition model is downloaded separately for local use and retains
its upstream model license. The generated click, whoosh, and chime cues in
`swarag/audio.py` are synthesized locally; no third-party sound library is bundled.
