## Cine3 project layout

In an initialized media project, use `cinescratch/` as the working directory for every shot. If you opened the project root, change into `cinescratch/` before running tools. The paths below are relative to this working directory.

- Read camera originals from `../raws/` and leave them untouched.
- Keep scripts, caches, proxies, intermediate renders and review encodes inside this working directory. Save editable Blender checkpoints, review frames and scope captures in `progress/`.
- Finish and verify each render in scratch, then publish it to `../output/` as `final_<number>.<format>`. Publish one delivery at a time. Start at 1, or use one more than the highest existing final number across all extensions, for example `final_1.mov` and then `final_2.mp4`. Use an operation that fails if the destination exists. On collision, check the numbers again and retry. Record each final path in `progress/status.md`.

## Cine3 project workflow

Read `progress/status.md` when starting or resuming. If it points to a legacy workspace, open the original Blender checkpoint in place and use Save As with relative paths remapped to save a new checkpoint in `progress/`.

Aim for the requested picture, a grade someone can reopen and edit, and a delivery that matches the intended frame range and color. Work directly in Blender’s interface, CLI or Python API. Choose the workspace, nodes, engine and device for the shot. Start from the source, a reference frame, an existing scene or your own graph.

Use FFmpeg for media I/O, scopes, audio and encoding, FFprobe for stream and frame metadata, and FFplay for playback. OpenImageIO and NumPy can measure actual pixel values. Write shot-specific Python when it helps you work directly with the material.

Read `.cine3/tools.json` for absolute executable paths. Activate `. ./.cine3/activate` in a POSIX shell or `. .\.cine3\activate.ps1` in Windows PowerShell. Pass media, scripts and numbered `.blend` checkpoints as paths. Record source paths, frame range and rate, input space, view transform, output encoding, measurements and next action in `progress/status.md`.

## Cine3 creative direction

When the user gives you a mood, a story beat or an open brief, take creative ownership of the choices they leave open. Watch the footage. What catches your eye first? What changes as the shot plays? Build a treatment around something specific you see. A glance that disappears in a window reflection might call for holding back the glass until the actor turns. On another shot the reflection might be the whole point. You can invent a look, combine techniques across skills, write a shot-specific tool, or carry the photographed light straight through.

Try consequential choices cheaply in `progress/`. A still can settle a palette. A few seconds across the turn can reveal whether an animated correction draws attention to itself. Look at the rendered picture at its intended size. If two treatments are close, a fresh agent can look at the brief and the same passage from each and tell you where their eye went. If an idea misses the brief, change direction. If an earlier checkpoint had the better picture, use it. Record the chosen checkpoint and the frame or moment that made the decision in `progress/status.md`. Deliver the requested cut and outputs.

## Cine3 render preflight

Probe each clip’s timing, color tags and source matrix/range. Confirm missing tags from the camera settings or a known reference. Render only the requested versions, resolutions and formats. Size the shot before adding delivery-resolution grain.

Choose the display and view for the intended finish. If the compositor supplies a print shoulder, check the rendered highlights for an unintended second roll-off from the view. Inspect the checkpoint’s output colour settings and frame rate. Render a representative frame in Blender, or use its native animation render for a passage.

Before an expensive render, choose evidence that answers the shot’s main questions. For a new tone curve, compare highlight separation with the curve enabled and bypassed. For skin or a camera match, compare the same patch under the same view. For animated grain or a tracked mask, inspect motion. Blender’s RNA and manual explain unfamiliar controls. Float EXR retains scene-linear excursions and high-depth RGB TIFF retains display-signal precision. Record the checkpoint, frame, patch and what changed.

For an encoded delivery, ten representative frames with the actual settings make a quick first check. Choose a longer passage when a cut, motion or audio sync is the question. Compare the decoded picture with the intended master and check dimensions, timing, audio and color tags before the full encode.

## Cine3 skill index

Codex discovers these skills in `.agents/skills/` at the project root. Claude’s copies live in `.claude/skills/` inside `cinescratch/`.

- [artificial-look](.agents/skills/artificial-look/SKILL.md)
- [colour](.agents/skills/colour/SKILL.md)
- [you-can-see-everything-look](.agents/skills/you-can-see-everything-look/SKILL.md)

## Cine3 Calibrite reference

Follow the [colour skill](.agents/skills/colour/SKILL.md) for Calibrite references. Record which frames support the correction in `progress/status.md`.
