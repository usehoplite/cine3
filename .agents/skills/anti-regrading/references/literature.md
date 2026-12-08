# Annotated bibliography

The ten entries below cover the works cited in sections 2 and 14 of the report. For a first experiment, the report pairs Perez-Daniel and colleagues’ work on HDR luminance with Juarez-Sandoval and colleagues’ study of concealment in smooth image regions. Both concern specific viewing or processing conditions. The finished video and its actual encode need their own evidence. [Original report](original-report.txt#L965)

## Which operations can reveal a hidden pattern?

- **Huang et al. (2009).** An embedded pattern becomes readable under particular gamma adjustments or when an LCD is viewed from a different angle. This gives a concrete starting point for choosing a reveal operation and its viewing conditions. [Unseen Visible Watermarking](https://scholars.lib.ntu.edu.tw/entities/publication/21e0ba6c-0760-4e20-a2f7-51582c9dffb1)
- **Perez-Daniel, Garcia-Ugalde and Sanchez (2020).** Their luma variation tolerance curve ties the size of a concealed luminance change to an HDR transfer function. Consult the encoding and display assumptions before adapting their findings to a master. [Watermarking of HDR Images in the Spatial Domain With HVS-Imperceptibility](https://wrap.warwick.ac.uk/id/eprint/141683/)
- **Juarez-Sandoval et al. (2021).** The authors select smooth dark or light regions and use a complementary watermark to reduce histogram distortion. Their experiments are useful when a proposed tone-dependent pattern is already visible in the approved image. [Additional Information Delivery to Image Content via Improved Unseen–Visible Watermarking](https://www.mdpi.com/2079-9292/10/18/2186)
- **Lin (2014).** This method uses postcamera histogram processing to reveal a concealed pattern in captured media. Record the particular operation when comparing a similar reveal against a regraded clean control. [Imperceptible Visible Watermarking Based on Postcamera Histogram Operation](https://doi.org/10.1016/j.jss.2014.04.038)

## How much change can the picture conceal?

- **Liu (2009).** A local wavelet-domain visibility model accounts for luminance, texture and interactions between luminance and chrominance. It helps explain why a strength that works on fabric can become obvious in a flat patch. [Just Noticeable Distortion Model and Its Application in Color Image Watermarking](https://globals.ieice.org/en_transactions/fundamentals/10.1587/transfun.E92.A.563/_p)
- **Lefevre, Alleysson and Carre (2020).** A cone-response model predicts colour discrimination and guides changes to colour pixels. “Blind” in the title concerns watermark detection without the original image. The skill’s blind viewing asks a different question about the appeal of two anonymously presented clips. [A New Blind Color Watermarking Based on a Psychovisual Model](https://link.springer.com/article/10.1186/s13408-020-00094-9)

## How should the result be measured and displayed?

- **Mantiuk et al. (2011).** For a reference/test image pair, HDR-VDP-2 predicts the visibility of differences and perceived quality under specified viewing conditions. Inspect regions the model flags in the decoded moving picture. [HDR-VDP-2 paper and implementation](https://www.cs.ubc.ca/labs/imager/tr/2011/Mantiuk_HDR-VDP-2/)
- **Sharma, Wu and Dalal (2005).** Use their implementation notes and worked test data when calculating CIEDE2000 on corresponding CIELAB samples. The report proposes its own candidate thresholds for a video experiment. [CIEDE2000 paper and supplementary data](https://hajim.rochester.edu/ece/sites/gsharma/ciede2000/)
- **Blender Manual, 4.5 LTS.** The report’s reference version documents input colour spaces, display devices and view transforms. Use it to identify where the report places its protection stage, then check the installed version’s settings against the approved picture. [Blender colour management](https://docs.blender.org/manual/en/4.5/render/color_management.html)

## What if the goal is ownership verification?

- **Sharma et al. (published online in 2023, journal volume in 2024).** This survey compares image watermarking methods for identifying owners and verifying content. It gives context for section 11 of the report if a project needs a mark that can be checked after distribution. [A Review of Image Watermarking for Identity Protection and Verification](https://link.springer.com/article/10.1007/s11042-023-16843-3)
