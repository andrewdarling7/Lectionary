#!/usr/bin/env python3
"""Rebuild local hub search data from every lectionary-*.html file."""
from html.parser import HTMLParser
from pathlib import Path
import json, re
ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / 'search-index.js'

class Parser(HTMLParser):
    def __init__(self, filename):
        super().__init__(convert_charrefs=True)
        self.filename=filename; self.h1=self.h2=self.day=self.day_id=self.cycle=''
        self.commons_number=self.commons_kind=''
        self.capture=None; self.parts=[]; self.had_number=False; self.rows=[]; self.fallback=[]
    def handle_starttag(self, tag, attrs):
        attrs=dict(attrs); classes=attrs.get('class','').split()
        if tag in ('h1','h2','h3','h5'):
            if tag=='h5' and 'reading-option' in classes:
                self.capture=('reading_option',attrs); self.parts=[]
            else:
                self.capture=(tag,attrs); self.parts=[]
        elif tag=='h4' and 'commons-reading-type' in classes:
            self.capture=('commons_type',attrs); self.parts=[]
        elif tag=='h4' and 'saint-subheading' in classes:
            self.capture=('saint_subtitle',attrs); self.parts=[]
        elif tag=='p' and 'lectionary-number' in classes:
            self.capture=('number',attrs); self.parts=[]
    def handle_data(self,data):
        if self.capture: self.parts.append(data)
    def entry(self,title,anchor,number='',cycle='',day_id=''):
        context=' '.join(x for x in (self.filename,self.h1,self.h2,title,cycle,number,day_id,anchor) if x)
        return {'file':self.filename,'anchor':anchor,'dayId':day_id or anchor,'title':title,'number':number,'cycle':cycle,'search':context}
    def handle_endtag(self,tag):
        if not self.capture:return
        kind,attrs=self.capture
        close_tag={'number':'p','commons_type':'h4','saint_subtitle':'h4','reading_option':'h5'}.get(kind,kind)
        if tag != close_tag:return
        text=' '.join(''.join(self.parts).split())
        if kind=='h1': self.h1=text
        elif kind=='h2': self.h2=text
        elif kind=='h3':
            if self.day and self.day_id and not self.had_number:self.fallback.append(self.entry(self.day,self.day_id,day_id=self.day_id))
            self.day_id=attrs.get('id',''); self.cycle=''
            number=attrs.get('data-lectionary-number','')
            if number:
                self.day=re.sub(r'^\d+(?:/\d+|[A-Za-z])?\s+','',text)
                self.had_number=True
                self.rows.append(self.entry(self.day,attrs.get('data-lectionary-id',''),number,'',self.day_id))
            else:
                self.day=text; self.had_number=False
        elif kind=='h5': self.cycle=text
        elif kind=='number' and self.day:
            self.had_number=True
            m=re.search(r'Lectionary:\s*(\d+(?:/[0-9]+|[A-Za-z])?)',text,re.I)
            number=m.group(1) if m else ''
            title=self.day+(' — '+self.cycle if self.cycle else '')
            self.rows.append(self.entry(title,attrs.get('id') or self.day_id,number,self.cycle,self.day_id))
        elif kind=='saint_subtitle':
            number=attrs.get('data-lectionary-number','')
            if number:
                self.cycle=re.sub(r'^\d+(?:/\d+|[A-Za-z])?\s+','',text)
                title=self.day+' — '+self.cycle
                self.rows.append(self.entry(title,attrs.get('data-lectionary-id',''),number,self.cycle,self.day_id))
                self.had_number=True
            else: self.cycle=text
        elif kind=='commons_type':
            m=re.match(r'(\d+)\s+(.+)',text)
            if m:
                self.commons_number,self.commons_kind=m.groups()
                self.rows.append(self.entry(text,attrs.get('id',''),self.commons_number))
        elif kind=='reading_option' and self.commons_number:
            m=re.match(r'Option\s+(\d+)\.?\s*(.*)',text,re.I)
            option=m.group(1) if m else ''
            number=self.commons_number+'.'+option if option else self.commons_number
            self.rows.append(self.entry(text,attrs.get('id',''),number))
        self.capture=None
    def finish(self):
        if self.day and self.day_id and not self.had_number:self.fallback.append(self.entry(self.day,self.day_id,day_id=self.day_id))
        return self.rows+self.fallback

files=sorted(ROOT.glob('lectionary-*.html'))
entries=[]
for page in files:
    parser=Parser(page.name); parser.feed(page.read_text(encoding='utf-8')); entries.extend(parser.finish())
OUTPUT.write_text('window.LECTIONARY_SEARCH_ENTRIES = '+json.dumps(entries,ensure_ascii=False,separators=(',',':'))+';\n',encoding='utf-8')
print(f'Indexed {len(entries)} entries from {len(files)} Lectionary pages into {OUTPUT.name}.')
