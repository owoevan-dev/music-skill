"""The composition script of this piece: every note of "Raft of Lace" is written here.

It writes song.json beside it:  python compose.py
MUSIC_SKILL_CONFIG names the configuration (set outside, so that this file names no folder of one machine).  `python compose.py --hands` also prints the check of what each hand must do."""
import os
import sys

HERE = {os.path.normcase(os.path.realpath(d)) for d in (os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.realpath(__file__)))}
sys.path[:] = [p for p in sys.path if os.path.normcase(os.path.realpath(p or os.curdir)) not in HERE]
import itertools  # noqa: E402
import math  # noqa: E402
import random  # noqa: E402
from pathlib import Path  # noqa: E402

# Edited for this repository: the skill's scripts are found from this file's place, or on PYTHONPATH, and MUSIC_SKILL_CONFIG names the configuration
# with the sound banks (the agent's own lines named folders of the machine it ran on).
SKILL = next((p for d in Path(__file__).resolve().parents for p in (d / 'skills' / 'music-production' / 'scripts', d / 'music-production' / 'scripts') if p.is_dir()), None)
if SKILL:
    sys.path.insert(0, str(SKILL))
CONFIG = os.environ.get('MUSIC_SKILL_CONFIG')
from musiclib import expression  # noqa: E402
from musiclib.blocks import seed as title_seed  # noqa: E402
from musiclib.builder import Song, pitch_of  # noqa: E402
from musiclib.harmony import QUALITIES, parse  # noqa: E402

TITLE = 'Raft of Lace: Concert Paraphrase for Piano'
OUT = Path(__file__).resolve().parent
SEED = title_seed(TITLE) % 2**31
rnd = random.Random(SEED)

# ------------------------------------------------------------------------------------------------ clock and sections
SECTIONS = [('call', 3, 'a flourish: the telephone rings three times, the shears close from both ends of the keyboard'),
            ('theme', 8, 'the chorus tune alone and quiet, over a rocking left hand'),
            ('breakout', 6, 'the tune breaks out in octaves filled with chords, the left hand leaping'),
            ('verse', 16, 'A-melo: the tune of the verse over leaping basses, then in octaves over wide arpeggios'),
            ('lift', 8, 'B-melo: rising units over an octave tremolo, the bass climbing by semitones'),
            ('chorus', 16, 'sabi: the tune in octaves and chords; leaps, then rushing arpeggios; the cadence turned away from B major'),
            ('link', 4, 'the head of the tune in the left hand under runs'),
            ('inner_verse', 8, 'lace: the verse tune in the middle of the texture, both hands playing around it'),
            ('second_lift', 8, 'the lift as a drum kit, hammered by alternating hands, cut off before its arrival'),
            ('hush', 8, 'the birdbath: the chorus tune high, free and quiet, reharmonized toward B minor'),
            ('cadenza', 4, 'the salad tossed: arpeggio, closing shears, the ring hammered, on the dominant of B'),
            ('last_chorus', 18, 'the grandest chorus, a minor third higher, stretched by two bars to the top note'),
            ('coda', 6, 'pillars and a plunge to the bottom of the keyboard; B major at last')]
START, _b = {}, 1
for name_, bars_, _ in SECTIONS:
    START[name_] = _b
    _b += bars_
BARS = _b - 1


def at(bar, beat=1.0):
    """Beats from the start of the piece; a beat past the bar runs on into the next."""
    return (bar - 1) * 4 + beat - 1


TEMPO = [(1, 1, 126), (1, 2.5, 138), (2, 1, 118), (2, 3, 108), (3, 1, 92), (3, 3, 84), (3, 4, 70),
         (4, 1, 100), (5, 1, 108), (6, 1, 114), (7, 1, 112), (7, 3, 100), (8, 1, 110), (9, 1, 116), (10, 1, 118),
         (11, 1, 108), (11, 3, 124), (11, 4, 146),
         (12, 1, 166), (14, 1, 168), (17, 1, 168), (17, 3, 160), (18, 1, 168), (25, 3, 164), (26, 1, 170), (33, 3, 164),
         (34, 1, 166), (38, 1, 170), (40, 1, 172), (41, 3, 164), (41, 4, 132),
         (42, 1, 168), (50, 1, 170), (56, 1, 166), (57, 3, 160), (58, 1, 170), (61, 1, 166), (61, 3, 154),
         (62, 1, 158), (65, 4, 152), (66, 1, 160), (69, 3, 154), (70, 1, 162), (72, 1, 165), (74, 1, 168), (76, 1, 172),
         (77, 1, 172), (77, 3.5, 92), (77, 4, 58),
         (78, 1, 71), (78, 3, 84), (79, 1, 82), (79, 3.5, 65), (80, 1, 78), (80, 3, 91), (81, 1, 84), (81, 3.5, 60),
         (82, 1, 84), (82, 3, 93), (83, 1, 86), (83, 3, 69), (84, 1, 80), (84, 3, 95), (85, 1, 76), (85, 3, 60), (85, 4, 54),
         (86, 1, 88), (86, 2, 104), (86, 3.5, 84), (86, 4, 64), (87, 1, 104), (87, 2, 116), (87, 3, 128), (88, 1, 120),
         (88, 3, 136), (89, 1, 152), (89, 3, 144), (89, 4, 118), (89, 4.5, 104),
         (90, 1, 160), (94, 1, 164), (97, 3, 158), (98, 1, 164), (102, 1, 160), (104, 1, 154), (105, 1, 146), (106, 1, 134),
         (107, 1, 132), (107, 3, 120), (107, 4, 108), (108, 1, 168), (111, 1, 172), (112, 1, 166), (113, 1, 150), (113, 2, 120)]



def curve():
    """The tempo map: steps in the fast sections, straight lines from point to point (half a beat at a time) where the
    playing is free: the call and the theme, the hush and the cadenza."""
    pts, out = [(at(b, x), v) for b, x, v in TEMPO], []
    for (b0, v0), (b1, v1) in zip(pts, pts[1:] + [(BARS * 4, None)]):
        out.append((b0, v0))
        bar = b0 / 4 + 1
        if v1 is not None and (3 <= bar < 11.9 or 78 <= bar < 89.8):
            x = b0 + .5
            while x < b1 - .01:
                out.append((x, round(v0 + (v1 - v0) * (x - b0) / (b1 - b0), 1)))
                x += .5
    return out


MAP = curve()
song = Song(TITLE, bars=BARS, tempo=MAP, meter=(4, 4), tail_seconds=4,
            performance={'version': 2}, config=CONFIG,
            brief='A virtuoso solo piano showpiece in the manner of a concert arrangement of an anime theme, about three minutes')
for name_, bars_, intent_ in SECTIONS:
    song.section(name_, bars_, intent=intent_)

# ------------------------------------------------------------------------------------------------------- the harmony
CHORUS_H = [(1, 1, 'Gmaj7'), (2, 1, 'A'), (3, 1, 'Bm'), (4, 1, 'E/G#'), (5, 1, 'Gmaj7'), (6, 1, 'D/F#'), (7, 1, 'Em7'), (8, 1, 'F#7'),
            (9, 1, 'Gmaj7'), (10, 1, 'A'), (11, 1, 'Bm'), (12, 1, 'E/G#'), (13, 1, 'Gmaj7'), (14, 1, 'A7'), (15, 1, 'Bm'),
            (16, 1, 'Em7'), (16, 3, 'F#7')]
VERSE_H = [(1, 1, 'Bm'), (2, 1, 'F#m/A'), (3, 1, 'E/G#'), (4, 1, 'G'), (5, 1, 'Em7'), (6, 1, 'Bm/D'), (7, 1, 'C#m7b5'), (8, 1, 'F#7'),
           (9, 1, 'Bm'), (10, 1, 'F#m/A'), (11, 1, 'E/G#'), (12, 1, 'G'), (13, 1, 'Em7'), (14, 1, 'A7'), (15, 1, 'Dmaj7'), (15, 3, 'Gmaj7'),
           (16, 1, 'C#m7b5'), (16, 3, 'F#7')]
LIFT_H = [(1, 1, 'Em7'), (2, 1, 'F#m7'), (3, 1, 'Gmaj7'), (4, 1, 'E/G#'), (5, 1, 'A'), (5, 3, 'F#/A#'), (6, 1, 'Bm'), (6, 3, 'E7/G#'),
          (7, 1, 'Gmaj7'), (7, 3, 'C#m7b5'), (8, 1, 'F#7')]
LAST_H = [(1, 1, 'Bbmaj7'), (2, 1, 'C'), (3, 1, 'Dm'), (4, 1, 'G/B'), (5, 1, 'Bbmaj7'), (6, 1, 'F/A'), (7, 1, 'Gm7'), (8, 1, 'A7'),
          (9, 1, 'Bbmaj7'), (10, 1, 'C'), (11, 1, 'Dm'), (12, 1, 'G/B'), (13, 1, 'Bbmaj7'), (14, 1, 'C7'), (15, 1, 'Dm'),
          (16, 1, 'Eb/G'), (17, 1, 'Dm/A'), (18, 1, 'A7')]
HUSH_H = [(1, 1, 'Gmaj7'), (2, 1, 'A/G'), (3, 1, 'F#m7'), (4, 1, 'E/G#'), (5, 1, 'Gmaj7'), (6, 1, 'D/F#'), (7, 1, 'Em7b5'), (8, 1, 'A7')]
CADENZA_H = [(1, 1, 'A7b9'), (3, 1, 'Dm/A'), (3, 3, 'Gm/A'), (4, 1, 'A7')]
CODA_H = [(1, 1, 'Dm'), (2, 1, 'Bbmaj7'), (3, 1, 'G/B'), (4, 1, 'A7'), (5, 1, 'D')]


def placed(sec, chords, last=99, first=1):
    return [(START[sec] + b - 1, x, s) for b, x, s in chords if first <= b <= last]


