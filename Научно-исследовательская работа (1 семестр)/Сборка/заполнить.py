from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from lxml import etree as E
import copy
b=Path(__file__).resolve().parents[1]
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main';ns={'w':W}
def setp(p,text):
 ts=p.findall('.//w:t',ns)
 if ts:
  ts[0].text=text
  for t in ts[1:]:t.text=''
 else:
  r=E.SubElement(p,'{'+W+'}r');E.SubElement(r,'{'+W+'}t').text=text

def assignment_layout(x,parts):
 # Remove generated QR drawings and their package assets from the assignment.
 R='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
 for drawing in list(x.findall('.//w:drawing',ns)):
  if any(e.get('{'+R+'}embed','').startswith('rIdNir') for e in drawing.iter()):
   p=drawing
   while p.tag!='{'+W+'}p':p=p.getparent()
   p.getparent().remove(p)
 relpath='word/_rels/document.xml.rels'
 rel=E.fromstring(parts[relpath])
 for r in list(rel):
  if r.get('Id','').startswith('rIdNir'):
   parts.pop('word/'+r.get('Target'),None);rel.remove(r)
 parts[relpath]=E.tostring(rel,encoding='UTF-8',xml_declaration=True,standalone=True)
 def prop(parent,tag,**attrs):
  el=parent.find('w:'+tag,ns)
  if el is None:el=E.SubElement(parent,'{'+W+'}'+tag)
  el.attrib.clear()
  for k,v in attrs.items():el.set('{'+W+'}'+k,str(v))
  return el
 table=x.find('.//w:tbl',ns);pr=table.find('w:tblPr',ns)
 sect=x.find('.//w:sectPr',ns);page=sect.find('w:pgSz',ns);margins=sect.find('w:pgMar',ns)
 width=int(page.get('{'+W+'}w'))-int(margins.get('{'+W+'}left'))-int(margins.get('{'+W+'}right'))
 widths=[4000,3000,1055,width-8055]
 prop(pr,'tblW',w=width,type='dxa');prop(pr,'tblInd',w=0,type='dxa');prop(pr,'tblLayout',type='fixed')
 grid=table.find('w:tblGrid',ns)
 for child in list(grid):grid.remove(child)
 for w in widths:E.SubElement(grid,'{'+W+'}gridCol').set('{'+W+'}w',str(w))
 cellmargins=prop(pr,'tblCellMar')
 for side in ['top','bottom','left','right']:prop(cellmargins,side,w=80,type='dxa')
 for index,row in enumerate(table.findall('w:tr',ns)):
  rowpr=row.find('w:trPr',ns)
  if rowpr is None:rowpr=E.Element('{'+W+'}trPr');row.insert(0,rowpr)
  for child in list(rowpr):
   if E.QName(child).localname in ['cantSplit','trHeight','tblHeader']:rowpr.remove(child)
  prop(rowpr,'cantSplit',val=1)
  if index<2:prop(rowpr,'tblHeader',val=1)
  col=0
  for cell in row.findall('w:tc',ns):
   cp=cell.find('w:tcPr',ns);span=cp.find('w:gridSpan',ns)
   count=int(span.get('{'+W+'}val')) if span is not None else 1
   prop(cp,'tcW',w=sum(widths[col:col+count]),type='dxa');col+=count
   for p in cell.findall('w:p',ns):
    pp=p.find('w:pPr',ns)
    if pp is None:pp=E.Element('{'+W+'}pPr');p.insert(0,pp)
    for child in list(pp):
     if E.QName(child).localname in ['ind','tabs','numPr']:pp.remove(child)
    prop(pp,'ind',left=0,right=0,firstLine=0)
    if count==4:
     prop(pp,'jc',val='left');prop(pp,'keepNext',val=1)

