---
name: natural-skin-tones
description: Universal skin-tone skill for color grading and compositing, in the truthful, film-like spirit of Christopher Nolan's photochemically timed films. Follow this skill whenever a clip contains people, including when applying a creative look. Works in Blender’s compositor. Covers where skin work sits in the pipeline, how to measure skin with and without scopes, how to correct every complexion without making it fake, how to respect each look's intent, and a danger-zone checklist.
---

# Natural Skin Tones (Nolan-style truth)

## The philosophy

Christopher Nolan's films are finished photochemically: a color timer can adjust only the red,
green and blue printing lights for the whole frame. There are no skin qualifiers, windows or
beauty passes, and the digital versions are matched to that film print. So skin looks right in
those films because the **light, exposure, stock and overall balance** were right, not because
skin was isolated and fixed.

That gives this skill its rules:
1. **Fix the whole image first; isolate skin last and least.** Most skin problems are really
   white-balance or exposure problems.
2. **Truth over beauty.** Real texture, real variation, real response to the light in the
   scene. No smoothing, no glow, no "perfect" single skin color.
3. **Consistency is the perfection.** The same person must look like the same person in every
   shot of a scene, under every look.

What is documented about Nolan: photochemical timing with printer lights, no DI on films such as
Dunkirk, and digital masters matched to the analog print. The specific techniques below are
this skill's translation of that philosophy into modern post; they are not a published Nolan
recipe.

## How this skill works with look skills

Follow this skill for every clip containing people. Apply the skin passes wherever skin is visible.

```
CAMERA INPUT
  -> optional camera-native cleanup for substantial unwanted noise
  -> INPUT TRANSFORM
  -> BALANCE / EXPOSURE        <- Skin Pass 1: global, printer-light style (this skill)
  -> SHOT MATCH
  -> spill / cast fixes        <- Skin Pass 2: minimal isolated correction (this skill)
  -> [LOOK SKILL NODES]        <- the look (artificial, joker, etc.)
  -> print shoulder / framing
  -> delivery-resolution grain
  -> Blender output view
  => SKIN CHECK after the full look  <- Skin Pass 3: verify, then adjust the LOOK, not skin
```

**Precedence rule:** the look skill decides the *world* (palette, contrast, mood). This skill
decides whether skin is *believable and consistent within that world*. Never undo a look's
intent; only stop skin from looking wrong.

| Look skill | What "correct" skin means there |
|---|---|
| [Artificial](../artificial-look-blender/SKILL.md) | Warm, healthy, natural; not orange; never pink-beauty |
| [Marty Supreme](../marty-supreme-look-blender/SKILL.md) | Painterly warmth under interior practicals, distinct from cool windows, with texture under the push |
| joker-look | Muted, slightly sallow warm island in a cold frame; not healthy-rosy, not green-dead |
| blade-runner-2049-look | Skin takes the world's color (orange in Vegas, grey in L.A.); only remove blotchiness, clipping, or ugly casts that the world doesn't explain |
| [You Can See Everything](../you-can-see-everything-look-blender/SKILL.md) | Real and unflattering-in-a-good-way; true to the source light |
| No look / other | Truthful skin under the scene's actual light |

If skin looks wrong after a look, **reduce the look's strength or fix the balance underneath it**;
don't add a skin secondary after the look that fights it.

## Step 1: Measure skin

