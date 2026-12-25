"""Homeward by Squid-Light (Ballade): the composition script.  python compose.py writes song.json beside it.

A solo piano piece for two hands, transcribed from an imaginary song (source_song.py).  Every note carries the hand that
plays it (`comment`: RH or LH).  E sharp is written F and B sharp C.

Order of the file: helpers; the arrangement, section by section; the performance (tempo, pedal, dynamics, timing, the
release of a key when its hand has to leave it to the pedal); the project's own fields; the save.
"""
import math
import os
import random
import sys
from fractions import Fraction

HERE = {os.path.normcase(os.path.realpath(d)) for d in (os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.realpath(__file__)))}
sys.path[:] = [p for p in sys.path if os.path.normcase(os.path.realpath(p or os.curdir)) not in HERE]
import importlib.util  # noqa: E402
import json  # noqa: E402
from pathlib import Path  # noqa: E402

# Edited for this repository: the skill's scripts are found from this file's place, or on PYTHONPATH, and MUSIC_SKILL_CONFIG names the configuration
# with the sound banks (the agent's own lines named folders of the machine it ran on). The piano is the Salamander (the agent had the
# Steinway), each of its parts at the level that keeps its loudness.
SKILL = next((p for d in Path(__file__).resolve().parents for p in (d / 'skills' / 'music-production' / 'scripts', d / 'music-production' / 'scripts') if p.is_dir()), None)
if SKILL:
    sys.path.insert(0, str(SKILL))
CONFIG = os.environ.get('MUSIC_SKILL_CONFIG')
from musiclib import blocks  # noqa: E402
from musiclib.builder import Song, name, pitch_of  # noqa: E402

FOLDER = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('source_song', FOLDER / 'source_song.py')
src = importlib.util.module_from_spec(spec)
spec.loader.exec_module(src)

TITLE = '漁火歸園（敘事曲） / Homeward by Squid-Light (Ballade)'
SEED = blocks.seed(TITLE)
R, L = 'RH', 'LH'
NOTES = []  # every note: part, hand, on (beats from 0), dur, pitch, dyn (velocity steps on its voice's curve), voice


# ================================================================ helpers
def at(bar, beat=1.0):
    return (bar - 1) * 4 + float(beat) - 1


def number(text):
    return float(Fraction(text)) if '/' in text else float(text)


def add(part, hand, on, dur, pitch, dyn=0.0, voice=None, **kw):
    NOTES.append({'part': part, 'hand': hand, 'on': round(on, 6), 'dur': dur, 'pitch': pitch, 'dyn': dyn, 'voice': voice or part, **kw})


def put(part, hand, bar, text, shift=0, dyn=0.0, voice=None, **kw):
    """Notes and chords by place: 'beat:P1+P2:beats[:dyn] ...'."""
    for token in text.split():
        f = token.split(':')
        for p in f[1].split('+'):
            add(part, hand, at(bar, number(f[0])), number(f[2]), pitch_of(p) + shift, dyn + (float(f[3]) if len(f) > 3 else 0), voice, **kw)


def run(part, hand, bar, beat, step, text, dyn=0.0, voice=None, dur=None, **kw):
    """Even notes: one token a step, '-' a rest, '+' joins a chord, a trailing '!' an accent ('!!' a stronger one)."""
    t = at(bar, beat)
    for k, token in enumerate(text.split()):
        if token == '-':
            continue
        accent = 7 * (len(token) - len(token.rstrip('!')))
        for p in token.rstrip('!').split('+'):
            add(part, hand, t + k * step, dur or step, pitch_of(p), dyn + accent, voice, **kw)


def tune(hand, bar, text, shift=0, dyn=0.0, double=None, dhand=None, dtext=None, ddyn=0.0):
    """The tune, and where `double` is given its doubling so many half steps away (voice 'double')."""
    put('tune', hand, bar, text, shift, dyn, 'tune')
    if double is not None:
        put('tune', dhand or hand, bar, dtext or text, shift + double, ddyn, 'double')


def tremolo(bar, beat, beats, per_beat, low, high, dyn=0.0):
    """The drum roll: the two keys of an octave in turn."""
    for k in range(round(beats * per_beat)):
        add('bass', L, at(bar, beat) + k / per_beat, 1 / per_beat, pitch_of(low if k % 2 == 0 else high), dyn + (5 if k % per_beat == 0 else 0), 'roll')


SIX = 1 / 6


# ================================================================ 1. intro, bars 1-5: one drop, then the crickets
def intro():
    # the first two notes of the tune's gesture: the note in the hand and the fall (here an octave), alone
    put('line', R, 1, '1:G#6:1.5 2.5:G#5:2:-5', voice='drop')
    # the ostinato is the chorus tune folded small: G# B C# E F# E D# in sixteenths, then a breath
    run('figure', R, 2, 1, .25, 'G#5 B4 C#5 E5 F#5 E5 D#5 -')
    run('figure', R, 2, 3, .25, 'F#5 G#4 B4 D#5 E5 D#5 C#5 -')
    run('figure', R, 3, 1, .25, 'F5 G4 B4 C#5 D#5 C#5 B4 -')
    run('figure', R, 3, 3, .25, 'E5 G#4 A4 C#5 F#5 C#5 A4 -')
    run('figure', R, 4, 1, .25, 'G#5 B4 C#5 F5 F#5 F5 C#5 -')
    run('figure', R, 4, 3, .25, 'F#5 G#4 B4 D#5 E5 D#5 B4 -')
    run('figure', R, 5, 1, .25, 'F#5 A4 C#5 D#5 F#5 D#5 C#5 -')
    run('figure', R, 5, 3, .25, 'E5 G#4 A4 C#5 E5 C#5 A4 -')
    # the bass alone, eight notes down by half steps
    for bar, a, b in ((2, 'A3', 'G#3'), (3, 'G3', 'F#3'), (4, 'F3', 'E3'), (5, 'D#3', 'D3')):
        put('bass', L, bar, f'1:{a}:2 3:{b}:2')


# ================================================================ 2. verse 1, bars 6-13: the tune under the ostinato
def verse1():
    # the first note of each half bar is a slow voice of its own: G# F# G# E F# D# E# E, then G# F# G# G# B G# A F#
    figures = {
        6: ('G#5 B4 C#5 E5 F#5 E5 D#5 -', 'F#5 G#4 C5 D#5 E5 D#5 C5 -'),
        7: ('G#5 B4 C#5 E5 F#5 E5 C#5 -', 'E5 G#4 A#4 C#5 E5 C#5 A#4 -'),
        8: ('F#5 A4 C#5 E5 F#5 E5 C#5 -', 'D#5 F#4 G#4 B4 D#5 B4 G#4 -'),
        9: ('F5 B4 C#5 D#5 F5 D#5 B4 -', 'E5 G#4 A4 C#5 - - - -'),  # they stop; one drop falls into the gap
        # from here the turn at the end of the figure goes up instead of down
        10: ('G#5 B4 C#5 E5 F#5 G#5 E5 -', 'F#5 G#4 C5 D#5 E5 F#5 D#5 -'),
        11: ('G#5 B4 E5 F#5 G#5 F#5 E5 C#5', 'G#5 A#4 C#5 E5 F#5 E5 C#5 -'),  # and it breathes once a bar, not twice
        12: ('B5 C#5 E5 F#5 G#5 F#5 E5 C#5', 'G#5 B4 E5 F#5 G#5 E5 B4 -'),
        # link: the figure lets itself down nearly two octaves to where the tune will be taken up
        13: ('A5 C#5 E5 G#5 E5 C#5 A4 -', 'F#5 D#5 C#5 G#4 F#4 D#4 C4 -'),
    }
    for bar, (a, b) in figures.items():
        run('figure', R, bar, 1, .25, a)
        run('figure', R, bar, 3, .25, b)
    for bar, a, b in ((6, 'C#3', 'C3'), (7, 'B2', 'A#2'), (8, 'A2', 'G#2'), (9, 'G2', 'F#2'),
                      (10, 'C#3', 'C3'), (11, 'B2', 'A#2'), (12, 'A2', 'G#2'), (13, 'F#2', 'G#2')):
        # bars 6, 10: let go before the tune comes down next to it; bar 12: G# held under the A, a small ninth
        put('bass', L, bar, f'1:{a}:{1.5 if bar in (6, 10) else 2} 3:{b}:2', reach=13 if bar == 12 else 12)
    for k in range(1, 9):
        text = src.VERSE[k] if k != 7 else src.VERSE[7].replace('4:A4:1.5', '4:A4:1')
        tune(L, 5 + k, text, -12)
    # the left hand crosses over for one drop at the end of a line
    put('line', L, 7, '4:G#6:.5', voice='drop')
    put('line', L, 9, '4:G#6:.5', voice='drop')
    put('line', L, 11, '4:G#6:.5', voice='drop', dyn=2)


