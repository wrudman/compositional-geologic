"""Explain the shared extension operation and segment extent once."""
import re
POLICY='Define source edges first, then describe their shared extension and segment-label mapping once. Preserve each uniquely checked edge locator and the explicit exclusion of original edges.'
def names(items):
 return items[0] if len(items)==1 else ' and '.join(items) if len(items)==2 else ', '.join(items[:-1])+', and '+items[-1]
def operation(count):
 edges=[f'e{i+2}' for i in range(count)];segments=[f's{i+2}' for i in range(count)]
 if count==1:return 'Extend e2 to the right until it meets the frame. Let s2 be the segment from its rightmost endpoint to that intersection, excluding the original edge.'
 return f'Extend {names(edges)} to the right until they meet the frame. Label the segments from their rightmost endpoints to the frame {names(segments)}, respectively. These segments exclude the original edges.'
def merge(question,count):
 pattern=r'Extend e\d+ to the right until it meets the frame\. Let s\d+ be the segment from the rightmost endpoint of e\d+ to that intersection, excluding the original edge\.\s*'
 stripped,n=re.subn(pattern,'',question)
 if n!=count:raise ValueError('Unexpected number of extension declarations')
 marker=' Which is '
 if marker not in stripped:raise ValueError('Missing comparison question')
 before,after=stripped.rsplit(marker,1)
 return before.rstrip()+' '+operation(count)+marker+after
