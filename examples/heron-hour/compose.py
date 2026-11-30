"""Heron Hour (lo-fi study loop): the composition script.  It writes song.json beside it: python compose.py

40 bars of 4/4 at 80 BPM are exactly two minutes, and bar 40 leads into bar 1.  Every note is written here.  Bars and
beats count from 1; a beat is a quarter note; a pitch is a MIDI number (C4 is 60)."""
import os
import sys

# Python looks first in a script's own folder, so a file there named as a library (json.py, pathlib.py) would run
# in its place: this folder leaves the import path before anything else is imported, by where it really is (run
# through a link, the script is found in the folder the link leads to).
HERE = {os.path.normcase(os.path.realpath(d)) for d in (os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.realpath(__file__)))}
sys.path[:] = [p for p in sys.path if os.path.normcase(os.path.realpath(p or os.curdir)) not in HERE]
import json  # noqa: E402
from pathlib import Path  # noqa: E402

# Edited for this repository: the skill's scripts are found from this file's place, or on PYTHONPATH, and MUSIC_SKILL_CONFIG names the configuration
# with the sound banks (the agent's own lines named folders of the machine it ran on).
SKILL = next((p for d in Path(__file__).resolve().parents for p in (d / 'skills' / 'music-production' / 'scripts', d / 'music-production' / 'scripts') if p.is_dir()), None)
if SKILL:
    sys.path.insert(0, str(SKILL))
CONFIG = os.environ.get('MUSIC_SKILL_CONFIG')
from musiclib import blocks, expression  # noqa: E402
from musiclib.builder import Song  # noqa: E402

FOLDER = Path(__file__).resolve().parent
TITLE = 'Heron Hour (lo-fi study loop)'
SEED = blocks.seed(TITLE)
song = Song(TITLE, bars=40, tempo=80.0, meter=(4, 4), tail_seconds=5, performance={'version': 2}, config=CONFIG)

song.section('pond', 8, intent='the tune on guitar over the plain groove; ends with a turn of the chord and a drum fill')
song.section('trivet', 8, intent='the tune with more notes and a three-legged vibraphone answer in its gaps; the drums drop out for its last bar')
song.section('scarecrow', 8, intent='another key centre and slower chords, a side-stick for the snare, the flute in place of the guitar')
song.section('strawberry', 8, intent='the tune at its fullest: guitar, flute and vibraphone, the highest note, the reharmonized end')
song.section('stopwatch', 8, intent='the motif alone over sinking chords and a ticking stick; then the groove returns under a held note and leads back')

# ---------------------------------------------------------------------------------------------------------------------
# Harmony, written once.  Every chord holds A flat (G sharp): the heron on one leg.
# ---------------------------------------------------------------------------------------------------------------------
THEME = ['Dbmaj9', 'Fm11', 'Gbmaj9', 'Emaj9', 'Ebm11', 'Ab13sus', 'Dbmaj9']
for start, last in ((1, [(1, 'Bbm9'), (3, 'Ab13sus')]), (9, [(1, 'F7#9')]), (25, [(1, 'Bbm9'), (3, 'D9#11')])):
    for k, symbol in enumerate(THEME):
        song.harmony(start + k, 1, 'Dbmaj13' if start == 25 and symbol == 'Dbmaj9' else symbol)     # the sixth is in the fuller voicing
        if start == 25 and symbol == 'Emaj9':
            song.harmony(start + k, 3, 'Amaj9')     # the third time the turn goes one step further round
    for beat, symbol in last:
        song.harmony(start + 7, beat, symbol)
for bar, symbol in ((17, 'Bbm9'), (19, 'Gbmaj9'), (21, 'Amaj9'), (23, 'Emaj9'), (24, 'Ab13sus'),
                    (33, 'Gbmaj9#11'), (34, 'Fm11'), (35, 'Ebm11'), (36, 'Dbmaj9'),
                    (37, 'Gbmaj9'), (38, 'Emaj9'), (39, 'Ebm11')):
    song.harmony(bar, 1, symbol)
song.harmony(40, 1, 'Ab13sus')
song.harmony(40, 3, 'D9#11')

# ---------------------------------------------------------------------------------------------------------------------
# Parts
# ---------------------------------------------------------------------------------------------------------------------
keys = song.part('keys', 'harmony', engine='surge', surge={'preset': 'bluelight/keys/treated_rhodes', 'fallback': 'fm_epiano'}, keys=(40, 84),
                 performance={'swing': {'ratio': .55, 'unit': .25}, 'offset_ms': 6},
                 mix={'level_dbfs': -24, 'pan': -.08, 'highpass': 70, 'reverb_db': -17.5, 'eq': [[300, -1.5]],
                      # up under the flute (bars 17-24), down with its fifth voice (25-32), up where it has bars 37-39 to itself
                      'automation': [[0, 0], [63, 0], [64, 2], [95, 2], [96, -1], [127, -1], [128, 0], [143, 0], [145, 1], [156, 1], [160, 0]],
                      # the funnel: a fixed low-pass that narrows over bars 33-36 and is open again by bar 40
                      'filter_sweep': {'type': 'lowpass', 'points': [[0, 5000], [128, 5000], [140, 380], [145, 380], [157, 5000], [160, 5000]], 'resonance': .1},
                      'wow_flutter': {'wow_cents': 7, 'wow_hz': .55, 'flutter_cents': 2, 'flutter_hz': 7},
                      'surge_fx': [{'type': 'airwindows', 'algorithm': 'ToTape6', 'params': {'input_gain': 11, 'flutter': 20, 'head_bump': 25}},
                                   {'type': 'chorus', 'params': {'modulation_rate': .5, 'output_mix': 28, 'eq_high_cut': 6000, 'delay_feedback': 10}}],
                      'duck': {'by': 'kick', 'keys': [36], 'depth_db': 3, 'attack_ms': 8, 'hold_ms': 40, 'release_ms': 190}})
