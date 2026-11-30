"""Below the Bungalow: the composition script.  It writes song.json beside it: python compose.py

Every note of the piece is written here.  Bars and beats count from 1; a beat is a quarter note; s = a sixteenth step
(0-15) of a bar, so step s lies on beat 1 + s / 4.  MUSIC_SKILL_CONFIG names the renderer configuration."""
import os
import sys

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
from musiclib.builder import Song, pitch_of  # noqa: E402

FOLDER = Path(__file__).resolve().parent
TITLE = 'Below the Bungalow (Melodic House)'
song = Song(TITLE, bars=96, tempo=123, meter=(4, 4), tail_seconds=5, performance={'version': 2}, config=CONFIG)
SEED = blocks.seed(TITLE)

# ---------------------------------------------------------------- sections
song.section('intro', 8, intent='the cellar: kick, rim and the hook behind a low-pass; mixable')
song.section('floor', 8, intent='the floor opens: clap, hats, a sparse bass and the pad come in')
song.section('build1', 8, intent='up the cellar stairs: the bass out, the harmony climbs, then the kick out')
song.section('drop1', 16, intent='the first drop: rolling bass, hook, pad; stabs from its second half')
song.section('breakdown', 16, intent='upstairs: piano and pad chords alone; the dent is planed out near its end')
song.section('build2', 8, intent='the second climb, longer roll, the hook whittled down; the lead calls in the gap')
song.section('drop2', 24, intent='the larger drop: G sharp for G, marimba hocket, then the lead, then the high point')
song.section('outro', 8, intent='kick, hats, bass on B, the hook closing behind its low-pass; mixable')
FIRST = {'intro': 1, 'floor': 9, 'build1': 17, 'drop1': 25, 'breakdown': 41, 'build2': 57, 'drop2': 65, 'outro': 89}


def section(bar):
    return [k for k, v in FIRST.items() if v <= bar][-1]


def at(step):
    return 1 + step / 4


def B(bar, beat=1):
    """A place in beats from the piece's start."""
    return (bar - 1) * 4 + beat - 1


# ---------------------------------------------------------------- harmony: F sharp belongs to every chord
L1 = ['Bm9', 'Bm9', 'A6', 'Gmaj9', 'Gmaj9', 'Dadd9/F#', 'Em9', 'Em9']            # the stairs down, B A G F# E; 2+1+2+1+2 bars
L2 = ['Bm9', 'Bm9', 'A6', 'Eadd9/G#', 'Eadd9/G#', 'Gmaj9', 'Gmaj9', 'F#m7']      # the dent planed out: G sharp before G
BARS = {}
for b in range(1, 9):
    for c in (0, 8, 24, 32):
        BARS[c + b] = L1[b - 1]
    for c in (64, 72, 80):
        BARS[c + b] = L2[b - 1]
    BARS[88 + b] = 'Bm9'
UP1 = ['Em9', 'Em9', 'F#m7', 'F#m7', 'Gmaj9', 'Gmaj9', 'A6', 'A6']               # the stairs up
UP2 = ['E9', 'E9', 'F#m7', 'F#m7', 'Eadd9/G#', 'Eadd9/G#', 'A6', 'A6']           # up again, over G sharp
REST = ['Gmaj9', 'Gmaj9', 'Dadd9/F#', 'Em9', 'Bm7', 'Bm7', 'A6', 'F#m7',
        'Gmaj9', 'Gmaj9', 'F#m7', 'Em9', 'Eadd9/G#', 'Eadd9/G#', 'Gmaj9', 'F#7sus4']
for first, symbols in ((17, UP1), (41, REST), (57, UP2)):
    for i, sym in enumerate(symbols):
        BARS[first + i] = sym
prev = None
for b in range(1, 97):
    if BARS[b] != prev:
        song.harmony(b, 1, BARS[b])
        prev = BARS[b]
for b in (8, 16, 32, 40):          # the last half-bar of L1 turns to F sharp minor, which leads back to B
    song.harmony(b, 3, 'F#m7')
    BARS[b] = ('Em9', 'F#m7')


def chord(bar, step=0):
    sym = BARS[bar]
    return sym if isinstance(sym, str) else sym[0 if step < 8 else 1]


# ---------------------------------------------------------------- parts
SOUNDS = {'bass': {'preset': 'factory/basses/stable'}, 'pad': {'preset': 'inigo_kennedy/pads/deep_space_2'},
          'pluck': {'preset': 'rozzer/plucks/jp80x0_pluck'}, 'stab': {'preset': 'factory/polysynths/fun_with_feedback'},
          'lead': {'preset': 'inigo_kennedy/leads/simply_moving'}}
kick = song.part('kick', 'drums', engine='drum_synth', kit={'style': '909', 'tune': 2, 'decay': 0.75})
hats = song.part('hats', 'drums', engine='drum_synth', kit={'style': '909'})
clap = song.part('clap', 'drums', engine='drum_synth', kit={'style': '909'})
perc = song.part('perc', 'drums', engine='drum_synth', kit={'style': '808', 'tune': -3})
bass = song.part('bass', 'bass', engine='surge', surge=SOUNDS['bass'], keys=('E1', 'E3'))
pad = song.part('pad', 'harmony', engine='surge', surge=SOUNDS['pad'], keys=('D3', 'F#4'),
                # the mod wheel opens this patch's own filters: the pad's light, section by section
                performance={'cc_mode': 'linear', 'cc': [[0, 1, 6], [B(9), 1, 6], [B(17), 1, 30], [B(24, 3), 1, 112], [B(25), 1, 52], [B(33), 1, 60],
                                                         [B(41), 1, 84], [B(41, 2), 1, 30], [B(49), 1, 48], [B(53), 1, 96], [B(55), 1, 84], [B(57), 1, 40],
                                                         [B(64, 3), 1, 122], [B(65), 1, 74], [B(73), 1, 78], [B(81), 1, 92], [B(88), 1, 100], [B(89), 1, 60],
                                                         [380, 1, 4]]})
