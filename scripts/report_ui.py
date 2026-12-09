import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle, Ellipse
plt.rcParams["font.family"]="DejaVu Sans"
LIGHT=dict(bg="#eef0f7",card="#ffffff",ink="#1e293b",mut="#94a3b8",line="#e2e8f0",soft="#f1f5f9")
DARK=dict(bg="#0f172a",card="#1e293b",ink="#e2e8f0",mut="#94a3b8",line="#334155",soft="#243044")
IND="#6366f1"; NAV="#151724"
class Shot:
    def __init__(self,url,dark=False,h=65):
        self.T=DARK if dark else LIGHT
        self.fig,self.ax=plt.subplots(figsize=(10,h/10),dpi=150)
        self.ax.set_xlim(0,100);self.ax.set_ylim(0,h);self.ax.axis("off"); self.h=h
        self.ax.add_patch(Rectangle((0,0),100,h,fc=self.T["bg"]))
        self.ax.add_patch(Rectangle((0,h-3),100,3,fc="#dee3ea"))
        for i,c in enumerate(["#ff5f57","#febc2e","#28c840"]): self.ax.add_patch(Circle((2+i*1.6,h-1.5),0.5,fc=c))
        self.card(12,h-2.5,60,2,fc="#ffffff",ec="#cbd5e1",r=0.8); self.txt(14,h-1.5,url,6.5,"#64748b")
        self.ax.add_patch(Rectangle((0,h-9),100,6,fc=NAV))
        self.card(2,h-7.6,3.2,3.2,fc=IND,ec=IND,r=0.8); self.txt(3.6,h-6,"К",8,"white","bold",ha="center")
        self.txt(6.2,h-6,"Конкурс проектов",8.5,"white","bold")
        x=38
        for s in ["Конкурсы","Проекты","Рейтинг","Мои проекты","Дашборд"]: self.txt(x,h-6,s,7,"#c7d2fe");x+=len(s)*1.05+4
        self.ax.add_patch(Circle((88,h-6),1.3,fc="#334155")); self.txt(88,h-6.1,"!",7,"#fbbf24","bold",ha="center")
        self.ax.add_patch(Circle((88.9,h-5.1),0.45,fc="#ef4444"))
        self.card(91,h-7.4,3,2.8,fc="#334155",ec="#475569",r=0.6); self.txt(92.5,h-6,"◐",7,"#cbd5e1",ha="center")
        self.card(95,h-7.4,3.2,2.8,fc=IND,ec=IND,r=0.6); self.txt(96.6,h-6,"АН",6.5,"white","bold",ha="center")
    def card(self,x,y,w,h,fc=None,ec=None,r=1.0):
        self.ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle=f"round,pad={r}",fc=fc or self.T["card"],ec=ec or self.T["line"],lw=1))
    def txt(self,x,y,s,fs=7,c=None,w="normal",ha="left"):
        s="".join(ch for ch in s if ord(ch)<0xFFFF)
        self.ax.text(x,y,s,fontsize=fs,color=c or self.T["ink"],weight=w,ha=ha,va="center")
    def btn(self,x,y,w,h,label,kind="primary",fs=6.5):
        if kind=="primary": fc,ec,tc=IND,IND,"white"
        elif kind=="soft": fc,ec,tc=("#334155" if self.T is DARK else "#eef2ff"),None,("#a5b4fc" if self.T is DARK else "#4f46e5")
        elif kind=="danger": fc,ec,tc="#fee2e2",None,"#b91c1c"
        elif kind=="success": fc,ec,tc="#d1fae5",None,"#047857"
        elif kind=="light": fc,ec,tc="#ffffff",None,"#1e293b"
        else: fc,ec,tc="#334155","#475569","white"
        self.card(x,y,w,h,fc=fc,ec=ec or fc,r=0.6);self.txt(x+w/2,y+h/2,label,fs,tc,"bold",ha="center")
    def chip(self,x,y,label,fc=None,tc=None,fs=6):
        w=len(label)*0.62+2.4
        self.card(x,y,w,2.2,fc=fc or self.T["soft"],ec=fc or self.T["soft"],r=0.9)
        self.txt(x+w/2,y+1.1,label,fs,tc or self.T["mut"],ha="center"); return w
    def field(self,x,y,w,label,ph="",h=3.2):
        self.txt(x,y+h+1.2,label,6.5,self.T["mut"],"bold")
        self.card(x,y,w,h,fc=("#0f172a" if self.T is DARK else "#fbfcfe"),ec=self.T["line"],r=0.6); self.txt(x+1,y+h/2,ph,6.5,self.T["mut"])
    def table(self,x,y,w,cols,rows,colx,rowh=3.4):
        self.card(x,y-rowh*len(rows)-3.6,w,rowh*len(rows)+3.6)
        self.ax.add_patch(Rectangle((x,y-3.6),w,3.6,fc=self.T["soft"]))
        for c,cx in zip(cols,colx): self.txt(x+cx,y-1.8,c,6,self.T["mut"],"bold")
        for i,row in enumerate(rows):
            ry=y-3.6-rowh*(i+0.5)
            if i: self.ax.plot([x+0.5,x+w-0.5],[ry+rowh/2]*2,color=self.T["line"],lw=0.7)
            for val,cx in zip(row,colx):
                if isinstance(val,tuple): self.chip(x+cx,ry-1.1,val[0],fc=val[1],tc=val[2])
                else: self.txt(x+cx,ry,str(val),6.5)
        return y-rowh*len(rows)-3.6
    def hero(self,x,y,w,h,title,sub):
        self.card(x,y,w,h,fc="#312e81",ec="#312e81",r=1.4)
        self.ax.add_patch(Circle((x+w-6,y+h-2),7,fc="#8b5cf6",alpha=0.5))
        self.txt(x+3,y+h-4,title,13,"white","bold"); self.txt(x+3,y+h-8,sub,7,"#c7d2fe")
    def footer(self):
        self.ax.add_patch(Rectangle((0,0),100,4,fc="#0b1120"))
        self.txt(3,2,"Конкурс проектов · курсовой проект",6,"#94a3b8"); self.txt(70,2,"Конкурсы  Проекты  Рейтинг  API",6,"#cbd5e1")
    def save(self,name):
        plt.tight_layout();plt.savefig(f"/tmp/shots/{name}.png",bbox_inches="tight",facecolor="white");plt.close(self.fig)
