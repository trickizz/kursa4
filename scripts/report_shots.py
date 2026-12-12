# -*- coding: utf-8 -*-
"""Генератор скриншотов отчёта (макеты + руководства). Чистая вёрстка, dpi=200,
координаты в мм = физический размер вставки, авто-размер кнопок/чипов по тексту."""
import sys, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle
plt.rcParams["font.family"]="DejaVu Sans"
DPI=200
LIGHT=dict(bg="#eef0f7",card="#ffffff",ink="#1e293b",mut="#64748b",line="#e2e8f0",soft="#f1f5f9")
DARK=dict(bg="#0f172a",card="#1e293b",ink="#e2e8f0",mut="#94a3b8",line="#334155",soft="#243044")
IND="#6366f1"; NAV="#151724"
class UI:
    def __init__(self,w,h,dark=False,kind="browser",url="https://contest.example/"):
        self.w=w;self.h=h;self.T=DARK if dark else LIGHT;self.dark=dark
        self.fig=plt.figure(figsize=(w/25.4,h/25.4),dpi=DPI)
        self.ax=self.fig.add_axes([0,0,1,1]);self.ax.set_xlim(0,w);self.ax.set_ylim(0,h)
        self.ax.set_aspect("equal");self.ax.axis("off");self.fig.canvas.draw()
        self.rend=self.fig.canvas.get_renderer()
        self.rect(0,0,w,h,self.T["bg"])
        self.top=h
        if kind=="browser": self._chrome(url)
        elif kind=="terminal": self._termchrome(url)
    def mw(self,s,fs,w="normal"):
        t=self.ax.text(0,0,s,fontsize=fs,weight=w);bb=t.get_window_extent(renderer=self.rend);t.remove()
        return bb.width/DPI*25.4
    def rect(self,x,y,w,h,fc,ec=None,lw=0.8):
        self.ax.add_patch(Rectangle((x,y),w,h,fc=fc,ec=ec or fc,lw=lw))
    def card(self,x,y,w,h,fc=None,ec=None,r=1.2):
        self.ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle=f"round,pad=0,rounding_size={r}",fc=fc or self.T["card"],ec=ec or self.T["line"],lw=1))
    def txt(self,x,y,s,fs=8,c=None,w="normal",ha="left",va="center",mono=False):
        s="".join(ch for ch in s if ord(ch)<0xFFFF)
        fam="DejaVu Sans Mono" if mono else "DejaVu Sans"
        self.ax.text(x,y,s,fontsize=fs,color=c or self.T["ink"],weight=w,ha=ha,va=va,family=fam)
    def _chrome(self,url):
        h=self.w and self.h;w=self.w
        self.rect(0,h-7,w,7,"#dee3ea")
        for i,c in enumerate(["#ff5f57","#febc2e","#28c840"]): self.ax.add_patch(Circle((3+i*3.4,h-3.5),1.1,fc=c))
        self.card(14,h-6,w-18,4.2,fc="#ffffff",ec="#cbd5e1",r=0.8);self.txt(16,h-3.9,url,7,"#64748b")
        self.rect(0,h-19,w,12,NAV)
        self.card(3,h-16.5,7,7,fc=IND,ec=IND,r=1);self.txt(6.5,h-13,"К",9,"white","bold",ha="center")
        self.txt(12,h-13,"Конкурс проектов",9.5,"white","bold")
        logo_end=12+self.mw("Конкурс проектов",9.5,"bold")
        items=["Конкурсы","Проекты","Рейтинг","Мои проекты","Дашборд"]
        avail=(w-29)-(logo_end+5)
        def _tot(it,f,g): return sum(self.mw(s,f) for s in it)+g*(len(it)-1)
        fs,gap=7.5,5; fit=False
        for f in (7.5,7,6.5,6):
            for g in (5,4,3):
                if _tot(items,f,g)<=avail: fs,gap=f,g; fit=True; break
            if fit: break
        if not fit:
            fs,gap=6,3
            while len(items)>2 and _tot(items,fs,gap)>avail: items.pop()
        x=logo_end+5
        for s in items:
            self.txt(x,h-13,s,fs,"#c7d2fe"); x+=self.mw(s,fs)+gap
        self.ax.add_patch(Circle((w-21,h-13),2.3,fc="#334155"));self.txt(w-21,h-13.2,"!",8,"#fbbf24","bold",ha="center")
        self.card(w-16,h-16,6.5,6,fc="#334155",ec="#475569",r=0.8);self.txt(w-12.75,h-13,"◐",8,"#cbd5e1",ha="center")
        self.card(w-8,h-16,6,6,fc=IND,ec=IND,r=0.8);self.txt(w-5,h-13,"АН",7,"white","bold",ha="center")
        self.top=h-19
    def _termchrome(self,title):
        w=self.w;h=self.h
        self.rect(0,0,w,h,"#0c0c0c");self.rect(0,h-8,w,8,"#2d2d2d")
        for i,c in enumerate(["#ff5f57","#febc2e","#28c840"]): self.ax.add_patch(Circle((3+i*3.4,h-4),1.1,fc=c))
        self.txt(w/2,h-4,title,7.5,"#cccccc",ha="center")
        self.top=h-8
    def btn(self,x,y,label,kind="primary",fs=8,h=8):
        tw=self.mw(label,fs,"bold");w=tw+8
        pal={"primary":(IND,IND,"white"),"soft":("#334155" if self.dark else "#eef2ff",None,"#a5b4fc" if self.dark else "#4f46e5"),
             "danger":("#fee2e2",None,"#b91c1c"),"success":("#d1fae5",None,"#047857"),"light":("#ffffff",self.T["line"],"#1e293b"),
             "ghost":("#334155","#475569","white")}
        fc,ec,tc=pal[kind];self.card(x,y,w,h,fc=fc,ec=ec or fc,r=1);self.txt(x+w/2,y+h/2,label,fs,tc,"bold",ha="center")
        return w
    def chip(self,x,y,label,fc=None,tc=None,fs=7):
        w=self.mw(label,fs)+5;self.card(x,y,w,5.5,fc=fc or self.T["soft"],ec=fc or self.T["soft"],r=1.4)
        self.txt(x+w/2,y+2.75,label,fs,tc or self.T["mut"],ha="center");return w
    def field(self,x,y,w,label,ph="",h=8):
        self.txt(x,y+h+2.5,label,7.5,self.T["mut"],"bold")
        self.card(x,y,w,h,fc=("#0f172a" if self.dark else "#fbfcfe"),ec=self.T["line"],r=0.8)
        if ph: self.txt(x+2.5,y+h/2,ph,8,self.T["mut"])
    def title(self,x,y,s,fs=12): self.txt(x,y,s,fs,self.T["ink"],"bold")
    def table(self,x,y,w,cols,rows,fracs,rowh=7,fs=7.5):
        hh=rowh*len(rows)+8;self.card(x,y-hh,w,hh)
        self.rect(x,y-8,w,8,self.T["soft"])
        cx=[x+2]
        for f in fracs[:-1]: cx.append(cx[-1]+f*w)
        for c,xx in zip(cols,cx): self.txt(xx,y-4,c,7,self.T["mut"],"bold")
        for i,row in enumerate(rows):
            ry=y-8-rowh*(i+0.5)
            if i: self.ax.plot([x+1,x+w-1],[ry+rowh/2]*2,color=self.T["line"],lw=0.7)
            for val,xx in zip(row,cx):
                if isinstance(val,tuple): self.chip(xx,ry-2.75,val[0],fc=val[1],tc=val[2])
                else: self.txt(xx,ry,str(val),fs)
        return y-hh
    def save(self,name):
        self.fig.savefig(f"/tmp/shots/{name}.png",dpi=DPI,facecolor="white");plt.close(self.fig)
