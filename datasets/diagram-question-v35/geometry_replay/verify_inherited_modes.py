"""Rebuild archived native maps whose final question was selected separately."""
import contextlib
import io
import json
import sys
from pathlib import Path
from unittest.mock import patch

kit = Path(__file__).resolve().parent
sys.path.insert(0, str(kit))
import generate_full_dataset_Dec12 as gen
from verify_baseline import rings

bundle = kit.parent
rows = []
for item in json.loads((bundle / 'dataset.json').read_text())['items']:
    p = item['source_provenance'].get('original_provenance', {})
    mode = p.get('constructor')
    if mode not in ('straight', 'global_complex', 'protected_widest_simple'):
        continue
    if item['item_id'] not in {'Dec12_007077','Dec12_007099','Dec12_007241','Dec12_007838'}:
        continue
    params = p['construction_parameters']
    with contextlib.redirect_stdout(io.StringIO()), patch.object(gen.DrawGraph, 'DrawGraph', lambda *a: None), patch.object(gen.Graph, 'smallDist', .04), patch.object(gen.Split, 'MIN_AREA_THRESHOLD', .008), gen.transactions():
        if mode == 'protected_widest_simple':
            diagram, _ = gen.directed(p['diagram_seed'], params['n'], params['tier'], params['selected_task_request'], params['map_index'])
        else:
            diagram = gen.make_map(p['diagram_seed'], mode, params['n'])
    expected = json.loads((bundle / item['graph_path']).read_text())
    rows.append(dict(item_id=item['item_id'], exact_match=rings(gen.graph_of(diagram)) == rings(expected)))
(bundle / 'inherited_modes.json').write_text(json.dumps(dict(records=rows), indent=2))
