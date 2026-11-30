"""Halftime at Dusk (Evening Piece for Piano): the composition script.  It writes song.json beside it: python compose.py

One piano in three parts: `tune` (the singing line, in whichever hand), `inner` (the right hand's other notes) and
`left` (bass and left-hand figures).  Bars and beats count from 1; a beat is a quarter note; C4 is MIDI 60."""
import os
import sys

# Python looks first in a script's own folder: this folder leaves the import path before anything else is imported.
HERE = {os.path.normcase(os.path.realpath(d)) for d in (os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.realpath(__file__)))}
sys.path[:] = [p for p in sys.path if os.path.normcase(os.path.realpath(p or os.curdir)) not in HERE]
from pathlib import Path  # noqa: E402

# Edited for this repository: the skill's scripts are found from this file's place, or on PYTHONPATH, and MUSIC_SKILL_CONFIG names the configuration
# with the sound banks (the agent's own lines named folders of the machine it ran on).
SKILL = next((p for d in Path(__file__).resolve().parents for p in (d / 'skills' / 'music-production' / 'scripts', d / 'music-production' / 'scripts') if p.is_dir()), None)
if SKILL:
    sys.path.insert(0, str(SKILL))
CONFIG = os.environ.get('MUSIC_SKILL_CONFIG')
from musiclib import expression, phrasing  # noqa: E402
from musiclib.builder import Song, pitch_of  # noqa: E402

ROOT = Path(__file__).resolve().parent
BARS = 43


def at(bar, beat=1):
    """Beats from the start of the piece."""
    return (bar - 1) * 4 + beat - 1


TEMPO = [
    (at(1), 71),        # the seed, alone
    (at(9), 73),        # the vine: the left hand begins to walk
    (at(13), 66),       # through the telescope: slower, far away
    (at(15), 71),
    (at(17), 73),       # the picnic
    (at(25), 75),       # the climb
    (at(27), 77),
    (at(28), 72),
    (at(28, 3), 58),    # halftime: the breath
    (at(29), 69),       # the climax, broad
    (at(31, 3), 61),    # its highest note
    (at(33), 64),
    (at(34), 62),
    (at(35), 65),
    (at(37), 69),       # the opening again
    (at(41), 62),
    (at(42), 58),
]

song = Song('Halftime at Dusk (Evening Piece for Piano)', bars=BARS, tempo=TEMPO, meter=(4, 4), tail_seconds=2,
            performance={'version': 2}, config=CONFIG)

song.section('seed', 8, intent='The tune alone, single notes, then again over open chords; its last note is missing.')
song.section('vine', 8, intent='Departure: the seed climbs by sequence over a walking left hand; its first two bars seen far off in D-flat.')
song.section('picnic', 8, intent='The tune warm and near: in the tenor with a gurgling right hand, then in the soprano.')
song.section('climb', 4, intent='The cell in fragments over a rising bass; the breath of halftime.')
song.section('near', 6, intent='The climax: the whole tune in octaves, the far D-flat now full under the highest note; falling away.')
song.section('home', 9, intent='The quiet of the opening over a resting bass; the missing last note is found; the seed once more, high, and let go.')