# the same notes on the TX81Z's FM piano, thin and under the Rhodes: the strike of the tines over the body of the tone
tines = song.part('tines', 'harmony', 'vcsl_keys 0:4', keys=(40, 84),
                  performance={'swing': {'ratio': .55, 'unit': .25}, 'offset_ms': 6, 'defaults': False},
                  mix={'level_dbfs': -33, 'pan': .12, 'highpass': 420, 'lowpass': 4000, 'reverb_db': -17.5,
                       'wow_flutter': {'wow_cents': 7, 'wow_hz': .55, 'flutter_cents': 2, 'flutter_hz': 7},
                       'filter_sweep': {'type': 'lowpass', 'points': [[0, 5000], [128, 5000], [140, 380], [145, 380], [157, 5000], [160, 5000]], 'resonance': .1},
                       'duck': {'by': 'kick', 'keys': [36], 'depth_db': 3, 'attack_ms': 8, 'hold_ms': 40, 'release_ms': 190},
                       'automation': [[0, 0], [63, 0], [64, 2], [95, 2], [96, -1], [127, -1], [128, 0], [143, 0], [145, 1], [156, 1], [160, 0]]})
bass = song.part('bass', 'bass', 'bass_sneaky 0:32', keys=(27, 55),
                 performance={'swing': {'ratio': .55, 'unit': .25}, 'round_robin': True},
                 mix={'level_dbfs': -17, 'highpass': 26, 'lowpass': 2200, 'reverb_db': None, 'saturate': .35, 'eq': [[140, 2.5]],
                      'compressor': {'threshold_db': -17, 'ratio': 2.5, 'attack_ms': 25, 'release_ms': 140}})
guitar = song.part('guitar', 'melody', 'guitar_shiny 0:26', keys=(52, 81),
                   performance={'swing': {'ratio': .56, 'unit': .25}, 'offset_ms': 10, 'round_robin': True},
                   mix={'level_dbfs': -18.2, 'pan': .05, 'highpass': 110, 'lowpass': 4500, 'reverb_db': -17,
                        'compressor': {'threshold_db': -17.2, 'ratio': 3, 'attack_ms': 3, 'release_ms': 140, 'knee_db': 8},
                        'wow_flutter': {'wow_cents': 4, 'wow_hz': .7, 'flutter_cents': 1.5, 'flutter_hz': 8},
                        'delay': {'beats': .75, 'feedback': .22, 'send_db': -19, 'ping_pong': True, 'highpass': 350, 'lowpass': 2600}})
flute = song.part('flute', 'countermelody', 'iowa_winds 0:73', keys=(55, 88),
                  performance={'swing': {'ratio': .55, 'unit': .25}, 'offset_ms': -35,
                               'legato': {'mode': 'crossfade', 'crossfade_ms': 110, 'max_interval': 9}},
                  mix={'level_dbfs': -25, 'pan': .18, 'highpass': 180, 'lowpass': 6500, 'reverb_db': -15, 'bus': 'lead', 'space': 'plate',
                       'automation': [[0, 0], [128, 0], [143, -1.5], [160, -1.5]],      # behind the piano while it holds the heron's note
                       'wow_flutter': {'wow_cents': 4, 'wow_hz': .6, 'flutter_cents': 1, 'flutter_hz': 7}})
vibes = song.part('vibes', 'countermelody', 'vcsl 0:11', keys=(60, 89),
                  performance={'swing': {'ratio': .55, 'unit': .25}, 'offset_ms': 4},
                  mix={'level_dbfs': -27.5, 'pan': -.3, 'highpass': 220, 'lowpass': 6500, 'reverb_db': -14, 'width': .7,
                       'delay': {'beats': 1.5, 'feedback': .2, 'send_db': -18, 'ping_pong': True, 'highpass': 500, 'lowpass': 3000}})
kick = song.part('kick', 'drums', 'rusty 0:0', performance={'swing': {'ratio': .56, 'unit': .25}},
                 mix={'level_dbfs': -18.5, 'lowpass': 3000, 'saturate': .25, 'reverb_db': None, 'eq': [[1500, 3]]})
snare = song.part('snare', 'drums', 'rusty 0:0', performance={'swing': {'ratio': .56, 'unit': .25}, 'offset_ms': 14},
                  mix={'level_dbfs': -25, 'pan': .04, 'highpass': 130, 'lowpass': 6000, 'reverb_db': -13, 'eq': [[330, -5], [2400, 4], [4200, 3]],
                       'effects': [{'type': 'bitcrush', 'bits': 12, 'downsample': 2, 'mix': .6}]})
hats = song.part('hats', 'drums', 'rusty 0:0', performance={'swing': {'ratio': .6, 'unit': .25}, 'offset_ms': -2},
                 mix={'level_dbfs': -33, 'pan': .16, 'highpass': 700, 'lowpass': 7500, 'reverb_db': -22,
                      'effects': [{'type': 'bitcrush', 'bits': 12, 'downsample': 2, 'mix': .7}]})
shaker = song.part('shaker', 'drums', 'vcsl_world 128:25', performance={'swing': {'ratio': .6, 'unit': .25}},
                   mix={'level_dbfs': -35, 'pan': -.25, 'highpass': 500, 'lowpass': 7500, 'reverb_db': -20})
vinyl = song.part('vinyl', 'texture', engine='noise', mix={'level_dbfs': -18.5, 'level_mode': 'peak', 'lowpass': 6500, 'highpass': 200, 'reverb_db': None})

# ---------------------------------------------------------------------------------------------------------------------
# Electric piano: four voices, rootless (the bass has the root), A flat 3 the common tone nearly throughout
# ---------------------------------------------------------------------------------------------------------------------
V = {'Dbmaj9': [53, 56, 60, 63], 'Fm11': [51, 56, 58, 63], 'Gbmaj9': [53, 56, 58, 61], 'Emaj9': [54, 56, 59, 63],
     'Ebm11': [54, 56, 58, 61], 'Ab13sus': [54, 58, 61, 65], 'Bbm9': [53, 56, 61, 65], 'F7#9': [51, 57, 63, 68],
     'Amaj9': [56, 59, 61, 64], 'D9#11': [54, 56, 60, 64], 'Gbmaj9#11': [53, 56, 58, 60]}
