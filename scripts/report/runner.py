
import sys, os, math, copy
sys.path.insert(0,"/tmp")
exec(open("/tmp/bbase.py").read())
for f in ["c1","c2","c3","c4","c5"]:
    exec(open(f"/tmp/{f}.py").read())
# вставка контента
for el in OLD: body.remove(el)
for el in ELEMENTS: final_sect.addprevious(el)
CH={"1 Проектирование информационной системы","2 Разработка информационной системы","3 Тестирование информационной системы","Заключение","Список использованных источников","Приложение А Инструкция пользователя","Приложение Б Инструкция программиста"}
for el in ELEMENTS:
    if el.tag!=q('p'): continue
    ppr=el.find(q('pPr'))
    if ppr is None: continue
    ps=ppr.find(q('pStyle'))
    if ps is None or ps.get(q('val'))!='1765': continue
    pb=ppr.find(q('pageBreakBefore'))
    if pb is not None: ppr.remove(pb)
    txt="".join(x.text or "" for x in el.findall('.//'+q('t')))
    if txt in CH: ppr.insert(1, etree.Element(q('pageBreakBefore')))
# --- симуляция пагинации ---
from PIL import Image
USABLE=245.0; LINE=7.41; CHARS=70
TOP={"Введение","1 Проектирование информационной системы","2 Разработка информационной системы","3 Тестирование информационной системы","Заключение","Список использованных источников","Приложение А Инструкция пользователя","Приложение Б Инструкция программиста"}
def el_height(el):
    tag=el.tag.split('}')[1]
    if tag=='tbl':
        rows=el.findall(q('tr')); return len(rows)*7.0+2
    if tag=='p':
        # картинка?
        dr=el.find('.//'+q('drawing'))
        if dr is not None:
            ext=dr.find('.//{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}extent')
            if ext is not None:
                cy=int(ext.get('cy')); return cy/914400*25.4+1.0
            return 100
        txt="".join(x.text or "" for x in el.findall('.//'+q('t')))
        ppr=el.find(q('pPr')); style=""
        if ppr is not None:
            ps=ppr.find(q('pStyle'))
            if ps is not None: style=ps.get(q('val'))
        if style=='1765': return LINE
        # listing?
        rpr=el.find('.//'+q('rFonts'))
        if rpr is not None and rpr.get(q('ascii'))=='Courier New':
            return max(1,txt.count("\n")+1)*3.53
        if not txt.strip(): return LINE
        return math.ceil(len(txt)/CHARS)*LINE
    return 0
page=2; cur=0.0; heading_pages={}
for el in ELEMENTS:
    tag=el.tag.split('}')[1]
    if tag=='p':
        ppr=el.find(q('pPr')); style=""
        if ppr is not None:
            ps=ppr.find(q('pStyle'))
            if ps is not None: style=ps.get(q('val'))
        txt="".join(x.text or "" for x in el.findall('.//'+q('t')))
        if style=='1765':
            if txt in TOP:
                page+=1; cur=0.0
            heading_pages[txt]=page
    h=el_height(el)
    if cur+h>USABLE:
        page+=1; cur=0.0
    cur+=h
print("heading_pages:", heading_pages)
# --- TOC: 14pt + номера ---
toc_map=[("Введение","Введение"),("1. Проектирование информационной системы","1 Проектирование информационной системы"),("1.1. Анализ предметной области","1.1 Анализ предметной области"),("1.2. Проектирование диаграммы прецедентов","1.2 Проектирование диаграммы прецедентов"),("1.3. Проектирование схемы данных","1.3 Проектирование схемы данных"),("1.4. Средства разработки","1.4 Средства разработки"),("1.5. Разработка макетов интерфейса","1.5 Разработка макетов интерфейса"),("2. Разработка информационной системы","2 Разработка информационной системы"),("2.1. Разработка базы данных","2.1 Разработка базы данных"),("2.2. Разработка серверной части","2.2 Разработка серверной части"),("2.3. Разработка клиентской части","2.3 Разработка клиентской части"),("3. Тестирование информационной системы","3 Тестирование информационной системы"),("Заключение","Заключение"),("Список использованных источников","Список использованных источников"),("Приложение А. Инструкция пользователя","Приложение А Инструкция пользователя"),("Приложение Б. Инструкция программиста","Приложение Б Инструкция программиста")]
toc_paras=TOC
for i,(label,key) in enumerate(toc_map):
    if i>=len(toc_paras): break
    p=toc_paras[i]; clear_runs(p)
    pg=heading_pages.get(key,3)
    r=etree.SubElement(p,q('r')); rpr=etree.SubElement(r,q('rPr'))
    f=etree.SubElement(rpr,q('rFonts')); f.set(q('ascii'),'Times New Roman'); f.set(q('hAnsi'),'Times New Roman')
    sz=etree.SubElement(rpr,q('sz')); sz.set(q('val'),'28'); szcs=etree.SubElement(rpr,q('szCs')); szcs.set(q('val'),'28')
    t=etree.SubElement(r,q('t')); t.set('{http://www.w3.org/XML/1998/namespace}space','preserve'); t.text=label
    r2=etree.SubElement(p,q('r')); etree.SubElement(r2,q('tab'))
    r3=etree.SubElement(p,q('r')); rpr3=etree.SubElement(r3,q('rPr'))
    f3=etree.SubElement(rpr3,q('rFonts')); f3.set(q('ascii'),'Times New Roman'); f3.set(q('hAnsi'),'Times New Roman')
    sz3=etree.SubElement(rpr3,q('sz')); sz3.set(q('val'),'28')
    t3=etree.SubElement(r3,q('t')); t3.text=str(pg)
for p in toc_paras[len(toc_map):]:
    body.remove(p)
d.save("/tmp/work/KP_new.docx")
print("saved", os.path.getsize("/tmp/work/KP_new.docx"))
