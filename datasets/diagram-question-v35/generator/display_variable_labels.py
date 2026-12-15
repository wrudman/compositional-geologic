"""Display numbered geometry labels with subscripts; preserve machine IDs."""
import re
from html.parser import HTMLParser
_DIGITS=str.maketrans('0123456789','₀₁₂₃₄₅₆₇₈₉')
def format_variables(text):
 return re.sub(r'\b([veaLcUdlsRV])(?:_\{([0-9]+)\}|_([0-9]+)|([0-9]+))(?!\w)',lambda m:m[1]+next(v for v in m.groups()[1:] if v is not None).translate(_DIGITS),str(text))
def format_html_text(source):
 class Formatter(HTMLParser):
  def __init__(self):super().__init__(convert_charrefs=False);self.parts=[];self.raw=None
  def handle_starttag(self,tag,attrs):
   self.parts.append(self.get_starttag_text())
   if tag in ('script','style'):self.raw=tag
  def handle_startendtag(self,tag,attrs):self.parts.append(self.get_starttag_text())
  def handle_endtag(self,tag):
   self.parts.append('</'+tag+'>')
   if tag==self.raw:self.raw=None
  def handle_data(self,data):self.parts.append(data if self.raw else format_variables(data))
  def handle_entityref(self,name):self.parts.append('&'+name+';')
  def handle_charref(self,name):self.parts.append('&#'+name+';')
  def handle_decl(self,decl):self.parts.append('<!'+decl+'>')
  def handle_comment(self,data):self.parts.append('<!--'+data+'-->')
 p=Formatter();p.feed(source);return ''.join(p.parts)
