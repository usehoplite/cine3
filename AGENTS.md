## Cine3 resource limits

Keep all Cine3 agents and their child processes together within **90% of available RAM, 95% of available CPU capacity and 50% of available disk space** on each volume used. Exceed a limit only when the user explicitly authorizes it for the task.

Measure available resources before starting work. Share that budget across concurrent jobs and the whole cut. Count caches, temporary files, intermediates and delivery copies toward peak disk use. Before launching a render or encode, bound its peak memory and disk needs and limit threads or CPU time to fit the remaining budget. Monitor headroom as work proceeds and reduce concurrency or pause before crossing a limit. If the work cannot be bounded within budget, ask the user before starting it.

## Cine3 grading judgement

The first consideration on every grade is what the viewer should see or feel as the shot plays in the cut. That takes precedence over every Cine3 grading recipe, suggested setting and scope target. A bold treatment can earn its place just as readily as the photographed light. When a choice is close, it helps to watch the moment on a balanced baseline and on the proposed grade under the same display view. Which one carries the brief?

The field guide offers ways to recognise a distracting treatment, trace a technical fault and judge a revision in motion. Its examples are advice to draw on as the footage warrants. [Grading judgement field guide](.agents/skills/colour/references/grading-judgement.md)

## Cine3 project layout

In an initialized media project, use `cinescratch/` as the working directory for every shot. If you opened the project root, change into `cinescratch/` before running tools. The paths below are relative to this working directory.

- Read camera originals from `../raws/` and leave them untouched.
- Keep scripts, caches, proxies, intermediate renders and review encodes inside this working directory. Save editable Blender checkpoints, review frames and scope captures in `progress/`.
- Finish and verify each render in scratch, then publish it to `../output/` as `final_<number>.<format>`. Publish one delivery at a time. Start at 1, or use one more than the highest existing final number across all extensions, for example `final_1.mov` and then `final_2.mp4`. Use an operation that fails if the destination exists. On collision, check the numbers again and retry. Record each final path in `progress/status.md`.

## Cine3 project workflow

1. Read `progress/status.md`. Identify the requested cut, the source in `../raws/`, the current checkpoint and the next action. If the checkpoint lives in a legacy workspace, open it in place and use Save As with relative paths remapped to save a new checkpoint in `progress/`.
2. Activate the project tools with `. ./.cine3/activate` in a POSIX shell or `. .\.cine3\activate.ps1` in Windows PowerShell. Find absolute executable paths in `.cine3/tools.json`. Probe the source streams with FFprobe and watch representative footage with FFplay.
3. Start Blender MCP using the commands below. Confirm the live checkpoint, then use Blender’s Python SDK (`bpy`) in that session.
4. Build every colour grade in Blender’s node-based Compositor. Use `bpy` to load footage, wire and label node groups, animate corrections and save a numbered `.blend` in `progress/`. Connect the graded image to the compositor’s render output and inspect a rendered frame. Use FFmpeg for media I/O, scopes, audio and encoding. Use OpenImageIO and NumPy for pixel measurements.
5. Record the checkpoint, source paths, frame range and rate, input space, view transform, output encoding, measurements and next action in `progress/status.md`. Save live edits before running `cine3-mcp stop`. Resume from the recorded checkpoint.

## Cine3 Blender MCP

| Task | Command or tool |
| --- | --- |
| Find the project session | `cine3-mcp status` |
| Start a fresh scene | `cine3-mcp start` |
| Start from a checkpoint | `cine3-mcp start progress/shot-v001.blend` with the actual path |
| Inspect the scene through MCP | `get_scene_info` on the `cine3_blender` server |
| Use the SDK in the live scene | `execute_blender_code` or `cine3-mcp exec shot.py` from the shell |
| Connect another MCP client | `cine3-mcp config` prints the stdio command and arguments |
| Close the project session | Save a numbered checkpoint, then run `cine3-mcp stop` |

Read `bpy.data.filepath` and `bpy.app.version_string` in the live scene before editing. Colour work belongs in the scene’s compositor node graph. On Linux without a display, the launcher uses `xvfb-run` and `xauth`. Check `.cine3/mcp/blender.log` if Blender fails to start.

## Cine3 creative direction

When the user gives you a mood, a story beat or an open brief, take creative ownership of the choices they leave open. Watch the footage. What catches your eye first? What changes as the shot plays? Build a treatment around something specific you see. A glance that disappears in a window reflection might call for holding back the glass until the actor turns. On another shot the reflection might be the whole point. You can invent a look, combine techniques across skills, write a shot-specific tool, or carry the photographed light straight through.

Push an open brief as far as the shot earns. If the glance in that reflection drives the cut, try a tracked window mask, keyframe its contrast through the turn and see whether you catch the glance in motion. A custom node group, a radical palette shift or a nearly invisible change in density can each be the right answer.

Try consequential choices cheaply in `progress/`. A still can settle a palette. A few seconds across the turn can reveal whether an animated correction draws attention to itself. Look at the rendered picture at its intended size. If two treatments are close, a fresh agent can look at the brief and the same passage from each and tell you where their eye went. If an idea misses the brief, change direction. If an earlier checkpoint had the better picture, use it. Record the chosen checkpoint and the frame or moment that made the decision in `progress/status.md`. Deliver the requested cut and outputs.

