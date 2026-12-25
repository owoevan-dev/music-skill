#!/usr/bin/env python
"""Twenty Called, Nineteen Answered: a battle song for a folk warband.

    python compose.py             writes song.json (the whole arrangement)
    python compose.py --skeleton  writes skeleton.json (tune, second line, bass and chords only)

A roll call: each line of the refrain is a name called (a fifth up) and an answer (a fifth down).  The refrain's bar grows by
one eighth at every return (6, 7, 8, 9), and the new room goes to the answers.
"""
import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
import os  # noqa: E402

# Edited for this repository: the skill's scripts are found from this file's place, or on PYTHONPATH, and MUSIC_SKILL_CONFIG names the configuration
# with the sound banks (the agent's own lines named folders of the machine it ran on).
SKILL = next((p for d in Path(__file__).resolve().parents for p in (d / 'skills' / 'music-production' / 'scripts', d / 'music-production' / 'scripts') if p.is_dir()), None)
if SKILL:
    sys.path.insert(0, str(SKILL))
CONFIG = os.environ.get('MUSIC_SKILL_CONFIG')
from musiclib import blocks, expression, layered  # noqa: E402
from musiclib.builder import Song, pitch_of  # noqa: E402
from musiclib.played import Clock  # noqa: E402
from musiclib.voicing import voice_lead  # noqa: E402

TITLE = '應到二十，實到十九 Twenty Called, Nineteen Answered'
SKELETON = '--skeleton' in sys.argv

# ---------------------------------------------------------------------------------------------------------------- form
# id, bars, eighths in a bar, how the eighths group, what the section is for
FORM = [
    ('list', 17, 6, (3, 3), 'the clerk raps for silence; one fiddle calls the names; at the second reading each answer adds its player'),
    ('dance', 24, 6, (3, 3), 'the shared pot: low fiddle jig over a walking ground, the fiddle joins, then both tunes at once'),
    ('few', 16, 7, (3, 2, 2), 'the refrain with a few on the rope, an eighth longer; the low fiddle takes it over'),
    ('charge', 28, 7, (2, 2, 3), 'the dance turns into a charge: a long-legged riff in seven, then a ladder of calls that climbs faster and faster'),
    ('all', 16, 8, (3, 3, 2), 'the refrain with everyone, an eighth longer again'),
    ('gate', 12, 8, (3, 3, 2), 'three pulls on the lever, each longer than the last, by semitones over a pedal that will not move'),
    ('flood', 10, 8, (3, 3, 2), 'the water: the first F sharp, the bass set free, everything carried down'),
    ('names', 20, 6, (3, 3), 'the evening: the list is read again and the places of the answers stay empty'),
    ('rope', 8, 9, (3, 3, 3), 'the knock of the missing answer becomes a beat; one after another they take the rope again'),
    ('twenty', 20, 9, (3, 3, 3), 'the refrain with its longest arm, the men singing it: twenty bars, an answer in each but the last'),
    ('here', 3, 9, (3, 3, 3), 'the caller answers for the one who does not'),
]
FIRST, COUNT, LEN, GROUPS, SECTION = {}, {}, {}, {}, {}
bar = 1
for ident, bars, eighths, groups, _ in FORM:
    FIRST[ident], COUNT[ident] = bar, bars
    for k in range(bars):
        LEN[bar], GROUPS[bar], SECTION[bar] = eighths, groups, ident
        bar += 1
BARS = bar - 1
STARTS = {}
x = 0.0
for b in range(1, BARS + 2):
    STARTS[b] = x
    x += LEN.get(b, 0) * 0.5


def at(section, n=1):
    """The n-th bar of a section, as a bar of the piece."""
    if not 1 <= n <= COUNT[section]:
        raise ValueError((section, n))
    return FIRST[section] + n - 1


# quarter-note tempo by section and bar: a band that pushes into the charge and leans back into the wide bars
TEMPO = {}
for ident, marks in {
    'list': {1: 160, 2: 157, 3: 155, 4: 157, 5: 155, 6: 159, 7: 161, 8: 158, 9: 155, 10: 160, 11: 159, 12: 161, 14: 163, 16: 162},
    'dance': {1: 164},
    'few': {1: 168},
    'charge': {1: 173, 17: 176, 25: 178},
    'all': {1: 170, 9: 171},
    'gate': {1: 172, 8: 175, 12: 164},
    'flood': {1: 168, 5: 165, 7: 158, 9: 140, 10: 110},
    'names': {1: 74, 2: 70, 3: 76, 4: 69, 5: 80, 6: 78, 7: 73, 8: 64, 9: 73, 10: 72, 11: 75, 12: 74, 13: 78, 14: 76, 15: 70, 16: 62,
              17: 71, 18: 70, 19: 66, 20: 80},
    'rope': {1: 128, 2: 134, 3: 141, 4: 149, 5: 157, 6: 164, 7: 170, 8: 174},
    'twenty': {1: 172, 13: 172, 17: 168, 19: 162, 20: 154},
    'here': {1: 84, 2: 74, 3: 70},
}.items():
    for n, v in marks.items():
        TEMPO[at(ident, n)] = v


def bpm(b):
    return TEMPO[max(k for k in TEMPO if k <= b)]


song = Song(TITLE, BARS, tempo=[[STARTS[b], v] for b, v in sorted(TEMPO.items())], meter=(6, 8), tail_seconds=1.2, config=CONFIG,
            meters=[(FIRST[i], (n, 8)) for i, _, n, _, _ in FORM if i != 'list'])
for ident, bars, _, _, intent in FORM:
    song.section(ident, bars, intent)
song.project['performance'] = {'version': 2}
song.project['style'] = 'folk/celtic'

# ------------------------------------------------------------------------------------------------------------- harmony
# chords by section, a bar between bars; '@n' starts one at the n-th eighth of the bar (from 0), '%' leaves the last one on
CHORDS = {
    'list': 'D5 | % | % | % | G | D5 | % | C | D5 | % | % | % | G | D5 | % | C | D5',
    'dance': 'Dm | C | G/B | Am | Dm | C | Dm/F C/E@3 | Dm | F | C/E | G | Am | Dm | C/E | F C@3 | Dm | '
             'Dm | C | G/B | Am | Dm | C | F G@3 | Am Am7/G@3',
    'few': 'D5 | % | F | G | Dm C/E@3 Dm/F@5 | Am F@3 | C | Dm | Dm | Dm7/C | F/A | G/B | Dm C/E@3 Dm/F@5 | Am F@3 | C | Dm',
    'charge': 'D5 | Gadd9/D | D5 | C/D D5@4 | D5 | % | % | C/D D5@2 | F | G/F F@4 | F | C/F F@4 | G | % | % | % | '
              'Dm | % | G6/B | % | F/A | G | Fmaj7 Bb@4 | C Am@4 | Am | % | Am G/B@2 C@4 | C/E F@2 G@4',
    'all': 'D5 | Dm7/C | F/A | G/B | Dm C/E@3 Dm/F@6 | G9 Am@6 | C | Dm | D5 C6@7 | C6 | F/A Em7@7 | Em7 | Dm C/E@3 Dm/F@6 | G9 Am@6 | Fmaj9 | D5',
    'gate': 'A5 | Bb/A | A5 | A5 | Bb/A | G/A | Gm/A | A5 | Bb/A | G/A | F/A | A7',
    'flood': 'D | % | C | % | G/B | % | Gm/Bb | % | Dm/A | A7sus4',
    'names': 'D5 | % | % | Gm/D | D5 | % | C | D5 | Dm | A/C# | Am/C | Gm/Bb | Dm/A Am7@3 | Gm7 C/G@3 | C6 | Bbmaj7 | D5 | % | % | %',
    'rope': 'D5 | % | % | % | Am7/D | D5 | C/D | A5',
    'twenty': 'D5 | % | % | G/D | D5 | Am7/D | C/D | D5 | Dm | Dm7/C | F/A | G/B | Dm7 | Fmaj9 | C/G G7@6 | Am7/C | Bb | D5 | % | A5',
    'here': 'A5 D5@4 | % | %',
}
for ident, text in CHORDS.items():
    chunks = [c.strip() for c in text.split('|')]
    if len(chunks) != COUNT[ident]:
        raise ValueError(f'{ident}: {len(chunks)} bars of chords, {COUNT[ident]} bars')
    for n, chunk in enumerate(chunks, 1):
        for item in chunk.split():
            symbol, _, e = item.partition('@')
            if symbol != '%':
                song.harmony(at(ident, n), 1 + int(e or 0) * 0.5, symbol)

# --------------------------------------------------------------------------------------------------- a small notation
# One line of music: bars separated by '|', each token 'pitch:eighths' with marks:  - slur to the next, . short, > accent,
# ! strong accent, < softer, ^ a cut before it (the neighbour above, struck and gone), / a slide up into it, ~ held to the full,
# _ tied to the next note of the same pitch.
TOKEN = re.compile(r"^((?:[A-G][#b]?\d)(?:\+[A-G][#b]?\d)*|r):(\d+(?:\.\d+)?)([-.>!<^/~_]*)$")
SCALE = {0, 2, 4, 5, 7, 9, 11}
SCOOPS = {}  # part: {written beat: how far below the note a slide begins, in semitones}


def group_place(b, e):
    """(index of the group the eighth e of bar b lies in, eighths into that group, the group's length)"""
    start = 0
    for i, g in enumerate(GROUPS[b]):
        if e < start + g - 1e-9:
            return i, e - start, g
        start += g
    raise ValueError((b, e))


# The common swing of the band, in ms: in a group of three the first eighth is long, so the middle one comes late (and the third a
# little); in a pair the second.  Widest in the dance; the charge drives it nearly straight; the last refrain has it again.
LILT = {'list': (19, 6, 0), 'dance': (24, 7, 0), 'few': (16, 5, 8), 'charge': (8, 3, 5), 'all': (13, 4, 7), 'gate': (4, 1, 3), 'flood': (10, 4, 6),
        'names': (14, 5, 0), 'rope': (12, 4, 0), 'twenty': (18, 6, 0), 'here': (11, 4, 0)}


def lilt(b, e):
    _, inside, g = group_place(b, e)
    k = int(inside)
    middle, third, second = LILT[SECTION[b]]
    late = {3: (0, middle, third), 2: (0, second)}[g]
    here = late[k]
    if inside == k:
        return here
    nxt = late[k + 1] if k + 1 < g else 0
    return here + (nxt - here) * (inside - k)


def metric(b, e):
    """A little weight on the first eighth of each group, most on the bar's first."""
    i, inside, _ = group_place(b, e)
    return (4 if i == 0 else 2) if inside == 0 else -2


def grace_above(k, flat):
    pcs = (SCALE - {11}) | {10} if flat else SCALE
    k += 1
    while k % 12 not in pcs:
        k += 1
    return k


def bars_of(text):
    return [chunk.strip() for chunk in text.split('|')]


def line(part, first, text, vel, shape=None, octave=0, gap=30, flat=False, phrase=None, scoop=1.2, gate=None, timing=0):
    """Write a line of music from bar `first`; every bar must hold exactly its eighths."""
    b = first
    ident = part.track['id']
    notes = part.track['notes']
    tied = {}
    for n, chunk in enumerate(bars_of(text)):
        e, total = 0.0, LEN[b]
        add = shape[n] if shape else 0
        for token in chunk.split():
            m = TOKEN.match(token)
            if not m:
                raise ValueError(f'{ident} bar {b}: {token!r}')
            pitches, length, marks = m[1], float(m[2]), m[3]
            keys = [] if pitches == 'r' else [pitch_of(p) + 12 * octave for p in pitches.split('+')]
            if tied and set(keys) != set(tied):
                raise ValueError(f'{ident} bar {b}: {token!r} does not continue the tie')
            if tied:
                for k in keys:
                    tied[k]['duration'] = round(tied[k]['duration'] + length * 0.5, 6)
                if '_' not in marks:
                    tied = {}
            elif keys:
                v = vel + add + metric(b, e) + 8 * marks.count('>') + 15 * marks.count('!') - 10 * marks.count('<')
                ms = length * 0.5 * 60000 / bpm(b)
                if gate is not None:
                    g = gate
                elif '-' in marks:
                    g = 1.0
                elif '~' in marks or '_' in marks:
                    g = 0.985
                elif '.' in marks:
                    g = 0.5
                else:
                    g = max(0.6, 1 - gap / ms)
                extra = {'phrase': phrase} if phrase else {}
                late = lilt(b, e) + timing
                if '^' in marks:  # a cut: the neighbour above, struck just before the note
                    cut = 0.046 * bpm(b) / 60
                    beat = 1 + e * 0.5 - cut
                    where, on = (b, beat) if beat >= 1 else (b - 1, 1 + LEN[b - 1] * 0.5 + beat - 1)
                    for prior in reversed(notes[-3:]):  # the note before gives the cut its place
                        end = prior['on'] + prior['duration']
                        start = STARTS[where] + on - 1
                        if prior['on'] < start < end:
                            prior['duration'] = round(start - prior['on'], 6)
                    part.note(where, round(on, 6), grace_above(keys[-1], flat), round(cut, 6), max(1, min(127, v - 14)), gate=0.9,
                              timing_ms=round(late, 2), **extra)
                for k in keys:
                    part.note(b, 1 + e * 0.5, k, length * 0.5, max(1, min(127, round(v))), gate=round(g, 4), timing_ms=round(late, 2),
                              **extra)
                    if '_' in marks:
                        tied[k] = notes[-1]
                if '/' in marks:  # a slide up into the note
                    SCOOPS.setdefault(ident, {})[round(STARTS[b] + e * 0.5, 4)] = scoop
            e += length
        if abs(e - total) > 1e-9:
            raise ValueError(f'{ident} bar {b}: {e:g} eighths written, the bar holds {total}: {chunk!r}')
        b += 1
    if tied:
        raise ValueError(f'{ident}: a tie left open at the end of the line')
    return b


LONG = {6: 5, 7: 5, 8: 6, 9: 6}  # the eighth on which the long note of an answer falls, by the bar's length


def reply(parts, b, vel, hold=0, only=None):
    """An answer: short, long, on the bar's last group.  parts: [(part, short pitches, long pitches)]; `hold` eighths past the bar."""
    e = LONG[LEN[b]]
    for part, short, long in parts:
        for pitch in short.split('+'):
            part.note(b, 1 + (e - 1) * 0.5, pitch_of(pitch), 0.5, max(1, min(127, vel - 6)), gate=0.8, timing_ms=round(lilt(b, e - 1), 2))
        for pitch in long.split('+'):
            part.note(b, 1 + e * 0.5, pitch_of(pitch), (LEN[b] - e + hold) * 0.5, max(1, min(127, vel + 4)), gate=0.9, timing_ms=0)


def hits(part, first, text, table, add=0, shape=None):
    """Drums: one character an eighth, '.' for none, '[ab]' two sixteenths in one eighth; `table` maps a character to
    [(key, velocity, ms), ...], struck together."""
    b = first
    for n, chunk in enumerate(bars_of(text)):
        e, i = 0.0, 0
        more = add + (shape[n] if shape else 0)
        chunk = chunk.replace(' ', '')
        while i < len(chunk):
            if chunk[i] == '[':
                end = chunk.index(']', i)
                cell, step, i = chunk[i + 1:end], 1 / (end - i - 1), end + 1
            else:
                cell, step, i = chunk[i], 1.0, i + 1
            for c in cell:
                if c != '.':
                    for key, v, ms in table[c]:
                        part.note(b, 1 + e * 0.5, key, 0.25 * step if step < 1 else 0.5, max(1, min(127, round(v + more + metric(b, e) * 0.7))),
                                  timing_ms=round(lilt(b, e) + ms, 2))
                e += step
        if abs(e - LEN[b]) > 1e-6:
            raise ValueError(f'{part.track["id"]} bar {b}: {e:g} eighths, the bar holds {LEN[b]}: {chunk!r}')
        b += 1
    return b


