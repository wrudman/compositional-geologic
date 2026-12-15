"""Materialize verified PNGs at the paths specified in dataset.json."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from verify import render, label_point, Graph
from replay_glyph_search_Dec14 import label_point as glyph

PLACEMENTS = {
    "recorded": None,
    "clear": label_point,
    "native": Graph.LetterPointFace,
    "exhaustive_glyph": glyph,
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def materialize(item, recipe):
    target = ROOT / item["diagram_path"]
    expected = item["file_sha256"]["diagram_path"]
    if target.exists() and digest(target.read_bytes()) == expected:
        return False
    graph_bytes = (ROOT / item["graph_path"]).read_bytes()
    if digest(graph_bytes) != item["file_sha256"]["graph_path"]:
        raise ValueError("Stored graph checksum mismatch")
    actual = render(item, json.loads(graph_bytes), PLACEMENTS[recipe])
    if actual != expected:
        raise ValueError("PNG checksum mismatch. Check the reference font and rendering environment in the README.")
    target.parent.mkdir(parents=True, exist_ok=True)
    # Publish only complete, verified files, including when concurrent runs overlap.
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as output:
        partial = Path(output.name)
        try:
            output.write(Path("Attempt1_color.png").read_bytes())
            output.close()
            os.replace(partial, target)
        finally:
            partial.unlink(missing_ok=True)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, help="Process only the first N records")
    parser.add_argument("--font", type=Path, help="Path to the reference Arial Bold TTF")
    args = parser.parse_args()
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be positive")
    if args.font:
        font = args.font.resolve(strict=True)
        reference = json.loads((HERE / "environment.json").read_text())
        if digest(font.read_bytes()) != reference["font_sha256"]:
            parser.error("Font file differs from the recorded reference font")
        os.environ["DIAGRAM_RENDER_FONT"] = str(font)
    items = json.loads((ROOT / "dataset.json").read_text())["items"][:args.limit]
    recipes = {r["item_id"]: r["recipe"] for r in json.loads((ROOT / "png_replay_full.json").read_text()) if r["match"]}
    written = 0
    with tempfile.TemporaryDirectory() as work:
        previous = Path.cwd()
        try:
            os.chdir(work)
            for index, item in enumerate(items, 1):
                try:
                    written += materialize(item, recipes[item["item_id"]])
                except (ValueError, OSError, KeyError) as exc:
                    raise SystemExit(f'{item["item_id"]}: {exc}') from exc
                if index % 100 == 0:
                    print(f"Verified {index}/{len(items)}", flush=True)
        finally:
            os.chdir(previous)
    print(f"Verified {len(items)} PNGs: {written} written, {len(items)-written} already present.")


if __name__ == "__main__":
    main()
