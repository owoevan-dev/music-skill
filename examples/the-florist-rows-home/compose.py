"""The composition script of "The Florist Rows Home": it writes song.json beside it (python compose.py).
Every note is written below, by hand, chorus by chorus; helpers only place, voice and phrase what is written."""
import os
import sys

HERE = {os.path.normcase(os.path.realpath(d)) for d in (os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.realpath(__file__)))}
sys.path[:] = [p for p in sys.path if os.path.normcase(os.path.realpath(p or os.curdir)) not in HERE]
import json  # noqa: E402
import math  # noqa: E402
from pathlib import Path  # noqa: E402

ROOT = Path(__file__).resolve().parent
# Edited for this repository: the skill's scripts are found from this file's place, or on PYTHONPATH, and MUSIC_SKILL_CONFIG names the configuration
# with the sound banks (the agent's own lines named folders of the machine it ran on).
SKILL = next((p for d in Path(__file__).resolve().parents for p in (d / 'skills' / 'music-production' / 'scripts', d / 'music-production' / 'scripts') if p.is_dir()), None)
if SKILL:
    sys.path.insert(0, str(SKILL))
CONFIG = os.environ.get('MUSIC_SKILL_CONFIG')
from musiclib import blocks, expression  # noqa: E402
from musiclib.builder import Song, pitch_of  # noqa: E402
from musiclib.played import Clock, onset_seconds  # noqa: E402

TITLE = 'The Florist Rows Home'
TEMPO = 118
song = Song(TITLE, bars=74, tempo=TEMPO, meter=(4, 4), tail_seconds=3, performance={'version': 2}, config=CONFIG)
song.section('intro', 4, intent='the pour and the oars: brushes and the bass rowing in two, then pushed piano chords')
song.section('head', 16, intent='the tune on the saxophone, the bass in two, walking only for the zigzag bridge')
song.section('piano_solo', 16, intent='piano in front over a walking bass; sparse, then the winch, then the sag quoted')
song.section('sax_solo', 16, intent='saxophone over the changes from its low register to the high point, answered by piano and bass')
song.section('head_out', 16, intent='the tune again, the piano filling its gaps; the last cadence turned aside')
song.section('tag', 6, intent='the flywheel: the closing line twice more, the bass halving its pace, the last sag, the tonic')
I, H, P, S, O, T = 0, 4, 20, 36, 52, 68      # bars before each section

# ------------------------------------------------------------------ harmony: the tune's sixteen bars
CHORUS = [['Eb6/9'], ['Db9'], ['Gm9', 'Gb13'], ['Fm9', 'E9'],
          ['Eb6/9'], ['Db9'], ['Gm7b5', 'C7b9'], ['Fm9', 'Bb13'],
          ['Abm9'], ['Db13'], ['Gbmaj9'], ['B9', 'Bb9sus4'],
          ['Eb6/9'], ['Db9'], ['Fm9', 'Bb13'], ['Eb6/9', 'Bb9sus4']]


def changes(bar0, bars):
    for k, chords in enumerate(bars, 1):
        for j, symbol in enumerate(chords):
            song.harmony(bar0 + k, 1 + 2 * j, symbol)


changes(I, [['Eb6/9'], ['Db9'], ['Gm9', 'Gb13'], ['Fm9', 'Bb9sus4']])
for start in (H, P, S):
    changes(start, CHORUS)
changes(O, CHORUS[:15] + [['Gm9', 'C7b9']])
changes(T, [['Fm9', 'Bb13'], ['Gm9', 'Gb13'], ['Fm9', 'E9'], ['Eb6/9'], ['Db9'], ['Eb6/9']])

# ------------------------------------------------------------------ parts
ROOM = {'space': 'room'}
sax = song.part('sax', 'melody', 'vcsl_winds 0:66', keys=('F3', 'E5'),
                mix={'level_dbfs': -19, 'pan': .04, 'width': .2, 'highpass': 90, 'reverb_db': -8,
                     'eq': [[480, -1.5], {'type': 'high_shelf', 'hz': 4500, 'db': 2}], **ROOM})
piano_rh = song.part('piano_rh', 'melody', 'vcsl 0:0', keys=('F4', 'Eb6'),
                     mix={'level_dbfs': -20.2, 'pan': -.18, 'width': .75, 'highpass': 150, 'reverb_db': -10, 'eq': [[400, -1], [3200, 1.5]], **ROOM})
piano = song.part('piano', 'harmony', 'vcsl 0:0', keys=('C3', 'C6'),
                  mix={'level_dbfs': -27.2, 'pan': -.18, 'width': .75, 'highpass': 65, 'reverb_db': -10, 'eq': [[400, -1.5]], **ROOM})
bass = song.part('bass', 'bass', 'bass_sneaky 0:32', keys=('E1', 'Eb3'),
                 mix={'level_dbfs': -22.6, 'pan': 0, 'highpass': 24, 'reverb_db': -19.5, 'eq': [[800, 2]], **ROOM})
kit = song.part('kit', 'drums', 'default 128:40',
                mix={'level_dbfs': -29.5, 'pan': .12, 'highpass': 30, 'reverb_db': -12, **ROOM})

# swing: brushes and bass together; the piano a little later and straighter, the saxophone most of all
RATIO, SAX_RATIO = .75, .69
bass.track['performance']['swing'] = {'ratio': RATIO}
kit.track['performance']['swing'] = {'ratio': RATIO}
piano.track['performance']['swing'] = {'ratio': .73}
piano_rh.track['performance']['swing'] = {'ratio': .71}
sax.track['performance']['swing'] = {'ratio': SAX_RATIO}


def events(text):
    """'1 Bb4 1.5; 2.5 G4 .5' -> [(beat, [pitches], beats, flag)].  A flag after the length: ' short, > accent,
    ~ slurred into the next, ^ tongued before the next, _ a phrase's last note."""
    out = []
    for item in filter(None, (x.strip() for x in text.split(';'))):
        word = item.split()
        out.append((float(word[0]), word[1].split('+'), float(word[2]), word[3] if len(word) > 3 else ''))
    return out