## Cine3 render preflight

Probe each clip’s timing, color tags and source matrix/range. Confirm missing tags from the camera settings or a known reference. Render only the requested versions, resolutions and formats. Size the shot before adding delivery-resolution grain.

Choose the display and view for the intended finish. If the compositor supplies a print shoulder, check the rendered highlights for an unintended second roll-off from the view. Inspect the checkpoint’s output colour settings and frame rate.

Before rendering the full cut, choose frames that cover its distinct beats. For an interview bookended by whip pans, sample the whip-in, a settled interview frame and the whip-out. Use the actual timeline frame numbers. From the activated scratch shell, the following example renders three frames at half width and height into `progress/` for look decisions.

```sh
blender -b progress/shot-v001.blend --python-exit-code 1 -P .cine3/render_qc.py -- 12 44 90
```

If the checkpoint already scales its plates and effects with the scene resolution, add `--scene-scaled` before the frame numbers to render directly at 50%. For native-size plates, a Scale node set to Scene Size before the grade keeps the whole plate in frame. By default, the helper downsamples selected native-size stills when it cannot safely scale the graph.

Review those frames under the intended view. Compare skin or highlight patches across looks. Play a short passage across a pan, cut or tracked correction when timing matters. Fix any issues and repeat the affected samples. Record the checkpoint, frame numbers and decision in `progress/status.md`.

Use the requested full dimensions for the final. With the checkpoint configured for Blender’s FFmpeg movie output, stream a short proof at delivery settings. This example assumes a limited-range Rec.709 AVC or HEVC MP4.

```sh
blender -b progress/shot-v001.blend --python-exit-code 1 -P .cine3/render_stream.py -- progress/proof.mp4 --start 81 --end 90
python .cine3/delivery_inspect.py progress/proof.mp4 --expect rec709
```

Inspect grain and edges at delivery size, compare the decoded picture with the approved frame and check dimensions, timing, audio and colour tags. If the native encoder cannot supply the required signal or range, stream a lossless high-depth movie and use FFmpeg for the delivery conversion. Once the proof passes, repeat the approved path with a fresh scratch movie name and omit `--start` and `--end` to render the full cut.

If memory or swap grows across a proof, try `--compositor-device CPU` on both the QC and movie render. Check a representative passage on that device. For a long render that needs to resume after interruption, save a video-only checkpoint with H.264, HEVC or ProRes in MOV or MP4. From scratch run `python .cine3/render_chunks.py progress/shot-video.blend progress/picture.mov --batch-frames 48 --compositor-device CPU`, using the matching container extension. Each range runs in a fresh Blender process. Rerun the same command to resume verified ranges. Use a fresh output name after changing an external image sequence, LUT or simulation. Mux the continuous, cut-aligned audio mix once after picture assembly and check sync at both ends.

## Cine3 video delivery

Use the [video delivery skill](.agents/skills/video-delivery/SKILL.md) when preparing a master or platform upload, or investigating a difference between screens. From `cinescratch/`, run `python .cine3/delivery_inspect.py progress/upload.mp4 --expect rec709` for a limited-range Rec.709 AVC or HEVC upload in MP4. Choose the expectation for the approved signal. Record the report, a decoded sample comparison and the viewing conditions alongside the checkpoint.

## Cine3 skill index

Codex discovers these skills in `.agents/skills/` at the project root. Claude’s copies live in `.claude/skills/` inside `cinescratch/`. Use `colour` first for white balance, colour accuracy and skin. Follow with a look skill when it serves the brief. The grading skills’ shared setup uses Blender 5.2 LTS or newer. On Intel Macs the managed build is 4.5 LTS. For a shot on 4.5, inspect the available nodes, sockets and colour spaces using `bpy` and build the graph for that version.

If Claude Code cannot find a requested look by name, open its linked skill file below. If the file is missing too, check the project's installed Cine3 revision and upgrade from the intended revision before building the look.

- [artificial-look](.agents/skills/artificial-look/SKILL.md)
- [colour](.agents/skills/colour/SKILL.md)
- [video-delivery](.agents/skills/video-delivery/SKILL.md)
- [you-can-see-everything-look](.agents/skills/you-can-see-everything-look/SKILL.md)

## Cine3 Calibrite reference

Follow the [colour skill](.agents/skills/colour/SKILL.md) for Calibrite references. Record which frames support the correction in `progress/status.md`.

## Cine3 initializer development

In the source checkout, `bin/init.mjs` installs the toolchain into a separate media project. `lib/project.mjs` writes its agent guides, shell activation, skills and MCP registrations. `lib/mcp-install.mjs` provisions the upstream server and add-on. `lib/mcp/` contains the project CLI, stdio adapter and Blender session lifecycle. Keep the CLI and its client registrations usable after the initializer exits the npm cache.

The install and upgrade cases live in `test/project_upgrade.py`. The live MCP check in `test/mcp_session.py` runs from the root of an initialized disposable project and opens two Blender sessions. `test/color_input_check.py` renders a camera-space fixture against the project OCIO config. Keep source, guides and package inventory in sync when changing an entry point.
