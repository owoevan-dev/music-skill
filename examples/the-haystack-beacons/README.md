# The Haystack Beacons

A trailer cue for an epic fantasy film, for full orchestra, war drums and three synthesizer parts: 57 bars in 55 parts. A five-note motif is heard alone, drums and low strings stack up in three waves, everything falls silent for a bar, and the theme breaks out of the motif's own pitches. Made by Claude Opus 5.5 (xhigh effort, in Claude Code) with a pre-release copy of this skill's version 0.12.0, in one take from the prompt below. Nobody replied to the agent while it worked, and nobody edited the notes it wrote.

Listen: [The Haystack Beacons](https://github.com/owoevan-dev/music-skill/releases/download/examples-6/the-haystack-beacons.mp3) (2:30).

## The prompt

The message began with [the opening every piece was given](../prompt.md) and ended with this brief:

> A trailer cue for an epic fantasy film, about two and a half minutes, for full orchestra with cinematic percussion and, if it helps, a synthesizer or two. It opens quiet and tense, with a short motif that can be recognised within the first fifteen seconds. Drums and low strings stack up in waves; after a breath of silence the brass and strings break out in a heroic theme that stays in the memory after one hearing, in the widest statement of the piece. It ends on that theme's last hit, not on a fade.

## The words

The agent drew twelve words at random with `studio.py words`, *bathrobe*, *headlight*, *steamroller*, *wobble*, *pickle*, *motel*, *haystack*, *dishwasher*, *zigzag*, *boardwalk*, *blur*, *gravel*, and linked the brief and all twelve into one scene, which decided what the brief left open (the rest is in `song.json` and `decisions.md`):

> The night before a war, on a coast of brine marshes crossed by one long boardwalk. At the last motel on it everyone sleeps but the dishwasher, who stands out on the planks in a borrowed bathrobe and sees a single headlight far off in the blur of the mist: a rider's lamp, and it wobbles, and it zigzags, two lengths forward and one back, because the rider is tired. Behind the lamp the gravel begins to tick under something that does not zigzag: a war-engine as tall as a house, a steamroller of stone, coming straight on. The dishwasher rolls out a pickle barrel of lamp oil and lights the haystack by the inn. The next hill sees it and lights its own, and the next; each fire the engine answers by coming on faster. Then the wind drops and every light goes out. For one breath the coast is black. And then all the haystacks stand up in flame at once, and by that light the lamp turns out to have been the herald all along, and the engine stops.

## Files and running it

`compose.py` is the agent's script, which writes every note (edited here only in the lines on how it finds the skill's scripts and its configuration). Beside it are `song.json`, `association.json` (the words), `decisions.md` (its answers to `review`) and `presets.json` (what the sound banks gave for its instruments, for the tests). With `MUSIC_SKILL_CONFIG` naming the configuration from the [install steps](../../README.md#install):

```
python compose.py
python ../../skills/music-production/scripts/studio.py render song.json --config <folder>/local-config.studio.json --output render
```

The render needs the sound banks `cello_bigcat`, `iowa_brass`, `iowa_perc`, `vcsl`, `vcsl_world`, `vsco`, `vsco_colors`, `vsco_extra`, `vsco_strings` (`fetch_soundbanks.py --only examples` installs them with the other examples' banks). Parts on Surge XT, which the setup installs, are a slightly different take each time; without it they play built-in sounds. Rendered again from scratch with 0.12.0, all but its Surge XT parts came out identical, sample for sample. From 0.12.1 its sampled parts keep the clock more closely, so a render differs a little from the recording ([changelog](../../CHANGELOG.md)). From 0.13, with the rebuilt `iowa_perc` bank the setup installs, its orchestra bells and tam-tam start at their strokes, so a render differs from the recording there as well.

## Licence

The composition and its recording are in the public domain under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). The sounds' licences are in [THIRD_PARTY.md](../../THIRD_PARTY.md); the script and the project file are code, under MIT.
