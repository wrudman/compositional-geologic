"""Rebuild pilot polygons with the per-cut EE/EEPath decisions in their original trace."""
import contextlib
import io
import json
import sys
import types
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
from check_geometry import rings
bundle=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(bundle/"geometry_replay"))
import generate_full_dataset_Dec12 as gen
import constructive_bbox_ratio_Dec11 as bbox
import constructive_oblique_ratio_Dec11 as oblique
rows=[]
for item in json.loads((bundle/"dataset.json").read_text())["items"]:
    if item.get("construction_mode")!="bbox_irregular":continue
    saved=json.loads((bundle/item["graph_path"]).read_text())
    types_by_step=[t["split_type"] for t in saved["generation_trace"]]
    row=dict(item_id=item["item_id"],exact_match=False)
    for impl in (bbox,oblique):
        for threshold in (20, 8, 0, 240):
            src=Path(impl.__file__).read_text()
            src=src.replace("if attempt<20",f"if attempt<{threshold}").replace("if split_background(f,path=path):","if split_background(f,path=decisions[len(B.generation_trace)]=='EEPath'):")
            mod=types.ModuleType("trace_replay")
            exec(compile(src,impl.__file__,"exec"),mod.__dict__)
            mod.decisions=types_by_step
            try:
                with contextlib.redirect_stdout(io.StringIO()),patch.object(gen.DrawGraph,"DrawGraph",lambda *a:None),patch.object(gen.Graph,"smallDist",.04),patch.object(gen.Split,"MIN_AREA_THRESHOLD",.008):
                    diagram=mod.make_map(item["diagram_seed"],item["region_count"],"complex")
                if rings(gen.graph_of(diagram))==rings(saved):
                    row.update(exact_match=True,constructor=impl.__name__,threshold=threshold,split_decisions=types_by_step)
                    break
            except Exception as exc:row["last_error"]=str(exc)
        if row["exact_match"]:break
    rows.append(row)
(bundle/"bbox_trace_replay.json").write_text(json.dumps(dict(records=rows),indent=2))
print("Verified",sum(r["exact_match"] for r in rows),"of",len(rows))
