import argparse
import json
import os
import xml.etree.ElementTree as ET
from pathlib import Path

from delivery_inspect import boxes, read_at


FIELDS = ("CaptureGammaEquation", "CaptureColorPrimaries", "CodingEquations")
MAX_XML = 8 * 1024 * 1024


def camera_records(data):
    root = ET.fromstring(data)
    if root.tag.rsplit("}", 1)[-1] != "NonRealTimeMeta":
        return []
    records = []
    for group in root.findall(".//{*}Group[@name='CameraUnitMetadataSet']"):
        values = {name: [] for name in FIELDS}
        for item in group.findall("{*}Item"):
            name, value = item.get("name"), item.get("value")
            if name in values and value and value not in values[name]:
                values[name].append(value)
        records.append(values)
    return records


def inspect(path):
    with path.open("rb") as file:
        size = os.fstat(file.fileno()).st_size
        if path.suffix.lower() == ".xml":
            if size > MAX_XML:
                raise ValueError("Camera XML exceeds the 8 MiB inspection limit")
            return camera_records(file.read())
        records = []
        for kind, start, end in boxes(file, 0, size):
            if kind != b"meta" or read_at(file, start, 4, end) != bytes(4):
                continue
            children = boxes(file, start + 4, end)
            handler = next(((a, b) for tag, a, b in children if tag == b"hdlr"), None)
            if not handler or read_at(file, handler[0] + 8, 4, handler[1]) != b"nrtm":
                continue
            for tag, payload, stop in boxes(file, start + 4, end):
                if tag != b"xml " or read_at(file, payload, 4, stop) != bytes(4):
                    continue
                length = stop - payload - 4
                if length > MAX_XML:
                    raise ValueError("Camera XML exceeds the 8 MiB inspection limit")
                records.extend(camera_records(read_at(file, payload + 4, length, stop).rstrip(b"\0")))
        return records


def main():
    parser = argparse.ArgumentParser(description="Read Sony capture fields from an XAVC MP4 or NonRealTimeMeta XML")
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    try:
        records = inspect(args.file)
    except (OSError, ValueError, ET.ParseError) as error:
        parser.exit(2, f"{args.file}: {error}\n")
    print(json.dumps({"file": str(args.file), "camera_records": records}, indent=2))


if __name__ == "__main__":
    main()
