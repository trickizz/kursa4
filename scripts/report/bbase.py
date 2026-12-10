# -*- coding: utf-8 -*-
import copy, os, math
import docx
from lxml import etree
from docx.shared import Cm
from docx.text.paragraph import Paragraph
from docx.oxml import parse_xml
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
def q(t): return '{%s}%s'%(W,t)
d=docx.Document("/tmp/work/KP_cur.docx")
body=d.element.body
children=list(body.iterchildren())
final_sect=children[-1]
def _ptext(e): return "".join(x.text or "" for x in e.findall('.//'+q('t')))
_first=next(i for i,e in enumerate(children) if e.tag==q('p') and e.find(q('pPr')) is not None and e.find(q('pPr')).find(q('pStyle')) is not None and e.find(q('pPr')).find(q('pStyle')).get(q('val'))=='1765' and _ptext(e)=='Введение')
OLD=children[_first:-1]
TOC=[e for e in children[1:_first] if e.tag==q('p') and (e.find(q('pPr')) is None or e.find(q('pPr')).find(q('sectPr')) is None)]
assert _first==19 and len(TOC)==17
TPL={k:parse_xml(open(f"/tmp/tpl_{k}.xml","rb").read()) for k in ["heading","normal","list","listing","tcap","tbl","testtbl"]}
def clear_runs(p):
    for r in p.findall(q('r')): p.remove(r)
    for b in p.findall(q('bookmarkStart')): p.remove(b)
    for b in p.findall(q('bookmarkEnd')): p.remove(b)
    for h in p.findall(q('hyperlink')): p.remove(h)
    return p
def set_text(p,text,kind):
    clear_runs(p)
    if kind=='listing':
        r=etree.SubElement(p,q('r')); rpr=etree.SubElement(r,q('rPr'))
        f=etree.SubElement(rpr,q('rFonts')); f.set(q('ascii'),'Courier New'); f.set(q('hAnsi'),'Courier New'); f.set(q('eastAsia'),'Courier New')
        sz=etree.SubElement(rpr,q('sz')); sz.set(q('val'),'20')
        for i,ln in enumerate(text.split("\n")):
            if i: etree.SubElement(r,q('br'))
            t=etree.SubElement(r,q('t')); t.set('{http://www.w3.org/XML/1998/namespace}space','preserve'); t.text=ln
    else:
        r=etree.SubElement(p,q('r'))
        if kind=='heading':
            rpr=etree.SubElement(r,q('rPr')); sz=etree.SubElement(rpr,q('szCs')); sz.set(q('val'),'28')
            lang=etree.SubElement(rpr,q('lang')); lang.set(q('val'),'ru-RU')
        t=etree.SubElement(r,q('t')); t.set('{http://www.w3.org/XML/1998/namespace}space','preserve'); t.text=text
    return p
def para(kind,text): return set_text(copy.deepcopy(TPL[kind]),text,kind)
def heading(t): return para('heading',t)
def normal(t): return para('normal',t)
def bullet(t): return para('list',t)
def listing(t): return para('listing',t)
def tcap(t): return para('tcap',t)
def empty(): return para('normal','')
def make_table(rows,widths,style='tbl'):
    src=parse_xml(open(f"/tmp/tpl_{style}.xml","rb").read())
    tbl=copy.deepcopy(src)
    for tr in tbl.findall(q('tr')): tbl.remove(tr)
    proto=src.find(q('tr'))
    for ri,row in enumerate(rows):
        tr=copy.deepcopy(proto); tcs=tr.findall(q('tc'))
        while len(tcs)<len(row): tr.append(copy.deepcopy(tcs[-1])); tcs=tr.findall(q('tc'))
        while len(tcs)>len(row): tr.remove(tcs[-1]); tcs=tr.findall(q('tc'))
        for ci,(tc,val) in enumerate(zip(tcs,row)):
            tcw=tc.find(q('tcPr')).find(q('tcW'))
            if tcw is not None and ci<len(widths): tcw.set(q('w'),str(widths[ci]))
            ps=tc.findall(q('p')); p=ps[0]
            for extra in ps[1:]: tc.remove(extra)
            clear_runs(p)
            r=etree.SubElement(p,q('r')); rpr=etree.SubElement(r,q('rPr'))
            f=etree.SubElement(rpr,q('rFonts')); f.set(q('ascii'),'Times New Roman'); f.set(q('hAnsi'),'Times New Roman')
            b=etree.SubElement(rpr,q('b')); b.set(q('val'),'0')
            t=etree.SubElement(r,q('t')); t.set('{http://www.w3.org/XML/1998/namespace}space','preserve'); t.text=str(val)
            r.append(t); p.append(r)
        if ri==0:
            trpr=tr.find(q('trPr'))
            if trpr is None: trpr=etree.Element(q('trPr')); tr.insert(0,trpr)
            if trpr.find(q('tblHeader')) is None: etree.SubElement(trpr,q('tblHeader'))
        tbl.append(tr)
    return tbl
def img_para(path,width_cm=16.0):
    p=copy.deepcopy(TPL['normal']); clear_runs(p)
    ppr=p.find(q('pPr')); jc=ppr.find(q('jc'))
    if jc is not None: jc.set(q('val'),'center')
    ind=ppr.find(q('ind'))
    if ind is not None: ind.set(q('firstLine'),'0')
    body.append(p); par=Paragraph(p,d); run=par.add_run(); run.add_picture(path,width=Cm(width_cm)); body.remove(p)
    return p
def caption(text):
    p=copy.deepcopy(TPL['normal']); clear_runs(p)
    ppr=p.find(q('pPr')); jc=ppr.find(q('jc'))
    if jc is not None: jc.set(q('val'),'center')
    ind=ppr.find(q('ind'))
    if ind is not None: ind.set(q('firstLine'),'0')
    r=etree.SubElement(p,q('r')); t=etree.SubElement(r,q('t')); t.set('{http://www.w3.org/XML/1998/namespace}space','preserve'); t.text=text
    return p
ELEMENTS=[]
def add(el): ELEMENTS.append(el)
def figure(fname,cap,width=16.0):
    add(img_para(f"/tmp/shots/{fname}",width)); add(caption(cap)); add(empty())
