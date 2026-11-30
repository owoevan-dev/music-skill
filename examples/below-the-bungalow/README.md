# Below the Bungalow

Melodic house at 123 BPM: 96 bars in B minor and, in the second drop, B Dorian. A plucked hook of three notes over a bass that never starts a note on the beat, two builds and two drops with a quiet breakdown between. Made by Claude Opus 5.5 (xhigh effort, in Claude Code) with a pre-release copy of this skill's version 0.12.0, in one take from the prompt below. Nobody replied to the agent while it worked, and nobody edited the notes it wrote.

Listen: [Below the Bungalow](https://github.com/owoevan-dev/music-skill/releases/download/examples-6/below-the-bungalow.mp3) (3:12).

## The prompt

The message began with [the opening every piece was given](../prompt.md) and ended with this brief:

> Melodic house, about three minutes, in the low 120s: a warm pad, a rolling bass that moves against a four-on-the-floor kick, a plucked hook of a few notes heard in the first fifteen seconds, two builds and two drops, the second larger and changed, and a quiet breakdown between them where the chords come forward. Clear sections, as a DJ would want them.

## The words

The agent drew twelve words at random with `studio.py words`, *cellar*, *whittle*, *sputter*, *broccoli*, *crossword*, *scramble*, *pinball*, *bungalow*, *bookmark*, *rooster*, *dent*, *sofa*, and linked the brief and all twelve into one scene, which decided what the brief left open (the rest is in `song.json` and `decisions.md`):

> In the cellar of a bungalow someone has whittled a pinball table out of the frame of an old sofa and levelled it on a crate of broccoli; the boiler beside it sputters. Each ball bounces between the same few pegs, and a dent in the board turns it down to the same place every time. On the wall hangs a crossword whose words all cross on one letter, a bookmark in its page. In the middle of the night the players climb to the sitting room, to the piano beside the gap where the sofa stood, and the scrambled answer comes right. At the rooster's call they go down again: the dent has been planed out, and the ball runs past it, higher than it has been all night.

## Files and running it

`compose.py` is the agent's script, which writes every note (edited here only in the lines on how it finds the skill's scripts and its configuration). Beside it are `song.json`, `association.json` (the words), `decisions.md` (its answers to `review`) and `presets.json` (what the sound banks gave for its instruments, for the tests). With `MUSIC_SKILL_CONFIG` naming the configuration from the [install steps](../../README.md#install):

```
python compose.py
python ../../skills/music-production/scripts/studio.py render song.json --config <folder>/local-config.studio.json --output render
```

The render needs the sound bank `vcsl` (`fetch_soundbanks.py --only examples` installs it with the other examples' banks). Parts on Surge XT, which the setup installs, are a slightly different take each time; without it they play built-in sounds. Rendered again from scratch with the skill as published, all but its Surge XT parts came out identical, sample for sample.

## Licence

The composition and its recording are in the public domain under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). The sounds' licences are in [THIRD_PARTY.md](../../THIRD_PARTY.md); the script and the project file are code, under MIT.
