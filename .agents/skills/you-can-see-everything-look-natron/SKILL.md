---
name: you-can-see-everything-look-natron
description: Post-production recipe for the look of You Can See Everything (2026, A24, dirs. Nathan Fielder and Lance Oppenheim, DP David Bolen) built entirely in the open-source node compositor Natron, on footage that was NOT shot for it (typically Sony FX3/FX6 S-Log3, often multicam). Use whenever the user wants the "You Can See Everything look", an observational/vérité documentary that plays like a narrative film, an available-light naturalistic finish, a 4:3 face-driven frame, or seamless multicam matching done in Natron. Follow natural-skin-tones on clips containing people. Covers what post can and cannot fake, footage prep, OCIO setup, the node graph, multicam matching without scopes, 4:3 reframing, rendering, and Natron-specific danger zones.
---

# The You Can See Everything Look in Natron (post only)

## Read this first

**About the film.** Documented (NYFF talk Sept 30 2026, Variety, IndieWire, CineD):
- DP David Bolen; tiny crew; 14-16 hour days in one house.
- **No lighting of any kind:** every shot used a single existing source, day or night.
- **Three cameras, two operators:** one wide camera covering the whole space, two
  **25-250mm zooms** going from wide to tight faces without lens changes.
- **Tripods**, repositioned and relocked in seconds; no handheld.
- **4:3 frame**, chosen so the face, not the room, fills the picture.
- Purely observational; shots held long after a moment seems finished.

**Not documented:** colorist, LUT, grade notes, camera bodies, zoom brand. **The grade below
is an approximation** built to fit the method. Never present it as the film's recipe.

**What post can and cannot do.** This look is mostly a *shooting method*. Post can deliver
the naturalistic color, seamless multicam matching and the 4:3 frame. Post **cannot** remove
added lighting, create long-lens compression, turn handheld into tripod work, or invent a
second angle. Assess and tell the user honestly what the footage allows.

**About Natron.** A free, Nuke-like node compositor, not a grading suite or editor:
- No timeline, audio or multicam editing; work shot by shot (one comp per angle or clip) and
  conform in an editor.
- No waveform or vectorscope; only a histogram and color pickers, plus the viewer's A/B wipe.
- 32-bit float, linear internally, OpenColorIO color management.
- Development has been slow (stable 2.5.x when last checked); verify installed version and
  plugins before relying on a node.

For clips containing people, follow [Natural Skin Tones](../natural-skin-tones/SKILL.md). In this look, skin must be real and true to the
source light. Its three skin passes are built into the graph below.

The look in one sentence: real people in real rooms under the light that was already there,
matched invisibly across angles, framed 4:3 so the face is the landscape.

## Step 0: Assess and prep the footage (do not skip)

1. **Assess each clip and report limits:**

| Check | Why it matters | If it fails |
|---|---|---|
| Added fill/key light visible (catchlights, flat faces) | Breaks the available-light feel | Can only be reduced slightly with contrast/shaping; tell the user |
| Handheld or gimbal movement | Film is tripod-locked | Stabilizing adds crop and wobble artifacts; usually leave it and flag it |
| Clipped windows/lamps | Single-source scenes depend on window roll-off | Can't recover; soften edges only |
| High-ISO noise (night, lamp-lit) | Common with available light | Preserve intentional texture. Consider cleanup for substantial unwanted noise. |
| Different camera models/profiles per angle | Hardest match job | Plan per-camera input and match nodes |
| 8-bit vs 10-bit log | 8-bit bands on walls and windows | Grade gently |
| Framing room for 4:3 | Cropping 16:9 to 4:3 removes 25% of width | Check every shot keeps faces and action |

2. **Transcode before Natron.** Long-GOP camera files decode slowly and can be
   frame-inaccurate. Convert with FFmpeg to 16-bit TIFF/DPX sequences (or half-float EXR), or
   ProRes 422 HQ. Keep S-Log3 untouched; no LUT during transcode.
   Example: `ffmpeg -i C0001.MP4 -pix_fmt rgb48le camA_shot01/%06d.tif`
3. **Keep timecode and angle names** in folder/file names (camA_wide, camB_zoom, camC_zoom) so
   the editor can rebuild the multicam later.
4. **Shoot or find a match reference per scene:** a frame where all angles see the same
   neutral (white wall, grey card, white shirt) and the same face.