HARMONY = ([(1, 1, 'F#7b9')] + placed('theme', CHORUS_H, 8) + placed('breakout', CHORUS_H, 4)
           + placed('breakout', [(5, 1, 'Em7'), (6, 1, 'F#7')]) + placed('verse', VERSE_H) + placed('lift', LIFT_H) + placed('chorus', CHORUS_H)
           + placed('link', [(1, 1, 'Bm'), (2, 1, 'Gmaj7'), (3, 1, 'Em7'), (4, 1, 'F#7')]) + placed('inner_verse', VERSE_H, 8)
           + placed('second_lift', LIFT_H) + placed('hush', HUSH_H) + placed('cadenza', CADENZA_H) + placed('last_chorus', LAST_H)
           + placed('coda', CODA_H))
# The piece is written below as if in B minor and D minor and sounds a minor third lower, in G sharp minor and B minor:
# the top of the last chorus then stays where the piano still rings (D7), and the tonic pillar is B0.
TR = -3
SHARPS = 'C C# D D# E F F# G G# A A# B'.split()


def sounding(symbol):
    head, _, foot = symbol.partition('/')
    root = head[:2] if len(head) > 1 and head[1] in '#b' else head[:1]
    low = lambda name: SHARPS[(parse(name)['root'] + TR) % 12]
    return low(root) + head[len(root):] + ('/' + low(foot) if foot else '')


for b, x, s in HARMONY:
    song.harmony(b, x, sounding(s))
CHORDS = sorted((at(b, x), s) for b, x, s in HARMONY)


def sym_at(beat):
    return [s for b, s in CHORDS if b <= max(beat, 0) + 1e-9][-1]


B_MINOR, D_MINOR = {11, 1, 2, 4, 6, 7, 9}, {2, 4, 5, 7, 9, 10, 0}


def scale(sym, key):
    """The scale a run takes over a chord: the key's, bent to the chord's own accidental (the khaki major IV, the
    raised leading note, the Neapolitan's flat)."""
    root = parse(sym)['root']
    if key == 'b':
        return {4: {11, 1, 2, 4, 6, 8, 9} if sym.startswith(('E/', 'E7')) else B_MINOR, 6: {11, 1, 2, 4, 6, 7, 10}}.get(root, B_MINOR)
    return {7: {2, 4, 5, 7, 9, 11, 0} if sym == 'G/B' else D_MINOR, 9: {2, 4, 5, 7, 9, 10, 1}, 3: {3, 5, 7, 9, 10, 0, 2}}.get(root, D_MINOR)


# --------------------------------------------------------------------------------------------------- the dynamic line
DYN = [(1, 104), (2, 96), (3, 70), (3.6, 60), (4, 68), (7, 76), (8, 70), (10.5, 80), (11.5, 84), (11.99, 100), (12, 106), (16, 106), (17, 98),
       (17.9, 78), (18, 84), (25, 86), (26, 88), (33, 92), (33.9, 84), (34, 76), (38, 90), (41, 106), (41.9, 108),
       (42, 104), (49.9, 107), (50, 103), (54, 110), (57.9, 104), (58, 104), (60, 98), (61.9, 72),
       (62, 80), (66, 84), (69.9, 80), (70, 84), (74, 92), (77.5, 106), (77.8, 62), (78, 62), (80, 66), (82, 72), (84, 68), (85.9, 56),
       (86, 92), (87, 72), (88, 86), (89, 98), (89.9, 110), (90, 112), (97, 113), (98, 112), (102, 116), (105, 118), (107.9, 121),
       (108, 118), (111, 116), (112, 118), (113, 124)]


SWELL = {'verse': 5, 'chorus': 4, 'inner_verse': 5, 'last_chorus': 3, 'theme': 4, 'hush': 5}     # inside each four-bar phrase
LENGTH = {n: b for n, b, _ in SECTIONS}


def dyn(beat):
    bar = beat / 4 + 1
    if bar <= DYN[0][0]:
        return DYN[0][1]
    for (b0, v0), (b1, v1) in zip(DYN, DYN[1:]):
        if b0 <= bar < b1:
            v = v0 + (v1 - v0) * (bar - b0) / (b1 - b0)
            for sec, depth in SWELL.items():
                into = bar - START[sec]
                if 0 <= into < LENGTH[sec]:
                    v += depth * (math.sin(math.pi * (into % 4) / 4) - .5)
            return v
    return DYN[-1][1]


# ------------------------------------------------------------------------------------------------------ note keeping
EV = []   # every note: voice (tune, right, left), hand (R, L), on, dur, pitch, velocity, phrase, gate


def weight(on):
    """The metric weight of a place in the bar, in velocity steps: it groups the fast notes."""
    x = on % 1
    return (4 if on % 2 < .01 else 3) if x < .01 or x > .99 else 0 if abs(x - .5) < .01 else -2


def put(voice, hand, on, dur, pitch, off=0, phrase=None, gate=None):
    v = dyn(on) + off
    if voice == 'tune':      # the tune leans on the beat and on its syncopations
        v += 3 if on % 4 < .01 else 2 if abs(on % 1 - .5) < .01 and dur >= 1 else 0
    EV.append({'voice': voice, 'hand': hand, 'on': round(on, 6), 'dur': dur, 'pitch': pitch_of(pitch) + TR, 'vel': int(max(16, min(127, round(v)))),
               'phrase': phrase, 'gate': gate})


def own(sym):
    """The chord's own pitch classes, without a foreign bass."""
    c = parse(sym)
    return {(c['root'] + i) % 12 for i in QUALITIES[c['quality']]}


def tones(sym, lo, hi):
    return [p for p in range(pitch_of(lo), pitch_of(hi) + 1) if p % 12 in own(sym)]


def colour(sym, steps=(3, 4, 10, 11)):
    c = parse(sym)
    return {(c['root'] + i) % 12 for i in QUALITIES[c['quality']] if i in steps}


def bass(sym, lo):
    """The chord's bass note at or above `lo`."""
    return lo + (parse(sym)['bass'] - lo) % 12


def fifth(sym, lo):
    """Its fifth, for the second bass of a bar."""
    c = parse(sym)
    f = next(((c['root'] + i) % 12 for i in (7, 6, 8) if i in QUALITIES[c['quality']]), c['root'])
    return lo + (f - lo) % 12


def inner(top, sym, n=2, span=12):
    """Chord tones inside the octave under a melody note: the hand's middle fingers, a third or more apart and clear of
    both outer notes, thirds and sevenths first."""
    cands = [p for p in range(top - span + 3, top - 2) if p % 12 in own(sym) and p % 12 != top % 12]
    best, score = [], -99
    for k in range(min(n, len(cands)), 0, -1):
        for combo in itertools.combinations(cands, k):
            if any(b - a < 3 for a, b in zip(combo, combo[1:])):
                continue
            s = 2 * k + sum(1 for p in combo if p % 12 in colour(sym)) - abs(sum(combo) / k - (top - span / 2)) * .12
            if s > score:
                best, score = list(combo), s
    return best


_mid_prev = [None]


def mids(sym, lo, hi, n=3):
    """A chord in the middle of the keyboard, three or four notes, moved as little as possible from the one before."""
    pcs = own(sym)
    cands = [p for p in range(lo, hi + 1) if p % 12 in pcs]
    best, cost = None, 1e9
    for combo in itertools.combinations(cands, n):
        have = {p % 12 for p in combo}
        if len(have) < min(n, len(pcs)) or combo[-1] - combo[0] > 12 or any(b - a < 2 for a, b in zip(combo, combo[1:])):
            continue
        k = 6 * len(colour(sym) - have) + sum(2 for a, b in zip(combo, combo[1:]) if b - a == 2)
        prev = _mid_prev[0]
        if prev:
            k += sum(min(abs(p - q) for q in prev) for p in combo) + abs(sum(combo) / n - sum(prev) / len(prev))
        else:
            k += abs(sum(combo) / n - (lo + hi) / 2)
        if k < cost:
            best, cost = list(combo), k
    _mid_prev[0] = best
    return best


def wide(sym, low, top):
    """The notes of a wide left-hand arpeggio from the bass up: open at the bottom, closer above."""
    out = [low]
    while True:
        gap = 6 if out[-1] < 41 else 5 if out[-1] < 46 else 3
        nxt = next((p for p in range(out[-1] + gap, top + 1) if p % 12 in own(sym)), None)
        if nxt is None:
            return out
        out.append(nxt)


def wave(seq, n):
    """`n` notes up and down a list of pitches."""
    loop = list(seq) + list(reversed(seq[1:-1]))
    return [loop[i % len(loop)] for i in range(n)]


