"""Refresh participant-facing fields and export, preserving machine question/answers."""
from pathlib import Path
import json,re
from participant_wording_Dec03 import attach_display,format_question,POLICY
from display_variable_labels import format_variables
ROOT=Path(__file__).resolve().parent;DATA=ROOT/'outputs/five_region_HK_dataset_Nov27'
def main():
 exported=[];changed=0;count=0
 for name,tier in [('dataset.json','simple'),('global_candidates.json','complex')]:
  p=DATA/name;d=json.load(open(p));old=[(x['question'],x['answer'],x['graph_path']) for x in d['items']];d['items']=[attach_display(x) for x in d['items']]
  for x in d['items']:
   count+=1;changed+=x['display_question']!=format_variables(x['question']);assert format_question(x['display_question'])==x['display_question'];assert not re.search(r'\bregion\s+region\b|\bregion U\b',x['display_question']);assert not re.search(r'\b[veaLcUdlsRV]_?\d+\b',x['display_question']);assert not re.search(r'\b[veaLcUdlsRV]_?\d+\b',x['display_answer'])
   exported.append({'item_id':x['item_id'],'condition_id':x['condition_id'],'global_condition':tier,'property_level':x['property_level'],'feature_level':x['feature_level'],'question':x['display_question'],'answer':x['display_answer'],'diagram_path':x['diagram_path'],'graph_path':x['graph_path'],'reference_label_map':x.get('reference_label_map',{})})
  for r in d.get('specifications',{}).values():
   for col in ['F','G']:
    if col in r:r['display_'+col]=format_question(r[col])
  d['participant_wording_policy']=POLICY
  assert old==[(x['question'],x['answer'],x['graph_path']) for x in d['items']];p.write_text(json.dumps(d,ensure_ascii=False,indent=2))
 (DATA/'participant_questions_Dec03.json').write_text(json.dumps({'wording_policy':POLICY,'question_types':len({x['condition_id'] for x in exported}),'items':exported},ensure_ascii=False,indent=2))
 table=json.load(open(DATA/'dataset.json'))['specifications'];(DATA/'specifications.json').write_text(json.dumps(table,ensure_ascii=False,indent=2));(DATA/'participant_wording_validation_Dec03.json').write_text(json.dumps({'items_checked':count,'region_wording_changed':changed,'numbered_labels':'Unicode subscripts in participant display/export','machine_questions_answers_graphs':'Unchanged','union_U':'Preserved; never prefixed with region','idempotence':'Passed for every active item'},indent=2));print(count,'participant questions checked;',changed,'region-wording changes; machine prompts/answers/graphs unchanged.')
if __name__=='__main__':main()
