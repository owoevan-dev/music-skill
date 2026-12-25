# Whale on a Pin (圖釘上的鯨)

A dark alternative-rock song for solo piano, 136 bars in B minor at about 146 BPM. The agent first wrote the song whole, as data (a voice, two guitars, bass, drums and strings), then arranged it for two hands. One note, F sharp, stays in every chord of the chorus while the bass sinks by thirds, and the quiet chorus turns round it into E flat minor. Made by Claude Opus 5.6 (max effort, in Claude Code) with version 0.17.0 of this skill, in one run from one request. Nobody commented on the music while it was being written, and nobody edited the notes.

Listen: [Whale on a Pin](https://github.com/owoevan-dev/music-skill/releases/download/examples-7/whale-on-a-pin.mp3) (4:10).

## What was asked for

The request was a long one. It asked for an original solo piano piece in the manner of a well-known arranger of anime songs, dark and tragic: first a complete song of the agent's own, then its arrangement for two hands, with the tune in front throughout and nothing two hands cannot play. It named the passages to write, in order (a quiet opening, a wall of low chords, a guitar riff, a tremolo, a late climax), and the length.

## The words

The agent drew twelve words at random with `studio.py words`, *sushi*, *scorch*, *whale*, *pivot*, *curry*, *tusk*, *thumbtack*, *radiator*, *sink*, *pufferfish*, *pinch*, *embroider*, and linked the request and all twelve into one scene, which decided what the request left open (the rest is in `song.json`):

> A rented room over a closed sushi shop, a winter night. On the wall a postcard of a whale hangs on one thumbtack; when the radiator heats, the draught turns the card round that one point. A pot of curry has scorched and stands in the sink. The pipe knocks all night, never evenly. On the table lies a half-embroidered narwhal, the needle still in the cloth, the tusk one stitch short. In the window below, a pufferfish lantern swells. Whoever pinned the card has not come back. At the end the pin holds and the whale falls; only the pin is left on the wall.

## Files and running it

`compose.py` is the agent's script, which writes every note (edited here only in the lines on how it finds the skill's scripts and its configuration, and on the piano). Beside it are `song.json`, `association.json` (the words), `decisions.md` (its answers to `review`), `levels.json` (each part's level) and `presets.json` (what the sound banks gave for its instruments, for the tests). With `MUSIC_SKILL_CONFIG` naming the configuration from the [install steps](../../README.md#install):

```
python compose.py
python ../../skills/music-production/scripts/studio.py render song.json --config <folder>/local-config.studio.json --output render
```

The render needs the sound bank `piano_salamander` (`fetch_soundbanks.py --only piano_salamander`). Rendered again from scratch with 0.18.0 on Windows, it came out identical, sample for sample.

The agent had the skill's older piano, a Steinway. Here its parts play on the Salamander, the skill's piano since 0.18.0, about as loud as before; `decisions.md` is as the agent wrote it.

## Licence

The composition and its recording are in the public domain under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). The sounds' licences are in [THIRD_PARTY.md](../../THIRD_PARTY.md); the script and the project file are code, under MIT.