def strum(part, first, text, shapes, vel, spread=6, shape=None):
    """Strummed chords, one character an eighth: D an accented downstroke, d a light one, u an upstroke of the top strings, m a
    short damped one, '.' lets the last ring, '-' damps it."""
    b = first
    for n, chunk in enumerate(bars_of(text)):
        chunk = chunk.replace(' ', '')
        if len(chunk) != LEN[b]:
            raise ValueError(f'{part.track["id"]} bar {b}: {len(chunk)} eighths, the bar holds {LEN[b]}: {chunk!r}')
        add = shape[n] if shape else 0
        for e, c in enumerate(chunk):
            if c in '.-':
                continue
            symbol = song.chord_at(b, 1 + e * 0.5)
            keys = [pitch_of(p) for p in shapes[symbol].split()]
            ring = 1
            while e + ring < len(chunk) and chunk[e + ring] == '.' and song.chord_at(b, 1 + (e + ring) * 0.5) == symbol:
                ring += 1
            if c == 'u':
                keys = keys[-3:][::-1]
            v = vel + add + metric(b, e) + {'D': 8, 'd': -3, 'u': -7, 'm': -2}[c]
            for i, k in enumerate(keys):
                part.note(b, 1 + e * 0.5, k, ring * 0.5, max(1, min(127, round(v - (1.5 * i if c != 'u' else 2 * i)))),
                          gate=0.35 if c == 'm' else 0.96, timing_ms=round(lilt(b, e) + i * (spread if c != 'u' else spread * 0.8), 2))
        b += 1
    return b


# ----------------------------------------------------------------------------------------------------- the tune and its lines
# The refrain in its four lengths.  Six: 3+2+1.  Seven: 3+2+2.  Eight: 3+3+2.  Nine: 3+3+3.
SIX = ('D4:1> A4:2/ A4:2^ G4:1- | A4:3 r:3 | D4:1> A4:2 C5:2 A4:1- | B4:3/ r:3 | '
       'D5:2> A4:1- C5:2 G4:1- | B4:2 F4:1- A4:2 E4:1- | G4:1> E4:2 C4:2 E4:1- | D4:3 r:3')
SIX_AGAIN = ('D4:1> A4:2/ A4:2^ G4:1- | A4:3 r:3 | D4:1> A4:2 C5:1- D5:1- C5:1- | B4:4/ r:2 | '
             'D5:2>^ A4:1- C5:2^ G4:1- | B4:2^ F4:1- A4:2 E4:1- | G4:1> E4:2^ C4:1 D4:1- E4:1- | D4:4 r:2')
SEVEN = ('D4:1> A4:2/ A4:2^ G4:2- | A4:3 r:4 | D4:1> A4:2 C5:2 A4:2- | B4:3/ r:4 | '
         'D5:2> A4:1- C5:1 G4:1- B4:1 F4:1- | A4:2 E4:1- F4:2 A4:2 | G4:1> E4:2 C4:2 E4:2- | D4:3 r:4')
SEVEN_LOW = ('D4:1> A4:2/ A4:2 G4:1- A4:1- | A4:3 r:4 | D4:1> A4:2 C5:2^ A4:2- | B4:4/ r:3 | '
             'D5:2>^ A4:1- C5:1 G4:1- B4:1 F4:1- | A4:2 E4:1- F4:1- G4:1- A4:2 | G4:1> E4:2 C4:2^ E4:2- | D4:3 r:4')
EIGHT = ('D4:1> A4:2/ A4:3^ G4:2- | A4:3 r:5 | D4:1> A4:2 C5:3 A4:2- | B4:3/ r:5 | '
         'D5:2> A4:1- C5:2 G4:1- B4:1 F4:1- | A4:2 E4:1- F4:2 G4:1- A4:2 | G4:1> E4:2 C4:3 E4:2- | D4:3 r:5')
# the second time the lever's B comes an eighth early
EIGHT_PUSH = ('D4:1> A4:2/ A4:3^ G4:1- A4:1>_ | A4:3 r:5 | D4:1> A4:2 C5:2^ A4:1- C5:1- B4:1>_ | B4:3 r:5 | '
              'D5:2>^ A4:1- C5:2^ G4:1- B4:1 F4:1- | A4:2 E4:1- F4:2 G4:1- A4:2 | G4:1> E4:2 C4:3^ E4:2- | D4:3 r:5')
NINE = ('D4:1> A4:2/ A4:3^ G4:3- | A4:3 r:6 | D4:1> A4:2 C5:3 A4:3- | B4:3/ r:6 | '
        'D5:2> A4:1- C5:2 G4:1- B4:2 F4:1- | A4:2 E4:1- F4:2 G4:1- A4:3 | G4:1> E4:2 C4:3 E4:3- | D4:3 r:6')
# the last time.  Lines one and two are the men's (MEN); the haul is twice as long and starts an octave higher; then the last name,
# called by everyone
MEN = 'D4:1> A4:2 A4:3 G4:2- A4:1- | A4:3 r:6 | D4:1> A4:2 C5:3 A4:2- C5:1- | B4:3 r:6'
LAST = ('D6:2! A5:1- C6:2> G5:1- B5:2> F5:1- | A5:2> E5:1- G5:2> D5:1- F5:3 | D5:2> A4:1- C5:2 G4:1- B4:2 F4:1- | '
        'A4:2> E4:1- F4:2 G4:1- A4:3 | G4:1> E4:2 C4:3^ E4:3- | D4:3 r:6 | D4:1! A4:2/! A4:3> G4:3-> | A4:3! r:6')
LAST_VEL = [8, 7, 6, 4, 2, 2, 5, 7]

JIG_LOW = ('D4:1> A3:1- D4:1 F4:2^ D4:1- | E4:2 C4:1- G3:3 | D4:1> B3:1- D4:1 G4:2^ D4:1- | E4:3 r:2 C4:1- | '
           'D4:2 F4:1- A4:2/ F4:1- | G4:2 E4:1- C4:2 E4:1- | F4:1> E4:1- D4:1 E4:2 C4:1- | D4:3 r:3')
JIG_LOW_OUT = ('D4:1> A3:1- D4:1 F4:2 D4:1- | E4:2^ C4:1- G3:3 | D4:1> B3:1- D4:1 G4:2 D4:1- | E4:3 r:2 C4:1- | '
               'D4:2 F4:1- A4:2 F4:1- | G4:2^ E4:1- C4:2 E4:1- | F4:1> E4:1- D4:1 G4:2^ D4:1- | E4:3 A3:3')
JIG_HIGH = ('A4:1> C5:2/ A4:2 G4:1- | E4:2 G4:1- C5:3 | B4:1> D5:2 B4:2 G4:1- | A4:3 r:3 | '
            'A4:1> D5:2 C5:2 A4:1- | C5:2 G4:1- E4:2 G4:1- | A4:2 F4:1- G4:2 E4:1- | F4:2 E4:1- D4:3')
JIG_HIGH_OUT = ('A4:1> C5:2/ A4:2^ G4:1- | E4:2 G4:1- C5:3 | B4:1> D5:2 B4:2^ G4:1- | A4:3 r:3 | '
                'A4:1> D5:2/ C5:2 A4:1- | C5:2 G4:1- E4:2 G4:1- | A4:2 F4:1- B4:2 G4:1- | C5:2 B4:1- A4:3')
UNDER_DANCE = ('F4:3 C4:2 D4:1- | C4:3 E4:3 | D4:3 G4:2 F4:1- | E4:2 C4:1- E4:1> D4:1- C4:1- | D4:3 F4:3 | E4:3 C4:3 | '
               'F4:2 D4:1- C4:3 | A3:3 F3:2 A3:1-')

SLOW = SIX.replace('^', '').replace('/', '').replace('>', '').replace('B4', 'Bb4')

parts = {}


def part(ident, role, instrument, level, pan=0.0, performance=None, **mix):
    parts[ident] = song.part(ident, role, instrument, mix={'level_dbfs': level, 'pan': pan, **mix}, performance=performance or {})
    return parts[ident]


SOLO = {'mode': 'crossfade', 'crossfade_ms': 60, 'gap_ms': 1, 'max_interval': 12}
SECTION_LEGATO = {'mode': 'crossfade', 'crossfade_ms': 100, 'gap_ms': 1, 'max_interval': 12}

fiddle = part('fiddle', 'melody', 'vsco 0:40', -16.3, 0.04, {'legato': SOLO, 'offset_ms': -37}, highpass=98, reverb_db=-17, width=0.45, eq=[{'type': 'peak', 'hz': 3200, 'db': -1.5, 'q': 0.8}, {'type': 'high_shelf', 'hz': 4200, 'db': 1.5, 'q': 0.7}, {'type': 'high_shelf', 'hz': 7500, 'db': 2.5, 'q': 0.7}])
viola = part('viola', 'countermelody', 'iowa_strings 0:41', -19.0, -0.26, {'legato': SOLO, 'offset_ms': -52}, highpass=65, reverb_db=-18, eq=[{'type': 'high_shelf', 'hz': 3500, 'db': 2.5, 'q': 0.7}])
cello = part('cello', 'countermelody', 'cello_bigcat 0:42', -19.0, -0.12, {'legato': SOLO, 'offset_ms': -26}, highpass=62, reverb_db=-19, eq=[{'type': 'high_shelf', 'hz': 3500, 'db': 2, 'q': 0.7}])
boy = part('boy', 'countermelody', 'vcsl_winds 3:74', -21.0, 0.5, {'offset_ms': -20}, highpass=300, reverb_db=-14)
bass = part('bass', 'bass', 'bass_sneaky 0:32', -20.5, 0.0, {'offset_ms': -31}, highpass=34, reverb_db=-30)

# ---- the lines that carry the piece (the skeleton is these, the bass and the chords)
# list
line(fiddle, at('list', 2), SIX, 98, [0, 2, 2, 4, 6, 4, 2, -2])
line(fiddle, at('list', 10), SIX_AGAIN, 104, [0, 2, 2, 5, 8, 6, 4, 0])
# dance
line(viola, at('dance', 1), JIG_LOW, 100, [0, 0, 2, 0, 4, 4, 2, 0], timing=-14)
line(viola, at('dance', 9), UNDER_DANCE, 94)
line(viola, at('dance', 17), JIG_LOW_OUT, 100, [0, 0, 2, 0, 4, 4, 5, 3], timing=-14)
line(fiddle, at('dance', 9), JIG_HIGH, 100, [0, 2, 3, 0, 5, 4, 2, 0], timing=-14)
line(fiddle, at('dance', 17), JIG_HIGH_OUT, 104, [0, 2, 4, 0, 6, 5, 6, 4], timing=-14)
# few: fiddle and low fiddle in octaves; then the low fiddle alone below the fiddle's own line, which speaks when it breathes
line(fiddle, at('few', 1), SEVEN, 106, [0, 2, 2, 4, 6, 4, 2, 0])
line(cello, at('few', 1), SEVEN, 98, [0, 2, 2, 4, 6, 4, 2, 0], octave=-1)
line(cello, at('few', 9), SEVEN_LOW, 112, [0, 2, 2, 4, 6, 4, 2, 0], octave=-1)
line(fiddle, at('few', 9), 'F4:3 E4:2 D4:2 | r:3 A4:1> C5:1- D5:2 | C5:3 A4:2 F4:2 | r:3 B4:1> D5:1- G5:2 | F5:3 E5:2 D5:2 | '
                           'C5:3 A4:2 C5:2 | E5:2 D5:1- C5:2 G4:2 | A4:3 r:4', 90, [0, 6, 0, 8, 4, 2, 3, 0])
# charge
REEL = ('A4:1 D5:1> D5:1 C5:1- D5:1> C5:1- A4:1 | B4:2> G4:2 A4:3 | A4:1 D5:0.5> D5:0.5< D5:1 E5:1- F5:1> E5:1- D5:1 | E5:2> C5:2 D5:2 r:1 | '
        'D5:1> C5:1- A4:1 C5:1 B4:1> G4:1- A4:1 | F4:0.5> F4:0.5< F4:1 G4:2 A4:3 | D5:1> C5:1- A4:1 C5:1 D5:1> E5:1- F5:1 | E5:2> D5:2 r:3 | '
        'C5:1 F5:1> F5:1 E5:1- F5:1> E5:1- C5:1 | D5:2> B4:2 C5:3 | C5:1 F5:0.5> F5:0.5< F5:1 G5:1- A5:1> G5:1- F5:1 | G5:0.5> G5:0.5< G5:1 E5:2 F5:2 r:1 | '
        'D4:1 G4:1> G4:1 F4:1- G4:3 | r:7 | D4:1 G4:0.5> G4:0.5< G4:1 A4:1- B4:3 | r:7')
LADDER = ('D4:1 A4:1> A4:1 G4:1- A4:3/ | r:7 | E4:1 B4:1> B4:1 A4:1- B4:3/ | r:7 | F4:1 C5:0.5> C5:0.5< C5:1 B4:1- C5:3 | G4:1 D5:0.5> D5:0.5< D5:1 C5:1- D5:3 | '
          'A4:1 E5:1> A4:1 E5:1- Bb4:1> F5:2 | C5:1 G5:1> C5:1 G5:1- E5:1> A5:2 | r:7 | r:7 | '
          'A4:1> C5:1 B4:1> D5:1 C5:1> E5:1 D5:1 | F5:1> E5:1 D5:1> C5:1 B4:1> A4:1 G4:1')
REEL_VEL = [0, 0, 3, 3, 1, 1, 4, 5, 2, 2, 5, 6, -2, 0, 0, 0]
LADDER_VEL = [0, 0, 3, 0, 5, 7, 9, 12, 0, 0, 2, 6]
line(fiddle, at('charge', 1), REEL, 106, REEL_VEL)
line(fiddle, at('charge', 17), LADDER, 106, LADDER_VEL)
line(cello, at('charge', 18), 'D4:1 A4:1> A4:1 G4:1- A4:3', 108, octave=-1)
line(cello, at('charge', 20), 'E4:1 B4:1> B4:1 A4:1- B4:3', 110, octave=-1)
CLIMB = 'A4:1> C5:1 B4:1> D5:1 C5:1> E5:1 D5:1 | F5:1> E5:1 D5:1> C5:1 B4:1> A4:1 G4:1'
line(cello, at('charge', 27), CLIMB, 110, [2, 7], octave=-1)
line(boy, at('charge', 14), 'r:1 D5:1 G5:1> F5:1- G5:3', 104)
line(boy, at('charge', 16), 'r:1 D5:1 G5:1> A5:1- B5:3', 106)
line(boy, at('charge', 25), 'r:4 A5:1> D6:2 | r:4 A5:1> D6:2', 108)
# all
line(fiddle, at('all', 1), EIGHT, 112, [0, 2, 2, 4, 6, 4, 2, 0])
line(cello, at('all', 1), EIGHT, 108, [0, 2, 2, 4, 6, 4, 2, 0], octave=-1)
line(fiddle, at('all', 9), EIGHT_PUSH, 114, [0, 2, 2, 4, 6, 4, 3, 2])
line(viola, at('all', 9), 'A3:1> E4:2 E4:3 D4:1- E4:1>_ | E4:3 r:5 | A3:1> F4:2 F4:3 E4:1- G4:1>_ | G4:3 r:5 | F4:3 E4:3 D4:2 | D4:3 B3:3 C4:2 | '
                          'C4:3 A3:3 G3:2 | A3:3 r:5', 104, [0, 2, 2, 4, 4, 2, 2, 0])
line(boy, at('all', 9), 'A5:3 G5:3 E5:2 | E5:3 F5:1 G5:1- A5:1 G5:1- F5:1 | A5:3 G5:3 F5:2 | G5:3 A5:1 G5:1- E5:1 D5:1- E5:1 | '
                        'F5:3 E5:3 D5:2 | B4:3 D5:3 E5:2 | E5:3 G5:3 A5:2 | D6:3 r:5', 98)