# ---------------------------------------------------------------------------------------------- harmony (written once)
H = [
    (1, 1, 'Fadd9'), (2, 1, 'Bbmaj7'), (3, 1, 'Gm9'), (4, 1, 'C7'),
    (5, 1, 'Fadd9/A'), (6, 1, 'Bbmaj9'), (7, 1, 'Am7'), (8, 1, 'Dm7'),
    (9, 1, 'Bbadd9'), (10, 1, 'Am7'), (11, 1, 'Gm11'), (12, 1, 'C7sus4'), (12, 3, 'C7'),
    (13, 1, 'Dbadd9'), (14, 1, 'Gbmaj7'), (15, 1, 'Bbmadd9'), (16, 1, 'C7sus4'), (16, 3, 'C7'),
    (17, 1, 'Fadd9'), (18, 1, 'Gm9'), (19, 1, 'Dm11/A'), (20, 1, 'Bb69'), (20, 3, 'C7'),
    (21, 1, 'Dm11'), (22, 1, 'Bbmaj9'), (23, 1, 'F69/A'), (24, 1, 'Gm11'), (24, 3, 'C7'),
    (25, 1, 'Dm9'), (26, 1, 'Bb69'), (27, 1, 'Gm9'), (27, 3, 'Am7'), (28, 1, 'Bbmaj9'), (28, 3, 'C7sus4'),
    (29, 1, 'Fadd9'), (30, 1, 'Bbmaj7'), (31, 1, 'Gm9'), (31, 3, 'Db'), (32, 1, 'Ebmaj7'), (33, 1, 'C7sus4'), (33, 3, 'C7'),
    (34, 1, 'Bb'), (34, 3, 'Bbm6'), (35, 1, 'Fadd9'), (36, 1, 'C9sus4'),
    (37, 1, 'Fadd9'), (38, 1, 'Bbmaj7/F'), (39, 1, 'Dm11/F'), (40, 1, 'C7sus4'), (40, 3, 'C7'), (41, 1, 'Fadd9'),
]
for bar, beat, symbol in H:
    song.harmony(bar, beat, symbol)

# One piano: the three parts share its recording, its place and its room.
PIANO = dict(pan=0.0, width=0.6, highpass=22, space='hall')
tune = song.part('tune', 'melody', 'vcsl 0:0', mix={**PIANO, 'level_dbfs': -22.4, 'reverb_db': -16})
inner = song.part('inner', 'countermelody', 'vcsl 0:0', mix={**PIANO, 'level_dbfs': -27.5, 'reverb_db': -16})
left = song.part('left', 'harmony', 'vcsl 0:0', mix={**PIANO, 'level_dbfs': -27.3, 'reverb_db': -16})

# ------------------------------------------------------------------------------------------------- dynamics, by hand
TUNE = phrasing.ramp([
    [at(1), 57], [at(5), 57], [at(8), 59], [at(9), 67], [at(11), 71], [at(12, 3), 70], [at(13), 50], [at(14, 3), 48],
    [at(15), 60], [at(16, 3), 72], [at(17), 76], [at(20), 76], [at(21), 77], [at(24, 3), 80], [at(25), 77], [at(26), 80],
    [at(27), 85], [at(28), 90], [at(28, 3), 84], [at(28, 4), 78], [at(29), 104], [at(30), 104], [at(31), 106],
    [at(31, 3), 113], [at(32), 107], [at(33), 101], [at(34), 78], [at(34, 3), 67], [at(35), 60], [at(36), 54], [at(37), 57],
    [at(39), 57], [at(40, 3), 51], [at(41), 52], [at(42), 41], [at(43), 36]])
LEFT = phrasing.ramp([
    [at(1), 40], [at(5), 40], [at(8), 41], [at(9), 38], [at(12), 44], [at(13), 37], [at(14, 3), 36], [at(15), 41],
    [at(16, 3), 47], [at(17), 48], [at(20), 48], [at(21), 45], [at(24), 50], [at(25), 48], [at(27), 54], [at(28), 60],
    [at(28, 3), 57], [at(29), 69], [at(31), 70], [at(31, 3), 78], [at(32), 71], [at(33), 69], [at(34), 52], [at(34, 3), 45],
    [at(35), 40], [at(37), 39], [at(40), 38], [at(41), 39], [at(43), 38]])
INNER = phrasing.ramp([
    [at(5), 36], [at(8), 37], [at(17), 40], [at(20), 42], [at(21), 46], [at(24), 50], [at(25), 50],
    [at(27), 56], [at(28), 62], [at(28, 3), 56], [at(29), 73], [at(31), 76], [at(31, 3), 88], [at(32), 80], [at(33), 70],
    [at(34), 53], [at(34, 3), 46]])


def vel(v):
    return int(max(1, min(127, round(v))))


