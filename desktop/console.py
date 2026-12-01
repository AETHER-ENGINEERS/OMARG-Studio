"""Native project overview. Every region and step is drawn from the open project."""
import math
import tkinter as tk
from tkinter import ttk

BASE = "#14181a"
SURFACE = "#20262a"
LANE = "#282d32"
EDGE = "#363b40"
TEXT = "#f5ede1"
MUTED = "#b0b5af"
GOLD = "#f2cd84"
INK = ["#deb878", "#92bca2", "#c6a3df", "#94b9cf"]
CLIP = ["#645039", "#355746", "#594267", "#395363"]
MONO = ("Consolas", 9)
FONT = ("Segoe UI", 10)
BOLD = ("Segoe UI", 10, "bold")


def label(w, text, fg=TEXT, bg=SURFACE, **options):
    return tk.Label(w, text=text, fg=fg, bg=bg, font=options.pop("font",FONT), **options)


class Overview:
    def __init__(self, ui):
        self.ui = ui
        self.column = min(getattr(ui,"selected_bar",0),len(ui.p["song"])-1)
        self.widgets = []
        self.start_bar = max(0,self.column-3)
        main=tk.Frame(ui.panel,bg=BASE)
        main.pack(fill="both",expand=True)
        self.sheet=tk.Frame(main,bg=SURFACE)
        self.sheet.pack(fill="both",expand=True)
        title=tk.Frame(self.sheet,bg=SURFACE)
        title.pack(fill="x",padx=10,pady=(7,3))
        label(title,"Playlist",font=("Segoe UI",13,"bold")).pack(side="left")
        self.range=label(title,"",fg=MUTED,font=MONO)
        self.range.pack(side="left",padx=10)
        for char,delta in [("›",1),("‹",-1)]:
            ui.btn(title,char,lambda d=delta:self.page(d)).pack(side="right",padx=1)
        ui.btn(title,"Edit arrangement",lambda:ui.show("Arrangement")).pack(side="right",padx=5)
        self.canvas=tk.Canvas(self.sheet,bg=SURFACE,highlightthickness=0,height=245,takefocus=True)
        self.canvas.pack(fill="both",expand=True,padx=7,pady=(0,7))
        self.canvas.bind("<Configure>",lambda _:self.paint())
        self.canvas.bind("<Button-1>",self.select)
        self.canvas.bind("<Double-1>",self.edit)
        self.canvas.bind("<Return>",lambda _:ui.select(ui.track,ui.scene))
        self.canvas.bind("<Left>",lambda _:self.move(-1))
        self.canvas.bind("<Right>",lambda _:self.move(1))
        lower=tk.Frame(main,bg=BASE)
        lower.pack(fill="x",pady=(7,0))
        self.rack=tk.Frame(lower,bg=SURFACE)
        self.rack.pack(side="left",fill="both",expand=True)
        bar=tk.Frame(self.rack,bg=SURFACE)
        bar.pack(fill="x",padx=10,pady=(8,3))
        label(bar,"Channel rack",font=("Segoe UI",12,"bold")).pack(side="left")
        self.scene_label=label(bar,"",fg=GOLD)
        self.scene_label.pack(side="left",padx=10)
        self.steps=tk.Canvas(self.rack,height=128,bg=SURFACE,highlightthickness=0,takefocus=True)
        self.steps.pack(fill="x",padx=8,pady=(0,8))
        self.steps.bind("<Configure>",lambda _:self.draw_steps())
        self.steps.bind("<Button-1>",self.step_click)
        self.quick=tk.Frame(lower,bg="#222a26",padx=9,pady=7)
        self.quick.pack(side="right",fill="y",padx=(7,0))
        label(self.quick,"Inspector",bg="#222a26",font=BOLD).pack(anchor="w")
        self.inspector()
        self.refresh()

    def inspector(self):
        for w in self.widgets:
            w.destroy()
        self.widgets.clear()
        ui=self.ui
        t=ui.p["tracks"][ui.track]
        name=label(self.quick,t["name"],fg=INK[ui.track],bg="#222a26")
        name.pack(anchor="w",pady=3)
        self.widgets.append(name)
        def gain(value):
            t["gain"]=float(value)
            ui.change()
        var=tk.DoubleVar(value=t["gain"])
        knob=tk.Scale(self.quick,from_=0,to=1,resolution=.01,orient="horizontal",length=108,variable=var,
                      label="Gain",command=gain,bg="#222a26",fg=TEXT,troughcolor=BASE,activebackground=GOLD,
                      highlightthickness=0,bd=0,sliderlength=10)
        knob.var=var
        knob.pack(fill="x")
        self.widgets.append(knob)
        b=ui.btn(self.quick,"Piano roll  ↗",lambda:ui.select(ui.track,ui.scene))
        b.pack(fill="x",pady=3)
        self.widgets.append(b)

    def move(self,d):
        self.column=max(0,min(len(self.ui.p["song"])-1,self.column+d))
        if self.column < self.start_bar or self.column>=self.start_bar+self.count:
            self.start_bar=self.column
        self.ui.scene=self.ui.p["song"][self.column]
        self.refresh()

    def page(self,d):
        self.start_bar=max(0,min(len(self.ui.p["song"])-1,self.start_bar+d*max(1,self.count)))
        self.paint()

    def geometry(self):
        w=max(1,self.canvas.winfo_width())
        self.left=min(135,max(74,w*.18))
        self.count=max(1,min(len(self.ui.p["song"])-self.start_bar, max(2,int((w-self.left)/70))))
        self.width=max(1,(w-self.left)/self.count)
        self.height=max(23,(self.canvas.winfo_height()-30)/4)

    def paint(self):
        c=self.canvas
        c.delete("all")
        self.geometry()
        p=self.ui.p
        self.range.configure(text=f'{len(p["song"])} bars  /  {p["bar"]}/16')
        for i,t in enumerate(p["tracks"]):
            y=30+i*self.height
            c.create_rectangle(1,y,self.left-2,y+self.height-2,fill=LANE if i!=self.ui.track else "#333a39",outline="")
            c.create_rectangle(2,y+6,5,y+self.height-7,fill=INK[i],outline="")
            c.create_text(11,y+self.height*.39,anchor="w",text=t["name"],font=BOLD,fill=TEXT)
            if self.height>=40:
                state="MUTED" if t["mute"] else "SOLO" if t["solo"] else t["voice"].upper()
                c.create_text(11,y+self.height*.73,anchor="w",text=state,font=MONO,fill=MUTED)
        for j in range(self.count):
            bar=j+self.start_bar
            scene=p["song"][bar]
            x=self.left+j*self.width
            c.create_text(x+4,13,text=f'{bar+1:02}',font=MONO,fill=GOLD if bar==self.column else MUTED,anchor="w")
            c.create_line(x,23,x+self.width-2,23,fill=EDGE)
            for i,t in enumerate(p["tracks"]):
                y=30+i*self.height
                c0=t["clips"][scene]
                right=x+self.width-3
                bottom=y+self.height-3
                selected=bar==self.column and i==self.ui.track
                c.create_rectangle(x+1,y+1,right,bottom,fill=CLIP[i] if c0["notes"] else LANE,outline=GOLD if selected else EDGE,width=2 if selected else 1)
                c.create_line(x+3,y+3,right-2,y+3,fill=INK[i])
                if self.height>=33:
                    c.create_text(x+5,y+10,text=p["scenes"][scene],fill=TEXT,font=("Segoe UI",8),anchor="w")
                top=min(bottom-4,y+17)
                notes=c0["notes"]
                if not notes:
                    continue
                lo=min(n["pitch"] for n in notes)
                hi=max(n["pitch"] for n in notes)
                for n in notes:
                    xx=x+4+(self.width-10)*n["step"]/c0["length"]
                    yy=bottom-4-(bottom-top-5)*(n["pitch"]-lo)/max(1,hi-lo)
                    end=min(right-3,xx+max(2,(self.width-10)*n["length"]/c0["length"]-1))
                    c.create_line(xx,yy,end,yy,fill=INK[i],width=2)
        self.cursor()

    def cursor(self):
        c=self.canvas
        c.delete("cursor")
        player=self.ui.player
        if not player.running() or not self.ui.song or self.ui.play_mix is not self.ui.p:
            return
        tick=player.frame/player.renderer.step
        x=self.left+(tick/self.ui.p["bar"]-self.start_bar)*self.width
        if self.left<=x<c.winfo_width():
            c.create_line(x,22,x,c.winfo_height(),fill=GOLD,tags="cursor")
            c.create_polygon(x-4,18,x+4,18,x,25,fill=GOLD,tags="cursor")

    def select(self,e):
        self.canvas.focus_set()
        i=int((e.y-30)//self.height)
        bar=self.start_bar+int((e.x-self.left)//self.width)
        if 0<=i<4:
            self.ui.track=i
        if e.x>=self.left and 0<=bar<len(self.ui.p["song"]):
            self.column=bar
            self.ui.scene=self.ui.p["song"][bar]
        self.refresh()

    def edit(self,e):
        self.select(e)
        self.ui.select(self.ui.track,self.ui.scene)

    def refresh(self):
        self.ui.selected_bar=self.column
        self.ui.scene=self.ui.p["song"][self.column]
        self.paint()
        self.draw_steps()
        self.inspector()

    def draw_steps(self):
        c=self.steps
        c.delete("all")
        p=self.ui.p
        self.scene_label.configure(text=p["scenes"][self.ui.scene])
        self.step_left=min(110,max(55,c.winfo_width()*.22))
        longest=max(t["clips"][self.ui.scene]["length"] for t in p["tracks"])
        self.sw=max(1,(c.winfo_width()-self.step_left-4)/longest)
        for i,t in enumerate(p["tracks"]):
            clip=t["clips"][self.ui.scene]
            y=4+30*i
            c.create_text(4,y+10,anchor="w",text=t["name"],font=("Segoe UI",9,"bold"),fill=INK[i])
            active={n["step"] for n in clip["notes"]}
            for s in range(clip["length"]):
                x=self.step_left+s*self.sw
                color=INK[i] if s in active else ("#45424a" if (s//4)%2 else "#35393c")
                c.create_rectangle(x+1,y,x+max(2,self.sw-2),y+20,fill=color,outline="")
                if s in active and self.sw>8:
                    c.create_line(x+3,y+3,x+self.sw-4,y+3,fill=TEXT)
        c.create_line(0,125,c.winfo_width(),125,fill=EDGE)

    def step_click(self,e):
        i=int((e.y-4)//30)
        if not 0<=i<4:
            return
        ui=self.ui
        ui.track=i
        c=ui.p["tracks"][i]["clips"][ui.scene]
        s=int((e.x-self.step_left)//self.sw)
        if 0<=s<c["length"]:
            if any(n["step"]==s for n in c["notes"]):
                c["notes"]=[n for n in c["notes"] if n["step"]!=s]
            else:
                c["notes"].append(dict(step=s,pitch=[36,38,53,69][i],length=1,velocity=.8))
            ui.change()
        self.refresh()
