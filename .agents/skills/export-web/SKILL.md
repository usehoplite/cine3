---
name: export-web
description: Export video for a website, HTML player, progressive download or adaptive web streaming.
---

# Self-hosted web

Determine who encodes the file visitors receive. When the site serves the supplied file directly, the export is the playback copy. When a CDN or video host transcodes ingest, deliver its preferred high-quality mezzanine and verify its highest rendition when available.

For progressive SDR playback, start with a fast-start H.264 MP4, 4:2:0 and AAC-LC. Try x264 CRF 18–20 at the actual display size, preserve source cadence and audition the worst motion at normal viewing distance. Raise quality if detail breaks up. Use AV1 or VP9 as another source when device coverage and byte savings justify it. Match the MIME type to the file and check start, seek, subtitles and sound in the target browsers. [MDN web video codecs](https://developer.mozilla.org/en-US/docs/Web/Media/Guides/Formats/Video_codecs)

For adaptive delivery, size the top rendition to the master and target screens. Encode lower rungs from the same master, align keyframes and segment boundaries, then check a switch during motion and a seek on a slower connection. Choose the highest quality that meets the site’s startup and bandwidth budgets.

Use the [delivery proof and QC workflow](../video-delivery/SKILL.md) for the approved master and the requested export.
