"""Format-tolerant, order-independent C043 response scoring."""
import re,unicodedata

def normalize(value):
 text=unicodedata.normalize('NFKC',str(value)).strip().rstrip('.').strip()
 if text.casefold() in {'left','right','above','below'}:return ('side',text.casefold())
 if text.startswith('{') or text.endswith('}'):
  if not(text.startswith('{') and text.endswith('}')):return None
  text=text[1:-1].strip()
 pieces=text.split(',');labels=[]
 for piece in pieces:
  match=re.fullmatch(r'L\s*_?\s*(\d+)',piece.strip(),re.I)
  if not match:return None
  labels.append(int(match[1]))
 if not labels or len(labels)!=len(set(labels)) or min(labels)<1:return None
 return ('lines',tuple(sorted(labels)))

def is_correct(submitted,expected):
 gold=normalize(expected);actual=normalize(submitted)
 return gold is not None and actual is not None and actual==gold
