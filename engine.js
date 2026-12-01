// Musical positions in the demo are counted in eighth notes from transport start.
function createTake(id, restartBass = false) {
  return {
    id, bpm: 112, dropAt: 14, restartBass,
    drums: [1, 0, 0.6, 0, 0.85, 0, 0.42],
    bass: [38, 0, 45, 41, 36],
    drumGain: 0.55, bassGain: 0.42
  };
}

function eventsAt(take, eighth) {
  const inDrop = eighth >= take.dropAt;
  const bassOrigin = inDrop && take.restartBass ? take.dropAt : 0;
  const drum = take.drums[eighth % take.drums.length];
  const note = take.bass[(eighth - bassOrigin) % take.bass.length];
  const events = [];
  if (drum) events.push({ voice: "drum", level: drum * take.drumGain });
  if (note) events.push({ voice: "bass", hz: 440 * 2 ** ((note - 69) / 12), level: take.bassGain });
  return events;
}

function pinMoment(take, seconds, text) {
  return { take: JSON.parse(JSON.stringify(take)), seconds, eighth: seconds * take.bpm / 30, text };
}

function synthesize(context, bus, event, time, eighthSeconds) {
  const oscillator = context.createOscillator();
  const envelope = context.createGain();
  const kick = event.voice === "drum";
  const length = kick ? 0.15 : eighthSeconds * 0.84;
  oscillator.type = kick ? "sine" : "triangle";
  oscillator.frequency.setValueAtTime(kick ? 142 : event.hz, time);
  if (kick) oscillator.frequency.exponentialRampToValueAtTime(46, time + 0.09);
  envelope.gain.setValueAtTime(0.0001, time);
  envelope.gain.exponentialRampToValueAtTime(Math.max(0.0001, event.level * 0.6), time + 0.008);
  envelope.gain.exponentialRampToValueAtTime(0.0001, time + length);
  oscillator.connect(envelope).connect(bus);
  oscillator.onended = () => { oscillator.disconnect(); envelope.disconnect(); };
  oscillator.start(time);
  oscillator.stop(time + length);
}

function validTake(t) {
  const level = n => Number.isFinite(n) && n >= 0 && n <= 1;
  return t && ["A","B"].includes(t.id) && t.bpm === 112 &&
    Number.isSafeInteger(t.dropAt) && t.dropAt >= 0 && typeof t.restartBass === "boolean" &&
    Array.isArray(t.drums) && t.drums.length === 7 && t.drums.every(level) &&
    Array.isArray(t.bass) && t.bass.length === 5 && t.bass.every(n => Number.isInteger(n) && n >= 0 && n <= 127) &&
    level(t.drumGain) && level(t.bassGain);
}

function validSession(s) {
  return s && s.version === 1 && Array.isArray(s.takes) && s.takes.length === 2 &&
    s.takes.every(validTake) && s.takes[0].id === "A" && s.takes[1].id === "B" &&
    Array.isArray(s.notes) && s.notes.every(n => n && validTake(n.take) &&
      Number.isFinite(n.seconds) && n.seconds >= 0 && n.seconds < 1e8 && typeof n.text === "string");
}