# gate: the lever moves by semitones
line(fiddle, at('gate', 1), 'A4:3>/ A4:2 r:3 | Bb4:3>/ Bb4:3 r:2 | A4:3> A4:2 r:3 | A4:3>/ A4:2 r:3 | Bb4:3>/ Bb4:3 r:2 | B4:3>/ B4:3 r:2 | '
                            'Bb4:3> A4:2 r:3 | A4:3>/ A4:2 r:3 | Bb4:3>/ Bb4:3 r:2 | B4:3>/ B4:3 r:2 | C5:3>/ C5:3 C5:2 | C#5:3!/ C#5:2 r:3',
     100, [0, 4, 0, 2, 5, 8, 2, 4, 7, 10, 13, 16], timing=-16)
# flood: the call on D, C and G, its long note always the chord's third, then the answer, which only sinks
line(fiddle, at('flood', 1), 'D5:1> A5:2 A5:3 G5:2- | F#5:5/ r:3 | C5:1> G5:2 G5:3 F5:2- | E5:5/ r:3 | G4:1> D5:2 D5:3 C5:2- | B4:5/ r:3 | '
                             'G4:1> D5:2 D5:3 C5:2- | Bb4:5 r:3 | A4:3 G4:3 F4:2- | E4:5 r:3', 118, [2, 4, 0, 0, -6, -8, -14, -18, -26, -34])
# names
caller = part('caller', 'melody', 'vsco 0:40', -23.0, 0.04, {'legato': SOLO, 'offset_ms': -36}, highpass=98, reverb_db=-13, width=0.45, space='hall', eq=[{'type': 'high_shelf', 'hz': 4200, 'db': 2, 'q': 0.7}])
line(caller, at('names', 1), SLOW, 72, [0, 0, 2, 4, 6, 4, 0, -4], flat=True)
line(cello, at('names', 9), SLOW, 84, [0, 0, 2, 4, 6, 4, 0, -4], octave=-1, flat=True)
line(caller, at('names', 9), 'r:6 | r:6 | r:6 | r:3 D5:3- | F5:3 E5:3 | D5:3 E5:3 | C5:6 | D5:4 r:2', 56)
line(caller, at('names', 17), 'D4:1 A4:5 | r:6 | D4:1 A4:5 | r:6', 74, [0, 0, -8, 0])
# rope
line(cello, at('rope', 3), 'D3:1> A3:2 A3:3 G3:3- | A3:3 r:6 | D3:1> A3:2 C4:3 A3:3- | B3:3 r:6 | D4:1> A4:2 A4:3 G4:3- | A4:3> E4:2 r:4', 92,
     [0, 2, 6, 8, 12, 14])
line(fiddle, at('rope', 4), 'r:6 A4:1> E5:2 | E5:3 D5:3- E5:3 | r:6 A4:1> E5:2 | G5:3 E5:3- D5:3 | E5:3> A5:2> r:4', 94, [0, 3, 6, 10, 14])
# twenty
line(fiddle, at('twenty', 1), NINE, 112, [0, 2, 2, 4, 6, 4, 2, 2])
line(fiddle, at('twenty', 13), LAST, 114, LAST_VEL)
line(cello, at('twenty', 1), NINE, 108, [0, 2, 2, 4, 6, 4, 2, 2], octave=-1)
line(viola, at('twenty', 13), 'D5:2> A4:1- C5:2 G4:1- B4:2 F4:1- | A4:2> E4:1- G4:2 D4:1- F4:3 | D4:2> A3:1- C4:2 G3:1- B3:2 F3:1- | '
                             'E4:3 C4:3 E4:3 | D4:3 F4:3 A4:3- | A4:3 r:6 | D4:1> A4:2 A4:3 G4:3- | A4:3> r:6', 106, [6, 6, 4, 2, 2, 2, 5, 7])
# here
line(caller, at('here', 1), 'r:3 A4:1 D4:5_ | D4:9 | r:9', 72)

# the bass, plainly: a root for every chord, a fifth or a step where the chord stays
BASS = {
    ('dance', 1): 'D2:3 A2:3 | C2:3 E2:3 | B1:3 D2:2 B1:1 | A1:3 E2:3 | D2:3 F2:3 | C2:3 G2:3 | F2:3 E2:3 | D2:3 A1:2 C2:1',
    ('dance', 9): 'F2:3 A2:3 | E2:3 G2:3 | G2:3 B1:2 D2:1 | A1:3 E2:2 A1:1 | D2:3 A2:3 | E2:3 G2:3 | F2:3 E2:3 | D2:3 A1:2 C2:1',
    ('dance', 17): 'D2:2 D2:1 A2:3 | C2:3 E2:2 C2:1 | B1:3 D2:2 B1:1 | A1:3 E2:3 | D2:2 D2:1 F2:3 | C2:3 G2:3 | F2:3 G2:3 | A2:3 G2:2 E2:1',
    ('few', 1): 'D2:3 A2:2 D2:2 | D2:3 D2:2 E2:2 | F2:3 C2:2 F2:2 | G2:3 D2:2 C2:2 | D2:3 E2:2 F2:2 | A2:3 F2:2 D2:2 | C2:3 C2:2 G2:2 | D2:3 A1:2 C2:2',
    ('few', 9): 'D2:3 A2:2 D2:2 | C2:3 A1:2 C2:2 | A1:3 F2:2 A1:2 | B1:3 G2:2 B1:2 | D2:3 E2:2 F2:2 | A2:3 F2:2 D2:2 | C2:3 C2:2 G2:2 | D2:3 A2:2 C2:2',
    ('charge', 1): 'D2:2 D2:2 D2:3 | D2:2 D2:2 D2:2 C2:1 | D2:2 D2:2 D2:3 | D2:2 D2:2 D2:2 C2:1 | D2:2 D2:2 D2:3 | D2:2 D2:2 D2:2 C2:1 | '
                   'D2:2 D2:2 D2:3 | C2:2 D2:2 D2:2 E2:1',
    ('charge', 9): 'F2:2 F2:2 F2:3 | F2:2 F2:2 F2:2 E2:1 | F2:2 F2:2 F2:3 | F2:2 F2:2 F2:2 E2:1 | G2:2 G2:2 G2:3 | G2:2 G2:2 G2:2 D2:1 | '
                   'G2:2 G2:2 G2:3 | G2:2 G2:2 F2:2 E2:1',
    ('charge', 17): 'D2:2 A2:2 D2:3 | D2:2 A2:2 D2:2 C2:1 | B1:2 G2:2 B1:3 | B1:2 G2:2 B1:3 | A1:2 F2:2 A1:3 | G2:2 D2:2 G2:3 | '
                    'F2:2 C2:2 Bb1:3 | C2:2 G2:2 A1:3 | A1:2 A1:2 A1:3 | A1:2 A1:2 A1:3 | A1:2 B1:2 C2:3 | E2:2 F2:2 G2:2 C2:1',
    ('all', 1): 'D2:3 A1:3 D2:2 | C2:3 A1:3 C2:2 | A1:3 F2:3 A1:2 | B1:3 G2:3 B1:2 | D2:3 E2:3 F2:2 | G2:3 D2:3 A2:2 | C3:3 C2:3 G2:2 | D2:3 A1:3 D2:2',
    ('all', 9): 'D2:3 A1:3 D2:1 C2:1_ | C2:3 G2:3 C2:2 | A1:3 F2:3 A1:1 E2:1_ | E2:3 B1:3 E2:2 | D2:3 E2:3 F2:2 | G2:3 D2:3 A2:2 | F2:3 C2:3 F2:2 | '
                'D2:3 A1:3 D2:2',
    ('gate', 1): ' | '.join(['A1:3 A1:3 A1:2'] * 12),
    ('flood', 1): 'D2:3 A2:3 D2:2 | D2:3 A2:3 D3:2 | C2:3 G2:3 C2:2 | C2:3 G2:3 E2:2 | B1:3 G2:3 B1:2 | B1:3 G2:3 D2:2 | Bb1:3 G2:3 Bb1:2 | '
                  'Bb1:3 F2:3 Bb1:2 | A1:8 | A1:8',
    ('names', 9): 'D2:6 | C#2:6 | C2:6 | Bb1:6 | A1:3 A1:3 | G2:3 G2:3 | C2:6 | Bb1:6',
    ('rope', 3): 'D2:9 | D2:9 | D2:3 D2:3 D2:3 | D2:3 D2:3 D2:3 | D2:3 D2:3 D2:3 | A1:3 A1:2 r:4',
    ('twenty', 1): 'D2:3 A1:3 D2:3 | D2:3 A1:3 D2:2 D2:1 | D2:3 A1:3 D2:3 | D2:3 G2:3 D2:3 | D2:3 D2:3 D2:3 | D2:3 A1:3 D2:3 | D2:3 G2:3 C2:3 | '
                   'D2:3 A1:2 r:4',
    ('twenty', 9): 'D2:6 D2:3 | C2:6 C2:3 | A1:6 A1:3 | B1:3 B1:3 C2:3 | D2:3 A1:3 D2:3 | F2:3 C2:3 F2:3 | G2:3 D2:3 G2:3 | '
                   'C3:3 G2:3 A2:3 | Bb2:3 F2:3 Bb1:3 | D2:3 A1:2 r:4 | D2:3 D2:3 D2:3 | A1:3 r:6',
}
for (section, n), text in BASS.items():
    line(bass, at(section, n), text, 102, timing={'rope': -16, 'twenty': -8, 'gate': -6}.get(section, 0))

if SKELETON:
    chords = song.part('chords', 'harmony', 'vcsl_world 0:46')
    keep = [c for c in song.changes() if c[0] >= at('dance')]
    for (b, beat, symbol, beats), voicing in zip(keep, voice_lead([c[2] for c in keep], voices=3, low=53, high=72)):
        left, where, on = beats, b, beat
        while left > 1e-9:  # struck again at every bar line
            room = min(left, LEN[where] * 0.5 - (on - 1))
            chords.chord(where, on, voicing, room, 70)
            left -= room
            where, on = where + 1, 1
    for ident, slides in SCOOPS.items():
        parts[ident].track['performance']['bend'] = [q for on, down in sorted(slides.items()) for q in ([on, 0], [on, -down], [on + 0.2, 0])]
    print(song.save(HERE / 'skeleton.json'))
    sys.exit()

# ===================================================================================================== the arrangement
# ---- players beside the lead
quick = part('quick', 'accent', 'vsco 1:40', -22.0, 0.09, {'offset_ms': -29}, highpass=110, reverb_db=-19, width=0.5, eq=[{'type': 'high_shelf', 'hz': 4500, 'db': 3, 'q': 0.7}, {'type': 'high_shelf', 'hz': 7500, 'db': 3, 'q': 0.7}])
stops = part('stops', 'harmony', 'vsco 0:40', -25.0, 0.02, {'offset_ms': -40}, highpass=98, reverb_db=-18, width=0.45)
second = part('second', 'countermelody', 'iowa_strings 0:40', -23.5, 0.36, {'legato': SOLO, 'offset_ms': -78}, highpass=98, reverb_db=-17, eq=[{'type': 'high_shelf', 'hz': 4500, 'db': 3, 'q': 0.7}, {'type': 'high_shelf', 'hz': 7500, 'db': 2.5, 'q': 0.7}])
violins = part('violins', 'harmony', 'vsco_strings 0:40', -22.5, 0.18, {'legato': SECTION_LEGATO, 'offset_ms': -78}, highpass=98, reverb_db=-15, eq=[{'type': 'high_shelf', 'hz': 4500, 'db': 3.5, 'q': 0.7}, {'type': 'high_shelf', 'hz': 7500, 'db': 3, 'q': 0.7}])
violas = part('violas', 'harmony', 'vsco_strings 0:41', -24.0, -0.32, {'offset_ms': -60}, highpass=65, reverb_db=-16)
cellos = part('cellos', 'harmony', 'vsco_strings 0:42', -23.0, 0.28, {'offset_ms': -38}, highpass=41, reverb_db=-17)
chop = part('chop', 'rhythm', 'vsco_strings 1:41', -27.0, -0.46, {'offset_ms': -33, 'round_robin': True}, highpass=87, reverb_db=-22)
riff = part('riff', 'rhythm', 'cello_bigcat 1:42', -22.0, 0.14, {'offset_ms': -28}, highpass=33, reverb_db=-24, bus='bass', eq=[{'type': 'high_shelf', 'hz': 3000, 'db': 2, 'q': 0.7}])
deep = part('deep', 'bass', 'vsco_extra 2:43', -25.0, 0.1, {'offset_ms': -48}, highpass=36, reverb_db=-26)
drone = part('drone', 'texture', 'vsco_extra 1:43', -28.0, 0.0, {'offset_ms': -60}, highpass=34, reverb_db=-22, bus='bass')
tuba = part('tuba', 'bass', 'tuba_war 1:58', -25.0, -0.1, {'offset_ms': -28}, highpass=34, reverb_db=-22)
bones = part('bones', 'accent', 'vsco_extra 1:57', -23.0, -0.3, {'offset_ms': -36}, highpass=55, reverb_db=-17)
men = part('men', 'harmony', 'vsco_extra 0:57', -21.0, -0.2, {'legato': SECTION_LEGATO, 'offset_ms': -66}, highpass=65, reverb_db=-17)
voices = part('voices', 'texture', 'vocal_ah 0:52', -28.0, -0.14, {'offset_ms': -30}, highpass=33, reverb_db=-14)
guitar = part('guitar', 'rhythm', 'guitar_shiny 0:25', -24.5, 0.52, {'defaults': {'strum': False}}, highpass=73, reverb_db=-24, eq=[{'type': 'high_shelf', 'hz': 4500, 'db': 3, 'q': 0.7}, {'type': 'high_shelf', 'hz': 7500, 'db': 3, 'q': 0.7}])
stick = part('stick', 'rhythm', 'vcsl_world 0:25', -26.0, -0.6, {'defaults': {'strum': False}, 'offset_ms': -12, 'round_robin': True}, highpass=98, reverb_db=-23, eq=[{'type': 'high_shelf', 'hz': 5000, 'db': 2, 'q': 0.7}, {'type': 'high_shelf', 'hz': 7500, 'db': 3, 'q': 0.7}])
harp = part('harp', 'harmony', 'vcsl_world 0:46', -25.0, -0.5, {}, highpass=70, reverb_db=-14)
pipes = part('pipes', 'texture', 'default 0:109', -29.0, 0.3, {}, highpass=73, lowpass=3600, reverb_db=-18)
WORLD, ORCH = 'vcsl_world 128:25', 'vcsl 128:48'
knock = part('knock', 'drums', WORLD, -24.0, 0.2, {}, highpass=70, reverb_db=-15)
big = part('big', 'drums', WORLD, -22.0, -0.06, {}, highpass=40, reverb_db=-20)
small = part('small', 'drums', WORLD, -28.0, 0.42, {'offset_ms': -6}, highpass=90, reverb_db=-20, eq=[{'type': 'high_shelf', 'hz': 4000, 'db': 3, 'q': 0.7}, {'type': 'high_shelf', 'hz': 7500, 'db': 3, 'q': 0.7}])
cajon = part('cajon', 'drums', WORLD, -25.0, -0.34, {}, highpass=60, reverb_db=-24, eq=[{'type': 'high_shelf', 'hz': 5000, 'db': 3, 'q': 0.7}, {'type': 'high_shelf', 'hz': 7500, 'db': 3, 'q': 0.7}])
feet = part('feet', 'drums', WORLD, -23.0, 0.0, {}, highpass=38, lowpass=2600, reverb_db=-17)
claps = part('claps', 'drums', WORLD, -27.0, -0.12, {}, highpass=300, lowpass=8500, reverb_db=-14)
low = part('low', 'drums', ORCH, -21.0, 0.0, {'bend': [[0, -5]], 'bend_range': 12}, highpass=28, reverb_db=-20, eq=[{'type': 'low_shelf', 'hz': 70, 'db': 2.5, 'q': 0.7}])
swell = part('swell', 'drums', ORCH, -31.0, 0.1, {}, highpass=250, lowpass=9000, reverb_db=-16)

