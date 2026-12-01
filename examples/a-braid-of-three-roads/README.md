# A Braid of Three Roads

The main theme of a fantasy adventure game, Celtic in colour: 99 bars whose sections change meter (6/8, 7/8, 9/8, 6/8, 3/4), on whistle, fiddle, harp, plucked strings, hand drums and low strings, 23 parts in all, every one sampled. Made by Claude Opus 5.5 (xhigh effort, in Claude Code) with a pre-release copy of this skill's version 0.12.0, in one take from the prompt below. Nobody replied to the agent while it worked, and nobody edited the notes it wrote.

Listen: [A Braid of Three Roads](https://github.com/owoevan-dev/music-skill/releases/download/examples-6/a-braid-of-three-roads.mp3) (2:41).

## The prompt

The message began with [the opening every piece was given](../prompt.md) and ended with this brief:

> The main theme of a fantasy adventure game, about two and a half minutes, Celtic in colour: a whistle or flute and a fiddle trade the tune over harp, plucked strings, hand drum and low strings. It sets off within the first fifteen seconds with a melody to hum on a long walk. Let the meter change between sections (travelling music in six-eight, a dance in seven-eight, a broad arrival in three-four, for instance), so that each change is a turn in the road, and end on the widest statement.

## The words

The agent drew twelve words at random with `studio.py words`, *chin*, *tennis*, *volley*, *armadillo*, *braid*, *carpentry*, *toothbrush*, *scone*, *wagon*, *potato*, *pufferfish*, *lichen*, and linked the brief and all twelve into one scene, which decided what the brief left open (the rest is in `song.json` and `decisions.md`):

> A carpenter drives her wagon from a hill village down to the sea. Her girl rides on the tailboard, chin on her fist, her hair in a braid of three strands; a toothbrush rattles in its tin cup between a sack of potatoes and a tin of scones and keeps time with the wheel. At the crossroads fair two villages play tennis with no net: they volley the ball from far, then from near, then hand to hand, until it goes up and does not come down. While everyone looks up an armadillo rolls itself shut across the road, so they go round by the high moor, where there is only lichen on the stones. Down at the harbour the night's lantern is a pufferfish: it is blown up, a little wider with each breath, and lit, and by its light the three strands of the braid are seen at once.

## Files and running it

`compose.py` is the agent's script, which writes every note (edited here only in the lines on how it finds the skill's scripts and its configuration). Beside it are `song.json`, `association.json` (the words), `decisions.md` (its answers to `review`) and `presets.json` (what the sound banks gave for its instruments, for the tests). With `MUSIC_SKILL_CONFIG` naming the configuration from the [install steps](../../README.md#install):

```
python compose.py
python ../../skills/music-production/scripts/studio.py render song.json --config <folder>/local-config.studio.json --output render
```

The render needs the sound banks `cello_bigcat`, `iowa_brass`, `vcsl`, `vcsl_winds`, `vcsl_world`, `vsco`, `vsco_extra`, `vsco_strings` (`fetch_soundbanks.py --only examples` installs them with the other examples' banks). Rendered again from scratch with 0.12.0, it came out identical, sample for sample. From 0.12.1 its sampled parts keep the clock more closely, so a render differs a little from the recording ([changelog](../../CHANGELOG.md)).

## Licence

The composition and its recording are in the public domain under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). The sounds' licences are in [THIRD_PARTY.md](../../THIRD_PARTY.md); the script and the project file are code, under MIT.
