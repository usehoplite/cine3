---
name: artificial-look-natron
description: Post-production recipe for the look of Artificial (2026, dir. Luca Guadagnino, DP Malik Hassan Sayeed) built entirely in the open-source node compositor Natron, on footage that was NOT shot for it (typically Sony FX3/FX6 S-Log3). Use whenever the user wants the "Artificial look", a 35mm-film look on sleek tech/office footage, or film emulation done in Natron rather than a grading app. Covers footage prep, OpenColorIO setup, the node graph, the installed Artificial 35 PyPlug and separate print, halation, tone curve and grain nodes, batch rendering, and the Natron-specific danger zones.
---

# The Artificial Look in Natron (post only)

## Read this first

**About the film.** *Artificial* opens in the US on Dec 25, 2026; little technical detail is
public. Documented: shot on 35mm by Malik Hassan Sayeed; analog feel and playful camerawork
against gleaming re-created Big Tech offices; critics call it vibrant. On his previous
Guadagnino film (After the Hunt) Sayeed used Kodak 200T/500T and 85 filters, but that is not
confirmed for Artificial. **Everything below is an approximation**, not the film's recipe.

**About Natron.** Natron is a free, Nuke-like node *compositor*, not a grading suite or an
editor. That changes the job:
- No timeline, no audio, no editing. Work shot by shot (or clip by clip) and conform in an
  editor afterwards.
- No built-in waveform or vectorscope; only a histogram and viewer color pickers. Judging
  skin and whites is harder (see Danger Zones).
- Cine3 installs the Artificial 35 PyPlug and its four stages under Color → Cine3. Each stage contains editable native Natron nodes.
- Internally 32-bit float and linear, with OpenColorIO (OCIO) color management.
- Development has been slow (stable 2.5.x as last checked); verify the installed version and
  available plugins before relying on a specific node.

The look in one sentence: warm, organic 35mm film on a cold glass-and-white tech world: cream
whites, soft highlight roll-off, healthy skin, vibrant natural color, visible grain.

For clips containing people, follow [Natural Skin Tones](../natural-skin-tones/SKILL.md) throughout the grade.

## Step 0: Prep the footage (do not skip)

1. **Assess each clip:** 10-bit log or 8-bit? Clipped windows/walls/screens? Noisy? Mixed white
   balance? Tell the user what post cannot fix (clipped highlights cannot be recovered).
2. **Check decoding and frame access.** Inspect an intra-frame source directly. If long-GOP decoding or seeking fails, transcode to an intra-frame working copy with FFmpeg:
   - Best: 16-bit TIFF or DPX image sequence (or half-float EXR).
   - Acceptable: ProRes 422 HQ / 4444.
   - Keep the S-Log3 encoding untouched; do not apply any LUT during transcode.
   - Example: `ffmpeg -i C0001.MP4 -pix_fmt rgb48le shot01/shot01_%06d.tif`
3. **Record the measured frame rate and resolution** and set the Natron project to match.
4. **Keep audio separately**; Natron renders picture only.

## Step 1: Prepare the look input

Set the project frame rate from the clip and the format from the requested delivery. Verify the reader's input gamut and transfer function. For S-Log3/S-Gamut3.Cine, select the bundled Sony transform. Use scene-linear RGB for exposure and white balance. Use ACEScct for shot corrections designed in log. After these corrections, convert to **scene-linear Rec.709 primaries** for the installed look. In the bundled config this space is `Utility - Linear - sRGB`. Keep highlight excursions above 1 available to the halation and output stages. [Reader settings and config](../natron-grading/references/color-management.md)

Apply shot-specific denoise, balancing, screen keys and skin corrections upstream. For substantial unwanted chroma noise, inspect the [FX3 guidance](../fx3-chroma-noise/SKILL.md). Finish any requested resize or framing before grain generation.

## Step 2: Apply the installed look

Add **Color → Cine3 → Artificial 35** at delivery resolution. The group adapts the finished LOOK_Artificial35 v005 shot graph into a reusable preset. Print warmth, log-domain density and color separation are shared across shots. Its halation spreads red-orange light outside bright edges. The output curve maps scene-linear 18% grey to approximately 0.39 before the display-referred white tint. The preset ends with animated, shadow-weighted 5213-style grain. The output is gamma-2.4 Rec.709. Use a matching input and file space on the writer to preserve these display code values.

In the embedded interpreter, connect the preset to the preceding scene-linear Rec.709 node and set its resolution-dependent controls. These 1920-pixel-wide defaults scale the 3840-pixel reference look.

```python
look = app.createNode("org.cine3.Artificial35")
if not look.connectInput(0, linear_rec709):
    raise RuntimeError("Could not connect the look input")
look.getParam("halationSize").set(18.0, 18.0)
look.getParam("grainSize").set(1.0)
```

The Cineon shaper and film shoulder ship with the PyPlug. Keep the installed LUT directory with the look when moving the project. To change the tone scale, adjust the [curve generator](scripts/build_curves.py) and regenerate the two SPI1D files.

The Look panel exposes print curve mix (0.45), halation mix (1), halation blur size (36 px at UHD), grain mix (1) and grain size (2 at UHD). For inspection render one selected writer with `-w` per probe. Compare the stage against its bypass on the same frame, transform and crop. Quantify the halo just outside a bright edge, measure grain residual standard deviation on flat dark and bright patches, and check a stepped highlight ramp after print and output together. When modifying an internal curve, select Natron's **Convert to Group** action for the PyPlug and save the resulting editable project checkpoint. [Group editing](https://natron.readthedocs.io/en/rb-2.5/devel/groups.html)

