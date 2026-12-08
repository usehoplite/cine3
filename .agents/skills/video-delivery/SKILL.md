---
name: video-delivery
description: Prepare and verify graded video for a client, streaming service or social upload. Use for Rec.709 and HDR masters, NCLC/NCLX and range problems, cross-display playback differences and platform transcode checks.
---

# Video delivery

Start with the destination and the approved frame. A phone and a grading monitor can show the same file differently. Establish what is in the master, what survived encoding and what the player sent to the screen before changing a grade. [Judging exports, trims and revisions](../colour/references/grading-judgement.md#following-the-picture-into-delivery)

For a named destination, use its export skill to select the upload or exhibition profile. Encode each requested derivative directly from the approved master. Preserve grain, gradients, motion and titles through the first encode. A social platform can still transcode any accepted upload.

Embed selectable closed captions by default. Conform existing captions to the final cut or author them from the final mix. Review the words and timing, identify speakers when unclear, and caption meaningful music and sound effects. Tag the caption language. Use a sidecar, platform caption upload or burned-in text when the user or destination requires it. For a silent cut with nothing to caption, omit the track.

When a file-size ceiling is the binding constraint, estimate the average video budget in bits per second as `8 × size_limit_bytes × 0.97 / duration_seconds − total_audio_bits_per_second`. The 3% reserve is a starting allowance for mux overhead. Use two-pass VBR where an average size matters, constrain peaks separately when the route specifies a maximum rate, and measure the actual finished file. For a quality-based encode, compare a demanding passage at two quality settings and keep the smallest encode that preserves the master at the intended viewing size.

1. **Choose the deliverable.** Get the client's spec or the intended upload route. Record raster, frame rate, framing, colour target, codec, bit depth and audio layout. For an unspecified SDR web copy, a practical starting point is a progressive H.264 MP4, 4:2:0 video range, Rec.709 and AAC-LC if there is sound. Retain the approved high-depth master in scratch. [Platform and display guide](references/destinations-and-displays.md)
2. **Prove the intended signal before rendering the cut.** Use half-resolution samples from the representative beats to settle the look. From the approved checkpoint, stream a short full-resolution proof through the final movie encoder. Confirm the source interpretation, Blender display/view, exposure, output colour override and the saved file's encoding. A neutral patch, a saturated colour, near-black detail and a bright textured area help locate different errors. [Signal and encode recipes](references/signal-and-encode.md)
3. **Check the exported file.** From the activated `cinescratch/` shell, use the inspector to compare the container with the encoded signal. Use MediaInfo for a second reading, including chroma, audio and available HDR metadata.

   ```sh
   python .cine3/delivery_inspect.py progress/upload.mp4 --expect rec709 > progress/upload-signal.json
   mediainfo --Output=JSON progress/upload.mp4 > progress/upload-mediainfo.json
   ```

   Omit `--expect` for an inventory. The three expectations are `rec709`, `pq` and `hlg`. They check limited-range Y′CbCr signalling in MOV/MP4 with AVC or HEVC. The range reported by the elementary decoder may come from a codec default. Use `--stream INDEX` for a particular FFprobe video stream. Exit 0 means the inventory completed or the selected signal check passed. Exit 1 means an expectation failed or evidence was unavailable. Exit 2 means the command or input could not be processed. The report samples the opening bitstream. Inspect later cuts or metadata changes separately. ProRes, AV1 and other formats can still be inventoried.
4. **Check the picture and sound.** Decode the same frames as the approved master. Inspect patch values, shadow and highlight separation, graphic edges and cadence. Play a passage containing a sync event. Toggle captions on and off in the final file or target player and check cue timing across an edit. Record any alternate caption handoff and its reason in `progress/status.md`. For a reported screen mismatch, play the same local clip on the reference path and the affected path. For an authorised platform upload, repeat that comparison once the service has processed the requested rendition. [Verify a review still or save headless scopes](references/signal-and-encode.md#review-stills-and-headless-scopes)
5. **Record what was verified.** In `progress/status.md`, identify the checkpoint, output view, first frame and rate, target signal, report paths, compared frames or patches and the player/display mode. Record any limits, such as “HDR metadata inspected, HDR screen unavailable” or “local upload file verified, platform playback pending”. Publish the verified deliverable to the next available numbered final path using the project workflow.
