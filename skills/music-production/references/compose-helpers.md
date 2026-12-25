# The helpers a composition script calls

The helpers of `musiclib.builder`, `expression`, `voicing` and `harmony`, `plugins.call` and `clips.clip`: each call with every argument and its default, and what its docstring says. Read the helper you are about to call. A script imports them as `from musiclib.builder import Song` or `from musiclib import expression`, with the skill's `scripts` folder on its path, as the script `studio.py start` writes does. `musiclib.blocks` (a drum groove, a bass line or an accompaniment as notes to start from) is on [compose-helpers-blocks.md](compose-helpers-blocks.md).

These pages are written from the docstrings in `scripts/musiclib/` (the repository's `tests/helpers_reference.py`), so they say what the code says.

- `musiclib.builder`: [`Song`](#buildersong), [`Song.section`](#buildersongsection), [`Song.part`](#buildersongpart), [`Song.harmony`](#buildersongharmony), [`Song.changes`](#buildersongchanges), [`Song.chord_at`](#buildersongchord_at), [`Song.decisions_from`](#buildersongdecisions_from), [`Song.answer`](#buildersonganswer), [`Song.pin`](#buildersongpin), [`Song.validated`](#buildersongvalidated), [`Song.save`](#buildersongsave), [`Part`](#builderpart), [`Part.note`](#builderpartnote), [`Part.chord`](#builderpartchord), [`Part.fret`](#builderpartfret), [`Part.shape`](#builderpartshape), [`Part.playable`](#builderpartplayable), [`pitch_of`](#builderpitch_of), [`name`](#buildername)
- `musiclib.expression`: [`apply`](#expressionapply), [`swell`](#expressionswell)
- `musiclib.voicing`: [`voice_lead`](#voicingvoice_lead), [`chord_tones`](#voicingchord_tones), [`GivenUp`](#voicinggivenup)
- `musiclib.harmony`: [`parse`](#harmonyparse)
- `musiclib.plugins`: [`call`](#pluginscall)
- `musiclib.clips`: [`clip`](#clipsclip)

## `musiclib.builder`

The song, its parts and their notes: what `compose.py` from `studio.py start` is written on ([commands.md](commands.md#writing-with-the-builder)).

The bookkeeping of a composition script: a song with its clock and sections; parts that take their
instrument from the configured banks (`studio.py instruments`), so that bank, program and keys are not guessed; notes
placed by bar and beat, each with a stable id and its performance entry made on the spot and checked against its
part's range as it is written; and a save that validates.  It composes nothing: every note, chord, line and groove is
the script's (musiclib.blocks stays the opt-in for grooves).  The project file stays the source of truth: anything the
builder does not cover is written into `song.project` (plan, style, association, decisions, loop, a changed mix:
schema.md), and old projects and scripts work as they did.  A new song's mix is the bus chain with rules 2 at -14 LUFS.

The six published examples each re-implemented this in 358 to 1,219 lines (track dictionaries, note ids, a
performance entry per note), and in our tests of 0.7 the fields agents guessed (about 10 failures) and their notes
outside a range (7) arose there (a guardrail at the moment of writing: SWE-agent, Yang et al. 2024).

    from musiclib.builder import Song
    song = Song('Harbour Lights', bars=16, tempo=96, config='config.json')
    song.section('verse', 8, 'the tune alone')
    song.section('chorus', 8, 'the tune with the band')
    piano = song.part('piano', 'harmony', 'piano_salamander 0:0')    # bank and patch, or words: 'salamander'
    piano.chord(1, 1, ['C3', 'E3', 'G3'], 4, velocity=64)
    lead = song.part('lead', 'melody', 'iowa_winds 0:73')   # the alto flute: words must find one preset
    lead.note(1, 2, 'E5', 1.5)                         # bar 1, beat 2, for a beat and a half
    song.save('song.json')

Bars and beats are counted from 1, as players count them; a beat is a quarter note, as everywhere in the project, so
a bar of 6/8 holds beats 1 to 3.5.  A pitch is a MIDI number or a name (C4 is 60, F#3, Bb2).

### `builder.Song`

```python
Song(title, bars, tempo=120, meter=(4, 4), tail_seconds=4, config=None, meters=None, characters=None, **fields)
```

A project being written: `song.project` is the dictionary saved.

`bars` is the piece's length in bars.  `tempo` is one quarter-note BPM, or a list of [beat, BPM] points from beat 0.
`meter` is (beats, unit), and `tail_seconds` the time kept after the last bar.  `config` is the renderer
configuration, by its path: with it a part's `instrument` is found in the configured banks and the project is
validated with the plugins it enables.  (The dictionary read from it serves the plugins and `vary`; a bank lookup
needs the path, which the banks' own paths are read from.)  `meters` changes the meter by bar, as
(bar, (beats, unit)) pairs in whole numbers, bar 1 taking `meter` unless a pair names it:
meters=[(9, (7, 8)), (10, (4, 4))].  `characters` is 'auto' in the script `studio.py start` writes, and is left as
written.  Any other field of the project may be given by name (brief=..., style=...) or written into
`song.project` before the save.  The mix starts as the bus chain with rules 2 at -14 LUFS.

### `builder.Song.section`

```python
song.section(ident, bars, intent=None)
```

The next section, from where the one before it ends.

### `builder.Song.part`

```python
song.part(ident, role, instrument=None, engine=None, keys=None, mix=None, performance=None, vary=None, **fields)
```

A part.  `instrument`, for a SoundFont part: "<bank> <bank number>:<program>" or words that find one preset in
the configured banks (studio.py instruments): the part plays it (`soundfont`, `patch`), exports its program
(`program`, the authored General MIDI one: an export leaves `patch` out, schema-sounds.md), and its notes must fall on
keys it gives a sample (for a part with a `key_map`, a kit not on General MIDI's keys, the keys they are moved to).  Another engine is named with its own fields (engine='surge', surge={'preset': ...}), its
keys given as (lowest, highest) where they matter.  `mix` adds to a level of -24 dBFS and a reverb send of
-20 dB, so the project renders as it stands.  `vary` ('bass', 'guitar_distorted', 'guitar_clean', 'kit',
'piano'): where the part names no preset (`instrument`, or the fields `soundfont` or `patch`), the piece's own among
the presets the guides give as equivalents for the style that governs the project's timbre (musiclib/variety.py),
drawn from the title and this id, and with or without one a small colour (`mix.eq` on three bands) unless `mix`
gives an EQ; for a piano the first that is installed of the Salamander, the Steinway and the setup's General MIDI
piano, in lo-fi an upright where one is installed, with the decision review asks for.

### `builder.Song.harmony`

```python
song.harmony(bar, beat, symbol)
```

A chord of the piece's harmony, from this bar and beat (counted from 1, as notes are) until the next one
written.  It goes into the project's `harmony`, which review reads the pitched parts' notes against;
`changes()` and `chord_at()` give it back, so that every part is written from this one list.  A symbol is a
root, a quality review knows (C, Cm, C7, Cmaj7, Cm7b5, Csus4, C6/9 and the rest of musiclib/harmony.py) and,
after a slash, a bass: one it cannot read is refused here.  It is stored without spaces round it.

### `builder.Song.changes`

```python
song.changes()
```

The harmony in order, each chord as (bar, beat, symbol, beats): where it begins, counted from 1, and how many
beats it lasts, to the next chord or to the piece's end.  What a part's own loop reads; the symbols alone
([s for _, _, s, _ in song.changes()]) are what musiclib.voicing.voice_lead takes.

### `builder.Song.chord_at`

```python
song.chord_at(bar, beat)
```

The symbol of the chord sounding at this bar and beat, or None before the first chord.

### `builder.Song.decisions_from`

```python
song.decisions_from(path='decisions.md')
```

Add the decisions written in a plain-text file: each paragraph, the lines between blank lines
joined by spaces, is one decision, its text kept as written (quotes, apostrophes and backslashes need no escaping,
which a decision written into the script's source did: a test piece lost three runs to an apostrophe).  A
paragraph that begins with a review question's identifier, a colon and a space answers that question.  A path
that is not absolute is read beside the script that calls this, else in the working folder.  Returns how many
were added.

### `builder.Song.answer`

```python
song.answer(question_id, text)
```

Answer a review question (its identifier as review lists it) with a decision, written from Python without
building source text: "<question_id>: <text>".

### `builder.Song.pin`

```python
song.pin(name, version, manifest_sha256, source=None, commit=None, folder=None)
```

Declare the version of a plugin this piece uses: the line `studio.py plugin list` prints for an
enabled plugin.  The script declares its pins, so a run of it keeps them (a pin kept only in the earlier song.json was
lost when the script built a fresh project); save writes `plugins` from these.  One save moves a pin, and says
so: with a configuration (Song(..., config=...)) that enables another usable version of a plugin whose synth
presets the piece plays, song.json records that version and its patches, and save warns with the line that keeps
the script in step.  Any other change of a pin is an edit of this line.

### `builder.Song.validated`

```python
song.validated()
```

validate's summary of the project, its plugin references read by what the script has: with a configuration
(Song(..., config=...)) the snapshot of its enabled plugins, each reference resolved and its pin checked; without
one, each reference needs a declared pin (song.pin) and the plugin's data is left to the next command that takes
the configuration.

### `builder.Song.save`

```python
song.save(path)
```

Validate the project and write it (over an earlier one of the same script); returns validate's summary.  Where
no file is there yet, it is made only while the name stays free: a file put there meanwhile is never replaced
(files.publish_new).  With START_SAVE set (start set it for its run of compose.py before 0.10, which saves its skeleton
itself) nothing there is the script's own: a song.json there was made by something else.  The flag alone decides, not a
comparison of resolved paths, which a link swapped for a file between the two resolutions defeated:
start's skeleton saves one file.

### `builder.Part`

```python
part = song.part(...)
```

A part's notes, written by bar and beat.  `keys`: the keys its preset gives a sample, or None (no preset).
`track` is the part's own dictionary in the project (its `notes`, `performance` and `mix`), there to read or change.

### `builder.Part.note`

```python
part.note(bar, beat, pitch, beats, velocity=80, gate=None, timing_ms=None, id=None, **fields)
```

One note at `bar` and `beat` (from 1), `beats` long; its id is returned: `id` where given (a revision keeps
a moved note's id so), else one made from the part, bar, beat and pitch.  A second hit on a drum key at one
moment joins the first: the first's id is returned, with the louder hit's velocity, length and timing.  A note's
performance entry is made with it; `fields` are the note's own (phrase, articulation, comment), not its place.

### `builder.Part.chord`

```python
part.chord(bar, beat, pitches, beats, velocity=80, **kw)
```

Notes struck together; their ids are returned.

### `builder.Part.fret`

```python
part.fret(bar, beat, string, fret, beats, velocity=80, mute=None, **kw)
```

One note of a part played by string (the part made with `strings=[...]`, the open pitches from low to high):
`string` as players count (1 the highest), `fret` 0 for the open string; `mute` "palm" or "dead".  Its id is
returned.

### `builder.Part.shape`

```python
part.shape(bar, beat, frets, beats, velocity=80, mute=None, **kw)
```

Notes struck together on a part played by string: `frets` is (string, fret) pairs, as a chord box or a
tablature column gives them; their ids are returned.

### `builder.Part.playable`

```python
part.playable
```

The keys this part can sound: inside its `range` and reaching a sample (through its key_map) where
the preset's samples are known; what `note` checks each note against.  voice_lead(..., playable=part.playable).

### `builder.pitch_of`

```python
builder.pitch_of(value, where='pitch')
```

A MIDI pitch from a number or a name (A-G, an optional # or b, an octave: C-1 is 0, G9 is 127): pitch_of('F#3') is 54.
`where` names the value in an error (two test pieces' agents met it required and unnamed).

### `builder.name`

```python
builder.name(pitch)
```

The name of a MIDI pitch, as pitch_of reads it back: name(60) is 'C4', name(54) is 'F#3'.

## `musiclib.expression`

The performance written after the notes: timing, velocity and gate as players shape them ([performance-and-mix.md](performance-and-mix.md)).

### `expression.apply`

```python
expression.apply(project, overrides=None, seed=1, drift='notes', keep=None)
```

Shape every part's performance (the module's notes say how).  `keep` (musiclib/keep.py) is the
previous song, or the path of its file: under version 2 a note whose own digest and phrase digest are the previous
song's keeps its velocity, timing and gate, the neighbours on its key are checked as played, and the report says
what was kept and released.  Without it the shaping is 0.11's, draws and all.

### `expression.swell`

```python
expression.swell(track, depth)
```

Bow-like CC11 arc inside every held chord (1.5 beats or longer) on top of the part's existing CC11
curve: in a little below it, up past it at 40%, easing back near the end.  Linear CC mode is required.

## `musiclib.voicing`

Chords voiced so that the voices move little and are spaced as arrangers space them ([development-and-groove.md](development-and-groove.md)).

### `voicing.voice_lead`

```python
voicing.voice_lead(symbols, voices=4, low=48, high=79, start=None, ceilings=None, avoid_parallels=False, max_gap=12, against=None, keep_root=False, thin=False, playable=None, relax=False, notes=None)
```

One voicing per chord symbol (a list of MIDI pitches, low to high), chosen across the whole progression to move
as little as possible.  `start` is a voicing to begin near; `ceilings` gives, per chord, a highest pitch the voices
may reach (under a melody, say) or None; `against` gives, per chord, the pitches other parts sound with it;
`keep_root` (True, or one value per chord) keeps the root where no bass part plays it; `thin` takes fewer voices than a
chord's essential tones (chord_tones).  See the module notes for the
spacing, omissions and costs.

`playable` (part.playable from the builder) keeps every candidate on keys the part can sound, inside both bounds
and each chord's ceiling, so a voicing never holds a key the builder refuses.  `relax` (it needs `playable`) lowers
the floor a semitone at a time, down to the lowest playable key, where no voicing fits; what it lowered goes to
`notes` (a list) where one is given.  When nothing fits, a ValueError names the chord, the voices, the range tried
and the keys.  Without them, 0.11's results.

### `voicing.chord_tones`

```python
voicing.chord_tones(symbol, voices, rotation=0, omit=0, exclude=(), keep_root=False, thin=False)
```

The pitch classes one chord gives `voices` voices, with the omissions or doublings above; `rotation` starts the
doublings further down their order (the fifth instead of the root, say), `omit` leaves out that many more tones in
the same order, `exclude` leaves out the tones with these pitch classes first, and `keep_root` never leaves out the
root (where no bass part plays it).  With too few voices for the tones the chord cannot do without, it is refused
unless `thin`: then those that name it come first.  The pitch classes come in the order the omissions rank them, not
root first: parse(symbol)['root'] gives the root (a checkpoint piece of 0.12 took the first for it).

### `voicing.GivenUp`

```python
voicing.GivenUp
```

A chord's range left no voicing that keeps the spacing rules, and one that breaks them was taken.

## `musiclib.harmony`

Chord symbols as `song.harmony` and `review` read them.

### `harmony.parse`

```python
harmony.parse(symbol, transpose=0)
```

'F#m7/A' -> {'root': 6, 'bass': 9, 'pcs': {...}, 'quality': 'm7'}; None when the quality is unknown.  `pcs`
includes a slash bass; QUALITIES[quality] gives the chord's own intervals above the root.  A slash starts a bass
only before a note name, so the quality 6/9 keeps its slash (C6/9, C6/9/E; it was read as a bass of 9 and refused).

### Values `musiclib.harmony` takes by name

| Name | For | Values |
|---|---|---|
| `harmony.QUALITIES` | the chord qualities a symbol may name after its root (`C`, `Cm7`, `C6/9`); a slash and a note name add a bass | none (a major triad), `maj`, `M`, `m`, `min`, `-`, `5`, `6`, `m6`, `7`, `maj7`, `M7`, `m7`, `min7`, `-7`, `mMaj7`, `mmaj7`, `9`, `maj9`, `M9`, `m9`, `add9`, `madd9`, `6/9`, `69`, `11`, `m11`, `13`, `maj13`, `m13`, `sus2`, `sus4`, `sus`, `7sus4`, `7sus`, `9sus4`, `dim`, `o`, `dim7`, `o7`, `m7b5`, `ø`, `ø7`, `aug`, `+`, `7#5`, `+7`, `7b5`, `7b9`, `7#9`, `7#11`, `maj7#11`, `7b13`, `9#11`, `maj9#11`, `maj13#11`, `6/9#11`, `69#11`, `13sus`, `13sus4` |

## `musiclib.plugins`

A plugin's function a composition script calls, where the user enabled its code ([plugins.md](plugins.md)); the module's other names are the plugin interface's own working parts.

### `plugins.call`

```python
plugins.call(plugin, function, /, config=None, **args)
```

Run a plugin's function for a composition script and return what it returned, checked as a block's result is
({'notes': [{'on', 'duration', 'pitch', 'velocity'}], 'record': {...}}, which blocks.add takes); the record names
the plugin, its version and the function.  The plugin is the one the configuration enables with its `functions` use
(plugin enable --code, on the user's word); it runs through the skill's runner (musiclib/pluginrun.py) in a
process of its own, so nothing of it is imported into the script's (an import would write bytecode into its folder,
whose files are checked by their hashes).  The script pins nothing by this: the notes, once added to a part, are
saved in its score, and the render needs no plugin for them.  `args` are the function's, each by its name, as its
declaration types them.

## `musiclib.clips`

A clip of an audio file for a part that plays audio files ([schema-sounds.md](schema-sounds.md)); the module's other names are the engine's own working parts.

### `clips.clip`

```python
clips.clip(folder, file, bar=None, beat=1, seconds=None, **edits)
```

A clip for a clips part (song.part(id, role, engine='clips', clips=[...])): the file `file`, a path inside
`folder` (the project's, the composition script's own: Path(__file__).parent) with "/" between its folders, its
SHA-256 read from the file as it is now; placed at `bar` and `beat` (from 1, on the played clock) or at `seconds`;
with `gain_db`, `fade_in`, `fade_out` (seconds), `trim` ([start, end] seconds of the file) and `loop` ({"until":
{"bar": n, "beat": b}}) as given.  Copy the file into the project first (clips/ is the guide's name).

## Sources

The works cited here by author and year are listed in full in [sources.md](sources.md#compose-helpersmd).
