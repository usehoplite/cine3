---
name: music-supervision
description: Find music on YouTube or in a supplied library, extract audio, select a cue against picture and cut an editable soundtrack in Blender or Kdenlive.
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

In Blender’s sequencer or Kdenlive, put alternatives on separate audio tracks at the same picture cue. Solo each music option in turn with dialogue and effects active and match perceived levels. Compare the first line, the dramatic turn and the exit against a pass with music muted. Pick the excerpt whose phrasing supports the turn and leaves speech intelligible. Save the source offset, trims, fades and volume automation in the editable checkpoint. Review the mixed passage through its tail. [Frame.io post-production workflow](https://workflow.frame.io/guide?ch=conform)

## Build the mix

On Linux, launch `qtractor` from the activated scratch shell with a running JACK-compatible audio service. Create a 48 kHz session in `progress/music/`. Import the cut-aligned dialogue guide, effects and chosen music on separate tracks. Mark the cue entrance, reveal and exit. Split or crossfade at phrase boundaries, automate music gain through dialogue and route music to its own bus. Save the editable .qtr session alongside its media. [Qtractor features and manual](https://qtractor.org/)

On macOS, launch `audacity` from the activated scratch shell. Import the guide and cues into separate tracks, align the cue to the marked offset, shape transitions with clip fades and volume envelopes, and save the multitrack project under `progress/music/`. On Windows the initialized Kdenlive audio mixer supports track effects, gain and timeline playback against picture. [Audacity](https://www.audacityteam.org/) · [Kdenlive audio mixer](https://docs.kdenlive.org/en/user_interface/menu/view_menu/audio_mixer.html)

Export a 48 kHz PCM music stem from the picture start, including leading silence and the agreed tail. Mute the guide during the stem export. Place the stem at the same timeline origin, restore production audio and play through the first sync point, the dialogue and the ending.

Record title, artist, source URL, license evidence, credit line, source in/out, timeline in/out and the reason for the choice in the project cue sheet under progress/. Note any outstanding clearance before delivery.