# ================================================================ 3. verse 2, bars 14-21: the tune in octaves, wide arpeggios
def verse2():
    lines = {k: src.VERSE[k] for k in range(1, 9)}
    lines[4] = '3:F#4:1 4:A4:.5 4.5:G#4:.5'  # the repeat answers itself
    for k, text in lines.items():
        tune(R, 13 + k, text, 0, double=-12)
    # the second half fills the octave on the notes that matter: the guitar's chord comes up into the right hand
    put('chords', R, 18, '1.5:B3+D#4:.9 3.5:C#4+E4:1.4')
    put('chords', R, 19, '2:B3+E4:1.2')
    put('chords', R, 20, '1.5:F#4+A4:.9 3.5:C#4+E4:.4 4:C#4+F#4:1.4')
    put('chords', R, 21, '2:F#3+A3:.85')
    # A bass note written longer than a beat is held by the fifth finger while the pedal clears the tune's leaning note;
    # the others are left to the pedal.  In bar 16 the bass comes early, with the tune.
    bass = {14: '1:C#2:.25 3:B1:1.2', 15: '1:A1:1.2 3:G#1:.5', 16: '1:F#1:.25 3:B1:.25 4.5:C#2:.25', 17: '3:F#1:.25', 18: '1:G#1:.25 3:A1:.25',
            19: '1:B1:1.2 3:C#2:.5', 20: '1:D2:.25 3:D2:1.2', 21: '1:D#2:1.2 3:F2:.25'}
    for bar, text in bass.items():
        put('bass', L, bar, text)
    waves = {
        14: ('G#2 E3 C#3 G#2 C#3 G#2 -', 'G#2 B2 G#2 E2 G#2 B2 E3'),
        15: ('E2 A2 E2 A2 B2 C#3 B2', None),
        16: ('C#2 A2 E3 C#3 A2 C#2 -', 'F#2 A2 C#3 A2 F#2 - G#2'),
        17: (None, 'C#2 F#2 A2 C#3 A2 F#2 C#2'),
        18: ('D#2 B2 F#2 B2 D#2 F#2 -', 'E2 B2 C#3 E3 C#3 B2 E2'),
        19: ('G#2 B2 G#2 B2 E3 B2 G#2', None),
        20: ('A2 F#3 A3 F#3 D3 A2 -', 'A2 D3 A2 C#3 E3 F#3 E3'),
        21: ('A2 C#3 A2 C#3 A2 C#3 A2', 'G#2 B2 G#2 F2 G#2 B2 -'),
    }
    run('figure', L, 17, 1, .25, 'C#3 G#2 C#3 G#2 B2 G#2 B2 G#2', voice='arpeggio')
    for bar, (a, b) in waves.items():
        if a:
            run('figure', L, bar, 1.25, .25, a, voice='arpeggio')
        if b:
            run('figure', L, bar, 3.25, .25, b, voice='arpeggio')
    # where the tune rests on a long note the crickets answer above, and the left hand makes room
    put('figure', L, 15, '3.5:E2:.5 4:B2:.5 4.5:G#2:.5', voice='arpeggio')
    run('figure', R, 15, 3.25, .25, 'B4 C#5 E5 F#5 E5 D#5 -', voice='answer')
    put('figure', L, 19, '3.5:G#2:.5 4:E3:.5 4.5:B2:.5', voice='arpeggio')
    run('figure', R, 19, 3.25, .25, 'E5 F#5 G#5 B5 G#5 F#5 -', voice='answer')
    put('line', R, 21, '4:G#6:.5', voice='drop')


# ================================================================ 4. pre-chorus, bars 22-26: the tap drips faster
def prechorus():
    drop = lambda bar, text, **kw: put('line', R, bar, text, voice='tap', **kw)
    for bar, a, b in ((22, 'F#2', 'G2'), (23, 'G#2', 'A2'), (24, 'A#2', 'B2')):
        put('bass', L, bar, f'1:{a}:.5 3:{b}:.5')
    for k in (1, 2, 3):
        tune(L, 21 + k, src.PRE[k], -12)
    put('chords', R, 22, '1:A4+C#5+E5:.75 3:A#4+C#5+E5:.75')
    put('chords', R, 23, '1:B4+D#5+F#5:.6 3:A4+C#5+E5:.6')
    put('chords', R, 24, '1:A#4+C#5+E5:.4 3:C#5+E5+F#5:.4')
    # quarters, dotted eighths, eighths, sixteenths, quintuplets, sextuplets, and one that hangs
    drop(22, '2:G#6:.5 4:G#6:.5')
    drop(23, '1.75:G#6:.4 2.5:G#6:.4 3.75:G#6:.4 4.5:G#6:.4')
    drop(24, '1.5:G#6:.3 2:G#6:.3 2.5:G#6:.3 3.5:G#6:.3 4:G#6:.2 4.25:G#6:.2 4.5:G#6:.2 4.75:G#6:.2')
    run('line', R, 25, 1, .25, ' '.join(['G#6'] * 16), voice='tap', dur=.18)
    run('line', R, 26, 1, .2, ' '.join(['G#6'] * 10), voice='tap', dur=.14)
    run('line', R, 26, 3, SIX, ' '.join(['G#6'] * 6), voice='tap', dur=.12)
    # the hook's climb, B C# E F#, in long notes under the repeated note; it arrives on that note, the hook's first
    put('tune', R, 25, '1:B5:.5 2.5:C#6:.5 4:E6:.5', voice='climb')
    put('tune', R, 26, '1:F#6:.5 2:E6:.5 3:F#6:.5 4:G#6:.4', voice='climb')
    # strings: the left hand rises out of the bass
    put('bass', L, 25, '1:B1:.5')
    put('figure', L, 25, '1.5:F#2:.5 2:B2:.5 2.5:E3:.5 3:A3:.5 3.5:C#4:.5 4:E4:.5 4.5:F#4:.5', voice='swell')
    put('bass', L, 26, '1:B1:.5')
    put('figure', L, 26, '1.5:F#2:.5 2:B2:.5 2.5:D#3:.25 2.75:F#3:.25 3:A3:.25 3.25:D#4:.25 3.5:F#4:.25 3.75:A4:.25 4:B4:.4', voice='swell')


# ================================================================ 5. chorus 1, bars 27-35: tune with chord blocks, big arpeggios
def chorus1():
    for k, text in src.CHORUS.items():
        tune(R, 26 + k, text.replace('4.5:E5:3', '4.5:E5:2.5'))
    put('chords', R, 27, '1:C#5+E5:.9 2:C#5+E5:.4:-7 3:A4:.7 4.5:A4+C#5:.5')
    put('chords', R, 28, '1:B4+D#5:.5 2:F#4+B4:1')
    put('chords', R, 29, '1:B4+D#5:.9 2:B4+D#5:.4:-7 3:F#4:.7 4.5:G#4:.5')
    put('chords', R, 30, '1:G#4+B4:.5')
    put('chords', R, 31, '1:E4+A4:.7 2.5:A4+C#5:.45 3:C#5+E5:.5 4.5:A#4+C#5:.45')
    put('chords', R, 32, '1:B4+E5:.5 2.5:E4+G#4:.45 3:G#4+B4:.7 4.5:B4+E5:.45')
    put('chords', R, 33, '1:C#5+E5:.9 2:C#5+E5:.4:-5 3:E4+A4:.7 3.75:A4:.7 4.5:G#4+B4:.5')
    put('chords', R, 34, '1:G#4+B4:1.5')
    # each phrase's long note is answered: by the hook in miniature, then by the verse's first line inside the hand
    run('figure', R, 28, 3, .25, 'D#6 F#5 G#5 B5 C#6 B5 A#5 -', voice='answer')
    put('line', R, 30, '2:G#4:.5 2.5:D#4:.5 3:E4:.5 3.5:F#4:.5 4:G#4:1', voice='line')
    # left hand
    for bar, text in {27: '1:A1:.25', 28: '1:B1:1.2', 29: '1:G#1:.25 4:C2:.25', 30: '1:C#2:1.2 3:B1:.25', 31: '1:A1:.25 3:A#1:.25',
                      32: '1:B1:.25 3:C#2:.25', 33: '1:F#1:.25 3:B1:1.2', 34: '1:E1:.25 3:E2:2', 35: '1:D#2:2 3:D2:2'}.items():
        put('bass', L, bar, text)
    w = lambda bar, beat, text: run('figure', L, bar, beat, .25, text, dyn=-3 if bar in (28, 30) else 0, voice='arpeggio')
    w(27, 1.25, 'E2 A2 C#3 E3 G#3 B3 C#4 E4! C#4 B3 G#3 E3 C#3 A2 E2')
    w(28, 1.25, 'F#2 B2 F#2 B2 D#3 F#3 B3 D#4! B3 F#3 D#3 B2 F#2 B1 F#2')
    w(29, 1.25, 'D#2 G#2 B2 D#3 F#3 G#3 B3 D#4! B3 G#3 F#3')
    w(29, 4.25, 'G#2 D#3 F#3')
    w(30, 1.25, 'G#2 C#3 G#2 C#3 E3 G#3 B3')
    w(30, 3.25, 'G#2 C#3 E3 G#3 E3 C#3 G#2')
    w(31, 1.25, 'E2 A2 C#3! E3 A3 E3! C#3')
    w(31, 3.25, 'E2 G#2 C#3! E3 G#3 E3! C#3')
    w(32, 1.25, 'G#2 B2 E3! G#3 B3 G#3! E3')
    w(32, 3.25, 'G#2 C#3 E3! G#3 E3 C#3! G#2')
    w(33, 1.25, 'C#2 F#2 A2 C#3 E3 C#3 A2')
    w(33, 3.25, 'F#2 A2 F#2 A2 D#3 A2 F#2')
    w(34, 1.25, 'B1 E2 G#2 B2 D#3 F#3 G#3')
    # link: the end of the introduction, now from the A the chorus reached; the bass slips E D# D towards C#
    run('figure', R, 34, 3, .25, 'G#5 B4 D#5 E5 G#5 E5 D#5 -')
    run('figure', R, 35, 1, .25, 'A5 C#5 D#5 F#5 A5 F#5 D#5 -')
    run('figure', R, 35, 3, .25, 'G#5 A4 C#5 E5 G#5 E5 C#5 -')


