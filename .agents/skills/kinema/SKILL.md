---
name: kinema
description: Share renders for review and act on reviewers' notes in Kinema. Use when publishing a cut or variant for review, reading or answering timestamped notes and drawings, pulling frames from a reviewed version, waiting for processing or finding footage the team has already uploaded.
---

# Kinema review

Kinema holds the team's reviewed cuts and camera footage. Reviewers leave notes pinned to moments in a video, sometimes with a drawing on the frame. Use it when the brief refers to a cut someone has already watched, when a render is ready for others to see, or when the footage you need may already be uploaded. Read the notes and frames through Kinema rather than opening a player and guessing which moment someone meant.

The project registers the `kinema` MCP server when Cine3 was set up with `CINE3_KINEMA=1`. Its server is `$KINEMA_SERVER`. The `kinema` CLI does the same work from the activated shell when it is installed, and reads `KINEMA_SERVER` and either `KINEMA_API_KEY` or the key stored by `kinema login --key`. Never put a key in a command argument, a file in the project or `progress/status.md`.

Start with `kinema_overview` over MCP or `kinema whoami --json`. Check `effectiveScopes` before planning. A key without a scope a step needs returns `insufficient_scope`. Ask the user for a key with that scope rather than working around it.

## Concepts

- A **cut** is an edit under review. A **raw** video is camera footage. A cut can be linked to the raws it was edited from.
- A cut's history is a **stack** of **versions**, v1 then v2 after feedback. A **variant** is an alternative within one version, such as a warm and a steel grade or a 30 s and a 15 s cut. One variant is `picked`, and the head of the stack is the picked variant of the newest version.
- Every version and variant is its own video with its own id and notes. Notes stay on the video where they were made.
- `status` runs `uploading`, `processing`, `ready` or `failed`. Frames, transcripts and playback need `ready`. `workflowStatus` is the review state: `review`, `rework` or `done`.
- Video times are seconds. Notes carry `timestampSeconds`, a `range` for notes about a stretch, and `timecode`.

## Read the notes on a cut

1. Find the cut with `find` over MCP or `kinema find "<title>" --types videos --kind cut --json`.
2. Read where it stands with `review_summary`. It groups open and resolved threads by time and compares the other versions and variants. From the shell, use `kinema comments <videoId> --open --json`.
3. For each note you act on, call `comment_context`. It returns the thread, the frame at the note's time and any drawing. Drawing coordinates run from 0 to 1 across the picture from the top left, so scale them to the frame size to find the region the reviewer marked.
4. Map each note to your timeline. Kinema times count from the start of the reviewed file. Add the timeline start and any head trim before finding the frame in the editable cut. Record the note id, its time and the timeline frame in `progress/status.md`.

A rounded note time can fall a frame or two either side of the event. Pull the frames around it and compare them with the drawing before deciding which shot the note is about.

## Look at a reviewed version

Use `watch_video` for metadata, evenly spaced frames and the transcript in one call. For specific moments, call `api` with op `media.frames` and `t` set to the times, or run `kinema frame <videoId> --at 1:23 --out progress/review/note-1.jpg --json`. Keep the frames you compare against in `progress/`. Frame URLs are signed and expire, so fetch fresh ones rather than saving the URL.

## Publish a render

Verify the render first, the same as any delivery, and publish from the finished file in `../output/` or a review encode in scratch.

- **A revision after feedback** is a new version of the existing cut: `kinema upload <file> --version-of <videoId> --json`. It keeps the folder, title and linked raws.
- **An alternative of the same revision**, such as two grades or two lengths, is a variant: `kinema upload <file> --variant-of <videoId> --variant "Steel grade" --json`. Name variants by what differs. Pick one with `kinema pick <videoId>` only when the user has chosen it.
- **A new piece** goes into a folder as a cut: `kinema upload <file> --folder <folderId> --kind cut --json`.

Without the CLI, call `upload_instructions` over MCP for the exact steps, or use `api` with `versions.create` or `variants.create` before uploading. File bytes never pass through MCP.

After an upload, wait for processing with `wait_for_video_ready`, calling it again while the video is still `processing`. From the shell, run `kinema events tail --types video.ready,video.failed --video <videoId> --count 1 --json`. On `failed`, read the video's file error before uploading again.

Set `workflowStatus` to `review` when the new version is ready for another look. Record the Kinema video id, version number and variant label next to the final path in `progress/status.md`.

## Answer and resolve notes

Reply on the thread once the change is in a published version, and say which version fixes it: `kinema comment <videoId> --reply-to <commentId> "Fixed in v4: logo 20% larger" --json`. Over MCP, use `api` op `comments.create` with `parentId`.

Resolve the top-level note, not a reply, and only when the published version addresses it: `kinema resolve <commentId> --json`, or `comments.update` with `resolved: true`. Leave notes that need the reviewer's judgement open and say what changed. Use `comments.bulk` to resolve many notes at once.

To leave your own note on a stretch with a drawing, pass `--at` and `--to` with `--annotation` JSON, for example `{"v":1,"shapes":[{"type":"rect","color":"red","width":0.004,"x":0.1,"y":0.6,"w":0.3,"h":0.2}]}`.

## Find footage

`find` and `kinema find` match titles, folders, note text and spoken words. To find a shot by what it shows, call `api` op `search.query` with `types` set to `frames,shots` and a description of the picture, such as "night shots of the carousel". Each hit has a `videoId` and the time range to look at. Pull frames to confirm a hit before using it.

To cut from footage held only in Kinema, ask for a clip of the original range with `api` op `clips.create` and `source: "original"`, then run the returned `ffmpeg` command into `progress/`. It reads only the needed range of a large original. Keep the Kinema video id and the range with the select.

## Safety

- Send an `Idempotency-Key` with each write over the API so a retry never posts twice. The CLI does this itself.
- On `412 precondition_failed`, someone changed the note or video since you read it. Read it again before retrying.
- Use `--dry-run` or `dryRun=true` before deleting anything, and delete only when the user asks.
