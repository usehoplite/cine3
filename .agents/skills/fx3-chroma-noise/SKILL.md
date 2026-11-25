---
name: fx3-chroma-noise
description: Universal skill for diagnosing, removing, and creatively embracing the color (chroma) noise in Sony FX3 footage (also relevant to FX6 and A7S III, which share a similar sensor), done in post in Natron. Use optionally for substantial unwanted noise, including distracting color speckle or blotchy shadows. Preserve noise or grain that is part of the intended look. Covers what the noise is, where it sits in the pipeline, a chroma-only denoise built from Natron nodes, temporal options and their risks, how to keep or design texture instead of erasing it, per-look targets, danger zones and QC.
---

# FX3 Chroma Noise (diagnose, remove, embrace)

Use this recipe when substantial noise distracts from the intended look. Bypass cleanup wherever the source noise is part of the look.

## What is known about this noise

- **Sony's own guidance:** S-Log3 shows more noise in dark areas before grading than other
  gammas; if it's still significant after grading, shoot brighter and grade down (at the
  cost of some highlight range).
- **Measured base-ISO behavior:** an independent noise study of the FX3 (Imago) found only small
  differences between base EI 800 and 12800 in dark noise (luma about 7% noisier at 12800),
  and a moderate rise in base noise at 3200K driven mainly by the **blue channel**.
- **Field tests** report a visible **magenta shift at ISO 12800** and sharply more noise with
  underexposure (several stops under is worse than very high ISO). Underexposed shadows also
  drift magenta.
- **What colorists consistently say:**
  - Denoise **first**, before grading, on its own node.
  - Treat **chroma more aggressively than luma**: color speckle is coarser and more
    distracting; a little luma noise can read as texture.
  - Temporal NR (across frames) preserves detail best; spatial NR (within a frame) is good for
    chroma blotches but makes skin waxy if pushed.
  - A common pro recipe: **remove chroma noise, keep some luma texture**, then add designed
    grain if the look wants it.
  - Texture is placed deliberately: on Joker, colorist Jill Bogdanowicz emphasized grain in the
    cooler, darker backgrounds and de-emphasized it on skin.
  - Some colorists lean into imperfection on purpose (e.g. Cullen Kelly on pushing exposure to
    feel more organic and textural).

Specific node settings below are this skill's approximations, not published recipes. Always
test on the actual footage.

## How this skill works with other skills

```
TRANSCODE (intra-frame, untouched S-Log3)
  -> Read (camera-native S-Log3 data)
  -> [THIS SKILL: DIAGNOSE + DENOISE SUB-GRAPH]     <- chroma cleanup, before any grading
  -> OCIO input transform (S-Log3/S-Gamut3.Cine -> ACEScg)
  -> natural-skin-tones Pass 1 (balance) ... Pass 2 ...
  -> [LOOK SKILL]
  -> output transform, reframe/crop
  -> [THIS SKILL: TEXTURE STAGE] designed grain/texture at output resolution
  -> natural-skin-tones Pass 3 (verify visible skin on the finished output)
  -> Write
```

**Precedence:**
- The **look skill** decides the texture target (how gritty or clean the final image is).
- **This skill** decides how clean the *color* is and how the noise is converted into texture.
- For clips containing people, follow [Natural Skin Tones](../natural-skin-tones/SKILL.md). Compare treated faces with the source to check that texture survives.

When using this recipe with a look that already includes DenoiseSharpen, bypass that node.
Set the Read to raw, run the sub-graph on camera-native S-Log3, then apply the camera input
transform once to enter ACEScg and continue the look.

## Step 0: Diagnose before touching anything

Zoom to 100-200% on shadows, flat walls, skies and faces, and play in motion.

| What you see | What it is | Fix |
|---|---|---|
| Fine, dancing colored speckle (magenta/green/blue dots) | Chroma noise | This skill's chroma denoise |
| Fine, dancing grey speckle | Luma noise | Keep as texture, or light temporal/spatial luma NR |
| Large slow-moving color blotches in shadows | Low-frequency chroma noise | Wider chroma filter in shadows, masked |
| Whole shadows tinted magenta or green | A **color cast**, not noise | Shadow balance (Grade with luma mask), not denoise |
| Square blocks, smearing in gradients and motion | Compression artifacts (macroblocking) | Can't truly be denoised; soften lightly and flag; better codec next time |
| Stepped gradients on walls and skies | Banding | Dither with grain; avoid heavy NR, which reveals it |
| Noise worse in the blue channel under tungsten | Expected at ~3200K | Weight chroma filtering toward blue/Cb |

