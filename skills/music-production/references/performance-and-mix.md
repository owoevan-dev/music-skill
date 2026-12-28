# Performance and sound decisions

Performance (touch, timing, player-like deviation) and the mix (levels by role, the bus chain). How to read what `analyze` and `compare` measure is in [measuring.md](measuring.md).

Contents: [Tested baseline and its boundaries](#tested-baseline-and-its-boundaries) · [Touch and timing](#touch-and-timing) · [Player-like deviation: musiclib.expression](#player-like-deviation-musiclibexpression) · [Mix from musical roles](#mix-from-musical-roles) · [A bright pop piano](#a-bright-pop-piano) · [Brightness and air](#brightness-and-air) · [The bus chain (mix.chain: "bus")](#the-bus-chain-mixchain-bus) · [A part that moves (mix.move)](#a-part-that-moves-mixmove) · [A headphone version (mix.headphones)](#a-headphone-version-mixheadphones) · [Sources](#sources)

**Numbers here.** A number given with no source beside it is one of two things: a fact of the skill's own banks and tools, measured here or read from their files, or a setting that is this skill's starting value, to be judged by ear and with `analyze`. The sources named give the sound and the practice; a starting value is no norm of the style.

## Tested baseline and its boundaries

The pinned baseline is FluidSynth 2.6.4, FFmpeg 9.0.2 and the MuseScore MS Basic SF3 on Windows x64. Linux and macOS use the system FluidSynth and FFmpeg (6.0 or newer); the selfcheck there runs in CI, and results from other binary versions can differ slightly in samples. The engine imports NumPy only; it needs no DAW, account, plugin GUI or audio library.

Controlled probes of the default bank: velocity changes the MS Basic piano's sound and level; CC64 at 64 or above is a sustain switch, with no continuous half-pedalling; string CC11 mainly changes gain, with no multisampled dynamic crossfade or sampled legato. Do not present a volume swell as bowing realism. A preset that renders notes is not certified for every register or articulation: for an essential instrument, render a short range, velocity and CC probe before writing the piece around it.

FluidSynth runs in MMA bank-select mode, so a project `bank` below 128 selects that bank. The MS Basic "Expr." presets (banks 17/18) follow CC2 and are near-silent without it. Dedicated recordings for key parts are in [soundbanks.md](soundbanks.md), their measured attacks and quirks in [soundbank-measurements.md](soundbank-measurements.md).

## Touch and timing

- Shape performance by phrase, accompaniment role and metric accent. The KTH rules arch a phrase, growing toward it and relaxing at its end (Friberg et al. 2006), and pianists sound a chord's melody note louder and slightly ahead of the others (Goebl 2001, in [piano-and-chamber.md](piano-and-chamber.md)).
- Use shared tempo changes for rubato; let individual parts have small deliberate placements around that common clock. Preserve the groove's large pulses. Do not read every deviation from a sixteenth grid as expressive jitter: swing, tuplets and offsets from the click are mixed together.
- Use short gates for deliberate detached notes, suitable connection for singing lines, and a breath between phrases, as a singer takes one (Perricone 2000). Same-key overlapping MIDI retriggers are trimmed by the compiler and reported. This is note hygiene, not phrasing.
- Change the piano pedal with the harmony: held down, it works until the harmony changes or new notes clash with the sustaining ones, and then a quick lift and press clears it (Yamaha, How to Use Keyboard Pedals). Export the pedal release at the ending. String and wind long notes need envelopes but cannot gain absent sample articulations through arbitrary CC messages.
- Controller ramps: SoundFont tracks step between `cc` points unless `performance.cc_mode` is `linear`. Write a crescendo as two or three breakpoints with `linear`, not as a single jump.
- Sampled attacks: start slow-speaking parts early with `performance.offset_ms` (measured, e.g. −90 ms for sustained section strings) instead of shifting every note's `timing_ms`.
- Lead guitar with `performance.bend` (set `bend_range` to 12 so slides fit).
  - Bending a string always raises its pitch, and rock and pop vibrato bends the string up and down, so it never falls below the note; players' vibrato differs widely in width and rate (Grimes 2014).
  - The starting values in the guides are this skill's choices, not measurements: a bend up into a long target note from a whole step below, reaching pitch in 80–150 ms; a short slide into detached notes, 1–2 semitones below over 30–60 ms; vibrato only on held notes, after about a quarter of a second, from 0 to +30–50 cents at 5–7 Hz; an occasional release down at a phrase end.
- Strummed guitar chords: pass `{"strum": 6}` (ms between strings) for the guitar track in `musiclib.expression.apply`'s overrides. The hand alternates on the `strum_grid` steps (0.5 beats by default): chords on the beat are struck low to high and chords on the "and" high to low, a little faster and lighter, as the hand moves down and up; a chord off the grid is a downstroke, and `strum_grid` 0.25 alternates on sixteenths. The guides use 4–8 ms for driving rhythm parts and about 15 for slow, open strums, choices of this skill beside two measurements: five players on a nylon-string guitar took 8 to 11 ms from string to string in slow strums of six notes and 5 to 12.5 ms at a moderate tempo (Freire et al. 2018), and the middle half of six players' rock and singer-songwriter parts 6.5 to 10.7 ms (GuitarSet, Xi et al. 2018; our measurement). Those six struck four in five of their chords on the "and" down as well and came up on the sixteenths between, the hand of `strum_grid` 0.25.
- A melody on a sustaining sample (lead guitar, winds, solo strings) re-attacks every note, because each note-on restarts the recording's attack: set `performance.legato` so connected steps are slurred (hammer-ons and pull-offs on a guitar, tongue-less slurs on winds) and only phrase starts, repeated notes and wide leaps are re-attacked. A piano melody is struck by nature; there the line comes from overlap (connected notes held into the next by this skill's rule, the lesser of 45 ms and 15% of the interval, after the overlaps Repp 1995 and Bresin & Battel 2000 measured in legato playing; repeated notes about 60% of their interval, Bresin & Battel 2000), the melody voiced above its octave and inner notes and a little early, and the pedal changing with the harmony.
- Sustained orchestral parts on a bank with dynamic layers (`vsco`, `vsco_extra`, `cello_bigcat`) have two better tools ([orchestration.md](orchestration.md), [schema-performance.md](schema-performance.md)):
  - `performance.dynamics` moves a part through its recorded dynamics along a curve (one take per note by default, or crossfaded renders), so a crescendo brightens as it grows. In a selfcheck instrument with a soft sine take and a bright take, a crescendo from 40 to 127 took the spectral centroid from about 490 to 1550 Hz.
  - crossfade legato enters each slurred note past its recording's attack. On takes that swell in over 300 ms, the level at a slurred note change dipped at most 3–4 dB, against 11–16 dB when every note was attacked.
