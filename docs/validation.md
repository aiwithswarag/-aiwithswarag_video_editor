# Verification record

Latest: [release 2.0.1 deep audit, 7–8 December 2026](deep-audit-2026-12.md).
It records 51 passing Python tests, 56 footage-effect renders, 150 fresh motion
renders, 17 production acceptance cases, browser checks and the defects repaired.
The dated records below describe earlier verification stages.

Verified on Windows with Python 3.12, the committed dependency lock, and
FFmpeg 9.0.2. This record describes observed checks, not a guarantee for every
source file, machine, resolution, or creative choice.

## Automated checks

- `python -m pytest -q`: 23 passing tests. Coverage includes synchronized cuts,
  frame-aligned boundaries, captions, audio mixing, silent inputs, social padding,
  source protection, rejected output verification, and effect timing.
- `scripts/qa_catalog.py`: all 51 named effects and five additional looks rendered
  and fully decoded successfully on a private three-second talking-head fixture.
  Each output contained 36 frames at 12 fps, 270Ã—480, with a detected face.
- Representative frames from the catalog were reviewed. Layout fixes were also
  checked at higher resolution for messages, tape labels, glass widgets,
  over-the-shoulder graphics, and the editorial cover.
- The installed personal skill successfully located the runtime and enumerated
  all 51 effects. The skill passed structural validation.

## Real-footage workflow

A private portrait recording was processed end to end: local transcription,
pause removal, camera grading, six timed graphic cues, captions, dialogue
cleanup, cue sounds, and loudness normalization. A 1080Ã—1920 H.264/AAC master,
1080Ã—1080 square export, and 1920Ã—1080 landscape export passed stream, duration,
and full-decode checks. Social exports preserve the complete composition with
solid padding. No user footage or transcript is included in this repository.

Local `small` and `medium.en` speech recognition models were both exercised.
The larger model corrected a duplicated word produced by the smaller model.
Machine transcripts still need review against the recording or supplied script.
Technical loudness checks do not replace listening review.

## Version 2 local verification â€” 20 November 2026

- 31 Python tests passed, including aspect-ratio rendering with an effect,
  source-timestamp handling, job persistence and restricted process visibility.
- TypeScript compilation and the production motion-workbench build passed.
- All seven imported caption styles rendered and decoded successfully; a montage
  was inspected for readable text and placement. These checks supplement the
  existing three caption styles, rather than exhaustively testing every phrase.
- A narrated two-scene project rendered independently in all four aspect ratios.
- Local Kokoro generated a real WAV; local FFrames compiled and rendered verified
  H.264/BT.709 MP4s. Two representative imported shots were rendered. All 150
  current shots and compatibility cards compile; not every animation has received
  an individual full-duration visual review.
- The browser studio passed catalogue, authorization, byte-range playback,
  cancel/resume, timeline export and media-upload-with-audio tests.
- The local stdio MCP server initialized, listed its seven tools and returned the
  catalogue through an actual protocol call.
- Local script-to-Kokoro narration, offline Whisper alignment, animated captions,
  final mixing and caption sidecars completed in one production project.
- Capturing an actual page and rendering its screenshot as a motion scene passed.
- Tracked vertical and square excerpts from private talking-head footage passed
  full decode checks; the square frame was visually inspected. The existing full
  master was reverified. Private footage and reports are excluded from this repo.
- The setup script successfully re-ran against this Windows installation. A new
  clean-machine installation and live authenticated Figma export remain separate
  verification tasks; Figma URL/auth validation is covered by tests.

These are technical and selected visual checks. Listening review, editorial
judgment and checking every project's transcript remain necessary before posting.

## Additional verification â€” 23 November 2026

- 33 Python tests passed on the main installation and an isolated clean source
  copy with newly installed Python and Node dependencies. All locked public
  motion assets were downloaded into that clean copy and verified by checksum.
- The clean installer exposed a Windows PowerShell download failure; using the
  basic HTTP parser corrected it. The clean installation then completed.
- A real screenshot of this studio was compiled into a two-second Blender 5.3
  scene. Camera checks, the rendered clip and full decoding passed. The adapter
  converts the generated sRGB clip to tagged BT.709 H.264.
- Synthetic acceptance fixtures passed for a ten-minute export, HDR-to-SDR
  conversion, 3840Ã—2160 output and multilingual captions. Hindi, Kannada and
  Chinese glyphs were visually checked. These are bounded fixtures, not claims
  that every recording, codec or language has been exhaustively tested.
- A full-duration catalogue render run is in progress. It found an excessive
  motion-blur GPU workload; the optimized shot completed and decoded successfully.
- Live authenticated Figma validation is deferred at Swarag's request. The image
  export contract, token isolation and error handling are tested locally.

## Catalogue and mixed-renderer verification — 25 November 2026

- All 150 current motion shots completed their full native animation at 30 fps,
  480×270, and passed full decoding. Three frames per shot (15%, 50%, 85%) were
  reviewed across the complete catalogue. This is sampled visual review, not
  frame-by-frame review of every animation.
- DeckDealFlyin initially exhausted Chromium graphics memory. Moving the large
  masked tabletop into viewport space fixed it. Both this shot and the previously
  optimized DroneDiveLanding also rendered and decoded at 1920×1080.
- A mixed Blender/video/motion production exposed incompatible MP4 packet clocks:
  a requested ten-second sequence had the wrong duration and was rejected before
  delivery. Normalizing staged clips to a shared 90 kHz clock fixes the join
  without re-encoding their pictures. A regression checks duration and frame count.
- 34 Python tests passed after the timing repair; TypeScript compilation passed
  after the motion repair.
- The repaired mixed production rendered ten-second landscape and vertical
  exports at 24 fps, joining an actual Blender clip, a held motion shot and a
  title. The 12 fps shot resampling/hold path also passed. Blender output and the
  repaired shot were visually reviewed, including the shot at full HD.

## Limits and reproduction

Windows is the validated platform. Linux/macOS setup is supplied but has not been
verified here. Exhaustive 4K, HDR, multilingual typography, long recordings,
multiple speakers, and unusual codecs have not been tested. Automatic masking
and face placement require visual review, especially at hair and moving hands.

The GitHub workflow installs the pinned runtime on a clean Windows runner and
runs synthetic tests only. Current CI results are visible in the repository's
Actions tab; consult those results for the specific commit you use.

To reproduce catalog checks, supply your own short private video outside the
checkout and run `python scripts/qa_catalog.py INPUT PRIVATE_OUTPUT_DIRECTORY`.
Keep the resulting media and reports private. For a full edit, follow
[the plan reference](plan.md) and inspect the generated verification report.