KNOCK = {'x': [(77, 100, 0)], 'X': [(76, 100, 0)], 'o': [(77, 84, 0)]}
BIG = {'X': [(35, 114, 0)], 'x': [(35, 92, 0)], 'o': [(36, 84, 0)]}
SMALL = {'X': [(37, 116, 0)], 'x': [(37, 98, 0)], 'o': [(38, 86, 0)]}
CAJON = {'B': [(43, 104, 0)], 's': [(41, 98, 0)], 't': [(42, 74, 0)]}
FEET = {'X': [(43, 108, 0), (36, 108, -9), (35, 84, 8)], 'x': [(43, 84, 0), (36, 90, -7)]}
CLAP = {'X': [(39, 112, 0)], 'x': [(39, 88, 0)]}
LOW = {'X': [(36, 112, 0)], 'x': [(36, 88, 0)]}

GUITAR = {  # inside D3-D4, under the tune and over the bass
    'D5': 'D3 A3 D4', 'Dm': 'D3 F3 A3 D4', 'Dm7': 'D3 F3 A3 C4', 'Dm7/C': 'D3 F3 A3 C4', 'Dm/F': 'D3 F3 A3 D4', 'Dm/A': 'D3 F3 A3 D4',
    'C': 'E3 G3 C4', 'C/E': 'E3 G3 C4', 'C/D': 'E3 G3 C4', 'C/G': 'E3 G3 C4', 'C6': 'E3 A3 C4', 'C/F': 'E3 G3 C4',
    'G': 'D3 G3 B3 D4', 'G/B': 'D3 G3 B3 D4', 'G6/B': 'D3 G3 B3 E4', 'G/D': 'D3 G3 B3 D4', 'Gadd9/D': 'D3 G3 B3 D4', 'G/F': 'D3 G3 B3 D4',
    'G7': 'D3 G3 B3 F4', 'G9': 'D3 F3 B3', 'G/A': 'D3 G3 B3', 'Am': 'E3 A3 C4', 'Am7/G': 'E3 A3 C4', 'Am7/D': 'D3 A3 C4', 'Am7/C': 'E3 A3 C4',
    'A5': 'E3 A3 E4', 'F': 'F3 A3 C4', 'F/A': 'F3 A3 C4', 'Fmaj7': 'F3 A3 C4 E4', 'Fmaj9': 'G3 A3 C4', 'Bb': 'D3 F3 Bb3 D4', 'Em7': 'E3 G3 B3 D4',
    'D': 'D3 F#3 A3 D4', 'Bb/A': 'D3 F3 Bb3', 'Gm/A': 'D3 G3 Bb3', 'A7': 'E3 G3 C#4',
}
OPEN = {'D': 'A3 D4 A4', 'C': 'G3 C4 G4', 'G': 'G3 D4 G4', 'A': 'A3 E4 A4', 'F': 'A3 C4 A4', 'B': 'Bb3 D4 Bb4', 'E': 'G3 D4 G4'}  # tuned G C G
STICK = {symbol: OPEN[symbol[0]] for symbol in GUITAR}
CHOP = {symbol: {'D': 'A3 D4', 'C': 'G3 E4', 'G': 'G3 D4', 'A': 'A3 E4', 'F': 'A3 C4', 'B': 'Bb3 D4', 'E': 'G3 E4'}[symbol[0]] for symbol in GUITAR}
CHOP.update({'Bb/A': 'A3 F4', 'G/A': 'A3 G4', 'Gm/A': 'A3 G4', 'F/A': 'A3 F4', 'A7': 'A3 G4'})  # over the gate's pedal the A stays
SHOUT = {  # the men's answer, a falling fifth onto the root of the chord
    'D': [(bones, 'A3', 'D3'), (tuba, 'A2', 'D2'), (voices, 'A2+A3', 'D2+D3')],
    'G': [(bones, 'D4', 'G3'), (tuba, 'D3', 'G2'), (voices, 'D3', 'G2+G3')],
    'C': [(bones, 'G3', 'C3'), (tuba, 'G2', 'C2'), (voices, 'G2+G3', 'C2+C3')],
    'E': [(bones, 'B3', 'E3'), (tuba, 'B2', 'E2'), (voices, 'B2+B3', 'E2+E3')],
}


def shout(b, root, vel=112, hold=0):
    reply(SHOUT[root], b, vel, hold)


# ---- list: the clerk, the caller, and the first three to answer
hits(knock, at('list', 1), '.xX.xX', KNOCK)
for n in (3, 5, 9):
    hits(knock, at('list', n), '....xX', KNOCK)
hits(knock, at('list', 11), '....xX', KNOCK, -8)
hits(knock, at('list', 13), '....xX', KNOCK, -8)
hits(knock, at('list', 17), '....xX', KNOCK, -4)
line(stops, at('list', 9), 'A3:3 r:3', 92)
# the open string sounds only while the tune is on the string beside it, as one player's bow and fingers allow
line(stops, at('list', 10), 'r:1 D4:4 r:1 | D4:3 r:3 | r:1 D4:5 | G3+D4:4 r:2 | D4:5 r:1 | D4:2 r:1 D4:2 r:1 | G3:3 r:3 | A3:4 r:2', 88, [0, 0, 0, 6, 4, 2, 0, 4])
line(viola, at('list', 11), 'r:4 A3:1> D3:1_ | D3:6_ | D3:4 D3:2_ | D3:6_ | D3:4 r:1 D3:1 | C3:6 | D3:3 r:3', 92, [0, -6, -4, -6, -4, -6, -8])
strum(stick, at('list', 13), '....dD | D..d.. | D..d.u | D..d.u | D..du.', STICK, 88, 9)
reply([(boy, 'A5', 'D5')], at('list', 17), 100, hold=2)
hits(feet, at('list', 10), 'x..x.. | x..x.. | x..x.. | x..x.. | x..x.. | x..x.. | x..x.. | x..x.x', FEET, -6)
line(drone, at('list', 14), 'D2:6_ | D2:6 | C2:6 | D2:6', 90, [0, 0, 2, 6])
hits(big, at('list', 16), '...x.o | x..xxX', BIG, -6)

# ---- dance
pick = part('pick', 'countermelody', 'iowa_guitar 0:24', -25.0, 0.32, {}, highpass=98, reverb_db=-20, eq=[{'type': 'high_shelf', 'hz': 3500, 'db': 3, 'q': 0.7}, {'type': 'high_shelf', 'hz': 7500, 'db': 2, 'q': 0.7}])
line(pick, at('dance', 1), JIG_LOW.replace('^', '').replace('/', ''), 96, [0, 0, 2, 0, 4, 4, 2, 0], gate=0.95)
line(pick, at('dance', 17), JIG_LOW_OUT.replace('^', '').replace('/', ''), 98, [0, 0, 2, 0, 4, 4, 5, 3], gate=0.95)
strum(guitar, at('dance', 1), 'D.ud.u | D.uD.u | D.ud.u | D..d.u | D.ud.u | D.uD.u | D..D.. | D.udud | D.uD.u | D.uDud | D.uD.u | D..D.u | '
                              'D.uD.u | D.uDud | D.uD.u | D..Dud | D.uDud | D.uD.u | D.uDud | D..D.u | D.uDud | D.uD.u | D.D.D. | D.uDuD', GUITAR, 92, 7,
      [-6, -6, -5, -5, -4, -4, -4, -2] + [0] * 8 + [3] * 8)
strum(stick, at('dance', 1), '..d..d | ..d..d | ..d..d | ..d.du | ..d..d | ..d..d | .du.du | ..d.du | .du.du | .du..d | .du.du | .dudu. | '
                             '.du.du | .du..d | .du.du | .dudud | .du.du | .duddu | .du.du | .dudud | .du.du | .duddu | .d.d.d | .dudud', STICK, 90, 8)
hits(big, at('dance', 1), 'X..x.. | X.ox.. | X..x.o | X....o | X.ox.. | X.ox.o | X..X.. | X.oxoo | X.ox.o | X.oX.. | Xo.x.o | X...oX | '
                          'Xo.X.o | X.ox.o | X.x.x. | X.oXoo | X.oX.o | X.oXo. | Xo.X.o | X..ooX | X.oX.o | X.oxoo | X.X.X. | XooXxX', BIG)
hits(small, at('dance', 5), '.xo.xo | .xo.xx | .xoxxo | o..xxo | .xo.xo | .xoxx. | x.o.xo | .xo.xX | .xo.xo | .xoxxo | .x.x.x | .xo[xx]xo | '
                            '.xoxxo | .xo.xx | x.oxxo | .xo.xX | .xoxxo | .xo[xx]xo | .X.X.X | xxoXxX', SMALL)
hits(cajon, at('dance', 9), 'B..s.. | B..s.t | Bt.s.. | B..s.s | Bt.s.t | B.ts.. | B.s.s. | B.tstt | B.ts.t | B..st. | Bt.s.t | B..s.s | '
                            'B.ts.t | B.tstt | B.B.B. | B.tBtB', CAJON)
hits(feet, at('dance', 17), 'X..x.. | X..x.. | X..x.. | X..x.x | X..x.. | X..x.. | X.X.X. | X..X.X', FEET, -4)
reply([(boy, 'A5', 'D5')], at('dance', 12), 100, hold=2)
reply([(boy, 'A5', 'D5')], at('dance', 20), 104, hold=2)
line(cello, at('dance', 17), 'A3:6 | G3:6 | G3:6 | E3:6 | F3:6 | G3:6 | A3:3 B3:3 | C4:6', 84, [0, 0, 2, 2, 4, 4, 8, 10])

# ---- few
line(second, at('few', 1), SEVEN.replace('^', ''), 104, [0, 2, 2, 4, 6, 4, 2, 0])
line(stops, at('few', 1), 'r:1 D4:4 r:2 | D4:3 r:4 | r:7 | G3+D4:3 r:4 | D4:3 r:4 | r:7 | G3:3 r:4 | A3:3 r:4', 96)
strum(guitar, at('few', 1), 'D.uD.d. | D.uD.D. | D.uD.du | D.ud... | D.uD.d. | D.uDud. | D.uD.du | D.uD...', GUITAR, 98, 6)
strum(stick, at('few', 1), '.du.d.u | .du.... | .du.d.u | .du.... | .du.d.u | .du.d.u | .du.dud | .du....', STICK, 96, 7)
hits(big, at('few', 1), 'X..x.x. | X.ox.X. | X..x.x. | X.oxoX. | X.ox.x. | X..x.x. | X.ox.x. | X.ox... | r'.replace(' | r', ''), BIG)
hits(small, at('few', 1), '.xo.x.x | .xoxo.x | .xo.x.x | .xoxxo. | .xo.x.x | .xoxo.x | .xo.xxo | .xox... | '
                          'x.o.o.o | xoo.oxo | x.oxo.o | xoo.oxo | x.oxo.x | xooxoxo | x.oxoxx | xoxxXxX', SMALL, 0, [0] * 8 + [-6, -4, -6, -4, 0, 2, 4, 8])
hits(cajon, at('few', 1), 'B.ts.s. | B.ts.B. | B.ts.s. | B.tstB. | B.ts.s. | B..s.st | B.ts.s. | B.ts...', CAJON)
hits(feet, at('few', 1), 'X..x.x. | X..xxX. | X..x.x. | X..xxX. | X..x.x. | X..x.x. | X..x.x. | X..x...', FEET, -2)
hits(claps, at('few', 4), '....xX.', CLAP)
shout(at('few', 2), 'D', 108)
reply([(stick, 'D4+G4', 'G3+D4+G4'), (guitar, 'G3+D4', 'G2+D3+G3')], at('few', 4), 108)
reply([(boy, 'A5', 'D5')], at('few', 8), 104, hold=2)
strum(guitar, at('few', 13), 'D..d.d. | D..d.d. | D.uD.D. | D.uDuDu', GUITAR, 92, 7, [-8, -4, 0, 6])
strum(stick, at('few', 14), '.d..d.d | .du.dud | .dudud.', STICK, 92, 7, [-4, 0, 6])
hits(big, at('few', 13), 'x..o.o. | x.oo.x. | X.ox.x. | X.oXoXX', BIG)
hits(cajon, at('few', 15), 'B.ts.s. | B.tstst', CAJON)
hits(feet, at('few', 15), 'x..x.x. | X..X.X.', FEET)
reply([(boy, 'A5', 'D5')], at('few', 16), 108, hold=1)
line(cellos, at('few', 13), 'A3:3 G3:2 F3:2 | E3:3 F3:4 | G3:7 | A3:3 G3:2 F3:1 E3:1', 88, [0, 4, 8, 14])

# ---- charge
line(quick, at('charge', 1), REEL, 104, REEL_VEL, gate=0.62)
line(quick, at('charge', 17), LADDER.replace('/', ''), 106, LADDER_VEL, gate=0.62)
# the fiddle's second string: open strings on the reel's accents where the hand can reach them; the ladder's calls in fifths
line(stops, at('charge', 1), 'r:1 D4:2> r:1 D4:2> r:1 | D4:2> G3:2 D4:3 | r:1 D4:2> r:1 A4:2> r:1 | r:4 D4:2> r:1 | D4:2> r:2 D4:1> r:2 | r:4 D4:3> | '
                             'D4:2> r:2 D4:1> r:2 | r:2 D4:2> r:3 | r:1 A4:2> r:1 A4:2> r:1 | D4:4> r:3 | r:1 A4:2> r:1 A4:2> r:1 | r:4 A4:2> r:1 | '
                             'r:1 G3:2> r:1 G3:3> | r:7 | r:1 G3:2> r:1 D4:3>', 100, [0, 0, 3, 3, 1, 1, 4, 5, 2, 2, 5, 6, -2, 0, 0])
line(stops, at('charge', 17), 'r:1 D4:2> r:1 D4:3> | r:7 | r:1 E4:2> r:1 E4:3> | r:7 | r:1 F4:2> r:1 F4:3> | r:1 G4:2> r:1 G4:3> | '
                              'r:1 A4:1> r:1 A4:1 r:1 Bb4:2> | r:1 C5:1> r:1 C5:1 r:1 E5:2>', 102, LADDER_VEL[:8])