# the fuller voicings of the fourth section, a fifth voice added below or inside
W = {'Dbmaj13': [53, 56, 58, 60, 63], 'Fm11': [51, 56, 58, 60, 63], 'Gbmaj9': [53, 56, 58, 61, 65], 'Emaj9': [54, 56, 59, 63, 66],
     'Ebm11': [51, 54, 56, 58, 61], 'Ab13sus': [51, 54, 58, 61, 65], 'Bbm9': [53, 56, 61, 65], 'Amaj9': [52, 56, 59, 61, 64],
     'D9#11': [50, 54, 56, 60, 64]}
PICK = {'all': lambda v: v, 'hi3': lambda v: v[-3:], 'hi2': lambda v: v[-2:], 'lo2': lambda v: v[:2], 'top': lambda v: v[-1:], 'mid': lambda v: v[1:-1]}


def comp(bar, hits, table=V):
    """One bar of the electric piano: (beat, beats, which voices, velocity[, 'next']).  'next' takes the chord of the
    bar after (a push, struck early and held over the bar line); otherwise the chord at that beat."""
    for hit in hits:
        beat, beats, which, vel = hit[:4]
        symbol = song.chord_at(bar % 40 + 1, 1) if len(hit) > 4 else song.chord_at(bar, beat)
        for k, p in enumerate(PICK[which](table[symbol])):
            keys.note(bar, beat, p, beats, velocity=vel - (3 if k == 0 and which == 'all' else 0))


def roll(bar, start, symbol, step, vel, table=V, end=5.0):
    """The chord broken upwards from `start`, each tone held to `end`."""
    for k, p in enumerate(table[symbol]):
        b = start + k * step
        keys.note(bar, b, p, end - b, velocity=vel + 2 * k)


A = [(1, 1.5, 'all', 62), (2.75, .5, 'hi2', 44), (3.5, 1.2, 'all', 53)]
A2 = [(1, 1.25, 'all', 61), (2.5, .75, 'hi3', 47), (3.75, 1.0, 'all', 52)]
B = [(1, 2.2, 'all', 60), (3.5, .75, 'hi3', 50), (4.5, .4, 'mid', 42)]
PUSH = [(1, 1.5, 'all', 60), (2.75, .9, 'hi2', 46), (4.5, 1.9, 'all', 55, 'next')]
AFTER = [(3.0, .75, 'hi3', 47), (4.0, .9, 'all', 52)]
AFTER2 = [(2.75, .5, 'hi2', 45), (3.5, 1.2, 'all', 53)]
HOLD = [(1, 3.75, 'all', 56)]

# section 1, pond
comp(1, A); comp(2, A2); comp(3, PUSH); comp(4, AFTER); comp(5, B); comp(6, A); comp(7, A2)
comp(8, [(1, 1.75, 'all', 58), (3, 1.0, 'all', 56), (4.25, .5, 'hi2', 46)])
for beat, p, v in ((2.5, 70, 46), (2.75, 68, 44), (4.5, 70, 48), (4.75, 68, 45)):      # the piano's own fill, in the tune's register while the tune rests
    keys.note(8, beat, p, .25, velocity=v)
# section 2, trivet
comp(9, A2); comp(10, PUSH); comp(11, AFTER2); comp(12, B); comp(13, A); comp(14, PUSH); comp(15, AFTER)
roll(16, 1, 'F7#9', .25, 48)                                                           # the drums are out: one broken chord, F7 with the heron as its sharp ninth
# section 3, scarecrow: held and broken chords, two bars to a chord
roll(17, 1, 'Bbm9', .5, 46); comp(18, [(1.5, 1.25, 'hi3', 44), (3.5, 1.25, 'all', 48)])
roll(19, 1, 'Gbmaj9', .5, 46); comp(20, [(1.5, 1.25, 'hi3', 44), (3.0, 1.4, 'all', 47)])
roll(21, 1, 'Amaj9', .5, 47); comp(22, [(1.5, 1.25, 'hi3', 45), (3.5, 1.25, 'all', 49)])
roll(23, 1, 'Emaj9', .25, 48, end=4.5); comp(23, [(4.5, 1.9, 'all', 52, 'next')]); comp(24, [(3, .75, 'hi3', 48), (4, .8, 'all', 54)])
# section 4, strawberry
comp(25, A, W); comp(26, PUSH, W); comp(27, AFTER2, W)
comp(28, [(1, 1.75, 'all', 60), (3, 1.25, 'all', 57), (4.5, .5, 'hi2', 46)], W)
comp(29, A, W); comp(30, B, W); comp(31, A2, W)
comp(32, [(1, 1.75, 'all', 60), (3, 1.1, 'all', 58), (4.25, .5, 'hi3', 48)], W)
for beat, p, v in ((2.5, 70, 47), (2.75, 72, 45), (4.5, 68, 46), (4.75, 66, 43)):
    keys.note(32, beat, p, .25, velocity=v)
# section 5, stopwatch
comp(33, HOLD); roll(34, 1, 'Fm11', .5, 46); comp(35, HOLD); roll(36, 1, 'Dbmaj9', .5, 47)
comp(37, A); comp(38, PUSH); comp(39, AFTER2)
comp(40, [(1, 1.75, 'all', 60), (3, 1.25, 'all', 57), (4.5, .45, 'hi3', 48)])

