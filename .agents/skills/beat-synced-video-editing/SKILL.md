---
name: beat-synced-video-editing
description: Time shot changes and in-shot effects to music in an existing or new video edit. Use when asked to cut to the beat, sync to a strum or snare, or fix cuts and raw-to-graded reveals that feel early or late.
---

# Beat-synced video editing

Start with the chosen recording and the editable cut. From `cinescratch/`, read `progress/status.md` and open the numbered timeline checkpoint. Use the music supervision workflow if the brief still calls for choosing a track or building the mix. [Music supervision](../music-supervision/SKILL.md)

## Find the edit the user heard

1. Identify the exact export or timeline the user reviewed. At each reported playback time, inspect the edit list and nearby frames to find the shot change, raw-to-graded switch, wipe stage, or other visible event they reacted to. A rounded timestamp can land inside a shot. Record the actual frame of the event.
2. Mark any cue that already feels right as a reference. Listen through it and identify the instrument attack and its place in the bar. Use that reference to understand what the user hears as on time.
3. Check whether all compared events share a playback offset, whether the offset grows over time, or whether individual edits land on the wrong cue. Check the audio trim, track placement, and decoded timestamps before changing a soundtrack that appears to drift. Fix individual cue choices locally when the soundtrack is already in sync.

## Map the soundtrack

1. Use the exact audio version in the edit. Analyse the decoded audio around the reported sections and at a few points across the timeline. Use the installed librosa beat tracker to estimate BPM and find candidate beats. Count bars by ear to confirm the downbeat and subdivision. A stable beat lasts `60 / BPM` seconds. Confirm the grid across several phrases and use local anchors where the tempo or feel shifts. [Beat tracking from the activated shell](../music-supervision/SKILL.md#audition-and-edit)
2. Mark audible guitar or other accompaniment attacks, snare or clap hits, and downbeats separately. Listen in context at normal speed, then loop the section or step through the waveform to locate attack onsets. A filtered waveform or locally separated stem can help identify a buried instrument. Use the original mix for playback and the final timing judgement.
3. For unretimed audio, convert measured cues to timeline time using `source cue time - source audio in-point + timeline audio start`, with both source values on the same decoded time axis. Use the timeline's exact frame rate and round each cue independently to the nearest valid frame. For a variable-frame-rate timeline, use actual presentation timestamps. Mark the target frame and its cue in the timeline. In Blender's Video Sequencer, add the mapped frame offset to the frame at which the reference movie starts. If the reference starts at frame 1, its opening cue at zero seconds belongs on frame 1.

## Cut to the cue that serves the edit

- Pick the musical event for each kind of visual change. A strong strum or phrase start can introduce a shot, while a snare or distinct strum can land its grade reveal. Use a reliable grid to locate likely hits and the audible attack to choose the actual frame.
- For a mid-shot grade reveal, keep the same take and let source time run continuously across the raw-to-graded boundary. Apply a hard switch when requested. For a staged wipe, maintain the requested direction and give each visible grading stage a distinct cue.
- If an event feels a beat or two late, audition the earlier matching strum or snare within the phrase. If it feels early, audition the next matching accent. Preserve exact-frame anchors the user liked. Check the surrounding cuts at speed, since moving one boundary changes the rhythm of both adjoining shots.
- Let longer phrases and readable action set the pacing. Where the music builds or the percussion picks up, shorten holds with distinct visible accents, then place the ending or fade within the requested window on a musical resolution.

## Make the revision and review the export

1. Record the source clip and source in/out, timeline in/out, grade reveal frame, and intended music cue for each changed event. Preserve approved clips, timing, soundtrack, and export settings wherever the request allows. Keep timing adjustments within the affected section and verify adjacent shot continuity. Use existing source handles for trims and save a new numbered checkpoint in `progress/`.
2. Inspect the render just before, on, and after each changed frame. Compare the rendered edit time with the chosen audible onset. Check for gaps, duplicate or skipped source frames at a continuous reveal, and unexpected audio offsets. Compare an early and late anchor to catch drift. If audio or untouched sections are claimed to be bit-for-bit identical, verify the relevant stream or packet data.
3. Listen to the final rendered section through the preceding and following bars at normal speed. Confirm that the intended instrument carries the cut and that the pacing still reads across the phrase. Record the checkpoint, changed playback times and any timing or playback check you could not perform in `progress/status.md`. Use the video delivery workflow if the user requests a master or an upload copy. [Video delivery](../video-delivery/SKILL.md)
