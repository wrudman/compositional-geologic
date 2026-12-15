"""Consistent visible taxonomy labels for review reports."""
import html
def combination_text(row):
 fields=[str(row.get(k,'')).strip() for k in ('C','D','E')];return ' × '.join(s for s in fields if s and s not in {'—','N/A'})
def combination_html(row,cid=None):
 main=combination_text(row);secondary=str(row.get('O','')).strip();label=(cid+' — ') if cid else ''
 text='<p class="combination"><b>'+html.escape(label)+'Combination:</b> '+html.escape(main)
 if secondary and secondary not in {'—','N/A'}:text+=' · <b>Secondary operation:</b> '+html.escape(secondary)
 return text+'</p>'
