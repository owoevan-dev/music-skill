"""The Haystack Beacons (Epic Trailer Cue): the composition script.  It writes song.json beside it: python compose.py
Bars and beats count from 1; a beat is a quarter note; every bar is 4/4."""
import os
import sys

HERE = {os.path.normcase(os.path.realpath(d)) for d in (os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.realpath(__file__)))}
sys.path[:] = [p for p in sys.path if os.path.normcase(os.path.realpath(p or os.curdir)) not in HERE]
from pathlib import Path  # noqa: E402

# Edited for this repository: the skill's scripts are found from this file's place, or on PYTHONPATH, and MUSIC_SKILL_CONFIG names the configuration
# with the sound banks (the agent's own lines named folders of the machine it ran on).
SKILL = next((p for d in Path(__file__).resolve().parents for p in (d / 'skills' / 'music-production' / 'scripts', d / 'music-production' / 'scripts') if p.is_dir()), None)
if SKILL:
    sys.path.insert(0, str(SKILL))
CONFIG = os.environ.get('MUSIC_SKILL_CONFIG')
import json  # noqa: E402
from musiclib import expression, phrasing  # noqa: E402
from musiclib.builder import Song, pitch_of  # noqa: E402
from musiclib.harmony import parse, QUALITIES  # noqa: E402
from musiclib.voicing import voice_lead  # noqa: E402

FOLDER = Path(__file__).resolve().parent
TITLE = 'The Haystack Beacons (Epic Trailer Cue)'
SEED = 4077245639

# ---------------------------------------------------------------- clock
# The lamp, three waves each a little faster, the dark bar, the theme broad, the last two bars held back.
TEMPO = [[0, 84], [32, 92], [64, 96], [96, 100], [144, 88], [148, 92], [216, 90], [220, 85], [222, 80], [224, 76]]
song = Song(TITLE, bars=57, tempo=TEMPO, meter=(4, 4), tail_seconds=1.5, performance={'version': 2},
            config=CONFIG)
song.section('lantern', 8, 'One lamp far off: the five-note motif alone over a C that will not move')
song.section('wave1', 8, 'First haystack: low strings and drums stack on C, the horns glimpse the theme')
song.section('wave2', 8, 'Second haystack, a third higher, on E flat: trombones then horns carry the motif')
song.section('wave3', 12, 'Third, on F sharp, then G: brass calls climb across the stage over the dominant')
song.section('breath', 1, 'Every light out: nothing is played')
song.section('coast', 8, 'All beacons at once: the motif on its first pitches as a theme in E flat, horns and strings')
song.section('allfires', 12, 'The theme straightened into C major, an octave up in the trumpets, to its last hit')


def at(bar, beat=1.0):
    return (bar - 1) * 4 + beat - 1


