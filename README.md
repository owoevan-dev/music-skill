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

With music-skill installed, an AI agent such as Claude Code or Codex can write music for you. It comes as an [Agent Skill](https://agentskills.io) and holds a complete music production system: the agent writes every note into a score, and the system checks the score, plays it on sampled instruments and synthesizers, then mixes and masters it. No audio-generation model is involved.

You get the piece as MP3, WAV and FLAC, its MIDI, a stem for each part and the whole project file. If you don't like a note, change it and render again. You can also [extend the system](#extend-it) with plugins, your own VST3 instruments and SFZ libraries.

For now it makes instrumental music only, without singing or lyrics. The agent can check a score and measure a mix, but it can't hear, so whether a piece sounds good is for you to judge.

https://github.com/user-attachments/assets/a9705e16-6e01-4dbc-8bc5-117e2d6fb41f

## Listen

Six pieces by Claude Opus 5.6 at xhigh or max effort. Each was made in one run from one detailed request, which gave the style, the instruments, an outline and what the maintainer had liked in earlier pieces, and asked for several rounds of revision. The agent chose the title and what the request left open, wrote every note, and reviewed and revised its own work. Nobody commented on the music while it was being written, and nobody edited the notes. The recordings were rendered again with 0.18.0, which plays the piano parts on the Salamander.

<table>
<tr>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/twenty-called-nineteen-answered.mp3"><img src="docs/images/twenty-called-nineteen-answered.jpg" alt="Twenty Called, Nineteen Answered: a moment of its piano roll"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/twenty-called-nineteen-answered.mp3">Twenty Called, Nineteen Answered</a></b><br>battle folk, for fiddles, plucked strings and hand drums, 4:22<br><sub><a href="examples/twenty-called-nineteen-answered">how it was made</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/while-the-ink-is-still-wet.mp3"><img src="docs/images/while-the-ink-is-still-wet.jpg" alt="While the Ink Is Still Wet: a moment of its piano roll"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/while-the-ink-is-still-wet.mp3">While the Ink Is Still Wet</a></b><br>a Chinese-style song without words, led by an erhu, 4:20<br><sub><a href="examples/while-the-ink-is-still-wet">how it was made</a> · <a href="https://github.com/owoevan-dev/piano-paraphrase#listen">its chorus on solo piano</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/nettlewing.mp3"><img src="docs/images/nettlewing.jpg" alt="Nettlewing: a moment of its piano roll"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/nettlewing.mp3">Nettlewing</a></b><br>a concert piano and strings over drum and bass, 3:52<br><sub><a href="examples/nettlewing">how it was made</a></sub></td>
</tr>
<tr>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/whale-on-a-pin.mp3"><img src="docs/images/whale-on-a-pin.jpg" alt="Whale on a Pin: a moment of its piano roll"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/whale-on-a-pin.mp3">Whale on a Pin</a></b><br>solo piano, a dark rock song arranged for two hands, 4:10<br><sub><a href="examples/whale-on-a-pin">how it was made</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/homeward-by-squid-light.mp3"><img src="docs/images/homeward-by-squid-light.jpg" alt="Homeward by Squid-Light: a moment of its piano roll"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/homeward-by-squid-light.mp3">Homeward by Squid-Light</a></b><br>solo piano, a slow ballade in the manner of anime song arrangements, 4:56<br><sub><a href="examples/homeward-by-squid-light">how it was made</a></sub></td>
<td width="33%" valign="top"><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/the-dandelion-strikes-twelve.mp3"><img src="docs/images/the-dandelion-strikes-twelve.jpg" alt="The Dandelion Strikes Twelve: a moment of its piano roll"></a><br><b><a href="https://github.com/owoevan-dev/music-skill/releases/download/examples-7/the-dandelion-strikes-twelve.mp3">The Dandelion Strikes Twelve</a></b><br>solo piano, a concert waltz with variations, 5:25<br><sub><a href="examples/the-dandelion-strikes-twelve">how it was made</a></sub></td>
</tr>
</table>

The compositions and recordings are CC0. Nine older examples, by Claude Opus 5.5, are on the release [examples-6](https://github.com/owoevan-dev/music-skill/releases/tag/examples-6). [Before and after](examples/before-after) changes one note of a short piece and shows everything in the render that changed with it.

## Which model to use

The agent writes every note, so the model matters a great deal: we recommend Claude Opus or Sonnet. On the same requests, the maintainer preferred the pieces of Claude models to those of GPT-6.3 Astra through the Codex CLI. That is one listener's judgment, not a benchmark; the skill itself runs the same way with each. To compare for yourself, release [examples-5](https://github.com/owoevan-dev/music-skill/releases/tag/examples-5) holds one piece by each of six models, made with 0.7.0.

## Quick start

1. Install the skill. In Claude Code:

   ```
   /plugin marketplace add owoevan-dev/music-skill
   /plugin install music-skill@music-skill
   ```

   In the Codex CLI: `codex plugin marketplace add owoevan-dev/music-skill`, then `codex plugin add music-skill@music-skill`. Other agents: `npx skills add owoevan-dev/music-skill`.
2. Ask your agent to set up the renderer and the sound banks. It runs the commands under [Install](#install): with every sound bank, about 4 GB to download, then about five minutes on our test machine.
3. Ask for a piece in plain words:

   > Write a one-minute looping town theme for my RPG: recorder, harp and light strings.

### How long it takes

Say how much work you want in plain words ([what the agent does for each](skills/music-production/SKILL.md#how-much-work)):

| You say | You get | Roughly, on our runs |
|---|---|---|
| "quickly", "in a few minutes", "a rough version first" | a short piece (about a minute unless you name a length), written in one go, checked, then rendered once, and again only if something is wrong | 5 to 10 minutes |
| nothing about it | written step by step, with one or two rounds of revision | 10 to 30 minutes |
| "take your time", "polish it", or a number of rounds | rounds until nothing is worth changing, or as many as you name | depends on the rounds and the size of the piece; one with ten rounds took 83 minutes, at max effort |

You can listen as soon as the first version is rendered. A quick piece gets no round of revision, so expect it to be rougher; you can have it carried on later. The first two times are Claude Opus 5.6's at high effort; at max, one quick request took 2.3 times as long. The PC was busy with other work during all of these; an idle one may be much quicker.

To make one of the three your default, say so once ("from now on, quick unless I say otherwise"). The agent adds a line to the file it reads in every session (`~/.claude/CLAUDE.md` for Claude Code, `~/.codex/AGENTS.md` for Codex), so each agent needs telling once. What you say for a piece still comes first.

> **Want it for solo piano?** [piano-paraphrase](https://github.com/owoevan-dev/piano-paraphrase) arranges a whole song for two hands and writes the score with fingering. You set how hard, how florid, how free and how dynamic it is, each from 1 to 5. It is still experimental.

## More instruments

[instrument-library](https://github.com/owoevan-dev/instrument-library) is a free (CC0) library of instruments you can add to music-skill: some come from imagined worlds of clockwork, old wood, deep sea and crystal, and others are modelled on real instruments such as the steel-string guitar and the ukulele. It is still growing. Most of the instruments are rebuilt through modelling, guided by measurements of real ones, from material picked out of AI-generated sounds.

## How it works

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/pipeline-dark.svg">
    <img src="docs/images/pipeline.svg" alt="Write, Check, Perform, Render, Mix, Measure" width="900">
  </picture>
</p>

1. **Write.** The agent settles what you asked for, then draws twelve words at random and links them with your request into one scene or story. That decides what you left open, so two pieces from one request come out less alike. You can give your own words, or none. A plan comes next, then the notes. There are writing guides for piano, orchestral, rock, jazz, electronic, lo-fi, game and anime music, and a piece can run to 30 minutes and 64 parts, with changes of meter and tempo.
2. **Check.** `review` holds the score against the plan and against the keys each sampled instrument covers. It asks about harsh intervals, parallel fifths and octaves, and places that miss the plan. The agent answers with a change or a written decision, and names any question still open when it hands the piece over.
3. **Perform.** Each player drifts a little in time and loudness, and a chord's notes don't land at once. Leads can play legato, guitars can bend, and a piano is pedalled with the harmony.
4. **Render.** The parts play on 32 sampled sound banks (pianos, orchestra, band, world instruments…), on built-in synthesizers and drum machines, and on Surge XT, by the Surge Synth Team, with its 3,008 patches.
5. **Mix and master.** The mix can use buses, reverbs, sidechain ducking, tempo-synced delays, filter sweeps, Surge XT's effects and the 75 Airwindows algorithms inside them. The master is made to a loudness target you set.
6. **Measure.** `analyze` measures each section's loudness, spectrum and stereo image, and `compare` lists what changed since the last version. Every round of revision is checked, rendered, measured and compared in the same way.

When you change a note, usually only its part is synthesized again, and the others come from the cache.

For a game, a piece can loop: the loop points are written into the WAV and Ogg files in the forms Godot and RPG Maker look for, and the loop can be split into layers for music that builds as play heats up. For a remix, there are the buses and the reverb and delay returns that add up to the mix. A finished piece can also be turned into a piano-roll video.

If the same agent is cutting your video or building your game, it already knows how long each scene runs, where the cuts land and how a level loops. It can write to those numbers, and when the edit changes, rewrite just the bars that moved.

## Extend it

- **Plugins.** Style packs, synth presets and Surge XT patches, sound bank recipes, line-ups, rhythm patterns and processing tools can all be plugins in your own GitHub repository, which others install with one command. A plugin can also run code: a command that turns a render into a video, functions that help write the notes, questions of its own in the review, or instruments and effects. How to make one is in [plugins.md](skills/music-production/references/plugins.md), with a [template](skills/music-production/references/plugin-example/). For a complete example, see the demonstration project [chuuni-titles](https://github.com/owoevan-dev/chuuni-titles): it gives a piece a second, wildly dramatic title.
- **VST3** (tested on Windows so far). You can try the VST3 synths and effects you own. For a synth, the agent first measures whether any note stays silent, whether the sound is an octave off and whether its bend range is right. See [setup.md](skills/music-production/references/setup.md#vst3-instruments).
- **Sound libraries and recordings.** Many free SFZ pianos and orchestral libraries play directly through sfizz ([setup.md](skills/music-production/references/setup.md#sfz-instruments-sfizz)). You can add SF2 banks, make an instrument from your own recordings, or place recordings and sound effects in the piece. What you add keeps its own licence, so check it before you publish music made with it.

The skill tells the agent to install or enable a plugin only on your word; versions are pinned and every file is checked against its hash; a plugin that runs code stays off until it is enabled with `--code`. Such a plugin then runs with your own rights, with no sandbox, so install plugins only from authors you trust. This project does not review, host or recommend other people's plugins; authors share theirs in the [Plugins](https://github.com/owoevan-dev/music-skill/discussions/categories/plugins) category of Discussions. A piece that uses no plugin renders the same whatever plugins you have installed.

> **A side note**: the maintainer originally planned to move to 1.0 after 0.6–0.8, but each version brought new ideas before it was done, and so here we are at 0.20. Plugins exist for the same reason: there are plenty more ideas, and putting them all into music-skill would take it past 0.30 and make it bloated, so it leaves room to build them separately. If you're interested, you're welcome to make the plugins you like; as music-skill grows more stable, the range of pull requests it accepts will widen step by step (today's range is in [CONTRIBUTING.md](CONTRIBUTING.md)).

## More

<a id="install"></a>

<details>
<summary><b>Install</b></summary>

**Where it runs.** On your own computer, through an agent that runs commands there: it is tested in Claude Code and Codex. The setup needs internet access once and keeps its folder for later sessions, from about 1 GB to about 15 GB with every bank. In claude.ai chat and Cowork it has not been tested; a sandbox that is offline or reset between conversations cannot keep the setup.

**The skill.** The commands that install it are under [Quick start](#quick-start). You can also copy `skills/music-production` into your agent's skills folder. To update it:

- Claude Code: in `/plugin`, open it on the Installed tab and choose **Update now**, or run `claude plugin update music-skill@music-skill` in a shell. A third-party marketplace does not update by itself unless you turn that on for it, on the Marketplaces tab.
- Codex CLI: `codex plugin marketplace upgrade music-skill`, then `codex plugin add music-skill@music-skill` again.
- Installed with `npx skills`: `npx skills update`.

**The renderer**, once per machine. Your agent can run these for you. In the commands, `<folder>` is a folder you choose outside the skill's own folder; the setup stays there. Later sessions look for the configuration only in `~/.music-skill/` or where `MUSIC_SKILL_CONFIG` points; [setup.md](skills/music-production/references/setup.md#where-later-sessions-find-the-configuration) says how.

It needs Python 3.10 or newer with NumPy (Debian and Ubuntu need `sudo apt install python3-venv` first):

```
python3 -m venv .venv && . .venv/bin/activate        # Windows: py -m venv .venv, then .venv\Scripts\activate
python -m pip install -r skills/music-production/requirements.txt
```

The piano-roll video and picture also need Pillow: `python -m pip install pillow`.

Windows x64 downloads pinned portable builds of FluidSynth and FFmpeg, Surge XT with its effects and the plugin host that runs them (about 55 MB), and its 3,008 patches (about 217 MB). `--no-surge-catalog` keeps only fifty of the patches, and `--no-surge` leaves out all of Surge:

```
python skills/music-production/scripts/bootstrap.py --runtime <folder>/.runtime --config <folder>/local-config.json
```

Linux (Ubuntu 24.04, Debian 13 or newer) and macOS use the system packages; Surge XT and its patches are downloaded as on Windows (on Linux, for x86-64):

```
sudo apt install fluidsynth ffmpeg libarchive-tools        # macOS: brew install fluid-synth ffmpeg
python skills/music-production/scripts/bootstrap.py --system --runtime <folder>/.runtime --config <folder>/local-config.json
```

On macOS, Homebrew's `ffmpeg` cannot write a game loop's Ogg copy. For it, run `brew install ffmpeg-full` and add `--ffmpeg "$(brew --prefix ffmpeg-full)/bin/ffmpeg"` to the bootstrap.

Then the sound banks. All thirty-two are about 4 GB to download and 10 GB installed, and the downloads stay in the runtime folder unless you add `--delete-sources`, so keep about 14 GB free. To install some of them, use `--only orchestra`, `band`, `world` or `examples` (the banks the examples use), or name the banks (`--only vcsl,rusty`); a project that needs a bank you haven't installed stops with the command that adds it. `--tier lite` installs lossy copies that save space, about 1.7 GB to download and 1.2 GB installed for all of them (on Linux and macOS, six may stay full size). [setup.md](skills/music-production/references/setup.md) has the other options.

```
python skills/music-production/scripts/fetch_soundbanks.py --config <folder>/local-config.json --runtime <folder>/.runtime --output <folder>/local-config.studio.json
```

Every tool and bank the setup downloads comes from its publisher or this project's own release and is checked against a pinned hash.

**What it runs, fetches and sends.** The skill runs its Python scripts, FluidSynth, FFmpeg and, if installed, Surge XT, all on your computer, and renders offline; where you add them, also the VST3 plugins and the `sfizz_render` you name in your configuration, and the code of a music-skill plugin you enabled to run it (`plugin enable --code`: its commands, and from 0.18 its functions, review questions, instruments and effects), all of which run with your rights.

Its own downloaders fetch tools and sound banks only from github.com and GitHub's download hosts (api.github.com, raw.githubusercontent.com, objects.githubusercontent.com, release-assets.githubusercontent.com, and codeload.github.com for a plugin's archive; the skill tells the agent to run `plugin add`, and `install` for an item of the trusted list, only on your word), the pedalboard wheel for Surge XT from PyPI's file host (files.pythonhosted.org) and, when a bank is built from its sources, from the University of Iowa's theremin.music.uiowa.edu, and they refuse a redirect to any other host. A plugin's sound bank is the one exception: `plugin fetch`, run only on your word, downloads it from the host its recipe names (its author's own page) and follows that host's redirects over HTTPS, naming each. The setup checks the pedalboard wheel against its pinned size and SHA-256 and has pip install that file without going online; NumPy comes through pip, from PyPI unless you have set pip to use another package index.

It sends nothing: no telemetry, no account, no uploads ([PRIVACY.md](PRIVACY.md)).

</details>

<details>
<summary><b>Using it</b></summary>

Ask your agent in plain words:

> Write a 90-second instrumental for the title screen of my puzzle game: warm, a little melancholic, piano and strings.

> Make an anime-opening-style track in TV size: a guitar band with a piano melody.

> Write a looping cue for a sad scene in my visual novel: soft piano and cello, quiet enough to read over.

> Make a synthwave cue for a night drive in my racing game: 100 BPM, a gated snare and a gliding lead.

> Play the lead on the VST3 synth I installed.

> Install this style pack and write a piece in its style: `https://github.com/<owner>/<repo>@<full commit id>`

> Start from these words instead of random ones: lighthouse, ferry, frost.

> The chorus melody in bar 33 is too busy. Simplify it and render again.

> What changed from the last version? Let me hear the difference.

> Send me the MIDI and the stems too.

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
<summary><b>Questions</b></summary>

**Can I use the music in a video, a game or a commercial release?** With the standard setup, yes, and you need not credit music-skill or the sound banks it installs. For recordings, instruments or plugins you add, check their terms and pass on the credits they ask for. Before you share a project that holds someone else's files or presets, check that you may. MS Basic's MIT licence asks nothing of music played on it, and the GPL of FFmpeg, Surge XT and Surge XT Effects covers the programs, not the music that passes through them. Whether you hold a copyright in music an agent wrote for you depends on your country's law and on how much of it you shaped.

**Which agents can use it?** Any agent that loads Agent Skills, can run Python and writes the notes itself: Claude Code and the Codex CLI as a plugin, and others through `npx skills`.

**Does it need the internet or a GPU?** No GPU. The internet only for the setup and for what you ask it to download later (a plugin, a sound bank); rendering runs offline on the CPU. The skill sends your project files to no one. Your agent sends what it reads to its own model, and a plugin whose code you turned on or a VST3 plugin you added is a program of its own that may go online.

**How is it tested?** `selfcheck.py` runs 367 checks (282 without a renderer configuration), from MIDI round trips and archive safety to real renders. In its test piece, a one-note revision synthesizes one part again, and `compare` finds the change from that note on, in every file it reached and nowhere else. The loudness meter reads −3.01 LUFS for the BS.1770 reference tone. CI runs these checks, renders included, on Ubuntu, macOS and Windows. They test the software. For the music, the pieces above are the best evidence this repository has.

</details>

<details>
<summary><b>Limits</b></summary>

- The agent can't hear, and the skill tells it never to claim that it listened.
- VST3 is tested on Windows so far. Without the plugin's window, the agent sets parameters one by one and can't hear the result, so for a particular sound use the plugin's presets, or set it in its window yourself. Tempo-synced effects of a plugin do not follow the piece's tempo.
- sfizz installs from the trusted list on Windows only; on Linux and macOS, install `sfizz_render` yourself and name it with `studio.py add-tool sfizz`.
- The sound is limited by the free banks: the YR bass has one velocity layer, the strings attack slowly, the marimba, xylophone and piccolo are sparsely sampled, and a sampled guitar's bend repitches the whole sample.
- There is no steel-string acoustic guitar, choir, or East Asian instrument beyond the erhu and the đàn tranh yet; such parts fall back to MS Basic's sparse General MIDI sounds, or to sounds you add.
- Surge XT's oscillators start at a random phase, so a Surge part differs slightly each time it is synthesized, and some Surge XT effects (Tape, for one), VST3 plugins and music-skill plugins vary from take to take too; the render cache keeps one take until its inputs change. Everything else renders identically every time on the same computer.
- Long pieces with many synth or effected parts use a lot of memory; when memory is short, the renderer runs fewer parts at once, or you can set `--jobs`.
- On Linux and macOS the system's FluidSynth and FFmpeg can render samples slightly differently from Windows's pinned builds.

</details>

## Documentation

- [SKILL.md](skills/music-production/SKILL.md): the workflow the agent follows, and its main commands
- [The guides](skills/music-production/references): writing, performance and mixing, and one for each kind of music
- [schema.md](skills/music-production/references/schema.md): the project file
- [plugins.md](skills/music-production/references/plugins.md): installing, using and making plugins
- [setup.md](skills/music-production/references/setup.md): installing on Windows, Linux and macOS; VST3, SFZ and the trusted list
- [sources-and-rights.md](skills/music-production/references/sources-and-rights.md): using outside scores, MIDI and samples
- [CHANGELOG.md](CHANGELOG.md): what changed in each version

## Contributing

Bug reports, listening notes and sound bank suggestions are welcome as [issues](https://github.com/owoevan-dev/music-skill/issues). Questions and ideas go to [Discussions](https://github.com/owoevan-dev/music-skill/discussions), where you can also share music and plugins you made. Pull requests to the documents and translations are welcome; [CONTRIBUTING.md](CONTRIBUTING.md) says what is open for now and how a pull request goes.

## Thanks

What you hear from music-skill rests on work that other people share openly. Thanks to Claes Johanson, the Surge Synth Team and everyone who made a patch for Surge XT; to Alexander Holm, who recorded the Salamander piano, and kinwie, who made its FLAC edition; to Versilian Studios, Ivy Audio, Karoryfer Samples, FreePats, Andrea Biasior, Jeff Learman, the University of Iowa Electronic Music Studios and the sfzinstruments project for the recordings they share, and to bigcat instruments for the Karoryfer x bigcat cello; to Frank Wen, Michael Cowgill and S. Christian Collins, who made the SoundFonts that MS Basic builds on; to Chris Johnson, who wrote Airwindows; and to the developers of FluidSynth, FFmpeg, NumPy, pedalboard and MuseScore. The full list, with sources and licences, is in [THIRD_PARTY.md](THIRD_PARTY.md). A name here does not mean that its owner took part in this project or endorses it.

## Licence

[MIT](LICENSE) for this project's own code and documentation, except the three plugin hosts named below; third-party data, measurements of it and quoted excerpts keep their own terms, listed in [THIRD_PARTY.md](THIRD_PARTY.md). The example recordings and compositions are dedicated to the public domain under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). Third-party tools and sound banks keep their own licences and are not in this repository: the tools and the default bank, MS Basic, come from their publishers, and the thirty-two optional banks, by default, from this project's release, twenty-six built from the publishers' samples and six repacked unchanged from FreePats. `skills/music-production/scripts/surge_host.py` and `surgefx_host.py` are GPL-3.0-or-later, the licence of the Surge XT and Surge XT Effects they run, and so is `vst3_host.py`, the general host of the VST3 plugins you configure; pedalboard, which loads them, is GPL-3.0. The pictures of the examples are drawn by code from their project files, their lettering in Noto Sans TC (SIL Open Font License), and the logo's lettering is Noto Serif TC (SIL Open Font License) turned into outlines. VST is a registered trademark of Steinberg Media Technologies GmbH.
