---
name: marty-supreme-look-natron
description: Post-production recipe for the look of Marty Supreme (2025, A24, dir. Josh Safdie, DP Darius Khondji, colorist Yvan Lucas) built entirely in the open-source node compositor Natron, on footage that was NOT shot for it (typically Sony FX3/FX6 S-Log3). Use whenever the user wants the "Marty Supreme look", a pushed Kodak 500T 35mm look, a painterly 1950s New York period grade, warm faces against blue windows, smoky parlor interiors, or Safdie/Khondji-style "brash beauty". Follow natural-skin-tones on clips containing people. Covers what post can and cannot fake, footage prep, OCIO setup, the node graph, pushed-film emulation, halation and grain, scope framing, rendering, and Natron-specific danger zones.
---

# The Marty Supreme Look in Natron (post only)

## Read this first

**About the film.** Documented (Kodak, American Cinematographer, Company 3, interviews):
- Set in 1952 New York; DP Darius Khondji's second film with Josh Safdie after Uncut Gems.
  Safdie wanted the "brash beauty" of Uncut Gems translated to 1952.
- Shot on **Kodak VISION3 500T 5219**, Arricam LT, mainly **Panavision C Series anamorphic**
  lenses, plus very long Panavision zooms (sometimes with a doubler).
- Khondji **pushed the negative slightly** for a texture he says digital can't give, and
  describes film as giving faces a painterly "skin" or "crust."
- Influences: 1950s photographers Ernst Haas and Helen Levitt, filmmaker Ken Jacobs, painters
  Honoré Daumier and George Bellows, including **warm light from below on faces** in places.
  The French Connection was a guiding reference.
- The opening shoe store: painterly skin and boxes, pushed film, **blue outside the window**
  with strong color separation against the interior.
- Ping-pong parlors: dark (windows closed), smoky, each with its own personality.
  London matches: three cameras, very long lenses, classical not "commercial" style.
- The Tokyo finale: outdoors in daylight, mostly natural light with some fill.
- Graded by **Yvan Lucas** at Company 3 (supervising color), with additional color by
  Diego Orkiz. Released in Dolby Vision.

**Not documented:** the specific grade settings, LUTs or printing choices. **All grade steps
and palettes below are approximations.** Never present them as the film's recipe.

**What post can and cannot do.** Post can emulate pushed 500T color, contrast, grain and
halation, warm/cool separation, and the scope frame. Post **cannot** create real anamorphic
optics (oval bokeh, breathing, edge falloff, natural flares), real smoke, long-lens
compression, period production design, or light from below that wasn't there. Assess and tell
the user honestly.

**About Natron.** A free, Nuke-like node compositor, not a grading suite or editor:
- No timeline or audio; work shot by shot, conform in an editor.
- No waveform/vectorscope; only a histogram, color pickers and the viewer's A/B wipe.
- 32-bit float, linear internally, OpenColorIO color management.
- Development has been slow (stable 2.5.x when last checked); verify version and plugins.

For clips containing people, follow [Natural Skin Tones](../natural-skin-tones/SKILL.md). In this look, correct skin means **warm, rich,
textured and painterly**: alive and a little brash, never clean, smoothed or beauty-lit.
Faces are the heart of this film.

The look in one sentence: pushed 35mm tungsten film in 1950s New York: dense, grainy, warm
painterly faces, strong warm/cool separation against blue windows and streets, and dark smoky
interiors with real texture.

## Step 0: Assess and prep the footage (do not skip)

1. **Assess each clip and report limits:**

| Check | Why it matters | If it fails |
|---|---|---|
| 10-bit log vs 8-bit | Push emulation adds contrast and grain; 8-bit bands and breaks | Push gently; accept a weaker result |
| Clipped windows/practicals | Pushed film blooms softly; digital clips hard | Soften edges, add halation; can't recover detail |
| Noise level | Assess the source texture against the pushed-film look | Preserve intentional noise. For substantial unwanted chroma noise, consider [FX3 Chroma Noise](../fx3-chroma-noise/SKILL.md) before grading. |
| Shot on spherical lenses | No anamorphic character | Crop to scope; do NOT fake heavy anamorphic artifacts (see danger zones) |
| Modern details in frame | Period look breaks instantly | Color can't fix it; flag for VFX/reframe |
| Faces flat-lit / LED-clean | Film's painterly skin needs shape | Gentle shaping masks only; flag it |
| Framing room for 2.39:1 | Cropping 16:9 to scope removes height | Check heads and action survive |

2. **Transcode before Natron** to 16-bit TIFF/DPX sequences (or half-float EXR) or ProRes
   422 HQ. Keep S-Log3 untouched; no LUT. Example:
   `ffmpeg -i C0001.MP4 -pix_fmt rgb48le shot01/%06d.tif`
3. Keep timecode and shot names; keep audio separately.

## Step 1: Project and color management

