# Noon Comes Down the Canyon

An instrumental in the manner of indie rock and folk-pop for a band: 84 bars in A major at 134 BPM, on 19 parts. A riff in sixes runs against the bar, the verse tune is handed from a guitar to a trumpet, the bridge is in half time, and the last chorus is the largest. Made by Claude Opus 5.5 (xhigh effort, in Claude Code) with a pre-release copy of this skill's version 0.12.0, in one take from the prompt below. Nobody replied to the agent while it worked, and nobody edited the notes it wrote.

Listen: [Noon Comes Down the Canyon](https://github.com/owoevan-dev/music-skill/releases/download/examples-6/noon-comes-down-the-canyon.mp3) (2:36).

## The prompt

The message began with [the opening every piece was given](../prompt.md) and ended with this brief:

> An instrumental in the manner of indie rock and folk-pop, about two and a half minutes: clean, jangly electric guitars and a grittier one, acoustic strumming, a drum kit and a melodic bass. It is built like a song, with verses, a lift and a chorus whose tune, carried by instruments in place of a singer, is caught at once; the main riff is heard within the first fifteen seconds. A bridge changes the colour, and the last chorus is the largest.

## The words

The agent drew twelve words at random with `studio.py words`, *clammy*, *soak*, *matte*, *beret*, *pleat*, *stripe*, *compost*, *beehive*, *canyon*, *bench*, *lagoon*, *bowl*, and linked the brief and all twelve into one scene, which decided what the brief left open (the rest is in `song.json` and `decisions.md`):

> Before anyone else is up, someone in a matte green beret sits on the bench by a flooded quarry at the bottom of a canyon, the lagoon, the pleats of her skirt soaked and clammy from the night, a bowl of peelings on her knees for the compost beside the beehive. One bee circles one flower, and then another bee. The canyon is in shadow, everything matte; the sun comes down the wall one stripe of rock at a time. She sings, and the canyon answers. Once she goes into the lagoon, where the same song is green and slow and in another key; she comes up, and the last stripe is hers: noon, the whole hive, every colour with its shine.

## Files and running it

`compose.py` is the agent's script, which writes every note (edited here only in the lines on how it finds the skill's scripts and its configuration). Beside it are `song.json`, `association.json` (the words), `decisions.md` (its answers to `review`) and `presets.json` (what the sound banks gave for its instruments, for the tests). With `MUSIC_SKILL_CONFIG` naming the configuration from the [install steps](../../README.md#install):

```
python compose.py --keep
python ../../skills/music-production/scripts/studio.py render song.json --config <folder>/local-config.studio.json --output render
```

The render needs the sound banks `bass_pick`, `cello_bigcat`, `fsbs_clean`, `fsbs_direct`, `guitar_shiny`, `rusty`, `vcsl`, `vcsl_world`, `vocal_ah`, `vsco` (`fetch_soundbanks.py --only examples` installs them with the other examples' banks). Its Surge XT Effects chains, which the setup installs, are left out where the plugin is missing. Rendered again from scratch with 0.12.0, it came out identical, sample for sample. From 0.12.1 its sampled parts keep the clock more closely, so a render differs a little from the recording ([changelog](../../CHANGELOG.md)). The script runs beside the published `song.json` and keeps its performance.

## Licence

The composition and its recording are in the public domain under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). The sounds' licences are in [THIRD_PARTY.md](../../THIRD_PARTY.md); the script and the project file are code, under MIT.
