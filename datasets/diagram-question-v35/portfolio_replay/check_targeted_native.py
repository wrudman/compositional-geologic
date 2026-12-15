"""Check labeled polygon replay for historical protected-core and chain constructors."""
import contextlib, io, json, sys
from pathlib import Path
from unittest.mock import patch
bundle = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(bundle/'geometry_replay'),str(bundle/'native_replay')]
sys.path.insert(0,str(bundle/'replay_inputs'))
from resolve import ReplayInputs
resolver=ReplayInputs(bundle/'replay_inputs')
import generate_full_dataset_Dec12 as gen
from check_geometry import rings
directory = Path(__file__).resolve().parent
items=json.loads((bundle/'dataset.json').read_text())['items']
rows=[]
for version in directory.iterdir():
    if not version.is_dir() or len(version.name)!=64:continue
    sys.path.insert(0,str(version))
    for module in version.glob('*.py'):sys.modules.pop(module.stem,None)
    import targeted_native_Dec13 as portfolio
    import hashlib
    expected_hash = hashlib.sha256(Path(portfolio.__file__).read_bytes()).hexdigest()
    for original in items:
        item=resolver.resolve(original)
        if item.get('sampling_source_sha256',{}).get('targeted_native_Dec13.py')!=expected_hash or item.get('construction_mode') not in ('controlled_line_edge_contacts','variable_junction_core','remote_crossing_core','two_neighbor_line_core'):continue
        params=item['source_provenance'].get('construction_parameters',{})
        if 'selected_task_request' not in params:continue
        row=dict(item_id=item['item_id'],exact_match=False)
        try:
            with contextlib.redirect_stdout(io.StringIO()),patch.object(gen.DrawGraph,'DrawGraph',lambda *a:None),patch.object(gen.Graph,'smallDist',.04),patch.object(gen.Split,'MIN_AREA_THRESHOLD',.008):
                m,_=portfolio.constructor(item['diagram_seed'],params['n'],params['tier'],params['selected_task_request'],params['map_index'],gen.directed)
            row['exact_match']=rings(gen.graph_of(m))==rings(json.loads((bundle/item['graph_path']).read_text()))
        except Exception as exc:row['error']=str(exc)
        rows.append(row)
    sys.path.remove(str(version))
(bundle/'targeted_native_geometry_replay.json').write_text(json.dumps(dict(records=rows),indent=2))
print('Verified',sum(r['exact_match'] for r in rows),'of',len(rows))