def sing(phrase, notes, peak=5, apex=0.6, octave=None, under=10):
    """A phrase of the tune: (bar, beat, pitch, beats), on the plan plus an arch; `octave` doubles it that far below."""
    line = [(at(b, t), d) for b, t, _, d in notes]
    for (b, t, p, d), v in zip(notes, phrasing.sing(line, TUNE, peak, apex)):
        tune.note(b, t, p, d, velocity=vel(v), phrase=phrase)
        if octave:
            tune.note(b, t, pitch_of(p) - octave, d, velocity=vel(v - under), phrase=phrase)


def fill(bar, beat, pitches, beats, off=0):
    for p in (pitches if isinstance(pitches, list) else [pitches]):
        inner.note(bar, beat, p, beats, velocity=vel(INNER(at(bar, beat)) + off))


def bass(bar, beat, pitch, beats, off=0, **kw):
    left.note(bar, beat, pitch, beats, velocity=vel(LEFT(at(bar, beat)) + off), **kw)


def wave(bar, pitches, beat=1, step=.5, first=4, rest=-5):
    """A run of the left hand: its first note held through it and leaning, each fourth step at the plan, the rest lighter."""
    for k, p in enumerate(pitches):
        bass(bar, beat + k * step, p, len(pitches) * step if k == 0 else step, first if k == 0 else (0 if k % 4 == 0 else rest))


# ------------------------------------------------------------------------------------------------------ 1-8  the seed
sing('a1', [(1, 1, 'A4', 1.5), (1, 2.5, 'G4', .5), (1, 3, 'C5', 2),
            (2, 1, 'Bb4', 1), (2, 2, 'A4', 1), (2, 3, 'F4', 2),
            (3, 1, 'A4', 1.5), (3, 2.5, 'G4', .5), (3, 3, 'D5', 2),
            (4, 1, 'C5', 1), (4, 2, 'Bb4', 1), (4, 3, 'G4', 2)])
# single notes: a bass on one, an answer on four, under the tune's held notes
for b, low, answer in [(1, 'F2', 'C3'), (2, 'Bb2', 'F3'), (3, 'G2', 'D3'), (4, 'C3', None)]:
    bass(b, 1, low, 4)
    if answer:
        bass(b, 4, answer, 1, -5)
bass(4, 4, 'G3', .5, -5)
bass(4, 4.5, 'Bb3', .5, -3)

sing('a2', [(5, 1, 'A4', 1.5), (5, 2.5, 'G4', .5), (5, 3, 'C5', 2),
            (6, 1, 'Bb4', 1), (6, 2, 'A4', 1), (6, 3, 'F4', 2),
            (7, 1, 'A4', 1.5), (7, 2.5, 'G4', .5), (7, 3, 'E5', 2),
            (8, 1, 'D5', 1), (8, 2, 'C5', 1), (8, 3, 'A4', 2)])
# open chords, gently rolled: the left hand's fifth or sixth, the right thumb's tenth, and the answer on four again
for b, low, mid, tenth, answer in [(5, 'A2', 'F3', 'C4', 'G3'), (6, 'Bb2', 'F3', 'D4', 'C4'), (7, 'A2', 'E3', 'C4', 'G3'), (8, 'D3', 'A3', 'F4', None)]:
    bass(b, 1, low, 4, timing_ms=-45)
    bass(b, 1, mid, 3, -4, timing_ms=-18)
    fill(b, 1, tenth, 2 if b == 7 else 3)
    if answer:
        bass(b, 4, answer, 1, -5)
bass(8, 4, 'C4', .5, -5)
bass(8, 4.5, 'A3', .5, -3)

# ----------------------------------------------------------------------------------------------------- 9-16  the vine
# the camel's gait: eighths in 3+3+2, the first of each group leaning


def gait(bar, pitches):
    for k, p in enumerate(pitches):
        lead = k in (0, 3, 6)
        bass(bar, 1 + k * .5, p, 4 if k == 0 else (1.5 if k == 3 else 1 if k == 6 else .5), (4 if k == 0 else 1) if lead else -6)


sing('b1', [(9, 1, 'D5', 1.5), (9, 2.5, 'C5', .5), (9, 3, 'F5', 2),
            (10, 1, 'E5', 2), (10, 3, 'D5', 1), (10, 4, 'C5', 1),
            (11, 1, 'D5', 1.5), (11, 2.5, 'C5', .5), (11, 3, 'G5', 2),
            (12, 1, 'F5', 2), (12, 3, 'E5', 1), (12, 4, 'C5', 1)])
