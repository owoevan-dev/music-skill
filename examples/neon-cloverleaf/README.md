# Neon Cloverleaf

Synthwave, an evening drive: 68 bars at 108 BPM in E minor, its hook going round four times, the last turn a minor third higher, with a half-time breakdown between; 27 parts, fourteen of them on Surge XT. Made by Claude Opus 5.5 (xhigh effort, in Claude Code) with a pre-release copy of this skill's version 0.12.0, in one take from the prompt below. Nobody replied to the agent while it worked, and nobody edited the notes it wrote.

Listen: [Neon Cloverleaf](https://github.com/owoevan-dev/music-skill/releases/download/examples-6/neon-cloverleaf.mp3) (2:37).

## The prompt

The message began with [the opening every piece was given](../prompt.md) and ended with this brief:

> A synthwave track of about two and a half minutes, an evening drive in neon light: a driving arpeggio, a big gated snare, a steady bass, lush pads and a bright lead with a melody that can be sung back. The hook arrives within the first fifteen seconds, is taken away for a half-time breakdown, and returns larger than before.

## The words

The agent drew twelve words at random with `studio.py words`, *pillar*, *gauze*, *tile*, *zoo*, *thimble*, *milk*, *pinball*, *ladder*, *crossword*, *intercom*, *clover*, *turnip*, and linked the brief and all twelve into one scene, which decided what the brief left open (the rest is in `song.json` and `decisions.md`):

> The last delivery of the evening: a small milk van, a crate of turnips beside the cans, drives from the dairy to the zoo. The ring road stands on concrete pillars that pass at equal distances; rain lies on the windscreen like gauze until the wiper lifts it; on the corner the pinball arcade throws its ball from bumper to bumper in neon. The way over is a cloverleaf: four loops that look the same and leave by four different roads, filled in like a crossword where one letter serves the road across and the road down. Halfway the van goes under, into a tiled tunnel, where a thimble on the dashboard taps and every sound comes back off the tiles; at the gate the driver presses the intercom, asks, is answered, asks again a rung higher on the ladder, until the gate opens and the same road goes up to the upper deck.

## Files and running it

`compose.py` is the agent's script, which writes every note (edited here only in the lines on how it finds the skill's scripts and its configuration). Beside it are `song.json`, `association.json` (the words), `decisions.md` (its answers to `review`) and `presets.json` (what the sound banks gave for its instruments, for the tests). With `MUSIC_SKILL_CONFIG` naming the configuration from the [install steps](../../README.md#install):

```
python compose.py
python ../../skills/music-production/scripts/studio.py render song.json --config <folder>/local-config.studio.json --output render
```

The render needs only the default bank, which the setup installs. Parts on Surge XT, which the setup installs, are a slightly different take each time; without it they play built-in sounds. Rendered again from scratch with the skill as published, all but its Surge XT parts came out identical, sample for sample.

## Licence

The composition and its recording are in the public domain under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). The sounds' licences are in [THIRD_PARTY.md](../../THIRD_PARTY.md); the script and the project file are code, under MIT.
