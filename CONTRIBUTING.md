# Contributing

Thanks for wanting to help. music-skill is maintained by one person and has a fairly fixed direction, so here is how help works best. Replies come as early as the maintainer can manage. Everyone who takes part is expected to follow the [code of conduct](CODE_OF_CONDUCT.md).

## Questions and ideas: Discussions

Questions about using or setting up the skill go to [Q&A](https://github.com/owoevan-dev/music-skill/discussions/categories/q-a), where an answer can be marked, and ideas to [Ideas](https://github.com/owoevan-dev/music-skill/discussions/categories/ideas). Music you made with the skill is welcome in [Show and tell](https://github.com/owoevan-dev/music-skill/discussions/categories/show-and-tell). Plugins you made go to [Plugins](https://github.com/owoevan-dev/music-skill/discussions/categories/plugins): a place for authors to share them, which the project neither reviews nor recommends; send a plugin's bug reports to its own repository.

## Issues are welcome

- **A render that went wrong.** Paste the command, the error or the `report.json` checks, and say what you expected. Attach the project file if you can share it.
- **Music that sounds wrong.** Say where (bar numbers or seconds) and what you hear: a clash, a part too loud, a stiff phrase. Listening notes like these are the most useful feedback the project gets.
- **A sound bank you would like.** Link the publisher's page and its licence. Only banks with a clear licence that allows redistribution of music made with them can be added.

Write in any language you like.

## Pull requests

Small pull requests to the text are welcome, in stages, and so are new translations. For anything else bigger than a small fix to the text, and for every fix in the code, open an issue first, so that no time goes into something that cannot be taken. If you would rather not open a pull request, describe the fix in an issue or paste the patch there.

**Open for now:**

- The README and its translations. A new translation is a `README.<language>.md`: a two- or three-letter language, with a script and a region if it needs them, such as `README.pt-BR.md`, `README.es-419.md` or `README.zh-Hant-TW.md`. Add its link to the line of languages at the top of every README, as the others are linked.
- Corrections to `SKILL.md` below its frontmatter and to the guides in `references/`, other than the four named below, and style data in those guides, with its sources.

**A fix in the code**, however small, on Linux, macOS or anywhere: open an issue first, with the error and your patch if you have one. If it can be taken, you will be told which branch to open a pull request against: the one the next version is built on. It is read and merged there, then tested with every sound bank. If it holds it ships with that version, and the pull request says which version it was, or why it was held.

**Staying with the maintainer for now**, so a pull request here is closed with thanks and an issue is the better place:

- The sound: the synthesis and mixing code, the renderer, the banks and their recipes. A project has to go on rendering to the same audio.
- What installs, downloads or starts other programs, what removes files (`clean`), and what checks a bank before it is played.
- The tests and selfchecks.
- `SKILL.md`'s frontmatter, the data files in `references/`, and the setup, rights, bank-building and bank-preset guides (`setup.md`, `sources-and-rights.md`, `soundbank-building.md`, `soundbank-presets.md`).
- The CI, the plugin manifests, the licences, policies and changelog, images and examples.
- New files other than a translation, deletions and renames.

**How a pull request goes:**

- Keep it to one topic. Say what it changes, why, and how you checked it.
- `SKILL.md` and the guides are instructions an AI agent carries out on someone's computer, so they are read as carefully as code. Every new link, command and instruction needs a reason.
- A change that alters what an agent or a reader runs, downloads, reads or writes (a command, a link, a path, an instruction an agent follows) is merged into the branch the next version is built on, tried there, and ships with that version; you may be asked to point the pull request at that branch. Wording, spelling, and a translation that keeps every command and link of the original go straight to `main`.
- Give the source of every figure, rule or style fact, with its licence where it has one.
- The maintainer reads each pull request before its CI runs, so the checks may take a while to start.
- You are credited: as the author of a change merged into `main`, as a co-author of the release for a change that ships with the next version, and by name in the changelog. By opening a pull request or posting a patch you agree that it may be used under the project's MIT licence.

## What the project will not take

- An audio-generation model inside the skill. The notes are written, not generated.
- Sound banks under NC, ND or unclear licences, or samples taken from commercial libraries.
- Reference melodies, grooves or recordings copied from existing music.

## Where things are

Everything the skill runs is in `skills/music-production/scripts/`. `studio.py` is the entry point and holds every command. The work is done in the modules of `musiclib/`. The checks are in `selfchecks/`, one file for each area, and `selfcheck.py` runs them in one order. An agent working on the repository starts from [AGENTS.md](AGENTS.md).

| Command or program | Where its work is done, in `scripts/musiclib/` | Checked in `scripts/selfchecks/` |
|---|---|---|
| `start`, and what a composition script calls | `starter.py`; `builder.py`, `expression.py`, `voicing.py`, `harmony.py`, `blocks.py` | `writing.py` |
| `words` | `association.py` | `validation.py`, `review.py` |
| `validate` | `model.py` | `validation.py` |
| `review`, `profile` | `review.py`, `views.py`, `plan.py`, `profile.py` | `review.py` |
| `vocabulary` | `scripts/vocabulary.py` | `validation.py` |
| `round`, `revise`, `compare`, `audition`, and `scripts/excerpt.py` | `revision.py`, `compare.py`, `audition.py` (`revise` is in `studio.py` itself) | `revision.py` |
| `render`: each part's audio | `render.py`, `rawtake.py`, `perform.py`, and an engine each (`synth.py`, `drums.py`, `surge.py`, `layered.py`, `strung.py`) | `render.py`, `characters.py` |
| `render`: what its cache keeps, and when it is made again | `codekey.py`, `render.py` | `cachekeys.py` |
| `render`: the mix and the master | `mixbus.py`, `production.py`, `limiter.py`, `stage.py` | `mix.py` |
| `render`: a game loop | `loop.py` | `loop.py` |
| `analyze` | `analysis.py`, `measure.py` | `mix.py` |
| `export-midi`, `inspect-midi` | `midi.py`, `perform.py` | `midi.py` |
| `sounds`, `instruments` | `sounds.py`, `shortlist.py`, `instruments.py`, `characters.py` | `banks.py`, `characters.py` |
| `effects` | `effectscatalog.py` | `mix.py` |
| `still`, `video` | `roll.py` | `roll.py` |
| `clean`, and every file the tools write | `clean.py`, `files.py` | `files.py` |
| `doctor`, `configure`, `add-soundfont`, and the setup (`scripts/bootstrap.py`, `scripts/fetch_soundbanks.py`) | `bankcheck.py`, `sf2.py`, `audio.py` | `setup.py`, `banks.py` |
| Building a bank (`scripts/soundbank.py`) | `sf2.py`, `sf3.py`, `sfz.py`, `wavfile.py` | `banks.py` |
| A part that plays audio files | `clips.py` | `clips.py` |
| `plugin`, `install`, `run`, `add-sfz`, `add-tool`, `add-vst3`, `vst3` | `plugins.py`, `pluginstall.py`, `pluginbank.py`, `patchmeasure.py`, `trusted.py`, `coderun.py`, `pluginrun.py`, `plugengine.py`, `sfizz.py`, `vst3.py`, `vst3check.py`, and the host programs `scripts/vst3_host.py`, `scripts/surge_host.py`, `scripts/surgefx_host.py` | `plugins.py` |

A check's name says what it holds true, and `selfcheck.py` lists them all in the order they run (`ROSTER`, and `ROSTER_CONFIG` for those that need a renderer). A check is a function of `S` (the work folder, the configuration, the judging helpers and the bank fixture, and with a renderer the example project, its cache and `render`), named in its area's `CHECKS`, or in `CONFIG_CHECKS` when it needs a renderer: a new check is that function, its line there and its name in the roster. It also changes the number of checks the selfcheck runs: with a renderer always, and without one where it is placed in `ROSTER`. `tests/test_repository.py` keeps the two at its top (`CHECKS`, `CHECKS_WITH_A_RENDERER`), and this page, AGENTS.md and each README give them: the tests fail until all of them agree, naming the first page that does not. A few are named after the review that brought their cases, such as `fixes_of_review_p014a`: the name is a label the reports and `--only` use, and nothing more.

`selfchecks/matrix.py` holds one piece with a part of every engine the configuration plays and everything a plugin can give a piece, and takes it through the commands that take a piece (those that draw only where Pillow is installed). A new command, engine or thing a plugin provides fails the selfcheck until the tables at the top of that file name it: the engine or the thing gets a part of the piece, and the command goes among those that take a piece, which are run on it, or those that take none. A cell the skill refuses is listed with the words of its refusal.

The render cache names what it keeps by the code that made it, as Python parses that code (`codekey.py`). A comment, a docstring or a layout changed in a file therefore reuses a user's parts, and a changed statement in a module that makes a sound has them made again. `selfchecks/cachekeys.py` holds the list of the modules every synthesized part's name stands on (`CLOSURE`) and the table of what each name is made of. The renderer takes a new module in by itself where one of those imports it; add it to the list too, or a check fails and names it. The other names (of a character's bank, of the takes of effects and plugins, of a plugin's measurement) hold their few files one by one, and a check fails where one of those comes to import another module (`READS`): if it shapes what is kept, it goes into the name. No name holds the other files of `scripts/`, so a module of `musiclib/` does not import one (the check holds that too, and lists the two that do, for what shapes no sound).

## Paths under `research/`

A few comments in the scripts and a few lines of the guides name files under `research/` (a design note, a measurement script, a trial). Those are the project's development records. They are kept outside this repository, so such a path names where a figure came from and is not a file here; what the skill relies on is stated where it is cited, and the checks that guard it are in `scripts/selfcheck.py`, which runs them, and `scripts/selfchecks/`, which holds them by area.

## How the guides are written

An agent reads the guides in the middle of its work, often for one thing at a time. In the pages it looks things up in (`schema.md` and its pages, `commands.md`, `outputs.md`), write one fact a line, whole where it is looked for. Give each fact one page: another page that needs it links there rather than saying it again, so that a change is made once and no two pages disagree. Where a fact comes from goes beside it, as [Pull requests](#pull-requests) says.

## Running the tests

```bash
python3 -m venv .venv && . .venv/bin/activate        # Windows: py -m venv .venv, then .venv\Scripts\activate
python -m pip install -r skills/music-production/requirements.txt
python -m pip install pyyaml pytest pillow
python -m pytest -q tests
```

`git add` a new file first: the tests that read every file of the repository read the ones git lists.

The skill's own checks are among those tests, and they also run alone, into a new or empty folder:

```bash
python skills/music-production/scripts/selfcheck.py --work <new folder>                          # 278 checks without a renderer, about five minutes
python skills/music-production/scripts/selfcheck.py --work <new folder> --only "review_*"        # the checks whose names match, and those they need first
python skills/music-production/scripts/selfcheck.py --work <new folder> --config <config.json>   # with a renderer: 362 checks, 20 to 40 minutes
```

CI also reads the code with [Ruff](https://docs.astral.sh/ruff/), for a name that is not defined, which Python says only when the line runs, and for an import or a variable that nothing uses, which it never says, and it holds every function to the number of statements `ruff.toml` allows, the longest one's when the rule came in, rounded up to the next ten: none grows past that. The code has one layout, the one Ruff's formatter gives it. `ruff.toml` has the settings for both, and a finding, or a file laid out another way, fails the check. Another version may find other things or lay the code out another way, so install the one CI has:

```bash
python -m pip install ruff==0.17.7
ruff check --no-cache skills tests
ruff format --no-cache skills tests        # lays the code out; CI runs it with --check, which changes nothing
```

Some of the repository's tests hold the documents to the code, and say what to do when they fail:

- `references/compose-helpers.md` and `compose-helpers-blocks.md` are written from the docstrings of the helpers a composition script calls. Change the docstring, then run `python tests/helpers_reference.py --write`.
- A field given to the validator (`musiclib/model.py`'s `KNOWN`) needs its line on a page of the schema and its place in `schema.md`'s table "Where every field is".
- A guide in `references/` needs its row in `SKILL.md`'s reference map.
- A work a guide cites by author and year needs its entry under the guide's name in `references/sources.md`.
- A command line shown in a fenced block must parse as its script parses it.

On your fork the same tests run from the Actions tab: enable workflows there once, then start `tests` on your branch. Without a renderer configuration the render checks are skipped. To include them, run the bootstrap from the README and set `MUSIC_SKILL_CONFIG` to the configuration file.
