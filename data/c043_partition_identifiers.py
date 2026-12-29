"""Identify imagined partitions by positive-length extension-line boundaries."""
import math
from taxonomy_geometry_20261112 import clip,poly_area,centroid

def identify(target_polygon,lines):
 pieces=[target_polygon]
 for a,b in lines:
  new=[]
  for piece in pieces:
   for positive in (True,False):
    part=clip(piece,a,b,positive)
    if len(part)>=3 and poly_area(part)>1e-10:new.append(part)
  pieces=new
 records=[]
 for piece in pieces:
  line_set=[]
  for i,(a,b) in enumerate(lines,1):
   dx,dy=b[0]-a[0],b[1]-a[1];length=math.hypot(dx,dy)
   def on(p):return abs(dx*(p[1]-a[1])-dy*(p[0]-a[0]))/length<1e-8
   if any(on(u) and on(v) and math.dist(u,v)>1e-7 for u,v in zip(piece,piece[1:]+piece[:1])):line_set.append(f'L{i}')
  records.append({'polygon':piece,'area':poly_area(piece),'centroid':centroid(piece),'boundary_lines':line_set})
 if len(lines)>1 and len({tuple(p['boundary_lines']) for p in records})!=len(records):return None
 if any(not p['boundary_lines'] for p in records):return None
 winner=max(records,key=lambda p:p['area'])
 if len(lines)==1:
  a,b=lines[0];p=winner['centroid'];dx,dy=b[0]-a[0],b[1]-a[1]
  if abs(dx)>=abs(dy):answer='Above' if p[1]>a[1]+dy*(p[0]-a[0])/dx else 'Below'
  else:answer='Right' if p[0]>a[0]+dx*(p[1]-a[1])/dy else 'Left'
 else:answer=', '.join(winner['boundary_lines'])
 options=(['Above','Below'] if abs(lines[0][1][0]-lines[0][0][0])>=abs(lines[0][1][1]-lines[0][0][1]) else ['Left','Right']) if len(lines)==1 else None
 return {'single_line_options':options,'partitions':records,'answer':answer,'unique_boundary_line_sets':True,'largest_piece_index':records.index(winner)}

def response_instruction(identifiers):
 options=identifiers.get('single_line_options')
 if options:return 'Answer '+options[0]+' or '+options[1]+', relative to L1.'
 return 'List the lines that form sides of the largest piece.'
def answer_format(item):
 identifiers=item['evidence']['partition_identifiers'];options=identifiers.get('single_line_options')
 if options:return 'Enter '+options[0]+' or '+options[1]+'.'
 return multiline_hint(len(item['question_inputs']['cut_edges']))


def multiline_prompt(text):
    """Refresh stored multi-line prompts as well as newly generated questions."""
    import re
    match = re.search(r"These lines divide region ([A-Z]) into pieces\.", text)
    if not match:
        return text
    region = match[1]
    text = text.replace("Which piece has the largest area? List the lines that form sides of the largest piece.",
                        f"Which of these lines form part of the boundary of the largest piece of {region}?")
    text = text.replace("in both directions to form lines", "in both directions to the frame to form lines")
    text = re.sub(r"the edge of (?:region )?([A-Z]) that meets region ([A-Z])\.",
                  r"the edge shared by regions \1 and \2.", text)
    if re.match(r"Let e[1₁] be [^.]+\. Let e[2₂] be [^.]+\. Extend ", text):
        text = re.sub(r"\. Let (e[2₂] be)", r", and let \1", text, count=1)
    return text


def multiline_hint(line_count):
    if line_count == 2:
        return "Enter one line label or both, separated by a comma (e.g., L₁ or L₁, L₂)."
    return "Enter the line labels that apply, separated by commas (e.g., L₁ or L₁, L₂)."