def lines(bar0, bars):
    """{bar: text} -> [(bar, beat, pitches, beats, flag)] in order, bars counted from `bar0` (0 is the bar before)."""
    return sorted(((bar0 + k, *e) for k, text in bars.items() for e in events(text)), key=lambda x: (x[0], x[1]))


# ------------------------------------------------------------------ the tune (saxophone)
# the oar stroke: a short pickup, a leap up a sixth, a long note that sags by a half step; the bridge is the zigzag
HEAD = {
    0: '4 Eb4 .5; 4.5 C5 2.5',
    1: '3 Bb4 .5 ~; 3.5 C5 1.5 ~',
    2: '1 B4 1.5 ~; 2.5 Bb4 .5 ~; 3 Ab4 1; 4 F4 .5; 4.5 Bb4 2.5 _',
    3: '4 Db4 .5; 4.5 Ab4 2.5 _',
    4: '4 E4 .5; 4.5 C5 2.5',
    5: '3 Bb4 .5 ~; 3.5 C5 1.5 ~',
    6: '1 B4 1.5 ~; 2.5 Bb4 .5 ~; 3 Ab4 .5 ^; 3.5 Bb4 .5 ~; 4 F4 .5 ^; 4.5 Bb4 2',
    7: '2.5 Ab4 .5 ~; 3 G4 .5 ^; 3.5 E4 .5 ~; 4 G4 .5 ^; 4.5 Ab4 2',
    8: '2.5 G4 .5 ~; 3 F4 1.5 _',
    9: '1.5 Eb4 .5 ~; 2 Gb4 .5 ^; 2.5 F4 .5 ~; 3 Ab4 .5 ^; 3.5 Gb4 .5 ~; 4 Bb4 .5 ^; 4.5 B4 2 >',
    10: '2.5 Ab4 .5 ~; 3 B4 .5 ^; 3.5 Bb4 .5 ~; 4 B4 .5 ^; 4.5 Db5 2.5 >',
    11: '3 Bb4 .5 ^; 3.5 Ab4 1.5 _',
    12: '1.5 Gb4 .5 ~; 2 A4 .5 ^; 2.5 B4 .5 ~; 3 Bb4 .5 _; 4 Eb4 .5; 4.5 C5 2.5',
    13: '3 Bb4 .5 ~; 3.5 C5 1.5 ~',
    14: '1 B4 1.5 ~; 2.5 Bb4 .5 ~; 3 Ab4 .5 _; 4 F4 .5; 4.5 Ab4 1.5',
    15: '2 G4 .5 ^; 2.5 Ab4 .5 ~; 3 G4 1; 4 F4 .5; 4.5 Eb4 2.5 _',
}
HEAD_OUT = {
    **HEAD,
    1: '3 Bb4 .25 ~; 3.25 C5 .25 ~; 3.5 Bb4 .5 ~; 4 C5 1 ~',
    2: '1 B4 1.5 ~; 2.5 Bb4 .5 ~; 3 Ab4 .5 ^; 3.5 Gb4 .5 ~; 4 F4 .5; 4.5 Bb4 2.5 _',
    5: '3 Bb4 .5 ~; 3.5 C5 .5 ~; 4 Bb4 .5 ~; 4.5 C5 .5 ~',
    6: '1 B4 2 ~; 3 Ab4 .5 ^; 3.5 Bb4 .5 ~; 4 F4 .5 ^; 4.5 Bb4 2',
    8: '2.5 G4 .5 ~; 3 F4 1 _',
    12: '1.5 Gb4 .5 ~; 2 A4 .5 ^; 2.5 Db5 .5 ~; 3 Bb4 .5 _; 4 Eb4 .5; 4.5 C5 2.5',
    13: '3 Bb4 .25 ~; 3.25 C5 .25 ~; 3.5 Bb4 .5 ~; 4 C5 1 ~',
    15: '2 G4 .5 ^; 2.5 Ab4 .5 ~; 3 G4 1; 4 F4 .5 ~; 4.5 D4 2.5 _',           # the cadence turned: to the third degree's chord
}
TAG = {
    0: '4 G4 .5 ~; 4.5 Ab4 1.5',                                                # the last bar of the head
    1: '2 G4 .5 ^; 2.5 Ab4 .5 ~; 3 G4 1; 4 F4 .5; 4.5 Bb4 2.5 _',               # the second turn
    2: '4 Db4 .5; 4.5 Ab4 2.5',                                                 # the third, from the tune's own third bar
    3: '3 Gb4 1; 4 Ab4 .5 ~; 4.5 Eb4 2 _',                                      # the tonic at last
    4: '3 Eb4 .5 ^; 3.5 C5 1.5 ~',                                              # the oar once more
    5: '1 B4 4 ~',                                                              # the sag
    6: '1 Bb4 3.5 _',
}
# ------------------------------------------------------------------ the saxophone's solo
SAX_SOLO = {
    0: '3.5 G3 .5; 4 Bb3 .5 ^; 4.5 C4 2',
    1: '2.5 Bb3 .5 ~; 3 C4 .5 ^; 3.5 Eb4 1.5 ~',
    2: '1 B3 1.5; 2.5 Ab3 .5 _',                                                # the sag, an octave down; the piano answers
    3: '1.5 D4 .5 ~; 2 F4 .5 ^; 2.5 A4 .5 ~; 3 Bb4 1; 4 Ab4 .5 ^; 4.5 G4 .5 ~',
    4: '1 Ab4 .5 ^; 1.5 F4 .5 ~; 2 C4 .5 ^; 2.5 Eb4 .5 ~; 3 D4 .5 ^; 3.5 F#4 .5 ~; 4 G#4 .5 ^; 4.5 B4 .5 ~',
    5: '1 Bb4 1.5 _; 3.5 Eb4 .5 ^; 4 C5 1 ~',
    6: '1 B4 .5 ^; 1.5 Bb4 .5 ~; 2 Ab4 .5 ^; 2.5 F4 .5 ~; 3 Eb4 1 _',           # the bass answers
    7: '1.5 Bb3 .5 ~; 2 Db4 .5 ^; 2.5 F4 .5 ~; 3 E4 .5 ^; 3.5 G4 .5 ~; 4 Bb4 .5 ^; 4.5 Db5 .5 ~',
    8: '1 C5 1; 2 Ab4 .5 ^; 2.5 G4 .5 ~; 3 F4 .5 _; 4 Ab4 .5 ^; 4.5 Bb4 .5 ~',            # a breath, then the climb
    9: '1 B4 1 >; 2 Ab4 .5 ^; 2.5 B4 .5 ~; 3 Bb4 .5 ^; 3.5 Db5 .5 ~; 4 B4 .5 ^; 4.5 Eb5 2 >',   # the zigzag, to the top
    10: '2.5 Db5 .5 ~; 3 B4 .5 ^; 3.5 Bb4 .5 ~; 4 Db5 .5 ^; 4.5 Eb5 .5 ~',
    11: '1 Db5 1.5 >; 2.5 Bb4 .5 ~; 3 Ab4 .5 ^; 3.5 F4 .5 _',                   # the piano answers
    12: '1.5 Gb4 .5 ~; 2 A4 .5 ^; 2.5 B4 .5 ~; 3 Bb4 1 _',                      # the tune's twelfth bar; the bass answers
    13: '1 G4 .5 ^; 1.5 Bb4 .5 ~; 2 C5 1.5; 3.5 Bb4 .5 _',
    14: '1 B4 1; 2 Ab4 .5 ^; 2.5 F4 .5 ~; 3 Eb4 .5 ^; 3.5 F4 .5 ~; 4 Ab4 .5 ^; 4.5 G4 .5 ~',
    15: '1 Ab4 1; 2 F4 .5 ^; 2.5 Eb4 .5 ~; 3 D4 .5 ^; 3.5 F4 .5 ~; 4 D4 .5 ^; 4.5 Bb3 .5 ~',
    16: '1 C4 .5 ~; 1.5 Eb4 1 _',
}