def patch(name,report):
 path=b/'Отчетность'/name
 with ZipFile(path) as z:parts={n:z.read(n) for n in z.namelist()}
 x=E.fromstring(parts['word/document.xml']);body=x.find('w:body',ns)
 ps=body.findall('w:p',ns)
 def text(p):return ''.join(p.itertext())
 if report:
  for p in ps:
   t=text(p)
   if 'Руководитель [регалии]' in t:setp(p,'Руководитель: д.п.н., проф., зав. кафедрой ИТиЭО')
   elif t.strip()=='(ФИО)':
    prev=p.getprevious();allprev=''.join(''.join(v.itertext()) for v in list(body)[:list(body).index(p)])
    setp(p,'(Адаменко Семён Сергеевич)' if 'Студент ' in allprev else '(Власова Е.З.)')
   elif 'Студент __ курса' in t:setp(p,'Студент 1 курса')
   elif '_____года' in t:setp(p,'2026')
  # Remove only the unselected library alternative, matching the classmate's form.
  for p in list(body.findall('w:p',ns)):
   if 'Создать (сформировать)' in text(p):
    nxt=p.getnext();body.remove(p)
    while nxt is not None:
     after=nxt.getnext();v=text(nxt)
     if 'Руководитель практики' in v:break
     body.remove(nxt);nxt=after
 else:
  for p in ps:
   t=text(p)
   if t.startswith('Студента '):setp(p,'Студента Адаменко Семёна Сергеевича')
   elif t.startswith('Руководитель ') and not t.startswith('Руководитель НИР'):setp(p,'Руководитель Власова Елена Зотиковна, доктор педагогических наук, профессор, заведующий кафедрой ИТиЭО')
   elif t.startswith('Утверждено приказом'):setp(p,'Утверждено приказом ФГБОУ ВО «РГПУ им. А. И. Герцена» № 0104-1202/03-ПР «26» ноября 2026 г.')
   elif t.startswith('Срок представления'):setp(p,'Срок представления студентом отчета по практике на кафедру 28 декабря 2026 г.')
   elif t.startswith('Задание принял к исполнению'):setp(p,'Задание принял к исполнению «15» декабря 2026 г. _____________________')
  rows=body.findall('w:tbl/w:tr',ns)
  for row in rows:
   cs=row.findall('w:tc',ns)
   if len(cs)<4:continue
   label=text(cs[0])
   dates=next(((plan,actual) for k,plan,actual in [('1.1.','16.12','20.12'),('1.2.','18.12','21.12'),('1.3.','19.12','22.12'),('1.4.','24.12','24.12'),('2.1. Создать электронный','25.12','25.12'),('Подготовить электронное','26.12','26.12')] if label.startswith(k)),None)
   if dates:
    plan,actual=dates
    setp(cs[2].find('w:p',ns),plan)
    setp(cs[3].find('w:p',ns),actual)
    for cell in cs[2:4]:
     para=cell.find('w:p',ns);pr=para.find('w:pPr',ns)
     if pr is None:pr=E.SubElement(para,'{'+W+'}pPr')
     for old in list(pr):
      if old.tag in ['{'+W+'}ind','{'+W+'}jc']:pr.remove(old)
     E.SubElement(pr,'{'+W+'}ind').set('{'+W+'}left','0')
     E.SubElement(pr,'{'+W+'}jc').set('{'+W+'}val','center')
   if 'Создать (сформировать)' in label:row.getparent().remove(row)
  table=body.find('w:tbl',ns)
  for p in body.findall('w:p',ns):
   if list(body).index(p)>list(body).index(table) and text(p).startswith('Руководитель '):setp(p,'Руководитель НИР _______________________________.')
  assignment_layout(x,parts)
 parts['word/document.xml']=E.tostring(x,encoding='UTF-8',xml_declaration=True,standalone=True)
 with ZipFile(path,'w',ZIP_DEFLATED) as z:
  for n,data in parts.items():z.writestr(n,data)
 print(name,'заполнен')
patch('Отчет_с_QR.docx',True)
# Assignment source: https://docs.google.com/document/d/1Z5jQO3PiEv0yJ8owwwqrBlS-7CHMgocy-Nt5E_dYGsA/edit
# Its DOCX and PDF are exported from Google Docs, preserving the original layout.
