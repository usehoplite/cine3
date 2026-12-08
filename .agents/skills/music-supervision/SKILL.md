---
name: music-supervision
description: Find music on YouTube or in a supplied library, extract audio, select a cue against picture and edit and mix dialogue, effects and music to picture in ossia score.
---

# Spot the cue

Watch the rough cut with production audio, or read the storyboard before filming. Mark the cue entrance, exit, dramatic turn and any words or sound effects that need space. For a shoot with playback, identify the exact recording, start offset and bar for the action, then retain that reference for post. Write a one-line search brief, for example “sparse instrumental pulse under the interview, opens up after the last word, clean stop on the door closing.” [RouteNote’s short-film spotting guide](https://licensing.routenote.com/blog/how-to-plan-music-cues-for-a-short-film-before-editing/)

## Find and extract

From the activated scratch shell, search titles without downloading media. Substitute the brief, then inspect the artist, source and reuse terms of promising tracks. For release, keep the recording and composition permissions, intended uses and required attribution with the cue sheet. When the creator supplies a licensed WAV, use that master.

```sh
cine3-post -m yt_dlp --ignore-config --flat-playlist --print "%(id)s | %(title)s | %(channel)s | %(duration_string)s" "ytsearch8:sparse instrumental pulse creative commons"
```

Use an authorized download URL for the chosen recording. Replace VIDEO_ID below. Retain the native audio stream and its metadata, then decode a separate edit copy. Use the actual downloaded extension in the second command. [yt-dlp](https://github.com/yt-dlp/yt-dlp) · [JavaScript runtime setup](https://github.com/yt-dlp/yt-dlp/wiki/EJS)

```sh
cine3-post -m yt_dlp --ignore-config --js-runtimes node --no-playlist --no-overwrites -f bestaudio --write-info-json -P progress/music -o "%(id)s.%(ext)s" -- "https://www.youtube.com/watch?v=VIDEO_ID"
ffmpeg -n -i progress/music/VIDEO_ID.webm -map 0:a:0 -ar 48000 -c:a pcm_s24le progress/music/VIDEO_ID.wav
```

## Audition and edit

Choose two or three plausible excerpts. Use librosa to locate candidate beats in a passage, then listen for the phrase change or accent that can carry the action. This example reports seconds from the start of the file for the passage beginning at 15 seconds. A rubato cue may work without a regular grid. [Motif’s agent editing writeup](https://github.com/XinCoLab/motif#readme) · [librosa beat tracker](https://librosa.org/doc/latest/generated/librosa.beat.beat_track.html)

```sh
cine3-post -c "import librosa, sys; y, sr = librosa.load(sys.argv[1], offset=15, duration=30); bpm, beats = librosa.beat.beat_track(y=y, sr=sr, units='time'); print('estimated bpm', bpm, 'source seconds', (beats+15).round(3))" progress/music/VIDEO_ID.wav
```

In ossia score, place alternatives in separate sound-file processes at the same picture cue. Solo each music option in turn with dialogue and effects active and match perceived levels. Compare the first line, the dramatic turn and the exit against a pass with music muted. Pick the excerpt whose phrasing supports the turn and leaves speech intelligible. Save the source offset, trims, fades and volume automation in the editable checkpoint. Review the mixed passage through its tail. [Frame.io post-production workflow](https://workflow.frame.io/guide?ch=conform)

## Edit sound to picture on macOS

Launch the installed workstation with `open -a "ossia score"`. Place the reference movie and its dialogue guide at the same timeline origin. Keep dialogue, music and effects in separate sound-file processes. Use fixed-duration intervals to hold a cue to its picture mark. Align the phrase change to the reveal, overlap the handles of adjacent cues and draw gain curves for the crossfade and the dialogue dip. Play across the edit with all elements audible and check sync again at the last marked action. Save the editable score and its media references under `progress/`. [Audio editing and automation](https://ossia.io/score-docs/quick-start/working-with-audio.html) · [Video on the timeline](https://ossia.io/score-docs/examples/video/video-basics.html)

For programmatic editing, use the running editor’s JavaScript `Score` API. Inspect the current document, create intervals and sound-file processes, and audition the cue using transport controls. An external agent can send editor scripts through score’s WebSocket remote when enabled. Keep the editable score with the mix and print requested stems from the same timeline origin. [Document and process API](https://ossia.io/score-docs/in-depth/scripting-api/score.html) · [Remote control](https://ossia.io/score-docs/in-depth/remote.html)

Record title, artist, source URL, license evidence, credit line, source in/out, timeline in/out and the reason for the choice in the project cue sheet under progress/. Note any outstanding clearance before delivery.