line(second, at('charge', 9), 'A4:2 A4:2 A4:3 | B4:2 G4:2 A4:3 | A4:2 A4:2 C5:3 | B4:2> C5:2 A4:2 r:1', 98, [0, 0, 3, 5])
line(second, at('charge', 27), CLIMB, 108, [2, 7])
line(second, at('charge', 17), 'r:4 D4:3~ | r:7 | r:4 G4:3~ | r:7 | r:4 A4:3 | r:4 B4:3 | A4:4 Bb4:3 | G4:4 C5:3', 100, [0, 0, 2, 0, 4, 6, 8, 10])
RIFF = ('D2:1> D3:1 D2:1> C3:1 D2:1> B2:1 A2:1 | D2:1> D3:1 D2:1> B2:1 D2:1> G2:1 A2:1 | D2:1> D3:1 D2:1> E3:1 D2:1> F3:1 E3:1 | '
        'D2:1> E3:1 D2:1> C3:1 D2:1> A2:1 r:1 | D2:1> D3:1 D2:1> C3:1 D2:1> B2:1 A2:1 | D2:1> F3:1 D2:1> E3:1 D2:1> C3:1 A2:1 | '
        'D2:1> D3:1 D2:1> E3:1 D2:1> F3:1 G3:1 | C2:1> E3:1 D2:1> D3:1 r:3 | '
        'F2:1> F3:1 F2:1> E3:1 F2:1> D3:1 C3:1 | F2:1> D3:1 F2:1> B2:1 F2:1> C3:1 E3:1 | F2:1> F3:1 F2:1> G3:1 F2:1> A3:1 G3:1 | '
        'F2:1> E3:1 F2:1> G3:1 F2:1> C3:1 r:1 | G2:1> G3:1 G2:1> F3:1 G2:1> E3:1 D3:1 | G2:1> r:1 G2:1> r:1 G2:1> D3:1 F3:1 | '
        'G2:1> G3:1 G2:1> A3:1 G2:1> B3:1 A3:1 | G2:1> r:1 G2:1> r:1 F2:1> E3:1 C3:1 | '
        'D2:1> A2:1 D3:1> A2:1 D2:1> A2:1 D3:1 | D2:1> A2:1 D3:1> A2:1 D2:1> C3:1 D3:1 | B2:1> G3:1 D3:1> G3:1 B2:1> D3:1 G3:1 | '
        'B2:1> G3:1 D3:1> G3:1 B2:1> G2:1 B2:1 | A2:1> F3:1 C3:1> F3:1 A2:1> C3:1 F3:1 | G2:1> D3:1 G3:1> D3:1 G2:1> B2:1 D3:1 | '
        'F2:1> C3:1 F3:1> C3:1 Bb2:1> D3:1 F3:1 | C3:1> G2:1 C3:1> E3:1 A2:1> C3:1 E3:1 | '
        'A2:1> A3:1 A2:1> G3:1 A2:1> F3:1 E3:1 | A2:1> A3:1 A2:1> G3:1 A2:1> C4:1 B3:1 | '
        'A2:1> C3:1 B2:1> D3:1 C3:1> E3:1 G3:1 | E3:1> G3:1 F3:1> A3:1 G3:1> E3:1 C3:1')
line(riff, at('charge', 1), RIFF, 104, [0, 0, 2, 2, 2, 2, 4, 4, 2, 2, 4, 4, 2, 2, 4, 4, 0, 2, 3, 4, 6, 7, 8, 10, -4, -2, 4, 8], gate=0.7)
line(deep, at('charge', 1), ' | '.join(['D2:1> r:3 D2:1 r:2', 'D2:1> r:3 D2:1 r:1 C2:1'] * 3 + ['D2:1> r:3 D2:1 r:2', 'C2:1> r:1 D2:1 r:1 D2:2 r:1']
                                         + ['F2:1> r:3 F2:1 r:2', 'F2:1> r:3 F2:1 r:1 E2:1'] * 2 + ['G2:1> r:3 G2:1 r:2', 'G2:1> r:1 G2:1 r:1 G2:1 r:2'] * 2
                                         + ['D2:1> r:3 D2:1 r:2', 'D2:1> r:3 D2:1 r:1 C2:1', 'B1:1> r:3 B1:1 r:2', 'B1:1> r:3 B1:1 r:2', 'A1:1> r:3 A1:1 r:2',
                                            'G1:1> r:3 G1:1 r:2', 'F2:1> r:3 Bb1:2 r:1', 'C2:1> r:3 A1:2 r:1', 'A1:2 r:5', 'A1:2 r:5',
                                            'A1:2 B1:2 C2:3', 'E2:2 F2:2 G2:2 C2:1']), 108, gate=0.8)
line(tuba, at('charge', 5), 'D2:1> r:3 D2:1 r:2 | D2:1> r:3 D2:1 r:2 | D2:1> r:3 D2:1 r:2 | C2:1> r:1 D2:1 r:4 | F2:1> r:3 F2:1 r:2 | F2:1> r:3 F2:1 r:2 | '
                            'F2:1> r:3 F2:1 r:2 | F2:1> r:3 F2:1 r:2 | G2:1> r:3 G2:1 r:2 | G2:1> r:1 G2:1 r:1 G2:2 r:1 | G2:1> r:3 G2:1 r:2 | '
                            'G2:1> r:1 G2:1 r:1 F2:2 r:1 | D2:2> r:2 D2:2 r:1 | D2:2> r:2 D2:2 r:1 | B1:2> r:2 B1:2 r:1 | B1:2> r:2 B1:2 r:1 | A1:2> r:2 A1:2 r:1 | '
                            'G1:2> r:2 G1:2 r:1 | F1:2> r:2 Bb1:2 r:1 | C2:2> r:2 A1:2 r:1 | r:7 | r:7 | A1:2 B1:2 C2:3 | E2:2 F2:2 G2:3', 104,
     [0] * 12 + [0, 0, 2, 2, 4, 6, 8, 10, 0, 0, 2, 6])
shout(at('charge', 8), 'D', 112, hold=0)
line(bones, at('charge', 14), 'r:1 D3:1 G3:1> F3:1 G3:3', 112)
line(bones, at('charge', 16), 'r:1 D3:1 G3:1> A3:1 B3:3', 114)
line(men, at('charge', 18), 'r:4 D3:3 | r:7 | r:4 E3:3 | F3:7 | G3:7 | A3:4 Bb3:3 | C4:7', 98, [0, 0, 4, 6, 8, 10, 14])
strum(guitar, at('charge', 1), 'D.D.D.u | D.DuD.. | D.D.D.u | D.DuD.u | D.D.D.u | D.DuD.. | D.D.D.u | D.D.... | D.D.D.u | D.DuD.. | D.D.D.u | D.DuD.u | '
                               'D.D.D.. | m.m.D.u | D.D.D.. | m.m.D.. | DuD.D.u | D.DuD.u | DuD.D.u | D.DuD.u | DuD.D.u | DuDuD.u | DuDuD.u | DuDuDuD | '
                               'm...m.. | m.m.m.m | D.D.D.. | D.D.D.D', GUITAR, 100, 5, [0] * 16 + [2, 2, 3, 3, 4, 5, 6, 8, -10, -6, 2, 6])
strum(stick, at('charge', 1), '.d.u.du | .d.u.d. | .d.u.du | .d.u... | .d.u.du | .d.u.d. | .d.u.du | .d.u... | .d.u.du | .d.u.d. | .d.u.du | .d.u.du | '
                              '.d.u... | .m.m.du | .d.u... | .m.m.du | .d.udud | .d.udu. | .d.udud | .d.udu. | .d.udud | .dudud. | .dudud. | .dududu', STICK, 98, 6)
strum(chop, at('charge', 9), '.m.m.mm | .m.mm.m | .m.m.mm | .m.mm.m | .m.m... | .m.m.mm | .m.m... | .m.m.mm | .m.m.mm | mm.m.mm | .m.m.mm | mm.m.mm | '
                             '.mmm.mm | mm.mmm. | .mmm.mm | mmmmmmm | r'.replace(' | r', ''), CHOP, 104, 3)
line(pipes, at('charge', 5), 'D3+A3:7_ | D3+A3:7_ | D3+A3:7_ | D3+A3:4 r:3', 100)
hits(low, at('charge', 1), 'X...X.. | X...X.x | X...X.. | X...X.x | X...X.. | X...X.x | X...X.. | X.X..X. | X...X.. | X...X.x | X...X.. | X...X.x | '
                           'X...X.. | X.X.X.. | X...X.. | X.X.X.. | X...X.. | X...X.x | X...X.. | X...X.x | X...X.. | X...X.x | X...X.x | X.x.X.x | '
                           'X...... | x...x.. | X.X.X.. | X.X.X.X', LOW)
hits(big, at('charge', 1), 'X.x.X.o | X.xoX.x | X.x.X.o | XoxoX.. | X.x.X.o | X.xoX.x | X.x.X.o | X.x..X. | X.x.X.o | X.xoX.x | X.x.X.o | XoxoX.x | '
                           'X.x.X.. | X.X.X.x | X.x.X.. | X.X.Xxx | X.x.X.x | X.xoX.x | XoxoX.x | X.xoXxx | XoxoX.x | XoxoXxx | XoxoXox | XxXxXxX | '
                           'X...o.. | x.o.x.o | X.X.X.x | XxXxXxX', BIG)
hits(small, at('charge', 1), '.x.x.xx | .x.x.x. | .x.x.xx | .x.x[xx]xx | .x.x.xx | .x.x.x. | .x.x.xx | .x.x... | .x.x.xx | .xxx.xx | .x.x.xx | .xxx[xx]xx | '
                             '.x.x... | .x.x.xx | .x.x... | .x.x.xx | .xxx.xx | .xxx.xx | .xxx.xx | .xxx[xx]xx | .xxx.xx | xxxx.xx | .xxx[xx]xx | xxxxxxx | '
                             'ooooxoo | ooxoxox | .x.x.xx | [xx]x[xx]x[xx]xX', SMALL)
hits(cajon, at('charge', 1), 'B.s.B.s | B.stB.s | B.s.B.s | BtstB.. | B.s.B.s | B.stB.s | B.s.B.s | B.s.... | B.s.B.s | B.stB.s | B.s.B.s | BtstBst | '
                             'B.s.B.. | B.B.B.s | B.s.B.. | B.B.B.s | B.s.B.s | B.stB.s | B.s.Bts | B.stBts | BtstB.s | BtstBts | BtstBts | BtstBtB', CAJON)
hits(feet, at('charge', 8), '....xX. | X...X.. | X...X.. | X...X.. | X...X.. | X...X.. | X.X.X.. | X...X.. | X.X.X.. | X...X.. | X...X.. | X...X.. | X...X.. | '
                            'X...X.. | X...X.. | X...X.. | X.X.X.. | r'.replace(' | r', ''), FEET)
hits(feet, at('charge', 27), 'X.X.X.. | X.X.X.X', FEET, 4)

# ---- all
PLAIN8 = EIGHT.replace('^', '').replace('/', '')
PLAIN8P = EIGHT_PUSH.replace('^', '').replace('/', '')
UP = [0, 2, 2, 4, 6, 4, 2, 0]
line(second, at('all', 1), PLAIN8, 110, UP)
line(violins, at('all', 1), PLAIN8, 108, UP)
line(cellos, at('all', 1), PLAIN8, 106, UP, octave=-1)
line(second, at('all', 9), PLAIN8P, 110, UP)
line(violins, at('all', 9), PLAIN8P, 108, UP)
line(cellos, at('all', 9), PLAIN8P, 106, UP, octave=-1)
line(cello, at('all', 9), PLAIN8P, 104, UP, octave=-1)
line(quick, at('all', 1), PLAIN8, 102, UP, gate=0.6)
line(quick, at('all', 9), PLAIN8P, 104, UP, gate=0.6)
line(riff, at('all', 1), PLAIN8, 96, UP, octave=-1, gate=0.6, timing=-16)
line(riff, at('all', 9), PLAIN8P, 98, UP, octave=-1, gate=0.6, timing=-16)
line(violas, at('all', 1), 'r:8 | r:8 | r:8 | r:8 | A3:3 G3:3 A3:2 | A3:3 A3:3 A3:2 | G3:3 E3:3 G3:2 | F3:3 r:5', 98, UP)
line(violas, at('all', 9), 'A3:8 | G3:3 r:5 | A3:7 G3:1_ | G3:3 r:5 | A3:3 G3:3 A3:2 | G3:6 A3:2 | A3:3 A3:3 A3:2 | A3:3 r:5', 98, UP)
line(stops, at('all', 2), 'D4:3 r:5 | r:8 | G3+D4:3 r:5 | r:8 | r:8 | r:8 | A3:3 r:5', 100)
line(tuba, at('all', 1), 'D2:3 r:3 D2:2 | C2:3 r:5 | A1:3 r:3 A1:2 | B1:3 r:5 | D2:3 E2:3 F2:2 | G2:3 r:3 A2:2 | C2:3 r:3 C2:2 | D2:3 r:5 | '
                         'D2:3 r:3 D2:1 C2:1_ | C2:3 r:5 | A1:3 r:3 A1:1 E2:1_ | E2:3 r:5 | D2:3 E2:3 F2:2 | G2:3 r:3 A2:2 | F2:3 r:3 F2:2 | D2:3 r:5', 104)
shout(at('all', 2), 'D', 112)
shout(at('all', 4), 'G', 114)
reply([(boy, 'A5', 'D5')], at('all', 8), 110, hold=0)
shout(at('all', 10), 'C', 114)
shout(at('all', 12), 'E', 116)
reply([(boy, 'A5', 'D5')], at('all', 16), 112)
shout(at('all', 16), 'D', 118)
strum(guitar, at('all', 1), 'D.uD.uD. | D.uD.uD. | D.uD.uDu | D.uD.uD. | D.uD.uD. | D.uDudD. | D.uD.uDu | D.uD.... | '
                            'D.uDudD. | D.uD.uD. | D.uDudDu | D.uD.uD. | D.uDudD. | D.uDudDu | D.uD.uDu | D.uD.dD.', GUITAR, 102, 5)
strum(stick, at('all', 1), '.du.du.u | .du.d... | .du.du.u | .du.d... | .du.du.u | .du.dud. | .du.du.u | .du..... | '
                           '.du.dudu | .du.d... | .du.dudu | .du.d... | .du.dudu | .du.dudu | .du.du.u | .du.....', STICK, 100, 6)
strum(chop, at('all', 9), 'm.mm.mm. | m.mm.... | m.mm.mm. | m.mm.... | m.mm.mmm | m.mm.mmm | m.mm.mm. | m.m.....', CHOP, 104, 3)
hits(low, at('all', 1), 'X.....X. | X....xX. | X.....X. | X....xX. | X.....X. | X..x..X. | X.....X. | X..x.... | '
                        'X..x..X. | X....xX. | X..x..X. | X....xX. | X..x..X. | X..x..Xx | X..x..X. | X....XX.', LOW)
hits(big, at('all', 1), 'X.oX.oX. | X.oXoxX. | X.oX.oXo | X.oXoxX. | X.oX.oX. | X.oXooXo | X.oX.oX. | X.oXo... | '
                        'X.oXooX. | X.oXoxX. | X.oXooXo | X.oXoxX. | X.oXooX. | X.oXooXo | X.oX.oXo | X.oXxXXx', BIG)
hits(small, at('all', 1), '.xo.xo.x | .xoxo..x | .xo.xo.x | .xoxo..x | .xo.xo.x | .xoxxo.x | .xo.xo.x | .xoxo... | '
                          '.xoxxo.x | .xoxo..x | .xoxxoxx | .xoxo..x | .xoxxo.x | .xoxxoxx | .xoxxo.x | .xoxxxXX', SMALL)
hits(cajon, at('all', 1), 'B.tB.ts. | B.tBt.B. | B.tB.tst | B.tBt.B. | B.tB.ts. | B.tBttst | B.tB.ts. | B.tB.... | '
                          'B.tBtts. | B.tBt.B. | B.tBttst | B.tBt.B. | B.tBtts. | B.tBttst | B.tB.ts. | B.tBtBB.', CAJON)
hits(feet, at('all', 1), 'X..X..X. | X..X.xX. | X..X..X. | X..X.xX. | X..X..X. | X..X..X. | X..X..X. | X..X.... | '
                         'X..X..X. | X..X.xX. | X..X..X. | X..X.xX. | X..X..X. | X..X..X. | X..X..X. | X..X.xX.', FEET)
hits(claps, at('all', 2), '.....xX. | ........ | .....xX. | ........ | ........ | ........ | ........ | ...x..X. | .....xX. | ...x..X. | .....xX. | '
                          '...x..X. | ...x..X. | ...x..X. | .....xX.', CLAP)

