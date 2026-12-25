"""The composition script of "Nettlewing".  It writes song.json beside it: python compose.py

Bars and beats count from 1; a beat is a quarter note; a pitch is a MIDI number or a name (C4 is 60)."""
import os
import sys

HERE = {os.path.normcase(os.path.realpath(d)) for d in (os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.realpath(__file__)))}
sys.path[:] = [p for p in sys.path if os.path.normcase(os.path.realpath(p or os.curdir)) not in HERE]
from pathlib import Path  # noqa: E402

# Edited for this repository: the skill's scripts are found from this file's place, or on PYTHONPATH, and MUSIC_SKILL_CONFIG names the configuration
# with the sound banks (the agent's own lines named folders of the machine it ran on). The piano is the Salamander (the agent had the
# Steinway), each of its parts at the level that keeps its loudness.
SKILL = next((p for d in Path(__file__).resolve().parents for p in (d / 'skills' / 'music-production' / 'scripts', d / 'music-production' / 'scripts') if p.is_dir()), None)
if SKILL:
    sys.path.insert(0, str(SKILL))
CONFIG = os.environ.get('MUSIC_SKILL_CONFIG')
import json  # noqa: E402
import re  # noqa: E402

from musiclib import blocks, expression  # noqa: E402
from musiclib.builder import Song, pitch_of  # noqa: E402
from musiclib.harmony import parse as chord_of  # noqa: E402
from musiclib.voicing import voice_lead  # noqa: E402

FOLDER = Path(__file__).resolve().parent
TITLE = 'Nettlewing 蕁麻之翼'
SEED = blocks.seed(TITLE)
# the synthesizers' patches, chosen by audition
PAD, PLUCK, REESE, ROLLER = 'argitoth/pads/classic_strings', 'rare_earth/plucks/mixed_feelings', 'vospi/basses/primitive_reese', 'altenberg/basses/neuro'

# ---------------------------------------------------------------- form
FORM = [
    ('dawn', 16, 'the theme alone on the piano, before light'),
    ('road', 16, 'the build: the hammer in threes, the knot tightening over a pedal'),
    ('run', 16, 'first drop: the theme rides the beat'),
    ('nettle', 16, 'passage work that stings: the knot in sixteenths, the fling as a sequence'),
    ('steamroller', 16, 'half time: the theme in augmentation, rolled through three keys'),
    ('quay', 24, 'no drums: piano and strings, the second tune, the theme in the major'),
    ('climb', 8, 'the sweet chord turns into a dominant; the second build'),
    ('fling', 18, 'second drop, a tritone away: theme and second tune together'),
    ('wing', 18, 'home again, the whole band: the high point'),
    ('knot', 5, 'coda: the knot traded over the pedal, then in unison'),
    ('deck', 5, 'the first bars again, alone: the knot tied round the tonic has held'),
]
BARS = sum(n for _, n, _ in FORM)

song = Song(TITLE, bars=BARS, tempo=176.0, meter=(4, 4), tail_seconds=4, performance={'version': 2}, config=CONFIG)
for name, n, intent in FORM:
    song.section(name, n, intent=intent)

# ---------------------------------------------------------------- harmony, written once
H = """
1 Fm | 2 Dbmaj7 | 3 Ebsus4 | 4 Cm7 | 5 Bbm7 | 6 Eb7 | 7 Fm/Ab; 3 Db | 8 Csus4; 3 C7
9 Fm | 10 Dbmaj7 | 11 Bbm9 | 12 Eb; 3 Edim7 | 13 Fm; 3 Fm7/Eb | 14 Gbmaj7 | 16 C7
17 Fm | 19 Dbmaj7/F | 21 Bbm6/F | 23 Edim7/F | 25 Bbm7 | 26 Dbmaj7 | 27 Eb | 28 Edim7
29 Fm/C | 30 Dbmaj7/C | 31 C7sus4 | 32 C7b9
33 Fm | 34 Dbmaj7 | 35 Ebsus4 | 36 Cm7 | 37 Bbm7 | 38 Eb7 | 39 Fm/Ab; 3 Db | 40 Csus4; 3 C7
41 Fm | 42 Dbmaj7 | 43 Bbm9 | 44 Eb; 3 Edim7 | 45 Fm; 3 Fm7/Eb | 46 Gbmaj7 | 47 C7b9 | 48 Fm; 3 F7b9
49 Bbm7 | 50 Eb7 | 51 Abmaj7 | 52 Dbmaj7 | 53 Gm7b5 | 54 C7b9 | 55 Fm | 56 F7
57 Dbmaj7 | 58 Ddim7 | 59 Eb | 60 Edim7 | 61 Fm7 | 62 Gbmaj7 | 63 C7sus4 | 64 C7b9
65 Fm | 67 Db | 69 C#m | 71 A | 73 Am | 75 Fmaj7 | 77 Bbm7 | 78 Ebm7 | 79 Ab7sus4 | 80 Ab7
81 Dbadd9 | 82 Gbmaj7 | 83 Ebm9 | 84 Ab/C | 85 Bbm7 | 86 Eb7/G | 87 Ab; 3 Db/F | 88 Ab9
89 Dbmaj7 | 90 Gbmaj9 | 91 Ebm7 | 92 Eb7sus4; 2.5 Eb7 | 93 Ab7sus4 | 94 Abm7 | 95 Gbmaj7 | 96 Ab7sus4; 3 Ab7
97 Bbm9 | 98 Dbmaj7/Ab | 99 Gbmaj7 | 100 Fm7 | 101 Ebm9 | 102 Db/F | 103 Gbmaj7 | 104 F#7
105 F#7 | 106 G/F# | 107 F#7 | 108 F#7b9 | 109 Em/F# | 110 F#7sus4 | 111 F#7b9 | 112 F#7b9
113 Bm | 114 Em9 | 115 Em7/A | 116 Dmaj7 | 117 Gmaj7 | 118 A7 | 119 Bm/D; 3 G | 120 F#sus4; 3 F#7
121 Bm | 122 Gmaj7 | 123 Em9 | 124 A; 3 A#dim7 | 125 Bm; 3 Bm7/A | 126 Cmaj7 | 128 C7 | 129 C7b9
131 Fm | 132 Dbmaj7 | 133 Bbm7/Eb | 134 Abmaj7 | 135 Bbm7 | 136 Eb7 | 137 Fm/Ab; 3 Db | 138 Csus4; 3 C7
139 Fm | 140 Dbmaj7 | 141 Bbm9 | 142 Eb; 3 Edim7 | 143 Fm; 3 Fm7/Eb | 144 Gbmaj7 | 146 C7b9 | 147 Fm
149 Gb/F | 150 Fm | 151 Dbmaj7; 3 Eb6 | 152 C7b9 | 153 Fm | 155 Dbmaj7 | 156 Gbmaj7; 3 C7b9 | 157 Fm
"""
for cell in H.replace('\n', '|').split('|'):
    cell = cell.strip()
    if not cell:
        continue
    first, *rest = [c.strip() for c in cell.split(';')]
    bar, sym = first.split()
    song.harmony(int(bar), 1, sym)
    for c in rest:
        beat, sym = c.split()
        song.harmony(int(bar), float(beat), sym)

# ---------------------------------------------------------------- helpers
P = pitch_of


def ev(text):
    """'C5:1.5 r:.5 Ab4+C5:1' -> [(offset in beats, [pitches], beats)]."""
    out, t = [], 0.0
    for tok in text.replace('|', ' ').split():
        what, d = tok.split(':')
        if what != 'r':
            out.append((t, [P(x) for x in what.split('+')], float(d)))
        t += float(d)
    return out


