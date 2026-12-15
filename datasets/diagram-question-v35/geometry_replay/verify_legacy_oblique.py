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
    sys.path.insert(0,str(bundle/'geometry_replay'))
    import generate_full_dataset_Dec12 as gen
    items=json.loads((bundle/'dataset.json').read_text())['items']
    rows=[]
    for x in items:
        prov=x.get('source_provenance',{})
        params=prov.get('construction_parameters',{})
        mode=prov.get('constructor')
        if prov.get('kind')!='new_native' or mode not in ('independent_straight','independent_oblique','native_mixed_topology') or 'map_index' not in params:continue
        if params.get('context_index')!=3771 or mode!='independent_oblique':continue
        seed=x['diagram_seed'];n=params['n'];tier=params['tier'];index=params['map_index']
        row={'item_id':x['item_id'],'constructor':mode}
        try:
            with contextlib.redirect_stdout(io.StringIO()),patch.object(gen.DrawGraph,'DrawGraph',lambda *args:None),patch.object(gen.Graph,'smallDist',.04),patch.object(gen.Split,'MIN_AREA_THRESHOLD',.008):
                if mode=='native_mixed_topology':
                    with gen.transactions():m=gen.make_map(seed,'protected' if tier=='simple' else 'global_complex',n)
                else:
                    prob=.8 if tier=='complex' else (0 if index//5%4==2 else .17)
                    m=gen.oblique(seed,n,'complex' if prob else 'simple',path_probability=prob)
            row['exact_match']=rings(gen.graph_of(m))==rings(json.loads((bundle/x['graph_path']).read_text()))
        except Exception as err:
            row.update(exact_match=False,error=str(err))
        rows.append(row)
        if len(rows)%250==0:print('Checked',len(rows),'exact',sum(y['exact_match'] for y in rows),flush=True)
    output.write_text(json.dumps(dict(checked=len(rows),exact_matches=sum(y['exact_match'] for y in rows),dataset_items=len(items),records=rows),indent=2))
    print('Complete',len(rows),sum(y['exact_match'] for y in rows),flush=True)
if __name__=='__main__':
    bundle=Path(__file__).resolve().parents[1]
    run(bundle,bundle/'legacy_oblique_replay.json')