# ================================================================ 6. interlude, bars 36-39: the ostinato low, bells over it, no light
def interlude():
    run('figure', R, 36, 1, .25, 'G#4 B3 C#4 E4 F#4 E4 D#4 -')
    run('figure', R, 36, 3, .25, 'G#4 B3 C#4 E4 F#4 E4 C#4 -')
    run('figure', R, 37, 1, .25, 'E4 G#3 A#3 C#4 E4 C#4 A#3 -')
    run('figure', R, 37, 3, .25, 'F#4 A3 C#4 E4 G#4 E4 C#4 -')
    run('figure', R, 38, 1, .25, 'G#4 A3 C#4 E4 F#4 E4 C#4 -')
    put('figure', R, 38, '3:G#4:.5')
    # the left hand goes to and fro across the right: bass below, and above it the chorus tune in bells, G# B C# E F# E,
    # which stops one note short
    put('bass', L, 36, '1:C#2:.5 3:B1:.5')
    put('bass', L, 37, '1:A#1:.5 3:A1:.5')
    put('bass', L, 38, '1:D2:.5')
    put('tune', L, 36, '2:G#6:1 4:B5:1', voice='bell')
    put('tune', L, 37, '2:C#6:1 4:E6:1', voice='bell')
    put('tune', L, 38, '2:F#6:1 3:E6:1', voice='bell')


# ================================================================ 7. verse 3, bars 40-45: two tunes at once
def verse3():
    # the tune is varied where it climbs: A fills the step between G# and B
    for k, text in {40: src.VERSE[1], 41: src.VERSE[2], 42: src.VERSE[5].replace('3.5:G#4:1.5', '3.5:G#4:1 4.5:A4:.5'), 43: src.VERSE[6].replace('2:G#4:2.5', '2:G#4:3'), 44: src.VERSE[7],
                    45: '1.5:G#4:.5 2:F#4:3'}.items():
        tune(R, k, text)
    # the cello: the chorus tune under the verse tune, begun by the right thumb and taken over by the left hand; from the
    # third beat of bar 41 it is itself the bass
    put('line', R, 41, '1:G#3:1.5', voice='cello')
    put('line', L, 41, '2.5:B2:.5 3:C#3:.75 3.75:E3:.75 4.5:F#3:1', voice='cello')
    put('line', L, 42, '1.5:E3:.5 2:D#3:1', voice='cello')
    put('line', L, 43, '1:F#3:1.5 2.5:G#2:.5 3:B2:.75 3.75:D#3:.75 4.5:E3:1', voice='cello')
    put('line', L, 44, '1.5:D#3:.5 2:C#3:1 3:E3:1 4:F#3:1', voice='cello')
    put('line', L, 45, '1:E3:1 2:C#3:1 3:E3:.5 3.5:F#3:.5 4:A3:1', voice='cello')
    put('bass', L, 40, '1:C#3:4')
    put('chords', L, 40, '1:G#3:3.9')
    put('chords', R, 40, '1.5:B3:2.4')
    put('bass', L, 41, '1:A1:1.2')
    put('chords', L, 41, '1.5:E2:.7')
    put('chords', R, 41, '2:C#4:2.4')
    put('bass', L, 42, '1:G#2:2 3:C#3:2')
    put('chords', L, 42, '3.5:G#3:1.4')
    put('chords', R, 42, '1.5:B3:3')
    put('bass', L, 43, '1:A2:1.4')
    put('chords', R, 43, '2:C#4:.5 2.5:B3:2.5')
    put('bass', L, 44, '1:F#2:2 3:G#2:2')
    put('chords', R, 44, '1.5:A4:.9 3:B3:2')
    put('bass', L, 45, '1:A2:2 3:B2:2')
    put('chords', R, 45, '1:C#4:2 3:B3:2')


# ================================================================ 8. build, bars 46-49: the roll, and the hook tried from E, F, F sharp and G
def build():
    # over the roll the hook makes four false starts, each a half step nearer to its G#: from E (the drop to B is a fourth),
    # F (a tritone), F# (a fifth), G (a minor sixth); bar 50 has the true one (a major sixth).  The third is at double
    # speed and twice, the fourth in fragments of a beat, then only its first note, struck four times
    tremolo(46, 1, 4, 6, 'B1', 'B2')
    tremolo(47, 1, 4, 8, 'B1', 'B2')
    tremolo(48, 1, 4, 8, 'B1', 'B0')
    tremolo(49, 1, 3.75, 8, 'B1', 'B0')
    for k in (1, 2):
        tune(R, 45 + k, src.BUILD[k])
    put('chords', R, 46, '1:A3+C#4:1.4 2:A3+C#4:.4:-6 3:A3:.7 3.75:A3+C#4:.7 4.5:A3+D4:.45')
    put('chords', R, 47, '1:A3+D4:1.4 2:A3+D4:.4:-6 3:A3:.7 3.75:A3+D4:.7 4.5:A3+D#4:.45')
    for k in (3, 4):
        tune(R, 45 + k, src.BUILD[k], double=-12)
    put('chords', R, 48, '1:A4+D#5:.7 2:A4:.35 2.375:A4+D#5:.35 2.75:A4+D#5:.23 3:A4+D#5:.7 4:A4:.35 4.375:A4+D#5:.35 4.75:B4+D#5:.23')
    put('chords', R, 49, '1:B4+D#5:.45 2:B4+D#5:.45 3:B4+D#5:.2:-3 3.25:B4+D#5:.2:-4 3.5:B4+D#5:.2:-5 3.75:B4+D#5:.2:-6')
    run('figure', R, 49, 4.125, .125, 'B6 G6 D#6 B5 G5 D#5 B4', voice='fall')


