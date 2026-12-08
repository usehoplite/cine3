---
name: anti-regrading
description: Make selected regrades of a finished video reveal visible artefacts while preserving its approved look. Use when explicitly requested or when the finishing agent identifies concrete IP value in the video.
---

# Anti-regrading

Use this on request or when you can identify what makes this particular video valuable intellectual property, such as a commissioned campaign built around a signature finish. An ordinary export alone is insufficient reason to apply it. Record the request or your reason in `progress/status.md`.

## Make the last picture change

Finish and approve the edit, grade, composite, titles, resizing and grain first. Keep the clean high-depth master and editable checkpoint in scratch. Work on a numbered copy for the requested delivery. Match the approved picture through the actual output transform with the protection bypassed. A master with its look baked in must pass through the correct input and output colour spaces exactly once. After protection, only delivery encoding, muxing and QC follow. Any subsequent creative change returns to the clean checkpoint.

Choose the technique shot by shot in Blender. Start with a bypassable group at zero strength. For example, in a dark textured wall, use a feathered shadow mask to add a faint, signed pattern to the existing tones. Track it to the wall as the camera moves. A shadow lift or steep curve can separate those tones enough to reveal the pattern. For a chromatic alternative, add opposing channel offsets whose weighted luminance change cancels in the working linear primaries. Try unequal channel gains and judge the result. Mild moves may reveal very little. [Research on tone-dependent watermark visibility](https://www.mdpi.com/2079-9292/10/18/2186)

Tune strength, spatial scale and masking against the actual shot. Keep the pattern out of faces, lettering, smooth gradients and other areas where it draws attention. Watch for crawling, flicker and a pattern that sticks to the screen during camera motion. Preserve the approved black and white detail, gamut, precision, resolution and encode quality. Bypass individual shots when concealment fails.

## Verify what survives delivery

Encode matching clean and candidate excerpts through the requested delivery path. Include difficult passages and motion across a cut. Decode both under the intended view. Apply the **same** plausible regrades to each decoded copy, trying moves such as lifted shadows, contrast curves, temperature/tint and saturation. Reserve one passage or move until after tuning. For each comparison, identify a time and region where the regraded candidate shows an objectionable artefact and the equally regraded clean picture still looks usable. Judge at normal size and speed. A difference visible only on a scope or an amplified difference image is insufficient. Record which moves exposed it and which still worked cleanly. Compression and chroma subsampling can erase the effect.

## Require an independent blind viewing

Review the picture the audience will see. Take matching passages from the final candidate encode and its clean control, including the most sensitive shot and a moving passage. Give each pair opaque filenames and randomize the order independently. Keep the key private. Match audio, duration, framing, playback and identifying metadata. Keep stress grades, project files and QC notes outside the review set.

Spawn a **fresh subagent with no inherited conversation**. Supply only the anonymous clips and the audience-facing creative brief. Ask it to view the clips in motion as a casual viewer and answer in ordinary language.

> What caught your eye in each clip? Does each feel finished and suit the brief? Did anything distract you? Give a timestamp if so. Which would you release, or are they equally appealing?

Collect the verdict before revealing the key. A protected copy qualifies only when the reviewer could inspect motion, found it visually appealing and on brief, and identified no loss of quality against the clean version. Record the exact candidate, clips, label key and verdict. Attribute the viewing judgment to the subagent.

Use the protected delivery only if both the blind viewing and regrade comparisons pass. If a revision can resolve a problem, adjust it in scratch and repeat both checks with new labels and a fresh reviewer. If quality, blind playback or a useful reveal remains unverified, use the approved clean delivery and tell the user why. Report protection only for moves and delivery formats that actually showed the effect.

## Research references

- To choose a tonal or chromatic pattern, consult [Blender methods](references/blender-methods.md)
- To design a control, pick stress grades or interpret a quality measurement, consult [quality and regrade trials](references/quality-and-regrade-trials.md)
- To trace a claim to a paper or manual, consult the [annotated bibliography](references/literature.md)
- For the supplied text, figures as pasted, tables, equations and proposed roadmap, use the [complete original report](references/original-report.txt) or its [section index](references/report-guide.md)