# ---------------------------------------------------------------------------------------------------------------------
# Bass
# ---------------------------------------------------------------------------------------------------------------------
BASS = {
    1: [(1, 37, 1.6, 78), (3.5, 44, .75, 64), (4.5, 39, .5, 62)], 2: [(1, 41, 1.6, 76), (2.75, 41, .25, 48), (3.5, 36, .75, 64), (4.5, 41, .5, 60)],
    3: [(1, 42, 1.6, 78), (3.5, 37, .75, 64), (4.5, 42, .5, 62)], 4: [(1, 40, 1.6, 76), (2.75, 40, .25, 48), (3.5, 35, .75, 64), (4.5, 37, .5, 60)],
    5: [(1, 39, 1.6, 78), (3.5, 46, .75, 64), (4.5, 34, .5, 62)], 6: [(1, 32, 1.75, 80), (3.0, 39, .5, 62), (3.5, 44, .5, 66), (4.0, 42, .5, 62), (4.5, 39, .5, 60)],
    7: [(1, 37, 1.9, 78), (3.5, 44, .75, 64), (4.5, 36, .5, 60)], 8: [(1, 34, 1.5, 76), (2.75, 34, .25, 48), (3.0, 32, 1.25, 74), (4.5, 39, .5, 62)],
    # trivet: the kick's extra stroke is doubled, the fifths above the roots
    9: [(1, 37, 1.25, 78), (2.75, 37, .25, 50), (3.5, 44, .5, 66), (4.0, 46, .25, 56), (4.5, 39, .5, 62)], 10: [(1, 41, 1.5, 76), (3.0, 48, .5, 62), (3.5, 44, .75, 62), (4.5, 41, .5, 60)],
    11: [(1, 42, 1.25, 78), (2.75, 42, .25, 50), (3.5, 49, .5, 66), (4.0, 46, .25, 56), (4.5, 42, .5, 62)], 12: [(1, 40, 1.5, 76), (3.0, 47, .5, 62), (3.5, 44, .75, 62), (4.5, 37, .5, 60)],
    13: [(1, 39, 1.25, 78), (2.75, 39, .25, 50), (3.5, 46, .75, 64), (4.5, 34, .5, 62)], 14: [(1, 32, 1.5, 80), (2.75, 32, .25, 50), (3.5, 39, .5, 64), (4.0, 42, .5, 62), (4.5, 39, .5, 60)],
    15: [(1, 37, 1.9, 78), (3.5, 44, .75, 64), (4.5, 39, .5, 60)], 16: [(1, 41, 2.75, 74), (4.0, 36, .5, 60), (4.5, 33, .5, 58)],
    # scarecrow: long notes, two bars to a chord, the fifth late in the second
    17: [(1, 34, 3.0, 72), (4.5, 34, .5, 54)], 18: [(1, 34, 2.0, 68), (3.5, 41, 1.0, 62), (4.5, 44, .5, 56)],
    19: [(1, 42, 3.0, 72), (4.5, 42, .5, 54)], 20: [(1, 42, 2.0, 68), (3.5, 37, 1.0, 62), (4.5, 35, .5, 56)],
    21: [(1, 33, 3.0, 74), (4.5, 33, .5, 54)], 22: [(1, 33, 2.0, 70), (3.5, 40, 1.0, 64), (4.5, 44, .5, 56)],
    23: [(1, 40, 2.5, 72), (3.5, 35, .75, 60), (4.5, 30, .5, 58)], 24: [(1, 32, 1.75, 76), (3.0, 39, .5, 62), (3.5, 42, .5, 62), (4.0, 44, .5, 64), (4.5, 39, .5, 62)],
    # strawberry
    25: [(1, 37, 1.25, 80), (2.75, 37, .25, 52), (3.5, 44, .5, 68), (4.0, 46, .25, 58), (4.5, 39, .5, 64)], 26: [(1, 41, 1.5, 78), (2.75, 48, .25, 54), (3.5, 44, .75, 64), (4.5, 41, .5, 62)],
    27: [(1, 42, 1.25, 80), (2.75, 42, .25, 52), (3.5, 49, .5, 68), (4.0, 46, .25, 58), (4.5, 42, .5, 64)], 28: [(1, 40, 1.5, 78), (2.75, 40, .25, 50), (3.0, 33, 1.25, 76), (4.5, 37, .5, 62)],
    29: [(1, 39, 1.25, 80), (2.75, 39, .25, 52), (3.5, 46, .75, 66), (4.5, 34, .5, 64)], 30: [(1, 32, 1.5, 82), (2.75, 32, .25, 52), (3.5, 39, .5, 66), (4.0, 42, .5, 64), (4.5, 39, .5, 62)],
    31: [(1, 37, 1.75, 80), (3.0, 44, .5, 62), (3.5, 41, .75, 64), (4.5, 36, .5, 62)], 32: [(1, 34, 1.5, 78), (2.75, 34, .25, 50), (3.0, 38, 1.25, 76), (4.5, 42, .25, 58), (4.75, 44, .25, 56)],
    # stopwatch: out for two bars, then single roots, then the groove
    35: [(1, 39, 2.5, 66), (4.5, 39, .5, 54)], 36: [(1, 37, 2.5, 68), (3.5, 44, 1.0, 58), (4.5, 41, .5, 56)],
    37: [(1, 42, 1.6, 76), (3.5, 37, .75, 64), (4.5, 42, .5, 60)], 38: [(1, 40, 1.6, 76), (2.75, 40, .25, 48), (3.5, 47, .75, 62), (4.5, 37, .5, 60)],
    39: [(1, 39, 1.6, 77), (2.75, 39, .25, 48), (3.5, 46, .75, 64), (4.5, 34, .5, 62)], 40: [(1, 32, 1.75, 78), (3.0, 38, 1.0, 75), (4.0, 38, .25, 52), (4.5, 42, .25, 60), (4.75, 39, .25, 58)],
}
for bar, notes in BASS.items():
    for beat, p, beats, v in notes:
        bass.note(bar, beat, p, beats, velocity=v)

# ---------------------------------------------------------------------------------------------------------------------
# The tune.  Its cell is a tadpole: a round head (a long syncopated note) and a flicking tail (two sixteenths and the
# note they land on): C  Ab Bb F.  Each return it has grown: notes (legs) are added after the tail.
# ---------------------------------------------------------------------------------------------------------------------


