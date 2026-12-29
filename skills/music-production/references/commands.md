# Commands in full

Read this for a command SKILL.md does not show, an option it leaves out, or what a command writes and keeps.

- `scripts/studio.py` is the entry point: resolve its absolute path from the skill's folder and do not assume the working directory.
- Every command also answers `--help` with an example.
- Where `--config` is left out, round, render, audition, instruments, video, doctor and start take the file the environment variable `MUSIC_SKILL_CONFIG` names (an absolute path) and say so on stderr ([setup.md](setup.md#where-later-sessions-find-the-configuration)).

Contents: [Every command](#every-command) · [What each is for](#what-each-is-for) · [Errors, new paths, long runs](#errors-new-paths-long-runs) · [A composition script that fails](#a-composition-script-that-fails) · [A second final render](#a-second-final-render) · [What a render writes](#what-a-render-writes) · [The cache](#the-cache) · [What compare reports](#what-compare-reports) · [Writing with the builder](#writing-with-the-builder) · [Choosing sounds](#choosing-sounds) · [Choosing a part's processing](#choosing-a-parts-processing) · [Showing the piece: video and still](#showing-the-piece-video-and-still) · [clean](#clean)

## Every command

```text
python <skill>/scripts/studio.py doctor   --config <config.json>
python <skill>/scripts/studio.py start    <project> --title "<title>" --tempo 96 --section verse:8 --section chorus:8 --part "piano harmony piano_salamander 0:0" --part "lead melody iowa_winds 0:73" --part "pad harmony surge:<catalog id>" --part "chip melody synth:chip_pulse25" --config <config.json>   # compose.py and the song.json it writes; --part "<id> <role> <words that find its preset>", as instruments takes them; --meter 6/8
python <skill>/scripts/studio.py words    <project>   # the piece's twelve words, drawn once; --own "a, b, c" for the user's own, --none "<why>" for none
python <skill>/scripts/studio.py round    <project>/song.json --config <config.json> --output <project>/r1
python <skill>/scripts/studio.py round    <project>/song.json --config <config.json> --output <project>/r2 --previous <project>/r1 --clip <project>/r1_r2.mp3
python <skill>/scripts/studio.py render   <project>/song.json --config <config.json> --output <project>/final
python <skill>/scripts/studio.py clean    <project> --keep <project>/final --keep <project>/<last round>   # lists what would go; a --keep for each that stays: the final, the last round where there is one, an earlier delivery until the new one is heard
python <skill>/scripts/studio.py clean    <project> --keep <project>/final --keep <project>/<last round> --remove   # once that list is right
python <skill>/scripts/studio.py validate <project>/song.json
python <skill>/scripts/studio.py review   <project>/song.json --output <project>/review_a --config <config.json>
python <skill>/scripts/studio.py analyze  <project>/r2 --span chorus:17-24 --reference <recording>.wav --config <config.json> --output <project>/r2/against_recording.json
python <skill>/scripts/studio.py compare  <project>/r2 <project>/final --clip <project>/r2_final.mp3 --config <config.json>
python <skill>/scripts/studio.py profile  <project>/song.json --output <project>/profile_r2.json --config <config.json>   # --config where the project names a plugin
python <skill>/scripts/studio.py sounds   --role pad --character warm,slow --seed <piece seed>   # one line a patch; --without "decays,level swings": leave those out (quoted: a word holds a space); --centroid 600-900 --attack 0.1-0.3: by measured range; --id <id>: one patch's controls and figures (with --json, every figure); --config <config.json>: an enabled plugin's own patches searched with the catalog's, and --source <plugin> that plugin's alone (0.18)
python <skill>/scripts/studio.py effects  --role bass --style rock/punk --seed <piece seed>   # one line a tool for the part, the style's documented ones first, the last `nothing`; --kind colour, --character warm,tape, --all; --describe <id>: a fragment that validates, the controls (the skill's own tools: the schema page that gives their fields), the fallback and the sources
python <skill>/scripts/studio.py vocabulary --style rock/punk --seed <piece seed>   # the style's writing vocabulary (0.12): progressions, cadences, voicings, devices, textures, rhythms, each documented with its pages or the skill's choice, in the seed's order spread over their functions; --function lift, --kind cadence, --limit 1-50; a family without entries says so, with the gaps its sources left
python <skill>/scripts/studio.py instruments viola --config <config.json>   # a preset's bank and program, the keys its samples cover, its layers
python <skill>/scripts/studio.py audition <project>/song.json --track lead --sounds surge:smooth_lead,synth:supersaw_lead --bars 21-24 --output <project>/audition_lead --config <config.json>
python <skill>/scripts/studio.py revise   <project>/song.json --track piano --note piano_b004_n003 --pitch 74 --output <project>/song_r2.json
python <skill>/scripts/studio.py export-midi <project>/song.json --output <project>/song.mid
python <skill>/scripts/studio.py add-soundfont --config <config.json> --path <bank>.sf2 --name <name> --license "<its licence>" --source "<where from>" --version <v> --output <new config.json>
python <skill>/scripts/studio.py configure --fluidsynth <exe> --ffmpeg <exe> --soundfont <bank>.sf2 --output <new config.json>
python <skill>/scripts/studio.py install <id> --runtime <folder> --config <config.json> --output <new config.json>   # 0.14: an item of the trusted list; --yes installs it, only on the user's word
python <skill>/scripts/studio.py add-vst3 --path <plugin.vst3> [--executable Contents/x86_64-win/<name>.vst3] --name <name> --license "<its licence>" --source "<where from>" --config <config.json> --output <new config.json>   # 0.14: a VST3 instrument or effect you installed (a bundle folder takes --executable, the binary inside it: Contents/x86_64-linux/<name>.so on Linux, Contents/MacOS/<name> on macOS); loads nothing
python <skill>/scripts/studio.py vst3 setup <name> --project <project>/song.json --part <id> [--slot <n>] --sound "<label>" --config <config.json> [--window | --preset <file> | --param NAME=VALUE]   # its sound (an effect: --slot), saved as a state; prints the line for compose.py
python <skill>/scripts/studio.py vst3 params <name> --config <config.json> [--project <project>/song.json --part <id> [--slot <n>]] [--find <text>]   # 0.14: every parameter, what it shows and what it takes, as --param reads them
python <skill>/scripts/studio.py vst3 check <name> --project <project>/song.json --part <id> --config <config.json> [--slot <n>] [--profiles <folder>]   # 0.14: the plugin's sound measured with probes; writes its profile (give review and round the same --profiles)
python <skill>/scripts/studio.py add-tool sfizz --path <sfizz_render> --config <config.json> --output <new config.json>   # 0.14: the sfizz_render you installed, by its hash; runs nothing
python <skill>/scripts/studio.py add-sfz --config <config.json> --root <library folder> --main <Programs/x.sfz> --name <name> --license "<its licence>" --source "<where from>" --output <new config.json>   # an SFZ instrument for engine sfizz (--replace registers a configured name again)
python <skill>/scripts/studio.py still <project>/final --at 42 --output <project>/roll_42.png   # the piano roll at one moment (Pillow)
python <skill>/scripts/studio.py video <project>/final --output <project>/roll.webm --config <config.json>   # the roll scrolling under the master; --mp4 for H.264
python <skill>/scripts/studio.py inspect-midi <file>.mid   # a MIDI file's division, tracks, notes, and notes left open or closed twice
python <skill>/scripts/excerpt.py <project>/song.json --first-bar 17 --bars 8 --output <project>/passage.json --config <config.json>
python <skill>/scripts/studio.py plugin list --config <config.json>   # installed and enabled plugins, their guides, each one's song.pin(...) line and problems (plugins.md)
python <skill>/scripts/studio.py plugin add https://github.com/<owner>/<repo>@<commit> --config <config.json> --output <new config.json>   # shows the manifest; --yes installs it, only on the user's word
python <skill>/scripts/studio.py plugin add https://github.com/<owner>/<repo>@<tag> [--folder <folder>] --config <config.json> --output <new config.json>   # 0.18: a tag is previewed only; its last line installs the commit it names, where the plugin's needs are met (said in words instead where a path holds a quote or a character the console cannot print)
python <skill>/scripts/studio.py plugin check <plugin folder>   # an author's check of a plugin before publishing it; --write-files writes its hashes first
python <skill>/scripts/studio.py plugin fetch <plugin> <bank> --config <config.json> --output <new config.json>   # 0.18: a plugin's bank recipe; --yes downloads and installs it, only on the user's word
python <skill>/scripts/studio.py plugin measure <plugin folder> --config <config.json>   # 0.18: an author measures the plugin's own Surge XT patches as the catalog's were (Surge XT configured)
python <skill>/scripts/selfcheck.py --work <new empty folder> --config <config.json>
```

Plugins (0.14, [plugins.md](plugins.md)): `plugin add`, `list`, `enable`, `disable`, `remove`, `pin` and `check`; every one that changes something writes a new configuration (or, `pin`, a new project file).

- `validate`, `effects`, `vocabulary`, `revise`, `profile` and `excerpt.py` take `--config` to read a configuration's plugins, where the project or an option names one (the file `MUSIC_SKILL_CONFIG` names otherwise); a command's own use of `--config` is unchanged: `export-midi` writes the played performance only where `--config` is given.
- `start --style <entry>` writes the piece's style, a core entry or a plugin's.
- `start --lineup <plugin>:<id>` (0.18, with `--config`) takes a plugin's line-up as the first `--part` lines, each `--part` given replacing the one of its id or added after; the result is the same as those lines given by hand, and the line-up's plugin is not pinned (a part naming its preset pins it, as `--part` does).
- `validate --json` prints the same one document as `validate`.

## What each is for

`round` is the way to revise: one call per round, with one report. It validates the project, reviews the score with the configuration (so notes far from their samples are found), renders a draft (the same audio as a full render from the same cache; `mix.chain` is `"bus"` for a finished mix), analyzes it (`--reference` for a recording to hold it against, `--span` for a passage) and compares it with the previous round, printing each step's summary.

The other commands do what a round does not:

- `validate` and `review` check a project before anything is rendered;
- `render` makes the full render to deliver (`--draft` for a draft outside a round);
- `analyze` measures a render again, against another reference or passage;
- `compare` takes any two renders or rounds, with `--clip` for the user and `--differences <new folder>` for the change alone;
- `clean` frees the disk at the end, listing first and removing only with `--remove`.

What each prints:

- `review`, `render`, `analyze`, `compare` and `audition` print a short summary that ends with the file and the keys holding the full figures;
- `round` prints each step's summary as soon as the step is done, the render's with where its MP3 is, and ends with the next round's `--previous` (its figures are in the round's round.json), and `clean` prints what it would remove;
- `--json` prints the full JSON instead (for `round`, its round.json), and [outputs.md](outputs.md) lists the keys.

`audition` plays one part's passage on several sounds in turn, in the mix and at one loudness.

- A `soundfont:` alternative keeps the part's `mix.amp`: a guitar compared with a bank that is already an amplified sound is heard through the amp as well, so compare those with the amp off.
- `character:<words joined by />` plays the part's own preset with that character in place of any it had, its seed included; after a `soundfont:` sound, `+character=<words>` or `+character_file=<a .json file in the project's folder>` gives that sound one ([instrument-characters.md](instrument-characters.md)).

## Errors, new paths, long runs

- Errors go to stderr as `ERROR: ...` with exit code 2. A Python without NumPy is told so before any command runs, with exit code 1 ([setup.md](setup.md)).
- Outputs never overwrite: use a new folder for every round, render and review, and a new file for every revision and report. The one exception is your composition script, which writes `song.json` again each time it runs; `vst3 check` writes its profiles again too, and `vst3/` gains a state with each setup.
- Installing banks and rendering can take several minutes, and the selfcheck with a configuration about 40 minutes ([setup.md](setup.md#check-the-setup)); run them with a long timeout or in the background.
- `--resume` takes up the same project in an existing render folder that stopped, with an error or killed: its record and its journal prove every file the render had written or begun, the half-written go, and a file it cannot prove stops it, named (killed in the instant between making a new file and noting it, a render leaves that one file unproven).
- Parts render in parallel, one per processor up to 8 (`--jobs` sets the most), as many at once as the free memory holds by each part's measured needs; the result is the same for any number. A part that would need more memory than the machine has (a built-in synth note held for minutes) is refused before rendering, with the reason.

## A composition script that fails

A run of `compose.py` that fails leaves the old `song.json`, and every command then reads that one. So run the next command only if the script succeeded, and do not let a pipe hide its exit status:

```text
python compose.py && python <skill>/scripts/studio.py round song.json ...           # Bash; set -o pipefail where the script's output is piped
python compose.py; if ($LASTEXITCODE -eq 0) { python <skill>/scripts/studio.py round song.json ... }     # PowerShell
```

Where `compose.py` beside a `song.json` was saved after it, `validate`, `review`, `round`, `render`, `audition`, `profile`, `revise` and `export-midi` end with a note saying so (on stdout after a summary, on stderr where stdout is JSON). It compares file times, so a script that was only touched raises it too, and it never runs the script.

## A second final render

A render never writes over a folder. For a new final after a change, render to a new one (`--output <project>/final_2`) and keep the earlier until the new one has passed and the user has heard it; then `clean` with `--keep` on the one you deliver.

- `--resume` is only for the same project in a render that stopped; over a finished full render, `--resume --draft` stops and names the delivery files a draft would remove (master.flac, a loop's Ogg copies and layers), and `--replace-delivery` lets it remove them.

### A passage of a piece: `excerpt.py`, `audition` and `export-midi`

- A piece with `performance.version: 2` is cut from the copy it plays (its defaults read the sounds the configuration resolves), so `excerpt.py` takes `--config` for it and refuses it without; the passage carries `performance.prepared` (the authored passage beside it, the whole piece's record, which its render writes in `effective.json`, where it starts on the piece's tick grid and the round robin's last attacks before it), is played with no default applied again, and plays as those bars of the piece do, the conductor's line and the recordings a repeated note draws included. A passage of it, a solo and `revise` keep its written score with it.
- `audition` cuts each version so; a sound auditioned on a saved passage plays the part as written, with the defaults that sound takes and the piece's tempo for a Surge sound (a saved passage of a version-1 piece keeps no record of it: audition the bars from the piece).
- A saved passage holds only its bars, so a note the new sound's pedal would hold into them from before is not heard there, and the audition says so.
- On a part that takes the sustain pedal (a SoundFont part played forward, a Surge XT, sfizz or VST3 part, a part a plugin's instrument plays) a note the pedal holds across a cut is in the passage, re-attacked at the cut as a note held there is; the built-in synth takes no pedal. A saved passage of a version-1 piece keeps those notes as written notes, so a sound that takes no pedal auditioned on it plays them: audition the bars from the piece for such a sound.
- A note the cut moves onto its first beat (held across it, or played before it by its timing) draws its recording as in the piece.
- Each part's `level_dbfs` is reached from what it plays in the passage, so a part that is soft in those bars comes out louder there than in the whole piece: bars at velocity 35 that follow bars at 110 came out 14 dB louder on a built-in synth and 20 dB louder on the piano. A part around the one auditioned that would need more than 45 dB to come to its level there (a few very soft notes) keeps the level it was played at, much softer than in the piece. Judge a part's balance with the others, and a change of dynamics, in the whole render.
- Still, a passage is for comparing versions of the same bars, not for judging the final sound: it begins with what the cut gives it (a note held across the cut struck again there, no reverb or echo from before it), and near its first and last beats it may differ in small ways from those bars in the whole render, in cases its tests do not reach (which notes a pedal carries into it, which recording a repeated note draws, where the pedal lifts at its end). This is a known limit; hear the final sound in the whole render.
- `export-midi --config` writes the performance the render plays; without it, the authored one, which it says on stderr for a version-2 piece.
- A part that plays audio files (`clips`) is cut in played time: a clip the cut misses is left out, one it cuts into plays from the cut (its `trim` advanced; in a loop, the rest of that repeat, then whole periods; a fade as far as the piece had it, `fade_in_from` and `fade_out_to`), and the passage's own copy of each clip file is written beside it. A passage between a part's clips leaves that part silent; one where nothing sounds at all does not render, and says so. A compressed clip without a `trim` is cut by its length, which `excerpt.py` reads through `--config`'s FFmpeg. `export-midi` and the render's MIDI files leave such a part out and say so (it holds no notes).

## What a render writes

- A render writes `master.wav` (24-bit), `master.flac` (not in a draft), `preview.mp3`, `composition.mid` (performed), `score.mid` (notation timing), one MIDI per part in `midi/` (but for a part that plays audio files, which is in none of these), processed stems in `stems/` (each part before its bus and without the shared reverbs) and `report.json`.
- With `mix.chain` `"bus"`, `returns/` holds the buses that have parts and the reverb and delay returns in use, which add up to `premix.wav`, the mix before mastering, but for its first 5 ms, where the premix fades in from silence (not in a loop that begins at its first beat; the render's check reads from 10 ms on).
- A project with `loop` also gets `loop.wav`, `loop.ogg` (where the FFmpeg has the libvorbis encoder) and `loop.json`: the loop with the tail folded back from its start, the loop points written into both files and a cue point per section into the WAV. With `loop.layers`, every layer also comes as its own loop in `layers/`; a draft leaves out the Ogg copies and the layers, and the check that the MP3 decodes to the master's loudness.
- Beside them the render keeps records of its own:
  - `project.json` (the project it rendered; the audio files a `clips` part names stay beside the piece's own project file),
  - `effective.json` (a version-2 render's performance),
  - `stem_receipts.json`,
  - `midi_routing.json` (the port, channel, program and bank each part's MIDI used),
  - `plugin_patches.json` (where a plugin's presets played: the patches they played),
  - `vst3/` (the states its VST3 parts and slots played),
  - `clip_spans.json` (where a part plays audio files: each clip's start and end in seconds, `cut` where the render ends more than a millisecond before the clip does, and its file's name, which `analyze`, `still` and `video` read; they open no clip file), and in `report.json` `midi_left_out`, the parts the MIDI files leave out,
  - `bus_level_change_db.json` and in `returns/` each generated space's impulse response (`<space>_ir.wav`, all four),
  - the mix before mastering (`premaster.wav`, or in a bus-chain render `premix.wav`, `master_input.wav` (where the mix's own wow and flutter or `mono_below_hz` acts: the copy the master chain reads, so `premix.wav` stays the sum) and, after the master chain and before the delivery gain and limiter, `mixed.wav`)
  - with `mix.filtergraph.txt` (FFmpeg's graph of the mix), `render_input.json`, `files.json` and `logs/` (where a part plays a code plugin's instrument or effects, also the plugin's log of each run, `<part>.plugin_engine.<n>.log` and `<part>.plugin_fx.<slot>.<n>.log`, and the synthesis MIDI file the instrument was given, `<part>.plugin_events.mid`).
- Stems, returns and the premix are 32-bit float WAV, which Python's `wave` module refuses: a script of yours reads them with `samples, info = musiclib.audio.read_wav(path)` (the rate is `info['sample_rate']`).

## The cache

- The raw synthesis cache is keyed by notes, performance, instrument, the clock (bars, meter, the tempo as played and `tail_seconds`) and dependency hashes, so a mix edit reuses every part, and an edit to notes synthesizes their part again and reuses the others while their performance and the tempo as played stay the same. In a version-2 piece an edit to the notes the conductor reads (the lead's) can move its tempo line, and then every part is synthesized again, as with another `clock.tail_seconds`. To change such a note and move nothing else, render a copy of the project that keeps the earlier timing: its `clock.tempo` is the `clock.tempo_played` of the earlier render's `effective.json` (a tempo map takes 2,048 points at most), and its `performance.off` names `tempo`. The other parts then start and end their notes where they did.
- Each cache entry also keeps the part's processed stem, which the next render copies while nothing it depends on has changed (its mix but its sends and bus, the song's length, the part a duck follows), as a DAW plays a frozen track.
- A part whose Surge XT Effects chain does not render the same to the sample each time (Tape, an effect set to vary: [processing.md](processing.md#effects-that-render-otherwise-each-time)) keeps that chain's output in its entry too, about 23 MB a minute of the piece, so its headphone version and later renders play one take.
- The skill's own code is in these keys as Python parses it. An edit of a comment, a docstring or a layout reuses everything; an edit of the code that makes a part synthesizes it again, and an edit of any other module of `musiclib` processes the stems again. A new version of the skill can so make a piece's parts again, once: sampled parts and the built-in engines come out as they were, a Surge XT part and an effect that varies as new takes.
- Every render mixes all the parts again, so the shared reverbs, their tails and the master follow the change.
- Renders of one piece may run at once: a part holds its cache entry while it is made, and the other render waits for it.

## What compare reports

`compare` reports what changed between two renders: the project's edits (but not those of its `decisions`, its `revision_history`, a part's `name`, a clip's `comment` or another `file` name for the same recording), the parts synthesized again, and per stem, bus, return, premix and master whether it is identical, its overall level change (the one gain that best matches the later file to the earlier: none where no gain matches most of what both play, as in a part rewritten; where a part's audio changed throughout, as a varying sound's new take, the gain moves with it, so read it beside the masters' loudness) and the passages (bar:beat) where it differs.

- In a file that mixes parts, a passage that only follows a part's overall level change (a part's level is set from its loudness, so one new note moves it a little) is marked `follows_part_levels`.
- A part's own stem with no overall level (much of it rewritten) shows its untouched bars as changed as well, since its level moved with the rewrite: the part's `gain_db` in the two renders' `stem_receipts.json` gives the move ([outputs.md](outputs.md)).
- It does not judge the sound.
- An edit inside a list or an object is named down to what changed in it (`piano mix: surge_fx[0].params.degrade_depth 40 -> 60`).
- A part whose Surge XT Effects chain is set to vary and which was played anew, its take not kept from before, is named (`effects_played_anew`): part of its change is the effect's own, as a Surge XT part synthesized anew is a new take.
- A part processed from the same inputs into other samples is named too (`same_inputs_other_audio`).
- What makes a part be synthesized again is under [The cache](#the-cache): its notes, its performance and the clock, a changed `clock.tail_seconds` too, after which a Surge XT part is a new take.

So "only the intended parts and bars changed" allows for three things that follow from an edit: an overall level move of the changed part (and of what mixes it), a release or reverb ringing on past the edited bar, and a small level move of the master in every bar, since mastering sets its gain for the whole piece (the `premix` shows whether anything else moved).

## Writing with the builder

- `studio.py start` writes `compose.py` with the sections and parts: a part's sound named as `audition --sounds` names one (`surge:<id>`, `synth:<preset>`, `soundfont:<bank>:<bank number>:<program>`), a drum machine (`drum_synth`, `drum_synth:808`, `drum_synth:909`), what the configuration names (`vst3:<name>`, `sfizz:<name>`, and an enabled plugin's own instrument, `plugin:<plugin>:<instrument>`), or words that find a preset in the configured banks as `instruments` finds it.
- `musiclib.builder` keeps its books: notes placed by bar and beat (from 1; a beat is a quarter note), each with a stable id and its performance entry, checked against its part's keys as it is written, and a save that validates.
- `song.harmony(bar, beat, symbol)` writes the chords once, where `review` reads the pitched parts' notes against them; `song.changes()` gives them back in order as `(bar, beat, symbol, beats)` and `song.chord_at(bar, beat)` the chord at a place, so that every part is written from the one list (the symbols alone are what `voice_lead` takes).
- The builder starts the project's `mix` as the bus chain with `rules` 2 at -14 LUFS; the project's other fields (`plan`, `style`, `association`, `decisions`, `loop`, a changed `mix`) are written into `song.project` before `song.save()`, and the builder's methods are described in [compose-helpers.md](compose-helpers.md), which is written from the docstrings of `scripts/musiclib/builder.py` and the other helpers' modules.
- A part's own fields are given as it is made, each as [schema.md](schema.md) and its pages give it: `song.part('gtr', 'rhythm', 'fsbs_direct 0:0', mix={'amp': {'voice': 'edge', 'drive': 0.4}, 'surge_fx': [{'type': 'chorus', 'params': {'output_mix': 30}}]}, strings=['E2', 'A2', 'D3', 'G3', 'B3', 'E4'])`, its `mix` added to a level of -24 dBFS and a reverb send of -20 dB, and such a part played with `part.fret` and `part.shape` ([rock-and-metal.md](rock-and-metal.md)).
- `vary` gives a part the piece's own sound where the guides name equivalents (`'bass'`, `'guitar_distorted'`, `'guitar_clean'`, `'kit'`, `'piano'`; from 0.13): where the part names no preset (`instrument`, or the fields `soundfont` or `patch`), one of those presets for the style that governs the project's timbre (set `style=` in `Song(...)` first; a style that borrows `timbre` from another entry draws from that one), drawn from the title and the part's id among the banks configured, and with or without one a small colour (`mix.eq`, three bands within 1.5 dB) unless `mix` gives an EQ; a piano is the Salamander, the Steinway where only its bank is configured, and with neither of them the General MIDI piano of the bank the setup installs, except in lo-fi, where one of the uprights whose bank is configured is drawn, if there is one, and the decision review's piano question asks for is written with it (scripts/musiclib/variety.py lists the equivalents and the guides that name them); `musiclib.expression.apply` takes `song.project`, before `song.save()`.
- A note's id comes from the part, bar, beat and pitch; `part.note(..., id=...)` keeps the id of a note you move.
- A script of yours that reads a command's output (`score_review.json`, `analysis.json`, `report.json`, a round's record) takes the keys from [outputs.md](outputs.md), which gives each file's shape.
- A script that writes a song with the builder prints any name safely; one that does not calls `musiclib.files.escape_unprintable()` first, so that a character the console cannot encode (the `ø` of a chord quality on a Traditional Chinese Windows console) is printed as an escape.

## Choosing sounds

- Synth parts default to Surge XT where it is installed: `engine: "surge"` with a patch chosen for the part's need from its catalog of 3,008 patches (2,997 measured; the other 11 are silent on a plain note).
- `studio.py sounds` with the piece's `--seed` gives a shortlist spread over the range, of its own for each piece, and takes ranges of measured brightness and attack (`--centroid 600-900 --attack 0.1-0.3`) `--character steady` for a patch whose brightness measured the same in three playings, and `--without "level swings,brightness swings"` for one that does not swing while a note is held: a sound is designed by choosing it, since a patch's own controls rarely reach a target ([sound-selection.md](sound-selection.md), [electronic-sounds.md](electronic-sounds.md)).
- A patch flagged "may sound an octave over what is written" was read so by two measurements (the power on the written pitch's odd harmonics and a subharmonic summation) in five of six playings: write it an octave lower, or choose another.
- Where Surge is missing, the part plays its patch's built-in fallback by itself.
- Write a built-in preset only for what none of the fifty Surge XT patches plays (the 808's glide, the 303's sweep, chip waves, noise transitions) or where a render must repeat exactly; with the full patch set installed, `review --config` names the catalog patches whose designers named them for those sounds, to hear against the built-in.
- `studio.py audition` plays one part's passage on several sounds in turn, in the mix and at one loudness, so the choice is made by ear on the music itself. An enabled plugin's own instrument is one of them (`plugin:<plugin>:<instrument>`, 0.18), at the settings it plays with where none are given.

## Choosing a part's processing

- `studio.py effects` searches the processing catalog of 115 tools (the skill's own mix fields and effects, Surge XT Effects' nineteen types and the 75 Airwindows algorithms inside it) for one part: by `--role`, the project's `--style` (the tools its map documents for the role first, each row saying from which source), `--kind`, `--character`, and the piece's `--seed` (`musiclib.blocks.seed(title)`, as `sounds` takes it), which picks among the tools that fit, kind by kind, the skill's own, Surge's and Airwindows' in turn, the first rows too; the skill's own chorus, phaser, flanger, saturation and tape wobble, which stand in for the plugin's where Surge XT Effects is missing, take the last turn in their kind and come after the other rows of their group.
- Every row says where the tool goes and whether it needs Surge XT Effects; the last is always `nothing`.
- `--describe <id>` (or a Surge type's or an Airwindows algorithm's name alone) gives a fragment that validates, what to watch and the sources; for a Surge XT effect also every control with its unit, limits and default, the measures at its defaults and, where the skill has one, a tool of its own to fall back on; for the skill's own tools, the schema page that holds their fields. `--describe airwindows` lists the 75 by group, `--describe nothing` the dry choice.
- It reads no project and needs no configuration; with one (`--config`, or the file `MUSIC_SKILL_CONFIG` names) it names after its list the VST3 plugins the configuration has, for a part's `mix.vst3_fx` (in `--json`, `vst3_plugins`), as the catalog has no entry for them ([processing.md](processing.md#choosing-a-parts-treatment)).

## Showing the piece: video and still

- Where the user wants to show the piece: `studio.py video <final render> --output roll.webm --config <config>` makes the score a scrolling piano roll under the master (WebM, or `--mp4` for the widest playback; kept under 10 MB, the size GitHub takes, unless `--size-mb` says otherwise; where an encode comes out over, the command encodes again at a lower rate by itself), and `studio.py still` one frame of it.
- A part that plays audio files is drawn as its clips' spans, on a row of its own beneath the notes.
- Both need Pillow 10.1 or newer (`python -m pip install pillow`; `doctor` says whether it is there); the roll shows the notes as played, coloured by what each part does, every part named in the legend (in a large ensemble, the names that do not fit are counted as "+N more").
- The video takes minutes (two passes over every frame: on a desktop machine about as long as the piece plays) and prints only when it is done, so run it where a long command can finish, in the background if commands are timed.

## clean

- `studio.py clean <project> --keep <final render> --keep <last round>` (the final alone where the piece had no round) lists the piece's older renders, rounds, standalone `review` folders and audition caches and the cache entries those do not use; check the list, then run it again with `--remove`.
- It removes only what the tools made for that piece, by the records they wrote, never follows a link, and leaves alone a folder a render, round or audition is still working in. It never removes a file that a clip of a project of yours in that folder names, nor a cache entry that holds one.
- Of the cache it takes only the piece's own, beside the kept render or round or inside one of the piece's folders that goes, and no entry a render that stays still plays (an entry never goes with the folder holding it); it stops, removing nothing, if a kept render's `stem_receipts.json` does not name every part.
- A review can be made again with one command, so it is not kept unless a note of yours is in its folder. A finished audition keeps its `audition.mp3` and `audition.json` (the listing names the MP3; the record stays with it); a `--clip` MP3 saved outside a round stays too.
- Past 20 entries the list says how many more; `--json` lists every one.