piano = song.part('piano', 'harmony', 'vcsl 0:0')
pluck = song.part('pluck', 'melody', engine='surge', surge=SOUNDS['pluck'], keys=('A3', 'E5'))
stab = song.part('stab', 'rhythm', engine='surge', surge=SOUNDS['stab'], keys=('A3', 'B4'))
marimba = song.part('marimba', 'countermelody', 'vcsl 0:12')
lead = song.part('lead', 'melody', engine='surge', surge=SOUNDS['lead'], keys=('A4', 'B5'))
riser = song.part('riser', 'effect', engine='noise')
impact = song.part('impact', 'effect', engine='noise')
fall = song.part('fall', 'effect', engine='synth', synth={'preset': 'downlifter'})

# ---------------------------------------------------------------- the hook: five strokes between three pegs, 3+3+4+3+3
CALL = [(0, 2), (3, 2), (6, 3), (10, 2), (13, 2)]          # (step, length in steps)
PEGS = {'Bm9': 'F#4 B4 A4 F#4 A4', 'A6': 'F#4 B4 A4 F#4 A4', 'Gmaj9': 'F#4 B4 A4 F#4 A4', 'Em9': 'F#4 B4 G4 F#4 G4',
        'Eadd9/G#': 'F#4 B4 G#4 F#4 G#4', 'F#m7': 'F#4 B4 A4 F#4 A4', 'E9': 'F#4 B4 G#4 F#4 G#4'}
CALL_V = [88, 102, 92, 76, 84]
ANSWER = {    # the answers: where the ball falls.  L1: the dent, G4, turns it down to F#4
    'a': [(0, 2, 'E4', 92), (3, 3, 'D4', 84), (6, 5, 'C#4', 80)],
    'dent': [(0, 2, 'G4', 98), (3, 3, 'F#4', 86), (6, 5, 'D4', 80)],
    'low': [(0, 2, 'E4', 90), (3, 3, 'D4', 82), (6, 5, 'A3', 80)],
    'turn': [(0, 2, 'E4', 88), (3, 2, 'G4', 96), (6, 3, 'F#4', 86), (10, 2, 'E4', 80), (14, 2, 'A4', 88)],
    'past': [(0, 2, 'G#4', 98), (3, 3, 'B4', 104), (6, 5, 'F#4', 86)],          # L2: past the dent, upward
    'past2': [(0, 2, 'G#4', 98), (3, 2, 'B4', 104), (6, 6, 'E5', 100)],
    'climb': [(0, 2, 'E4', 88), (3, 2, 'F#4', 92), (6, 3, 'A4', 98), (10, 2, 'C#5', 100), (13, 3, 'A4', 90)],
}


def call(bar, v=0, notes=5):
    tones = PEGS[chord(bar)].split()
    for i, (s, n) in enumerate(CALL[:notes]):
        pluck.note(bar, at(s), tones[i], n / 4 * .9, CALL_V[i] + v, phrase=f'call{bar}')


def answer(bar, kind, v=0):
    for s, n, p, vel in ANSWER[kind]:
        pluck.note(bar, at(s), p, n / 4 * .92, vel + v, phrase=f'answer{bar}')


def hook_l1(first, v=0, bars=range(1, 9)):
    for b in bars:
        if b % 2:
            call(first + b - 1, v)
        else:
            answer(first + b - 1, {2: 'a', 4: 'dent', 6: 'low', 8: 'turn'}[b], v)


hook_l1(1, -14, range(3, 9))            # the cellar: from bar 3 (3.9 s), behind the low-pass
hook_l1(9, -8)
# build 1: the call in every bar over the climbing chords, then shorter (whittled), then four notes around the gap
for bar, n in zip(range(17, 24), (5, 5, 5, 5, 4, 3, 3)):
    call(bar, -18 + (bar - 17) * 4, n)
for s, p, v in ((0, 'F#4', 98), (3, 'B4', 106), (10, 'E4', 98), (13, 'F#4', 108)):
    pluck.note(24, at(s), p, .42, v, phrase='gap24')
hook_l1(25, 0)
hook_l1(33, 2)
for bar in (35, 39):                    # drop 1, second half: a grace note under the next bar's answer
    pluck.note(bar, at(15), 'E4', .22, 78, phrase=f'call{bar}')
# build 2: whittled over eight bars, closer and closer: 5, 5, 4, 4, then threes, then twos, then one peg
for bar, n in zip(range(57, 61), (5, 5, 4, 4)):
    call(bar, -22 + (bar - 57) * 4, n)
for bar in (61, 62):                    # three notes in a running cycle of three sixteenths
    tones = PEGS[chord(bar)].split()[:3]
    for i, s in enumerate(range(0, 16, 3)):
        pluck.note(bar, at(s), tones[i % 3], .4, 84 + (bar - 61) * 6 + (6 if i % 3 == 1 else 0), phrase=f'whittle{bar}')