def at(bar, offset):
    return bar + int(offset // 4), 1 + offset % 4


def runs(text, step=0.25, beat=1.0):
    """'C5 Db5 . Bb4' in equal steps from a beat of the bar."""
    out, t = [], beat - 1
    for tok in text.replace('|', ' ').split():
        if tok != '.':
            out.append((t, [P(x) for x in tok.split('+')], step))
        t += step
    return out


class Hand:
    """Writes events into a part along a dynamics curve."""

    def __init__(self, part):
        self.part = part

    def lay(self, bar, events, vel, tr=0, phrase=None, gate=None, accents=None):
        for off, pitches, d, *weights in events:
            b, bt = at(bar, off)
            v = vel(b + (bt - 1) / 4) if callable(vel) else vel
            w = weights[0] if weights else {}
            if accents:
                v += accents(off)
            f = {'phrase': phrase} if phrase else {}
            for p in pitches:
                self.part.note(b, bt, p + tr, d, velocity=int(max(1, min(127, round(v + w.get(p, 0))))), gate=gate, **f)


def curve(*pts):
    """Velocity by bar (bar 5.5 is the middle of bar 5), straight between the points."""
    pts = sorted(pts)

    def f(x):
        if x <= pts[0][0]:
            return pts[0][1]
        for (a, va), (b, vb) in zip(pts, pts[1:]):
            if x <= b:
                return va + (vb - va) * (x - a) / (b - a)
        return pts[-1][1]
    return f


def octaves(events, below=True, chord=False, bar=None, tr=0, avoid=None):
    """The line with its octave below (or above) and, where asked, one chord tone inside the longer notes, each voice
    with its own weight: the tune first, its octave lighter, the inner note lightest."""
    out = []
    for off, ps, d in events:
        top = ps[-1]
        notes = sorted({top, top - 12 if below else top + 12})
        w = {top: 0, (top - 12 if below else top + 12): -10 if below else -18}
        if chord and d >= 1:
            b, bt = at(bar, off + (0.5 if abs((off % 4) - 3.5) < 1e-6 else 0))
            pcs = chord_of(song.chord_at(b, bt))['pcs']
            near = avoid(b, bt, d) if avoid else []
            inner = [q for q in range(notes[0] + 3, notes[1] - 2) if (q + tr) % 12 in pcs and all(abs(q + tr - x) not in (1, 13) for x in near)]
            if inner:
                x = inner[len(inner) // 2]
                notes = sorted({*notes, x})
                w[x] = -20
        out.append((off, notes, d, w))
    return out


def broken(events, start, end):
    """Octaves broken into sixteenths, low then high, on the eighth notes between two offsets."""
    out = []
    for off, notes, d, *w in events:
        if start <= off < end and d == .5:
            out += [(off, notes[:1], .25, {notes[0]: -6}), (off + .25, notes[-1:], .25, {})]
        else:
            out.append((off, notes, d, *w))
    return out


# ---------------------------------------------------------------- the two tunes
# The knot (a note, over it, under it, back) and the fling (a seventh across the bar line, falling by step).
M1 = 'C5:1.5 Db5:.5 Bb4:1 C5:.5 Bb5:2 Ab5:.5 F5:1.5 r:.5 | Bb4:1.5 C5:.5 Ab4:1 Bb4:.5 Ab5:2 G5:.5 Eb5:1.5 r:.5'
M2 = 'Db5:1 Eb5:.5 C5:.5 Db5:.5 F5:1 r:.5 | Eb5:1 F5:.5 Db5:.5 Eb5:.5 G5:1 r:.5 | F5:.5 G5:.5 E5:.5 F5:.5 Ab5:.5 Bb5:.5 G5:.5 Ab5:.5 | C6:1.5 Bb5:.5 G5:1 E5:.75 r:.25'
M3 = 'C5:1.5 Db5:.5 Bb4:1 C5:.5 Bb5:2 Ab5:.5 Bb5:.5 F5:1 r:.5 | Db5:1.5 Eb5:.5 C5:1 Db5:.5 C6:2 Bb5:.5 G5:1.5 r:.5'
# the same phrases with their last held note cut short, for a run into the next one
M1R, M3R = M1[:-len('Eb5:1.5 r:.5')] + 'Eb5:1 r:1', M3[:-len('G5:1.5 r:.5')] + 'G5:1 r:1'
M4 = 'Ab5:1 G5:.5 F5:.5 Ab5:1 C6:1 | Db6:1.5 C6:.5 Bb5:1 F5:1 | E5:1 F5:.5 Db5:.5 E5:1 G5:1 | F5:2.5 r:1.5'
# The second tune, long-breathed, made to fit the first.
S1 = 'F4:3 Ab4:1 | C5:2 Db5:1 C5:1 | Bb4:3 C5:1 | Eb5:2 C5:1 Bb4:1'
S2 = 'Bb4:3 Ab4:1 | G4:3 Bb4:1 | C5:2 Db5:2 | C5:2 Bb4:2'
S3 = 'Ab4:3 C5:1 | F5:2 Eb5:1 Db5:1 | Bb4:2 Ab4:1 F4:1 | G4:2 Bb4:1 Db5:1'
S4 = 'C5:2 Eb5:2 | F5:2 Db5:2 | Bb4:2 G4:2 | Ab4:4'

FLING_S = [(113, S1), (117, S2), (121, S3), (125, 'C5:2 Eb5:2 | F5:2 Db5:2')]


def under_fling(bar, beat, beats):
    """The second tune's pitches in the second drop, so that the piano's inner notes keep off its semitones."""
    lo = (bar - 1) * 4 + beat - 1
    out = []
    for first, text in FLING_S:
        out += [q + 6 for off, ps, d in ev(text) for q in ps if (first - 1) * 4 + off < lo + beats and (first - 1) * 4 + off + d > lo]
    return out


# ---------------------------------------------------------------- parts
piano = song.part('piano', 'melody', 'piano_salamander 0:0')
piano_lh = song.part('piano_lh', 'harmony', 'piano_salamander 0:0')
violins = song.part('violins', 'countermelody', 'vsco_strings 0:40')
cello = song.part('cello', 'countermelody', 'cello_bigcat 0:42')
sub = song.part('sub', 'bass', engine='surge', surge={'preset': 'factory/basses/sub_2'}, keys=(24, 48))
RH, LH, VN, VC = Hand(piano), Hand(piano_lh), Hand(violins), Hand(cello)


def beat4(off):
    return 9 if off % 1 == 0 else (-5 if off % 0.5 else -2)


def hammer(off):
    """Three, three and two eighths."""
    return 8 if off % 4 in (0, 1.5, 3) else -4


def threes(off):
    """Groups of three sixteenths against the beat."""
    return 10 if off % 4 in (0, 0.75, 1.5, 2.25, 3.0) else -5


# ---------------------------------------------------------------- piano, right hand
# dawn
v = curve((1, 54), (4, 60), (7, 66), (8.5, 56), (9, 62), (12, 72), (14, 78), (15, 60), (17, 52))
RH.lay(1, ev(M1), v, tr=-12, phrase='dawn1')
RH.lay(5, ev(M2), v, tr=-12, phrase='dawn2')
RH.lay(9, ev(M3), v, phrase='dawn3')
RH.lay(13, ev('Ab5:1 G5:.5 F5:.5 Ab5:1 C6:1 | Db6:1.5 C6:.5 Bb5:1 F5:3'), v, phrase='dawn4')
RH.lay(16, ev('E5:3'), v, phrase='dawn4')

# road
v = curve((17, 58), (24, 74), (25, 82), (28, 92), (29, 84), (32.9, 104))
OST = ['C5 Db5 Bb4 C5 Ab5 F5 C5 Ab4', 'C5 Db5 Bb4 C5 Bb5 Ab5 F5 C5', 'C5 Db5 Bb4 C5 Ab5 F5 Db5 Ab4', 'Ab4 Bb4 G4 Ab4 F5 C5 Ab4 F4',
       'Db5 Eb5 C5 Db5 Bb5 G5 Db5 Bb4', 'Bb4 C5 Ab4 Bb4 G5 F5 Db5 Bb4', 'Bb4 C5 Ab4 Bb4 G5 E5 Db5 Bb4', 'Db5 Eb5 C5 Db5 Bb5 G5 E5 Db5']
for k, text in enumerate(OST):
    RH.lay(17 + k, runs(text, 0.5), v, accents=hammer, phrase=f'road{k // 2}')
RH.lay(25, octaves(ev('Db5:1 Eb5:.5 C5:.5 Db5:.5 F5:1 r:.5 | F5:1 Gb5:.5 E5:.5 F5:.5 Ab5:1 r:.5 | G5:1 Ab5:.5 F5:.5 G5:.5 Bb5:1 r:.5 | Bb5:1 C6:.5 Ab5:.5 Bb5:.5 Db6:1 r:.5')), v, phrase='road_rise')
RH.lay(29, octaves(ev('C6:.5 Db6:.5 B5:.5 C6:.5 Ab5:.5 Bb5:.5 G5:.5 Ab5:.5 | F5:.5 Gb5:.5 E5:.5 F5:.5 Db5:.5 Eb5:.5 C5:.5 Db5:.5')), v, phrase='road_tight')
RH.lay(31, runs('C5 Db5 Bb4 C5 F5 G5 E5 F5 G5 Ab5 F5 G5 Bb5 C6 Ab5 Bb5 | C6 Db6 Bb5 C6 G5 Bb5 E5 G5 Db5 E5 C5 Db5 Bb4 C5 G4 Bb4'), v, accents=beat4, phrase='road_run')

# run: the theme in octaves
v = curve((33, 100), (36, 104), (40, 110), (41, 100), (46, 114), (48.5, 104))
for bar, text, ph in ((33, M1, 'run1'), (37, M2, 'run2'), (41, M3, 'run3'), (45, M4, 'run4')):
    RH.lay(bar, octaves(ev(text), chord=True, bar=bar), v, phrase=ph)
RH.lay(48, runs('A4 C5 Eb5 Gb5', 0.25, beat=4), v, phrase='nettle1')

# nettle: sixteenths, and every four bars a held chord to breathe
v = curve((49, 96), (52, 104), (53, 96), (56, 106), (57, 94), (62, 114), (63, 106), (64.9, 112))
NET = {
    49: 'F5 Gb5 Eb5 F5 Ab5 F5 Db5 F5 Db6 Bb5 F5 Bb5 Ab5 F5 Db5 F5',
    50: 'C6 Bb5 G5 Bb5 Eb5 G5 Bb5 G5 Db6 Bb5 G5 Eb5 Db5 Eb5 F5 G5',
    51: 'Eb5 F5 Db5 Eb5 G5 Eb5 C5 Eb5 C6 Ab5 Eb5 Ab5 G5 Eb5 C5 Eb5',
    52: 'Bb5 Ab5 F5 Ab5 Db5 F5 Ab5 C6',
    53: 'Db5 Eb5 C5 Db5 F5 Db5 Bb4 Db5 Bb5 G5 Db5 G5 F5 Db5 Bb4 Db5',
    54: 'Ab5 G5 E5 G5 C5 E5 G5 Bb5 Db6 Bb5 G5 E5 G5 E5 Db5 Bb4',
    55: 'C5 Db5 Bb4 C5 F5 C5 Ab4 C5 Ab5 F5 C5 F5 C6 Ab5 F5 Ab5',
    56: 'A5 Bb5 G5 A5 C6 A5 F5 A5',
}
for bar, text in NET.items():
    RH.lay(bar, runs(text), v, accents=beat4, phrase=f'nettle{(bar - 49) // 4 + 1}')
RH.lay(52, [(2, [P('C5'), P('F5'), P('Ab5')], 1.5)], v, phrase='nettle1')
RH.lay(56, [(2, [P('Eb5'), P('A5'), P('C6'), P('Eb6')], 1.5)], v, phrase='nettle2')
NET3 = {
    57: 'F5 Db5 Ab4 Ab5 F5 Db5 C6 Ab5 F5 Ab5 F5 Db5 C6 Ab5 F5 Ab5',
    58: 'F5 D5 Ab4 Ab5 F5 D5 B5 Ab5 F5 Ab5 F5 D5 B5 Ab5 F5 D5',
    59: 'G5 Eb5 Bb4 Bb5 G5 Eb5 Eb6 Bb5 G5 Bb5 G5 Eb5 Eb6 Bb5 G5 Eb5',
    60: 'G5 E5 Bb4 Bb5 G5 E5 Db6 Bb5',
    61: 'Ab5 F5 C5 C6 Ab5 F5 Eb6 C6 Ab5 C6 Ab5 F5 Eb6 C6 Ab5 C6',
    62: 'Db6 Bb5 F5 Db6 Bb5 F5 C6 Bb5 F5 Bb5 F5 Db5 F5 Db5 Bb4 Db5',
}
for bar, text in NET3.items():
    RH.lay(bar, runs(text), v, accents=threes, phrase='nettle3')
RH.lay(60, [(2, [P('Db5'), P('G5'), P('Bb5'), P('E6')], 1.5)], v, phrase='nettle3')
RH.lay(63, runs('C4 F4 G4 Bb4 C5 F5 G5 Bb5 C6 Bb5 G5 F5 G5 F5 C5 Bb4 | C6 Db6 Bb5 C6 G5 Bb5 E5 G5 Db5 E5 Bb4 Db5 G4 Bb4 E4 Db4'), v, accents=beat4, phrase='nettle4')

# steamroller: the theme twice as slow, each time a major third further round
v = curve((65, 100), (68, 104), (69, 100), (73, 106), (76, 112), (77, 100), (80, 74))
AUG = 'C4:3 Db4:1 Bb3:2 C4:1 Bb4:4 Ab4:1 F4:3 r:1'
AUG3 = 'C4:3 Db4:1 Bb3:2 C4:1 C5:4 Bb4:1 Ab4:2 F4:1 r:1'
for k, (text, tr) in enumerate(((AUG, 0), (AUG, 8), (AUG3, 16))):
    RH.lay(65 + 4 * k, octaves(ev(text), below=k == 2, chord=True, bar=65 + 4 * k, tr=tr, avoid=(lambda *_: [76]) if k == 2 else None), v, tr=tr, phrase=f'steam{k}')
RH.lay(77, octaves(ev('Ab5:1.5 Bb5:.5 F5:2 | Gb5:1.5 Ab5:.5 Eb5:2 | Db5:3 Eb5:1 | C5:3 r:1')), v, phrase='steam3')

# quay
v = curve((81, 46), (88, 54), (89, 62), (95, 74), (96.5, 64), (97, 66), (103, 88), (104.9, 92))
WATER = ['F5 Ab5 Db6 Ab5 Eb6 Ab5 Db6 Ab5', 'F5 Bb5 Db6 Bb5 F6 Bb5 Db6 Bb5', 'Gb5 Bb5 Db6 Bb5 F6 Db6 Bb5 Gb5', 'Ab5 C6 Eb6 C6 Ab5 C6 Eb6 C6',
         'F5 Ab5 Db6 Ab5 F6 Db6 Ab5 F5', 'G5 Bb5 Db6 Bb5 Eb6 Bb5 Db6 G5', 'Ab5 C6 Eb6 C6 Ab5 Db6 F6 Db6', 'Gb5 C6 Eb6 C6 Gb5 C6 Bb5 Ab5']
for k, text in enumerate(WATER):
    RH.lay(81 + k, runs(text, 0.5), v, phrase=f'quay{k // 4}')
RH.lay(89, ev(M1), v, phrase='quay_a')
RH.lay(93, ev('Db5:1 Eb5:.5 C5:.5 Db5:.5 F5:1 r:.5 | Eb5:1 F5:.5 Db5:.5 Eb5:.5 Ab5:1 r:.5 | F5:.5 Gb5:.5 E5:.5 F5:.5 Ab5:.5 Bb5:.5 G5:.5 Ab5:.5 | C6:1.5 Bb5:.5 Ab5:2'), v, phrase='quay_b')
SWEEP = ['Bb3 Db4 F4 Ab4 C5 F5 Ab5 F5 C5 Ab4 F4 Db4', 'Ab3 Db4 F4 Ab4 C5 F5 Ab5 F5 C5 Ab4 F4 Db4', 'Bb3 Db4 F4 Gb4 Bb4 Db5 F5 Db5 Bb4 Gb4 F4 Db4', 'Ab3 C4 Eb4 F4 Ab4 C5 Eb5 C5 Ab4 F4 Eb4 C4',
         'Bb3 Db4 F4 Gb4 Bb4 Db5 F5 Db5 Bb4 Gb4 F4 Db4', 'Ab3 Db4 F4 Ab4 Db5 F5 Ab5 F5 Db5 Ab4 F4 Db4', 'Bb3 Db4 F4 Bb4 Db5 F5 Bb5 F5 Db5 Bb4 F4 Db4', 'A#3 C#4 E4 F#4 A#4 C#5 E5 F#5 A#5 F#5 E5 C#5']
for k, text in enumerate(SWEEP):
    RH.lay(97 + k, runs(text, 1 / 3), v, phrase=f'quay_c{k // 4}')

# climb
v = curve((105, 74), (108, 90), (110, 98), (112.9, 112))
RH.lay(105, octaves(ev('C#5:1.5 D5:.5 B4:1 C#5:1 | D5:1.5 E5:.5 C5:1 D5:1 | E5:1 F#5:.5 D5:.5 E5:.5 A#5:1 r:.5 | G5:1 A5:.5 F#5:.5 G5:.5 C#6:1 r:.5')), v, phrase='climb1')
RH.lay(109, octaves(ev('B4:.5 C5:.5 A#4:.5 B4:.5 E5:.5 F#5:.5 D5:.5 E5:.5 | F#5:.5 G5:.5 E5:.5 F#5:.5 B5:.5 C#6:.5 A5:.5 B5:.5')), v, phrase='climb2')
RH.lay(111, runs('C#5 D5 B4 C#5 E5 F#5 D5 E5 G5 A5 F#5 G5 A#5 B5 G5 A#5 | C#6 D6 B5 C#6 G5 A#5 E5 G5 C#5 E5 G5 A#5 C#6 D6 E6 F6'), v, accents=beat4, phrase='climb3')

# fling: a tritone up
v = curve((113, 104), (116, 108), (120, 114), (121, 104), (126, 118), (127, 96), (128, 102), (130.9, 116))
for bar, run in ((116, 'C#5 D5 E5 F#5'), (124, 'G5 A#5 C#6 E6'), (134, 'G5 Ab5 Bb5 C6'), (142, 'Db6 E6 G6 Bb6')):
    RH.lay(bar, runs(run, .25, beat=4), curve((113, 94), (142, 98)), phrase=f'lead{bar}')
for bar, text, ph in ((113, M1R, 'fling1'), (117, M2, 'fling2'), (121, M3R, 'fling3'), (125, 'Ab5:1 G5:.5 F5:.5 Ab5:1 C6:1 | Db6:1.5 C6:.5 Bb5:1 F5:1.5', 'fling4')):
    x = octaves(ev(text), chord=True, bar=bar, tr=6, avoid=under_fling)
    RH.lay(bar, broken(x, 8, 12) if ph == 'fling2' else x, v, tr=6, phrase=ph)
RH.lay(128, octaves(ev('E5:1 F5:.5 Db5:.5 E5:1 G5:1 | Bb5:1 C6:.5 Ab5:.5 Bb5:1 Db6:1')), v, phrase='fling5')
RH.lay(130, runs('C6 Db6 Bb5 C6 G5 Bb5 E5 G5 Db5 E5 G5 Bb5 Db6 E6 G5 Bb5'), v, accents=beat4, phrase='fling5')

# wing: home, with the octave above
v = curve((131, 108), (134, 110), (138, 116), (139, 108), (144, 120), (147, 122), (148.9, 108))
for bar, text, ph in ((131, M1R, 'wing1'), (135, M2, 'wing2'), (139, M3R, 'wing3'), (143, 'Ab5:1 G5:.5 F5:.5 Ab5:1 C6:1 | Db6:1.5 C6:.5 Bb5:1 F5:1', 'wing4')):
    x = octaves(ev(text), below=False, chord=True, bar=bar)
    RH.lay(bar, broken(x, 8, 12) if ph == 'wing2' else x, v, phrase=ph)
RH.lay(145, octaves(ev('Bb5:1.5 C6:.5 Db6:2 | C6:1 Db6:.5 Bb5:.5 C6:.5 E6:1.5 | F6:1.5 F6:1.5 F6:1 | F6:3 r:1'), chord=True, bar=145), v, phrase='wing5')

# knot
v = curve((149, 112), (152, 112), (153, 116), (153.9, 60), (154, 54), (155.5, 50), (157, 42))
RH.lay(149, runs('Db6 Bb5 Gb5 Db5 Bb5 Gb5 Db5 Bb4 Gb5 Db5 Bb4 Gb4 Bb4 Db5 Gb5 Bb5 | C6 Ab5 F5 C5 Ab5 F5 C5 Ab4 F5 C5 Ab4 F4 Ab4 C5 F5 Ab5'), v, accents=beat4, phrase='knot1')
RH.lay(151, octaves(ev('C6:1.5 Db6:.5 Bb5:1 C6:1 | C5:1 Db5:.5 Bb4:.5 C5:.5 E5:1.5 | F5:2 r:2')), v, phrase='knot2')
RH.lay(154, ev('C4:1.5 Db4:.5 Bb3:1 C4:.5 Bb4:2 Ab4:.5 F4:1.5 r:.5 | F4:1.5 Gb4:.5 E4:1.75 r:.25 | F4:8'), v, phrase='knot3')

# ---------------------------------------------------------------- piano, left hand
v = curve((1, 42), (7, 52), (8.5, 44), (9, 46), (14, 60), (15, 46), (17, 42))
for bar, text in {
    1: 'F2:4,1 C3:3,2 Ab3:1.5,3.5', 2: 'Db2:4,1 Ab2:3,2 F3:1.5,3.5', 3: 'Eb2:4,1 Bb2:3,2 Eb3:1.5,3.5', 4: 'C2:4,1 C3:3,2 Eb3:1.5,3.5',
    5: 'Bb1:4,1 Bb2:3,2 F3:2,3 Ab3:.5,4.5', 6: 'Eb2:4,1 Bb2:3,2 G3:2,3 Bb3:.5,4.5', 7: 'Ab2:2,1 C3:1,2 Db2:2,3 Ab2:1,4', 8: 'C2:4,1 G2:3,2 F3:1,2 E3:2,3',
    15: 'Gb2:4,1 Db3:3,2 Bb3:2,3 F4:1,4', 16: 'C2:4,1 G2:3.5,1.5 E3:3,2 Bb3:2.5,2.5',
}.items():
    for tok in text.split():
        p_, r = tok.split(':')
        d, bt = map(float, r.split(','))
        piano_lh.note(bar, bt, p_, d, velocity=round(v(bar + (bt - 1) / 4)))
for bar, text in {
    9: 'F2 C3 F3 Ab3 C4 Ab3 F3 C3', 10: 'Db2 Ab2 F3 Ab3 C4 Ab3 F3 Ab2', 11: 'Bb1 F2 Db3 F3 Ab3 C4 Ab3 F3', 12: 'Eb2 Bb2 G3 Bb3 E2 Db3 G3 Bb3',
    13: 'F2 C3 Ab3 C4 Eb2 C3 Ab3 C4', 14: 'Gb2 Db3 Bb3 Db4 F4 Db4 Bb3 Db3',
}.items():
    LH.lay(bar, runs(text, 0.5), v, accents=lambda off: 6 if off % 4 == 0 else 0)

# road: the hammer, then rising octaves
v = curve((17, 56), (24, 70), (28, 88), (32.9, 100))
for bar in range(17, 25):
    top = {17: 'C3', 18: 'C3', 19: 'Db3', 20: 'Ab2', 21: 'Db3', 22: 'Bb2', 23: 'Db3', 24: 'E3'}[bar]
    for bt, p_, d in ((1, 'F2', 1.25), (2.5, top, 1.25), (4, 'F2' if bar % 2 else top, 0.9)):
        piano_lh.note(bar, bt, p_, d, velocity=round(v(bar)))
for bar, r in ((25, 'Bb1'), (26, 'Db2'), (27, 'Eb2'), (28, 'E2'), (29, 'C2'), (30, 'C2'), (31, 'C2'), (32, 'C2')):
    for bt, d in ((1, 1.0), (2.5, .75), (3.5, 1.0)) if bar < 31 else ((1, .5), (1.75, .5), (2.5, .5), (3, .5), (3.75, .5), (4.5, .5)):
        piano_lh.chord(bar, bt, [P(r), P(r) + 12], d, velocity=round(v(bar + (bt - 1) / 4)))


def melody_between(bar, a, b):
    """The right hand's pitches sounding between two beats of a bar."""
    lo, hi = (bar - 1) * 4 + a - 1, (bar - 1) * 4 + b - 1
    return [n['pitch'] for n in piano.track['notes'] if n['on'] < hi - 1e-6 and n['on'] + n['duration'] > lo + 1e-6]


def spans(first, last):
    """(bar, beat, symbol, beats) of the harmony from bar `first` to `last`, cut at bar lines."""
    out = []
    for bar in range(first, last + 1):
        marks = [1.0] + [float(bt) for b_, bt, _, _ in song.changes() if b_ == bar and bt > 1]
        for k, m in enumerate(marks):
            out.append((bar, m, song.chord_at(bar, m), (marks[k + 1] if k + 1 < len(marks) else 5.0) - m))
    return out


def soft(symbol, plain=True):
    """The chord as the parts between tune and bass hold it: the flat ninth is left to the tune, and a major seventh
    chord is its upper triad (the bass has the root), so that nobody rubs root against seventh."""
    s = symbol.replace('b9', '').replace('m9', 'm7')
    m = re.match(r'([A-G][#b]?)maj[79]', s)
    if plain and m:
        return 'C C# D Eb E F F# G Ab A Bb B'.split()[(P(m[1] + '4') + 4) % 12] + 'm'
    return s


def voiced(first, last, voices, low, high, head=2, others=None, start=None):
    """The harmony voiced under the right hand and clear of `others` (parts written before)."""
    sp, ag, ce = spans(first, last), [], []
    for bar, m, _, d in sp:
        ms = melody_between(bar, m, m + d)
        lo, hi = (bar - 1) * 4 + m - 1, (bar - 1) * 4 + m + d - 1
        more = [n['pitch'] for o in others or [] for n in o.track['notes'] if n['on'] < hi - 1e-6 and n['on'] + n['duration'] > lo + 1e-6]
        ag.append(ms + more)
        ce.append(max(low + 12, min(high, min(ms) - head)) if ms else high)
    return list(zip(sp, voice_lead([soft(s) for _, _, s, _ in sp], voices, low, high, start=start, against=ag, ceilings=ce, thin=True)))


# the comping hand of the drops: the low note and the upper pair apart, in threes
COMP = {
    'a': [(0, 'A', .5), (0.75, 'U', .5), (1.5, 'L', .75), (2.5, 'U', .5), (3.25, 'L', .5)],
    'b': [(0, 'L', .75), (0.75, 'U', .5), (1.5, 'U', .5), (2.5, 'A', .75), (3.5, 'U', .4)],
    'c': [(0, 'A', .75), (1.5, 'U', .5), (2.25, 'L', .25), (2.5, 'U', .5), (3.25, 'U', .5)],
    'd': [(0, 'L', .5), (0.5, 'U', .4), (1.5, 'A', .5), (2.5, 'U', .75), (3.5, 'L', .4)],
}


def comp(first, last, order, v, low=43, high=62, voices=3):
    vs = voiced(first, last, voices, low, high)
    for bar in range(first, last + 1):
        here = [(s, x) for s, x in vs if s[0] == bar]
        for off, kind, d in COMP[order[(bar - first) % len(order)]]:
            s, x = [h for h in here if h[0][1] <= off + 1][-1]
            ps = {'A': x, 'L': x[:1], 'U': x[1:]}[kind]
            piano_lh.chord(bar, off + 1, ps, min(d, s[1] + s[3] - 1 - off), velocity=round(v(bar + off / 4) + (4 if off == 0 else 0)))


def rolling(first, last, v, low=43, high=62):
    """The left hand in broken sixteenths, the low note on the hammer's strokes."""
    vs = voiced(first, last, 3, low, high)
    for bar in range(first, last + 1):
        here = [(s, x) for s, x in vs if s[0] == bar]
        for k in range(16):
            s, x = [h for h in here if h[0][1] <= k / 4 + 1][-1]
            i = (0, 2, 1, 2, 1, 2, 0, 2, 1, 2, 1, 2, 0, 2, 1, 2)[k] if bar % 2 else (0, 1, 2, 1, 2, 1, 0, 1, 2, 1, 2, 1, 0, 1, 2, 1)[k]
            piano_lh.note(bar, 1 + k / 4, x[min(i, len(x) - 1)], .25, velocity=round(v(bar + k / 16) + (8 if k in (0, 6, 12) else -6)))


comp(33, 48, 'abacabdc', curve((33, 80), (40, 88), (41, 80), (46, 92), (48, 84)))
comp(49, 62, 'dbdcdbac', curve((49, 80), (56, 88), (57, 82), (62, 94)))
for bar, bt, ps, d in ((63, 1, 'C2 C3', 1.5), (63, 2.5, 'F2 C3', 1), (63, 3.5, 'G2 C3', 1), (64, 1, 'C2 C3', 1.5), (64, 2.5, 'Bb1 Bb2', 1), (64, 3.5, 'Db2 Db3', 1)):
    piano_lh.chord(bar, bt, [P(x) for x in ps.split()], d, velocity=98)

# steamroller: the theme's low octave
for k, (tr, roll_, last) in enumerate(((-12, 'Db2 Ab2 Db3 F3 Ab3 F3 Db3 Ab2', 'Db2'), (-16, 'A1 E2 A2 C#3 E3 C#3 A2 E2', 'A1'), (-8, 'F2 C3 F3 A3 C4 A3 F3 C3', 'F2'))):
    LH.lay(65 + 4 * k, ev(AUG)[:4], (98, 96, 100)[k], tr=tr)
    LH.lay(67 + 4 * k, runs(roll_ + ' ' + roll_), curve((67 + 4 * k, 72 + 4 * k), (67.9 + 4 * k, 88 + 4 * k)), accents=lambda off: 10 if off in (0, 1.5, 3) else 0)
    LH.lay(68 + 4 * k, runs(' '.join(roll_.split()[:5]) + ' ' + ' '.join(roll_.split()[3:6]), .5), (84, 86, 96)[k], accents=lambda off: 8 if off in (0, 1.5, 3) else 0)
for bar, ps in ((77, 'Bb2 F3 Db4'), (78, 'Eb2 Bb2 Gb3'), (79, 'Ab2 Eb3 Gb3'), (80, 'Ab2 Eb3 Gb3')):
    for k, x in enumerate(ps.split()):
        piano_lh.note(bar, 1 + k * 0.5, x, 4 - k * 0.5, velocity=round(curve((77, 84), (80, 58))(bar)))

# quay
v = curve((81, 44), (88, 50), (89, 48), (95, 60), (97, 58), (104, 84))
for bar, text in {
    81: 'Db2 Ab2 F3 Eb3', 82: 'Gb2 Db3 F3 Db3', 83: 'Eb2 Bb2 F3 Bb3', 84: 'C3 Eb3 Ab3 Eb3', 85: 'Bb2 F3 Ab3 F3', 86: 'G2 Db3 Eb3 Bb2', 87: 'Ab2 Eb3 F2 Db3', 88: 'Ab2 Eb3 Gb3 C3',
}.items():
    for k, x in enumerate(text.split()):
        piano_lh.note(bar, 1 + k, x, 4 - k if bar != 87 else 2 - k % 2, velocity=round(v(bar) + (4 if k == 0 else 0)))
for bar, text in {
    89: 'Db2 Ab2 F3 Ab3 C4 Ab3 F3 Ab2', 90: 'Gb2 Db3 F3 Ab3 Bb3 Ab3 F3 Db3', 91: 'Eb2 Bb2 Gb3 Bb3 Db4 Bb3 Gb3 Bb2', 92: 'Eb2 Bb2 Db3 Ab3 Db4 G3 Db3 Bb2',
    93: 'Ab2 Eb3 Gb3 Db4 Gb3 Eb3 Gb3 Eb3', 94: 'Ab2 Eb3 Gb3 B3 Gb3 Eb3 B2 Eb3', 95: 'Gb2 Db3 F3 Bb3 Db4 Bb3 F3 Db3', 96: 'Ab2 Eb3 Gb3 Db4 Ab2 Eb3 Gb3 C4',
}.items():
    LH.lay(bar, runs(text, 0.5), v, accents=lambda off: 5 if off % 4 == 0 else 0)
for bar, a, b_ in ((97, 'Bb1', 'F2'), (98, 'Ab1', 'Eb2'), (99, 'Gb1', 'Db2'), (100, 'F1', 'C2'), (101, 'Eb2', 'Bb2'), (102, 'F1', 'Db2'), (103, 'Gb1', 'Db2'), (104, 'F#1', 'C#2')):
    piano_lh.note(bar, 1, a, 4, velocity=round(v(bar)))
    piano_lh.note(bar, 2, b_, 3, velocity=round(v(bar) - 8))
    piano_lh.note(bar, 3, P(a) + 12 if P(a) < 36 else P(a) + 7 + 12, 2, velocity=round(v(bar) - 6))

# climb: the pedal
v = curve((105, 74), (112.9, 104))
for bar in range(105, 113):
    for bt, d in ((1, 1.0), (2.5, .75), (3.5, 1.0)) if bar < 109 else ((1, .5), (1.75, .5), (2.5, .5), (3, .5), (3.75, .5), (4.5, .5)):
        piano_lh.chord(bar, bt, [P('F#1'), P('F#2')], d, velocity=round(v(bar + (bt - 1) / 4)))

comp(113, 120, 'bacdbdac', curve((113, 86), (120, 94)), low=43, high=64)
rolling(121, 126, curve((121, 80), (126, 96)), low=43, high=64)
for bar in range(127, 131):
    for bt, d in ((1, 1.25), (2.5, .75), (3.5, 1.25)):
        piano_lh.chord(bar, bt, [P('C2'), P('C3')], d, velocity=94 + 3 * (bar - 127))
comp(131, 138, 'acbdabcd', curve((131, 90), (138, 98)), low=43, high=64)
rolling(139, 145, curve((139, 84), (145, 102)), low=43, high=64)
for bar, bt, ps, d in ((146, 1, 'C2 C3', 1.25), (146, 2.5, 'Bb1 Bb2', .75), (146, 3.5, 'C2 C3', 1.25)):
    piano_lh.chord(bar, bt, [P(x) for x in ps.split()], d, velocity=106)
# the arrival: the left hand sweeps the whole keyboard under the held top note
LH.lay(147, runs('F1 F2 C3 F3 Ab3 C4 F4 C4 Ab3 F3 C3 Ab2 F2 Ab2 C3 F3 | Ab3 C4 F4 Ab4 F4 C4 Ab3 F3 C3 Ab2 F2 C3 F2 C2 Ab1 G1'), curve((147, 98), (147.5, 78), (148, 80), (148.9, 98)), accents=lambda off: 6 if off % 1 == 0 else -4)

# knot
for bar, bt, ps, d in ((149, 1, 'F1 F2', 1.5), (149, 2.5, 'Gb2 Db3', .75), (149, 3.5, 'Bb2 Gb3', 1), (150, 1, 'F1 F2', 1.5), (150, 2.5, 'C3 Ab3', .75), (150, 3.5, 'C3 F3', 1),
                       (151, 1, 'Db2 Db3', 1.5), (151, 3, 'Eb2 Eb3', 1.5), (152, 1, 'C2 C3', 1), (152, 2, 'C2 C3', .5), (152, 2.5, 'Bb1 Bb2', .5), (152, 3, 'C2 C3', .5), (152, 3.5, 'C2 C3', 1.25), (153, 1, 'F1 F2 C3', 4)):
    piano_lh.chord(bar, bt, [P(x) for x in ps.split()], d, velocity=104)
for bar, bt, p_, d, vel in ((154, 1, 'F2', 4, 44), (154, 2, 'C3', 3, 38), (155, 1, 'Db2', 4, 44), (155, 2, 'Ab2', 3, 36), (155, 3.5, 'F3', 1.5, 36),
                            (156, 1, 'Gb2', 2, 46), (156, 1.5, 'Db3', 1.5, 38), (156, 2, 'Bb3', 1, 38), (156, 3, 'C2', 2, 42), (156, 3.5, 'G2', 1.5, 34), (156, 4, 'Bb2', 1, 34),
                            (157, 1, 'F1', 8, 42), (157, 1.5, 'C3', 7.5, 32), (157, 2, 'Ab3', 7, 32), (157, 3, 'C4', 6, 28)):
    piano_lh.note(bar, bt, p_, d, velocity=vel)

# ---------------------------------------------------------------- the second tune
VC.lay(81, ev(S1), curve((81, 62), (84, 76), (85, 68)), tr=-12, phrase='s1')
VC.lay(85, ev(S2), curve((85, 70), (87.5, 82), (88.9, 62)), tr=-12, phrase='s2')
VN.lay(97, ev('F5:3 Ab5:1 | C6:2 Db6:1 C6:1 | Bb5:3 C6:1 | Eb6:2 C6:1 Bb5:1'), curve((97, 82), (100, 98)), phrase='s3')
VN.lay(101, ev('Gb5:2 Bb5:2 | Ab5:2 Db6:2 | Eb6:1 Db6:3 | C#6:2 E6:2'), curve((101, 84), (104.9, 112)), phrase='s4')
v = curve((113, 92), (116, 100), (120, 96), (122, 104), (126, 108))
for bar, text in FLING_S:
    VN.lay(bar, ev(text), v, tr=6, phrase=f's_f{bar}')
VN.lay(127, ev('G5:1.5 F#5:.5 E5:1 B4:1 | Bb4:2 C5:2 | E5:2 G5:2 | Bb5:2 Db6:2'), curve((127, 100), (130.9, 116)), phrase='s_turn')

# ---------------------------------------------------------------- sub
ROOT = {'F': 29, 'E': 28, 'Gb': 30, 'F#': 30, 'G': 31, 'Ab': 32, 'A': 33, 'Bb': 34, 'A#': 34, 'B': 35, 'C': 36, 'C#': 37, 'Db': 37, 'D': 38, 'Eb': 39}


def bass_root(symbol):
    s = symbol.split('/')[-1] if '/' in symbol else symbol
    return ROOT[s[:2] if len(s) > 1 and s[1] in '#b' else s[:1]]


# ================================================================ the arrangement
violas = song.part('violas', 'harmony', 'vsco_strings 0:41')
cellos = song.part('cellos', 'harmony', 'vsco_strings 0:42')
basses = song.part('basses', 'harmony', 'vsco_extra 0:43')
spicc = song.part('spicc', 'rhythm', 'vsco 0:45')
trem = song.part('trem', 'texture', 'vsco_strings 0:44')
timpani = song.part('timpani', 'accent', 'vcsl 0:47')
pad = song.part('pad', 'texture', engine='surge', surge={'preset': PAD}, keys=(36, 96))
pluck = song.part('pluck', 'texture', engine='surge', surge={'preset': PLUCK}, keys=(48, 96))
reese = song.part('reese', 'bass', engine='surge', surge={'preset': REESE, 'glide_ms': 45}, keys=(24, 72))
roller = song.part('roller', 'bass', engine='surge', surge={'preset': ROLLER, 'glide_ms': 60}, keys=(24, 72))
kit = song.part('kit', 'drums', 'rusty 0:0', drums=True)
punch = song.part('punch', 'drums', engine='drum_synth', kit={'style': '909', 'tune': 0, 'decay': 0.8}, drums=True)
tin = song.part('tin', 'drums', 'vcsl_world 128:25', drums=True)
swell = song.part('swell', 'effect', 'rusty 0:0', drums=True, reverse=True)
riser = song.part('riser', 'effect', engine='noise')
boom = song.part('boom', 'effect', engine='noise')
VA, VCS, CB, SP, TR = Hand(violas), Hand(cellos), Hand(basses), Hand(spicc), Hand(trem)


def tones(symbol, low, n, high=127):
    """The first `n` chord tones from `low` upward."""
    pcs = chord_of(symbol)['pcs']
    return [q for q in range(low, high + 1) if q % 12 in pcs][:n]


# ---------------------------------------------------------------- strings
VC.lay(9, ev(S3), curve((9, 44), (10, 54), (11, 48), (12.9, 58)), tr=-12, phrase='s_d1')
VC.lay(13, ev('C5:2 Eb5:2 | F5:2 Db5:2 | Bb4:2 Db5:2 | C5:2 Bb4:1.5 r:.5'), curve((13, 54), (14, 66), (16.9, 38)), tr=-12, phrase='s_d2')
VC.lay(155, ev('F4:2 Ab4:2 | Bb4:2 G4:2 | Ab4:8'), curve((155, 44), (156.4, 50), (158.9, 34)), tr=-12, phrase='s_end')

# the road: tremolo under the rising knot
TR.lay(25, ev('F4+Db5:4 | Ab4+F5:4 | Bb4+G5:4 | Db5+Bb5:4 | C5+Ab5:4 | C5+Ab5:4 | Bb4+F5:4 | Bb4+E5:3'), curve((25, 44), (28, 78), (29, 64), (32.9, 104)))


def sustain(held, now, v, longest):
    """Common tones stay down over a change of chord (up to `longest` beats); the others move."""
    for key in list(held):
        part, bar, m, d = held[key]
        if key in now and now[key][3] + d <= longest:
            held[key] = (part, bar, m, d + now[key][3])
            del now[key]
        else:
            part.note(bar, m, key[1], d, velocity=round(v(bar + (m - 1) / 4)))
            del held[key]
    held.update(now)


def bed(first, last, v, low=48, high=67, voices=3, who=((cellos, 1), (violas, 2)), others=(), start=None, rebow=2, plain=True):
    """Sustained harmony for the low strings, voice-led, a chord held over the bar line where it stays."""
    merged = []
    for bar, m, s, d in spans(first, last):
        if merged and merged[-1][2] == s and merged[-1][3] < 4 * rebow:
            merged[-1][3] += d
        else:
            merged.append([bar, m, s, d])
    ag = []
    for bar, m, _, d in merged:
        lo, hi = (bar - 1) * 4 + m - 1, (bar - 1) * 4 + m - 1 + d
        ag.append([n['pitch'] for o in (piano, *others) for n in o.track['notes'] if n['on'] < hi - 1e-6 and n['on'] + n['duration'] > lo + 1e-6 and n['duration'] >= .5])
    vs = voice_lead([soft(s, plain) for _, _, s, _ in merged], voices, low, high, against=ag, start=start, thin=True)
    held = {}
    for (bar, m, _, d), x in zip(merged, vs):
        k, now = 0, {}
        for part, n in who:
            for p in x[k:k + n]:
                now[part.track['id'], p] = (part, bar, m, d)
            k += n
        sustain(held, now, v, 8 if rebow == 2 else 16)
    sustain(held, {}, v, 0)


for bar, text in ((36, 'r:2 G4:.5 Ab4:.5 F4:.5 G4:.5 | F5:2.5 r:1.5'), (40, 'r:2 Bb4:.5 C5:.5 Ab4:.5 Bb4:.5 | Ab5:2.5 r:1.5'), (44, 'r:2 Db5:.5 Eb5:.5 C5:.5 Db5:.5 | C6:2.5 r:1.5')):
    VN.lay(bar, ev(text), curve((36, 88), (37, 96), (41, 100), (45.6, 106)), phrase=f'echo{bar}')
bed(41, 48, curve((41, 62), (46, 84), (48.9, 70)))

# the nettles: a long line of its own under the filigree, and the knot in each breath of the piano
VN.lay(49, ev('Db5:3 C5:1 | Bb4:3 G4:1 | C5:3 Bb4:1 | Ab4:2 C5:.5 Db5:.5 Bb4:.5 C5:.5'), curve((49, 80), (52, 92), (52.9, 100)), phrase='n1')
VN.lay(53, ev('F5:3 Db5:1 | E5:2 Db5:1 Bb4:1 | Ab4:3 C5:1 | Eb5:2 C5:.5 Db5:.5 Bb4:.5 C5:.5'), curve((53, 86), (56, 96), (56.9, 102)), phrase='n2')
VN.lay(57, ev('F5:3 Db5:1 | Ab4:2 B4:2 | Bb4:3 Eb5:1 | Db5:2 E5:.5 F5:.5 Db5:.5 E5:.5'), curve((57, 90), (60.9, 106)), phrase='n3')
VN.lay(61, ev('Ab5:3 F5:1 | Bb5:3 F5:1 | F5:2 G5:2 | E5:2 Db5:2'), curve((61, 100), (62, 110), (64.9, 104)), phrase='n4')
bed(53, 64, curve((53, 60), (56, 74), (57, 68), (62, 92), (64.9, 84)), others=(violins,))

# the steamroller: the furrow, one voice moving by one semitone at each turn
FURROW = {65: ('F4 Ab4', 'C5', 2), 67: ('F4 Ab4', 'Db5', 2), 69: ('E4 G#4', 'C#5', 2), 71: ('E4 A4', 'C#5', 2), 73: ('A4 C5', 'E5', 2), 75: ('A4 C5', 'E5', 2),
          77: ('Ab4 Db5', 'F5', 1), 78: ('Gb4 Db5', 'Eb5', 1), 79: ('Gb4 Db5', 'Eb5', 1), 80: ('Gb4 C5', 'Eb5', 1)}
v = curve((65, 74), (72, 88), (76, 100), (77, 84), (80.9, 50))
for bar, (lower, top, n) in FURROW.items():
    for x in lower.split():
        violas.note(bar, 1, x, 4 * n, velocity=round(v(bar)))
    violins.note(bar, 1, top, 4 * n, velocity=round(v(bar)), phrase='furrow')
for k, (text, tr) in enumerate(((AUG, -12), (AUG, -16), (AUG3, -8))):
    VCS.lay(65 + 4 * k, ev(text), curve((65, 88), (76, 104)), tr=tr, phrase=f'steamc{k}')
VCS.lay(77, ev('Bb2:4 | Eb3:4 | Ab2:8'), curve((77, 84), (80.9, 48)))

# the quay
bed(89, 96, curve((89, 44), (95, 66), (96.9, 56)), low=46, high=63, plain=False)
bed(97, 104, curve((97, 62), (103, 92), (104.9, 96)), low=53, high=72, voices=2, who=((violas, 2),), others=(violins,), plain=False)
VCS.lay(97, ev('Db4:3 Bb3:1 | Ab3:2 F3:2 | Db4:2 Bb3:2 | C4:2 Eb4:2 | Db4:2 Bb3:2 | Ab3:2 F3:1 Ab3:1 | Bb3:2 Db4:2 | C#4:2 A#3:2'), curve((97, 66), (103, 92), (104.9, 100)), phrase='tenor')
for bar, p_ in ((97, 'Bb1'), (98, 'Ab1'), (99, 'Gb1'), (100, 'F1'), (101, 'Eb2'), (102, 'F2'), (103, 'Gb1'), (104, 'F#1')):
    basses.note(bar, 1, p_, 4, velocity=round(curve((97, 60), (104, 92))(bar)))

# the climb
TR.lay(105, ev('A#4+C#5:4 | B4+D5:4 | C#5+E5:4 | E5+G5:4 | E5+B5:4 | E5+B5:4 | G5+A#5:4 | A#5+C#6:2'), curve((105, 56), (108, 80), (112.4, 112)))
basses.note(105, 1, 'F#1', 16, velocity=74)
basses.note(109, 1, 'F#1', 14, velocity=88)
VCS.lay(105, ev('C#3+F#3:4 | D3+G3:4 | C#3+F#3:4 | E3+G3:4 | E3+B3:4 | E3+B3:4 | E3+A#3:4 | G3+C#4:2'), curve((105, 62), (112.4, 104)))

# the fling and the wing
bed(113, 126, curve((113, 68), (118, 78), (121, 74), (126, 96)), low=49, high=68, others=(violins,))
VA.lay(127, ev('E4+G4:4 | E4+G4:4 | E4+Bb4:4 | G4+Db5:4'), curve((127, 80), (130.9, 104)))
VCS.lay(127, ev('C3:4 | C3:4 | C3:4 | C3:3.5'), curve((127, 80), (130.9, 104)))
v = curve((131, 100), (134, 104), (138, 110), (139, 102), (144, 118), (147, 120), (148.9, 106))
for bar, text, ph in ((131, M1, 'vw1'), (135, M2, 'vw2'), (139, M3, 'vw3'), (143, 'Ab5:1 G5:.5 F5:.5 Ab5:1 C6:1 | Db6:1.5 C6:.5 Bb5:1 F5:1', 'vw4'), (145, 'Bb5:1.5 C6:.5 Db6:2 | C6:1 Db6:.5 Bb5:.5 C6:.5 E6:1.5 | F6:6 r:2', 'vw5')):
    VN.lay(bar, ev(text), v, phrase=ph)
for bar, text in ((131, S1), (135, S2), (139, S3), (143, 'C5:2 Eb5:2 | F5:2 Db5:2 | Db5:2 Bb4:2 | Bb4:2 G4:2 | Ab4:6 r:2')):
    VCS.lay(bar, ev(text), curve((131, 92), (138, 102), (144, 112), (148, 104)), tr=-12, phrase=f'cw{bar}')
bed(131, 146, curve((131, 82), (138, 92), (144, 104)), low=53, high=68, voices=2, who=((violas, 2),), others=(violins, cellos))
VA.lay(147, ev('C4+Ab4:6'), 100)

# the coda
VN.lay(149, ev('Bb5:4 | C6:4 | C6:1.5 Db6:.5 Bb5:1 C6:1 | C5:1 Db5:.5 Bb4:.5 C5:.5 E5:1.5 | F5:3 r:1'), curve((149, 108), (153, 116)), phrase='vk')
VA.lay(149, ev('Db4+Gb4:4 | C4+Ab4:4 | C5:1.5 Db5:.5 Bb4:1 C5:1 | C4:1 Db4:.5 Bb3:.5 C4:.5 E4:1.5 | F4:3 r:1'), curve((149, 100), (153, 112)))
VCS.lay(149, ev('F2+Bb3:4 | F2+C4:4 | C4:1.5 Db4:.5 Bb3:1 C4:1 | C3:1 Db3:.5 Bb2:.5 C3:.5 E3:1.5 | F3:3 r:1'), curve((149, 100), (153, 112)))
for bar, bt, p_, d in ((149, 1, 'F1', 8), (151, 1, 'Db2', 2), (151, 3, 'Eb2', 2), (152, 1, 'C2', 4), (153, 1, 'F1', 3)):
    basses.note(bar, bt, p_, d, velocity=100)
basses.note(157, 1, 'F1', 8, velocity=34)

# ---------------------------------------------------------------- short bows: the gull's flap, the hammer
def flap(bar, low, v, offs=(2.5, 2.75, 3.25, 3.5), down=False):
    sym = song.chord_at(bar, 3)
    t = tones(sym, low, len(offs))
    for o, p_ in zip(offs, reversed(t) if down else t):
        spicc.note(bar, o + 1, p_, .25, velocity=v + (6 if o % .5 == 0 else 0))


for bar, low, vel in ((20, 60, 54), (22, 62, 60), (24, 64, 68)):
    flap(bar, low, vel)
for bar in range(25, 29):
    for o in (0, 1.5, 3):
        for p_ in tones(song.chord_at(bar, 1 + o), 55 + 2 * (bar - 25), 2):
            spicc.note(bar, 1 + o, p_, .5, velocity=70 + 5 * (bar - 25) + (6 if o == 0 else 0))
for bar in range(29, 33):
    step = .5 if bar < 31 else .25
    for k in range(int(4 / step)):
        t = tones(song.chord_at(bar, 1), 60, 4)
        spicc.note(bar, 1 + k * step, t[(0, 1, 2, 1, 3, 1, 2, 1)[k % 8]], step, velocity=round(curve((29, 72), (32.9, 108))(bar + k * step / 4)) + (6 if hammer(k * step) > 0 else -4))
for bar, low, vel in ((34, 65, 86), (38, 62, 90)):
    flap(bar, low, vel)
for bar in range(41, 48):
    if bar in (42, 46):
        flap(bar, 65, 96)
    else:
        for o in (.75, 1.5, 2.5):
            for p_ in tones(song.chord_at(bar, 1 + o), 60, 2):
                spicc.note(bar, 1 + o, p_, .25, velocity=84 + (6 if o == 1.5 else 0))
for bar in (50, 51, 54, 55):
    flap(bar, 58, 88, offs=(1.5, 1.75, 2.5, 2.75))
for bar in (57, 58, 59, 61, 62):
    for o in (0, .75, 1.5, 2.25, 3):
        for p_ in tones(song.chord_at(bar, 1), 58 + (bar - 57), 2):
            spicc.note(bar, 1 + o, p_, .25, velocity=88 + 2 * (bar - 57) + (6 if o == 0 else 0))
flap(60, 61, 98, offs=(0, .75, 1.5))
for bar in (63, 64):
    for k in range(16 if bar == 63 else 14):
        t = tones(song.chord_at(bar, 1), 60, 4)
        spicc.note(bar, 1 + k * .25, t[(0, 2, 1, 3)[k % 4]], .25, velocity=88 + k // 2 + 4 * (bar - 63) + (6 if k % 4 == 0 else 0))
# the roller: low heavy eighths, three, three and two
for bar in range(65, 77):
    s = song.chord_at(bar, 1)
    lo = tones(s, 48, 3)
    seq = (0, 1, 0, 0, 2, 0, 0, 1) if bar % 2 else (0, 2, 0, 0, 1, 0, 2, 1)
    for k in range(8):
        spicc.note(bar, 1 + k * .5, lo[seq[k]] - (12 if seq[k] == 0 and lo[0] > 47 and lo[0] - 12 >= 36 else 0), .5, velocity=round(curve((65, 82), (76.9, 104))(bar + k / 8)) + (10 if k in (0, 3, 6) else -8))
for bar in range(107, 113):
    step = .5 if bar < 109 else .25
    for k in range(int((4 if bar < 112 else 2) / step)):
        t = tones(song.chord_at(bar, 1), 58 + (bar - 107), 4)
        spicc.note(bar, 1 + k * step, t[(0, 1, 2, 1, 3, 2, 1, 2)[k % 8]], step, velocity=round(curve((107, 66), (112.5, 110))(bar + k * step / 4)) + (6 if hammer(k * step) > 0 else -4))
for bar in range(113, 121):
    for o in ((0, .75, 1.5, 2.5, 3.25) if bar % 2 else (.75, 1.5)):
        for p_ in tones(song.chord_at(bar, 1 + o), 57, 2):
            spicc.note(bar, 1 + o, p_, .25, velocity=88 + (6 if o in (0, 1.5) else 0))
    if bar % 2 == 0:
        flap(bar, 66, 98)
for bar in range(121, 131):
    n = 16 if bar < 130 else 14
    for k in range(n):
        t = tones(song.chord_at(bar, 1 + k * .25), 57 if bar < 127 else 60, 4)
        if bar in (124, 126) and k < 2:
            continue
        spicc.note(bar, 1 + k * .25, t[((0, 1, 2, 3, 2, 1, 2, 1) if bar % 2 else (3, 2, 1, 0, 1, 2, 1, 2))[k % 8]], .25, velocity=round(curve((121, 84), (126, 96), (127, 84), (130.9, 110))(bar + k / 16)) + (8 if k % 8 in (0, 3, 6) else -6))
for bar in range(131, 147):
    if bar in (132, 134, 136, 140, 142):
        flap(bar, 65, 104)
        offs = (0, .75, 1.5)
    elif bar in (138, 146):
        offs = (0, .5, .75, 1.25, 1.5, 2, 2.5, 2.75, 3.25, 3.5)
    else:
        offs = (0, .75, 1.5, 2.25, 2.5, 3.25)
    for o in offs:
        for p_ in tones(song.chord_at(bar, 1 + o), 60, 2):
            spicc.note(bar, 1 + o, p_, .25, velocity=96 + (8 if o in (0, 1.5, 3) else 0))
for bar in (149, 150):
    for k in range(8):
        for p_ in tones(song.chord_at(bar, 1), 60, 2):
            spicc.note(bar, 1 + k * .5, p_, .5, velocity=94 + (10 if k in (0, 3, 6) else 0))
SP.lay(151, ev('C5+C6:1.5 Db5+Db6:.5 Bb4+Bb5:1 C5+C6:1 | C4+C5:1 Db4+Db5:.5 Bb3+Bb4:.5 C4+C5:.5 E4+E5:1.5 | F4+F5:1 r:3'), 112)

# ---------------------------------------------------------------- timpani
for bar, bt, p_, d, vel in ((17, 1, 'F2', 1, 34), (21, 1, 'F2', 1, 40), (33, 1, 'F2', 2, 92), (65, 1, 'F2', 2, 104), (69, 1, 'C#3', 2, 100), (73, 1, 'A2', 2, 106), (103, 1, 'F#2', 2, 60), (104, 1, 'F#2', 2, 66),
                            (131, 1, 'F2', 2, 112), (147, 1, 'F2', 1, 112), (147, 2.5, 'C3', 1, 104), (147, 4, 'F2', 1, 110), (149, 1, 'F2', 1.5, 104), (149, 2.5, 'F2', 1.5, 96), (149, 4, 'F2', 1, 100),
                            (150, 1, 'F2', 1.5, 104), (150, 2.5, 'F2', 1.5, 96), (150, 4, 'F2', 1, 104), (151, 1, 'Db3', 2, 106), (151, 3, 'Eb3', 2, 106), (152, 1, 'C3', 1, 108), (152, 2, 'C3', .5, 98),
                            (152, 2.5, 'Bb2', .5, 100), (152, 3, 'C3', .5, 104), (152, 3.5, 'C3', 1.5, 110), (153, 1, 'F2', 3, 116)):
    timpani.note(bar, bt, p_, d, velocity=vel)
for first, last, p_, a, b_ in ((31, 32.99, 'C3', 38, 96), (110, 112.45, 'F#2', 40, 104), (129.5, 130.9, 'C3', 50, 104)):
    x = first
    while x < last - 1e-6:
        timpani.note(int(x), 1 + (x % 1) * 4, p_, .25, velocity=round(a + (b_ - a) * ((x - first) / (last - first)) ** 1.3))
        x += 1 / 16

# ---------------------------------------------------------------- pad
def pads(first, last, v, voices=3, low=50, high=70):
    merged = []
    for bar, m, s, d in spans(first, last):
        if merged and merged[-1][2] == s:
            merged[-1][3] += d
        else:
            merged.append([bar, m, s, d])
    ag = []
    for bar, m, _, d in merged:
        lo, hi = (bar - 1) * 4 + m - 1, (bar - 1) * 4 + m - 1 + d
        ag.append([n['pitch'] for o in (piano, violins, cello, cellos, violas) for n in o.track['notes'] if n['on'] < hi - 1e-6 and n['on'] + n['duration'] > lo + 1e-6 and n['duration'] >= 1])
    held = {}
    for (bar, m, _, d), x in zip(merged, voice_lead([soft(s) for _, _, s, _ in merged], voices, low, high, against=ag, thin=True)):
        sustain(held, {('pad', p_): (pad, bar, m, d) for p_ in x}, v, 16)
    sustain(held, {}, v, 0)


pads(9, 32, curve((9, 50), (16, 60), (17, 54), (32, 92)))
pads(33, 64, curve((33, 84), (48, 92), (64, 96)))
pads(65, 80, curve((65, 84), (76, 100), (80, 56)), low=52, high=72)
pads(97, 112, curve((97, 56), (104, 78), (112, 100)))
pads(113, 148, curve((113, 88), (130, 96), (148, 104)))
pads(149, 153, curve((149, 100), (153, 92)))
pads(157, 158, curve((157, 44), (158, 40)), voices=3)

# ---------------------------------------------------------------- pluck: a warm figure behind the build and the drops
PL = {'road': ('x..x..x.x..x..x.', (0, 2, 1, 3, 2, 1)), 'run': ('..x..x.x..x..x..', (3, 2, 1, 2, 3)), 'nettle': ('x.....x.....x...', (0, 2, 1)), 'fling': ('..x.xx...x.xx.x.', (3, 1, 2, 3, 2, 1, 2))}


def plucks(first, last, kind, v, low):
    grid, order = PL[kind]
    k = 0
    for bar in range(first, last + 1):
        for i, c in enumerate(grid):
            if c == '.':
                continue
            t = tones(song.chord_at(bar, 1 + i / 4), low, 4)
            pluck.note(bar, 1 + i / 4, t[order[k % len(order)]], .25, velocity=round(v(bar + i / 16)))
            k += 1


plucks(17, 24, 'road', curve((17, 48), (24, 78)), 60)
plucks(25, 32, 'run', curve((25, 80), (32, 104)), 62)
plucks(33, 40, 'run', curve((33, 88), (40, 92)), 64)
plucks(41, 47, 'fling', curve((41, 88), (47, 96)), 64)
plucks(57, 62, 'nettle', curve((57, 84), (62, 96)), 60)
plucks(105, 111, 'road', curve((105, 60), (111, 100)), 61)
plucks(113, 120, 'fling', curve((113, 92), (120, 98)), 62)
plucks(131, 146, 'fling', curve((131, 92), (146, 104)), 64)

# ---------------------------------------------------------------- the two basses
BASS = {
    'a': [(0, 1.25, 'r'), (1.5, .75, 'r'), (2.5, 1.25, 'r')],
    'b': [(0, .5, 'r'), (.75, .5, 'o'), (1.5, .75, 'r'), (2.5, .75, 'r'), (3.5, .5, 'n')],
    'c': [(0, 2.25, 'r'), (2.5, .5, '5'), (3, .9, 'r')],
    'd': [(0, .75, 'r'), (1.5, 1, 'r'), (2.75, .25, 'o'), (3, .9, 'r')],
    'e': [(0, 2.4, 'r'), (2.5, 1.4, 'r')],
    'f': [(0, .5, 'r'), (.5, .25, 'o'), (.75, .75, 'r'), (1.75, .5, '5'), (2.5, .5, 'r'), (3, .25, 'o'), (3.25, .75, 'n')],
    'g': [(0, 3.9, 'r')],
    'h': [(0, 1.4, 'r'), (1.5, 1, 'r'), (2.5, .5, '5'), (3, .5, 'o'), (3.5, .5, 'r')],
    'i': [(0, 1.4, 'r'), (1.5, 1.4, 'o'), (3, 1, 'r')],
}


def fifth(symbol):
    pcs, r_ = chord_of(symbol)['pcs'], bass_root(symbol)
    return next((r_ + k for k in (7, 6, 8, 5) if (r_ + k) % 12 in pcs), r_)


def basslines(first, order, last, v, voice=None):
    for bar in range(first, last + 1):
        for o, d, what in BASS[order[bar - first]]:
            s = song.chord_at(bar, 1 + o)
            r_ = bass_root(s)
            later = [bt for b_, bt, _, _ in song.changes() if b_ == bar and bt > 1 + o + 1e-6]
            if later:
                d = min(d, later[0] - 1 - o)
            up = {'r': r_, 'o': r_ + 12, '5': fifth(s)}.get(what)
            low = {'r': r_, 'o': r_, '5': fifth(s) if fifth(s) <= 41 else fifth(s) - 12}.get(what)
            if what == 'n':
                goal = bass_root(song.chord_at(bar + 1, 1)) if bar < BARS else r_
                up = low = goal + (1 if r_ > goal else -1 if r_ < goal else 0)
            w = round(v(bar + o / 4)) + (4 if o == 0 else 0)
            sub.note(bar, 1 + o, low, d, velocity=w)
            (voice or reese).note(bar, 1 + o, up, d, velocity=w)


basslines(33, 'abadcbafabcdbdef', 48, curve((33, 98), (48, 106)))
basslines(49, 'cacecaceabdfbdgg', 64, curve((49, 94), (56, 100), (64, 106)))
basslines(65, 'ghighighihhigggg', 80, curve((65, 104), (76, 112), (77, 96), (80, 70)), voice=roller)
basslines(113, 'fadbfadcbfbdafcdaf', 130, curve((113, 102), (126, 110), (127, 100), (130, 112)))
basslines(131, 'abdfabdcfbadfbdfag', 148, curve((131, 106), (148, 112)))
for bar, bt, p_, d in ((149, 1, 29, 3.9), (150, 1, 29, 3.9), (151, 1, 37, 1.9), (151, 3, 39, 1.9), (152, 1, 36, 3.5), (153, 1, 29, 3)):
    sub.note(bar, bt, p_, d, velocity=106)
    reese.note(bar, bt, p_, d, velocity=104)

# ---------------------------------------------------------------- drums
KEYS = {'K': 36, 'S': 38, 'H': 42, 'O': 46, 'P': 44, 'R': 51, 'B': 53, 'C': 49, 'D': 57, 'X': 37, '1': 50, '2': 47, '3': 45, '4': 43, '5': 41}
VEL = {'X': 120, 'x': 104, 'm': 84, 'o': 62, 'g': 36}
SOFT = {'H': .78, 'O': .8, 'P': .8, 'R': .8, 'B': .72, 'C': .95, 'D': .92}
G = {
    # grooves: the main strokes hold the road, the ghost notes and the last kick change
    'a': 'K:X.........x..... S:....X.g....gX..g H:m.o.m.o.m.o.m.o.',
    'b': 'K:X..x......x..... S:....X....g.oX.g. H:m.o.m.oom.o.m... O:..............m.',
    'c': 'K:X.....x...x..... S:....X..o..g.X... H:m.ogm.o.m.ogm.o.',
    'd': 'K:X.x.......x..o.. S:....X.g..o....X. H:m.o.m.o.m.o.o.m.',
    'e': 'K:X.........x..... S:....X.g....gX..g R:m.o.x.o.m.o.x.o.',
    'f': 'K:X..x..x...x..... S:....X...g.g.X..o R:x.o.m.o.x.o.m.ob',
    'g': 'K:X............... S:....X.g.....X.gg B:x...m...x...m...',
    'h': 'K:X.......x.x..... S:....X.gg....X.g. H:m.o.m.o.m.o.m.o. O:......m.........',
    'i': 'K:X..x......x..x.. S:....X.g.g.o.X..g R:x.o.x.o.x.o.x.o.',
    'j': 'K:X.....x...x..... S:....X.g..g.oX.og R:x.x.m.x.x.m.x.m. ',
    # fills
    'F': 'K:X.....x...x..... S:....X.g.xgxgX.xX H:m.o.m.o.........',
    'T': 'K:X.......x...x... S:....X..gxx...... H:m.o.m.o......... 1:..........xx.... 2:............xx.. 4:..............xX',
    'Z': 'K:X..x..x.x..x..x. S:X..X..X.X..X..Xx C:X...............',
    'Y': 'K:X.....x......... S:....X.ggomomxmxX',
    'W': 'K:X.........x..... S:....X.........xx 1:......xx........ 2:........xx...... 3:..........xx.... 5:............xX..',
    # half time
    'l': 'K:X.....x......... S:........X......g H:m...m...m...m.o.',
    'm': 'K:X.........x..x.. S:........X...g... H:m...m...m...m... B:....o.......o...',
    'n': 'K:X..x......x..... S:........X.g...gg R:m...m...m...m...',
    'o': 'K:X.....x...x.x... S:....g...X..g..o. R:x...m...x...m.m.',
    'V': 'K:X.....x......... S:........X....... 1:..........xx.... 3:............x.x. 5:.............x.X',
    # the road: brushes of the kit before the drop
    'p': 'P:....m.......m... X:o..o..o.........',
    'q': 'P:....m.......m... X:o..o..o...g.o... H:..g...g...g...g.',
    'r': 'K:x.........m..... S:....m.g....gm..g H:o.g.o.g.o.g.o.g.',
    's': 'K:x..m......m..... S:....m....g.gm.g. H:o.g.o.ggo.g.o...',
}


def drums(bar, name, scale=1.0, layer=True, crash=None):
    for lane in G[name].split():
        key, grid = lane.split(':')
        for i, c in enumerate(grid):
            if c == '.':
                continue
            w = VEL.get(c, 50) * SOFT.get(key, 1) * scale
            kit.note(bar, 1 + i / 4, KEYS[key], .25, velocity=int(max(1, min(127, round(w)))))
            if layer and key in 'KS' and w >= 88:
                punch.note(bar, 1 + i / 4, KEYS[key], .25, velocity=int(min(127, round(w))))
    if crash:
        kit.note(bar, 1, KEYS[crash], 4, velocity=round(112 * scale))


for k, name in enumerate('ppqqqqrs'):
    drums(17 + k, name, (.62, .66, .7, .74, .8, .84, .8, .84)[k], layer=False)
for k, name in enumerate('rsrs'):
    drums(25 + k, name, .88 + .03 * k, layer=False)


def roll(first, last, a, b, key=38, steps=((0, 1), (.4, .5), (.7, .25))):
    """A roll whose strokes close up: the step at each share of its length."""
    x = first
    while x < last - 1e-6:
        t = (x - first) / (last - first)
        step = [s for at_, s in steps if t >= at_ - 1e-9][-1]
        accent = 8 if abs(x * 4 % 1) < 1e-6 else 0
        kit.note(int(x), 1 + (x % 1) * 4, key, step, velocity=int(min(127, round(a + (b - a) * t ** 1.2 + accent))))
        x += step / 4


roll(29, 33, 52, 112)
for bar in range(29, 33):
    for i in (0, 6, 12) if bar < 31 else (0, 3, 6, 8, 11, 14):
        kit.note(bar, 1 + i / 4, 36, .25, velocity=70 + 6 * (bar - 29))
for k, name in enumerate('abahcbdFejeigfeT'):
    drums(33 + k, name, .96 if k < 8 else 1, crash={0: 'C', 8: 'D', 13: 'C'}.get(k))
for k, name in enumerate('hbhYcahWefejigZT'):
    drums(49 + k, name, .97 if k < 8 else 1, crash={0: 'C', 8: 'C', 4: 'D', 13: 'D'}.get(k))
for k, name in enumerate('lmlVmnmVnonVlml'):
    drums(65 + k, name, (.96 if k < 8 else 1) if k < 12 else (.9, .8, .66)[k - 12], crash={0: 'C', 4: 'D', 8: 'C', 12: 'D'}.get(k), layer=k < 12)
kit.note(80, 1, 36, .25, velocity=60)
kit.note(80, 1, 49, 4, velocity=52)
# the climb: half-time strokes, then the roll; the last half bar belongs to the piano
for bar in (105, 106, 107, 108):
    kit.note(bar, 1, 36, .25, velocity=72 + 4 * (bar - 105))
    kit.note(bar, 3, 38, .25, velocity=66 + 6 * (bar - 105))
    for i in (4, 10, 12) if bar % 2 else (4, 7, 12, 15):
        kit.note(bar, 1 + i / 4, 44, .25, velocity=50 + 4 * (bar - 105))
roll(109, 112.5, 62, 118)
for bar in (109, 110, 111):
    for i in (0, 6, 12):
        kit.note(bar, 1 + i / 4, 36, .25, velocity=88 + 4 * (bar - 109))
for k, name in enumerate('fijifbeYejifigeZfT'):
    drums(113 + k, name, 1, crash={0: 'C', 4: 'D', 8: 'C', 13: 'D', 15: 'C'}.get(k))
for k, name in enumerate('ifjbefjTijfeijgZfh'):
    drums(131 + k, name, 1.02, crash={0: 'C', 4: 'D', 8: 'C', 12: 'D', 14: 'C', 16: 'D'}.get(k))
drums(149, 'e', .95, crash='C')
drums(150, 'F', .95)
for bar, i, key, vel in ((151, 0, 36, 118), (151, 0, 49, 110), (151, 6, 38, 100), (151, 8, 36, 116), (151, 12, 38, 104), (152, 0, 36, 118), (152, 4, 38, 112), (152, 6, 38, 112), (152, 8, 38, 116), (152, 10, 36, 120), (152, 10, 57, 110),
                         (152, 13, 38, 70), (152, 14, 38, 96), (152, 15, 38, 110), (153, 0, 36, 122), (153, 0, 38, 118), (153, 0, 49, 116)):
    kit.note(bar, 1 + i / 4, key, 4 if key in (49, 57) else .25, velocity=vel)
    if key in (36, 38) and vel >= 110:
        punch.note(bar, 1 + i / 4, key, .25, velocity=vel)

# ---------------------------------------------------------------- the lunchbox, and the air between sections
TIN = ['..x....x..x....x', '...x..x....x..x.', '..x...x...x..x..', 'x..x....x.....x.', '..x....x.....xx.']
for k, bar in enumerate([*range(19, 33), *range(33, 65), *range(113, 149)]):
    for i, c in enumerate(TIN[(k * 2 + k // 4) % 5]):
        if c == 'x':
            tin.note(bar, 1 + i / 4, 57 if (i + k) % 3 else 78, .25, velocity=52 + 9 * ((i * 7 + k * 5) % 4))
for bar, bt, d in ((31, 1, 8), (48, 3, 2), (64, 1, 4), (111, 1, 8), (130, 1, 4), (152, 3, 2)):
    swell.note(bar, bt, 49, d, velocity=100)
for bar, d in ((29, 16), (109, 14), (129, 8)):
    riser.note(bar, 1, 60, d, velocity=100, articulation='rise')
for bar in (33, 65, 113, 131):
    boom.note(bar, 1, 48, 4, velocity=104, articulation='impact')

# ================================================================ how it is played
def beat_of(bar, beat=1.0):
    return (bar - 1) * 4 + beat - 1


TEMPO = [(1, 154), (4, 158), (7, 154), (8, 144), (9, 162), (13, 166), (14, 156), (15, 150), (16, 140), (17, 166), (21, 168), (25, 172), (29, 176),
         (81, 148), (85, 152), (88, 142), (89, 156), (93, 160), (95, 154), (96, 146), (97, 160), (101, 164), (104, 158), (105, 168), (108, 172), (111, 176),
         (154, 122), (155, 118), (156, 108), (157, 96)]
song.project['clock']['tempo'] = [[beat_of(b), bpm] for b, bpm in TEMPO]


def pedal(part, points):
    """Syncopated pedal: up on the change, down again just after it.  `points` are (down from, up at) in beats."""
    cc, end = [], None
    for a, b in points:
        if end is not None and end < a:
            cc.append([round(end, 4), 64, 0])
        cc += [[round(a, 4), 64, 0], [round(a + .12, 4), 64, 100]]
        end = b
    cc.append([round(end, 4), 64, 0])
    seen = {}
    for x, c, val in cc:
        seen[x] = [x, c, val]
    part.track['performance']['cc'] = [[0, 64, 0]] * (0 not in seen) + [seen[x] for x in sorted(seen)]


def by_chord(first, last):
    out = []
    for bar, m, _, d in spans(first, last):
        a = beat_of(bar, m)
        out.append((a, a + d))
    return out


pedal(piano_lh, by_chord(1, 16) + by_chord(25, 30) + by_chord(77, 104) + by_chord(105, 108) + [(beat_of(147), beat_of(148)), (beat_of(148), beat_of(148, 4))] + [(beat_of(153), beat_of(153, 4))] + by_chord(154, 156) + [(beat_of(157), beat_of(159))])
nettle_pedal = [(beat_of(b, 2), beat_of(b, 4.9)) for b in (49, 50, 51)] + [(beat_of(52, 3), beat_of(52, 4.7))] + [(beat_of(b, 2), beat_of(b, 4.9)) for b in (53, 54, 55)] + [(beat_of(56, 3), beat_of(56, 4.7))]
pedal(piano, nettle_pedal + by_chord(57, 62) + [(beat_of(63), beat_of(63, 3))] + by_chord(77, 80) + by_chord(81, 88) + by_chord(97, 104) + by_chord(149, 150) + [(beat_of(153), beat_of(153, 4))])


def perform(part, **fields):
    part.track['performance'].update(fields)


SLUR = {'mode': 'crossfade', 'crossfade_ms': 110, 'max_interval': 12}
perform(violins, legato=SLUR, offset_ms=-70, bow_change_s=3.5)
perform(cello, legato={**SLUR, 'crossfade_ms': 130, 'portamento_ms': 70}, offset_ms=-60, bow_change_s=4)
perform(violas, offset_ms=-80)
perform(cellos, offset_ms=-80)
perform(basses, offset_ms=-70)
perform(trem, offset_ms=-50)
perform(spicc, offset_ms=-35)

# ================================================================ how it is mixed
DUCK = {'by': 'punch', 'keys': [36], 'attack_ms': 2}


def points(*pts):
    return [[beat_of(b, bt), hz] for b, bt, hz in pts]


wobble = []
for bar in range(65, 77):
    top = 1700 + 180 * (bar - 65)
    wobble += [[beat_of(bar, 1), 420], [beat_of(bar, 2.3), top], [beat_of(bar, 2.5), 420], [beat_of(bar, 3.8), top * .85], [beat_of(bar, 4), 420], [beat_of(bar, 4.9), top * .7]]
def levels(*steps):
    """Automation that holds a level from each bar to the next, moving in the last beat before it."""
    out, last = [], None
    for bar, db in steps:
        if last is not None:
            out.append([beat_of(bar) - 1, last])
        out.append([beat_of(bar), db])
        last = db
    return out


MIX = {
    'piano': dict(level_dbfs=-13.6, width=.45, highpass=90, eq=[[300, -2], [1600, 1.5], [4000, 2]], reverb_db=-14, compressor={'threshold_db': -17.1, 'ratio': 2, 'attack_ms': 25, 'release_ms': 160},
                  automation=levels((1, 4), (17, 0), (33, .8), (49, -1.2), (65, 4.5), (69, 3.5), (73, 2.5), (77, 1.5), (81, 2), (89, 3), (97, -3), (101, -1.5), (105, 0), (131, .8), (147, 2), (149, 0), (154, 9), (157, 11))),
    'piano_lh': dict(level_dbfs=-22.8, width=.6, highpass=30, eq=[[280, -2.5]], reverb_db=-16, automation=levels((1, 3), (17, -2), (33, 0), (65, 1), (81, 2), (105, -2), (113, 0), (121, -1.5), (131, 0), (139, -1.5), (147, -1), (149, -1.5), (154, 8), (157, 6))),
    'violins': dict(level_dbfs=-23, pan=-.25, width=.8, highpass=150, reverb_db=-10, automation=levels((33, 0), (65, -1), (97, 6), (101, 4), (113, -.5), (131, 0), (147, 2), (149, 0))),
    'violas': dict(level_dbfs=-27, pan=.2, width=.9, highpass=95, eq=[[350, -2]], reverb_db=-12),
    'cellos': dict(level_dbfs=-25.5, pan=.3, width=.8, highpass=50, eq=[[250, -2]], reverb_db=-15, automation=levels((41, 0), (89, 1), (105, -1), (131, -1))),
    'cello': dict(level_dbfs=-22, pan=.12, width=.4, highpass=60, reverb_db=-8.5, automation=levels((1, -8), (81, 0), (154, -8.5), (157, -11))),
    'basses': dict(level_dbfs=-26, pan=.1, highpass=32, reverb_db=-18, automation=levels((97, 0), (149, -2), (154, -6))),
    'spicc': dict(level_dbfs=-26, pan=-.15, width=.9, highpass=33, reverb_db=-16, automation=levels((17, 0), (33, 1), (65, -3), (107, 0), (113, -.5), (149, -4))),
    'trem': dict(level_dbfs=-28, pan=-.1, width=1, highpass=150, reverb_db=-14, automation=levels((25, 1), (105, -1.5))),
    'timpani': dict(level_dbfs=-24, pan=.15, highpass=45, reverb_db=-15, automation=levels((17, 0), (149, -3))),
    'pad': dict(level_dbfs=-31, highpass=150, lowpass=7000, reverb_db=-16, duck={**DUCK, 'depth_db': 5, 'hold_ms': 30, 'release_ms': 170}, automation=levels((9, -2), (17, 0), (154, -6))),
    'pluck': dict(level_dbfs=-31, highpass=220, width=.8, reverb_db=-18, delay={'beats': .75, 'feedback': .35, 'send_db': -13, 'ping_pong': True}, duck={**DUCK, 'depth_db': 4, 'hold_ms': 20, 'release_ms': 150}),
    'sub': dict(level_dbfs=-18, highpass=26, lowpass=160, reverb_db=None, width=0, duck={**DUCK, 'depth_db': 8, 'hold_ms': 25, 'release_ms': 110}, automation=levels((33, 0), (65, -2.5), (113, 0))),
    'reese': dict(level_dbfs=-21, highpass=95, reverb_db=None, width=.7, saturate=.3, duck={**DUCK, 'keys': [36, 38], 'depth_db': 7, 'hold_ms': 30, 'release_ms': 120},
                  filter_sweep={'type': 'lowpass', 'resonance': .15, 'points': points((33, 1, 1300), (40, 1, 2300), (41, 1, 1500), (48, 1, 3600), (49, 1, 1500), (56, 1, 2500), (57, 1, 1700), (64, 1, 4000),
                                                                                      (113, 1, 2000), (126, 1, 4400), (127, 1, 1300), (130, 4, 4600), (131, 1, 2800), (148, 4, 4800), (153, 1, 1500))}),
    'roller': dict(level_dbfs=-21, highpass=80, reverb_db=None, width=.6, surge_fx=[{'type': 'airwindows', 'algorithm': 'BassDrive', 'params': {'drive': 60, 'mid': 60}}], duck={**DUCK, 'keys': [36, 38], 'depth_db': 6, 'hold_ms': 30, 'release_ms': 120},
                   filter_sweep={'type': 'lowpass', 'resonance': .3, 'points': wobble + points((77, 1, 900), (80, 4, 300))}),
    'kit': dict(level_dbfs=-16.5, highpass=30, eq=[{'type': 'high_shelf', 'hz': 7000, 'db': 3, 'q': .7}], reverb_db=-19, compressor={'threshold_db': -16, 'ratio': 2.5, 'attack_ms': 12, 'release_ms': 90}, saturate=.12, automation=levels((17, 0), (49, -.6), (65, 0), (113, -.5), (131, .4)),
                filter_sweep={'type': 'highpass', 'points': points((17, 1, 900), (21, 1, 700), (25, 1, 420), (29, 1, 260), (32, 4, 180), (33, 1, 25), (80, 4, 25), (105, 1, 380), (112, 3, 160), (113, 1, 25))}),
    'punch': dict(level_dbfs=-18.5, highpass=30, reverb_db=-26),
    'tin': dict(level_dbfs=-38, pan=.35, highpass=400, reverb_db=-20),
    'swell': dict(level_dbfs=-9, level_mode='peak', highpass=250, reverb_db=-16),
    'riser': dict(level_dbfs=-11, level_mode='peak', highpass=200, reverb_db=-14),
    'boom': dict(level_dbfs=-13, level_mode='peak', highpass=35, reverb_db=-12),
}
for t in song.project['tracks']:
    t['mix'] = {k: x for k, x in {**t['mix'], **MIX[t['id']]}.items()}
song.project['mix'] = {**song.project['mix'], 'chain': 'bus', 'rules': 2, 'loudness': 'loud', 'target_lufs': -10, 'mono_below_hz': 120}

# ================================================================ plan, style, association
BAND = ['piano', 'piano_lh', 'spicc', 'pad', 'pluck', 'sub', 'reese', 'kit', 'punch', 'tin']
song.project['plan'] = {
    'identity': 'A knot tied round one note and flung up a seventh across the bar line, sung by a concert piano; one square of chocolate, the major chord on the lowered second degree, '
                'which is first a colour, then the way into a key a tritone off, and then the way home.',
    'high_point': {'section': 'wing', 'means': 'the first key comes back with the tune in three octaves and the violins on it, the second tune under it in the cellos, the longest top note (F6) '
                                               'after the sweet chord has been held for two bars'},
    'sections': [
        {'section': 'dawn', 'sounds': ['piano', 'piano_lh', 'cello', 'pad'], 'leads': 'piano', 'answers': ['cello'], 'feel': 'free', 'intensity': .15, 'differs': 'piano alone, an octave low; from bar 9 at its height with one cello'},
        {'section': 'road', 'sounds': ['piano', 'piano_lh', 'trem', 'spicc', 'timpani', 'pad', 'pluck', 'kit', 'tin', 'swell', 'riser'], 'leads': 'piano', 'harmony': 'slower', 'dynamics': 'builds', 'intensity': .45,
         'differs': 'the knot becomes a hammered figure in threes over a pedal, then climbs in shorter and shorter notes; drums without their low end'},
        {'section': 'run', 'sounds': [*BAND, 'violins', 'violas', 'cellos', 'timpani', 'swell', 'boom'], 'leads': 'piano', 'answers': ['violins', 'spicc'], 'harmony': 'faster', 'dynamics': 'louder', 'intensity': .75, 'differs': 'the whole theme, in octaves, on the beat with both basses; the violins answer its phrase ends with the knot'},
        {'section': 'nettle', 'sounds': [*BAND, 'violins', 'violas', 'cellos', 'swell'], 'leads': 'piano', 'answers': ['violins', 'spicc'], 'register': {'piano': 'higher'}, 'intensity': .8,
         'differs': 'the tune breaks into sixteenths; the violins take the long line and tie the knot in each of the piano\'s breaths'},
        {'section': 'steamroller', 'sounds': ['piano', 'piano_lh', 'violins', 'violas', 'cellos', 'spicc', 'timpani', 'pad', 'sub', 'roller', 'kit', 'punch', 'boom'], 'leads': 'piano', 'harmony': 'slower', 'intensity': .7,
         'differs': 'half time, the tune twice as slow in low octaves, three keys a major third apart, one string voice moving a semitone at each turn'},
        {'section': 'quay', 'sounds': ['piano', 'piano_lh', 'cello', 'violins', 'violas', 'cellos', 'basses', 'timpani', 'pad'], 'feel': 'free', 'harmony': 'faster', 'dynamics': 'softer', 'intensity': .3,
         'leads': [{'part': 'cello', 'from': [81, 1], 'to': [89, 1]}, {'part': 'piano', 'from': [89, 1], 'to': [97, 1]}, {'part': 'violins', 'from': [97, 1], 'to': [105, 1]}],
         'differs': 'no drums and no synthesizer bass; the second tune on a solo cello, the theme in the major, then all the strings'},
        {'section': 'climb', 'sounds': ['piano', 'piano_lh', 'trem', 'cellos', 'basses', 'spicc', 'timpani', 'pad', 'pluck', 'kit', 'swell', 'riser'], 'leads': 'piano', 'harmony': 'slower', 'dynamics': 'louder', 'intensity': .55,
         'differs': 'the sweet chord, respelled, is a dominant; half the length of the first build, and it ends on the piano alone'},
        {'section': 'fling', 'sounds': [*BAND, 'violins', 'violas', 'cellos', 'timpani', 'swell', 'riser', 'boom'], 'leads': 'piano', 'answers': ['violins'], 'harmony': 'faster', 'dynamics': 'louder', 'intensity': .9,
         'differs': 'a tritone from home, with the second tune against the theme; two bars more than the first drop, to turn back'},
        {'section': 'wing', 'sounds': [*BAND, 'violins', 'violas', 'cellos', 'timpani', 'boom'], 'leads': 'piano', 'answers': ['cellos'], 'dynamics': 'louder', 'intensity': 1, 'differs': 'home; the violins join the tune, the cellos have the second'},
        {'section': 'knot', 'sounds': ['piano', 'piano_lh', 'violins', 'violas', 'cellos', 'basses', 'spicc', 'timpani', 'pad', 'sub', 'reese', 'kit', 'punch', 'swell'], 'leads': 'piano', 'intensity': .9,
         'differs': 'two bars over the pedal, two in unison, one chord'},
        {'section': 'deck', 'sounds': ['piano', 'piano_lh', 'cello', 'basses', 'pad'], 'leads': 'piano', 'answers': ['cello'], 'feel': 'free', 'dynamics': 'softer', 'intensity': .1, 'differs': 'the first two bars again, and the knot tied once round the tonic'},
    ],
}
words = json.loads((FOLDER / 'association.json').read_text(encoding='utf-8'))
song.project['association'] = {
    'source': words['source'], 'seed': words['seed'], 'words': words['words'],
    'whole': 'Before light, on a harbour road, a cobbler laces his daughter\'s boots with a knot he will not explain and puts a tin lunchbox in her '
             'hand with one square of chocolate in it. He says nothing; there is only the frown, one furrow between the brows. The ferry will not wait and '
             'the road is closed: a steamroller is flattening it. She takes the short cut through the nettles and runs, the tin rattling, the stings quick '
             'as sparks. At the quay she stops. A gull comes down beside her with a flap of its wings, and she opens the lid. The chocolate she had been '
             'saving for the crossing she flings up; the gull takes it and goes out over the water with nettle seed on its wing. On deck, the knot has held.',
    'gives': [
        {'level': 'form', 'what': 'the order of the journey: the room, the road, the run, the nettles, the steamroller, the quay, the fling, the wing, and the knot looked at again', 'where': 'all ten sections'},
        {'level': 'melody', 'what': 'the theme is a knot (a note, over it, under it, back to it) and a fling (a leap of a seventh across the bar line, falling by step)', 'where': 'bars 1-2 and every section after'},
        {'level': 'harmony', 'what': 'one square of chocolate: a single sweet major chord on the lowered second degree in each statement; later the same chord is the dominant that opens the key a tritone away, and the same turn made a second time leads home, so the two loops make the knot', 'where': 'bars 14, 46, 62, 103-112, 126-130, 144-145, 155'},
        {'level': 'rhythm', 'what': 'the cobbler\'s hammer in threes (3+3+2), the steamroller as the half-time passage, the gull\'s flap as paired strokes of the strings', 'where': 'bars 17-28; 65-80; spiccato in 21-64 and 113-148'},
        {'level': 'sounds', 'what': 'the tin lunchbox: a small dry metal tick that rattles only while she runs', 'where': 'bars 17-64, 113-152'},
    ],
}
song.project['style'] = {'primary': 'electronic/drum-and-bass', 'borrow': {'harmony': 'orchestral/romantic', 'melody': 'orchestral/romantic'}}
# ================================================================ the players
expression.apply(song.project, {
    'piano': {'timing_sd': 3.5, 'lead': 6, 'high_loud': .1, 'arch': 5, 'contrast': 0, 'gate_sd': .01},
    'piano_lh': {'timing_sd': 3.5, 'spread': 5, 'lead': 0},
    'violins': {'timing_sd': 5}, 'violas': {'timing_sd': 5}, 'cellos': {'timing_sd': 5},
    'spicc': {'timing_sd': 3, 'spread': 6}, 'pluck': {'timing_sd': 1, 'short_sd': 1}, 'pad': None,
    **{b: {'timing_sd': 0, 'short_sd': 0, 'feel': 0, 'arch': 0, 'gate_sd': 0, 'vel_pct': 0} for b in ('sub', 'reese', 'roller')},
    'punch': None, 'kit': {'timing_sd': 2, 'short_sd': 1.5}, 'timpani': {'timing_sd': 3},
}, seed=SEED, drift='time')
if (FOLDER / 'decisions.md').is_file():
    song.decisions_from('decisions.md')
print(song.save(FOLDER / 'song.json'))