# ---- gate: heave, heave, and the whistle in the third place
HEAVE = {1: 'A2+E3', 2: 'A2+F3', 3: 'A2+E3', 4: 'A2+E3', 5: 'A2+F3', 6: 'A2+G3', 7: 'A2+G3', 8: 'A2+E3', 9: 'A2+F3', 10: 'A2+G3', 11: 'A2+A3', 12: 'A2+G3'}
GATE_VEL = [-8, -4, -7, -4, 0, 4, -2, 0, 5, 9, 14, 18]
line(bones, at('gate', 1), ' | '.join(f'{HEAVE[n]}:2> r:1 {HEAVE[n]}:2 r:3' for n in range(1, 13)), 104, GATE_VEL)
line(tuba, at('gate', 1), ' | '.join(['A1:2> r:1 A1:2 r:3'] * 12), 102, GATE_VEL)
line(deep, at('gate', 1), ' | '.join(['A1:2> r:1 A1:2 r:3'] * 12), 106, GATE_VEL, gate=0.85, timing=-18)
line(drone, at('gate', 1), 'A1:8_ | A1:8_ | A1:8 | A1:8_ | A1:8_ | A1:8_ | A1:8 | A1:8_ | A1:8_ | A1:8_ | A1:8_ | A1:5 r:3', 96)
trem = part('trem', 'texture', 'vsco_strings 0:45', -28.0, -0.36, {'offset_ms': -160}, highpass=98, reverb_db=-15)
line(trem, at('gate', 4), 'A3+E4:8 | Bb3+F4:8 | B3+G4:8 | Bb3+D4:8 | A3+E4:8 | Bb3+F4:8 | B3+G4:8 | C4+A4:8 | C#4+G4:5 r:3', 74, [0, 4, 9, 2, 6, 14, 22, 32, 42])
strum(chop, at('gate', 1), '.mm.mmmm | .mm.mmmm | .mm.mmmm | .mm.mmmm | .mm.mmmm | .mm.mmmm | .mm.mmmm | .mm.mmmm | .mm.mmmm | .mm.mmmm | mmmmmmmm | m..m....', CHOP, 84, 3,
      [-14, -10, -8, -8, -4, 0, -4, 0, 6, 11, 17, 22])
line(riff, at('gate', 4), 'r:1 A2:1 A2:1 r:1 A2:1 A2:1 A2:1 A2:1 | ' * 5 + 'r:1 A2:1 A2:1 r:1 A2:1 C3:1 B2:1 A2:1 | ' * 2 + 'A2:1 C3:1 B2:1 A2:1 C3:1 B2:1 D3:1 C#3:1 | A2:2 r:6', 88,
     [-8, -4, 0, -2, 0, 6, 10, 16, 20], gate=0.6)
line(cellos, at('gate', 1), 'E3:3> E3:2 r:3 | F3:3> F3:3 r:2 | E3:3> E3:2 r:3 | E3:3> E3:2 r:3 | F3:3> F3:3 r:2 | G3:3> G3:3 r:2 | G3:3> D3:2 r:3 | '
                            'E3:3> E3:2 r:3 | F3:3> F3:3 r:2 | G3:3> G3:3 r:2 | A3:3> A3:3 A3:2 | G3:3> G3:2 r:3', 96, GATE_VEL)
line(second, at('gate', 8), 'E4:3> E4:2 r:3 | F4:3> F4:3 r:2 | G4:3> G4:3 r:2 | A4:3> A4:3 A4:2 | G4:3> G4:2 r:3', 104, [0, 3, 6, 9, 12])
for n in (1, 4, 8, 12):
    reply([(boy, 'A5', 'D6')], at('gate', n), 110 if n < 12 else 122)
GATE = 'X..X....'
PULLS = ' | '.join([GATE] * 9 + ['X..X..x.', 'X..X..X.', GATE])
hits(low, at('gate', 1), PULLS, LOW, -4, GATE_VEL)
hits(feet, at('gate', 1), PULLS, FEET, -4, GATE_VEL)
hits(big, at('gate', 1), 'X..X.... | X..Xo... | X..X..o. | X..X.... | X.oXo... | X.oXo.oo | X..X..x. | X..X.... | X.oXoo.. | X.oXooxo | XooXooXx | X..X....', BIG, -4,
     GATE_VEL)
hits(small, at('gate', 5), '......oo | ....oooo | ......x. | ........ | ..oooooo | ooxoxoxx | [oo]x[oo]x[xx]xxx | [xx][xx][xx][xx]X...', SMALL, 0, [-6, -2, -4, 0, -8, -3, 3, 9])
hits(cajon, at('gate', 8), 'B..B.... | B..B...t | B.tB.ttt | BttBttBt | B..B....', CAJON, -4)

# ---- flood
swell_at = at('gate', 12)
swell.note(swell_at, 1, 28, 4, 96)  # peaks 1.5 s after its start: the water
hits(swell, at('flood', 1), 'X.......', {'X': [(55, 104, 0)]})
line(violins, at('flood', 1), 'D5:1> A5:2 A5:3 G5:2- | F#5:5 r:3 | C5:1> G5:2 G5:3 F5:2- | E5:5 r:3 | G4:1> D5:2 D5:3 C5:2- | B4:5 r:3 | '
                              'G4:1> D5:2 D5:3 C5:2- | Bb4:5 r:3 | A4:3 G4:3 F4:2- | E4:5 r:3', 116, [2, 4, 0, 0, -4, -8, -16, -22, -30, -40])
line(quick, at('flood', 1), 'D5:1> A5:2 A5:3 G5:2 | F#5:3 r:5 | C5:1> G5:2 G5:3 F5:2 | E5:3 r:5 | G4:1> D5:2 D5:3 C5:2 | B4:3 r:5', 108, [2, 4, 0, 0, -6, -10], gate=0.6)
line(second, at('flood', 1), 'F#4:1> F#5:2 F#5:3 E5:2- | D5:5 r:3 | E4:1> E5:2 E5:3 D5:2- | C5:5 r:3 | G4:1> B4:2 B4:3 A4:2- | G4:5 r:3', 112, [2, 4, 0, 0, -6, -10])
WATER = ('D3:1- A3:1- D4:1- F#4:1- A4:1- F#4:1- D4:1- A3:1 | D3:1- A3:1- D4:1- F#4:1- A4:1- F#4:1- E4:1- D4:1 | C3:1- G3:1- C4:1- E4:1- G4:1- E4:1- C4:1- G3:1 | '
         'C3:1- G3:1- C4:1- E4:1- G4:1- E4:1- D4:1- C4:1 | B2:1- G3:1- B3:1- D4:1- G4:1- D4:1- B3:1- G3:1 | B2:1- G3:1- B3:1- D4:1- G4:1- D4:1- C4:1- B3:1 | '
         'Bb2:1- G3:1- Bb3:1- D4:1- G4:1- D4:1- Bb3:1- G3:1 | Bb2:1- F3:1- G3:1- D4:1- G4:1- D4:1- Bb3:1- G3:1')
line(cello, at('flood', 1), WATER, 104, [2, 2, 0, 0, -6, -8, -14, -20])
line(harp, at('flood', 1), 'D4:1 F#4:1 A4:1 D5:1 A4:1 F#4:1 D4:1 A3:1 | D4:1 F#4:1 A4:1 D5:1 F#5:1 D5:1 A4:1 F#4:1 | C4:1 E4:1 G4:1 C5:1 G4:1 E4:1 C4:1 G3:1 | '
                           'C4:1 E4:1 G4:1 C5:1 E5:1 C5:1 G4:1 E4:1 | B3:1 D4:1 G4:1 B4:1 G4:1 D4:1 B3:1 G3:1 | B3:1 D4:1 G4:1 B4:1 D5:1 B4:1 G4:1 D4:1 | '
                           'Bb3:1 D4:1 G4:1 Bb4:1 G4:1 D4:1 Bb3:1 G3:1 | Bb3:1 D4:1 G4:1 Bb4:1 G4:1 D4:1 Bb3:1 G3:1 | A3:1 D4:1 F4:1 A4:1 F4:1 D4:1 A3:1 F3:1 | '
                           'A3:2 D4:2 E4:4', 100, [2, 4, 2, 2, 0, -2, -6, -10, -16, -22], gate=1.0)
line(violas, at('flood', 1), 'A3+D4:8 | A3+D4:8 | G3+C4:8 | G3+C4:8 | G3+D4:8 | G3+D4:8 | G3+D4:8 | G3+D4:5 r:3 | F3+A3:8 | E3+A3:5 r:3', 106, [2, 2, 0, 0, -4, -8, -14, -20, -30, -38])
line(cellos, at('flood', 1), 'D3:8 | D3:3 E3:3 F#3:2 | C3:8 | C3:3 D3:3 E3:2 | B2:8 | B2:8 | Bb2:8 | Bb2:8 | A2:8 | A2:5 r:3', 106, [2, 4, 0, 2, -4, -8, -14, -20, -30, -38])
line(men, at('flood', 1), 'D3:3 A3:5 | A3:5 r:3 | C3:3 G3:5 | G3:5 r:3 | G3:8 | G3:5 r:3', 104, [4, 0, 2, -2, -8, -14])
line(tuba, at('flood', 1), 'D2:3 r:3 D2:2 | D2:3 r:5 | C2:3 r:3 C2:2 | C2:3 r:5 | B1:3 r:5', 106, [4, 0, 0, -4, -8])
line(drone, at('flood', 9), 'A1:8_ | A1:6 r:2', 92, [0, -8])
hits(low, at('flood', 1), 'X.....X. | X....... | X.....X. | X....... | X....... | x....... | x....... | x.......', LOW, 4, [6, 0, 2, 0, -2, -4, -10, -18])
hits(big, at('flood', 1), 'X.xXoxX. | X..xoxxx | X.xXoxX. | X..xoxxx | X..x..x. | x..x..o. | x.....o.', BIG, 2, [4, 0, 2, 0, -4, -8, -16])
hits(feet, at('flood', 1), 'X..X..X. | X..X.... | X..X..X. | X..X....', FEET, 2)
strum(guitar, at('flood', 1), 'D..D..D. | D..d.dD. | D..D..D. | D..d.dD.', GUITAR, 104, 9)

# ---- names: the evening
for n in (2, 4, 8, 10, 12, 16, 18, 20):
    hits(knock, at('names', n), '....xX', KNOCK, {2: -2, 4: -4, 8: -2, 10: -8, 12: -8, 16: -6, 18: 0, 20: 2}[n])
line(drone, at('names', 5), 'D2:6_ | D2:6 | C2:6 | D2:6', 84, [0, 0, -2, -4])
line(drone, at('names', 9), 'D2:6 | C#2:6 | C2:6 | Bb1:6 | A1:3 A1:3 | G1:3 C2:3 | C2:6 | Bb1:6 | D2:6_ | D2:6_ | D2:6_ | D2:6', 88, [0, 0, 0, 0, 4, 4, 2, 0, -6, -6, -6, -4])
line(harp, at('names', 9), 'r:1 A3:1 D4:1 F4:3 | r:1 A3:1 C#4:1 E4:3 | r:1 A3:1 C4:1 E4:3 | r:1 G3:1 Bb3:1 D4:3 | r:1 F3:1 A3:1 r:1 G3:1 C4:1 | '
                           'r:1 F3:1 Bb3:1 r:1 E3:1 G3:1 | r:1 G3:1 C4:1 E4:3 | r:1 F3:1 A3:1 D4:3', 80, gate=1.0)
line(violas, at('names', 13), 'F3:3 E3:3 | F3:3 E3:3 | E3:6 | F3:6 | D3:6', 66, [0, 2, 0, -2, -8])

# ---- rope: the knock becomes the beat
hits(knock, at('rope', 1), '.....xX.. | ..xX.xX.x | X.xX.xX.x | X.xX.xX.x | X.xX.xX.x | X.xX.xX.x | X.xX.xX.x | X.xX.xX..', KNOCK, 0, [-6, -8, -4, -1, 2, 5, 9, 12])
line(drone, at('rope', 1), 'D2:9_ | D2:9 | D2:9_ | D2:9 | D2:9_ | D2:9 | D2:9 | A1:5 r:4', 86, [0, 0, 4, 4, 8, 8, 12, 14])
hits(small, at('rope', 2), 'o..o..o.. | o.oo.oo.o | o.oo.oo.o | x.ox.ox.o | x.ox.oxoo | xooxooxoo | xxxXX....', SMALL, 0, [-8, -6, -4, 0, 2, 6, 10])
hits(big, at('rope', 4), 'x..o..x.. | x..x..x.. | X..x..X.o | X.oX.oX.o | X.xXx....', BIG, 0, [-6, -2, 0, 4, 8])
hits(low, at('rope', 5), 'x........ | x.....x.. | X.....X.. | X..X.....', LOW, 0, [-4, 0, 0, 4])
hits(feet, at('rope', 5), 'x..x..x.. | x..x..x.. | X..x..X.. | X..X.....', FEET, 0, [-6, 0, 0, 4])
line(viola, at('rope', 5), 'A3:1> E4:2 E4:3 D4:3- | E4:3 r:6 | D4:3 E4:3 G4:3 | A4:3> E4:2 r:4', 96, [0, 2, 6, 10])
line(voices, at('rope', 5), 'D3+A3:9 | D3+A3:6 r:3 | D3+C4:9 | E3+A3:5 r:4', 92)
line(cellos, at('rope', 6), 'D3:9 | D3:3 E3:3 G3:3 | A3:5 r:4', 92, [0, 6, 14])
strum(stick, at('rope', 6), 'd..d..d.. | d.ud.ud.u | D.uDu----', STICK, 90, 9, [-4, 2, 8])
strum(guitar, at('rope', 7), 'd..d..d.u | D..Du----', GUITAR, 92, 9, [0, 8])
line(violins, at('rope', 7), 'r:6 G4:3- | A4:3> E5:2 r:4', 100, [0, 8])

# ---- twenty
PLAIN9 = NINE.replace('^', '').replace('/', '')
UP9 = [0, 2, 2, 4, 6, 4, 2, 2]
line(second, at('twenty', 1), PLAIN9, 110, UP9)
line(violins, at('twenty', 1), PLAIN9, 108, UP9)
line(viola, at('twenty', 1), PLAIN9, 104, UP9, octave=-1)
line(cellos, at('twenty', 1), PLAIN9, 106, UP9, octave=-1)
line(men, at('twenty', 1), PLAIN9, 108, UP9, octave=-1)
line(voices, at('twenty', 1), 'D3:1> A3:2 A3:3 G3:3 | A3:3 r:6 | D3:1> A3:2 C4:3 A3:3 | B3:3 r:6 | A3:3 G3:3 F3:3 | E3:3 F3:3 A3:3 | G3:1> E3:2 C3:3 E3:3 | D3:3 r:6',
     106, UP9)
line(violas, at('twenty', 1), 'D3+A3:9_ | D3+A3:9 | D3+A3:9 | D3+G3:9 | D3+A3:9_ | D3+A3:9 | C3+G3:9 | D3+A3:5 r:4', 98, UP9)
line(stops, at('twenty', 1), 'r:1 D4:8_ | D4:3 r:6 | r:1 D4:8 | G3+D4:3 r:6 | D4:9_ | D4:9 | C4:9 | A3:3 r:6', 98, UP9)
line(pipes, at('twenty', 1), 'D3+A3:9_ | D3+A3:9_ | D3+A3:9_ | D3+A3:9 | D3+A3:9_ | D3+A3:9_ | D3+A3:9_ | D3+A3:9', 100)
line(tuba, at('twenty', 1), 'D2:3 r:3 D2:3 | D2:3 r:6 | D2:3 r:3 D2:3 | D2:3 r:6 | D2:3 r:3 D2:3 | D2:3 r:3 D2:3 | C2:3 r:3 C2:3 | D2:3 r:6 | '
                            'r:9 | r:9 | r:9 | r:9 | D2:3 r:3 D2:3 | F2:3 r:3 F2:3 | G2:3 r:3 G2:3 | C2:3 G2:3 A2:3 | '
                            'Bb1:3 r:3 Bb1:3 | D2:3 r:6 | D2:3 D2:3 D2:3 | A1:3 r:6', 106)