def contour(line, up, down):
    """{index: velocity change} for the eighths of a line: a note above both neighbours leans, one under both is ghosted."""
    place = [(b - 1) * 4 + beat for b, beat, *_ in line]
    top = [max(pitch_of(p) for p in x[2]) for x in line]
    out = {}
    for i in range(1, len(line) - 1):
        near = place[i] - place[i - 1] <= 1 and place[i + 1] - place[i] <= 1
        if line[i][3] <= .5 and near:
            if top[i] > top[i - 1] and top[i] > top[i + 1]:
                out[i] = up
            elif top[i] < top[i - 1] and top[i] < top[i + 1]:
                out[i] = -down
    return out


def sax_line(bar0, bars, level):
    """Write a saxophone line.  Slurs run off the beat onto it and the tongue takes the off-beats, as jazz lines are
    articulated; `level` is {bar: velocity}, each from that bar on."""
    line = lines(bar0, bars)
    lean = contour(line, 5, 8)
    for i, (bar, beat, pitches, beats, flag) in enumerate(line):
        k = bar - bar0
        v = (lean.get(i, 0) if '~' in flag or '^' in flag else 0) + [x for b, x in sorted(level.items()) if b <= k][-1]
        off = beat % 1 != 0
        v += (3 if off and beats <= .5 else 0) + (5 if beats >= 1.5 else 0) + (6 if '>' in flag else 0)
        # the key's release: connected; a small gap (about 55 ms) where the next note is tongued
        second = 60 / TEMPO
        played = beats * second * (1 if beats >= 1 else (1 - SAX_RATIO if off else SAX_RATIO) * 2)
        if '~' in flag:
            gate = 1.0
        elif '_' in flag:
            gate = .95
        elif "'" in flag:
            gate = .6
        else:
            gate = max(.6, 1 - .055 / played)
        sax.note(bar, beat, pitches[0], beats, v, gate=round(gate, 3))


sax_line(H, HEAD, {0: 72, 9: 80, 12: 74})
sax_line(S, SAX_SOLO, {0: 72, 3: 77, 5: 82, 7: 88, 9: 98, 12: 89, 13: 82, 15: 76})
sax_line(O, HEAD_OUT, {0: 70, 9: 77, 12: 72, 15: 66})
sax_line(T, TAG, {0: 62, 2: 59, 4: 61, 5: 58})

# ------------------------------------------------------------------ the piano's solo (right hand)
PIANO_SOLO = {
    1: '1.5 G4 .5; 2 Bb4 .5; 2.5 C5 .5; 3 Eb5 1; 4.5 C5 .5',
    2: '1 B4 1.5; 2.5 Ab4 .5; 3 F4 .5',                                          # the sag
    3: '1.5 Bb4 .5; 2 D5 .5; 2.5 F5 .5; 3 Eb5 1; 4 Db5 .5; 4.5 C5 2 _',          # held; the bass answers with the same sag
    4: '4 B4 .5; 4.5 Bb4 .5',
    5: '1 C5 .5; 1.5 Eb5 .5; 2 G5 1; 3 F5 .5; 3.5 Eb5 .5; 4 C5 .5; 4.5 D5 .5',
    6: '1 Db5 .5; 1.5 F5 .5; 2 Ab5 .5; 2.5 B5 .5; 3 Bb5 1; 4.5 Ab5 .5',
    7: '1 G5 .5; 1.5 F5 .5; 2 Eb5 .5; 2.5 Db5 .5; 3 E5 .5; 3.5 Db5 .5; 4 C5 .5; 4.5 Bb4 .5',
    8: "1 Ab4 .5; 1.5 C5 .5; 2 Eb5 .5; 2.5 G5 .5; 3 F5 .5; 3.5 D5 .5 '",         # the brushes answer
    9: '1 B4+Eb5 1; 2.5 Eb5+Gb5 1; 4 Eb5+Ab5 1',                                 # the winch, a notch every dotted quarter
    10: '1.5 F5+Bb5 1; 3 F5+B5 1; 4.5 F5+Bb5+Db6 2',
    11: '2.5 Bb5 .5; 3 Ab5 .5; 3.5 F5 .5; 4 Db5 .5; 4.5 Eb5 .5',
    12: '1 Gb5 .5; 1.5 Eb5 .5; 2 Db5 .5; 2.5 A4 .5; 3 Bb4 .5; 3.5 C5 .5; 4 Eb5 .5; 4.5 F5 .5',
    13: '1 G5 .5; 1.5 F5 .5; 2 Eb5 .5; 2.5 C5 2; 4.5 B4 2',                      # the sag, held
    14: '3 Ab4 .5; 3.5 B4 .5; 4 Bb4 .5; 4.5 Ab4 .5',
    15: '1 G4 .5; 1.5 Ab4 .5; 2 C5 .5; 2.5 Eb5 .5; 3 D5 .5; 3.5 C5 .5; 4 G4 .5; 4.5 Bb4 1.5 _',
}
solo = lines(P, PIANO_SOLO)
lean = contour(solo, 4, 6)
for i, (bar, beat, pitches, beats, flag) in enumerate(solo):
    k = bar - P
    v = lean.get(i, 0) + {1: 68, 2: 68, 3: 70, 4: 70, 5: 74, 6: 78, 7: 76, 8: 76, 9: 72, 10: 77, 11: 80, 12: 80, 13: 76, 14: 70, 15: 70}[k]
    v += 4 if beat % 1 and beats <= .5 else 0
    v += 4 if beats >= 1 else 0
    for j, p in enumerate(pitches):
        # the line is connected; its top note sings over the notes under it
        piano_rh.note(bar, beat, p, beats, v - (12 if j < len(pitches) - 1 else 0),
                      gate=.6 if "'" in flag else 1.0 if beats <= .5 else .93)

