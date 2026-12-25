"""墨未乾時 / While the Ink Is Still Wet: the composition script.  It writes song.json beside it: python compose.py

Bars and beats count from 1, a beat is a quarter note.  Every note is written here by hand or by a small helper whose
pattern is given bar by bar; musiclib.builder keeps the ids and checks the keys."""
import numpy as np
import os
import re
import sys

HERE = {os.path.normcase(os.path.realpath(d)) for d in (os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.realpath(__file__)))}
sys.path[:] = [p for p in sys.path if os.path.normcase(os.path.realpath(p or os.curdir)) not in HERE]
import json  # noqa: E402
from pathlib import Path  # noqa: E402

# Edited for this repository: the skill's scripts are found from this file's place, or on PYTHONPATH, and MUSIC_SKILL_CONFIG names the configuration
# with the sound banks (the agent's own lines named folders of the machine it ran on). The piano is the Salamander (the agent had the
# Steinway), each of its parts at the level that keeps its loudness.
SKILL = next((p for d in Path(__file__).resolve().parents for p in (d / 'skills' / 'music-production' / 'scripts', d / 'music-production' / 'scripts') if p.is_dir()), None)
if SKILL:
    sys.path.insert(0, str(SKILL))
CONFIG = os.environ.get('MUSIC_SKILL_CONFIG')
from musiclib import blocks, expression, phrasing  # noqa: E402
from musiclib.builder import Song  # noqa: E402
from musiclib.harmony import parse  # noqa: E402
from musiclib.voicing import voice_lead  # noqa: E402

ROOT = Path(__file__).resolve().parent
TITLE = '墨未乾時 While the Ink Is Still Wet'
SEED = blocks.seed(TITLE)
SKETCH = '--sketch' in sys.argv  # the tune, a second line, the bass and the chords only

SECTIONS = [
    ('drops', 6, 'three drops from the brush, and air: the dan tranh alone'),
    ('mist', 8, 'the tune, low and close, over a sparse piano: grey mist'),
    ('azurite', 8, 'the flute takes the tune up an octave with ornaments; plucked strings run under it'),
    ('ooze', 5, 'the colour climbs through the paper: two chords a bar, strings from below; F sharp becomes G'),
    ('yawn', 10, 'the hook opens in G: the drops with a rising fifth; the cadence falls on E flat instead of home'),
    ('paws', 8, 'the verse tune at double speed, passed between the plucks and the flute; no bow in it'),
    ('beast', 8, 'the tune in the low cello over a bass falling by semitones; the erhu weeps above it from the fifth bar'),
    ('pivot', 6, 'the climb again, longer; D becomes C sharp and the set turns to A'),
    ('glow', 19, 'the hook with everyone; the cadence put off, the widest leap, then home'),
    ('wake', 7, 'the tune comes to rest at last; three drops, one line'),
]
BARS = sum(n for _, n, _ in SECTIONS)
FIRST = {}
_b = 1
for _name, _n, _ in SECTIONS:
    FIRST[_name] = _b
    _b += _n


def at(bar, beat=1.0):
    return (bar - 1) * 4 + beat - 1


TEMPO = [
    [at(1), 72], [at(7), 77], [at(15), 80], [at(23), 81], [at(28), 83], [at(36), 81], [at(38), 88], [at(45), 84],
    [at(46), 79], [at(54), 82], [at(57), 84], [at(60), 85], [at(68), 81], [at(70), 85],
    [at(75), 81], [at(76), 75], [at(76, 3), 66], [at(77), 78], [at(79), 75], [at(83), 71], [at(84), 68],
]

song = Song(TITLE, bars=BARS, tempo=TEMPO, meter=(4, 4), tail_seconds=5, performance={'version': 2}, characters='auto',
            style='chinese/gufeng', config=CONFIG)
for name, n, intent in SECTIONS:
    song.section(name, n, intent=intent)

# ---------------------------------------------------------------- harmony
HARMONY = """
1 Gmaj9 | 3 A6/9/F# | 5 Em11 | 6 A9sus4
7 Gmaj9 | 8 A6/9/F# | 9 Em11 | 10 A9sus4 | 11 Bm9 | 11.3 Bm7/A | 12 Gmaj13 | 12.3 Gmadd9 | 13 D/F# | 13.3 B7 | 14 Em9 | 14.3 A7sus4
15 Bm11 | 16 A6/9/C# | 17 Dmaj13 | 18 E7sus4 | 18.3 E9 | 19 Gmaj9 | 19.3 G#m7b5 | 20 A9sus4 | 20.3 D/F# | 21 Em11 | 21.3 A13sus4 | 22 F#m7b5 | 22.3 B7
23 Em11 | 23.3 A6/9/F# | 24 Gmaj9 | 24.3 A9sus4 | 25 Bm11 | 25.3 Bm7/A | 26 Am11 | 27 D13sus4
28 Cmaj13 | 29 G/B | 30 Am11 | 31 D9sus4 | 31.3 D7 | 32 Dm9 | 32.3 G13 | 33 Cmaj7 | 33.3 Cm6/Eb | 34 G/B | 34.3 Bbmaj7#11 | 35 Am11 | 35.3 D13sus4 | 36 Ebmaj7#11 | 37.3 A7sus4
38 Dmaj9 | 39 D13/C | 40 G6/9/B | 41 Gm6/Bb | 42 D6/9/A | 43 G#m7b5 | 44 Gmaj9 | 45 Em9 | 45.3 F#7
46 Bm11 | 47 Bm7/A | 48 Gmaj9 | 49 F#m7 | 50 Fmaj13#11 | 51 Em11 | 52 B9/D# | 53 Bm11/D
54 Em11 | 54.3 A6/9/F# | 55 Gmaj9 | 55.3 A9sus4 | 56 Bm11 | 56.3 Bm7/A | 57 F#m7 | 57.3 E6/G# | 58 Bm11 | 58.3 A6/C# | 59 E9sus4
60 Dmaj13 | 61 A/C# | 62 Bm11 | 63 E9sus4 | 63.3 E7 | 64 Em9 | 64.3 A13 | 65 Dmaj9 | 65.3 Dm6 | 66 A/C# | 66.3 Cmaj9 | 67 Bm11 | 67.3 E13sus4 | 68 Fmaj7#11 | 69.3 G6/9
70 Dmaj13 | 71 A6/C# | 71.3 F#m7 | 72 Bm9 | 72.3 C#m7 | 73 Dmaj9 | 73.3 D#m7b5 | 74 Aadd9/E | 75 E13sus4 | 76 E9 | 76.3 E7 | 77 Aadd9 | 78 Dm6/A | 78.3 Aadd9
79 A6/9 | 80 F#m7 | 81 Dmaj13 | 82 E9sus4 | 83 Aadd9 | 84 A6
"""
for cell in HARMONY.replace('\n', ' | ').split('|'):
    cell = cell.strip()
    if cell:
        where, symbol = cell.split()
        bar, _, beat = where.partition('.')
        song.harmony(int(bar), int(beat or 1), symbol)

# ---------------------------------------------------------------- writing lines
TOKEN = re.compile(r'^(?:\(([A-G][#b]?\d)\))?([/~]?)([A-G][#b]?\d|r):([\d.]+)([!?]*)$')
SLIDES = {}


def line(part, bar, beat, text, vel, phrase=None, grace=0.14):
    """A line written as `A4:1.5 (B4)A4:1 /F#4:1 r:.5`: pitch and beats; `(B4)` a grace note stolen from the note before,
    `/` a slide up into the note, `~` a dip and return inside it, `!` louder, `?` softer."""
    t = at(bar, beat)
    out = []
    for word in text.split():
        m = TOKEN.match(word)
        if not m:
            raise SystemExit(f'cannot read {word!r} in {text!r}')
        g, slide, pitch, dur, mark = m.groups()
        dur = float(dur)
        if pitch != 'r':
            v = vel + 7 * mark.count('!') - 8 * mark.count('?')
            if g:
                if out and out[-1][0] + out[-1][2] > t - 1e-6:
                    out[-1][2] = round(out[-1][2] - grace, 4)
                out.append([t - grace, g, grace, v - 10, None])
            out.append([t, pitch, dur, v, slide or None])
        t += dur
    for on, pitch, dur, v, slide in out:
        b, q = divmod(on, 4)
        fields = {'phrase': phrase} if phrase else {}
        part.note(int(b) + 1, round(q + 1, 4), pitch, dur, velocity=max(1, min(127, v)), **fields)
        if slide:
            SLIDES.setdefault(part.track['id'], []).append((on, slide, dur))
    return t


# ---------------------------------------------------------------- the leads
erhu_st = song.part('erhu_far', 'melody', 'erhu 2:110')      # bowed over the fingerboard: the mist and the waking
erhu = song.part('erhu', 'melody', 'erhu 0:110')
flute = song.part('flute', 'melody', 'vsco 0:73')
tranh = song.part('tranh', 'melody', 'vcsl_world 0:107')
cello = song.part('cello', 'melody', 'cello_bigcat 0:42')

# drops: the dan tranh alone.  A E F#, 3+3+2, and what the ink does with them
line(tranh, 1, 1, 'A5:1.5 E5:1.5 /F#5:3', 66, 'd1')
line(tranh, 2, 3.5, 'F#5:.25? E5:.25? B4:1?', 60, 'd1')
line(tranh, 3, 1, 'B5:1.5 F#5:1.5 /A5:2.5', 68, 'd2')
line(tranh, 4, 2.5, 'F#5:.5 E5:.5 D5:.5 ~E5:2', 62, 'd2')
line(tranh, 5, 1, 'A4:1.5 E4:1.5 /F#4:2', 66, 'd3')
line(tranh, 6, 2, 'E4:.5 F#4:.5 ~A4:2', 60, 'd3')

# mist: the tune
line(erhu_st, 7, 1, '/A4:1.5 E4:1.5 F#4:1.5 E4:.5? F#4:.5 (B4)A4:1.75', 66, 'm1')
line(erhu_st, 9, 1, '/B4:1.5 F#4:1.5 A4:1.5 F#4:.5 E4:.5? D4:.5 ~E4:1.5', 69, 'm2')
line(erhu_st, 11, 1, 'D5:1 B4:.5 A4:.5 B4:1 (B4)D5:.5 E5:1.5! D5:.5 B4:.5 A4:1.25', 74, 'm3')
line(erhu_st, 13, 1, 'F#4:1 A4:.5 (D5)B4:1 A4:.5 F#4:1 E4:1 F#4:.5 E4:.5 D4:1.5', 68, 'm4')

# azurite: the flute, an octave up, the same tune with flowers on it
line(flute, 15, 1, '(B5)A5:1.5 E5:1 D5:.25 E5:.25 F#5:1.5 E5:.25 F#5:.25 E5:.25 F#5:.25 A5:1.5', 70, 'a1')
line(flute, 17, 1, '(D6)B5:1.5 F#5:1 E5:.25 F#5:.25 A5:1.5 F#5:.5 E5:.5 D5:.5 E5:1.5', 72, 'a2')
line(flute, 19, 1, 'D6:1 B5:.25 D6:.25 A5:.5 B5:1 D6:.5 E6:1.5 D6:.5 B5:.5 A5:1.25', 76, 'a3')
line(flute, 21, 1, 'F#5:.5 G5:.25 F#5:.25 A5:.5 B5:1 A5:.5 F#5:1 E5:1 F#5:.5 A5:.5 F#5:1.5', 72, 'a4')