def line(part, phrase, notes):
    for bar, beat, p, beats, v in notes:
        part.note(bar, beat, p, beats, velocity=v, phrase=phrase)


def at(notes, bar):
    return [(bar + b - 1, *rest) for b, *rest in notes]


HEAD = [(1, 1.5, 72, 1.0, 78), (1, 2.5, 68, .25, 60), (1, 2.75, 70, .25, 63), (1, 3.0, 65, 1.25, 70)]
HEAD2 = [(1, 1.5, 73, 1.0, 80), (1, 2.5, 70, .25, 61), (1, 2.75, 72, .25, 64), (1, 3.0, 68, 1.25, 71)]

# 1, pond
line(guitar, 'a1', at(HEAD, 1) + [(1, 4.75, 68, .25, 58), (2, 1.0, 72, .75, 74), (2, 1.75, 70, .25, 60), (2, 2.0, 68, 1.5, 68)])
line(guitar, 'a2', at(HEAD2, 3) + [(3, 4.75, 68, .25, 58), (4, 1.0, 71, .75, 75), (4, 1.75, 70, .25, 60), (4, 2.0, 68, 1.5, 67)])
line(guitar, 'a3', [(5, 1.5, 70, .5, 70), (5, 2.0, 66, .5, 62), (5, 2.5, 68, 1.0, 66), (5, 4.0, 72, .5, 72), (5, 4.5, 68, .25, 60), (5, 4.75, 70, .25, 64),
                    (6, 1.0, 75, 1.0, 82), (6, 2.0, 73, .5, 72), (6, 2.5, 70, 1.25, 68)])
line(guitar, 'a4', [(7, 1.0, 72, .75, 74), (7, 1.75, 68, .25, 60), (7, 2.0, 70, .5, 64), (7, 2.5, 65, 1.75, 66)])

# 2, trivet: the tune with legs, the vibraphone answering in three dotted eighths, short of the beat
line(guitar, 'b1', at(HEAD, 9)[:-1] + [(9, 3.0, 65, .75, 71), (9, 3.75, 63, .25, 58), (9, 4.0, 65, .5, 63), (9, 4.75, 68, .25, 60),
                                       (10, 1.0, 72, .75, 75), (10, 1.75, 70, .25, 60), (10, 2.0, 68, .9, 67)])
line(vibes, 'b1v', [(10, 3.0, 75, .75, 62), (10, 3.75, 72, .75, 56), (10, 4.5, 70, .75, 54)])
line(guitar, 'b2', at(HEAD2, 11)[:-1] + [(11, 3.0, 68, .75, 72), (11, 3.75, 65, .25, 58), (11, 4.0, 68, .5, 64), (11, 4.75, 70, .25, 60),
                                         (12, 1.0, 71, .75, 76), (12, 1.75, 70, .25, 60), (12, 2.0, 68, .9, 67)])
line(vibes, 'b2v', [(12, 3.0, 75, .75, 62), (12, 3.75, 71, .75, 56), (12, 4.5, 66, .75, 54)])
line(guitar, 'b3', [(13, 1.5, 70, .5, 71), (13, 2.0, 66, .5, 62), (13, 2.5, 68, .5, 66), (13, 3.0, 72, .5, 72), (13, 3.5, 68, .5, 63), (13, 4.0, 70, .5, 67), (13, 4.5, 73, .5, 74),
                    (14, 1.0, 75, 1.0, 82), (14, 2.0, 73, .5, 72), (14, 2.5, 70, .75, 67)])
line(vibes, 'b3v', [(14, 3.0, 73, .75, 60), (14, 3.75, 70, .75, 56), (14, 4.5, 68, .5, 52)])
line(guitar, 'b4', [(15, 1.0, 72, .75, 74), (15, 1.75, 68, .25, 60), (15, 2.0, 70, .5, 64), (15, 2.5, 65, 1.25, 67), (15, 4.0, 63, .5, 60), (15, 4.5, 65, 1.5, 64)])
line(vibes, 'b4v', [(16, 1.75, 72, .75, 54), (16, 2.5, 75, .75, 58), (16, 3.25, 80, 1.75, 62)])

# 3, scarecrow: the flute has the cell in longer notes, over the turning chords
line(flute, 'c1', [(17, 1.5, 72, 2.0, 70), (17, 3.5, 68, .5, 60), (17, 4.0, 70, 1.0, 64), (18, 1.0, 65, 2.5, 66)])
line(flute, 'c2', [(19, 1.5, 73, 2.0, 72), (19, 3.5, 70, .5, 62), (19, 4.0, 72, 1.0, 65), (20, 1.0, 68, 2.5, 66)])
line(flute, 'c3', [(21, 1.5, 71, 1.0, 70), (21, 2.5, 73, .5, 68), (21, 3.0, 76, 2.5, 76), (22, 1.5, 73, .5, 68), (22, 2.0, 71, .5, 64), (22, 2.5, 68, 2.0, 66)])
line(flute, 'c4', [(23, 1.5, 71, 1.0, 68), (23, 2.5, 68, .5, 62), (23, 3.0, 66, 1.5, 64), (24, 1.0, 65, 1.5, 62), (24, 3.0, 68, .75, 62), (24, 3.75, 70, .75, 66)])
line(vibes, 'c_s1', [(18, 3.75, 80, 1.0, 46), (20, 3.25, 80, 1.0, 46), (20, 4.25, 75, .75, 42), (22, 4.0, 80, .75, 46), (22, 4.75, 76, .25, 42), (24, 2.25, 80, 1.0, 48)])