# ------------------------------------------------------------------ comping: rootless voicings, thirds and sevenths by step
V = {'Eb6/9': 'G3 Bb3 C4 F4', 'Db9': 'F3 Ab3 B3 Eb4', 'Gm9': 'F3 Bb3 D4', 'Gb13': 'E3 Bb3 Eb4', 'Fm9': 'Eb3 Ab3 C4',
     'E9': 'D3 G#3 B3 F#4', 'Gm7b5': 'F3 Bb3 Db4', 'C7b9': 'E3 Bb3 Db4', 'Bb13': 'Ab3 D4 G4', 'Bb9sus4': 'Ab3 C4 Eb4',
     'Abm9': 'Gb3 B3 Eb4', 'Db13': 'F3 B3 Eb4', 'Gbmaj9': 'F3 Bb3 Db4 Ab4', 'B9': 'Eb3 A3 Db4 Gb4'}
LOW = {**V, 'Eb6/9': 'G3 Bb3 C4', 'Db9': 'F3 B3 Eb4', 'E9': 'G#3 B3 D4', 'Bb13': 'Ab3 C4 D4',
       'Gbmaj9': 'F3 Bb3 Db4', 'B9': 'Eb3 A3 Db4'}                               # the left hand under a right-hand line
WIDE = {**V, 'Eb6/9': 'G3 C4 F4 Bb4', 'Db9': 'F3 B3 Eb4 Ab4', 'Gm9': 'F3 Bb3 D4 A4', 'Gb13': 'E3 Bb3 Eb4 Ab4',
        'Bb13': 'Ab3 D4 G4 C5', 'Abm9': 'Gb3 B3 Eb4 Bb4', 'Db13': 'F3 B3 Eb4 Bb4', 'Bb9sus4': 'Ab3 C4 Eb4 G4'}
HIGH = {**V, 'Eb6/9': 'G4 C5 F5', 'Db9': 'F4 B4 Eb5'}
TABLES = {'L': LOW, 'W': WIDE, 'H': HIGH, 'V': V}


def hit_chord(bar, beat, beats):
    """The chord a hit belongs to: one on the last eighth of a half bar that is held past it is the next chord's."""
    if beat == 4.5 and beats > .5 and bar < 74:
        return song.chord_at(bar + 1, 1)
    if beat == 2.5 and beats > .5:
        return song.chord_at(bar, 3)
    return song.chord_at(bar, beat)


def comp(bar0, bars, table, level):
    """{bar: 'beat beats [table]; ...'}: chords of `table`, short ones (under .75) clipped, longer ones held."""
    for k, text in bars.items():
        for item in filter(None, (x.strip() for x in text.split(';'))):
            word = item.split()
            beat, beats = float(word[0]), float(word[1])
            t = TABLES[word[2]] if len(word) > 2 else table
            v = level + (3 if beat % 1 else 0)
            names = t[hit_chord(bar0 + k, beat, beats)].split()
            for j, p in enumerate(names):
                piano.note(bar0 + k, beat, p, beats, v + (4 if j == len(names) - 1 else 0), gate=.8 if beats < .75 else .95)


def fill(bar0, bars, level):
    """The piano's right hand answering: single notes above the chords."""
    for bar, beat, pitches, beats, flag in lines(bar0, bars):
        for p in pitches:
            piano.note(bar, beat, p, beats, level + (3 if beat % 1 else 0), gate=.95)


comp(I, {3: '1.5 .5; 3.5 .5', 4: '1.5 .5; 2.5 2'}, V, 54)
# the head: hits in the tune's held notes and rests, the sag echoed in the octave above where the tune stops
comp(H, {1: '1 1; 2.5 .5', 2: '2 .5; 4.5 1.5', 3: '3 .5', 4: '1 .5; 3 .75',
         5: '1.5 .5; 2.5 .5', 6: '2 .5; 3.5 .5', 7: '1 1; 3 .5', 8: '1 .5; 3 .5',
         9: '1 2', 10: '1.5 .5; 2.5 .5', 11: '1.5 .5; 2.5 .5', 12: '1 1; 3 .5',
         13: '1 1; 2.5 .5', 14: '2 .5; 3.5 .5', 15: '1 .5; 3 1', 16: '1.5 .5; 2.5 1'}, V, 52)
fill(H, {8: '3.5 C6 .5; 4 B5 .5; 4.5 Bb5 1'}, 50)
# under its own solo: the left hand in the line's gaps, with the line in the winch
comp(P, {1: '2.5 .5', 2: '1 1; 3.5 .5', 3: '1 .5; 3 .5', 4: '2.5 .5; 3 .5',
         5: '2.5 .5', 6: '1 .5; 3.5 .5', 7: '1 1; 3 .5', 8: '1.5 .5; 3 .5',
         9: '1 1; 2.5 1; 4 1', 10: '1.5 1; 3 1; 4.5 2', 11: '3.5 .5', 12: '1 1; 3 .5',
         13: '1 .5; 3.5 .5', 14: '1.5 .5; 3.5 .5', 15: '1 1; 3 .5', 16: '1.5 .5'}, LOW, 47)
