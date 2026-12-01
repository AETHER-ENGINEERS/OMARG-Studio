# OMARG-Studio
OneMoment Music Arrangement, Reflection &amp; Generation Studio - A local-first DAW for people and AI to compose together. Build polymetric loops, play instruments, generate and mix stems, and pin feedback to the exact moment in a take so the next arrangement can learn from what you heard.

**OneMoment Music Arrangement, Reflection & Generation Studio**

*This is the founding vision, written as if the Studio were in our hands. It describes what we’re building together.*

OMARG Studio is a local-first digital audio workstation where people and AI write, play, arrange, and listen to music together. Open a project on a laptop, sketch a rhythm on a phone, or bring another machine on your home network into the session to render an instrument or generate a take.

## Desktop workstation

The **Desktop validation** GitHub Actions run produces desktop application bundles. Select an artifact for your OS and architecture, extract it, then open the OMARG Studio application inside. These are development builds. The Linux version uses the system PortAudio library.

To run from source, launch the desktop client with Python 3.11, Tk, and the dependencies below. It opens its own OS window and plays through the system audio device. It can send jobs directly to a configured music worker. Browser and desktop clients read and write the same version 2 project JSON, including audio, clip patterns, and pinned mixes. Each client currently has its own synthesizer, so their timbres can differ.

```sh
python -m pip install -r desktop/requirements.txt
python desktop/studio.py
```

On Windows use `py -3.11` in place of `python` if using the Python launcher. On macOS and Linux use `python3` if needed. On Ubuntu with GNOME, install `python3-tk`, `libportaudio2`, and `libsndfile1` through the distribution package manager. A virtual environment keeps these dependencies local to the Studio. The desktop targets Windows 10, macOS, and Linux desktops including GNOME. Hardware audio and OS-specific packaging require validation on those systems.

The opening **Studio** view puts the playlist and channel rack on one desk. Select a region to inspect its track and scene, double-click to open its piano roll, or click a rack step to edit the clip. Note marks come from the project. A gold playhead follows song playback. The mixer has a separate fader strip per instrument.

Play the song, launch a scene in **Play live**, click a clip to edit it in **Piano roll**, or import a recording in **Arrangement**. **Mixer** controls per-track gain, pan, mute, and solo. **Pin moment** keeps the cue and mix while the comment dialog is open. **Listening notes** replays a pin with lead-in. **Export WAV** writes 24-bit stereo through the same desktop renderer used for playback. **Save as** writes a portable project with embedded audio. Run `python desktop/test_desktop.py` to check timing, rendering, and GUI construction (on headless Linux use `xvfb-run -a`).

For AI generation, set `OMARG_MUSIC_URL` and optionally `OMARG_MUSIC_KEY` in the desktop process environment. Open **Generate**, enter a worker model, style direction, lyrics, and duration. Keep the app open while the worker renders. On completion the take appears in Arrangement. No Node host is required for desktop generation.

## Optional browser workstation

Extract the repository and open `index.html`. The built-in instruments, sequencer, mixer, audio import, comments, and stereo WAV export run in the browser. The original two-lane demo and its saved sessions open in `forest.html`.

- **Live loops.** Launch a row to queue four clips together at the next bar. Tap an individual cell to queue or silence that lane. The starter kit repeats after 14 sixteenths and the bass after 10.
- **Channel rack and piano roll.** Edit one scene at a time. Click a channel name to open its piano roll. Draw notes or switch to inspecting notes to change an existing note’s position, length, and velocity.
- **Arrangement.** Sequence scenes in bars, import recordings or stems, and place audio lanes by sixteenth-note position. Adjust source offset, duration, and gain. Song playback and WAV export use the arrangement.
- **Generate.** Supply a model, musical direction, lyrics, duration, and optional seed. The configured worker returns a job ID. Completed audio goes into Arrangement with its generation settings. Additional generated takes start muted when another generated take is active. Audition two takes from the same source-relative cue before choosing which to mix.
- **Listening.** Pin a comment during playback and recall the captured mix. Project files contain imported audio, generation settings, and comments. Browser storage also saves the current project when available.

### Connect a household music worker