def arch(seq, n):
    """`n` notes up a list of pitches and back down, so that the hand ends near the bass it must strike next."""
    m = min(len(seq) - 1, n // 2)
    path = list(range(m + 1)) + list(range(m - 1, -1, -1))
    while len(path) < n:
        path += [1, 2, 1, 0]
    return [seq[min(i, len(seq) - 1)] for i in path[:n]]


def run(voice, hand, on, step, pitches, v0, v1, gate=None, phrase=None):
    """A run of equal notes, its velocity (over the section's level) going from v0 to v1."""
    for i, p in enumerate(pitches):
        put(voice, hand, on + i * step, step, p, v0 + (v1 - v0) * i / max(1, len(pitches) - 1) + weight(on + i * step), gate=gate, phrase=phrase)


def scale_run(start, n, pcs, up=True):
    out, p = [], pitch_of(start)
    while len(out) < n:
        if p % 12 in pcs:
            out.append(p)
        p += 1 if up else -1
    return out


def scale_to(end, n, pcs, up=True):
    """`n` scale notes that stop one scale step short of `end`."""
    return list(reversed(scale_run(pitch_of(end) + (-1 if up else 1), n, pcs, up=not up)))


def chroma(start, n, up=True):
    return [pitch_of(start) + (i if up else -i) for i in range(n)]


def octave(voice, hand, on, dur, p, off, gate=None, phrase=None, low_off=0):
    put(voice, hand, on, dur, pitch_of(p), off + low_off, gate=gate, phrase=phrase)
    put(voice, hand, on, dur, pitch_of(p) + 12, off, gate=gate, phrase=phrase)


# ------------------------------------------------------------------------------------------------------- the melodies
def line(text):
    """'bar:beat:note:beats ...' -> [(offset from the section's first bar, beats, pitch)]"""
    out = []
    for item in text.split():
        b, x, p, d = item.split(':')
        out.append(((int(b) - 1) * 4 + float(x) - 1, float(d), pitch_of(p)))
    return out


# The chorus tune (written in B minor, sounding in G sharp minor).  Head: one pitch three times, as a telephone rings, then down by step and up a third; bar 4
# lands on G#, the raised sixth: the khaki note.
CHORUS = line('''0:4.5:D5:.5
 1:1:D5:.5 1:1.5:D5:1 1:2.5:C#5:.5 1:3:B4:1 1:4:A4:.5 1:4.5:B4:.5
 2:1:C#5:1.5 2:2.5:E5:2 2:4.5:F#5:.5
 3:1:F#5:.5 3:1.5:F#5:1 3:2.5:E5:.5 3:3:D5:1 3:4:C#5:.5 3:4.5:D5:.5
 4:1:E5:1.5 4:2.5:G#5:2.25
 5:1:F#5:1.5 5:2.5:E5:.5 5:3:D5:1.5 5:4.5:E5:.5
 6:1:D5:1.5 6:2.5:C#5:.5 6:3:A4:1.5 6:4.5:E5:.5
 7:1:E5:.5 7:1.5:E5:1 7:2.5:D5:.5 7:3:E5:1 7:4:F#5:.5 7:4.5:G5:.5
 8:1:F#5:1.5 8:2.5:E5:.5 8:3:C#5:1.5 8:4.5:D5:.5
 9:1:D5:.5 9:1.5:D5:1 9:2.5:C#5:.5 9:3:B4:1 9:4:A4:.5 9:4.5:B4:.5
 10:1:C#5:1.5 10:2.5:E5:2 10:4.5:F#5:.5
 11:1:F#5:.5 11:1.5:F#5:1 11:2.5:E5:.5 11:3:D5:1 11:4:C#5:.5 11:4.5:D5:.5
 12:1:E5:1 12:2:F#5:.5 12:2.5:G#5:1 12:3.5:B5:1.5
 13:1:A5:1.5 13:2.5:G5:.5 13:3:F#5:1.5 13:4.5:E5:.5
 14:1:E5:.5 14:1.5:E5:1 14:2.5:F#5:.5 14:3:G5:1 14:4:A5:.5 14:4.5:F#5:.5
 15:1:F#5:2.5 15:3.5:E5:.5 15:4:D5:1
 16:1:E5:1 16:2:D5:1 16:3:C#5:1.5 16:4.5:B4:.5''')

VERSE = line('''1:1.5:F#4:.5 1:2:B4:.5 1:2.5:C#5:.5 1:3:D5:1 1:4:C#5:.5 1:4.5:B4:.5
 2:1:C#5:1.5 2:2.5:A4:1.5
 3:1.5:G#4:.5 3:2:B4:.5 3:2.5:C#5:.5 3:3:B4:1 3:4:A4:.5 3:4.5:G#4:.5
 4:1:B4:3
 5:1.5:G4:.5 5:2:B4:.5 5:2.5:D5:.5 5:3:E5:1 5:4:D5:.5 5:4.5:C#5:.5
 6:1:D5:1.5 6:2.5:B4:1.5
 7:1.5:E5:.5 7:2:E5:.5 7:2.5:D5:.5 7:3:C#5:1 7:4:B4:.5 7:4.5:C#5:.5
 8:1:C#5:1.5 8:2.5:A#4:1.5
 9:1.5:F#4:.5 9:2:B4:.5 9:2.5:C#5:.5 9:3:D5:1 9:4:C#5:.5 9:4.5:B4:.5
 10:1:C#5:1.5 10:2.5:A4:1.5
 11:1.5:G#4:.5 11:2:B4:.5 11:2.5:C#5:.5 11:3:B4:1 11:4:A4:.5 11:4.5:G#4:.5
 12:1:B4:3
 13:1.5:G4:.5 13:2:B4:.5 13:2.5:D5:.5 13:3:E5:1 13:4:F#5:.5 13:4.5:G5:.5
 14:1:G5:1 14:2:F#5:.5 14:2.5:E5:1.5 14:4:D5:.5 14:4.5:C#5:.5
 15:1:D5:1.5 15:2.5:E5:.5 15:3:F#5:1.5 15:4.5:E5:.5
 16:1:E5:1.5 16:2.5:D5:.5 16:3:C#5:1.5''')

LIFT = line('''1:1:G4:.5 1:1.5:B4:.5 1:2:E5:1.5 1:3.5:D5:.5 1:4:B4:1
 2:1:A4:.5 2:1.5:C#5:.5 2:2:F#5:1.5 2:3.5:E5:.5 2:4:C#5:1
 3:1:B4:.5 3:1.5:D5:.5 3:2:G5:1.5 3:3.5:F#5:.5 3:4:D5:1
 4:1:B4:.5 4:1.5:E5:.5 4:2:G#5:1.5 4:3.5:F#5:.5 4:4:E5:1
 5:1:A4:.5 5:1.5:C#5:.5 5:2:E5:1 5:3:A#4:.5 5:3.5:C#5:.5 5:4:F#5:1
 6:1:B4:.5 6:1.5:D5:.5 6:2:F#5:1 6:3:D5:.5 6:3.5:E5:.5 6:4:G#5:1
 7:1:G5:.5 7:1.5:G5:1 7:2.5:F#5:.5 7:3:E5:1 7:4:G5:1
 8:1:F#5:2''')


def part_of(notes, first, last):
    """The notes of bars first to last: the pickup into `first` goes with them, a pickup out of `last` does not."""
    return [(o, d, p) for o, d, p in notes if (first - 1) * 4 - .75 < o < last * 4 - .51]


def tune_single(sec, notes, up=0, off=0, hand='R', gate=1.02):
    for o, d, p in notes:
        put('tune', hand, at(START[sec]) + o, d, p + up, off, phrase=f'{sec}{int((o + .75) // 16)}', gate=gate)


def tune_octaves(sec, notes, off=0, n_inner=2, busy=(), drive=True, inner_off=-22, drive_off=-34, label='', shake=False, up=12):
    """The tune in octaves, chord tones filling the hand, the middle fingers repeating them on the eighths between (not
    while `busy`: spans, in beats from the section's start, in which the right hand plays a run).  `shake`: the thumb
    answers the middle fingers on the sixteenths, a tremolo inside the octave."""
    base = at(START[sec])
    for o, d, p in notes:
        on = base + o
        sym = sym_at(on + .01)
        if abs((on % 4) - 3.5) < .01:          # a pickup is filled with the chord it leads to where that holds it
            nxt = sym_at(on + .55)
            if p % 12 in own(nxt) and p % 12 not in own(sym):
                sym = nxt
        ph = f'{sec}{label}{int((o + .75) // 16)}'
        p += up - 12
        put('tune', 'R', on, d, p + 12, off, phrase=ph, gate=1.0)
        put('tune', 'R', on, d, p, off - 9, phrase=ph, gate=1.0)
        fill = inner(p + 12, sym, n_inner)
        for q in fill:
            put('right', 'R', on, min(d, .9), q, off + inner_off, gate=.9)
        free = lambda x: not any(a - .01 <= o + x < b - .01 for a, b in busy)
        if drive and fill:
            x = .5
            while x < d - .01:
                if free(x):
                    for q in inner(p + 12, sym_at(on + x + .01), n_inner):
                        put('right', 'R', on + x, .25 if shake else .45, q, off + drive_off + weight(on + x), gate=.85)
                x += .5
            x = .25
            while shake and d >= 1 and x < d - .01:
                if free(x):
                    put('right', 'R', on + x, .25, p, off + drive_off - 6, gate=.85)
                x += .5


# ----------------------------------------------------------------------------------------------- left-hand figures
def leap(on, sym, low, mid=(54, 66), n=3, off_bass=-5, off_chord=-25, last=None, second=False):
    """Half a bar: a bass octave (the fifth for a bar's `second`), then two chords in the middle; `last` replaces the
    second chord by an octave that approaches the next bass."""
    b = fifth(sym, low) if second else bass(sym, low)
    octave('left', 'L', on, .5, b, off_bass - (3 if second else 0), gate=.95)
    c = mids(sym, *mid, n=n)
    for i, x in enumerate((1.0, 1.5)):
        if last is not None and i == 1:
            octave('left', 'L', on + x, .45, last, off_bass - 8, gate=.9)
        else:
            for q in c:
                put('left', 'L', on + x, .4, q, off_chord - 4 * i, gate=.8)


def gallop(bar, sym, low, mid, n, nxt, off_bass=0, off_chord=-28):
    """A bar of leaps on every eighth: pillar, two chords, the fifth, the pillar again, two chords, the way to the next."""
    b = bass(sym, low)
    for x, p, o in ((1, b, 0), (2.5, fifth(sym, 28), -8), (3, b + 12 if b < 31 else b, -5), (4.5, nxt, -8)):
        octave('left', 'L', at(bar, x), .45, p, off_bass + o, gate=.9)
    for x, o in ((1.5, 0), (2, -4), (3.5, 0), (4, -4)):
        for q in mids(sym, *mid, n=n):
            put('left', 'L', at(bar, x), .4, q, off_chord + o, gate=.8)


def rush(on, beats, sym, low, top, off0=-26, off1=-20, step=.25, accent=-8):
    """A rushing wide arpeggio, up and down from a deep bass."""
    seq = arch(wide(sym, bass(sym, low), top), int(round(beats / step)))
    for i, p in enumerate(seq):
        o = accent if i == 0 else off0 + (off1 - off0) * (p - seq[0]) / max(1, max(seq) - seq[0])
        put('left', 'L', on + i * step, step, p, o + (weight(on + i * step) if i else 0))


def pillar_rush(on, beats, sym, b, low, top, off=-22, octave_off=0, skip=1):
    """A bass octave, then sixteenths up and down from the middle."""
    octave('left', 'L', on, .5, b, octave_off)
    seq = wide(sym, low, top)[skip:]
    ends_bar = (on + beats) % 4 < .01          # the last sixteenth of a bar is left for the leap to the next pillar
    for i, p in enumerate(arch(seq, int(beats * 4) - 2 - ends_bar)):
        put('left', 'L', on + .5 + i * .25, .25, p, off + 5 * (p - seq[0]) / 30 + weight(on + .5 + i * .25))


def tremolo(on, beats, low, v0, v1, step=.25):
    n = int(round(beats / step))
    for i in range(n):
        put('left', 'L', on + i * step, step, low + 12 * (i % 2), v0 + (v1 - v0) * i / max(1, n - 1) + (5 if i % 4 == 0 else 0), gate=.95)


def hammer_chord(on, dur, p, sym, off, phrase, inner_off=-14):
    """A right-hand octave with its middle filled, struck short."""
    put('tune', 'R', on, dur, p + 12, off, phrase=phrase, gate=.9)
    put('tune', 'R', on, dur, p, off - 9, phrase=phrase, gate=.9)
    for q in inner(p + 12, sym, 2):
        put('right', 'R', on, dur, q, off + inner_off, gate=.85)


# ============================================================================================================ the piece
# ---------------------------------------------------------------------------------------------- call (bars 1-3)
for x, hit, low in ((1, 0, 'F#1'), (1.5, -4, 'C#2'), (2, 6, 'F#1')):
    top = ['F#5', 'A#5', 'C#6', 'F#6'] if x < 2 else ['G5', 'A#5', 'E6', 'G6']
    for i, p in enumerate(top):
        put('tune' if i in (0, 3) else 'right', 'R', at(1, x), .45, p, hit + (0 if i == 3 else -8 if i == 0 else -14), phrase='call0', gate=.8)
    octave('left', 'L', at(1, x), .45, low, hit - 4, gate=.85)
# the shears: both hands by semitone from the ends toward the middle
run('right', 'R', at(1, 2.5), 1 / 6, chroma('F#6', 15, up=False), -6, 2)
run('left', 'L', at(1, 2.5), 1 / 6, chroma('F#2', 15, up=True), -16, -4)
for p, o in (('F#2', -2), ('C#3', -12), ('F#3', -10)):
    put('left', 'L', at(2, 1), .7, p, o)
for p, o in (('E4', -12), ('A#4', -12), ('E5', 0)):
    put('tune' if p == 'E5' else 'right', 'R', at(2, 1), .7, p, o, phrase='call0')
sweep = tones('F#7', 'F#2', 'A#6')
for i, p in enumerate(sweep):
    h = 'L' if (i // 4) % 2 == 0 else 'R'
    put('left' if h == 'L' else 'right', h, at(2, 1.75) + i / 6, 1 / 6, p, -10 - 20 * i / len(sweep))
for x, d, p, o in ((1, 1, 'F#6', 2), (2, .5, 'E6', -2), (2.5, .5, 'C#6', -4), (3, 1, 'A#5', -4), (4, .5, 'F#5', -8)):
    put('tune', 'R', at(3, x), d, p, o, phrase='call1', gate=1.05)
for x0, chord in ((1, ('F#2', 'C#3', 'A#3', 'E4')), (3, ('C#3', 'G3', 'A#3'))):
    for i, p in enumerate(chord):
        put('left', 'L', at(3, x0) + i * .25, 1.4, p, -14 + i)

# --------------------------------------------------------------------------------------------- theme (bars 4-11)
T = START['theme']
tune_single('theme', part_of(CHORUS, 1, 8), off=4)
LOW_THEME = {1: 'G2', 2: 'A2', 3: 'B1', 4: 'G#2', 5: 'G2', 6: 'F#2', 7: 'E2', 8: 'F#2'}
for k in range(1, 9):
    seq = wide(sym_at(at(T + k - 1, 1.1)), pitch_of(LOW_THEME[k]), 64)[:5]
    figure = [0, 1, 2, 3, 4, 3, 2, 3] if k % 2 else [0, 1, 2, 4, 3, 2, 1, 2]
    for i, j in enumerate(figure[:4 if k == 8 else 8]):
        put('left', 'L', at(T + k - 1, 1 + i * .5), .5, seq[min(j, len(seq) - 1)], -10 if i == 0 else -17 + (j >= 3) * 2, gate=1.0)
# small answers of the right hand's lower fingers under the held notes
for b, x, d, p in ((2, 3, .5, 'A4'), (2, 3.5, .5, 'B4'), (2, 4, .5, 'C#5'), (4, 3, .5, 'B4'), (4, 3.5, .5, 'C#5'), (4, 4, .75, 'E5'),
                   (6, 3.5, .5, 'F#4'), (6, 4, .5, 'D4')):
    put('right', 'R', at(T + b - 1, x), d, p, -14)
for b, x, d, p in ((1, 3, 1, 'G4'), (3, 3, 1, 'F#4'), (5, 1, 1.5, 'B4'), (5, 3, 1, 'G4'), (7, 1.5, 1, 'B4'), (7, 3, 1, 'B4')):
    put('right', 'R', at(T + b - 1, x), d, p, -16)
# the break: a rush upward in both hands into the breakout
run('left', 'L', at(T + 7, 3), .25, scale_run('F#2', 8, scale('F#7', 'b')), -12, -4)
run('right', 'R', at(T + 7, 3.5), .25, scale_run('F#4', 4, scale('F#7', 'b')), -14, -6)

# ------------------------------------------------------------------------------------------ breakout (bars 12-17)
K = START['breakout']
tune_octaves('breakout', part_of(CHORUS, 1, 4), busy=((6, 7.5), (14.5, 16)))
for k in range(1, 5):
    sym = sym_at(at(K + k - 1, 1.1))
    leap(at(K + k - 1, 1), sym, 28)
    leap(at(K + k - 1, 3), sym, 28, second=True, last={1: 32, 2: 34, 3: 33, 4: 29}[k])
run('right', 'R', at(K + 1, 3), .25, scale_run('E6', 6, scale('A', 'b'), up=False), -14, -8)
run('right', 'R', at(K + 3, 3.5), .25, chroma('B5', 6), -14, -2)
# a bar of the ring motif, then a chromatic fall in both hands
tune_octaves('breakout', [(o - 24 + 16, d, p) for o, d, p in CHORUS if 23.4 < o < 28], label='r')
leap(at(K + 4, 1), 'Em7', 28)
leap(at(K + 4, 3), 'Em7', 28, second=True, last=pitch_of('F1'))
hammer_chord(at(K + 5, 1), .7, pitch_of('F#5'), 'F#7', 2, 'breakoutr1')
octave('left', 'L', at(K + 5, 1), .7, 'F#1', -2)
fall = chroma('F#6', 13, up=False)
run('right', 'R', at(K + 5, 1.75), .25, fall, -4, -10)
run('left', 'L', at(K + 5, 1.75), .25, [p - 24 for p in fall], -10, -14)

# --------------------------------------------------------------------------------------------- verse (bars 18-33)
V = START['verse']
tune_single('verse', part_of(VERSE, 1, 8), off=6, gate=.98)
_mid_prev[0] = None
for k in range(1, 9):                          # the motor: basses 3+3+2, chords between
    bar = V + k - 1
    sym = sym_at(at(bar, 1.1))
    c = mids(sym, 52, 64)
    b = bass(sym, 28)
    octave('left', 'L', at(bar, 1), .5, b, -6, gate=.9)
    put('left', 'L', at(bar, 2.5), .5, fifth(sym, b + 3), -10, gate=.9)
    put('left', 'L', at(bar, 4), .5, b + 12 if k % 4 else 31 if k == 4 else 34, -10, gate=.9)
    for x, o in ((1.5, -24), (2, -20), (3, -20), (3.5, -24), (4.5, -22)):
        for q in (c if x != 4.5 else c[-2:]):
            put('left', 'L', at(bar, x), .3, q, o, gate=.75)
# under the tune: a sixth or a third where a note is held
for b, x, d, ps in ((1, 3, 1, ['F#4']), (2, 1, 1.5, ['F#4']), (2, 2.5, 1, ['F#4']), (3, 3, 1, ['E4']), (4, 1, 1.5, ['D4', 'G4']), (5, 3, 1, ['G4', 'B4']),
                    (6, 1, 1.5, ['F#4', 'B4']), (6, 2.5, 1, ['F#4']), (7, 3, 1, ['E4', 'G4']), (8, 1, 1.5, ['E4', 'A#4']), (8, 2.5, 1, ['E4'])):
    for p in ps:
        put('right', 'R', at(V + b - 1, x), d, p, -16)
# the runs that carry one phrase to the next
run('right', 'R', at(V + 1, 3.5), .25, ['F#5', 'A5', 'C#6', 'A5', 'F#5', 'C#5'], -12, -8)
run('right', 'R', at(V + 3, 2.5), .25, ['D5', 'E5', 'F#5', 'G5', 'B5', 'D6', 'B5', 'G5', 'F#5', 'D5'], -16, -10)
run('right', 'R', at(V + 5, 3.5), .25, ['D5', 'F#5', 'B5', 'D6', 'B5', 'F#5'], -12, -8)
run('right', 'R', at(V + 7, 3), .25, chroma('A#4', 8), -14, 0)
# second half: octaves above wide arpeggios in eighths, then sixteenths
tune_octaves('verse', [n for n in VERSE if n[0] >= 32], off=3, n_inner=1, drive=False, inner_off=-18, label='b')
for k in range(9, 17):
    bar = V + k - 1
    if k in (15, 16):
        for x in (1, 3):
            rush(at(bar, x), 2, sym_at(at(bar, x + .1)), 33, 62, off0=-22, off1=-16)
    elif k in (12, 13, 14):
        rush(at(bar, 1), 4, sym_at(at(bar, 1.1)), 30, 64, off0=-24, off1=-18)
    else:
        sym = sym_at(at(bar, 1.1))
        seq = wide(sym, bass(sym, 30), 66)[:7]
        for i, j in enumerate([0, 1, 2, 3, 4, 5, 4, 2] if k % 2 else [0, 1, 3, 2, 4, 3, 2, 1]):
            put('left', 'L', at(bar, 1 + i * .5), .5, seq[min(j, len(seq) - 1)], -8 if i == 0 else -20 + (4 if i in (3, 6) else 0))
run('right', 'R', at(V + 9, 3.5), .25, ['F#6', 'C#6', 'A5', 'C#6', 'A5', 'F#5'], -12, -8)
run('right', 'R', at(V + 11, 2), .25, ['D6', 'G6', 'F#6', 'D6', 'B5', 'D6', 'B5', 'G5', 'B5', 'G5', 'F#5', 'D5'], -14, -10)
run('right', 'R', at(V + 15, 4), .25, scale_run('B5', 3, scale('F#7', 'b'), up=False), -12, -8)

# ---------------------------------------------------------------------------------------------- lift (bars 34-41)
L = START['lift']
tune_octaves('lift', [n for n in LIFT if n[0] < 16], off=3, inner_off=-18, drive_off=-28, up=0)      # an octave lower, so that the lift climbs
tune_octaves('lift', [n for n in LIFT if n[0] >= 16], off=3, busy=((28, 32),), inner_off=-18, drive_off=-28)
for b, x, s in LIFT_H[:-1]:
    tremolo(at(L + b - 1, x), 2 if b >= 5 else 4, bass(s, 28), -22 + b, -18 + b * 1.5)
octave('left', 'L', at(L + 7, 1), .5, 'F#1', 0)
run('left', 'L', at(L + 7, 1.5), .25, chroma('A#1', 10), -16, -6)
run('right', 'R', at(L + 7, 2.25), .25, chroma('A#5', 7), -14, 0)
# beat 4 is cut off: a breath before the chorus

# -------------------------------------------------------------------------------------------- chorus (bars 42-57)
C = START['chorus']
tune_octaves('chorus', part_of(CHORUS, 1, 15) + [n for n in CHORUS if n[0] >= 59.9],
             busy=((6.5, 7.5), (14, 16), (21.5, 23.5), (30, 31.5), (38.5, 39.5), (58, 59)))
_mid_prev[0] = None
for k in range(1, 9):
    bar = C + k - 1
    sym = sym_at(at(bar, 1.1))
    leap(at(bar, 1), sym, 28)
    if k in (4, 8):                            # the left hand walks in octaves into the next bar
        for i, p in enumerate({4: ['G#1', 'B1', 'A1', 'G#1'], 8: ['F#2', 'E2', 'C#2', 'A#1']}[k]):
            octave('left', 'L', at(bar, 3 + i * .5), .45, p, -6 + i, gate=.9)
    else:
        leap(at(bar, 3), sym, 28, second=True, last={1: 32, 2: 34, 3: 33, 5: 31, 6: 29, 7: 29}[k])
run('right', 'R', at(C + 1, 3.5), .25, ['C#6', 'E6', 'A6', 'E6'], -12, -6)
run('right', 'R', at(C + 3, 3), .25, chroma('G#5', 8), -14, 0)
run('right', 'R', at(C + 5, 3.5), .25, ['A6', 'F#6', 'D6', 'A5'], -12, -8)
run('right', 'R', at(C + 7, 3), .25, ['C#6', 'E6', 'A#5', 'C#6', 'F#5', 'A#5'], -12, -6)
for k in range(9, 17):
    bar = C + k - 1
    if k == 16:
        rush(at(bar, 1), 2, 'Em7', 28, 64, accent=-4)
        rush(at(bar, 3), 2, 'F#7', 30, 64, accent=-4)
    elif k == 14:
        leap(at(bar, 1), 'A7', 28)
        leap(at(bar, 3), 'A7', 28, second=True, last=pitch_of('A#1'))
    elif k == 15:
        pillar_rush(at(bar, 1), 4, 'Bm', 35, 35, 66, off=-28, octave_off=-4)
    else:
        sym = sym_at(at(bar, 1.1))
        pillar_rush(at(bar, 1), 4, sym, bass(sym, 28), bass(sym, 28), 66, off=-30, octave_off=-4)
run('right', 'R', at(C + 9, 3.5), .25, ['E6', 'A6', 'E6', 'C#6'], -12, -6)
run('right', 'R', at(C + 14, 2.5), .25, ['F#6', 'D6', 'B5', 'F#5'], -14, -10)

# ---------------------------------------------------------------------------------------------- link (bars 58-61)
N = START['link']
HEAD = {1: (('B1', 1, .5), ('B1', 1.5, 1), ('A1', 2.5, .5), ('F#1', 3, 1), ('A1', 4, .5), ('B1', 4.5, .5)),
        2: (('D2', 1, .5), ('D2', 1.5, 1), ('C#2', 2.5, .5), ('B1', 3, 1), ('A1', 4, .5), ('B1', 4.5, .5)),
        3: (('E2', 1, .5), ('E2', 1.5, 1), ('D2', 2.5, .5), ('E2', 3, 1), ('F#2', 4, .5), ('G2', 4.5, .5)),
        4: (('F#2', 1, 1.5), ('E2', 2.5, .5), ('C#2', 3, 1), ('A#1', 4, 1))}
for k, notes in HEAD.items():
    for p, x, d in notes:
        octave('tune', 'L', at(N + k - 1, x), d, p, 3, phrase=f'link{(k - 1) // 2}', low_off=-3)
for p, o in (('D5', -14), ('F#5', -12), ('B5', -2)):
    put('right', 'R', at(N, 1), .5, p, o)
run('right', 'R', at(N, 1.5), .25, ['B6', 'F#6', 'D6', 'B6', 'F#6', 'D6', 'B5', 'F#6', 'D6', 'B5', 'F#5', 'D6', 'B5', 'F#5'], -12, -16)
run('right', 'R', at(N + 1, 1), .25, scale_run('D5', 12, B_MINOR) + [pitch_of(p) for p in ('B6', 'A6', 'G6', 'D6')], -18, -10)
run('right', 'R', at(N + 2, 1), .25, ['E6', 'G6', 'D6', 'E6', 'B5', 'D6', 'G5', 'B5', 'E5', 'G5', 'B5', 'D6', 'E6', 'G6', 'B6', 'G6'], -14, -10)
run('right', 'R', at(N + 3, 1), .25, chroma('F#6', 16, up=False), -10, -16)

# --------------------------------------------------------------------------------------- inner verse (bars 62-69)
I = START['inner_verse']
for o, d, p in part_of(VERSE, 1, 8):           # the tune an octave lower, between the hands: the right thumb on the bar lines, the left thumb elsewhere
    put('tune', 'R' if o % 4 < .01 else 'L', at(I) + o, d, p - 12, 15, phrase=f'inner{int(o // 8)}', gate=1.05)
LACE = {1: [0, 1, 2, 3, 4, 3, 2, 1, 2, 3, 4, 5, 4, 3, 1, None], 2: [None, None, 0, 1, 2, 1, 3, 2, 4, 3, 5, 4, 3, 4, 2, 3],
        3: [1, 2, 3, 4, 5, 4, 3, 2, 3, 4, 5, 4, 3, 2, 1, None], 4: [None, None, 0, 1, 2, 3, 4, 5, 6, 5, 4, 5, 4, 3, 2, 1],
        5: [0, 2, 1, 3, 2, 4, 3, 5, 4, 5, 3, 4, 2, 3, 1, None], 6: [None, None, 1, 2, 3, 4, 5, 6, 5, 4, 3, 4, 3, 2, 1, 2],
        7: [1, 2, 3, 4, 5, 6, 5, 4, 3, 4, 5, 4, 3, 2, 1, None], 8: [None, None, 0, 1, 2, 3, 2, 3, 4, 3, 4, 5, 4, 3, 2, None]}
for k in range(1, 9):
    bar = I + k - 1
    up = tones(sym_at(at(bar, 1.1)), 69, 96)
    for i, j in enumerate(LACE[k]):
        if j is not None:
            put('right', 'R', at(bar, 1) + i * .25, .25, up[min(j, len(up) - 1)], -22 + (4 if i % 4 == 0 else 0) + j * .6)
    b = pitch_of({1: 'B1', 2: 'A1', 3: 'G#1', 4: 'G1', 5: 'E1', 6: 'D2', 7: 'C#2', 8: 'F#1'}[k])
    put('left', 'L', at(bar, 1), 1 if k % 2 == 0 else .5, b, -4)
    if k % 2 == 0:       # where the tune rests or holds, the left hand opens upward under it
        held = {2: (2.0, 3.5, 4.0, 4.5), 4: (1.5, 2, 2.5, 3, 3.5, 4.0, 4.5), 6: (2.0, 3.5, 4, 4.5), 8: (2.0, 3.5, 4.0, 4.5)}[k]
        seq = wide(sym_at(at(bar, 1.1)), b, 55)
        for x, p in zip(held, wave([43, 50, 55, 59, 62] if k == 4 else seq[1:], len(held))):
            put('left', 'L', at(bar, x), .5, p, -20)

# --------------------------------------------------------------------------------------- second lift (bars 70-77)
S = START['second_lift']
tune_octaves('second_lift', [n for n in LIFT if n[0] < 16], off=4, inner_off=-16, drive_off=-24)
for k in range(1, 5):
    b = bass(sym_at(at(S + k - 1, 1.1)), 28)
    for slot in (0, 3, 6, 8, 11, 14):          # the kick: 3+3+2 sixteenths, twice a bar
        octave('left', 'L', at(S + k - 1, 1 + slot / 4), .25, b, -4 if slot in (0, 8) else -10, gate=.8)
# hammered by alternating hands: the lift's units on top of repeated chords
HAM = {5: [('A4', 'C#5', 'E5', 'C#5'), ('A#4', 'C#5', 'F#5', 'C#5')], 6: [('B4', 'D5', 'F#5', 'D5'), ('D5', 'E5', 'G#5', 'E5')],
       7: [('G5', 'G5', 'F#5', 'F#5'), ('E5', 'E5', 'G5', 'G5')], 8: [('F#5', 'F#5', 'F#5', 'F#5')]}
for k, units in HAM.items():
    for h, unit in enumerate(units):
        x0 = 1 + 2 * h
        sym = sym_at(at(S + k - 1, x0 + .1))
        b = bass(sym, 28)
        for i, name in enumerate(unit):
            on = at(S + k - 1, x0 + i * .5)
            hammer_chord(on, .25, pitch_of(name), sym, 1 + (3 if i in (0, 3) else 0), f'second_lift_h{k // 7}')
            if i < 3:
                octave('left', 'L', on if i == 0 else on + .25, .22, b, -3 if i == 0 else -10, gate=.9)
hammer_chord(at(S + 7, 3), .35, pitch_of('F#5'), 'F#7', 4, 'second_lift_cut')
octave('left', 'L', at(S + 7, 3), .35, 'F#1', 2, gate=.8)
# the rest of the bar is silence: the chorus does not come

# ---------------------------------------------------------------------------------------------- hush (bars 78-85)
H = START['hush']
HUSH = part_of(CHORUS, 1, 6) + line('6:4.5:E5:.5 7:1:E5:.5 7:1.5:E5:1 7:2.5:D5:.5 7:3:E5:1 7:4:F5:.5 7:4.5:G5:.5 8:1:F5:1.5 8:2.5:E5:.5 8:3:C#5:2')
for o, d, p in HUSH:
    put('tune', 'R', at(H) + o, d, p + (12 if o < 16 else 0), 8 if o >= 0 else 2, phrase=f'hush{int((o + .75) // 16)}', gate=1.05)
ROLL = {1: ('G2', 'D3', 'B3', 'F#4'), 2: ('G2', 'A3', 'C#4', 'E4'), 3: ('F#2', 'C#3', 'A3', 'E4'), 4: ('G#2', 'B3', 'E4', 'G#4'),
        5: ('G2', 'D3', 'B3', 'F#4'), 6: ('F#2', 'A3', 'D4', 'F#4'), 7: ('E2', 'G3', 'Bb3', 'D4'), 8: ('A1', 'E3', 'G3', 'C#4')}
SECOND = {1: ('D4', 'F#4'), 2: ('C#4', 'A4'), 3: ('C#4', 'E4'), 4: ('B3', 'E4'), 5: ('B3', 'D4'), 6: ('A3', 'D4'), 7: ('Bb3', 'D4'), 8: ('G3', 'C#4')}
for k in range(1, 9):
    for i, p in enumerate(ROLL[k]):
        put('left', 'L', at(H + k - 1, 1) + i * .14, 1.9 - i * .14, p, -12 + i)
    for p in SECOND[k]:
        put('left', 'L', at(H + k - 1, 3), 1.0, p, -18)
    if k % 2:
        put('left', 'L', at(H + k - 1, 4), .5, SECOND[k][0], -20)
        put('left', 'L', at(H + k - 1, 4.5), .5, SECOND[k][1], -18)
for b, x, p in ((2, 4, 'A6'), (4, 4, 'B6'), (4, 4.5, 'E7')):                # drops into the birdbath
    put('right', 'R', at(H + b - 1, x), .5, p, -14)
for b, x, d, p in ((6, 3.5, .5, 'F#4'), (6, 4, .5, 'D4'), (5, 1, 1.5, 'B4'), (7, 1, 1.4, 'Bb4'), (7, 3, 1, 'Bb4'), (8, 1, 1.5, 'C#5'), (8, 3, 1.5, 'G4')):
    put('right', 'R', at(H + b - 1, x), d, p, -14)

# ------------------------------------------------------------------------------------------- cadenza (bars 86-89)
Z = START['cadenza']
octave('left', 'L', at(Z, 1), 1, 'A1', 2)
for p, o in (('C#4', -10), ('G4', -8), ('Bb4', 0)):
    put('tune' if p == 'Bb4' else 'right', 'R', at(Z, 1), .9, p, o, phrase='cadenza0')
dim = [p for p in range(pitch_of('C#3'), pitch_of('Bb6') + 1) if p % 12 in (1, 4, 7, 10)]
for i, p in enumerate(dim):
    h = 'L' if (i // 4) % 2 == 0 else 'R'
    put('left' if h == 'L' else 'right', h, at(Z, 2) + i / 8, 1 / 8, p, -26 + 20 * i / len(dim))
for x, d, p, o in ((4, .5, 'A6', -2), (4.5, .5, 'Bb6', -8)):
    put('tune', 'R', at(Z, x), d, p, o, phrase='cadenza0')
put('right', 'R', at(Z, 4), .5, 'C#6', -14)
# the shears close again, now from the ends of the keyboard
run('right', 'R', at(Z + 1, 1), 1 / 6, chroma('A6', 22, up=False), -8, 10)
run('left', 'L', at(Z + 1, 1), 1 / 6, chroma('A1', 22, up=True), -14, 6)
# the ring hammered: the tune's head in octaves against chords, a step higher each time
for j, (unit, chord) in enumerate(((('F5', 'F5', 'F5', 'E5'), ('A3', 'D4', 'F4')), (('G5', 'G5', 'G5', 'F5'), ('A3', 'D4', 'F4')),
                                   (('A5', 'A5', 'A5', 'G5'), ('Bb3', 'D4', 'G4')), (('Bb5', 'Bb5', 'A5', 'G5'), ('Bb3', 'D4', 'G4')))):
    on0 = at(Z + 2, 1 + j)
    for i, name in enumerate(unit):
        put('tune', 'R', on0 + i * .25, .25, pitch_of(name) + 12, 6 if i == 0 else 2, phrase='cadenza1', gate=.9)
        put('tune', 'R', on0 + i * .25, .25, pitch_of(name), -4 if i == 0 else -8, phrase='cadenza1', gate=.9)
    octave('left', 'L', on0, .25, 'A1' if j % 2 == 0 else 'D1', -2, gate=.9)
    for q in chord:
        put('left', 'L', on0 + .5, .25, q, -10, gate=.85)
for i in range(10):                                             # tremolo between the hands on A7
    on = at(Z + 3, 1) + i * .25
    if i % 2 == 0:
        for q, o in (('A4', -14), ('C#5', -14), ('G5', -12), ('A5', -2)):
            put('tune' if q == 'A5' else 'right', 'R', on, .22, q, o + i * .6, phrase='cadenza2', gate=.9)
    else:
        octave('left', 'L', on, .22, 'A2' if i % 4 == 3 else 'A1', -8 + i * .6, gate=.9)
run('left', 'L', at(Z + 3, 3.5), 1 / 6, scale_run('G2', 6, scale('A7', 'd')), -14, -8)
run('right', 'R', at(Z + 3, 3.5), 1 / 6, scale_run('G4', 6, scale('A7', 'd')), -12, -4)

# ------------------------------------------------------------------------------------- last chorus (bars 90-107)
M = START['last_chorus']
LAST = [(o, d, p + 3) for o, d, p in CHORUS if o < 58.9]
LAST += line('15:4:F5:.5 15:4.5:A5:.5 16:1:G5:.5 16:1.5:G5:1 16:2.5:A5:.5 16:3:Bb5:2 17:1:F6:2 17:3:E6:1 17:4:D6:1 18:1:C#6:2 18:3:E6:1.5')
tune_octaves('last_chorus', [n for n in LAST if n[0] < 55.4], busy=((6, 7.5), (14, 16), (21.5, 23.5), (30, 31.5), (38, 39.5)),
             inner_off=-22, drive_off=-39, shake=True)
tune_octaves('last_chorus', [n for n in LAST if n[0] >= 55.4], busy=((64, 72),), inner_off=-16, drive_off=-30, label='x')
_mid_prev[0] = None
for k in range(1, 19):
    bar = M + k - 1
    sym = sym_at(at(bar, 1.1))
    four = 4 if len(own(sym)) > 3 else 3
    if k in (1, 3, 5, 7, 9, 13):           # a pillar, then a rush up and down
        b = bass(sym, 24)
        pillar_rush(at(bar, 1), 4, sym, b, b + 12, 72, off=-30, octave_off=-4)
    elif k in (2, 6, 10, 11, 12, 14):      # leaps on every eighth between pillars and full chords
        gallop(bar, sym, 24, (55, 70), four, {2: 25, 6: 30, 10: 25, 11: 36, 12: 33, 14: 25}[k])
    elif k in (4, 8):
        leap(at(bar, 1), sym, 24, mid=(55, 70), off_bass=0, off_chord=-24)
        for i, p in enumerate({4: ['B1', 'D2', 'C2', 'B1'], 8: ['A1', 'G1', 'E1', 'C#1']}[k]):
            octave('left', 'L', at(bar, 3 + i * .5), .45, p, -2 + i, gate=.9)
    elif k == 15:
        pillar_rush(at(bar, 1), 4, 'Dm', pitch_of('D1'), pitch_of('D2'), 67, octave_off=4)
    elif k == 16:
        for x, p in ((1, 'G1'), (3, 'Eb1')):
            pillar_rush(at(bar, x), 2, 'Eb', pitch_of(p), pitch_of(p) + 12, 65, off=-25, octave_off=-4)
    elif k == 17:
        for x in (1, 2, 3, 4):
            octave('left', 'L', at(bar, x), .45, 'A1', 3 if x == 1 else -2)
            for q in ['D4', 'F4', 'A4'] if x < 4 else []:
                put('left', 'L', at(bar, x + .5), .4, q, -12)
    elif k == 18:
        tremolo(at(bar, 1), 4, pitch_of('A1'), -10, 2)
run('right', 'R', at(M + 1, 3), .25, ['G6', 'C7', 'G6', 'E6', 'G6', 'E6'], -12, -6)
run('right', 'R', at(M + 3, 3), .25, chroma('B5', 8), -12, 2)
run('right', 'R', at(M + 5, 3.5), .25, ['C7', 'A6', 'F6', 'C6'], -12, -6)
run('right', 'R', at(M + 7, 3.25), .25, chroma('G#6', 5, up=False), -10, -2)
run('right', 'R', at(M + 9, 3), .25, ['G6', 'E6', 'C7', 'G6', 'E7', 'C7'], -12, -4)
for x in (1.5, 2, 2.5, 3.5, 4.5):                                # the top note's chord beaten out below it
    for q in ('A5', 'D6'):
        put('right', 'R', at(M + 16, x), .4, q, -16, gate=.8)
for x in (1.5, 2, 2.5):
    for q in ('E6', 'G6'):
        put('right', 'R', at(M + 17, x), .4, q, -14, gate=.8)

# ---------------------------------------------------------------------------------------------- coda (bars 108-113)
D = START['coda']
hammer_chord(at(D, 1), .4, pitch_of('D6'), 'Dm', 2, 'coda0')
RING = {0: [('D1', 1), ('D1', 1.5), ('D1', 2.5), ('E1', 3), ('F1', 4), ('E1', 4.5)], 1: [('Bb1', 1), ('Bb1', 1.5), ('Bb1', 2.5), ('A1', 3), ('G1', 4), ('F1', 4.5)],
        2: [('B1', 1), ('B1', 1.5), ('B1', 2.5), ('D2', 3), ('B1', 4), ('G1', 4.5)]}
for k, notes in RING.items():
    for p, x in notes:
        octave('left', 'L', at(D + k, x), .5, p, 0 if x == 1 else -6, gate=.9)
run('right', 'R', at(D, 1.5), .25, scale_run('A6', 14, {2, 4, 5, 7, 9, 10, 1}, up=False), -2, -4)
for b, sym, lo in ((1, 'Bb', 'F4'), (2, 'G', 'G4')):              # the right hand climbs in broken octaves filled with the chord
    climb = tones(sym, lo, 'G7')
    for i in range(8):
        on = at(D + b, 1) + i * .5
        j = i if i < 6 else 10 - i
        put('tune', 'R', on, .25, climb[j + 3], -6 + i * .5, phrase='coda0', gate=.95)
        put('right', 'R', on, .25, climb[j + 1], -16, gate=.95)
        put('right', 'R', on + .25, .25, climb[j], -14, gate=.95)
for i in range(16):                                              # A7: hands alternate, climbing
    on = at(D + 3, 1) + i * .25
    if i % 2 == 0:
        hammer_chord(on, .22, pitch_of(['A4', 'C#5', 'E5', 'G5', 'A5', 'C#6', 'E6', 'G6'][i // 2]), 'A7', -6 + i * .4, 'coda1', inner_off=-14)
    else:
        octave('left', 'L', on, .22, 'A2' if i % 4 == 3 else 'A1', -10 + i * .4, gate=.9)
# the plunge: the major tonic (B major as it sounds) for the first time as the goal, both hands down the keyboard
drop = [p for p in range(pitch_of('D2'), pitch_of('D7') + 1) if p % 12 in (2, 6, 9)][::-1][:16]
run('tune', 'R', at(D + 4, 1), .25, drop, 0, 2, phrase='coda2')
run('left', 'L', at(D + 4, 2), .25, [p - 12 for p in drop[4:]], -6, 2)
for x, lows, highs, d in ((1, ['D1', 'D2'], ['A2', 'D3', 'A3'], .45), (2, ['D2', 'A2', 'D3'], ['F#5', 'A5', 'D6', 'F#6'], .45),
                          (3, ['D1', 'A1', 'D2'], ['D4', 'F#4', 'A4', 'D5'], 1.9)):
    for p in lows:
        put('left', 'L', at(D + 5, x), d, p, 2)
    for i, p in enumerate(highs):
        put('tune' if i == len(highs) - 1 else 'right', 'R', at(D + 5, x), d, p, 2 if i == len(highs) - 1 else -6, phrase='coda3')


# ============================================================================================ from events to the parts
def tidy():
    """One piano: a key struck by both hands at once is struck once (the tune keeps it), and a key struck again ends the
    note that held it."""
    prio = {'tune': 0, 'right': 1, 'left': 2}
    EV.sort(key=lambda e: (e['on'], prio[e['voice']], -e['vel']))
    kept, at_key, by_key, dropped, cut = [], {}, {}, 0, 0
    for e in EV:
        twin = at_key.get((e['pitch'], e['on']))
        if twin is not None:
            twin['vel'], twin['dur'] = max(twin['vel'], e['vel']), max(twin['dur'], e['dur'])
            dropped += 1
            continue
        at_key[(e['pitch'], e['on'])] = e
        kept.append(e)
    for e in kept:
        by_key.setdefault(e['pitch'], []).append(e)
    for notes in by_key.values():
        notes.sort(key=lambda e: e['on'])
        for a, b in zip(notes, notes[1:]):
            if a['on'] + a['dur'] > b['on'] - 1e-6:
                a['dur'] = round(b['on'] - a['on'], 6)
                cut += 1
    EV[:] = [e for e in kept if e['dur'] > .02 and e['on'] < BARS * 4 - .01]
    for e in EV:
        e['dur'] = min(e['dur'], BARS * 4 - e['on'])
    return dropped, cut


def shared_time():
    """One player: one line of distance from the beat for both hands, freer in the quiet passages (ms per sixteenth)."""
    out, x = [], 0.0
    for i in range(BARS * 16):
        bar = i / 16 + 1
        x = .62 * x + rnd.gauss(0, (7 if bar < 12 or 78 <= bar < 90 else 3.2) * .75)
        out.append(x)
    return out


dropped, cut = tidy()
drift = shared_time()
song.project['mix'].update({'dynamics': 'wide', 'target_lufs': -14, 'c80_db': 6})
MIX = {'reverb_db': -16, 'space': 'hall', 'bus': 'ensemble', 'highpass': 15, 'width': .65,
       'eq': [[300, -1.5], {'type': 'high_shelf', 'hz': 2600, 'db': 4.5, 'q': .7}]}
parts = {v: song.part(v, role, 'vcsl 0:0', mix={**MIX, 'level_dbfs': lev})
         for v, role, lev in (('tune', 'melody', -20.0), ('right', 'harmony', -25.5), ('left', 'harmony', -23.2))}
for e in sorted(EV, key=lambda e: (e['on'], e['pitch'])):
    bar, beat = int(e['on'] // 4) + 1, e['on'] % 4 + 1
    ms = drift[min(len(drift) - 1, int(round(e['on'] * 4)))]
    if e['voice'] == 'tune':
        ms -= 6 if e['vel'] > 80 else 12          # the melody a little ahead of its chord
    if e['on'] < .01:
        ms = max(0, ms)
    kw = {'phrase': e['phrase']} if e['phrase'] else {}
    parts[e['voice']].note(bar, round(beat, 6), e['pitch'], round(e['dur'], 6), velocity=e['vel'], gate=e['gate'], timing_ms=round(ms, 2), **kw)

# ------------------------------------------------------------------------------------------------------------ the pedal
DRY = []      # spans (from, to) in beats without pedal


def dry(bar, x0, x1):
    DRY.append((at(bar, x0), at(bar, x1)))


dry(1, 2.5, 5)                                    # the shears
dry(K + 5, 1.75, 5)                               # the chromatic fall
dry(L + 7, 3.0, 5)                                # the breath before the chorus
for k in range(1, 9):
    dry(V + k - 1, 2.0, 2.5)                      # verse: short pedal strokes on the basses
    dry(V + k - 1, 3.5, 4.0)
dry(V + 7, 3, 5)
dry(N + 3, 2, 5)
dry(S + 7, 3.4, 5)
for k in range(5, 8):
    dry(S + k - 1, 2.0, 2.4)
    dry(S + k - 1, 4.0, 4.4)
dry(Z + 1, 1, 5)
dry(D + 4, 1.5, 4.9)
changes = {at(b, x) for b, x, _ in HARMONY}
changes |= {at(b, 3) for b in list(range(K, K + 6)) + list(range(C, C + 8)) + list(range(N, N + 4))}     # the leaps: a change at the half bar
changes |= {at(D + 3, x) for x in (1, 2, 3, 4)} | {at(D + 5, 1), at(D + 5, 2), at(D + 5, 3)} | {at(Z + 2, x) for x in (1, 2, 3, 4)} | {at(Z, 4)}
changes |= {at(D + k, 3) for k in range(0, 3)} | {at(M + k, 3) for k in range(0, 18)}
tempo_at = MAP


def bpm(beat):
    return [v for b, v in tempo_at if b <= beat + 1e-9][-1]


def pedal():
    cc = []
    for beat in sorted(changes | {x for span in DRY for x in span}):
        if beat >= BARS * 4 - .05:
            continue
        cc.append([round(beat, 4), 64, 0])
        if not any(a - 1e-9 <= beat < b - 1e-9 for a, b in DRY):
            cc.append([round(beat + .065 * bpm(beat) / 60, 4), 64, 127])
    cc.append([BARS * 4 - .02, 64, 0])
    out = {}
    for b, _, v in sorted(cc, key=lambda e: (e[0], e[2])):
        out[b] = v
    return [[b, 64, v] for b, v in sorted(out.items())]


for p in parts.values():
    p.track['performance']['cc'] = pedal()

# -------------------------------------------------------------------------------------- what the piece is made of
song.project['style'] = {'primary': 'jpop/anime-opening',
                         'borrow': {'tempo': 'orchestral/romantic', 'timbre': 'orchestral/romantic', 'mix': 'orchestral/romantic'}}
song.project['association'] = {
    'source': 'draw', 'seed': 451042606,
    'words': ['plunger', 'birdbath', 'telephone', 'khaki', 'limousine', 'shears', 'inlet', 'salad', 'thimble', 'lace', 'pillar', 'raft'],
    'whole': 'The last chase of a serial. A telephone rings three times in a house by an inlet on the night before a wedding. The seamstress who has '
             'sewn the bride\'s lace hears who is calling, puts her thimble in the pocket of a khaki coat and takes up the shears. Behind her the black '
             'limousine starts its motor; the table and its salad go over; she runs between the pillars of the porch and past the birdbath, where '
             'for a moment everything is still and the moon lies in the water. Then the shears cut the raft free, the lace itself is the sail, and '
             'halfway over the inlet she pushes the plunger of the fireworks meant for the wedding: the whole sky, and the far shore.',
    'gives': [
        {'level': 'melody', 'what': 'the telephone: the tune begins with one pitch three times, and so do the flourish, the link, the cadenza and the coda',
         'where': 'every statement of the chorus tune; bars 1, 58-60, 88, 108-110'},
        {'level': 'form', 'what': 'the shears: the flourish and the cadenza close on the middle by semitone from both ends of the keyboard; the second lift is cut '
                                  'off before its arrival and the birdbath stands where the chorus should be',
         'where': 'bars 1, 77-85, 87'},
        {'level': 'harmony', 'what': 'khaki: the major chord on the fourth degree of the minor key (C sharp over E sharp, later E over G sharp), the raised sixth '
                                     'in the melody, sliding down to the natural; B major is refused at every cadence and given at the plunger',
         'where': 'fourth bar of every chorus phrase, third bar of every verse phrase; bars 112-113'},
        {'level': 'rhythm', 'what': 'the limousine: a 3+3+2 motor in the verse\'s left hand and in the hammered second lift, an octave tremolo in the first',
         'where': 'bars 18-25, 34-40, 70-77'},
        {'level': 'texture', 'what': 'lace: the verse tune threaded through the middle, sixteenths over it and basses under it; the pillars: the last chorus\'s '
                                     'octaves at the bottom of the keyboard; the plunge: both hands from the top to the lowest B',
         'where': 'bars 62-69, 90-107, 112-113'}]}
ALL = ['tune', 'right', 'left']
song.project['plan'] = {
    'identity': 'a tune that rings one pitch three times and then climbs to the raised sixth; one pianist who states it quietly, loses it in the '
                'middle of the lace and wins it back a minor third higher; B major, the relative major of the first key, withheld until the last two bars',
    'high_point': {'section': 'last_chorus', 'means': 'a minor third higher, octaves at the bottom of the keyboard, four-note chords, the phrase '
                                                      'stretched by two bars through the Neapolitan to the tune\'s highest held note (bar 106)'},
    'sections': [
        {'section': 'call', 'sounds': ALL, 'leads': 'tune', 'dynamics': 'fades', 'intensity': .5},
        {'section': 'theme', 'sounds': ALL, 'leads': 'tune', 'dynamics': 'softer', 'feel': 'free', 'intensity': .25, 'differs': 'the tune alone in single notes'},
        {'section': 'breakout', 'sounds': ALL, 'leads': 'tune', 'dynamics': 'louder', 'register': {'tune': 'higher'}, 'intensity': .75,
         'differs': 'octaves and chords, the left hand leaping'},
        {'section': 'verse', 'sounds': ALL, 'leads': 'tune', 'dynamics': 'softer', 'register': {'tune': 'lower'}, 'intensity': .5,
         'differs': 'a 3+3+2 left hand, then wide arpeggios; runs where the tune breathes'},
        {'section': 'lift', 'sounds': ALL, 'leads': 'tune', 'dynamics': 'builds', 'register': {'left': 'lower'}, 'harmony': 'faster', 'intensity': .65,
         'differs': 'an octave tremolo under rising units'},
        {'section': 'chorus', 'sounds': ALL, 'leads': 'tune', 'dynamics': 'louder', 'register': {'tune': 'higher'}, 'intensity': .85,
         'differs': 'leaps, then rushing arpeggios, under the tune in filled octaves'},
        {'section': 'link', 'sounds': ['tune', 'right'], 'leads': 'tune', 'register': {'tune': 'lower'}, 'intensity': .7, 'differs': 'the head of the tune in the left hand'},
        {'section': 'inner_verse', 'sounds': ALL, 'leads': 'tune', 'dynamics': 'softer', 'intensity': .4, 'differs': 'the tune in the middle, both hands around it'},
        {'section': 'second_lift', 'sounds': ALL, 'leads': 'tune', 'dynamics': 'builds', 'harmony': 'faster', 'intensity': .75,
         'differs': 'hammered repeated chords, cut off'},
        {'section': 'hush', 'sounds': ALL, 'leads': 'tune', 'dynamics': 'softer', 'feel': 'free', 'harmony': 'slower', 'intensity': .15,
         'differs': 'free time, single notes, rolled chords'},
        {'section': 'cadenza', 'sounds': ALL, 'dynamics': 'louder', 'feel': 'free', 'intensity': .6,
         'differs': 'no bar line felt: arpeggio, closing chromatic runs, hammered octaves'},
        {'section': 'last_chorus', 'sounds': ALL, 'leads': 'tune', 'dynamics': 'louder', 'intensity': 1.0, 'differs': 'the highest key, the deepest bass, the fullest chords'},
        {'section': 'coda', 'sounds': ALL, 'intensity': .95, 'differs': 'the ring in the lowest octaves, the plunge, three chords'}]}
if (OUT / 'decisions.md').is_file():
    song.decisions_from('decisions.md')

flat = {'timing_sd': 1.2, 'short_sd': 1.2, 'vel_pct': 2.5, 'contrast': 0, 'gate_sd': .015, 'lead': 0}
expression.apply(song.project, {'tune': {**flat, 'arch': 4, 'high_loud': .1, 'spread': 2},
                                'right': {**flat, 'arch': 2, 'spread': 4}, 'left': {**flat, 'arch': 2, 'spread': 4}}, seed=SEED, drift='time')
print(song.save(OUT / 'song.json'))
print('keys struck once for both hands:', dropped, '| notes cut where their key is struck again:', cut, '| notes:', len(EV))


# ------------------------------------------------------------------------------------------ what each hand must do
def hands():
    """Not a certificate: it lists what a pianist would have to look at (more than five keys in a hand, a struck span
    over a ninth, a leap faster than the hand, hands crossing)."""
    def seconds(beat):
        t = 0.0
        for (b0, v), nxt in zip(tempo_at, tempo_at[1:] + [(1e9, None)]):
            if beat <= b0:
                break
            t += (min(beat, nxt[0]) - b0) * 60 / v
        return t
    print('written length', round(seconds(BARS * 4), 1), 's; tune enters', round(seconds(at(T)), 1), 's; breakout', round(seconds(at(K)), 1))
    print('sections start (s):', {s: round(seconds(at(b)), 1) for s, b in START.items()})
    for h in 'RL':
        groups = {}
        for e in EV:
            if e['hand'] == h:
                groups.setdefault(round(e['on'], 3), []).append(e['pitch'])
        ons = sorted(groups)
        for o in ons:
            g = sorted(groups[o])
            where = f'{h} bar {int(o // 4) + 1} beat {o % 4 + 1:.2f}'
            if len(g) > 5:
                print(where, 'has', len(g), 'keys', g)
            if g[-1] - g[0] > 14:
                print(where, 'span', g[-1] - g[0], g)
        worst = []
        for a, b in zip(ons, ons[1:]):
            dt = seconds(b) - seconds(a)
            ga, gb = sorted(groups[a]), sorted(groups[b])
            move = max(0, abs((ga[0] + ga[-1]) / 2 - (gb[0] + gb[-1]) / 2) - 9)      # the hand's own stretch is free
            if move and dt < .5:
                worst.append((move / dt, dt, a, ga, gb))
        for speed, dt, a, ga, gb in sorted(worst, key=lambda w: (-w[0], w[2]))[:16]:
            print(f'{h} leap bar {int(a // 4) + 1} beat {a % 4 + 1:.2f}: {ga} -> {gb} in {dt * 1000:.0f} ms')
        fast = sorted((seconds(b) - seconds(a), a) for a, b in zip(ons, ons[1:]))[:6]
        print(h, 'fastest successive attacks (ms, bar):', [(round(d * 1000), int(a // 4) + 1) for d, a in fast])
        chords = sorted((seconds(b) - seconds(a), a) for a, b in zip(ons, ons[1:]) if len(groups[a]) > 1 and len(groups[b]) > 1)[:6]
        print(h, 'fastest successive chords or octaves (ms, bar):', [(round(d * 1000), int(a // 4) + 1) for d, a in chords])
    cross = {}
    for e in EV:
        cross.setdefault(round(e['on'], 2), []).append(e)
    for o, g in sorted(cross.items()):
        r, l = [e['pitch'] for e in g if e['hand'] == 'R'], [e['pitch'] for e in g if e['hand'] == 'L']
        if r and l and min(r) <= max(l):
            print(f'hands cross at bar {int(o // 4) + 1} beat {o % 4 + 1:.2f}: right from {min(r)}, left to {max(l)}')


if '--hands' in sys.argv:
    hands()