### With scopes
- **Vectorscope:** skin of every complexion sits close to the skin-tone indicator line
  (roughly between red and yellow, about the 11 o'clock direction). Darker and lighter skin
  differ mainly in **brightness and saturation, not hue**. Zoom the vectorscope and isolate the
  face with a window so only skin is plotted.
  - Trace toward yellow/green of the line: sallow, sick, fluorescent cast.
  - Trace toward red/magenta of the line: sunburnt, flushed, cheap-LED cast.
  - Trace pulled to center: grey, lifeless (over-desaturated).
  - Trace far from center: orange, fake, over-saturated.
- **Parade:** on a neutrally lit face, red is highest, green in the middle, blue lowest.
- **Waveform:** check the face isn't clipped on the lit side and isn't buried in noise on the
  shadow side.

### Without scopes (the Blender image editor)
Use the [Blender inspection tools](../blender-inspection/SKILL.md) for repeatable readings. Sample the lit side of the cheek or forehead (avoid lips, makeup, specular highlights and beard
shadow) in display-referred Rec.709:
- **R > G > B** for virtually all complexions under neutral light.
- **G roughly in the middle between R and B.** If G creeps up toward R, skin goes yellow/green;
  if G drops toward B, skin goes magenta/red.
- **B close to G** means grey/cyan skin; **R far above G** means orange or red skin.
- Sample several spots (forehead, cheek, nose, neck, hands): they should differ a little
  (natural variation) but follow the same pattern.
- Compare against a reference still of the same person from the hero shot.

These are relationships, not targets. Skin brightness varies enormously between people and
lighting; never force a fixed IRE or RGB value.

## Step 2: Skin Pass 1, global (printer-light thinking)

Before touching skin directly:
1. **Exposure:** set it for the face. Under-exposed skin goes muddy and noisy, over-exposed skin
   loses texture and goes pasty.
2. **White balance on a neutral:** a white wall, grey card, white shirt or chart. Fix the
   neutral and most skin falls into place.
3. **Use RGB balance/offset like a timer's printer lights:** small moves of red, green and blue
   across the whole image. Check skin after each move.
4. **Respect the light source:** skin under tungsten should stay warm, skin in window daylight
   neutral to slightly cool, skin at dusk cool. "Natural" means true to the light, not
   identical everywhere.

If skin is right after this step, stop. Most shots should need nothing more.

## Step 3: Skin Pass 2, minimal isolation (only when needed)

Isolate only for problems the global balance can't solve:
- **Mixed-light casts:** green from fluorescents or cheap LEDs, cyan from screens, magenta from
  some LED panels, color bounced from walls or wardrobe.
- **One person off while others are right** (different makeup, different light).
- **Blotchy redness** from heat, crying, shaving, if it distracts (keep some; real faces have it).

How:
- **Blender:** track a feathered mask in the Movie Clip Editor. Use its Mask node as the Mix factor between the balanced plate and a Hue Correct or Color Balance branch. Put the mix upstream of the look and verify it throughout the shot.
- Adjust **direction, not uniformity:** move the cast back toward the skin line; do NOT squeeze
  all skin hues into one tight color.
- Keep corrections small. If you're making large moves, go back to Step 2.

## Step 4: Skin Pass 3, verify after the look

With the full look and output transform on:
- Re-check the vectorscope / picker relationships for each face.
- Compare against the look-intent table above.
- If skin is now orange, sallow or grey because of the look, **lower the look node's strength or
  adjust the balance before the look.** Add a post-look skin secondary only as a last resort, and
  then very gently.
- Check every shot of the scene side by side: same person, same skin.

## Every complexion

- Skin hue clusters near the same line for all people; **darker skin is not "more orange" and
  lighter skin is not "more pink."** Correct each toward the line, varying brightness and
  saturation naturally.
- **Darker skin:** expose and grade it with care. Don't let it go grey or ashy by
  over-desaturating; don't crush it into the blacks; preserve the rich highlights, sheen and
  undertones (red, gold, blue) that give it shape. Lift only the face if a scene's contrast buries
  it, with a soft, tracked mask.
- **Lighter skin:** avoid pink/magenta, pasty clipped highlights and over-warming that reads as
  fake tan.
- **Multiple people in one frame:** each should be right relative to the shared light. Don't
  homogenize them into one skin color.
- Natural variation is real: cheeks and nose are redder, forehead often more yellow, beard
  shadow cooler, hands and neck slightly different. Keep it.

## Texture: leave it alone

- No skin smoothing, beauty blur or glow. Pores, freckles, lines and blemishes are part of the
  truth.
- For substantial unwanted noise, you may use [FX3 Chroma Noise](../fx3-chroma-noise/SKILL.md). Preserve any noise or grain that belongs to the look. Check treated faces at 200% for loss of texture.
- No sharpening on faces.
- Film grain (if a look adds it) should sit on skin naturally, not be masked off.

## Danger zones (be extremely careful)

1. **Isolating skin to fix a white-balance problem.** Fix the whole image instead.
2. **Collapsing skin to one hue.** Tight qualifiers plus strong hue moves create flat, mask-like
   faces. Keep variation.
3. **Hard qualifier edges.** Halos around faces, chattering edges in motion, hair and background
   picking up the correction. Soften, track, and play the shot in motion.
4. **Qualifier catching the set.** Wood, sand, brick and warm walls sit near skin hues; restrict
   with a tracked window or roto.
5. **Skin secondary fighting the look.** A post-look correction that neutralizes Joker's sallow
   island or BR2049's orange world destroys the look. Follow the precedence rule.
6. **Orange skin from stacked warmth** (warmth + film emulation + print + saturation). Reduce the
   look, not the skin.
7. **Grey or ashy darker skin** from global desaturation or crushed shadows.
8. **Pink/magenta lighter skin** from over-correcting green.
9. **Inconsistency across a scene.** Check shots side by side, not one at a time.
10. **Judging on an uncalibrated screen.** Skin is where viewers notice errors first; grade on a
    calibrated monitor and spot-check on phone and TV.
11. **Beauty smoothing or heavy denoise.** Plastic skin is the opposite of this skill.
12. **Over-correcting real redness or flush** that the performance or story needs (crying, cold,
    anger, exertion).
13. **Clipped highlights on foreheads and noses.** Can't be restored; soften the roll-off and
    flag it.
14. **Ignoring the light source.** Neutralizing tungsten or sunset skin to daylight-neutral
    makes it look pasted in.

## QC checklist (every scene)

- [ ] Exposure and white balance fixed globally before any skin isolation.
- [ ] Each face sits near the skin line (or picker shows R > G > B with G between).
- [ ] Skin hue variation and texture preserved; no smoothing, no sharpening.
- [ ] Isolated corrections small, soft-edged, tracked, and checked in motion.
- [ ] Skin matches the active look's intent (see table).
- [ ] Same person matches across every shot of the scene.
- [ ] Every complexion is rich and correct: no grey/ashy, no orange, no pink.
- [ ] Checked after the full look and output transform, on a calibrated display.