Use Node.js 20+ and an existing worker that implements SEASIDE’s asynchronous music bridge. Start the worker separately. In a shell with `OMARG_MUSIC_URL` set to the worker’s base URL (for example `http://192.168.1.20:11235`), run `node serve.cjs` and open `http://localhost:8787`. In PowerShell use `$env:OMARG_MUSIC_URL = 'http://192.168.1.20:11235'`. Set `OMARG_MUSIC_KEY` in the same shell if the worker requires a bearer key. The Studio host binds to loopback and proxies generation, job status, model listing, and audio retrieval. The key stays on the host. **List worker models** shows the IDs available on that worker. Reopen Generate and check an unfinished job to resume polling.

This build includes four synthesized tracks, four scenes, a sixteenth-note editing grid, and imported audio lanes. Source separation, model training, tempo maps, and provider-specific song extension or inpainting are later work. The app does not bundle a generation model. Run `node test.cjs` and `node test-workstation.cjs` for model checks.

## A first session

Give the drums seven eighth notes and the bass five. Press Play. The bass lands somewhere different against the drums on each pass until they meet again on the thirty-fifth eighth note. Queue the next scene. Let the drummer hit the downbeat and the bassist finish the phrase.

Something happens on the way into the drop. Tap **Comment here**. The playhead keeps moving, but the pin stays at the instant you touched it.

> Keep that bass pickup. The fill is gorgeous too, but I lost the first word of the vocal.

Fae takes a pass at the transition. She brings the fill in a little earlier and leaves the pickup alone. Choose **Play both from here** to hear each take from the same musical cue, with enough lead-in to feel the landing. Keep either take, keep both, or take the piece somewhere else.

That exchange is what **Reflection** means in OMARG Studio.

## Arrangement

Sketch a pattern in the step sequencer, edit individual notes in the piano roll, launch clips and scenes from the loop grid, and lay out a whole piece on the arrangement timeline. A scene can become the start of a song. A single bar from a finished arrangement can go back into the grid for another evening’s experiment.

Meter, tempo, and feel belong to the composition. Change from 140 to 160 BPM in a jump or a gradual climb. Group seven eighth notes as `2+2+3`, then turn the phrase around with `3+2+2`. Give each lane its own cycle, including meters such as `12/7`, `42/23`, or `17/13`. Decide which players carry their phase across a scene change and which come home together. Ghost notes, pickups, and loose timing have a place on the grid.

## Reflection

Pin a thought to an instant or mark a passage. Attach it to the whole mix, a lane, or a transition. Each comment remembers who made it, which take they heard, and where to begin listening. A note on yesterday’s mix still opens yesterday’s mix.

People and AI collaborators can each develop their own ear. One listener may love the drum fill for the very reason another wants it changed. The Studio keeps both accounts in their own words. When a collaborator draws on an earlier observation, you can follow it back to the recording and hear what they heard. You decide which observations belong to this take, which should inform the project, and which you want remembered for future sessions.

## Generation

Start with built-in instruments and samples, bring in your own recordings, or invite a configured music engine to contribute. Generate a loop for an empty cell, split a song into stems, turn a spoken line into the starting point for a vocal experiment, or render a MIDI part through an instrument on another machine.

A generated take travels with its prompt, engine, settings, and the adapter and seed information the engine provides. Follow a happy accident back to its ingredients. Select recordings for a private style adapter when you choose to train one. Listening notes can inform the next variation immediately, before any training takes place.

## Your machines, your session

The browser instruments, sequencer, mixer, and loop grid work without an AI engine. A phone can edit and play a project while a Mac generates a song and a Windows or Linux host renders a plugin or separates stems. Each worker reports what it can do. You choose which machine receives a job and its inputs.

Projects keep their arrangements, takes, comments, and asset references together. Copy a recording into the project when it needs to travel, or keep a reference when it should stay on its original device. Sharing a project, sending a vocal to a worker, and selecting that vocal for training are separate decisions.

## The first playable milestone

- Open the demo with every optional worker disconnected and play the `7/8` drum and `5/8` bass patterns.
- Edit a note, change a level, and launch a scene while the bass carries its phase.
- Pin a listening note during playback, then replay the passage from the pin.
- Save a second take with a different landing and compare both from the same cue.
- Close and reopen the project. Hear the same crossing, with each comment still attached to the take that earned it.

## PDA SEASIDE

OMARG Studio stands on its own. Its audio engine, project format, and listening notes are designed to travel together so PDA SEASIDE can bring the same instrument into its Music app. A project you started here should still sound like your project when you open it there.

## License

The repository’s license terms are in [LICENSE](LICENSE).
