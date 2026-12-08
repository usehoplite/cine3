# Building a shot-specific pattern in Blender

The report proposes four ways to distribute a small change across tone, colour and space. Its node group, slider values and optimisation procedure are research proposals. The archived report contains the conceptual diagrams, calculator examples and six-stage development plan. [Original report, sections 3–6, 10 and 12–13](original-report.txt)

## Choose the operation you want to expose

| Regrade | Candidate treatment | What to look for |
| --- | --- | --- |
| Shadow lift, gamma or contrast curve | Put a signed tonal pattern in a narrow band of shadows on a textured surface. Feather the luminance and spatial masks. | A steep section of the curve spreads adjacent tones. A shallow section can hide them again. |
| Individual RGB curve | Modulate one channel within the tonal interval that the curve stretches. | The structure becomes visible where that channel has a steep slope. |
| White balance or tint | Shift two channels in opposite directions while preserving their weighted sum in linear light. | Unequal gains can reveal luminance variation. The report expects little response to mild gains. |
| Lift, gamma and gain wheels | Give shadows, midtones or highlights separate masks and strengths. Audition each layer alone. | A selective move can expose a pattern in its targeted tonal band. |

## Build one chromatic branch

Start with the finished picture at delivery size. For the report's baked sRGB example, assign the correct sRGB input, work in linear Rec.709, and return through Standard with an sRGB display, neutral exposure, gamma one and no extra look. Compare the bypassed export with the approved master before adding the pattern. For a different delivery transfer or gamut, use that delivery's transform and repeat the bypass check. [Blender colour management](https://docs.blender.org/manual/en/4.5/render/color_management.html)

1. Load a greyscale pattern as **Non-Color**. With Math nodes, remap its value `p` from [0, 1] to [−1, 1] using `2p − 1`. Multiply by the shot mask and strength to get a signed offset `a`. Fade the mask near channel limits so both signs have headroom.
2. Split the finished frame with **Separate Color** in RGB mode. In linear Rec.709 the luminance weights are 0.2126, 0.7152 and 0.0722. Add `a` to red and subtract `(0.2126 / 0.7152) × a` from green. Pass blue through and preserve the source alpha when recombining. Other primaries require their own luminance weights.
3. At `a = 0.001`, the red offset is +0.001 and green is approximately −0.000297. Their luminance contributions cancel before grading, though the hue can still shift visibly. Preview at zero and at several small strengths. Keep the pattern stable on the surface as it moves.
4. Put **RGB Curves** or **Color Balance** on a comparison branch with matching controls for the clean and treated pictures. Keep that regrade out of the release output. If you also try a shadow pattern, compare each branch alone before combining them.

## Choose parameters against the delivery

For clean picture `I`, candidate `I + δ`, grade `T` and a perceptual distance `D`, seek a visible difference between `T(I + δ)` and `T(I)` while keeping `D(I + δ, I)` within the shot's visibility budget. The report proposes weighting several grades, penalising frame-to-frame instability and accounting for the codec during tuning. This objective also works for choosing among a few manually prepared variants. Hold back a move and judge the result in the decoded delivery.

The local approximation `T(I + δ) − T(I) ≈ J_T(I) δ` explains why the choice of move matters. A simple 1.1× channel gain takes a 0.001 offset to 0.0011. A steep nonlinear curve can amplify the same local difference further. Chroma filtering, resizing or another encode can suppress it. Report the visible result for the shot and move that produced it. Use the blind viewing and release criteria in the [skill](../SKILL.md).
