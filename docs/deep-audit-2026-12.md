# Local production audit: 7–8 December 2026

Release 2.0.1 repairs failures found through regression tests, real renders,
browser interaction and visual review. Rendering, speech recognition, narration
and finishing ran on the local Windows installation. Private footage, generated
test media and detailed reports are excluded from GitHub and the source package.

## Results

| Check | Observed result and scope |
| --- | --- |
| Python regression suite | 51 passed, including actual HTTP requests, interrupted uploads, cancellation races, output protection and interrupted final publication |
| Footage effects | All 51 named effects plus five additional looks rendered and fully decoded on a three-second real talking-head excerpt, 270×480 at 12 fps |
| Effect visual review | Three sampled frames from each of the 56 outputs reviewed; red-collage repaired and rerendered at both 270×480 and 1080×1920 |
| Motion catalogue | All 150 complete native-duration animations freshly rendered at 480×270, 30 fps and fully decoded |
| Motion comparison | 450 sampled frames compared numerically with the previously reviewed baseline; paired frames from the 12 shots with the largest differences visually inspected, with no new layout regression found |
| Production acceptance | All 17 cases passed: ten caption styles, website capture/error handling, local narration/transcription, four-format production/recovery, automatic shorts, timeline trim/speed/audio, native FFrames and Blender |
| Browser workflow | Actual upload, mode switching, two-format queued export, seeking, playback and workbench loading passed; hidden invalid fields no longer block submission |
| Local integration | Actual stdio MCP initialization, seven-tool discovery and catalogue call passed |
| Build | TypeScript compilation and production workbench build passed |
| Audio | Finished acceptance production measured −16.35 LUFS and −1.44 dBTP; audio spans the complete video |
| Existing exports | Existing 10-minute, HDR-to-SDR, UHD and multilingual test exports reverified; existing 55.8-second private 1080×1920 master also passed full decoding and audio checks |

The 17 acceptance cases use short, controlled fixtures. The four-format case
joins cut footage with a locally narrated title, preserves timed subtitles and
checks completed-output recovery. The shorts case produces two selections in
each of 16:9, 9:16, 1:1 and 4:5. Website testing uses a controlled local page,
including an HTTP 404 response. Native and Blender tests produce actual MP4s.
Existing extended exports were reverified rather than freshly rerendered.

## Defects repaired

| Before | After |
| --- | --- |
| Red-collage text could extend below the frame; a broad face mask erased letters over the shirt | The entire rasterized text block is measured, sized and placed outside the face within the frame |
| A hidden invalid field from another studio mode could prevent the form from submitting | Inactive controls are disabled and excluded from browser validation |
| Shorts form silently discarded landscape and ignored the caption switch | All four requested formats and the caption switch reach the rendering pipeline |
| Explicit silent clips unnecessarily required transcription | Manual silent selections render without speech recognition; automatic selection still requires speech or reviewed words |
| Interrupted uploads left apparently usable partial files | Uploads are staged privately and published only after every declared byte arrives |
| Browser seeking lacked suffix byte ranges and HEAD support | Media endpoints support HEAD, suffix ranges and correctly described unsatisfiable ranges |
| Imported SVG documents could execute scripts in the studio origin | SVG responses are sandboxed and served with content-type protection |
| Cancellation could overwrite a completed job or kill the next job using the same worker PID | Cancellation transitions under one database lock; a cancelled worker does not acquire another job |
| A crash between final-format exports prevented safe recovery | A hashed publication manifest verifies surviving files and permits recovery without adopting unrelated outputs |
| Transcription could overwrite reviewed files or its source, and rounded timestamps could become zero-length | Protected destinations, explicit overwrite, staged writes and zero-length filtering |
| Caption sidecars could overwrite input words or remain after captions were disabled | Input/companion protection and removal of obsolete generated sidecars for edits and projects |
| Final verification checked audio presence but could accept severely truncated audio | Expected finished audio must span the video duration within a small codec tolerance |
| Fractional integer settings were silently truncated | Unsupported fractional frame rates/resolutions are rejected explicitly |
| A website error page could be accepted as a successful capture | Non-success HTTP responses produce a clear capture failure |

All source repositories retain their licenses and notices. The additional
regression and browser checks remain available for later changes.

## Reproducing the checks

Use the installed `.venv` Python and local Node executable. Keep every output
directory private and outside tracked source folders.

```text
python -m pytest -q
node node_modules/typescript/bin/tsc --noEmit
node node_modules/vite/bin/vite.js build --config studio/workbench.vite.ts
python scripts/qa_catalog.py PRIVATE_CLIP PRIVATE_EFFECT_DIRECTORY
python scripts/qa_acceptance.py PRIVATE_ACCEPTANCE_DIRECTORY
node scripts/qa_studio_workflow.mjs PRIVATE_BROWSER_CONFIG.json
node scripts/qa_shots.mjs PRIVATE_MOTION_CONFIG.json
python scripts/qa_mcp.py
```

`qa_acceptance.py --only CASE_NAME ...` reruns selected cases while preserving
previous evidence. Run its narration case before the four-format case and its
website case before Blender. Freeze the rendering code during a recovery test:
changing the engine deliberately invalidates old recovery identities.

The browser configuration supplies `directory`, `source` (a four-second
synthetic MP4) and `chrome` (the browser executable). It starts an isolated
loopback server and queue, leaving the regular studio's jobs untouched. The
motion configuration supplies `directory`, `chrome`, `ffmpeg` and `scale` (0.25
for the catalogue check). Optional `only` shot names support targeted reruns.
The original `qa_studio.mjs` and `qa_media.mjs` also exercise cancellation/resume
and timeline exports against the running studio using their private fixtures.

## Remaining boundaries

No failing case from this audit remains open. This is bounded verification,
not proof that every codec, duration, language, machine or creative brief works
perfectly. Windows is the tested platform. Live authenticated Figma import stays
deferred at Swarag's request. Automatic multi-speaker selection is not provided.

Each real production still needs transcript, composition, face clearance and
listening review. Imported demonstration copy, screenshots and metrics must be
replaced with approved project content. They are not evidence about a client's
business. Local rendering does not make the ChatGPT conversation itself offline.
