# Project guide

Start with the requested work and pick the tools that fit. The installed agent guide includes a two-shot assembly in Blender and guidance for each bay. [Post-production bays](../AGENTS.md#cine3-post-production)

Run `cine3-post script.py` from the activated scratch shell for editorial interchange, audio DSP or archival packaging. Set `CINE3_POST_DIR` to reuse an interpreter with the post libraries including librosa, yt-dlp and its matching yt-dlp-ejs. [OpenTimelineIO](https://opentimelineio.readthedocs.io/en/latest/) · [SoundFile](https://github.com/bastibe/python-soundfile) · [SciPy signal](https://docs.scipy.org/doc/scipy/reference/signal.html) · [BagIt](https://github.com/LibraryOfCongress/bagit-python)

The grading judgement field guide follows the picture from camera interpretation through the cut to the decoded delivery. Its companion works through seven grading decisions, including how to interpret “warm it up”, find where a highlight loses detail and preserve a performance through a late recut. [Read the field guide](../.agents/skills/colour/references/grading-judgement.md) · [Explore the worked cases](../.agents/skills/colour/references/grading-casebook.md)

## Upgrade a project

To pin the initializer to a version, replace `main` in the [setup command](../README.md#start-a-project) with a full commit SHA.

Use a fresh directory for each different project. Rerun the initializer from the project root or its initialized `cinescratch/` to upgrade. On an older project, it keeps the original `progress/` directory in place so existing scenes can still find their footage. To resume, follow `cinescratch/progress/status.md`, open the original checkpoint in Blender and use Save As with relative paths remapped to save it under `cinescratch/progress/`.

## Project files

| Path | Purpose |
| --- | --- |
| `raws/` | Picture, sound and associated source media |
| `output/` | Completed, numbered final renders |
| `AGENTS.md` | Points agents opening the project root to the workspace instructions |
| `CLAUDE.md` | Loads the scratch workspace instructions in Claude Code |
| `cinescratch/` | Working directory for all project tools, scripts and intermediate files |
| `cinescratch/AGENTS.md` | Project workflow, skill index and render preflight |
| `cinescratch/progress/status.md` | Chosen checkpoint, source and final paths, creative decisions, color settings and next action |
| `cinescratch/progress/` | Editable cuts, VFX shots, mix sessions, review frames and scopes |
| `cinescratch/.cine3/tools.json` | Absolute native executable paths for subprocesses |
| `cinescratch/.cine3/render_qc.py` | Render selected timeline frames at half width and height for look review |
| `cinescratch/.cine3/render_stream.py` | Stream a full-resolution proof or final from Blender to its configured movie encoder |
| `cinescratch/.cine3/render_chunks.py` | Resume a video-only render in sequential Blender processes and verify the joined timeline |
| `cinescratch/.cine3/camera_metadata.py` | Read a Sony XAVC original or its XML sidecar for the recorded gamma, primaries and coding matrix |
| `cinescratch/.cine3/patch_meter.py` | Measure RGB patches in high-depth stills and float EXRs |
| `cinescratch/.cine3/delivery_inspect.py` | Read-only JSON report on a delivery file and its colour signalling |
| `cinescratch/.cine3/blender-env.json` | Project OCIO config path for launching the native Blender executable directly |
| `cinescratch/.cine3/activate` or `cinescratch/.cine3/activate.ps1` | Add the project toolchain to the current shell |
| `.codex/config.toml` and `.mcp.json` | Project MCP client registration on a fresh setup |
| `.agents/skills/` | Cine3 skills discovered by agents from the project root |
| `cinescratch/.claude/skills/` | Cine3 skills for Claude in the working directory |

## Work in Blender

Read `cinescratch/progress/status.md` for the last checkpoint and the shot’s next action. In a POSIX shell, start a fresh scene with the following commands. In Windows PowerShell, use `. .\.cine3\activate.ps1` for activation.

```sh
cd cinescratch
. ./.cine3/activate
cine3-mcp start
cine3-mcp status
```

The start command launches a dedicated Blender window. To resume a saved shot, use `cine3-mcp start progress/shot-v001.blend` with its actual path. On Linux workers without a display, install `xvfb-run` and `xauth` so the launcher can start Blender under a virtual display. Read `.cine3/mcp/blender.log` for Blender’s startup diagnostics.

On fresh projects, Codex and Claude Code have a project entry named `cine3_blender`. Its stdio command runs `cine3-mcp serve` to connect the client to Blender. For an existing client configuration or another MCP harness, run `cine3-mcp config` to obtain this project’s command and arguments. Use them to register a stdio server and reload the client’s tools.

Use `get_scene_info` to inspect the live scene. Then send the following Python to `execute_blender_code` to identify the checkpoint, version, current frame and existing compositor nodes. From a shell-only agent, save the same code as `scene_probe.py` in `cinescratch/` and run `cine3-mcp exec scene_probe.py`. An empty filepath indicates a fresh scene.

```python
import bpy

scene = bpy.context.scene
print(bpy.data.filepath, bpy.app.version_string, scene.name, scene.frame_current)
tree = getattr(scene, "compositing_node_group", None) or getattr(scene, "node_tree", None)
if tree:
    print([(node.name, node.bl_idname) for node in tree.nodes])
```

Use `bpy` through MCP to bring in the clip, assign its input colour space and build the grade in **Blender’s Compositor**. Name groups for the changes a colourist might revisit, such as balance, skin, window reflections and print density. Connect the last group to the render output. Save the scene under a new numbered path in `progress/` with `bpy.ops.wm.save_as_mainfile(filepath=...)`. Use an absolute destination path in the live session. [Blender 4.5 Scene API](https://docs.blender.org/api/4.5/bpy.types.Scene.html) · [Blender 5.2 Scene API](https://docs.blender.org/api/5.2/bpy.types.Scene.html)

On an open brief, test a treatment that could change how the viewer reads the shot. In a waterfront scene, try separating a face from bright water with a tracked correction. Watch across the turn to see whether the face stays believable as the light changes. Keep the version that serves the shot and record the deciding frame or passage. [Creative direction](../AGENTS.md#cine3-creative-direction)

For a longer shot script, the saved checkpoint is also available to Blender’s native CLI.

```sh
blender -b progress/shot-v001.blend --python-exit-code 1 --python shot.py
```

Use FFmpeg for media I/O, scopes, audio and encoding. Save live edits, record the chosen checkpoint in `progress/status.md`, then run `cine3-mcp stop`. If the session had unsaved changes, check the recovery path printed by `stop`. The next agent can start Blender with the chosen checkpoint and reproduce the render.

Cine3 provisions a project OCIO config that combines Blender’s views with Sony S-Log3, Panasonic V-Log and ARRI LogC3 camera inputs. The project shell selects it when you activate. An explicit `OCIO` setting takes precedence.

## Prepare a delivery

Choose the intended destination before rendering. A Rec.709 social upload, an HDR stream and a broadcaster's master can need different signal levels, metadata, codecs and audio. The installed handbook covers the Blender output transform, a worked SDR encode, decoded patch measurements and playback checks for phones, desktops and TVs. [Video signal and encode recipes](../.agents/skills/video-delivery/references/signal-and-encode.md) · [Destination and display guide](../.agents/skills/video-delivery/references/destinations-and-displays.md)

Audit representative beats before rendering the full cut. For a whip into and out of an interview, choose a frame during each whip and one on the settled face. Substitute those numbers in the command below. Judge the look under the intended view and replay a short passage when a transition needs a motion check. The QC render uses half the width and height, or one quarter of the pixels. Pixel-bound work can run about 4× faster. Source decoding and other fixed costs still contribute to elapsed time. If the helper cannot safely scale the compositor graph, it renders only the selected frames at native size and downsamples them for review.

```sh
blender -b progress/shot-v001.blend --python-exit-code 1 -P .cine3/render_qc.py -- 12 44 90
```

For a checkpoint built to follow Blender’s render percentage, use `--scene-scaled 12 44 90` after the `--` separator. Blender then renders the existing graph at 50%. A Scale node set to Scene Size after each native-size plate input scales its image before grading. Scale pixel-based offsets and effect sizes with the resolution as well, so the framing and treatment carry through to the final.

After the look passes, check the delivery raster, output view, FFmpeg container, codec, rate and audio mix in the checkpoint. Stream a short full-resolution proof using the same encoder as the final. For a checkpoint set to limited-range Rec.709 AVC or HEVC in MP4, this example renders frames 81 through 90 inclusive and checks the signal.

```sh
blender -b progress/shot-v001.blend --python-exit-code 1 -P .cine3/render_stream.py -- progress/proof.mp4 --start 81 --end 90
python .cine3/delivery_inspect.py progress/proof.mp4 --expect rec709
```

Check the decoded proof at delivery size for grain, edges, colour and any expected sound. If the movie encoder cannot produce the required signal, stream a high-depth lossless movie, use it as the source for the delivery encode and check that proof. Record the inspected frames and result in `progress/status.md`. Once the direct encode passes, stream the checkpoint’s full frame range to a fresh scratch movie.

```sh
blender -b progress/shot-v001.blend --python-exit-code 1 -P .cine3/render_stream.py -- progress/master.mp4
```

Direct encoding skips writing and rereading a TIFF sequence. The estimated 1.5–2× gain applies to frame I/O. End-to-end time also includes compositing and encoding.

### Recover a long render

Watch memory and completed frames through several consecutive frames at delivery size. If swap keeps growing or the GPU compositor stalls, try `--compositor-device CPU` on the half-size samples and full-size proof. The helpers print the device setting. Compare the results before using that device on the whole shot.

For a render that needs bounded batches or interruption recovery, save a separate checkpoint with audio set to None and H.264, HEVC or ProRes picture in MP4 or QuickTime. Choose the matching output extension. A range of 48 frames is a starting point. Size it to the memory observed during the proof. This example assumes a QuickTime checkpoint.

```sh
python .cine3/render_chunks.py progress/shot-video.blend progress/picture.mov --batch-frames 48 --compositor-device CPU
```

Rerun the same command to resume. Cine3 launches one Blender worker at a time and verifies each completed range. It stream-copies the ranges into a new movie and checks every presentation timestamp. The sibling `.picture.mov.chunks/` directory holds the resume data. Allow space for both the segments and the joined movie. After verifying the delivery, the segments can be removed.

The resume manifest records the checkpoint, batch settings, numbered plate sequence members and the files Blender identifies. A changed plate invalidates the cache. Choose a new scratch movie name when edits affect external LUTs, simulation caches or other inputs loaded by a script. A shot that depends on simulation history needs a baked cache that renders correctly from a segment boundary. Check one join against a continuous proof.

When the encoder needs exact RGB samples, a checkpoint configured to write numbered 16-bit TIFFs or float EXRs can also render in short native ranges. For example, `blender -b progress/shot-stills.blend -s 81 -e 128 -a` renders those inclusive timeline frames. Point the checkpoint at its own scratch sequence directory. After interruption, decode the last file, verify the frame numbering and resume at the first incomplete frame. Encode the verified sequence at the cut's exact rate.

If the cut has sound, export the mix for that exact picture range as one continuous file. For example, mux a 48 kHz timeline-aligned WAV from the approved cut into a QuickTime master and verify the track durations and sync at the first and last marks. Keep the range’s intended timecode when the delivery calls for it.

```sh
ffmpeg -n -i progress/picture.mov -i progress/cut-mix.wav -map 0:v:0 -map 1:a:0 -c:v copy -c:a pcm_s24le progress/master-with-mix.mov
```

### Verify the delivery

From the activated scratch shell, inspect a file before publishing it. Use the native `python` path from `.cine3/tools.json` if your system names that executable `python3`.

```sh
python .cine3/delivery_inspect.py progress/master.mp4 --expect rec709
mediainfo --Output=JSON progress/master.mp4
```

The inspector reads the selected track's MOV/MP4 colour box and re-probes an opening AVC/HEVC sample without its container. This catches disagreement that a single FFprobe stream summary can hide. Record the result alongside the decoded frame comparison. Platform acceptance and the appearance of a physical display each need their own observation.

## Skills

Start with `colour` for camera balance and skin, then use a look skill when the brief calls for it. The grading skills use Blender 5.2 LTS or newer. On Intel Macs, build the graph using the compositor nodes, render output and OCIO spaces available in the managed 4.5 LTS runtime.

- [artificial-look](../.agents/skills/artificial-look/SKILL.md)
- [colour](../.agents/skills/colour/SKILL.md)
- [export-twitter](../.agents/skills/export-twitter/SKILL.md)
- [export-youtube](../.agents/skills/export-youtube/SKILL.md)
- [export-instagram](../.agents/skills/export-instagram/SKILL.md)
- [export-facebook](../.agents/skills/export-facebook/SKILL.md)
- [export-reddit](../.agents/skills/export-reddit/SKILL.md)
- [export-web](../.agents/skills/export-web/SKILL.md)
- [export-cinema](../.agents/skills/export-cinema/SKILL.md)
- [video-delivery](../.agents/skills/video-delivery/SKILL.md)
- [you-can-see-everything-look](../.agents/skills/you-can-see-everything-look/SKILL.md)

## Tool installation

On macOS install Homebrew before running the initializer. Each run refreshes the package index and installs or upgrades Cine3’s formulae and casks, including GIMP, Kdenlive, Git, Node 24, FFmpeg, MediaInfo, ArgyllCMS, Graphviz and OpenImageIO. Apple silicon also uses the Blender LTS cask and a project-local Python environment for the measurement and editorial libraries. The executable inventory lives in `cinescratch/.cine3/tools.json`. [Homebrew](https://brew.sh/)

On Windows the initializer installs or upgrades GIMP and Kdenlive with WinGet. On Debian and Ubuntu it uses APT, and on Fedora it uses DNF. Linux package installation requires root or sudo access. Other Linux distributions can supply both native executables on PATH. Run the initializer in the project directory on each machine to regenerate the executable paths and shell activation for that host. Transfer the media and editable checkpoints with the same relative layout.

Cine3 discovers Blender 5.2 LTS or installs the pinned 5.2.5 distribution on Apple silicon, Windows x64 and ARM64, and Linux x64. Intel Macs use Blender 4.5 LTS with a pinned 4.5.17 download. Set `CINE3_BLENDER_DIR` to select your own installed Blender, including on Linux ARM64. [Blender 5.2 downloads](https://download.blender.org/release/Blender5.2/) · [Blender 4.5 downloads](https://download.blender.org/release/Blender4.5/)

The project uses the MCP for Blender 2.5.0 server and its matching Blender add-on. The initializer provisions a project-local Python environment, and `cine3-mcp start` loads the add-on into the project’s Blender session. [MCP for Blender package](https://pypi.org/project/mcp-for-blender/2.5.0/)

FFmpeg discovery requires `ffmpeg`, `ffprobe` and `ffplay`. Managed distributions cover macOS Intel and Apple silicon, Linux x64 and ARM64, and Windows x64 and ARM64. Set `CINE3_FFMPEG_DIR` to select an installation. Managed Linux installation uses curl, tar with XZ support and unzip. [FFmpeg downloads](https://ffmpeg.org/download.html)

Cine3 provisions Python with NumPy and OpenImageIO, `oiiotool` and Graphviz `dot` for patch measurements, scopes and graph export. Set `CINE3_MEASUREMENT_DIR` to select an existing toolchain with those dependencies and Python 3.10 or newer with `venv`. Managed tool downloads and installations live in `cinescratch/.cine3/tools/`. Git ignores the project runtime directory.

For container, stream and HDR metadata, Cine3 discovers the MediaInfo CLI or provisions version 26.10 in a separate project-local environment. Set `CINE3_MEDIAINFO_DIR` to the directory containing the CLI or its installation prefix. The resolved path is available under `mediainfo` in `.cine3/tools.json`. [MediaInfo](https://mediaarea.net/en/MediaInfo)

For display checks, Cine3 discovers ArgyllCMS or provisions its 3.5.0 binaries on macOS Intel and Apple silicon, Windows x64 and ARM64, and Linux x64. On Linux ARM64, an existing ArgyllCMS installation supplies these tools. Set `CINE3_ARGYLL_DIR` to select a suite. Use `iccdump` to inspect a supplied monitor profile and `dispcal` with a compatible probe to measure the active screen. File inspection and encoding also work on headless machines. [ArgyllCMS](https://www.argyllcms.com/) · [Display setup and measurement](../.agents/skills/video-delivery/references/destinations-and-displays.md#set-up-a-reference-display)
