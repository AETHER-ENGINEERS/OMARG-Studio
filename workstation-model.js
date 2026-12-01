"use strict";
const StudioModel = (() => {
  const instruments = ["kit","bass","keys","lead"];
  const names = ["Drum machine","Sub bass","Glass keys","Orbit lead"];
  const colors = ["#ecbe73","#90c3a0","#c39bd5","#8dbbd6"];
  const pitches = [36,38,42];
  const note = (step,pitch,length=1,velocity=.8) => ({step,pitch,length,velocity});
  function demo() {
    const tracks = instruments.map((voice,i) => ({
      name:names[i],voice,gain:[.72,.55,.34,.32][i],pan:[0,0,-.18,.22][i],mute:false,solo:false,
      clips:Array.from({length:4},(_,s) => {
        const length = [14,10,16,16][i];
        let notes;
        if(i===0) notes = [0,4,8,10].map((p,k)=>note(p,k%2?38:36)).concat([0,2,4,6,8,10,12].map(p=>note(p,42,1,.35)));
        if(i===1) notes = [0,3,5,8].map((p,k)=>note(p,[38,45,41,36][(k+s)%4],2,.78));
        if(i===2) notes = [0,8].flatMap((p,k)=>[0,3,7].map(n=>note(p,50+n+((k+s)%2)*5,6,.62)));
        if(i===3) notes = [0,3,7,12].map((p,k)=>note(p,[69,72,74,67][(k+s)%4],2,.6));
        if(s===0 && i===3) notes=[];
        if(s===3) notes=notes.filter(n=>n.step<length/2);
        if(s===2 && i===0) notes.push(note(13,38,1,.6));
        return {length,notes};
      })
    }));
    return {version:2,title:"Forest crossing",bpm:112,bar:14,tracks,scenes:["Intro","Groove","Drop","Outro"],song:[0,1,1,2,3],pins:[]};
  }
  const clone = a=>JSON.parse(JSON.stringify(a));
  const integer=(n,min,max)=>Number.isInteger(n)&&n>=min&&n<=max;
  const unit=n=>Number.isFinite(n)&&n>=0&&n<=1;
  function validMix(p) {
    return p && typeof p.title==="string" && integer(p.bpm,40,300) && integer(p.bar,1,64) &&
    Array.isArray(p.scenes)&&p.scenes.length===4&&p.scenes.every(s=>typeof s==="string")&&
    Array.isArray(p.song)&&p.song.length>0&&p.song.length<=128&&p.song.every(s=>integer(s,0,3))&&
    Array.isArray(p.tracks)&&p.tracks.length===4&&p.tracks.every(t=>t&&typeof t.name==="string"&&instruments.includes(t.voice)&&
      unit(t.gain)&&unit((t.pan+1)/2)&&typeof t.pan==="number"&&typeof t.mute==="boolean"&&typeof t.solo==="boolean"&&
      Array.isArray(t.clips)&&t.clips.length===4&&t.clips.every(c=>c&&integer(c.length,1,64)&&Array.isArray(c.notes)&&c.notes.length<=4096&&
      c.notes.every(n=>n&&integer(n.step,0,c.length-1)&&integer(n.pitch,0,127)&&integer(n.length,1,64)&&unit(n.velocity))));
  }
  function valid(p) {return validMix(p)&&p.version===2&&Array.isArray(p.pins)&&p.pins.every(n=>n&&typeof n.text==="string"&&Number.isFinite(n.tick)&&n.tick>=0&&Array.isArray(n.history)&&n.history.length&&n.history.every(h=>h&&integer(h.tick,0,Number.MAX_SAFE_INTEGER)&&Array.isArray(h.cells)&&h.cells.length===4&&h.cells.every(c=>integer(c,-1,3)))&&validMix(n.mix));}
  function cellAt(history,tick,track) {
    let cell=-1,origin=0;
    for(const h of history) {
      if(h.tick>tick) break;
      if(h.cells[track]!==cell || h.restart) {cell=h.cells[track];origin=h.tick;}
    }
    return {cell,origin};
  }
  function songHistory(p) {
    return p.song.map((scene,i)=>({tick:i*p.bar,cells:Array(4).fill(scene),restart:false}));
  }
  function events(p,history,tick) {
    const out=[],solo=p.tracks.some(t=>t.solo);
    p.tracks.forEach((t,i)=>{
      const {cell,origin}=cellAt(history,tick,i);
      if(cell<0||t.mute||(solo&&!t.solo))return;
      const c=t.clips[cell], step=(tick-origin)%c.length;
      for(const n of c.notes)if(n.step===step)out.push({track:i,voice:t.voice,note:n});
    });
    return out;
  }
  return {demo,clone,valid,events,cellAt,songHistory,colors,pitches};
})();