def place(pos):
    bar = int(pos // 4)
    return bar + 1, round(pos - bar * 4 + 1, 6)


def P(x):
    return x if isinstance(x, int) else pitch_of(x)


# ---------------------------------------------------------------- harmony, written once
HARM = {1: 'Cm', 3: 'Dbmaj7#11/C', 4: 'Cm', 5: 'Dbmaj7#11/C', 6: 'Db/C', 7: 'Ab/C', 8: 'G7b9/C',
        9: 'Cm', 12: 'Db/C', 13: 'Ab/C', 14: 'Cm', 15: 'Db/C', 16: 'Bb7/D',
        17: 'Ebm', 20: 'Emaj7#11/Eb', 21: 'B/Eb', 22: 'Ebm', 23: 'E/Eb', 24: 'Db7/F',
        25: 'D/F#', 26: 'F#m', 27: 'G/F#', 28: 'D7/F#',
        29: 'Cm/G', 31: 'Db/G', 32: 'Eb/G', 33: 'Fm/G', 34: 'G', 35: 'Ab/G', (35, 3): 'G7', 36: 'G7b9',
        38: 'Ab', 39: 'Eb', 40: 'Cm', 41: 'Bb/D', 42: 'Ab/C', 43: 'Bbm/Db', 44: 'Fm7', (44, 3): 'Bb', 45: 'Eb', (45, 3): 'C',
        46: 'F', 47: 'C/E', 48: 'Bb/D', 49: 'F/C', 50: 'Ab', 51: 'Bb', 52: 'C', 54: 'F', (54, 3): 'Am', (54, 4): 'F',
        55: 'C/E', 56: 'Am', (56, 2.5): 'F', (56, 3): 'G7', 57: 'C'}
for key, sym in HARM.items():
    b, bt = key if isinstance(key, tuple) else (key, 1)
    song.harmony(b, bt, sym)


def pcs(sym):
    c = parse(sym)
    return {(c['root'] + i) % 12 for i in QUALITIES[c['quality']]}


# ---------------------------------------------------------------- parts
G = -4   # every written level is this much lower: the bus compressors' thresholds are fixed


def orch(ident, role, inst, level, pan, depth, hp, send=-14, perf=None, **mix):
    m = {'level_dbfs': level + G, 'pan': pan, 'depth_m': depth, 'reverb_db': send, 'space': 'hall', 'highpass': hp}
    m.update(mix)
    return song.part(ident, role, inst, mix=m, performance=perf or {})


def leg(ms=90, gap=60, most=12):
    return {'mode': 'crossfade', 'crossfade_ms': ms, 'gap_ms': gap, 'max_interval': most}


def strings():
    return {'offset_ms': -90, 'legato': leg(), 'dynamics_mode': 'crossfade', 'bow_change_s': 4}


# strings: violins facing each other across the stage, so that the theme opens to both sides
vln1 = orch('vln1', 'melody', 'vsco_strings 0:40', -18.5, -0.85, 1.5, 120, perf=strings(), eq=[{'type': 'high_shelf', 'hz': 6000, 'db': 2, 'q': 0.7}], send=-11)
vln2 = orch('vln2', 'countermelody', 'vsco_strings 0:40', -20.5, 0.8, 1.8, 110, perf=strings(), eq=[{'type': 'high_shelf', 'hz': 6000, 'db': 2, 'q': 0.7}], send=-11)
vla = orch('vla', 'harmony', 'vsco_strings 0:41', -23, 0.42, 2.2, 75, perf=strings())
vc = orch('vc', 'countermelody', 'vsco_strings 0:42', -24, -0.2, 2.2, 45, perf=strings())
cb = orch('cb', 'bass', 'vsco_extra 0:43', -24, -0.3, 3.5, 28, perf={'offset_ms': -30}, width=0.4)
vln_tr = orch('vln_tr', 'texture', 'vsco_strings 0:44', -35, -0.2, 2.0, 150, perf={'offset_ms': -60}, send=-16, width=0.35)
vla_tr = orch('vla_tr', 'texture', 'vsco_strings 0:45', -35, 0.15, 2.4, 90, perf={'offset_ms': -60}, send=-16, width=0.35)
vc_sp = orch('vc_sp', 'rhythm', 'vsco_strings 1:42', -24.5, -0.12, 2.2, 40, perf={'offset_ms': -38}, bus='ensemble', send=-17, width=0.35)
cb_sp = orch('cb_sp', 'rhythm', 'vsco_extra 2:43', -26, -0.28, 3.5, 28, perf={'offset_ms': -20}, bus='ensemble', send=-17, width=0.35)
vla_sp = orch('vla_sp', 'rhythm', 'vsco_strings 1:41', -28, 0.1, 2.2, 70, perf={'offset_ms': -38}, bus='ensemble', send=-17, width=0.35)
vln2_sp = orch('vln2_sp', 'rhythm', 'vsco_strings 1:40', -29.5, 0.18, 1.8, 110, perf={'offset_ms': -38}, bus='ensemble', send=-17, width=0.35)
vln1_sp = orch('vln1_sp', 'rhythm', 'vsco_strings 1:40', -29.5, -0.2, 1.5, 130, perf={'offset_ms': -38}, bus='ensemble', send=-17, width=0.35)
solo = orch('solo_cello', 'melody', 'cello_bigcat 0:42', -30, 0.0, 4.0, 40, send=-9, bus='ensemble', perf={'legato': leg(120)}, width=0.4)

# woodwinds
fl = orch('fl', 'countermelody', 'vsco 0:73', -28, -0.4, 5.2, 160, perf={'offset_ms': -35}, send=-11)
picc = orch('picc', 'countermelody', 'vsco_extra 0:72', -31, 0.4, 5.4, 300, send=-11)
ob = orch('ob', 'countermelody', 'vsco 0:68', -30, 0.35, 5.2, 120, send=-12)
cl = orch('cl', 'harmony', 'vsco 0:71', -31, -0.35, 6.2, 80, perf={'offset_ms': -60})
bn = orch('bn', 'harmony', 'vsco 0:70', -30, 0.14, 6.3, 45)

# brass
hn_a = orch('horn_a', 'melody', 'iowa_brass 0:60', -15.5, -0.6, 6.5, 60, send=-12)
hn_b = orch('horn_b', 'melody', 'default 0:60', -18, 0.6, 6.8, 60, send=-12)
wh_a = orch('call_a', 'melody', 'iowa_brass 0:60', -20, -0.18, 6.5, 60, send=-15, width=0.5)
wh_b = orch('call_b', 'countermelody', 'default 0:60', -23, 0.1, 6.8, 60, send=-15, width=0.4)
hn_mute = orch('horn_mute', 'melody', 'vsco_colors 0:60', -27, -0.2, 8.0, 80, send=-9, bus='ensemble')
tp1 = orch('tpt1', 'melody', 'vsco 0:56', -17, 0.12, 7.6, 100, send=-12)
tp2 = orch('tpt2', 'harmony', 'vsco 0:56', -25, 0.5, 7.8, 100, perf={'round_robin': True})
tp_st = orch('tpt_st', 'accent', 'vsco 1:56', -22.5, -0.45, 7.7, 100)
tb1 = orch('tbn1', 'harmony', 'vsco_extra 0:57', -23.5, 0.6, 8.0, 50)
tb2 = orch('tbn2', 'harmony', 'vsco_extra 0:57', -23.5, -0.62, 8.2, 50)
wt_a = orch('low_a', 'harmony', 'vsco_extra 0:57', -22.5, 0.2, 8.0, 50, send=-16, width=0.5)
wt_b = orch('low_b', 'harmony', 'vsco_extra 0:57', -24.5, -0.05, 8.2, 50, send=-16, width=0.5)
tb_st = orch('tbn_st', 'accent', 'vsco_extra 1:57', -31, 0.4, 8.1, 45)
btb = orch('btbn', 'harmony', 'iowa_brass 0:57', -25.5, 0.35, 8.4, 24)
tuba = orch('tuba', 'bass', 'vsco_extra 0:58', -24.5, 0.12, 8.5, 24)
brs = orch('brs', 'harmony', 'vsco 0:61', -26, 0.05, 8.2, 60, send=-12)

# pitched percussion, harp, piano
timp = orch('timp', 'rhythm', 'vcsl 0:47', -25, 0.1, 9.0, 35, bus='ensemble', send=-17, width=0.4)
harp = orch('harp', 'texture', 'vcsl 0:46', -35, -0.4, 4.0, 60)
piano = orch('piano', 'rhythm', 'vcsl 0:0', -27, -0.05, 5.0, 20, bus='ensemble', width=0.4)
bells = orch('bells', 'accent', 'vcsl 0:14', -34, 0.25, 9.0, 150)
glock = orch('glock', 'countermelody', 'iowa_perc 0:9', -36, -0.3, 9.0, 300)
glass = orch('glass', 'texture', 'vcsl_world 0:92', -40, 0.3, 7.0, 250, send=-8)


# skins and metal
def skin(ident, inst, level, pan, depth, hp, mode='active_rms', send=-14, **mix):
    m = {'level_dbfs': level + G, 'level_mode': mode, 'pan': pan, 'depth_m': depth, 'reverb_db': send, 'space': 'hall', 'highpass': hp}
    m.update(mix)
    return song.part(ident, 'drums', inst, mix=m)


taiko = skin('taiko', 'default 0:116', -21, -0.2, 8.0, 30, send=-17, width=0.4)
mbd = skin('mbd', 'default 128:59', -22.5, 0.3, 8.4, 35, send=-17, width=0.4)
frames = skin('frames', 'vcsl_world 128:25', -28, -0.25, 7.0, 60, send=-17, width=0.4)
tenors = skin('tenors', 'default 128:96', -30, 0.25, 8.6, 120, send=-17, width=0.4)
bdrum = skin('bdrum', 'vcsl 128:48', -21, 0.0, 9.5, 30, send=-17, width=0.4)
snare = skin('snare', 'vcsl 128:48', -26.5, 0.12, 9.0, 110, send=-17, width=0.4)
crash = skin('crash', 'vcsl 128:48', -2, -0.35, 9.5, 200, mode='peak')
swell = skin('swell', 'vcsl 128:48', -7, 0.35, 9.5, 200, mode='peak')
tam = skin('tam', 'iowa_perc 128:48', -8, 0.35, 9.8, 35, mode='peak')
metal = skin('metal', 'vcsl_world 128:25', -33, 0.3, 8.5, 250, width=0.4)
gravel = skin('gravel', 'vcsl_world 128:25', -42, -0.2, 5.0, 400, width=0.4)
boom = song.part('boom', 'drums', engine='drum_synth', kit={'style': '808', 'decay': 1.7, 'tune': -3},
                 mix={'level_dbfs': -10, 'level_mode': 'peak', 'pan': 0, 'reverb_db': None, 'highpass': 22, 'bus': 'fx'})

# synthesizers: a near-sine under the bass line, a dark moving air behind the lamp, voices in the theme
sub = song.part('sub', 'bass', engine='surge', surge={'preset': 'rozzer/basses/tight_fm_bass'}, keys=(24, 48),
                mix={'level_dbfs': -29.5, 'pan': 0, 'reverb_db': None, 'highpass': 20, 'lowpass': 160})
air = song.part('air', 'texture', engine='surge', surge={'preset': 'jacky_ligon/atmospheres/planet_surge'}, keys=(36, 84),
                mix={'level_dbfs': -43, 'pan': 0, 'reverb_db': -12, 'space': 'hall', 'highpass': 60, 'width': 0.3})
choir = song.part('choir', 'texture', engine='surge', surge={'preset': 'factory/pads/synth_choir_mw_o_ah'}, keys=(48, 84),
                  mix={'level_dbfs': -30, 'pan': 0, 'reverb_db': -8, 'space': 'hall', 'highpass': 150})


# ---------------------------------------------------------------- helpers
def line(part, bar, beat, notes, vel, phrase=None, length=1.0, shift=0):
    """notes: (pitch or None, beats) in a row; vel a number or a function of the beat."""
    pos = at(bar, beat)
    for p, d in notes:
        if p is not None:
            b, bt = place(pos)
            v = vel(pos) if callable(vel) else vel
            part.note(b, bt, P(p) + shift, round(d * length, 6), int(max(1, min(127, round(v)))), **({'phrase': phrase} if phrase else {}))
        pos += d


def clampv(v):
    return int(max(12, min(124, round(v))))


STEP = {'X': 14, 'x': 0, 'o': -24}


def hits(part, bar, pattern, key, base, step=0.25, ring=1.5, bars=1):
    """A drum pattern of 16 steps a bar; base a number or a function of the beat; a note lasts to its next stroke."""
    seq = [(at(bar + k) + i * step, c) for k in range(bars) for i, c in enumerate(pattern) if c in STEP]
    for n, (pos, c) in enumerate(seq):
        nxt = seq[n + 1][0] if n + 1 < len(seq) else pos + ring
        b, bt = place(pos)
        v = base(pos) if callable(base) else base
        part.note(b, bt, key, round(min(ring, nxt - pos), 6), clampv(v + STEP[c]))


def roll(part, bar, beat, beats, key, v0, v1, per_beat=8):
    n = int(beats * per_beat)
    for i in range(n):
        pos = at(bar, beat) + i / per_beat
        b, bt = place(pos)
        part.note(b, bt, key, round(1 / per_beat, 6), clampv(v0 + (v1 - v0) * i / max(1, n - 1) + (3 if i % 2 == 0 else -3)))


ramp = phrasing.ramp
HEADS = (0, 3, 6, 9, 12, 14)   # 3+3+3+3+2+2 sixteenths: the roller's turn


def roller(bar, R, x1, x2, x3, walk, base, part=vc_sp):
    """The low strings' turn: each group strikes the pedal and throws its last sixteenth up; the last beat zigzags home."""
    row = [R, R, x1, R, R, x2, R, R, x1, R, R, x3, *walk]
    for i, p in enumerate(row):
        pos = at(bar) + i * 0.25
        v = base(pos) if callable(base) else base
        part.note(*place(pos), p, 0.25, clampv(v + (13 if i in HEADS else 5 if i in (2, 5, 8, 11) else -7)))


def bass_heads(bar, R, base, heads=HEADS, part=cb_sp):
    for k, i in enumerate(heads):
        pos = at(bar) + i * 0.25
        v = base(pos) if callable(base) else base
        part.note(*place(pos), R, 0.25, clampv(v + (8 if k == 0 else 0)))


def fours(part, bar, a, b_, base, lift=None, beats=4, beat=1):
    """Sixteenths in fours against the low strings' threes: a a b a, the last beat turning on `lift`."""
    n = int(beats * 4)
    for i in range(n):
        pos = at(bar, beat) + i * 0.25
        q = b_ if i % 4 == 2 else a
        if lift is not None and i >= n - 4:
            q = lift if i % 4 == 2 else a
        v = base(pos) if callable(base) else base
        part.note(*place(pos), q, 0.25, clampv(v + (8 if i % 4 == 0 else 2 if i % 4 == 2 else -6)))


# ---------------------------------------------------------------- the motif and the theme
# two forward, one back, two forward, one back: the lamp's zigzag, C F Eb Ab | G
THEME1 = {38: [('C4', 1.5), ('F4', .5), ('Eb4', 1), ('Ab4', 1)], 39: [('G4', 3.5)],
          40: [('Eb4', 1.5), ('Ab4', .5), ('G4', 1), ('C5', 1)], 41: [('Bb4', 3.5)],
          42: [('Eb5', 1.5), ('Db5', .5), ('C5', 1), ('Ab4', 1)], 43: [('Db5', 1.5), ('C5', .5), ('Bb4', 1), ('F4', 1)],
          44: [('Ab4', 1.5), ('C5', .5), ('Bb4', 1.75)], 45: [('G4', 3.25)]}
THEME2 = {46: [('C5', 1.5), ('F5', .5), ('E5', 1), ('A5', 1)], 47: [('G5', 3.5)],
          48: [('D5', 1.5), ('G5', .5), ('F5', 1), ('Bb5', 1)], 49: [('A5', 3.5)],
          50: [('C6', 1.5), ('Bb5', .5), ('Ab5', 1), ('C6', 1)], 51: [('D6', 1.5), ('C6', .5), ('Bb5', 1), ('D6', 1)],
          52: [('E6', 7.0)],
          54: [('C5', 1.5), ('F5', .5), ('E5', 1), ('A5', 1)], 55: [('G5', 3.0)],
          56: [('E5', 1.5), ('A5', .5), ('G5', 1), ('B5', 1)], 57: [('C6', 1.0)]}
PHRASE = {38: 'a', 39: 'a', 40: 'b', 41: 'b', 42: 'c', 43: 'c', 44: 'c', 45: 'c',
          46: 'd', 47: 'd', 48: 'e', 49: 'e', 50: 'f', 51: 'f', 52: 'f', 54: 'g', 55: 'g', 56: 'h', 57: 'h'}


def theme(part, table, bars, vel, shift=0, length=0.98):
    for b in bars:
        if b in table:
            line(part, b, 1, table[b], vel, phrase=f'theme_{PHRASE[b]}', length=length, shift=shift)


# ================================================================ 1 lantern (bars 1-8)
solo_v = ramp([[4, 62], [8, 70], [12, 58], [20, 62], [28, 72], [31, 84]])
line(solo, 2, 1, [('C3', 1.5), ('F3', .5), ('Eb3', 1), ('Ab3', 1), ('G3', 3.5)], solo_v, 'lamp_1')
line(solo, 4, 1, [('C3', 4), ('Db3', 3.5)], 40, 'lamp_2')
line(solo, 6, 1, [('Db3', 1.5), ('Gb3', .5), ('F3', 2), ('Eb3', 1.5), ('Ab3', .5), ('G3', 1), ('C4', 1), ('B3', 3.75)], solo_v, 'lamp_3')
line(hn_mute, 4, 1, [('C4', 1.5), ('F4', .5), ('Eb4', 1), ('Ab4', 1), ('G4', 3.25)], ramp([[12, 66], [15, 78], [19, 60]]), 'lamp_answer')
# the C that will not move
for b, v in ((1, 48), (3, 48), (5, 52), (7, 60)):
    cb.note(b, 1, 'C2', 8, v)
for b, p, d in ((1, 'C4', 12), (4, 'C4', 12), (7, 'C4', 4)):
    air.note(b, 1, p, d, 70)
for b, p, v in ((3, 'G4', 60), (5, 'F4', 60), (6, 'F4', 62), (7, 'Eb4', 66), (8, 'G4', 70)):
    air.note(b, 1, p, 4, v)
for b in range(1, 9):
    sub.note(b, 1, 'C2', 1.5, 56 + b * 2)
    if b > 2:
        sub.note(b, 3.5, 'C2', 0.5, 44 + b * 2)
# the wobble: a half step that keeps coming back, in the tremolo
line(vla_tr, 3, 1, [('F4', 4), ('Eb4', 4), ('F4', 4), ('F4', 4), ('Eb4', 4), ('F4', 4)], 60)
line(vln_tr, 5, 1, [('Db5', 4), ('Ab4', 4), ('C5', 4), ('B4', 4)], 60)
for b, bt, p in ((1, 1, 'G5'), (3, 3, 'C6'), (5, 3, 'F5'), (7, 3, 'C6')):
    glass.note(b, bt, p, 2, 60)
for b, (x, y, z) in {4: ('C4', 'G4', 'Ab4'), 5: ('Db4', 'G4', 'Ab4'), 6: ('Db4', 'F4', 'Ab4'), 7: ('C4', 'Eb4', 'Ab4'), 8: ('D4', 'F4', 'Ab4')}.items():
    for i, p in enumerate((x, y, z, y) * 2):
        harp.note(b, 1 + i * .5, p, .5, 46 + b * 2 + (6 if i % 4 == 0 else 0) + (4 if i % 4 == 2 else 0))
hits(bdrum, 1, 'x..o............', 36, 40, bars=3, ring=2)
hits(bdrum, 4, 'x..o............', 36, 46, bars=3, ring=2)
hits(bdrum, 7, 'x..o......x..o..', 36, 54, bars=2, ring=2)
hits(gravel, 2, '............o.o.', 70, 62, ring=.25, bars=2)
hits(gravel, 4, '..o...o...o.o.o.', 70, 66, ring=.25, bars=3)
hits(gravel, 7, 'o.o.o.oxo.o.ooxo', 70, ramp([[24, 64], [32, 88]]), ring=.25, bars=2)
roll(timp, 8, 3, 2, 'G2', 40, 78)

# ================================================================ 2 wave 1 (bars 9-16): C
w1 = ramp([[32, 64], [40, 70], [52, 84], [64, 104]])
LOW1 = {'Cm': (36, 43, 48, 51, (43, 48, 44, 43)), 'Db/C': (36, 44, 49, 53, (44, 49, 44, 41)),
        'Ab/C': (36, 44, 48, 51, (44, 51, 48, 44)), 'Bb7/D': (38, 41, 46, 50, (44, 46, 44, 41))}
PROG = ['Cm', 'Cm', 'Cm', 'Db/C', 'Ab/C', 'Cm', 'Db/C', 'Bb7/D']
for k, sym in enumerate(PROG):
    roller(9 + k, *LOW1[sym], w1)
for b in range(11, 17):
    bass_heads(b, P('D2' if b == 16 else 'C2'), w1, heads=HEADS if b > 12 else (0, 6, 12))
VLA1 = {13: ('Eb3', 'Ab3', 'C4'), 14: ('Eb3', 'G3', 'C4'), 15: ('F3', 'Ab3', 'Db4'), 16: ('F3', 'Ab3', 'D4')}
for b, (a, c, e) in VLA1.items():
    fours(vla_sp, b, P(a), P(c), ramp([[48, 56], [64, 94]]), lift=P(e))
for b, (a, c, e) in {15: ('Ab3', 'Db4', 'F4'), 16: ('Ab3', 'D4', 'F4')}.items():
    fours(vln2_sp, b, P(a), P(c), ramp([[56, 60], [64, 94]]), lift=P(e))
line(vla, 10, 1, [('G3', 4), ('G3', 4), ('Ab3', 4), ('Ab3', 4), ('G3', 4), ('Ab3', 4), ('Ab3', 3.5)], ramp([[36, 48], [64, 92]]), 'wobble_1')
line(vln2, 12, 1, [('F4', 4), ('Eb4', 4), ('Eb4', 4), ('F4', 4), ('F4', 3.5)], ramp([[44, 52], [64, 92]]), 'wobble_1')
for part, dv in ((wh_a, 0), (wh_b, -6)):
    line(part, 13, 1, [('C4', 1.5), ('F4', .5), ('Eb4', 1), ('Ab4', 1), ('G4', 3.75)], ramp([[48, 72 + dv], [52, 84 + dv], [56, 78 + dv]]), 'glimpse', length=.97)
    line(part, 15, 1, [('Db4', 1.5), ('Gb4', .5), ('F4', 2), ('D4', 1.5), ('G4', .5), ('Ab4', 1.75)], ramp([[56, 82 + dv], [64, 98 + dv]]), 'glimpse_2', length=.97)
brs.chord(15, 1, ('Ab2', 'F3'), 4, 80)
brs.chord(16, 1, ('Bb2', 'F3'), 3.5, 80)
line(bn, 13, 1, [('C2', 4), ('C2', 4), ('C2', 4), ('D2', 3.5)], ramp([[48, 60], [64, 92]]))
for b in range(9, 17):
    sub.note(b, 1, 'D2' if b == 16 else 'C2', 3 if b < 13 else 3.5, 76)
# drums, stacking
hits(taiko, 9, 'X...........x.x.', 43, w1, bars=2)
hits(taiko, 11, 'X..x........x.x.', 43, w1, bars=2)
hits(taiko, 13, 'X..x..x..x..x.x.', 43, w1, bars=2)
hits(taiko, 15, 'X..x..X..x..X.X.', 43, w1)
hits(taiko, 16, 'X..x..X..x..XxXx', 43, w1)
hits(taiko, 15, '..x..x..x..x.x.x', 55, ramp([[56, 60], [64, 92]]), bars=2, ring=.75)
hits(frames, 11, '....o.....x.....', 35, w1, bars=2, ring=1)
hits(frames, 13, '..o...x...o.x.o.', 35, w1, bars=2, ring=1)
hits(frames, 15, '.oxo.oxo.oxoxoxo', 37, ramp([[56, 66], [64, 100]]), bars=2, ring=.5)
hits(bdrum, 9, 'x...............', 36, w1, bars=7, ring=3)
hits(bdrum, 16, 'X...........X...', 36, w1, ring=2)
hits(gravel, 9, 'o.o.oxo.o.o.oxoo', 70, ramp([[32, 70], [52, 84]]), bars=5, ring=.25)
hits(mbd, 14, '............x.x.', 49, 74, ring=1)
hits(mbd, 15, 'x.....x.....x.x.', 49, ramp([[56, 70], [64, 98]]), bars=2, ring=1)
hits(metal, 12, '........x.......', 78, 62, ring=1)
hits(metal, 14, '........x.......', 78, 70, ring=1)
hits(metal, 16, 'x.......x...x.x.', 78, 80, ring=1)
roll(timp, 15, 1, 4, 'C3', 34, 60)
roll(timp, 16, 1, 4, 'F2', 58, 100)
hits(snare, 15, '............o.oo', 38, 74, ring=.25)
hits(snare, 16, 'o.o.oooooooxxxxX', 38, ramp([[60, 64], [64, 100]]), ring=.25)

# ================================================================ 3 wave 2 (bars 17-24): E flat
w2 = ramp([[64, 60], [72, 70], [84, 88], [96, 108]])
LOW2 = {'Ebm': (39, 46, 51, 54, (46, 51, 47, 46)), 'E/Eb': (39, 47, 52, 56, (47, 52, 47, 44)),
        'B/Eb': (39, 47, 51, 54, (47, 54, 51, 47)), 'Db7/F': (41, 44, 49, 53, (47, 49, 47, 44))}
PROG2 = ['Ebm', 'Ebm', 'Ebm', 'E/Eb', 'B/Eb', 'Ebm', 'E/Eb', 'Db7/F']
for k, sym in enumerate(PROG2):
    roller(17 + k, *LOW2[sym], w2)
    bass_heads(17 + k, LOW2[sym][0], w2, heads=HEADS if k > 1 else (0, 6, 12, 14))
VLA2 = {19: ('Bb3', 'Eb4', 'Gb4'), 20: ('B3', 'E4', 'G#4'), 21: ('B3', 'Eb4', 'F#4'), 22: ('Bb3', 'Eb4', 'Gb4'), 23: ('B3', 'E4', 'G#4'), 24: ('B3', 'F4', 'Ab4')}
for b, (a, c, e) in VLA2.items():
    fours(vla_sp, b, P(a), P(c), ramp([[72, 60], [96, 100]]), lift=P(e))
VL2 = {21: ('F#4', 'B4', 'Eb5'), 22: ('Gb4', 'Bb4', 'Eb5'), 23: ('G#4', 'B4', 'E5'), 24: ('Ab4', 'B4', 'F5')}
for b, (a, c, e) in VL2.items():
    fours(vln2_sp, b, P(a), P(c), ramp([[80, 62], [96, 102]]), lift=P(e))
for b, (a, c, e) in {23: ('B4', 'E5', 'G#5'), 24: ('B4', 'F5', 'Ab5')}.items():
    fours(vln1_sp, b, P(a), P(c), ramp([[88, 70], [96, 104]]), lift=P(e))
line(vln_tr, 17, 1, [('Bb4', 8), ('Bb4', 4), ('G#4', 4)], 60)
line(vla_tr, 17, 1, [('Gb4', 8), ('Gb4', 4), ('E4', 4)], 60)
for part, dv in ((wt_a, 0), (wt_b, -4)):
    line(part, 19, 1, [('Eb3', 1.5), ('Ab3', .5), ('Gb3', 1), ('B3', 1), ('Bb3', 3.5)], ramp([[72, 96 + dv], [76, 108 + dv], [80, 100 + dv]]), 'w2_low', length=.97)
for part, dv in ((wh_a, 0), (wh_b, -4)):
    line(part, 21, 1, [('Eb4', 1.5), ('Ab4', .5), ('Gb4', 1), ('B4', 1), ('Bb4', 3.5)], ramp([[80, 90 + dv], [84, 102 + dv], [88, 94 + dv]]), 'w2_high', length=.97)
    line(part, 23, 1, [('E4', 1.5), ('A4', .5), ('G#4', 2), ('F4', 1.5), ('Bb4', .5), ('B4', 1.75)], ramp([[88, 96 + dv], [96, 110 + dv]]), 'w2_rise', length=.97)
for b, ps, d in ((21, ('B2', 'F#3'), 4), (22, ('Bb2', 'Gb3'), 4), (23, ('B2', 'G#3'), 4), (24, ('Ab2', 'F3'), 3.5)):
    brs.chord(b, 1, ps, d, 80)
line(tuba, 21, 1, [('Eb2', 4), ('Eb2', 4), ('Eb2', 4), ('F2', 3.5)], ramp([[80, 70], [96, 106]]), length=.97)
for b, d in ((23, 'E3'), (24, 'F3')):
    hits(tb_st, b, '......x..x..x.x.', P(d), ramp([[88, 84], [96, 108]]), ring=.25)
for b in range(17, 25):
    sub.note(b, 1, 'F2' if b == 24 else 'Eb2', 3.5, 84)
line(bn, 17, 1, [('Eb2', 4)] * 7 + [('F2', 3.5)], ramp([[64, 62], [96, 100]]))
line(cl, 21, 1, [('F#4', 4), ('Gb4', 4), ('G#4', 4), ('Ab4', 3.5)], ramp([[80, 70], [96, 104]]))
hits(taiko, 17, 'X..x..x.....x.x.', 43, w2, bars=2)
hits(taiko, 19, 'X..x..x..x..x.x.', 43, w2, bars=2)
hits(taiko, 21, 'X..x..X..x..X.x.', 43, w2, bars=2)
hits(taiko, 23, 'X..x..X..x..X.X.', 43, w2)
hits(taiko, 24, 'X..x..X..X..XxXX', 43, w2)
hits(taiko, 19, '..x..x..x..x.x.x', 55, ramp([[72, 56], [96, 104]]), bars=5, ring=.75)
hits(taiko, 24, '.xx.xx.xx.xx.x.x', 55, ramp([[92, 84], [96, 108]]), ring=.75)
hits(frames, 17, 'o.x.o.x.o.x.oxo.', 35, w2, bars=4, ring=1)
hits(frames, 21, 'oxo.oxo.oxo.oxox', 37, w2, bars=4, ring=.5)
hits(tenors, 21, 'x..o..x..o..x.o.', 36, w2, bars=2, ring=.5)
hits(tenors, 23, 'xooxooxooxooxoxo', 36, w2, ring=.5)
for i, key in enumerate((36, 36, 48, 48, 60, 60, 72, 72, 60, 60, 48, 48, 36, 36, 36, 36)):
    pos = at(24) + i * .25
    tenors.note(*place(pos), key, .25, clampv(w2(pos) + (10 if i in HEADS else -6)))
hits(bdrum, 17, 'X...............', 36, w2, bars=4, ring=3)
hits(bdrum, 21, 'X.......x.......', 36, w2, bars=3, ring=2)
hits(bdrum, 24, 'X.......X...X.X.', 36, w2, ring=2)
hits(mbd, 17, 'x.....x.........', 49, w2, bars=2, ring=1)
hits(mbd, 19, 'x.....x.....x.x.', 49, w2, bars=5, ring=1)
hits(mbd, 24, 'x..x..x..x..xxxx', 49, w2, ring=1)
hits(metal, 18, '............x...', 78, 76, ring=1)
hits(metal, 20, '........x...x...', 78, 80, ring=1)
hits(metal, 22, '........x...x...', 78, 86, ring=1)
hits(metal, 24, 'x...x...x...x.x.', 79, 92, ring=1)
hits(snare, 23, '....x.......x.xx', 38, ramp([[88, 84], [96, 104]]), ring=.25)
hits(snare, 24, 'x.xxx.xxxxxxxxxX', 38, ramp([[92, 80], [96, 108]]), ring=.25)
hits(gravel, 17, 'o.oxo.o.o.oxo.oo', 70, 84, bars=4, ring=.25)
for b, p in ((19, 'Eb2'), (20, 'Eb2'), (21, 'Eb2'), (22, 'Bb2'), (23, 'Eb2')):
    for bt, d, dv in ((1, 1, 0), (4, .5, -14), (4.5, .5, -8)):
        timp.note(b, bt, p, d, clampv(w2(at(b)) + dv))
roll(timp, 24, 1, 4, 'F2', 66, 108)
boom.note(17, 1, 36, 2, 92)
tam.note(17, 1, 50, 4, 76)
piano.chord(17, 1, ('Eb1', 'Eb2'), 4, 88)

# ================================================================ 4 wave 3 (bars 25-36): F sharp, then the dominant
w3 = ramp([[96, 68], [112, 82], [128, 92], [140, 104], [143, 110]])
LOW3 = {'D/F#': (42, 50, 54, 57, (50, 57, 54, 50)), 'F#m': (42, 49, 54, 57, (49, 54, 50, 49)),
        'G/F#': (42, 50, 55, 59, (50, 55, 50, 47)), 'D7/F#': (42, 45, 50, 54, (48, 50, 48, 45)),
        'Cm/G': (43, 48, 51, 55, (51, 48, 44, 43)), 'Db/G': (43, 49, 53, 56, (53, 49, 44, 43)),
        'Eb/G': (43, 51, 55, 58, (55, 51, 46, 43)), 'Fm/G': (43, 53, 56, 60, (56, 53, 48, 44)), 'G': (43, 50, 55, 59, (59, 55, 50, 47))}
for b, sym in {25: 'D/F#', 26: 'F#m', 27: 'G/F#', 28: 'D7/F#', 29: 'Cm/G', 30: 'Cm/G', 31: 'Db/G', 32: 'Eb/G', 33: 'Fm/G', 34: 'G'}.items():
    roller(b, *LOW3[sym], w3)
for b in range(25, 35):
    bass_heads(b, 30 if b < 29 else 31, w3)
for i, p in enumerate((43, 43, 51, 43, 43, 56, 43, 51, 43, 43, 50, 43, 43, 53, 43, 50)):
    pos = at(35) + i * .25
    vc_sp.note(*place(pos), p, .25, clampv(w3(pos) + (10 if i in (0, 3, 6, 8, 11, 14) else -4)))
bass_heads(35, 31, w3, heads=(0, 3, 6, 8, 11, 14))
for i in range(12):
    pos = at(36) + i * .25
    vc_sp.note(*place(pos), (43, 44, 43, 47, 43, 50, 43, 53, 43, 50, 47, 44)[i], .25, clampv(w3(pos) + (6 if i % 2 == 0 else -4)))
    cb_sp.note(*place(pos), 31, .25, clampv(w3(pos) + (6 if i % 4 == 0 else -6)))
UP3 = {25: ('A3', 'D4', 'F#4'), 26: ('A3', 'C#4', 'F#4'), 27: ('B3', 'D4', 'G4'), 28: ('C4', 'D4', 'A4'),
       29: ('G3', 'C4', 'Eb4'), 30: ('G3', 'C4', 'Eb4'), 31: ('Ab3', 'Db4', 'F4'), 32: ('Bb3', 'Eb4', 'G4'), 33: ('C4', 'F4', 'Ab4'), 34: ('D4', 'G4', 'B4')}
for b, (a, c, e) in UP3.items():
    fours(vla_sp, b, P(a), P(c), w3, lift=P(e))
    if b >= 27:
        fours(vln2_sp, b, P(c), P(e), w3, lift=P(a) + 12)
    if b >= 29:
        fours(vln1_sp, b, P(a) + 12, P(c) + 12, w3, lift=P(e) + 12)
for part, o in ((vla_sp, 0), (vln2_sp, 0), (vln1_sp, 12)):
    for i in range(16):
        pos = at(35) + i * .25
        a, c = (('Eb4', 'Ab4') if i < 8 else ('F4', 'B4')) if part is not vla_sp else (('C4', 'Eb4') if i < 8 else ('D4', 'F4'))
        part.note(*place(pos), P(c if i % 4 == 2 else a) + o, .25, clampv(w3(pos) + (8 if i % 4 == 0 else -4)))
RUN3 = ((vla_sp, ('G3', 'Ab3', 'B3', 'D4', 'F4', 'D4', 'F4', 'Ab4', 'B4', 'Ab4', 'B4', 'D5')),
        (vln2_sp, ('B3', 'D4', 'F4', 'Ab4', 'B4', 'Ab4', 'B4', 'D5', 'F5', 'D5', 'F5', 'Ab5')),
        (vln1_sp, ('F4', 'Ab4', 'B4', 'D5', 'F5', 'D5', 'F5', 'Ab5', 'B5', 'Ab5', 'B5', 'D6')))
for part, run in RUN3:
    for i, p in enumerate(run):
        pos = at(36) + i * .25
        part.note(*place(pos), p, .25, clampv(w3(pos) + (8 if i % 4 == 0 else -2)))
# calls, thrown across the stage: horns left, trumpets and trombones right
for part, dv in ((wh_a, 0), (wh_b, -4)):
    line(part, 25, 1, [('F#4', 1.5), ('B4', .5), ('A4', 1), ('D5', 1), ('C#5', 3.5)], ramp([[96, 92 + dv], [100, 104 + dv], [104, 94 + dv]]), 'w3_call', length=.97)
    line(part, 27, 1, [('G4', 1.5), ('C5', .5), ('B4', 2)], 98 + dv, 'w3_call2', length=.97)
    line(part, 31, 1, [('F4', 1.5), ('Bb4', .5), ('Ab4', 2)], 104 + dv, 'w3_h1', length=.97)
    line(part, 33, 1, [('Ab4', 1.5), ('Db5', .5), ('C5', 2)], 110 + dv, 'w3_h2', length=.97)
    line(part, 35, 1, [('C5', 1), ('C5', 1), ('D5', 1), ('D5', 1)], 102 + dv, 'w3_h3', length=.95)
    line(part, 36, 1, [('D5', 2.75)], 106 + dv, 'w3_h4')
line(tp1, 28, 1, [('A4', 1.5), ('D5', .5), ('C5', 1.75)], 96, 'w3_t0', length=.97)
line(tp1, 32, 1, [('G4', 1.5), ('C5', .5), ('Bb4', 1.75)], 104, 'w3_t1', length=.97)
line(tp1, 34, 1, [('B4', 1.5), ('E5', .5), ('D5', 1.75)], 110, 'w3_t2', length=.97)
line(tp1, 35, 1, [('C5', .75), ('F5', .25), ('Eb5', 1), ('D5', .75), ('G5', .25), ('F5', 1)], 108, 'w3_t3', length=.95)
line(tp1, 36, 1, [('F5', 2.75)], 112, 'w3_t4')
line(tp2, 28, 1, [('F#4', 1.5), ('A4', .5), ('A4', 1.75)], 92, length=.97)
line(tp2, 32, 1, [('Eb4', 1.5), ('G4', .5), ('G4', 1.75)], 100, length=.97)
line(tp2, 34, 1, [('G4', 1.5), ('B4', .5), ('B4', 1.75)], 106, length=.97)
line(tp2, 35, 1, [('Ab4', 1), ('Ab4', 1), ('B4', 1), ('B4', 1)], 110, length=.95)
line(tp2, 36, 1, [('B4', 2.75)], 116)
for part, o, dv in ((wt_a, 0, 0), (wt_b, 0, -4), (btb, -12, 0)):
    line(part, 29, 1, [('C4', 1.5), ('F4', .5), ('Eb4', 1), ('Ab4', 1), ('G4', 3.5)], ramp([[112, 110 + dv], [116, 120 + dv], [120, 110 + dv]]), 'w3_tbn', length=.97, shift=o)
for b, (x, y, z) in {31: ('Ab3', 'F3', 'Db3'), 32: ('Bb3', 'G3', 'Eb3'), 33: ('C4', 'Ab3', 'F3'), 34: ('D4', 'B3', 'G3')}.items():
    for part, q, dv in ((wt_a, x, 0), (wt_b, y, -3), (btb, z, -2)):
        part.note(b, 1, q, 3.75, clampv(100 + (b - 31) * 4 + dv))
for part, seq in ((wt_a, ('Eb4', 'F4', 'F4')), (wt_b, ('C4', 'D4', 'D4')), (btb, ('Ab3', 'B3', 'Ab3'))):
    part.note(35, 1, seq[0], 1.95, 112)
    part.note(35, 3, seq[1], 1.95, 114)
    part.note(36, 1, seq[2], 2.75, 118)
for b in range(25, 35):
    hits(tb_st, b, '......x..x..x.x.' if b % 2 else '......x.....x.x.', P('F#2') if b < 29 else P('G2'), w3, ring=.25)
line(tuba, 25, 1, [('F#1', 4)] * 4 + [('G1', 4)] * 7 + [('G1', 2.75)], ramp([[96, 80], [140, 116]]), length=.96)
for b, ps in {25: ('D3', 'A3'), 26: ('C#3', 'A3'), 27: ('D3', 'B3'), 28: ('D3', 'C4'), 29: ('Eb3', 'C4'), 30: ('Eb3', 'C4'), 31: ('F3', 'Db4'), 32: ('G3', 'Eb4'), 33: ('Ab3', 'C4'), 34: ('B3', 'D4')}.items():
    brs.chord(b, 1, ps, 4, 90)
brs.chord(35, 1, ('C4', 'Ab4'), 2, 90)
brs.chord(35, 3, ('B3', 'D4'), 2, 90)
brs.chord(36, 1, ('B3', 'D4', 'Ab4'), 2.75, 90)
line(vln_tr, 25, 1, [('F#4', 4), ('F#4', 4), ('G4', 4), ('A4', 4), ('G4', 8), ('Ab4', 4), ('Bb4', 4), ('C5', 4), ('D5', 4), ('Eb5', 2), ('F5', 2), ('Ab5', 2.75)], 60)
line(vla_tr, 29, 1, [('Eb4', 8), ('F4', 4), ('G4', 4), ('Ab4', 4), ('B4', 4), ('C5', 2), ('D5', 2), ('F5', 2.75)], 60)
line(bn, 25, 1, [('F#2', 4)] * 4 + [('G2', 4)] * 7 + [('G2', 2.75)], ramp([[96, 74], [143, 116]]), length=.97)
line(cl, 25, 1, [('A4', 4), ('A4', 4), ('B4', 4), ('C5', 4), ('C5', 8), ('Db5', 4), ('Eb5', 4), ('F5', 4), ('G5', 4), ('Ab5', 2), ('B5', 2), ('D6', 2.75)], ramp([[96, 74], [143, 116]]), length=.97)
for part, o in ((fl, 12), (ob, 0)):
    for i, p in enumerate(('G4', 'A4', 'B4', 'C5', 'D5', 'E5', 'F5', 'G5')):
        part.note(34, 3 + i * .25, P(p) + o, .25, clampv(88 + i * 2))
    line(part, 35, 1, [('Ab5', 1.5), ('G5', .5), ('F5', 1.5), ('Eb5', .5)], 104, length=.95)
    for i, p in enumerate(('D5', 'F5', 'Ab5', 'F5', 'Ab5', 'B5', 'Ab5', 'B5', 'D6', 'B5', 'D6', 'F6')):
        part.note(36, 1 + i * .25, P(p), .25, clampv(104 + i))
for b in range(25, 37):
    sub.note(b, 1, 'F#1' if b < 29 else 'G1', 3.5 if b < 36 else 2.75, 92)
hits(taiko, 25, 'X..x..x..x..X.x.', 43, w3, bars=4)
hits(taiko, 29, 'X..x..X..x..X.X.', 43, w3, bars=4)
hits(taiko, 33, 'X..X..X..X..X.X.', 43, w3, bars=2)
hits(taiko, 35, 'X..X..X.X..X..X.', 43, w3)
hits(taiko, 36, 'X.X.X.X.XxXx', 43, w3, ring=.5)
hits(taiko, 25, '..x..x..x..x.x.x', 55, w3, bars=8, ring=.75)
hits(taiko, 33, '.xx.xx.xx.xx.x.x', 55, w3, bars=2, ring=.75)
hits(taiko, 35, '.xx.xx.x.xx.xx.x', 55, w3, ring=.75)
hits(taiko, 36, '.x.x.x.x.x.x', 55, w3, ring=.5)
hits(frames, 25, 'oxo.oxo.oxo.oxox', 35, w3, bars=4, ring=1)
hits(frames, 29, 'oxoxoxoxoxoxoxox', 37, w3, bars=7, ring=.5)
hits(frames, 29, 'X.....X.....X...', 44, w3, bars=6, ring=1)
TEN = (36, 48, 48, 36, 60, 60, 36, 48, 48, 36, 60, 60, 72, 60, 48, 36)
for b in range(27, 36):
    for i, key in enumerate(TEN):
        pos = at(b) + i * .25
        tenors.note(*place(pos), key, .25, clampv(w3(pos) - 6 + (14 if i in HEADS else -14)))
for i in range(12):
    pos = at(36) + i * .25
    tenors.note(*place(pos), (36, 48, 60, 72)[i % 4], .25, clampv(w3(pos) - 4))
hits(bdrum, 25, 'X.....x.........', 36, w3, bars=4, ring=2)
hits(bdrum, 29, 'X.....x.X.....x.', 36, w3, bars=6, ring=2)
hits(bdrum, 35, 'X...X...X...X...', 36, w3, ring=2)
hits(bdrum, 36, 'X...X...X...', 36, w3, ring=1)
hits(mbd, 25, 'x.....x.....x.x.', 49, w3, bars=4, ring=1)
hits(mbd, 29, 'x..x..x..x..x.x.', 49, w3, bars=6, ring=1)
hits(mbd, 33, '..x..x..x..x.x.x', 61, w3, bars=2, ring=.5)
hits(mbd, 35, 'x..x..x.x..x..x.', 49, w3, ring=1)
hits(mbd, 36, 'x.x.x.x.xxxx', 61, w3, ring=.5)
for b in range(26, 35):
    hits(metal, b, '........x...x...' if b % 2 == 0 else '............x...', 78 if b < 31 else 79, w3, ring=1)
hits(snare, 29, '............o.oo', 38, 92, bars=2, ring=.25)
hits(snare, 31, '....x.......x.xx', 38, w3, bars=3, ring=.25)
hits(snare, 34, '....x...x.xxx.xx', 38, w3, ring=.25)
hits(snare, 35, 'o.o.ooooooooxoxo', 38, w3, ring=.25)
hits(snare, 36, 'xoxoxoxoxxxx', 38, w3, ring=.25)
for b in range(25, 29):
    for bt, d, dv in ((1, 1, 0), (4, .5, -12), (4.5, .5, -6)):
        timp.note(b, bt, 'F#2', d, clampv(w3(at(b)) + dv))
for b in range(29, 35):
    for bt, dv in ((1, 0), (2.5, -10), (4, -8), (4.5, -4)):
        timp.note(b, bt, 'G2', .5, clampv(w3(at(b, bt)) + dv))
roll(timp, 35, 1, 4, 'G2', 70, 96)
roll(timp, 36, 1, 3, 'G2', 92, 120)
boom.note(25, 1, 36, 2, 100)
boom.note(29, 1, 36, 2, 104)
tam.note(25, 1, 52, 4, 84)
for b, bt, r, d, v in ((25, 1, 'F#1', 3, 92), (29, 1, 'G1', 3, 96), (33, 1, 'G1', 1.5, 100), (35, 1, 'G1', 1, 104), (35, 3, 'G1', 1, 106)):
    piano.chord(b, bt, (P(r), P(r) + 12), d, v)
crash.note(25, 1, 49, 2, 88)
crash.note(29, 1, 49, 2, 96)
# the cut: one unison G, struck together and stopped
for part, p in ((vc_sp, 'G2'), (cb_sp, 'G1'), (vla_sp, 'G3'), (vln2_sp, 'G4'), (vln1_sp, 'G5')):
    part.note(36, 4, p, .25, 124)
for part, p in ((wh_a, 'G4'), (wh_b, 'G4'), (wt_a, 'G3'), (wt_b, 'G3'), (btb, 'G2'), (tuba, 'G1'), (tp1, 'G5'), (tp2, 'G4')):
    part.note(36, 4, p, .4, 122)
for part, key in ((taiko, 43), (bdrum, 36), (mbd, 49), (frames, 35), (tenors, 36), (snare, 38)):
    part.note(36, 4, key, .5, 124)
timp.note(36, 4, 'G2', .4, 122)
crash.note(36, 4, 57, .5, 112)
sub.note(36, 4, 'G1', .5, 110)
piano.chord(36, 4, ('G1', 'G2'), .4, 116)

# ================================================================ 5 breath (bar 37): nothing
# ================================================================ 6 coast (bars 38-45): the theme, E flat
B1 = range(38, 46)
t1 = ramp([[148, 112], [160, 108], [164, 114], [172, 112], [176, 106], [180, 116]])
theme(hn_a, THEME1, B1, t1)
theme(hn_b, THEME1, B1, lambda x: t1(x) - 2)
theme(vln1, THEME1, B1, lambda x: t1(x) - 2, shift=12)
theme(vln2, THEME1, B1, lambda x: t1(x) - 6)
theme(vla, THEME1, B1, lambda x: t1(x) - 8)
theme(fl, THEME1, B1, lambda x: t1(x) - 6, shift=12)
theme(ob, THEME1, B1, lambda x: t1(x) - 6, shift=12)
theme(tp1, THEME1, (42, 43, 44), lambda x: t1(x) - 2)
# the long notes are answered: trumpets with a rising fourth out of three quick notes
FAN = [(2, .5), (2.5, .25), (2.75, .25)]
for b, (p1, p2, q1, q2, r1, r2) in {39: ('Bb4', 'G4', 'Eb5', 'Bb4', 'Eb5', 'G4'), 41: ('D5', 'Bb4', 'F5', 'D5', 'F5', 'D5'), 45: ('Bb4', 'G4', 'E5', 'C5', 'G5', 'E5')}.items():
    for bt, d in FAN:
        tp_st.chord(b, bt, (p1, p2), d, 108)
    tp1.note(b, 3, q1, .95, 108)
    tp2.note(b, 3, q2, .95, 106)
    tp1.note(b, 4, r1, .9, 112)
    tp2.note(b, 4, r2, .9, 108)
for b, x, y in ((42, 'C5', 'Ab4'), (43, 'Bb4', 'F4'), (44, 'F4', 'F4')):
    tp2.note(b, 1, x, 1.95, 104)
    tp2.note(b, 3, y, 1.95, 104)
# low brass: chords with a push where they can take one
LB1 = {38: ('Ab1', 'Ab2', 'Eb3', 'C4'), 39: ('Eb2', 'Bb2', 'G3', 'Bb3'), 40: ('C2', 'G2', 'Eb3', 'C4'), 41: ('D2', 'Bb2', 'F3', 'Bb3'),
       42: ('C2', 'Ab2', 'Eb3', 'Ab3'), 43: ('Db2', 'Bb2', 'F3', 'Bb3')}
for b, row in LB1.items():
    for part, p, dv in zip((tuba, btb, tb2, tb1), row, (0, 0, 0, 2)):
        if b in (39, 41):
            part.note(b, 1, p, 2.45, clampv(108 + dv))
            part.note(b, 3.5, p, .45, clampv(102 + dv))
            part.note(b, 4, p, .95, clampv(108 + dv))
        else:
            part.note(b, 1, p, 2.95, clampv(108 + dv))
            part.note(b, 4, p, .95, clampv(104 + dv))
for part, a, c in ((tuba, 'F2', 'Bb1'), (btb, 'C3', 'Bb2'), (tb2, 'Eb3', 'D3'), (tb1, 'Ab3', 'F3')):
    part.note(44, 1, a, 1.95, 108)
    part.note(44, 3, c, 1.95, 110)
for part, a, c in ((tuba, 'Eb2', 'C2'), (btb, 'Bb2', 'G2'), (tb2, 'Eb3', 'E3'), (tb1, 'G3', 'C4')):
    part.note(45, 1, a, 1.95, 108)
    part.note(45, 3, c, 1.95, 116)
BASS = {38: 'Ab1', 39: 'Eb2', 40: 'C2', 41: 'D2', 42: 'C2', 43: 'Db2', 46: 'F2', 47: 'E2', 48: 'D2', 49: 'C2', 50: 'Ab1', 51: 'Bb1', 52: 'C2', 53: 'C2'}
SUBP = {'C': 'C2', 'Db': 'Db2', 'D': 'D2', 'Eb': 'Eb2', 'E': 'E1', 'F': 'F1', 'G': 'G1', 'Ab': 'Ab1', 'A': 'A1', 'Bb': 'Bb1'}


def basses(bar, beat, p, beats, v=108):
    cb.note(bar, beat, p, beats, v)
    bn.note(bar, beat, P(p) + 12, beats, v - 4)
    sub.note(bar, beat, SUBP[p[:-1]], beats, 100)


for b, p in BASS.items():
    if b < 46:
        basses(b, 1, p, 3.4)
        basses(b, 4.5, p, .45, 100)
basses(44, 1, 'F1', 1.95)
basses(44, 3, 'Bb1', 1.95)
basses(45, 1, 'Eb2', 1.95)
basses(45, 3, 'C2', 1.95, 114)


# the roller keeps turning under the theme: cellos on the chord, violas in fours
def chord_roller(bar, sym, root, base, part=vc_sp, beat0=0, n=16):
    tones = sorted(p for p in range(root + 1, root + 26) if p % 12 in pcs(sym))
    x1, x2, x3 = [p for p in tones if p >= root + 5][:3]
    row = [root, root, x1, root, root, x2, root, root, x1, root, root, x3, x2, x1, x2, x1]
    for i in range(beat0, n):
        pos = at(bar) + i * .25
        v = base(pos) if callable(base) else base
        part.note(*place(pos), row[i], .25, clampv(v + (10 if i in HEADS else 3 if i in (2, 5, 8, 11) else -8)))


tv = ramp([[148, 104], [180, 108], [228, 112]])
for b, sym, root in ((38, 'Ab', 44), (39, 'Eb', 39), (40, 'Cm', 36), (41, 'Bb/D', 38), (42, 'Ab/C', 36), (43, 'Bbm/Db', 37)):
    chord_roller(b, sym, root, tv)
chord_roller(44, 'Fm7', 41, tv, n=8)
chord_roller(44, 'Bb', 46, tv, beat0=8)
chord_roller(45, 'Eb', 39, tv, n=8)
chord_roller(45, 'C', 36, tv, beat0=8)
for b, root in ((38, 32), (39, 39), (40, 36), (41, 38), (42, 36), (43, 37)):
    bass_heads(b, root, tv)
for b, root, hd in ((44, 29, (0, 3, 6)), (44, 34, (8, 11, 14)), (45, 39, (0, 3, 6)), (45, 36, (8, 11, 14))):
    bass_heads(b, root, tv, heads=hd)
VA1 = {38: ('Eb4', 'Ab4', 'C5'), 39: ('Eb4', 'G4', 'Bb4'), 40: ('Eb4', 'G4', 'C5'), 41: ('D4', 'F4', 'Bb4'), 42: ('Eb4', 'Ab4', 'C5'), 43: ('F4', 'Bb4', 'Db5')}
for b, (a, c, e) in VA1.items():
    fours(vla_sp, b, P(a), P(c), tv, lift=P(e))
for b, beat, a, c in ((44, 1, 'C4', 'F4'), (44, 3, 'D4', 'F4'), (45, 1, 'Eb4', 'G4'), (45, 3, 'E4', 'G4')):
    fours(vla_sp, b, P(a), P(c), tv, beats=2, beat=beat)

# ================================================================ 7 allfires (bars 46-57): the theme, C major
B2 = range(46, 58)
HITB = (54, 55, 56, 57)
t2 = ramp([[180, 118], [192, 114], [196, 116], [204, 122], [212, 116], [220, 120], [224, 124]])
theme(tp1, THEME2, (46, 47, 48, 49, 54, 55), t2)
line(tp1, 56, 1, [('E5', 1.5), ('A5', .5), ('G5', 1), ('G5', 1)], t2, 'theme_h', length=.95)
tp1.note(57, 1, 'G5', .9, 124, phrase='theme_h')
theme(vln1, THEME2, B2, lambda x: t2(x) - 2)
theme(vln2, THEME2, (46, 47, 48, 49) + HITB, lambda x: t2(x) - 4)
theme(vln2, THEME2, (50, 51), lambda x: t2(x) - 4, shift=-12)
vln2.note(52, 1, 'G5', 7, 116, phrase='theme_f')
theme(fl, THEME2, (46, 47, 48, 49) + HITB, lambda x: t2(x) - 4, shift=12)
theme(fl, THEME2, (50, 51, 52), lambda x: t2(x) - 4)
theme(picc, THEME2, (46, 47, 48, 49) + HITB, lambda x: t2(x) - 8, shift=12)
theme(picc, THEME2, (50, 51, 52), lambda x: t2(x) - 6, shift=12)
theme(ob, THEME2, (46, 47, 48, 49) + HITB, lambda x: t2(x) - 4)
theme(ob, THEME2, (50, 51, 52), lambda x: t2(x) - 4)
for part, dv in ((hn_a, 0), (hn_b, -2)):
    theme(part, THEME2, (46, 47, 48, 49, 50, 51), lambda x: t2(x) + dv, shift=-12)
    part.note(52, 1, 'E5' if part is hn_a else 'C5', 3.9, clampv(120 + dv), phrase='theme_f')
    line(part, 53, 1, [('G4', 1.5), ('C5', .5), ('E5' if part is hn_a else 'C5', 1.75)], 116 + dv, 'theme_f2', length=.97)
    theme(part, THEME2, HITB, lambda x: t2(x) + dv, shift=-12)
theme(glock, THEME2, (46, 47, 48, 49) + HITB, lambda x: 96, shift=12)
theme(glock, THEME2, (50, 51, 52), lambda x: 92)
for b, bt, p, v in ((46, 1, 'C5', 100), (47, 1, 'G4', 92), (48, 1, 'D5', 100), (49, 1, 'C5', 92), (50, 1, 'C5', 104), (51, 1, 'D5', 104), (52, 1, 'C5', 112), (52, 1, 'E5', 104), (54, 1, 'C5', 104), (57, 1, 'C5', 112)):
    bells.note(b, bt, p, 2 if b < 57 else 1, v)
# trumpets while the violins take the top: the three quick notes as a fanfare on the two borrowed chords, then on C
for b, (p1, p2) in {50: ('Eb5', 'C5'), 51: ('F5', 'D5')}.items():
    tp1.note(b, 1, p1, 1.4, 114)
    tp2.note(b, 1, p2, 1.4, 110)
    for bt, d in ((2.5, .25), (2.75, .25), (3, .5), (3.5, .25), (3.75, .25)):
        tp_st.chord(b, bt, (p1, p2), d, 112)
    tp1.note(b, 4, p1, .9, 114)
    tp2.note(b, 4, p2, .9, 110)
tp1.note(52, 1, 'G5', 2.4, 120)
tp2.note(52, 1, 'E5', 2.4, 114)
for b, steps in ((52, ((3.5, .25), (3.75, .25))), (53, ((1.5, .25), (1.75, .25), (2, .5), (2.5, .25), (2.75, .25)))):
    for bt, d in steps:
        tp_st.chord(b, bt, ('G5', 'E5'), d, 112)
tp1.note(52, 4, 'G5', .9, 114)
tp2.note(52, 4, 'E5', .9, 110)
tp1.note(53, 3, 'G5', 1.9, 116)
tp2.note(53, 3, 'E5', 1.9, 112)
line(tp2, 46, 1, [('A4', 2), ('C5', 2), ('E5', 3.5)], 112, length=.96)
line(tp2, 48, 1, [('Bb4', 2), ('D5', 2), ('F5', 3.5)], 112, length=.96)
line(tp2, 54, 1, [('A4', 1.5), ('C5', .5), ('C5', 1), ('F5', 1), ('E5', 3), (None, 1), ('C5', 1.5), ('F5', .5), ('D5', 1), ('D5', 1), ('E5', 1)], 116, length=.95)
for b in (47, 49):
    for bt, d in ((2, .5), (2.5, .25), (2.75, .25)):
        tb_st.chord(b, bt, {47: ('G3', 'C4'), 49: ('A3', 'C4')}[b], d, 112)
# trombones and low brass
LB2 = {46: ('F2', 'F1', 'C3', 'A3'), 47: ('E2', 'C3', 'G3', 'C4'), 48: ('D2', 'Bb2', 'F3', 'D4'), 49: ('C2', 'C3', 'F3', 'A3'),
       50: ('Ab1', 'Ab2', 'Eb3', 'C4'), 51: ('Bb1', 'Bb2', 'F3', 'D4')}
for b, row in LB2.items():
    for part, p, dv in zip((tuba, btb, tb2, tb1), row, (0, 0, 0, 2)):
        if b in (47, 49):
            if part in (tb1, tb2):
                part.note(b, 1, p, .95, 112)
                part.note(b, 3, p, 1.95, 110)
            else:
                part.note(b, 1, p, 3.9, 112)
        else:
            part.note(b, 1, p, 2.95, clampv(112 + dv))
            part.note(b, 4, p, .95, clampv(108 + dv))
for part, dv in ((tb1, 2), (tb2, 0)):
    line(part, 52, 1, [('C4', 1.5), ('F4', .5), ('E4', 1), ('A4', 1), ('G4', 3.5)], 116 + dv, 'tbn_motif', length=.97)
line(btb, 52, 1, [('C3', 4), ('G2', 3.5)], 114, length=.97)
line(tuba, 52, 1, [('C2', 4), ('C2', 3.5)], 114, length=.97)
for part, seq in ((tb1, ('A3', 'A3', 'A3', 'C4', 'C4', 'C4', 'C4', 'D4', 'B3', 'C4')), (tb2, ('F3', 'F3', 'E3', 'F3', 'G3', 'A3', 'A3', 'G3', 'F3', 'E3')),
                  (btb, ('C3', 'C3', 'C3', 'C3', 'C3', 'E3', 'C3', 'D3', 'D3', 'G2')), (tuba, ('F2', 'F2', 'A1', 'F2', 'E2', 'A1', 'F2', 'G1', 'G1', 'C2'))):
    line(part, 54, 1, list(zip(seq[:5], (1.5, .5, 1, 1, 3))), ramp([[212, 114], [220, 118]]), length=.94)
    line(part, 56, 1, list(zip(seq[5:], (1.5, .5, 1, 1, 1))), ramp([[220, 118], [224, 124]]), length=.94)
for b, p in BASS.items():
    if b >= 46:
        basses(b, 1, p, 3.4, 112)
        basses(b, 4.5, p, .45, 104)
for b, seq in {54: (('F2', 1.5), ('F2', .5), ('A1', 1), ('F2', 1)), 55: (('E2', 3),), 56: (('A1', 1.5), ('F2', .5), ('G1', 1), ('G1', 1)), 57: (('C2', 1),)}.items():
    bt = 1
    for p, d in seq:
        basses(b, bt, p, round(d * .94, 4), 114)
        bt += d
# cellos: the theme's third octave, and a running answer under the held notes
theme(vc, THEME2, (46, 48, 50, 51) + HITB, lambda x: t2(x) - 6, shift=-24)
theme(vla, THEME2, (46, 48, 50, 51) + HITB, lambda x: t2(x) - 8, shift=-12)
for part, v in ((vc, 112), (vla, 110)):
    line(part, 47, 1, [('C4', 1), ('E4', .5), ('G4', .5), ('C5', 1), ('Bb4', .5), ('A4', .5)], v, 'answer_1')
    line(part, 49, 1, [('C4', 1), ('F4', .5), ('A4', .5), ('C5', 1), ('A4', .5), ('Bb4', .5)], v, 'answer_2')
line(vc, 52, 1, [('C3', 1.5), ('F3', .5), ('E3', 1), ('A3', 1), ('G3', 3.5)], 112, 'answer_3')
line(vla, 52, 1, [('C4', 4), ('E4', 3.5)], 108, 'answer_3')
for b, sym, root in ((46, 'F', 41), (47, 'C/E', 40), (48, 'Bb/D', 38), (49, 'F/C', 48), (50, 'Ab', 44), (51, 'Bb', 46), (52, 'C', 36), (53, 'C', 36)):
    chord_roller(b, sym, root, tv)
for b, root in ((46, 29), (47, 28), (48, 38), (49, 36), (50, 32), (51, 34), (52, 36), (53, 36)):
    bass_heads(b, root, tv)
VA2 = {46: ('C4', 'F4', 'A4'), 47: ('C4', 'E4', 'G4'), 48: ('D4', 'F4', 'Bb4'), 49: ('C4', 'F4', 'A4'), 50: ('Eb4', 'Ab4', 'C5'), 51: ('F4', 'Bb4', 'D5'), 52: ('E4', 'G4', 'C5'), 53: ('E4', 'G4', 'C5')}
for b, (a, c, e) in VA2.items():
    fours(vla_sp, b, P(a), P(c), tv, lift=P(e))
for b, (a, c, e) in {50: ('Eb4', 'Ab4', 'C5'), 51: ('F4', 'Bb4', 'D5'), 52: ('G4', 'C5', 'E5'), 53: ('G4', 'C5', 'E5')}.items():
    fours(vln2_sp, b, P(a), P(c), tv, lift=P(e))
# strokes under the last hits: every string section short, with the drums
HITS = ((54, 1, 'F', ('F2', 'C3', 'F3', 'A3', 'C4')), (54, 2.5, 'F', ('F2', 'C3', 'F3', 'A3', 'F4')), (54, 3, 'Am', ('A2', 'E3', 'A3', 'C4', 'E4')), (54, 4, 'F', ('F2', 'C3', 'F3', 'C4', 'F4')),
        (55, 1, 'C', ('E2', 'C3', 'G3', 'C4', 'G4')), (56, 1, 'Am', ('A2', 'E3', 'A3', 'C4', 'E4')), (56, 2.5, 'F', ('F2', 'C3', 'A3', 'C4', 'F4')),
        (56, 3, 'G', ('G2', 'D3', 'G3', 'B3', 'D4')), (56, 4, 'G7', ('G2', 'D3', 'F3', 'B3', 'D4')), (57, 1, 'C', ('C2', 'G2', 'E3', 'C4', 'G4')))
for b, bt, sym, ps in HITS:
    v = 118 if b < 57 else 124
    vc_sp.chord(b, bt, ps[:2], .25, v)
    vla_sp.chord(b, bt, ps[2:4], .25, v - 4)
    vln2_sp.note(b, bt, ps[4], .25, v - 4)
    cb_sp.note(b, bt, 28 if (b, bt) == (55, 1) else {'F': 29, 'C': 36, 'Am': 33, 'G': 31, 'G7': 31}[sym], .25, v)
    piano.chord(b, bt, (P(ps[0]) - 12, P(ps[0])), {1: .9, 2.5: .45, 3: .9, 4: .9}[bt] if b < 57 else 1.2, v - 2)
    for part, key, dv in ((taiko, 43, 0), (bdrum, 36, 0), (mbd, 49, -4), (frames, 44, -4), (tenors, 36, -6), (snare, 38, -10)):
        part.note(b, bt, key, .5, clampv(v + dv))
    brs.chord(b, bt, ps[1:4], (2.8 if b == 55 else .45 if bt == 2.5 else 1.4 if (bt == 1 and b != 57) else .9), 112)

# harmony beds of the theme: voices, brass chords, clarinets
late = [(b, bt, s, d) for b, bt, s, d in song.changes() if 38 <= b <= 57]
syms = [s for _, _, s, _ in late]
pads = voice_lead(syms, voices=4, low=57, high=79)
beds = voice_lead(syms, voices=3, low=48, high=64)
for (b, bt, s, d), vo, vb in zip(late, pads, beds):
    d = 1.0 if b == 57 else d
    if b < 54:
        cl.note(b, bt, vb[-1], round(d * .96, 4), 104)


def tied(part, seq, v, trim):
    """Chords with their common tones held over the change (at most two bars a note) and one new inner voice half a beat late."""
    held = {}
    for (b, bt, s, d), vo in seq:
        pos = at(b, bt)
        for p in list(held):
            on, end, vel = held[p]
            if p not in vo or pos - on >= 8:
                part.note(*place(on), p, round(end - on - trim, 4), vel)
                del held[p]
        new = [p for p in sorted(vo) if p not in held]
        for p in vo:
            if p in held:
                held[p] = (held[p][0], pos + d, held[p][2])
            else:
                late_in = .5 if (len(new) < len(vo) and d >= 3 and p == new[0]) else 0
                held[p] = (pos + late_in, pos + d, v(pos) if callable(v) else v)
    for p, (on, end, vel) in held.items():
        part.note(*place(on), p, round(end - on - trim, 4), vel)


vch = ramp([[148, 96], [180, 104], [224, 110]])
tied(choir, [(c, vo) for c, vo in zip(late, pads) if c[0] < 57], lambda x: int(vch(x)), .05)
choir.chord(57, 1, pads[-1], .95, 112)
tied(brs, [(c, vo) for c, vo in zip(late, beds) if c[0] < 54], 100, .1)
for b, bt, p, d in ((54, 1, 'C4', 1.9), (54, 3, 'E4', .95), (54, 4, 'F4', .95), (55, 1, 'E4', 2.9), (56, 1, 'E4', 1.4), (56, 2.5, 'F4', .45), (56, 3, 'D4', 1.9), (57, 1, 'E4', .9)):
    cl.note(b, bt, p, d, 110)
# drums of the theme
for b in range(38, 54):
    odd = b % 2 == 1
    last = b in (45, 51, 53)
    hits(taiko, b, ('X.....x.X...x.x.' if not odd else 'X.....x.X..x..xx') if not last else 'X..x..X.X.xxXxXX', 43, tv)
    hits(taiko, b, '....x.......x...' if not last else '....x..x.x.x.x.x', 55, tv, ring=.75)
    hits(mbd, b, 'x...x.x.x...x.x.' if not odd else 'x...x.x.x..x..xx', 49, tv, ring=1)
    hits(bdrum, b, 'X.......X.......' if not odd else 'X.......X.....x.', 36, tv, ring=2)
    hits(snare, b, ('....x.......x.oo' if not odd else '....x..o....x.xx') if not last else '....x.oox.xxxxxX', 38, ramp([[148, 98], [216, 110]]), ring=.25)
    for i, key in enumerate(TEN):
        pos = at(b) + i * .25
        tenors.note(*place(pos), key, .25, clampv(tv(pos) - 14 + (14 if i in HEADS else -14)))
    if b >= 46:
        hits(frames, b, 'oxoxoxoxoxoxoxox', 37, tv, ring=.5)
    hits(frames, b, 'X.....X.X.....X.', 44, tv, ring=1)
    hits(metal, b, '....x.......x...' if b >= 46 else '............x...', 79 if b >= 46 else 78, 96, ring=1)
TIMP = {38: ('Ab2', 'Eb3'), 39: ('Eb2', 'Bb2'), 40: ('C3', 'G2'), 41: ('D2', 'F2'), 42: ('C3', 'Ab2'), 43: ('Db3', 'F2'), 44: ('F2', 'Bb2'),
        46: ('F2', 'C3'), 47: ('E2', 'G2'), 48: ('D2', 'F2'), 49: ('C3', 'F2'), 50: ('Ab2', 'Eb3'), 51: ('Bb2', 'F2'), 52: ('C3', 'G2'), 53: ('C3', 'G2')}
for b, (a, c) in TIMP.items():
    for bt, p, dv in ((1, a, 6), (2.5, a, -10), (3, c, 0), (4.5, c, -8)):
        timp.note(b, bt, p, .5, clampv(tv(at(b, bt)) + dv))
timp.note(45, 1, 'Eb2', 1, 112)
roll(timp, 45, 3, 2, 'C3', 84, 118)
for b, bt, p in ((54, 1, 'F2'), (54, 2.5, 'F2'), (54, 3, 'A2'), (54, 4, 'F2'), (56, 1, 'A2'), (56, 2.5, 'F2'), (56, 3, 'G2'), (57, 1, 'C3')):
    timp.note(b, bt, p, .45, 118 if b < 57 else 124)
timp.note(55, 1, 'E2', .5, 116)
roll(timp, 55, 2, 3, 'G2', 70, 110)
roll(timp, 56, 4, 1, 'G2', 100, 122)
# bar 55, under the held G: the drums alone answer
for i, c in enumerate('..x.xxX.x.xXxXXX'):
    if c != '.':
        pos = at(55) + i * .25
        taiko.note(*place(pos), 43 if i % 4 == 2 else 55, .25, clampv(104 + i + STEP[c] / 2))
        tenors.note(*place(pos), (36, 48, 60, 72)[i % 4], .25, clampv(98 + i))
        if i > 7:
            mbd.note(*place(pos), 61, .25, clampv(96 + i))
hits(snare, 55, '........o.oxxxxX', 38, 104, ring=.25)
for b in (38, 40, 42, 44, 46, 48, 50, 52, 54):
    crash.note(b, 1, 49, 2, 116 if b in (38, 46, 52) else 104)
for b, bt, v in ((45, 3, 104), (51, 1, 104), (56, 1, 108), (57, 1, 122)):
    crash.note(b, bt, 49, 2, v)
crash.note(57, 1, 57, 1, 118)
tam.note(38, 1, 52, 4, 104)
tam.note(46, 1, 50, 4, 100)
tam.note(52, 1, 52, 4, 108)
for b, v in ((38, 118), (46, 116), (52, 118), (57, 124)):
    boom.note(b, 1, 36, 2, v)
PNO = {38: 'Ab1', 39: 'Eb1', 40: 'C1', 41: 'D1', 42: 'C1', 43: 'Db1', 44: 'F1', 45: 'Eb1', 46: 'F1', 47: 'E1', 48: 'D1', 49: 'C1', 50: 'Ab1', 51: 'Bb1', 52: 'C1', 53: 'C1'}
for b, r in PNO.items():
    piano.chord(b, 1, (P(r), P(r) + 12), 1.9 if b in (44, 45) else 3.5, 106)
    if b in (44, 45):
        r2 = P({44: 'Bb1', 45: 'C1'}[b])
        piano.chord(b, 3, (r2, r2 + 12), 1.9, 106)
for b, row in {45: ('C4', 'E4', 'G4', 'C5', 'E5', 'G5', 'C6', 'E6'), 51: ('Bb3', 'D4', 'F4', 'Bb4', 'D5', 'F5', 'Bb5', 'D6')}.items():
    for i, p in enumerate(row):
        harp.note(b, 3 + i * .25, p, .25, 100 + i)
# cymbal swells: each begins as long before its downbeat as its take needs to its peak (3.7 s, 7.3 s, 1.2 s)
for key, target, bpm, sec, v in ((29, at(9), 84, 3.7, 62), (29, at(17), 92, 3.7, 78), (29, at(25), 96, 3.7, 88), (30, at(36, 4), 100, 7.3, 104),
                                 (29, at(46), 92, 3.7, 104), (29, at(52), 92, 3.7, 104), (27, at(57), 80, 1.2, 104)):
    pos = round((target - sec * bpm / 60) * 8) / 8
    swell.note(*place(pos), key, 4, v)

# ---------------------------------------------------------------- cymbals and gongs are damped by hand at the two stops
CUT, END = at(36, 4), at(57, 1)
for part in (crash, swell, tam, boom, bells, glock):
    part.track['mix']['automation'] = [[0, 0], [CUT + .35, 0], [CUT + 1.0, -60], [at(38) - .2, -60], [at(38) - .1, 0], [END + 1.2, 0], [END + 3.2, -60]]

for part, pts in ((wh_a, [[0, -1], [64, -1], [80, 2.5], [96, 1], [119, 1], [120, 2.5], [132, 2.5], [136, -1]]), (wh_b, [[0, -1], [64, -1], [80, 2], [96, 1], [132, 1], [136, -1]]), (tp1, [[0, 0], [132, 0], [136, -1], [146, -1], [147, 0]]),
                  (btb, [[0, -2], [146, -2], [147, 0.5]]), (tuba, [[0, -2], [146, -2], [147, 0.5]]), (brs, [[0, -2], [146, -2], [147, 0]]), (timp, [[0, -1], [146, -1], [147, 1.5]])):
    part.track['mix']['automation'] = pts
# what carries the weight steps back in the waves and forward at the theme
for part in (taiko, mbd, bdrum, frames, tenors, snare):
    part.track['mix']['automation'] = [[0, -2], [64, -2], [68, -0.5], [96, -1], [104, -2], [146, -2], [147, 1.5]]
# the violins carry the top alone in bars 50-53
vln1.track['mix']['automation'] = [[0, 0], [195, 0], [196, 2.5], [211, 2.5], [212, 0]]

# the low strings are what a wave is made of: forward in waves 1 and 2, the held upper strings and the sub behind them
for part, pts in ((vc_sp, [[0, 3.5], [52, 3.5], [64, 2], [96, 1.5], [120, 0], [146, 0], [147, 1.5]]), (cb_sp, [[0, 3], [64, 2], [96, 1], [120, 0], [146, 0], [147, 1.5]]),
                  (sub, [[0, -2], [31.9, -2], [32, -3.5], [64, -2.5], [68, -0.5], [96, -1], [104, -2], [146, -2], [147, 1.5]]),
                  (vln2, [[0, -5], [146, -5], [147, 0]]), (vla, [[0, -3], [146, -3], [147, 0]])):
    part.track['mix']['automation'] = pts

# ---------------------------------------------------------------- dynamics written by hand where a swell runs through held notes
vln_tr.track['performance']['dynamics'] = [[0, 30], [16, 34], [28, 48], [32, 78], [64, 44], [80, 66], [96, 50], [128, 92], [143, 122]]
vla_tr.track['performance']['dynamics'] = [[0, 30], [8, 34], [16, 44], [28, 52], [32, 78], [64, 44], [80, 66], [112, 66], [143, 120]]
brs.track['performance']['dynamics'] = [[0, 40], [56, 40], [64, 98], [80, 44], [96, 108], [96.1, 60], [112, 78], [112.1, 64], [128, 92], [140, 112], [143, 122],
                                        [148, 108], [180, 110], [204, 118], [224, 124]]

# ---------------------------------------------------------------- association, style, plan, mix
words = json.loads((FOLDER / 'association.json').read_text(encoding='utf-8'))
song.project['association'] = {
    'source': words['source'], 'seed': words['seed'], 'words': words['words'],
    'whole': "The night before a war, on a coast of brine marshes crossed by one long boardwalk. At the last motel on it everyone sleeps but the dishwasher, "
             "who stands out on the planks in a borrowed bathrobe and sees a single headlight far off in the blur of the mist: a rider's lamp, and it wobbles, and it "
             "zigzags, two lengths forward and one back, because the rider is tired. Behind the lamp the gravel begins to tick under something that does not zigzag: a "
             "war-engine as tall as a house, a steamroller of stone, coming straight on. The dishwasher rolls out a pickle barrel of lamp oil and lights the haystack by "
             "the inn. The next hill sees it and lights its own, and the next; each fire the engine answers by coming on faster. Then the wind drops and every light goes "
             "out. For one breath the coast is black. And then all the haystacks stand up in flame at once, and by that light the lamp turns out to have been the herald "
             "all along, and the engine stops.",
    'gives': [
        {'level': 'melody', 'what': 'the lamp: five notes that go two forward and one back (a fourth up, a step down, a fourth up, a step down); the theme is the same five pitches', 'where': 'motif bars 2-5, theme bars 38-57'},
        {'level': 'rhythm', 'what': 'the steamroller: sixteenths in the low strings that never stop, turning 3+3+3+3+2+2; the gravel: a shaker ticking before and under it', 'where': 'bars 2-36, and under the theme'},
        {'level': 'harmony', 'what': 'the motif is heard by three lights on one set of pitches: over C with D flat rubbing (lamp in the blur), over A flat and E flat (friend), straightened to E and A natural in C major (all fires)', 'where': 'bars 2-5, 38-39, 46-47'},
        {'level': 'form', 'what': 'haystack to haystack: three waves whose pedals climb C, E flat, F sharp, G; one black bar; then all at once', 'where': 'bars 9-37'},
        {'level': 'sounds', 'what': "the scullery's iron: brake drum and anvil among the drums; a glass harp for the far lamp", 'where': 'metal bars 12-53, glass bars 1-8'},
        {'level': 'mix', 'what': 'one narrow light in the middle distance that opens out fire by fire to both sides', 'where': 'the cello and air narrow and far in bars 1-8; violins facing each other, horns left against trombones right'},
    ]}
song.project['style'] = 'orchestral/cinematic'
song.project['plan'] = {
    'identity': 'Five notes that go two forward and one back, heard three ways: a lamp in the mist over a C that will not move, a heroic theme on the same pitches in E flat after a bar of silence, and the same line straightened into C major.',
    'high_point': {'section': 'allfires', 'means': "the theme's third light: C major, trumpets an octave above the horns, piccolo held back until here, the violins' E6 over flat VI, flat VII, I, the widest range and the only authentic cadence at the last hit"},
    'sections': [
        {'section': 'lantern', 'leads': [{'part': 'solo_cello', 'from': [2, 1], 'to': [4, 1]}, {'part': 'horn_mute', 'from': [4, 1], 'to': [6, 1]}, {'part': 'solo_cello', 'from': [6, 1], 'to': [9, 1]}],
         'feel': 'free', 'intensity': 0.1, 'differs': 'the motif alone, then answered'},
        {'section': 'wave1', 'leads': [{'part': 'vc_sp', 'from': [9, 1], 'to': [13, 1]}, {'part': 'call_a', 'from': [13, 1], 'to': [17, 1]}], 'dynamics': 'builds', 'feel': 'grid', 'intensity': 0.4,
         'differs': 'the roller starts; layers enter every two bars; horns glimpse the theme'},
        {'section': 'wave2', 'leads': [{'part': 'low_a', 'from': [19, 1], 'to': [21, 1]}, {'part': 'call_a', 'from': [21, 1], 'to': [25, 1]}], 'dynamics': 'builds', 'feel': 'grid', 'intensity': 0.6,
         'differs': 'a minor third higher, with violins and low brass'},
        {'section': 'wave3', 'leads': [{'part': 'call_a', 'from': [25, 1], 'to': [28, 1]}, {'part': 'tpt1', 'from': [28, 1], 'to': [29, 1]}, {'part': 'low_a', 'from': [29, 1], 'to': [31, 1]},
                                       {'part': 'call_a', 'from': [31, 1], 'to': [32, 1]}, {'part': 'tpt1', 'from': [32, 1], 'to': [33, 1]}, {'part': 'call_a', 'from': [33, 1], 'to': [34, 1]},
                                       {'part': 'tpt1', 'from': [34, 1], 'to': [37, 1]}],
         'dynamics': 'builds', 'feel': 'grid', 'intensity': 0.8, 'differs': 'the pedal leaves the tonic for the dominant; calls cross the stage and shorten to the cut'},
        {'section': 'breath', 'sounds': [], 'feel': 'grid', 'intensity': 0.0, 'differs': 'silence'},
        {'section': 'coast', 'leads': 'horn_a', 'answers': ['tpt1', 'tpt_st'], 'feel': 'grid', 'intensity': 0.95, 'differs': 'the theme, whole, on the deceptive chord'},
        {'section': 'allfires', 'leads': [{'part': 'tpt1', 'from': [46, 1], 'to': [50, 1]}, {'part': 'vln1', 'from': [50, 1], 'to': [54, 1]}, {'part': 'tpt1', 'from': [54, 1], 'to': [58, 1]}],
         'register': {'tpt1': 'higher'}, 'dynamics': 'louder', 'feel': 'grid', 'intensity': 1.0, 'differs': 'C major, an octave up, the piccolo and the running answers enter; ends on the hits'},
    ]}
song.project['mix'] = {'chain': 'bus', 'rules': 2, 'target_lufs': -14, 'dynamics': 'glue', 'c80_db': 8, 'mono_below_hz': 80}
song.project['brief'] = ('A trailer cue for an epic fantasy film, about two and a half minutes: full orchestra with cinematic percussion; quiet tense opening with a '
                         'recognisable motif; waves of drums and low strings; a breath of silence; a heroic theme of brass and strings, the widest statement; ends on its last hit.')

# ---------------------------------------------------------------- performance
OVER = {'solo_cello': {'timing_sd': 7}, 'taiko': {'timing_sd': 4, 'short_sd': 2.5}, 'mbd': {'timing_sd': 4, 'short_sd': 2.5}, 'frames': {'timing_sd': 4, 'short_sd': 2.5},
        'sub': None, 'air': None, 'boom': None, 'glass': None, 'swell': None, 'choir': {'spread': 4, 'timing_sd': 3}}
KEEP = FOLDER / 'song.json'
expression.apply(song.project, OVER, seed=SEED % (2 ** 31), drift='time', keep=str(KEEP) if os.environ.get('KEEP') and KEEP.is_file() else None)
for part in (vln1, vln2, vla, vc):
    part.track['performance']['dynamics'] = phrasing.dynamics(part.track, swell=7)
if (FOLDER / 'decisions.md').is_file():
    print('decisions', song.decisions_from('decisions.md'))
print(song.save(FOLDER / 'song.json'))