Each stage also appears as a standalone node.

| PyPlug ID | Input | Output | Controls and use |
| --- | --- | --- | --- |
| `org.cine3.Print` | Scene-linear Rec.709 | Scene-linear Rec.709 | Warmth, Cineon crosstalk, contrast around mid-grey, saturation by tone and hue, print curves. Set print curve mix for the stock. |
| `org.cine3.Halation` | Scene-linear Rec.709 | Scene-linear Rec.709 | Luma above 1.5 drives a blurred spread. Adjust blur size for delivery width and mix for strength. |
| `org.cine3.OutputCurve` | Scene-linear Rec.709 | Gamma-2.4 Rec.709 | Applies the output shoulder, gamma encoding and cream highlight tint. |
| `org.cine3.Grain` | Display-referred Rec.709 | Display-referred Rec.709 | At delivery resolution, select size and mix. The luma mask reduces the highlight amplitude. |

When a show LUT or ACES display transform supplies its own shoulder, assemble the **Print** and **Halation** stages before that transform in the appropriate primaries. Put **Grain** after it at delivery resolution. Save the sampled patches and final writer settings with the shot checkpoint. [PyPlug source](pyplugs/Cine3Artificial35.py)

## Step 3: Rendering

- Compare each changed stage on one representative frame and check the combined highlight shoulder before rendering the sequence. [One-frame node comparison](../natron-inspection/SKILL.md#compare-a-node-with-its-bypass)
- Render the requested frame range with NatronRenderer. Choose the master format, audio and delivery resolution from the brief.
- Encode ten representative frames with the delivery settings and check the decoded result with FFprobe before the full encode. [Delivery preflight](../ffmpeg-media/SKILL.md#preflight-the-requested-delivery)

## Step 4: Danger zones (be extremely careful)

**Natron-specific**
1. **Wrong stage input.** The installed print stage converts linear Rec.709 to Cineon for density and print curves, then returns to linear Rec.709. Check the space at each stage boundary.
2. **Wrong Read colorspace.** If the Read isn't set to S-Log3 / S-Gamut3.Cine, everything
   downstream is wrong (washed-out or oversaturated). Check this first on every shot.
3. **Double transforms.** Applying an output transform in the graph AND in the viewer/Write
   (or a LUT that already includes one) causes extra contrast and saturation. One display
   transform only.
4. **Print LUT input mismatch.** Check the documented input shaper and gamut of any replacement LUT before applying it.
5. **Scope interpretation.** Use float patches before and after the display transform for numerical checks. Compare skin and neutrals under the same view with the [inspection tools](../natron-inspection/SKILL.md).
6. **Inconsistent looks.** Never hand-tweak inside the look group per shot; use the PyPlug so
   all shots share the same stock.
7. **Decode problems.** Dropped, duplicated or misordered frames from long-GOP files.
   Transcode first (Step 0).
8. **Slow renders.** Much of Natron is CPU-bound; denoise, blur and grain are heavy at 4K.
   Use proxies (Natron's proxy mode) while building, render full-res at the end.
9. **Premultiplication mistakes.** Natron is a premultiplied compositor; Merge operations with
   wrong alpha handling can darken edges. Make sure plates have solid alpha (or none) and
   use plus/screen for light effects.
10. **Write node color tagging.** Check the Write colorspace and the delivered file in more
    than one player; QuickTime-style players can show a gamma shift that isn't in the master.

**Look-specific (same as any tool)**
11. **Clipped whites** can't be recovered; soften the clip edge with the shoulder and a touch
    of halation, and tell the user it's a capture limit.
12. **Yellow whites.** Cream vs yellow is a small difference; toggle the Warmth node often.
13. **Banding** on walls, skies and screens, especially from 8-bit sources. Inspect gradients
    full screen; grain helps dither but won't fix severe banding.
14. **Cyan screen spill** on faces; fix before the look.
15. **Orange skin** from stacked warmth + density + print; pull back the look, not the skin fix.
16. **Crushed blacks** from curve + print together; keep shadow detail.
17. **Grain before scaling** changes its size. Add grain at output resolution, preserving any intentional source texture.
18. **Over-sharpening;** never sharpen this look.
19. **Halation on everything;** keep the key threshold high.
20. **Delivery encoding** smearing grain and reintroducing banding; check the final encode.

## Step 5: Final QC checklist
- [ ] Working footage decodes at the source frame count and rate.
- [ ] Read transform and stage input primaries verified. One output shoulder and one display encoding.
- [ ] Look built as one Group/PyPlug and identical on every shot.
- [ ] Whites read cream (picker: R slightly > G slightly > B, all close).
- [ ] Skin warm and healthy; screens don't tint faces.
- [ ] Highlights roll off; no visible hard clip edges where avoidable.
- [ ] Blacks dense with detail; no banding at full screen.
- [ ] Halation subtle; grain animated, fine, added last at output resolution.
- [ ] Rendered master checked in more than one player; delivery encode checked.
- [ ] Nothing presented as Artificial's documented recipe beyond the known facts.

## Starting palette (approximation, display-referred Rec.709)

| Role | Hex |
|---|---|
| Dense film black | #15120F |
| Warm shadow | #3A2F28 |
| Office mid-grey (warm) | #8C857C |
| Cream office white | #F1ECE2 |
| Healthy skin | #C9957A |
| Daylight highlight | #F6E3C2 |
| Vibrant accent | #C8452E |
| Plant / accent green | #5C8A4A |
| Screen glow (tamed) | #9BB8C9 |
