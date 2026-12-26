from pathlib import Path
import json, re, shutil, copy, hashlib, zipfile
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from lxml import etree as E
from PIL import Image,ImageDraw
from reportlab.graphics.barcode import qrencoder
BASE=Path(__file__).resolve().parents[1]
OUT=BASE/'Отчетность';OUT.mkdir(exist_ok=True)
QR=OUT/'QR';QR.mkdir(exist_ok=True)
items=['ИСР_1.1','ИСР_1.2','ИСР_1.3','ИСР_1.4','ВСР_2.1']
# IRI keeps Cyrillic path readable and avoids unnecessary percent-encoding in QR.
root='https://github.com/paniccaaa/herzen'
branch='magistra1.1'
urls={k:f'{root}/blob/{branch}/{BASE.name}/{k}/Работа.pdf' for k in items}
urls['Портфолио']=f'{root}/tree/{branch}/{BASE.name}'
for k,u in urls.items():
 q=qrencoder.QRCode(None,qrencoder.QRErrorCorrectLevel.M);q.addData(u);q.make()
 n=q.getModuleCount();scale=8;border=4
 im=Image.new('RGB',((n+border*2)*scale,)*2,'white');dr=ImageDraw.Draw(im)
 for y in range(n):
  for x in range(n):
   if q.isDark(y,x):dr.rectangle(((x+border)*scale,(y+border)*scale,(x+border+1)*scale-1,(y+border+1)*scale-1),fill='black')
 im.save(QR/(k+'.png'))
(QR/'Ссылки.json').write_text(json.dumps(urls,ensure_ascii=False,indent=2))

def clean(s):return s.replace('\u2014','-').replace('\u2013','-')

def render_markdown(src,dst):
 d=Document();s=d.sections[0];s.page_width=Cm(21);s.page_height=Cm(29.7);s.top_margin=Cm(2);s.bottom_margin=Cm(2);s.left_margin=Cm(2.5);s.right_margin=Cm(2)
 for name in ['Normal','Title','Heading 1','Heading 2','Heading 3']:
  st=d.styles[name];st.font.name='Times New Roman';st.font.color.rgb=RGBColor(0,0,0)
 st=d.styles['Normal'];st.font.size=Pt(12);st.paragraph_format.line_spacing=1.15;st.paragraph_format.space_after=Pt(6)
 for name,size in [('Title',16),('Heading 1',14),('Heading 2',13),('Heading 3',12)]:
  st=d.styles[name];st.font.size=Pt(size);st.font.bold=True;st.paragraph_format.space_before=Pt(12);st.paragraph_format.space_after=Pt(6)
 for border in list(d.styles.element.iter('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}pBdr')):
  border.getparent().remove(border)
 for fonts in d.styles.element.iter('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}rFonts'):
  for key in list(fonts.attrib):
   if 'Theme' in key:del fonts.attrib[key]
 lines=src.read_text().splitlines();i=0
 while i<len(lines):
  line=clean(lines[i]);i+=1
  if not line.strip():continue
  if line.startswith('|'):
   rows=[line]
   while i<len(lines) and lines[i].startswith('|'):rows.append(clean(lines[i]));i+=1
   values=[[c.strip() for c in r.strip('|').split('|')] for r in rows if not re.match(r'^\|[\s:|\-]+\|$',r)]
   t=d.add_table(rows=0,cols=len(values[0]));t.style='Table Grid';t.autofit=False
   for row in values:
    cells=t.add_row().cells
    for c,txt in zip(cells,row):
     c.text=txt
     for p in c.paragraphs:
      p.paragraph_format.space_after=Pt(4)
      for r in p.runs:r.font.size=Pt(11)
   for c in t.rows[0].cells:
    for r in c.paragraphs[0].runs:r.bold=True
   pr=t.rows[0]._tr.get_or_add_trPr();E.SubElement(pr,'{http://schemas.openxmlformats.org/wordprocessingml/2006/main}tblHeader')
   continue
  if line.startswith('# '):p=d.add_paragraph(line[2:],'Title')
  elif line.startswith('## '):p=d.add_heading(line[3:],1)
  elif line.startswith('### '):p=d.add_heading(line[4:],2)
  else:p=d.add_paragraph(line)
  if re.match(r'^\d+\. ',line):p.paragraph_format.left_indent=Cm(.4);p.paragraph_format.first_line_indent=Cm(-.4)
 # Embed complete bibliography instead of requiring a separate file for print reading.
 if src.name=='Работа.md':
  bp=d.add_heading('Библиографический список',1)
  if src.parent.name=='ИСР_1.2':bp.paragraph_format.page_break_before=True
  bib=(BASE/'Библиография.md').read_text().split('## Материалы курса')[0]
  for ln in bib.splitlines():
   if re.match(r'^\d+\. ',ln):
    ln=re.sub(r' Изучены все содержательные разделы; локально:.*$', '', ln)
    ln=re.sub(r' (?:Официальное|Официальная|Официальный|Концептуальная).*$', '', ln)
    ln=re.sub(r' Карточка университета:.*$', '', ln)
    p=d.add_paragraph(clean(ln));p.paragraph_format.line_spacing=1;p.paragraph_format.space_after=Pt(5)
    for r in p.runs:r.font.size=Pt(11)
 d.core_properties.author='Адаменко Семён Сергеевич';d.core_properties.title=d.paragraphs[0].text
 d.save(dst)
