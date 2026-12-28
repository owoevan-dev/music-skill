<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/brand/logo-dark-1200.png">
    <img src="assets/brand/logo-1200.png" alt="music-skill" width="440">
  </picture>
</p>

<p align="center">
  <strong>English</strong> ·
  <a href="README.zh-TW.md">繁體中文</a> ·
  <a href="README.zh-CN.md">简体中文</a> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.ko.md">한국어</a>
</p>

<p align="center">
  <a href="https://github.com/owoevan-dev/music-skill/actions/workflows/tests.yml"><img src="https://github.com/owoevan-dev/music-skill/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/licence-MIT-111111" alt="Licence: MIT"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-111111" alt="Python 3.10 or newer">
</p>

<p align="center"><strong>Don't generate it. Compose it.</strong></p>

In short: music-skill installs as an [Agent Skill](https://agentskills.io), but what it holds is a complete music production system that an AI agent runs. It writes the score, checks it, performs it, renders it, mixes it and masters it, all the way through.

The agent writes every note, and no audio-generation model is involved. So you get more than an MP3: the WAV, the MIDI, a stem per part and the whole project file. Don't like a note? Change that note and render again.

https://github.com/user-attachments/assets/a9705e16-6e01-4dbc-8bc5-117e2d6fb41f

## What it is, and what it isn't

| It is | It isn't |
|---|---|
| A complete pipeline from your request to a mastered file | A tool that turns a sentence straight into audio |
| A project file in which every note can be changed, with MIDI and stems | A singer or a lyricist (instrumental music only, for now) |
| Each piece's score reviewed and its mix measured; over 350 automated tests on the software itself | Something that tells you a piece sounds good: that is for people to hear |
| A platform you can extend with plugins, VST3 and SFZ | A closed tool limited to its built-in sounds |

## What it can do

- **Composition**: piano, orchestral, rock, jazz, electronic, lo-fi, game and anime music, each with a writing guide. Pieces of up to 30 minutes and 64 parts, with changes of meter and tempo. Each piece starts from twelve words drawn at random: the agent links them with your request into one scene, and the scene decides what you left open, so two pieces from one request come out less alike. You can give your own words, or none.
- **Sounds**: 32 sampled sound banks (pianos, orchestra, band, world instruments…), built-in synthesizers and drum machines, and Surge XT, by the Surge Synth Team, with its 3,008 patches. From 0.14, also your own VST3 instruments and effects, and SFZ libraries played directly; from 0.18, also recordings and sound effects of your own, placed in the piece.
- **Performance**: not a machine's rigid timing. Each player drifts a little in time and loudness, a chord's notes don't land at once, leads can play legato and guitars can bend.
- **Mixing and mastering**: buses, reverbs, sidechain ducking, tempo-synced delays, filter sweeps, Surge XT's effects and the 75 Airwindows algorithms inside them, mastered to a loudness target you set.
- **Checks**: `review` asks about the score (harsh intervals, parallel fifths and octaves, places that miss the plan), `analyze` measures loudness and spectrum, and `compare` shows what changed between two versions.
- **Outputs**: MP3, WAV, FLAC, MIDI and stems; game loops with their loop points written into the files; and piano-roll videos.

## Extend it yourself (new in 0.14)

From this version on, music-skill is not a fixed set of tools but a platform that can grow.

- **Make plugins**: style packs, synth presets and Surge XT patches, sound bank recipes, line-ups, rhythm patterns and processing tools can all be plugins in your own GitHub repository, which others install with one command. Going further, a plugin can run code: a command that turns a render into a video, for example, and from 0.18 also functions that help write the notes, questions of its own in the review, and instruments and effects. How to make one: [plugins.md](skills/music-production/references/plugins.md); a template: [plugin-example](skills/music-production/references/plugin-example/). For a complete example, see the demonstration project [chuuni-titles](https://github.com/owoevan-dev/chuuni-titles): it gives a piece a second, wildly dramatic title.
- **Bring your own VST3** (tested on Windows so far): you can try the VST3 synths and effects you own. The agent can't hear, so it first runs a compatibility check that measures whether any note stays silent, whether the sound is an octave off and whether its bend range is right, and hands that to `review`. See [setup.md](skills/music-production/references/setup.md#vst3-instruments).
- **SFZ libraries**: many free SFZ pianos and orchestral libraries play directly through sfizz. See [setup.md](skills/music-production/references/setup.md#sfz-instruments-sfizz).

Safety is part of it: the skill tells the agent to install or enable a plugin only on your word; versions are pinned and every file is checked against its hash; a plugin that runs code stays off until it is enabled with `--code`. Such a plugin then runs with your own rights, with no sandbox, so install plugins only from authors you trust.

The plugin interface (version 1) changes with the skill: the [changelog](CHANGELOG.md) names each change and what a plugin's author has to change. A piece that uses no plugin renders the same whatever plugins you have installed.

> **A side note**: the maintainer originally planned to move to 1.0 after 0.6–0.8, but each version brought new ideas before it was done, and so here we are at 0.20. Plugins exist for the same reason: there are plenty more ideas, and putting them all into music-skill would take it past 0.30 and make it bloated, so it leaves room to build them separately. If you're interested, you're welcome to make the plugins you like; as music-skill grows more stable, the range of pull requests it accepts will widen step by step (today's range is in [CONTRIBUTING.md](CONTRIBUTING.md)).

## The model matters

The agent writes every note, so the model matters a great deal: we recommend Claude Opus or Sonnet, and every example below was made by Claude Opus 5.6. On the same requests, the maintainer preferred the pieces of Claude models to those of GPT-6.3 Astra through the Codex CLI. That is one listener's judgment, not a benchmark; the skill itself runs the same way with each. To compare for yourself, release [examples-5](https://github.com/owoevan-dev/music-skill/releases/tag/examples-5) holds one piece by each of six models, made with 0.7.0.

## Listen

Six pieces by Claude Opus 5.6 at xhigh or max effort, chosen by the maintainer from eighteen it made with 0.17.0. Each was made in one run from one request, which named the style, the instruments and the outline (section by section for the three piano solos), said what the maintainer had liked in earlier pieces and asked for several rounds of revision; the agent chose the title and what the request left open, wrote every note, and reviewed and revised its own work. Nobody commented on the music while it was being written, and nobody edited the notes. The recordings are rendered with 0.18.0: what was played on the older piano plays on the Salamander, about as loud as before. Each page sums up what was asked for and shows the twelve words the piece drew and the scene the agent made of them.

<table>
<tr>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/twenty-called-nineteen-answered.mp3"><img src="docs/images/twenty-called-nineteen-answered.jpg" alt="Twenty Called, Nineteen Answered: a moment of its piano roll"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/twenty-called-nineteen-answered.mp3">Twenty Called, Nineteen Answered</a></b><br>battle folk, for fiddles, plucked strings and hand drums, 4:22<br><sub><a href="examples/twenty-called-nineteen-answered">how it was made</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/while-the-ink-is-still-wet.mp3"><img src="docs/images/while-the-ink-is-still-wet.jpg" alt="While the Ink Is Still Wet: a moment of its piano roll"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/while-the-ink-is-still-wet.mp3">While the Ink Is Still Wet</a></b><br>a Chinese-style song without words, led by an erhu, 4:20<br><sub><a href="examples/while-the-ink-is-still-wet">how it was made</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/nettlewing.mp3"><img src="docs/images/nettlewing.jpg" alt="Nettlewing: a moment of its piano roll"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/nettlewing.mp3">Nettlewing</a></b><br>a concert piano and strings over drum and bass, 3:52<br><sub><a href="examples/nettlewing">how it was made</a></sub></td>
</tr>
<tr>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/whale-on-a-pin.mp3"><img src="docs/images/whale-on-a-pin.jpg" alt="Whale on a Pin: a moment of its piano roll"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/whale-on-a-pin.mp3">Whale on a Pin</a></b><br>solo piano, a dark rock song arranged for two hands, 4:10<br><sub><a href="examples/whale-on-a-pin">how it was made</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/homeward-by-squid-light.mp3"><img src="docs/images/homeward-by-squid-light.jpg" alt="Homeward by Squid-Light: a moment of its piano roll"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/homeward-by-squid-light.mp3">Homeward by Squid-Light</a></b><br>solo piano, a slow ballade in the manner of anime song arrangements, 4:56<br><sub><a href="examples/homeward-by-squid-light">how it was made</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/the-dandelion-strikes-twelve.mp3"><img src="docs/images/the-dandelion-strikes-twelve.jpg" alt="The Dandelion Strikes Twelve: a moment of its piano roll"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/the-dandelion-strikes-twelve.mp3">The Dandelion Strikes Twelve</a></b><br>solo piano, a concert waltz with variations, 5:25<br><sub><a href="examples/the-dandelion-strikes-twelve">how it was made</a></sub></td>
</tr>
</table>

Compositions and recordings are CC0; the recordings are MP3 files on the release [examples-7](https://github.com/owoevan-dev/music-skill/releases/tag/examples-7). The nine examples of 0.12.0, by Claude Opus 5.5, are on the release [examples-6](https://github.com/owoevan-dev/music-skill/releases/tag/examples-6), the six of 0.7.0, by six models, on [examples-5](https://github.com/owoevan-dev/music-skill/releases/tag/examples-5). [Before and after](examples/before-after) changes one note of a short piece, and `compare` shows everything in the render that changed with it: the part, its bus, the reverb's tail and the master.

## Quick start

1. Install the skill. In Claude Code:

   ```
   /plugin marketplace add owoevan-dev/music-skill
   /plugin install music-skill@music-skill
   ```

   In the Codex CLI: `codex plugin marketplace add owoevan-dev/music-skill`, then `codex plugin add music-skill@music-skill`. Other agents: `npx skills add owoevan-dev/music-skill`.
2. Ask your agent to set up the renderer and the sound banks. It runs the commands under [Install](#install): about 4 GB of downloads, then about five minutes on our test machine.
3. Ask for a piece in plain words:

   > Write a one-minute looping town theme for my RPG: recorder, harp and light strings.

You get an MP3 and a WAV, the MIDI, a stem per part, the buses and reverb returns that add up to the mix, and the project file.

### How long it takes

Say how much work you want in plain words ([what the agent does for each](skills/music-production/SKILL.md#how-much-work)):

| You say | You get | On our runs |
|---|---|---|
| "quickly", "in a few minutes", "a rough version first" | a short piece (about a minute unless you name a length), written in one go: its score is checked, then it is rendered once, and again only if something is wrong | 5 to 10 minutes |
| nothing about it | written step by step, with one or two rounds of revision | 10 to 30 minutes |
| "take your time", "polish it", or a number of rounds | rounds until nothing is worth changing, or as many as you name | hours, in earlier pieces with many rounds |

You can listen as soon as the first version is rendered. Expect a quick piece to be rougher, since it gets no round of revision; you can have it carried on later. The first two times are Claude Opus 5.6's at high effort on one PC. The effort setting makes a large difference: at max, the same request took 2.3 times as long.

To make one of the three your default, say so once ("from now on, quick unless I say otherwise"). The agent adds a line to the file it reads in every session (`~/.claude/CLAUDE.md` for Claude Code, `~/.codex/AGENTS.md` for Codex), so each agent needs telling once. What you say for a piece still comes first.

> **Making a game?** [sfx-skill](https://github.com/owoevan-dev/sfx-skill) designs its sound effects the same way: every sound is built from editable layers, with no audio-generation model, and exports to Godot, Unity, Unreal, Roblox and the web.

## Why not just generate it?

| | A text-to-music model | music-skill |
|---|---|---|
| Changing one note | regenerate the piece or a section | edit the note; the parts it does not affect can come from the cache |
| What you get | an audio file | audio, MIDI, a stem per part and the project |
| Where the sounds come from | inside the model | recorded instruments and synthesizers, each named with its licence |
| Fitting a scene or a level | roughly | to the bar: loop points, hit points, exact lengths |
| The same piece again | a new take | the same audio from the same project on the same computer (Surge XT, and VST3 and music-skill plugins whose output varies, aside) |

If Claude or another agent is already cutting your video or building your game, it knows what the music has to fit: how long each scene runs, where the cuts land, when the narration starts, how a level loops. It can write to those numbers, with a swell that peaks on the reveal, a quieter bed under the voice, a loop as long as the level, and when the edit changes, rewrite just the bars that moved.

## How is this different from asking a model for a MIDI file?

A MIDI file carries notes and performance instructions but no sound: what you hear depends on the instruments and settings that play it. music-skill starts from the notes and goes on to a finished recording:

| | A model's MIDI file | music-skill |
|---|---|---|
| Sound | none of its own: it depends on what plays it and how that is set up | a recorded instrument, a Surge XT patch or a synthesizer chosen for each part, rendered to audio |
| Performance | the timing, velocities and controllers the model wrote | each player's timing, dynamics, swing, legato and bends |
| Mix and master | no rendered mix or master | buses, EQ, compression, reverbs, sidechain and delays, mastered to a loudness target you set |
| Fit to the instruments | no check comes with the file | notes are checked against the keys a sampled preset covers; for synthesizer sounds with known figures, `review` can point out a slow attack and, in sustained parts, an early decay |
| How it is written | the file alone doesn't show | a plan first, then questions: `review` asks about the score against the plan, and the agent answers with a change or a written decision |
| What you get | a MIDI file | WAV, FLAC and MP3, a stem per part, the project and the MIDI, and for a looping piece a WAV with its loop points and its tail folded back into the start of the loop |
| Changing a note | edit the file; how it sounds still depends on what plays it | render again: parts whose inputs did not change can reuse their cached audio, and `compare` reports what changed |

## How it works

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/pipeline-dark.svg">
    <img src="docs/images/pipeline.svg" alt="Write, Check, Perform, Render, Mix, Measure" width="900">
  </picture>
</p>

<details>
<summary><b>The six steps in detail</b></summary>

1. **Write.** The agent settles what the request asks, then draws twelve words at random for the piece and links the request and all twelve into one whole, a scene or a story, which decides what the request left open: the title, the form, the sounds. It writes a plan (what identifies the piece, where its high point is and by what means, what each section commits to), then the project file. Every note's pitch and length go in the score; how it is played (velocity, timing, release) is kept separately. A longer piece is usually written by a short Python script the agent creates, so voicings, bass lines and drum patterns stay readable. `studio.py start` writes its first version: the sections and parts named, each part's instrument found in the installed banks, and a small builder that keeps the books (stable note ids, how each note is played, every note checked against the keys its instrument has samples for). The score can change meter from section to section, and, for most styles, a writing vocabulary (`studio.py vocabulary`) lists progressions, cadences, textures and rhythms that published sources document, for the agent to start from or vary.
2. **Check the score.** `review` opens with three tables counted from the score (the parts that sound in each section, how often the chord changes, the melody's rhythm) and reads the score against the plan, asking where they differ. It lists sustained minor seconds and ninths between parts; names every note outside the written chords as a passing note, a suspension or another embellishing tone, asking about those not resolved by step; and lists parallel fifths and octaves between independent parts and close intervals too low in the register. Every question has an identifier, and a written decision that begins with it answers it; a question still open at the end is named when the piece is handed over.
3. **Perform.** A performance model adds the kind of deviation players produce: a slow wander in timing and loudness for each player, a laid-back bass, phrase arches, chords whose notes are not struck or released together. Sampled leads can slur and bend. A new piece is also rendered with performance defaults, each of which can be switched off: one tempo line for every part, easing at the ends of phrases, before each section and into the close; swells on sustained instruments; a piano pedalled with the harmony and its melody brought out; strummed guitar chords; a drum backbeat a hair late; hi-hat and ride strokes that are not all equally loud. The render records what it applied.
4. **Render.** FluidSynth plays each sampled part on its own instrument from licensed SoundFont banks. Electronic parts play on built-in synthesizers and drum machines, or on presets of the Surge XT synthesizer. An electric guitar or bass can be played string by string, with palm mutes and dead strokes, through an amplifier with five guitar voices and a bass voice. A sustained solo line on one of 19 listed presets can also ask for an instrument of its own, its recorded takes rebuilt from a model of their partials and noise with each note's attack kept, or for a makeover with a stated purpose; neither comes by default. From 0.14, a part can also play on a VST3 instrument of your own, or an SFZ library through sfizz.
5. **Mix and master.** Parts go through drum, bass, rhythm, ensemble and lead buses and four generated reverbs, then a master chain to the project's loudness target (−14 LUFS in a new piece, a common level for streaming) with the true peak at or below −1 dBTP. With the mix's newer rules the lead stays close to where you write it, and an orchestral piece can say how near it is heard, from among the players to a seat in the hall. Each part can have its own EQ, compressor, noise gate and effects, among them Surge XT's reverbs, chorus, flanger, phaser, rotary speaker, distortion, delay, tape, granular, ring-modulation and frequency-shifting effects and the 75 Airwindows algorithms inside them, and after a Surge XT chain the part comes back to the level it went in at. Before the first render the agent checks every part, settles which parts carry the low end, and decides each part's treatment once, by its role and style, from a catalog that says what each tool does and what the style's published sources document (`studio.py effects`). Orchestral and organ music can skip the compressors and keep their full dynamics; electronic music can add sidechain ducking, tempo-synced delays, filter sweeps and a loud club master. A part can move across the stereo image, and a mix can also come as a headphone version with each part at a direction around your head. From 0.14, a part's chain can also hold your own VST3 effects.
6. **Measure.** `analyze` reports each section's level, spectrum and stereo image, how far the melody sits above the accompaniment, and how the master's tonal balance compares with published measurements of commercial recordings or with a recording you choose. The numbers point at problems; they do not replace listening.

Changing a note synthesizes its part again. A part plays its processed stem from the cache, as a DAW plays a frozen track, while nothing it depends on has changed, including its notes, performance and mix, the tempo as played and any part that its ducking follows. In a piece with the performance defaults, an edit that moves the shared tempo line (one melody note can) has the other parts synthesized again too. Every render mixes all the parts again, so the shared reverbs, their tails and the master follow the change. Each revision is one `round`: it checks the score, renders a draft (the same audio, without the files only delivery needs), measures it and compares it with the previous round, with a short summary of each. `compare` shows what changed between two renders: which parts were synthesized again, and which stems, buses and reverb returns changed, where and by how much.

For a game, a project can loop. The render folds the reverb tail back into the loop start and writes the loop points into a WAV and an Ogg file, in the forms Godot and RPG Maker look for, and into the WAV a cue point at every section. It can also split the loop into layers that add up to the mix before mastering, for music that builds as play heats up.

To show a piece, `studio.py video` turns a render into a scrolling piano roll with the master as its sound: every note as it was played, each part named in a legend that lights while it plays (in a large ensemble, the names that do not fit are counted as "+N more"), under 10 MB by default (the size GitHub takes for a video). `studio.py still` draws one moment of it as a picture.

</details>

## More

<a id="install"></a>

<details>
<summary><b>Install</b></summary>

**Where it runs.** On your own computer, through an agent that runs commands there: it is tested in Claude Code and Codex. The setup needs internet access once and keeps its folder for later sessions, from about 1 GB to about 15 GB with every bank. In claude.ai chat and Cowork it has not been tested; a sandbox that is offline or reset between conversations cannot keep the setup.

**Claude Code**

```
/plugin marketplace add owoevan-dev/music-skill
/plugin install music-skill@music-skill
```

To update: in `/plugin`, open it on the Installed tab and choose **Update now**, or run `claude plugin update music-skill@music-skill` in a shell. A third-party marketplace does not update by itself unless you turn that on for it (the Marketplaces tab in `/plugin`).

**Codex CLI**

```
codex plugin marketplace add owoevan-dev/music-skill
codex plugin add music-skill@music-skill
```

To update: `codex plugin marketplace upgrade music-skill`, then `codex plugin add music-skill@music-skill` again.

**Other agents**

```
npx skills add owoevan-dev/music-skill
```

To update: `npx skills update`.

Or copy `skills/music-production` into your agent's skills folder.

**The renderer**, once per machine. Your agent can run these for you. In the commands, `<folder>` is a folder you choose outside the skill's own folder; the setup stays there. Later sessions look for the configuration only in `~/.music-skill/` or where `MUSIC_SKILL_CONFIG` points; [setup.md](skills/music-production/references/setup.md#where-later-sessions-find-the-configuration) says how.

Python 3.10 or newer with NumPy. On Linux and macOS a virtual environment keeps NumPy apart from the system's Python and makes `python` the command below (Debian and Ubuntu need `sudo apt install python3-venv` first):

```
python3 -m venv .venv && . .venv/bin/activate        # Windows: py -m venv .venv, then .venv\Scripts\activate
python -m pip install -r skills/music-production/requirements.txt
```

The piano-roll video and picture also need Pillow, which the setup leaves to you: `python -m pip install pillow`.

Windows x64 downloads pinned portable builds of FluidSynth and FFmpeg, and the Surge XT synthesizer and its effects (Surge XT Effects, from the same archive) with the plugin host that runs them (about 55 MB) and its 3,008 patches (about 217 MB); keep only a basic set of fifty, picked by measurement, with `--no-surge-catalog`, or leave out all of Surge with `--no-surge`:

```
python skills/music-production/scripts/bootstrap.py --runtime <folder>/.runtime --config <folder>/local-config.json
```

Linux (Ubuntu 24.04, Debian 13 or newer) and macOS use the system packages; Surge XT and its patches are downloaded as on Windows (on Linux, for x86-64):

```
sudo apt install fluidsynth ffmpeg libarchive-tools        # macOS: brew install fluid-synth ffmpeg
python skills/music-production/scripts/bootstrap.py --system --runtime <folder>/.runtime --config <folder>/local-config.json
```

On macOS, Homebrew's `ffmpeg` cannot write a game loop's Ogg copy (`loop.ogg`). For it, run `brew install ffmpeg-full` and add `--ffmpeg "$(brew --prefix ffmpeg-full)/bin/ffmpeg"` to the bootstrap.

Then the sound banks, as this project built them: all thirty-two are about 4 GB to download and 10 GB installed, and the downloads stay in the runtime folder unless you add `--delete-sources`, so keep about 14 GB free. `--only orchestra`, `band`, `world` or `examples` (the banks the examples use) installs a group, or name the banks (`--only vcsl,rusty`); a project that needs a bank you haven't installed stops with the command that adds it. `--from-source` builds the banks from their publishers' samples instead. `--tier lite` installs each bank's lite edition instead, every sample encoded as Ogg Vorbis inside the SoundFont: all thirty-two are then about 1.7 GB to download and 1.2 GB installed. The six FreePats banks are made lite at install, which matches their locked hash with the FFmpeg the Windows setup pins; with the system FFmpeg of Linux and macOS it may not, and then they stay full, as any bank does whose lite edition does not match. The lite editions are lossy copies, offered to save space; the default stays the full banks.

```
python skills/music-production/scripts/fetch_soundbanks.py --config <folder>/local-config.json --runtime <folder>/.runtime --output <folder>/local-config.studio.json
```

No GPU, no account, no audio model. Every tool and bank the setup downloads comes from its publisher or this project's own release and is checked against a pinned hash.

**What it runs, fetches and sends.** The skill runs its Python scripts, FluidSynth, FFmpeg and, if installed, Surge XT, all on your computer, and renders offline; where you add them, also the VST3 plugins and the `sfizz_render` you name in your configuration, and the code of a music-skill plugin you enabled to run it (`plugin enable --code`: its commands, and from 0.18 its functions, review questions, instruments and effects), all of which run with your rights. Its own downloaders fetch tools and sound banks only from github.com and GitHub's download hosts (api.github.com, raw.githubusercontent.com, objects.githubusercontent.com, release-assets.githubusercontent.com, and codeload.github.com for a plugin's archive; the skill tells the agent to run `plugin add`, and `install` for an item of the trusted list, only on your word), the pedalboard wheel for Surge XT from PyPI's file host (files.pythonhosted.org) and, when a bank is built from its sources, from the University of Iowa's theremin.music.uiowa.edu, and they refuse a redirect to any other host. A plugin's sound bank is the one exception: `plugin fetch`, run only on your word, downloads it from the host its recipe names (its author's own page) and follows that host's redirects over HTTPS, naming each. The setup checks the pedalboard wheel against its pinned size and SHA-256 and has pip install that file without going online; NumPy comes through pip, from PyPI unless you have set pip to use another package index. It sends nothing: no telemetry, no account, no uploads ([PRIVACY.md](PRIVACY.md)).

</details>

<details>
<summary><b>Using it</b></summary>

Ask your agent in plain words:

> Write a 90-second instrumental for the title screen of my puzzle game: warm, a little melancholic, piano and strings.

> Make an anime-opening-style track in TV size: a guitar band with a piano melody.

> Write a looping cue for a sad scene in my visual novel: soft piano and cello, quiet enough to read over.

> Write two minutes for full orchestra: a sunrise, from a quiet horn solo to the whole orchestra.

> Make a synthwave cue for a night drive in my racing game: 100 BPM, a gated snare and a gliding lead.

> Write a bossa nova for a rainy café scene: nylon guitar, flute and a soft kit.

> Start from these words instead of random ones: lighthouse, ferry, frost.

> No random words for this one.

> Make a piano-roll video of the finished piece for my project page.

> Build an instrument from my own samples in ~/samples/kalimba (files named like kalimba_C4.wav) and use it for the melody.

> The chorus melody in bar 33 is too busy. Simplify it and render again.

> What changed from the last version? Let me hear the difference.

> Send me the MIDI and the stems too.

> Play the lead on the VST3 synth I installed.

> Install this style pack and write a piece in its style: https://github.com/<owner>/<repo>@<full commit id>

</details>

<details>
<summary><b>Sound banks</b></summary>

| Instruments | Banks | Licence |
|---|---|---|
| Pianos and keyboards | The [Salamander Grand Piano V3](https://rytmenpinne.wordpress.com/sounds-and-such/salamander-grandpiano/), a Yamaha C5 recorded at sixteen strengths, by Alexander Holm, from the sfzinstruments project's [FLAC edition](https://github.com/sfzinstruments/SalamanderGrandPiano), each recording trimmed and levelled here and repaired where footsteps and knocks were found; Steinway B, a Kawai grand, upright pianos, harpsichords, Yamaha TX81Z FM voices and a pipe organ from VCSL, by Versilian Studios; the Osiris Piano, recorded with and without the sustain pedal, by Versilian Studios and Karoryfer Samples | CC0; Salamander: declared public domain by its author in 2022, before that [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) |
| Orchestra | Strings (also by section, tremolo and pizzicato), brass, trombone, tuba, double bass, woodwinds, piccolo and glockenspiel from VSCO 2 Community Edition, by Versilian Studios; harp, mallets, tubular bells, timpani and orchestral percussion from VCSL; horn, bass trombone, clarinets, flutes, solo strings and percussion from the University of Iowa Electronic Music Studios | CC0; Iowa: free for any use without restrictions |
| Band | FreePats FSBS electric guitars (two distorted, one clean, one recorded direct from the pickup); Bass YR, picked and finger, samples by Andrea Biasior; from Karoryfer Samples, Big Rusty Drums, a five-string bass, a pizzicato double bass, an archtop guitar, a baritone sax and a tuba; a solo cello by Karoryfer Lecolds and bigcat instruments; a nylon-string classical guitar from the University of Iowa Electronic Music Studios | CC0; Iowa: free for any use without restrictions |
| Solo and world | Tenor sax, saxello, recorders, ocarina, harmonicas, folk harp, dan tranh, psaltery, kalimbas, balafon and world percussion from VCSL; an erhu; a tenor steel pan; a sung "ah" | CC0; steel pan: Unlicense |
| Synthesizers | Built-in synthesizers and drum machines; Surge XT with its 3,008 factory and third-party patches, fifty of them picked by measurement, and Surge XT Effects; optional and installed by default | built in: MIT; Surge XT and Surge XT Effects: GPL-3.0-or-later, run by separate GPL programs |
| Everything else | MuseScore MS Basic | MIT |

Every recorded bank the setup can install is CC0, free for any use without restrictions (the Iowa recordings) or declared public domain by its author (the Salamander piano and the steel pan), so, as we read them, what you make with them needs no credit. Surge XT and Surge XT Effects are GPL-3.0-or-later and run only inside separate GPL programs of this project: `surge_host.py` and `surgefx_host.py` for a part of engine `surge` and a `mix.surge_fx` chain, and, where you configure them as VST3 plugins, the general host `vst3_host.py`, in which every VST3 plugin you configure runs; the GPL covers the programs, not the music they play. MS Basic, the General MIDI bank that other parts fall back to, is MIT: its notices go with copies and adaptations of the bank, and music played on it needs no credit either. [THIRD_PARTY.md](THIRD_PARTY.md) lists the sources and how we read each licence.

</details>

<details>
<summary><b>How well it works</b></summary>

`selfcheck.py` runs 367 checks (282 without a renderer configuration), from MIDI round trips and archive safety to real renders. In its test piece, a one-note revision synthesizes one part again, and `compare` finds the change from that note on, in every file it reached and nowhere else. The older single-room mix reproduces an earlier release bit for bit. The loudness meter reads −3.01 LUFS for the BS.1770 reference tone. CI runs these checks, renders included, on Ubuntu with FluidSynth 2.3 and FFmpeg 6.1, on macOS with FluidSynth 2.6 and FFmpeg 9.1, and on Windows with the pinned FluidSynth 2.6.4 and FFmpeg 9.0.2 and with Surge XT.

Whether the music is good is another matter, and only listening can tell. The pieces above are the best evidence this repository has.

</details>

<details>
<summary><b>Questions</b></summary>

**Can I use the music in a video, a game or a commercial release?** With the standard setup, yes, and you need not credit music-skill or the sound banks it installs. For recordings, instruments or plugins you add, check their terms and pass on the credits they ask for. Before you share a project that holds someone else's files or presets, check that you may. MS Basic's MIT licence asks nothing of music played on it, and the GPL of FFmpeg, Surge XT and Surge XT Effects covers the programs, not the music that passes through them. Whether you hold a copyright in music an agent wrote for you depends on your country's law and on how much of it you shaped.

**Which agents can use it?** Any agent that loads Agent Skills, can run Python and writes the notes itself: Claude Code and the Codex CLI as a plugin, and others through `npx skills`.

**Does it need the internet or a GPU?** No GPU. The internet only for the setup and for what you ask it to download later (a plugin, a sound bank); rendering runs offline on the CPU. The skill sends your project files to no one. Your agent sends what it reads to its own model, and a plugin whose code you turned on or a VST3 plugin you added is a program of its own that may go online.

**Can I use my own instruments?** Yes, in more than one way: SF2 banks (`studio.py add-soundfont`), your own VST3 instruments and effects (`studio.py add-vst3`), SFZ libraries through sfizz (`studio.py add-sfz`), or your own recordings (`soundbank.py folder` builds a bank in one command). What you add keeps its own licence, so check it before you publish music made with it.

**Can I make plugins and share them?** Yes, that is what 0.14 is for. A plugin lives in your own repository; this project neither reviews nor hosts plugins, and recommends none; authors share theirs in the [Plugins](https://github.com/owoevan-dev/music-skill/discussions/categories/plugins) category of Discussions. How to make one, the template and the check (`plugin check`) are in [plugins.md](skills/music-production/references/plugins.md).

</details>

<details>
<summary><b>Limits</b></summary>

- It doesn't sing or write lyrics.
- The agent can't hear. `review` and `analyze` find problems; whether it sounds good is for people to judge, and the skill tells the agent never to claim it listened.
- VST3 is tested on Windows so far. Without the plugin's window, the agent sets parameters one by one and can't hear the result, so for a particular sound use the plugin's presets, or set it in its window yourself. The host gives plugins no tempo or bar position, so tempo-synced effects do not follow the piece's tempo.
- sfizz installs from the trusted list on Windows only (`studio.py install sfizz`); on Linux and macOS, install `sfizz_render` yourself and name it with `add-tool sfizz`.
- The sound is limited by the free banks: the YR bass has one velocity layer, the strings attack slowly, the marimba, xylophone and piccolo are sparsely sampled, and a sampled guitar's bend repitches the whole sample.
- There is no steel-string acoustic guitar, choir, or East Asian instrument beyond the erhu and the đàn tranh yet; such parts fall back to MS Basic's sparse General MIDI sounds, or to sounds you add.
- Surge XT's oscillators start at a random phase, so a Surge part differs slightly each time it is synthesized, and some Surge XT effects (Tape, for one), VST3 plugins and music-skill plugins vary from take to take too; the render cache keeps one take until its inputs change. Everything else renders identically every time on the same computer.
- Long pieces with many synth or effected parts use a lot of memory; when memory is short, the renderer runs fewer parts at once, or you can set `--jobs`.
- On Linux and macOS the system's FluidSynth and FFmpeg can render samples slightly differently from Windows's pinned builds.

</details>

## Documentation

| | |
|---|---|
| [SKILL.md](skills/music-production/SKILL.md) | The workflow the agent follows, and its main commands |
| [plugins.md](skills/music-production/references/plugins.md) | Plugins: installing, using and making your own |
| [schema.md](skills/music-production/references/schema.md) | The project file: score, performance and mix |
| [arrangement.md](skills/music-production/references/arrangement.md) | Form, melody, voicing and the jobs of the parts |
| [performance-and-mix.md](skills/music-production/references/performance-and-mix.md) | Performance and the bus chain |
| [measuring.md](skills/music-production/references/measuring.md) | Reading `analyze` and `compare` |
| [soundbanks.md](skills/music-production/references/soundbanks.md) | The sound banks and adding your own; their presets, measured quirks and building a bank in the files it links |
| [outputs.md](skills/music-production/references/outputs.md) | What each command writes, key by key, and the render folder's contract |
| [Genre guides](skills/music-production/references) | Electronic music and techno, hip-hop beats and trap, jazz, blues, bossa nova and funk, rock and metal, pop and ballads, film scores and horror, anime openings, game and scene music, orchestra, baroque, organ, piano and chamber music |
| [setup.md](skills/music-production/references/setup.md) | Installing the renderer on Windows, Linux and macOS; VST3, SFZ and the trusted list |
| [sources-and-rights.md](skills/music-production/references/sources-and-rights.md) | Using outside scores, MIDI and samples |

## Contributing

Bug reports, listening notes and sound bank suggestions are welcome as [issues](https://github.com/owoevan-dev/music-skill/issues). Questions and ideas go to [Discussions](https://github.com/owoevan-dev/music-skill/discussions), where you can also share music you made with the skill, and plugins you made in its [Plugins](https://github.com/owoevan-dev/music-skill/discussions/categories/plugins) category. Pull requests to the documents and translations are welcome; [CONTRIBUTING.md](CONTRIBUTING.md) says what is open for now and how a pull request goes.

## Thanks

What you hear from music-skill rests on work that other people share openly. Thanks to Claes Johanson, the Surge Synth Team and everyone who made a patch for Surge XT; to Alexander Holm, who recorded the Salamander piano, and kinwie, who made its FLAC edition; to Versilian Studios, Ivy Audio, Karoryfer Samples, FreePats, Andrea Biasior, Jeff Learman, the University of Iowa Electronic Music Studios and the sfzinstruments project for the recordings they share, and to bigcat instruments for the Karoryfer x bigcat cello; to Frank Wen, Michael Cowgill and S. Christian Collins, who made the SoundFonts that MS Basic builds on; to Chris Johnson, who wrote Airwindows; and to the developers of FluidSynth, FFmpeg, NumPy, pedalboard and MuseScore. The full list, with sources and licences, is in [THIRD_PARTY.md](THIRD_PARTY.md). A name here does not mean that its owner took part in this project or endorses it.

## Licence

[MIT](LICENSE) for this project's own code and documentation, except the three plugin hosts named below; third-party data, measurements of it and quoted excerpts keep their own terms, listed in [THIRD_PARTY.md](THIRD_PARTY.md). The example recordings and compositions are dedicated to the public domain under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). Third-party tools and sound banks keep their own licences and are not in this repository: the tools and the default bank, MS Basic, come from their publishers, and the thirty-two optional banks, by default, from this project's release, twenty-six built from the publishers' samples and six repacked unchanged from FreePats. `skills/music-production/scripts/surge_host.py` and `surgefx_host.py` are GPL-3.0-or-later, the licence of the Surge XT and Surge XT Effects they run, and so is `vst3_host.py`, the general host of the VST3 plugins you configure; pedalboard, which loads them, is GPL-3.0. The pictures of the examples are drawn by code from their project files, their lettering in Noto Sans TC (SIL Open Font License), and the logo's lettering is Noto Serif TC (SIL Open Font License) turned into outlines. VST is a registered trademark of Steinberg Media Technologies GmbH.
