"use strict";
const M=StudioModel, A=DeskAudio, $=id=>document.getElementById(id);
const views=["Live loops","Channel rack","Piano roll","Arrangement","Mixer","Generate","Listening"];
let p=M.demo(), assets={}, media=[], jobs=[], draft={prompt:"",lyrics:"",model:"",duration:30,seed:""};
let ctx,run,request=0,view=views[0],track=0,scene=0,octave=3,velocity=.8,length=2,block=0,queued=Array(4).fill(0),pendingPin,db;
const buffers=new Map(), polling=new Set();
function status(s){$("status").textContent=s;}
function node(tag,parent,text,cls){const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;parent.append(e);return e;}
function button(parent,text,fn,cls){const b=node("button",parent,text,cls);b.onclick=async()=>{try{await fn();}catch(e){status(e.message);}};return b;}
function field(parent,label,value,onchange,opts={}){
  const wrap=node("label",parent,label,"field"), e=node(opts.rows?"textarea":"input",wrap);
  if(!opts.rows)e.type=opts.type||"text";
  for(const k of ["min","max","step"])if(opts[k]!==undefined)e[k]=opts[k];
  e.value=value;e.onchange=()=>{if(!e.checkValidity()){e.reportValidity();return;}onchange(["number","range"].includes(e.type)?Number(e.value):e.value);};return e;
}
function pick(parent,label,items,index,change){const e=node("select",parent);e.setAttribute("aria-label",label);items.forEach(s=>node("option",e,s));e.selectedIndex=index;e.onchange=()=>change(e.selectedIndex);return e;}
function state(){return {p,assets,media,jobs,draft};}
function save(){if(!db)return;try{const tx=db.transaction("s","readwrite");tx.objectStore("s").put(state(),"desk");tx.onerror=()=>status("Local save failed. Use Save project.");}catch{status("Local save unavailable. Use Save project.");}}
function validMedia(m,bank){return m&&typeof m.name==="string"&&Object.hasOwn(bank,m.asset)&&Number.isFinite(m.at)&&m.at>=0&&Number.isFinite(m.trim)&&m.trim>=0&&Number.isFinite(m.duration)&&m.duration>0&&Number.isFinite(m.gain)&&m.gain>=0&&m.gain<=1;}
function restore(s){
 if(!s||!M.valid(s.p)||!s.assets||typeof s.assets!=="object"||!Object.values(s.assets).every(x=>typeof x==="string"&&x.startsWith("data:"))||!Array.isArray(s.media)||!s.media.every(m=>validMedia(m,s.assets))||!s.p.pins.every(n=>(n.media||[]).every(m=>validMedia(m,s.assets))))throw Error("Invalid workstation project");
 stop();p=s.p;assets=s.assets;media=s.media;jobs=Array.isArray(s.jobs)?s.jobs.filter(j=>j&&/^[\w-]+$/.test(j.id)):[];draft={prompt:"",lyrics:"",model:"",duration:30,seed:"",...s.draft};buffers.clear();queued=Array(4).fill(0);block=0;pendingPin=null;$("annotate").hidden=true;draw();
}
function fileBlob(blob,name){const url=URL.createObjectURL(blob),a=document.createElement("a");a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),3000);}
function context(){return ctx||=new AudioContext();}
function dataURL(blob){return new Promise((resolve,reject)=>{const r=new FileReader();r.onload=()=>resolve(r.result);r.onerror=()=>reject(Error("Audio read failed"));r.readAsDataURL(blob);});}
async function decoded(id){if(!buffers.has(id)){const raw=await (await fetch(assets[id])).arrayBuffer();buffers.set(id,await context().decodeAudioData(raw));}return buffers.get(id);}
async function addAudio(blob,name,meta){
 const buffer=await context().decodeAudioData(await blob.arrayBuffer());
 const id=crypto.randomUUID?.()||Date.now()+"-"+Math.random();
 assets[id]=await dataURL(blob);buffers.set(id,buffer);
 media.push({asset:id,name,at:0,trim:0,duration:buffer.duration,gain:.8,mute:!!meta && media.some(m=>m.meta&&!m.mute),meta});save();draw();
}
function mixerSnapshot(){const {pins,...mix}=p;return M.clone(mix);}
function stop(){request++;if(run){clearInterval(run.timer);run.bus.disconnect();run=null;}}
function tick(){return run?Math.max(run.from,(ctx.currentTime-run.origin)/run.step):0;}
async function start(mix=p,history=null,from=0,lanes=media,song=$("mode").value==="Song"){
 stop();const token=request;const c=context();await c.resume();
 await Promise.all(lanes.map(m=>decoded(m.asset)));if(token!==request)return;
 const step=15/mix.bpm,start=c.currentTime+.06,bus=c.createGain();bus.gain.value=.84;bus.connect(c.destination);
 const h=history?M.clone(history):song?M.songHistory(mix):[{tick:0,cells:[...queued]}];
 const beats=mix.song.length*mix.bar;
 const dur=Math.max(beats*step,...lanes.filter(m=>!m.mute).map(m=>m.at*step+m.duration));
 const r={mix,history:h,lanes,step,bus,song,beats,from,origin:start-from*step,next:Math.ceil(from),end:song?dur:Infinity};run=r;
 for(const m of lanes)A.audioLane(c,bus,m,buffers.get(m.asset),start,from*step,step);
 function schedule(){
  if(run!==r)return;
  const now=c.currentTime;
  if(now>=r.origin+r.end+.3){stop();return;}
  r.next=Math.max(r.next,Math.ceil((now-r.origin)/step-1e-8));
  while(r.origin+r.next*step<now+.12){
   if(!song||r.next<beats)for(const e of M.events(mix,h,r.next))A.note(c,bus,mix.tracks[e.track],e,r.origin+r.next*step,step);
   r.next++;
  }
 }
 schedule();r.timer=setInterval(schedule,25);
}
function launch(cells){
 if(run&&(run.song||run.mix!==p)){status("Choose Live and press Play to launch clips.");return;}
 queued=cells;
 if(run){const boundary=Math.ceil(Math.max(run.next,1)/p.bar)*p.bar;
 const h=run.history;if(h.at(-1).tick===boundary)h.pop();h.push({tick:boundary,cells:[...cells]});status("Launch queued for bar "+(1+boundary/p.bar));}
 else status("Ready. Press Play to hear the selected clips.");
 draw();
}
function top(title){const panel=$("panel");panel.replaceChildren();node("h2",panel,title);return panel;}
function clipControls(panel){
 const row=node("div",panel,undefined,"toolbar");
 pick(row,"Track",p.tracks.map(t=>t.name),track,i=>{track=i;octave=[2,2,3,4][i];draw();});
 pick(row,"Scene",p.scenes,scene,i=>{scene=i;draw();});
 const c=p.tracks[track].clips[scene];
 field(row,"Cycle · sixteenths",c.length,v=>{if(!Number.isInteger(v)||v<1||v>64)return;c.length=v;c.notes=c.notes.filter(n=>n.step<v);save();draw();},{type:"number",min:1,max:64});
 return c;
}
function loops(panel){
 const grid=node("div",node("div",panel,undefined,"scroll"),undefined,"grid");
 node("small",grid,"SCENE");p.tracks.forEach(t=>node("strong",grid,t.name));
 p.scenes.forEach((s,j)=>{
 button(grid,"▶ "+s,()=>launch(Array(4).fill(j)));
 p.tracks.forEach((t,i)=>{const c=t.clips[j];const b=button(grid,"",()=>{const cells=[...queued];cells[i]=cells[i]===j?-1:j;launch(cells);},"clip"+(queued[i]===j?" sounding":""));b.style.setProperty("--ink",M.colors[i]);node("b",b,c.notes.length?"▥ "+s:"Empty");node("small",b,c.length+"/16 · "+c.notes.length+" notes");});});
 const bar=node("div",panel,undefined,"toolbar");button(bar,"Edit clips in piano roll",()=>go("Piano roll"));
}
function editCell(c,s,pitch){
 const i=c.notes.findIndex(n=>n.step===s&&n.pitch===pitch);
 if(i<0)c.notes.push({step:s,pitch,length,velocity});else c.notes.splice(i,1);save();draw();
}
function rack(panel){
 const row=node("div",panel,undefined,"toolbar");pick(row,"Scene",p.scenes,scene,i=>{scene=i;draw();});
 p.tracks.forEach((t,i)=>{
 const c=t.clips[scene],pitch=[36,38,53,69][i],lane=node("div",panel,undefined,"lane");
 button(lane,t.name+" ↗",()=>{track=i;octave=Math.max(0,Math.floor((c.notes[0]?.pitch||pitch)/12)-1);go("Piano roll");});const steps=node("div",lane,undefined,"rack");
 for(let s=0;s<c.length;s++){const ns=c.notes.filter(n=>n.step===s);button(steps,String(s+1),()=>{if(ns.length)c.notes=c.notes.filter(n=>n.step!==s);else c.notes.push({step:s,pitch,length:1,velocity});save();draw();},ns.length?"lit":"");}
 });
}
let selectedNote=null, editNotes=false;
function piano(panel){
 const c=clipControls(panel),tools=node("div",panel,undefined,"toolbar");
 field(tools,"Octave",octave,v=>{octave=v;draw();},{type:"number",min:-1,max:8});
 field(tools,"New note length",length,v=>length=v,{type:"number",min:1,max:64});
 field(tools,"New velocity",velocity,v=>velocity=v,{type:"range",min:.05,max:1,step:.05});
 button(tools,editNotes?"Inspecting notes":"Drawing notes",()=>{editNotes=!editNotes;selectedNote=null;draw();});
 if(editNotes && c.notes.includes(selectedNote)){
  const n=selectedNote,edit=node("div",panel,undefined,"toolbar");
  field(edit,"Position · step",n.step+1,v=>{if(c.notes.some(x=>x!==n&&x.pitch===n.pitch&&x.step===v-1)){draw();return;}n.step=v-1;save();draw();},{type:"number",min:1,max:c.length});
  field(edit,"Note length",n.length,v=>{n.length=v;save();draw();},{type:"number",min:1,max:64});
  field(edit,"Velocity",n.velocity,v=>{n.velocity=v;save();},{type:"range",min:.05,max:1,step:.05});
  button(edit,"Delete note",()=>{c.notes.splice(c.notes.indexOf(n),1);selectedNote=null;save();draw();});
 }
 const grid=node("div",node("div",panel,undefined,"scroll"),undefined,"piano");grid.style.gridTemplateColumns="45px repeat("+c.length+",31px)";
 const rows=track===0?[42,38,36]:Array.from({length:12},(_,i)=>12*(octave+1)+11-i);
 rows.forEach(k=>{const label=track===0?({42:"Hat",38:"Snare",36:"Kick"}[k]):["C","C♯","D","E♭","E","F","F♯","G","A♭","A","B♭","B"][k%12]+octave;
 node("span",grid,label,"key");for(let s=0;s<c.length;s++){const n=c.notes.find(n=>n.step===s&&n.pitch===k);
 const tail=c.notes.some(n=>n.pitch===k&&n.step<s&&n.step+n.length>s);
 const b=button(grid,n?"●":tail?"─":"",()=>{if(editNotes){selectedNote=n||c.notes.find(x=>x.pitch===k&&x.step<s&&x.step+x.length>s);draw();}else editCell(c,s,k);},n&&n===selectedNote?"active":n||tail?"note":"");b.setAttribute("aria-label",label+" step "+(s+1));b.setAttribute("aria-pressed",String(!!n));}});
}
function arrange(panel){
 const row=node("div",panel,undefined,"toolbar");button(row,"▶ Play arrangement",()=>{$("mode").value="Song";return start();});
 button(row,"Import audio",()=>$("audioFile").click());
 const timeline=node("div",panel,undefined,"song");
 p.song.forEach((s,i)=>button(timeline,(i+1)+" · "+p.scenes[s],()=>{block=i;draw();},i===block?"active":""));
 const edit=node("div",panel,undefined,"toolbar");
 pick(edit,"Scene at selected bar",p.scenes,p.song[block],s=>{stop();p.song[block]=s;save();draw();});
 button(edit,"Duplicate bar",()=>{if(p.song.length>=128)return;stop();p.song.splice(block,0,p.song[block]);block++;save();draw();});
 button(edit,"Remove bar",()=>{if(p.song.length===1)return;stop();p.song.splice(block,1);block=Math.min(block,p.song.length-1);save();draw();});
 node("h3",panel,"Audio lanes");
 if(!media.length)node("p",panel,"Import a recording or bring a generated take here.","sub");
 media.forEach((m,i)=>{
 const card=node("div",panel,undefined,"card"),row=node("div",card,undefined,"row");node("strong",row,m.name);
 button(row,m.mute?"Unmute":"Mute",()=>{stop();m.mute=!m.mute;save();draw();});
 button(row,"Audition",async()=>{const mix=mixerSnapshot();mix.tracks.forEach(t=>t.mute=true);await start(mix,[{tick:0,cells:[-1,-1,-1,-1]}],0,[{...m,mute:false,at:0}],true);status("Auditioning "+m.name);});
 const controls=node("div",card,undefined,"cols");
 for(const [key,label,min,max] of [["at","Start · sixteenth",0,100000],["trim","Source in · sec",0,36000],["duration","Length · sec",.01,36000],["gain","Level",0,1]])field(controls,label,m[key],v=>{stop();m[key]=v;save();},{type:"number",min,max,step:key==="at"?1:.01});
 if(m.meta){const info=node("details",card);node("summary",info,"Generation settings");node("p",info,JSON.stringify(m.meta));}
 });
}
function mixer(panel){const grid=node("div",panel,undefined,"mixer");
 p.tracks.forEach((t,i)=>{const strip=node("div",grid,undefined,"card strip");strip.style.setProperty("--ink",M.colors[i]);node("h3",strip,t.name);
 field(strip,"Level",t.gain,v=>{t.gain=v;save();},{type:"range",min:0,max:1,step:.01});field(strip,"Pan",t.pan,v=>{t.pan=v;save();},{type:"range",min:-1,max:1,step:.01});
 for(const k of ["mute","solo"])button(strip,k,()=>{t[k]=!t[k];save();draw();},t[k]?"active":"");});}