shout(at('twenty', 2), 'D', 114)
shout(at('twenty', 4), 'G', 116)
low_call = MEN.replace('^', '')
for player, v in ((men, 114), (cello, 110), (cellos, 106), (viola, 104), (voices, 110)):  # the camp sings the call ...
    line(player, at('twenty', 9), low_call, v, [0, 2, 2, 4], octave=-1)
line(bones, at('twenty', 9), low_call, 108, [0, 2, 2, 4], octave=-1, gate=0.55)
for n, short, long in ((10, 'A', 'D'), (12, 'D', 'G')):  # ... and the fiddles answer, as the caller will at the very end
    reply([(fiddle, short + ('4' if n == 10 else '5'), long + '4'), (second, short + ('4' if n == 10 else '5'), long + '4'),
           (quick, short + ('4' if n == 10 else '5'), long + '4')] + ([(violins, 'A5', 'D5')] if n == 10 else []), at('twenty', n), 116)
line(second, at('twenty', 13), LAST.replace('^', '').replace('/', ''), 112, LAST_VEL)
line(violins, at('twenty', 12), 'r:5 C5:0.5- D5:0.5- E5:0.5- F5:0.5- G5:0.5- A5:0.5- B5:0.5- C6:0.5- | D6:2! A5:1- C6:2> G5:1- B5:2> F5:1- | A5:2> E5:1- G5:2> D5:1- F5:3 | D5:2> A4:1- C5:2 G4:1- B4:2 F4:1- | '
                                'A4:2> E4:1- F4:2 G4:1- A4:3 | G5:1> E5:2 C5:3 E5:3- | D5:3 r:6 | D5:1! A5:2! A5:3> G5:3-> | A5:3! r:6', 112,
     [-4, 8, 7, 6, 4, 4, 4, 6, 8])
line(cello, at('twenty', 13), 'D5:2! A4:1- C5:2> G4:1- B4:2> F4:1- | A4:2> E4:1- G4:2> D4:1- F4:3 | D4:2> A3:1- C4:2 G3:1- B3:2 F3:1- | '
                              'A3:2> E3:1- F3:2 G3:1- A3:3 | G3:1> E3:2 C3:3 E3:3- | D3:3 r:6 | D3:1! A3:2! A3:3> G3:3-> | A3:3! r:6', 110, LAST_VEL)
line(violas, at('twenty', 13), 'F3:9 | A3:9 | C4:6 B3:3 | C4:3 A3:3 E3:3 | F3:9 | A3:3 r:6 | D3+A3:9 | A3+E4:3 r:6', 102, [6, 6, 6, 6, 4, 2, 5, 7])
line(cellos, at('twenty', 13), 'D3:9 | F3:9 | G3:9 | C4:3 G3:3 A3:3 | Bb3:9 | A3:3 r:6 | D3:9 | A2+E3:3 r:6', 106, [6, 6, 6, 6, 4, 2, 5, 7])
line(men, at('twenty', 13), 'D3:9 | F3:9 | G3:9 | A3:3 C4:6 | Bb3:9 | A3:3 r:6 | D3:1! A3:2! A3:3> G3:3-> | A3:3! r:6', 108, [4, 5, 6, 8, 6, 2, 7, 9])
line(voices, at('twenty', 13), 'A3:9 | A3:9 | G3:6 B3:3 | C4:9 | F3:9 | A3:3 r:6 | D3:1> A3:2 A3:3 G3:3 | A3:3 r:6', 106)
# short bows on the tune, so that every note of the call is heard to start
line(quick, at('twenty', 1), PLAIN9, 104, UP9, gate=0.6)
line(quick, at('twenty', 13), LAST.replace('^', '').replace('/', ''), 106, LAST_VEL, gate=0.6)
line(riff, at('twenty', 1), PLAIN9, 98, UP9, octave=-1, gate=0.6, timing=-16)
line(riff, at('twenty', 13), 'r:9 | r:9 | r:9 | r:9 | ' + ' | '.join(low.replace('^', '').replace('/', '') for low in bars_of(LAST)[4:]), 100, LAST_VEL,
     octave=-1, gate=0.6, timing=-16)
strum(guitar, at('twenty', 1), 'D.uD.uD.u | D.uD.uD.. | D.uD.uD.u | D.uD.uD.. | D.uDudD.u | D.uDudD.u | D.uD.uD.u | D.uD.---- | '
                               '......... | .....dD.. | ......... | .....dDud | D.uDudDud | D.uDudDud | D.uDudDud | D.uD.uDud | D.uD.uD.u | D.uD.---- | '
                               'D..D..D.. | D........', GUITAR, 104, 5)
strum(stick, at('twenty', 1), '.du.du.du | .du.d.... | .du.du.du | .du.d.... | .du.du.du | .du.dudud | .du.du.du | .du.d---- | '
                              '......... | .....dD.. | ......... | .....dDud | .du.dudud | .du.dudud | .du.dudud | .du.dudud | .du.du.du | .du.d---- | '
                              'D..D..D.u | D........', STICK, 102, 6)
strum(chop, at('twenty', 13), 'm.mm.mm.m | m.mm.mm.m | m.mm.mm.m | m.mm.mm.m | m.mm.mm.m | m.mm.----', CHOP, 106, 3)
hits(low, at('twenty', 1), 'X.....X.. | X....xX.. | X.....X.. | X....xX.. | X.....X.. | X..x..X.. | X.....X.. | X..X..... | '
                           'X.....X.. | X....xX.. | X.....X.. | X..X.xX.. | X..X..X.. | X..X..X.. | X..X..X.. | X..X..X.. | X..x..X.. | X..X..... | X..X..X.. | X........', LOW)
hits(big, at('twenty', 1), 'X.oX.oX.o | X.oXoxX.. | X.oX.oX.o | X.oXoxX.o | X.oX.oX.o | X.oXooXoo | X.oX.oX.o | X.oX..... | '
                           'X..x..X.. | X..x.xX.. | X..x..X.. | X..x.xXxx | XooXooXoo | XooXooXxx | XooXooXoo | XooXooXXx | X.oXooX.o | X.oX..... | X.xX.xXxx | X........', BIG)
hits(small, at('twenty', 1), '.xo.xo.xo | .xoxo..x. | .xo.xo.xo | .xoxo..xx | .xoxxo.xo | .xoxxo.xx | .xo.xo.xo | .xox..... | '
                             '......... | ......... | ......... | ......xxx | xxoxxoxxo | xxoxxoxXx | xxoxxoxxo | xxoxxo[xx]xX | .xoxxo.xo | .xox..... | xxxxxxxxX | X........', SMALL)
hits(cajon, at('twenty', 1), 'B.tB.ts.t | B.tBt.B.. | B.tB.ts.t | B.tBt.B.t | B.tB.ts.t | B.tBttstt | B.tB.ts.t | B.tB..... | '
                             '......... | ......... | ......... | ......Btt | BttBttstt | BttBttstt | BttBttstt | BttBttstt | B.tBtts.t | B.tB..... | B..B..B.. | B........', CAJON)
hits(feet, at('twenty', 1), 'X..X..X.. | X..X.xX.. | X..X..X.. | X..X.xX.. | X..X..X.. | X..X..X.. | X..X..X.. | X..X..... | '
                            'X..X..X.. | X..X.xX.. | X..X..X.. | X..X.xX.. | X..X..X.. | X..X..X.. | X..X..X.. | X..X..X.. | X..X..X.. | X..X..... | X..X..X.. | X........', FEET, 0, [0] * 8 + [5] * 4 + [0] * 8)
hits(claps, at('twenty', 1), '......X.. | .....xX.. | ......X.. | .....xX.. | ......X.. | ......X.. | ......X.. | ...X..... | '
                             '...X..X.. | ...X.xX.. | ...X..X.. | ...X.xX.. | ...x..X.. | ...x..X.. | ...x..X.. | ...x..X.. | ...x..X.. | ...X..... | X..X..X..', CLAP)
for n in (8, 18):  # the boy's place: the band stops on the second group, and only the clerk's knock is in it
    hits(knock, at('twenty', n), '.....xX..', KNOCK, 6)

# ---- here
line(drone, at('here', 1), 'r:4 D2:5_ | D2:9_ | D2:6 r:3', 76)
line(stops, at('here', 2), 'A3:9', 62)
hits(knock, at('here', 3), '...xX....', KNOCK, -10)

# ------------------------------------------------------------------------------------------------------ plan and words
WORDS = json.loads((HERE / 'association.json').read_text(encoding='utf-8'))
song.project['association'] = {
    **{k: WORDS[k] for k in ('source', 'seed', 'words', 'count', 'list_words', 'list_sha256') if k in WORDS},
    'whole': 'One hot afternoon twenty people gather under a dry aqueduct. The sluice above them is held against them; the valley lives '
             'off a drain and their grape vines are dying. A clerk at a field desk reads the list and each name answers. They share broth '
             'and a black-bread sandwich; an ostrich plume on a pole is their flag. The lever of the gate is out of reach behind the '
             'cobwebs of a season without water: they must fight up to it, throw a lasso over it from below and put every hand on the '
             'rope. The youngest, last on the list, has a whistle whose squawk is the signal for each pull. At the third pull the lever '
             'falls and the water takes everything with it. In the evening the list is read again: twenty are called, nineteen answer.',
    'gives': [
        {'level': 'form', 'what': 'a roll call: every line of the refrain is a name called and an answer; the list is read again after the '
                                  'fight and nobody answers; the last refrain has twenty bars, an answer in each but the twentieth', 'where': 'all sections'},
        {'level': 'rhythm', 'what': 'the lever\'s arm: the refrain\'s bar grows an eighth at every return (6, 7, 8, 9); the clerk\'s short-long '
                                    'knock on the desk is the rhythm of an answer, all that is left of the answers in the evening, then the beat of the last refrain',
         'where': 'list, few, all, twenty; knock in list, names, rope, here'},
        {'level': 'melody', 'what': 'the lasso: the call is thrown up a fifth, the answer falls back down it, and between them the rope is hauled '
                                    'hand over hand in falling fourths; the last haul is twice as long', 'where': 'every refrain; twenty, bars 13-16 of the section'},
        {'level': 'harmony', 'what': 'the aqueduct\'s level line is a D-A drone; the lever is one note, B, natural while they pull together and flat '
                                     'when the list is read again; the water is the first F sharp of the piece', 'where': 'list, names, flood'},
        {'level': 'sounds', 'what': 'each answering voice is a player with a fixed place; the boy is the recorder, who is not heard again after the gate',
         'where': 'list to gate; his place holds only the knock in twenty'},
    ],
}
everyone = ['fiddle', 'second', 'violins', 'violas', 'cellos', 'cello', 'viola', 'bass', 'tuba', 'bones', 'voices', 'guitar', 'stick', 'chop', 'low', 'big',
            'small', 'cajon', 'feet', 'claps', 'stops']


def span(ident, section, a, b):
    """A lead span from bar a to the end of bar b of a section."""
    last = at(section, b) + 1
    return {'part': ident, 'from': [at(section, a), 1], 'to': [last, 1]}


song.project['plan'] = {
    'identity': 'a roll call as a battle song: a call thrown up a fifth, an answer falling back down it, and a refrain whose bar grows by one eighth '
                'at every return, the new room going to the answers',
    'high_point': {'section': 'twenty', 'means': 'the haul starts an octave higher than ever (D6) and falls two octaves against a bass that climbs one; '
                                                 'it follows four bars of the men alone with feet and claps; the bar has its longest form'},
    'sections': [
        {'section': 'list', 'leads': 'fiddle', 'answers': ['viola', 'stick', 'boy'], 'intensity': 0.3,
         'differs': 'one fiddle and a knock; at the second reading each answer adds its player'},
        {'section': 'dance', 'leads': [span('viola', 'dance', 1, 8), span('fiddle', 'dance', 9, 24)], 'answers': ['boy'], 'harmony': 'faster', 'intensity': 0.45,
         'differs': 'a walking ground instead of the drone; the low fiddle leads, then both tunes at once'},
        {'section': 'few', 'leads': [span('fiddle', 'few', 1, 8), span('cello', 'few', 9, 16)], 'answers': ['bones', 'stick', 'boy'], 'dynamics': 'louder',
         'intensity': 0.55, 'differs': 'the refrain again, a few on it, an eighth longer; then the low fiddle almost alone'},
        {'section': 'charge', 'leads': 'fiddle', 'answers': ['bones', 'boy', 'cello'], 'dynamics': 'louder', 'intensity': 0.75,
         'differs': 'no refrain: a riff in 2+2+3, short bows, and a ladder of calls that climbs faster and faster'},
        {'section': 'all', 'leads': 'fiddle', 'answers': ['bones', 'boy'], 'intensity': 0.85, 'differs': 'the refrain with everyone in octaves, 3+3+2; the bass climbs under it'},
        {'section': 'gate', 'leads': 'fiddle', 'answers': ['boy'], 'dynamics': 'builds', 'intensity': 0.7,
         'differs': 'no tune and no strumming: semitones over a pedal, two heaves and a whistle in every bar'},
        {'section': 'flood', 'leads': 'fiddle', 'dynamics': 'fades', 'intensity': 0.9, 'differs': 'major for the first time; running water in cello and harp; everything leaves by the end'},
        {'section': 'names', 'leads': [span('caller', 'names', 1, 8), span('cello', 'names', 9, 16), span('caller', 'names', 17, 20)], 'answers': ['knock'],
         'dynamics': 'softer', 'intensity': 0.12, 'differs': 'the refrain laid bare at half its speed, B flat for B, nobody in the gaps but the knock'},
        {'section': 'rope', 'leads': 'cello', 'answers': ['knock', 'fiddle'], 'dynamics': 'builds', 'intensity': 0.5, 'differs': 'the knock becomes a beat and gathers speed; calls enter one after another; everything stops short and the knock alone lets the refrain in'},
        {'section': 'twenty', 'leads': [span('fiddle', 'twenty', 1, 8), span('men', 'twenty', 9, 12), span('fiddle', 'twenty', 13, 20)], 'answers': ['bones', 'violins'],
         'dynamics': 'louder', 'intensity': 1.0,
         'differs': 'everyone in unison on the drone; then the men call over feet and claps and the fiddles answer; then the long haul'},
        {'section': 'here', 'leads': 'caller', 'dynamics': 'softer', 'intensity': 0.1, 'differs': 'the fiddle alone answers; the clerk knocks'},
    ],
}
song.project['mix'] = {'chain': 'bus', 'rules': 2, 'target_lufs': -14, 'c80_db': 15}
if (HERE / 'decisions.md').is_file():
    song.decisions_from('decisions.md')

# ------------------------------------------------------------------------------------------------------ how it is played
OVER = {
    'fiddle': {'timing_sd': 5, 'short_sd': 2, 'gate_sd': 0, 'arch': 5, 'vel_pct': 3},
    'quick': {'timing_sd': 4, 'short_sd': 2, 'gate_sd': 0.02, 'spread': 0},
    'stops': {'timing_sd': 3, 'short_sd': 1, 'gate_sd': 0, 'spread': 4},
    'second': {'timing_sd': 6, 'short_sd': 3, 'gate_sd': 0},
    'viola': {'timing_sd': 5, 'short_sd': 2, 'gate_sd': 0, 'spread': 0},
    'cello': {'timing_sd': 5, 'short_sd': 2, 'gate_sd': 0, 'spread': 0},
    'violins': {'timing_sd': 4, 'gate_sd': 0, 'spread': 0, 'lead': 0},
    'men': {'timing_sd': 4, 'gate_sd': 0, 'spread': 0, 'lead': 0},
    'guitar': {'timing_sd': 3, 'short_sd': 1},
    'stick': {'timing_sd': 3, 'short_sd': 1},
    'chop': {'timing_sd': 3, 'short_sd': 1},
    'riff': {'timing_sd': 3, 'short_sd': 1, 'gate_sd': 0.02},
    'bones': {'timing_sd': 4, 'short_sd': 2, 'spread': 0},
    'caller': {'timing_sd': 5, 'short_sd': 2, 'gate_sd': 0, 'arch': 6, 'vel_pct': 3},
    'pick': {'timing_sd': 4, 'short_sd': 2, 'gate_sd': 0, 'spread': 4},
}
BASE = HERE / 'base.json'  # the players' timing and touch before the bows are set below: what the next revision keeps
keep = None if '--fresh' in sys.argv else next((q for q in (BASE, HERE / 'song.json') if q.is_file()), None)
report = expression.apply(song.project, OVER, seed=blocks.seed(TITLE), drift='time', keep=str(keep) if keep else None)
BASE.write_text(json.dumps(song.project, ensure_ascii=False), encoding='utf-8')

