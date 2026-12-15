"""Allow missing answer categories at occupied cells so final selection can reassign quota slots."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parent;MAIN=ROOT/'outputs/full_dataset_Dec12'
FIELDS=('condition_id','property_level','feature_level','region_count','global_tier')
def active(request,category):
 r=json.loads((MAIN/'batch_report.json').read_text());k=tuple(request[z] for z in FIELDS);g=k[:3]+(k[4],);short={tuple(x['group']):x['answer_shortfalls'] for x in r['distributions']};missing={tuple(x['request'][z] for z in FIELDS) for x in r['missing']}
 if category is None:return k in missing
 if short.get(g,{}).get(category,0)<=0:return k in missing and any(short.get(g,{}).values())
 if k in missing:return True
 selected=json.loads((MAIN/'dataset.json').read_text())['items'];old=next((x for x in selected if tuple(x[z] for z in FIELDS)==k),None)
 return old is not None and old['answer_quota_category']!=category