# ooze: the climb, and the one changed note
line(erhu, 23, 1, 'E4:.5 F#4:.5 /A4:1 F#4:.5 A4:.5 /B4:.75', 72, 'o1')
line(erhu, 24, 1, 'A4:.5 B4:.5 /D5:1 B4:.5 D5:.5 E5:.5', 77, 'o1')
line(erhu, 25, 1, '(E5)F#5:1.5! E5:.5 D5:1 (D5)B4:.75', 82, 'o2')
line(erhu, 26, 1, 'G5:1.5? E5:.5? D5:1? (D5)B4:.75?', 74, 'o3')
line(erhu, 27, 1, 'A4:2', 66, 'o3')
line(tranh, 27, 1, 'A5:1.5 E5:1.5 G5:1', 70, 'o4')

# yawn: the hook in G
line(erhu, 27, 4, 'E4:.5 G4:.5', 74, 'y1')
line(erhu, 28, 1, 'A4:1.5 /E5:1.5 G5:2! E5:.5 D5:.5 (D5)B4:1.25', 86, 'y1')
line(erhu, 30, 1, 'G4:1.5 /D5:1.5 E5:2! D5:.5 B4:.5 (B4)A4:1.25', 84, 'y2')
line(erhu, 32, 1, 'D5:1 E5:.5 F5:1 E5:.5 D5:1 E5:1.5 G5:1.5 (G5)A5:2! G5:1 E5:1.5 G5:.5', 88, 'y3')
line(erhu, 35, 1, 'D5:1.5 A4:1.5 (D5)B4:1 A4:1.5 ~G4:2', 82, 'y4')
line(flute, 36, 3, 'A5:1 D5:1 G5:1.5', 62, 'y5')

# paws: the tune at double speed, from hand to hand
line(tranh, 38, 1, 'A5:.75 E5:.75 F#5:.75 E5:.25 F#5:.5 A5:.5', 84, 'p1')
line(tranh, 39, 1, 'B5:.75 F#5:.75 A5:.75 F#5:.25 E5:.25 D5:.25 E5:.5', 86, 'p1')
line(flute, 40, 1, 'D6:.5 B5:.25 A5:.25 B5:.5 D6:.25 E6:.75 D6:.25 B5:.25 A5:.5', 76, 'p2')
line(tranh, 41, 1, 'G5:.75 D5:.75 E5:.75 D5:.25 E5:.5 G5:.5', 84, 'p3')
line(flute, 42, 1, 'A5:.75 E5:.75 F#5:.5', 74, 'p4')
line(tranh, 42, 3, 'A4:.75 E4:.75 F#4:.5', 80, 'p4')
line(flute, 43, 1, 'B5:.75 F#5:.75 G#5:.5', 76, 'p5')
line(tranh, 43, 3, 'B4:.75 F#4:.75 G#4:.5', 82, 'p5')
line(flute, 44, 1, 'D6:.75 A5:.75 B5:.5', 79, 'p6')
line(tranh, 44, 3, 'D5:.75 A4:.75 B4:.5', 85, 'p6')
line(flute, 45, 1, 'E6:.75 B5:.75 C#6:2.25', 82, 'p7')
line(tranh, 45, 2.5, 'E5:.25 C#5:.25 B4:.5 A#4:.5 F#4:1', 80, 'p7')

# beast: the cello
line(cello, 46, 1, '/A3:2 E3:1.5 F#3:2 E3:.5 A3:1.5', 78, 'b1')  # the drops at the beast's pace
line(cello, 48, 1, '/B3:2 F#3:1.5 A3:2 F#3:.5 E3:.5 C#3:1', 80, 'b2')
line(cello, 50, 1, 'D4:1 B3:.5 A3:.5 B3:1 D4:.5 E4:1.5 D4:.5 B3:.5 A3:1.25', 86, 'b3')
line(cello, 52, 1, 'F#3:1 A3:.5 B3:1 A3:.5 F#3:1 E3:1 F#3:.5 E3:.5 D3:1.5', 80, 'b4')
line(erhu, 50, 2, '/E5:2 (E5)C5:.75', 70, 'w1')
line(erhu, 51, 2, '/D5:2 (D5)B4:.75', 70, 'w2')
line(erhu, 52, 2, '/C#5:2 (C#5)A4:.75', 70, 'w3')
line(erhu, 53, 2, '~B4:2', 68, 'w4')

# pivot: the climb, longer; D becomes C sharp
line(erhu, 54, 1, 'E4:.5 F#4:.5 /A4:1 F#4:.5 A4:.5 /B4:.75', 78, 'v1')
line(erhu, 55, 1, 'A4:.5 B4:.5 /D5:1 B4:.5 D5:.5 E5:.5', 82, 'v1')
line(erhu, 56, 1, '(E5)F#5:1.5! E5:.5 D5:1 (D5)B4:.75', 86, 'v2')
line(erhu, 57, 1, 'F#5:1.5 E5:.5 C#5:1! (C#5)B4:.5', 86, 'v3')
line(erhu, 58, 1, 'C#5:.5 E5:.5 /F#5:1 E5:.5 F#5:.5 /A5:1.5', 90, 'v4')
line(tranh, 59, 1, 'B5:1.5 F#5:1.5 A5:1', 86, 'v5')

# glow: the hook in A
line(erhu, 59, 4, 'F#4:.5 A4:.5', 84, 'g1')
line(erhu, 60, 1, 'B4:1.5 /F#5:1.5 A5:2! F#5:.5 E5:.5 (E5)C#5:1.25', 92, 'g1')
line(erhu, 62, 1, 'A4:1 B4:.5 /E5:1.5 F#5:1.5! A5:.5! F#5:.5 E5:.5 C#5:.5 B4:1', 91, 'g2')  # not the first chorus's fall: it lifts once more on the way down
line(erhu, 64, 1, 'E5:1 F#5:.5 G5:1 F#5:.5 E5:.5 C#5:.5 F#5:1.5 E5:.5 F5:1! E5:1.5 C#5:.5 E5:1.5 D5:.5 (D5)B4:.75', 92, 'g3')
line(erhu, 67, 1, 'E5:1.5 B4:1.5 (E5)C#5:1 B4:1.5 ~A4:2', 86, 'g4')
line(flute, 69, 1, 'B5:1.5 E5:1.5 A5:1', 66, 'g5')
line(erhu, 69, 4, 'A4:.5 B4:.5', 86, 'g6')
line(erhu, 70, 1, 'C#5:1.5! /A5:1.5! B5:2!! A5:.5 F#5:.5 E5:1 C#5:.5', 97, 'g6')
line(erhu, 72, 1, 'F#5:1.5 C#5:1.5 E5:1.5 F#5:1.5 A5:1.5!', 95, 'g7')
line(erhu, 74, 1, 'E5:1.5 B4:1.5 (E5)C#5:1.5 ~B4:2.25', 92, 'g8')
line(erhu, 76, 1, 'B4:.5 C#5:.5 E5:.5 F#5:.5 G#5:2! A5:3!', 95, 'g9')

# wake: the tune at rest; the three drops
line(erhu_st, 79, 1, '/A4:1.5 E4:1.5 F#4:1.5 E4:.5? F#4:.5 (B4)A4:1.75', 64, 'k1')
line(erhu_st, 81, 1, '/B4:1.5 F#4:1.5 A4:1.5 F#4:.5 ~E4:1.5', 64, 'k2')
line(erhu_st, 83, 1, '(B4)A4:2.5?', 62, 'k2')
line(tranh, 84, 1, 'A5:1.5 E5:1.5 /F#5:2.5', 62, 'k3')
line(tranh, 85, 3, 'A4:2??', 60, 'k3')

# the erhu under the flute in the second verse: long notes where the flute rests, C falling to B at the end
line(erhu, 19, 2, 'B4:1 D5:1.75 r:.25 E5:1.5 D5:.5 A4:1.75', 58, 'c1')
line(erhu, 21, 1, 'G4:1.5 B4:.5 D5:1.75 r:.25 C5:1.75 r:.25 (C5)B4:1 A4:.5', 60, 'c2')

# ---------------------------------------------------------------- chords as the parts take them
CHANGES = song.changes()
LEADS = [erhu_st, erhu, flute, tranh, cello]


def pc_set(symbol, order=(3, 4, 10, 11, 2, 6, 7, 0, 9, 5, 8, 1)):
    """The tones of a chord that ring together without a semitone, the ones that say most of it first."""
    c = parse(symbol)
    have = {(p - c['root']) % 12 for p in c['pcs']}
    out = []
    for d in order:
        if d in have and all((d - e) % 12 not in (1, 11) for e in out):
            out.append(d)
    return {(d + c['root']) % 12 for d in out}


def ladder(symbol, low, high):
    pcs = pc_set(symbol)
    return [p for p in range(low, high + 1) if p % 12 in pcs]


def low_of(symbol, floor=34):
    """The chord's bass in the octave from `floor`."""
    return floor + (parse(symbol)['bass'] - floor) % 12


def under(a, b, parts):
    return [n['pitch'] for p in parts for n in p.track['notes'] if n['on'] < b - 1e-6 and n['on'] + n['duration'] > a + 1e-6]


def plain(symbol):
    """The chord as the accompaniment voices it: the elevenths and thirteenths are left to the tune."""
    head, slash, bass_name = symbol.partition('/') if '6/9' not in symbol else (symbol, '', '')
    for long, short in (('maj13#11', 'maj7#11'), ('maj13', 'maj9'), ('13sus4', '9sus4'), ('m11', 'm7'), ('madd9', 'm'), ('13', '9')):
        if head.endswith(long):
            head = head[:-len(long)] + short
            break
    return head + slash + bass_name


VOICE_AS = {(32, 1): 'Dm7', (64, 1): 'Em7', (36, 1): 'Ebmaj7', (72, 1): 'Bm7', (46, 1): 'Bm7'}  # where the tune sings the tone next to the ninth


def voices(count, low, high, against, first=1, last=BARS, below_tune=True, start=None):
    """One voicing a chord for bars first..last, led as smoothly as it goes, kept under the tune."""
    ch = [c for c in CHANGES if first <= c[0] <= last]
    ag, ceil = [], []
    for bar, beat, _, beats in ch:
        a = at(bar, beat)
        tune = under(a, a + beats, [p for p in LEADS if p is not cello])
        ag.append(under(a, a + beats, against))
        ceil.append(max(low + 9, min(high, min(tune) - 1)) if tune and below_tune else high)
    got = voice_lead([VOICE_AS.get((c[0], c[1]), plain(c[2])) for c in ch], voices=count, low=low, high=high, against=ag, ceilings=ceil, start=start)
    return {at(c[0], c[1]): v for c, v in zip(ch, got)}


def sounding(table, t):
    return table[max(k for k in table if k <= t + 1e-6)]


def chord_now(t):
    b, q = divmod(t, 4)
    return song.chord_at(int(b) + 1, q + 1)


