"""Variety for the parts the characters do not reach: a piece's own pick among presets the guides give as
equivalents for one job, and its own small colour.  Builder side only (`Song.part(..., vary=<family>)`): it writes the
part's preset and a `mix.eq`, ordinary fields the render plays as written; a preset or an EQ the script names wins.

The equivalents, as the guides name them for a style:
- `bass`: bass_darkblack 0:33 and bass_pick 0:0 in rock, pop and J-pop (rock-and-metal.md, pop-and-ballad.md,
  anime-opening.md), and bass_finger 0:0 in an anime opening (anime-opening.md);
- `guitar_distorted`: fsbs_dist1 0:0 and fsbs_dist2 0:0 in rock (rock-and-metal.md) and for a power ballad
  (pop-and-ballad.md);
- `guitar_clean`: fsbs_clean 0:0 in rock and pop (rock-and-metal.md, pop-and-ballad.md), and guitar_shiny 0:26, the
  archtop electric, in pop (pop-and-ballad.md);
- `kit`: rusty 0:0, the skill's one acoustic kit (anime-opening.md: a piece's drums differ by their pattern and their
  processing): here by the colour alone;
- `piano`: for every piano part the first of these that is there (piano-and-chamber.md), an order and not a draw: the
  Salamander, piano_salamander 0:0, the Steinway, vcsl 0:0, and the General MIDI piano of the bank the setup installs,
  default 0:0; in lo-fi, a piece built on an upright's sound, one of the uprights that guide names (vcsl_keys 0:3,
  vcsl_keys 1:3, vsco_colors 0:0) where its bank is there, with the decision review's piano question asks for.

The pick is drawn from the piece's title and the part's id among the equivalents the configuration has; a short list
can give two pieces the same one.  The colour is three peaking bands at 120 Hz, 1 kHz and 5 kHz, each from -1.5 to +1.5
dB drawn the same way (the skill's choice); no reverb space is drawn, so the role's own stays."""

import hashlib
import json

EQUIVALENTS = {
    'bass': [
        ('bass_darkblack 0:33', ('rock', 'pop', 'jpop')),
        ('bass_pick 0:0', ('rock', 'pop', 'jpop')),
        ('bass_finger 0:0', ('jpop/anime-opening',)),
    ],
    'guitar_distorted': [('fsbs_dist1 0:0', ('rock', 'pop/ballad')), ('fsbs_dist2 0:0', ('rock', 'pop/ballad'))],
    'guitar_clean': [('fsbs_clean 0:0', ('rock', 'pop')), ('guitar_shiny 0:26', ('pop',))],
    'kit': [('rusty 0:0', None)],
    'piano': [('piano_salamander 0:0', None), ('vcsl 0:0', None), ('default 0:0', None)],
}
UPRIGHTS = (('vcsl_keys 0:3', 'vcsl_keys 1:3', 'vsco_colors 0:0'), ('beats/lo-fi',))
EQ_BANDS = (120, 1000, 5000)


def _timbre(style):
    """The entry ("family/sub-style") that governs a project's timbre, as styles.governing reads it: the one its `style`
    borrows for `timbre`, else its primary; None without a style (a lo-fi piece borrowing rock's timbre found no
    bass, the primary alone being read)."""
    if isinstance(style, dict):
        borrowed = style.get('borrow')
        if isinstance(borrowed, dict) and isinstance(borrowed.get('timbre'), str):
            return borrowed['timbre']
        style = style.get('primary')
    return style if isinstance(style, str) else None


def _fits(styles, style):
    """Whether an entry's styles take the project's: None takes every style; a family takes its sub-styles."""
    if styles is None:
        return True
    if style is None:
        return False
    return any(style == s or style.split('/')[0] == s for s in styles)


def _draw(seed, *names):
    """A number in [0, 1) from a hash of the seed and names."""
    return (
        int.from_bytes(
            hashlib.sha256(json.dumps([seed, *names], ensure_ascii=False).encode('utf-8')).digest()[:8], 'big'
        )
        / 2**64
    )


def families():
    return tuple(EQUIVALENTS)


def choose(config, family, style, seed):
    """(the instrument, a decision as (kind, text) or None) for a part of `family` in `style`, drawn by `seed` among the
    equivalents whose banks the configuration has (a piano outside lo-fi: the first of them); None where none fits."""
    if family not in EQUIVALENTS:
        raise ValueError(f'vary: {family!r} is not a family of variety; the families: {", ".join(EQUIVALENTS)}')
    from .review import own_banks

    # a bank by its name, as the guides name it; the Salamander, whose name is new, and the default bank only where they are
    # this skill's: a bank of the user's own there may hold anything at 0:0
    checked = {'piano_salamander', 'default'}
    have = set((config or {}).get('soundfonts', {})) - checked | own_banks(config or {}) & checked
    style = _timbre(style)
    if family == 'piano' and _fits(UPRIGHTS[1], style):
        rows = [r for r in UPRIGHTS[0] if r.split()[0] in have]
        if rows:
            pick = rows[int(_draw(seed, family) * len(rows))]
            return pick, (
                'piano',
                f"the piece is built on an upright's sound (variety, seed {json.dumps(seed, ensure_ascii=False)})",
            )
    rows = [r for r, styles in EQUIVALENTS[family] if _fits(styles, style) and r.split()[0] in have]
    if not rows:
        return None
    return rows[0 if family == 'piano' else int(_draw(seed, family) * len(rows))], None


def colour(seed):
    """A part's own colour: `mix.eq` points [[Hz, dB], ...] on three bands, each from -1.5 to +1.5 dB."""
    return [[hz, round(-1.5 + 3 * _draw(seed, 'eq', hz), 1)] for hz in EQ_BANDS]
