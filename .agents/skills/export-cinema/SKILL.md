---
name: export-cinema
description: Deliver a full-quality cinema master, festival screening file or theatrical digital cinema package.
---

# Cinema mastering and exhibition

Identify what the venue will ingest. For a full-quality preservation master, retain the approved native raster, cadence, aspect, colour encoding and sound channels. A lossless image sequence at the working precision plus discrete PCM WAVs preserves picture and sound for future versions. If the recipient wants a single mezzanine, agree the codec and bit depth. ProRes 4444 XQ with PCM is a high-quality option for a 4:4:4 finish. Label colour space, transfer, channel map and start timecode, then compare decoded frames and sync with the approved timeline.

For theatrical projection, obtain the venue’s DCP profile, raster, edit rate, Flat or Scope container, sound layout, subtitles and encryption requirements. Build from the master with a DCP authoring tool such as DCP-o-matic when available. Set its input colour interpretation explicitly so the approved image converts to cinema XYZ once. For a conventional 2D JPEG 2000 DCP, use 12-bit XYZ and 24-bit PCM at the agreed sample rate. A 200–230 Mb/s picture target leaves space below the conventional 250 Mb/s ceiling. Check reel joins, framing, subtitle placement, L/C/R and surround routing, and sync. Run the package verifier on the delivered copy and review projection when available. Deliver the entire package with its composition playlist, packing list, asset map and referenced assets. [DCP-o-matic authoring and verification manual](https://dcpomatic.com/manual/pdf/dcpomatic.pdf)

Use the [delivery proof and QC workflow](../video-delivery/SKILL.md) for the approved master and the requested export.