Check each RGB channel separately with the viewer's channel view; FX3 color noise is often
strongest in blue under warm light.

Report limits honestly: heavily underexposed or 8-bit/compressed footage will not clean up
fully.

## Step 1: Prep

1. Transcode to an intra-frame format first (16-bit TIFF/DPX sequence or ProRes 422 HQ), with
   S-Log3 untouched. Long-GOP decoding problems look like noise and break temporal filtering.
2. Keep an untouched copy of every clip for A/B.

## Step 2: The chroma denoise sub-graph (Natron)

Work on the **camera-native S-Log3 data**, before the OCIO input transform. Noise is more evenly
distributed there, and you avoid amplifying it with grading.

```
Read (colorspace: raw / no conversion, data stays S-Log3)
  |
Dot ----------------------------------------------------------.
  |                                                           |
RGBToYCbCr709            split into luma (Y) + chroma (Cb,Cr)  |
  |                                                           |
  +--> Y  : untouched (or very light DenoiseSharpen)          |
  |                                                           |
  +--> Cb, Cr : Shuffle out -> Median (small) -> DenoiseSharpen or Blur (edge-aware where possible)
  |              -> MASK by shadow/mid luma key (strongest in shadows)
  |                                                           |
Shuffle back Y + filtered Cb/Cr                               |
  |                                                           |
YCbCrToRGB                                                    |
  |                                                           |
Merge/Dissolve "mix" against original (Dot) ------------------'
  |
OCIOColorSpace  S-Log3/S-Gamut3.Cine -> ACEScg   (then hand off to skin + look skills)
```

Node names vary by build; verify that your Natron has the RGB-to-YCbCr nodes, Median and
DenoiseSharpen. If DenoiseSharpen exposes per-channel or YCbCr options, you can use it directly
with luma strength near zero and chroma strength higher instead of the manual split.

### Node details

**RGBToYCbCr709 / YCbCrToRGB.** Used only as a separation tool on the log data, then inverted.
QC trick: before filtering, Merge (difference) the round-trip output against the original; it
should be black. If not, the conversion pair doesn't match.

**Luma (Y).** Leave it alone by default. Luma noise becomes texture. If luma noise is truly
ugly (very high ISO, heavy underexposure), apply a light DenoiseSharpen on Y only, then check
faces at 200%.

**Chroma (Cb, Cr).**
- Median first, small radius (about 1-3 px at UHD), to kill isolated colored hot pixels and
  speckle without much blur.
- Then DenoiseSharpen (preferred, wavelet, more edge-aware) or a small Blur (about 2-6 px at
  UHD) for remaining blotchiness. Under tungsten, filter Cb (blue-yellow) a bit more than Cr.
- Human vision has much lower color resolution than luma resolution, so moderate chroma
  filtering is nearly invisible. Too much shows as color bleeding at edges.

**Shadow mask.** Keyer on luma (from Y): full strength in shadows, feathered through the
midtones, little or none in highlights. Chroma noise lives in the shadows; filtering bright
saturated areas only costs detail.

**Edge protection.** Where colored edges bleed (red wardrobe into skin, signage into sky),
reduce strength or add a Roto/edge-detect mask to hold back filtering along strong edges.

**Mix.** Final Dissolve/Merge mix against the original lets you dial the whole effect back;
start around 70-100% and reduce until speckle just disappears.

### Shadow color casts (do this separately)

Magenta or green shadows from 12800 base or underexposure are a balance problem. After the
input transform, in the grading space (ACEScct), use a luma-keyed Grade on the shadows to pull
the cast back to neutral. Don't try to blur a cast away.

### Temporal noise reduction in Natron (use with care)

Natron has no motion-compensated temporal denoiser built in.
- **FrameBlend** (averaging neighboring frames) is effective on **locked-off, static** shots or
  static masked regions (a dark wall behind a still subject). On any movement it ghosts.
- Neat Video is an OFX plugin; check whether your Neat Video version officially supports your
  Natron version before relying on it. If it does, profile the noise on a flat area, set
  chroma stronger than luma, keep temporal radius small.
- Otherwise rely on the spatial chroma sub-graph; for most FX3 footage chroma cleanup alone is
  the biggest win.