# behind the saxophone: high while it is low, sparse while it runs, an answer in each of its rests
comp(S, {1: '1 .5 H; 2.5 .5 H', 2: '1 .5 H', 3: '1 .5; 3 .5', 4: '1.5 .5 L; 3 .5 L',
         5: '1.5 .5 W; 2.5 .5 W; 3 .5 W', 6: '1.5 .5 L', 7: '1 1 L; 3 .5 L', 8: '1 .5; 2.5 .5; 4.5 1.5 L',
         9: '2.5 .5; 4.5 1 L', 10: '1.5 .5; 3 .5; 4.5 1.5', 11: '2.5 .5; 3.5 .5 W', 12: '1 1; 3 .5; 4.5 1',
         13: '2.5 .5; 4.5 1', 14: '2.5 .5', 15: '1 .5 L; 3 1 L', 16: '2.5 .5; 3 1'}, V, 60)
fill(S, {2: '3 Ab4 .5; 3.5 B4 .5; 4 Eb5 1', 3: '1 D5 .5', 11: '4 Ab5 .5; 4.5 F5 .5', 12: '1 Gb5 .5',
         16: '2 G4 .5; 2.5 Bb4 .5; 3 C5 1'}, 68)
# the head again: wider chords, more answers
comp(O, {1: '1 1 W; 2.5 .5', 2: '2 .5; 3.5 .5', 3: '1.5 .5; 3 1', 4: '1 .5; 3 .5',
         5: '1 .5 W; 2.5 1', 6: '2 .5; 4.5 1.5', 7: '3 .5', 8: '1 .5; 3 .5',
         9: '1 1; 2.5 1', 10: '1.5 .5; 2.5 .5', 11: '1 1; 2.5 .5', 12: '1 .5; 2.5 .5',
         13: '1 1 W; 2.5 .5', 14: '2 .5; 3.5 .5', 15: '1 .5; 3 1', 16: '1 1; 3 1'}, V, 51)
fill(O, {4: '2.5 Eb5 .5; 3 D5 .5; 3.5 B4 .5', 8: '3.5 C6 .5; 4 B5 .5; 4.5 Bb5 1', 16: '2.5 Bb5 .5; 3 C6 .5; 3.5 Bb5 .5; 4 G5 1'}, 50)
comp(T, {1: '1 1; 3 1', 2: '1.5 .5; 3 1', 3: '1 2 L; 3 1 L', 4: '1 4 L', 5: '1 4', 6: '1 4'}, V, 44)
fill(T, {4: '1.5 Bb4 .5; 2 C5 .5', 6: '2 C6 1; 3 Bb5 2'}, 46)


# ------------------------------------------------------------------ the bass
def bass_line(bar0, bars, level):
    """{bar: 'Eb2 G2 F2 D2'} four quarters, or events with beats where a bar holds anything else."""
    for k, text in bars.items():
        ev = events(text) if text.split()[0][0].isdigit() else [(1.0 + j, [p], 1.0, '') for j, p in enumerate(text.split())]
        for beat, pitches, beats, flag in ev:
            v = level + (3 if beat in (2, 4) and beats <= 1 else 0) + (3 if beat == 1 else 0) - (6 if beat % 1 else 0) + (6 if '>' in flag else 0)
            bass.note(bar0 + k, beat, pitches[0], beats, v, gate=.93 if beats <= 1 else .96)


# the oars: the pull on 1, the glide on 3, sometimes the next pull's quick catch before it
bass_line(I, {1: '1 Eb2 2; 3 Bb1 1.5; 4.5 D2 .5', 2: '1 Db2 2; 3 Ab1 1.5; 4.5 F#1 .5', 3: '1 G1 2; 3 Gb1 2', 4: '1 F1 2; 3 Bb1 1; 4 D2 1'}, 70)
bass_line(H, {1: '1 Eb2 2; 3 Bb1 2', 2: '1 Db2 2; 3 Ab1 1.5; 4.5 F#1 .5', 3: '1 G1 2; 3 Gb1 2', 4: '1 F1 2; 3 E1 1.5; 4.5 E1 .5',
              5: '1 Eb2 2; 3 G2 1; 4 D2 1', 6: '1 Db2 2; 3 F2 1; 4 Ab2 1', 7: '1 G2 2; 3 C2 1; 4 E2 1', 8: '1 F2 2; 3 Bb1 1.5; 4.5 G1 .5',
              9: 'Ab1 B1 Eb2 D2', 10: 'Db2 F2 Ab2 F2', 11: 'Gb2 Bb2 Db3 C3', 12: 'B2 F#2 Bb2 F2',
              13: '1 Eb2 2; 3 Bb1 1.5; 4.5 D2 .5', 14: '1 Db2 2; 3 Ab2 1; 4 Gb2 1', 15: '1 F2 2; 3 Bb1 1; 4 D2 1', 16: '1 Eb2 1; 2 F2 1; 3 Bb2 1; 4 Bb1 1'}, 70)
bass_line(P, {1: 'Eb2 F2 G2 D2', 2: 'Db2 F2 Ab2 F#2', 3: 'G2 Bb2 Gb2 Db2', 4: '1 F2 1; 2 Ab2 .5 >; 2.5 C3 .5 >; 3 B2 1 >; 4 E2 1',
              5: 'Eb2 Bb1 C2 D2', 6: 'Db2 Eb2 F2 Ab2', 7: 'G2 Db2 C2 E2', 8: 'F2 Ab2 Bb2 G2',
              9: 'Ab2 B2 Eb3 B2', 10: 'Db3 B2 Ab2 F2', 11: 'Gb2 Bb2 Db3 C3', 12: 'B2 F#2 Bb2 F2',
              13: 'Eb2 Bb2 G2 D2', 14: 'Db2 Eb2 Ab2 Gb2', 15: 'F2 Eb2 D2 Bb1', 16: 'Eb2 G2 Bb2 Bb1'}, 71)