# ================================================================ 9. chorus 2, first half, bars 50-57: three layers in two hands
def chorus2a():
    # The bass octave is struck and left to the pedal.  On the downbeat the right thumb has the tune; from there the right
    # hand is at the top and the left thumb sings the rest, its own chord under it.  At each note the thumb sings the figure
    # at the top touches the same note three octaves higher (the accents): violins doubling the voice.
    g = lambda bar, beat, step, text: run('figure', R, bar, beat, step, text, voice='glitter')
    # 50
    put('bass', L, 50, '1:A0+A1:.5:13')
    tune(R, 50, '1:G#4:1.5', double=12, dtext='1:G#4:.5')
    tune(L, 50, '2.5:B3:.5 3:C#4:.75 3.75:E4:.75 4.5:F#4:.5')
    put('chords', R, 50, '1:C#5+E5:.5')
    put('chords', L, 50, '2:E3+A3:.4 2.5:E3:.45 3:E3+A3:.7 3.75:A3+C#4:.7 4.5:A3+C#4:.45')
    g(50, 1.5, .25, 'C#7 E7 F#7 C#7 B6! - C#7! G#6 B6 E7! C#7 E7 F#7! -')
    # 51: the bass is held by the hand until the pedal has cleared the tune's leaning note
    put('bass', L, 51, '1:B0+B1:1.15')
    tune(R, 51, '1:F#4:.5 1.5:E4:.5 2:D#4:2.5', double=12, dtext='1:F#4:.5 1.5:E4:.5 2:D#4:.8')
    put('chords', R, 51, '1:B4+D#5:.5 2:F#4+B4:.8')
    run('figure', L, 51, 2.5, .25, 'D#3 F#3 B3 F#3 D#3 B2 F#2 D#3 B2 A2', voice='wave')
    g(51, 3, .25, 'D#7 F#6 G#6 B6 C#7 B6 A#6 -')
    # 52
    put('bass', L, 52, '1:G#1+G#2:.5')
    tune(R, 52, '1:F#4:1.5', double=12, dtext='1:F#4:.5')
    tune(L, 52, '2.5:G#3:.5 3:B3:.75 3.75:D#4:.75 4.5:E4:.5')
    put('chords', R, 52, '1:B4+D#5:.5')
    put('chords', L, 52, '2:D#3+F#3:.4 2.5:D#3:.45 3:D#3+F#3:.7 3.75:F#3+B3:.7 4.5:G#3+B3:.45')
    g(52, 1.5, .25, 'B6 D#7 F#7 B6 G#6! - B6! F#6 G#6 D#7! B6 D#7 E7! -')
    # 53
    put('bass', L, 53, '1:C#1+C#2:1.15 3:B0+B1:.5')
    tune(R, 53, '1:E4:.5 1.5:D#4:.5 2:C#4:2.5', double=12, dtext='1:E4:.5 1.5:D#4:.5 2:C#4:1.2')
    put('chords', R, 53, '1:G#4+C#5:.5 2:E4+G#4:1.2')
    put('chords', L, 53, '2.5:G#2+C#3+E3:.4 4:C#3+E3+G#3:.4 4.5:C#3+E3+G#3:.4')
    # the figure falls into the hand's next place instead of leaping to it
    g(53, 3.5, SIX, 'G#7 E7 C#7 B6 G#6 E6 C#6 B5 -')
    # 54: the band's 3+3+2
    put('bass', L, 54, '1:A0+A1:.5 3:A#0+A#1:.5')
    tune(R, 54, '1:C#4:.75 3:G#4:.75', double=12, dtext='1:C#4:.5 3:G#4:.5')
    tune(L, 54, '1.75:E4:.75 2.5:F#4:.5 3.75:E4:.75 4.5:F#4:.5')
    put('chords', R, 54, '1:E4+A4:.5 3:C#5+E5:.5')
    put('chords', L, 54, '1.75:A3:.7 2.5:A3+C#4:.45 3.75:A#3+C#4:.7 4.5:A#3+C#4:.45')
    g(54, 1.5, .125, 'A6 C#7 E7! C#7 A6 B6 C#7 E7 F#7!')
    g(54, 3.5, .125, 'G#6 C#7 E7! C#7 G#6 A#6 C#7 E7 F#7!')
    # 55
    put('bass', L, 55, '1:B0+B1:.5 3:C#1+C#2:.5')
    tune(R, 55, '1:G#4:.75 3:E4:.75', double=12, dtext='1:G#4:.5 3:E4:.5')
    tune(L, 55, '1.75:B3:.75 2.5:C#4:.5 3.75:F#4:.75 4.5:G#4:.5')
    put('chords', R, 55, '1:B4+E5:.5 3:G#4+C#5:.5')
    put('chords', L, 55, '1.75:E3+G#3:.7 2.5:E3+G#3:.45 3.75:B3+C#4:.7 4.5:B3+E4:.45')
    g(55, 1.5, .125, 'G#6 E7 B6! E7 G#7 E7 B6 G#6 C#7!')
    g(55, 3.5, .125, 'G#6 C#7 F#7! C#7 G#6 C#7 E7 F#7 G#7!')
    # 56: the layers close into chords
    put('bass', L, 56, '1:F#1+F#2:.5 3:B0+B1:.5')
    tune(R, 56, '1:A4:1.5', double=12, dtext='1:A4:.5')
    tune(L, 56, '2.5:B3:.5')
    tune(R, 56, '3:C#4:.75 3.75:D#4:.75 4.5:E4:1.5', double=12)
    put('chords', R, 56, '1:C#5+E5:.5 3:F#4+A4:.7 3.75:F#4+A4:.7 4.5:G#4+B4:.5')
    put('chords', L, 56, '2:C#3+E3:.4 2.5:E3+A3:.45')
    run('figure', L, 56, 3.5, .25, 'F#2 A2 D#3 F#3 B2 G#2', voice='wave')
    g(56, 1.5, .125, 'A6 C#7 E7 G#7 A7 G#7 E7 C#7 B6!')
    # 57: link, one breath up four octaves; E7 promises the A this chorus began on, and bar 58 answers with D
    put('bass', L, 57, '1:E1+E2:.5 3:E1+E2:.5')
    put('chords', R, 57, '1:G#4+B4:.8')
    put('chords', L, 57, '2:B2+E3+G#3:.4 3.5:B2+D3+G#3:.4 4:D3+G#3+B3:.4 4.5:G#3+B3+D4:.4')
    run('figure', R, 57, 2, .125, 'B3 C#4 E4 F#4 G#4 B4 C#5 E5 F#5 G#5 B5 D6 E6 F#6 G#6 B6 D7 E7 F#7 G#7 B7', voice='rise')


# ================================================================ 10. chorus 2, second half, bars 58-67: the tune on top, the bass climbing
def chorus2b():
    wave = lambda bar, beat, text: run('figure', L, bar, beat, SIX, text, voice='wave')
    full = lambda bar, text, inner: (tune(R, bar, text, 12, double=-12), put('chords', R, bar, inner))
    full(58, '1:G#5:1.5 2.5:B4:.5 3:C#5:.75 3.75:E5:.75 4.5:F#5:.5', '1:C#6+E6:.5 2:C#6+E6:.4:-9 2.5:F#5:.45 3:F#5+A5:.7 3.75:A5+C#6:.7 4.5:B5+D#6:.45')
    full(59, '1:F#5:.5 1.5:E5:.5 2:D#5:2.5', '1:B5+D#6:.5 2:F#5+B5:.9 3:F#5+B5:.6:-7 4:F#5+B5:.4:-9')
    full(60, '1:F#5:1.5 2.5:G#4:.5 3:B4:.75 3.75:D#5:.75 4.5:E5:.5', '1:B5+D#6:.5 2:B5+D#6:.4:-9 2.5:B4+E5:.45 3:E5+G#5:.7 3.75:G#5+B5:.7 4.5:G#5+C#6:.45')
    full(61, '1:E5:.5 1.5:D#5:.5 2:C#5:2.5', '1:G#5+C#6:.5 2:E5+G#5:.9 3:F5+G#5:.9 4:F5+G#5:.4:-6')
    full(62, '1:C#5:.75 1.75:E5:.75 2.5:F#5:.5 3:G#5:.75 3.75:E5:.75 4.5:F#5:.5', '1:E5+A5:.7 1.75:A5+C#6:.7 2.5:A5+C#6:.45 3:B5+E6:.7 3.75:G#5+B5:.7 4.5:B5+D#6:.45')
    full(63, '1:G#5:.75 1.75:B4:.75 2.5:C#5:.5 3:E5:.75 3.75:F#5:.75 4.5:G#5:.5', '1:C#6+E6:.7 1.75:E5+G#5:.7 2.5:E5+A5:.45 3:G#5+C#6:.7 3.75:A#5+C#6:.7 4.5:C#6+E6:.45')
    full(64, '1:B5:1.5 2.5:B4:.5 3:C#5:.75 3.75:D#5:.75 4.5:E5:.5', '1:E6+G#6:.5 2:E6+G#6:.4:-9 2.5:E5+G#5:.45 3:F#5+A5:.7 3.75:F#5+A5:.7 4.5:G5+B5:.45')
    # the hook itself climbs by whole steps: C, D, E
    full(65, '1:E5:1.5 2.5:G4:.5 3:B4:.75 3.75:E5:.75 4.5:F#5:.5', '1:G5+B5:.5 2:G5+B5:.4:-9 2.5:B4+D5:.45 3:D5+G5:.7 3.75:G5+B5:.7 4.5:A5+C#6:.45')
    full(66, '1:F#5:1.5 2.5:A4:.5 3:C#5:.75 3.75:F#5:.75 4.5:G#5:.5', '1:A5+C#6:.5 2:A5+C#6:.4:-9 2.5:C#5+F#5:.45 3:F#5+A5:.7 3.75:A5+C#6:.7 4.5:B5+E6:.45')
    full(67, '1:G#5:3', '1:B5+E6:.6')
    for bar, text in {58: '1:D1+D2:.45', 59: '1:D#1+D#2:1.15', 60: '1:E1+E2:.45 3:E2:.45:-6', 61: '1:E1+E2:1.15 3:F1+F2:.45', 62: '1:F#1+F#2:.7 3:G#1+G#2:.7',
                      63: '1:A0+A1:.7 3:A#0+A#1:.7', 64: '1:B0+B1:.45 3:B0+B1:.45', 65: '1:C1+C2:.45 3:G1+G2:.45', 66: '1:D1+D2:.45 3:A1+A2:.45', 67: '1:E1+E2:.6'}.items():
        put('bass', L, bar, text)
    wave(58, 1.5, 'A2 D3 F#3 A3 C#4 E4 F#4 E4 C#4 A3 F#3 D3 A2 D3 F#3 A3 C#4 A3 F#3 B2 -')
    wave(59, 2 + 2 * SIX, 'B2 D#3 F#3 B3 D#4 F#4 D#4 B3 F#3 D#3 B2 D#3 F#3 B3 F#3 -')
    # verse 3 had the chorus tune under the verse tune; here they have changed places: the horns sing the verse's first line,
    # the left thumb, and the rest of that hand goes on rocking under it
    put('line', L, 60, '1.5:G#3:1 2.5:D#3:.5 3:E3:.5 3.5:F#3:.5 4:G#3:.9', voice='horn')
    wave(60, 1.5, '- E3 B2 E3 B2 G#2 - B2 G#2 - B2 G#2 - B2 G#2 - E3 B2 E3 B2 -')
    put('line', L, 61, '2.5:E3:.45 3.5:F3:.95 4.5:B3:.45', voice='horn')
    wave(61, 2 + 2 * SIX, 'G#2 - C#3')
    wave(61, 3.5, '- C#3 G#2 C#3 G#2 C#3 - F3')
    # everybody on the band's rhythm, the drums filling it in: chords in sixteenths, their tops pushing up into each bass note
    put('chords', L, 62, '1.5:C#3+F#3+A3:.22 1.75:C#3+F#3+A3:.22:7 2:C#3+F#3+A3:.22 2.25:C#3+F#3+B3:.22 2.5:C#3+E3+C#4:.4:7 '
                         '3.5:B2+E3+G#3:.22 3.75:B2+E3+G#3:.22:7 4:B2+E3+G#3:.22 4.25:B2+E3+A3:.22 4.5:B2+E3+B3:.4:7', voice='tutti')
    put('chords', L, 63, '1.5:C#3+E3+A3:.22 1.75:C#3+E3+A3:.22:7 2:C#3+E3+A3:.22 2.25:C#3+E3+B3:.22 2.5:C#3+A3+C#4:.4:7 '
                         '3.5:E3+G#3+C#4:.22 3.75:E3+G#3+C#4:.22:7 4:E3+G#3+C#4:.22 4.25:E3+G#3+D#4:.22 4.5:E3+C#4+E4:.4:7', voice='tutti')
    # the tops of these waves are a voice: B C# D E F# G#, a step every half bar, under the hook that climbs over them
    wave(64, 1.5, 'G#2 B2 E3 G#3 B3!! G#3 E3 -')
    wave(64, 3.5, 'F#2 A2 D#3 F#3 A3 C#4!! A3 F#3 -')
    wave(65, 1.5, 'G2 C3 E3 G3 B3 D4!! B3 -')
    wave(65, 3.5, 'D3 G3 B3 D4 E4!! D4 B3 G3 -')
    wave(66, 1.5, 'A2 D3 F#3 A3 C#4 F#4!! C#4 -')
    wave(66, 3.5, 'E3 A3 C#4 E4 G#4!! E4 C#4 A3 -')
    # the yo-yo at the full length of its string: from the top of the keyboard to the bottom
    run('tune', R, 67, 1.75, .1, 'B7 G#7 F#7 E7 C#7 B6 G#6 F#6 E6 C#6 B5 G#5 F#5 E5 C#5 B4', voice='cascade')
    run('tune', L, 67, 3.35, .1, 'G#4 F#4 E4 C#4 B3 G#3 F#3 E3 C#3 B2 G#2 E2 B1 E1', voice='cascade')


