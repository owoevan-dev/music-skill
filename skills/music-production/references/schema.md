# Project schema: `music-production/v1`

A project is one JSON file. This page holds what every project has. Five more pages hold the rest, each read when its row applies; [Where every field is](#where-every-field-is) names the page of each field.

| Page | Holds | Read when |
|---|---|---|
| this page | the project, its clock and sections, a part and its notes, a part's level, pan, EQ, sends and automation, the mix's chain, rules and loudness, free text | writing or editing any project |
| [schema-plan.md](schema-plan.md) | `association`, `plan`, `style`, `harmony`, `decisions`, `plugins` | recording the piece's words (step 2), its plan and chords (step 3), its style, or the answer to a review question (step 7) |
| [schema-sounds.md](schema-sounds.md) | what plays a part: a bank's `soundfont`, `patch` and `key_map`, `reverse`, `character`, `strings`, and the fields of `synth`, `surge`, `drum_synth`, `additive`, `noise`, `vst3`, `sfizz`, `plugin` and `clips` | a part is more than a General MIDI program: another bank, a synth, a drum machine, a guitar played by string, a plugin's instrument, audio files |
| [schema-performance.md](schema-performance.md) | a part's `performance`: controllers, offset, swing, bends, legato, round robin, recorded dynamics, the defaults a part turns off | shaping how a part is played (step 5) |
| [schema-mix.md](schema-mix.md) | the mix beyond levels: buses and spaces, width, the compressor, gates, effects, production tools, Surge XT's, VST3 and plugins' effects, the amplifier, a part that moves, a headphone version, a loud or a wide master | deciding a part's treatment (step 6) or the master |
| [schema-clock-and-loop.md](schema-clock-and-loop.md) | `clock.rubato`, `clock.meters`, `loop` | a tempo that slows, meters that change, a game loop |

Contents: [What holds everywhere](#what-holds-everywhere) · [The project](#the-project) · [A part](#a-part) · [A part's level, pan, EQ and sends](#a-parts-level-pan-eq-and-sends) · [The mix](#the-mix) · [Free text](#free-text) · [Where every field is](#where-every-field-is) · [Revision and reproducibility](#revision-and-reproducibility)

## What holds everywhere

- All `on`, `duration`, CC times, tempo positions and mix automation positions use **quarter-note beats**, including compound meter.
- Bars in `sections.start_bar` are zero-based.
- Pitch and program are zero-based MIDI integers.
- Every count and MIDI value (bars, pitch, velocity, program, bank, CC values) is a JSON integer: `100`, not `100.0`, which validation refuses.
- Section ids are text of 1-64 characters and note ids of 1-120; neither may hold a control character (a tab too), a line or paragraph separator or a bidirectional formatting character, since both are printed in tables and messages.
- `validate` also lists, as warnings, any field it does not know with the nearest known name: a misspelt optional field would otherwise do nothing.
- The export uses 960 ticks per quarter.

## The project

```json
{
  "schema": "music-production/v1",
  "title": "Original piece",
  "version": "1.0.r1",
  "brief": "Musical direction and intended foreground",
  "clock": {
    "bars": 8,
    "meter": [4, 4],
    "tempo": [[0, 108]],
    "tail_seconds": 5
  },
  "sections": [{"id": "theme", "start_bar": 0, "bars": 8, "intent": "Question and answer"}],
  "tracks": [],
  "mix": {"chain": "bus", "rules": 2, "target_lufs": -14}
}
```

- `tracks` must contain 1–64 entries. Sections must cover the entire form without gaps.
- `clock.tempo` is a step map of [beat, quarter-note BPM] points starting at beat 0. Tempo must begin at beat zero, be strictly increasing in time and stay within 30–300 quarter-note BPM. For 6/8 with dotted-quarter pulse 66, use quarter-note BPM 99.
- The fixed meter denominator may be 2, 4, 8 or 16. A meter that changes by bar is `clock.meters`, and a tempo that slows as played `clock.rubato` ([schema-clock-and-loop.md](schema-clock-and-loop.md)).
- `clock.tail_seconds` is the time kept after the last bar for note releases and reverb (1 to 15; a master that still sounds at its end fails a full render's `tail_quiet`, and a draft says how much longer the tail would have to be: [outputs.md](outputs.md)). The render's files and `validate`'s `seconds` include it, so a piece asked for at a length is that long in its bars, and its files run the tail longer; a game loop folds the tail back onto its start.
- The bounds are 512 bars, 500,000 notes and 30 minutes; these are resource limits, not compositional targets.
- Optional `performance` says how the score is played. `{"version": 2, "on": ["strokes"]}`, what `studio.py start` writes, plays a copy of the project with the performance by default ([performance-and-mix.md](performance-and-mix.md) lists it; `effective.json` beside a render says what was applied and skipped); `on` asks by name for what version 2 alone does not bring (`strokes`: a sampled kit's hi-hat and ride strokes uneven, as drummers' are), `off` turns some of the rest off for the whole piece (`tempo`, `swells`, `piano`, `strum`, `drums`), each once, and a part's `performance.defaults` any of them for that part ([schema-performance.md](schema-performance.md#performancedefaults-and-shaped)). Version 1, or no field, plays the score as written, as 0.11 did. `prepared` is written into a passage that `excerpt.py` or `audition` cuts from a version-2 piece, and is kept as they wrote it.

## A part

A track:

```json
{
  "id": "piano",
  "name": "Piano foreground",
  "role": "melody",
  "engine": "soundfont",
  "program": 0,
  "bank": 0,
  "drums": false,
  "range": [48, 90],
  "notes": [
    {"id": "piano_b001_n000", "on": 0, "duration": 1.5, "pitch": 74,
     "phrase": "question", "articulation": "connected_line"}
  ],
  "performance": {
    "notes": {"piano_b001_n000": {"velocity": 82, "timing_ms": 0, "gate": 1.02}},
    "cc": [[0, 64, 0], [0.07, 64, 100], [3.97, 64, 0]]
  },
  "mix": {
    "level_dbfs": -25,
    "level_mode": "active_rms",
    "pan": -0.1,
    "highpass": 100,
    "lowpass": 15000,
    "eq": [[280, -1.5]],
    "reverb_db": -17,
    "delay_db": null,
    "automation": [[0, 0], [32, 0]]
  }
}
```

The example track illustrates fields, not a complete eight-bar composition. `studio.py start` writes into a piece's folder (made if missing; its brief and words may be there): a `compose.py` that builds the project with `musiclib.builder` (notes by bar and beat, ids and performance entries made with them) and the valid `song.json` it writes; the music-skill repository's `examples/` holds a complete piece and the script that wrote it.

- `id` is a safe filename token, lower-case letter followed by letters, digits or underscores, maximum 48 characters. Notes have unique stable IDs within a track. Performance keys must exactly match note IDs. Labels are metadata, not executable commands.
- `notes` is the score. `duration` is the intended notation duration. `performance.notes[id]` contains `velocity` 1–127, and where they are written `timing_ms`, the offset of the onset (±100 ms; 0 if left out), and `gate`, the key-release multiplier (0.05–1.6; 1 if left out), and under version 2 `in`, the digests `expression.apply` writes of what it shaped the note from (`{"note": ..., "phrase": ...}`, 16 hex digits each), which its `keep` reads on the next revision (performance-and-mix.md). The renderer shares the MIDI-rounded tempo clock; it reports same-key retrigger trimming. It does not alter the score to conceal that trimming.
- `role` is a musical label such as `melody`, `countermelody`, `harmony`, `bass`, `rhythm`, `drums`, `texture`, `accent`, `effect`. Use it for review; no role automatically composes notes.
- `engine` names what plays the part, and each engine reads its own fields of the part ([schema-sounds.md](schema-sounds.md)):

  | `engine` | Plays the part on | Its fields |
  |---|---|---|
  | `soundfont` | a sampled instrument of a SoundFont bank | `program`, `bank`, and optionally `soundfont`, `patch`, `key_map`, `reverse`, `character`, `strings` |
  | `synth` | the built-in synthesizer | `synth` |
  | `surge` | a Surge XT patch | `surge` |
  | `drum_synth` | drum-machine voices | `kit` |
  | `additive` | the additive synth voice | `instrument` |
  | `noise` | noise transitions and vinyl noise | each note's `articulation` |
  | `vst3` | a VST3 instrument the configuration names (0.14) | `vst3` |
  | `sfizz` | an SFZ instrument the configuration registered (0.14) | `sfizz` |
  | `plugin` | an instrument of a plugin that runs code, where the user enabled it (0.18) | `plugin` |
  | `clips` | recordings and sound effects placed in the piece (0.18) | `clips` |
- SoundFont programs are MIDI 0–127. Drums use channel 10 (index 9), each drum part on its own port, so two kits keep their programs and controllers apart. Combined MIDI allocates additional ports after 15 melodic parts; DAW support for port metadata varies. Individual part MIDIs avoid that import ambiguity.
- `range` constrains note pitches for this authored part. It does not certify acoustic playability.
- `cc` holds `[beat, controller, value]`, on the clock the notes are played by, on any engine that plays notes (a part that plays audio files takes none). The additive synth supports CC11 expression, CC1 delayed vibrato depth and CC74 brightness. SoundFont CC response depends on the preset. The compiler releases sustain at the end.

## A part's level, pan, EQ and sends

The fields of a part's `mix` that the example shows. Its buses, compressor, effects and the rest are in [schema-mix.md](schema-mix.md).

- `level_dbfs` is the chosen pre-effect reference level, not a target loudness for each part. It is reached from how the part plays, so softening a part's loudest notes, or its loudest clip, can raise all the others (cellos came up about 5 dB in one piece): to change one passage, use `automation`.
- `level_mode` is `active_rms` (the default: the RMS level of the half seconds in which the part sounds) or `peak` (its loudest sample). A part that would need more than 60 dB to come to its level (45 before 0.18) stops the render as nearly silent. Very soft notes with a loud one among them can need that much by `active_rms`: play the soft ones louder, lower `level_dbfs`, or take `peak`.
- Pan is −1 left to +1 right.
- `eq` is a list of bands, applied in order:
  - a pair `[Hz, dB]` is a peak of width Q 1 (20–20,000 Hz, ±12 dB), FFmpeg's `equalizer`;
  - an object (0.11) is `{"type": "peak"|"low_shelf"|"high_shelf", "hz", "db", "q"}` (20–20,000 Hz, −24 to +12 dB, Q 0.1–20, default 1; FFmpeg's `equalizer`, `lowshelf` and `highshelf`)
  - or `{"type": "notch", "hz", "q"}` (FFmpeg's `bandreject`, which removes its band and takes no gain: a partial cut is a peak with a negative `db`).
- `highpass` (default 30 Hz) and `lowpass` (default 18 kHz) are FFmpeg's two-pole Butterworth filters, 12 dB per octave; `review` names a part whose high-pass takes more than 1.5 dB from the fundamental of its lowest note (an octave under that note keeps it within 0.3 dB; under B0, 15 Hz, the lowest `highpass` accepted, keeps A0 within 0.4 dB; [noise.md](noise.md)).
- Sends are dB relative to the processed part, or `null` to disable. The two sends are `reverb_db` and `delay_db`. Optional `delay_quarters` defaults to 0.75 (a default, not advice: [An echo's time](processing.md#an-echos-time)), using the initial tempo for this simple effect. Variable-tempo delay retiming is not implemented.
- Automation pairs are beat/dB, strictly increasing, any number of them. The level runs linearly in dB and in time from point to point, applied sample by sample after the pan (before the movement of a part with `move`); before the first point the part keeps the first point's level, after the last the last one's. To hold a level then change it, include a point near the end of the hold; sparse points otherwise create long ramps.

## The mix

The project `mix`:

- `chain`: `"bus"` mixes through buses, four generated spaces, a master chain and a delivery limiter; `"room"` (the default, kept for older projects) sends every part dry into one shared room and limits once. See [performance-and-mix.md](performance-and-mix.md).
- Bus chain only: `rules`, 1 or 2. Give a new piece 2; a project without the key keeps 1, so it is mixed as it was before 0.6 (its drum parts take their recorded takes another way: `performance.round_robin`, [schema-performance.md](schema-performance.md#performanceround_robin)). What version 2 changes: [schema-mix.md](schema-mix.md#rules).
- `target_lufs` (−30 to −10; −16 where the field is left out, while `Song` and `studio.py start` write −14): integrated loudness of the master. The bus chain reaches it within 0.3 LU with the true peak at or below −1 dBTP (−2 dBTP for a target louder than −14), where its limiter can: once a step of the gain no longer raises the loudness (more gain only goes to the limiter, as with short notes between silences), the gain stops there and the master stays under the target, by `mastering.missed_target_lu` in the report, which the render's summary names with the loudness one gain gives without limiting (`lufs_without_limiting`): a target at or under it is reached.

The mix's other fields (`dynamics`, `loudness`, `c80_db`, `range_lu`, `mono_below_hz`, `wow_flutter`, `headphones` and the room chain's three) are in [schema-mix.md](schema-mix.md#the-projects-mix).

## Free text

Free text, for people and agents: `description` on the project and on a part, and `comment` on the project, its `performance`, `association` and `plan`, a plan's section or lead span, a part, a note, a part's `vst3`, `sfizz`, `plugin` and `character` (and its `toward`), each of its `clips`, and in a part's mix on `compressor`, `noise_gate`, an `eq` band or `saturate` written as an object, each `effects` and `surge_fx` entry and each `vst3_fx` and `plugin_fx` slot. Nothing plays them, and validation checks only that a note's or a character's comment is text. A render's cache still compares them, by where they stand:

| A `comment` or `description` | What the next render makes again |
|---|---|
| on the project, its `performance`, `association` or `plan`, or on one of a part's `clips` | nothing |
| on a part or one of its notes, or in the part's `vst3` or `sfizz` | the part, synthesized and processed again (a Surge XT part, or one with a varying effect, with new random detail); a part ducked by it is processed again, to the same samples |
| in a part's `character` (its `comment` and its `purpose`), or anywhere outside the mix of a part a plugin's instrument plays (on it, on one of its notes, in its `plugin`) | nothing of that part; a part ducked by it is processed again, to the same samples |
| in a part's mix | that part's stem is processed again; the part is not synthesized again |

A part's `name` and `role` are compared as its `comment` is. The `sound` label of a part's `vst3` and of a `vst3_fx` slot is a name: changing one makes nothing again.

## Where every field is

Every field of the project, its clock, its performance and its mix, of a part, its performance and its mix, and of a note, by the object that carries it. A field in the second column is on this page; the third names the page of the others, and what a field holds inside it (a compressor's `ratio`, a synth's `pitch_env`) stands with the field on its page.

| Object | On this page | On another page |
|---|---|---|
| the project | `schema`, `title`, `version`, `brief`, `clock`, `sections`, `tracks`, `mix`, `performance`, `description`, `comment` | [schema-plan.md](schema-plan.md): `association`, `plan`, `style`, `harmony`, `decisions`, `authorship`, `revision_history`, `plugins` · [schema-clock-and-loop.md](schema-clock-and-loop.md): `loop` |
| `clock` | `bars`, `meter`, `tempo`, `tail_seconds` | [schema-clock-and-loop.md](schema-clock-and-loop.md): `rubato`, `meters` |
| the project's `performance` | `version`, `on`, `off`, `prepared`, `comment` | |
| the project's `mix` | `chain`, `rules`, `target_lufs` | [schema-mix.md](schema-mix.md): `dynamics`, `loudness`, `c80_db`, `range_lu`, `mono_below_hz`, `wow_flutter`, `headphones`, `peak_ceiling_db`, `max_limit_db`, `room_seconds` |
| a part | `id`, `name`, `role`, `engine`, `program`, `bank`, `drums`, `range`, `notes`, `performance`, `mix`, `description`, `comment` | [schema-sounds.md](schema-sounds.md): `soundfont`, `patch`, `key_map`, `reverse`, `character`, `strings`, `synth`, `surge`, `kit`, `instrument`, `vst3`, `sfizz`, `plugin`, `clips` |
| a note | `id`, `on`, `duration`, `pitch`, `phrase`, `articulation`, `comment` | [schema-sounds.md](schema-sounds.md): `string`, `mute` |
| a part's `performance` | `notes`, `cc` | [schema-performance.md](schema-performance.md): `cc_mode`, `offset_ms`, `swing`, `bend`, `bend_range`, `legato`, `bow_change_s`, `bow_ms`, `round_robin`, `dynamics`, `dynamics_mode`, `defaults`, `shaped` |
| a note's entry in `performance.notes` | `velocity`, `timing_ms`, `gate`, `in` | |
| a part's `mix` | `level_dbfs`, `level_mode`, `pan`, `highpass`, `lowpass`, `eq`, `reverb_db`, `delay_db`, `delay_quarters`, `automation` | [schema-mix.md](schema-mix.md): `bus`, `space`, `depth_m`, `facing`, `width`, `compressor`, `noise_gate`, `effects`, `surge_fx`, `vst3_fx`, `plugin_fx`, `wow_flutter`, `filter_sweep`, `saturate`, `gate`, `delay`, `duck`, `amp`, `move`, `around` |

## Revision and reproducibility

- Change the score, performance or mix in a new JSON revision. Keep note IDs when the musical event survives.
- `revise` offers a narrow pitch/velocity/duration edit; complex edits can be made directly in JSON and validated.
- A render snapshot plus the exact runtime hashes identifies a result. Cross-platform or different binary versions may not produce identical samples.
- Raw synthesis cache keys include clock, note/performance/instrument settings, SoundFont/FluidSynth hashes and the synthesis code as Python parses it. Mix changes intentionally reuse those raw stems.