# 4, strawberry: guitar, the flute answering and joining it at the top, the vibraphone in single specks
line(guitar, 'd1', at(HEAD, 25) + [(25, 4.75, 68, .25, 60), (26, 1.0, 72, .75, 77), (26, 1.75, 70, .25, 62), (26, 2.0, 68, .9, 70)])
line(flute, 'd1f', [(26, 3.0, 70, .5, 60), (26, 3.5, 72, .5, 63), (26, 4.0, 75, 1.0, 68), (27, 1.0, 73, .5, 62)])
line(guitar, 'd2', at(HEAD2, 27) + [(27, 4.75, 68, .25, 60), (28, 1.0, 71, .75, 78), (28, 1.75, 70, .25, 62), (28, 2.0, 68, .9, 70)])
line(flute, 'd2f', [(28, 3.0, 73, .5, 62), (28, 3.5, 71, .5, 62), (28, 4.0, 76, 1.0, 70), (29, 1.0, 75, .5, 64)])
line(guitar, 'd3', [(29, 1.5, 70, .5, 72), (29, 2.0, 66, .5, 63), (29, 2.5, 68, .5, 67), (29, 3.0, 72, .5, 74), (29, 3.5, 68, .5, 64), (29, 4.0, 70, .5, 70), (29, 4.5, 73, .5, 78),
                    (30, 1.0, 77, 1.5, 90), (30, 2.5, 75, .25, 72), (30, 2.75, 73, .25, 70), (30, 3.0, 70, 1.25, 74)])
line(flute, 'd3f', [(29, 4.5, 73, .5, 66), (30, 1.0, 77, 1.5, 78), (30, 2.5, 75, .25, 66), (30, 2.75, 73, .25, 64), (30, 3.0, 70, 1.5, 66)])
line(guitar, 'd4', [(31, 1.0, 72, .75, 77), (31, 1.75, 68, .25, 62), (31, 2.0, 70, .5, 66), (31, 2.5, 65, 1.75, 68)])
line(flute, 'd4f', [(31, 2.5, 68, 2.0, 62)])
line(vibes, 'd_s', [(25, 4.25, 80, .75, 48), (26, 1.75, 75, .5, 44), (27, 4.25, 80, .75, 48), (28, 2.75, 75, .5, 44), (29, 1.25, 80, .75, 46), (31, 3.75, 80, .75, 48), (31, 4.5, 75, .5, 44),
                    (32, 1.5, 77, .75, 50), (32, 2.25, 72, .75, 48), (32, 3.25, 76, .75, 52), (32, 4.0, 72, .75, 50)])

# 5, stopwatch: the same four notes twice while the chords sink under them, the vibraphone echoing; then the flute holds
# the heron's note and the electric piano has the bars to itself
line(guitar, 'e1', at(HEAD, 33))
line(guitar, 'e4', [(40, 4.5, 66, .25, 56), (40, 4.75, 68, .25, 60)])          # two notes into the loop's first bar, so the guitar is there on both sides of the seam
line(vibes, 'e1v', [(34, 2.5, 72, 1.0, 56), (34, 3.5, 68, .25, 46), (34, 3.75, 70, .25, 48), (34, 4.0, 65, 1.0, 52)])
line(guitar, 'e2', [(35, 2.5, 72, 1.0, 74), (35, 3.5, 68, .25, 58), (35, 3.75, 70, .25, 61), (35, 4.0, 65, 1.75, 67)])
line(vibes, 'e2v', [(36, 2.5, 72, 1.0, 54), (36, 3.5, 68, .25, 45), (36, 3.75, 70, .25, 47), (36, 4.0, 65, 1.0, 50)])
line(flute, 'e3', [(37, 1.0, 68, 3.5, 58), (38, 1.0, 68, 3.5, 60), (39, 1.0, 68, 2.5, 60), (39, 3.5, 70, .5, 62), (39, 4.0, 73, 1.0, 64), (40, 1.0, 70, 1.75, 62), (40, 3.0, 68, 1.5, 58)])
line(vibes, 'e3v', [(37, 3.0, 77, .75, 54), (37, 3.75, 73, .75, 50), (37, 4.5, 72, .5, 48), (38, 3.0, 75, .75, 54), (38, 3.75, 71, .75, 50), (38, 4.5, 66, .5, 48),
                    (39, 2.75, 77, .75, 54), (40, 2.0, 75, .75, 52), (40, 3.25, 76, .75, 52), (40, 4.0, 72, .5, 48)])

# ---------------------------------------------------------------------------------------------------------------------
# Drums: a bar is sixteen steps from 0.  36 kick, 37 side-stick, 38 snare, 42 closed, 44 pedal and 46 open hi-hat,
# 43 and 45 toms; the shaker is 71 of the world kit
# ---------------------------------------------------------------------------------------------------------------------


def hits(part, bar, key, steps):
    for step, v in steps:
        part.note(bar, 1 + step / 4, key, .25, velocity=v)


K = {'a': [(0, 84), (10, 74)], 'b': [(0, 82), (7, 58), (10, 76)], 'c': [(0, 84), (3, 50), (10, 74)], 'd': [(0, 82), (7, 56), (10, 74), (13, 52)],
     'e': [(0, 80), (10, 64)], 'f': [(0, 78), (7, 56)], 'g': [(0, 84), (10, 76), (11, 50)]}
S = {'n': [(4, 70), (12, 72)], 'g': [(4, 70), (9, 24), (12, 72)], 'h': [(4, 71), (7, 22), (12, 70), (15, 28)], 'i': [(4, 70), (12, 73), (15, 26)],
     'j': [(4, 72), (6, 20), (9, 26), (12, 72)]}
EIGHTHS = [(0, 58), (2, 45), (4, 56), (6, 43), (8, 58), (10, 46), (12, 55), (14, 48)]
H = {'n': EIGHTHS, 'o': EIGHTHS + [(7, 30)], 'p': EIGHTHS + [(3, 28), (11, 31)], 'q': EIGHTHS + [(15, 34)], 'r': EIGHTHS + [(5, 26), (7, 32), (13, 28)],
     's': EIGHTHS + [(3, 29), (7, 32), (11, 30), (15, 34)], 't': [(0, 56), (2, 44), (4, 54), (6, 43), (8, 56), (9, 28), (10, 45), (11, 30), (12, 54)]}