# ================================================================ 11. hush, bars 68-69: the tap turned off, 5 4 3 2 1
def hush():
    run('line', R, 68, 1, .2, 'G#6 G#6 G#6 G#6 G#6', voice='tap', dur=.15)
    run('line', R, 68, 2, .25, 'G#6 G#6 G#6 G#6', voice='tap', dur=.2)
    run('line', R, 68, 3, 1 / 3, 'G#6 G#6 G#6', voice='tap', dur=.25)
    run('line', R, 68, 4, .5, 'G#6 G#6', voice='tap', dur=.4)
    put('line', R, 69, '1:G#6:1.5 2.5:G#5:1.5:-4', voice='tap')
    put('bass', L, 68, '1:A1:.5')
    put('chords', L, 68, '1.5:E3+G#3+C#4:3.4')
    put('bass', L, 69, '1:B1:.5')
    put('chords', L, 69, '1.5:F#3+A3+E4:3.4')


# ================================================================ 12. benediction, bars 70-75: the verse in the major, two octaves apart
def benediction():
    top = {70: src.VERSE[1], 71: src.VERSE[2], 72: src.VERSE[5], 73: src.VERSE[6].replace('1.5:C#5:.5', '1.5:C#5:.25 1.75:B4:.25'), 74: src.VERSE[7], 75: src.VERSE[8]}
    # bar 73 turns back through B on its way down; the lower voice sings only the notes that matter, two octaves under the upper
    low = {70: '1.5:G#4:1 2.5:D#4:.5 3:E4:1 4:G#4:1', 71: '2:E4:2.5', 72: '1.5:G#4:1 2.5:D#4:.5 3.5:G#4:1.5',
           73: '1.5:C#5:.5 2:G#4:2.5', 74: '1.5:C#5:1 2.5:E4:.5 3:F#4:1 4:A4:1', 75: '2.5:D#4:2'}
    for bar in top:
        tune(R, bar, top[bar], 12, double=-24, dhand=L, dtext=low[bar])
    put('bass', L, 70, '1:E1:.4 3:E2:.5')
    put('bass', L, 71, '1:E2:1.2')
    put('bass', L, 72, '1:C#2:.4 3:C#2:.4')
    put('chords', L, 72, '3:G#2:.4')
    put('bass', L, 73, '1:A1:.4 3:A2:2')
    put('bass', L, 74, '1:G#1:.4 3:F#2:.5')
    put('bass', L, 75, '1:A1:1.2')
    put('chords', L, 75, '1.5:E2:.7')
    # the hymn between the two lines
    put('chords', R, 70, '1:B4+E5:1.4 2.5:G#4+B4:.5 3:G#4+B4:1 4:B4+E5:1')
    put('chords', R, 71, '1:C#5+E5:.5 2:A4+C#5:2.4')
    put('chords', R, 72, '1:G#4+C#5:1.4 2.5:G#4+B4:.5 3:G#4+C#5:.5 3.5:C#5+E5:1.5')
    put('chords', R, 73, '1:C#5+E5:.5 1.5:E5+A5:.25 2:C#5+E5:1 3:C5+E5:1.4')
    put('chords', R, 74, '1:B4+E5:.5 1.5:E5+G#5:.9 2.5:G#4+B4:.5 3:A4+C#5:1 4:C#5+E5:1')
    put('chords', R, 75, '1:C#5+E5:.5 1.5:B4+E5:.5 2:G#4+B4:1.2')
    put('line', L, 71, '2.5:B3:.5 3:C#4:.5 3.5:E4:.5 4:F#4:1', voice='inner')
    put('line', L, 73, '3.5:E3:.5 4:C4:.5 4.5:B3:.5', voice='inner')
    # link: the light runs up to where the bells will be
    run('figure', R, 75, 3.25, .25, 'B5 C#6 E6 G#6 B6 C#7 E7', voice='sparkle')


# ================================================================ 13. epilogue, bars 76-81: the string wound back into the hand
def epilogue():
    # the verse's eight bass notes walked back up; over them the chorus tune in long notes; the falls from G# grow shorter
    # by one light each time: 8 7 6 5 4 3 2 1
    for bar, a, b in ((76, 'F#2', 'G2'), (77, 'G#2', 'A2'), (78, 'A#2', 'B2'), (79, 'C3', 'C#3')):
        put('bass', L, bar, f'1:{a}:.5 3:{b}:.5')
    tune(L, 76, '1.5:G#3:1.5 3.5:B3:1.5')
    tune(L, 77, '1.5:C#4:1.5 3.5:E4:1.5')
    tune(L, 78, '1.5:F#4:1.5 3.5:E4:1.5')
    tune(L, 79, '1.5:D#4:1.5 3.5:F4:5.5')
    s = lambda bar, beat, text: run('figure', R, bar, beat, .25, text, voice='sparkle')
    s(76, 1, 'G#7 E7 C#7 A6 G#6 E6 C#6 A5')
    s(76, 3, 'G#7 F7 C#7 B6 G#6 F6 C#6')
    s(77, 1, 'G#7 E7 C#7 G#6 E6 C#6')
    s(77, 3, 'G#7 E7 C#7 B6 A6')
    s(78, 1, 'G#7 E7 C#7 A#6')
    s(78, 3, 'G#7 E7 B6')
    s(79, 1, 'G#7 D#7')
    s(79, 3, 'G#7')
    put('line', R, 80, '3:G#7:2', voice='last')
    put('bass', L, 81, '1:C#1:4', voice='deep')


# ================================================================ the performance
def place(text):
    """'6', '6.2', '6.2.5' (bar, beat) -> beats from 0."""
    bar, _, beat = text.partition('.')
    return at(int(bar), float(beat) if beat else 1)


def points(text):
    """'bar.beat:value ...' -> [(beats from 0, value)]."""
    return [(place(token.split(':')[0]), float(token.split(':')[1])) for token in text.split()]


def curve(pts):
    def f(t):
        if t <= pts[0][0]:
            return pts[0][1]
        for (a, x), (b, y) in zip(pts, pts[1:]):
            if t <= b:
                return x + (y - x) * (t - a) / (b - a) if b > a else y
        return pts[-1][1]
    return f


