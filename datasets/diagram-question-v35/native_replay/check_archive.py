"""Rebuild selected native geometries and compare labeled boundary coordinates."""
import argparse,contextlib,hashlib,importlib,io,json,os,signal,sys,tempfile
from pathlib import Path
from unittest.mock import patch

def rings(graph):
    vertices={v['id']:(v['x'],v['y']) for v in graph['vertices']}
    result={}
    for region in graph['regions']:
        ring=tuple(vertices[v] for v in region['vertex_ids'])
        result[region['label']]=min(seq[i:]+seq[:i] for seq in (ring,ring[::-1]) for i in range(len(seq)))
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--item',action='append')
    parser.add_argument('--recover-labels',action='store_true')
    parser.add_argument('--clear-labels',action='store_true')
    parser.add_argument('--recipes',default='recipes.json')
    parser.add_argument('--report',required=True,type=Path)
    args=parser.parse_args()
    source=Path(__file__).resolve().parent
    bundle=source.parent
    items={x['item_id']:x for x in json.loads((bundle/'dataset.json').read_text())['items']}
    recipes=json.loads((source/args.recipes).read_text())['recipes']
    if args.item:recipes={mid:recipes[mid] for mid in args.item}
    sys.path.insert(0,str(bundle/'archived_generator'))
    sys.path.insert(1,str(source))
    import generate_full_dataset_Dec12 as gen
    from clear_label_placement_v5_Dec13 import label_point
    rows=[]
    def timeout(*args):raise TimeoutError('Recipe exceeded the verification time budget')
    signal.signal(signal.SIGALRM,timeout)
    with tempfile.TemporaryDirectory() as tmp:
        gen.OUT=Path(tmp)/"outputs"
        gen.OUT.mkdir()
        modules=Path(tmp)
        for resource in ('local_review_decisions_Dec03.json','geo_bench_question_taxonomy_final (Nov 26th).xlsx'):
            (modules/resource).write_bytes((source/resource).read_bytes())
        sys.path.insert(0,tmp);last={}
        for mid,r in recipes.items():
            row=dict(item_id=mid,exact_match=False)
            try:
                for name,h in r['modules'].items():
                    if last.get(name)==h:continue
                    b=(source/'source'/(h+'.py')).read_bytes()
                    if hashlib.sha256(b).hexdigest()!=h:raise ValueError('Constructor source hash mismatch')
                    (modules/(name+'.py')).write_bytes(b)
                    sys.modules.pop(name,None);last[name]=h
                importlib.invalidate_caches()
                req=dict(r['request'])
                if '_source_graph' in req:req['_source_graph']=str(source/req['_source_graph'])
                if 'numpy_seed' in r:
                    import numpy as np
                    np.random.seed(r['numpy_seed'])
                signal.alarm(12)
                with patch.object(gen.Graph,'LetterPointFace',label_point if args.clear_labels else gen.Graph.LetterPointFace),contextlib.redirect_stdout(io.StringIO()),patch.object(gen.DrawGraph,'DrawGraph',lambda *a:None),patch.object(gen.Graph,'smallDist',.04),patch.object(gen.Split,'MIN_AREA_THRESHOLD',.008):
                    m=importlib.import_module(r['module']).make_map(r['seed'],r['n'],r['tier'],req,variant=(r['map_index']//5)%6,**r.get('arguments',{}))
                actual=rings(gen.graph_of(m))
                expected=rings(json.loads((bundle/items[mid]['graph_path']).read_text()))
                if 'label_permutation' in r:
                    actual={r['label_permutation'][label]:ring for label,ring in actual.items()}
                if args.recover_labels and actual!=expected and set(actual.values())==set(expected.values()):
                    by_ring={ring:label for label,ring in expected.items()}
                    row['recovered_label_permutation']={label:by_ring[ring] for label,ring in actual.items()}
                row['exact_match']=actual==expected
                row['same_unlabeled_boundaries']=set(actual.values())==set(expected.values())
            except Exception as exc:row['error']=f'{type(exc).__name__}: {exc}'
            finally:signal.alarm(0)
            rows.append(row)
            if len(rows)%100==0:print('Checked',len(rows),'exact',sum(y['exact_match'] for y in rows),flush=True)
    args.report.write_text(json.dumps(dict(records=rows),indent=2))
    print('Finished',len(rows),sum(y['exact_match'] for y in rows),flush=True)
if __name__=='__main__':main()
