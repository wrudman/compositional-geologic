"""Verify the labeled native geometry of items listed in historical_contexts.json."""
import contextlib
import importlib
import io
import json
import sys
from pathlib import Path
from unittest.mock import patch

kit = Path(__file__).resolve().parent
bundle = kit.parent
sys.path[:0] = [str(kit), str(bundle / 'replay_inputs')]
from resolve import ReplayInputs
import generate_full_dataset_Dec12 as generator
from clear_label_placement_v5_Dec13 import label_point


def boundaries(graph):
    points = {v['id']: (v['x'], v['y']) for v in graph['vertices']}
    result = {}
    for region in graph['regions']:
        ring = tuple(points[v] for v in region['vertex_ids'])
        result[region['label']] = min(s[i:] + s[:i] for s in (ring, ring[::-1]) for i in range(len(s)))
    return result


def main():
    constructors = json.loads((kit / 'historical_contexts.json').read_text())
    resolver = ReplayInputs(bundle / 'replay_inputs')
    rows = {}
    for item in json.loads((bundle / 'dataset.json').read_text())['items']:
        ident = item['item_id']
        if ident not in constructors:
            continue
        params = resolver.resolve(item)['source_provenance']['construction_parameters']
        constructor = getattr(importlib.import_module('historical_constructors'), 'context_'+str(constructors[ident]))
        with contextlib.redirect_stdout(io.StringIO()), patch.object(generator.Graph, 'LetterPointFace', label_point), patch.object(generator.Graph, 'smallDist', .04), patch.object(generator.Split, 'MIN_AREA_THRESHOLD', .008), patch.object(generator.DrawGraph, 'DrawGraph', lambda *args: None):
            model, _ = constructor(item['diagram_seed'], params['n'], params['tier'], params['selected_task_request'], params['map_index'])
        expected = json.loads((bundle / item['graph_path']).read_text())
        rows[ident] = boundaries(generator.graph_of(model)) == boundaries(expected)
    (kit / 'historical_report.json').write_text(json.dumps(rows, indent=2))
    return set(rows) == set(constructors) and all(rows.values())


if __name__ == '__main__':
    raise SystemExit(0 if main() else 1)