5. **Keep audio separately**; Natron renders picture only.

## Step 1: Project and color management

- Project: 23.976 fps, format matching the source (e.g. 3840x2160).
- **OCIO: ACES config** with a Sony S-Log3 / S-Gamut3.Cine input transform and a Rec.709
  output. Working space ACEScg (linear).
- Set each Read node's colorspace to the camera's actual input transform. If angles came from
  different cameras or profiles, each needs its own correct input.
- **Grade in ACEScct (log)**, converting in/out with OCIOColorSpace nodes.
- Viewer: Rec.709 display on a calibrated monitor.

## Step 2: The node graph (per shot / per angle)

```
Read (colorspace: camera input transform -> ACEScg)
  |
DenoiseSharpen          optional for substantial unwanted noise; sharpen = 0
  |
OCIOColorSpace          ACEScg -> ACEScct              [log grading space]
  |
Grade "Balance"         exposure + white balance on a neutral   <- Skin Pass 1 (global)
  |
Grade "CamMatch"        per-angle offsets to match the hero angle
  |
--- Spill fixes ---     Keyer/Roto mask -> HueCorrect/ColorCorrect
                        (screen cyan, wall bounce, fluorescent green)
  |
--- Skin fix ---        tracked Roto/Keyer -> ColorCorrect, small   <- Skin Pass 2 (minimal)
  |
=============== GROUP "SeeEverythingLook" (identical on every shot) ===============
  ColorLookup "NaturalCurve"   gentle contrast, soft shoulder, open shadows
  ColorCorrect "Saturation"    ~0.90-0.95 overall (observed, not styled)
  OCIOColorSpace               ACEScct -> ACEScg
  OCIOColorSpace               ACEScg -> Output Rec.709
====================================================================================
  |
SKIN CHECK (pickers, A/B vs hero still)                     <- Skin Pass 3 (verify)
  |
Transform               4:3 reposition only (no animated moves)
  |
Crop / Reformat         4:3 delivery (e.g. 2880x2160 from UHD, or 1440x1080)
  |
Grain (optional)        very fine, unifying only, added LAST at output resolution
  |
Write                   16-bit TIFF/DPX sequence or ProRes 422 HQ, Rec.709
```

Export the look section as a **PyPlug** so every shot and angle uses the identical finish.
Shot- and angle-specific work lives only in Balance, CamMatch, spill and skin nodes.

### Node details

**DenoiseSharpen.** Available-light night scenes are noisy. Low settings, check faces at 200%;
no plastic skin. Sharpen amount zero. Preserve noise that belongs to the look. For substantial
unwanted chroma noise, [FX3 Chroma Noise](../fx3-chroma-noise/SKILL.md) offers a camera-native alternative.

**Grade "Balance" (Skin Pass 1).** Set exposure for the face. Pick a known neutral with the
color picker and bring R, G, B close together, *within the truth of the source*: lamp-lit
nights stay warm, window daylight stays neutral to slightly cool. Don't neutralize a tungsten
room into daylight. Most skin should now be right.

**Grade "CamMatch".** The most important node in this look; cuts between the wide and the two
zooms must be invisible.
1. Choose a hero angle per scene (usually the main zoom on the main subject).
2. Grab a hero still from it (render one frame) and load it as a second Read for A/B.
3. On each other angle, use the viewer's A/B wipe against the hero still, and color pickers
   on the same neutral and the same face.
4. Match in this order: exposure, then white balance on the neutral, then skin (pickers on the
   same cheek), then saturation.
5. Save each angle's CamMatch settings; reuse them for every shot from that camera in the
   same lighting.

**Spill fixes.** Keyer or tracked Roto on the problem area; HueCorrect to pull screen cyan,
green fluorescent or colored wall bounce back toward neutral. Small moves only; keep the
room's real character.

**Skin fix (Skin Pass 2).** Only for casts the global balance can't fix. Tracked, soft-edged
mask; ColorCorrect toward the skin line; never squeeze all skin to one hue. Follow
`natural-skin-tones`.

**NaturalCurve.** Gentle S, open shadows (keep detail in unlit sides of faces and dark
rooms), soft shoulder for windows and lamps. Nothing crushed, nothing slammed to white.

**Saturation.** Slightly below camera default for an observed, unstyled feel. No hue shifts,
no split toning, no film print emulation (or only a very light one if the user wants a
"feels like a film" touch, at 10-20% strength with a correct input shaper).

