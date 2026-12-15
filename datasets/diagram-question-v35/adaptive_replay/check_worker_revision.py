"""Replay diagrams attributed to the recorded adaptive v6 worker revision."""
import contextlib
import hashlib
import io
import json
import sys
from pathlib import Path
from unittest.mock import patch

bundle = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(Path(__file__).resolve().parent), str(bundle / "geometry_replay"), str(bundle / "native_replay")]
import generate_full_dataset_Dec12 as generator
import adaptive_v6_worker_revision as worker
from check_geometry import rings

revision = hashlib.sha256(Path(worker.__file__).read_bytes()).hexdigest()
records = []
for item in json.loads((bundle / "dataset.json").read_text())["items"]:
    metadata = item["source_provenance"]
    params = metadata.get("construction_parameters", {})
    if params.get("context_index") != 3350 or item.get("sampling_source_sha256", {}).get("adaptive_vertex_map_v6_Dec13.py") != revision:
        continue
    row = dict(item_id=item["item_id"], exact_match=False)
    try:
        with contextlib.redirect_stdout(io.StringIO()), patch.object(generator.DrawGraph, "DrawGraph", lambda *args: None), patch.object(generator.Graph, "smallDist", .04), patch.object(generator.Split, "MIN_AREA_THRESHOLD", .008):
            diagram = worker.make_map(item["diagram_seed"], params["n"], params["tier"], params["topology"])
        original = json.loads((bundle / item["graph_path"]).read_text())
        row["exact_match"] = rings(generator.graph_of(diagram)) == rings(original)
    except Exception as exc:
        row["error"] = str(exc)
    records.append(row)
(bundle / "adaptive_worker_revision_replay.json").write_text(json.dumps(dict(records=records), indent=2))
print("Verified", sum(r["exact_match"] for r in records), "of", len(records))