# The gauge.  Velocity of each voice through the piece: one arc, a first crest at bars 31-33, the pause, the peak at 64-67.
DYN = {k: curve(points(v)) for k, v in {
    'tune': '6:69 8:71 10:70 12.2:74 13.4:69 14:72 17:75 20:80 21.3:75 22:75 23:78 24:81 25:82 27:91 29:92 30.4.9:93 31:100 33:104 34:97 '
            '40:70 42:72 44:75 45:71 46:68 47:82 47.4:85 48:81 49:91 49.3.75:100 50:116 53:113 56:116 57:113 58:111 60:112 62:112 63.4:115 64:124 66:125 67:127 '
            '70:71 72:74 73.2:77 74:75 75:70 75.3:67 76:61 78:58 79.3:53 80:48',
    'double': '14:53 17:57 20:62 21.3:57 48:69 49:79 49.4:86 50:95 57:93 58:92 62:93 63.4:95 64:111 67:118 70:52 73:55 75:49',
    'climb': '25:92 26:96 26.4:100',
    'bell': '36:74 38.3:66',
    'line': '30:58',
    'drop': '1:50 2:44 7:40 11:42 21:44',
    'tap': '22:38 23:42 24:46 25:49 26:54 26.4:59 27:58 68:58 68.4:50 69:50',
    'cello': '41:49 43:51 45:49',
    'inner': '71:47 73:45',
    'chords': '18:42 20:46 21:42 22:40 24:46 27:50 29:52 31:54 33:58 34:51 40:38 45:40 46:44 47:53 48:51 49:57 50:62 53:60 56:66 57:64 58:62 61:64 62:63 63.4:66 64:73 67:88 68:41 69:38 70:42 73:45 75:39',
    'figure': '2:46 5:44 6:37 9:37 10:37 13:38 34.3:48 35.3:43 36:35 38:31',
    'arpeggio': '14:39 17:41 20:46 21:43 27:43 29:44 31:48 33:52 34:46',
    'answer': '15:39 19:43 28:49',
    'swell': '25:50 26:55 26.4:61',
    'bass': '2:47 5:45 6:45 13:45 14:50 17:52 20:56 22:52 24:57 26:63 27:63 31:66 33:70 34:61 35:50 36:43 38:40 40:42 45:45 '
            '50:84 53:83 56:84 58:85 61:86 62:84 63.4:86 64:98 67:104 68:46 70:48 73:48 75:45 76:41 79:38',
    'roll': '46:32 47:40 48:42 49:47 49.4.75:55',
    'fall': '49.4:78 49.4.75:72',
    'glitter': '50:59 53:58 54:60 55:62 56:63',
    'wave': '51:57 56:60 58:55 61:57 64:61 66:64',
    'horn': '60:77 61.4:79',
    'tutti': '60:54 62:52 63.4:58',
    'rise': '57.2:60 57.4.5:90',
    'cascade': '67.1.75:110 67.4.65:94',
    'sparkle': '75.3:38 76:41 78:37 79.3:36',
    'last': '80:45',
    'deep': '81:48',
}.items()}
# The samples change tone between velocity 64 and 65 and again between 96 and 97, in a step and not a slope.  Inside a phrase
# a voice stays on one side of it: voice, from, to, lowest, highest.  The bright layer opens for the first time at the first
# crest (bar 31), closes with it, comes back with the tune at bar 50, and from bar 64 has both octaves of the tune and the bass.
LAYERS = [(v, place(a), place(b), lo, hi) for v, a, b, lo, hi in (
    ('double', '14', '22', 1, 64), ('climb', '25', '27', 65, 96), ('swell', '25', '27', 1, 64),
    ('tune', '27', '31', 65, 96), ('tune', '31', '34', 97, 127), ('chords', '27', '34', 1, 64),
    ('double', '50', '64', 65, 96), ('chords', '50', '64', 1, 64), ('tutti', '62', '64', 1, 64),
    ('double', '64', '68', 97, 127), ('chords', '64', '68', 66, 96), ('bass', '64', '68', 97, 127),
    ('tune', '76', '81', 1, 64))]
# where a figure has written accents they are let through to the middle layer (at least this loud) and the rest is kept under it
ACCENTS = {'glitter': 66, 'wave': 74}
# how far an accompanying voice follows the breath of the tune's phrase, in velocity steps from its ends to its crest (not the
# bass, whose downbeats begin the phrases, and not the crickets where they lead)
BREATH = [(v, place(a), place(b), x) for v, a, b, x in (('figure', '6', '14', 5), ('arpeggio', '14', '35', 6), ('wave', '51', '67', 4))]

TEMPO = curve(points(
    '1:62 2:66 4:68 5.3:66 6:67 9:69 13:67 13.3:63 14:70 17:71 20:72 21.3:69 22:70 24:73 25:76 26:78 26.3:78 26.3.75:72 27:72 30:73 33:74 34:72 35:70 '
    '35.3:66 36:67 37.3:64 38:60 38.3:54 38.4.9:56 39:100 39.4.9:100 40:64 41:66 44:67 45.3:66 46:67 47:69 48:71 49:73 49.3.5:72 50:71 53:72 55:73 56:73 57:72 57.4:68 '
    '58:71 61:71 62:72 63.3:70 64:67 65:66 66:63 66.4:57 67:58 67.1.75:62 67.4.5:60 68:63 69:58 69.3:55 70:63 73:65 74.3:62 75:60 75.3:58 '
    '76:62 77:60 78:57 79:52 79.3:49 80:50 80.4.9:49 81:40'))

# phrases that lean forward and hold back: (from bar, to bar, how much)
PHRASES = [(2, 4, .025), (4, 6, .035), (6, 8, .045), (8, 10, .045), (10, 12, .045), (12, 14, .05), (14, 16, .045), (16, 18, .045),
           (18, 20, .04), (20, 22, .045), (27, 29, .035), (29, 31, .035), (31, 33, .02), (33, 35, .045), (36, 38, .03),
           (40, 42, .06), (42, 44, .06), (44, 46, .055), (50, 52, .025), (52, 54, .03), (54, 56, .015), (56, 58, .035),
           (58, 60, .03), (60, 62, .035), (62, 64, .015), (64, 65, .02), (70, 72, .06), (72, 74, .06), (74, 76, .055),
           (76, 77, .035), (77, 78, .035), (78, 79, .035)]
# where the tune's phrases begin (its dynamics are shaped phrase by phrase)
STARTS = [6, 8, 10, 12, 14, 16, 18, 20, 22, 23, 24, 27, 29, 31, 33, 40, 42, 44, 46, 47, 48, 48.5, 49, 49.25, 49.5, 50, 52, 54, 56, 58, 60, 62, 64, 65, 66, 67, 70, 72, 74, 76, 78]
# a note held back a little before it falls: the half beat named is played at this share of the tempo
HOLD = {'26.4.5': .55, '49.4.5': .8, '57.4.5': .85, '63.4.5': .86, '66.4.5': .8, '67.4.5': .8, '69.4': .85, '45.4.5': .92, '13.4.5': .92, '21.4.5': .95, '75.4.5': .9, '79.4.5': .9}


# chords that are rolled from the bottom, milliseconds from one note to the next: in the right hand the roll comes before the
# beat and the tune's note on top lands on it, in the left it starts on the beat
ROLL = {'R18.3.5': 18, 'R20.4': 20, 'R33.1': 22, 'L40.1': 30, 'L68.1.5': 38, 'L69.1.5': 46, 'R70.4': 24, 'R72.3.5': 26, 'R73.2': 22, 'R74.1.5': 22,
        'R74.4': 26, 'R75.2': 28}


def tempo_points():
    grid, out = .5, []
    spans = [(at(a), at(b), k) for a, b, k in PHRASES]
    holds = {round(place(k), 3): v for k, v in HOLD.items()}
    for i in range(int(src.BARS * 4 / grid)):
        t = i * grid
        bpm = TEMPO(t + grid / 2)
        for a, b, k in spans:
            if a <= t < b:
                u = (t + grid / 2 - a) / (b - a)
                bpm *= 1 + k * (math.sin(math.pi * min(1, u * 1.15)) - .55) - (k * 1.6 * max(0, (u - .82) / .18))
        bpm *= holds.get(round(t, 3), 1)
        if not out or abs(out[-1][1] - bpm) > .05:
            out.append([t, round(bpm, 2)])
    return out


class Clock:
    def __init__(self, pts):
        self.pts, self.sec = pts, [0.0]
        for (a, x), (b, _) in zip(pts, pts[1:]):
            self.sec.append(self.sec[-1] + (b - a) * 60 / x)

    def seconds(self, beat):
        k = max(i for i, (b, _) in enumerate(self.pts) if b <= beat + 1e-9)
        return self.sec[k] + (beat - self.pts[k][0]) * 60 / self.pts[k][1]

    def beat(self, seconds):
        k = max(i for i, s in enumerate(self.sec) if s <= seconds + 1e-9)
        return self.pts[k][0] + (seconds - self.sec[k]) * self.pts[k][1] / 60


LIFT, CATCH = .015, .085  # the pedal goes up this many seconds after the new note, and is down again after this many
# changes inside one harmony: where the tune moves by step and the bass is held by a finger or struck again
EXTRA_PEDAL = [
    (6, 2.5), (6, 3.5), (6, 4), (7, 2), (8, 4.5), (10, 2.5), (12, 3.5), (12, 4), (14, 4), (15, 2), (19, 2), (20, 3), (20, 4), (21, 2),
    (28, 2), (30, 2), (34, 3), (40, 3), (40, 3.5), (40, 4), (41, 2), (41, 4.5), (42, 2), (43, 2), (43, 4.5), (44, 2), (44, 3.5), (44, 4),
    (45, 2), (45, 3.5), (46, 3), (47, 1), (47, 3), (48, 1), (48, 3), (49, 1), (49, 3), (51, 2), (53, 2), (59, 2), (60, 3), (61, 2), (65, 3), (66, 3), (70, 3), (71, 2), (72, 3), (75, 2)]