OFF = [(2, 40), (6, 42), (10, 40), (14, 43)]
SHAKE = [(0, 50), (1, 30), (2, 44), (3, 34), (4, 56), (5, 30), (6, 44), (7, 36), (8, 50), (9, 30), (10, 44), (11, 34), (12, 56), (13, 30), (14, 46), (15, 38)]

# pond
for bar, k, s, h in ((1, 'b', 'n', 'o'), (2, 'a', 'g', 'p'), (3, 'c', 'n', 'o'), (4, 'd', 'h', 'q'), (5, 'b', 'n', 'p'), (6, 'a', 'g', 'o'), (7, 'g', 'i', 'r')):
    hits(kick, bar, 36, K[k]); hits(snare, bar, 38, S[s]); hits(hats, bar, 42, H[h])
hits(kick, 8, 36, [(0, 82), (6, 60)]); hits(snare, 8, 38, [(4, 70), (10, 26), (11, 30), (12, 64), (14, 40)]); hits(hats, 8, 42, H['t'])
hits(snare, 8, 45, [(13, 44)]); hits(snare, 8, 43, [(15, 48)])
# trivet
for bar, k, s, h in ((9, 'd', 'h', 's'), (10, 'a', 'j', 'p'), (11, 'b', 'n', 'r'), (12, 'g', 'h', 's'), (13, 'b', 'g', 'p'), (14, 'a', 'j', 's'), (15, 'd', 'i', 'r')):
    hits(kick, bar, 36, K[k]); hits(snare, bar, 38, S[s]); hits(hats, bar, 42, H[h])
    hits(shaker, bar, 71, SHAKE if bar % 2 else SHAKE[:13])
hits(hats, 16, 44, [(8, 26), (12, 30)]); hits(hats, 16, 42, [(14, 40), (15, 32)])         # the drums are out but for the foot and two strokes into the next bar
# scarecrow
for bar, k in ((17, 'e'), (18, 'f'), (19, 'e'), (21, 'e'), (22, 'f'), (23, 'e')):
    hits(kick, bar, 36, K[k])
for bar in range(17, 25):
    hits(hats, bar, 42, OFF + ([(15, 28)] if bar % 2 == 0 else []))
    hits(hats, bar, 44, [(4, 22), (12, 24)])
for bar, stick in ((17, [(4, 84), (12, 86)]), (18, [(4, 84), (10, 54), (12, 86)]), (19, [(4, 84), (12, 86), (15, 50)]), (20, [(4, 84), (7, 54), (10, 56), (12, 86)]),
                   (21, [(4, 84), (12, 86)]), (22, [(4, 84), (10, 54), (12, 86)]), (23, [(4, 84), (12, 86), (14, 56)])):
    hits(snare, bar, 37, stick)
hits(kick, 24, 36, [(0, 80), (10, 66), (11, 48)]); hits(snare, 24, 37, [(4, 84)]); hits(snare, 24, 38, [(12, 62), (14, 34), (15, 46)])
# strawberry
for bar, k, s, h in ((25, 'd', 'h', 's'), (26, 'b', 'j', 's'), (27, 'g', 'h', 'r'), (29, 'd', 'j', 's'), (30, 'b', 'h', 'r'), (31, 'g', 'i', 's')):
    hits(kick, bar, 36, K[k]); hits(snare, bar, 38, [(st, v + (3 if v > 60 else 2)) for st, v in S[s]])
    hits(hats, bar, 42, [(st, v) for st, v in H[h] if not (bar in (26, 30) and st >= 14)]); hits(shaker, bar, 71, SHAKE if bar % 2 else SHAKE[:15])
hits(hats, 26, 46, [(14, 44)]); hits(hats, 30, 46, [(14, 46)])
hits(kick, 28, 36, [(0, 84), (7, 56)]); hits(snare, 28, 38, [(4, 73)]); hits(hats, 28, 42, H['p']); hits(shaker, 28, 71, SHAKE)      # the kick and the snare leave the bar's second half
hits(kick, 32, 36, [(0, 84), (6, 60), (8, 58)]); hits(snare, 32, 38, [(4, 73), (9, 26), (10, 34), (11, 28), (12, 60)]); hits(hats, 32, 42, H['t']); hits(shaker, 32, 71, SHAKE[:12])
hits(snare, 32, 45, [(13, 46), (14, 42)]); hits(snare, 32, 43, [(15, 52)])
# stopwatch
for bar in (33, 34, 35, 36):
    hits(snare, bar, 37, [(0, 64), (4, 50), (8, 60), (12, 50)] if bar < 36 else [(0, 64), (4, 50), (8, 60)])
hits(kick, 35, 36, [(0, 64)]); hits(kick, 36, 36, [(0, 66), (10, 56)]); hits(hats, 35, 42, OFF); hits(hats, 36, 42, OFF); hits(snare, 36, 38, [(12, 40), (14, 30), (15, 42)])
for bar, k, s, h in ((37, 'b', 'n', 'p'), (38, 'a', 'h', 'o'), (39, 'd', 'g', 's')):
    hits(kick, bar, 36, K[k]); hits(snare, bar, 38, S[s]); hits(hats, bar, 42, H[h])
hits(kick, 40, 36, [(0, 82), (8, 60), (10, 70)]); hits(snare, 40, 38, [(4, 70), (9, 24), (12, 66), (14, 30), (15, 36)]); hits(hats, 40, 42, H['r'])

# the record's surface, all the way round the loop
vinyl.note(1, 1, 60, 160, velocity=80, articulation='vinyl')

# The sections' dynamics, as a factor on the velocities written above (bars from, to)
for first, last, factor in ((17, 24, .88), (25, 32, 1.04), (33, 36, .9), (37, 40, 1.02)):
    for track in song.project['tracks']:
        for n in track['notes']:
            if 4 * (first - 1) <= n['on'] < 4 * last and track['id'] != 'vinyl':
                perf = track['performance']['notes'][n['id']]
                perf['velocity'] = max(16, min(118, round(perf['velocity'] * factor)))
