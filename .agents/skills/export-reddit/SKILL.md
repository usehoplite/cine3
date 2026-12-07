---
name: export-reddit
description: Prepare a native Reddit video post or a video comment for a specific community.
---

# Reddit

Identify a native video post, video comment or external link. Check the community’s available post types and the intended composer’s displayed duration and file-size limits. Reddit documents video comments separately, with a three-minute maximum and a file under 1 GB. Use the link host’s profile for a linked video. [Reddit posting guide](https://support.reddithelp.com/hc/en-us/articles/360060422572-How-do-I-post-on-Reddit) · [Video comment limits](https://support.reddithelp.com/hc/en-us/articles/48109333836692-How-do-I-add-video-in-comments)

For an ordinary native SDR post, try a progressive H.264 High MP4 at the original aspect and cadence, AAC-LC stereo at 48 kHz and fast start. A 1080p proof at x264 CRF 18 is a practical starting point. Try a finer encode on foliage, animated text or grain if the proof loses detail. For a long cut near a file limit, switch to a size-budgeted two-pass encode. Play it with sound and check caption legibility at feed size.

Use the [delivery proof and QC workflow](../video-delivery/SKILL.md) for the approved master and the requested export.