async function worker(path,options){if(location.protocol==="file:")throw Error("Start node serve.cjs with OMARG_MUSIC_URL set, then open http://localhost:8787.");
 const r=await fetch("/worker"+path,options);if(!r.ok){const e=await r.json().catch(()=>({}));throw Error(e.error||"Worker returned "+r.status);}return r;}
async function poll(j){
 if(polling.has(j))return;polling.add(j);
 try{while(jobs.includes(j)){
 const state=await (await worker("/v1/jobs/"+encodeURIComponent(j.id))).json();
 if(!jobs.includes(j))return;
 if(state.state==="error")throw Error(state.error||"Generation failed");
 if(state.state==="done"){
 const blob=await (await worker("/v1/jobs/"+encodeURIComponent(j.id)+"/audio")).blob();
 if(!jobs.includes(j))return;
 await addAudio(blob,j.name,j.params);j.state="imported";save();if(view==="Generate")draw();status("Take added to Arrangement.");return;}
 j.state=state.state||"working";j.detail=state.said||"";if(view==="Generate")renderJobs();
 await new Promise(r=>setTimeout(r,1800));
 }}catch(e){j.state="paused";j.detail=e.message;save();if(view==="Generate")renderJobs();}finally{polling.delete(j);}
}
function renderJobs(){const list=$("jobs");if(!list)return;list.replaceChildren();for(const j of jobs){const row=node("div",list,undefined,"card");node("strong",row,j.name+" · "+j.state);if(j.detail)node("p",row,j.detail);if(j.state!=="imported"&&!polling.has(j))button(row,"Check job",()=>poll(j));if(j.state==="paused")button(row,"Retry status",()=>poll(j));}}
let compareA=0, compareB=1,compareSeconds=0;
function compareTakes(panel) {
 if(media.length<2)return;
 const card=node("div",panel,undefined,"card");node("h3",card,"Compare takes");
 const row=node("div",card,undefined,"toolbar");
 const names=media.map(m=>m.name);compareA=Math.min(compareA,media.length-1);compareB=Math.min(compareB,media.length-1);
 pick(row,"Take A",names,compareA,i=>compareA=i);pick(row,"Take B",names,compareB,i=>compareB=i);
 field(row,"Cue · seconds",compareSeconds,v=>compareSeconds=v,{type:"number",min:0,max:36000,step:.01});
 async function hear(i){
  const m={...media[i],at:0,mute:false};if(compareSeconds>=m.duration)throw Error("Cue is beyond this take.");
  const mix=mixerSnapshot();mix.tracks.forEach(t=>t.mute=true);
  await start(mix,[{tick:0,cells:[-1,-1,-1,-1]}],compareSeconds*mix.bpm/15,[m],true);
  status("Auditioning "+m.name+" from "+compareSeconds+" s");
 }
 button(row,"Hear A",()=>hear(compareA));button(row,"Hear B",()=>hear(compareB));
}
function generate(panel){
 const form=node("div",panel,undefined,"cols"),direction=node("div",form),params=node("div",form);
 for(const [k,label,opts] of [["prompt","Style & musical direction",{rows:true}],["lyrics","Lyrics",{rows:true}],["model","Worker model",{}],["duration","Duration · seconds",{type:"number",min:5,max:360}],["seed","Seed · optional",{}]]){
 const input=field(k==="lyrics"||k==="prompt"?direction:params,label,draft[k],v=>{draft[k]=v;save();},opts);
 input.oninput=()=>{draft[k]=k==="duration"?Number(input.value):input.value;};
 }
 const row=node("div",panel,undefined,"toolbar");const submit=button(row,"Generate take",async()=>{
 if(!draft.prompt.trim()||!draft.model.trim())throw Error("Enter musical direction and a worker model.");
 if(!Number.isInteger(draft.duration)||draft.duration<5||draft.duration>360)throw Error("Choose 5–360 seconds.");
 const params={model:draft.model,prompt:draft.prompt,lyrics:draft.lyrics,duration_seconds:draft.duration,async:true};
 if(String(draft.seed).trim()){params.seed=Number(draft.seed);if(!Number.isSafeInteger(params.seed))throw Error("Seed must be an integer.");}
 submit.disabled=true;try{const data=await(await worker("/v1/audio/music-generations",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(params)})).json();
 if(typeof data.id!=="string"||!/^[-\w]+$/.test(data.id))throw Error("Worker did not return a job ID.");
 const j={id:data.id,state:"queued",name:"Take "+(jobs.length+1),params};jobs.push(j);save();renderJobs();void poll(j);}
 finally{submit.disabled=false;}
 },"gold");
 button(row,"Import external take",()=>$("audioFile").click());button(row,"List worker models",async()=>{const data=await(await worker("/v1/models")).json();status((data.data||[]).map(x=>x.id).join(" · ")||"No models reported.");});
 node("p",panel,"Generation uses the music worker configured on the Studio host. Finished takes appear as editable audio lanes.","sub");
 const list=node("div",panel);list.id="jobs";renderJobs();compareTakes(panel);
}
function listening(panel){
 if(!p.pins.length)node("p",panel,"Press Pin comment during playback to save the moment and the mix you heard.","sub");
 for(const n of p.pins){const card=node("div",panel,undefined,"card");node("strong",card,(n.tick*15/n.mix.bpm).toFixed(2)+" s");node("p",card,n.text);
 const cue=Math.max(0,n.tick-n.mix.bar/2);
 button(card,"Hear pinned mix",()=>start(n.mix,n.history,cue,n.media||[],!!n.song));
 button(card,"Hear current mix",()=>start(p,n.song?M.songHistory(p):n.history,cue,media,!!n.song));}
}
const render=[loops,rack,piano,arrange,mixer,generate,listening];
function go(v){view=v;draw();}
function draw(){
 $("title").textContent=p.title;$("bpm").value=p.bpm;$("bar").value=p.bar;$("nav").replaceChildren();
 views.forEach(v=>button($("nav"),v,()=>go(v),v===view?"active":""));
 render[views.indexOf(view)](top(view));
}
$("title").onblur=()=>{p.title=$("title").textContent.trim()||"Untitled";save();};
for(const id of ["bpm","bar"])$(id).onchange=()=>{if(!$(id).checkValidity()||!$(id).value){draw();return;}stop();p[id]=Number($(id).value);save();draw();};
$("play").onclick=()=>start().catch(e=>status(e.message));$("stop").onclick=stop;$("mode").onchange=stop;
$("pin").onclick=()=>{const mix=run?.mix||p, anchor=tick();const {pins,...snapshot}=mix;pendingPin={mix:M.clone(snapshot),history:M.clone(run?.history||[{tick:0,cells:queued}]),tick:anchor,song:run?.song||false,media:M.clone(run?.lanes||media)};
 $("anchor").textContent="Listening note · "+(anchor*15/mix.bpm).toFixed(2)+" s";$("annotate").hidden=false;$("comment").value="";$("comment").focus();};