# the kick on the kit's softer recorded layers (its level in the mix is its level_dbfs)
for perf in kick.track['performance']['notes'].values():
    perf['velocity'] = round(perf['velocity'] * .86)

# ---------------------------------------------------------------------------------------------------------------------
# The project's other fields
# ---------------------------------------------------------------------------------------------------------------------
drawn = json.loads((FOLDER / 'association.json').read_text(encoding='utf-8'))
song.project['association'] = {
    'source': drawn['source'], 'seed': drawn['seed'], 'words': drawn['words'],
    'whole': ('A student has one hour of homework to do at a farmhouse kitchen table and starts the stopwatch. The kettle stands on '
              'its three-legged trivet and an old teddy leans on the sill. Through the window the hand pump drips through a funnel '
              'into the pond; tadpoles, each a round head and a flicking tail, wriggle in the speckled ooze and grow their legs while '
              'the hour goes by. A heron stands on one leg and does not move. Beyond it, in the strawberry field, the scarecrow '
              'swings slowly round on a worn bearing as the wind turns, and everything goes round but the heron.'),
    'gives': [
        {'level': 'form', 'what': 'the stopwatch: 80 BPM and 40 bars are exactly two minutes, thirty laps to the hour; five laps of eight bars', 'where': 'the whole loop'},
        {'level': 'harmony', 'what': 'the heron: A flat is in every chord and stays in the electric piano while the roots go round it, D flat, F, G flat, E, E flat and, when the scarecrow swings, A', 'where': 'every bar'},
        {'level': 'melody', 'what': 'the tadpole: a long head and a three-note tail (C, A flat, B flat, F) that gains notes, its legs, at each return', 'where': 'guitar, bars 1, 9, 25, 33; flute in longer notes in bar 17'},
        {'level': 'rhythm', 'what': 'the trivet: the vibraphone answers in three dotted eighths', 'where': 'bars 10, 12, 14, 16, 37-38'},
        {'level': 'sounds', 'what': 'the teddy: a dark, soft Rhodes piano, a felted kick; the speckle: single vibraphone notes and the record noise; the stopwatch: a ticking side-stick', 'where': 'all sections; the stick in bars 33-36'},
        {'level': 'mix', 'what': 'the pump: the kick presses the electric piano down 3 dB; the funnel: its filter narrows in bars 33-36 and opens again by bar 40; the ooze: the snare late, the tape slow', 'where': 'keys, snare'},
    ]}
song.project['style'] = {'primary': 'beats/lo-fi'}
song.project['loop'] = {'start_bar': 0}
song.project['mix']['mono_below_hz'] = 110
song.project['brief'] = ('A lo-fi hip-hop beat for studying, two minutes, looping without a seam: warm electric-piano chords, dusty swung drums with a soft '
                         'kick and a snare that sits back, a round bass, a small hummable melody within the first fifteen seconds, something changed every eight bars.')
song.project['plan'] = {
    'identity': ('one note, A flat, in every chord while the bass turns round it; a four-note cell with a long head and a flicking tail that grows at each return; '
                 'a level, unhurried groove that is never left alone for more than eight bars'),
    'high_point': {'section': 'strawberry', 'means': 'the highest note of the tune (F5, bar 30) with the flute in unison, the fifth voice in the chords, the busiest hats; small, since the piece is to be studied to'},
    'sections': [
        {'section': 'pond', 'leads': 'guitar', 'differs': 'the tune alone over the plain groove', 'intensity': .5},
        {'section': 'trivet', 'leads': 'guitar', 'answers': ['vibes'], 'differs': 'vibraphone answers, added notes in the tune; the drums drop out in bar 16', 'intensity': .6},
        {'section': 'scarecrow', 'leads': 'flute', 'harmony': 'slower', 'dynamics': 'softer', 'differs': 'the flute for the guitar, the side-stick for the snare, two bars to a chord, the relative minor', 'intensity': .4},
        {'section': 'strawberry', 'leads': 'guitar', 'answers': ['flute'], 'harmony': 'faster', 'dynamics': 'louder', 'differs': 'the tune with all the voices and the highest note; two chords to the bar at its turns', 'intensity': .75},
        {'section': 'stopwatch', 'leads': [{'part': 'guitar', 'from': [33, 1], 'to': [34, 1]}, {'part': 'vibes', 'from': [34, 1], 'to': [35, 1]},
                                           {'part': 'guitar', 'from': [35, 1], 'to': [36, 1]}, {'part': 'vibes', 'from': [36, 1], 'to': [37, 1]}],
         'dynamics': 'builds', 'differs': 'the kit leaves but for a ticking stick, the chords sink by step; from bar 37 the groove returns without the tune and leads into bar 1', 'intensity': .4},
    ]}
if (FOLDER / 'decisions.md').is_file():
    song.decisions_from(FOLDER / 'decisions.md')

previous = FOLDER / 'song.json'
keep = None
if previous.is_file():
    old = json.loads(previous.read_text(encoding='utf-8'))
    if old.get('performance', {}).get('shaped'):
        keep = old
OVERRIDES = {'keys': {'lead': 7, 'spread': 9}, 'bass': {'feel': 7, 'timing_sd': 3}, 'guitar': {'timing_sd': 5}, 'vibes': {'timing_sd': 5}, 'vinyl': None}
report = expression.apply(song.project, OVERRIDES, SEED, drift='time', keep=keep)
# the tines are the piano's own notes, with the piano's timing, velocities and lengths
shaped = keys.track['performance']['notes']
for n in keys.track['notes']:
    ident = 'tines' + n['id'][len('keys'):]
    tines.track['notes'].append({**n, 'id': ident})
    tines.track['performance']['notes'][ident] = {k: v for k, v in shaped[n['id']].items() if k != 'in'}
print(song.save(FOLDER / 'song.json'))