def fig(part, bar, text, vel, table, floor=31):
    """`beat:letters:beats`: L the bass, K the octave under it, M the octave over it, F the fifth over L; a b c d the
    voices from the lowest, A B C D an octave up."""
    for cell in text.split():
        beat, letters, dur = cell.split(':')
        v = vel + 7 * dur.count('!') - 8 * dur.count('?')
        dur = float(dur.strip('!?'))
        t = at(bar, float(beat))
        sym, vs, seen = chord_now(t), sounding(table, t), set()
        for c in letters:
            if c in 'LKMF':
                p = low_of(sym, floor) + {'L': 0, 'K': -12, 'M': 12, 'F': 7}[c]
                if p < 23:  # under B0 the low strings only rumble
                    p += 12
                if c == 'M' and any(abs(p - x) < 3 for x in vs):
                    continue
            else:
                k = 'abcde'.index(c.lower())
                if k >= len(vs):
                    continue
                p = vs[k] + (12 if c.isupper() else 0)
            if p not in seen:
                seen.add(p)
                part.note(bar, float(beat), p, dur, velocity=max(1, min(127, v - (3 if c in 'KM' else 0))))


SETTLED = []  # parts already written that the arpeggios keep a semitone's distance from


def arp(part, bar, beat, step, text, vel, low, high, dur=None, accents=()):
    """Steps of `step` beats up and down the chord's ladder: numbers are rungs from the lowest, `.` a rest."""
    for k, w in enumerate(text.split()):
        if w == '.':
            continue
        t = at(bar, beat) + k * step
        until = min([at(c[0], c[1]) for c in CHANGES if at(c[0], c[1]) > t + 1e-6] + [BARS * 4])
        long = min(dur or step, until - t)
        near = under(t, t + long, LEADS + SETTLED)
        rungs = [p for p in ladder(chord_now(t), low, high) if not any(abs(p - q) in (1, 13) for q in near)]
        p = rungs[min(int(w), len(rungs) - 1)]
        b, q = divmod(t, 4)
        part.note(int(b) + 1, round(q + 1, 4), p, long, velocity=vel + (8 if k in accents else 0))


def run(part, bar, beat, names, step, v0, v1, last=None):
    """A run that arrives on bar/beat with its last note."""
    n = len(names)
    for k, name in enumerate(names):
        t = at(bar, beat) - (n - 1 - k) * step
        b, q = divmod(t, 4)
        part.note(int(b) + 1, round(q + 1, 4), name, step if k < n - 1 else (last or step),
                  velocity=round(v0 + (v1 - v0) * k / max(1, n - 1)))


def hits(part, bar, text, vel):
    for cell in text.split():
        beat, key = cell.split(':')
        v = vel + 9 * key.count('!') - 11 * key.count('?')
        part.note(bar, float(beat), int(key.strip('!?')), 0.25, velocity=max(8, min(127, v)))


# ---------------------------------------------------------------- the bass, written out: plucked, then bowed
pluck_bass = song.part('pluck_bass', 'bass', 'bass_sneaky 0:32')
bass = song.part('bass', 'bass', 'vsco_extra 0:43')
PLUCKED = {
    15: 'B1:1.5 F#2:1.5 B2:1', 16: 'C#2:1.5 E2:.5 A2:1 E2:1', 17: 'D2:1.5 A2:1.5 F#2:1', 18: 'E2:1.5 B2:.5 E2:1 F#2:1',
    19: 'G2:1.5 D2:.5 G#2:1.5 E2:.5', 20: 'A2:1.5 E2:.5 F#2:1.5 D2:.5', 21: 'E2:1.5 B1:.5 A1:1.5 E2:.5', 22: 'F#2:1.5 C2:.5 B1:1.5 D#2:.5',
    38: 'D2:.75 A2:.75 D2:1 A1:.5 D2:1', 39: 'C2:.75 A2:.75 C2:1 E2:.5 C2:1', 40: 'B1:.75 D2:.75 G2:1 D2:.5 B1:1', 41: 'Bb1:.75 D2:.75 G2:1 D2:.5 Bb1:1',
    42: 'A1:.75 E2:.75 A2:1 F#2:.5 A1:1', 43: 'G#1:.75 D2:.75 G#2:1 F#2:.5 G#1:1', 44: 'G1:.75 D2:.75 G2:1 B1:.5 G1:1', 45: 'E2:1.5 B1:.5 F#2:1.5 C#2:.5',
}
BOWED = {
    23: 'E2:2 F#2:2', 24: 'G2:2 A2:2', 25: 'B2:2 A2:2', 26: 'A1:3.5?', 27: 'D2:4?',
    28: 'C2:1.5 G2:1.5 C3:1', 29: 'B1:1.5 D2:.5 G2:1 B1:1', 30: 'A1:1.5 E2:1.5 A2:1', 31: 'D2:1.5 A2:.5 D2:1 F#2:.5 E2:.5',
    32: 'D2:1.5 A2:.5 G1:1.5 D2:.5', 33: 'C2:1.5 G2:.5 Eb2:2', 34: 'B1:1.5 D2:.5 Bb1:1.5 F2:.5', 35: 'A1:1.5 E2:.5 D2:1.5 A1:.5',
    36: 'Eb2:4', 37: 'Eb2:2 A1:2',
    46: 'B1:4', 47: 'A1:4', 48: 'G1:4', 49: 'F#1:4', 50: 'F1:4', 51: 'E1:4', 52: 'D#2:4', 53: 'D2:4',
    54: 'E2:2 F#2:2', 55: 'G2:2 A2:2', 56: 'B2:2 A2:2', 57: 'F#2:2 G#2:2', 58: 'B2:2 C#2:2', 59: 'E2:2 E2:1 E1:1',
    60: 'D2:1.5 A2:1.5 D3:1', 61: 'C#2:1.5 E2:.5 A2:1 C#2:1', 62: 'B1:1.5 F#2:1.5 B2:1', 63: 'E2:1.5 B2:.5 E2:1 G#2:.5 F#2:.5',
    64: 'E2:1.5 B2:.5 A1:1.5 E2:.5', 65: 'D2:1.5 A2:.5 D2:1 F2:1', 66: 'C#2:1.5 E2:.5 C2:1.5 G2:.5', 67: 'B1:1.5 F#2:.5 E2:1.5 B1:.5',
    68: 'F2:3.5?', 69: 'F2:2? G2:2', 70: 'D2:1.5 A2:1.5 D3:1', 71: 'C#2:1.5 E2:.5 F#2:1.5 C#2:.5', 72: 'B1:1.5 F#2:.5 C#2:1.5 G#2:.5',
    73: 'D2:1.5 A2:.5 D#2:1.5 F#2:.5', 74: 'E2:1.5 B2:1.5 E2:1', 75: 'E2:1.5 B1:.5 E2:2', 76: 'E2:2 E1:2', 77: 'A1:4', 78: 'A1:4',
}
for bar, text in PLUCKED.items():
    line(pluck_bass, bar, 1, text, 74 if bar < 38 else 82)
for bar, text in BOWED.items():
    line(bass, bar, 1, text, {23: 62, 28: 76, 46: 70, 54: 74, 60: 88}[max(k for k in (23, 28, 46, 54, 60) if k <= bar)] - (10 if bar in (68, 69) else 0))
BASSES = [pluck_bass, bass]
sub = song.part('sub', 'bass', engine='synth', synth={'preset': 'sub_bass', 'amp': {'attack': 0.05, 'decay': 0.2, 'sustain': 0.9, 'release': 0.25}}, keys=(28, 39))
for bar, beat, symbol, beats in CHANGES:  # the root alone, in the bottom octave, where the bowed bass has little fundamental
    if 28 <= bar <= 35 or 46 <= bar <= 53 or 60 <= bar <= 67 or 70 <= bar <= 77:
        sub.note(bar, beat, low_of(symbol, 28), beats - 0.08, velocity=80)

