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
 parts['word/document.xml']=E.tostring(x,encoding='UTF-8',xml_declaration=True,standalone=True)
 with ZipFile(path,'w',ZIP_DEFLATED) as z:
  for n,data in parts.items():z.writestr(n,data)
 print(name,'заполнен')
patch('Отчет_с_QR.docx',True)
patch('Задание_с_QR.docx',False)
