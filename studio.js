"use strict";
const el = id => document.getElementById(id);
const storageKey = "omarg.first-session.v1";
let session = {version:1, takes:[createTake("A"), createTake("B", true)], notes:[]};
let selected = 0, context, bus, timer, segment, pendingPin, paused = 0;
let generation = 0;
function status(message) { el("status").textContent = message; }
function persist() {
  try { localStorage.setItem(storageKey, JSON.stringify(session)); }
  catch { status("Browser storage unavailable. Export your session to keep it."); }
}
function readSession(json) {
  const parsed = JSON.parse(json);
  if (!validSession(parsed)) throw Error("Unrecognized Studio session");
  return parsed;
}
try {
  const saved = localStorage.getItem(storageKey);
  if (saved) session = readSession(saved);
} catch { status("Could not restore the browser copy. You can open an exported session."); }

function active() { return session.takes[selected]; }
function position() {
  return segment ? Math.max(segment.from, context.currentTime - segment.origin) : paused;
}
function stop(reset = true) {
  generation++;
  paused = reset ? 0 : position();
  clearInterval(timer);
  if (bus) bus.disconnect();
  bus = segment = null;
}
async function listen(take, from = 0, comparison = null) {
  stop();
  const request = generation;
  try {
    context ||= new AudioContext();
    await context.resume();
    if (request !== generation) return;
    bus = context.createGain();
    bus.connect(context.destination);
    const duration = 30 / take.bpm;
    const span = 7 * duration;
    const start = context.currentTime + 0.045;
    // Each segment owns an absolute audio-clock origin. Both comparison passes
    // schedule ahead across the boundary, even if the UI redraw arrives late.
    const segments = (comparison ? [take, comparison] : [take]).map((item,i) => ({
      take:item, from, start:start+i*span, origin:start+i*span-from,
      end:comparison ? start+(i+1)*span : Infinity,
      next:Math.ceil(from/duration - 1e-9)
    }));
    function schedule() {
      const now = context.currentTime;
      if (now >= segments.at(-1).end) { stop(); status("Comparison complete"); return; }
      segment = segments.find(s => now < s.end);
      for (const s of segments) {
        const beat = 30 / s.take.bpm;
        s.next = Math.max(s.next, Math.ceil((now-s.origin)/beat - 1e-9));
        while (s.origin + s.next*beat < Math.min(now+0.12, s.end)-1e-9) {
          const time = s.origin + s.next*beat;
          for (const event of eventsAt(s.take, s.next)) synthesize(context,bus,event,time,beat);
          s.next++;
        }
      }
    }
    schedule();
    timer = setInterval(schedule,25);
  } catch (error) { stop(); status("Audio could not start. " + error.message); }
}
function lanes() {
  const root = el("lanes");
  root.replaceChildren();
  for (const [key,title,gain] of [["drums","Drums · 7/8","drumGain"],["bass","Bass · 5/8","bassGain"]]) {
    const lane = document.createElement("div");
    lane.className = "lane";
    const label = document.createElement("strong");
    label.textContent = title;
    const steps = document.createElement("div");
    steps.className = "steps";
    steps.style.setProperty("--count",active()[key].length);
    active()[key].forEach((value,index) => {
      const button = document.createElement("button");
      function paint(v) {
        button.className = "step" + (v ? " on" : "");
        const notes = ["C","C♯","D","D♯","E","F","F♯","G","G♯","A","A♯","B"];
        button.textContent = key === "drums" ? (v ? "●" : "·") : (v ? notes[v%12]+(Math.floor(v/12)-1) : "–");
        button.setAttribute("aria-label",title+" step "+(index+1)+", "+(v ? button.textContent : "rest"));
      }
      paint(value);
      button.dataset.lane = key;
      button.dataset.index = index;
      button.onclick = () => {
        const pattern = active()[key];
        const pitches = [0,36,38,41,43,45,48];
        pattern[index] = key === "drums" ? (pattern[index] ? 0 : 1) : pitches[(pitches.indexOf(pattern[index])+1)%pitches.length];
        paint(pattern[index]); persist();
      };
      steps.append(button);
    });
    const volume = document.createElement("input");
    Object.assign(volume,{type:"range",min:0,max:1,step:0.01,value:active()[gain]});
    volume.setAttribute("aria-label",title+" volume");
    volume.oninput = () => { active()[gain] = Number(volume.value); persist(); };
    lane.append(label,steps,volume); root.append(lane);
  }
}
function showNotes() {
  const list = el("notes");
  list.replaceChildren();
  for (const note of session.notes) {
    const item = document.createElement("li");
    const replay = document.createElement("button");
    replay.textContent = "▶ "+note.take.id+" · "+note.seconds.toFixed(2)+" s";
    replay.onclick = () => { status("Replaying pinned version of take "+note.take.id); listen(note.take, Math.max(0,note.seconds-0.8)); };
    item.append(replay,document.createTextNode(note.text)); list.append(item);
  }
}
el("play").onclick = () => { status("Playing take "+active().id); listen(active(), paused); };
el("stop").onclick = () => { stop(); status("Stopped"); };
el("take").onchange = () => { stop(); selected = Number(el("take").value); lanes(); };
el("drop").onclick = () => {
  if (!segment || segment.take !== active()) { status("Play the selected take to queue its drop."); return; }
  // Move to the following bar if its downbeat has already been scheduled.
  active().dropAt = Math.ceil(Math.max(1,segment.next)/7)*7;
  persist();
};
el("both").onclick = () => {
  const from = Math.max(0,position()-0.8);
  status("Comparing A then B from "+from.toFixed(2)+" s");
  listen(session.takes[0],from,session.takes[1]);
};
el("pin").onclick = () => {
  pendingPin = pinMoment(segment?.take || active(),position(),"");
  el("pinlabel").textContent = "Take "+pendingPin.take.id+" · "+pendingPin.seconds.toFixed(2)+" s";
  el("editor").hidden = false; el("pin").disabled = true; el("words").value = ""; el("words").focus();
};
function closeEditor() { pendingPin = null; el("editor").hidden = true; el("pin").disabled = false; }
el("cancel").onclick = closeEditor;
el("editor").onsubmit = event => {
  event.preventDefault();
  const text = el("words").value.trim();
  if (!text || !pendingPin) return;
  pendingPin.text = text; session.notes.push(pendingPin); closeEditor(); showNotes(); persist();
};
el("download").onclick = () => {
  const url = URL.createObjectURL(new Blob([JSON.stringify(session,null,2)],{type:"application/json"}));
  const link = document.createElement("a"); link.href = url; link.download = "forest-crossing.omarg.json"; link.click();
  setTimeout(() => URL.revokeObjectURL(url),1000);
};
el("upload").onchange = async event => {
  const file = event.target.files[0];
  if (!file) return;
  try {
    const imported = readSession(await file.text());
    stop(); closeEditor(); session = imported; lanes(); showNotes(); status("Opened "+file.name); persist();
  } catch (e) { status("Could not open session. "+e.message); }
  event.target.value = "";
};
function frame() {
  const t = segment?.take || active();
  const sec = position(), eighth = Math.floor(sec*t.bpm/30);
  el("clock").textContent = sec.toFixed(2)+" s";
  el("scene").textContent = "Take "+t.id+" · "+(eighth >= t.dropAt ? "Drop" : "Opening");
  el("landing").textContent = "Drop at bar "+(1+active().dropAt/7);
  for (const b of document.querySelectorAll(".step")) {
    const bass = b.dataset.lane === "bass";
    const origin = bass && t.restartBass && eighth >= t.dropAt ? t.dropAt : 0;
    b.classList.toggle("beat",!!segment && segment.take === active() && (eighth-origin)%(bass?5:7) === Number(b.dataset.index));
  }
  requestAnimationFrame(frame);
}
const ink = el("waves").getContext("2d");
for(let line=0;line<24;line++) {
  ink.beginPath(); ink.strokeStyle = line%2 ? "#bea1cc" : "#d2b76d";
  for(let x=0;x<=600;x+=2) {
    const y=80+Math.sin(x/70+line/16)*25+Math.sin(x/124-line/20)*line*2;
    if(x===0) ink.moveTo(x,y); else ink.lineTo(x,y);
  }
  ink.stroke();
}
lanes(); showNotes(); frame();
