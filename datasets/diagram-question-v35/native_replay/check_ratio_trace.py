"""Identify exact seed recipes in pilot batches sharing a construction trace label."""
import contextlib
import importlib
import io
import json
import sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
from check_geometry import rings
source=Path(__file__).resolve().parent
bundle=source.parent
sys.path.insert(0,str(bundle/"geometry_replay"))
import generate_full_dataset_Dec12 as gen
rows=[]
for item in json.loads((bundle/"dataset.json").read_text())["items"]:
    if item.get("construction_mode") not in {"new_oblique","bbox_irregular","oblique_irregular"}:continue
    saved=json.loads((bundle/item["graph_path"]).read_text())
    if saved["generation_trace"][0].get("sampling_policy")!="bbox-balanced recursive irregular split":continue
    expected=rings(saved)
    row=dict(item_id=item["item_id"],exact_match=False,same_unlabeled_boundaries=False)
    for module in ("constructive_bbox_ratio_Dec11","constructive_oblique_ratio_Dec11"):
        for tier in ("simple","complex"):
            try:
                with contextlib.redirect_stdout(io.StringIO()),patch.object(gen.DrawGraph,"DrawGraph",lambda *a:None),patch.object(gen.Graph,"smallDist",.04),patch.object(gen.Split,"MIN_AREA_THRESHOLD",.008):
                    m=importlib.import_module(module).make_map(item["diagram_seed"],item["region_count"],tier)
                actual=rings(gen.graph_of(m))
                if set(actual.values())==set(expected.values()):row["same_unlabeled_boundaries"]=True
                if actual==expected:
                    row.update(exact_match=True,module=module,tier=tier)
                    break
            except Exception as exc:row["last_error"]=str(exc)
        if row["exact_match"]:break
    rows.append(row)
(bundle/"ratio_trace_geometry_replay.json").write_text(json.dumps(dict(records=rows),indent=2))
print("Verified",sum(r["exact_match"] for r in rows),"of",len(rows))
