# Quality and regrade trials

Use a short passage to answer two questions. Does the audience see the approved picture in the release encode? Which plausible grading moves expose an objectionable pattern that an editor would have to fix? Sections 6.3–10 of the report propose the ranges and metrics below. Its evaluation checklist records no completed trials. [Original report](original-report.txt#L571)

## Prepare four views of the same passage

| View | Picture | Question |
| --- | --- | --- |
| A | Approved clean comp, encoded and decoded through the intended delivery path | What detail, grain and compression artefacts are already present? |
| B | Candidate comp through the same path | Does normal playback preserve the look of A? |
| C | One grading move applied to A | Can this shot carry the move cleanly? |
| D | Exactly the same move applied to B | Where does the embedded pattern now draw attention? |

Match frame numbers, image size, decoder, signal interpretation and display view. A brightened shadow revealing an identical block edge in C and D says something about the codec. A pattern that appears on the moving wall in D while C retains a usable wall texture supports a finding for that particular move. Keep A and B at their original grade for the blind reviewer.

## Select grading moves

| Family | Trials proposed in the report |
| --- | --- |
| Exposure and contrast | Shift exposure in both directions, from 0.1 to 2 stops. Try mild and steep contrast changes. |
| White balance and tint | Move temperature by 250–2,000 K either side of the reference. Try small and strong green–magenta shifts. Record the starting white point. |
| Individual channels | Try single-channel gains of 0.8–1.2, a selective channel curve and an RGB S-curve. |
| Tone and colour wheels | Try gamma exponents of 0.5–1.5, then adjust a shadow, midtone or highlight wheel on its own. Record the control or curve used so C and D match. |
| Saturation and looks | Try saturation multipliers of 0.5–2.0 or a creative LUT relevant to the picture. Use the LUT's expected input and output spaces. |

Choose moves someone might actually use on this material. Withhold one move or passage while tuning strength. Keep the held-out result even when the regrade remains clean. If the stronger adjustment already ruins C, it cannot establish a useful deterrent for that shot.

## Measure baseline quality

| Measure on A and B | Report's proposed research target |
| --- | --- |
| PSNR | At least 50 dB |
| SSIM | At least 0.995 |
| Mean CIEDE2000 | At most 0.5 |
| 95th-percentile CIEDE2000 | At most 1.0 |
| HDR-VDP | Low predicted visibility under the specified viewing conditions |

When quoting a metric, record its signal space, sample range and region. For CIEDE2000, convert both images into Lab with the same reference white. Inspect a face, lettering, smooth sky or defocused background separately when a whole-frame average could hide a local defect. Watch a dark moving surface, blurred edge or cut at normal speed for crawling or flicker. These proposed numbers guide investigation. Judging visual appeal requires playback.

The report's amplification ratio is the distance between C and D divided by the distance between A and B plus a small positive constant. Record both distances if using it. A baseline near zero can produce a large ratio even when D looks clean.

## Decide on the delivery

A lossless proof can isolate the effect of the compositor. Recheck the decoded release candidate, particularly after 4:2:0 subsampling or platform recompression. Record the codec, bit depth, chroma sampling and which rendition was actually viewed. A result on a high-depth master applies only to that master until the delivery trial confirms it.

For each claimed reveal, log the move, timecode, region and what an ordinary viewer can see in C and D. For baseline appeal, give only anonymous A/B footage and the creative brief to a fresh subagent and record its verdict before unblinding. If either the review or the release-format reveal fails, keep the approved clean delivery. [Blind viewing and release decision](../SKILL.md#require-an-independent-blind-viewing)
