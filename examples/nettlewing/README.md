# Nettlewing (蕁麻之翼)

A concert piano and strings over drum and bass, 158 bars in F minor at up to 176 BPM. The piano states the theme alone; then come a first drop, a half-time passage, twenty-four bars without drums, a second drop a tritone away, and the way home. Made by Claude Opus 5.6 (xhigh effort, in Claude Code) with version 0.17.0 of this skill, in one run from one request. Nobody commented on the music while it was being written, and nobody edited the notes.

Listen: [Nettlewing](https://github.com/owoevan-dev/music-skill/releases/download/examples-7/nettlewing.mp3) (3:52).

## What was asked for

A virtuoso piano over fast drum and bass, of the kind heard in Japanese rhythm games, about three and a half minutes: a singing theme in the minor, real strings that answer it, drums that live, a half-time passage, a section without drums, a second drop that is no copy of the first, and one modulation that surprises and is prepared.

## The words

The agent drew twelve words at random with `studio.py words`, *tin*, *cobbler*, *flap*, *frown*, *furrow*, *lunchbox*, *chocolate*, *gull*, *steamroller*, *knot*, *nettle*, *fling*, and linked the request and all twelve into one scene, which decided what the request left open (the rest is in `song.json`):

> Before light, on a harbour road, a cobbler laces his daughter's boots with a knot he will not explain and puts a tin lunchbox in her hand with one square of chocolate in it. He says nothing; there is only the frown, one furrow between the brows. The ferry will not wait and the road is closed: a steamroller is flattening it. She takes the short cut through the nettles and runs, the tin rattling, the stings quick as sparks. At the quay she stops. A gull comes down beside her with a flap of its wings, and she opens the lid. The chocolate she had been saving for the crossing she flings up; the gull takes it and goes out over the water with nettle seed on its wing. On deck, the knot has held.

## Files and running it

`compose.py` is the agent's script, which writes every note (edited here only in the lines on how it finds the skill's scripts and its configuration, and on the piano). Beside it are `song.json`, `association.json` (the words), `decisions.md` (its answers to `review`) and `presets.json` (what the sound banks gave for its instruments, for the tests). With `MUSIC_SKILL_CONFIG` naming the configuration from the [install steps](../../README.md#install):

```
python compose.py
python ../../skills/music-production/scripts/studio.py render song.json --config <folder>/local-config.studio.json --output render
```

The render needs the sound banks `cello_bigcat`, `piano_salamander`, `rusty`, `vcsl`, `vcsl_world`, `vsco`, `vsco_extra` and `vsco_strings` (`fetch_soundbanks.py --only examples` installs them with the other examples' banks). Parts on Surge XT, which the setup installs, are a slightly different take each time; without it they play built-in sounds.

The agent had the skill's older piano, a Steinway. Here its parts play on the Salamander, the skill's piano since 0.18.0, about as loud as before; `decisions.md` is as the agent wrote it.

## Licence

The composition and its recording are in the public domain under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). The sounds' licences are in [THIRD_PARTY.md](../../THIRD_PARTY.md); the script and the project file are code, under MIT.
