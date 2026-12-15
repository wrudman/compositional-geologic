"""Replay baseline constructor seeds using only the review ZIP and compare labeled polygons."""
import argparse, collections, contextlib, io, json, sys, tempfile, zipfile
from pathlib import Path
from unittest.mock import patch

def rings(graph):
    points={v['id']:(v['x'],v['y']) for v in graph['vertices']}
    result={}
    for face in graph['regions']:
        ring=tuple(points[i] for i in face['vertex_ids'])
        rotations=[r[j:]+r[:j] for r in (ring,ring[::-1]) for j in range(len(ring))]
        result[face['label']]=min(rotations)
    return result

def run(bundle,output):
    import importlib
    sys.path[:0]=[str(bundle/'adaptive_replay'),str(bundle/'geometry_replay')]
    import generate_full_dataset_Dec12 as gen
    seeds=json.loads((bundle/'adaptive_replay/prototype_seeds.json').read_text())
    items=json.loads((bundle/'dataset.json').read_text())['items']
    rows=[]
    for x in items:
        prov=x.get('source_provenance',{})
        params=prov.get('construction_parameters',{})
        mode=prov.get('constructor')
        if prov.get('kind')!='new_native':continue
        seed=x['diagram_seed'];proto=seeds.get(str(seed),{})
        module=proto.get('module',str(mode).split('.')[0])
        if module not in ('adaptive_vertex_map_v6_Dec13','adaptive_vertex_map_v7_Dec13'):continue
        topology=proto.get('topology') or params.get('topology') or x.get('construction_mode','').removeprefix('adaptive_native_')
        row=dict(item_id=x['item_id'],module=module,topology=topology,diagram_seed=seed)
        try:
            with contextlib.redirect_stdout(io.StringIO()),patch.object(gen.DrawGraph,'DrawGraph',lambda *args:None),patch.object(gen.Graph,'smallDist',.04),patch.object(gen.Split,'MIN_AREA_THRESHOLD',.008):
                m=importlib.import_module(module).make_map(seed,params['n'],params['tier'],topology)
            row['exact_match']=rings(gen.graph_of(m))==rings(json.loads((bundle/x['graph_path']).read_text()))
        except Exception as err:
            row.update(exact_match=False,error=str(err))
        rows.append(row)
        if len(rows)%250==0:print('Checked',len(rows),'exact',sum(y['exact_match'] for y in rows),flush=True)
    output.write_text(json.dumps(dict(checked=len(rows),exact_matches=sum(y['exact_match'] for y in rows),dataset_items=len(items),records=rows),indent=2))
    print('Complete',len(rows),sum(y['exact_match'] for y in rows),flush=True)
if __name__=='__main__':
    bundle=Path(__file__).resolve().parents[1]
    run(bundle,bundle/'adaptive_geometry_replay.json')