bass_line(S, {1: 'Eb2 G2 Bb2 C3', 2: 'Db3 B2 Bb2 Ab2', 3: 'G2 D2 Gb2 Db2', 4: 'F2 Ab2 B2 E2',
              5: 'Eb2 F2 G2 D2', 6: '1 Db2 1; 2 Ab2 1; 3 B2 .5 >; 3.5 Bb2 .5 >; 4 Ab2 .5 >; 4.5 F#2 .5', 7: 'G2 F2 C2 E2', 8: 'F2 C3 Bb2 G2',
              9: 'Ab2 Gb2 B2 Eb3', 10: 'Db3 Eb3 B2 F2', 11: 'Gb2 Db3 Bb2 C3', 12: '1 B2 1; 2 F#2 1; 3 Bb2 .5 >; 3.5 Ab2 .5 >; 4 F2 .5 >; 4.5 D2 .5',
              13: 'Eb2 F2 G2 C3', 14: 'Db3 B2 Ab2 Gb2', 15: 'F2 Ab2 Bb2 D2', 16: '1 Eb2 1; 2 Bb1 1; 3 C2 .5 >; 3.5 Eb2 .5 >; 4 F2 1'}, 76)
bass_line(O, {1: '1 Eb2 2; 3 Bb1 1.5; 4.5 D2 .5', 2: '1 Db2 2; 3 Ab1 2', 3: '1 G1 2; 3 Gb1 1.5; 4.5 Gb1 .5', 4: '1 F1 2; 3 E1 2',
              5: 'Eb2 G2 F2 D2', 6: 'Db2 F2 Ab2 F#2', 7: 'G2 Db2 C2 E2', 8: 'F2 Ab2 Bb2 G2',
              9: 'Ab2 Gb2 Eb2 D2', 10: 'Db2 Ab2 B2 F2', 11: 'Gb2 Bb2 Db3 C3', 12: 'B2 F#2 Bb2 F2',
              13: 'Eb2 Bb2 G2 D2', 14: 'Db2 F2 Ab2 Gb2', 15: 'F2 Ab2 Bb2 F#2', 16: 'G2 D2 C2 E2'}, 70)
bass_line(T, {1: '1 F2 2; 3 Bb1 2', 2: '1 G1 2; 3 Gb1 2', 3: '1 F1 2; 3 E1 2', 4: '1 Eb2 4', 5: '1 Db2 4', 6: '1 Eb2 4'}, 62)

# ------------------------------------------------------------------ the brushes
SWIRL, TAP, SLAP, HAT, KICK, RIDE, CRASH = 40, 38, 39, 44, 36, 51, 49


def swirl_bar(bar, level=0, taps='full', hat=True, kick=True):
    """The left hand circles on every beat, the right taps the swing pattern, the hi-hat closes on 2 and 4."""
    for beat, v in ((1, 58), (2, 64), (3, 57), (4, 66)):
        kit.note(bar, beat, SWIRL, 1, v + level)
    pattern = {'full': ((1, 34), (2, 44), (2.5, 27), (3, 34), (4, 46), (4.5, 29)), 'two': ((2, 42), (4, 44), (4.5, 27)),
               'push': ((1, 34), (2, 44), (3, 33), (3.5, 30), (4, 45), (4.5, 30)), 'none': ()}[taps]
    for beat, v in pattern:
        kit.note(bar, beat, TAP, .5, v + level)
    if hat:
        for beat in (2, 4):
            kit.note(bar, beat, HAT, .5, 84 + level)
    if kick:
        for beat, v in ((1, 20), (3, 18)):
            kit.note(bar, beat, KICK, .5, v)


def ride_bar(bar, level=0, variant=0):
    """The right brush on the ride, the left circling in halves and commenting on the snare, the kick feathered."""
    for beat, v in (((1, 46), (2, 54), (2.5, 34), (3, 45), (4, 55), (4.5, 36)), ((1, 46), (2, 54), (3, 45), (3.5, 33), (4, 55), (4.5, 36)),
                    ((1, 46), (1.5, 32), (2, 54), (2.5, 35), (3, 45), (4, 55)))[variant % 3]:
        kit.note(bar, beat, RIDE, .5, v + level)
    for beat, v in ((1, 48), (3, 47)):
        kit.note(bar, beat, SWIRL, 2, v + level)
    for beat in (2, 4):
        kit.note(bar, beat, HAT, .5, 88 + level)
    for beat, v in ((1, 20), (2, 15), (3, 18), (4, 15)):
        kit.note(bar, beat, KICK, .5, v)


def hits(bar, text):
    """'beat key velocity; ...' written out: fills and comments."""
    for item in filter(None, (x.strip() for x in text.split(';'))):
        beat, key, v = item.split()
        kit.note(bar, float(beat), {'t': TAP, 's': SLAP, 'w': SWIRL, 'k': KICK, 'r': RIDE, 'h': HAT, 'c': CRASH}[key], .5, int(v))


for bar, taps in ((1, 'none'), (2, 'two'), (3, 'two'), (4, 'full')):
    swirl_bar(I + bar, -4, taps, hat=bar > 1, kick=bar > 1)
hits(I + 4, '3.5 t 34; 4.5 s 38')
for k in range(1, 17):
    if k in (9, 10, 11):
        swirl_bar(H + k, 2, 'push' if k % 2 else 'full')
    elif k in (8, 12, 16):
        swirl_bar(H + k, 0, 'two')
        hits(H + k, {8: '3 t 36; 3.5 s 40; 4.5 t 34', 12: '2.5 t 34; 3 s 40; 3.5 t 32', 16: '3 t 36; 3.5 t 40; 4 s 48; 4.5 s 44'}[k])
    else:
        swirl_bar(H + k, 0, 'full' if k % 4 in (1, 3) else 'two')
for k in range(1, 17):
    if k in (8, 16):
        swirl_bar(P + k, 2, 'two')
        hits(P + k, {8: '3 s 42; 3.5 t 40; 4 s 50; 4.25 t 36; 4.5 s 46', 16: '2.5 t 36; 3 s 44; 3.5 t 40; 4 s 50; 4.5 k 34'}[k])
    else:
        swirl_bar(P + k, 3 if k in (9, 10, 11) else -1, 'push' if k % 4 == 2 else 'full')
        if k in (3, 6, 13):
            hits(P + k, '2.5 s 38')