gait(9, ['Bb2', 'F3', 'D4', 'Bb3', 'D4', 'F3', 'C4', 'F3'])
gait(10, ['A2', 'E3', 'C4', 'A3', 'C4', 'E3', 'G3', 'E3'])
gait(11, ['G2', 'D3', 'Bb3', 'G3', 'Bb3', 'D3', 'A3', 'D3'])
gait(12, ['C3', 'G3', 'F3', 'Bb3', 'C4', 'G3', 'E4', 'G3'])
# through the telescope: the opening's two bars in D-flat, as thin as the opening and an octave smaller below
sing('b2', [(13, 1, 'F5', 1.5), (13, 2.5, 'Eb5', .5), (13, 3, 'Ab5', 2),
            (14, 1, 'Gb5', 1), (14, 2, 'F5', 1), (14, 3, 'Db5', 2)], peak=3)
bass(13, 1, 'Db4', 4)
bass(13, 4, 'Ab4', 1, -3)
bass(14, 1, 'Gb3', 4)
bass(14, 4, 'Db4', 1, -3)
sing('b3', [(15, 1, 'Db5', 1.5), (15, 2.5, 'C5', .5), (15, 3, 'F5', 2),
            (16, 1, 'F5', 2), (16, 3, 'E5', 1), (16, 4, 'G5', 1)])
gait(15, ['Bb2', 'F3', 'Db4', 'Bb3', 'Db4', 'F3', 'C4', 'F3'])
gait(16, ['C3', 'G3', 'F3', 'Bb3', 'C4', 'G3', 'E4', 'G3'])

# -------------------------------------------------------------------------------------------------- 17-24  the picnic
sing('c1', [(17, 1, 'A3', 1.5), (17, 2.5, 'G3', .5), (17, 3, 'C4', 2),
            (18, 1, 'Bb3', 1), (18, 2, 'A3', 1), (18, 3, 'F3', 2),
            (19, 1, 'A3', 1.5), (19, 2.5, 'G3', .5), (19, 3, 'D4', 2),
            (20, 1, 'C4', 1), (20, 2, 'Bb3', 1), (20, 3, 'G3', 2)])
for b, t, p, d in [(17, 1, 'F2', 4), (18, 1, 'G2', 4), (19, 1, 'A2', 4), (20, 1, 'Bb2', 2), (20, 3, 'C3', 2)]:
    bass(b, t, p, d, timing_ms=-60)      # the low note before the tenor's: broken tenths
# the right hand: a soft dyad on two, then the gurgle in sixteenths while the tenor holds
for b, dyad, run in [(17, ['C5', 'F5'], ['C5', 'F5', 'G5', 'C6', 'A5', 'G5', 'F5', 'C5']),
                     (18, ['D5', 'F5'], ['Bb4', 'D5', 'F5', 'A5', 'G5', 'F5', 'D5', 'Bb4']),
                     (19, ['A4', 'F5'], ['D5', 'F5', 'A5', 'C6', 'A5', 'G5', 'F5', 'D5']),
                     (20, ['D5', 'G5'], ['E5', 'G5', 'C5', 'E5', 'G5', 'C6', 'Bb5', 'G5'])]:
    fill(b, 2, dyad, 1, -2)
    for k, p in enumerate(run):
        fill(b, 3 + k * .25, p, .25, (2 if k in (0, 3) else -3) + (k * 1.5 if b == 20 else 0))
# the soprano takes it up, the left hand in long waves, a second voice in thirds and sixths beneath
sing('c2', [(21, 1, 'A5', 1.5), (21, 2.5, 'G5', .5), (21, 3, 'C6', 2),
            (22, 1, 'Bb5', 1), (22, 2, 'A5', 1), (22, 3, 'F5', 2),
            (23, 1, 'A5', 1.5), (23, 2.5, 'G5', .5), (23, 3, 'D6', 2),
            (24, 1, 'C6', 1), (24, 2, 'Bb5', 1), (24, 3, 'G5', 2)])
