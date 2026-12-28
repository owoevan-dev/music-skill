# Project schema: the mix beyond levels

One page of the project schema; [schema.md](schema.md) holds what every project has and names the other pages: the mix's `chain`, `rules` and `target_lufs`, and a part's level, pan, EQ, sends and automation are there. Here: the other fields of the project's `mix` and of a part's `mix`. How to choose and set them: [performance-and-mix.md](performance-and-mix.md) for the chain and the master, [processing.md](processing.md) for a part's treatment.

| In the project's `mix` | For |
|---|---|
| [`rules`](#rules) | what version 2 changes |
| [`c80_db`](#c80_db) | how clear or how reverberant the mix is |
| [`dynamics`](#dynamics), [`range_lu`](#range_lu) | a wide master for orchestral and organ music |
| [`loudness`](#loudness), [`mono_below_hz`](#mono_below_hz-and-wow_flutter), [`wow_flutter`](#mono_below_hz-and-wow_flutter) | a loud master; a mono low end; a worn tape |
| [`headphones`](#headphones) | a version for headphones |
| [`peak_ceiling_db`, `max_limit_db`, `room_seconds`](#the-room-chains-fields) | the room chain |

| In a part's `mix` | For |
|---|---|
| [`bus`, `space`](#bus-and-space) | the bus the part mixes through and the reverb it sends to |
| [`depth_m`, `facing`](#depth_m-and-facing) | a place on a modelled stage |
| [`width`](#width) | how wide the part is |
| [`compressor`](#compressor), [`noise_gate`](#noise_gate) | dynamics |
| [`effects`](#effects) | chorus, phaser, bitcrush, tremolo, flanger |
| [`wow_flutter`, `filter_sweep`, `saturate`, `gate`, `delay`, `duck`](#production-tools) | the production tools |
| [`surge_fx`](#surge_fx), [`vst3_fx`](#vst3_fx), [`plugin_fx`](#plugin_fx) | Surge XT's effects and the Airwindows algorithms; VST3 effects; a code plugin's effects |
| [`amp`](#amp) | a guitar or bass amplifier |
| [`move`](#move), [`around`](#around) | a part that moves across the stereo image; its place in the headphone version |

## The project's mix

### `rules`

`rules`, 1 or 2 (bus chain only), is on [schema.md](schema.md#the-mix): a new piece takes 2. Version 2 changes four things, none from a measurement of the piece's audio ([performance-and-mix.md](performance-and-mix.md#the-rules-of-version-2-mixrules-2)): the lead bus's compressor takes its threshold from the lead's written level, so a quiet lead is compressed as deep as a loud one and the bus stays near the sum of its parts (within 0.4 dB on 20 of this skill's 21 test projects that compress it); the drum, bass and rhythm buses saturate at four times the sample rate; the master has one true-peak limiter, with no delay (a `"wide"` master has none: its one gain holds the peak); and the piece may ask how near it is heard (`c80_db`, next).

- The report's `buses.rules` and the render's summary say what was set.

### `c80_db`

With `rules: 2`, optional `c80_db` (−5 to 25): the clarity of the mix (C80: in the response the mix gives its parts, the energy within 80 ms of the direct sound over the energy after it, in dB, at mid frequencies).

- The spaces' returns move together by the one gain that gives the mix that clarity, however far from where the sends were written (30 dB at most). No gain takes a mix under the clarity of its space alone: +9.4 dB for `room`, −2.2 for `plate`, −6.3 for `hall`, −10.3 for `church` (measured on the skill's own responses).
- It is worked out from the project file and the spaces' impulse responses: each part counts by its `level_dbfs`, the time its notes (or its clips) sound and its send. That time is the time the part's renderer holds a note: a slur counts as the one note it sounds as, a mono synth line to the end of the note that owns the voice, a drum hit dropped by `key_map` not at all, and a part played backwards for its written spans.
- Some part must send to a reverb (`reverb_db`), or the project is refused.
- Barron (2013) recommends −2 to +2 dB for concert halls; a fughetta for harpsichord and strings written with the orchestral guide's starting sends has +16 dB, far on the clear side. The number compares the balance of early and late sound with a hall's and says nothing else of a hall.
- Which to ask for depends on the piece and where it will be heard: [orchestration.md](orchestration.md#how-near-the-orchestra-is-heard).
- `analyze` reports the mix's C80 whether or not the project asks one.

### `dynamics`

Bus chain only: `dynamics`, `"glue"` (the default) or `"wide"` for orchestral and organ music.

- With `"wide"` no bus compresses or saturates, the master keeps only its EQ, and one gain brings the mix to `target_lufs`, unless the true peak would then pass −1.2 dBTP (−2.2 above −14 LUFS): the master then stays quieter instead of being limited, by `mastering.peak_held_db` in the report.
- The report also gives the loudness range (`lra_lu`) of the mix and of the master.

### `range_lu`

With `dynamics: "wide"`, optional `range_lu` (3–30) brings the master's loudness range (EBU Tech 3342) down to that many LU by lifting the quieter passages, slowly and in proportion; passages at the 95th percentile of short-term loudness keep their level.

- `mastering.range` reports the range before and after and the largest lift.
- Not with `loop`, whose layers must add up to the master.

### `loudness`

Bus chain only: `loudness: "loud"` for dense electronic genres: a soft clipper computed at four times the rate rounds peaks before the delivery limiter and `target_lufs` may go up to −8 (not with `dynamics: "wide"`).

- The report's `mastering.limiting_db` gives, per section, how much level clipper and limiter took, and `analyze` warns past 3 dB.

### `mono_below_hz` and `wow_flutter`

Bus chain only, as `loudness` is.

- `mono_below_hz` (40–250) makes the premix mono below that frequency (a zero-phase high-pass on the side channel, 48 dB per octave).
- `wow_flutter` ([its fields](#production-tools)) wobbles the whole premix as a worn tape would, before `mono_below_hz`.

### `headphones`

Bus chain only: `headphones: true` also writes `headphones.wav` and `headphones.mp3`: the same piece with every part at a direction around the listener's head, for headphones ([performance-and-mix.md](performance-and-mix.md#a-headphone-version-mixheadphones)).

- The master and the stems are the files they are without it (the report gains `headphones`).
- `{"reflections": false}` in its place leaves out the room's first reflections; the reverb is the parts' own sends, as in the master, so a part without `reverb_db` has the reflections and no more.
- A part stands where its `pan` puts it (a pan of 1 is 70 degrees to the right) and follows its `move`; a part's `mix.around` places it anywhere around the head.
- Not for a looped piece.
- The buses' saturation and `mono_below_hz` are left out of the headphone version, which the report's `headphones.left_out` names; a loud master's soft clip gives both ears one gain.

### The room chain's fields

Room chain only:

- `peak_ceiling_db` (−8 to −1, default −1.6, or −2.6 for a `target_lufs` louder than −14, under the true-peak ceiling of [performance-and-mix.md](performance-and-mix.md)),
- `max_limit_db` (0–4, default 1.5: how far the limiter may reduce peaks; the master may finish below the target instead)
- and `room_seconds` (0.2–4, default 1.1).

## A part's mix

### `bus` and `space`

Bus chain only: optional `bus` (`drums`, `bass`, `rhythm`, `ensemble`, `lead`, `fx`) overrides the default from the role (drums parts → drums, `bass` → bass, `rhythm` → rhythm, `melody` → lead, `effect` and noise parts → fx, every other role → ensemble).

- Optional `space` (`room`, `plate`, `hall`, `church`) overrides where `reverb_db` sends: by default the room for drums, bass and rhythm, the plate for the lead and the hall for ensemble and fx.

### `depth_m` and `facing`

Optional `depth_m` (0–10) stands the part that many metres behind the first desks of a modelled stage: its pan and early reflections from that position replace the plain pan, its energy stays the same, and its reverb send rises by half the distance loss (`stage` in the stem receipt; see [orchestration.md](orchestration.md)).

- With `facing: "back"` (needs `depth_m`), for horns, whose bells point away from the hall: the direct sound and the side reflections grow darker from about 1 kHz up (0.8 dB less at 2 kHz, 2 dB at 4 kHz, close to 4 dB at the top) and the stage shell's reflections come back 6 dB stronger, at the same energy.

### `width`

Optional `width` (0–1, default 1) scales the side signal before the pan: 0 is mono.

- Spaced-microphone samples can measure near-zero (in the treble even negative) left/right correlation, so a lead or a high doubling built on them sits diffuse and off-centre and partly cancels in mono; about 0.3–0.5 puts it in front.

### `compressor`

Optional `compressor`: `{"threshold_db": -24, "ratio": 2.5, "attack_ms": 20, "release_ms": 100}`, FFmpeg's acompressor. The four fields of the example are required; the others are optional, from 0.11.

| Field | Limits | What it is |
|---|---|---|
| `threshold_db` | −50 to −3 dB | |
| `ratio` | 1–12 | |
| `attack_ms` | 0.1–200 ms | |
| `release_ms` | 5–3000 ms | |
| `knee_db` | 0–18 | the knee's width; FFmpeg's default is about 9 dB |
| `makeup_db` | 0–36 | |
| `mix` | 0–1 | below 1 the dry signal is mixed back, parallel compression |
| `detection` | `"rms"`, the default, or `"peak"` | |

- It acts after the gain that `level_dbfs` sets, at a fixed threshold, so raising `level_dbfs` on a compressed part partly deepens its gain reduction, the more the higher the ratio and the more of the part lies over the threshold: in a boom-bap mix, 1 dB more on drums compressed at 4:1 came out 0.4 dB louder, and on a bass at 3:1 0.3 dB.
- Raise the threshold with the level, or move the other parts.

### `noise_gate`

`noise_gate` (0.11) `{"threshold_db": −80–0, "range_db": −80–0, "attack_ms": 0.01–1000, "release_ms": 1–5000}` (defaults `threshold_db` −50, `range_db` −40, `attack_ms` 2, `release_ms` 120) is FFmpeg's agate at a ratio of 10, first among the part's processors (after its level and its high- and low-pass, before the EQ, the effects and the compressor, where gates go: White 1997, 2002, in [processing.md](processing.md)):

- measured on held tones by their RMS level, as the gate reads them, one 2 dB under the threshold loses about 5 dB, one 8 dB or more under it falls to `range_db`, the floor;
- `{}` is the gate with these defaults.

### `effects`

`effects`: a list of at most 8, applied in the order listed, after the EQ. Each entry names its `type` and may set that type's fields, each type with its own limits:

| An entry | Its fields: limits (default) | What it is |
|---|---|---|
| `{"type": "chorus", "depth"}` | `depth` 0–1 (0.5) | the skill's own: it mixes two voices whose delays sweep 0 to 2 × `depth` and 0 to 2.5 × `depth` ms on sines of 0.25 and 0.35 Hz, read between samples |
| `{"type": "phaser", "rate_hz", "depth"}` | `rate_hz` 0.1 to 2 Hz (0.5); `depth` 0–1 (0.5) | FFmpeg's aphaser |
| `{"type": "bitcrush", "bits", "downsample", "mix"}` | `bits` 2–16 (8) and `downsample` 1–32 (4), whole numbers; `mix` 0–1 (1) | FFmpeg's acrusher |
| `{"type": "tremolo", "rate_hz", "depth"}` | `rate_hz` 0.1–20 Hz (5); `depth` 0–1 (0.5) | FFmpeg's tremolo |
| `{"type": "flanger", "delay_ms", "depth_ms", "rate_hz", "feedback", "mix"}` | `delay_ms` 0–30 ms (0); `depth_ms` 0–10 ms (2); `rate_hz` 0.1–10 Hz (0.5); `feedback` −0.95 to 0.95 (0); `mix` 0–1 (0.71) | FFmpeg's flanger with quadratic interpolation; `mix` is the share of the delayed signal: at 1 the dry half stays |

- The receipt reports the production tools under `production`; the EQ, the effects, the compressor and the gate are in its `filter_chain` as they run (the chorus as `chorus(...)`, the skill's own, between FFmpeg's passes).

### Production tools

Production tools on a part's processed stem (musiclib/production.py), in this order:

1. `wow_flutter` `{"wow_cents": 0–50, "wow_hz": 0.1–4, "flutter_cents": 0–20, "flutter_hz": 4–25}` (defaults `wow_cents` 8, `wow_hz` 0.5, `flutter_cents` 2, `flutter_hz` 8; `{}` plays them), tape speed variation that bends the pitch by those peak amounts with no net shift in time (a few cents is a worn machine, 15–25 an obvious warble);
2. `filter_sweep` `{"type": lowpass|highpass, "points": [[beat, Hz], ...], "resonance": 0–1}`; the cutoff runs straight in Hz from point to point, the first point's before it and the last one's after it, so two points from 420 Hz to 15 kHz stand at 2.2 kHz an eighth of the way along, nearly half of their octaves: for an opening heard as even, write a point a beat or so along the curve you want; in a loop the cutoff is not brought round, so a sweep that ends elsewhere than it began jumps at the seam;
3. `saturate` (0–1, tanh at 4× oversampling, loudness kept; from 0.11 also `{"drive": 0–1, "curve": "atan"|"alg"|"tanh"|"erf"}`, on the same path, drive 0.5 and tanh by default, so `{}` saturates: four rounded curves from the softest knee, `atan`, through `alg` and `tanh` to the firmest, `erf`; a drive of 0 is no saturation in either form);
4. `gate` `{"pattern": "x.x.xx.x", "step_beats": 0.25, "depth_db": 60}` (a pattern of up to 64 steps, `step_beats` 0.03125–4, `depth_db` 3–90; an excerpt adds `phase_beats`, where the pattern stands at its first beat, so the passage gates as it did in the piece);
5. `delay` `{"beats": 0.0625–8, "feedback": 0–0.9, "send_db": −40–0, "ping_pong": true|false, "highpass": 20–5000, "lowpass": 500–20000}` (left out: 0.75, 0.35, −12, false, and the filters at 300 and 6000 Hz; the time is a choice, not this default: [An echo's time](processing.md#an-echos-time)), each echo landing that many beats later on the tempo map (to the sample at one tempo, near it where the tempo changes on the way; one due in the file's last 10 ms may be cut short or lost);
6. `duck` `{"by": part id, "keys": [36], "depth_db": 0–30, "attack_ms": 0–50, "hold_ms": 0–500, "release_ms": 0–2000}` (left out: every key, 6, 4, 20, 160), the part pulled down on each of that part's notes (on each start and loop repeat of a part that plays audio files, a loop of under 50 ms counting once; it takes no `keys`), as a sidechain compressor keyed by the kick does.

### `surge_fx`

`surge_fx` (0.11): a chain of one to four of Surge XT's own effects after the compressor, before the width and the static pan, `[{"type": "chorus", "params": {"modulation_rate": 0.6, "output_mix": 35}}, ...]`,

- each `type` one of the nineteen in [surge-fx.json](surge-fx.json) with its parameters' units, limits and defaults (every parameter is set on each render, what the project gives or the default),
- or `airwindows` with an `algorithm`, one of the 75 by its Airwindows name, and that algorithm's knobs: `{"type": "airwindows", "algorithm": "ToTape6", "params": {"input_gain": 3}}` (`studio.py effects --describe airwindows` lists them).
- After the chain a 5 Hz first-order high-pass removes any DC offset, and the part is brought back to the level it entered the chain at, so the chain itself leaves the part's level as it found it (the compressor before it still changes it); the stem receipt's `surge_fx` gives each parameter as the plugin showed it, `level_change_db`, what the chain had done to the level, and `repeat`.
- A setting the table marks (`varies_when`: Tape's degrade, the combulator's extra noise, the spring reverb's chaos and knock, the flanger's and phaser's noise waveforms) renders otherwise each time the part is processed anew; its output is kept with the part, so the headphone version and later renders play the same take until the part is synthesized again, its audio into the chain changes or the chain does.
- Surge XT Effects is a separate GPL-3.0-or-later program that bootstrap.py installs with Surge XT; without it the part plays without its chain, and the receipt, `report.json` (`surge_fx`) and the render's summary say so.
- How to choose and set them: [processing.md](processing.md).

### `vst3_fx`

`vst3_fx` (0.14): a chain of one to eight VST3 effects the configuration names, in the same place (after the compressor, before the width and the static pan), `[{"plugin": "<name>", "state": "<sha256>", "sound": "<a label>"}, ...]`, each slot's sound the state `studio.py vst3 setup <name> --project <song.json> --part <id> --slot <n> --sound "<label>" --config <config>` saved beside the project;

- after the slots the same 5 Hz high-pass and the return to the entering level as `surge_fx`;
- the receipt's `vst3_fx` gives each slot's reported latency and first output (nothing is moved for an effect's timing), `level_change_db` and `repeat`.
- A part takes `surge_fx` or `vst3_fx`, not both, in this build.

### `plugin_fx`

`plugin_fx` (0.18): one to eight effects of plugins that run code, `[{"effect": "<plugin>:<name>", "settings": {...}}, ...]`, in their order, after the place of `surge_fx` and `vst3_fx` and before the width and the static pan; each an effect a plugin declares (`provides.engines`), played only where the user enabled its `engines` use, its settings the fields the effect declares, of their JSON types. The project pins the plugin.

- after the slots the part is returned to the level it entered at, as after `vst3_fx`; a chain that leaves it silent stops the render;
- its identity (each slot's plugin, manifest, engine and settings) enters the processed stem's key, and its output is kept in the part's cache entry under that identity and the samples entering it, so a change before it (an EQ) makes it again and keeps the take;
- the receipt's and `report.json`'s `plugin_fx` give the slots, `level_change_db`, whether the kept take was used and `repeat`; [plugins.md](plugins.md#part-engines-and-effects).

### `amp`

Optional `amp` plays the part through a guitar or bass amplifier and loudspeaker: `{"voice": "crunch", "drive": 0.5}`.

- `voice` is `clean`, `edge`, `crunch`, `lead` or `high_gain` for a guitar and `bass` for a bass guitar (the guitar voices lower a bass's low notes by tens of decibels); `drive` (0–1, default 0.5) moves the first stage's gain over 24 dB.
- It runs first, on the part's whole dry synthesis folded to one channel, so the notes sounding together pass one set of curves; its output is then brought to `level_dbfs` and goes through the rest of the part's mix.
- It is made for a bank recorded from a pickup (`fsbs_direct`), whose level into the amplifier is measured, so that a louder velocity drives it harder; the levels of three bass banks are measured too (`bass_pick` 0:0, `bass_finger` 0:0, `bass_darkblack` 0:33). A measured level belongs to that preset of the bank, known by its file where a renderer configuration is given (the same file under another name has it) and by its name in `review` without one; the receipt's `amp.bank_measured` says whether the render used it.
- On another bank write `input_db` (−40 to 40) once the receipt's `amp.input_peak` is known: near 1 for the hardest stroke (a guitar's full chord, a bass's single note) is the working level; `review` asks about an `amp` without a measured level or an `input_db`.
- The part's entry in `stem_receipts.json` records `amp`: `voice`, `drive`, `input_gain_db`, `bank_measured`, `input_peak` and `fold_loss_db` ([rock-and-metal.md](rock-and-metal.md#the-direct-recording-through-an-amplifier-mixamp)).

### `move`

Optional `move` moves the part across the stereo image; a place is a pan value, −1 to +1.

- `{"type": "path", "points": [[beat, pan], ...]}` gives absolute places, two or more points on strictly increasing beats: the beats run from 0 to the end of the last bar; the place runs straight in time from point to point, the first point's place before it and the last one's after it (so a part comes to rest at its last point), and the part's `pan` is not also written (a jump is two points close together).
- `{"type": "swing", "beats": 4, "width": 0.5}` goes to and fro around the part's `pan`: `width` (0.01–1) is the farthest to each side and `pan` plus or minus it must stay within −1 and +1; `beats` (0.25–1024) is the period under the piece's tempo, counted from beat 0; optional `shape` is `"sine"` (the default) or `"triangle"`; optional `phase_beats` (0 to `beats`) shifts it: at 0 the part stands at `pan` at beat 0 and moves right.
- A moving part is one point: its two channels are folded to one, then the two gains of its place are applied at every sample (level only, no delay between the sides). So `move` is not written with `width` or `depth_m`.
- In a loop, a part with a note reaching the loop's end and a note starting at its start as played (`loop.start_bar`, after an intro; a note's timing, gate and the part's offset counted) must stand in the same place at both, within 0.05 (a swing whose period divides the loop, or a path that returns to the place it has at the loop's start); otherwise the project is refused.
- The part's entry in `stem_receipts.json` records `move`: `fold_loss_db` (−120 where the fold lost all of the part) and, where the part sounds as it reaches the movement (before its gate, duck and other production tools), `lowest`, `highest`, `fastest_pan_per_second` and `mono_dip_db`; for a swing, sounding or not, also `period_beats` and `period_seconds`, the seconds of its first period and of its last under the tempo as played ([performance-and-mix.md](performance-and-mix.md#a-part-that-moves-mixmove)).

### `around`

Optional `around` places the part in the headphone version (the project's `mix.headphones`; refused without it).

- Directions are degrees clockwise seen from above: 0 ahead, 90 to the right, 180 behind, -90 or 270 to the left.
- A number (-360 to 360) is a part that stands there.
- `{"type": "path", "points": [[beat, degrees], ...]}` moves it straight in time from point to point, two or more points on rising beats, standing at the first point before it and at the last after it; degrees run on past 360, so `[[0, 0], [16, 360]]` is once round to the right in 16 beats and `[[0, 0], [16, -720]]` twice round to the left.
- `{"type": "turn", "beats": 16}` turns it once every 16 beats for the whole piece, from where its pan puts it (or `"from": degrees`), to the right unless `"direction": "left"`; `phase_beats` starts it that far into a turn.
- The ordinary master does not read `around`: the part keeps its `pan` there.
- The report's `headphones.parts` gives each part's `points` (1 for a part whose two channels are the same signal, 3 for any other: what they share at its place, what differs spread either side, with `side_db`, the difference's level against the shared part, null where nothing is shared), `by` (`pan`, `pan and move`, `still`, `path` or `turn`) and the range of its directions, which run on past 360 where a part turns.
