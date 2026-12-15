"""Participant-facing wording; preserve machine prompts/IDs for geometry checks."""
import re
from display_variable_labels import format_variables
POLICY='Name single labeled areas as region A and lists as regions A, B, and C. Union U stays U. Display numbered geometry labels with subscripts; keep machine IDs unchanged.'
_LETTERS=set('ABCDEFGHIJKLMNOPQRSTVWXYZ')
_ATOM=r'[A-TV-Z](?![\w₀₁₂₃₄₅₆₇₈₉])'
_LIST=re.compile(r'(?<!\w)(?:[Rr]egions?\s+)?'+_ATOM+r'(?:(?:,\s*(?:and\s+)?|\s+and\s+)'+_ATOM+r')+')
_SINGLE=re.compile(r'(?<![\w₀₁₂₃₄₅₆₇₈₉])([A-TV-Z])(?![\w₀₁₂₃₄₅₆₇₈₉])')
def region_names(text):
 text=str(text);protected=[]
 def plural(m):
  names=re.findall(r'\b[A-TV-Z]\b',m[0]);joined=(names[0]+' and '+names[1]) if len(names)==2 else ', '.join(names[:-1])+', and '+names[-1]
  value='regions '+joined;token='__REGIONLIST_'+str(len(protected))+'__';protected.append(value);return token
 text=_LIST.sub(plural,text)
 def single(m):
  before=text[:m.start()];after=text[m.end():]
  if re.search(r'\bregions?\s+$',before,re.I):return m[0]
  if m[1]=='A' and re.match(r'\s+(?:region|vertex|point|straight|line|boundary|geometric|labeled)\b',after):return m[0]
  return 'region '+m[1]
 text=_SINGLE.sub(single,text)
 for i,value in enumerate(protected):text=text.replace('__REGIONLIST_'+str(i)+'__',value)
 return text

def format_question(text):return format_variables(region_names(text))
def attach_display(item):
 x=dict(item);x['display_question']=format_question(x['question']);x['display_answer']=format_variables(x['answer']);x['participant_wording_version']='Dec03-region-labels-and-subscripts';return x