for b, t, p, d in [(21, 1, 'F5', 1.5), (21, 2.5, 'E5', .5), (21, 3, 'F5', 1), (21, 4, 'G5', 1),
                   (22, 1, 'D5', 2), (22, 3, 'C5', 1), (22, 4, 'D5', 1),
                   (23, 1, 'C5', 2), (23, 3, 'F5', 1), (23, 4, 'G5', 1),
                   (24, 1, 'F5', 1), (24, 2, 'D5', 1), (24, 3, 'E5', 1), (24, 4, 'C5', 1)]:
    fill(b, t, p, d)
wave(21, ['D2', 'A2', 'F3', 'A3', 'C4', 'A3', 'F3', 'A2'])
wave(22, ['Bb1', 'F2', 'D3', 'F3', 'A3', 'F3', 'D3', 'F2'])
wave(23, ['A1', 'A2', 'F3', 'A3', 'C4', 'A3', 'F3', 'A2'])
wave(24, ['G1', 'G2', 'D3', 'Bb3'])
wave(24, ['C2', 'G2', 'E3', 'Bb3'], beat=3)

# --------------------------------------------------------------------------------------------------- 25-28  the climb
sing('d1', [(25, 1, 'F5', 1.5), (25, 2.5, 'E5', .5), (25, 3, 'A5', 2),
            (26, 1, 'G5', 1.5), (26, 2.5, 'F5', .5), (26, 3, 'C6', 2),
            (27, 1, 'A5', .75), (27, 1.75, 'G5', .25), (27, 2, 'D6', 1),
            (27, 3, 'Bb5', .75), (27, 3.75, 'A5', .25), (27, 4, 'E6', 1),
            (28, 1, 'C6', .75), (28, 1.75, 'Bb5', .25), (28, 2, 'D6', 1), (28, 3, 'C6', 1)], peak=3, apex=.8)
sing('e0', [(28, 4, 'G5', 1)], peak=0)
fill(25, 1.5, ['A4', 'C5'], 1.5)
fill(25, 3.5, ['C5', 'F5'], 1)
fill(25, 4.5, ['C5', 'F5'], .5, -3)
fill(26, 1.5, ['Bb4', 'D5'], 1.5)
fill(26, 3.5, ['D5', 'G5'], 1)
fill(26, 4.5, ['D5', 'G5'], .5, -3)
fill(27, 1.5, ['Bb4', 'D5'], .5)
fill(27, 2, ['F5', 'A5'], 1)
fill(27, 3.5, ['C5', 'E5'], .5)
fill(27, 4, ['G5', 'C6'], 1)
fill(28, 1.5, ['D5', 'F5'], .5)
fill(28, 2, ['F5', 'A5'], 1)
fill(28, 3, ['F5', 'G5'], 1)
wave(25, ['D2', 'A2', 'F3', 'A3', 'D4', 'A3', 'F3', 'A2'])
wave(26, ['Bb1', 'F2', 'D3', 'G3', 'Bb3', 'G3', 'D3', 'F2'])
wave(27, ['G1', 'G2', 'D3', 'Bb3', 'D4', 'Bb3', 'D3', 'G2'], step=.25)
wave(27, ['A1', 'A2', 'E3', 'C4', 'E4', 'C4', 'E3', 'A2'], beat=3, step=.25)
wave(28, ['Bb1', 'F2', 'D3', 'F3', 'Bb3', 'F3', 'D3', 'F2'], step=.25)
bass(28, 3, 'C2', 2)
bass(28, 3, 'G2', 2, -6)

# ------------------------------------------------------------------------------------------------- 29-34  the climax
sing('e1', [(29, 1, 'A5', 1.5), (29, 2.5, 'G5', .5), (29, 3, 'C6', 2),
            (30, 1, 'Bb5', 1), (30, 2, 'A5', 1), (30, 3, 'F5', 2),
            (31, 1, 'A5', 1.5), (31, 2.5, 'G5', .5), (31, 3, 'F6', 2),
            (32, 1, 'Eb6', 1), (32, 2, 'D6', 1), (32, 3, 'Bb5', 2),
            (33, 1, 'C6', 1), (33, 2, 'Bb5', 1), (33, 3, 'G5', 2)], peak=2, apex=.6, octave=12, under=9)