$("cancelpin").onclick=()=>{pendingPin=null;$("annotate").hidden=true;};
$("annotate").onsubmit=e=>{e.preventDefault();if(!pendingPin||!$("comment").value.trim())return;p.pins.push({...pendingPin,text:$("comment").value.trim()});pendingPin=null;$("annotate").hidden=true;save();go("Listening");};
$("save").onclick=()=>fileBlob(new Blob([JSON.stringify(state())],{type:"application/json"}),"session.omarg.json");
$("open").onclick=()=>$("projectFile").click();$("projectFile").onchange=async e=>{try{const f=e.target.files[0];if(f){restore(JSON.parse(await f.text()));save();}}catch(err){status(err.message);}e.target.value="";};
$("audioFile").onchange=async e=>{try{for(const f of e.target.files)await addAudio(f,f.name,null);go("Arrangement");}catch(err){status(err.message);}e.target.value="";};
$("bounce").onclick=async()=>{const b=$("bounce");b.disabled=true;try{
 const mix=mixerSnapshot(),lanes=M.clone(media),step=15/mix.bpm,steps=mix.bar*mix.song.length;
 const duration=Math.max(steps*step+1,...lanes.filter(m=>!m.mute).map(m=>m.at*step+m.duration));
 if(duration>600)throw Error("This browser renderer supports up to ten minutes per bounce.");
 const c=new OfflineAudioContext(2,Math.ceil(duration*44100),44100),bus=c.createGain();bus.gain.value=.84;bus.connect(c.destination);
 const h=M.songHistory(mix);for(let t=0;t<steps;t++)for(const e of M.events(mix,h,t))A.note(c,bus,mix.tracks[e.track],e,t*step,step);
 for(const m of lanes)A.audioLane(c,bus,m,await decoded(m.asset),0,0,step);
 fileBlob(A.wav(await c.startRendering()),"arrangement.wav");status("Stereo WAV exported.");
 }catch(e){status(e.message);}finally{b.disabled=false;}};
function clock(){const t=Math.floor(tick()),bar=run?.mix.bar||p.bar;$("clock").textContent=String(1+Math.floor(t/bar)).padStart(3,"0")+" · "+String(1+t%bar).padStart(2,"0");requestAnimationFrame(clock);}
draw();clock();
try{const open=indexedDB.open("omarg-workstation",1);open.onupgradeneeded=()=>open.result.createObjectStore("s");open.onsuccess=()=>{const database=open.result;const read=database.transaction("s").objectStore("s").get("desk");read.onsuccess=()=>{try{if(read.result)restore(read.result);}catch(e){status(e.message);}db=database;};};open.onerror=()=>status("Browser storage unavailable. Use Save project.");}catch{status("Use Save project to keep this session.");}
