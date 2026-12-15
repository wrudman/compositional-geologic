"""Measure which source edges and crossings the low-N contact core actually supplies."""
import json,sys,io,contextlib,collections
from pathlib import Path
from unittest.mock import patch
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'outputs/full_dataset_Dec12/code_snapshot'))
import generate_full_dataset_Dec12 as G
from generate_all_simple_review_Nov26 import TextIdentifiers,xy,insideframe
from constructive_opposed_slices_v345_Dec14 import make_map
from line_crossing_quality import assess_crossed_regions
d=json.loads((root/'outputs/opposed_slices_v345_Dec14/round_0/trial_state.json').read_text())
counts=collections.Counter()
for rec in d['attempts']:
    if 'internal_vertices' not in rec:continue
    with contextlib.redirect_stdout(io.StringIO()),patch.object(G.DrawGraph,'DrawGraph',lambda*a:None),patch.object(G.Graph,'smallDist',.04),patch.object(G.Split,'MIN_AREA_THRESHOLD',.008):
        m=make_map(rec['diagram_seed'],6,'simple',rec['target_setting'])
    V=G.MapView(m);ids=TextIdentifiers(V)
    for f in V.fs:
        if rec["target_setting"]["condition_id"]!="C-120":continue
        for e in V.edges[f]:
            if not all(insideframe(e[t]) for t in ['a','b']):continue
            a,b=xy(e['a']),xy(e['b']);cs=set(V.line(a,b)[0])
            quality=assess_crossed_regions({g.letter:V.points[g] for g in cs},a,b,1)
            if len(cs)==6:
                print([(g.letter,round(V.areas[g],3),quality['regions'][g.letter]['smaller_area_fraction']) for g in cs]);raise SystemExit
print(counts)
