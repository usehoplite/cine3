# Cine3 camera configuration

The config uses the OCIO v1 file format so the same bundle loads in OCIO 1 and 2. The reference space is ACES2065-1. The working space is ACEScg. The camera transforms cover Sony S-Log3 in S-Gamut3.Cine or S-Gamut3, ARRI LogC3 at EI 800 in ARRI Wide Gamut, and Panasonic V-Log in V-Gamut.

The color-space transforms and LUTs come from the ACES 1.2 configuration at revision `3af87f1d70ca3ea2a19cfd431b80de8014a00763`. Cine3 selects the camera, working, utility and Rec.709 output spaces, sets the roles and display views, and names the sRGB texture and Rec.709 camera encodings `sRGB` and `Rec709` for Natron's readers and writers. The LUTs retain their upstream sampling and precision. [Source configuration and LUTs](https://github.com/colour-science/OpenColorIO-Configs/tree/3af87f1d70ca3ea2a19cfd431b80de8014a00763/aces_1.2) · [License](LICENSE.md)

Use `Output - Rec.709` for the ACES rendering and output transform to a dim-surround, 100-nit Rec.709 display. Use `Utility - Rec.709 - Display` for conversion from ACEScg to Rec.709 primaries with a display transfer after applying a separate tone curve. `Utility - Linear - sRGB` provides scene-linear Rec.709 primaries. [Shot setup and verification](../references/color-management.md)