for s in range(0, 16, 2):               # two notes in eighths
    pluck.note(63, at(s), ('F#4', 'B4')[s // 2 % 2], .3, 88 + s // 2, phrase='whittle63')
for s in range(0, 8):                   # one peg in sixteenths, then the gap
    pluck.note(64, at(s), 'F#4', .2, 84 + 3 * s, phrase='whittle64')
# drop 2: three cycles over L2; the answer of its fourth bar goes past the dent
for k, first in enumerate((65, 73, 81)):
    for b in range(1, 9):
        bar = first + b - 1
        if b % 2:
            call(bar, 3 if k == 0 else 0)
            if k == 2 and b in (1, 5):
                pluck.note(bar, at(15), 'E4', .22, 80, phrase=f'call{bar}')
        else:
            answer(bar, {2: 'a', 4: 'past' if k < 2 else 'past2', 6: 'dent', 8: 'climb'}[b], 3 if k == 0 else 0)
# outro: the hook thins by two bars
call(89, -14)
answer(90, 'a', -14)
call(91, -18)
answer(92, 'a', -18)
call(93, -22, 4)
call(95, -26, 3)

# ---------------------------------------------------------------- kick
for bar in range(1, 97):
    if 21 <= bar <= 24 or 41 <= bar <= 64:
        continue
    beats = (1, 2, 3, 4)
    if bar in (32, 72, 80):
        beats = (1, 2, 3)               # the last beat of a phrase left open
    if bar == 40:
        beats = (1, 2)                  # the floor drops away into the breakdown
    for beat in beats:
        kick.note(bar, beat, 36, .5, (112 if beat == 1 else 108) - (10 if section(bar) in ('intro', 'outro') else 6 if section(bar) == 'build1' else 0))
for bar in (32, 80):
    kick.note(bar, at(14), 36, .25, 92)

# ---------------------------------------------------------------- hats: the off-beat open hat, sixteenths around it
for bar in range(1, 97):
    sec = section(bar)
    if sec == 'intro' and bar >= 5:
        for s in (2, 6, 10, 14):
            hats.note(bar, at(s), 42, .25, 76 if s in (6, 14) else 70)
    elif sec == 'floor':
        for s in (2, 6, 10, 14):
            hats.note(bar, at(s), 46 if bar >= 13 else 42, .25, 78)
        if bar >= 13:
            for s in (3, 7, 11, 15):
                hats.note(bar, at(s), 42, .25, 48 if s == 15 else 40)
    elif sec == 'build1' and bar < 21:
        for s in (2, 6, 10, 14):
            hats.note(bar, at(s), 42, .25, 62)
    elif sec == 'build1' and bar < 24:
        for s in range(0, 16, 2):
            hats.note(bar, at(s), 42, .25, 54 + (bar - 21) * 14 + (8 if s % 4 == 2 else 0))
    elif sec == 'build2' and 59 <= bar <= 63:
        for s in (range(2, 16, 4) if bar < 61 else range(0, 16, 2)):
            hats.note(bar, at(s), 42, .25, 44 + (bar - 59) * 8 + (6 if s % 4 else 0))
    elif sec in ('drop1', 'drop2'):
        for s in (2, 6, 10, 14):
            hats.note(bar, at(s), 46, .25, 96 if s in (6, 14) else 92)
        for s in ((3, 7, 11, 15) if bar < 33 else (0, 1, 3, 4, 5, 7, 8, 9, 11, 12, 13, 15)):
            hats.note(bar, at(s), 42, .25, (44 if s % 4 == 0 else 56 if s % 4 == 1 else 68) + (6 if s == 15 else 0))
        if bar >= 81:                   # the third cycle of drop 2: a ride on the beats, and on two off-beats
            for s, v in ((0, 62), (4, 60), (8, 62), (12, 60), (2, 52), (10, 52)):
                hats.note(bar, at(s), 51, .5, v)
    elif sec == 'outro':
        for s in (2, 6, 10, 14):
            hats.note(bar, at(s), 46 if bar < 93 else 42, .25, 72 - (bar - 89) * 2)
for bar, v in ((25, 92), (33, 70), (65, 100), (73, 78), (81, 92), (89, 74)):
    hats.note(bar, 1, 49, 2, v)

# ---------------------------------------------------------------- clap and the rolls
for bar in range(9, 95):
    if 21 <= bar <= 24 or 41 <= bar <= 64:
        continue
    for beat in (2, 4):
        if bar in (32, 40, 72, 80) and beat == 4:
            continue
        clap.note(bar, beat, 39, .5, 78 if bar >= 89 else 104 if bar >= 25 else 70 if bar >= 17 else 84)
        if 33 <= bar <= 40 or 65 <= bar <= 88:
            clap.note(bar, beat, 38, .5, 58 if bar < 65 else 70)
for bar, s, v in ((32, 13, 62), (32, 15, 74), (40, 13, 50), (72, 11, 56), (72, 14, 78), (80, 10, 60), (80, 13, 80), (88, 13, 70), (88, 15, 84)):
    clap.note(bar, at(s), 38, .25, v)            # the fills at the ends of phrases
for i, beat in enumerate((1, 2, 3, 4)):          # build 1: quarters, eighths, sixteenths, to the gap
    clap.note(21, beat, 38, .25, 52 + 4 * i)
    clap.note(22, beat, 38, .25, 68 + 3 * i)
for i in range(8):
    clap.note(23, 1 + i / 2, 38, .25, 76 + 2 * i)
for i in range(8):
    clap.note(24, 1 + i / 4, 38, .2, 88 + 4 * i)
for bar in (57, 58):                             # build 2: longer, from half notes to thirty-seconds
    clap.note(bar, 3, 39, .5, 60)
for bar in (59, 60):
    for i, beat in enumerate((1, 2, 3, 4)):
        clap.note(bar, beat, 38, .25, 42 + 3 * i + (bar - 59) * 8)
for bar in (61, 62):
    for i in range(8):
        clap.note(bar, 1 + i / 2, 38, .25, 58 + 2 * i + (bar - 61) * 8)
for i in range(16):
    clap.note(63, 1 + i / 4, 38, .2, 66 + 2 * i)
for i in range(16):
    clap.note(64, 1 + i / 8, 38, .1, 80 + 2 * i)

# ---------------------------------------------------------------- perc: rim pegs, shaker, and the boiler's sputter
for bar in range(1, 97):
    if bar in (24, 64) or 41 <= bar <= 60:
        continue
    for s in ((6, 13) if bar % 2 else (3, 10)):
        perc.note(bar, at(s), 37, .2, 62 if bar >= 89 else 62 + (bar - 17) * 4 if 17 <= bar <= 24 else 84 if 25 <= bar <= 88 else 72)
    if 9 <= bar <= 40 or 65 <= bar <= 94:
        for s in (1, 5, 9, 13):
            perc.note(bar, at(s), 70, .25, (76 if s in (5, 13) else 66) - (14 if not (25 <= bar <= 40 or 65 <= bar <= 88) else 0))
for bar in (8, 16, 20, 36, 68, 76, 84, 92):      # a dying run of thirty-seconds
    for i in range(6):
        perc.note(bar, at(13 + i / 2), 37, .1, 74 - 8 * i)
for bar in (40, 72, 88):
    for s, v in ((8, 72), (8.5, 60), (9, 48), (11, 70), (11.5, 56), (12, 44), (14, 66), (14.5, 50)):
        perc.note(bar, at(s), 37, .1, v)

# ---------------------------------------------------------------- bass: never on the kick
TONES = {'Bm9': (35, 42), 'Bm7': (35, 42), 'A6': (33, 40), 'Gmaj9': (31, 38), 'Dadd9/F#': (30, 38), 'Em9': (28, 35), 'F#m7': (30, 37),
         'Eadd9/G#': (32, 40), 'E9': (28, 35)}              # the root, and another low chord tone over it


def approach(bar):
    """The step into the next bar's root: from above when the stairs go down, from below when up; the second tone where it stays."""
    now, nxt = TONES[chord(bar, 15)][0], TONES[chord(bar + 1)][0]
    if nxt == now:
        return TONES[chord(bar, 15)][1]
    sharp = any('G#' in str(BARS[b]) for b in (bar, bar + 1))
    scale = {11, 1, 2, 4, 6, 8 if sharp else 7, 9}
    k = nxt + (1 if nxt < now else -1)
    while k % 12 not in scale:
        k += 1 if nxt < now else -1
    return max(k, 28)


# (step, r root, o root an octave up, f the second tone, n the approach; velocity): 2, 3, 6, 7 ... lie between the kicks
ROLL_A = [(2, 'r', 100), (3, 'r', 78), (6, 'r', 92), (7, 'o', 80), (9, 'r', 68), (10, 'r', 96), (11, 'f', 74), (14, 'r', 100), (15, 'o', 76)]
ROLL_B = [(2, 'r', 100), (3, 'o', 78), (5, 'r', 68), (6, 'r', 92), (9, 'r', 68), (10, 'r', 96), (11, 'r', 76), (13, 'f', 72), (14, 'r', 98), (15, 'n', 84)]
ROLL_C = [(1, 'r', 64), (2, 'r', 100), (3, 'o', 80), (6, 'r', 94), (7, 'r', 70), (9, 'o', 72), (10, 'r', 96), (11, 'f', 76), (13, 'o', 62),
          (14, 'r', 102), (15, 'f', 80)]
ROLL_D = [(1, 'r', 64), (2, 'r', 100), (3, 'r', 72), (5, 'o', 66), (6, 'r', 94), (7, 'f', 74), (10, 'r', 98), (11, 'o', 80), (13, 'r', 62),
          (14, 'f', 98), (15, 'n', 88)]
SPARSE = [(2, 'r', 92), (3, 'r', 64), (6, 'r', 80), (10, 'r', 90), (14, 'r', 94)]


def roll(bar, pattern, v=0):
    steps = {s for s, _, _ in pattern}
    for s, what, vel in pattern:
        r, f = TONES[chord(bar, s)]
        k = {'r': r, 'o': r + 12, 'f': f}[what] if what != 'n' else approach(bar)
        bass.note(bar, at(s), k, .25 if s + 1 in steps or s == 15 else .4, vel + v, gate=.9)


for bar in range(9, 17):
    roll(bar, SPARSE if bar < 13 else ROLL_A if bar % 2 else [x for x in ROLL_B if x[0] != 5], -6)
for bar in range(25, 41):
    roll(bar, [x for x in ROLL_B if x[0] < 8] if bar == 40 else ROLL_A if bar % 2 else ROLL_B)
for bar in range(65, 89):
    roll(bar, ROLL_C if bar % 2 else ROLL_B if bar < 73 else ROLL_D)
for bar in range(89, 95):
    roll(bar, ROLL_A if bar < 91 else SPARSE, -(bar - 89) * 3)

# ---------------------------------------------------------------- pad: the bookmark (F#4) is held while the voices under it move
merged = []                                             # (beat of the piece, symbol, beats) under the pad, from bar 9
for bar in range(9, 97):
    for off, sym in ([(0, BARS[bar])] if isinstance(BARS[bar], str) else [(0, BARS[bar][0]), (2, BARS[bar][1])]):
        n = 4 if isinstance(BARS[bar], str) else 2
        if merged and merged[-1][1] == sym and bar not in FIRST.values():
            merged[-1][2] += n
        else:
            merged.append([B(bar) + off, sym, n])
# three voices under the held F#4, each a step or a third from the last: no semitone between them, the ninth of B minor over D
VOICES = {'Bm9': ['D3', 'A3', 'C#4'], 'A6': ['E3', 'A3', 'C#4'], 'Gmaj9': ['D3', 'A3', 'B3'], 'Dadd9/F#': ['E3', 'A3', 'D4'],
          'Em9': ['G3', 'B3', 'D4'], 'Bm7': ['F#3', 'A3', 'D4'], 'F#m7': ['E3', 'A3', 'C#4'], 'Eadd9/G#': ['E3', 'G#3', 'B3'], 'E9': ['G#3', 'B3', 'D4'],
          'F#7sus4': ['E3', 'B3', 'C#4']}
PADV = {'floor': 52, 'build1': 62, 'drop1': 74, 'breakdown': 64, 'build2': 70, 'drop2': 80, 'outro': 60}
GAP = (B(24, 3), B(64, 3))                              # the gaps before the drops are empty
for start, sym, beats in merged:
    bar = int(start // 4) + 1
    sec, end = section(bar), start + beats
    for g in GAP:
        if start < g < end:
            end = g
    for i, p in enumerate(VOICES[sym]):
        late = (0, .5, 1)[i] if beats >= 4 and sec in ('breakdown', 'build1', 'build2') else 0   # the voices do not change together
        pad.note(bar, 1 + start % 4 + late, p, end - start - late, PADV[sec] + i)
for bar, n in ((9, 8), (17, 7.5), (25, 8), (33, 8), (41, 8), (49, 8), (57, 7.5), (65, 8), (73, 8), (81, 8), (89, 8)):
    pad.note(bar, 1, 'F#4', n * 4, PADV[section(bar)] - 2, phrase='bookmark')


# ---------------------------------------------------------------- piano: the breakdown, the hook slow on top of the chords
TOUCH = 16


def ch(bar, beat, notes, beats, v):
    """Notes low to high; the top one is the line."""
    for i, p in enumerate(notes):
        piano.note(bar, beat, p, beats, v + TOUCH + (8 if i == len(notes) - 1 else -2 * (len(notes) - 2 - i)))


def lh(bar, notes, v):
    for i, p in enumerate(notes):
        piano.note(bar, 1, p, 4, v + TOUCH - 4 - 4 * i)


lh(41, ['G2', 'D3'], 50)
ch(41, 1, ['B3', 'D4', 'F#4'], 2.4, 52)
ch(41, 3.5, ['D4', 'F#4', 'B4'], 1.5, 58)
lh(42, ['G2', 'D3'], 46)
ch(42, 1, ['B3', 'D4', 'A4'], 2.4, 56)
ch(42, 3.5, ['A3', 'D4', 'F#4'], 1.5, 50)
lh(43, ['F#2', 'F#3'], 50)
ch(43, 1, ['A3', 'D4', 'E4'], 2, 52)
ch(43, 3, ['A3', 'D4', 'F#4'], 2, 54)
lh(44, ['E2', 'B2'], 50)
ch(44, 1, ['B3', 'D4'], 1.5, 46)        # the dent: G4 a short accent into F#4
piano.note(44, 1, 'G4', .5, 66 + TOUCH)
piano.note(44, 1.5, 'F#4', 1, 58 + TOUCH)
ch(44, 2.5, ['B3', 'D4', 'B4'], 1.5, 54)
ch(44, 4, ['G3', 'D4'], 1, 46)
lh(45, ['B1', 'F#2'], 52)
ch(45, 1, ['A3', 'D4', 'F#4'], 2.4, 54)
ch(45, 3.5, ['D4', 'F#4', 'B4'], 1.5, 60)
lh(46, ['B2', 'F#3'], 48)
ch(46, 1, ['D4', 'F#4', 'A4'], 2.4, 58)
ch(46, 3.5, ['A3', 'D4', 'F#4'], 1.5, 52)
lh(47, ['A2', 'E3'], 50)
ch(47, 1, ['F#3', 'A3', 'C#4', 'E4'], 2.4, 54)
ch(47, 3.5, ['F#3', 'A3', 'C#4'], 1.5, 48)
lh(48, ['F#2', 'C#3'], 50)
ch(48, 1, ['E3', 'A3', 'C#4'], 2, 50)
ch(48, 3, ['A3', 'C#4', 'E4'], 1.5, 54)
piano.note(48, 4.5, 'E4', .5, 56 + TOUCH)
# bars 49-56: the same hand, broken: the top notes lie on 3+3+2 eighths, the hook's threes stretched
FLOW = {49: (['G2', 'D3'], ['B3', 'D4'], ['F#4', 'B4', 'A4']), 50: (['G2', 'D3'], ['A3', 'D4'], ['F#4', 'A4', 'D5']),
        51: (['F#2', 'C#3'], ['A3', 'C#4'], ['E4', 'A4', 'C#5']), 52: (['E2', 'B2'], ['B3', 'D4'], ['B4', 'F#4', 'D5']),
        53: (['G#2', 'E3'], ['B3', 'E4'], ['G#4', 'B4', 'E5']), 54: (['G#2', 'E3'], ['B3', 'E4'], ['F#4', 'G#4', 'B4']),
        55: (['G2', 'D3'], ['B3', 'D4'], ['A4', 'F#4', 'D4'])}
for bar, (low, inner, tops) in FLOW.items():
    v = 52 + (bar - 49) * 2 if bar < 54 else 60 - (bar - 54) * 6
    lh(bar, low, v - 2)
    for start, n, top in ((0, 3, tops[0]), (3, 3, tops[1]), (6, 2, tops[2])):
        piano.note(bar, 1 + start / 2, top, n / 2, v + 10 + TOUCH)
        for j in range(1, n):
            p = inner[(j - 1) % 2]
            if pitch_of(p) != pitch_of(top):
                piano.note(bar, 1 + (start + j) / 2, p, .5, v - 8 + TOUCH)
lh(56, ['F#2', 'C#3'], 48)
ch(56, 1, ['B3', 'C#4', 'E4', 'F#4'], 3.5, 50)
# build 2: the piano climbs with the bass line and leaves at bar 61
for bar, low, notes, v in ((57, ['E2', 'B2'], ['D4', 'F#4', 'G#4'], 52), (58, ['E2', 'B2'], ['D4', 'F#4', 'B4'], 56),
                           (59, ['F#2', 'C#3'], ['E4', 'A4', 'C#5'], 60), (60, ['F#2', 'C#3'], ['C#4', 'E4', 'A4'], 56)):
    lh(bar, low, v - 4)
    ch(bar, 1, notes, 1.4, v)
    ch(bar, 2.5, notes[:-1], 1, v - 10)
    ch(bar, 4, notes, .9, v - 6)

# ---------------------------------------------------------------- stab: completes the answer's rhythm (steps 10 and 13)
STAB = {'Bm9': ['A3', 'C#4', 'F#4'], 'A6': ['A3', 'C#4', 'E4'], 'Gmaj9': ['A3', 'B3', 'D4', 'F#4'], 'Dadd9/F#': ['A3', 'D4', 'E4'],
        'Em9': ['B3', 'D4', 'F#4'], 'F#m7': ['A3', 'C#4', 'E4'], 'Eadd9/G#': ['B3', 'E4', 'G#4']}
for bar in list(range(33, 41)) + list(range(65, 89)):
    if bar % 2 == 0:
        hits = ((10, 84),) if bar == 40 else ((10, 88), (13, 78)) if bar < 40 else ((10, 90), (13, 80))
    else:
        hits = ((14, 70),) if bar >= 65 else ()
    for s, v in hits:                                    # step 14 is a push: the next bar's chord, early
        notes = STAB[chord(bar + 1) if s == 14 else chord(bar, s)]
        stab.chord(bar, at(s), notes[:-1], .3, v)
        stab.note(bar, at(s), notes[-1], .7 if s == 10 and len(hits) > 1 else .3, v)     # the top voice rings into the second stroke

# ---------------------------------------------------------------- marimba, drop 2: the hook's pegs scrambled into its gaps
GAPS = (2, 5, 8, 12, 15)
PINS = {'Bm9': ['D5', 'F#5', 'C#5', 'D5', 'F#5'], 'A6': ['C#5', 'E5', 'A4', 'C#5', 'E5'], 'Eadd9/G#': ['E5', 'G#5', 'B4', 'E5', 'G#5'],
        'Gmaj9': ['D5', 'F#5', 'A4', 'D5', 'F#5'], 'F#m7': ['C#5', 'E5', 'A4', 'C#5', 'E5']}
for bar in range(65, 89):
    gaps = GAPS[:3] if bar in (72, 80) else (8, 12, 15) if bar < 73 and bar % 2 == 0 else GAPS
    turn = (bar // 2 + bar % 2) % 3
    for i, s in enumerate(gaps):
        marimba.note(bar, at(s), PINS[chord(bar)][(i + turn) % 5], .5 if s in (5, 12) else .25, 84 + (12 if s in (5, 12) else 0) + (6 if bar >= 81 else 0))

# ---------------------------------------------------------------- lead: the rooster, alone in the gap before drop 2, then from bar 72
LEAD = [(64, 3, 'A4', .5, 84), (64, 3.5, 'C#5', .5, 90), (64, 4, 'E5', .5, 98), (64, 4.5, 'F#5', .5, 106),
        (72, 3, 'A4', .5, 80), (72, 3.5, 'C#5', .5, 84), (72, 4, 'E5', .5, 92), (72, 4.5, 'F#5', 2.5, 102),
        (73, 3, 'E5', 1, 92), (73, 4, 'D5', .5, 86), (73, 4.5, 'C#5', 2.5, 94),
        (74, 3, 'B4', .5, 84), (74, 3.5, 'E5', .5, 88), (74, 4, 'F#5', .5, 94), (74, 4.5, 'E5', 2.5, 96),
        (75, 3, 'C#5', 1, 86), (75, 4, 'E5', .5, 92), (75, 4.5, 'G#5', 3, 106),
        (76, 3.5, 'F#5', 1, 94), (76, 4.5, 'E5', 2, 92),
        (77, 3, 'E5', .5, 84), (77, 3.5, 'F#5', .5, 88), (77, 4, 'G#5', .5, 94), (77, 4.5, 'A5', 2, 104),
        (78, 2.5, 'F#5', 1, 94), (78, 3.5, 'D5', 1.5, 88),
        (79, 2.5, 'F#5', 1.5, 92), (79, 4, 'D5', .5, 86), (79, 4.5, 'C#5', 2.5, 94),
        (80, 3, 'C#5', .5, 86), (80, 3.5, 'E5', .5, 92), (80, 4, 'F#5', .5, 98), (80, 4.5, 'A5', 2.5, 108),
        (81, 3, 'F#5', 1, 96), (81, 4, 'E5', .5, 90), (81, 4.5, 'F#5', 2.5, 100),
        (82, 3, 'B4', .5, 88), (82, 3.5, 'E5', .5, 92), (82, 4, 'F#5', .5, 98), (82, 4.5, 'A5', 2.5, 108),
        (83, 3, 'E5', .5, 94), (83, 3.5, 'F#5', .5, 100), (83, 4, 'A5', .5, 106), (83, 4.5, 'B5', 3.5, 118),
        (84, 4, 'G#5', 1.5, 102),
        (85, 1.5, 'F#5', 1, 94), (85, 2.5, 'E5', 1.5, 90), (85, 4, 'F#5', .5, 96), (85, 4.5, 'A5', 2.5, 106),
        (86, 3, 'F#5', 1, 96), (86, 4, 'D5', .5, 90), (86, 4.5, 'F#5', 2.5, 98),
        (87, 3, 'D5', 1, 88), (87, 4, 'B4', .5, 84), (87, 4.5, 'C#5', 2.5, 90),
        (88, 3, 'E5', .5, 84), (88, 3.5, 'F#5', 1.5, 88)]
for bar, beat, p, n, v in LEAD:
    lead.note(bar, beat, p, n, v, gate=.98, phrase='crow' if bar == 64 else f'lead{(bar - 72 + (1 if beat >= 3 else 0)) // 4}')

# ---------------------------------------------------------------- noise: the rises end at the gaps, the impacts open the drops
riser.note(21, 1, 60, 14, 100, articulation='rise')
riser.note(57, 1, 60, 30, 112, articulation='rise')
impact.note(25, 1, 36, 2, 100, articulation='impact')
impact.note(65, 1, 36, 2, 118, articulation='impact')
for bar, n, v in ((25, 3.5, 70), (41, 4, 84), (65, 3.5, 84), (89, 4, 64)):
    fall.note(bar, 1, 60, n, v)


# ---------------------------------------------------------------- mix
def duck(depth, release):
    return {'by': 'kick', 'keys': [36], 'depth_db': depth, 'attack_ms': 2, 'hold_ms': 20, 'release_ms': release}


def lines(*points):
    return [[B(*p) if isinstance(p, tuple) else p, db] for p, db in points]


MIX = {
    'kick': {'level_dbfs': -15, 'reverb_db': None, 'highpass': 30, 'saturate': .2,
             'automation': lines((0, -3), ((9, 1), -3), ((9, 1.5), -2.2), ((24, 1), -2.2), ((24, 4), -.6), ((40, 4), -.6), ((64, 4), 0), ((88, 4), 0), ((89, 1), -1.5), (384, -2.5))},
    'hats': {'level_dbfs': -31, 'reverb_db': -26, 'highpass': 3000, 'lowpass': 15000, 'width': .9, 'pan': .06,
             'automation': lines((0, 0), ((32, 4), 0), ((33, 1), -1), ((64, 1), -1), ((65, 1), -1.5), ((80, 4), -1.5), ((81, 1), -2.5),
                                 ((88, 4), -2.5), ((89, 1), 0))},
    'clap': {'level_dbfs': -24.5, 'reverb_db': -15, 'highpass': 160, 'space': 'plate',
             'automation': lines((0, -1), ((20, 4), -1), ((21, 1), -3), ((24, 3), -3), ((25, 1), -.5), ((40, 4), -.5), ((57, 1), -3), ((64, 3), -5),
                                 ((65, 1), .5))},
    'perc': {'level_dbfs': -31, 'reverb_db': -18, 'highpass': 400, 'move': {'type': 'swing', 'beats': 6, 'width': .55},
             'effects': [{'type': 'bitcrush', 'bits': 8, 'downsample': 3, 'mix': .35}]},
    'bass': {'level_dbfs': -18, 'reverb_db': None, 'highpass': 28, 'saturate': .3, 'duck': duck(8, 170),
             'automation': lines((0, -3), ((16, 4), -2.5), ((25, 1), -.7), ((40, 4), -.7), ((65, 1), 0), ((88, 4), 0), ((89, 1), -2), ((95, 1), -3.5))},
    'pad': {'level_dbfs': -25, 'reverb_db': -18, 'highpass': 120, 'duck': duck(9, 400), 'eq': [{'type': 'high_shelf', 'hz': 900, 'db': 5, 'q': .7}],
            'automation': lines((0, 0), ((24, 3), 0), ((25, 1), .8), ((40, 4), .8), ((41, 1), -3), ((49, 1), -2), ((54, 1), 0), ((57, 1), -.5), ((65, 1), .5), ((80, 4), .5),
                                ((81, 1), 1.8), ((88, 4), 1.8), ((89, 1), 0)),
            'filter_sweep': {'type': 'lowpass', 'resonance': .1,
                             'points': [[0, 450], [B(9), 450], [B(17), 1200], [B(24, 3), 7000], [B(25), 3600], [B(41), 5000], [B(41, 2), 1800],
                                        [B(49), 2600], [B(53), 7000], [B(56, 4), 2400], [B(64, 3), 9000], [B(65), 6000], [B(81), 9000],
                                        [B(89), 5000], [384, 350]]}},
    'piano': {'level_dbfs': -20, 'reverb_db': -15, 'highpass': 30, 'width': .85,
              'compressor': {'threshold_db': -18, 'ratio': 2.5, 'attack_ms': 8, 'release_ms': 160}, 'eq': [{'type': 'high_shelf', 'hz': 1800, 'db': 6, 'q': .7}, [300, -2.5]]},
    'pluck': {'level_dbfs': -20, 'reverb_db': -18, 'highpass': 110, 'duck': duck(2.5, 150),
              'automation': lines((0, -3), ((9, 1), -3), ((17, 1), -2.5), ((23, 1), -.5), ((24, 1), -1), ((25, 1), 0), ((60, 4), -1), ((64, 3), -2), ((65, 1), 1), ((72, 4), 1),
                                  ((73, 1), -2), ((88, 4), -2), ((89, 1), -1.5), (384, -3)),
              'delay': {'beats': .75, 'feedback': .34, 'send_db': -10.5, 'ping_pong': True, 'highpass': 400, 'lowpass': 8000},
              'filter_sweep': {'type': 'lowpass', 'resonance': .25,
                               'points': [[0, 800], [B(3), 800], [B(9), 1500], [B(17), 2400], [B(24), 9000], [B(25), 8000], [B(41), 10000],
                                          [B(57), 700], [B(64), 11000], [B(65), 12000], [B(89), 9000], [B(96), 500]]}},
    'stab': {'level_dbfs': -24, 'reverb_db': -18, 'highpass': 180, 'duck': duck(5, 200), 'pan': .25,
             'delay': {'beats': .5, 'feedback': .25, 'send_db': -16, 'ping_pong': True, 'highpass': 400, 'lowpass': 6000}},
    'marimba': {'level_dbfs': -22.5, 'reverb_db': -17, 'highpass': 200, 'pan': -.32, 'width': .6, 'duck': duck(2.5, 150),
                'eq': [{'type': 'high_shelf', 'hz': 2000, 'db': 3, 'q': .7}], 'automation': lines((0, 0), ((72, 4), 0), ((73, 1), .5), ((80, 4), .5), ((81, 1), 1.2)),
                'delay': {'beats': .75, 'feedback': .25, 'send_db': -18, 'ping_pong': True, 'highpass': 500, 'lowpass': 8000}},
    'lead': {'level_dbfs': -17.5, 'reverb_db': -16, 'highpass': 200, 'duck': duck(2.5, 200), 'eq': [{'type': 'high_shelf', 'hz': 2200, 'db': 4, 'q': .7}],
             'automation': lines((0, -4.5), ((65, 2), -4.5), ((66, 1), 0), ((80, 2), 0), ((80, 4), 1.2)),
             'delay': {'beats': .75, 'feedback': .35, 'send_db': -15, 'ping_pong': True, 'highpass': 400, 'lowpass': 7500}},
    'riser': {'level_dbfs': -17, 'level_mode': 'peak', 'reverb_db': -20, 'highpass': 300},
    'impact': {'level_dbfs': -10, 'level_mode': 'peak', 'reverb_db': -22},
    'fall': {'level_dbfs': -17, 'level_mode': 'peak', 'reverb_db': -18, 'highpass': 250},
}
for t in song.project['tracks']:
    t['mix'] = {**t['mix'], **MIX[t['id']]}
song.project['mix'].update({'loudness': 'loud', 'target_lufs': -9, 'mono_below_hz': 120})

# ---------------------------------------------------------------- style, the piece's words, plan
song.project['brief'] = ('Melodic house, about three minutes at 123 BPM: a warm pad, a rolling bass against a four-on-the-floor kick, '
                         'a plucked hook of a few notes in the first fifteen seconds, two builds, two drops, the second larger and changed, '
                         'and a quiet breakdown between them where the chords come forward.')
song.project['style'] = 'electronic/house'
words = json.loads((FOLDER / 'association.json').read_text(encoding='utf-8'))
song.project['association'] = {
    'source': words['source'], 'seed': words['seed'], 'words': words['words'],
    'whole': 'In the cellar of a bungalow someone has whittled a pinball table out of the frame of an old sofa and levelled it on a crate of '
             'broccoli; the boiler beside it sputters. Each ball bounces between the same few pegs, and a dent in the board turns it down to the '
             'same place every time. On the wall hangs a crossword whose words all cross on one letter, a bookmark in its page. In the middle of '
             'the night the players climb to the sitting room, to the piano beside the gap where the sofa stood, and the scrambled answer comes '
             "right. At the rooster's call they go down again: the dent has been planed out, and the ball runs past it, higher than it has been "
             'all night.',
    'gives': [
        {'level': 'melody', 'what': 'the hook is a ball between three pegs (F sharp, B, A); the dent, G natural, turns it down to F sharp, and in the '
                                    'second drop G sharp lets it go up', 'where': 'pluck, bars 28, 68, 76, 84'},
        {'level': 'harmony', 'what': 'the crossword: F sharp belongs to every chord, and the pad holds it (the bookmark) while the voices under it '
                                     'move; the bass goes down the cellar stairs B A G F# E in the drops and up them in the builds; the dent planed '
                                     'out is E major over G sharp for G major', 'where': 'all chords; bars 25-40, 65-88'},
        {'level': 'form', 'what': 'cellar, stairs up, floor, sitting room, rooster, floor again', 'where': 'the eight sections'},
        {'level': 'rhythm', 'what': 'the pinball rhythm 3+3+4+3+3; the hook whittled note by note in the builds; the boiler sputters in dying '
                                    'thirty-seconds at phrase ends', 'where': 'pluck, perc'},
        {'level': 'sounds', 'what': 'whittled wood is the marimba, its pegs the hook scrambled into its own gaps; the sitting room is an acoustic '
                                    'piano among synthesizers', 'where': 'bars 41-60, 65-88'},
        {'level': 'mix', 'what': 'the cellar is heard through a low-pass that opens as the stairs are climbed', 'where': 'pluck and pad, bars 1-24'}]}
D1 = ['kick', 'hats', 'clap', 'perc', 'bass', 'pad', 'pluck', 'stab', 'impact', 'fall']
song.project['plan'] = {
    'identity': 'A three-peg plucked hook over a bass that walks down the cellar stairs, F sharp in every chord; one note, G, turned to G sharp, '
                'makes the second drop another place.',
    'high_point': {'section': 'drop2', 'means': 'its third cycle (bars 81-88): every layer, and the lead reaches B5, the highest melody note, over '
                                                'E major on G sharp in bar 84'},
    'sections': [
        {'section': 'intro', 'sounds': ['kick', 'hats', 'perc', 'pluck'], 'leads': 'pluck', 'intensity': .25},
        {'section': 'floor', 'sounds': ['kick', 'hats', 'clap', 'perc', 'bass', 'pad', 'pluck'], 'leads': 'pluck', 'intensity': .45,
         'differs': 'the bass, the pad and the clap come in; the low-pass opens'},
        {'section': 'build1', 'sounds': ['kick', 'hats', 'clap', 'perc', 'pad', 'pluck', 'riser'], 'leads': 'pluck', 'intensity': .5,
         'harmony': 'slower', 'dynamics': 'builds', 'differs': 'the bass is out and the chords climb; the kick goes for its last four bars'},
        {'section': 'drop1', 'sounds': D1, 'leads': 'pluck', 'intensity': .8, 'dynamics': 'louder',
         'differs': 'kick and rolling bass back on the downbeat; the stairs down'},
        {'section': 'breakdown', 'sounds': ['piano', 'pad', 'fall'], 'leads': 'piano', 'intensity': .2, 'dynamics': 'softer',
         'differs': 'no drums and no bass: piano and pad, the hook slow on top of the chords'},
        {'section': 'build2', 'sounds': ['piano', 'pad', 'pluck', 'hats', 'clap', 'perc', 'riser', 'lead'], 'leads': 'pluck', 'intensity': .5,
         'dynamics': 'builds', 'differs': 'no kick at all; the hook is whittled from five notes to one; the lead calls alone in the gap'},
        {'section': 'drop2', 'sounds': D1 + ['marimba', 'lead'],
         'leads': [{'part': 'pluck', 'from': [65, 1], 'to': [72, 3]}, {'part': 'lead', 'from': [72, 3], 'to': [89, 1]}],
         'intensity': 1, 'dynamics': 'louder',
         'differs': 'eight bars longer, G sharp for G in the harmony and the hook, the marimba in its gaps, then the lead above'},
        {'section': 'outro', 'sounds': ['kick', 'hats', 'clap', 'perc', 'bass', 'pad', 'pluck', 'fall'], 'leads': 'pluck', 'intensity': .35,
         'harmony': 'slower', 'dynamics': 'softer', 'differs': 'one chord, the layers leave by twos'}]}

# ---------------------------------------------------------------- performance: machines on the grid, a player at the piano and the marimba
expression.apply(song.project, {
    'kick': None, 'clap': None, 'riser': None, 'impact': None, 'fall': None, 'stab': {'timing_sd': 1, 'short_sd': .5},
    'hats': {'timing_sd': 1, 'short_sd': .5}, 'perc': {'timing_sd': 1.5, 'short_sd': .8},
    'bass': {'timing_sd': 1, 'short_sd': .5, 'feel': 0, 'arch': 0}, 'pad': {'timing_sd': 0, 'short_sd': 0, 'spread': 0, 'lead': 0},
    'pluck': {'timing_sd': 1.5, 'short_sd': .8, 'arch': 4}, 'lead': {'timing_sd': 3, 'short_sd': 1},
    'marimba': {'timing_sd': 3, 'short_sd': 1.5}, 'piano': {'lead': 8}}, SEED, drift='time')
if (FOLDER / 'decisions.md').is_file():
    song.decisions_from(FOLDER / 'decisions.md')
print(song.save(FOLDER / 'song.json'))
