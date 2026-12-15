"""Audit canonical selected geometry, including collinear subdivision invariance."""
import json,collections
from pathlib import Path
from physical_geometry_signature_Dec14 import signature
P=Path(__file__).resolve().parent/'outputs/full_dataset_Dec12'
data=json.loads((P/'dataset.json').read_text());groups=collections.defaultdict(list)
for x in data['items']:
 g=json.loads((P/x['graph_path']).read_text());groups[signature(g)].append(x['item_id'])
duplicates=[v for v in groups.values() if len(v)>1];report=dict(examples=len(data['items']),unique_physical_geometries=len(groups),duplicate_groups=duplicates,duplicate_excess=sum(len(v)-1 for v in duplicates),definition='Label-free edge network after collapsing collinear degree-two subdivisions.')
(P/'physical_uniqueness_audit_Dec14.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