sing('e2', [(34, 1, 'F5', 2), (34, 3, 'Db5', 2)], peak=0)
for b, t, chord, d in [(29, 1, ['C5', 'F5'], 1.5), (29, 3, ['F5', 'A5'], 2),
                       (30, 1, ['D5', 'F5'], 2), (30, 3, ['A4', 'D5'], 2),
                       (31, 1, ['D5', 'F5'], 1.5), (31, 3, ['Ab5', 'Db6'], 2),
                       (32, 1, ['G5', 'Bb5'], 1), (32, 2, ['G5'], 1), (32, 3, ['D5', 'G5'], 2),
                       (33, 1, ['F5', 'G5'], 1), (33, 2, ['F5'], 1), (33, 3, ['C5', 'E5'], 2),
                       (34, 1, ['Bb4', 'D5'], 2), (34, 3, ['G4', 'Bb4'], 2)]:
    fill(b, t, chord, d)


def surge(bar, first, second):
    """Sixteenths over the whole bar in two waves, the touch even, so that all of it stays in the middle layer under the tune."""
    wave(bar, first, step=.25, first=3, rest=-2)
    wave(bar, second, beat=3, step=.25, first=1, rest=-2)


surge(29, ['F1', 'F2', 'C3', 'F3', 'A3', 'F3', 'C3', 'F2'], ['F2', 'C3', 'F3', 'A3', 'C4', 'A3', 'F3', 'C3'])
surge(30, ['Bb1', 'F2', 'D3', 'F3', 'Bb3', 'F3', 'D3', 'F2'], ['Bb2', 'F3', 'A3', 'D4', 'A3', 'F3', 'D3', 'F2'])
surge(31, ['G1', 'G2', 'D3', 'G3', 'Bb3', 'G3', 'D3', 'G2'], ['Db2', 'Ab2', 'F3', 'Ab3', 'Db4', 'Ab3', 'F3', 'Ab2'])
surge(32, ['Eb2', 'Bb2', 'G3', 'Bb3', 'D4', 'Bb3', 'G3', 'Bb2'], ['Eb2', 'Bb2', 'G3', 'Bb3', 'Eb4', 'Bb3', 'G3', 'Bb2'])
surge(33, ['C2', 'G2', 'F3', 'G3', 'Bb3', 'G3', 'F3', 'G2'], ['C2', 'G2', 'E3', 'G3', 'Bb3', 'G3', 'E3', 'G2'])
bass(31, 3, 'Db1', 2, 4)
wave(34, ['Bb1', 'F2', 'D3', 'F3'])
wave(34, ['Bb1', 'F2', 'F3', 'Db4'], beat=3)

# ---------------------------------------------------------------------------------------------------- 35-43  home
sing('f1', [(35, 1, 'C5', 2), (35, 3, 'A4', 2), (36, 1, 'G4', 4)], peak=0)
bass(35, 1, 'F2', 4)
bass(35, 4, 'C3', 1, -5)
bass(36, 1, 'C3', 4)
bass(36, 4, 'G3', 1, -5)
sing('f2', [(37, 1, 'A4', 1.5), (37, 2.5, 'G4', .5), (37, 3, 'C5', 2),
            (38, 1, 'Bb4', 1), (38, 2, 'A4', 1), (38, 3, 'F4', 2),
            (39, 1, 'A4', 1.5), (39, 2.5, 'G4', .5), (39, 3, 'D5', 2),
            (40, 1, 'C5', 1), (40, 2, 'Bb4', 1), (40, 3, 'G4', 2),
            (41, 1, 'F4', 4)], peak=4)
