---
name: video-delivery
description: Prepare and verify graded video for a client, streaming service or social upload. Use for Rec.709 and HDR masters, NCLC/NCLX and range problems, cross-display playback differences and platform transcode checks.
---

# Video delivery

Start with the destination and the approved frame. A phone and a grading monitor can show the same file differently. Establish what is in the master, what survived encoding and what the player sent to the screen before changing a grade. [Judging exports, trims and revisions](../colour/references/grading-judgement.md#following-the-picture-into-delivery)

1. **Choose the deliverable.** Get the client's spec or the intended upload route. Record raster, frame rate, framing, colour target, codec, bit depth and audio layout. For an unspecified SDR web copy, a practical starting point is a progressive H.264 MP4, 4:2:0 video range, Rec.709 and AAC-LC if there is sound. Retain the approved high-depth master in scratch. [Platform and display guide](references/destinations-and-displays.md)
2. **Prove the intended signal before rendering the cut.** Use half-resolution samples from the representative beats to settle the look. From the approved checkpoint, stream a short full-resolution proof through the final movie encoder. Confirm the source interpretation, Blender display/view, exposure, output colour override and the saved file's encoding. A neutral patch, a saturated colour, near-black detail and a bright textured area help locate different errors. [Signal and encode recipes](references/signal-and-encode.md)
3. **Check the exported file.** From the activated `cinescratch/` shell, use the inspector to compare the container with the encoded signal. Use MediaInfo for a second reading, including chroma, audio and available HDR metadata.

   ```sh
   python .cine3/delivery_inspect.py progress/upload.mp4 --expect rec709 > progress/upload-signal.json
   mediainfo --Output=JSON progress/upload.mp4 > progress/upload-mediainfo.json
   ```

   Omit `--expect` for an inventory. The three expectations are `rec709`, `pq` and `hlg`. They check limited-range Y′CbCr signalling in MOV/MP4 with AVC or HEVC. The range reported by the elementary decoder may come from a codec default. Use `--stream INDEX` for a particular FFprobe video stream. Exit 0 means the inventory completed or the selected signal check passed. Exit 1 means an expectation failed or evidence was unavailable. Exit 2 means the command or input could not be processed. The report samples the opening bitstream. Inspect later cuts or metadata changes separately. ProRes, AV1 and other formats can still be inventoried.
4. **Check the picture and sound.** Decode the same frames as the approved master. Inspect patch values, shadow and highlight separation, graphic edges and cadence. Play a passage containing a sync event. For a reported screen mismatch, play the same local clip on the reference path and the affected path. For an authorised platform upload, repeat that comparison once the service has processed the requested rendition. [Verify a review still or save headless scopes](references/signal-and-encode.md#review-stills-and-headless-scopes)
5. **Record what was verified.** In `progress/status.md`, identify the checkpoint, output view, first frame and rate, target signal, report paths, compared frames or patches and the player/display mode. Record any limits, such as “HDR metadata inspected, HDR screen unavailable” or “local upload file verified, platform playback pending”. Publish the verified deliverable to the next available numbered final path using the project workflow.
