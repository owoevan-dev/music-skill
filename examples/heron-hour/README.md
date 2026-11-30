# Heron Hour

A lo-fi hip-hop beat for studying that loops without a seam: 40 bars in D flat major at 80 BPM, exactly two minutes, with an A flat in every chord and something changing every eight bars. Made by Claude Opus 5.5 (xhigh effort, in Claude Code) with a pre-release copy of this skill's version 0.12.0, in one take from the prompt below. Nobody replied to the agent while it worked, and nobody edited the notes it wrote.

Listen: [Heron Hour](https://github.com/owoevan-dev/music-skill/releases/download/examples-6/heron-hour.mp3) (2:05).

## The prompt

The message began with [the opening every piece was given](../prompt.md) and ended with this brief:

> A lo-fi hip-hop beat for studying, about two minutes, that loops without a seam: warm electric-piano chords, dusty swung drums with a soft kick and a snare that sits back, a round bass, and a small melody a listener can hum, heard in the first fifteen seconds. Something changes every eight bars (a fill, a chord, a counter-melody, the drums dropping out for a bar), so that it stays pleasant for an hour.

## The words

The agent drew twelve words at random with `studio.py words`, *funnel*, *heron*, *tadpole*, *scarecrow*, *pump*, *trivet*, *strawberry*, *speckle*, *ooze*, *stopwatch*, *bearing*, *teddy*, and linked the brief and all twelve into one scene, which decided what the brief left open (the rest is in `song.json` and `decisions.md`):

> A student has one hour of homework to do at a farmhouse kitchen table and starts the stopwatch. The kettle stands on its three-legged trivet and an old teddy leans on the sill. Through the window the hand pump drips through a funnel into the pond; tadpoles, each a round head and a flicking tail, wriggle in the speckled ooze and grow their legs while the hour goes by. A heron stands on one leg and does not move. Beyond it, in the strawberry field, the scarecrow swings slowly round on a worn bearing as the wind turns, and everything goes round but the heron.

## Files and running it

`compose.py` is the agent's script, which writes every note (edited here only in the lines on how it finds the skill's scripts and its configuration). Beside it are `song.json`, `association.json` (the words), `decisions.md` (its answers to `review`) and `presets.json` (what the sound banks gave for its instruments, for the tests). With `MUSIC_SKILL_CONFIG` naming the configuration from the [install steps](../../README.md#install):

```
python compose.py
python ../../skills/music-production/scripts/studio.py render song.json --config <folder>/local-config.studio.json --output render
```

The render needs the sound banks `bass_sneaky`, `guitar_shiny`, `iowa_winds`, `rusty`, `vcsl`, `vcsl_keys`, `vcsl_world` (`fetch_soundbanks.py --only examples` installs them with the other examples' banks). Parts on Surge XT, which the setup installs, are a slightly different take each time; without it they play built-in sounds. The render also writes the seamless loop. Rendered again from scratch with the skill as published, all but its Surge XT parts came out identical, sample for sample.

## Licence

The composition and its recording are in the public domain under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). The sounds' licences are in [THIRD_PARTY.md](../../THIRD_PARTY.md); the script and the project file are code, under MIT.
