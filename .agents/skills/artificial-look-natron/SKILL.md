---
name: artificial-look-natron
description: Post-production recipe for the look of Artificial (2026, dir. Luca Guadagnino, DP Malik Hassan Sayeed) built entirely in the open-source node compositor Natron, on footage that was NOT shot for it (typically Sony FX3/FX6 S-Log3). Use whenever the user wants the "Artificial look", a 35mm-film look on sleek tech/office footage, or film emulation done in Natron rather than a grading app. Covers footage prep, OpenColorIO setup, the node graph, how to build film emulation, halation and grain from Natron's own nodes, batch rendering, and the Natron-specific danger zones.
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
- No "film look" plugin. Film emulation is built from Grade, ColorLookup (curves),
  ColorCorrect, HueCorrect, Saturation, OCIO nodes, LUT files and a custom halation branch.
- Internally 32-bit float and linear, with OpenColorIO (OCIO) color management.
- Development has been slow (stable 2.5.x as last checked); verify the installed version and
  available plugins before relying on a specific node.

The look in one sentence: warm, organic 35mm film on a cold glass-and-white tech world: cream
whites, soft highlight roll-off, healthy skin, vibrant natural color, visible grain.

For clips containing people, follow [Natural Skin Tones](../natural-skin-tones/SKILL.md) throughout the grade.

## Step 0: Prep the footage (do not skip)

1. **Assess each clip:** 10-bit log or 8-bit? Clipped windows/walls/screens? Noisy? Mixed white
   balance? Tell the user what post cannot fix (clipped highlights cannot be recovered).
2. **Transcode before Natron.** Long-GOP camera files (XAVC S/HS, H.264/H.265 MP4) decode
   slowly and can be unreliable or frame-inaccurate in Natron. Convert each clip with FFmpeg to
   an intra-frame format first:
   - Best: 16-bit TIFF or DPX image sequence (or half-float EXR).
   - Acceptable: ProRes 422 HQ / 4444.
   - Keep the S-Log3 encoding untouched; do not apply any LUT during transcode.
   - Example: `ffmpeg -i C0001.MP4 -pix_fmt rgb48le shot01/shot01_%06d.tif`
3. **Note frame rate** (23.976) and resolution; set the Natron project to match.
4. **Keep audio separately**; Natron renders picture only.

## Step 1: Project and color management

- Project Settings: frame rate 23.976, output format matching the clip (or delivery size).
- **OCIO config: use an ACES config** (Natron ships with OpenColorIO configs; choose the ACES
  one, or point to a newer ACES config file). It should include an input transform for
  **Sony S-Log3 / S-Gamut3.Cine** and output transforms for **Rec.709**.
- Working space: ACEScg (linear). Natron's Read node converts from the file's colorspace into
  the working space; set the Read's colorspace to the S-Log3 / S-Gamut3.Cine input transform.
- **Grading space:** do all curve, contrast and warmth work in a log space (ACEScct), not
  linear. Convert in and out with OCIOColorSpace nodes (graph below).
- Viewer: set the viewer process / display to Rec.709 (sRGB only if you have no Rec.709
  display) and use a calibrated monitor.

## Step 2: The node graph

```
Read (colorspace: Sony S-Log3 S-Gamut3.Cine -> working ACEScg)
  |
DenoiseSharpen         (optional for substantial unwanted noise; sharpen amount = 0)
  |
OCIOColorSpace         ACEScg -> ACEScct          [enter log grading space]
  |
Grade "Balance"        exposure + neutral white per shot
  |
Grade "Match"          match this shot to the scene's hero shot
  |
--- Screen fix ---     Keyer (screens) -> mask -> HueCorrect/Saturation  (tame cyan monitors)
  |
--- Skin fix ---       Keyer/Roto mask -> ColorCorrect   (remove casts only)
  |
=================== GROUP "ArtificialLook" (identical on every shot) ===================
  Grade "Warmth85"         gentle warm shift
  ColorLookup "NegCurve"   soft toe, long shoulder
  ColorCorrect "Density"   mids saturation / contrast
  HueCorrect "Separation"  calm stray hues, keep accents vibrant
  OCIOFileTransform "Print" (optional 2383-style LUT, correct input shaper!) -> mix 0.3-0.6
  OCIOColorSpace           ACEScct -> ACEScg       [back to linear]
  Halation branch          (see below), merged with plus/screen at low mix
  OCIOColorSpace           ACEScg -> Output Rec.709 (display-referred)
=========================================================================================
  |
Transform / Reformat   any reframing or punch-ins
  |
Crop                   1.85:1 (approximation) or Reformat to delivery
  |
Grain branch           added LAST at output resolution (see below)
  |
Write                  16-bit TIFF/DPX sequence or ProRes 422 HQ, Rec.709 tagged
```

