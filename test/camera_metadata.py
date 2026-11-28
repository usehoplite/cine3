import json
import struct
import subprocess
import sys
import tempfile
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "lib/camera_metadata.py"


def box(kind, data):
    return struct.pack(">I4s", 8 + len(data), kind) + data


def inspect(path):
    result = subprocess.run([sys.executable, SCRIPT, path], capture_output=True, check=True)
    return json.loads(result.stdout)["camera_records"]


def exercise(directory):
    xml = b"""<NonRealTimeMeta xmlns="urn:schemas-professionalDisc:nonRealTimeMeta:ver.2.20">
      <AcquisitionRecord><Group name="CameraUnitMetadataSet">
        <Item name="CaptureGammaEquation" value="s-log3-cine"/>
        <Item name="CaptureColorPrimaries" value="s-gamut3-cine"/>
        <Item name="CodingEquations" value="rec709"/>
      </Group></AcquisitionRecord></NonRealTimeMeta>"""
    expected = [{"CaptureGammaEquation": ["s-log3-cine"], "CaptureColorPrimaries": ["s-gamut3-cine"],
                 "CodingEquations": ["rec709"]}]
    clip = directory / "sample XAVC.MP4"
    image_data = box(b"mdat", xml)
    clip.write_bytes(image_data)
    assert inspect(clip) == []
    handler = box(b"hdlr", bytes(8) + b"nrtm" + bytes(12))
    xml_box = box(b"xml ", bytes(4) + xml + b"\0")
    clip.write_bytes(image_data + box(b"meta", bytes(4) + handler + xml_box))
    assert inspect(clip) == expected

    sidecar = directory / "sampleM01.XML"
    sidecar.write_bytes(xml)
    assert inspect(sidecar) == expected
    sidecar.write_bytes(xml.replace(b'name="CaptureGammaEquation"', b'name="Other"')
                        .replace(b"</Group>", b'<Item name="CodingEquations" value="rec601"/></Group>'))
    record, = inspect(sidecar)
    assert record["CaptureGammaEquation"] == []
    assert record["CodingEquations"] == ["rec709", "rec601"]
    clip.write_bytes(box(b"meta", bytes(4) + handler + xml_box)[:-1])
    result = subprocess.run([sys.executable, SCRIPT, clip], capture_output=True)
    assert result.returncode == 2 and b"Invalid" in result.stderr


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temporary:
        exercise(Path(temporary))
