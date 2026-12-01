# Raft of Lace

A virtuoso solo piano showpiece in the manner of a concert arrangement of an anime theme: 113 bars, about 168 BPM in its fast sections and free in others, in G sharp minor, the last chorus a minor third higher in B minor. The tune is stated quietly, breaks out in octaves filled with chords, and wins through to a decisive last bar. Made by Claude Opus 5.5 (xhigh effort, in Claude Code) with a pre-release copy of this skill's version 0.12.0, in one take from the prompt below. Nobody replied to the agent while it worked, and nobody edited the notes it wrote.

Listen: [Raft of Lace](https://github.com/owoevan-dev/music-skill/releases/download/examples-6/raft-of-lace.mp3) (3:14).

## The prompt

The message began with [the opening every piece was given](../prompt.md) and ended with this brief:

> A brilliant solo piano showpiece in the manner of a virtuoso concert arrangement of an anime theme, about three minutes, fast and dramatic. It opens with a short flourish and states the tune, quietly, within the first fifteen seconds, then breaks out: the tune in octaves with full chords inside the right hand, the left hand leaping between deep basses and chords in the middle or rushing in wide arpeggios, runs and chromatic sweeps that carry from one phrase to the next, octave tremolos and repeated chords that drive like a drum kit, and once the tune in the middle of the texture with both hands playing around it. Give it the shape of a song, verse, lift and chorus, with a hushed, freely timed passage and a short cadenza before the last chorus, which is the grandest of all, in a higher key, to a decisive last bar. One piano, two hands: it should sound hard to play and still lie under two hands.

## The words

The agent drew twelve words at random with `studio.py words`, *plunger*, *birdbath*, *telephone*, *khaki*, *limousine*, *shears*, *inlet*, *salad*, *thimble*, *lace*, *pillar*, *raft*, and linked the brief and all twelve into one scene, which decided what the brief left open (the rest is in `song.json` and `decisions.md`):

> The last chase of a serial. A telephone rings three times in a house by an inlet on the night before a wedding. The seamstress who has sewn the bride's lace hears who is calling, puts her thimble in the pocket of a khaki coat and takes up the shears. Behind her the black limousine starts its motor; the table and its salad go over; she runs between the pillars of the porch and past the birdbath, where for a moment everything is still and the moon lies in the water. Then the shears cut the raft free, the lace itself is the sail, and halfway over the inlet she pushes the plunger of the fireworks meant for the wedding: the whole sky, and the far shore.

## Files and running it

`compose.py` is the agent's script, which writes every note (edited here only in the lines on how it finds the skill's scripts and its configuration). Beside it are `song.json`, `association.json` (the words), `decisions.md` (its answers to `review`) and `presets.json` (what the sound banks gave for its instruments, for the tests). With `MUSIC_SKILL_CONFIG` naming the configuration from the [install steps](../../README.md#install):

```
python compose.py
python ../../skills/music-production/scripts/studio.py render song.json --config <folder>/local-config.studio.json --output render
```

The render needs the sound bank `vcsl` (`fetch_soundbanks.py --only examples` installs it with the other examples' banks). Rendered again from scratch with 0.12.0, it came out identical, sample for sample. From 0.12.1 its sampled parts keep the clock more closely, so a render differs a little from the recording ([changelog](../../CHANGELOG.md)).

## Licence

The composition and its recording are in the public domain under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). The sounds' licences are in [THIRD_PARTY.md](../../THIRD_PARTY.md); the script and the project file are code, under MIT.
