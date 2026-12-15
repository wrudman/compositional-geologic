"""Verify candidate replay settings against the archived geometry of early pilot maps."""
import contextlib
import io
import json
import sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
from check_geometry import rings

bundle = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(bundle/"geometry_replay"))
import generate_full_dataset_Dec12 as gen
from generate_five_region_HK_dataset_Nov27 import make_map

rows = []
for item in json.loads((bundle/"dataset.json").read_text())["items"]:
    provenance=item["source_provenance"]
    while "original_provenance" in provenance:
        provenance=provenance["original_provenance"]
    if provenance.get("kind")!="reused_valid_candidate":
        continue
    expected=json.loads((bundle/item["graph_path"]).read_text())
    trace=expected.get("generation_trace") or []
    mode=trace[0].get("sampling_policy") if trace else None
    if mode not in {"straight","one_bend","two_bends","three_bends","high_path","protected","global_simple","global_complex","global_complex_early"}:
        continue
    row=dict(item_id=item["item_id"],exact_match=False,mode=mode)
    for distance,area,guard in [(gen.Graph.smallDist,gen.Split.MIN_AREA_THRESHOLD,False),(.04,.02,False),(.04,.008,False),(.04,.008,True)]:
        try:
            with contextlib.redirect_stdout(io.StringIO()),patch.object(gen.DrawGraph,"DrawGraph",lambda *a:None),patch.object(gen.Graph,"smallDist",distance),patch.object(gen.Split,"MIN_AREA_THRESHOLD",area), (gen.transactions() if guard else contextlib.nullcontext()):
                m=make_map(item["diagram_seed"],mode,item["region_count"])
            if rings(gen.graph_of(m))==rings(expected):
                row.update(exact_match=True,small_distance=distance,minimum_area=area,transactions=guard)
                break
        except Exception as exc:
            row["last_error"]=str(exc)
    rows.append(row)
(bundle/"legacy_policy_replay.json").write_text(json.dumps(dict(records=rows),indent=2))
print("Verified",sum(r["exact_match"] for r in rows),"of",len(rows))
