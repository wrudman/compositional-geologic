"""Reference object 0; candidates 1..n, without changing geometry IDs."""
import copy,re
VERSION=1
POLICY='A single fixed reference uses subscript 0; candidates of the same kind start at 1. Peer candidates, paired reference points and multi-reference batches keep 1-based labels. Geometry IDs and complexity bounds are unchanged.'
def mapping(item):
 cid=item['condition_id']
 if cid=='C-039':return {f'e{i}':f'e{i-1}' for i in range(1,len(item['question_inputs']['edges'])+1)}
 if cid=='C-063':return {f'a{i}':f'a{i-1}' for i in range(1,1+max(map(int,re.findall(r'\ba(\d+)\b',item['question']))))}
 if cid in {'C-104','C-105'}:return {'e1':'e0'}
 if cid=='C-106':
  n=len(item['question_inputs']['extension_edges'])
  return {'e1':'e0'}|{f'e{i}':f'e{i-1}' for i in range(2,n+2)}|{f's{i}':f's{i-1}' for i in range(2,n+2)}
 if cid in {'C-097','C-118'}:return {'v1':'v0'}
 return {}
def replace(text,labels):
 return re.sub(r'\b[veas]\d+\b',lambda m:labels.get(m[0],m[0]),str(text))
def convert(item,labels):
 x=copy.deepcopy(item)
 for field in ('question','answer'):
  if field in x:x[field]=replace(x[field],labels)
 if 'checks' in x:x['checks']=[replace(s,labels) for s in x['checks']]
 return x
def apply(item):
 if item.get('reference_label_numbering_version')==VERSION:return item
 labels=mapping(item)
 if not labels:return item
 x=convert(item,labels);x['reference_label_numbering_version']=VERSION;x['reference_label_map']=labels
 x.setdefault('checks',[]).append(POLICY)
 return x
def internal(item):
 if not item.get('reference_label_numbering_version'):return item
 return convert(item,{new:old for old,new in item['reference_label_map'].items()})
