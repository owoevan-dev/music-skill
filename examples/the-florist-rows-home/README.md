# The Florist Rows Home

A relaxed late-evening swing piece for tenor saxophone, piano, double bass and brushes: 74 bars in E flat major at 118 BPM; the tune, a piano solo, a saxophone solo, and the tune again with a small change at the end. Made by Claude Opus 5.5 (xhigh effort, in Claude Code) with a pre-release copy of this skill's version 0.12.0, in one take from the prompt below. Nobody replied to the agent while it worked, and nobody edited the notes it wrote.

Listen: [The Florist Rows Home](https://github.com/owoevan-dev/music-skill/releases/download/examples-6/the-florist-rows-home.mp3) (2:34).

## The prompt

The message began with [the opening every piece was given](../prompt.md) and ended with this brief:

> A relaxed late-evening swing piece for a small group, piano, double bass, drums played with brushes and a tenor saxophone, about two and a half minutes, at an easy medium tempo. The head is a singable tune of the group's own, played by the saxophone within the first fifteen seconds; then a short piano solo and a short saxophone solo over the changes, the comping and the bass answering the soloist, and the head again with a small change at the end.

## The words

The agent drew twelve words at random with `studio.py words`, *sag*, *florist*, *pour*, *fin*, *winch*, *zigzag*, *nougat*, *bookcase*, *panda*, *rowboat*, *flywheel*, *poncho*, and linked the brief and all twelve into one scene, which decided what the brief left open (the rest is in `song.json` and `decisions.md`):

> Closing time at a florist's on a canal. The florist pours the day's last bucket over the step; the awning sags, and is wound up on its old winch, whose little flywheel runs on for a while after the hand has let go. In the back room stands the bookcase, the toy panda on its top shelf and the tin of nougat beside it; she takes a piece, pulls on a poncho and rows home. Her rowboat's one fin is broken, so it crosses the water in a zigzag: a pull and a long glide, a pull and a long glide.

## Files and running it

`compose.py` is the agent's script, which writes every note (edited here only in the lines on how it finds the skill's scripts and its configuration). Beside it are `song.json`, `association.json` (the words), `decisions.md` (its answers to `review`) and `presets.json` (what the sound banks gave for its instruments, for the tests). With `MUSIC_SKILL_CONFIG` naming the configuration from the [install steps](../../README.md#install):

```
python compose.py
python ../../skills/music-production/scripts/studio.py render song.json --config <folder>/local-config.studio.json --output render
```

The render needs the sound banks `bass_sneaky`, `vcsl`, `vcsl_winds` (`fetch_soundbanks.py --only examples` installs them with the other examples' banks). Rendered again from scratch with 0.12.0, it came out identical, sample for sample. From 0.12.1 its sampled parts keep the clock more closely, so a render differs a little from the recording ([changelog](../../CHANGELOG.md)).

## Licence

The composition and its recording are in the public domain under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). The sounds' licences are in [THIRD_PARTY.md](../../THIRD_PARTY.md); the script and the project file are code, under MIT.
