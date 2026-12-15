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
    sys.path[:0]=[str(bundle/'geometry_replay'),str(bundle/'replay_inputs')]
    from resolve import ReplayInputs
    resolver=ReplayInputs(bundle/'replay_inputs')
    import generate_full_dataset_Dec12 as gen
    items=json.loads((bundle/'dataset.json').read_text())['items']
    rows=[]
    for original in items:
        x=resolver.resolve(original)
        prov=x.get('source_provenance',{})
        params=prov.get('construction_parameters',{})
        mode=prov.get('constructor')
        if prov.get('kind')!='new_native' or params.get('map_index',0)%5!=3 or '.' in str(mode) or str(mode).startswith('certified_'):continue
        seed=x['diagram_seed'];n=params['n'];tier=params['tier'];index=params['map_index']
        row={'item_id':x['item_id'],'constructor':mode}
        try:
            with contextlib.redirect_stdout(io.StringIO()),patch.object(gen.DrawGraph,'DrawGraph',lambda *args:None),patch.object(gen.Graph,'smallDist',.04),patch.object(gen.Split,'MIN_AREA_THRESHOLD',.008):
                m,reconstructed=gen.directed(seed,n,tier,params['selected_task_request'],index)
            row['reconstructed_mode']=reconstructed
            row['exact_match']=rings(gen.graph_of(m))==rings(json.loads((bundle/x['graph_path']).read_text()))
        except Exception as err:
            row.update(exact_match=False,error=str(err))
        rows.append(row)
        if len(rows)%250==0:print('Checked',len(rows),'exact',sum(y['exact_match'] for y in rows),flush=True)
    output.write_text(json.dumps(dict(checked=len(rows),exact_matches=sum(y['exact_match'] for y in rows),dataset_items=len(items),records=rows),indent=2))
    print('Complete',len(rows),sum(y['exact_match'] for y in rows),flush=True)
if __name__=='__main__':
    bundle=Path(__file__).resolve().parents[1]
    run(bundle,bundle/'directed_geometry_replay.json')
