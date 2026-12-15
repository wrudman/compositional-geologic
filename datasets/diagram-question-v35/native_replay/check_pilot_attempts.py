"""Replay the retained input records from the fixed-N pilot runs."""
import contextlib
import io
import json
import sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
from check_geometry import rings

source = Path(__file__).resolve().parent
bundle = source.parent
sys.path.insert(0,str(bundle/"geometry_replay"))
import generate_full_dataset_Dec12 as gen
import generate_crossed_N_pilot_Dec05 as crossed
import generate_fixed_N_pilot_Dec04 as fixed

items = {x["item_id"]:x for x in json.loads((bundle/"dataset.json").read_text())["items"]}
rows=[]
for mid,r in json.loads((source/"pilot_attempts.json").read_text()).items():
    item=items[mid]
    row=dict(item_id=mid,exact_match=False)
    try:
        args=[r["condition_id"],r["property_level"],r["feature_level"]]
        constructor=fixed.constructor
        if r["run"]=="crossed_N_pilot_Dec05":
            args.append(r["planned_N"])
            constructor=crossed.constructor
        args.extend((r["seed"],r["index"],None))
        with contextlib.redirect_stdout(io.StringIO()),patch.object(gen.DrawGraph,"DrawGraph",lambda *a:None),patch.object(gen.Graph,"smallDist",.04),patch.object(gen.Split,"MIN_AREA_THRESHOLD",.008):
            diagram,mode=constructor(*args)
        row["exact_match"]=rings(gen.graph_of(diagram))==rings(json.loads((bundle/item["graph_path"]).read_text()))
        row["mode"]=mode
    except Exception as exc:
        row["error"]=str(exc)
    rows.append(row)
(bundle/"pilot_attempt_geometry_replay.json").write_text(json.dumps(dict(records=rows),indent=2))
print("Verified",sum(r["exact_match"] for r in rows),"of",len(rows))
