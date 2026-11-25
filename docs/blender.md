# Local 3D production

The `blender` job connects Digital Samba's MIT scene compiler to the same local
queue as footage editing and motion timelines. It builds scenes from declarative
shot specs, checks camera framing, renders clips, and verifies their decoding.
It supports studio cards, phones, imported models and SVG logos, plus the
upstream procedural character and set system. Fitted character rigs remain
experimental and require individual visual inspection.

On Windows, `Setup.ps1 -Blender` installs the pinned, checksum-verified portable
Blender package. It stays in `.tools`; no system installation is required.
Use the `blender` readiness field in `catalog` before submitting a job.

The agent prepares the spec from the user's actual assets and directions. See
the preserved [shot-spec reference](../vendor/toolkit/.claude/skills/blender/SKILL.md)
for field definitions and [upstream technical notes](../vendor/toolkit/docs/blender.md).
Those are source references; Swarag's local job adapter is the execution entry.
Do not substitute a generated presenter for a user's recorded talking head.

Job fields:

```json
{
  "spec": "C:/PrivateProject/scene.json",
  "output_dir": "C:/PrivateProject/3d-output",
  "resolution": "1920x1080",
  "engine": "eevee",
  "sound": true,
  "alpha": false,
  "prores": false
}
```

Use a new output directory for each revision. `eevee` is the practical default;
`cycles` is available for projects that need its lighting and can afford longer
renders. The spec's frame rate controls timing. The worker returns verified
clips, `checks.json`, and the editable generated `scene.blend`.

Opaque clips use H.264 with BT.709 conversion. Transparent clips use VP9 WebM;
optional ProRes copies are for editors that support them. Add resulting opaque
clips to version 2 `video` scenes for narration, captions, music, finishing and
social exports. Each format should get a considered composition.

Inspect camera clearance and the contact sheet before accepting the clip, and
review the actual motion. A successful camera check cannot judge the whole edit.
Keep specs, models, generated scenes, frames and exports private.