bass(37, 1, 'F2', 4)
bass(37, 4, 'C3', 1, -5)
bass(38, 1, 'F2', 4, -2)
bass(38, 4, 'D3', 1, -5)
bass(39, 1, 'F2', 4, -2)
bass(39, 4, 'D3', 1, -5)
bass(40, 1, 'C3', 4)
bass(40, 4, 'E3', 1, -5)
bass(41, 1, 'F2', 8)
bass(41, 2, 'C3', 7, -4)
bass(41, 3, 'A3', 6, -5)
# the seed once more, small and high, and the last low F
sing('f3', [(42, 1, 'A5', 1.5), (42, 2.5, 'G5', .5), (42, 3, 'C6', 6)], peak=0)
bass(43, 1, 'F1', 4, -2)

# -------------------------------------------------------------------------------------------- the pedal, one foot
# lifted at each change of harmony, and where the bare tune moves by semitone or step over a held bass
CHANGES = sorted({at(b, t) for b, t, _ in H} | {at(2, 2), at(4, 2), at(6, 2), at(8, 2), at(14, 2), at(38, 2), at(40, 2)})
PEDAL = [[0, 64, 127]]
for c in CHANGES:
    if c > 0:
        PEDAL += [[c, 64, 0], [round(c + .07, 3), 64, 127]]
for part in (tune, inner, left):
    part.track['performance']['cc'] = [list(x) for x in PEDAL]

# ---------------------------------------------------------------------------------------- the piece's own record
song.project['style'] = {'primary': 'orchestral/romantic', 'borrow': {'harmony': 'orchestral/cinematic'}}
song.project['mix'] = {'chain': 'bus', 'rules': 2, 'dynamics': 'wide', 'target_lufs': -21, 'range_lu': 14, 'c80_db': 3}
song.project['brief'] = ('Solo piano, cinematic and comforting, about two and a half minutes, gentle and hopeful; a tune simple enough to hum '
                         'stated in the first fifteen seconds; single notes and open chords grow to one full climax two thirds of the way '
                         'through, then the quiet of the opening, and it lets go.')
song.project['authorship'] = 'Every note written for this piece; no existing melody, progression or title quoted.'
song.project['association'] = {
    'source': 'draw', 'seed': 1652934636,
    'words': ['vine', 'gurgle', 'seed', 'cocoon', 'halftime', 'camel', 'basket', 'picnic', 'telescope', 'beetle', 'junkyard', 'puzzle'],
    'whole': ("At the end of a hard day someone closes the gate of the junkyard and sits down on the bank behind it, where the stream "
              "gurgles through a pipe. From a neighbour's window a radio says that it is halftime and then goes quiet. In the basket is the "
              "picnic that nobody had time for, and under the bread a jigsaw puzzle from the heap: a camel walking home, complete but for "
              "its last piece. A vine, grown from a seed that fell between two wrecks, has climbed over them and spun them into a cocoon. "
              "Through an old telescope from the same heap the first star stands small and far; when the telescope is put down it is "
              "simply evening, and near, and the second half need not be played. A beetle walks out of the basket carrying the missing "
              "piece, and the piece goes in."),
    'gives': [
        {'level': 'melody', 'what': "the seed: three notes, a step down and a leap up, open every phrase; the vine: that leap widens each time it climbs, a fourth, a fifth, a sixth, and at the high point a seventh; the puzzle: the tune breaks off on the second degree every time, and its missing last note, the tonic, comes only at the end", 'where': 'tune, bars 1-8, 17-24, 29-33; the last piece at bar 41'},
        {'level': 'harmony', 'what': "the telescope: the tune's first two bars seen small and far off in D-flat; D-flat is near and full under the highest note", 'where': 'bars 13-14; bar 31 beat 3'},
        {'level': 'rhythm', 'what': "the camel's gait, 3+3+2 in the left hand; the gurgle, a sixteenth-note ripple while the tenor holds", 'where': 'left, bars 9-12 and 15-16; inner, bars 17-20'},
        {'level': 'form', 'what': 'halftime: before the climax everything stops but one held chord and one note; after it the bass rests on F', 'where': 'bar 28 beats 3-4; bars 37-39'},
        {'level': 'mix', 'what': 'the cocoon: the piano near, in a soft room (c80 +3 dB), its dark soft layer at both ends of the piece', 'where': 'the whole piece'}]}