- Project: 23.976 fps, format matching the source.
- **OCIO: ACES config** with Sony S-Log3 / S-Gamut3.Cine input and Rec.709 output.
  Working space ACEScg (linear).
- Set every Read's colorspace to the correct camera input.
- **Grade in ACEScct (log)** between OCIOColorSpace conversions; do halation in linear.
- Viewer: Rec.709 on a calibrated monitor.

## Step 2: Choose the world for each scene

| World | Feel | Grade direction (approximation) |
|---|---|---|
| Shop / tenement interior (day) | painterly, warm, crowded | warm interior, skin rich; windows and street outside **blue** for separation |
| Smoky parlor (night/dark) | dark, hazy, full of faces | low-key, warm practicals, dense shadows, lifted haze in highlights, heavier grain |
| Big match hall (London) | classical, distant, observed | long-lens softness, gentle contrast, warm skin, controlled saturation |
| Night streets | gritty, French Connection energy | cooler ambient, warm practicals, deep shadows, grain forward |
| Outdoor daylight (Tokyo finale) | bright, open, natural | daylight neutral to slightly warm, cleaner shadows, vivid but natural color |

## Step 3: The node graph (per shot)

```
Read (colorspace: Sony S-Log3 S-Gamut3.Cine -> ACEScg)
  |
DenoiseSharpen          optional for substantial unwanted noise; sharpen = 0
  |
OCIOColorSpace          ACEScg -> ACEScct              [log grading space]
  |
Grade "Balance"         exposure + neutral, tungsten-film logic   <- Skin Pass 1 (global)
  |
Grade "Match"           match to the scene's hero shot
  |
--- Spill/cast fixes --- Keyer/Roto -> HueCorrect (LED/fluorescent green, modern cyan)
  |
--- Skin fix ---        tracked Roto/Keyer -> ColorCorrect, small   <- Skin Pass 2 (minimal)
  |
--- Face shaping (opt) - tracked soft Roto -> Grade, gentle warm lift from below/side
  |
=============== GROUP "MartyLook" (identical on every shot) ===============
  Grade "TungstenStock"     warm-biased base with cool shadows/exteriors kept blue
  ColorLookup "PushCurve"   pushed-negative contrast: denser mids, firmer toe, soft shoulder
  ColorCorrect "Density"    rich mids saturation, highlights calmer
  HueCorrect "Separation"   blues/cyans outside stay blue; warms stay warm; no muddy greens
  OCIOFileTransform "Print" optional 2383-style print, correct input shaper, mix 0.3-0.6
  OCIOColorSpace            ACEScct -> ACEScg
  Halation branch           warm red-orange glow on bright edges (linear), plus/screen
  Bloom/Haze branch (opt)   very soft highlight bloom for smoky parlors only
  OCIOColorSpace            ACEScg -> Output Rec.709
============================================================================
  |
SKIN CHECK (pickers, A/B vs hero still)                     <- Skin Pass 3 (verify)
  |
Transform               reposition for scope framing (static)
  |
Crop / Reformat         2.39:1 (e.g. 3840x1608 from UHD, 1920x804 from HD)
  |
Grain branch            pushed-500T grain, added LAST at output resolution
  |
Write                   16-bit TIFF/DPX sequence or ProRes 422 HQ, Rec.709
```

Export "MartyLook" as a **PyPlug** with exposed knobs only for: push strength, halation
amount, haze amount, grain amount. Shot fixes stay outside the group.

### Node details

**Grade "Balance" (Skin Pass 1).** Think like 500T tungsten stock: tungsten practicals render
warm-neutral, daylight and windows render **blue**. Balance on the scene's key source, not on
the window. Don't neutralize exteriors seen through windows; that blue is the color separation
the film is known for.

**Grade "Match".** Match exposure, white balance, skin and saturation to a hero still using the
A/B wipe and pickers. Multi-camera match scenes need this most.

**Face shaping (optional).** A nod to the painterly warm-from-below light. Tracked, very soft
Roto on the lower face/one side, small warm lift (a few hundredths in ACEScct). If it reads as
an effect, remove it. Never invent light direction that contradicts the shot.

**TungstenStock.** Warm bias on mids/highlights, very slight cool in deep shadows. Skin warm
and rich; whites slightly warm, not yellow.

**PushCurve (ColorLookup, in ACEScct).** Pushing raises contrast and density: steepen the mids
a little, keep a firm toe (blacks dense, not crushed), soft shoulder for practicals and
windows. Expose a "push strength" mix so it can be reduced per scene.

**Density.** Increase mids saturation moderately (about 1.1-1.2); keep highlight saturation
lower; skin must stay rich, not orange.

**Separation (HueCorrect).** Push stray green out of interiors; keep blue/cyan exteriors clean
blue; keep reds (wardrobe, signage, table surfaces) rich but not neon.

**Print (optional).** Many 2383 LUTs expect a specific log input; feed the wrong space and color
breaks. Use a matching shaper or leave it out and shape with curves.