**Skin check (Skin Pass 3).** With the full look on: sample cheeks/foreheads on every angle.
Display-referred R > G > B, G roughly between, and the same person reading the same across
angles. If wrong, adjust Balance/CamMatch or reduce the look; don't add a late skin fix.

**4:3 Transform/Crop.** UHD 3840x2160 cropped to 4:3 is 2880x2160 (no scaling needed); HD
1920x1080 becomes 1440x1080. Reposition horizontally per shot to keep faces composed.
**Static only**: no animated push-ins or fake moves; this film's camera is locked.

**Grain.** Optional. If used, very fine, animated, mainly to unify angles from different
cameras. Added last at output resolution.

## Step 3: Rendering

- Render one test range per angle and compare all angles side by side in a player.
- Batch render with NatronRenderer (command line) for long shots and overnight work.
- Output high-quality masters; conform the multicam, add audio and encode deliverables in
  an editor from those masters.
- Deliver 4:3 as 4:3 (pillarboxed only if the platform demands 16:9).

## Step 4: Danger zones (be extremely careful)

**Natron-specific**
1. **Grading in linear by accident.** All Grade/ColorLookup/ColorCorrect work must sit between
   the ACEScct conversions.
2. **Wrong Read colorspace on one angle.** One mis-set camera makes matching impossible. Check
   every Read first, especially mixed camera models.
3. **Double display transforms** (graph + viewer, or a LUT that already includes one).
4. **No scopes.** Matching three cameras by eye fails. Use pickers on the same neutral and face,
   the A/B wipe against the hero still, and the histogram for clipping.
5. **Hand-tweaking inside the look PyPlug per shot.** Breaks consistency; fixes go in
   Balance/CamMatch only.
6. **Decode problems** from long-GOP files: dropped or duplicated frames break multicam sync.
   Transcode first and verify frame counts.
7. **Losing timecode / angle identity** through transcodes and renders, so the editor can't
   resync. Keep names and timecode.
8. **Slow renders** at 4K with denoise; use proxy mode while building.
9. **Write color tagging / player gamma shifts.** Check masters in more than one player.

**Look-specific**
10. **Mismatched angles.** The single most damaging error here; viewers feel cuts jump. Match
    exposure, WB, skin and saturation per camera.
11. **Neutralizing the source light.** Turning warm lamp-lit nights or cool overcast days into
    "correct" neutral destroys the available-light truth.
12. **Stylizing.** Teal-and-orange, heavy film looks, strong contrast or saturation pushes; this
    is an invisible grade.
13. **Faking camera moves.** Animated push-ins or digital zooms contradict the locked-tripod
    method. Reposition only.
14. **4:3 crops that cut faces or action.** Check every shot through its whole duration.
15. **Crushed shadows** in single-source scenes; the unlit side of faces must keep detail.
16. **Clipped windows/lamps** can't be recovered; soften the edge and flag it.
17. **Plastic skin** from heavy denoise or any smoothing.
18. **Banding** on walls and window gradients, especially from 8-bit sources.
19. **Altering what happened.** It's a documentary-style finish: no removing or adding content,
    no cosmetic changes to people. Color and framing only.

## Step 5: Final QC checklist
- [ ] Footage transcoded; frame counts, timecode and angle names intact.
- [ ] Every Read colorspace correct; grading in ACEScct; one display transform.
- [ ] Look applied via one PyPlug, identical on every shot and angle.
- [ ] All angles match (exposure, WB, skin, saturation) against the hero still.
- [ ] Source light kept truthful (warm lamps stay warm, daylight stays daylight).
- [ ] natural-skin-tones passes done: global, minimal isolation, verified after the look.
- [ ] Shadows open, highlights roll off, no banding.
- [ ] 4:3 framing keeps faces and action; no animated moves.
- [ ] Grain (if any) fine, animated, added last.
- [ ] Masters checked in more than one player; capture limits reported to the user.
- [ ] Nothing presented as the film's documented grade.

## Starting palette (approximation, display-referred Rec.709)

| Situation | Shadows | Skin | Highlights |
|---|---|---|---|
| Daylight interior (window) | #1E2226 | #C49A84 | #E9ECEE |
| Lamp-lit night interior | #140F0B | #B9805E | #F2CC94 |
| Overcast patio / exterior | #2A2D2F | #BE9886 | #DDE1E3 |