song.project['plan'] = {
    'identity': ("A four-bar tune grown from one cell (step down, leap up; then step down, third down) whose leap widens at each return and "
                 "whose last note is missing until the last bars."),
    'high_point': {'section': 'near', 'means': "the tune in octaves with full chords over sixteenths, the bass at its lowest, the widest leap to the highest note (F6), harmonised with D-flat where every earlier statement keeps a chord of F major"},
    'sections': [
        {'section': 'seed', 'sounds': ['tune', 'inner', 'left'], 'leads': 'tune', 'intensity': 0.15, 'differs': 'single notes, then open chords'},
        {'section': 'vine', 'sounds': ['tune', 'left'], 'leads': 'tune', 'register': {'tune': 'higher'}, 'intensity': 0.3,
         'differs': 'a walking left hand in 3+3+2; the theme far off in D-flat'},
        {'section': 'picnic', 'sounds': ['tune', 'inner', 'left'], 'leads': 'tune', 'answers': ['inner'], 'dynamics': 'louder', 'intensity': 0.5,
         'differs': 'the tune in the tenor under a rippling right hand, then in the soprano in thirds and sixths'},
        {'section': 'climb', 'sounds': ['tune', 'inner', 'left'], 'leads': 'tune', 'harmony': 'faster', 'dynamics': 'louder', 'intensity': 0.75,
         'differs': 'fragments of the cell over a rising bass, then everything stops'},
        {'section': 'near', 'sounds': ['tune', 'inner', 'left'], 'leads': 'tune', 'dynamics': 'louder', 'intensity': 1.0,
         'differs': 'octaves, full chords, sixteenths, the lowest bass; then it falls away'},
        {'section': 'home', 'sounds': ['tune', 'left'], 'leads': 'tune', 'register': {'tune': 'lower'}, 'harmony': 'slower', 'dynamics': 'softer', 'intensity': 0.1,
         'differs': 'the opening again over a resting bass; the missing note; the seed, high, and silence', 'feel': 'free'}]}
if (ROOT / 'decisions.md').is_file():
    song.decisions_from('decisions.md')


# ------------------------------------------------------------------------------------ checks of the two hands
def hands():
    notes = [(n['on'], n['on'] + n['duration'], n['pitch'], p.track['id']) for p in (tune, inner, left) for n in p.track['notes']]
    where = lambda on: f'bar {int(on // 4) + 1} beat {on % 4 + 1:g}'
    out = []
    for i, a in enumerate(notes):
        for b in notes[i + 1:]:
            if a[2] == b[2] and a[3] != b[3]:
                if abs(a[0] - b[0]) < 1e-6:
                    out.append(f'{where(a[0])}: key {a[2]} struck by {a[3]} and {b[3]}')
                elif a[0] < b[0] < a[1] - 1e-6 or b[0] < a[0] < b[1] - 1e-6:
                    out.append(f'{where(max(a[0], b[0]))}: key {a[2]} struck again while held ({a[3]}, {b[3]})')
    for on in sorted({n[0] for n in notes}):
        tenor = at(17) <= on < at(21)
        right = [n[2] for n in notes if n[0] == on and n[3] in (('inner',) if tenor else ('tune', 'inner'))]
        lefts = [n[2] for n in notes if n[0] == on and n[3] in (('tune', 'left') if tenor else ('left',))]
        for hand, keys in (('right', right), ('left', lefts)):
            if keys and (max(keys) - min(keys) > 12 or len(keys) > 5):
                out.append(f'{where(on)}: {hand} hand {sorted(keys)} spans {max(keys) - min(keys)}')
    return out


for line in hands():
    print(line)

expression.apply(song.project, {'tune': {'arch': 0, 'feel': -5, 'timing_sd': 6, 'high_loud': .15}, 'inner': {'arch': 0, 'timing_sd': 5, 'spread': 6},
                                'left': {'arch': 0, 'timing_sd': 5, 'spread': 5, 'lead': 0}}, seed=1652934636, drift='time')
print(song.save(ROOT / 'song.json'))
