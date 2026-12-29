# Setup and reproduction

Contents: [Windows x64](#windows-x64) · [Linux and macOS](#linux-and-macos) · [without internet](#without-internet) · [Surge XT](#surge-xt) · [where later sessions find the configuration](#where-later-sessions-find-the-configuration) · [check the setup](#check-the-setup) · [optional sound banks](#optional-sound-banks) · [your own tools or banks](#your-own-tools-or-banks) · [moving to another FluidSynth](#moving-to-another-fluidsynth) · [the trusted list](#the-trusted-list) · [VST3 instruments](#vst3-instruments) · [SFZ instruments](#sfz-instruments-sfizz) · [plugins](#plugins) · [small functional example](#small-functional-example) · [installing the skill](#installing-the-skill)

The renderer needs Python 3.10 or newer with NumPy, FluidSynth 2.x, FFmpeg 6.0 or newer with the MP3 encoder (libmp3lame), and at least one SoundFont. `scripts/bootstrap.py` sets these up in a folder you choose and writes the configuration file every render takes. Keep that folder, the sound banks and your projects outside the skill folder.

Use a virtual environment, for NumPy and for the setup itself:

```text
python -m venv <work>/.venv                                                  # python3 on Linux and macOS
<work>/.venv/Scripts/python -m pip install -r <skill>/requirements.txt      # Windows
<work>/.venv/bin/python -m pip install -r <skill>/requirements.txt          # Linux, macOS
```

requirements.txt names every file PyPI publishes for the NumPy it pins, by SHA-256, so pip installs NumPy only as published (pip's hash-checking mode); install any other package with a pip command of its own.

- On a platform with no NumPy wheel, install NumPy as your platform provides it.
- The bootstrap needs only the standard library, and for Surge XT the pip of the Python that runs it, which installs the pinned pedalboard wheel: run it with the virtual environment's Python, as below (one made by `python -m venv` has pip; one made by `uv venv` needs `--seed`).
- A Python without pip is told so before anything is downloaded, and the setup then leaves Surge XT out.
- From here on `python`, in this guide and in SKILL.md, is that environment's Python: activate the environment, or write `<work>/.venv/Scripts/python` (Windows) or `<work>/.venv/bin/python` in its place. A Python without NumPy stops at `doctor` with `NumPy is missing from this Python`.

## Windows x64

```text
<work>/.venv/Scripts/python <skill>/scripts/bootstrap.py --runtime <work>/.runtime --config ~/.music-skill/local-config.json
```

This downloads the pinned FluidSynth 2.6.4 (2.7 MB) and FFmpeg 9.0.2 essentials (115 MB) builds from their official GitHub releases and the MuseScore MS Basic SF3 (51 MB) from a pinned MuseScore commit.

- Every size and SHA-256 must match `runtime-lock.json`, or installation stops.
- Nothing runs an installer or changes the registry or PATH.
- With the archives already downloaded, add `--archive-cache <folder> --offline`.
- A configuration written by an earlier version keeps the FluidSynth it names; how to move it to this one, and what that costs, is [below](#moving-to-another-fluidsynth).

Folder names may hold any characters and spaces (a part of engine `sfizz` on Windows is the exception: `sfizz_render` finds only paths whose characters the system's own code page has): the setup, a render with Surge XT parts and the selfcheck were run in folders whose names held Chinese characters, spaces and 喆, which code page 950 lacks (Python on Traditional Chinese Windows writes piped output in that page), and the scripts print a character their output cannot hold as an escape (喆 as `喆`). Keep the runtime folder's path under 120 characters: Windows limits a path to 260 characters unless long paths are turned on and the program opts in (Microsoft, [Maximum Path Length Limitation](https://learn.microsoft.com/en-us/windows/win32/fileio/maximum-file-path-limitation)), FluidSynth does not opt in (2.6.1, 2.6.3 and 2.6.4 alike), and the setup writes files up to 133 characters below the runtime folder (our measurement).

A piece's folder may lie deeper, as a session's temporary workspace does.

- In our measurement (five pieces of 3 to 27 parts, each through a review, rounds named `r1` and `r2`, a render named `final`, a still, both videos, a MIDI export and an analysis) the tools wrote nothing more than 62 characters below the piece's folder, and 76 with an audition named `aud_lead`; longer names of your own (a round's, a render's or an audition's folder, a part's id, a loop layer's name) add their length, and so does a cache the render cannot lock.
- Keeping a piece's folder under about 180 characters leaves room for these on any system; Windows counts a path in UTF-16 units, in which a character outside the Basic Multilingual Plane, an emoji for one, is two.
- Deeper than that, a system with long paths turned on still renders: past 247 characters FluidSynth is given each path in the extended-length form, which Windows opens at any length (the same page), and where an MP4 encoder's statistics would lie past the limit beside the output they go to the system's temporary folder, which must then be short enough itself (under about 220 characters).
- Two limits remain (our measurements with FluidSynth 2.6.1 and FFmpeg 9.0.2): Windows starts no program in a working folder of 259 characters or more, so `start` refuses a piece's folder that long; and where the system's long paths are off, Python itself opens no path of 260 characters, which the commands' error line then says.

## Linux and macOS

Install the tools from your package manager, then bootstrap with `--system`:

```text
sudo apt install fluidsynth ffmpeg libarchive-tools python3-venv   # Debian 13, Ubuntu 24.04 or newer
brew install fluid-synth ffmpeg                                    # macOS
<work>/.venv/bin/python <skill>/scripts/bootstrap.py --system --runtime <work>/.runtime --config ~/.music-skill/local-config.json
```

On Debian and Ubuntu the system `python3` has no pip until `python3-pip` is installed, and refuses `ensurepip`; `python3-venv` lets `python3 -m venv` make the environment above with pip in it.

`--system` records the `fluidsynth` and `ffmpeg` found on PATH (or given with `--fluidsynth` and `--ffmpeg`) with their hash and version, and downloads MS Basic and its licence notice, checked against the lock, and, unless `--no-surge`, Surge XT, Surge XT Effects, pedalboard and the patches as below. It refuses FFmpeg older than 6.0.

- `libarchive-tools` provides `bsdtar` for the optional .7z banks.
- The repository's CI renders with FluidSynth 2.3.4 and FFmpeg 6.1 on Ubuntu 24.04 and with Homebrew's current FluidSynth and FFmpeg on macOS (2.6.2 and 9.0 in its run of 24 November 2026); other binary versions may produce slightly different samples.

Homebrew's `ffmpeg` is built without `libvorbis`, the Vorbis encoder the skill uses, so a game loop rendered with it gets `loop.wav` but no `loop.ogg`, and the render notes the Ogg copy as skipped. For the Ogg copy, install `ffmpeg-full`, which Homebrew keeps off PATH, and give it to the bootstrap: `brew install ffmpeg-full`, then `--ffmpeg "$(brew --prefix ffmpeg-full)/bin/ffmpeg"`. The bootstrap says when an FFmpeg cannot write Ogg, and so does `studio.py doctor`.

## Without internet

The setup keeps what it downloads for a later run: `bootstrap.py` in `<runtime>/downloads`, `fetch_soundbanks.py` its archives in `<runtime>/archives` (or the folder each one's `--archive-cache` names) and the recordings it builds banks from in `<runtime>/sources`. A lite bank's download is the bank itself, so it is moved into place, not kept (copied where the cache is on another drive). Copy the ones of these three folders that the setup made (`downloads` alone where only `bootstrap.py` ran) from a machine that ran it with internet into the runtime folder of one without it, and run the setup there with `--offline`: each file is checked against the lock as a download is. A file of FluidSynth, FFmpeg or the default bank that is missing or unlike the lock stops `bootstrap.py` and names it; Surge XT's pieces and its catalog are optional, so the setup prints `SKIPPED` with the reason and saves a configuration without what it skipped: without Surge XT every Surge part plays its fallback preset; without the catalog only the parts that name a catalog patch do, and the fifty picked by measurement still play. `fetch_soundbanks.py` prints `FAILED` for each bank it could not install, configures the others and ends with an error naming them. The sound banks of this project's GitHub release, the lite editions among them, saved in a folder, are copied from there with `fetch_soundbanks.py --prebuilt-from <the folder>`, which leaves the folder as it is.

## Surge XT

Unless you pass `--no-surge`, the bootstrap also sets up Surge XT for `surge` parts (its 3,008 patches, fifty of them picked by measurement: [sound-selection.md](sound-selection.md), [electronic-sounds.md](electronic-sounds.md)):

- Windows and Linux on x86-64, and macOS: the pinned plugin-only Surge XT 1.3.4 release for that system (Windows 49 MB, Linux 97 MB, macOS 187 MB and universal for Intel and Apple silicon; the archive and each plugin's binary checked by hash; only its two VST3 bundles are kept, Surge XT and Surge XT Effects, each in a folder of its own), the pinned pedalboard 0.9.26 wheel for your Python (about 2.5 to 6 MB by system, fetched from its locked address no larger than its locked size and checked against the hash PyPI publishes as it arrives, installed into the runtime folder only, never into your Python), those fifty patches (1.7 MB) from Surge's pinned repository commit, each checked by hash, and every patch of the catalog (3,008, about 217 MB, eight downloads at a time) from the same commit, each checked by size and hash. `--no-surge-catalog` leaves the full set out: parts that name a catalog patch then play their fallback presets.
- A Surge XT you installed yourself: pass `--surge-vst3 <bundle>`. On Linux on ARM, where no build is pinned, install Surge XT 1.3.4 from https://surge-synthesizer.github.io/ first, and the bootstrap finds `Surge XT.vst3` in the usual VST3 folders. Either way it records the plugin's hash, then installs pedalboard and the patches as above.

Without Surge XT the bootstrap says so and carries on, and Surge parts play their fallback presets on the built-in synth.

- Surge XT and Surge XT Effects (GPL-3.0-or-later) and pedalboard (GPL-3.0) are GPL programs; for a part of engine `surge` and a part's `mix.surge_fx` chain (0.11) they run inside `scripts/surge_host.py` and `scripts/surgefx_host.py`, and where you configure them as VST3 plugins of your own (0.14: `add-vst3` or `install`, for engine `vst3` and `mix.vst3_fx`) inside the general host `scripts/vst3_host.py`, as any VST3 plugin you configure does: GPL-3.0-or-later programs the renderer, `vst3 setup` and `vst3 check` start as their own processes and exchange files with, so the rest of the skill stays MIT, and what you render with them is yours.
- Surge XT Effects comes from the same pinned archive as Surge XT, into its own folder, its binary checked by its own hash; without it a part plays without its `mix.surge_fx` chain, and the render says so. Its nineteen effect types and the 75 Airwindows algorithms inside it need nothing more downloaded.
- An optional piece that fails to install (no wheel for this Python, a Python without pip, a changed file) is skipped with its reason and the configuration is still written. A patch that is refused, or is not the one locked, holds up no other of the fifty, or of the catalog, and the setup run again fetches only what its cache lacks (a file there that does not match its lock is set aside under a new name and fetched again; `--offline` names it instead). One that a lost connection or a busy server keeps back through four tries ends the fifty patches; in the catalog eight such in a row do, and its line says how many the cache keeps. Where one of the fifty is missing, the configuration is written without Surge XT, its effects and the catalog.
- Loading the plugin and a patch takes under a second per part; afterwards the render cache keeps the part's take.

## Where later sessions find the configuration

The configuration is a small file, and the one the setup writes may lie apart from the runtime folder it names: every path in it is absolute, so the runtime can sit on a larger drive (a configuration you wrote yourself may hold paths relative to its own folder, and moves with them).

- Write it into `~/.music-skill/`, as the commands above do: that folder and the environment variable `MUSIC_SKILL_CONFIG` are the two places a session looks when nobody names the configuration, and it searches nowhere else, since a file found elsewhere may be old or someone else's and a configuration names the programs that run.
- After saving the configuration the setup prints a `NOTE later sessions` line to that effect.

To make a later session find it at once, set `MUSIC_SKILL_CONFIG` to its absolute path (a relative one is refused: each folder a command runs in would find another file), or name the path in your agent's instructions (`CLAUDE.md` for Claude Code, `AGENTS.md` for Codex: its own lies in `~/.codex`, or in the folder `CODEX_HOME` names, and an `AGENTS.override.md` there is read in its place).

- `studio.py round`, `render`, `audition`, `instruments`, `video`, `doctor` and `start` take the file `MUSIC_SKILL_CONFIG` names when `--config` is left out, and say so on stderr (`NOTE: --config <path> (from MUSIC_SKILL_CONFIG)`); a `--config` given wins.
- A configuration given to `studio.py` with `--config`, or taken as above, that lies in the folder of the project, piece, render or round the command works on (the two renders `compare` takes among them) is named in a `WARNING` line on stderr, as it may have come with that piece; `run` and `excerpt.py` do not look.
- `review`, `analyze` and `compare` use a configuration's programs and banks only when it is named, and the selfcheck runs without one unless `--config` names it; a command that reads the plugins a project names takes them from the file `MUSIC_SKILL_CONFIG` names as well, and `review` makes a plugin's questions with it ([plugins.md](plugins.md#using-a-plugin)).
- Every path option of `studio.py` (`--config`, `--output`, an install's `--runtime`, a registration's `--root` and the others, a `run`'s own options among them), `MUSIC_SKILL_CONFIG` and the setup's own paths read a leading `~/` (or `~` alone) as your home folder, in PowerShell too, which passes `~` to a program as it is; a name such as `~notes.json` stays that file.

## Check the setup

```text
python <skill>/scripts/studio.py doctor --config ~/.music-skill/local-config.json
```

`doctor` re-hashes FluidSynth, FFmpeg and the default bank, finds every other bank, refuses one FluidSynth is not safe with, runs both programs, and checks that Surge XT and pedalboard are where the configuration says, and each VST3 plugin the configuration names (0.14) by the hash of its binary, loading none. Its last line says that it has not read the other banks whole: a render re-hashes each bank it plays, and `doctor --banks` all of them, for when a disk or a copy is in doubt. It is the check a session needs. The selfcheck is for when something looks wrong, or after a change to the scripts:

```text
python <skill>/scripts/selfcheck.py --work <new empty folder>
python <skill>/scripts/selfcheck.py --work <new empty folder> --config ~/.music-skill/local-config.json
```

Without a configuration it runs on its own; with one (`--config`) it also makes real renders. On a fast desktop computer the first took about four minutes and left under 1 GB in its folder, the second about 40 minutes and about 12 GB with the full set of banks (our measurements, 0.15); a laptop takes longer. The selfcheck deletes nothing, so its folder stays until it is removed.

The setup and the bank downloads (`bootstrap.py`, `fetch_soundbanks.py`) write each download and each unpacking into a hidden file or folder beside what they are making, named `.<its name>.<random characters>` and an ending, such as `.part` for a download, `.extract` for a folder unpacked and a bank's own for a bank (`.vcsl-b15.sf2.….sf2`); a file's name is cut to its first 16 characters. They remove it when they end, on an error or a Ctrl-C too: a Ctrl-C while one is made or removed waits until that step is done, and one handed on to its place is handed on inside that cleanup. Two things can leave it. One is a process stopped outright (killed, or its machine switched off). The other, on Windows, is a program that holds the file open, such as a virus scanner: the removal is tried again for up to a second and once more as the command ends, and what is still there then is named in a line `LEFT <path>`, to be deleted by hand. The next run makes another and never reads the old one: the Surge XT catalog's, `.surge_patches_all.….extract`, held about 210 MB. A process stopped outright also leaves the runtime folder's `work.lock`, an empty file that the next setup there takes and then removes. What a stopped setup had finished installing stays, with `files.json`, its record of the files it placed, and the setup run again there goes on from the downloads it kept. One stopped while it puts a tool's files in place can leave some of them there without that record, each file whole: run again, it places the others and records them all.

## Optional sound banks

```text
python <skill>/scripts/fetch_soundbanks.py --config ~/.music-skill/local-config.json --runtime <work>/.runtime --output ~/.music-skill/local-config.studio.json
```

This adds the banks in [soundbanks.md](soundbanks.md) to a new configuration: three FSBS electric guitars (352, 131 and 149 MB to download) and the same guitar recorded from its pickup (67 MB), two basses (2–3 MB each), all six repacked unchanged from FreePats, and twenty-six banks built here from the samples of pinned commits or of the University of Iowa site:
- the orchestra: VSCO 2 CE strings, brass, woodwinds and colours, the section strings, trombone, tuba, double bass and piccolo; the Iowa horn, bass trombone, clarinets, flutes, solo strings and orchestral percussion; the VCSL harp, mallets, bells, timpani and orchestra kit;
- keyboards: the Salamander grand (a Yamaha C5, the skill's piano), a Steinway grand (VCSL), a pedalled grand (Osiris), a Kawai grand, upright pianos, harpsichords and FM keys (VCSL), a pipe organ (VCSL);
- band and solo: a rock kit (Big Rusty Drums), a five-string bass, a pizzicato double bass, an archtop guitar, a solo cello, a tuba, a baritone and a tenor saxophone, recorders and harmonicas;
- world: an erhu, a steel pan, a folk harp, a dan tranh, kalimbas, a balafon and world percussion; and a sung "ah".

The twenty-six come as this project built them: one xz-compressed SF2 each from the repository's release `soundbanks-1`, 3.3 GB in all, checked by size and SHA-256, then unpacked and checked against the build's locked hash, so each is byte for byte what a build from the sources gives.

- Where the release cannot be reached or a file does not match, that bank is built from its sources instead; `--from-source` builds them all that way (larger downloads, and the builds take a while), and `--prebuilt-from <folder>` takes the assets from a local copy.
- The six FreePats banks come from the same release, their files repacked unchanged as tar.xz (0.7 GB) and checked against the hashes of FreePats' own files; only where one cannot be had there or does not match, or with `--from-source`, do they come from FreePats as .7z archives, which need a tar with LZMA or 7-Zip (Windows 10's own tar cannot read them).
- All thirty-two are about 4.0 GB to download and 9.7 GB installed; the size of each of the twenty-six is in [soundbanks.md](soundbanks.md).
- `--only` takes bank names (`--only vcsl,rusty`) and groups: `orchestra` (2.0 GB to download), `band` (2.0 GB), `world` (0.5 GB) and `examples`, the banks the published examples use (2.4 GB). All but `world` hold the piano.
- `--delete-sources` deletes the downloads once every requested bank is verified (the banks stay, and a later install uses a bank in place with its locked hash as it is: only what is missing or changed is downloaded again).
- Every archive, asset and sample is checked against `soundbank-lock.json`, a dropped download is tried again, and each build must reproduce its locked hash.
- Large banks are loaded only by the tracks that select them.
- A project that names a bank not yet configured stops with the command that installs it.

**Tiers.** `--tier full` (the default) installs the banks as above.

- `--tier lite` installs each bank's lite edition instead: the same presets, zones and loops with every take encoded alone as Ogg Vorbis inside the SoundFont (an SF3, quality 6), played at the full bank's levels.
- The twenty-six come from the repository's release `soundbanks-2` (1.0 GB in all), each checked by size and SHA-256; the six FreePats banks are fetched as above and made lite here (0.13 GB), the full bank they were made from removed: with the FFmpeg the Windows setup pins they match their locked hashes, while another FFmpeg, as Linux and macOS use, may encode other bytes, and then they stay full (below).
- All thirty-two are then about 1.7 GB to download and 1.2 GB installed.
- Where a lite asset cannot be had, the full bank is installed and its lite edition made here with the configured FFmpeg, the full bank this run made then removed (one an earlier install put there stays); a lite edition is used only with its locked SHA-256, and where the conversion gives other bytes (another FFmpeg or libvorbis encodes otherwise) or the FFmpeg has no libvorbis encoder, the full bank is configured and the run says so.
- A lite bank's takes are read through FFmpeg's libvorbis decoder: where the configured FFmpeg has none, `--tier lite` installs the full banks instead and says so.
- `--tier minimal` installs no optional bank: the configuration keeps the banks it already names, and a part that names one it lacks stops with the command that installs it.
- The full banks stay the default: Vorbis is a lossy codec, and no standard measurement of perceived audio quality (ITU-R BS.1387) has been made of the lite banks, so they are offered to save space, not as the same sound.

The downloads stay in the runtime folder unless you add `--delete-sources`, which deletes a download or a sample only while it is still the installer's own (its locked size and hash) and names what it leaves: anything else in their place (twenty by name, the rest by number) and, outside a `--prebuilt-from` folder, a file that by its name is another build's download of a bank you asked for. All thirty-two take about 4.0 GB to download and 9.7 GB installed, so keep about 14 GB free.

- An install replaces only what an earlier install put there; a file of yours at the same place is renamed aside (`<name>.replaced-<time>`), never deleted.
- A bank of your own that the configuration holds under one of these names (added with `add-soundfont`) keeps the name: the setup's bank of that name is listed as failed before anything is downloaded for it, and the others are installed. To have both, give yours another name first: its key under `soundfonts` in a copy of the configuration, and the `soundfont` of the parts that play it, in every project and its script (one left with the old name would play the setup's bank). Then install again with that copy. One of these banks that you added by hand is told by its hash and brought up to date.
- A bank that fails (a lost connection after its retries, a missing tool) is listed at the end; the others are still configured.
- A build from the sources (`--from-source`, or where the release cannot be reached) fetches only the samples the lock pins for it, each path with its git blob hash and size (a source listing that names others is refused before anything is fetched), and reproduces the locked hashes with NumPy 2.1.2, the version `requirements.txt` pins for Python 3.10–3.13; with another NumPy a few samples can round differently and the build stops with that reason.
- The prebuilt banks do not depend on it.

## Your own tools or banks

```text
python <skill>/scripts/studio.py configure --fluidsynth <path> --ffmpeg <path> --soundfont <bank.sf2> --output <work>/local-config.json
python <skill>/scripts/studio.py add-soundfont --config <work>/local-config.json --name piano --path <bank.sf2> --license "<licence and credit>" --source <official url> --version "<version and hash>" --output <work>/local-config.studio.json
```

A configuration records paths (absolute, or relative to the configuration file) and SHA-256 hashes.

- A hash proves the file is unchanged, not who published it or that it is safe: read the source and licence yourself.
- The configuration names the programs every command runs, so use one the setup or these commands wrote on this machine, never one that came with a project, an archive or a download. One setup runs in a runtime folder at a time (a second `bootstrap.py` or `fetch_soundbanks.py` started meanwhile is refused; run it after).
- Where the runtime's lock cannot be taken (a drive that cannot lock files) the setup says so in a `NOTE` line and goes on.
- A runtime holding a link directly in it is refused: `--archive-cache` names another place for the downloads, which must be a real folder with no link inside it.
- A bank whose preset and instrument tables do not hold together is refused, as FluidSynth refuses it. Both commands write a new file, with every path made absolute, and never overwrite one.
- After a system package update replaces FluidSynth or FFmpeg, the hash no longer matches: move the configuration to the new build, as follows (FFmpeg's entry goes the same way).

## Moving to another FluidSynth

A configuration names one FluidSynth and keeps it, though a later version of this skill pins another (Windows) or your system's is updated. The setup never writes over a configuration, so moving one takes three steps:

1. Run the setup again as above, with a new file name for `--config` (with a name that is taken it stops before it installs anything) and the same `--runtime`: the folder the old configuration's `soundfont` path lies in, where you gave it no default bank of your own. Take a folder of your choice where you had none, or where the old one cannot be written (an agent's sandbox may keep it out of there): the setup downloads into it what it needs, and `--no-surge` leaves out Surge XT, which step 2 keeps as the old file names it. On Windows the new build goes beside the old one, whose configuration works as before; a system's update replaces the old one or takes it away, and the old configuration then stops and says so.
2. The new configuration holds the default bank and Surge XT alone. Where the old one holds more (a default bank of your own, added banks, instruments, tools, plugins), copy the old file under a third name in the same folder, and in the copy put the new file's `fluidsynth` entry, whole, in place of the old (and its `ffmpeg` entry, where an update changed that too): everything else stays as it was. In Python, with your folder and names:

   ```python
   import json
   from pathlib import Path

   folder = Path('<the folder>')
   kept = json.loads((folder / '<old>.json').read_bytes())
   kept['fluidsynth'] = json.loads((folder / '<new>.json').read_bytes())['fluidsynth']
   with open(folder / '<kept>.json', 'x', encoding='utf-8') as f:
       json.dump(kept, f, ensure_ascii=False, indent=2)
   ```
3. Run `doctor` with the file you keep, and name that file where [later sessions look](#where-later-sessions-find-the-configuration): with several in `~/.music-skill/` a session asks which.

Where it was `configure` that stopped at a bank, there is no file to copy yet: run it again with the new program.

Move between pieces, not during one whose Surge parts must stay as they are: the cache key of every part but those of engine `sfizz`, `vst3`, `plugin` and `clips` names the FluidSynth build, so the next render of a piece synthesizes the others again, a Surge part with other oscillator phases.

## The trusted list

`studio.py install <id> --runtime <folder> --config <config> --output <new config>` installs a program or a plugin of the trusted list (`references/trusted-sources.json`: Surge XT and Surge XT Effects as VST3 plugins, the releases the setup pins, and on Windows the `sfizz_render` of sfizz 1.2.3 as a program), only when you ask for that item.

- Without `--yes` it prints the file, its source, its size and SHA-256, what it takes from the file and where it would go, and fetches nothing.
- With `--yes` it fetches the pinned file (or takes it from `--archive-cache` where it matches), unpacks what the entry names into `<runtime>/<id>/`, checks its binary's hash, keeps a receipt and writes a new configuration.
- No installer runs.
- Where the setup installed Surge XT in that runtime, `<runtime>/surge_xt/` holds the setup's own copy with its record, and `install` refuses the folder: give it a `--runtime` folder of its own, or register the setup's copy with `add-vst3` (below).

## VST3 instruments

A part of engine `vst3` (0.14) plays a VST3 instrument through the skill's general host, a program of its own (`scripts/vst3_host.py`). Besides Surge XT, the host has been tried on Windows with Dexed 1.1.1 (an instrument) and Dragonfly Hall Reverb 3.2.10 (an effect).

### Naming the plugin

- Configure a plugin you installed with `studio.py add-vst3 --path <its .vst3> [--executable <the binary inside a bundle>] --name <name> --license "..." --source "..." --config <config> --output <new config>` (it records the binary's SHA-256 and loads nothing; a bundle folder takes the binary inside it: `--executable "Contents/x86_64-win/<name>.vst3"` on Windows, `"Contents/x86_64-linux/<name>.so"` on Linux, `"Contents/MacOS/<name>"` on macOS), or install one of the trusted list with `studio.py install`.
- A part names its plugin with `start --part "<id> <role> vst3:<name>"`, or in compose.py with `song.part('<id>', '<role>', engine='vst3', vst3={'plugin': '<name>'})`, before its sound is set.
- `studio.py instruments <name> --config <config>` lists a configured plugin with the spelling a part takes.

### Setting a part's sound: `vst3 setup` and `vst3 params`

- Then set a part's sound: `studio.py vst3 setup <name> --project song.json --part <id> --sound "<label>" --config <config>` loads the plugin, opens its window (`--window`, your own command) or applies `--preset <file.vstpreset>` or `--param NAME=VALUE`, saves its state as `vst3/<sha256>.state` beside the project and prints the line for compose.py; `--output` writes a revised copy for a project without a script.
- An effect goes in a slot of a part's `mix.vst3_fx`: write the slot with its plugin alone (`mix={'vst3_fx': [{'plugin': '<name>'}]}`), and `vst3 setup <name> ... --slot <n>` sets its sound and prints the whole chain as the builder takes it.
- `studio.py vst3 params <name> --config <config>` (from a part's state with `--project` and `--part`; `--find <text>` narrows them) lists every parameter by the name `--param` takes, with what it shows now and what it takes (with `--json`, every listed value in `choices`; from a part's state, what a plugin shows after a restore, which for Surge XT is its defaults: what the state holds is what `vst3 setup` printed as `Set:`): a parameter listed by its values is set by one of them as text (`--param "fx_type=Spring Reverb"`); one listed as a grid of numbers (`from 0.00 cents to 100.00 cents in 1001 steps`) by a number in the units it shows, which takes the nearest step (`--param a_osc_1_unison_detune=14`, `--param global_volume=-6` for -6 dB), with its unit where the steps change units (`--param "a_amp_eg_release=400 ms"`, `--param "delay_time_left=0.47 s"`); another by a number in its range.
- The setup prints each value as the plugin then shows it (`Set: <name> = <value>`).
- The setup lets the plugin take up what it sets before it saves the state, sets parameters in the order given (a parameter that exists only under an effect type set before it is found), and checks the state in a fresh instance of the plugin before it is written.
- A plugin that shows a host none of a restored state's values is checked by its state instead (Surge XT shows its defaults after a restore, while the restored state plays the change: -12 dB set, saved and restored played 12 dB lower): the values must change the state, and the state must restore unchanged; values the state held already are shown so by moving each away, which must change it, and setting it again, which must return the same bytes, and the state is saved unchanged; the setup says when it checked either way, and `vst3 check` then measures the part as it plays.
- On a saved state, a value whose setting changes nothing is looked at on other instances of the plugin, so that the sound being set is not moved: a plugin that shows what a restored state holds held it. On one that shows none, a value it showed already is set through another value, so that the state takes it: a volume saved at -6 dB and put back to 0 dB is 0 dB in the state (a patch saved untouched is then marked as edited, and its part is synthesized again). There a choice set again may put back what depends on it (Surge XT's filter type, set again, put its subtype back to the type's first): give those values after it, as in the first setup.
- A value the plugin keeps nowhere in its state and a restore does not show (a host's bypass set to bypassed) is refused, whatever else the setup changed.
- A text the plugin lists for values it does not offer for the sound as it stands is refused where its state shows it, with the text the state keeps in its place: Surge XT lists `None` for a filter's subtype where the type has subtypes of its own, and kept the type's last one for it (on LP 12 dB, Clean) while the setup reported `None`. The setup tells such a text by two things together: it stands for several of the parameter's steps, and it leaves the state the text next to it leaves.
- It refuses an effect as a part's instrument and an instrument in a slot of a part's chain before anything is saved, and a failed setup prints the host's own message (what a plugin prints on loading stays in the host's log).

### The states beside the project

- The project is never rewritten in place; a copy written with `--output` (or by `revise`, `plugin pin`, `excerpt.py` or an audition's version) carries its states into its own folder, and a copy that cannot carry a state the project names is not written (nor is `vst3 setup --output`'s new state); a render or a round that cannot find one stops as at any failed step, its folder keeping its record of the failure (`report.json`, `round.json`).
- Where a part's own state is missing, `vst3 setup --preset` sets its sound anew without it.
- A round, a render, an audition and an excerpt carry the states beside their copies.
- Each setup saves a state, a trial you do not keep as well: a state no part names stays in `vst3/` (`clean` does not take it, as a copy of the project elsewhere may still name it); delete it yourself once nothing names it.
- The first take of a part is made twice: equal takes are kept as `exact`, unequal ones as `varying`.
- The host gives the plugin no tempo or bar position.

### Measuring a sound: `vst3 check`

- `studio.py vst3 check <name> --project song.json --part <id> --config <config>` (an effect: `--slot <n>`) loads the plugin with the part's state, plays probes twice and reports what they measure (silence by key and velocity, peaks, onset, release, level by velocity, repeatability; for an effect an impulse, a burst, pink noise and silence): a measurement, not a judgement.
- It also plays the part itself twice, as the render plays it (version 2's defaults applied) and for as long as the render runs, to the end of the tail, and plays it again without each note that stayed quiet from its note-on to half a second past its note-off: such a note is recorded as silent only where the part's two takes are then unchanged to -100 dBFS (a note whose echo, delay or held pedal sounds later is not), none where the part's own two takes differ, and at most eight in one check.
- Its profile goes to `~/.music-skill/vst3-profiles` (or `--profiles`, or a folder the configuration names as `"vst3_profiles": "<its absolute path>"`, written into it by hand: no command sets it; give `review` and `round` the same `--profiles`, and review names a vst3 part it finds no profile of its state for, and one whose profile is of the part as it played before a change) and keeps each performance measured on the state, by its messages and its length, so that two parts on one sound keep their own, for as long as the plugin the configuration names, the host and the code that measures are the same: once one of them is another (with a new version of the skill, say) review names the part as unchecked, and the next check starts the state's profile anew. An effect's profile holds its last check. Review asks a range question of a vst3 part only about the notes its performance recorded, and only while the part's messages, length and state are the ones measured: after an edit, or a change of the tail, check it again.
- Review reads an instrument's profile only: an effect's check is the agent's measurement, and a review with no question says nothing of whether a slot was checked.
- It also reads the pitch at the part's own lowest, middle and highest keys, by two readings (the share of the harmonic power on the odd harmonics of the key's frequency, and a subharmonic summation), and the plugin's own bend range up and down, at the middle of the keys the part bends (else of the keys it plays), kept between 53 and 80 either way (a part that bends only outside them is asked nothing of its range), from a held note bent fully up and fully down against the same note alone: the skill sends a plugin no bend-range message, so it bends by its own range.
- Review asks of a vst3 part whose sound reads an octave over or under at every key tried, by both readings in both runs, while the part's notes stay within those keys, and of a part that bends (`performance.bend`; legato is a SoundFont part's setting) one way where the plugin's range that way, measured at a key it bends that way, is not the part's `bend_range`, each only while the part plays as it was measured and from that part's own check (a part as it was not is named, never asked; two parts on one sound are each read from their own); other keys and directions are unknown and asked nothing.
- It plays the first probe note once more with no priming block (every part is primed with one 512-frame block) and says whether that changes it, or that it cannot tell where the two primed runs themselves differ (a sound that varies).
- A sound whose level by velocity is flat plays every note alike: the part's written velocities change nothing there.
- Not measured in this build, and said so in its report: the pedal, chords, long notes and loudness by BS.1770 (the level by velocity is the probes' RMS); it changes nothing in the project (no corrections are applied).
- The latency a plugin reports is taken out, an instrument's and an effect's alike, so a part stays on time; a sound's own attack or a reverb's pre-delay is not moved.
- Each run of the host has a time limit that follows its job (2 minutes and twice the audio's length; a setup 15 minutes; with the plugin's window open, until you close it, up to a day): a plugin that hangs is stopped and named, and one that crashes is named, with nothing kept.

## SFZ instruments (sfizz)

A part of engine `sfizz` (0.14) plays an SFZ instrument through sfizz's command-line renderer, `sfizz_render`.

- The setup installs no sfizz. Where a configuration names none, `add-sfz` and `doctor` say so; without it, `soundbank.py sfz` builds a SoundFont of the instrument for the default renderer, from the opcodes it reads ([soundbank-building.md](soundbank-building.md)).
- On Windows, `studio.py install sfizz` installs the `sfizz_render` of sfizz's 1.2.3 release from the trusted list, on your word as any item of it; elsewhere, or for your own install, name it with `studio.py add-tool sfizz --path <sfizz_render> --config <config> --output <new config>`, which records its path and SHA-256 and runs nothing. Then register an instrument with `studio.py add-sfz --config <config> --root <the library's folder> --main <its main .sfz, relative to the root> --name <name> --license "..." --source "..." --output <new config>`: it reads the instrument with the skill's SFZ reader (its `#include`, `#define` and `default_path`, nothing outside the root) and records every SFZ file and sample it reads, each with its size and SHA-256.
- `studio.py instruments <words> --config <config>` finds a registered instrument by its name or its main file's path, with the keys its regions cover and the spellings a part and an audition take (`sfizz:<name>`); `validate --config <config>` warns of a part whose instrument the configuration does not register, and `review --config <config>` asks of notes on keys no region plays, as of a SoundFont part's (nothing where the instrument chooses its regions by opcodes the reader leaves unread, such as key switches).
- Before a part plays, the files are checked again; one that changed stops the part, named, with the command that registers it again under the same name: `add-sfz ... --replace --output <new config>`, which writes the instrument as it is now into a new configuration and keeps the rest of it as it was.
- `sfizz_render` itself is checked at every render with such a part, a take from the cache included: where it is missing or was replaced, the render stops until `add-tool sfizz` records it as it is now (the parts of another program are then synthesized again).
- The skill passes `sfizz_render` the options of sfizz 1.2.3 (`--sfz`, `--midi`, `--wav`, `--samplerate 48000`). It writes its take as 16-bit PCM, about 96 dB of range, which the render reads to scale (24-bit PCM and float32 are read too); a take with samples at full scale (an instrument louder than the file holds, cut off there) is refused rather than kept clipped: lower the instrument's own level (its SFZ `volume`, then `add-sfz --replace`) or play the part softer.
- **Samples read whole** (0.20). sfizz 1.2.3 reads the start of each sample first and the rest while the part plays, and where that comes too late it ends the note there and says nothing. So the render plays the part from a copy of the instrument that has sfizz read every sample before the first note. The copy lies in the render's own folder while the take is made (it needs twice the instrument's size free there); your files are only read. Where the samples would take too much of the machine's memory, or the copy cannot be made or lacks regions of the instrument, the part plays from your files as before 0.20, and the render's summary says so and why. Where the copy failed, the take is not kept, and the next render tries again. An instrument registered before 0.20 whose text has an `#include` after a header or an opcode on the same line lacks that file in its registration: register it again (`add-sfz --replace`).
- With a configuration that names your `sfizz_render`, `selfcheck.py --work <a new folder> --config <config> --only "sfizz_s3_fixture*"` plays a generated instrument with a key switch, a two-step sequence and a release region, each sample a tone of its own, and reads which tone each note played.

## Plugins

A plugin (0.14) is published by others in their own repositories ([plugins.md](plugins.md)).

- A data plugin holds styles, synth presets, Surge XT patches, processing tools, line-ups, rhythm patterns, recipes of sound banks and writing vocabulary, which the skill reads and runs nothing of; a plugin that runs code provides a Python program for the uses it declares (commands, functions a composition script calls, questions `review` asks, instruments and effects), which runs only after the user enabled it with `plugin enable <name> --code`, on their word.
- A sound bank a plugin gives the recipe of is downloaded by `studio.py plugin fetch <plugin> <bank> --yes`, on the user's word, into `~/.music-skill/plugin-banks/` ([plugins.md](plugins.md#sound-banks)).
- The setup installs none.
- On the user's word, `studio.py plugin add <repository>@<commit> --config <config> --output <new config> --yes` copies one into `~/.music-skill/plugins/<name>@<version>/` (`--into` names another folder than `~/.music-skill/plugins`) and writes a new configuration that records it.
- Without `--yes` it downloads the commit's archive (at most 50 MB) into a private staging folder, keeps it there for the install, checks it and shows what it would install; a local folder is read where it is.
- A configuration bootstrap.py writes afresh records no plugin: add each again from its folder there (`plugin add <that folder> ... --yes`, which takes the same files as they are).

## Small functional example

```text
python <skill>/scripts/studio.py start <work>/example --title Example --section a:4 --part "piano harmony" --part "kit drums" --config ~/.music-skill/local-config.json
python <skill>/scripts/studio.py render <work>/example/song.json --config ~/.music-skill/local-config.json --output <work>/example_render
```

A four-bar skeleton, one note a part, that checks the setup, not a musical demonstration.

- To revise a passage on its own, `excerpt.py` cuts bars into a new project that plays the passage as the piece does: a note written across its start and still sounding there is re-attacked; one written to end at or before the start that only its gate carries past it is a legato overlap, part of the next note's attack, and is left out (a re-attack would double it), one written before the start that its timing plays after it plays where the piece plays it, and one of the passage's that its timing plays before the start sounds at the start; dynamics, bends, filter sweeps, CC and automation are cut at the values they have there, linear CC ramps included; and the piece's ritardandi that reach into the passage are kept (`clock.rubato.spans`).
- A loop is left out.
- For an exact audio excerpt cut the finished WAV instead.

## Installing the skill

Copy the whole `music-production` folder into your agent's skills folder (for Codex, `~/.codex/skills/music-production`), or install the music-skill plugin as its README describes. A newly added skill may need a new session to be discovered. Versions are pinned for reproducibility, not certified secure forever: an update needs new provenance and regression checks.