Build the look section once as a **Group**, then export it as a **PyPlug** so every shot uses
exactly the same "film stock." Shot-specific fixes stay outside the group.

### Node details

**DenoiseSharpen.** Spatial wavelet denoise. Use low settings and check faces at 200%; too much
makes skin plastic. Set sharpening to zero. Preserve intentional noise and grain. For substantial
unwanted chroma noise, [FX3 Chroma Noise](../fx3-chroma-noise/SKILL.md) offers a camera-native alternative.

**Grade "Balance" / "Match".** In ACEScct, use offset (lift-like) and gain carefully for
exposure and white balance. Use the viewer color picker on a known white or grey (a wall,
shirt or chart) and get R, G, B values close to equal before the look.

**Screen fix.** Pull a Keyer on the screen or LED area (or Roto it), then reduce saturation and
cyan with HueCorrect inside that mask. Do this before the look so screens don't tint the image.

**Skin fix.** Keyer/Roto mask on faces, ColorCorrect to remove green/magenta casts only.
No beautifying.

**Warmth85.** A small warm shift: slightly raise red/lower blue gain in the Grade (in ACEScct,
small offsets of a few hundredths). Target cream, not yellow. Check white RGB with the picker:
red slightly above green, green slightly above blue, all close together.

**NegCurve (ColorLookup).** In ACEScct: lift the very bottom slightly then let shadows sit dense
(soft toe), keep mids natural, and bend the top so highlights compress gently toward white
(long shoulder). Apply the same curve to all channels unless deliberately tinting.

**Density (ColorCorrect).** Increase saturation in midtones moderately (around 1.1-1.25) and
keep highlights' saturation lower so whites stay clean. Vibrant, not neon.

**Separation (HueCorrect).** Reduce stray cyan/green from fluorescents and screens; protect
skin hues; keep wardrobe and prop accents strong.

**Print (OCIOFileTransform, optional).** Many "2383 print" .cube LUTs expect Cineon/log input
of a specific kind. If you feed them ACEScct they look wrong. Either use a LUT built for your
input space, or put the matching conversion before it. Mix 0.3-0.6. If unsure, leave it out
and shape the print feel with the curve and density nodes instead.

### Halation branch (build it yourself)

In linear (ACEScg), after returning from ACEScct:
```
Look image -> Keyer (luminance, high threshold: only the brightest edges)
           -> Blur (large, e.g. 20-60 px at 4K)
           -> Grade (tint red-orange, lower intensity)
           -> Merge (operation: plus or screen, mix 0.1-0.3) back onto the image
```
Keep the threshold high so only windows, practicals and very bright edges glow.

### Grain branch (build it or use a grain plugin)

If a film-grain node or community PyPlug is installed, use it. Otherwise:
```
Noise/procedural noise node (fine size, animated per frame)
  -> Grade (very low amplitude)
  -> Merge onto the image (overlay or plus around mid-grey),
     masked or weighted so shadows/mids get slightly more grain than highlights
```
Grain must be animated (different every frame), fine, and added after all scaling, at final
output resolution.

## Step 3: Rendering

- Render a short range first and check it in a player before committing.
- **Batch render** shot comps with the command-line renderer (NatronRenderer) so overnight
  renders don't depend on the UI.
- Output a high-quality master (16-bit TIFF/DPX sequence or ProRes 422 HQ), then conform in an
  editor, add audio, and encode delivery versions from the master.

## Step 4: Danger zones (be extremely careful)

**Natron-specific**
1. **Grading in linear by accident.** Curves and warmth applied in ACEScg behave harshly and
   unpredictably. Confirm every grading node sits between the ACEScg->ACEScct and
   ACEScct->ACEScg conversions.
2. **Wrong Read colorspace.** If the Read isn't set to S-Log3 / S-Gamut3.Cine, everything
   downstream is wrong (washed-out or oversaturated). Check this first on every shot.
3. **Double transforms.** Applying an output transform in the graph AND in the viewer/Write
   (or a LUT that already includes one) causes extra contrast and saturation. One display
   transform only.
4. **Print LUT input mismatch.** See the Print node note; the most common source of "broken"
   color.
5. **No scopes.** Without waveform/vectorscope, rely on color pickers on known neutrals and
   skin, the histogram for clipping, and A/B comparison against a reference still. Optionally
   export stills and check them in a tool with scopes.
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
- [ ] Footage transcoded to intra-frame; frame count matches the source.
- [ ] Read colorspace correct; grading happens in ACEScct; only one display transform.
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
