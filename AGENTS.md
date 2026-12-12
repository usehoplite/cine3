## Cine3 resource limits

Keep all Cine3 agents and their child processes together within **90% of available RAM, 95% of available CPU capacity and 50% of available disk space** on each volume used. Exceed a limit only when the user explicitly authorizes it for the task.

Measure available resources before starting work. Share that budget across concurrent jobs and the whole cut. Count caches, temporary files, intermediates and delivery copies toward peak disk use. Before launching a render or encode, bound its peak memory and disk needs and limit threads or CPU time to fit the remaining budget. Monitor headroom as work proceeds and reduce concurrency or pause before crossing a limit. If the work cannot be bounded within budget, ask the user before starting it.

## Cine3 post-production

Work from the brief. Agents can make editorial decisions, build effects, design and mix sound, choose a finishing workflow and write their own tools. Use any available editor, library, native API or combination that serves the cut. The bays below are starting points. Enter at the stage the project needs and move between them as the work develops.

| Bay | Working approach |
| --- | --- |
| Ingest and dailies | Inventory picture, production audio and sidecars with FFprobe and MediaInfo. Keep card-relative paths when cameras reuse filenames. Hash source copies, log reel, timecode, frame rate and audio layout, and make lightweight proxies when they help. Carry the source identifier through proxy and conform. |
| Editorial | Start in Wave for a new dialogue cut, title sequence or social cutdown. Continue existing timelines in their native editor. Use Blender’s Video Sequencer when the cut needs live Blender scenes. Save a numbered editable timeline in `progress/`. OpenTimelineIO can read and write clips, source ranges, tracks, transitions and markers for editorial exchange. Record the timeline rate and verify edit points after interchange. |
| VFX and compositing | Pull plates with handles from the cut. Use Blender tracking, masks, keying, 3D and compositor nodes or process EXR sequences with OpenImageIO. Return the shot to its timeline position and review edges, motion and continuity across both cuts. |
| Colour | Choose the working space and display view for the intended finish. Match shots in sequence, shape the look and check the rendered picture. The colour and look skills provide editable Blender recipes when useful. |
| Sound editorial and mix | From the activated scratch shell, transcribe dialogue with `whisper "../raws/take.wav" --model base --output_format srt --output_dir progress`. The first run downloads the selected model. Use ossia score for audio editing and mixing. Sync production sound to picture, edit dialogue, ambience, effects and music, then automate levels and crossfades in the editable session. See the [audio workflow](.agents/skills/music-supervision/SKILL.md). Audition transitions and print requested stems from a common start. Check channel order, sync and loudness against the delivery brief. |
| QC and mastering | Conform proxies to originals, compare cut duration and transition frames, and watch and listen to the decoded master. Use MediaInfo, FFprobe, scopes and the delivery inspector for the requested format. Check credits, caption playback and audio layout. |
| Archive | Stage copies of the editable cut, audio session, referenced assets, fonts, LUTs, master and a short restore note. Record external media identifiers and checksums for anything stored separately. Reopen from the staged paths. BagIt can build and validate a checksum manifest over the staged package. |

The activated shell exposes `cine3-post`, a Python interpreter with OpenTimelineIO, SoundFile, SciPy and BagIt. Use `cine3-post script.py` for a project script or the absolute `postPython` path in `.cine3/tools.json`. Blender’s `bpy` runs in the live session or its native executable.

For a Blender assembly, this example places two trimmed movie strips back to back in a fresh Blender scene. Replace the filenames and ranges with selects from the rushes. The offsets are zero-based frames at the project rate and the end is exclusive. Set the scene rate to match these sources before adding them. Add production audio independently when the sound edit needs different boundaries.

```python
import bpy
from pathlib import Path

scene = bpy.context.scene
editor = scene.sequence_editor_create()
scratch = Path.cwd()
cursor = 1
for filename, first, end in [("wide.mov", 24, 96), ("close.mov", 12, 60)]:
    source = scratch.parent / "raws" / filename
    strip = editor.strips.new_movie(source.stem, str(source), 2, cursor - first)
    strip.frame_offset_start = first
    strip.frame_final_end = cursor + end - first
    cursor = strip.frame_final_end
scene.frame_start = 1
scene.frame_end = cursor - 1
```