hits(P + 9, '1 s 44; 2.5 s 46; 4 s 46')
hits(P + 10, '1.5 s 46; 3 s 48; 4.5 s 52')
for k in range(1, 17):
    up = 10 if 9 <= k <= 11 else 5 if k >= 5 else 3
    ride_bar(S + k, up, (k * 2 + k // 4) % 3)
    hits(S + k, {2: '3.5 t 36; 4.5 t 38', 4: '2.5 t 36; 4.5 s 42', 5: '2.5 s 40; 3 t 36', 6: '3.5 t 38', 8: '3.5 t 40; 4 s 46; 4.5 s 50',
                 9: '2.5 s 44; 4.5 s 50', 10: '2.5 t 42; 4.5 s 50', 11: '3.5 t 40; 4 s 46', 12: '2.5 s 42; 4.5 t 38', 14: '2.5 t 36',
                 16: '3 t 38; 3.5 s 42; 4 t 42; 4.5 s 44'}.get(k, ''))
hits(S + 1, '1 c 30')
hits(S + 9, '4.5 c 36')                                                          # the top of the solo
for k in range(1, 17):
    if k in (8, 12):
        swirl_bar(O + k, 0, 'two')
        hits(O + k, {8: '3 t 36; 3.5 s 40; 4 s 42', 12: '2.5 t 34; 3 s 40; 4.5 t 34'}[k])
    else:
        swirl_bar(O + k, 0 if 9 <= k <= 11 else -2, ('push' if k in (6, 10, 14) else 'full') if k > 4 else ('two' if k % 2 == 0 else 'full'))
hits(O + 1, '1 c 26')
for k in (1, 2):
    swirl_bar(T + k, -8, 'two', kick=False)
for beat, v in ((1, 50), (3, 48)):
    kit.note(T + 3, beat, SWIRL, 2, v)
kit.note(T + 3, 2, HAT, .5, 70)
for k, v in ((4, 48), (5, 46)):
    kit.note(T + k, 1, SWIRL, 2, v)
    kit.note(T + k, 3, SWIRL, 2, v - 6)
hits(T + 6, '1 c 28; 1 w 54; 1 k 24')

# ------------------------------------------------------------------ moves of level
def moves(part, points):
    """[(bar from which, dB)]: held, with a move of two beats into each."""
    out = []
    for k, (bar, db) in enumerate(points):
        beat = (bar - 1) * 4
        if k:
            out.append([beat - 2, points[k - 1][1]])
        out.append([beat, db])
    part.track['mix']['automation'] = out


moves(bass, [(1, 1.8), (13, 0), (17, 1.5), (21, 0), (53, 1.5), (57, 0), (69, 1.5)])   # up where it rows in two, as walked beats fill the rest
moves(piano, [(1, 0), (21, 1.2), (37, 0)])
moves(kit, [(1, 0), (37, -2), (53, 0)])                                            # the ride's share of the top in the saxophone's solo
moves(sax, [(1, 0), (37, -.8), (45, -.3), (49, -.5), (53, .3), (69, 0)])

# ------------------------------------------------------------------ pedal: dry comping; the close rings
piano.track['performance']['cc'] = [[0, 64, 0]] + [[round((T + k) * 4 + d, 3), 64, v] for k in (3, 4, 5) for d, v in ((.1, 110), (3.98, 0))]
piano_rh.track['performance']['cc'] = [[0, 64, 0]]
for part in (piano, piano_rh, sax, bass):
    part.track['notes'].sort(key=lambda n: (n['on'], n['pitch']))
bass.track['performance']['round_robin'] = True

# ------------------------------------------------------------------ the piece's other fields
song.project['brief'] = ('A relaxed late-evening swing piece for piano, double bass, brushes and tenor saxophone, easy medium tempo, about 2:30: '
                         'a singable head, a short piano solo, a short saxophone solo answered by comping and bass, the head again with a small change at the end.')
song.project['style'] = {'primary': 'jazz/modern-combo', 'borrow': {'tempo': 'jazz/swing', 'melody': 'jazz/swing'}}
song.project['clock']['rubato'] = {'final_ratio': .72, 'final_beats': 8, 'phrase_beats': 0}
song.project['mix'] = {'chain': 'bus', 'rules': 2, 'target_lufs': -16}
words = json.loads((ROOT / 'association.json').read_text(encoding='utf-8'))
song.project['association'] = {
    'source': words['source'], 'seed': words['seed'], 'words': words['words'],
    'whole': ('Closing time at a florist\'s on a canal. The florist pours the day\'s last bucket over the step; the awning sags, and is wound up on its old '
              'winch, whose little flywheel runs on for a while after the hand has let go. In the back room stands the bookcase, the toy panda on its top shelf '
              'and the tin of nougat beside it; she takes a piece, pulls on a poncho and rows home. Her rowboat\'s one fin is broken, so it crosses the water in '
              'a zigzag: a pull and a long glide, a pull and a long glide.'),
    'gives': [
        {'level': 'melody', 'what': 'the oar stroke: a short pickup, a leap up a sixth, a long glide; the bridge is the zigzag, up a third and down a step', 'where': 'sax, bars 4-20, 52-74'},
        {'level': 'harmony', 'what': 'the sag: the long notes sink 6, b6, 5, 4 over I and bVII9, then roots falling by half steps; the bridge goes where the bVII9 points, to G flat', 'where': 'every chorus, and the last three bars'},
        {'level': 'rhythm', 'what': 'the bass rows in two under the tune; the winch, a ratchet of dotted quarters climbing a notch at a time', 'where': 'bass, bars 1-20 and 53-56; piano, bars 29-30'},
        {'level': 'form', 'what': 'the flywheel: the closing line goes round twice more after its cadence is turned aside, the bass from quarters to halves to whole notes', 'where': 'bars 67-74'},
        {'level': 'sounds', 'what': 'the pour: brushes circling on the snare from the first bar, alone with the bass', 'where': 'kit, bars 1-4 and throughout'},
        {'level': 'mix', 'what': 'the back room with the bookcase: one small dry room for all four players', 'where': 'all parts'}]}
song.project['plan'] = {
    'identity': 'an oar stroke (a pickup, a sixth up, a long note sinking by half steps) over a bass that rows in two; a bridge that zigzags into the key its flat-seventh chord points to; a close that runs on like a flywheel',
    'high_point': {'section': 'sax_solo', 'means': 'its third phrase (bars 45-47): the melody\'s highest note (E flat 5) held over the bridge\'s change of key, the bass at the top of its register, the ride and the fullest comping'},
    'sections': [
        {'section': 'intro', 'sounds': ['kit', 'bass', 'piano', 'sax'], 'leads': 'bass', 'feel': 'grid', 'intensity': .2},
        {'section': 'head', 'sounds': ['sax', 'piano', 'bass', 'kit'], 'leads': 'sax', 'answers': ['piano'], 'dynamics': 'louder', 'feel': 'grid', 'intensity': .4,
         'differs': 'the saxophone sings the tune; the bass stays in two until the bridge'},
        {'section': 'piano_solo', 'sounds': ['piano_rh', 'piano', 'bass', 'kit', 'sax'], 'leads': 'piano_rh', 'answers': ['bass'], 'harmony': 'same', 'feel': 'grid', 'intensity': .55,
         'differs': 'the saxophone rests until its pickup, the bass walks, the piano\'s right hand takes the front an octave higher'},
        {'section': 'sax_solo', 'sounds': ['sax', 'piano', 'bass', 'kit'], 'leads': 'sax', 'answers': ['piano', 'bass'], 'dynamics': 'louder', 'feel': 'grid', 'intensity': .8,
         'differs': 'the ride instead of the snare, the line from G3 up to the piece\'s top, an answer in each of its rests'},
        {'section': 'head_out', 'sounds': ['sax', 'piano', 'bass', 'kit'], 'leads': 'sax', 'answers': ['piano'], 'dynamics': 'softer', 'feel': 'grid', 'intensity': .5,
         'differs': 'the tune lightly turned, wider chords and more fills, the bass walking from the second phrase; the last cadence is turned aside'},
        {'section': 'tag', 'sounds': ['sax', 'piano', 'bass', 'kit'], 'leads': 'sax', 'dynamics': 'softer', 'feel': 'free', 'intensity': .25,
         'differs': 'the closing line twice more while bass and brushes halve their pace; the tune\'s first stroke once more over the sag, and the tonic'}]}

# ------------------------------------------------------------------ performance
seed = blocks.seed(TITLE)
expression.apply(song.project, {
    'sax': {'feel': 24, 'timing_sd': 7, 'arch': 5, 'high_loud': .2, 'contrast': 0, 'gate_sd': .008},
    'piano_rh': {'feel': 12, 'lead': 6, 'spread': 5, 'gate_sd': .02},
    'piano': {'feel': 6, 'spread': 5, 'lead': 5, 'gate_sd': .04},
    'bass': {'feel': 0, 'arch': 4}, 'kit': {'timing_sd': 2.5, 'vel_pct': 5}}, seed=seed % 2**31, drift='time',
    keep=ROOT / 'song.json')

# The saxophone's slurs, dynamics, scoops and vibrato, drawn from the performed notes.
perf = sax.track['performance']
perf['offset_ms'] = -18                                                          # the recorded attack (15-50 ms, probe)
perf['legato'] = {'mode': 'crossfade', 'crossfade_ms': 45, 'gap_ms': 40, 'max_interval': 12}
perf['bend_range'] = 2
clock = Clock(song.project)
ordered = sorted(sax.track['notes'], key=lambda n: n['on'])
place = [onset_seconds(sax.track, n, clock) for n in ordered]
ends = [at + max(.05, clock.seconds(n['on'] + n['duration'] * perf['notes'][n['id']].get('gate', 1)) - clock.seconds(n['on']))
        for n, at in zip(ordered, place)]
curve, bend = [], [[0, 0]]
KEY_DB = {55: .9, 56: .1, 57: .1, 58: -1.2, 59: -1.2, 60: .4, 61: .4, 62: .1, 63: .1, 64: 1.3, 65: 1.3, 66: .7, 67: .7, 68: -.3, 69: -.3,
          70: -1.9, 71: -1.8, 72: -3.6, 73: -3.5, 74: .8, 75: .9}
even = lambda p: 10 ** (-.85 * KEY_DB.get(p, 0) / 40)                            # velocity 64 sounds 12 dB under 127: 40 log10


def point(points, seconds, value):
    beat = max(0, round(clock.beat(seconds), 4))
    if not points or beat > points[-1][0] + 1e-4:
        points.append([beat, value])


for i, (n, a) in enumerate(zip(ordered, place)):
    b = ends[i] if i + 1 == len(ordered) else min(ends[i], place[i + 1])
    v = perf['notes'][n['id']]['velocity'] * even(n['pitch'])
    held = b - a >= .62
    point(curve, a, v)
    if i + 1 == len(ordered):                                                    # the last note is let go over its length
        for x, d in ((.25, .95), (.6, .82), (.97, .55)):
            point(curve, a + x * (b - a), v * d)
    elif held:                                                                   # a held note eases, swells and is let go
        point(curve, a + .3 * (b - a), v - 4)
        point(curve, a + .72 * (b - a), v + 3)
        point(curve, b - .03, v - 7)
    else:
        point(curve, b - .02, v)
    start = i == 0 or a - ends[i - 1] > .12
    if (start and n['duration'] >= 1) or (n['duration'] >= 2 and n['on'] % 1):   # a scoop from just under into the long notes
        point(bend, a - .012, 0)
        point(bend, a - .008, -.45)
        point(bend, a + .05, -.18)
        point(bend, a + .11, 0)
    if held and b - a >= .8:                                                     # vibrato after the first part of a held note
        t0 = t = a + .38
        while t < b - .05:
            point(bend, t, round(.17 * min(1, (t - t0) / .45) * math.sin(2 * math.pi * 5.0 * (t - t0)), 4))
            t += .025
        point(bend, b - .04, 0)
perf['dynamics'] = [[b, int(max(1, min(127, round(v))))] for b, v in curve]
perf['bend'] = bend

if (ROOT / 'decisions.md').is_file():
    song.decisions_from('decisions.md')
song.save(ROOT / 'song.json')
