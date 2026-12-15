"""Replay documented seed-specific construction calls from the November and December pilots."""
import contextlib
import importlib
import io
import json
import sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
from check_geometry import rings
bundle=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(bundle/"geometry_replay"))
import generate_full_dataset_Dec12 as gen
rows=[]
for x in json.loads((bundle/"dataset.json").read_text())["items"]:
    seed=x["diagram_seed"]
    n=x["region_count"]
    tier="complex" if seed%100000>=10000 else "simple"
    registry={
      1010800142:("constructive_ratio_trial_Dec10","make_map",(n,"complex",3)),
      1010800207:("constructive_ratio_trial_Dec10","make_map",(n,"complex",3)),
      1212424274:("constructive_C100_ratio25_Dec11","make_map",(n,2)),
      1211827307:("constructive_C100_ratio25_Dec11","make_map",(n,2)),
      1213025698:("constructive_C043_ratio25_Dec11","make_map",(n,"complex")),
      1211827975:("constructive_C043_ratio25_Dec11","make_map",(n,"complex")),
      1211827991:("constructive_C043_ratio25_Dec11","make_map",(n,"complex")),
      1211828031:("constructive_C021_triangle_ratio25_Dec11","make_map",(n,)),
      306010000:("constructive_C079_distractor_Nov27","make_map",()),
      470000018:("constructive_missing_ranges_Dec03","star_contacts",()),
      507060000:("constructive_C098_distributed_Dec03","make_map",(n,)),
      507061001:("constructive_C098_interior_six_Dec03","make_map",(n,)),
      517007040:("search_C057_seven_directed_Dec04","grow",(7,"simple")),
      526000006:("constructive_C098_interior_six_Dec03","make_map",(n,)),
      526000007:("constructive_C098_interior_six_Dec03","make_map",(n,)),
      525010012:("constructive_C098_interior_six_Dec03","make_map",(n,)),
      461000002:("constructive_C092_split_Nov27","make_map",("two_bends",n,2)),
      476000000:("generate_C008_irregular_Dec03","build",(n,)),
      510070004:("constructive_C107_seven_Dec03","make_map",(n,)),
      510071024:("constructive_C107_seven_Dec03","make_map",(n,)),
      529000004:("constructive_C100_six_Dec04","make_map",(16,"simple")),
      530000000:("constructive_C100_six_Dec04","make_map",(16,"simple",4)),
      538000000:("constructive_C038_internal_Dec04","make_map",("Yes",)),
      532010092:("constructive_C121_six_Dec04","make_map",(tier,n)),
      518000004:("constructive_C059_cross_Dec04","make_map",(x["property_level"],x["feature_level"],tier,n)),
      518000046:("constructive_C059_cross_Dec04","make_map",(x["property_level"],x["feature_level"],tier,n)),
    }
    if seed not in registry:continue
    module,func,args=registry[seed];row=dict(item_id=x["item_id"],exact_match=False)
    try:
        with contextlib.ExitStack() as stack:
            stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
            stack.enter_context(patch.object(gen.DrawGraph,"DrawGraph",lambda *a:None))
            if seed==517007040:
                stack.enter_context(patch.object(gen.Graph,'smallDist',.035))
                stack.enter_context(patch.object(gen.Split,'MIN_AREA_THRESHOLD',.02))
            if seed>=518000000:
                stack.enter_context(patch.object(gen.Graph,"smallDist",.04))
                stack.enter_context(patch.object(gen.Split,"MIN_AREA_THRESHOLD",.008 if tier=="complex" or seed>=1000000000 else .02))
            m=getattr(importlib.import_module(module),func)(seed,*args)
            if func=="build":m=m[0]
        row["exact_match"]=rings(gen.graph_of(m))==rings(json.loads((bundle/x["graph_path"]).read_text()))
    except Exception as exc:row["error"]=str(exc)
    rows.append(row)
(bundle/"special_pilot_geometry_replay.json").write_text(json.dumps(dict(records=rows),indent=2))
print("Verified",sum(r["exact_match"] for r in rows),"of",len(rows))