for k in items:render_markdown(BASE/k/'Работа.md',BASE/k/'Работа.docx')

W='http://schemas.openxmlformats.org/wordprocessingml/2006/main';R='http://schemas.openxmlformats.org/officeDocument/2006/relationships';ns={'w':W}
def paragraph_pic(k,size):
 tiny=Document();p=tiny.add_paragraph();p.paragraph_format.space_before=Pt(0);p.paragraph_format.space_after=Pt(4);p.paragraph_format.line_spacing=1
 p.add_run().add_picture(str(QR/(k+'.png')),width=Cm(size))
 el=copy.deepcopy(p._p)
 for e in el.iter():
  if e.tag.endswith('}blip'):e.set('{'+R+'}embed','rIdNir'+k.replace('.','').replace('_',''))
  if e.tag.endswith('}docPr'):e.set('id',str(100+list(urls).index(k)));e.set('name','QR '+k);e.set('descr',urls[k])
 return el

def patch_form(src,dst,isreport):
 with zipfile.ZipFile(src) as z:parts={x.filename:z.read(x.filename) for x in z.infolist()};infos=z.infolist()
 doc=E.fromstring(parts['word/document.xml']);body=doc.find('w:body',ns)
 # Repository formatting requirements override long dashes in the original text.
 for t in doc.findall('.//w:t',ns):t.text=clean(t.text or '')
 if isreport:
  labels=[p for p in body.findall('w:p',ns) if 'QR-код задания' in ''.join(p.itertext())]
  for p,k in zip(labels[:5],items):
   p.addnext(paragraph_pic(k,3.8))
   # Keep each task instruction and its QR together.
   group=[p];prev=p.getprevious()
   while prev is not None and prev.tag=='{'+W+'}p':
    txt=''.join(prev.itertext())
    if not txt.strip():break
    group.append(prev)
    if 'Задание ' in txt:break
    prev=prev.getprevious()
   for el in group:
    pr=el.find('w:pPr',ns)
    if pr is None:pr=E.Element('{'+W+'}pPr');el.insert(0,pr)
    E.SubElement(pr,'{'+W+'}keepNext')
  # The sixth slot is the unselected library alternative and intentionally has no QR.
 else:
  rows=body.findall('w:tbl/w:tr',ns)
  for rowidx,k in [(3,items[0]),(4,items[1]),(5,items[2]),(6,items[3]),(8,items[4]),(10,'Портфолио')]:
   cells=rows[rowidx].findall('w:tc',ns);cells[0].append(paragraph_pic(k,3.4))
   pr=rows[rowidx].find('w:trPr',ns)
   if pr is None:pr=E.Element('{'+W+'}trPr');rows[rowidx].insert(0,pr)
   E.SubElement(pr,'{'+W+'}cantSplit')
 rel=E.fromstring(parts['word/_rels/document.xml.rels'])
 for k in urls:
  name='nir-'+str(list(urls).index(k))+'.png'
  E.SubElement(rel,'{http://schemas.openxmlformats.org/package/2006/relationships}Relationship',Id='rIdNir'+k.replace('.','').replace('_',''),Type=R+'/image',Target='media/'+name)
  parts['word/media/'+name]=(QR/(k+'.png')).read_bytes()
 ct=E.fromstring(parts['[Content_Types].xml'])
 if not any(x.get('Extension')=='png' for x in ct):E.SubElement(ct,'{http://schemas.openxmlformats.org/package/2006/content-types}Default',Extension='png',ContentType='image/png')
 parts['word/document.xml']=E.tostring(doc,xml_declaration=True,encoding='UTF-8',standalone=True)
 parts['word/_rels/document.xml.rels']=E.tostring(rel,xml_declaration=True,encoding='UTF-8',standalone=True)
 parts['[Content_Types].xml']=E.tostring(ct,xml_declaration=True,encoding='UTF-8',standalone=True)
 with zipfile.ZipFile(dst,'w',zipfile.ZIP_DEFLATED) as z:
  for name,data in parts.items():z.writestr(name,data)
 changed={n for n in parts if n in [x.filename for x in infos] and parts[n]!=zipfile.ZipFile(src).read(n)}
 print(dst.name,'изменены части:',changed)
 assert changed <= {'word/document.xml','word/_rels/document.xml.rels','[Content_Types].xml'}
patch_form(BASE/'Материалы_курса/Шаблон_отчета.docx',OUT/'Отчет_с_QR.docx',True)
patch_form(BASE/'Материалы_курса/Шаблон_задания.docx',OUT/'Задание_с_QR.docx',False)
print('Созданы 5 работ DOCX, QR-коды и 2 формы на основе оригиналов')

import runpy
runpy.run_path(str(Path(__file__).with_name("заполнить.py")))
