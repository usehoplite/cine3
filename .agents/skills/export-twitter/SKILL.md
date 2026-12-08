---
name: export-twitter
description: Prepare a video for a Twitter or X post, web composer or Media Studio upload.
---

# Twitter / X

Identify the composer and account tier. For the ordinary web composer, X lists 25 Mb/s maximum, 40 fps maximum, and bounding dimensions of 1920×1200 landscape or 1200×1900 portrait. Fit the approved composition inside that box with even dimensions. A 1080×1920 Reel exceeds the listed portrait height. Keep 24, 25 or 30 fps when authored that way. For 50 or 60 fps material, try 25 or 30 respectively and inspect pans. Standard accounts have a 140-second and 512 MB limit. Check the separate Premium or Media Studio route for longer cuts. [X web upload limits](https://help.x.com/en/using-x/x-videos) · [Media Studio](https://help.x.com/en/using-x/media-studio-faqs)

For an SDR web post, try H.264 High, AAC stereo and fast-start MP4. For demanding 1080p material, compare 16 and 22 Mb/s on the hardest passage, with a peak limit below 25 Mb/s and room for audio. Use the lower rate if both preserve the approved picture.

For a ready-to-upload 1080p example, start from an approved progressive, square-pixel, video-range Rec.709 master already conformed to the posting dimensions and cadence, with a stereo mix and the approved selectable text captions when applicable. This house preset targets 22 Mb/s, limits video peaks to 23 Mb/s and keeps the MP4 index at the front. For a smaller upload, change the video target to 16 Mb/s or calculate the budget from the actual duration and account limit. Verify the final byte count before upload.

```sh
ffmpeg -n -i progress/social-709.mov -map 0:v:0 -map 0:a:0 -map '0:s?' -c:s mov_text \
  -c:v libx264 -profile:v high -pix_fmt yuv420p -b:v 22M -maxrate 23M -bufsize 23M \
  -color_range tv -color_primaries bt709 -color_trc bt709 -colorspace bt709 \
  -c:a aac -profile:a aac_low -b:a 192k -ar 48000 -movflags +faststart progress/x-upload.mp4
python .cine3/delivery_inspect.py progress/x-upload.mp4 --expect rec709
```

Use the [delivery proof and QC workflow](../video-delivery/SKILL.md) for the approved master and the requested export.
