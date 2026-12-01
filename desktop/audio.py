"""Frame-addressed stereo renderer shared by desktop playback and WAV export."""
import base64
import io
import math
import numpy as np
import soundfile as sf

RATE = 44100
BLOCK = 512


def history_for(project):
    return [dict(tick=index * project["bar"], cells=[scene] * len(project["tracks"]))
            for index, scene in enumerate(project["song"])]


def decode_assets(session):
    buffers = {}
    for key, url in session.get("assets", {}).items():
        if not url.startswith("data:") or ";base64," not in url:
            raise ValueError("Expected embedded audio in the project file")
        raw = base64.b64decode(url.split(",", 1)[1], validate=True)
        audio, rate = sf.read(io.BytesIO(raw), dtype="float32", always_2d=True)
        if len(audio) == 0:
            raise ValueError("Audio file has no samples")
        if audio.shape[1] == 1:
            audio = np.repeat(audio, 2, axis=1)
        audio = audio[:, :2]
        if rate != RATE:
            length = max(1, round(len(audio) * RATE / rate))
            index = np.arange(length) * rate / RATE
            audio = np.column_stack([np.interp(index, np.arange(len(audio)), channel)
                                     for channel in audio.T]).astype("float32")
        buffers[key] = audio
    return buffers


class Renderer:
    def __init__(self, session, buffers, history=None, song=True):
        self.project = session["p"]
        self.media = session.get("media", [])
        self.buffers = buffers
        self.song = song
        self.history = history if history is not None else history_for(self.project)
        self.step = RATE * 15 / self.project["bpm"]
        self.ticks = self.project["bar"] * len(self.project["song"])
        self.sounds = {}
        self.voices = []
        self.frame = 0
        self.next_tick = 0
        self.end = max([round(self.ticks * self.step)] + [
            round(m["at"] * self.step) + round(m["duration"] * RATE)
            for m in self.media if not m.get("mute")])
        # Keep the release of notes struck before the last arrangement boundary.
        self.end += max([RATE // 4] + [
            round(n["length"] * self.step) for t in self.project["tracks"]
            for clip in t["clips"] for n in clip["notes"]])

    def launch(self, scene):
        boundary = math.ceil(self.next_tick / self.project["bar"]) * self.project["bar"]
        self.history[:] = [entry for entry in self.history if entry["tick"] < boundary]
        self.history.append(dict(tick=boundary, cells=[scene] * len(self.project["tracks"])))
        return boundary

    def tone(self, voice, pitch, length):
        key = (voice, pitch, length)
        if key in self.sounds:
            return self.sounds[key]
        count = max(16, round((.18 if pitch == 36 else .09) * RATE)
                    if voice == "kit" else round(length * self.step * .94))
        time = np.arange(count) / RATE
        hz = 440 * 2 ** ((pitch - 69) / 12)
        if voice == "kit":
            if pitch == 36:
                wave = np.sin(2*np.pi*(44*time + 4*(1-np.exp(-time*30))))
            else:
                noise = np.random.default_rng(pitch).uniform(-1, 1, count)
                wave = np.diff(noise, prepend=0)*.55 if pitch == 42 else .65*noise + .35*np.sin(2*np.pi*180*time)
        else:
            phase = 2*np.pi*hz*time
            wave = np.sin(phase)
            harmonics = {"bass": [(3,.2)], "keys": [(2,.28),(4,.1)], "lead": [(2,.35),(3,.23),(4,.12)]}
            for multiple, gain in harmonics.get(voice, []):
                if hz*multiple < RATE/2:
                    wave += gain*np.sin(multiple*phase)
        env = np.minimum(1, time/.006) * np.exp(-4*time / (count/RATE))
        sound = (wave*env*.25).astype("float32")
        self.sounds[key] = sound
        return sound

    def trigger(self, tick, frame):
        if self.song and tick >= self.ticks:
            return
        tracks = self.project["tracks"]
        solo = any(t["solo"] for t in tracks)
        for i, track in enumerate(tracks):
            scene, origin = -1, 0
            for change in self.history:
                if change["tick"] > tick:
                    break
                selected = change["cells"][i]
                if selected != scene or change.get("restart"):
                    scene, origin = selected, change["tick"]
            if scene < 0 or track["mute"] or (solo and not track["solo"]):
                continue
            clip = track["clips"][scene]
            position = (tick-origin) % clip["length"]
            for n in clip["notes"]:
                if n["step"] == position:
                    sound = self.tone(track["voice"], n["pitch"], n["length"])
                    angle = (track["pan"]+1)*math.pi/4
                    gain = track["gain"]*n["velocity"]
                    self.voices.append((frame, sound, gain*math.cos(angle), gain*math.sin(angle)))

    def seek(self, frame):
        self.frame = max(0, int(frame))
        self.voices.clear()
        # Reconstruct sustained notes crossing the cue.
        first = max(0, math.floor(self.frame/self.step)-64)
        self.next_tick = first
        while round(self.next_tick*self.step) < self.frame:
            self.trigger(self.next_tick, round(self.next_tick*self.step))
            self.next_tick += 1

    def render(self, frames):
        start, end = self.frame, self.frame+frames
        out = np.zeros((frames, 2), dtype="float32")
        while round(self.next_tick*self.step) < end:
            self.trigger(self.next_tick, round(self.next_tick*self.step))
            self.next_tick += 1
        remaining = []
        for at, wave, left, right in self.voices:
            lo, hi = max(at,start), min(at+len(wave),end)
            if hi > lo:
                samples = wave[lo-at:hi-at]
                out[lo-start:hi-start,0] += samples*left
                out[lo-start:hi-start,1] += samples*right
            if at+len(wave)>end:
                remaining.append((at,wave,left,right))
        self.voices = remaining
        for clip in self.media:
            if clip.get("mute"):
                continue
            sound = self.buffers[clip["asset"]]
            at, trim = round(clip["at"]*self.step), round(clip["trim"]*RATE)
            lo = max(start,at)
            hi = min(end, at+len(sound)-trim, at+round(clip["duration"]*RATE))
            if hi>lo:
                out[lo-start:hi-start] += sound[trim+lo-at:trim+hi-at]*clip["gain"]
        self.frame = end
        return np.clip(out,-1,1)