## Step 3: Embrace it (texture stage)

Removing color noise doesn't mean removing texture. Choose a strategy with the look skill:

1. **Chroma out, luma stays (default).** Clean color, keep the camera's fine luma noise as
   natural texture. Quick, honest, and how many colorists treat digital noise.
2. **Replace with designed grain.** Denoise chroma (and some luma), then add grain at the end
   that matches the look (animated, film-like, varied by brightness). Best for film looks.
3. **Place texture deliberately.** Following the Joker approach: more grain/texture in cooler,
   darker backgrounds, less on skin. Build with a luma or skin mask on the grain branch.
4. **Lean in.** For gritty looks, retain the original luma or chroma noise wherever it contributes
   to the intended texture.

Grain is always added **last**, at output resolution, after any crop or reframe. Denoising
removes natural dither, so a little grain also helps prevent banding.

### Per-look targets

These starting points apply to substantial unwanted noise. Preserve source noise specified by the look.

| Look skill | Chroma noise | Luma noise | Texture strategy |
|---|---|---|---|
| joker-look | remove | keep some | designed film grain, more in dark cool backgrounds, less on skin |
| [Marty Supreme](../marty-supreme-look-natron/SKILL.md) | remove | keep, organic | strong pushed-500T grain, varied by world |
| [Artificial](../artificial-look-natron/SKILL.md) | remove | light reduce | fine-medium 35mm grain |
| [You Can See Everything](../you-can-see-everything-look-natron/SKILL.md) | remove gently | keep natural | camera texture or very fine unifying grain |
| blade-runner-2049-look | remove fully | reduce more | clean; little or no grain; protect haze gradients |
| No look / other | remove | keep | chroma out, luma stays |

## Danger zones (be extremely careful)

1. **Plastic skin.** Luma denoise on faces erases pores and texture. Check every face at 200%;
   natural-skin-tones overrides.
2. **Color bleeding at edges** from too-wide chroma blur (colored halos around wardrobe, signs,
   lips). Reduce radius, use edge-aware filtering or edge masks.
3. **Grey, desaturated shadows.** Heavy chroma filtering also pulls real color out of dark
   areas. Compare shadow saturation against the original; reduce strength or restore saturation
   in the shadow mask.
4. **Denoising after the grade or look.** Grading amplifies noise and makes it harder to
   separate; always denoise first, on camera-native data.
5. **Treating a magenta/green cast as noise.** Fix casts with balance, not blur.
6. **Temporal ghosting** from FrameBlend or strong temporal settings on movement. Play every
   shot in motion.
7. **Revealing banding.** Denoise removes dither; walls and skies may band. Add fine grain at the
   end, and never over-denoise 8-bit sources.
8. **Mistaking compression artifacts for noise.** Macroblocking won't denoise cleanly and gets
   smeary. Flag it.
9. **Grain on top of unwanted chroma noise.** Check the combined texture before adding grain.
10. **Grain before resizing.** Always last, at output resolution.
11. **Hard masks.** Shadow and edge masks need soft feathering or the denoise boundary becomes
    visible as a moving line.
12. **Mismatched YCbCr round trip.** Run the difference test before filtering.
13. **Inconsistent strength across a scene.** Matched angles with different noise cleanup cut
    badly. Save settings per camera/ISO/lighting and reuse them.
14. **Over-cleaning gritty looks.** A Joker or Marty Supreme grade that's too clean loses its
    character; follow the per-look table.
15. **Slow renders.** Median and wavelet filters at 4K are heavy; build in proxy mode, render
    full resolution at the end.

## QC checklist
- [ ] Noise type diagnosed (chroma, luma, cast, compression, banding) per shot.
- [ ] Denoise happens first, on untouched S-Log3 data, before the input transform.
- [ ] YCbCr round-trip difference test passed.
- [ ] Distracting speckle reduced in shadows at 200%; intentional chroma and luma texture retained.
- [ ] No color bleeding at edges; shadows not greyed out.
- [ ] Shadow casts fixed with balance, not blur.
- [ ] Faces checked at 200%: texture intact (natural-skin-tones passes after).
- [ ] No temporal ghosting in motion; no visible mask boundaries.
- [ ] Texture strategy matches the look skill; grain added last at output resolution.
- [ ] No banding revealed; settings consistent across matched shots.