# the pedal is up between these
NO_PEDAL = [((26, 4.45), (27, 1)), ((38, 4.2), (40, 1))]


def pedal_events(clock):
    """[(lift, press)] in beats: the pedal goes up with the new bass and down again once the old harmony is gone."""
    changes = {at(b, x) for b, x, _ in src.changes()} | {at(b, x) for b, x in EXTRA_PEDAL} | {0.0}
    gaps = [(at(*a), at(*b)) for a, b in NO_PEDAL]
    out = []
    for t in sorted(changes):
        if not any(a <= t < b for a, b in gaps):
            s = clock.seconds(t)
            out.append((clock.beat(s + LIFT) if t else 0.0, clock.beat(s + CATCH)))
    out += [(a, None) for a, _ in gaps]
    return sorted(out, key=lambda e: e[0])


def reach_and_release(events, clock):
    """A key is let go when its hand must play out of reach of it, early enough for the hand to get there, and the pedal
    keeps the sound: the note's gate is shortened to that moment.  A hand moves as a block: when a stroke lies beyond the
    reach of the one before it, all the keys of that one are let go.  A key is never let go while the pedal is up.  Where the
    pedal is lifted before the note's written end the sound stops there; those are returned (compose prints them, so that a
    tune note is never cut unseen)."""
    lifts = [e[0] for e in events]
    rolls = {((R if k[0] == 'R' else L), round(place(k[1:]), 4)): v / 1000 for k, v in ROLL.items()}
    cut = []
    for hand in (R, L):
        mine = sorted((n for n in NOTES if n['hand'] == hand), key=lambda n: (n['on'], n['pitch']))
        strokes = {}
        for n in mine:
            strokes.setdefault(n['on'], []).append(n)
        times = sorted(strokes)
        for k, t in enumerate(times):
            low, high = strokes[t][0]['pitch'], strokes[t][-1]['pitch']
            for n in strokes[t]:
                end = n['on'] + n['dur']
                leave, far = None, 0
                for u in times[k + 1:]:
                    if u > end + .5:
                        break
                    ps = [m['pitch'] for m in strokes[u]]
                    if u == times[k + 1]:  # the next stroke: how far the whole hand has to go
                        far = max(0, max(ps) - (low + 12), (high - 12) - min(ps))
                        if far and max(m.get('reach', 12) for m in strokes[u] + [n]) > 12:
                            far = 0
                    if not far:
                        reach = max([n.get('reach', 12)] + [m.get('reach', 12) for m in strokes[u]])
                        far = max(0, max(abs(q - n['pitch']) for q in ps) - reach)
                    if far or n['pitch'] in ps:
                        leave = u
                        break
                if leave is None:
                    continue
                start, go = clock.seconds(n['on']), clock.seconds(leave)
                if hand == R:  # a rolled chord begins before its beat in the right hand, and in the left its upper notes come late
                    go -= rolls.get((R, round(leave, 4)), 0) * (len(strokes[leave]) - 1)
                else:
                    go -= rolls.get((L, round(t, 4)), 0) * strokes[t].index(n)
                if far:  # in the air: a moment to leave the key, and seven milliseconds for every half step beyond the octave
                    free = clock.beat(go - min(.05 + .007 * far, .6 * (go - start)))
                else:  # the same key again
                    free = leave - min(.12, (leave - n['on']) * .35)
                for up, down in events:
                    if down is not None and up - 1e-9 <= free < clock.beat(clock.seconds(down) + .015):
                        free = clock.beat(clock.seconds(down) + .015)
                if free >= min(end, leave) - 1e-6:
                    continue
                n['gate'] = max(.05, (free - n['on']) / n['dur'])
                after = [x for x in lifts if x > free - 1e-6]
                stop = after[0] if after else 1e9
                if stop < end - .15:
                    cut.append((n, stop))
    return cut


def perform():
    """Velocity, timing and gate.  One player: each hand has one slow wander that all its notes follow; the tune comes a
    little before what accompanies it; a chord is spread by a few milliseconds from the bottom."""
    rng = random.Random(SEED)
    beats = src.BARS * 4
    wander = {}
    for hand in (R, L):
        x, line = 0.0, []
        for _ in range(beats * 2 + 2):
            x = .72 * x + rng.gauss(0, 4.2)
            line.append(max(-14, min(14, x)))
        wander[hand] = line
    loud, x = [], 0.0
    for _ in range(beats * 2 + 2):
        x = .85 * x + rng.gauss(0, .9)
        loud.append(max(-3, min(3, x)))
    # Each phrase of the tune grows towards its long high note and falls away; long notes are given more, since they have to
    # last, passing ones less.  The other singing voices get half of that, phrase by phrase as their rests divide them.
    shape, under, arcs = {}, {}, []
    starts = [(x - 1) * 4 for x in STARTS]
    for voice in ('tune', 'cello', 'horn', 'climb', 'bell', 'inner', 'line'):
        sung = sorted((n for n in NOTES if n['voice'] == voice), key=lambda n: (n['on'], n['pitch']))
        phrases, last, mark = [], None, None
        for n in sung:
            here = max((x for x in starts if x <= n['on'] + 1e-6), default=0)
            if last is None or (here != mark if voice == 'tune' else n['on'] - last > .74):
                phrases.append([])
            phrases[-1].append(n)
            last, mark = n['on'] + n['dur'], here
        for ph in phrases:
            a, b = ph[0]['on'], ph[-1]['on']
            if voice == 'tune':
                arcs.append((a, b + ph[-1]['dur']))
            mean = sum(n['pitch'] for n in ph) / len(ph)
            size = (4.5 if DYN[voice](a) >= 90 else 6) if voice == 'tune' else 3
            for k, n in enumerate(ph):
                u = (n['on'] - a) / (b - a) if b > a else .5
                x = size * (math.sin(math.pi * u ** .8) - .35)
                x += size / 2 if n['dur'] >= 1 else (-size / 2 if n['dur'] <= .5 else 0)
                x += size / 20 * max(-9, min(9, n['pitch'] - mean))
                if size == 6 and k and k == len(ph) - 1 and 0 < ph[k - 1]['pitch'] - n['pitch'] <= 2:
                    x -= 2  # a leaning note resolved
                shape[id(n)] = x
                if voice == 'tune':
                    under[round(n['on'], 4)] = x
    # what accompanies the tune breathes with it: from -.6 at the ends of its phrase to +.4 at the crest
    def breath(t):
        a, b = max((x for x in arcs if x[0] <= t + 1e-6), default=(-99, -99))
        if t >= b + 4:
            return 0
        return (math.sin(math.pi * ((t - a) / (b - a)) ** .8) if t < b else 0) - .6

    groups = {}
    for n in NOTES:
        groups.setdefault((n['hand'], round(n['on'], 4)), []).append(n)
    for n in NOTES:
        t = n['on']
        half = min(int(t * 2), beats * 2)
        v = DYN[n['voice']](t) + n['dyn'] + loud[half]
        if id(n) in shape:
            v += shape[id(n)] + (0 if n['voice'] == 'tune' else rng.gauss(0, 1))
        elif n['voice'] == 'double':
            v += .8 * under.get(round(t, 4), 0) + rng.gauss(0, 1.2)
        elif n['voice'] in ('figure', 'answer', 'arpeggio', 'wave', 'swell', 'glitter', 'sparkle', 'tap'):
            v += 4 if t % 2 < .01 else 1 if t % 1 < .01 else (-1 if t % .5 < .01 else -2.5)
            v += rng.gauss(0, 1.5)
            if n['voice'] in ('arpeggio', 'wave', 'swell'):  # a wave grows a little as it rises
                v += max(-2.5, min(2.5, .13 * (n['pitch'] - 52)))
        elif n['voice'] in ('chords', 'tutti'):
            v += (2 if t % 4 < .01 else 0) + .4 * under.get(round(t, 4), 0) + rng.gauss(0, 1.2)
        else:
            v += rng.gauss(0, 1.2)
        for voice, a, b, x in BREATH:
            if voice == n['voice'] and a <= t < b:
                v += x * breath(t)
        for voice, a, b, lo, hi in LAYERS:
            if voice == n['voice'] and a <= t < b:
                v = max(lo, min(hi, v))
        if n['voice'] in ACCENTS:
            v = max(ACCENTS[n['voice']], v) if n['dyn'] >= 7 else min(64, v)
        n['vel'] = int(max(12, min(127, round(v))))
        n['ms'] = wander[n['hand']][half] + rng.gauss(0, 1.6 if n['voice'] in ('glitter', 'wave', 'cascade', 'rise', 'roll', 'tap') else 2.6)
        if n['voice'] in ('figure', 'answer', 'arpeggio'):  # a cell of half a bar leans forward in its middle and settles
            n['ms'] -= 8 * math.sin(math.pi * (t % 2) / 2)
    # notes struck together by one hand share its time: the tune first, then the others from the bottom up
    rolls = {((R if k[0] == 'R' else L), round(place(k[1:]), 4)): v for k, v in ROLL.items()}
    for where, g in groups.items():
        base = sum(n['ms'] for n in g) / len(g)
        if where in rolls and len(g) > 1:
            for k, n in enumerate(sorted(g, key=lambda m: m['pitch'])):
                late = k if where[0] == L else k - len(g) + 1
                n['ms'] = round(max(-99, min(99, base + late * rolls[where])), 1)
            continue
        lead = [n for n in g if n['voice'] == 'tune']
        others = sorted((n for n in g if n['voice'] != 'tune'), key=lambda m: m['pitch'])
        step = 3.0 if max(n['vel'] for n in g) > 90 else 6.0
        for n in lead:
            n['ms'] = round(base - 13, 1)
        for k, n in enumerate(others):
            early = 6 if n['voice'] in ('cello', 'bell', 'climb', 'line', 'inner', 'horn') else 0
            n['ms'] = round(base + (k * step if len(g) > 1 else 0) - early, 1)


