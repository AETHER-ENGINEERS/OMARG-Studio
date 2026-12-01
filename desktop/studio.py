"""OMARG Studio desktop. Run with Python 3.10+ and desktop/requirements.txt."""
import base64
import copy
import io
import json
import math
import os
from pathlib import Path
import queue
import tempfile
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk
import urllib.request
import urllib.parse
import uuid

import sounddevice as sd
import soundfile as sf
from console import Overview, BASE, SURFACE, MUTED, INK, label
from audio import Renderer, RATE, BLOCK, decode_assets, history_for

ROOT = Path(__file__).resolve().parent
BG, PANEL, FG, DIM = BASE, SURFACE, "#f3edde", MUTED
PURPLE, GOLD, GREEN = "#54335f", "#e6c77e", "#35624b"
COLORS = ["#e6c77e", "#92c59e", "#c29ed8", "#99bdcf"]


def atomic_write(path, content):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        name = temp.name
        try:
            temp.write(content)
        except BaseException:
            temp.close()
            Path(name).unlink(missing_ok=True)
            raise
    try:
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def read_project(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    p = data["p"]
    if (p["version"] != 2 or len(p["tracks"]) != 4 or len(p["scenes"]) != 4
            or not 40 <= p["bpm"] <= 300 or not 1 <= p["bar"] <= 64
            or not p["song"] or any(i not in range(4) for i in p["song"])):
        raise ValueError("Expected a version 2 OMARG workstation project")
    for t in p["tracks"]:
        if len(t["clips"]) != 4:
            raise ValueError("Expected four scenes per track")
        for c in t["clips"]:
            if not 1 <= c["length"] <= 64:
                raise ValueError("Invalid clip length")
            for n in c["notes"]:
                if not (0 <= n["step"] < c["length"] and 1 <= n["length"] <= 64 and 0 <= n["pitch"] <= 127):
                    raise ValueError("Invalid note")
    buffers = decode_assets(data)
    for m in data["media"]:
        if m["asset"] not in buffers:
            raise ValueError("An audio lane references missing audio")
    return data, buffers


class Player:
    def __init__(self, report):
        self.report = report
        self.worker = None
        self.frame = 0

    def stop(self):
        if self.worker:
            self.cancel.set()
            self.worker.join()
            self.worker = None

    def play(self, renderer):
        self.stop()
        self.renderer = renderer
        self.frame = renderer.frame
        self.cancel = threading.Event()
        self.commands = queue.Queue()
        def stream():
            try:
                with sd.OutputStream(samplerate=RATE, channels=2, dtype="float32", blocksize=BLOCK) as output:
                    while not self.cancel.is_set() and (not renderer.song or renderer.frame < renderer.end):
                        while not self.commands.empty():
                            kind, value = self.commands.get_nowait()
                            if kind == "scene":
                                renderer.launch(value)
                            elif kind == "project":
                                renderer.project = value
                        output.write(renderer.render(BLOCK))
                        self.frame = max(0, renderer.frame-round(output.latency*RATE))
            except Exception as exc:
                self.report.put(("status", str(exc)))
        self.worker = threading.Thread(target=stream, daemon=True)
        self.worker.start()

    def running(self):
        return bool(self.worker and self.worker.is_alive())


class Studio:
    def __init__(self, root):
        self.root = root
        self.session, self.buffers = read_project(ROOT/"forest.omarg.json")
        self.path = None
        self.dirty = False
        self.messages = queue.Queue()
        self.player = Player(self.messages)
        self.track = self.scene = 0
        self.song = True
        self.play_mix = None
        self.generation_busy = False
        self.view = "Studio"
        self.overview = None
        self.status = tk.StringVar(value="Ready")
        self.clock = tk.StringVar(value="001 · 01")
        self.bpm = tk.StringVar(value=str(self.p["bpm"]))
        root.title("OMARG Studio")
        root.geometry("1180x740")
        root.minsize(760, 500)
        root.configure(bg=BG)
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(".", background=BG, foreground=FG, fieldbackground=PANEL, bordercolor=PANEL)
        style.configure("TButton", background="#353b3d", foreground=FG, padding=(7,4), borderwidth=0, relief="flat", font=("Segoe UI", 9))
        style.map("TButton", background=[("active",GREEN)])
        style.configure("Gold.TButton", background=GOLD, foreground=BG)
        style.map("Gold.TButton", background=[("active","#f6dfab")])
        style.configure("Title.TLabel", font=("TkDefaultFont",21,"bold"))
        style.configure("Heading.TLabel", font=("TkDefaultFont",14,"bold"))
        style.configure("TEntry", foreground=FG, fieldbackground=PANEL)
        top=tk.Frame(root,bg="#26202b",height=48)
        top.pack(fill="x")
        brand=tk.Canvas(top,width=42,height=40,bg="#26202b",highlightthickness=0)
        brand.pack(side="left",padx=(11,2))
        for i in range(4):
            points=[]
            for x in range(3,39):
                points.extend((x,20+math.sin(x/6+i*.42)*(5+i)))
            brand.create_line(*points,fill=GOLD if i%2 else COLORS[2],smooth=True)
        label(top,"OMARG",bg="#26202b",font=("Georgia",18,"bold")).pack(side="left")
        label(top,"Studio",fg=GOLD,bg="#26202b",font=("Georgia",15,"italic")).pack(side="left",padx=5)
        for name, action in [("Export WAV",self.export),("Save as",lambda:self.save(True)),("Save",self.save),("Open",self.open)]:
            self.btn(top,name,action).pack(side="right",padx=3,pady=7)
        transport=tk.Frame(root,bg="#1c2522",padx=12,pady=7)
        transport.pack(fill="x")
        self.project_name=label(transport,self.p["title"],bg="#1c2522",font=("Segoe UI",12,"bold"))
        self.project_name.pack(side="left",padx=(0,14))
        for name,action in [("▶  Song",lambda:self.play(True)),("▶  Live",lambda:self.play(False)),("■",self.player.stop)]:
            self.btn(transport,name,action,name=="▶  Song").pack(side="left",padx=2)
        label(transport,"TEMPO",fg=DIM,bg="#1c2522",font=("Segoe UI",8)).pack(side="left",padx=(12,3))
        tempo=ttk.Entry(transport,textvariable=self.bpm,width=4)
        tempo.pack(side="left")
        tempo.bind("<Return>",lambda _:self.set_bpm())
        self.btn(transport,"Pin moment",self.pin).pack(side="right",padx=3)
        tk.Label(transport,textvariable=self.clock,font=("Consolas",15,"bold"),fg=GOLD,bg="#101716",padx=12).pack(side="right",padx=8)
        body=tk.Frame(root,bg=BASE)
        body.pack(fill="both",expand=True,padx=8,pady=(8,0))
        self.nav=tk.Frame(body,bg="#202b25",padx=5,pady=6)
        self.nav.pack(side="left",fill="y",padx=(0,8))
        label(self.nav,"WORKSPACE",fg="#cbbd9a",bg="#202b25",font=("Segoe UI",8,"bold")).pack(anchor="w",padx=7,pady=(3,6))
        self.links={}
        for v in ["Studio","Clip launcher","Piano roll","Arrangement","Mixer","Generate","Listening notes"]:
            link=tk.Button(self.nav,text=v,command=lambda v=v:self.show(v),anchor="w",width=14,relief="flat",bd=0,
                           padx=8,pady=5,highlightthickness=0,font=("Segoe UI",10),activebackground=GREEN,activeforeground=FG)
            link.pack(fill="x",pady=1)
            self.links[v]=link
        self.panel=ttk.Frame(body)
        self.panel.pack(side="left",expand=True,fill="both")
        ttk.Label(root,textvariable=self.status,padding=(10,4),foreground=DIM).pack(fill="x")
        root.protocol("WM_DELETE_WINDOW",self.close)
        for modifier in ["Control","Command"] if root.tk.call("tk","windowingsystem")=="aqua" else ["Control"]:
            root.bind("<"+modifier+"-s>",lambda _:self.save())
            root.bind("<"+modifier+"-o>",lambda _:self.open())
        root.report_callback_exception=lambda typ,exc,tb:messagebox.showerror("OMARG Studio",str(exc),parent=root)
        self.show(self.view)
        root.after(80,self.update)

    @property
    def p(self):
        return self.session["p"]

    def btn(self,parent,text,action,gold=False):
        return ttk.Button(parent,text=text,command=action,style="Gold.TButton" if gold else "TButton")

    def change(self,live=True):
        self.dirty = True
        self.root.title(self.p["title"]+" * · OMARG Studio")
        if live and self.player.running() and self.play_mix is self.p:
            self.player.commands.put(("project",copy.deepcopy({k:v for k,v in self.p.items() if k!="pins"})))

    def confirm(self):
        if not self.dirty:
            return True
        answer=messagebox.askyesnocancel("OMARG Studio","Save your project first?")
        return answer is False or (answer is True and self.save())

    def open(self):
        if self.generation_busy:
            self.status.set("A generated take is pending for this project. Open another project after it arrives.")
            return
        name=filedialog.askopenfilename(filetypes=[("OMARG project","*.json")])
        if not name or not self.confirm():
            return
        data,buffers=read_project(Path(name))
        self.player.stop()
        self.session,self.buffers,self.path=data,buffers,Path(name)
        self.play_mix=None
        self.bpm.set(str(self.p["bpm"]))
        self.dirty=False
        self.root.title(self.p["title"]+" · OMARG Studio")
        self.show(self.view)

    def save(self,choose=False):
        name=self.path if self.path and not choose else filedialog.asksaveasfilename(defaultextension=".json",initialfile="session.omarg.json")
        if not name:
            return False
        atomic_write(Path(name), json.dumps(self.session,ensure_ascii=False).encode())
        self.path=Path(name)
        self.dirty=False
        self.root.title(self.p["title"]+" · OMARG Studio")
        self.status.set("Saved "+str(self.path))
        return True

    def close(self):
        if self.generation_busy and not messagebox.askyesno("Generation in progress","Close the desktop and stop waiting for the take? The worker may continue rendering."):
            return
        if self.confirm():
            self.player.stop()
            self.root.destroy()

    def set_bpm(self):
        value=int(self.bpm.get())
        if not 40<=value<=300:
            raise ValueError("Tempo must be between 40 and 300 BPM")
        if value!=self.p["bpm"]:
            self.player.stop()
            self.p["bpm"]=value
            self.change(False)

    def play(self,song,pin=None):
        self.set_bpm()
        mix=pin["mix"] if pin else self.p
        media=pin.get("media",[]) if pin else self.session["media"]
        h=(pin["history"] if pin else history_for(mix) if song else [dict(tick=0,cells=[self.scene]*4)])
        self.song=song
        self.play_mix=mix
        self.play_media=media
        r=Renderer({"p":copy.deepcopy(mix),"media":copy.deepcopy(media)},self.buffers,copy.deepcopy(h),song)
        if pin:
            r.seek(round(max(0,pin["tick"]-mix["bar"]/2)*r.step))
        self.player.play(r)
        self.status.set("Song playback" if song else "Live playback")

    def show(self,v):
        self.view=v
        self.overview=None
        self.project_name.configure(text=self.p["title"])
        for key,link in self.links.items():
            link.configure(bg="#53425b" if key==v else "#202b25",fg=GOLD if key==v else FG)
        for child in self.panel.winfo_children():
            child.destroy()
        if v=="Studio":
            self.overview=Overview(self)
            return
        ttk.Label(self.panel,text=v,style="Heading.TLabel").pack(anchor="w",pady=(4,12))
        {"Clip launcher":self.clips,"Piano roll":self.roll,"Arrangement":self.arrangement,
         "Mixer":self.mixer,"Generate":self.generate,"Listening notes":self.notes}[v]()

    def clips(self):
        grid=ttk.Frame(self.panel)
        grid.pack(fill="x")
        for i,t in enumerate(self.p["tracks"]):
            grid.columnconfigure(i+1,weight=1)
            ttk.Label(grid,text=t["name"],foreground=COLORS[i]).grid(row=0,column=i+1,pady=6)
        for j,scene in enumerate(self.p["scenes"]):
            self.btn(grid,"▶ "+scene,lambda j=j:self.launch(j)).grid(row=j+1,column=0,sticky="nsew",padx=2,pady=3)
            for i,t in enumerate(self.p["tracks"]):
                c=t["clips"][j]
                b=tk.Button(grid,text=f'{scene}\n{len(c["notes"])} notes · {c["length"]}/16',
                    bg=PURPLE if i%2==0 else GREEN,fg=FG,relief="flat",padx=5,pady=12,
                    highlightcolor=GOLD,command=lambda i=i,j=j:self.select(i,j))
                b.grid(row=j+1,column=i+1,sticky="nsew",padx=2,pady=3)
        ttk.Label(self.panel,text="Launch a scene on its next bar. Select a clip to edit its notes.",foreground=DIM).pack(anchor="w",pady=12)

    def launch(self,j):
        self.scene=j
        if self.player.running() and not self.song and self.play_mix is self.p:
            self.player.commands.put(("scene",j))
            self.status.set("Queued "+self.p["scenes"][j]+" for the next bar")
        else:
            self.play(False)

    def select(self,i,j):
        self.track,self.scene=i,j
        self.low=None
        self.show("Piano roll")

    def roll(self):
        t=self.p["tracks"][self.track]
        c=t["clips"][self.scene]
        row=ttk.Frame(self.panel)
        row.pack(fill="x")
        for values,index,setter in [([v["name"] for v in self.p["tracks"]],self.track,lambda n:self.select(n,self.scene)),
                                    (self.p["scenes"],self.scene,lambda n:self.select(self.track,n))]:
            w=ttk.Combobox(row,state="readonly",values=values,width=16)
            w.current(index)
            w.pack(side="left",padx=4)
            w.bind("<<ComboboxSelected>>",lambda ev,fn=setter:fn(ev.widget.current()))
        def cycle():
            n=simpledialog.askinteger("Cycle length","Sixteenths per cycle",minvalue=1,maxvalue=64,initialvalue=c["length"])
            if n is None:
                return
            if any(x["step"]>=n for x in c["notes"]) and not messagebox.askyesno("Shorten clip","Remove notes beyond the new end?"):
                return
            c["length"]=n
            c["notes"]=[x for x in c["notes"] if x["step"]<n]
            self.change()
            self.roll_redraw()
        self.btn(row,"Cycle length",cycle).pack(side="right")
        low=getattr(self,"low",None)
        if low is None:
            low=min((n["pitch"] for n in c["notes"]),default=48)//12*12
        def shift(delta):
            self.low=max(0,min(108,low+delta))
            self.roll_redraw()
        if self.track:
            self.btn(row,"− Oct",lambda:shift(-12)).pack(side="right")
            self.btn(row,"+ Oct",lambda:shift(12)).pack(side="right")
        pitches=[42,38,36] if self.track==0 else list(range(low+19,low-1,-1))
        canvas=tk.Canvas(self.panel,bg=BG,highlightthickness=0)
        scroll=ttk.Scrollbar(self.panel,orient="horizontal",command=canvas.xview)
        canvas.configure(xscrollcommand=scroll.set)
        scroll.pack(side="bottom",fill="x")
        canvas.pack(fill="both",expand=True,pady=10)
        width,height,left=34,21,44
        canvas.configure(scrollregion=(0,0,left+c["length"]*width,len(pitches)*height))
        for rownum,pitch in enumerate(pitches):
            y=rownum*height
            label={36:"Kick",38:"Snare",42:"Hat"}.get(pitch) if self.track==0 else None
            label=label or (["C","C#","D","Eb","E","F","F#","G","Ab","A","Bb","B"][pitch%12]+str(pitch//12-1))
            canvas.create_text(20,y+10,text=label,fill=DIM)
            for step in range(c["length"]):
                x=left+step*width
                canvas.create_rectangle(x,y,x+width-1,y+height-1,fill=PANEL if step%4 else "#314638",outline=BG)
        for n in c["notes"]:
            if n["pitch"] in pitches:
                x=left+n["step"]*width
                y=pitches.index(n["pitch"])*height
                canvas.create_rectangle(x+2,y+3,min(left+c["length"]*width,x+n["length"]*width)-2,y+height-3,fill=COLORS[self.track],outline="")
        def toggle(e):
            step=int((canvas.canvasx(e.x)-left)//width)
            rownum=int(canvas.canvasy(e.y)//height)
            if not (0<=step<c["length"] and 0<=rownum<len(pitches)):
                return
            note=next((n for n in c["notes"] if n["pitch"]==pitches[rownum] and n["step"]==step),None)
            if note:
                c["notes"].remove(note)
            else:
                c["notes"].append(dict(step=step,pitch=pitches[rownum],length=1,velocity=.8))
            self.change()
            self.roll_redraw()
        canvas.bind("<Button-1>",toggle)

    def roll_redraw(self):
        self.show("Piano roll")

    def arrangement(self):
        row=ttk.Frame(self.panel)
        row.pack(fill="x")
        bars=tk.Listbox(self.panel,bg=PANEL,fg=FG,selectbackground=PURPLE,height=6,exportselection=False)
        bars.pack(fill="x",pady=8)
        for i,s in enumerate(self.p["song"]):
            bars.insert("end",f'{i+1:03}     {self.p["scenes"][s]}')
        def edit(action):
            idx=bars.curselection()
            i=idx[0] if idx else len(self.p["song"])-1
            song=self.p["song"]
            if action=="remove" and len(song)>1:
                song.pop(i)
            elif action=="add" and len(song)<128:
                song.insert(i+1,self.scene)
            elif action=="replace":
                song[i]=self.scene
            else:
                return
            self.player.stop()
            self.change(False)
            self.show(self.view)
        scene=ttk.Combobox(row,values=self.p["scenes"],state="readonly",width=12)
        scene.current(self.scene)
        scene.pack(side="left")
        scene.bind("<<ComboboxSelected>>",lambda _:setattr(self,"scene",scene.current()))
        for label,action in [("Insert bar","add"),("Replace bar","replace"),("Remove bar","remove")]:
            self.btn(row,label,lambda a=action:edit(a)).pack(side="left",padx=3)
        self.btn(self.panel,"Import recording or stem",self.import_audio).pack(anchor="w",pady=6)
        lanes=tk.Listbox(self.panel,bg=PANEL,fg=FG,selectbackground=PURPLE,height=5,exportselection=False)
        lanes.pack(fill="x")
        for m in self.session["media"]:
            lanes.insert("end",f'{m["name"]}     {m["duration"]:.2f} s     step {m["at"]+1}     '+("Muted" if m["mute"] else "Playing"))
        def lane_action(action):
            if not lanes.curselection():
                return
            m=self.session["media"][lanes.curselection()[0]]
            if action=="mute":
                m["mute"]=not m["mute"]
            else:
                value=simpledialog.askinteger("Audio placement","Start on sixteenth (1 is the beginning)",minvalue=1,initialvalue=m["at"]+1)
                if value is None:
                    return
                m["at"]=value-1
            self.player.stop()
            self.change(False)
            self.show(self.view)
        row=ttk.Frame(self.panel)
        row.pack(anchor="w")
        for label,action in [("Mute / unmute","mute"),("Move audio","move")]:
            self.btn(row,label,lambda a=action:lane_action(a)).pack(side="left",padx=3)

    def add_audio(self,raw,name,meta=None):
        key=uuid.uuid4().hex
        mime={"WAV":"audio/wav","FLAC":"audio/flac","OGG":"audio/ogg","MP3":"audio/mpeg","AIFF":"audio/aiff"}.get(sf.info(io.BytesIO(raw)).format,"application/octet-stream")
        url="data:"+mime+";base64,"+base64.b64encode(raw).decode("ascii")
        buffers=decode_assets({"assets":{key:url}})
        self.player.stop()
        self.buffers.update(buffers)
        self.session["assets"][key]=url
        self.session["media"].append(dict(asset=key,name=name,at=0,trim=0,duration=len(buffers[key])/RATE,gain=.8,
            mute=bool(meta and any(m.get("meta") and not m["mute"] for m in self.session["media"])),meta=meta))
        self.change(False)
        self.show("Arrangement")

    def import_audio(self):
        name=filedialog.askopenfilename(title="Import audio",filetypes=[("Audio files","*.wav *.flac *.ogg *.aiff *.mp3"),("All files","*")])
        if name:
            self.add_audio(Path(name).read_bytes(),Path(name).name)

    def mixer(self):
        desk=tk.Frame(self.panel,bg=BASE)
        desk.pack(fill="both",expand=True)
        for i,t in enumerate(self.p["tracks"]):
            desk.columnconfigure(i,weight=1,uniform="strip")
            strip=tk.Frame(desk,bg=SURFACE,padx=7,pady=8)
            strip.grid(row=0,column=i,sticky="nsew",padx=3)
            tk.Frame(strip,bg=INK[i],height=3).pack(fill="x")
            label(strip,t["name"],font=("Segoe UI",11,"bold")).pack(pady=8)
            for key,low,high,orient in [("pan",-1,1,"horizontal"),("gain",1,0,"vertical")]:
                label(strip,"Pan" if key=="pan" else "Gain",fg=DIM).pack()
                var=tk.DoubleVar(value=t[key])
                def change(v,k=key,track=t):
                    track[k]=float(v)
                    self.change()
                f=tk.Scale(strip,variable=var,from_=low,to=high,resolution=.01,orient=orient,
                           length=78 if key=="pan" else 160,command=change,fg=FG,bg=SURFACE,
                           troughcolor="#111815",highlightthickness=0,bd=0,activebackground=INK[i])
                f.var=var
                f.pack()
            row=tk.Frame(strip,bg=SURFACE)
            row.pack(pady=7)
            for key in ["mute","solo"]:
                def switch(k=key,track=t):
                    track[k]=not track[k]
                    self.change()
                    self.show("Mixer")
                tk.Button(row,text=key.title(),bg=GOLD if t[key] else PANEL,fg=BG if t[key] else FG,
                          command=switch,relief="flat",bd=0,padx=5,pady=3).pack(side="left",padx=1)

    def pin(self):
        running=self.player.running()
        mix=self.play_mix if running else self.p
        history=copy.deepcopy(self.player.renderer.history) if running else history_for(self.p)
        tick=self.player.frame/(RATE*15/mix["bpm"]) if running else 0
        snapshot=copy.deepcopy({k:v for k,v in mix.items() if k!="pins"})
        media=copy.deepcopy(self.play_media if running else self.session["media"])
        text=simpledialog.askstring("Listening note",f'At {tick*15/mix["bpm"]:.2f} s — what did you hear?')
        if text and text.strip():
            self.p["pins"].append(dict(text=text.strip(),tick=tick,mix=snapshot,history=history,media=media,song=self.song if running else True))
            self.change(False)
            self.show("Listening notes")

    def notes(self):
        notes=tk.Listbox(self.panel,bg=PANEL,fg=FG,selectbackground=PURPLE)
        notes.pack(fill="both",expand=True)
        for n in self.p["pins"]:
            notes.insert("end",f'{n["tick"]*15/n["mix"]["bpm"]:.2f} s    {n["text"]}')
        def listen():
            if notes.curselection():
                pin=self.p["pins"][notes.curselection()[0]]
                self.play(pin.get("song",True),pin)
        self.btn(self.panel,"Hear pinned mix",listen).pack(anchor="w",pady=6)

    def generate(self):
        draft=self.session.setdefault("draft",{})
        fields={}
        for name,label in [("model","Worker model"),("prompt","Style and musical direction"),("lyrics","Lyrics")]:
            ttk.Label(self.panel,text=label).pack(anchor="w")
            box=tk.Text(self.panel,height=1 if name=="model" else 3,bg=PANEL,fg=FG,insertbackground=GOLD,wrap="word",undo=True)
            box.insert("1.0",draft.get(name,""))
            box.edit_modified(False)
            box.pack(fill="x",pady=(0,6))
            def changed(_,box=box,key=name):
                if box.edit_modified():
                    draft[key]=box.get("1.0","end-1c")
                    box.edit_modified(False)
                    self.change(False)
            box.bind("<<Modified>>",changed)
            fields[name]=box
        row=ttk.Frame(self.panel)
        row.pack(fill="x")
        ttk.Label(row,text="Seconds").pack(side="left")
        duration=ttk.Entry(row,width=6)
        duration.insert(0,str(draft.get("duration",30)))
        duration.pack(side="left",padx=4)
        def submit():
            if self.generation_busy:
                self.status.set("A generation job is already running")
                return
            params={key:box.get("1.0","end-1c").strip() for key,box in fields.items()}
            seconds=int(duration.get())
            if not params["model"] or not params["prompt"] or not 5<=seconds<=360:
                raise ValueError("Enter a model, musical direction, and a length from 5 to 360 seconds")
            base=os.environ.get("OMARG_MUSIC_URL","").rstrip("/")
            if urllib.parse.urlsplit(base).scheme not in ("http","https"):
                raise ValueError("Set OMARG_MUSIC_URL to your music worker before opening Studio")
            draft.update(params,duration=seconds)
            params.update(duration_seconds=seconds,**{"async":True})
            self.change(False)
            self.generation_busy=True
            self.status.set("Submitting to music worker")
            original=self.session
            self.background(lambda:worker_take(base,params,self.messages,original))
        self.btn(row,"Generate take",submit,True).pack(side="left")
        ttk.Label(self.panel,text="Worker: "+(os.environ.get("OMARG_MUSIC_URL") or "unconfigured"),foreground=DIM).pack(anchor="w",pady=8)

    def background(self,fn):
        def task():
            try:
                fn()
            except Exception as e:
                self.messages.put(("status",str(e)))
        threading.Thread(target=task,daemon=True).start()

    def export(self):
        name=filedialog.asksaveasfilename(defaultextension=".wav",filetypes=[("Stereo WAV","*.wav")])
        if not name:
            return
        renderer=Renderer({"p":copy.deepcopy(self.p),"media":copy.deepcopy(self.session["media"])},self.buffers.copy())
        def bounce():
            with tempfile.NamedTemporaryFile(dir=Path(name).parent,delete=False) as temp:
                temp_path=Path(temp.name)
            try:
                with sf.SoundFile(temp_path,mode="w",samplerate=RATE,channels=2,format="WAV",subtype="PCM_24") as file:
                    while renderer.frame<renderer.end:
                        file.write(renderer.render(min(4096,renderer.end-renderer.frame)))
                os.replace(temp_path,name)
            finally:
                temp_path.unlink(missing_ok=True)
            self.messages.put(("status","Exported "+name))
        self.background(bounce)
        self.status.set("Rendering stereo WAV")

    def update(self):
        try:
            while not self.messages.empty():
                kind,value=self.messages.get_nowait()
                if kind=="status":
                    self.status.set(value)
                elif kind=="finished":
                    self.generation_busy=False
                elif kind=="take":
                    original,raw,params=value
                    if original is self.session:
                        self.add_audio(raw,"Generated take "+str(len(self.session["media"])+1),params)
                        self.status.set("Generated take added to arrangement")
        finally:
            if self.player.running():
                r=self.player.renderer
                tick=int(self.player.frame/r.step)
                self.clock.set(f'{tick//r.project["bar"]+1:03} · {tick%r.project["bar"]+1:02}')
            if self.overview:
                self.overview.cursor()
            self.root.after(80,self.update)


def worker_take(base,params,messages,original):
    key=os.environ.get("OMARG_MUSIC_KEY")
    class Direct(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args):
            return None
    opener=urllib.request.build_opener(Direct)
    def request(route,payload=None):
        headers={"Content-Type":"application/json"}
        if key:
            headers["Authorization"]="Bearer "+key
        req=urllib.request.Request(base+route,headers=headers,data=json.dumps(payload).encode() if payload else None)
        with opener.open(req,timeout=90) as reply:
            return reply.read()
    try:
        job=json.loads(request("/v1/audio/music-generations",params))
        job_id=urllib.parse.quote(str(job["id"]),safe="")
        route="/v1/jobs/"+job_id
        while True:
            state=json.loads(request(route))
            if state["state"]=="done":
                messages.put(("take",(original,request(route+"/audio"),params)))
                return
            if state["state"]=="error":
                raise RuntimeError(state.get("error") or "Worker generation failed")
            messages.put(("status",str(state.get("said") or state["state"])))
            time.sleep(2)
    finally:
        messages.put(("finished",None))


if __name__=="__main__":
    root=tk.Tk()
    ui = Studio(root)
    if len(sys.argv)==3 and sys.argv[1]=="--smoke-test":
        ui.show("Piano roll")
        root.update()
        r = Renderer(ui.session, ui.buffers)
        if not r.render(4096).any():
            raise RuntimeError("Silent demo")
        Path(sys.argv[2]).write_text("ready")
        root.destroy()
    else:
        root.mainloop()