- A strum sounds the strings one after another, low to high on a downstroke; `strum` writes that order instead of every note on one sample. On a part played by string ([schema-sounds.md](schema-sounds.md#strings-a-part-played-by-string), `strings`) the order is the strings' own; otherwise it is by pitch, which is the same on most shapes.
- The built-in additive voice is intentionally synthetic. Its spectrum, glide, delayed vibrato and envelopes are editable in `instrument`. It is not an acoustic emulator, and its MIDI export carries the notes, not the timbre.

## Player-like deviation: `musiclib.expression`

A player is never exactly on the beat, and the distance is not a fresh random number at every note. `expression.apply(project, overrides, seed, drift='time')` writes deviation of the kind players produce on top of the authored performance:

- **A timing line per player**, a few milliseconds in size (2.5 ms drums to 6 ms melody).
  - It follows the model the research on keeping time with a beat uses most, linear phase correction: by the next beat the player takes back a share of the distance from the beat, and a new error comes on top (Repp 2005). So a part that is a little late stays a little late for a beat or two and then is not.
  - That share is measured between 0.2 and 0.8, and timing varies least when it is between 0.3 and 0.5 (van der Steen and Keller 2013). The skill uses 0.4; a part's profile can set another with `correction`.
  - On top of it each onset has its own small motor delay, independent of the other onsets' (Wing and Kristofferson 1973); notes struck together share one.
  - Each part keeps to the score's beat by itself. No part's timing is taken from another's.
- **A slowly wandering loudness line per player.** In the recorded drum part analysed for it, the hi-hat's loudness wandered with long-range correlations (Räsänen et al. 2015); the velocities follow a line of that kind.
- **Pass `drift='time'` for a new piece.**
  - The lines run in time, on the sixteenth-note grid, so a note added or removed leaves what every other note draws as it was (its distance from the beat, its own small delay, its gate and its place on the loudness line), and `compare` shows the revision where it is. What is shaped from the notes around a note still follows them: a note added to a chord changes which note leads the chord and how it is strummed or spread, so the chord's other notes move; and with louder-for-higher on, a new high note moves the part's mean pitch and with it a neighbour's velocity by a step.
  - The default, `drift='notes'`, steps note by note; with it, a part's every note moves when it gains one.
  - Either way, a piece made longer (in bars; its tail does not count) draws its lines again.
  - **Keeping a revision's performance (0.12, version 2).** `expression.apply(project, overrides, seed, drift='time', keep='song.json')` (the previous song, or its file; none on a script's first run) keeps the velocity, timing and gate of every note whose digests (`performance.notes[id].in`, written by `expression.apply` under version 2: the note as written and its phrase, the notes sharing its `phrase` value, or the run between rests of a beat or more, cut where a section begins) are the previous song's, and shapes the rest as without `keep`. So a note inside an edited phrase may move, as its arch is drawn again, and an edit to a note's written velocity, timing or gate reshapes it and its phrase instead of being undone. Afterwards each pair of neighbours on one key (or one string) that holds a kept note is checked as played: order kept and at least 15 ms apart, or the written gap where that was smaller; a pair that fails is shaped again, and one that still fails takes its written timing. The report's `keep` gives each part's count kept and each release. A performance edit the script writes after `expression.apply` is never touched by it.
  - Measured here on a steady sixteenth-note hi-hat, both give the same statistics: timing deviation 2.9 ms; correlation +0.64 between neighbouring notes, +0.45 a beat apart and +0.27 two beats apart.
- **Scripts written for 0.5 or before** write another performance under 0.6, of the same size: the timing line and the note lengths are drawn another way, and the loudness line takes other values with them. On a sampled instrument a note whose velocity lies near the border of two recorded dynamics can come out on the other side of it, so an exposed line can sound different. A project file already written keeps the performance it holds.
- a fixed feel per part, e.g. a bass a few milliseconds behind, two rhythm guitars apart;
- phrase arches and slightly louder high notes on melodic parts (KTH rules, Friberg et al. 2006; in pianists' dynamics, pitch counted most and the high-loud principle most of any one feature: Jones and Friberg 2023);
- chord notes that are neither struck nor released together: the top note leads on keyboards, section players spread;
- a two-bar accent cycle on hi-hat and ride, and CC11 swells inside held chords of sustained parts.

Profiles come from the track role; `overrides` maps track ids to changed profile values (for example `{"bass": {"feel": 4}, "lead": {"lead": 18, "spread": 4}}`; the keys, `timing_sd` and `short_sd` in ms, `vel_pct`, `high_loud`, `arch`, `spread`, `lead`, `feel`, `gate_sd`, `contrast` and the others a role's profile holds, are described in the docstring of `scripts/musiclib/expression.py`) or `None` to leave a part as written.

- Results are deterministic for a seed.
- Keep deviations small on tight drum grooves: listeners rated exaggerated microtiming worse than an expert's or a quantized version (Senn et al. 2016, in [development-and-groove.md](development-and-groove.md)).
- Keep chord spread: pianists do not sound a chord's notes together (Goebl 2001).

## The performance by default (`performance.version: 2`)

A project with `"performance": {"version": 2}` is played from a copy the render makes of it, with the defaults below; the project file keeps what you wrote, and `effective.json` beside the render says what was applied and skipped, and why. `studio.py start` writes `{"version": 2, "on": ["strokes"]}` from 0.20 (from 0.12 the version alone).

- `performance.off` turns a default off for the piece (`tempo`, `swells`, `piano`, `strum`, `drums`); `performance.on` asks for one that version 2 alone does not bring (`strokes`); a part's `performance.defaults` (`false`, or its defaults one by one) turns them off for that part.
- A project written before 0.12 that takes version 2: run its script again, so that `expression.apply` records what it shaped (`performance.shaped`), or switch `strum` off where its guitar chords were strummed already; a part that writes its own pedal, dynamics or `clock.rubato` keeps them, and the default says so in `effective.json`.

- **The conductor's tempo line** (`tempo`). One line for every part, drawn from the score as rubato spans: the end slows to 0.92 of the written tempo over the last two bars (to 0.8 over four in the orchestral and horror styles), the beat before each section boundary to 0.97, the last half beat of each of the lead's phrases (the notes sharing a `phrase` value, or a run between rests of a beat or more) to 0.985, and the tempo leans forward, at most 1.5% faster, into each lead phrase's highest note and, at most 1%, over the two bars before the plan's high point.
  - The shapes follow the KTH rules' phrase arch and final ritard (Friberg 1995; Friberg, Bresin and Sundberg 2006); where they lie (the highest note, the boundaries) and how large they are is this skill's choice, small and scaled by the piece's depth.
  - Not drawn where the project writes its own `clock.rubato`, in a loop, or in a grid style (every electronic style but ambient, every beats style) unless a plan section says `"feel": "free"`; `"feel": "grid"` keeps a section on the grid in any style (a span reaching back into it, such as the final slowdown of a one-bar free coda, starts where it ends), and `"free"` plays it a little more freely.
  - Where the line would leave the copy invalid (two strikes of one key two ticks apart played on one tick, a piece of 30 minutes made longer), it is withdrawn and `effective.json` says why.
  - No tempo point is written: the score's MIDI and a Surge part's synced parameters keep the written tempo, while the composition MIDI, the audio, `analyze` and the piano roll follow the line.
- **Swells on sustained parts** (`swells`): a part on a sustained preset (not a spiccato, pizzicato, staccato or marcato one, nor a struck or plucked instrument) whose program has two or more recorded dynamics in its bank moves through them as its velocities rise and fall, as a sample library's long articulations take their dynamics along the mod wheel: its `performance.dynamics` becomes the curve of its performed velocities, each note on one recorded take (`dynamics_mode` "take"), its level and tone following the curve. Not where the part writes its own dynamics, CC1 or crossfade legato, plays reversed, has a `key_map` or is played by string.
- **The piano** (`piano`): a part on a piano preset (by its name in its bank: the default bank's Grand Piano to FM Electric Piano, programs 0-5, vcsl's Grand Steinway B, the Osiris pianos, the Upright Piano, the TX81Z FM pianos, and in this skill's own bank `piano_salamander` the Salamander Grand; never a program number on another bank) is pedalled as the method books' legato pedal: the pedal lifts at each change of chord symbol in `harmony` (or, with no harmony, of the part's lowest note) and goes down again 60 ms later (at the next note, where that comes sooner), up when its last key is released as played (a gate shortens it) and in a section on the grid, never pressed on or after such a section's first beat; not where the part writes its own CC64.
  - In a melody or lead part the top note of each chord gains 8 velocity steps times the piece's depth over the others, unless they already differ by 8.
  - The 60 ms and the 8 steps are this skill's choice.
- **The drums** (`drums`): on a drum machine or a kit that follows the General MIDI drum map (the default bank's Standard, Room, Power, Electronic, TR-808, Jazz and Brush kits), the backbeat sits a hair behind the beat: snares on beats 2 and 4 4 ms late in rock and pop in 4/4, 8 ms on beat 3 in half-time rock, 3 ms in funk; and in rock and pop the off-beat closed hi-hats sit 10 velocity steps under the others where a section's hats share one velocity (accents you wrote stay).
  - No delay brings a stroke within 15 ms of the next on its key. These offsets are this skill's starting values, to be judged in the piece: Senn et al. (2016) found that exaggerated microtiming lowered the groove ratings of the performances they tested.
  - Other styles and meters are left as written.
- **Uneven strokes** (`strokes`, only where `performance.on` names it): on a sampled kit that follows the General MIDI drum map (the default bank's, `rusty`), each stroke of the hand that keeps the time (the closed hi-hat and the ride, by the key that sounds: 42, 51, 53, 59) plays at its velocity (the one you wrote, or what `drums` above made of it) times 1 + 0.17 z, z a normal number cut at 2.5 and drawn from the piece's seed and the stroke's place, so a stroke you add changes no other stroke's draw.
  - Drummers play so. With accents and slow changes taken out, their closed hi-hats strayed from stroke to stroke by 0.15, 0.19 and 0.24 of the mean velocity in rock and pop (quartiles, eight drummers) and by 0.16, 0.22 and 0.25 in hip-hop (five), their rides by 0.15, 0.19 and 0.24, where the parts agents wrote with this skill strayed by 0.03 to 0.06 (measured here on the Groove MIDI Dataset, Gillick et al. 2019). 17 % is the smallest size that takes those parts into the drummers' middle half; one size for every style is this skill's choice, for jazz, Latin and funk had too few pieces to say.
  - Not on a drum machine or the kits sampled from one (`128:24`, `128:25`), and not where the rhythm is electronic music's. Two strokes that sound as one, through a `key_map`, are left alone.
  - It leaves the kick, the snare, the open hi-hat and the toms alone. Accents, and the softer strokes between the beats, are yours to write ([arrangement.md](arrangement.md)). A part at exactly the velocities you wrote: [`performance.round_robin`](schema-performance.md#performanceround_robin).
- **Strummed guitar chords** (`strum`): a guitar preset's chords of three notes or more, down on the beat and up off it, 6 ms a string in a rhythm part at 100 BPM or more and 12 ms otherwise (this skill's choice, times the piece's depth; players' figures are under [Touch and timing](#touch-and-timing)), narrowed where the next attack on a string would come within 15 ms as played (its swing too); not where `expression.apply` strummed the part already.
- **A section's feel** scales the defaults inside the parts: in a section on the grid (its plan `feel` "grid", or a section of a grid style the plan does not call "free") no chord is strummed, no backbeat delayed, no hi-hat lowered and no melody voice raised; in one the plan calls "free" each is 1.3 times larger, inside the same bounds. The uneven strokes change with neither a section's feel nor the piece's depth: the drummers they are measured on played to a click.

## Mix from musical roles

Each part has a chosen reference level (`level_dbfs`).

- `active_rms` measures the 70th percentile of non-silent half-second blocks.
- With `peak`, `level_dbfs` is the level of the part's loudest sample: it suits a part of single hits alike (crashes on a part of their own) or one long sound (a riser, a noise bed).
- A kit, hats or a shaker stay `active_rms`: levelled by their peak, one crash or one hard hit takes the level and the rest lies far under it (15 to 30 dB too low in the pieces of 0.8.0 read for this; `review` asks about a drum part written so that plays more than once a bar on average). This makes setup reproducible but is not a balance oracle: a rare accent should not become as loud as the melody just because both were normalized.

Build the balance from the most important part down. Senior (2009) starts a mix with its most important track and adds less important ones in turn, cutting a newly added part where it masks a more important one; rock and dance mixes often start from the rhythm section, pop mixes from the lead. Check sustained background notes as well as attacks: to find what masks the lead, mute the other parts one at a time (Senior 2018). Keep the bass clear by controlling overlapping low material, such as a pad's energy below about 200 Hz (Senior 2010), before raising the lead.

Check the low end against the bass recording, not only the mix: when a bass sample carries little fundamental (MS Basic picked bass at D2: about 2%), EQ cannot restore it. In one test piece a near-sine additive sub (three harmonics, low-pass 120 Hz, following the bass line, folded into E1–D♯2) raised the chorus share below 60 Hz from about 1% to 12–15% of the power, where a mix-only revision had moved it by less than one point.

A part's `highpass` falls 12 dB per octave: an octave under the part's lowest note keeps that note's fundamental within 0.3 dB, while a cutoff a major third under it takes 1.5 dB, and `review` names such a part.

- A high-pass that reaches into a line's fundamentals makes the balance between each note's fundamental and its harmonics vary from note to note, the more so the steeper it is: an 80 Hz fundamental can end up 24 dB or more down against the note an octave above (Senior 2020).
- The 1.5 dB at which `review` names a part is this skill's.
- When noise or hiss is heard, find the part and what the noise is before treating it ([noise.md](noise.md)): most of it belongs to the instruments, and the banks' recordings carry little.

Use pan to separate parts while keeping a stable centre: the most prominent parts and the bass are conventionally centred so the core of the song survives on most systems, and other parts spread for width (Flint 2005). Wide important parts lose balance and tone in mono (Senior 2010), so check the mix in mono. Spaced-microphone samples can measure near-zero left/right correlation, so a lead built on them sits diffuse: `mix.width` around 0.3–0.5 puts it in front.

## A bright pop piano

Measured here (0.18, every row by one program): the same figure (a C5–E5–G5 chord and eighths up to C6) on every piano in
the banks, with its spectral centroid and the share of its energy above 2 kHz. The table is what each recording measured,
not a choice among them: the piano to use is the Salamander ([piano-and-chamber.md](piano-and-chamber.md)), and the touch
and the equalizer below are how it is made brighter.

| Piano | Centroid at velocity 110 | Above 2 kHz | Velocity 50 → 110 |
|---|---|---|---|
| FM piano (`vcsl_keys` 0:4, an electric piano) | 2263 Hz | 40% | 972 → 2263 Hz |
| Grand Steinway B (`vcsl` 0:0) | 845 Hz | 3.8% | 695 → 845 Hz |
| Grand Kawai (`vcsl_keys` 0:1) | 773 Hz | 2.9% | 663 → 773 Hz |
| Upright (`vsco_colors` 0:0) | 764 Hz | 2.3% | 673 → 764 Hz |
| GM Bright Acoustic, Acoustic Grand (default 0:1, 0:0) | 752, 706 Hz | 2.0%, 1.2% | 703 → 752, 649 → 706 Hz |
| Upright Yamaha (`vcsl_keys` 0:3) | 745 Hz | 2.0% | 665 → 745 Hz |
| Salamander Grand (`piano_salamander` 0:0) | 719 Hz | 1.8% | 678 → 719 Hz |
| Upright Knight (`vcsl_keys` 1:3) | 685 Hz | 0.7% | 613 → 685 Hz |
| Osiris, pedal or dampers down (`piano_osiris`) | 620, 611 Hz | 0% | 593 → 620, 553 → 611 Hz |

- **The touch.** A harder blow is brighter: from velocity 80 to 110 the Salamander's centroid rose 23 Hz, the Kawai's 48,
  the Steinway's 94.
- **EQ.** On the Salamander at velocity 110, −2 dB at 300 Hz (the boxy, muddy region) with +1.5 dB at 1.6 kHz and +2.5 dB
  at 4 kHz (`mix.eq` [[300, -2], [1600, 1.5], [4000, 2.5]]) raised the centroid 46 Hz, about 6%, twice what 30 steps of
  velocity did, and the share above 2 kHz from 1.8 to 3.0%. A further +3 dB at 12 kHz added 2 Hz: a piano has little energy
  that high (0.02% above 5 kHz), and Mike Senior found such a boost brought out the hammers' hardness. His pop-piano
  treatment in Sound On Sound used two broad 1 dB moves, a cut at 255 Hz and a lift at 1.6 kHz, and a cut of a couple of dB
  in the 200–400 Hz "danger zone".
- **Compression** evens the part (4:1 gave his melodic hook a "more chiming" quality) but moved the centroid by 1% here: set
  it for evenness, not brightness.
- The master chain adds its own presence and air (3.2 kHz, 10 kHz shelf) to the whole mix.

## Brightness and air

What brightens a mix, by its sources; numbers measured here say so.

- **The genre's top.** US and UK number-one singles of 1950–2010 fall about 5 dB per octave from 100 Hz to 4 kHz and
  faster above; on the slope of their log-log spectrum over 100 Hz–10 kHz, electronic averaged −0.75, disco −0.80,
  hip-hop −0.81, pop −0.94, rock −0.98, soul and R&B −1.03, folk −1.18 and jazz −1.29, and the top ends of the genres
  differed by more than 10 dB (Pestana et al. 2013). The steeper the slope, the less top. `analyze` sets the master's
  slope beside the mean of the genre that governs the piece's mix axis (`published_genre`, from style-maps.json) and
  asks about a master more than 0.3 steeper, a margin this skill chose. Those songs carry vocals; these pieces do not.
- **Percussion.** Tracks with more percussion have relatively more bass and treble, and percussive prominence accounts
  for much of the difference between genres (Elowsson and Friberg 2017). Hi-hats, shakers, tambourine and cymbals
  carry most of a mix's top, so their level and density come first; a piece without them sits steeper, as expected.
- **Register and dynamics.** Parts written higher put more energy at the top. A louder recorded dynamic is brighter,
  not only louder ([orchestration.md](orchestration.md), Dynamics that change the tone), and a sampled part played
  soft stays dark whatever its EQ ([A bright pop piano](#a-bright-pop-piano)).
- **The sound.** `studio.py sounds --character bright` lists catalog patches measured bright; parts in front stay
  brighter and drier than those behind them (White 2009, in [sound-selection.md](sound-selection.md)).
- **Low-passes.** Widespread low-pass filtering seldom helps a mix, because the harmonics and noise of most
  instruments reach up the spectrum, and it easily dulls one; a low-pass suits a part case by case, such as an
  amplified guitar's noise in the top two octaves, for the balance (Senior 2012). A two-pole low-pass at 12 kHz takes 3 dB at 12 kHz,
  8 dB at 15 kHz and 15 dB at 18 kHz. Measured here: the sixteen 0.4.0 agent pieces low-passed 45 of their 163 parts
  at or under 12 kHz, and eight of them every part. `review` asks when most parts other than the bass sit at or under
  12 kHz, except in lo-fi, whose mix is unpolished on purpose.
- **The names of the bands.** In the mixing books Moffat, De Man and Reiss (2022) list, air is 10–20 or 12–20 kHz in
  five of the nine ranges given (11–22.5, 12–16 and 12–15 kHz in three others, 5–8 kHz in one); clarity 2.5–4 or
  2.5–5 kHz in two of four (3–12 and 4–16 kHz in the others); presence lies within 1.5–8 kHz in four of six. In their
  equalization data, "thin", "clean", "cut", "click" and "tin" went with
  boosts from 5 kHz up and less low end; "warm", "bass", "boom", "box" and "vocal" with a boost near 500 Hz and the
  top rolled off.
- **No single right value.** When eight songs were each mixed by eight engineers (two classes of eight, four songs a class), the mixes' spectral centroids differed
  strongly between engineers, and processing left every track but the bass guitar and the kick brighter than it was
  recorded (De Man et al. 2014).
- **Reverb.** More reverb puts a part further back (White 2009). The reverb returns here are low-passed at 13 kHz, so
  a wetter mix has less top.
- **The chain.** A part passes a low-pass at 18 kHz unless it sets its own (−0.6 dB at 15 kHz, −3 dB at 18 kHz), and
  the master adds 2.5 dB above 10 kHz and 0.8 dB at 3.2 kHz (this skill's master EQ: the shelf lies in the air band the
  mixing books name, its amounts were set in the skill's first versions and come from no source): computed from these
  filters, a part at the defaults leaves the master 1.3–1.7 dB brighter from 10 to 15 kHz than it went in.

## The bus chain (`mix.chain: "bus"`)

| Bus | Default members | Processing | Reverb send goes to |
|---|---|---|---|
| drums | drum parts | a hard-compressed copy mixed 20 dB under the dry kit, light tanh saturation | room |
| bass | role `bass` | light tanh saturation | room |
| rhythm | role `rhythm` | 2:1 compression, light saturation | room |
| ensemble | every other role | gentle 1.5:1 compression | hall |
| lead | role `melody` | 3:1 compression with makeup | plate |
| fx | role `effect`, noise parts | none | hall |

Override with `mix.bus` and `mix.space` per track: a clean guitar comping with the band belongs in rhythm, a string ostinato in ensemble. The spaces are generated noise impulse responses that decay faster at high frequencies (room 0.45 s, plate 1.7 s, hall 2.2 s and church 4.2 s at 1 kHz), with early reflections in the room, hall and church. No bus sends to the church by default; organ parts choose it ([organ.md](organ.md)). The delay send is shared and filtered as in the room chain.

`mix.depth_m` stands a part on a modelled stage (a shoebox hall 24 × 40 × 16 m heard from a main pair 4 m in front of the stage, 3.5 m up). Its pan stays on the direct sound and on time; image sources up to the second order add its early reflections from that position, each darkened a little per wall and all high-passed at 250 Hz (below that, specular images add up in phase into a boom and a comb on the direct sound); the result keeps the part's energy, and its reverb send rises by half the distance loss.

- For broadband noise at the centre, from the first desks to 8 m back the reflections grow from about 13 to about 6 dB under the direct sound and the send rises about 4 dB; the two capsules receive different reflections (correlation about 0.1), which widens the part.
- `stage` in the stem receipt reports these numbers.

The premix is brought to −18 LUFS for glue compression (about 2 dB on the loudest passages), a 2.5 dB air shelf at 10 kHz and a little presence at 3.2 kHz, then one gain toward `target_lufs` feeds a limiter half a dB under the true-peak ceiling.

- The ceiling is −1 dBTP, and −2 dBTP for a master louder than −14 LUFS, as Spotify asks of the masters it encodes: louder tracks gain more distortion in lossy encoding ([Spotify for Artists: Loudness normalization](https://support.spotify.com/us/artists/article/loudness-normalization/)).
- Measured here, a −9 LUFS master at −1.13 dBTP decoded from its MP3 at +0.06 dBTP.
- The limiter holds sample peaks, so bright transients (cymbals, mallets, distorted guitars) can still overshoot between samples.
- When the true peak passes the ceiling, the limiter's ceiling comes down by the overshoot plus a margin, and the gain restores the loudness.
- Up to four passes run, each listed in `report.json` under `mastering.passes`.
- The render fails if the true peak still exceeds the ceiling (`mastering.true_peak_ceiling_dbtp`) or the MP3 decodes to a different loudness, and its summary names an MP3 that decodes above full scale.

With `mix.dynamics: "wide"`, for orchestral and organ music ([orchestration.md](orchestration.md)), the buses pass their parts unchanged and the master keeps only its gain and EQ. One gain brings the mix to `target_lufs`; if the true peak would then pass 0.2 dB under the ceiling (−1.2 dBTP, or −2.2 above −14 LUFS), the gain is held down (`mastering.peak_held_db`).

- Under version 1 of the mix's rules a limiter at the ceiling stays as a guard; under version 2 a wide master has no limiter at all, since the gain already holds the peak the meter read and the render checks the master's true peak.
- `mastering.lra_lu` and `mastering.mixed.lra_lu` give the loudness range (EBU Tech 3342) of the master and of the mix.

### The rules of version 2 (`mix.rules: 2`)

Version 2 keeps the chain and changes four things. None of the four is set from a measurement of the piece's audio: each takes what it needs from what the project writes and from the tool's own reverbs. What version 1 measures, version 2 still does: every part is brought to its written level, the mix to its loudness target, and a wide master's `range_lu` works from the measured loudness. A project without `rules` stays on version 1 and is mixed as it was.

| What | Version 1 | Version 2 | From |
|---|---|---|---|
| Lead bus's compressor threshold | one figure for every piece (−22 dBFS), with 4 dB of make-up | 6 dB over the written level (`level_dbfs`) of the loudest lead part, with 0.4 dB of make-up | the usual way of setting a compressor: the threshold is moved to match the signal's level, and make-up gain then puts the level right (White, Inglis et al. 2003). Here the level is the one the project writes; the distance and the make-up are this skill's, from its own measurement below |
| Saturation on the drum, bass and rhythm buses | the tanh curve at the sample rate | the same curve at four times the rate, between two resamplers, so that far less of its harmonics folds back into the band | this skill's measurement: the folded part under three drum buses went from 53–80 dB down to 100 dB down or lower. It is lowered, not removed: a 19 kHz tone at 0.9 of full scale still leaves a fold at 17 kHz about 100 dB under it |
| Limiter | FFmpeg's on sample peaks, set half a decibel low and lowered pass by pass | one limiter on true peaks, aimed 0.1 dB under the ceiling | Hämäläinen (2002); true peak as ITU-R BS.1770-4 measures it |
| How near the piece is heard | not set | `mix.c80_db` asks a clarity, and one gain on the spaces' returns gives it, worked out from the project file and the spaces' impulse responses | the clarity index C80 as Barron (2013) reports it ([orchestration.md](orchestration.md#how-near-the-orchestra-is-heard)) |

The other compressors' thresholds, ratios, times and make-ups, the knee, the saturation amounts and the master's EQ are unchanged and remain this skill's own starting values. No source read gives others for them: judge them by ear.

**The lead stays near where you write it.** Under version 1 the lead bus's compressor had one threshold for every piece, so a lead written loud was compressed hard and a quiet one hardly. On this skill's test projects it took between 1.2 and 8.9 dB from the lead bus's loudness, and with its one make-up the lead bus came out between 4.8 dB quieter and 2.8 dB louder than the sum of its stems as they enter it (`buses.level_change_db`). Under version 2 the threshold follows the written level, so the compressor works as deep on a quiet lead as on a loud one.
- Measured on the 27 test projects rendered under version 2: of the 21 whose lead bus compresses, the lead bus ended within 0.4 dB of the sum of its parts on 20 (`buses.level_change_db` compares the bus with its stems' sum), and 1.1 dB under on one, a bell line. Those are this skill's test projects, not a bound: another piece can fall outside. A part of short, hard notes has peaks far over its level, so more of it stands over the threshold: check `buses.level_change_db` on such a lead and answer it with the part's `level_dbfs`.
- The lead is compressed less than version 1 compressed it on most pieces. Its loudest peaks come down by a few decibels (2 to 6 dB on the four pieces where that was read) and the body of the line is left alone. That is a difference in sound, to be judged by ear: a lead that should be denser takes a compressor of its own (`mix.compressor`, [schema-mix.md](schema-mix.md#compressor)).
- The compressor's knee is soft, so it begins a little under the threshold: measured on a steady tone, a peak 4 dB or more under the threshold is left alone, one 2 dB under loses 0.1 dB and one 1 dB under 0.3 dB (this skill's measurement of FFmpeg's compressor as the lead bus sets it). One lead part whose level is written as a peak (`level_mode: "peak"`) stands 6 dB under the threshold, clear of the knee, as long as nothing after its level raises it: the level is set first, and the part's EQ, effects and automation come after it, so a boost there (automation of +12 dB, say) lifts the part over the threshold and it is compressed.
  - Several lead parts sounding together can add up over it too.
- The other buses are as under version 1. Their compressors took little there (the rhythm and the ensemble bus at most 1.4 dB on the test projects); the drum bus rises by what its parallel copy adds, up to 2.9 dB. `buses.level_change_db` gives each bus against its parts for every render: where a bus has moved more than the piece should have, write its parts' `level_dbfs` to answer it.

**How much reverb.** The sends stay as the project writes them. For a mix of a song, De Man, McNally and Reiss (2017) had 80 mixes of ten songs rated by skilled listeners and compared the loudness of everything the reverbs returned with the loudness of the dry signal: every mix whose reverb stood 9 LU under the dry signal or nearer was called too reverberant, and about 14 LU under lay between the mixes called too reverberant and those called too dry. Their songs were pop and rock with vocals. This skill does not measure that quantity; set the sends by ear, a style that is dry on purpose lower.

**How near, instead of how much.** An orchestral piece is judged another way, by how near the players are heard, and a hall has far more reverberant sound than a song's mix. Such a piece sets `mix.c80_db`, and the returns move to give the mix that clarity ([orchestration.md](orchestration.md#how-near-the-orchestra-is-heard)).

- The clarity is worked out from the project file (each part's written level, the time its notes sound and its send) and from the spaces' impulse responses, so it is the same before a note is rendered and whatever the parts' sounds do; it changes when the written levels, sends or note lengths do.

**The limiter** holds true peaks, so the master reaches its ceiling in one pass where version 1 needed up to four, and it adds no delay (version 1's master trails its mix by 5 to 10 ms, as measured, which a loop's layers are shifted to match). It keeps one steady gain over a low note instead of following the waveform: pushed 6 dB into limiting, a 50 Hz tone came out with its harmonics 115 dB down against 37 dB down from version 1's limiter, and the SMPTE intermodulation test (60 Hz with 7 kHz) read −93 dB against −39 dB. Its release is 60 ms, as version 1's limiter has.

- `mastering.limiter` reports the release, the share of the piece in which it worked and its deepest reduction.

`mix.range_lu` narrows a wide master's loudness range for listening on small speakers.

- From the 3 s short-term loudness (every 100 ms, gated as Tech 3342 gates it), each passage under the 95th percentile rises by one share of its distance from there; a passage under the 10th percentile rises as one at it.
- The lift is smoothed over 1.5 s, so it follows phrases, and the share is set until the range meets the target.
- In a selfcheck signal with sections 14 and 8 dB under the loudest, a 14 LU range came down to 8 LU: the softest section rose 6 dB, the middle one 3.5 dB, and the loudest stayed within 0.2 dB.
- `mastering.range` reports the range before and after and the largest lift.

`bus_level_change_db.json` compares each bus with the sum of its stems. It is what the chain above gave or took: the drums' compressed copy adds level, a compressor takes it, the lead's makeup gives some back, and FX (with `dynamics: "wide"` every bus) should read near 0. A large figure either way says to look at the level the bus's parts come in at.

The room chain applies constant gain into an oversampled limiter with a bounded peak allowance and may finish below the requested loudness rather than crush the dynamics.

## A part that moves (`mix.move`)

A part can cross the stereo image while it plays: along a `path` of places, or in a `swing` to and fro around its `pan` ([schema-mix.md](schema-mix.md#move) has the fields).

```json
"mix": {"level_dbfs": -26, "move": {"type": "path", "points": [[0, -0.8], [16, 0.8], [31.9, 0.8], [32, 0]]}}
"mix": {"level_dbfs": -28, "pan": 0.2, "move": {"type": "swing", "beats": 8, "width": 0.6}}
```

- **What is rendered.** The part becomes one point (its two channels are folded to one), and at every sample it gets the two gains of the place it has then, by the same law as a static `pan`. Only the level differs between the sides. Its delay's repeats keep the place the part had when it sounded, so an echo trails the part (with `ping_pong` the odd repeats swap sides; the shared `delay_db` send returns the right side 1.5 times later than the left); the reverb takes the placed part, and the room itself stays still.
- **What it costs.** The receipt's `move` says both.
  - `fold_loss_db`: a sample recorded wide loses its width in the fold, and what its two channels carry in opposite polarity cancels. Near 0 for a part that is one signal; check it before moving a wide piano, pad or drum kit.
  - `mono_dip_db`: summed to mono, a part is 3 dB lower at a hard side than in the centre. A swing of width 0.5 around the centre dips 0.3 dB; one that reaches a hard side dips 3 dB.
- **Which parts.** The kick, the snare, the bass and the lead are conventionally kept in the centre (Flint 2005), and `review` asks about a part of role `bass`, or a drum part with a kick (keys 35 and 36), whose place changes. Movement suits what decorates: an arpeggio or a pad, a percussion line, a riser or another effect, an answer to the lead. A part that moves in one section and stands in the next needs nothing more: it stays at its path's last point. Two points close together with different places are a quick move.
- **How fast.** `review` (from the score) and the receipt (from the part's sound as it reaches the movement, before a gate or a duck) give the movement's fastest rate in pan units a second (the whole image is 2 units wide).
  - No rate is called wrong: the listening experiments measure how small a movement of a test sound can be told at a given speed (reviewed by Carlile and Leung 2016), not what a piece needs.
  - As a starting point of this skill, not taken from a source: let a sweep across the image take a bar or more, and a swing 2 to 8 beats; a much faster swing is a tremolo between the sides, which can be what is wanted.
- **In a loop** the movement comes back to the place it has where the loop starts, which after an intro is `loop.start_bar` (a swing's period divides the loop's length; a path ends at that place), or the part rests across the seam (it is refused where the part sounds up to the loop's end and at its start, struck there or held into it, more than 0.05 of pan apart).
- **On headphones** a movement made of level alone is heard between the ears, from one side to the other.

## A headphone version (`mix.headphones`)

`"headphones": true` in the project's mix makes the render write `headphones.wav` and `headphones.mp3` beside the master: the same piece with every part at a direction around the listener's head ([schema-mix.md](schema-mix.md#headphones) has the fields). One render gives both; the master is the file it would be without it. Use it when the brief asks for a headphone, surround, binaural or "8D" version. The master stays the piece's delivery everywhere else: on loudspeakers the headphone version is heard with a changed tone and no surround.

- **What it is.** Each part is heard through the responses measured in the two ears of a dummy head for the part's direction: each ear's own delay, level and colour. A room's first reflections arrive from other directions, and the parts' reverb sends are that room's field in both ears.
- **What a listener gets.** Left and right are plain. Front and back are in the signal and are often heard reversed or unclear; a sound may stay inside the head or close to it. Both differ from listener to listener and from one pair of headphones to the next, and the image turns with the listener's head. Nothing is placed above or below ear height. Describe the file as a headphone version in which parts stand and move around the head, not as more.
- **Where parts stand.** Without anything more a part stands where its `pan` puts it, 70 degrees to the right at a pan of 1, so a mix written for loudspeakers becomes a stage of 140 degrees ahead; a part with `mix.move` moves across it.
- **`mix.around`** places a part anywhere: degrees clockwise, 0 ahead, 90 to the right, 180 behind, -90 to the left. A number is a part that stands. `{"type": "turn", "beats": 16}` turns it once every four bars of 4/4; `{"type": "path", "points": [[32, 0], [48, 360]]}` takes it once round between two beats and leaves it ahead before and after.
- **Which parts.** As with `mix.move`, the kick, the bass and the lead stay ahead, and what decorates may stand to the side, behind, or move. Behind is where a listener most often hears a sound as ahead or inside the head: put there what may be vague (a pad, an answer, an effect), not what must be found. One or two moving parts are heard as movement; many at once are heard as a blur.
- **What the mix does differently.** A part whose two channels differ (a drum kit, a piano) keeps its width: what the channels share stands at its place and what differs between them is spread 30 degrees either side; `mix.width` narrows it as before.
  - The reverb is the parts' own sends, as in the master: a part without `reverb_db` has the room's first reflections and no more.
  - A stage position (`depth_m`) is not used: the part stands at its direction.
  - The buses' saturation is left out (its curve would bend each ear's signal by itself), and so is `mono_below_hz` (it would make the two ears alike in the low end, where the difference between them is the direction).
  - The compressors, the limiter and a loud master's soft clip stay, each giving both ears one gain, and the EQ is the same for both.
  - The loudness target and the true-peak ceiling are the master's.
- **Not** for a looped piece, and with the bus chain only. An audition renders the ordinary mix alone.
- **The numbers.** The 70 degrees, the 30 degrees and the room (7.2 m by 9.6 m, eight reflections 19 to 39 ms after the direct sound and 14 to 22 dB under it) are this skill's choices (on clips, the version with reflections was preferred to the one without: a preference, not a calibration). The file's folder `headphones/` holds its stems, buses and returns, more than the render's own, and the render takes about as long again for its mix and master.
- **The responses** are those of the SADIE II database, subject D1 (a Neumann KU100 dummy head), 72 directions around the head at ear height, shipped with the skill with their licence ([sources-and-rights.md](sources-and-rights.md#head-responses)).

## Sources

The works cited here by author and year are listed in full in [sources.md](sources.md#performance-and-mixmd).

