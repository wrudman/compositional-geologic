"""Re-render a stratified sample or the full accepted batch in a temporary directory."""
import argparse, collections, contextlib, hashlib, io, json, os, random, sys, tempfile
from pathlib import Path
from unittest.mock import patch
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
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


def main():
    parser=argparse.ArgumentParser(description="Re-render one accepted diagram and check its PNG hash.")
    parser.add_argument("item_id")
    parser.add_argument("--dataset",type=Path,default=Path(__file__).resolve().parents[1]/"dataset.json")
    parser.add_argument("--output",type=Path,help="Write a matching PNG to a new file")
    args=parser.parse_args()
    dataset=args.dataset.resolve()
    output=args.output.resolve() if args.output else None
    items=json.loads(dataset.read_text())['items']
    item=next((x for x in items if x['item_id']==args.item_id),None)
    if item is None:parser.error("Unknown item ID")
    graph_bytes=(dataset.parent/item['graph_path']).read_bytes()
    if hashlib.sha256(graph_bytes).hexdigest()!=item['file_sha256']['graph_path']:
        parser.error("Graph hash mismatch")
    graph=json.loads(graph_bytes)
    from replay_glyph_search_Dec14 import label_point as glyph
    with tempfile.TemporaryDirectory() as directory:
        previous=Path.cwd()
        try:
            os.chdir(directory)
            for name,placement in [('recorded',None),('clear',label_point),('native',Graph.LetterPointFace),('exhaustive_glyph',glyph)]:
                try:actual=render(item,graph,placement)
                except ValueError:continue
                if actual==item['file_sha256']['diagram_path']:
                    if output:
                        with output.open('xb') as f:f.write(Path('Attempt1_color.png').read_bytes())
                    print(f"{item['item_id']} matched SHA-256 {actual} using {name}.")
                    return
        finally:os.chdir(previous)
    raise SystemExit("No tested rendering matched the stored PNG hash.")

if __name__=='__main__':
    main()