if SKETCH:
    chords = song.part('chords', 'harmony', 'piano_salamander 0:0')
    for t, v in voices(4, 50, 67, LEADS + BASSES).items():
        beats = next(c[3] for c in CHANGES if at(c[0], c[1]) == t)
        chords.chord(int(t // 4) + 1, t % 4 + 1, v, beats, velocity=50)

# >>> arrangement
# ---------------------------------------------------------------- the mist: wine glasses, a slow pad, violas trembling far off
glass = song.part('glass', 'texture', 'vcsl_world 0:92')
for bar, beat, pitch, beats in [
        (1, 2, 'D6', 5), (1, 4, 'B5', 4.5), (3, 1.5, 'C#6', 5), (4, 1, 'A5', 4), (5, 1.5, 'D6', 4), (5, 3, 'B5', 4), (6, 3, 'D6', 5), (7, 4, 'B5', 4),
        (9, 1.5, 'B5', 5), (10, 3, 'D6', 4), (11, 2.5, 'F#5', 4), (12, 3, 'D6', 4), (13, 3, 'A5', 2),
        (46, 1.5, 'D6', 6), (47, 4, 'B5', 5), (49, 1.5, 'C#6', 4), (50, 2, 'B5', 4), (51, 4, 'B5', 4), (53, 1.5, 'D6', 3.5),
        (68, 1, 'E6', 5), (68, 3, 'B5', 4), (79, 1.5, 'E6', 6), (80, 3, 'C#6', 5), (81, 2.5, 'F#5', 5), (82, 3, 'B5', 3), (83, 2, 'E6', 6), (84, 3, 'C#6', 5)]:
    glass.note(bar, beat, pitch, beats, velocity=58)

pad = song.part('pad', 'texture', engine='surge', surge={'preset': 'vincent_zauhar/pads/new_age'}, keys=(36, 84))
PAD = [(2, 1, 4, 'D4 A4'), (3, 1, 8, 'E4 A4'), (5, 1, 4, 'B3 D4'), (6, 1, 4, 'D4 E4'), (7, 1, 4, 'B3 D4'), (8, 1, 4, 'A3 C#4'), (9, 1, 4, 'B3 D4'),
       (10, 1, 4, 'B3 D4'), (11, 1, 4, 'A3 D4'), (12, 1, 2, 'B3 D4'), (12, 3, 2, 'Bb3 D4'), (13, 1, 2, 'A3 D4'), (13, 3, 2, 'A3 D#4'), (14, 1, 2, 'G3 B3'), (14, 3, 2, 'G3 D4'),
       (46, 1, 4, 'D4 F#4'), (47, 1, 4, 'D4 F#4'), (48, 1, 4, 'D4 F#4'), (49, 1, 4, 'C#4 E4'), (50, 1, 4, 'A3 E4'), (51, 1, 4, 'B3 D4'), (52, 1, 4, 'A3 C#4'), (53, 1, 4, 'A3 D4'),
       (68, 1, 6, 'A3 E4'), (77, 1, 4, 'E4 A4'), (78, 1, 2, 'F4 A4'), (78, 3, 2, 'E4 A4'), (79, 1, 4, 'C#4 E4'), (80, 1, 4, 'C#4 E4'), (81, 1, 4, 'A3 C#4'), (82, 1, 4, 'B3 D4'), (83, 1, 4, 'B3 C#4'), (84, 1, 5, 'A3 C#4')]
for bar, beat, beats, names in PAD:
    for k, name in enumerate(names.split()):
        pad.note(bar, beat, name, beats, velocity=62 - 4 * k)

trem = song.part('trem', 'texture', 'vsco_strings 0:45')
line(trem, 11, 1, 'F#4:4 D4:2 Bb3:2 A3:4 G3:4', 46)
line(trem, 46, 1, 'F#4:4 F#4:4 D4:4 A3:8 B3:4 A3:4 B3:3', 54)

# ---------------------------------------------------------------- the bowed section
vn1 = song.part('violins1', 'countermelody', 'vsco_strings 0:40')
vn2 = song.part('violins2', 'harmony', 'vsco_strings 0:40')
va = song.part('violas', 'harmony', 'vsco_strings 0:41')
vc = song.part('cellos', 'harmony', 'vsco_strings 0:42')
VS = {}


def held(parts, first, last, low, high, vel, against, start=None):
    """The voices as lines: a tone two chords share is held over."""
    table = voices(len(parts), low, high, against, first, last, start=start)
    keys = sorted(table)
    end = at(last + 1)
    for i, part in enumerate(parts):
        k = 0
        while k < len(keys):
            j = k + 1
            while j < len(keys) and table[keys[j]][i] == table[keys[k]][i] and keys[j] - keys[k] < 6:
                j += 1
            stop = keys[j] if j < len(keys) else end
            b, q = divmod(keys[k], 4)
            part.note(int(b) + 1, q + 1, table[keys[k]][i], stop - keys[k], velocity=vel)
            k = j


# ooze: from below, one section after another
line(vc, 23, 1, 'E3:4 D3:4 F#3:4 E3:4 G3:4', 54)
line(va, 24, 1, 'F#3:2 G3:2 A3:2 A3:2 G3:4 A3:4', 54)
line(vn2, 25, 1, 'D4:2 D4:2 C4:4 C4:4', 56)
# yawn: the pad moves inside, the first violins answer in the tune's long notes
line(vn1, 28, 1, 'G4:3 A4:.5 B4:.5 D5:2 G4:1.5 B4:.5 C5:2 E4:1 G4:1 C5:1.5 A4:.5 F#4:1 A4:.5 C5:.5', 62)
line(vn1, 32, 1, 'A4:2 B4:2 B4:1 D5:1 C5:1 Eb5:1 D5:2 A4:1 D5:1 C5:2 G4:1 F#4:1', 66)
held([vc, va, vn2], 28, 35, 52, 67, 66, BASSES + [vn1, erhu])
line(vc, 36, 1, 'G3:6 E3:2', 58)
line(va, 36, 1, 'Bb3:4 A3:2 G3:2', 58)
line(vn2, 36, 1, 'D4:6 D4:2', 58)
line(vn1, 36, 1, 'D5:4 r:4', 60)
# beast: only the upper strings, late
line(vn2, 50, 1, 'A4:4 G4:2 A4:2 A4:4 F#4:3.5', 52)
line(va, 50, 1, 'E4:4 D4:4 C#4:4 D4:3.5', 52)
# pivot: the climb, bowed under the pulse
line(vc, 54, 1, 'E3:4 D3:4 F#3:4 E3:4 F#3:2 E3:2 D3:2 A3:2', 66)
line(va, 54, 1, 'G3:2 A3:2 B3:2 B3:2 A3:2 A3:2 A3:2 B3:2 D4:2 C#4:2 B3:2 A3:2', 66)
line(vn2, 56, 1, 'D4:2 D4:2 E4:2 C#4:2 F#4:2 A4:2 F#4:2 D4:2', 70)
line(vn1, 57, 3, 'E4:2 A4:2 C#5:2 D5:1 E5:1 F#5:2', 74)
# glow
line(vc, 60, 1, 'F#3:3 A3:.5 B3:.5 C#4:1.5 B3:.5 A3:2 F#3:3 E3:.5 F#3:.5 A3:2 G#3:2 G3:3 A3:1 A3:4 E3:3 G3:1 F#3:2 B3:2 A3:6 B3:2', 82)
line(va, 60, 1, 'C#4:3 B3:1 A3:2 C#4:2 D4:4 D4:4 D4:2 C#4:2 C#4:2 D4:2 A3:2 B3:2 A3:2 B3:2 C4:6 D4:2', 80)
line(vn2, 60, 1, 'F#4:4 E4:4 E4:4 F#4:2 E4:2 G4:3 F#4:1 F#4:2 F4:2 E4:2 D4:2 D4:4 E4:6 G4:2', 80)
line(vn1, 60, 1, 'A4:3 B4:.5 C#5:.5 E5:2 A4:1.5 C#5:.5 F#4:1.5 A4:1.5 C#5:.5 E5:.5 D5:1.5 B4:.5 G#4:1.5 E4:.5 B4:2 C#5:2 A4:2 B4:2 A4:2 G4:2 F#4:2 A4:2', 80)
line(vn1, 69, 3, 'D5:1 A4:.5 B4:.5 C#5:1.5 A5:1.5 B5:2 A5:.5 F#5:.5 E5:1 C#5:.5 r:.5 F#5:1.5 C#5:1.5 E5:1.5 F#5:1.5 A5:1.5 r:.5 E5:1.5 B4:1.5 C#5:1.5 B4:1.5 F#5:1 E5:1 B4:.5 C#5:.5 E5:.5 F#5:.5 G#5:2 A5:4 A5:4', 86)
line(vn2, 70, 1, 'A4:4 A4:4 A4:2 G#4:2 A4:4 A4:4 A4:2 B4:3 D5:3 C#5:4 D5:2 C#5:4', 84)
line(va, 70, 1, 'F#4:2 E4:2 E4:2 C#4:2 F#4:2 E4:2 E4:2 F#4:2 E4:4 F#4:2 D4:2 F#4:2 E4:2 E4:4 F4:2 E4:6', 84)
line(vc, 70, 1, 'F#3:1 A3:.5 D4:1.5 C#4:1 C#4:2 A3:2 D4:1.5 C#4:.5 B3:1 G#3:1 A3:1 D4:1 C#4:1 A3:1 E4:1.5 C#4:.5 B3:1 A3:1 A3:2 F#3:1 A3:1 D4:2 B3:1 G#3:1 A3:4 A3:4 A3:6', 90)
# wake: they leave one by one
line(vn2, 80, 1, 'C#4:4 C#4:3', 50)
line(va, 80, 3, 'A3:4 r:2 B3:3', 48)

# ---------------------------------------------------------------- piano
BOWED_PARTS = [vn1, vn2, va, vc]
VP = {**voices(4, 52, 67, LEADS + BASSES + BOWED_PARTS, 15), **voices(3, 50, 66, LEADS + BASSES + [trem], 1, 14)}
piano = song.part('piano', 'harmony', 'piano_salamander 0:0')
PIANO = {
    # mist: a chord let ring, the space after it left open
    7: '1:L:4 2.5:abc:2.5 4:C:1?', 8: '1:L:4 2:ab:3 4.5:C:.5??', 9: '1:L:4 2:a:3 2.5:b:2.5 3:c:2', 10: '1:L:4 1.5:F:3 3:abc:2',
    11: '1:L:2 2:abc:1 3:L:2 3.5:bc:1.5', 12: '1:L:2 1.5:ab:1.5 2.5:c:.5 3:L:2 4:abc:1', 13: '1:L:2 2:bc:1 3:L:2 3.5:abc:1.5', 14: '1:L:2 2:a:1 2.5:b:.5 3:L:2 3.5:b:1.5 4:c:1',
    # azurite: off the beat, under the plucks
    15: '1:ac:1.5? 2.5:bd:1.5', 16: '1.5:abd:1 4:bc:1?', 17: '1:bd:1.5? 2.5:ac:2.5', 18: '1.5:abc:1.5 3.5:abd:1.5?',
    19: '1:bcd:1.5 3:abd:1.5? 4.5:c:.5', 20: '1.5:abc:1.5 3:bd:2?', 21: '1:acd:2? 3.5:abd:1.5', 22: '1:abc:2? 3:bcd:1.5 4.5:a:.5',
    # ooze: the pulse starts, in halves, then in eighths
    23: '1:La:2 2:bcd:1 3:La:2 4:bcd:1', 24: '1:La:2 1.5:b:1.5 2:cd:1 3:La:2 3.5:b:1.5 4:cd:1', 25: '1:La:2! 1.5:bcd:.5 2:bcd:.5 2.5:bcd:.5 3:La:2 3.5:bcd:.5 4:bcd:.5! 4.5:bcd:.5',
    26: '1:Lab:4? 2.5:cd:2.5??', 27: '1:L:4? 2:ab:3??',
    # yawn: three, three and two
    28: '1:LM:1.5! 1:bcd:1.5 2.5:bcd:1.5 4:acd:1', 29: '1:LM:1.5 1:bcd:1.5 2.5:abd:1 3.5:c:.5 4:bcd:1', 30: '1:LM:1.5 1:acd:1.5 2.5:bcd:1.5 4:abc:1', 31: '1:LM:1.5 1:bcd:1.5 2.5:abd:.5 3:LM:1 3:bcd:1 4:abc:.5 4.5:d:.5',
    32: '1:LM:1.4! 1:bcd:1.5 2.5:abd:.5 3:LM:1.4 3:bcd:1.5 4.5:acd:.5', 33: '1:LM:1.4 1:bcd:1.5 2.5:acd:.5 3:LM:1.4 3.5:bcd:1 4.5:a:.5', 34: '1:LM:1.4 1:bcd:1.5 2.5:abd:.5 3:LM:1.4! 3:bcd:2', 35: '1:LM:1.4 1:bcd:1.5 2.5:acd:.5 3:LM:1.4 3.5:bcd:.5 4:abc:1',
    36: '1:LM:4! 1:abcd:4', 37: '1.5:B:1? 2:C:1? 3:L:2? 3.5:abc:1.5??',
    # beast: low
    46: '1:KL:4 2.5:F:2.5??', 47: '1:KL:4 3:M:2??', 48: '1:KL:4 2.5:F:2.5??', 49: '1:KL:4 3:F:2?? 4:M:1??', 50: '1:KL:4! 2:ab:3?', 51: '1:KL:4 2:abc:3?', 52: '1:LM:4 2:abc:3?', 53: '1:LM:4 2:ab:1.5? 3.5:bc:1.5?',
    # pivot: eighths, thicker each bar
    54: '1:La:2 1.5:bc:.5 2:bc:.5! 2.5:bcd:.5 3:La:2 3.5:bc:.5 4:bcd:.5! 4.5:bc:.5', 55: '1:La:2 1.5:bcd:.5 2.5:bcd:.5! 3:La:2 3.5:bcd:.5 4:bcd:.5! 4.5:bcd:.5',
    56: '1:LMa:2! 1.5:bcd:.5 2:bcd:.5 2.5:bcd:.5! 3:LMa:2 3.5:bcd:.5 4:bcd:.5! 4.5:bcd:.5', 57: '1:LMa:2 1.5:bcd:.5! 2.5:bcd:.5 3:LMa:2! 3.5:bcd:.5 4:bcd:.5! 4.5:acd:.5',
    58: '1:LMa:2! 1.5:bcd:.5 2:bcd:.5 2.5:bcd:.5! 3:LMa:2! 3.5:bcd:.5 4:bcd:.5! 4.5:bcd:.5', 59: '1:LMab:1.5! 1:cd:1.5! 2.5:LMab:1.5! 2.5:cd:1.5 4:LMab:1! 4:cd:1!',
    # glow
    60: '1:KL:1.5! 1:abcd:1.5! 2.5:bcd:1.5 4:acd:1', 61: '1:LM:1.5! 1:bcd:1.5 2.5:abd:1 3.5:c:.5 4:LM:1 4:bcd:1', 62: '1:KL:1.5! 1:acd:1.5 2.5:bcd:1.5 4:abcd:1', 63: '1:LM:1.5! 1:bcd:1.5 2.5:acd:.5 3:LM:1 3:bcd:1 4:abc:.5 4.5:d:.5',
    64: '1:LM:1.4! 1:bcd:1.5 2.5:abd:.5 3:KL:1.4! 3:bcd:1.5 4.5:acd:.5', 65: '1:LM:1.4! 1:bcd:1.5 2.5:acd:.5 3:LM:1 3:bcd:1 4:abd:1', 66: '1:LM:1.4! 1:bcd:1.5 2.5:abd:.5 3:LM:1.4! 3:bcd:2', 67: '1:KL:1.4 1:bcd:1.5 2.5:acd:.5 3:LM:1.4 3.5:bcd:.5 4:abc:1',
    68: '1:LM:4? 1:abcd:4? 3:C:1?? 3.5:D:1.5??', 69: '1.5:B:1?? 2:C:1? 3:LM:2? 3.5:abc:1.5?',
    70: '1:KL:4!', 71: '1:LM:1.4! 3:LM:1.4', 72: '1:KL:1.4! 3:LM:1.4', 73: '1:LM:1.4! 3:LM:1.4', 74: '1:KL:2! 2.5:F:1.5 4:L:1', 75: '1:KL:2 3:KL:2!', 76: '1:LM:2! 3:KL:2!',
    77: '1:KL:4! 1:abcd:4!', 78: '1:L:4? 1:abc:2?? 3:abc:2??',
    # wake
    79: '1:L:4? 2.5:abc:2.5?', 80: '1:L:4? 3:bcd:2??', 81: '1:L:4? 2.5:abd:2.5??', 82: '1:L:4? 3:abc:2??', 83: '1:L:4?? 1.5:F:3.5??',
}
SETTLED += BOWED_PARTS
VP[at(36)] = [55, 58, 62, 67]
PV = [(7, 50), (15, 50), (23, 56), (28, 70), (36, 62), (46, 58), (54, 64), (60, 80), (68, 66), (70, 86), (77, 80), (78, 62), (79, 52)]
for bar, text in PIANO.items():
    fig(piano, bar, text, max(p for p in PV if p[0] <= bar)[1], VP)
# the right hand opens into sixteenths for the widest phrase
ROLL = {70: '1 3 5 7 6 5 3 5 4 6 8 7 5 4 3 2', 71: '0 2 4 6 5 4 2 4 3 5 7 8 7 5 4 3', 72: '1 3 5 6 8 6 5 3 2 4 6 7 6 4 3 1', 73: '0 2 4 5 7 5 4 2 3 5 6 8 7 6 5 3',
        74: '2 4 6 7 8 7 6 4 3 5 7 8 6 5 4 3', 75: '1 3 4 6 5 4 3 1 2 4 6 7 6 7 8 9', 76: '0 2 3 5 4 6 5 7 6 8 7 9 8 7 6 8'}
for bar, text in ROLL.items():
    arp(piano, bar, 1, 0.25, text, 68, 57, 86, accents=(0, 6, 12))
run(piano, 78, 1, ['A5', 'F#5', 'E5', 'C#5', 'B4', 'A4'], 0.5, 62, 46, last=1)

# ---------------------------------------------------------------- the plucked strings
SETTLED += [piano]
harp = song.part('harp', 'rhythm', 'vcsl_world 0:46')
for bar, text in {3: 'F#2:4 r:4', 4: 'C#3:1.5? E3:2.5?', 5: 'E2:4', 6: 'A2:1.5 E3:2.5?'}.items():
    line(harp, bar, 1, text, 78)
HARP = {  # eighths under the flute; rungs of each chord's ladder
    15: '0 2 4 3 5 4 2 1', 16: '1 3 2 4 6 4 3 2', 17: '0 2 3 5 4 6 5 3', 18: '1 2 4 3 0 2 4 5', 19: '2 4 3 5 1 3 5 4', 20: '1 3 5 4 2 4 6 5', 21: '0 2 4 5 1 3 4 6', 22: '0 2 3 4 5 4 3 1',
    28: '0 2 4 6 7 6 4 3', 29: '1 3 4 6 5 3 4 2', 30: '0 2 3 5 6 5 3 4', 31: '1 3 5 4 2 4 5 7', 32: '0 2 4 5 1 3 5 6', 33: '1 3 4 6 5 4 6 7', 34: '0 2 4 3 1 3 5 4', 35: '0 1 3 4 2 3 5 6'}
for bar, text in HARP.items():
    arp(harp, bar, 1, 0.5, text, 58 if bar < 28 else 64, 50 if bar < 28 else 55, 76 if bar < 28 else 81, dur=1.0, accents=(0, 3, 6))
PAWS = {  # sixteenths between the feet of the tune
    38: '. . 1 . . 3 . 2 . . 3 . 1 . 2 .', 39: '. 1 . . 2 . . 3 . 2 . 1 . . 3 .', 40: '. . 2 . 0 . 3 . . 1 . 3 . 2 . 1', 41: '. 2 . . 1 . . 3 . . 2 . 1 . 3 .',
    42: '. . 1 3 . . 2 . . . 3 1 . . 2 .', 43: '. . 3 2 . . 1 . . . 2 3 . . 1 .', 44: '. . 2 3 . 1 . 3 . . 3 2 . 1 . 2', 45: '. . 1 . 3 . 2 . . 0 . 1 . 2 . 3'}
for bar, text in PAWS.items():
    arp(harp, bar, 1, 0.25, text, 70, 54, 76, dur=0.5)
GLOW_HARP = {60: '0 2 4 6 7 6 4 5', 61: '1 3 5 6 4 3 5 4', 62: '0 2 4 5 7 5 4 6', 63: '1 3 4 6 5 4 6 7', 64: '0 2 4 6 1 3 5 7', 65: '1 3 5 4 2 4 6 5', 66: '0 2 4 5 1 3 5 4', 67: '0 2 3 5 1 3 4 6',
             70: '0 2 4 6 8 6 5 7', 71: '1 3 5 7 2 4 6 5', 72: '0 2 4 6 1 3 5 7', 73: '1 3 5 6 2 4 6 8', 74: '0 2 4 6 7 5 6 4', 75: '1 2 4 5 3 5 6 7', 76: '0 2 4 6 3 5 7 8'}
for bar, text in GLOW_HARP.items():
    arp(harp, bar, 1, 0.5, text, 74, 55, 83, dur=1.0, accents=(0, 3, 6))
run(harp, 28, 1, ['A3', 'B3', 'D4', 'E4', 'G4', 'A4', 'B4', 'D5', 'E5', 'G5'], 0.125, 44, 68, last=0.5)
run(harp, 60, 1, ['B3', 'D4', 'E4', 'F#4', 'A4', 'B4', 'D5', 'E5', 'F#5', 'A5'], 0.125, 52, 82, last=0.5)
run(harp, 70, 1, ['G3', 'A3', 'B3', 'D4', 'E4', 'G4', 'A4', 'B4', 'D5', 'E5'], 0.125, 48, 80, last=0.5)
line(harp, 77, 1, 'A2:.5 E3:.5 B3:.5 C#4:.5 E4:.5 A4:.5 B4:.5 E5:.5 F5:.5? D5:.5? A4:.5? F4:.5? E4:1? A3:1??', 74)

zither = song.part('zither', 'rhythm', 'vcsl_world 0:107')
run(zither, 15, 1, ['D4', 'E4', 'F#4', 'A4', 'B4', 'D5', 'E5', 'F#5'], 0.125, 48, 66, last=1)
for bar, beat, text in [(16, 3.5, 'E5:.25 C#5:.25 B4:.25 A4:.25 F#4:.5'), (18, 4, 'E5:.25 F#5:.25 E5:.25 D5:.25'), (19, 1, 'B4:1?'), (20, 3.5, 'A5:.25 F#5:.25 D5:.25 F#5:.25 A4:.5'),
                        (22, 3, 'D#5:.25 F#5:.25 A5:.25 F#5:.25 D#5:.5 B4:.5'),
                        (29, 3.5, 'B5:.25 A5:.25 G5:.25 E5:.25 D5:.5'), (31, 3.75, 'D5:.25 F#5:.25 A5:.25 C6:.25 B5:.25'), (34, 3, 'E5:.25 D5:.25 A4:.25 D5:.25 E5:.25 A5:.25 D5:.5'), (35, 4, 'B4:.25 D5:.25 G5:.25 A5:.25'),
                        (61, 3.5, 'B5:.25 A5:.25 F#5:.25 E5:.25 C#5:.5'), (63, 3.75, 'E5:.25 G#5:.25 B5:.25 D5:.25 E5:.25'), (66, 3, 'E5:.25 G5:.25 B5:.25 G5:.25 D5:.25 E5:.25 G5:.5'), (67, 4, 'C#5:.25 E5:.25 A5:.25 B5:.25'),
                        (69, 3, 'D5:.25 E5:.25 G5:.25 A5:.25 B5:.25 A5:.25 G5:.25 B5:.25')]:
    line(zither, bar, beat, text, 62 if bar < 28 else 70 if bar < 60 else 82)
for bar, text in {70: '3 . 5 4 . 6 5 . 7 6 . 5 . 4 . 5', 71: '4 . 3 5 . 4 6 . 5 . 6 7 . 5 . 6', 72: '3 . 5 4 . 6 7 . 5 4 . 6 . 5 . 4', 73: '5 . 4 6 . 5 7 . 4 . 5 6 . 7 . 5',
                  74: '6 . 5 4 . 5 . 6 7 . 5 . 6 . 4 .', 75: '3 . 4 5 . 4 6 . 5 . 6 . 7 . 6 .', 76: '4 . 5 6 . 5 7 . 6 . 7 . 5 6 7 6'}.items():
    arp(zither, bar, 1, 0.25, text, 74, 57, 84, dur=0.5, accents=(0, 3, 6))

psaltery = song.part('psaltery', 'accent', 'vcsl_world 0:15')
for bar, beat, text in [(15, 4, 'F#6:1'), (17, 2.5, 'E6:1.5 F#6:1'), (19, 4, 'F#6:1'), (21, 2.5, 'D6:1.5 A5:1'), (38, 4.5, 'E6:.5'), (39, 4, 'D6:.5 E6:.5'), (40, 4.5, 'D6:.5'), (41, 4.5, 'D6:.5'), (42, 2.5, 'E6:.5 F#6:.5'), (44, 2.5, 'F#6:.5 D6:.5'), (45, 4, 'C#6:.5 E6:.5'),
                        (60, 1, 'F#6:1'), (62, 1, 'D6:1.5 F#6:1'), (64, 1, 'D6:1'), (66, 1, 'E6:1'), (70, 1, 'F#6:1.5 E6:1.5 C#6:1'), (72, 1, 'F#6:1.5 D6:.5'), (74, 1, 'E6:1 C#6:1'), (77, 1, 'E6:2'), (85, 1, 'E6:2?')]:
    line(psaltery, bar, beat, text, 60 if bar < 60 else 72)

pizz = song.part('pizz', 'rhythm', 'vsco_strings 2:41')
VZ = voices(3, 53, 69, BASSES, 38, 45, below_tune=False)
for bar, text in {38: '1.75:ab:.5 2.5:bc:.5! 3.75:ab:.5 4.5:bc:.5', 39: '1.75:bc:.5 2.75:ab:.5 3.5:bc:.5! 4.5:a:.5', 40: '1.75:ab:.5 2.5:bc:.5! 3.75:bc:.5 4.5:ab:.5', 41: '1.75:bc:.5! 2.75:ab:.5 3.5:bc:.5 4.25:a:.25 4.5:b:.5',
                  42: '1:abc:.5 1.75:bc:.5 3:abc:.5 3.75:bc:.5!', 43: '1:abc:.5! 1.75:bc:.5 3:abc:.5 3.75:ab:.5', 44: '1:abc:.5! 1.75:bc:.5 2.5:ab:.5 3:abc:.5! 3.75:bc:.5 4.5:ab:.5', 45: '1:abc:.5! 1.75:bc:.5 2.5:ab:.5 3:abc:.5 3.5:bc:.5 4:abc:1!'}.items():
    fig(pizz, bar, text, 74, VZ)

spic = song.part('spiccato', 'rhythm', 'vsco_strings 1:40')
spiv = song.part('spiccato_low', 'rhythm', 'vsco_strings 1:41')
VQ = voices(4, 54, 74, BASSES + BOWED_PARTS, 54, 77, below_tune=False)
for bar, hi, lo in [(55, '', '3:a:.5 3.5:b:.5 4:a:.5! 4.5:b:.5'), (56, '3:c:.5 3.5:d:.5 4:c:.5! 4.5:d:.5', '1:a:.5! 1.5:b:.5 2:a:.5 2.5:b:.5! 3:a:.5 3.5:b:.5 4:a:.5! 4.5:b:.5'),
                    (57, '1:c:.5! 1.5:d:.5 2:c:.5 2.5:d:.5! 3:c:.5 3.5:d:.5 4:d:.5! 4.5:c:.5', '1:b:.5! 1.5:a:.5 2:b:.5 2.5:a:.5! 3:b:.5 3.5:a:.5 4:b:.5! 4.5:a:.5'),
                    (58, '1:c:.5! 1.5:d:.25 1.75:d:.25 2:c:.5 2.5:d:.5! 3:c:.5 3.5:d:.25 3.75:d:.25 4:d:.5! 4.5:c:.5', '1:a:.5! 1.5:b:.5 2:a:.5 2.5:b:.5! 3:a:.5 3.5:b:.5 4:b:.5! 4.5:a:.5'),
                    (59, '1:cd:.5! 1.5:d:.25 1.75:d:.25 2:c:.5 2.5:cd:.5! 3:c:.5 3.5:d:.25 3.75:d:.25 4:cd:.5! 4.5:cd:.5!', '1:ab:.5! 1.5:a:.5 2:b:.5 2.5:ab:.5! 3:a:.5 3.5:b:.5 4:ab:.5! 4.5:ab:.5!')]:
    if hi:
        fig(spic, bar, hi, 74, VQ)
    fig(spiv, bar, lo, 74, VQ)
for bar in (64, 65, 66):  # and once more under the borrowed chords
    fig(spiv, bar, '1.5:a:.5 2:b:.5 2.5:a:.5! 3.5:b:.5 4:a:.5! 4.5:b:.5' if bar % 2 else '1.5:b:.5 2:a:.5 2.5:b:.5! 3.5:a:.5 4:b:.5! 4.5:a:.5', 76, VQ)
for bar, text in {74: '1.5:c:.5 2:d:.5 2.5:c:.5! 3.5:d:.5 4:c:.5! 4.5:d:.5', 75: '1:c:.5! 1.5:d:.5 2:c:.5 2.5:d:.5! 3:c:.5 3.5:d:.25 3.75:d:.25 4:c:.5! 4.5:d:.5', 76: '1:cd:.5! 1.5:d:.25 1.75:d:.25 2:c:.5 2.5:cd:.5! 3:c:.25 3.25:c:.25 3.5:d:.25 3.75:d:.25 4:cd:.5! 4.5:cd:.5!'}.items():
    fig(spic, bar, text, 78, VQ)

# ---------------------------------------------------------------- the flutes answer
aflute = song.part('alto_flute', 'countermelody', 'iowa_winds 0:73')
for bar, beat, text, v in [(8, 3.5, 'C#5:.5 E5:.5 F#5:1', 58), (10, 3.5, 'B4:.5 D5:.5 E5:.5', 58), (12, 3.5, 'D5:.5 G5:1', 60), (14, 3.5, 'A4:.5 D5:.5 E5:.5', 60),
                           (27, 3, 'C5:.5 D5:.5 G4:1', 58), (29, 3.5, 'D5:.5 G5:.5 B5:1', 68), (31, 3.5, 'C5:.5 F#5:.5 A5:1', 68), 
                           (47, 3.5, 'B4:.5 D5:.5 F#5:1.5', 58), (49, 3.5, 'E4:.5 A4:.5 C#5:.75', 58),
                           (80, 3.5, 'C#5:.5 E5:.5 F#5:1.5', 56), (82, 3.5, 'A4:.5 B4:.5 E5:2', 54)]:
    line(aflute, bar, beat, text, v)
flute2 = song.part('flute_high', 'countermelody', 'vsco 0:73')
for bar, beat, text, v in [(61, 3.5, 'A5:.5 C#6:.5 E6:1', 78), (63, 3.5, 'G#5:.5 B5:.5 D6:1', 78), (66, 3.5, 'G5:.5 B5:.5 D6:1', 80), (74, 3, 'A5:1 C#6:1.5 D6:1 C#6:.5 B5:1 C#6:.5 D6:.5 E6:1 D6:2 B5:1 C#6:3', 82)]:
    line(flute2, bar, beat, text, v)

# ---------------------------------------------------------------- percussion
frame = song.part('frame_drums', 'drums', 'vcsl_world 128:25')   # 35 large, 36 its muted stroke, 37 small, 38 muted
FRAME = {
    20: '3:37?? 4:38??', 21: '1:37? 2.5:38? 4:38??', 22: '1:37? 2.5:38? 3:37? 4:38? 4.5:38??',
    28: '1:35! 2.5:37 3.25:38? 4:37?', 29: '1:35 2:38? 2.5:37 3.5:38? 4:37 4.5:38?', 30: '1:35! 1.75:38? 2.5:37 3.25:38? 4:37?', 31: '1:35 2.5:37 3:35? 3.5:38? 4:37 4.25:38? 4.5:37? 4.75:38?',
    32: '1:35! 2:38? 2.5:37 3:35 3.75:38? 4.5:37?', 33: '1:35 1.75:38? 2.5:37 3:35? 3.5:38? 4:37 4.5:38?', 34: '1:35! 2.5:37 3:35! 4:38? 4.5:37?', 35: '1:35 2:38? 2.5:37 3:35? 3.5:37 4:37? 4.25:38? 4.5:37 4.75:37?', 36: '1:35!',
    38: '1:37! 1.5:38? 1.75:37 2.25:38? 2.5:37! 3:38? 3.5:37 3.75:38? 4:37 4.5:38?', 39: '1:37! 1.5:38? 1.75:37 2.5:37! 3:38? 3.25:38? 3.5:37 4:37? 4.5:38 4.75:38?', 40: '1:37! 1.25:38? 1.75:37 2.25:38? 2.5:37! 3:38? 3.5:37 4:37 4.25:38? 4.5:38?', 41: '1:37! 1.5:38? 1.75:37 2.5:37! 3:38? 3.5:37 3.75:38? 4:37 4.25:37? 4.5:37 4.75:38?',
    42: '1:37! 1.75:37 2.5:38? 3:37! 3.75:37 4.5:38?', 43: '1:37! 1.25:38? 1.75:37 2.5:38? 3:37! 3.25:38? 3.75:37 4.5:38?', 44: '1:37! 1.25:38? 1.75:37 2.25:38? 2.5:37 3:37! 3.25:38? 3.75:37 4.25:38? 4.5:37', 45: '1:37! 1.75:37 2.5:37! 3:36? 3.5:36?',
    47: '3:36? 4:36??', 49: '3:36? 4:36?', 51: '3:36? 3.5:36?? 4:36?', 53: '3:36 4:36? 4.5:36?',
    54: '1:35 2.5:36? 3:35? 4:36?', 55: '1:35 2:36? 2.5:36 3:35? 3.5:36? 4:36', 56: '1:35! 1.5:36? 2.5:35? 3:35 3.5:36? 4:35? 4.5:36?', 57: '1:35! 1.5:36? 2:36? 2.5:35 3:35! 3.5:36? 4:35 4.5:36',
    58: '1:35! 1.5:36 2:36? 2.5:35 3:35! 3.5:36 4:35 4.5:36', 59: '1:35! 1.5:36 1.75:36? 2:36 2.5:35! 3:36 3.25:36? 3.5:36 3.75:36 4:35! 4.25:35 4.5:35! 4.75:35!',
    60: '1:35! 1.75:36? 2.5:35 3.25:36? 4:35 4.5:36?', 61: '1:35! 2:36? 2.5:35 3.5:36? 4:35 4.25:36? 4.5:35?', 62: '1:35! 1.75:36? 2.5:35 3:36? 3.25:36? 4:35 4.5:36?', 63: '1:35! 2:36? 2.5:35 3:35 3.5:36? 4:35 4.25:36 4.5:35 4.75:36',
    64: '1:35! 1.5:36? 2.5:35 3:35! 3.5:36? 4.5:35', 65: '1:35! 1.75:36? 2.5:35 3:35 3.75:36? 4:35 4.5:36?', 66: '1:35! 2:36? 2.5:35 3:35! 4:36? 4.5:35', 67: '1:35! 1.5:36? 2.5:35 3:35 3.5:36 4:35 4.25:36? 4.5:35 4.75:35?', 68: '1:35?',
    70: '1:35! 1.5:36? 1.75:36 2.5:35! 3:36? 3.25:36 4:35! 4.5:36', 71: '1:35! 1.75:36 2.25:36? 2.5:35 3:35! 3.5:36 4:35 4.25:36? 4.5:35 4.75:36', 72: '1:35! 1.5:36? 1.75:36 2.5:35 3:35! 3.25:36? 3.5:36 4.5:35', 73: '1:35! 1.75:36 2.5:35 3:35! 3.5:36 3.75:36? 4:35 4.5:35 4.75:36',
    74: '1:35! 1.5:36? 1.75:36 2.5:35! 3:36? 3.5:36 4:35! 4.5:36', 75: '1:35! 1.5:36 2:35 2.5:35 3:35! 3.5:36 3.75:36 4:35 4.25:36 4.5:35 4.75:36', 76: '1:35! 1.5:35 2:35 2.25:36 2.5:35! 2.75:36 3:35 3.25:35 3.5:35! 3.75:35 4:35! 4.5:35!', 77: '1:35!',
}
for bar, text in FRAME.items():
    hits(frame, bar, text, 92 if bar < 28 else 84 if bar < 38 else 95 if bar < 46 else 78 if bar < 54 else 80 if bar < 60 else 90)

shaker = song.part('shaker', 'drums', 'vcsl_world 128:25')
for first, last, step, vel in [(19, 22, 0.5, 38), (28, 35, 0.5, 44), (38, 45, 0.25, 70), (57, 59, 0.5, 46), (60, 67, 0.25, 82), (70, 76, 0.25, 90)]:
    for bar in range(first, last + 1):
        for k in range(int(4 / step)):
            pos = k * step
            if bar in (45, 76) and pos >= 3:
                continue
            if step == 0.25 and (k + bar) % 8 == 7:  # a hole that moves by a sixteenth each bar
                continue
            strong = pos in (0, 1.5, 3) if step == 0.5 or bar < 46 else pos % 2 == 1
            shaker.note(bar, 1 + pos, 71 if step == 0.25 else 70, 0.25, velocity=vel + (12 if strong else 0) - (10 if pos % 0.5 else 0))

big = song.part('big_drum', 'drums', 'vcsl 128:48')
for bar, text in {46: '1:36', 47: '1:36? 3.5:36??', 48: '1:36', 49: '1:36? 3.5:36??', 50: '1:36! 4:36??', 51: '1:36 3.5:36?', 52: '1:36! 3:36??', 53: '1:36 2.5:36? 4:36?',
                  56: '1:36?', 57: '1:36 3:36?', 58: '1:36 3:36', 59: '1:36 2.5:36 4:36', 60: '1:36! 4:36?', 61: '1:36 4:36?', 62: '1:36! 4:36?', 63: '1:36 3:36?', 64: '1:36! 3:36', 65: '1:36 3:36?', 66: '1:36! 3:36', 67: '1:36 3:36? 4:36?',
                  70: '1:36! 2.5:36? 4:36', 71: '1:36! 3:36 4.5:36?', 72: '1:36! 2.5:36? 3:36', 73: '1:36! 3:36 4.5:36?', 74: '1:36! 2.5:36 4:36', 75: '1:36! 3:36!', 76: '1:36! 2:36? 3:36 4:36', 77: '1:36!!'}.items():
    hits(big, bar, text, 72 if bar < 54 else 84)

timpani = song.part('timpani', 'accent', 'vcsl 0:47')
for k in range(8):
    timpani.note(59, 3 + k * 0.25, 'E2', 0.25, velocity=46 + 5 * k)
line(timpani, 60, 1, 'D2:2 r:2 r:4 r:16 r:8', 88)
for bar, text in {62: 'B2:1', 64: 'E2:2 A2:1', 66: 'r:2 C3:1', 70: 'D2:2 r:1 A2:1', 72: 'B2:2 r:1 G#2:1', 74: 'E2:1.5 B2:1.5 E2:1'}.items():
    line(timpani, bar, 1, text, 84)
for k in range(16):
    timpani.note(75 + int((2 + k * 0.25) // 4), 1 + (2 + k * 0.25) % 4, 'E2', 0.25, velocity=48 + 3 * k)
timpani.note(76, 3, 'E2', 0.5, velocity=92)
timpani.note(76, 4, 'E2', 0.5, velocity=94)
timpani.note(77, 1, 'A2', 3, velocity=102)

metal = song.part('metal', 'effect', 'vcsl 128:48')    # suspended cymbal swells and the mark tree, each placed so that it peaks on its beat
for key, seconds, bar, beat, vel in [(28, 1.5, 28, 1, 60), (85, 1.3, 28, 1, 52), (30, 7.3, 60, 1, 80), (29, 3.7, 70, 1, 84), (29, 3.7, 77, 1, 92), (86, 2.5, 79, 1, 50)]:
    t = at(bar, beat) - seconds * phrasing.ramp(TEMPO)(at(bar, beat) - 2) / 60
    t = round(t * 16) / 16
    metal.note(int(t // 4) + 1, t % 4 + 1, key, 2, velocity=vel)
cymb = song.part('finger_cymbals', 'accent', 'vcsl_world 128:25')
for bar, beat, vel in [(15, 1, 88), (23, 1, 76), (38, 1, 90), (42, 1, 82), (60, 1, 98), (70, 1, 100), (84, 1, 74)]:
    cymb.note(bar, beat, 80, 1, velocity=vel)
# <<< arrangement

# >>> performance
# ---------------------------------------------------------------- how it is played
ALL = {t['id']: t for t in song.project['tracks']}


def one_key_once(track):
    """One key is struck once at a time: of two strokes together the louder stays, and a ring ends at the next stroke."""
    perf, last, gone = track['performance']['notes'], {}, set()
    for n in sorted(track['notes'], key=lambda n: (n['on'], -perf[n['id']]['velocity'])):
        p = last.get(n['pitch'])
        if p is not None and abs(p['on'] - n['on']) < 0.06:
            gone.add(n['id'])
            p['duration'] = max(p['duration'], n['duration'])
            continue
        if p is not None and p['on'] + p['duration'] > n['on'] - 0.02:
            p['duration'] = round(n['on'] - p['on'] - 0.02, 4)
        last[n['pitch']] = n
    track['notes'] = [n for n in track['notes'] if n['id'] not in gone]
    for i in gone:
        del perf[i]


for tid in ('piano', 'harp', 'zither', 'pizz', 'psaltery', 'glass', 'pad', 'spiccato', 'spiccato_low'):
    if tid in ALL:
        one_key_once(ALL[tid])


def bows(track, scoop=1.8, reach=0.2):
    """The slides written into the line: `/` from under the note, `~` a dip inside it; and a bow change before a slide."""
    points = [[0, 0]]
    notes = sorted(track['notes'], key=lambda n: n['on'])
    for on, kind, dur in sorted(SLIDES.get(track['id'], [])):
        if kind == '/':
            before = [n for n in notes if abs(n['on'] + n['duration'] - on) < 1e-6]
            for n in before:
                n['duration'] = round(n['duration'] - 0.09, 4)
            points += [[round(on - 0.03, 4), 0], [round(on - 0.02, 4), -scoop], [round(on + 0.05, 4), -scoop * 0.8], [round(on + reach + 0.05, 4), 0]]
        else:
            points += [[round(on + dur * 0.42, 4), 0], [round(on + dur * 0.52, 4), -1.0], [round(on + dur * 0.66, 4), 0]]
    track['performance']['bend'] = points


def breath(track, low=98, high=120):
    """Expression (CC11) inside each note: a long one opens and closes, a short one stays level."""
    cc = []
    for n in sorted(track['notes'], key=lambda n: n['on']):
        a, d = n['on'], n['duration']
        if d >= 1:
            cc += [[round(a, 4), 11, low], [round(a + 0.45 * d, 4), 11, high], [round(a + 0.94 * d, 4), 11, low - 6]]
        else:
            cc += [[round(a, 4), 11, 106]]
    track['performance']['cc'] = cc
    track['performance']['cc_mode'] = 'linear'


for tid in ('erhu', 'erhu_far'):
    bows(ALL[tid])
    ALL[tid]['performance'].update({'bend_range': 7, 'legato': {'max_interval': 4, 'glide_ms': 60, 'gap_ms': 40, 'max_notes': 3}})
    breath(ALL[tid])
bows(ALL['tranh'], scoop=2, reach=0.3)
ALL['tranh']['performance'].update({'bend_range': 3})
bows(ALL['cello'], scoop=1.5, reach=0.22)
ALL['cello']['performance'].update({'bend_range': 3})

SHAPE = {
    'erhu': {'timing_sd': 8, 'arch': 9}, 'erhu_far': {'timing_sd': 8, 'arch': 8}, 'cello': {'timing_sd': 8, 'arch': 12, 'vel_pct': 4}, 'flute': {'arch': 8},
    'tranh': {'timing_sd': 7, 'arch': 7, 'vel_pct': 5}, 'piano': {'spread': 9, 'lead': 9, 'arch': 6, 'vel_pct': 4}, 'harp': {'timing_sd': 5, 'arch': 6}, 'zither': {'timing_sd': 5, 'arch': 6, 'vel_pct': 5},
    'pad': {'timing_sd': 0, 'short_sd': 0}, 'sub': None, 'metal': None, 'timpani': {'timing_sd': 3}, 'frame_drums': {'vel_pct': 5}, 'shaker': {'vel_pct': 6}, 'violins1': {'spread': 0}, 'violins2': {'spread': 0, 'lead': 0}, 'violas': {'spread': 0, 'lead': 0}, 'cellos': {'spread': 0, 'lead': 0},
}
KEEP = ROOT / 'song.json'
expression.apply(song.project, SHAPE, seed=SEED, drift='time', keep=str(KEEP) if KEEP.is_file() and not SKETCH else None)

BOWS = {'violins1': 110, 'violins2': 130, 'violas': 130, 'cellos': 130, 'bass': 110, 'cello': 110, 'flute': 70, 'flute_high': 70, 'alto_flute': 90}
for tid, ms in BOWS.items():
    p = ALL[tid]['performance']
    p['legato'] = {'mode': 'crossfade', 'crossfade_ms': ms, 'max_interval': 7 if 'flute' in tid else 9}
    p['dynamics'] = phrasing.dynamics(ALL[tid], swell=12 if 'viol' in tid or tid == 'cellos' else 9)
    if tid in ('violins1', 'violins2', 'violas', 'cellos'):
        p['dynamics_mode'] = 'crossfade'
for tid, ms in {'violins1': -90, 'violins2': -90, 'violas': -90, 'cellos': -90, 'bass': -60, 'cello': -45, 'trem': -60, 'spiccato': -38, 'spiccato_low': -38, 'flute': -35, 'flute_high': -35, 'alto_flute': -30}.items():
    ALL[tid]['performance']['offset_ms'] = ms

# ---------------------------------------------------------------- where each stands and how loud
def mix(tid, level, pan=0.0, send=-20.0, **more):
    m = ALL[tid]['mix']
    m.update({'level_dbfs': level, 'pan': pan, 'reverb_db': send, **more})


mix('erhu', -17, 0.0, -15, width=0.4, highpass=150, eq=[[420, 1.0], [3000, -1.5], [9500, 1.5]], space='plate')
mix('erhu_far', -20.5, -0.05, -12, width=0.35, highpass=150, eq=[[3000, -1.5]], space='hall')
mix('flute', -19.5, -0.12, -13, width=0.5, highpass=200, space='hall')
mix('tranh', -20, 0.14, -15, delay={'beats': 0.75, 'feedback': 0.3, 'send_db': -20, 'ping_pong': True, 'highpass': 400, 'lowpass': 3500}, width=0.5, highpass=110, space='hall')
mix('cello', -20, 0.06, -14, width=0.5, highpass=60, eq=[[280, -1.0]], space='hall')
mix('pluck_bass', -21, 0.0, -30, width=0.4, highpass=30)
mix('bass', -21.5, 0.08, -24, width=0.6, highpass=30, eq=[[75, 3.0], [250, -1.5]], depth_m=3, space='hall')
mix('sub', -27, 0.0, -60, lowpass=140, highpass=25)
mix('piano', -25.6, -0.08, -19, width=0.85, highpass=15, eq=[[300, -1.5], [9000, 2.5]], space='hall')
mix('harp', -26, -0.42, -17, eq=[[9000, 3.0]], width=0.7, highpass=45, space='hall', depth_m=1.5)
mix('zither', -25, 0.36, -16, eq=[[9000, 3.0]], width=0.6, highpass=110, space='hall', depth_m=1)
mix('psaltery', -31, 0.5, -12, highpass=300, space='hall', depth_m=4)
mix('pizz', -24.5, 0.28, -18, highpass=80, space='hall', depth_m=3)
mix('violins1', -25.5, -0.42, -15, eq=[[9000, 2.5]], highpass=170, space='hall', depth_m=4)
mix('violins2', -28, -0.18, -15, eq=[[9000, 2.5]], highpass=120, space='hall', depth_m=5)
mix('violas', -27.5, 0.22, -15, highpass=100, space='hall', depth_m=5)
mix('cellos', -26.5, 0.42, -16, highpass=60, space='hall', depth_m=4)
mix('spiccato', -30, -0.3, -18, highpass=170, space='hall', depth_m=4)
mix('spiccato_low', -29, 0.25, -18, highpass=80, space='hall', depth_m=4)
mix('trem', -31, 0.3, -9, highpass=90, lowpass=9000, space='church', depth_m=10)
mix('glass', -37, -0.3, -8, highpass=300, space='church', depth_m=10)
mix('pad', -35, 0.0, -14, highpass=110, lowpass=8000, space='hall', width=1.0)
mix('alto_flute', -24, -0.34, -10, highpass=140, space='hall', depth_m=6)
mix('flute_high', -24, -0.3, -12, highpass=250, space='hall', depth_m=4, eq=[[3200, -2.0]])
mix('frame_drums', -22.5, 0.1, -17, highpass=35, space='hall', depth_m=2)
mix('shaker', -31.5, 0.35, -18, highpass=300, space='hall', depth_m=2)
mix('big_drum', -18, -0.05, -17, highpass=25, eq=[[58, 3.0]], space='hall', depth_m=6)
mix('timpani', -23, 0.2, -16, highpass=36, space='hall', depth_m=7)
mix('metal', -11, -0.15, -14, level_mode='peak', highpass=150, space='hall', depth_m=6)
mix('finger_cymbals', -17, 0.3, -11, level_mode='peak', highpass=300, space='hall', depth_m=5)

def ride(tid, **moves):
    """The fader by scene: dB from the start of each named section (or `b27`, a bar), 0 before the first."""
    marks = sorted((FIRST[k] if k in FIRST else int(k[1:]), v) for k, v in moves.items())
    points, now = [[0, marks[0][1] if marks[0][0] == 1 else 0]], marks[0][1] if marks[0][0] == 1 else 0
    for bar, db in marks:
        if bar > 1:
            points += [[at(bar) - 0.6, now], [at(bar) - 0.1, db]]
            now = db
    ALL[tid]['mix']['automation'] = points


# the falls at the end of a phrase lie low on the instrument and sank under the strings (bars 29, 34, 61, 66): the fader follows them
ride('erhu', azurite=-1.5, ooze=-1, yawn=3.2, b29=4.5, b30=3.6, b34=4.4, b36=2.4, beast=0, pivot=2.4, b56=3.6,
     glow=4.4, b61=6, b62=4.6, b64=5.4, b65=4.8, b66=6, b67=4.8, b68=3.2, b70=4.8, b73=5.4, b75=5.8, b77=4.6)

ride('erhu_far', mist=1, wake=2)
ride('flute', azurite=0, paws=2.5)
ride('tranh', drops=0, b27=4, paws=-1, b59=6, wake=5)
ride('piano', mist=4, azurite=5, ooze=0, yawn=-1.5, beast=0, pivot=-2.5, glow=-2, b68=-5, b70=-1.5, wake=4)
ride('violins1', yawn=0, glow=-2.5, b70=0)
ride('violins2', b68=-4, b70=0, b79=-4)
ride('violas', b68=-4, b70=0, b79=-4)
ride('cellos', b68=-4, b70=0, b79=-5)
ride('pluck_bass', azurite=0.5, paws=-3)
ride('pizz', paws=-2.5)
ride('harp', drops=0, azurite=1, yawn=-1, paws=-1, glow=-1)
ride('big_drum', beast=-4, pivot=-3, glow=-4, b70=-2.5)
ride('alto_flute', mist=0, yawn=-2, beast=-1.5, wake=0)
ride('bass', ooze=0, yawn=-1, beast=-1.5, pivot=-2, glow=-1.5, b68=-5, b70=-1)
ride('frame_drums', azurite=3, yawn=0, paws=3, beast=0, pivot=-1.5, glow=-2.5, b70=-1.5)
ride('zither', azurite=0, glow=-2)
ride('spiccato_low', pivot=0, glow=-1)
for tid in ('bass', 'violins1', 'violins2', 'violas', 'cellos', 'piano', 'frame_drums', 'big_drum'):  # the full scenes give the tune one more decibel of room
    points = ALL[tid]['mix'].get('automation') or [[0, 0]]
    full = [(at(28), at(37)), (at(54), at(60)), (at(60), at(78))]
    value = lambda t: float(np.interp(t, [p[0] for p in points], [p[1] for p in points]))
    ramp = lambda t: max(min(1.0, max(0.0, (t - a + 0.6) / 0.5), max(0.0, (b - 0.1 - t) / 0.5)) for a, b in full)
    knots = sorted({p[0] for p in points} | {e + d for a, b in full for e in (a, b) for d in (-0.6, -0.1)})
    ALL[tid]['mix']['automation'] = [[round(t, 3), round(value(t) - ramp(t), 2)] for t in knots]
song.project['mix']['c80_db'] = 11

song.project['plan'] = {
    'identity': 'Three drops, A E F sharp, spaced three, three and two: the brush lets them fall at the start, every scene grows its tune from them, and one changed note at a time turns the picture from mist to blue to gold.',
    'high_point': {'section': 'glow', 'means': 'the cadence put off at bar 68 is reached at bar 77 after the widest leap and the highest note of the tune (B5, bar 70), with the full strings, piano and drums and a pedal on E under it'},
    'sections': [
        {'section': 'drops', 'leads': 'tranh', 'intensity': 0.1, 'differs': 'one zither and far glass; no bass, no beat'},
        {'section': 'mist', 'leads': 'erhu_far', 'answers': ['alto_flute'], 'intensity': 0.25, 'differs': 'the tune whole for the first time, on the erhu bowed over the fingerboard, with a piano that leaves holes'},
        {'section': 'azurite', 'leads': 'flute', 'answers': ['erhu'], 'intensity': 0.4, 'differs': 'plucked strings in running eighths and a plucked bass; the tune an octave up on the flute, the erhu under it'},
        {'section': 'ooze', 'leads': [{'part': 'erhu', 'from': [23, 1], 'to': [27, 1]}, {'part': 'tranh', 'from': [27, 1], 'to': [28, 1]}], 'answers': ['alto_flute'], 'harmony': 'same', 'intensity': 0.5, 'differs': 'two chords a bar climb by step; bowed strings come in one after another; bar 26 falls to a hush on the one changed note'},
        {'section': 'yawn', 'leads': 'erhu', 'answers': ['violins1', 'alto_flute'], 'dynamics': 'louder', 'intensity': 0.7, 'differs': 'the first beat, and the hook with its rising fifth; strings, piano in three, three and two'},
        {'section': 'paws', 'leads': [{'part': 'tranh', 'from': [38, 1], 'to': [40, 1]}, {'part': 'flute', 'from': [40, 1], 'to': [41, 1]}, {'part': 'tranh', 'from': [41, 1], 'to': [42, 1]}, {'part': 'flute', 'from': [42, 1], 'to': [42, 3]}, {'part': 'tranh', 'from': [42, 3], 'to': [43, 1]},
                                       {'part': 'flute', 'from': [43, 1], 'to': [43, 3]}, {'part': 'tranh', 'from': [43, 3], 'to': [44, 1]}, {'part': 'flute', 'from': [44, 1], 'to': [44, 3]}, {'part': 'tranh', 'from': [44, 3], 'to': [45, 1]}, {'part': 'flute', 'from': [45, 1], 'to': [46, 1]}],
         'intensity': 0.5, 'differs': 'nothing bowed and no piano: plucks, a flute and a small drum, the tune at double speed'},
        {'section': 'beast', 'leads': 'cello', 'answers': ['erhu'], 'dynamics': 'softer', 'register': {'erhu': 'same'}, 'intensity': 0.45, 'differs': 'half the pace, an octave and more lower; the bass falls by step under the cello; the erhu answers high from bar 50'},
        {'section': 'pivot', 'leads': [{'part': 'erhu', 'from': [54, 1], 'to': [59, 1]}, {'part': 'tranh', 'from': [59, 1], 'to': [60, 1]}], 'dynamics': 'builds', 'harmony': 'faster', 'intensity': 0.7, 'differs': 'short bows and drums in eighths; the climb goes on past the hush of the first time'},
        {'section': 'glow', 'leads': 'erhu', 'answers': ['violins1', 'flute_high'], 'dynamics': 'louder', 'register': {'erhu': 'higher'}, 'intensity': 1.0, 'differs': 'a whole step above the first chorus, everyone in; bars 68 and 69 thin out before the widest phrase'},
        {'section': 'wake', 'leads': [{'part': 'erhu_far', 'from': [79, 1], 'to': [84, 1]}, {'part': 'tranh', 'from': [84, 1], 'to': [86, 1]}], 'answers': ['alto_flute'], 'dynamics': 'softer', 'harmony': 'slower', 'intensity': 0.1, 'differs': 'back to one line; the same three drops, now at home in A'},
    ],
}
# <<< performance

# ---------------------------------------------------------------- what the project records
words = json.loads((ROOT / 'association.json').read_text(encoding='utf-8'))
song.project['association'] = {
    **{k: words[k] for k in ('source', 'seed', 'count', 'list_words', 'list_sha256', 'words')},
    'whole': "An old painter takes his siesta under an oil-paper parasol with the scroll still wet in front of him. When his hand let go of the mop brush it sputtered: three drops, no more. While he sleeps the drops ooze into the paper and become the picture. Grey mist stands in it, then the valley yawns open and periwinkle runs into the rock. A cat crosses the wet sheet, and every paw is a small hill. Out of the mist, low and slow, comes a beast with antlers, a moose the size of a ridge, past a pylon that the dream takes for a lone pine. There the colour pivots: one spot of pigment changes and the blue turns to gold, and the land lies as wide as a savanna under the evening glow. He wakes. Three drops, one line, and the ink is still wet.",
    'gives': [
        {'level': 'form', 'what': "the dream's scenes in order, the three drops at both ends", 'where': 'all sections'},
        {'level': 'melody', 'what': 'the three drops A E F#, spaced 3+3+2, head every tune; the yawn is the same drops with the fall turned into a rising fifth: A E G', 'where': 'bars 1, 7, 15, 28, 38, 46, 60, 70, 84'},
        {'level': 'harmony', 'what': 'the pivot: the pentatonic set turns by one changed note, F# to G for the blue, D to C# for the gold', 'where': 'bars 26, 57'},
        {'level': 'rhythm', 'what': "the paws, the tune at double speed in 3+3+2 sixteenths; the beast's gait in the low drum", 'where': 'bars 38-45, 46-53'},
        {'level': 'sounds', 'what': 'the drops on the dan tranh, the mist on wine glasses and far strings', 'where': 'bars 1-14, 46-53, 79-85'},
        {'level': 'mix', 'what': 'the drops near, the mist far back in the hall', 'where': 'all sections'},
    ],
}
if (ROOT / 'decisions.md').is_file():
    song.decisions_from('decisions.md')
if SKETCH:
    song.project['tracks'] = [t for t in song.project['tracks'] if t['id'] in ('erhu', 'erhu_far', 'flute', 'tranh', 'cello', 'bass', 'pluck_bass', 'chords')]
    song.project.pop('plan')
out = ROOT / ('sketch.json' if SKETCH else 'song.json')
song.save(out)
secs = sum((b1 - b0) * 60 / t for (b0, t), b1 in zip(TEMPO, [p[0] for p in TEMPO[1:]] + [BARS * 4]))
print(f'{out.name}: {BARS} bars, {secs:.1f} s by the written tempo, {sum(len(t["notes"]) for t in song.project["tracks"])} notes')
