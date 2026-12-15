"""Recover legacy background-face decisions and verify a second run using those decisions."""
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
sys.path.insert(0,str(bundle/'geometry_replay'))
import generate_full_dataset_Dec12 as gen
import generate_crossed_N_pilot_Dec05 as crossed
import generate_fixed_N_pilot_Dec04 as fixed
import constructive_C059_cross_Dec04 as original
items=json.loads((bundle/'dataset.json').read_text())['items']
attempts=json.loads((bundle/'native_replay/pilot_attempts.json').read_text())
source=Path(original.__file__).read_text()
old='fs=[f for f in bg if f in Split.faces and f.area>.03]'
assert source.count(old)==1
module=types.ModuleType(original.__name__)
lookup="f=fs[int(rng.choice(len(fs),p=np.array([f.area for f in fs])/sum(f.area for f in fs)))]"
assert source.count(lookup)==1
exec(compile(source.replace(lookup,lookup+";f=choose(fs,f)"),original.__file__,'exec'),module.__dict__)

def on_boundary(f, point):
    x,y=point
    for edge in f.edges:
        a,b=edge.tail.p,edge.head.p
        dx,dy=b.x-a.x,b.y-a.y
        if abs(dx*(y-a.y)-dy*(x-a.x))<1e-9 and (x-a.x)*(x-b.x)+(y-a.y)*(y-b.y)<=1e-10:
            return True
    return False

def generate():
    with contextlib.redirect_stdout(io.StringIO()),patch.dict(sys.modules,{original.__name__:module}),patch.object(gen.DrawGraph,'DrawGraph',lambda*a:None),patch.object(gen.Graph,'smallDist',.04),patch.object(gen.Split,'MIN_AREA_THRESHOLD',.008):
        return constructor(*args)[0]
rows=[]
inputs=json.loads((bundle/'native_replay'/'union_decision_replay_inputs.json').read_text())
for item in items:
    if item['item_id'] not in inputs:continue
    if not (item.get('construction_mode') or '').startswith('directed_union_'):continue
    mid=item['item_id']
    req=item['source_provenance'].get('construction_parameters',{})
    r=attempts.get(mid)
    if r:
        args=[r['condition_id'],r['property_level'],r['feature_level']]
        constructor=fixed.constructor
        if r['run']=='crossed_N_pilot_Dec05':
            args.append(r['planned_N'])
            constructor=crossed.constructor
        args.extend([r['seed'],r['index'],None])
    elif req:
        constructor=gen.directed
        args=[item['diagram_seed'],req['n'],req['tier'],req['selected_task_request'],req['map_index']]
    else:continue
    expected=rings(json.loads((bundle/item['graph_path']).read_text()))
    row=dict(item_id=mid,exact_match=False)
    choices=iter(inputs[mid])
    def replay(fs,default):
        face_id=next(choices)
        return next(f for f in fs if f.num==face_id)
    module.choose=replay
    try:
        m=generate()
        row['exact_match']=rings(gen.graph_of(m))==expected and next(choices,None) is None
    except Exception as exc:
        row['error']=str(exc)
    rows.append(row)
(bundle/'union_decision_replay.json').write_text(json.dumps(dict(records=rows),indent=2))
print('Verified',sum(r['exact_match'] for r in rows),'of',len(rows))
