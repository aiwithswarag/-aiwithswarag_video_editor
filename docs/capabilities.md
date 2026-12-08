# Capability and verification checklist

Updated 8 December 2026. Swarag Video Director combines the local capabilities
below into one production workflow. Counts come from registered code. Motion
shots, caption styles and footage effects are different categories, not one
inflated effect count. See [verification](validation.md) for test conditions.
The [December deep audit](deep-audit-2026-12.md) records the 2.0.1 fixes,
51 passing regression tests and fresh catalogue/production checks.

## Integrated source repositories

| Foundation | Available in this product | Verification and boundaries |
| --- | --- | --- |
| Original video-effects engine | 51 named footage effects, aliases, natural camera grade, masks, waveform and graphic overlays | All 51 effects and five extra looks rendered and decoded on a private talking-head fixture; selected layouts checked at higher resolution |
| claude-caption-styles | Seven animated styles alongside three ASS styles; local fonts, word timing, measured wrapping | All seven animated styles rendered and decoded; captions still require wording and placement review |
| claude-remotion-skill | Motion primitives, title/quote/steps/image compositions, brand styling and separately composed formats | Narrated multi-scene projects rendered in 9:16, 16:9, 1:1 and 4:5 |
| vaibhav-video-editor | Editorial guidance, synchronized keep ranges, timing checks, local stock narration, anti-click audio cuts and mixing | Real talking-head workflow, narration and cut-timing regression tests; no dependency on missing upstream plugins |
| video-shotcraft | 150 current motion shots, compatibility cards, searchable catalogue and multi-track visual timeline | All 150 native-duration animations rendered at 30 fps and decoded; three frames per shot reviewed. Two expensive shots also checked at 1920×1080 |
| FFrames | Optional native CPU renderer with a branded title composition and source for code-authored extensions | Windows toolchain compiled; real native H.264/BT.709 outputs verified. Remotion shots are not automatically translated into Rust |
| claude-code-video-toolkit | Long-to-short selection, crop/pad/face tracking, persistent jobs, local MCP, Blender scene compiler | Real-footage cutdowns, queue recovery, MCP protocol and a rendered Blender scene checked; automatic active-speaker switching is not implemented |

Original licenses and adopted-file provenance remain in
[third-party notices](../THIRD_PARTY_NOTICES.md) and `vendor/manifest.json`.

## Repeatable production workflows

- **Footage + script + direction:** inspect the actual recording, transcribe
  locally, review words, map effects and cuts in source time, finish audio and
  captions, then render and verify the full MP4.
- **Website + script:** capture the actual public page, combine it with approved
  copy, local narration or a supplied voiceover, then render motion scenes and
  format-specific exports. Interactive product walkthroughs need planned browser
  actions or supplied recordings; a screenshot import does not simulate them.
- **Script + assets:** create titles, explainers, quotes and step sequences with
  local narration and captions. Use supplied media or properly sourced visuals.
- **Long recording:** select complete statements, review suggested excerpts,
  choose crop/pad/tracking and export several short videos. Single-face tracking
  needs review when speakers move or several people appear.
- **3D product/brand scenes:** compile a scene specification with local Blender,
  verify its clips, then add them as video scenes to the finishing workflow.
  The agent authors the specification; the user can describe the scene normally.
- **Timeline editing:** place real footage, images, audio and motion cards on
  tracks, save/load the project and export through the local job queue.

Imported demo shots can contain fixed sample copy, logos, metrics or screenshots.
Exact text replacements are supported, but replacing a dashboard's underlying
data or raster content requires adapting the composition or supplying real assets.
Generic scenes reflow for each aspect ratio; imported 16:9 shots are contained
without cropping. A bespoke vertical adaptation is a project editing task.

## Release checks

- [x] Preserve all 51 original effects and documented aliases.
- [x] Render all ten caption styles through their supported engines.
- [x] Complete and decode all 150 current catalogue animations.
- [x] Fix excessive GPU use in DroneDiveLanding and DeckDealFlyin.
- [x] Preserve native animation timing when converting frame rates and holding
  a shot beyond its native duration.
- [x] Normalize MP4 packet clocks before joining footage and motion scenes;
  regression-test the resulting duration and frame count.
- [x] Install optional Blender and native FFrames locally and render real outputs.
- [x] Verify clean Windows setup in an isolated source copy with independently
  installed dependencies and checksum-verified public asset downloads.
- [x] Exercise persistent jobs, cancellation/resume, media playback and MCP.
- [x] Exercise bounded long-form, UHD, HDR conversion and multilingual fixtures.
- [x] Exclude private footage, scripts, transcripts, credentials and renders from
  the source package and GitHub publication.
- [ ] Live authenticated Figma import: deliberately deferred at Swarag's request.

These checks establish a working local production release. They do not establish
perfection for every source codec, language, machine or creative brief. Windows
is the validated platform; other operating systems remain unverified. Each final
video still needs transcript, composition and listening review.

## Start editing

Open `Open-Studio.cmd` and visit `http://127.0.0.1:7860`, or give the installed
Codex skill a local footage path/website, approved script, desired sequence and
output formats. The agent handles the internal project data and renders locally.
See [production projects](production.md) for the supported interface.

Setup and first-time asset/model downloads need internet. Website capture contacts
the supplied website. Media rendering, transcription, narration and finishing run
locally afterward. ChatGPT's conversation itself remains an online service.
