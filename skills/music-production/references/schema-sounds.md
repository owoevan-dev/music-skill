# Project schema: what plays a part

One page of the project schema; [schema.md](schema.md) holds what every project has and names the other pages. Here: the fields a part's `engine` reads, engine by engine.

| `engine` | Its fields | Section |
|---|---|---|
| `soundfont` | `soundfont`, `patch`, `key_map`, `reverse`, `character`, `strings` (and a note's `string` and `mute`) | [Sampled parts](#sampled-parts-soundfont-patch-and-key_map), [`reverse`](#reverse), [`character`](#character), [`strings`](#strings-a-part-played-by-string) |
| `synth` | `synth` | [`synth`](#synth-the-built-in-synthesizer) |
| `surge` | `surge` | [`surge`](#surge-a-surge-xt-patch) |
| `drum_synth` | `kit` | [`drum_synth`](#drum_synth-and-its-kit) |
| `additive` | `instrument` | [`additive`](#additive-and-its-instrument) |
| `noise` | a note's `articulation` | [`noise`](#noise) |
| `vst3`, `sfizz` | `vst3`, `sfizz` | [`vst3` and `sfizz`](#vst3-and-sfizz) |
| `plugin` | `plugin` | [`plugin`](#plugin-a-code-plugins-instrument) |
| `clips` | `clips` (and no notes) | [`clips`](#clips-a-part-that-plays-audio-files) |

## Sampled parts: `soundfont`, `patch` and `key_map`

These fields choose recordings for synthesis only. `composition.mid`, `score.mid` and the part MIDIs keep the authored `program`, `bank`, channel and pitches, so the export stays General-MIDI readable.

- `soundfont`: name of a bank in the configuration's `soundfonts` map (default: the configuration's `soundfont`), or a plugin's bank fetched on the user's word, `<plugin>:<bank>` (0.18, [plugins.md](plugins.md#sound-banks)), which the project pins as it pins the plugin. SoundFont engine only.
- `patch`: `{"bank": b, "program": p}` used inside that bank instead of `program`/`bank`, which without it are that bank's own numbers (General MIDI's in the default bank; `studio.py instruments` lists another's). A drum part whose patch is not bank 128 renders on a melodic channel (many single-kit banks put the kit at bank 0).
- `key_map`: `{"36": 48, ...}` render-time pitch map (for kits or sample sets that are not GM-mapped), each key a MIDI pitch written without leading zeros. Notes that land on one key keep the louder attack; overlaps are trimmed.
- Banks are addressed as CC0 = bank // 128, CC32 = bank % 128, and FluidSynth runs in MMA bank-select mode, so `bank: 17` really selects bank 17.

## `reverse`

`reverse: true` (sampled parts) plays each note's recording backwards: the note is rendered alone, held for its written length, and the first `duration` of its sound, attack and ring, is reversed into the span the note sits in, so it swells and stops on the note's end, as a crash cymbal reversed on tape leads into a downbeat.

- End the note on the beat it leads to; a longer note takes more of the ring.
- A sound that does not decay (an organ, a held pad) has no ring to reverse and stays level: write its swell with `mix.automation`.
- Swing, timing deviation, gate, the part's offset, bends and controllers do not apply; each note renders on its own, at most 64, and the part takes neither `performance.dynamics` nor crossfade legato.

## `character`

`character` (sampled parts on a listed preset, from 0.13) gives the part an instrument of its own: its preset's sustained takes are rebuilt from a harmonic-plus-noise model with another body, bow or breath noise and vibrato, into a small bank kept in the render's cache, which the part plays in its configured bank's place.

- No part takes one by default (nothing measured shows that a rebuilt take sounds as good as the recording):
  - `{"seed": "<the piece's title>"}` gives the part a player of its own, drawn only inside ranges measured on players, and what has no measurement behind it is not drawn ([instrument-characters.md](instrument-characters.md), where the ranges come from);
  - `"words": ["warm", "singing:0.5"]` (up to six, each with an optional strength from 0 to 1) move it;
  - `"params": {"body_db": [2, 0, -1, -2, -1]}` set values outright;
  - `{"makeover": "glass", "purpose": "<what it is for in this piece>"}` remakes the takes far past those ranges, for the purpose stated (no words or parameters with it).
- The presets that take one, the words and the parameters with their ranges are in [instrument-characters.md](instrument-characters.md) (data: `characters.json`).
- The first render builds the bank (about 50 MB and tens of seconds a preset); later ones reuse it, and `clean` removes it with the renders that played it.
- The part's entry in `stem_receipts.json` records `character`: the bank's key and hash, the parameters it resolved to and those past what is measured (`past_measured`).
- `null` or no field: the part plays its configured bank.
- A preset not on the list, a vibrato on a preset recorded with one, or a makeover without its purpose or on a preset it does not play on, is refused before anything is written. So is `toward` (with `soundfont`, `patch` and `share`), which this version does not build: the makeover `toward_erhu` moves a part toward the erhu ([instrument-characters.md](instrument-characters.md)).

## `strings`: a part played by string

Optional `strings` plays a sampled part by string, as a guitar or a bass is played: the open pitches of its four to eight strings as MIDI numbers, from low to high (a guitar `[40, 45, 50, 55, 59, 64]`, drop D `[38, 45, 50, 55, 59, 64]`, a bass `[28, 33, 38, 43]`).

- Every note of the part then names its `string`, counted as players count: 1 is the highest.
- A note must lie on its string, from the open string to 24 frets above it, and a string cannot be struck twice at once; a note without its string is refused with the strings that have its pitch.
- A note is written no longer than to its string's next note (a longer one is refused with the length to write; the builder's `fret` and `shape` shorten it), so the written lengths are what sounds, while the other strings ring on.
- As played, a note that its gate or the next stroke's timing carries past that stroke ends at it; the exported MIDI, the piano roll, `review` and an excerpt show it ending there too.
- Two notes cannot be played on one string on the same tick. One pitch may be held on two strings when the two notes are written two ticks or more apart (a strum's timing alone does not do it); written closer they are one key twice, which is refused. Held on two strings a pitch rings on both; the part's MIDI file, which holds a key once at a time, ends the first where the second begins.
- A pedal (controllers 64, 66, 69) and a `key_map`, an empty one too, are refused on such a part.
- In a loop a note is also ended by the loop's notes on its string a loop later.
- A note may be `"mute": "palm"` (damped at the bridge: shorter and duller) or `"mute": "dead"` (stopped by the fretting hand: a click of little pitch).
- `musiclib.expression`'s `strum` then goes by string, and the builder writes frets: `part.fret(bar, beat, string, fret, beats)` and `part.shape(bar, beat, [(string, fret), ...], beats)` on a part made with `strings=[...]`.
- Not with `performance.legato`, `round_robin` or `dynamics`, nor on a reversed part.
- The part's entry in `stem_receipts.json` records `strung`: the passes synthesized, the strings used, how many notes were open, palm-muted or dead, `ended_by_next_stroke` (how many were still sounding, above −80 dBFS, when their string's next note ended them), and `tail_seconds`, the time after a note's key is released for which its pass is kept to itself: the preset's longest release as the SoundFont gives it plus 0.05 s. `tail_assumed` is there where that is not known: 3 s where the release and its 0.05 s come to more, 1 s where the SoundFont makes the release depend on a controller; a voice may then sound on into the next note of its pass.
- A quick line on one string takes more passes, and so more time, the longer the tail is ([rock-and-metal.md](rock-and-metal.md#the-direct-recording-through-an-amplifier-mixamp)).

## `synth`: the built-in synthesizer

For `synth` (musiclib/synth.py), `synth` names a preset from [synth-presets.json](synth-presets.json) (`{"preset": "pluck"}`) and/or gives a patch; fields beside a preset replace its own, whole: an `lfo`, `filter` or `amp` you give replaces the preset's object, so copy it and change the value you want.

- A mono patch joins notes that overlap or touch into one line; after 30 s of unbroken legato the next note starts afresh, which bounds the memory a line takes.
- A patch:
  - `oscillators` (1–8 of `{"wave": saw|supersaw|square|pulse|triangle|sine|fm|noise, "level", "octave", "semitones", "cents", "voices", "detune_cents", "spread", "width", "pwm": {"rate_hz", "depth"}, "ratio", "index", "index_env"}`),
  - `filter` (`{"type": lowpass|highpass|bandpass, "slope": 12|24, "cutoff_hz", "resonance" 0–1, "env_amount", "key_track", "velocity"}` in octaves),
  - `amp` and `filter_env` (`attack`, `decay`, `sustain`, `release`),
  - `lfo` (`{"rate_hz"` or `"rate_beats", "shape", "to_pitch_cents", "to_cutoff_octaves", "to_amp", "delay", "fade"}`),
  - `pitch_env` (`{"semitones": 12, "decay": 0.03}`, the defaults; semitones −48 to 48, decay 0.001 to 2 s: each attack starts that many semitones away and falls back exponentially, `decay` its time constant: an 808's punch, a tom, a zap; `bass_808` uses it),
  - `mono`, `glide_ms` (0–2000, with `mono` and no `arpeggio`: a note that overlaps or touches the one before slides from the pitch that one has reached and has come 95% of the way in that time; 0, the default, no slide), `drive` (0–1, at 4× oversampling), `velocity_curve`, `gain_db`.
- For chip music: a triangle's `steps` (16 gives the NES's 4-bit stepped triangle), a noise oscillator's `clock: true` (noise held for a sixteenth of the note's period, so the note sets its colour: dull around C3, nearly white from C7), and `arpeggio` (`{"rate_hz": 4–120}` or `{"rate_beats"}`, `"order"` up, down or updown): notes starting within 30 ms of each other become one voice stepping through the pitches still held, once per step, the envelope starting once per chord.
- Oscillators are band-limited (PolyBLEP at four times the sample rate: a sawtooth at C7 keeps its aliases more than 70 dB down), and the filter follows its envelope every sample; a render repeats exactly.
- Performance `bend` bends the pitch.

## `surge`: a Surge XT patch

For `surge` (musiclib/surge.py), `surge` names a Surge XT patch:

- one of the fifty in [surge-presets.json](surge-presets.json) (`{"preset": "juno_60_strings"}`)
- or a plugin's own patch, `<plugin>:<id>` (0.18, [plugins.md](plugins.md#writing-a-plugin), measured as the catalog's are; the project pins the plugin, which the part cannot sound without),
- or any patch of [surge-catalog.json](surge-catalog.json) by its id (`{"preset": "factory/pads/bright"}`; `studio.py sounds` searches the catalog, and a catalog patch falls back by its role; `review` reads the part as the patch it names, so one the catalog measured without a clear pitch stays out of its pitch checks also where the fallback plays),
- with optional `macros` (`{"1": 0.6}`: the patch's eight macro knobs, 0–1, set before the part plays; what each patch's macros and mod wheel move is in [surge-controls.json](surge-controls.json))
- and `fallback` (a built-in synth preset to use where Surge XT is missing; each of the fifty names one).
- `tempo_bpm` (30–300) sets the tempo the patch's synced parameters follow (otherwise the written tempo most of the part's notes start under); `excerpt.py` and `audition` write the whole part's into a passage, so a passage keeps the piece's sync, and leave out of it a `swell` note the cut shortens, saying so in its decisions.
- Two settings make the patch play what the score controls:
  - `glide_ms` (4–4000) makes it one voice that glides between overlapping notes only, over that many milliseconds, its envelopes not restarting there (Surge's mono single-trigger fingered portamento: the 808's and the 303's slides), and the fallback keeps the slide;
  - `velocity_to_cutoff` (−60 to 60) moves filter 1's cutoff by that many semitones at velocity 127, in proportion below, in place of a velocity routing the patch had there.
  - With both, a note that glides in keeps the velocity of the note the slide starts from (Surge XT's legato does not take the new one), so only a note that attacks is accented: end every note still sounding before an accented one (a long note held under shorter ones counts), and `review` names the slid notes it cannot accent.
- `swell: true` sets the attacks of the amplitude and filter envelopes to the length of the part's notes, which must share one length (a part per length), so a riser or a reverse cymbal rises over its note and ends on the next beat; Surge's attack stops at 32 s, and the receipt's `played_as` gives the length the patch got (`swell_asked_seconds` beside it where the range cut it). Patches measured to play them are in [surge-roles.json](surge-roles.json); on another patch, hear the result, as a patch may route its filter or pitch elsewhere.
- A patch's tempo-synced Delay times and LFO rates follow one tempo per part, the written tempo most of its notes start under, before rubato, so a pickup or a ritardando does not set it (the plugin gets no tempo of its own here, so the skill sets them for it); a tempo change inside the part does not move them.
- Notes, sustain (CC64), mod wheel (CC1) and pitch bend reach the patch; a patch built to sound an octave below the key it is played on is played an octave up, so the written pitch sounds (`transpose` in the preset list).
- Surge starts its oscillators at random phases, so a part's take differs from one synthesis to the next while it sounds the same: the render cache keeps a take until the part changes.
- Patches carry their own effects, some with tails past a second (`tail_s` in the preset list): give the project a `tail_seconds` long enough for them.
- Surge XT (GPL-3.0-or-later) and pedalboard (GPL-3.0) are separate programs that bootstrap.py installs unless `--no-surge`; they play the part in their own process. Without Surge XT, pedalboard or the patch file, the part plays its fallback on the built-in synth, and its stem receipt (`surge`) and `analyze` say so.

## `drum_synth` and its `kit`

For `drum_synth` (musiclib/drums.py), drum-machine voices on General MIDI keys: 35/36 kick, 37 rim, 38/40 snare, 39 clap, 42 closed, 44 pedal and 46 open hi-hat (a closed or pedal hat chokes the open one), 41/43/45/47/48/50 toms, 49 crash, 51 ride, 56 cowbell, 70 shaker.

- Optional `kit`: `{"style": "808"|"909", "tune": semitones, "decay": factor, "gated_ms": 100–600, "gated_db": −18–0}`; `gated_ms` puts the 1980s gated reverb behind snares and claps, a dense stereo room held that long and cut in 15 ms, `gated_db` (default −6) below the hit.
- Set `"drums": true` so MIDI exports use channel 10.

## `additive` and its `instrument`

For `additive`, optional `instrument` parameters: `harmonics` (default 12), `spectral_tilt` (1.25), `detune_cents` ([-5,0,5]), `attack_ms` (22), `release_ms` (120), `glide_ms` (28), `cutoff_hz` (1900), `odd_only` (false), and optionally `vibrato_depth_cents` (depth at CC1 = 127; without it about 14 cents at full CC1), `vibrato_rate_hz` (5.1) and `vibrato_delay_ms` (180).

- A single detune voice is centred.
- Keep monophonic lead roles; polyphonic pad emulation is outside this instrument's design.

## `noise`

For `noise`, a note's `articulation` selects `rise`, `impact`, `vinyl` or a decaying noise transition; pitch is retained for MIDI editing but is not acoustic pitch in the noise engine.

- A `vinyl` note plays a worn record's surface noise for its whole length (hiss, a crackle of clicks, occasional pops, a scratch once a revolution); its clicks stand far above its hiss, so give the part `level_mode: "peak"` and set `level_dbfs` for the loudest click, around −30 to −22.

## `vst3` and `sfizz`

- `vst3` (0.14): a VST3 instrument the configuration names, `"vst3": {"plugin": "<name>", "state": "<sha256>", "sound": "<a label>"}`, its sound the state `studio.py vst3 setup` saved as `vst3/<sha256>.state` beside the project; the label names it and changes nothing ([setup.md](setup.md#vst3-instruments)).
- `sfizz` (0.14): an SFZ instrument the configuration registered, `"sfizz": {"instrument": "<name>"}`, or a plugin's SFZ bank fetched on the user's word, `<plugin>:<bank>` (0.18), played by the sfizz_render the user installed; [setup.md](setup.md#sfz-instruments-sfizz).

## `plugin`: a code plugin's instrument

`"engine": "plugin", "plugin": {"engine": "<plugin>:<name>", "settings": {...}}` (0.18): an instrument a plugin that runs code declares (`provides.engines`), played only where the user enabled its `engines` use (`plugin enable <name> --code`, on the user's word). The project pins the plugin, which the part needs to sound. `settings` are the fields the engine declares, each of its declared JSON type (the plugin checks their values); the part's notes lie within the keys the engine declares (`range`). Legato is a SoundFont part's, as for the other engines. The plugin is given the part's synthesis MIDI file and its notes in seconds, and writes the take; what it is given, how the take is checked and kept, and what stops the render: [plugins.md](plugins.md#part-engines-and-effects).

## `clips`: a part that plays audio files

`"engine": "clips", "clips": [...]` (0.18): a part that plays recordings, a sound effect or any audio file, placed in the piece. It holds no notes: written by hand it has `"notes": []` and `"performance": {"notes": {}}`, which `song.part` writes by itself. Each clip:

| Field | What it is |
|---|---|
| `file` | the file's path inside the project's folder, `/` between its folders (8 names at most): `clips/<name>.wav`. A WAV, FLAC, Ogg or MP3, its extension saying which: a file whose header shows another kind is refused. A header does not always tell (an AAC file named `.mp3`): the render then stops as it decodes the file. Its name may be in any script and hold spaces and brackets; a name some system cannot hold is refused, with what is wrong with it (one of `: * ? " < > \|`, a character that does not show, a space at an end, a dot at its end, a Windows device's name such as `aux`). |
| `sha256` | the file's SHA-256, its letters lower-case: a changed file is refused, so give the new one's where it is meant |
| `at` | where it starts: `{"bar": n, "beat": b}` (both from 1, on the played clock: the tempo map and the meters) or `{"seconds": s}` |
| `gain_db` | its level among the part's clips, −60 to +24 (0): a balance, so a lone clip's changes nothing |
| `fade_in`, `fade_out` | seconds, 0 to 60 (0): a straight line up from silence at its start, down to silence at its end |
| `trim` | `[start, end]`: the seconds of the file it plays |
| `loop` | `{"until": <a place as at>}`: the trimmed clip played again from its start until there; a last repeat that would sound for 10 ms or less is left out (where the clip itself is longer), so a file a few samples short of its bars does not begin once more at the end |
| `fade_in_from`, `fade_out_to` | the gain, 0 to 1, a fade starts from or ends at (0); excerpt.py writes them where it cuts into a fade |
| `comment` | your own words, read by nothing |

`musiclib.clips.clip(Path(__file__).parent, 'clips/rain.wav', bar=5, beat=1, fade_in=2)` reads the file's SHA-256 and writes a clip ([compose-helpers.md](compose-helpers.md)). Copy the file into the project first: a file outside the project's folder, or inside a folder the tools made there (a render, a round, an audition, a cache), is refused, as is one reached through a link. A recording in another format (a phone's M4A) is converted first: `ffmpeg -i memo.m4a memo.wav`. A WAV at 48 kHz, mono or stereo, in whole numbers of 16 or 24 bits or in 32-bit floating point, is read as it is, up to 31 minutes; every other WAV (one written to a pipe, whose header does not tell its size, and an RF64 among them), and FLAC, Ogg and MP3, are read through the configured FFmpeg, held to the file's own format, as far as the part's clips play the file and an hour at most. A clip without a `trim` ends where its file tells it ends, what FFmpeg gives past it (its encoder's padding) left out; an FFmpeg without the libvorbis decoder (Homebrew's standard one) leaves out up to 16 ms at the end of a short Ogg, silent then: give a WAV or a FLAC there of a short sound to loop. A file that does not tell its length is played as far as FFmpeg reads it: a FLAC written as a stream, several files joined into one, and most pieces cut out of a longer recording without encoding them anew (`ffmpeg -c copy`). A mono file plays in both channels at its own level, whatever its format and rate; a file of more than two channels is mixed down to two by FFmpeg. An MP3 whose encoder wrote no record of its delay starts late (23 ms at 48 kHz and 25 ms at 44.1 kHz, measured on such files): give a WAV, a FLAC or an Ogg of a sound that has to fall on the beat.

- **Its level.** The part's `level_dbfs` sets the level of its whole take, as for any part: one clip alone comes out at the part's level whatever its `gain_db`, which sets the balance between the part's clips. Where no clip sounds (an excerpt between them), the part stays silent. A clip of which nothing is heard (a recording of silence, a `trim` past its sound) stops nothing: the render's summary names it (`silent_clips` in `report.json`).
- **Its end.** A recording still playing where the render ends (its last bar and `clock.tail_seconds`) is cut there, a `fade_out` after it unheard. Where that keeps the master from ending in silence, which a full render asks for, the summary names the clip: end it in the piece with a `trim`, or a `loop.until`, and give it a `fade_out`.
- **Its files are checked.** `validate` refuses a file that is missing, changed or, by its header, of another kind than its extension, `review` lists it with what cannot be rendered, and a render stops before it makes anything.
- **What reads it.** The readers of the score read it by its clips' spans, on the clock the render plays (version 2's own tempo changes included): it sounds where a clip does, each clip's start and each loop repeat is an attack, with no pitch, velocity or drum role. What sounds on for 10 ms at most past a bar line ends on it, and what starts 10 ms at most before one and goes on past it starts on it; a loop repeated more than twenty times a second is one held sound. So the plan, the sections, review's energy and repetition, the tempo the style reads, pushes and the loop's seam count it where they can, and say nothing a recording does not let them say: no register, no missing pitch class, no "no pushes" or "the same sections" from the notes alone. Review reads a clip's length from its file and starts no decoder. Where the file does not tell it and the clip has no `trim`, whether it sounds on after its start, or how often its loop begins again, is not known: neither its sound nor its silence is claimed there, a count of it is the least it can be (`at_least` in the reports), the score at a glance shows `?`, and a line of the plan that hangs on it is not read. A `trim` settles it.
- **Copies.** A round and a render read its files from the project's folder; an audition copies them beside each version's `song.json`. `revise --output`, `excerpt.py`, `plugin pin --output` and `vst3 setup --output` copy each clip's file to the same place beside the new project, checked by its SHA-256; a file already there with that SHA-256 is taken; any other, and a place inside a folder the tools made there, stops the command before it writes anything.
- **Outputs.** The MIDI files leave the part out and say so; `excerpt.py` cuts its clips in played time (the rest of a repeat it cuts into, then whole periods; a fade as far as the piece had it); a game loop wraps its tail like any part's; `clean` never removes a file a project's clips name. The render keeps each clip's span (`clip_spans.json`), from which `analyze`, `still` and `video` read it without opening a clip file.

