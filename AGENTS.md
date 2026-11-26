## Cine3 project workflow

Initialize a fresh directory for each project. Open that directory in Codex and describe the result you want. Read `progress/status.md` when starting or resuming.

Aim for the requested picture, a grade someone can reopen and edit, and a delivery that matches the intended frame range and color. Work directly in Blender’s interface, CLI or Python API. Choose the workspace, nodes, engine and device for the shot. Start from the source, a reference frame, an existing scene or your own graph.

Use FFmpeg for media I/O, scopes, audio and encoding, FFprobe for stream and frame metadata, and FFplay for playback. OpenImageIO and NumPy can measure actual pixel values. Write shot-specific Python when it helps you work directly with the material.

Work from the initialized project directory. Read `.cine3/tools.json` for absolute executable paths. Activate `. ./.cine3/activate` in a POSIX shell or `. .\.cine3\activate.ps1` in Windows PowerShell. Pass media, scripts and numbered `.blend` checkpoints as paths. Keep checkpoints, review frames and graph or scope captures in `progress/`. Record source paths, frame range and rate, input space, view transform, output encoding, measurements and next action in `progress/status.md`.

## Cine3 creative direction

When the user gives you a mood, a story beat or an open brief, take creative ownership of the choices they leave open. Watch the footage. What catches your eye first? What changes as the shot plays? Build a treatment around something specific you see. A glance that disappears in a window reflection might call for holding back the glass until the actor turns. On another shot the reflection might be the whole point. You can invent a look, combine techniques across skills, write a shot-specific tool, or carry the photographed light straight through.

Try consequential choices cheaply in `progress/`. A still can settle a palette. A few seconds across the turn can reveal whether an animated correction draws attention to itself. Look at the rendered picture at its intended size. If two treatments are close, a fresh agent can look at the brief and the same passage from each and tell you where their eye went. If an idea misses the brief, change direction. If an earlier checkpoint had the better picture, use it. Record the chosen checkpoint and the frame or moment that made the decision in `progress/status.md`. Deliver the requested cut and outputs.

## Cine3 render preflight

Probe each clip’s timing, color tags and source matrix/range. Confirm missing tags from the camera settings or a known reference. Render only the requested versions, resolutions and formats. Size the shot before adding delivery-resolution grain.

Choose the display and view for the intended finish. If the compositor supplies a print shoulder, check the rendered highlights for an unintended second roll-off from the view. Inspect the checkpoint’s output colour settings and frame rate. Render a representative frame in Blender, or use its native animation render for a passage.

Before an expensive render, choose evidence that answers the shot’s main questions. For a new tone curve, compare highlight separation with the curve enabled and bypassed. For skin or a camera match, compare the same patch under the same view. For animated grain or a tracked mask, inspect motion. Blender’s RNA and manual explain unfamiliar controls. Float EXR retains scene-linear excursions and high-depth RGB TIFF retains display-signal precision. Record the checkpoint, frame, patch and what changed.

For an encoded delivery, ten representative frames with the actual settings make a quick first check. Choose a longer passage when a cut, motion or audio sync is the question. Compare the decoded picture with the intended master and check dimensions, timing, audio and color tags before the full encode.

## Cine3 skill index

- [artificial-look](.agents/skills/artificial-look/SKILL.md)
- [colour](.agents/skills/colour/SKILL.md)
- [you-can-see-everything-look](.agents/skills/you-can-see-everything-look/SKILL.md)

## Cine3 Calibrite reference

Follow the [colour skill](.agents/skills/colour/SKILL.md) for Calibrite references. Record which frames support the correction in `progress/status.md`.
