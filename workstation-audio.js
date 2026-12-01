"use strict";
const DeskAudio = (() => {
  function note(ctx,destination,track,event,time,step) {
    const n=event.note, kit=event.voice==="kit";
    const osc=ctx.createOscillator(), env=ctx.createGain(), pan=ctx.createStereoPanner(), filter=ctx.createBiquadFilter();
    const dur=kit ? (n.pitch===36?.18:.09) : Math.max(.035,n.length*step*.94);
    const hz=440*2**((n.pitch-69)/12);
    osc.type=kit?(n.pitch===36?"sine":"square"):({bass:"triangle",keys:"sine",lead:"sawtooth"}[event.voice]);
    osc.frequency.setValueAtTime(kit?(n.pitch===36?148:n.pitch===38?205:6240):hz,time);
    if(kit)osc.frequency.exponentialRampToValueAtTime(n.pitch===36?44:n.pitch===38?81:3020,time+dur);
    filter.type=kit&&n.pitch===42?"highpass":"lowpass";
    filter.frequency.value=kit?(n.pitch===42?5300:1900):(event.voice==="lead"?1500:3800);
    env.gain.setValueAtTime(.00001,time);
    env.gain.exponentialRampToValueAtTime(Math.max(.00001,n.velocity*track.gain*(kit?.25:.17)),time+.007);
    env.gain.exponentialRampToValueAtTime(.00001,time+dur);
    pan.pan.value=track.pan;
    osc.connect(filter).connect(env).connect(pan).connect(destination);
    osc.onended=()=>{osc.disconnect();filter.disconnect();env.disconnect();pan.disconnect();};
    osc.start(time);osc.stop(time+dur);
  }
  function audioLane(ctx,out,item,buffer,start,from,step,maxSeconds=Infinity) {
    if(!buffer||item.mute)return;
    const at=item.at*step,skip=Math.max(0,from-at),offset=item.trim+skip;
    const duration=Math.min(buffer.duration-offset,item.duration-skip,maxSeconds-Math.max(0,at-from));
    if(duration<=0)return;
    const source=ctx.createBufferSource(),gain=ctx.createGain();
    source.buffer=buffer;gain.gain.value=item.gain;source.connect(gain).connect(out);
    source.onended=()=>{source.disconnect();gain.disconnect();};
    source.start(start+Math.max(0,at-from),offset,duration);
  }
  function wav(buffer) {
    const channels=buffer.numberOfChannels, size=buffer.length*channels*2;
    const data=new ArrayBuffer(44+size),v=new DataView(data);
    function tag(o,s){for(let i=0;i<s.length;i++)v.setUint8(o+i,s.charCodeAt(i));}
    tag(0,"RIFF");v.setUint32(4,size+36,true);tag(8,"WAVE");tag(12,"fmt ");v.setUint32(16,16,true);
    v.setUint16(20,1,true);v.setUint16(22,channels,true);v.setUint32(24,buffer.sampleRate,true);
    v.setUint32(28,buffer.sampleRate*channels*2,true);v.setUint16(32,channels*2,true);v.setUint16(34,16,true);
    tag(36,"data");v.setUint32(40,size,true);
    const planes=Array.from({length:channels},(_,i)=>buffer.getChannelData(i));let index=44;
    for(let i=0;i<buffer.length;i++)for(const plane of planes){const sample=Math.max(-1,Math.min(1,plane[i]));v.setInt16(index,sample*(sample<0?32768:32767),true);index+=2;}
    return new Blob([data],{type:"audio/wav"});
  }
  return {note,audioLane,wav};
})();