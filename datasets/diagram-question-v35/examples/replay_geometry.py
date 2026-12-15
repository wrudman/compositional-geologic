"""Reconstruct one item's labeled geometry and verify it against the saved polygons."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
BATCH = {
    'baseline_geometry_replay': 'geometry_replay/verify_baseline',
    'directed_geometry_replay': 'geometry_replay/verify_directed',
    'legacy_oblique_replay': 'geometry_replay/verify_legacy_oblique',
    'inherited_modes': 'geometry_replay/verify_inherited_modes',
    'geometry_replay/report': 'geometry_replay/rebuild_selected',
    'geometry_replay/historical_report': 'geometry_replay/verify_historical_contexts',
    'adaptive_worker_revision_replay': 'adaptive_replay/check_worker_revision',
    'adaptive_geometry_replay': 'adaptive_replay/verify_adaptive',
    'portfolio_geometry_replay': 'portfolio_replay/check_portfolio',
    'inherited_portfolio_replay': 'portfolio_replay/check_inherited_portfolio',
    'targeted_native_geometry_replay': 'portfolio_replay/check_targeted_native',
}
for report, name in [('legacy_policy','legacy_policies'),('inherited_geometry','inherited_geometry'),('reused_pilot_geometry','reused_pilots'),('pilot_attempt_geometry','pilot_attempts'),('ratio_trace_geometry','ratio_trace'),('special_pilot_geometry','special_pilots'),('union_extra','union_extra'),('union_decision','union_decisions'),('bbox_probability','bbox_probability'),('bbox_trace','bbox_trace'),('boundary_count','boundary_counts')]:
    BATCH[report+'_replay'] = 'native_replay/check_'+name

RECIPES = {
    'native_replay/corrected_report': ('recipes', False),
    'additional_geometry_replay': ('additional_recipes', False),
    'remaining_native_replay': ('remaining_native_inputs', True),
    'native_dependency_replay': ('native_dependency_inputs', True),
    'extension_recipes_clear_label_replay': ('extension_recipes_clear_label_replay_inputs', True),
    'recipes_clear_label_replay': ('recipes_clear_label_replay_inputs', True),
    'nested_extension_default': ('nested_extension_inputs', False),
    'revision_default': ('revision_native_inputs', False),
    'revision_clear': ('revision_native_inputs', True),
    'solo_007737': ('revision_native_inputs', False),
    'archived_one': ('archived_one_inputs', False),
}

def read(path):
    return json.loads(path.read_text())

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('item_id')
    args = parser.parse_args()
    key = args.item_id
    coverage = read(ROOT / 'isolated_geometry_coverage.json')['sources']
    if key not in coverage:
        parser.error('Unknown item ID')
    item = next(x for x in read(ROOT / 'dataset.json')['items'] if x['item_id'] == key)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for folder in ('geometry_replay','native_replay','adaptive_replay','portfolio_replay','replay_inputs','archived_generator'):
            shutil.copytree(ROOT / folder, work / folder)
        graph = Path(item['graph_path'])
        (work / graph.parent).mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / graph, work / graph)
        (work / 'dataset.json').write_text(json.dumps({'items':[item]}))
        for name in ('geometry_replay/constructors.json','geometry_replay/historical_contexts.json','native_replay/pilot_attempts.json'):
            path = work / name
            entries = read(path)
            path.write_text(json.dumps({key:entries[key]} if key in entries else {}))
        for route in coverage[key]:
            stem = route.removesuffix('.json')
            extra = []
            script = BATCH.get(stem)
            if stem in RECIPES:
                recipe, clear = RECIPES[stem]
                script = 'native_replay/check_archive' if stem == 'archived_one' else 'native_replay/check_geometry'
                extra = ['--item',key,'--recipes',recipe+'.json','--report',route]
                if clear:
                    extra.append('--clear-labels')
            if not script:
                continue
            output = work / route
            output.unlink(missing_ok=True)
            subprocess.run([sys.executable,'-I','-B',str(work / (script+'.py')),*extra],cwd=work,check=False)
            if output.exists():
                result = read(output)
                if result.get(key) is True or any(row.get('item_id')==key and row.get('exact_match') is True for row in result.get('records',[])):
                    print(f'{key}: exact labeled polygons, diagram seed {item["diagram_seed"]}.')
                    return
        # Some historical constructors share mutable module state across a batch.
        # Repeat their recorded batch order in a fresh process if single-item replay diverges.
        for route in coverage[key]:
            stem = route.removesuffix('.json')
            if stem not in RECIPES:
                continue
            recipe, clear = RECIPES[stem]
            recipes = read(work / 'native_replay' / (recipe + '.json'))['recipes']
            if key not in recipes:
                continue
            output = work / 'batch_check.json'
            output.unlink(missing_ok=True)
            checker = 'check_archive.py' if stem == 'archived_one' else 'check_geometry.py'
            command = [sys.executable,'-I','-B',str(ROOT/'native_replay'/checker),
                       '--recipes',recipe+'.json','--report',str(output)]
            if clear:
                command.append('--clear-labels')
            subprocess.run(command,cwd=ROOT,check=True)
            if any(row['item_id']==key and row['exact_match'] for row in read(output)['records']):
                print(f'{key}: exact labeled polygons in archived batch order, diagram seed {item["diagram_seed"]}.')
                return
        raise SystemExit(f'{key}: no exact match in this environment.')

if __name__ == '__main__':
    main()