# ================================================================ the project
def project():
    for section in (intro, verse1, verse2, prechorus, chorus1, interlude, verse3, build, chorus2a, chorus2b, hush, benediction, epilogue):
        section()
    tempo = tempo_points()
    clock = Clock(tempo)
    events = pedal_events(clock)
    cut = reach_and_release(events, clock)
    perform()

    song = Song(TITLE, bars=src.BARS, tempo=tempo, meter=(4, 4), tail_seconds=3, performance={'version': 2, 'off': ['tempo', 'piano']},
                config=CONFIG)
    for sid, bars in src.SECTIONS:
        song.section(sid, bars, src.SCORE_NOTES[sid])
    for bar, beat, symbol in src.changes():
        song.harmony(bar, beat, symbol)
    levels = json.loads((FOLDER / 'levels.json').read_text(encoding='utf-8')) if (FOLDER / 'levels.json').is_file() else {}
    roles = {'tune': 'melody', 'line': 'countermelody', 'chords': 'harmony', 'figure': 'texture', 'bass': 'bass'}
    cc = []
    for up, down in events:
        cc.append([round(up, 5), 64, 0])
        if down is not None:
            cc.append([round(down, 5), 64, 127])
    cc.append([src.BARS * 4, 64, 0])
    parts = {pid: song.part(pid, role, 'piano_salamander 0:0', mix={'level_dbfs': levels.get(pid, -24), 'pan': 0, 'highpass': 15, 'reverb_db': -16, 'space': 'hall'},
                            performance={'cc': [list(e) for e in cc]}) for pid, role in roles.items()}
    for n in sorted(NOTES, key=lambda n: (n['on'], n['part'], n['pitch'])):
        bar, beat = int(n['on'] // 4) + 1, n['on'] % 4 + 1
        parts[n['part']].note(bar, beat, n['pitch'], n['dur'], velocity=n['vel'], timing_ms=n['ms'],
                              gate=round(n['gate'], 3) if 'gate' in n else None, comment=n['hand'])
    return song, cut


def fields(song):
    """The plan, the words, the style and the mix."""
    p = song.project
    words = json.loads((FOLDER / 'association.json').read_text(encoding='utf-8'))
    p['association'] = {**words,
        'whole': '夏末濕黏（clammy）的夜，有人提著行李箱（suitcase）下了末班車，沿著雨後踩下去會陷的泥地（squishy）走回海邊山坡上的果園（orchard）。草裡先有一隻蟋蟀（cricket），'
                 '院子的水龍頭（faucet）一直滴在同一個音上。海面的魷魚（squid）船一盞一盞點亮集魚燈（bulb）。行李箱裡是小時候的溜溜球（yoyo）：每一次都掉得更遠，每一次都要回到手上。'
                 '抽水機的壓力表（gauge）往上爬，到了半場（halftime）忽然停電；然後指針再爬一次，整條海平線都亮了。天亮前船一艘艘熄燈，燈光薄而脆（brittle），線自己捲回手裡。',
        'gives': [
            {'level': 'melody', 'what': 'a note held in the hand (G sharp), a drop, a climb back; the drop widens from a fourth to an octave, and at the peak the tune climbs instead', 'where': 'every section'},
            {'level': 'harmony', 'what': 'the string: the bass goes down eight notes by half steps in the verse, climbs six in the pre-chorus and nine in the last chorus, nearly all of them half steps, and walks the eight back up at the end, into C sharp major; the G sharp stays and the chords change under it', 'where': 'bars 6-13, 22-26, 58-67, 76-79'},
            {'level': 'form', 'what': 'the current fails near half time: a real silence; the boats go out one by one: falls of 8 7 6 5 4 3 2 1 notes at the end', 'where': 'bars 38-39, 76-79'},
            {'level': 'rhythm', 'what': 'crickets: seven sixteenths and a breath; the tap: one repeated note that closes up before the first chorus and slows down 5 4 3 2 1 after the last', 'where': 'bars 2-13 and 34-38; 22-26 and 68-69'},
            {'level': 'sounds', 'what': 'the suitcase: the ostinato is the chorus tune folded into sixteenths; the lowest A of the piano is kept for the first stroke of the last chorus', 'where': 'bars 2-13; bar 50'}]}
    p['style'] = {'primary': 'pop/ballad', 'borrow': {'harmony': 'jpop/anime-opening', 'timbre': 'orchestral/romantic', 'mix': 'orchestral/romantic'}}
    p['plan'] = {
        'identity': 'one note, G sharp, under changing chords, and a tune that falls away from it a little farther each time; the bass goes down at the beginning and comes back up at the end',
        'high_point': {'section': 'chorus2b', 'means': 'the tune at the top in full chords for the first time, the bass climbing by half steps, then the hook itself rising through C, D and E; the widest range, the loudest strokes'},
        'sections': [
            {'section': 'intro', 'leads': 'figure', 'intensity': .08, 'feel': 'free'},
            {'section': 'verse1', 'leads': 'tune', 'answers': ['line'], 'register': {'bass': 'lower'}, 'differs': 'the tune comes in under the ostinato, in the left hand', 'intensity': .18},
            {'section': 'verse2', 'leads': 'tune', 'answers': ['figure'], 'register': {'tune': 'higher', 'figure': 'lower', 'bass': 'lower'}, 'dynamics': 'louder', 'differs': 'the tune in octaves in the right hand, the left in wide arpeggios, new chords; the crickets only answer', 'intensity': .32},
            {'section': 'prechorus', 'leads': 'tune', 'answers': ['line'], 'dynamics': 'builds', 'differs': 'the tune back in the left hand, a repeated high note closing up over it, the bass climbing', 'intensity': .42},
            {'section': 'chorus1', 'leads': 'tune', 'register': {'tune': 'higher'}, 'dynamics': 'louder', 'differs': 'the tune at the top with chord blocks, arpeggios over two octaves and more', 'intensity': .6},
            {'section': 'interlude', 'leads': 'tune', 'dynamics': 'softer', 'differs': 'the ostinato an octave down in the right hand, the left crossing over it from bass to bells; then silence', 'intensity': .2},
            {'section': 'verse3', 'leads': 'tune', 'answers': ['line'], 'differs': 'four voices close together; the chorus tune under the verse tune', 'intensity': .24},
            {'section': 'build', 'leads': 'tune', 'dynamics': 'builds', 'differs': 'a roll on B; over it the hook tried from E, F, F sharp and G, each time nearer to its true note and faster', 'intensity': .55},
            {'section': 'chorus2a', 'leads': 'tune', 'register': {'bass': 'lower', 'figure': 'higher'}, 'dynamics': 'louder', 'differs': 'three layers: octaves at the bottom of the keyboard, the tune in the middle, its own miniature at the top', 'intensity': .88},
            {'section': 'chorus2b', 'leads': 'tune', 'register': {'tune': 'higher', 'figure': 'lower'}, 'dynamics': 'louder', 'differs': 'the tune two octaves up in full chords, other harmony, the bass climbing', 'intensity': 1.0},
            {'section': 'hush', 'leads': 'line', 'dynamics': 'softer', 'differs': 'one repeated note slowing down over two chords', 'intensity': .2},
            {'section': 'benediction', 'leads': 'tune', 'differs': 'the verse tune in the major, sung two octaves apart round a hymn', 'intensity': .32},
            {'section': 'epilogue', 'leads': 'tune', 'answers': ['figure'], 'dynamics': 'softer', 'register': {'tune': 'lower', 'figure': 'higher'}, 'differs': 'the tune in long notes in the left hand, falling lights in the highest octave', 'intensity': .08}]}
    p['mix'].update({'dynamics': 'wide', 'c80_db': 2, 'target_lufs': -16})
    p['brief'] = 'Solo piano ballade for two hands, slow 4/4, C sharp minor opening to E major, ending in C sharp major; one arc from very soft to very loud to nothing.'
    if (FOLDER / 'decisions.md').is_file():
        song.decisions_from(str(FOLDER / 'decisions.md'))


def main():
    song, cut = project()
    fields(song)
    print(song.save(FOLDER / 'song.json'))
    for n, stop in sorted(cut, key=lambda c: c[0]['on']):
        bar, beat = int(n['on'] // 4) + 1, n['on'] % 4 + 1
        print(f"  released early: {n['part']}/{n['voice']} {n['hand']} {name(n['pitch'])} bar {bar} beat {beat:g} (written {n['dur']:g}) stops at bar {int(stop // 4) + 1} beat {stop % 4 + 1:g}")


if __name__ == '__main__':
    main()