# ------------------------------------------------------------------------------------------------------------------ the bows
# A line marks its slurs ('-'); every other note is a new bow.  The renderer counts the air before a note from where the note before really
# stops, and a slurred note begins on its beat while a struck one begins early by the part's offset.  So after every slur the air came out
# too short by that offset, the next note was slurred too, and so on to the end of the phrase: 415 bows were lost that way up to round 8.
# Here every bow is set as it is played: AIR ms from the end of one stroke to the start of the next, hardly a lift, as when one plays hard.
# In the evening the long slurs stay: there the line sings.
CLOCK = Clock(song.project)
AIR = 8
PULLED = {at('twenty', n) for n in (13, 14, 15, 16, 20)}  # the last haul and the last note of the last call: a stroke for every note, whatever is slurred
DETACHED = ('cellos',)  # bowed, and never slurred
LATE = {'violins': -48, 'men': -25}  # ms: the slur of a whole section takes 100 ms to cross over, so it has to begin before the beat
SLURRED = {}  # what the renderer slurs into, for the left hand and the faders


def bows(ident):
    track = parts[ident].track
    perf = track['performance']
    if 'legato' not in perf and ident not in DETACHED:
        return
    played, early, lag, slurs = perf['notes'], -perf.get('offset_ms', 0), LATE.get(ident, 0), 'legato' in perf
    span = lambda a, b: (CLOCK.seconds(b) - CLOCK.seconds(a)) * 1000
    before, joined, bowed, left, meant = None, False, 0, 0, set()
    for n in sorted(track['notes'], key=lambda n: (n['on'], n['pitch'])):
        mine, slur = played[n['id']], False
        if before is not None:
            if n['on'] - before['on'] < 1e-6:
                if slurs:
                    raise ValueError(f"{ident}: two notes at once in a slurred line: {n['id']}")
                continue
            was = played[before['id']]
            length = span(before['on'], before['on'] + before['duration'])
            air = span(before['on'] + before['duration'], n['on']) + length * (1 - was.get('gate', 1))
            apart = air + mine.get('timing_ms', 0) - was.get('timing_ms', 0) - (early if joined else 0)  # as the renderer counts it
            near = slurs and before['pitch'] != n['pitch'] and abs(before['pitch'] - n['pitch']) <= 12
            b = max(k for k in range(1, BARS + 1) if STARTS[k] <= n['on'] + 1e-6)
            if near and (air < 8 and b not in PULLED or SECTION[b] == 'names' and apart <= 14):
                slur = True
            elif air < 40 and SECTION[b] != 'names':
                gate = was.get('gate', 1) + (apart - AIR) / length
                if near and gate < 0.55:  # an eighth of a player who speaks slowly: nothing would be left of it
                    slur, left = True, left + 1
                else:
                    was['gate'], bowed = round(gate, 4), bowed + 1
            if slur:
                if lag:
                    mine['timing_ms'] = round(max(-100, mine.get('timing_ms', 0) + lag), 2)
                    apart += lag
                if apart > -2:
                    was['gate'] = round(was.get('gate', 1) + (apart + 2) / length, 4)
        if slur:
            meant.add(n['id'])
        before, joined = n, slur
    SLURRED[ident] = {n['id'] for n in layered.plan(track, CLOCK) if n.get('legato')} if slurs else set()
    print(f"{ident}: {len(meant)} slurs, {bowed} new bows, {left} left slurred" + (f"; the renderer differs at {sorted(meant ^ SLURRED[ident])[:6]}" if meant ^ SLURRED[ident] else ''))


# ------------------------------------------------------------------------------------------------------------- the left hand
# Some of the recordings are off pitch (the solo violin's loud A4, the top of every call, by 17 cents).  Cents to add by key, from the
# held notes of round 3; a single line only, since the wheel moves everything a part holds.  Slides begin with the note as it is played:
# the part's offset moves its notes, not its wheel.
TUNE = {
    'fiddle': {'A4': 16, 'Bb4': 14, 'E5': 14, 'F5': 15, 'D6': 11, 'A5': 6},
    'caller': {'G4': 5, 'A4': 4, 'Bb4': 5, 'E5': 5, 'F5': 7},
    'stops': {'A4': 22, 'Bb4': 22, 'E5': 14},
    'bass': {'A1': 5, 'B1': 9, 'A2': -10, 'G2': -5},
    'bones': {'A2': -9, 'E3': -8, 'F3': -8},
    'second': {'E4': 6, 'A4': 5, 'Bb4': 12, 'B4': 8, 'D5': 12, 'E5': 13, 'F5': 6},
    'viola': {'A3': 7},
    'cello': {'D4': 7, 'E4': 6},
    'cellos': {'E3': 10, 'F3': 10, 'F#3': 8, 'G3': 9, 'B3': -6, 'C4': -8},
    'quick': {'D4': 6, 'E4': 5, 'F4': 5},
    'riff': {'F2': 9, 'B2': 9, 'E3': 10, 'D4': -14},
    'deep': {'G1': -10, 'A1': 4, 'Bb1': 8, 'B1': 7, 'C2': -7, 'D2': 17, 'F2': 6, 'G2': 9},
    'tuba': {'F1': 12, 'G1': -33, 'A1': -11, 'Bb1': 7, 'B1': -30, 'C2': -14, 'F2': 12},
}
SOFT = 86  # under this velocity the solo violin plays its softer recordings, which are in tune: the caller's table


def left_hand(ident):
    track = parts[ident].track
    perf, slides = track['performance'], SCOOPS.get(ident, {})
    if ident not in TUNE and not slides:
        return
    early, played, points, now = perf.get('offset_ms', 0), perf.get('notes', {}), [], 0.0
    for n in sorted(track['notes'], key=lambda n: n['on']):
        b = max(k for k in range(1, BARS + 1) if STARTS[k] <= n['on'] + 1e-6)
        mine = played.get(n['id'], {})
        joined = n['id'] in SLURRED.get(ident, ())
        start = max(0.0, n['on'] + ((0 if joined else early) + mine.get('timing_ms', 0)) * bpm(b) / 60000)
        table = TUNE['caller'] if ident == 'fiddle' and mine.get('velocity', 100) < SOFT else TUNE.get(ident, {})
        to, down = table.get(key_name(n['pitch']), 0) / 100, slides.get(round(n['on'], 4), 0)
        if down or abs(to - now) > 1e-9:
            a = max(points[-1][0] + 0.001 if points else 0.0, start - 0.012)
            points += [[round(a, 5), round(now, 3)], [round(a, 5), round(to - down, 3)]]
            if down:
                points += [[round(a + 0.025 * bpm(b) / 60, 5), round(to - down, 3)], [round(a + 0.105 * bpm(b) / 60, 5), round(to, 3)]]  # it starts low while the bow bites
            now = to
    perf['bend'] = points


# ------------------------------------------------------------------------------------------------------------- the faders
# One hand on each part: a level for a section or for some of its bars, and, on the lines that play one note at a time, a correction
# for the keys and the short notes that the recordings give too softly (measured on the stems of round 1).  dB on top of level_dbfs.
RIDE = json.loads((HERE / 'faders.json').read_text(encoding='utf-8'))


def key_name(k):
    return 'C C# D Eb E F F# G Ab A Bb B'.split()[k % 12] + str(k // 12 - 1)


# The hand on the skins.  The kit holds two or three recorded strengths of a stroke, and inside the loud one, where all these strokes
# lie, its level hardly moves (0.1 dB for ten steps of velocity, measured on round 7): accents, light strokes and ghost strokes came
# out alike.  So the fader gives each stroke the weight that is written for it, and every section keeps its level as a whole.
# key: (the velocity that plays as recorded, dB for ten steps, how loud the recording is)
HAND = {
    'big': {35: (114, 2.6, -27.0), 36: (110, 2.6, -29.2)},
    'small': {37: (112, 2.6, -35.9), 38: (106, 2.6, -36.3)},
    'cajon': {43: (104, 2.6, -16.3), 41: (104, 2.6, -18.9), 42: (78, 2.4, -24.3)},
    'feet': {43: (108, 1.4, -16.3)},
    'knock': {76: (100, 2.6, -29.6), 77: (100, 2.6, -31.4)},
}
SOFTER = {'knock': (86, 5.5)}  # under this velocity the slit drum plays its middle recording, so many dB down: the fader makes up for it


def strokes(ident):
    """[(beat, bar, dB)] for every stroke of a hand drum: its written weight, against the mean of its section."""
    track, table, own = parts[ident].track, HAND[ident], {}
    early, played = track['performance'].get('offset_ms', 0), track['performance'].get('notes', {})
    for n in track['notes']:
        if n['pitch'] in table:
            b = max(k for k in range(1, BARS + 1) if STARTS[k] <= n['on'] + 1e-6)
            mine = played.get(n['id'], {})
            ref, slope, loud = table[n['pitch']]
            g = max(-12.0, min(4.0, (mine.get('velocity', ref) - ref) * slope / 10))
            if ident in SOFTER and mine.get('velocity', ref) < SOFTER[ident][0]:
                g += SOFTER[ident][1]
            own.setdefault(SECTION[b], []).append((n['on'] + (early + mine.get('timing_ms', 0)) / 60000 * bpm(b), b, g, loud))
    out = []
    for hits_ in own.values():
        shift = 10 * math.log10(sum(10 ** (q[3] / 10) for q in hits_) / sum(10 ** ((q[3] + q[2]) / 10) for q in hits_))
        out += [(beat, b, g + shift) for beat, b, g, _ in hits_]
    return sorted(out)


# A recording that only opens after its attack: (dB up from the start, dB after, ms from the start).  The cellos' A3 is the top of every call.
BLOOM = {('cellos', 'A3'): (5, -1, 165)}


def fader(ident):
    ride = RIDE.get(ident, {})
    level = {}
    for sheet in (ride, RIDE.get('band', {})):  # the part's own rides, then the whole band's on top
        own = {}
        for place, db in sheet.get('sections', {}).items():  # 'dance' or 'dance 9-16', the later entry instead of the earlier
            name, _, bars_ = place.partition(' ')
            lo, _, hi = (bars_ or f'1-{COUNT[name]}').partition('-')
            for n in range(int(lo), int(hi or lo) + 1):
                own[at(name, n)] = db
        for b, db in own.items():
            level[b] = level.get(b, 0) + db
    if not ride and not level and ident not in HAND:
        return
    keys = ride.get('keys', {})  # key: [attacked and short, attacked and long, slurred into and short, slurred into and long]
    events = []  # (beat, dB)
    last = None
    for b in range(1, BARS + 1):
        if level.get(b, 0) != last:
            last = level.get(b, 0)
            events.append((STARTS[b] - 0.12, last))
    if keys:
        early = parts[ident].track['performance'].get('offset_ms', 0)
        events = []
        notes = sorted(parts[ident].track['notes'], key=lambda n: n['on'])
        played = parts[ident].track['performance'].get('notes', {})
        for n in notes:
            b = max(k for k in range(1, BARS + 1) if STARTS[k] <= n['on'] + 1e-6)
            joined = n['id'] in SLURRED.get(ident, ())
            g = (keys.get(key_name(n['pitch'])) or [0] * 4)[2 * joined + (n['duration'] >= 0.7)] or 0
            g += ride.get('notes', {}).get(n['id'], 0)  # single notes that still fell or stood out
            ms = (0 if joined else early) + played.get(n['id'], {}).get('timing_ms', 0)
            start, db = n['on'] + ms / 60000 * bpm(b) - 0.02, level.get(b, 0) + max(-8, min(8, g))
            up, down, until = BLOOM.get((ident, key_name(n['pitch'])), (0, 0, 0))
            events.append((start, min(11.5, db + up)))
            if up:
                events.append((start + until / 60000 * bpm(b), min(11.5, db + down)))
    if ident in HAND:
        events = [(beat - 0.02, level.get(b, 0) + g) for beat, b, g in strokes(ident)]
    points, value = [], None
    for beat, db in sorted(events):
        beat = max(0.0, beat)
        if value is None:
            points.append([0.0, round(db, 2)])
        elif db != value:
            a = max(points[-1][0] + 0.004, beat - 0.07)
            points += [[round(a, 4), round(value, 2)], [round(max(a + 0.004, beat), 4), round(db, 2)]]
        value = db
    # the bow on long notes: a little swell to a third of the note, then a fall; [rise, fall] in dB by section, for notes of `long`
    # eighths and more; `last` is the fall of the part's very last note
    bows, wave = ride.get('bow', {}), []
    if bows:
        notes = sorted(parts[ident].track['notes'], key=lambda n: n['on'])
        for n in notes:
            b = max(k for k in range(1, BARS + 1) if STARTS[k] <= n['on'] + 1e-6)
            shape = bows.get(SECTION[b])
            if not shape or n['duration'] * 2 < ride.get('long', 3) - 0.3:
                continue
            rise, fall = shape
            if n is notes[-1]:
                fall = ride.get('last', fall)
            on, d = n['on'] + 0.02, n['duration'] - 0.05
            wave.append([on - 0.06, 0.0])  # the fader stands still until the bow is on the string
            after = min([m['on'] for m in notes if m['on'] > n['on'] + 1e-6], default=1e9)
            if after - on - d < 0.2:  # the next note follows at once: only a little of the fall
                wave += [[on, -rise], [on + 0.33 * d, 0.0], [on + 0.62 * d, fall * 0.1], [on + d - 0.01, fall * 0.35], [on + d + 0.02, 0.0]]
            else:  # the hand stays down while the note rings out, and comes up unheard before the next
                up = min(after - 0.12, on + d + 1.5)
                wave += [[on, -rise], [on + 0.33 * d, 0.0], [on + 0.62 * d, fall * 0.3], [on + d, fall], [up - 0.05, fall], [up, 0.0]]
    if any(q[1] for q in points) or wave:
        clean = [points[0]]
        for q in points[1:]:
            if q[0] > clean[-1][0]:
                clean.append(q)
        if wave:
            def value_at(curve, t):
                if t <= curve[0][0]:
                    return curve[0][1]
                for (a, u), (c, v) in zip(curve, curve[1:]):
                    if a <= t <= c:
                        return u + (v - u) * (t - a) / (c - a)
                return curve[-1][1]
            wave = [[0.0, 0.0]] + [q for q in wave if q[0] > 0]
            wave = [q for i, q in enumerate(wave) if not i or q[0] > wave[i - 1][0]]
            times = sorted({round(q[0], 4) for q in clean} | {round(q[0], 4) for q in wave} | {round(q[0] - 0.01, 4) for q in wave if q[0] > 0.02})
            clean = [[t, round(max(-60, min(12, value_at(clean, t) + value_at(wave, t))), 2)] for t in times]
        parts[ident].track['mix']['automation'] = clean


for ident in parts:
    bows(ident)
    left_hand(ident)
    fader(ident)
print(song.save(HERE / 'song.json'))
