"""Re-render saved geometry twice using an explicit new seed, preserving released PNGs."""
import contextlib, hashlib, io, json, os, random, sys, tempfile
from pathlib import Path
from unittest.mock import patch
import numpy as np
root=Path(__file__).resolve().parent
data=root/'outputs/full_dataset_Dec12'
sys.path.insert(0,str(data/'code_snapshot'))
import DrawGraph, Graph, FinalizeFaces
from load_native_graph_Dec04 import load
from replay_glyph_search_Dec14 import label_point
previous=root/'outputs/legacy_render_replay_Dec14'
out=root/'outputs/legacy_render_recovery_Dec14'
out.mkdir(exist_ok=True)
items=json.loads((data/'dataset.json').read_text())['items']
rows=[]
def replay(graph,seed):
    np.random.seed(seed)
    random.seed(seed)
    m=load(graph)
    if FinalizeFaces.AssignColors() is False:
        raise ValueError('Color assignment failed')
    with patch.object(Graph,'LetterPointFace',label_point),contextlib.redirect_stdout(io.StringIO()):
        DrawGraph.DrawGraph(m.faces,*graph['bounds'])
    return Path('Attempt1_color.png').read_bytes()
with tempfile.TemporaryDirectory() as temp:
    os.chdir(temp)
    for x in items:
        if x.get('render_seed') is not None:continue
        raw=(data/x['graph_path']).read_bytes()
        digest=hashlib.sha256(raw).hexdigest()
        if (previous/(digest+'.png')).exists():continue
        seed=int(digest[:8],16)
        row=dict(graph_path=x['graph_path'],original_png=x['diagram_path'],original_render_seed=None,replay_seed=seed)
        try:
            a=replay(json.loads(raw),seed)
            b=replay(json.loads(raw),seed)
            if a!=b:raise ValueError('PNG byte mismatch across repeats')
            (out/(digest+'.png')).write_bytes(a)
            row.update(replay_png=digest+'.png',sha256=hashlib.sha256(a).hexdigest())
        except Exception as e:row['error']=str(e)
        rows.append(row)
        print(row.get('error','success'),row['graph_path'],flush=True)

        if len(rows)%10==0:(out/'progress.json').write_text(json.dumps(dict(processed=len(rows),errors=sum('error' in r for r in rows))))
    (out/'manifest.json').write_text(json.dumps(rows,indent=2))
