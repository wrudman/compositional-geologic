"""Test explicit face ordering for the legacy union constructor's unordered pool."""
import contextlib
import io
import json
import sys
import types
from pathlib import Path
from unittest.mock import patch
from check_geometry import rings

bundle=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(bundle/'generator'))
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
exec(compile(source.replace(old,'fs=sorted((f for f in bg if f in Split.faces and f.area>.03),key=face_order)'),original.__file__,'exec'),module.__dict__)
rows=[]
for item in items:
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
    for order in ('id','reverse_id','area','reverse_area'):
        def key(face):
            return (face.area,face.num) if order=='area' else (-face.area,face.num) if order=='reverse_area' else face.num if order=='id' else -face.num
        module.face_order=key
        try:
            with contextlib.redirect_stdout(io.StringIO()),patch.dict(sys.modules,{original.__name__:module}),patch.object(gen.DrawGraph,'DrawGraph',lambda*a:None),patch.object(gen.Graph,'smallDist',.04),patch.object(gen.Split,'MIN_AREA_THRESHOLD',.008):
                m,_=constructor(*args)
            if rings(gen.graph_of(m))==expected:
                row.update(exact_match=True,replay_order=order)
                break
        except Exception as exc:row['last_error']=str(exc)
    rows.append(row)
(bundle/'union_order_replay.json').write_text(json.dumps(dict(records=rows),indent=2))
print('Verified',sum(r['exact_match'] for r in rows),'of',len(rows))