**Halation branch (linear).** Keyer on luminance (high threshold) -> Blur (large) -> Grade tint
red-orange -> Merge plus/screen at mix 0.15-0.35. Pushed 500T halates noticeably around lamps
and windows; keep it to the brightest edges.

**Bloom/Haze (smoky parlors only).** Keyer on highlights -> very large Blur -> low Merge screen
to lift and soften highlights like smoke-scattered light. Subtle; real smoke can't be faked
convincingly at high strength.

**Scope crop.** UHD 3840x2160 -> 3840x1608 (2.39:1); HD 1920x1080 -> 1920x804. Reposition
vertically per shot to keep heads and eyes well placed. Static only.

**Grain branch.** Pushed 500T: medium, clearly visible, organic, slightly stronger in shadows
and in dark parlors, finer in bright daylight scenes. Animated per frame. Use a film-grain
plugin/PyPlug if installed, otherwise build from a noise node -> Grade (low amplitude) ->
Merge (overlay/plus around mid-grey) with luminance weighting. Added last at output size.

## Step 4: Rendering

- Render test ranges for each world (shop, parlor, street, daylight) and review side by side.
- Batch render with NatronRenderer.
- Output high-quality masters; conform, add audio and encode deliverables in an editor.
- Review the final encode specifically for grain smearing and banding.

## Step 5: Danger zones (be extremely careful)

**Natron-specific**
1. **Grading in linear by accident.** Curves and warmth only between the ACEScct conversions.
2. **Wrong Read colorspace.** Check first on every shot.
3. **Double display transforms** (graph + viewer, or a LUT that includes one).
4. **Print LUT input mismatch.** The most common cause of broken color.
5. **No scopes.** Use pickers on neutrals and faces, the A/B wipe against hero stills, and the
   histogram for clipping and crushed blacks.
6. **Hand-tweaking inside the PyPlug.** Use only the exposed knobs; fixes go outside the group.
7. **Decode problems** from long-GOP files; transcode and check frame counts.
8. **Slow renders** with large blurs and grain at 4K; build in proxy mode.
9. **Premultiplication errors** in Merge for halation/bloom; use plus/screen with solid alpha.

**Look-specific**
10. **Fake anamorphic.** Stretched oval bokeh, painted streak flares and fake distortion on
    spherical footage usually look cheap. Crop to scope and stop; at most a very subtle
    vignette.
11. **Push overdone.** Too much contrast crushes faces and destroys the painterly skin. Faces
    must keep detail and texture.
12. **Grain as a filter.** Uniform heavy grain on everything looks like a preset; vary by world
    and keep it organic. Judge added grain alongside intentional source texture at output resolution.
13. **Orange skin** from tungsten bias + density + print stacked. Reduce the look, not the skin.
14. **Losing the blue window separation** by neutralizing exteriors.
15. **Muddy greens** from LED/fluorescent sources in "period" interiors; remove before the look.
16. **Halation and haze on everything.** Brightest edges and smoky parlors only.
17. **Clipped practicals/windows** can't be recovered; soften and flag.
18. **Banding** in haze, dark walls and skies, especially with 8-bit sources.
19. **Smoothing faces.** Texture, pores and character are the point of this look.
20. **Expecting color to fix period.** Modern objects, signage and clean LED light need VFX or
    reframing, not grading. Flag them.

## Step 6: Final QC checklist
- [ ] Footage transcoded; frame counts and names intact.
- [ ] Read colorspace correct; grading in ACEScct; one display transform.
- [ ] MartyLook applied via one PyPlug; only exposed knobs varied per scene.
- [ ] Each scene assigned a world; interiors warm, exteriors through windows blue.
- [ ] Push contrast dense but faces keep detail.
- [ ] natural-skin-tones passes done; skin warm, rich, textured, not orange.
- [ ] Halation on bright edges only; haze only in smoky scenes.
- [ ] Grain organic, varied by world, animated, added last at output size.
- [ ] 2.39:1 framing keeps heads and action; no fake anamorphic artifacts.
- [ ] No banding; masters and final encode checked in more than one player.
- [ ] Nothing presented as the film's documented grade beyond the known facts.

## Starting palette (approximation, display-referred Rec.709)

| World | Shadows | Skin | Highlights | Accent |
|---|---|---|---|---|
| Shop interior | #1A1410 | #C48C68 | #F0D6B0 | #5A7FA8 (blue window) |
| Smoky parlor | #0E0B09 | #B87A55 | #E8C08A | #8A3A2A (warm red) |
| Match hall | #17140F | #C29170 | #E6D8C2 | #2F5E46 (table green) |
| Night street | #0B0D10 | #B07D60 | #F2C780 | #3E5670 (cool ambient) |
| Daylight finale | #1E1E1C | #C9997C | #F3EEE4 | #3D6E9C (sky blue) |
