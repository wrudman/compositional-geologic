"""Keep generated labels one-based and support reading historical label maps."""
import copy,re
def replace(text,labels):
 return re.sub(r'\b(?:[veas]\d+|U\d*)\b',lambda m:labels.get(m[0],m[0]),str(text))
def convert(item,labels):
 x=copy.deepcopy(item)
 for field in ('question','answer'):
  if field in x:x[field]=replace(x[field],labels)
 if 'checks' in x:x['checks']=[replace(s,labels) for s in x['checks']]
 return x
def apply(item):
 """Number a single declared union consistently with the Merge tool."""
 if re.search(r'\bU\b', item.get('question','')) and 'source_regions' in item.get('question_inputs',{}):
  labels={**item.get('reference_label_map',{}),'U':'U1'}
  item=convert(item,{'U':'U1'})
  item.update(reference_label_map=labels,reference_label_numbering_version='one-based')

 return item
def internal(item):
 if not item.get('reference_label_numbering_version'):return item
 return convert(item,{new:old for old,new in item['reference_label_map'].items()})
