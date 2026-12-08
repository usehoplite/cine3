import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from openroto.core.models import ModelPreset, PointLabel, PointPrompt, TrackingDirection
from openroto.inference.sam2_engine import Sam2Engine


def main():
    parser = argparse.ArgumentParser(description="Track a subject through a zero-based eight-digit PNG plate sequence")
    parser.add_argument("plate", type=Path)
    parser.add_argument("mattes", type=Path, help="new directory for grayscale PNG masks")
    parser.add_argument("--include", nargs=3, action="append", required=True, metavar=("FRAME", "X", "Y"))
    parser.add_argument("--exclude", nargs=3, action="append", default=[], metavar=("FRAME", "X", "Y"))
    args = parser.parse_args()

    frames = sorted(args.plate.glob("*.png"))
    if not frames or any(frame.name != f"{index:08d}.png" for index, frame in enumerate(frames)):
        parser.error("expected consecutive plate frames from 00000000.png")
    if args.mattes.exists():
        parser.error(f"choose a new matte directory: {args.mattes}")

    prompts = {}
    try:
        for label, points in [(PointLabel.POSITIVE, args.include), (PointLabel.NEGATIVE, args.exclude)]:
            for index, x, y in points:
                point = PointPrompt(int(index), float(x), float(y), label)
                if point.frame >= len(frames):
                    parser.error(f"frame {point.frame} is outside the plate")
                prompts.setdefault(point.frame, []).append(point)
    except ValueError as error:
        parser.error(str(error))
    for index, points in prompts.items():
        if not any(point.label == PointLabel.POSITIVE for point in points):
            parser.error(f"add an include point on frame {index}")

    args.mattes.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.mattes.parent) as temporary:
        staged = Path(temporary) / "plate"
        staged.mkdir()
        for frame in frames:
            (staged / frame.name).symlink_to(frame.resolve())
        masks = Path(temporary) / "masks"
        engine = Sam2Engine(staged, masks)
        direction = TrackingDirection.FORWARD if min(prompts) == 0 else TrackingDirection.BOTH
        engine.track(prompts, len(frames), ModelPreset.FAST, direction)
        masks.rename(args.mattes)