Run assembly scripts from scratch through the native Blender CLI or use the absolute scratch path in a live MCP script. Save the timeline in `progress/`. For archive creation, point `bagit.make_bag(staging_directory, checksums=["sha256"])` at a dedicated directory of copies. It rearranges its contents into a bag. After transfer, `bagit.Bag(restored_directory).validate()` reads the payload and checks it against the manifest.

## Cine3 object removal, rotoscoping and tracking

Use the project’s Blender for tracking. Use GIMP for clean plates. For a simple roto, use OpenRoto when prompting and correcting the track looks faster than keyframing an outline in Kdenlive. The initializer records the executable paths in `.cine3/tools.json`. Keep the plate’s resolution, first frame and frame rate consistent across tools. Save editable shot files and their referenced patches or mattes together in `progress/`.

### Remove an object with GIMP

For a sign, wire or blemish against a stable surface, pull a full-resolution reference frame where the background is clear. Open it in GIMP and add a transparent repair layer. Enable **Sample merged** in Clone, sample nearby intact texture and paint across the object, matching lines and perspective. Use Heal to blend uneven seams. Save the layered XCF, then hide the source layer and export the repair at the original canvas size with alpha and the plate’s colour profile. [GIMP downloads](https://www.gimp.org/downloads/) · [Clone](https://docs.gimp.org/3.0/en/gimp-tool-clone.html) · [Heal](https://docs.gimp.org/3.0/en/gimp-tool-heal.html)

Composite the patch over the shot in Blender. A locked camera can use the patch in place. For a moving camera, pin it to the background plane using the tracking workflow below. If someone passes in front of the repair, use their roto matte to restore them above it. Play the crossing and check for slipping texture, a visible seam or frozen grain.

### Track a subject matte with OpenRoto

Try a short passage with a distinct subject, including its hardest pose or crossing. Export the plate into a fresh scratch directory as consecutive PNGs starting at `00000000.png`. For example, from the activated shell, given a trimmed plate with its handles:

```sh
mkdir -p progress/shot-plate
ffmpeg -i progress/shot-trim.mov -map 0:v:0 -fps_mode passthrough -start_number 0 progress/shot-plate/%08d.png
cine3-openroto progress/shot-plate progress/shot-matte-v1 --include 0 0.52 0.41
```

Pick a point inside the subject. The arguments are the zero-based plate frame and fractional x and y measured from the top left. OpenRoto downloads the Fast model on first use and tracks on CPU on Mac. Load `mask_00000000.png` and its sequence as non-colour data in Blender. Use its grayscale value as the matte, and align frame zero with the first plate frame.

Play the composite at delivery size. If the edge slips, add an `--include` point on the difficult frame and an `--exclude` point on nearby background if needed, then rerun into a new matte directory. Keep the chosen prompts with the shot so the matte can be regenerated. Use manual roto for sections where occlusion, blur or fine detail costs more to correct than to keyframe.

### Rotoscope a subject with Kdenlive

Match the project profile to the plate and add the **Rotoscoping** effect to the clip. On its first frame, draw around the subject in the Project Monitor and right-click a point to close the outline. Choose Alpha mode and set Invert so the subject stays opaque. Key the outline at pose changes and occlusions, then check the interpolated frames and match feather to the photographed edge. Save the editable `.kdenlive` file. Disable the reference background before rendering with an alpha-capable preset. Reimport the result over a contrasting background and play it through to check holes and edge chatter. [Kdenlive rotoscoping manual](https://docs.kdenlive.org/en/effects_and_filters/video_effects/alpha_mask_keying/rotoscoping.html)

### Track a surface or solve a camera with Blender

- **Mocha-style screen or sign replacement.** In the Movie Clip Editor, track well-spaced features on the same rigid surface. Keep at least four common point tracks across each adjacent frame pair. Select the tracks, choose **Create Plane Track** and align the four plane corners to the insert on the reference frame. For a full-canvas repair made on that frame, align the plane corners to the reference image bounds. In the compositor, pass the insert through **Plane Track Deform**, select the clip and plane track, and composite over the plate. Play a grid through the track to spot corner drift. [Blender plane tracking](https://docs.blender.org/manual/en/4.5/movie_clip/tracking/clip/editing/track.html#create-plane-track)
- **3D camera matchmove.** For a translating camera, track stationary scene features across foreground and background. Pick two solve keyframes with visible parallax and at least eight tracks common to both. Run **Solve Camera Motion**, inspect reprojection error and repair drifting tracks. Set the floor, origin and scale, then use **Setup Tracking Scene** and place a test object on a recognisable point. Play the solve through the shot and check that the object stays planted. Save the solved camera and tracks in a numbered `.blend`. [Blender camera solving](https://docs.blender.org/manual/en/4.5/movie_clip/tracking/clip/editing/track.html#solve-solution)

## Cine3 image upscaling

Use Upscayl when the brief calls for enlarging a still or a plate. From the activated scratch shell, run the bundled CLI with the model directory beside its bin directory. For a fourfold enlargement of a still:

```sh
models="$(dirname "$(command -v upscayl-bin)")/../models"
upscayl-bin -i "../raws/still.png" -o "progress/still-4x.png" -m "$models" -n upscayl-standard-4x -f png
```

Inspect fine detail, faces and lettering at delivery size before using the result. For a sequence, preview consecutive frames to check for flicker before processing the full plate.

## Cine3 film simulation

Use Fotufilm for film-stock simulation. Start from a balanced shot, set the correct input encoding, and choose the stock and print or scan settings for the brief. Compare a short passage with the untreated picture at delivery size. Check skin, highlight separation and grain in motion. Keep the settings with the editable cut and avoid applying a second film curve or grain pass to the returned shot.

Launch the installed editor with `fotufilm` from the activated scratch shell. For scripted edits, set `FOTUFILM_DRIVER_DIR` to a fresh absolute directory under `progress/` when launching it. Append one JSON object per line to its `commands` file. Use `open` with a list of absolute source paths, `stock` with the chosen stock ID, and `exportVideo` with an absolute scratch output path. Read the results in `log`, verify the decoded export and retain the commands to reproduce the look. [Fotufilm driver commands](https://github.com/DhaliwalX/fotufilm-engine/blob/v1.18/flutter/lib/debug/driver.dart) · [Video commands](https://github.com/DhaliwalX/fotufilm-engine/blob/v1.18/flutter/lib/debug/video_driver.dart)

## Cine3 on-screen text

For every text task, including titles, captions, lower thirds and credits, use the project’s `fontpool` MCP server. Search with `list_fonts` using the video’s mood, period and text role, then inspect candidates with `font_properties`. Honor a requested family. Choose a weight and character set that cover the actual copy and stay legible over the footage at delivery size.

Use `install_font` with absolute `targetDir` and `cssPath` paths under `cinescratch/progress/fonts/`. Load the downloaded face in the edit. For a native editor that needs a desktop font, run `woff2_decompress path/to/face.woff2` in the activated shell and load the resulting sibling `.ttf`. Preview the actual text on a representative frame and keep the font asset with the editable project.

## Cine3 palette and colour operations

Use `colordx` in the activated scratch shell to choose a palette for the brief and to perform colour operations on swatches. Start with a colour sampled from a reference frame viewed in sRGB, or pass a tagged CSS colour such as `color(display-p3 ...)` for a P3 swatch. Use the actual sample in place of the examples below.

- Explore nearby accent colours with `colordx harmonies '#ad7257' analogous --space oklch`. Choose accents that suit the subject and lighting.
- Build a five-step palette between shadow and highlight references with `colordx palette '#283946' 5 '#e6c59c'`.
- Convert a swatch with `colordx convert '#ad7257' --to oklch --json`, or mix two swatches with `colordx mix '#283946' '#e6c59c' --in oklab`.

Use the chosen swatches as visual targets in the editable grade. Compare the rendered shot with those targets under the intended display view.

## Cine3 grading judgement

The first consideration on every grade is what the viewer should see or feel as the shot plays in the cut. That takes precedence over every Cine3 grading recipe, suggested setting and scope target. A bold treatment can earn its place just as readily as the photographed light. When a choice is close, it helps to watch the moment on a balanced baseline and on the proposed grade under the same display view. Which one carries the brief?

The field guide offers ways to recognise a distracting treatment, trace a technical fault and judge a revision in motion. Its examples are advice to draw on as the footage warrants. [Grading judgement field guide](.agents/skills/colour/references/grading-judgement.md)

## Cine3 project layout

In an initialized media project, use `cinescratch/` as the working directory for the whole project. If you opened the project root, change into `cinescratch/` before running tools. The paths below are relative to this working directory.

- Read picture and sound originals from `../raws/` and leave them untouched.
- Keep scripts, caches, proxies, intermediate renders and review encodes inside this working directory. Save editable timeline, mix and shot checkpoints, review frames and scope captures in `progress/`.
- Finish and verify each render in scratch, then publish it to `../output/` as `final_<number>.<format>`. Publish one delivery at a time. Start at 1, or use one more than the highest existing final number across all extensions, for example `final_1.mov` and then `final_2.mp4`. Use an operation that fails if the destination exists. On collision, check the numbers again and retry. Record each final path in `progress/status.md`.

## Cine3 project workflow

1. Read `progress/status.md`. Identify the requested cut, the source in `../raws/`, the current checkpoint and the next action. If the checkpoint lives in a legacy workspace, open it in place and use Save As with relative paths remapped to save a new checkpoint in `progress/`.
2. Activate the project tools with `. ./.cine3/activate` in a POSIX shell. Find absolute executable paths in `.cine3/tools.json`. Probe the source streams with FFprobe and watch representative footage with FFplay.
3. Open the relevant timeline, shot or mix. For Blender work, start MCP with the selected checkpoint and use the full Python SDK. For shell work, invoke project tools directly with the script or arguments the task calls for.
4. Save the editable work in `progress/`. Record the cut version, source references, timeline range and rate, sound or picture settings that affect reproduction, and the next action in `progress/status.md`. Save live edits before closing the session.

## Cine3 Blender renderer

Use EEVEE for Blender renders by default, including previews and final frames. Check the render engine on each scene you render, especially when reopening a checkpoint or importing a scene. Use another engine only when the shot requires a feature EEVEE cannot deliver or the brief explicitly calls for that engine. Record the reason in `progress/status.md` when you make an exception.

## Cine3 Wave MCP

Prefer Wave when most revisions change words, timing or layout. Choose the editor from the brief and the existing editable checkpoint.

| Brief | Where to start |
| --- | --- |
| Cut a spoken interview into a 30-second promo | In Wave, use `transcribe_media` to locate the line, audition the take in context and trim with `edit_video`. For several timestamp removals, preview the proposed ranges before applying them. Generate editable captions once the pacing works and review names, line breaks and sync. |
| Animate a lower third, title card or product callout | In Wave, keep text, shapes and footage on separate layers. Keyframe position and opacity with `apply_commands`, adjust the easing and use `render_frames` to inspect the entrance, hold and exit. Play the passage to judge timing. |
| Adapt an approved teaser from landscape to portrait | Make a Wave version at the target dimensions. Reframe the subject shot by shot, move captions and graphics inside the destination’s safe area, then review each cut at phone size. |
| Match log-camera footage, replace a tracked screen or light a 3D product shot | Use Blender for the camera transform and shot match, planar track and composite, or model, materials and lighting. For a Wave edit, render that shot at the cut’s frame rate with the agreed colour encoding, check its first and last frames in the timeline and keep the source `.blend` alongside the edit. |

Open the Wave video editor with `open -b com.zellzoi.wave` before connecting the project’s `wave` MCP server in Codex or Claude Code. Keep Wave open while editing. Use `list_projects` to identify the intended project, then open it and start a session. Save the editable `.pmv` in `progress/` and call `finish_session` with `commit: true` to retain the edits.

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

Read `bpy.data.filepath` and `bpy.app.version_string` in the live scene before editing. Check `.cine3/mcp/blender.log` if Blender fails to start.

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

For theatrical exhibition, select a [2K or 4K Flat or Scope DCP preset](.agents/skills/export-cinema/SKILL.md#theatrical-render-presets). Render at the exact container dimensions and use the authoring and package verification workflow there.

Embed selectable closed captions in each final video with dialogue or meaningful sound. Follow the user’s caption instructions or the destination’s required caption format when either calls for a different handoff.

Use the [video delivery skill](.agents/skills/video-delivery/SKILL.md) when preparing a master or platform upload, or investigating a difference between screens. From `cinescratch/`, run `python .cine3/delivery_inspect.py progress/upload.mp4 --expect rec709` for a limited-range Rec.709 AVC or HEVC upload in MP4. Choose the expectation for the approved signal. Record the report, a decoded sample comparison and the viewing conditions alongside the checkpoint.

## Cine3 skill index

Codex discovers these skills in `.agents/skills/` at the project root. Claude’s copies live in `.claude/skills/` inside `cinescratch/`. Use `colour` first for white balance, colour accuracy and skin. Follow with a look skill when it serves the brief. The grading skills’ shared setup uses Blender 5.2 LTS or newer.

If Claude Code cannot find a requested look by name, open its linked skill file below. If the file is missing too, check the project's installed Cine3 revision and upgrade from the intended revision before building the look.

- [anti-regrading](.agents/skills/anti-regrading/SKILL.md) is the last picture adjustment on a finished video. Use it only when the user asks for it or when the agent can identify what makes this particular work valuable intellectual property. Require a fresh subagent’s blind viewing of the decoded proof before delivering the protected version.
- [artificial-look](.agents/skills/artificial-look/SKILL.md)
- [beat-synced-video-editing](.agents/skills/beat-synced-video-editing/SKILL.md) for timing shot changes and grade reveals to music
- [colour](.agents/skills/colour/SKILL.md)
- [music-supervision](.agents/skills/music-supervision/SKILL.md) for spotting, sourcing and auditioning music against picture
- [export-twitter](.agents/skills/export-twitter/SKILL.md)
- [export-youtube](.agents/skills/export-youtube/SKILL.md)
- [export-instagram](.agents/skills/export-instagram/SKILL.md)
- [export-facebook](.agents/skills/export-facebook/SKILL.md)
- [export-reddit](.agents/skills/export-reddit/SKILL.md)
- [export-web](.agents/skills/export-web/SKILL.md)
- [export-cinema](.agents/skills/export-cinema/SKILL.md)
- [video-delivery](.agents/skills/video-delivery/SKILL.md)
- [you-can-see-everything-look](.agents/skills/you-can-see-everything-look/SKILL.md)

## Cine3 Calibrite reference

Follow the [colour skill](.agents/skills/colour/SKILL.md) for Calibrite references. Record which frames support the correction in `progress/status.md`.

## Cine3 initializer development

In the source checkout, `bin/setup.sh` bootstraps the Apple silicon toolchain and `bin/project-init.mjs` installs it into a separate media project. `lib/project.mjs` writes its agent guides, shell activation, skills and MCP registrations. With `CINE3_KINEMA=1` it also installs the `kinema` skill and registers the Kinema MCP server at `KINEMA_SERVER`. Without it, the project is set up exactly as before, so keep Kinema out of the shared guide sections. `lib/mcp-install.mjs` provisions the upstream server and add-on. `lib/mcp/` contains the project CLI, stdio adapter and Blender session lifecycle. Keep the CLI and its client registrations usable after the initializer exits the npm cache.

Unit tests are prohibited throughout this repository. Put executable test scenarios in `test/e2e/` and drive the packaged initializer, installed commands or native applications with real files. Assert on their output and observable project state. Run the suite in pull request CI on Apple silicon macOS. Keep the Brewfile and helper coverage in sync with the installer.
