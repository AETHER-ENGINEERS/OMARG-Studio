# OMARG-Studio
OneMoment Music Arrangement, Reflection &amp; Generation Studio - A local-first DAW for people and AI to compose together. Build polymetric loops, play instruments, generate and mix stems, and pin feedback to the exact moment in a take so the next arrangement can learn from what you heard.

**OneMoment Music Arrangement, Reflection & Generation Studio**

*This is the founding vision, written as if the Studio were in our hands. It describes what we’re building together.*

OMARG Studio is a local-first digital audio workstation where people and AI write, play, arrange, and listen to music together. Open a project on a laptop, sketch a rhythm on a phone, or bring another machine on your home network into the session to render an instrument or generate a take.

## Play the first session

Download and extract this branch, then open `index.html` in a modern browser. Press **Play** to start audio. The demo runs locally with the bundled scripts and stylesheet.

Take A carries its five-step bass cycle through the drop. Take B restarts it there. Both start with the drop at bar three. Press **Play both from here** near that transition to hear one bar of each take from the same cue. Use **Comment here** to capture a time and a snapshot while playback continues. Select a saved note to hear that version with lead-in.

The browser keeps edits and notes locally when storage is available. **Export session** saves a portable JSON copy for another device. Audio generation workers, arrangement timelines, and shared editing are part of the founding vision below.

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
