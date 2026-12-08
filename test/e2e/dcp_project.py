import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path


with tempfile.TemporaryDirectory(dir="progress") as directory:
    master = Path(directory, "flat master.mov").resolve()
    project = Path(directory, "editable project")
    subprocess.run([
        "ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=gray:s=1998x1080:r=24",
        "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", "0.25", "-c:v", "prores_ks",
        "-profile:v", "4", "-pix_fmt", "yuv444p12le", "-c:a", "pcm_s24le", master,
    ], check=True, timeout=60)
    subprocess.run([
        sys.executable, ".cine3/dcp_project.py", "2k-flat", master, project,
        "--name", "Flat proof", "--kind", "TST", "--input-colour", "rec1886",
    ], check=True, timeout=120)
    film = ET.parse(project / "metadata.xml")
    assert film.findtext("Name") == "Flat proof"
    assert film.findtext("VideoFrameRate") == "24"
    assert str(master) in [path.text for path in film.findall(".//Path")]
