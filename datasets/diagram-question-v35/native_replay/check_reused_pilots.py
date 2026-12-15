"""Compare exact labeled polygons for historical pilot seeds with known constructors."""
import contextlib
import io
import json
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
from check_geometry import rings
import importlib

bundle = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(bundle / "geometry_replay"))
import generate_full_dataset_Dec12 as gen
from constructive_safe_oblique_Dec11 import make_map as oblique
from generate_five_region_HK_dataset_Nov27 import make_map as legacy

rows = []
with tempfile.TemporaryDirectory() as tmp:
    previous = os.getcwd()
    os.chdir(tmp)
    try:
        for item in json.loads((bundle / "dataset.json").read_text())["items"]:
            prov = item["source_provenance"]
            if prov["kind"] != "reused_valid_candidate":
                continue
            historical = prov["source_dataset"].endswith("five_region_HK_dataset_Nov27")
            if not historical and item.get("construction_mode") not in ("new_oblique","oblique_irregular","bbox_irregular"):
                continue
            row = dict(item_id=item["item_id"], exact_match=False)
            try:
                with contextlib.redirect_stdout(io.StringIO()), patch.object(gen.DrawGraph, "DrawGraph", lambda *args: None):
                    if historical:
                        graph = json.loads((bundle / item["graph_path"]).read_text())
                        policy = item.get("sampling_policy") or graph["generation_trace"][0]["sampling_policy"]
                        diagram = legacy(item["diagram_seed"], policy, item["region_count"])
                    else:
                        with patch.object(gen.Graph, "smallDist", .04), patch.object(gen.Split, "MIN_AREA_THRESHOLD", .008):
                            seed, n = item["diagram_seed"], item["region_count"]
                            mode = item["construction_mode"]
                            if mode == "new_oblique":
                                diagram = oblique(seed, n, "complex")
                            else:
                                family = mode.split("_")[0]
                                constructor = importlib.import_module(f"constructive_{family}_ratio_Dec11")
                                tier = "simple" if (seed - 1010000000 - n * 100000) % 5 == 0 else "complex"
                                diagram = constructor.make_map(seed, n, tier)
                graph = json.loads((bundle / item["graph_path"]).read_text())
                row["exact_match"] = rings(gen.graph_of(diagram)) == rings(graph)
            except Exception as exc:
                row["error"] = str(exc)
            rows.append(row)
    finally:
        os.chdir(previous)
(bundle / "reused_pilot_geometry_replay.json").write_text(json.dumps(dict(records=rows), indent=2))
print("Verified", sum(row["exact_match"] for row in rows), "of",len(rows))
