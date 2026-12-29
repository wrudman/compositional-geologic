"""Re-render a stratified sample or the full accepted batch in a temporary directory."""
import argparse, collections, contextlib, hashlib, io, json, os, random, sys, tempfile
from pathlib import Path
from unittest.mock import patch
import numpy as np
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
import DrawGraph, Graph, FinalizeFaces
from load_native_graph_Dec04 import load
from clear_label_placement_v5_Dec13 import label_point

def render(item,graph,placement=None):
    with patch.object(Graph,'smallDist',.04):
        model=load(graph)
    seed=item['render_seed']
    if seed is None:
        raise ValueError(f"{item['item_id']}: render_seed is required for reproducible PNGs")
    np.random.seed(seed)
    random.seed(seed)
    alternate='render_provenance' in item and item['render_provenance'].get('method')=='Verified deterministic rerender from archived geometry'
    if alternate:
        if FinalizeFaces.AssignColors() is False:raise ValueError('Color assignment failed')
    else:
        colors={r['label']:r['color_index'] for r in graph['regions']}
        for f in model.faces:
            if f.bounded:f.color=colors[f.letter]
    improved=alternate or bool(graph.get('rendering',{}).get('label_placement'))
    with patch.object(Graph,'LetterPointFace',placement or (label_point if improved else Graph.LetterPointFace)),contextlib.redirect_stdout(io.StringIO()):
        DrawGraph.DrawGraph(model.faces,*graph['bounds'])
    return hashlib.sha256(Path('Attempt1_color.png').read_bytes()).hexdigest()

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('dataset',type=Path);parser.add_argument('--all',action='store_true');args=parser.parse_args()
    folder=args.dataset.resolve();items=json.loads((folder/'dataset.json').read_text())['items']
    rows=[];counts=collections.Counter()
    with tempfile.TemporaryDirectory() as work:
        os.chdir(work)
        for x in items:
            graph=json.loads((folder/x['graph_path']).read_text())
            group=(x.get('construction_mode'),graph.get('rendering',{}).get('label_placement'),bool(x.get('render_provenance')))
            if not args.all and counts[group]>=2:continue
            counts[group]+=1
            row=dict(item_id=x['item_id'],expected=x['file_sha256']['diagram_path'],mode=group)
            from replay_glyph_search_Dec14 import label_point as glyph
            row['match']=False
            for name,placement in [('recorded',None),('clear',label_point),('native',Graph.LetterPointFace),('exhaustive_glyph',glyph)]:
                try:
                    row['actual']=render(x,graph,placement)
                except ValueError as exc:
                    row['error']=str(exc)
                    continue
                if row['actual']==row['expected']:
                    row.update(match=True,recipe=name)
                    row.pop('error',None)
                    break
            rows.append(row)
            if args.all and len(rows)%100==0:
                progress=dict(attempted=len(rows),matched=sum(r['match'] for r in rows))
                (folder/'png_replay_progress.json').write_text(json.dumps(progress))
                print(progress,flush=True)
    (folder/('png_replay_full.json' if args.all else 'png_replay_sample.json')).write_text(json.dumps(rows,indent=2))
    print(len(rows),sum(row['match'] for row in rows),flush=True)
