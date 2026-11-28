# Grading decisions in practice

A director says the scene feels cold. A compositor sends a new plate. A client sees a face disappear on their phone. Each note names something worth looking at, but leaves open where the picture changed and whether a grade would help. These worked examples use invented shots, frame numbers and measurements. Each offers a comparison you can adapt to your footage. [Grading judgement field guide](grading-judgement.md)

| Question from the session | Comparison to try |
| --- | --- |
| [“Can you warm them up?”](#warmth-that-moves-with-the-light) | Warm the room for the whole shot, then try warming only the passing light |
| [“Why does the chart match but the coat looks wrong?”](#a-neutral-chart-and-a-brown-coat) | Follow the coat across the boundary between two light sources |
| [“Did we lose the sky in camera?”](#two-panes-in-one-white-window) | Move the same exposure adjustment across a suspected clamp |
| [“Give the entrance more punch”](#a-more-dramatic-entrance) | Change the preceding shot and the entrance shot in separate versions |
| [“The jacket crawls on the upload”](#texture-that-breaks-on-the-upload) | Compare two texture treatments before and after the same encode |
| [“The dissolve pulses after the recut”](#eight-more-frames-through-a-dissolve) | Compare a shared plate frame, then inspect the newly visible tail |
| [“The ending keeps getting cleaner”](#when-the-last-note-undoes-the-first) | Replay the whole scene from the approved checkpoint and listen for the deciding beat |

## Warmth that moves with the light

Two sisters wait in a parked car. The sister at the wheel has a deep brown complexion. Her sister leans forward from the back seat, bringing her lighter, freckled cheek into the same light. An amber sign on a passing bus sweeps across both faces. The director’s note is “warm it up.” The brief calls for a moment of complicity before the car feels cold again. Does the whole conversation feel too blue, or does the passing light barely register when they look at each other?

Two short renders from the same Blender checkpoint make those readings visible. In one, a Color Balance node warms the midtones through the whole exchange. In the other, a soft animated mask adds warmth along the photographed sweep across the seats and dashboard. Both versions start before the bus arrives and end after it leaves, with the same exposure and display view. The original checkpoint gives a third reading if the light already carries the glance.

The driver turns just before the sign reaches her. If her cheek is amber already, the global adjustment may spend the colour change a beat too early. Then the passenger leans in. The light catches her freckles and falls across the upholstery as her cheek clears it. A warm patch that leaves with her face gives away the mask. A boldly amber frame can still be right when the light reaches both sisters together. Their different complexions can hold their own brightness throughout.

## A neutral chart and a brown coat

At a market stall a navy coat looks brown in the close-up. The Calibrite neutral patches look good on the scope. In the wide, the actor stands beside a daylight opening. In the close-up, she steps under an amber canopy. The two chart holds at the start of the take can help reconstruct where the reference was measured. The edge of the canopy is visible crossing the white-balance card as it comes up. The colour target shown a moment later stays in daylight. Combining the two readings as though they described the same light would give a precise answer to the wrong question.

The actor carries the coat through both pools of light in one take. In the correctly transformed, balanced picture, watch the lapel alongside a strip of grey tape on the box she carries. If both warm as they cross the canopy edge and return in daylight, the change follows the set. A correction strong enough to make the coat navy under the canopy also cools the tape and may make the crossing disappear. If the coat stays brown even back in daylight, compare the same chart patches recorded on both cameras in comparable daylight, through the current camera input assignments and the same display view. If the other angle has no such chart frame, the daylight portion of the crossing offers a lower-confidence comparison. A hue shift across several patches gives a reason to revisit the camera interpretation before trying a narrow blue adjustment.

Suppose the neutral row agrees but the blue fabric still looks different under the canopy. A neutral measures the balance of that patch. It cannot tell you what every dye will do in that light. If the coat identifies the actor across the cut, a small local adjustment in the close-up may help the viewer recognise it. If the canopy is supposed to swallow her into the crowd, the same colour change may be worth keeping.

## Two panes in one white window

One train window reflects bright sky and the next shows pale cloud. They merge into one white patch in the review movie. In a copy of the Blender checkpoint, suppose a compositor node between balance and the highlight shoulder clamps each RGB channel to 0–1. Two small patches inside the panes, clear of the frame and mullion, give you a way to find out what the shoulder actually receives.

For the example, branch to a float EXR after the clamp and any diagnostic gain, before the shoulder. The branch stays in scene-linear ACEScg, with the display view reserved for viewing. The table gives illustrative median green-channel values at the same patch coordinates on the same frame. In this space, two stops down means multiplying by 0.25. [OpenEXR on scene-linear values](https://openexr.com/en/latest/TechnicalIntroduction.html#what-s-in-the-numbers)

| Diagnostic branch | Sky | Cloud |
| --- | ---: | ---: |
| Clamp enabled | 1.00 | 1.00 |
| Two stops down immediately after the clamp | 0.25 | 0.25 |
| Same two stops down immediately before the clamp | 0.80 | 0.60 |
| Clamp disabled, original exposure | 3.20 | 2.40 |

Moving the gain ahead of the clamp reveals separation. Bypassing the clamp lets the shoulder work on those values at the original exposure. If the face also catches a bright reflection, its highlights may change too. The close-up through the intended view can settle whether that trade helps. The green-channel readings locate a loss in that channel. The other channels and playback through the intended view show whether it matters to the picture. If the pre-shoulder EXR already distinguishes the panes, the shoulder, display rendering and decoded delivery are the next places to compare. If the brief calls for a window too bright to see out of, a single white shape may serve the shot even when the source holds detail.

## A more dramatic entrance

A hotel corridor cuts to a singer stepping into a spotlight. The close-up is rich and legible when played on its own. In the cut, the entrance feels flat. The director asks for “more punch.” Two quiet seconds at the end of the corridor shot contain a clue. A bright brass wall light sits at the same screen position as the singer’s face in the next shot.

One comparison holds the corridor fixed and steepens the singer’s contrast. Another leaves the approved stage shot alone and eases down the brass reflection in the outgoing frames, retaining the light along the edge of the door. Both versions can use the same edit, sound, display view and playback size. Starting each at the same line of dialogue lets the eye arrive at the cut naturally. The first frame to inspect closely is the one where the singer takes a breath. If the steeper curve hides her mouth, it has bought a stronger still at the cost of the entrance.

A fresh viewer can watch one version and answer “when did you first see her take the breath?” Naming the brass light beforehand primes them to look for it. If the breath reads with the smaller change to the corridor, the stage shot can carry forward into its reverse without a new contrast mismatch. If the intended effect is a graphic match between lamp and face, their visual similarity *is* the entrance. In that cut the unchanged pair may land better than either test.

## Texture that breaks on the upload

A jacket has a fine diagonal weave. When the actor is still, the texture is clear in the approved master. As she turns in the upload, the jacket seems to crawl. The rough wall beside her also shimmers. There are at least two things to distinguish here. The weave moves and changes scale with the actor. The added grain changes even where the wall stays still.

For a short comparison, use the same turn, final crop, final dimensions and encode settings. Make one delivery-sized master with the approved grain and one with only the added grain bypassed. Decode an encode of each and play the four pictures at the intended size. The direction of the diagonals and the behaviour of the stationary wall are more informative than a single frame enlarged to 400 percent.

| What the comparison shows | What would be worth trying next |
| --- | --- |
| The diagonals already reverse direction or flicker in both resized masters | Inspect the same movement before resize, then try a gentler downsample or less sharpening around the resize |
| Both masters play well, and only the encode with added grain breaks up on the wall | Try finer control of grain strength in that delivery, or another allowed encode setting, changing one at a time |
| The weave leaves a trail even before resizing | Compare the original movement with temporal denoising bypassed and look for detail that returns when the actor stops |
| The local encode plays well and the platform copy pulses | Compare the same frames after the intended platform rendition has finished processing |

A streaming trim might keep the grain visible in faces and reduce it on the smooth wall. The decisive passage is the turn back into shadow, where the jacket should still read as cloth. The approved master remains a useful reference for a larger-screen delivery. The delivery skill has a worked method for comparing decoded frames on the same signal scale. [Decoded sample comparison](../../video-delivery/references/signal-and-encode.md#compare-actual-samples)

## Eight more frames through a dissolve

In a 24 fps cut, a woman watches a train leave as the platform dissolves into a bedroom. The approved outgoing shot used timeline frames 401–448, corresponding to plate frames 1009–1056 at normal speed. Editorial extends the tail through 456 and supplies an eight-frame dissolve over 449–456. Those new frames use plate 1057–1064, counting both endpoints. The old VFX plate starts at 1001 and the replacement at 997. Aligning the first images of the two files would shift her blink by four frames. Plate 1009 still belongs at timeline 401. The replacement has twelve head frames before that point.

Playing the outgoing layer alone can explain a bright pulse in the dissolve. Timeline 444 corresponds to plate 1052 in both versions. With the creative look bypassed, the unchanged collar and platform tiles give two comparison areas outside the VFX work. A shift across both warrants checking the delivery notes for a change of input space or a baked view. Each plate can then be interpreted as delivered and compared in the same working space under the same display view.

Suppose those areas match and the pulse appears only with the cheek correction active. At timeline 452, plate 1060, the actor has turned beyond the last tracked shape and the lift lands on the tiles. Extending the mask through 1064 gives the two-layer dissolve another fair viewing at speed. Does her gaze last into the first glimpse of the bedroom? Keeping the editorial overlap and blend curve fixed makes that comparison meaningful.

A handoff in `progress/status.md` might read, “Platform v004, plate 1009 at timeline 401. Extended cheek track through plate 1064. Played 445–460 in sequence. Her gaze holds into the bedroom and the tiles stay quiet.”

## When the last note undoes the first

An interview ends on a long pause. In the approved version the subject looks down, a refrigerator clicks off and only then do we see her decide to speak. One review asks to lift her eyes. Another asks to clean up the noisy wall. Both adjustments work in the close-up. A week later a client says the pause feels too short, although the edit has exactly the same duration.

The original checkpoint and the latest pass can answer a question about timing. Play each from the preceding line, with the same sound and without scrubbing. When does the decision become visible relative to the refrigerator click? Then try each change separately. If lifting the eyes reveals her decision before the click, easing the lift during the downward glance might restore the pause. If the denoised wall draws attention because it goes completely smooth on this angle alone, a smaller change might sit better beside the reverse. A preference for the earlier cut can have two independent causes.

An edit note is most useful here when it names what can travel into the next revision. For example, “Kept the quieter wall from v007. Used v004 eye density until the click, then let the lift come in as she raises her head.” Someone reopening the checkpoint can listen to the click, watch the decision and decide whether the new brief still calls for that delay.
