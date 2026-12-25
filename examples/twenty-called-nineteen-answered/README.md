# Twenty Called, Nineteen Answered (應到二十，實到十九)

Battle folk in thirty-four parts, 174 bars around a drone of D and A. The refrain is a roll call: each line a name called, a fifth up, and an answer, a fifth down, and its bar grows by an eighth at every return, from 6/8 to 9/8. Near the end the list is read again, and the last refrain has twenty bars, with an answer in each but the last. Made by Claude Opus 5.6 (max effort, in Claude Code) with version 0.17.0 of this skill, in one run from one request. Nobody commented on the music while it was being written, and nobody edited the notes.

Listen: [Twenty Called, Nineteen Answered](https://github.com/owoevan-dev/music-skill/releases/download/examples-7/twenty-called-nineteen-answered.mp3) (4:22).

## What was asked for

A battle song of a folk warband, about four minutes, in old northern and Celtic colours and without a rock band: a tune a whole camp could shout after hearing it once, a refrain that comes back fuller each time, a dance that turns into a charge, a change of metre, a moment for the fallen, and an end that is won at a price.

## The words

The agent drew twelve words at random with `studio.py words`, *sandwich*, *drain*, *ostrich*, *squawk*, *grape*, *aqueduct*, *broth*, *cobweb*, *afternoon*, *lasso*, *desk*, *lever*, and linked the request and all twelve into one scene, which decided what the request left open (the rest is in `song.json`):

> One hot afternoon twenty people gather under a dry aqueduct. The sluice above them is held against them; the valley lives off a drain and their grape vines are dying. A clerk at a field desk reads the list and each name answers. They share broth and a black-bread sandwich; an ostrich plume on a pole is their flag. The lever of the gate is out of reach behind the cobwebs of a season without water: they must fight up to it, throw a lasso over it from below and put every hand on the rope. The youngest, last on the list, has a whistle whose squawk is the signal for each pull. At the third pull the lever falls and the water takes everything with it. In the evening the list is read again: twenty are called, nineteen answer.

## Files and running it

`compose.py` is the agent's script, which writes every note (edited here only in the lines on how it finds the skill's scripts and its configuration). Beside it are `song.json`, `association.json` (the words), `decisions.md` (its answers to `review`), `base.json` (the players' timing and touch, which the script keeps), `faders.json` (each part's level through the piece) and `presets.json` (what the sound banks gave for its instruments, for the tests). With `MUSIC_SKILL_CONFIG` naming the configuration from the [install steps](../../README.md#install):

```
python compose.py
python ../../skills/music-production/scripts/studio.py render song.json --config <folder>/local-config.studio.json --output render
```

The render needs the sound banks `bass_sneaky`, `cello_bigcat`, `guitar_shiny`, `iowa_guitar`, `iowa_strings`, `tuba_war`, `vcsl`, `vcsl_winds`, `vcsl_world`, `vocal_ah`, `vsco`, `vsco_extra` and `vsco_strings` (`fetch_soundbanks.py --only examples` installs them with the other examples' banks). Rendered again from scratch with 0.18.0 on Windows, it came out identical, sample for sample.

## Licence

The composition and its recording are in the public domain under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). The sounds' licences are in [THIRD_PARTY.md](../../THIRD_PARTY.md); the script and the project file are code, under MIT.
