"""Replay original native generators for selected items whose question changed."""
import contextlib
import importlib
import io
import json
import sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
from check_geometry import rings

bundle = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(bundle/"geometry_replay"), str(bundle/"adaptive_replay")]
import generate_full_dataset_Dec12 as gen

sys.path.insert(0,str(bundle/"replay_inputs"))
from resolve import ReplayInputs
resolver=ReplayInputs(bundle/"replay_inputs")
rows = []
for item in json.loads((bundle/"dataset.json").read_text())["items"]:
    item = resolver.resolve(item)
    provenance = item["source_provenance"]
    if "original_provenance" not in provenance:
        continue
    while "original_provenance" in provenance:
        provenance = provenance["original_provenance"]
    params = provenance.get("construction_parameters", {})
    mode = provenance.get("constructor") or ""
    if not params or not ("adaptive_vertex_map" in mode or mode.startswith("independent_") or mode == "native_mixed_topology" or mode.startswith("directed_")):
        continue
    seed, n, tier = item["diagram_seed"], params["n"], params["tier"]
    index = params["map_index"]
    row = dict(item_id=item["item_id"], exact_match=False)
    try:
        with contextlib.redirect_stdout(io.StringIO()), patch.object(gen.DrawGraph, "DrawGraph", lambda *a: None), patch.object(gen.Graph, "smallDist", .04), patch.object(gen.Split, "MIN_AREA_THRESHOLD", .008):
            if "adaptive_vertex_map" in mode:
                module = mode.split(".")[0]
                if module == "adaptive_vertex_map_v6_Dec13" and params.get("context_index") == 3350:
                    module = "adaptive_v6_worker_revision"
                m = importlib.import_module(module).make_map(seed,n,tier,params["topology"])
            elif mode.startswith("independent_"):
                prob = (.85 if n<=8 else .72 if n<=14 else .78) if tier=="complex" else (.20 if index%3==0 else 0.)
                m = gen.oblique(seed,n,"complex" if prob else "simple",path_probability=prob)
            elif mode == "native_mixed_topology":
                with gen.transactions():
                    m = gen.make_map(seed,"protected" if tier=="simple" else "global_complex",n)
            else:
                m,_ = gen.directed(seed,n,tier,params["selected_task_request"],index)
        row["exact_match"] = rings(gen.graph_of(m)) == rings(json.loads((bundle/item["graph_path"]).read_text()))
    except Exception as exc:
        row["error"] = str(exc)
    rows.append(row)
(bundle/"inherited_geometry_replay.json").write_text(json.dumps(dict(records=rows),indent=2))
print("Verified",sum(row["exact_match"] for row in rows),"of",len(rows))
