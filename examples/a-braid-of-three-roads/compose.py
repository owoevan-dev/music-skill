"""A Braid of Three Roads: the composition script.  It writes every note into song.json beside it: python compose.py

musiclib.builder does the bookkeeping (note ids, a performance entry for each note, each note checked against its part's
keys, a save that validates); every note is written here.  Bars and beats count from 1; a beat is a quarter note."""
import json
import os
import sys

# This folder leaves the import path before anything else is imported (a file here named as a library would run instead).
HERE = {os.path.normcase(os.path.realpath(d)) for d in (os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.realpath(__file__)))}
sys.path[:] = [p for p in sys.path if os.path.normcase(os.path.realpath(p or os.curdir)) not in HERE]
from pathlib import Path  # noqa: E402

# Edited for this repository: the skill's scripts are found from this file's place, or on PYTHONPATH, and MUSIC_SKILL_CONFIG names the configuration
# with the sound banks (the agent's own lines named folders of the machine it ran on).
SKILL = next((p for d in Path(__file__).resolve().parents for p in (d / 'skills' / 'music-production' / 'scripts', d / 'music-production' / 'scripts') if p.is_dir()), None)
if SKILL:
    sys.path.insert(0, str(SKILL))
CONFIG = os.environ.get('MUSIC_SKILL_CONFIG')
from musiclib import expression  # noqa: E402
from musiclib.builder import Song, pitch_of  # noqa: E402
from musiclib.harmony import QUALITIES, parse  # noqa: E402
from musiclib.model import TPQ  # noqa: E402
from musiclib.played import Clock, legato_notes, performed  # noqa: E402
from musiclib.voicing import voice_lead  # noqa: E402

FOLDER = Path(__file__).resolve().parent
TITLE = 'A Braid of Three Roads'
SEED = 2531739667   # the words' seed: the performance is drawn from it too

# ------------------------------------------------------------------------------------------------ clock and sections
BARS = 99
METERS = [(1, (6, 8)), (29, (7, 8)), (53, (9, 8)), (61, (6, 8)), (69, (3, 4))]
TEMPO_BARS = {1: 146, 51: 141, 52: 118, 53: 91, 59: 87, 60: 81, 61: 132, 62: 136, 63: 141, 64: 146, 65: 151, 66: 156, 67: 162, 68: 160,
              69: 113, 85: 111, 93: 107, 94: 104, 95: 99, 96: 92, 97: 82, 98: 74, 99: 66}
SECTIONS = [('setoff', 4, 'harp and drum set the wheel turning; the whistle calls the up-cell from far off'),
            ('road', 16, '6/8: the travelling tune, whistle then fiddle'),
            ('crossing', 8, '6/8: whistle and fiddle answer over two bars, one bar, half a bar; stop'),
            ('fair', 16, '7/8, E dorian: the wheel gains a spoke; the dance, fiddle then whistle'),
            ('volley', 8, '7/8: the dance cell thrown to and fro on rising roots; the ball goes up and stays up'),
            ('moor', 8, '9/8, B flat: the road chords a third lower and slow; the air, its leaps wider each bar'),
            ('descent', 8, '6/8 from C: the cells of the tune come back one by one and gather speed'),
            ('arrival', 16, '3/4, D: the travelling tune in long notes, the air answering in its gaps, then the dance'),
            ('harbour', 15, '3/4: the head of the tune a fifth higher, all three strands at once, home on the head cell')]

song = Song(TITLE, bars=BARS, tempo=146, meter=(6, 8), meters=METERS, tail_seconds=5, performance={'version': 2}, config=CONFIG,
            brief='The main theme of a fantasy adventure game, Celtic in colour: whistle and fiddle trade the tune over harp, plucked '
                  'strings, hand drum and low strings; the meter turns with the road; it ends on the widest statement.')
for ident, bars, intent in SECTIONS:
    song.section(ident, bars, intent=intent)
assert sum(b for _, b, _ in SECTIONS) == BARS
START = [0.0] + [song._bar(b)[0] for b in range(1, BARS + 1)] + [sum(song._bar(BARS))]   # START[bar]: its first beat
song.project['clock']['tempo'] = [[START[b], bpm] for b, bpm in sorted(TEMPO_BARS.items())]


def at(beat):
    """(bar, beat from 1) of a beat counted from the start of the piece."""
    for b in range(1, BARS + 1):
        if beat < START[b + 1] - 1e-9:
            return b, round(beat - START[b] + 1, 6)
    raise ValueError(f'beat {beat} lies past the end')


def put(part, beat, pitch, beats, velocity, **kw):
    bar, where = at(beat)
    return part.note(bar, where, pitch, round(beats, 6), max(1, min(127, int(round(velocity)))), **kw)


def seconds_before(beat, seconds):
    """The beat that lies `seconds` before `beat` on the written tempo map."""
    points = song.project['clock']['tempo']
    left, b = seconds, beat
    for k in range(len(points) - 1, -1, -1):
        start, bpm = points[k]
        if start >= b:
            continue
        span = (b - start) * 60 / bpm
        if span >= left:
            return b - left * bpm / 60
        left, b = left - span, start
    return 0.0


# ------------------------------------------------------------------------------------------------ harmony, written once
H = song.harmony
for bar, chords in {
        1: 'D5', 2: 'D5', 3: 'C/D', 4: 'G/D',
        5: 'Dadd9', 6: 'G/D', 7: 'Bm', 8: 'A/C#', 9: 'Am7', 10: 'C', 11: ['G', (2.5, 'Em7')], 12: ['Asus4', (2.5, 'A')],
        13: 'Dadd9', 14: 'G', 15: 'Bm7', 16: 'A/C#', 17: 'Am7', 18: 'C', 19: ['Em7', (2.5, 'A7')], 20: 'D',
        21: 'Bm', 22: 'G', 23: 'D/F#', 24: 'A', 25: 'G', 26: 'D/F#', 27: 'Em7', 28: ['Asus4', (2, 'A')],
        29: 'Em', 30: ['D', (2.5, 'Em')], 31: 'Em7', 32: ['A', (2.5, 'Bm')], 33: 'G', 34: 'F#m', 35: 'Em', 36: ['D', (2.5, 'Em')],
        37: 'Em', 38: ['D', (2.5, 'Em')], 39: 'Em7', 40: ['A', (2.5, 'Bm')], 41: 'G', 42: 'F#m', 43: 'Em', 44: ['D', (2.5, 'Em')],
        45: 'Am7', 46: 'C', 47: 'D', 48: 'Em7', 49: 'G', 50: 'A7', 51: 'A7', 52: 'A',
        53: 'Bb', 54: 'Eb/Bb', 55: 'Gm7', 56: 'F/A', 57: 'Fm/Ab', 58: 'Ab', 59: 'C/G', 60: 'C',
        61: 'C', 62: 'G/B', 63: 'Am7', 64: 'C/G', 65: 'F', 66: 'Gm7', 67: 'Bb', 68: 'C',
        69: 'D', 70: 'D/F#', 71: 'G', 72: 'G/B', 73: 'Bm', 74: 'Bm/A', 75: 'A/C#', 76: 'A',
        77: 'Am7', 78: 'Am7/G', 79: 'C', 80: 'C/E', 81: 'G', 82: 'Em7', 83: 'Asus4', 84: 'A',
        85: 'C', 86: 'G/B', 87: 'D/F#', 88: 'G', 89: 'Bm', 90: 'F#m7', 91: 'G', 92: 'A', 93: 'Bb', 94: 'C', 95: 'D5', 96: 'G/D', 97: 'D'}.items():
    for item in chords if isinstance(chords, list) else [chords]:
        where, symbol = item if isinstance(item, tuple) else (1, item)
        H(bar, where, symbol)


def spans(first, last):
    """The chords from bar `first` to bar `last`, each (beat, beats, parsed), cut at bar lines."""
    out = []
    changes = [(START[b] + beat - 1, symbol, beats) for b, beat, symbol, beats in song.changes()]
    for a, symbol, beats in changes:
        z = a + beats
        for b in range(first, last + 1):
            lo, hi = max(a, START[b]), min(z, START[b + 1])
            if hi - lo > 1e-9:
                out.append((lo, hi - lo, parse(symbol)))
    return sorted(out, key=lambda x: x[0])


def near(pc, low):
    """The lowest pitch of the class at or above `low`."""
    return low + (pc - low) % 12


# ------------------------------------------------------------------------------------------------ the parts
HALL = {'space': 'hall'}
whistle = song.part('whistle', 'melody', 'vcsl_winds 0:74', name='Whistle (soprano recorder)',
                    performance={'legato': {'max_interval': 5, 'glide_ms': 14, 'gap_ms': 25, 'max_notes': 6}, 'bend_range': 7, 'offset_ms': -15},
                    mix={'level_dbfs': -19, 'pan': -0.14, 'highpass': 230, 'reverb_db': -13, **HALL})
fiddle = song.part('fiddle', 'melody', 'vsco 0:40', name='Fiddle',
                   performance={'legato': {'max_interval': 5, 'glide_ms': 18, 'gap_ms': 25, 'max_notes': 6}, 'bend_range': 7, 'offset_ms': -16},
                   mix={'level_dbfs': -20, 'pan': 0.18, 'highpass': 95, 'width': 0.6, 'reverb_db': -14, **HALL})
fiddle_song = song.part('fiddle_song', 'melody', 'vsco 0:40', name='Fiddle, broad lines',
                        performance={'legato': {'mode': 'crossfade', 'crossfade_ms': 90, 'max_interval': 12}, 'bow_change_s': 4, 'offset_ms': -14},
                        mix={'level_dbfs': -20.5, 'pan': 0.18, 'highpass': 130, 'width': 0.6, 'reverb_db': -12, **HALL})
flute = song.part('flute', 'melody', 'vsco 0:73', name='Flute',
                  performance={'legato': {'mode': 'crossfade', 'crossfade_ms': 80, 'max_interval': 12}, 'offset_ms': -28},
                  mix={'level_dbfs': -22, 'pan': -0.06, 'highpass': 200, 'width': 0.5, 'reverb_db': -11, **HALL})
harp = song.part('harp', 'harmony', 'vcsl_world 0:46', name='Folk harp',
                 mix={'level_dbfs': -27, 'pan': -0.34, 'highpass': 36, 'reverb_db': -13, **HALL})
strum = song.part('strum', 'rhythm', 'vcsl_world 0:25', name='Strumstick (the bouzouki part)',
                  performance={'defaults': {'strum': False}},
                  mix={'level_dbfs': -29.5, 'pan': 0.4, 'highpass': 65, 'reverb_db': -17, **HALL})
pizz = song.part('pizz', 'rhythm', 'vsco_strings 2:41', name='Violas pizzicato',
                 performance={'offset_ms': -10},
                 mix={'level_dbfs': -31, 'pan': 0.28, 'highpass': 80, 'reverb_db': -13, 'depth_m': 2, **HALL})
drum = song.part('drum', 'drums', 'vcsl_world 128:25', name='Hand drum, open strokes (two frame drums, as a bodhran)',
                 mix={'level_dbfs': -25.5, 'pan': 0.05, 'highpass': 45, 'reverb_db': -18, 'bus': 'drums', **HALL})
tips = song.part('tips', 'drums', 'vcsl_world 128:25', name='Hand drum, damped strokes',
                 mix={'level_dbfs': -37, 'pan': 0.02, 'highpass': 60, 'reverb_db': -19, 'bus': 'drums', **HALL})
hands = song.part('hands', 'drums', 'vcsl_world 128:25', name='Claps',
                  mix={'level_dbfs': -36, 'pan': -0.2, 'highpass': 350, 'reverb_db': -15, 'bus': 'drums', **HALL})
wood = song.part('wood', 'drums', 'vcsl_world 128:25', name='Wood (slit drums)',
                 mix={'level_dbfs': -36, 'pan': -0.46, 'highpass': 120, 'reverb_db': -15, 'bus': 'drums', **HALL})
shaker = song.part('shaker', 'drums', 'vcsl_world 128:25', name='Shaker (a brush in a tin cup)',
                   mix={'level_dbfs': -40, 'pan': -0.28, 'highpass': 700, 'reverb_db': -19, 'bus': 'drums', **HALL})
bass = song.part('bass', 'bass', 'vsco_extra 3:43', name='Double bass pizzicato', performance={'offset_ms': -26},
                 mix={'level_dbfs': -25, 'pan': 0.04, 'highpass': 24, 'reverb_db': -21, **HALL})
bow = song.part('bow', 'bass', 'vsco_extra 0:43', name='Double bass bowed',
                performance={'offset_ms': -25},
                mix={'level_dbfs': -23.8, 'pan': 0.06, 'highpass': 22, 'reverb_db': -18, 'depth_m': 3, **HALL})
cello = song.part('cello', 'countermelody', 'cello_bigcat 0:42', name='Cello',
                  performance={'legato': {'max_interval': 5, 'glide_ms': 40, 'gap_ms': 30, 'max_notes': 2}, 'bend_range': 7},
                  mix={'level_dbfs': -26.5, 'pan': 0.12, 'highpass': 34, 'reverb_db': -15, **HALL})
celli = song.part('celli', 'harmony', 'vsco_strings 0:42', name='Cellos', performance={'offset_ms': -75, 'legato': {'mode': 'crossfade', 'crossfade_ms': 130, 'max_interval': 12}},
                  mix={'level_dbfs': -25, 'pan': 0.4, 'highpass': 40, 'reverb_db': -13, 'depth_m': 2.5, **HALL})
violas = song.part('violas', 'harmony', 'vsco_strings 0:41', name='Violas', performance={'offset_ms': -75},
                   mix={'level_dbfs': -27.5, 'pan': 0.22, 'highpass': 65, 'reverb_db': -13, 'depth_m': 2.5, **HALL})
violins = song.part('violins', 'countermelody', 'vsco_strings 0:40', name='Violins', performance={'offset_ms': -75, 'legato': {'mode': 'crossfade', 'crossfade_ms': 120, 'max_interval': 12}},
                    mix={'level_dbfs': -24.5, 'pan': -0.42, 'highpass': 120, 'reverb_db': -13, 'depth_m': 2, **HALL})
trem = song.part('trem', 'texture', 'vsco 0:44', name='Strings tremolo', performance={'offset_ms': -60},
                 mix={'level_dbfs': -32, 'pan': -0.15, 'highpass': 100, 'reverb_db': -12, 'depth_m': 3, **HALL})
horn = song.part('horn', 'countermelody', 'iowa_brass 0:60', name='Horn',
                 performance={'legato': {'max_interval': 7, 'glide_ms': 45, 'gap_ms': 40, 'max_notes': 3}, 'bend_range': 9, 'offset_ms': -15},
                 mix={'level_dbfs': -23, 'pan': -0.26, 'highpass': 80, 'reverb_db': -12, 'depth_m': 7, 'facing': 'back', **HALL})
glass = song.part('glass', 'texture', 'vcsl_world 0:92', name='Glass harp',
                  mix={'level_dbfs': -38, 'pan': 0.3, 'highpass': 260, 'reverb_db': -8, **HALL})
timp = song.part('timp', 'accent', 'vcsl 0:47', name='Timpani',
                 mix={'level_dbfs': -25.5, 'pan': -0.1, 'highpass': 36, 'reverb_db': -14, 'depth_m': 8, 'bus': 'ensemble', **HALL})
big = song.part('big', 'drums', 'vcsl 128:48', name='Bass drum, cymbals, tambourine',
                mix={'level_dbfs': -28, 'pan': 0.1, 'highpass': 30, 'reverb_db': -14, 'depth_m': 8, 'bus': 'ensemble', **HALL})

# ------------------------------------------------------------------------------------------------ writing a line
TONGUE = 0.11                # beats between a note and the next one attacked anew (about 45 ms on the road)
GRACE = 0.09                 # a cut or a tap: about 37 ms at the road's tempo
D_SCALE = {2, 4, 6, 7, 9, 11, 1}
PULSES = {(6, 8): (0, 1.5), (7, 8): (0, 1.5, 2.5), (9, 8): (0, 1.5, 3.0), (3, 4): (0, 1, 2)}


def step(pitch, up, scale=D_SCALE):
    p = pitch + (1 if up else -1)
    while p % 12 not in scale:
        p += 1 if up else -1
    return p


def on_pulse(beat):
    bar, where = at(beat)
    return any(abs(where - 1 - x) < 1e-6 for x in PULSES[tuple(song._meter(bar))])


def line(part, bar, text, velocity, phrase, unit=.5, lift=0, tongue=TONGUE, scale=D_SCALE, start=0, octave=0, bends=None, swell=0):
    """A tune written as tokens pitch:units; `|` is for the eye.  Flags after the units: ~ a cut (a short upper grace before
    the note), % a roll (main, upper, main, lower, main over three eighths), _ slurred into the next note across a pulse,
    / tongued after, ! accented, . short, > slid into from below (with `bends`), + a breath after it.  Notes are attacked on
    the meter's pulses and slurred inside them, as a whistle player tongues and a fiddler bows a dance.  `lift` raises the
    velocity toward the line's end, `swell` toward its middle."""
    events, pos = [], START[bar] + start
    for t in [t for t in text.split() if t != '|']:
        name, rest = t.split(':')
        digits = ''.join(c for c in rest if c in '0123456789')
        flags = rest[len(digits):]
        beats = int(digits) * unit
        if name != 'r':
            events.append([pos, beats, pitch_of(name) + 12 * octave, flags])
        pos += beats
    first, end = events[0][0], events[-1][0] + events[-1][1]
    ids = []
    for k, (on, beats, pitch, flags) in enumerate(events):
        nxt = events[k + 1] if k + 1 < len(events) else None
        joined = nxt is not None and abs(nxt[0] - (on + beats)) < 1e-6
        length = beats
        if joined and '~' in nxt[3]:
            length -= GRACE
        if joined:
            slur = ('_' in flags or not on_pulse(nxt[0])) and '/' not in flags and nxt[2] != pitch
            if not slur:
                length -= min(tongue, beats * .4)
        if '+' in flags:
            length -= .6 if unit >= 1 else min(.45, beats * .3)
        if '.' in flags:
            length = min(length, beats * .55)
        place = (on - first) / max(end - first, 1e-9)
        v = velocity + lift * place + swell * (1 - abs(2 * place - 1)) + (4 if abs(at(on)[1] - 1) < 1e-6 else 1 if on_pulse(on) else -3)
        v += 8 if '!' in flags else 0
        if '~' in flags:
            put(part, on - GRACE, step(pitch, True, scale), GRACE, v, phrase=phrase, articulation='cut')
        if '>' in flags and bends is not None:
            bends.append((on, beats))
        if '%' in flags and beats >= 1.5 - 1e-9:
            up, down, e = step(pitch, True, scale), step(pitch, False, scale), .5
            for a, d, p in [(on, e - GRACE, pitch), (on + e - GRACE, GRACE, up), (on + e, e - GRACE, pitch),
                            (on + 2 * e - GRACE, GRACE, down), (on + 2 * e, length - 2 * e, pitch)]:
                ids.append(put(part, a, p, d, v, phrase=phrase, articulation='roll'))
        else:
            ids.append(put(part, on, pitch, length, v, phrase=phrase))
    return ids


# ------------------------------------------------------------------------------------------------ the tune: road (6/8)
slides = []
line(whistle, 2, 'r:4 D5:1 E5:1 | G5:4', 56, 'call')
line(whistle, 4, 'r:3 D5:1 E5:1 G5:1 | A5:2 G5:1 E5:3 | D5:2 E5:1 G5:3+ | B5:2~ A5:1 F#5:3 | E5:2 F#5:1 A5:3+', 78, 'road1a', lift=4)
line(whistle, 9, 'D6:2~ C6:1 A5:2 B5:1 | C6:2~ B5:1 G5:2 A5:1 | B5:2 A5:1 G5:2 E5:1 | A5:5', 84, 'road1b', lift=-4)
line(fiddle, 13, 'A4:2~ G4:1 E4:3> | D4:2 E4:1 G4:2 A4:1 | B4:2~ A4:1 F#4:3% | E4:2 F#4:1 A4:2 B4:1+', 80, 'road2a', lift=4, bends=slides)
line(fiddle, 17, 'D5:2~ C5:1 A4:2 B4:1 | C5:2~ B4:1 G4:2 A4:1 | G4:2 F#4:1 E4:2 C#4:1 | D4:5', 85, 'road2b', lift=-5, bends=slides)
line(whistle, 20, 'r:3 A5:1 G5:1 E5:1', 66, 'crossing_w0')

# the crossing: two bars each, then one, then half a bar
line(whistle, 21, 'F#5:1 B5:1 C#6:1 D6:2~ C#6:1 | B5:2 A5:1 G5:3', 82, 'crossing_w1', lift=-3)
line(fiddle, 23, 'A4:1 D5:1 E5:1 F#5:2~ D5:1 | E5:2 D5:1 C#5:3', 84, 'crossing_f1', lift=-3, bends=slides)
line(whistle, 25, 'D5:1 G5:1 A5:1 B5:2~ A5:1', 83, 'crossing_w2')
line(fiddle, 26, 'A4:1 D5:1 E5:1 F#5:2~ E5:1', 86, 'crossing_f2')
line(whistle, 27, 'G5:1 A5:1 B5:1', 86, 'crossing_w3')
line(fiddle, 27, 'r:3 E5:1 F#5:1 G5:1', 88, 'crossing_f3')
line(whistle, 28, 'D6:2~ C#6:1.', 90, 'crossing_w4')
line(fiddle, 28, 'A5:2 E5:1.', 90, 'crossing_f4')

# ------------------------------------------------------------------------------------------------ the dance (7/8, 3+2+2)
line(fiddle, 29, 'E4:1 F#4:1 G4:1 B4:2~ A4:2 | G4:1 F#4:1 D4:1 E4:4%', 86, 'fair1a', bends=slides)
line(whistle, 30, 'r:3 B5:1 A5:1 G5:1 E5:1', 70, 'fair_w1')
line(fiddle, 31, 'E4:1 F#4:1 G4:1 B4:2~ D5:2 | C#5:1 B4:1 A4:1 B4:4%', 88, 'fair1b')
line(whistle, 32, 'r:3 D6:1 C#6:1 B5:1 F#5:1', 72, 'fair_w2')
line(fiddle, 33, 'D5:1 B4:1 G4:1 A4:2 B4:2~ | C#5:1 A4:1 F#4:1 G4:2 A4:2~ | B4:1 G4:1 E4:1 F#4:2 G4:2~ | A4:1 F#4:1 D4:1 E4:4+', 88, 'fair1c', lift=-3)
line(whistle, 36, 'r:3 B5:1 A5:1 F#5:1 D5:1 | E5:1 F#5:1 G5:1 B5:2~ A5:2 | G5:1 F#5:1 D5:1 E5:4%', 80, 'fair2a')
line(fiddle, 38, 'r:3 B4:1 A4:1 G4:1 E4:1', 74, 'fair_f1')
line(whistle, 39, 'E5:1 F#5:1 G5:1 B5:2~ D6:2 | C#6:1 B5:1 A5:1 B5:4%', 83, 'fair2b')
line(fiddle, 40, 'r:3 D5:1 C#5:1 B4:1 F#4:1', 76, 'fair_f2')
line(whistle, 41, 'D6:1 B5:1 G5:1 A5:2 B5:2~ | C#6:1 A5:1 F#5:1 G5:2 A5:2~ | B5:1 G5:1 E5:1 F#5:2 G5:2~ | A5:1 F#5:1 D5:1 E5:4+', 84, 'fair2c')
line(fiddle, 41, 'B4:1 G4:1 D4:1 F#4:2 G4:2 | A4:1 F#4:1 C#4:1 E4:2 F#4:2 | G4:1 E4:1 B3:1 D4:2 E4:2 | F#4:1 D4:1 A3:1 B3:4+', 78, 'fair2c_f')

# the volley: a bar each on rising roots, then thrown and caught inside the bar, then both
line(whistle, 45, 'E5:1 F#5:1 G5:1 B5:2~ A5:2', 84, 'volley1')
line(fiddle, 46, 'G4:1 A4:1 B4:1 D5:2~ C5:2', 88, 'volley2')
line(whistle, 47, 'A5:1 B5:1 C#6:1 E6:2~ D6:2', 88, 'volley3')
line(fiddle, 48, 'B4:1 C#5:1 D5:1 F#5:2~ E5:2', 91, 'volley4')
line(whistle, 49, 'D5:1 E5:1 F#5:1', 86, 'volley5')
line(fiddle, 49, 'r:3 A5:2~ G5:2', 90, 'volley5')
line(fiddle, 50, 'E5:1 F#5:1 G5:1', 90, 'volley6')
line(whistle, 50, 'r:3 B5:2~ A5:2', 88, 'volley6')
line(whistle, 51, 'E5:1 F#5:1 G5:1 A5:1/ B5:1 C#6:1/ D6:1 | E6:6', 90, 'volley7', lift=3)
line(fiddle, 51, 'E4:1 F#4:1 G4:1 A4:1/ B4:1 C#5:1/ D5:1 | E5:6', 94, 'volley7', lift=3)

# ------------------------------------------------------------------------------------------------ the air (9/8)
line(flute, 53, 'D5:3 F5:2 Eb5:1 D5:3 | Eb5:3 Bb5:2 A5:1 G5:3+', 66, 'air1', tongue=0, lift=4)
line(flute, 55, 'D5:3 Bb5:2 A5:1 G5:3 | C5:3 C6:2 Bb5:1 A5:3+', 72, 'air2', tongue=0, lift=3)
line(fiddle_song, 57, 'C5:3 Ab5:2 G5:1 F5:3+', 70, 'air3', tongue=0)
line(fiddle_song, 58, 'Eb5:3 Eb6:2 Db6:1 C6:6 B5:2 A5:1 G5:3', 80, 'air4', tongue=0, lift=-14)
line(flute, 60, 'A5:2 G5:1 E5:5', 62, 'air5', tongue=0, lift=-4)

# ------------------------------------------------------------------------------------------------ the descent (6/8)
line(fiddle, 61, 'A4:2 G4:1 E4:3> | D4:2 E4:1 G4:3+', 74, 'down1', lift=3, bends=slides)
line(whistle, 63, 'D6:2~ C6:1 A5:3 | G5:2 A5:1 C6:3+', 78, 'down2', lift=3)
line(fiddle, 65, 'C5:2 D5:1 F5:3', 86, 'down3', lift=3, bends=slides)
line(whistle, 66, 'F5:2 G5:1 Bb5:3', 85, 'down4', lift=3)
line(fiddle, 67, 'F4:1 G4:1 A4:1 Bb4:1 C5:1 D5:1 | E5:3+ D5:1 E5:1 G5:1', 84, 'down5', lift=5)
line(flute, 67, 'F5:1 G5:1 A5:1 Bb5:1 C6:1 D6:1 | E6:3+', 84, 'down5', tongue=0, lift=8)

# ------------------------------------------------------------------------------------------------ arrival and harbour (3/4)
TUNE = 'A5:2 G5:1 | E5:3 | D5:2 E5:1 | G5:3+ | B5:2 A5:1 | F#5:3 | E5:2 F#5:1 | A5:3+'
TUNE2 = 'D6:2 C6:1 | A5:2 B5:1 | C6:2 B5:1 | G5:3+ | B5:2 A5:1 | G5:2 E5:1 | A5:4+ B5:1 C#6:1'
TOP = 'E6:2 D6:1 | B5:3 | A5:2 B5:1 | D6:3+ | F#6:2 E6:1 | C#6:3 | B5:2 C#6:1 | E6:3+'
HOME = 'D6:1 F6:2 | E6:1 G6:2+ | A6:2 G6:1 | E6:3 | D6:7'
line(whistle, 68, 'r:3 D5:1 E5:1 G5:1', 88, 'arrive0', lift=4)
line(whistle, 69, TUNE.replace('B5:2', 'B5:2~'), 90, 'arrive1', unit=1, tongue=.09)
line(whistle, 77, TUNE2.replace('D6:2', 'D6:2~').replace('C6:2 B5', 'C6:2~ B5'), 93, 'arrive2', unit=1, tongue=.09, lift=3)
line(whistle, 85, TOP.replace('F#6:2', 'F#6:2~'), 97, 'harbour1', unit=1, tongue=.09, lift=4)
line(whistle, 93, HOME, 104, 'harbour2', unit=1, tongue=.07, lift=4)
line(fiddle_song, 69, TUNE, 94, 'arrive1', unit=1, tongue=0)
line(violins, 69, TUNE, 82, 'arrive1', unit=1, tongue=0, lift=4)
line(violins, 77, TUNE2, 88, 'arrive2', unit=1, tongue=0, lift=4)
line(violins, 85, TOP, 96, 'harbour1', unit=1, tongue=0, octave=-1, lift=4)
line(violins, 93, HOME, 106, 'harbour2', unit=1, tongue=0, octave=-1, lift=2)
line(flute, 77, TUNE2, 84, 'arrive2', unit=1, tongue=0, lift=4)
line(flute, 85, TOP, 92, 'harbour1', unit=1, tongue=0, lift=4)
line(flute, 93, HOME, 102, 'harbour2', unit=1, tongue=0, lift=4)
line(fiddle_song, 93, HOME, 104, 'harbour2', unit=1, tongue=0, octave=-1, lift=2)

# the dance strand: the fiddle's eighths inside the broad three
for bar, text in {77: 'E4:1 F#4:1 G4:1 B4:1 A4:2', 79: 'G4:1 A4:1 C5:1 D5:1 C5:2', 81: 'D4:1 E4:1 G4:1 A4:1 G4:2',
                  82: 'B4:1 C#5:1 D5:1 F#5:1 E5:2', 83: 'E4:1 F#4:1 G4:1 B4:1 A4:2', 84: 'A4:1 B4:1 C#5:1 D5:1 E5:1 F#5:1'}.items():
    line(fiddle, bar, text, 84 + (bar - 77), f'braid{bar}')
line(fiddle, 85, 'G4:1 A4:1 C5:1 E5:1 D5:1 C5:1 | D4:1 E4:1 G4:1 B4:1 A4:1 G4:1 | A4:1 B4:1 D5:1 F#5:1 E5:1 D5:1 | D5:1 E5:1 G5:1 B5:1 A5:1 G5:1',
     90, 'braid85', lift=4)
line(fiddle, 89, 'F#4:1 A4:1 B4:1 D5:1 C#5:1 B4:1 | C#5:1 B4:1 A4:1 C#5:1 E5:1 F#5:1 | D5:1 E5:1 G5:1 B5:1 A5:1 G5:1 | E5:1 F#5:1 A5:1 C#6:1 B5:1 A5:1',
     94, 'braid89', lift=5)

# the air strand: horn, and the cello an octave under it, in the bars where the tune holds, its triplets kept inside the three
AIR = {70: ('F#4', 'A4', 'G4', 'F#4'), 72: ('G4', 'D5', 'C#5', 'B4'), 74: ('F#4', 'D5', 'C#5', 'B4'), 76: ('E4', 'E5', 'D5', 'C#5'),
       78: ('E4', 'C5', 'B4', 'A4'), 80: ('G4', 'E5', 'D5', 'C5'), 82: ('E4', 'B4', 'A4', 'G4'),
       86: ('G4', 'D5', 'C5', 'B4'), 88: ('G4', 'D5', 'C5', 'B4'), 90: ('F#4', 'E5', 'D5', 'C#5'), 92: ('E4', 'E5', 'D5', 'C#5')}
for bar, tones in AIR.items():
    v = 84 + (bar - 70) * .7
    for k, (off, beats) in enumerate([(0, 1), (1, 2 / 3), (1 + 2 / 3, 1 / 3), (2, 1)]):
        p = pitch_of(tones[k])
        put(horn, START[bar] + off, p, beats if k < 3 else .94, v + (5 if k == 1 else 0), phrase=f'air{bar}')
        put(cello, START[bar] + off, p - 12, beats if k < 3 else .94, v - 4 + (4 if k == 1 else 0), phrase=f'air{bar}')
for k, (p, v) in enumerate([('A4', 88), ('C#5', 90), ('E5', 92)]):
    put(horn, START[84] + k, p, 1 if k < 2 else .94, v, phrase='air84')
HORN_HOME = [(0, 1, 'F4'), (1, 1.95, 'Bb4'), (3, 1, 'G4'), (4, 1.95, 'C5'), (6, 2, 'A4'), (8, 1, 'G4'), (9, 2.95, 'E4'), (12, 7, 'D4')]
CELLO_HOME = [(0, 1, 'D4'), (1, 1.95, 'F4'), (3, 1, 'E4'), (4, 1.95, 'G4'), (6, 2, 'A3'), (8, 1, 'G3'), (9, 2.95, 'E3'), (12, 7, 'D3')]
for k, (off, beats, p) in enumerate(HORN_HOME):
    put(horn, START[93] + off, p, beats, 100 + (4 if k >= 4 else k), phrase='harbour2')
for k, (off, beats, p) in enumerate(CELLO_HOME):
    put(cello, START[93] + off, p, beats, 98 + (4 if k >= 4 else k), phrase='harbour2')

# ------------------------------------------------------------------------------------------------ bass, pizzicato
def fifth_of(info):
    q = QUALITIES[info['quality']]
    return (info['root'] + (7 if 7 in q else 6 if 6 in q else 8)) % 12


def bass_bars(first, last, pattern, velocity):
    """`pattern(bar, offset, beats, info)` gives (offset, pitch, beats, velocity offset) for each chord span of the bar."""
    for a, beats, info in spans(first, last):
        bar = at(a)[0]
        for off, pitch, length, dv in pattern(bar, a - START[bar], beats, info):
            put(bass, a + off, pitch, length, velocity + dv)


def road_bass(bar, off, beats, info):
    r = near(info['bass'], 33)            # A1 to G sharp 2
    f = near(fifth_of(info) if info['bass'] == info['root'] else info['root'], 33)
    if beats <= 1.5:
        return [(0, r, beats * .9, 0)]
    if bar % 4 == 0:                       # the fourth bar of a phrase leans on the last eighth
        return [(0, r, 1.4, 0), (1.5, f, .9, -8), (2.5, r, .45, -12)]
    if bar % 2:
        return [(0, r, 1.4, 0), (1.5, f, 1.2, -9)]
    return [(0, r, .9, 0), (1, r, .45, -16), (1.5, f, 1.2, -7)]


bass_bars(5, 27, road_bass, 75)
put(bass, START[28], 'A1', .9, 78)
put(bass, START[28] + 1, 'A1', .45, 79)


def fair_bass(bar, off, beats, info):
    r = near(info['bass'], 31)
    f = near(fifth_of(info), 31)
    if abs(beats - 3.5) < 1e-6:
        return [(0, r, 1.3, 2), (1.5, f, .9, -8), (2.5, r if bar % 2 else f, .9, -3)]
    if off < 1e-6:
        return [(0, r, 1.3, 2)]
    return [(0, r, .9, -2), (1, f, .9, -8)]


bass_bars(29, 50, fair_bass, 76)
for k, off in enumerate([0, 1.5, 2.5]):
    put(bass, START[51] + off, 'A1', .9, 74 + 2 * k)
put(bass, START[52], 'A1', 2.5, 79)


# ------------------------------------------------------------------------------------------------ low strings
def sing(part, bar, text, velocity, phrase, unit=.5, lift=0):
    """A supporting line: every note held to the next."""
    pos, notes = START[bar], []
    for t in [t for t in text.split() if t != '|']:
        name, n = t.split(':')
        if name != 'r':
            notes.append((pos, int(n) * unit, name))
        pos += int(n) * unit
    a, z = notes[0][0], notes[-1][0] + notes[-1][1]
    for on, beats, name in notes:
        put(part, on, name, beats - .04, velocity + lift * (on - a) / max(z - a, 1e-9), phrase=phrase)


sing(cello, 1, 'D3:24', 50, 'drone', lift=2)
sing(cello, 9, 'A3:6 | G3:6 | B3:3 G3:3 | D3:3 E3:3', 64, 'road1', lift=-4)
sing(cello, 13, 'F#3:6 | G3:3 B3:3 | D4:3 B3:3 | C#3:3 E3:3 | A3:6 | G3:3 E3:3 | E3:3 C#3:3 | D3:6', 66, 'road2', lift=2)
sing(cello, 21, 'F#3:3 D3:3 | B3:3 G3:3 | A3:3 F#3:3 | E3:3 A3:3 | B3:3 G3:3 | A3:3 F#3:3 | G3:3 E3:3 | E3:3', 72, 'crossing', lift=6)


def fair_drone(first, last, velocity):
    """The cello's pedal under the dance: root, fifth and root on the three pulses."""
    for bar in range(first, last + 1):
        root = near(parse(song.chord_at(bar, 1))['root'], 50)          # D3 upward
        put(cello, START[bar], root, 1.35, velocity + (4 if bar % 2 else 0), phrase='dance')
        put(cello, START[bar] + 1.5, near(fifth_of(parse(song.chord_at(bar, 2.5))), 52), .9, velocity - 10, phrase='dance')
        put(cello, START[bar] + 2.5, near(parse(song.chord_at(bar, 3.5))['root'], 50), .92, velocity - 4, phrase='dance')


fair_drone(29, 50, 72)
sing(cello, 51, 'A3:7 | A3:6', 84, 'volley', lift=6)
# the moor: the cello sinks by step under the two singers, the bass holds
sing(cello, 53, 'Bb3:9 | G3:6 Bb3:3 | D4:6 Bb3:3 | A3:6 F3:3 | F3:6 Ab3:3 | Eb3:6 C3:3 | E3:6 G3:3 | E3:6 C3:3', 60, 'moor', lift=4)
sing(bow, 53, 'Bb1:9 | Bb1:9 | G1:9 | A1:9 | Ab1:9 | Ab1:9 | G1:9 | C2:9', 60, 'moor', lift=4)
sing(cello, 61, 'E3:3 G3:3 | D3:3 G3:3 | C3:3 E3:3 | G3:6 | A3:3 F3:3 | G3:3 Bb3:3 | D4:6 | E4:3 r:3', 66, 'descent', lift=22)
sing(bow, 61, 'C2:6 | B1:6 | A1:6 | G1:6 | F1:6 | G1:6 | Bb1:6 | C2:4', 64, 'descent', lift=22)
# arrival: bowed bass on the roots, walking into the turns
sing(bow, 69, 'D2:3 | F#2:2 F#2:1 | G2:3 | B1:2 A1:1 | B1:3 | A1:2 B1:1 | C#2:3 | A1:2 B1:1', 90, 'arrival', unit=1)
sing(bow, 77, 'A1:3 | G1:2 E1:1 | C2:3 | E2:2 F#2:1 | G2:2 D2:1 | E2:3 | A1:3 | A1:2 B1:1', 92, 'arrival', unit=1, lift=4)
sing(bow, 85, 'C2:3 | B1:3 | F#1:3 | G1:2 A1:1 | B1:3 | F#1:3 | G1:3 | A1:3 | Bb1:3 | C2:3 | D2:3 | D2:3 | D2:7', 96, 'harbour', unit=1, lift=8)
# cellos (section): an octave above the bass and a moving tenor into each change
sing(celli, 69, 'D3:2 A3:1 | F#3:2 A3:1 | G3:2 D4:1 | B2:2 D3:1 | B2:2 F#3:1 | A2:2 D3:1 | C#3:2 E3:1 | A2:2 E3:1', 80, 'arrival', unit=1)
sing(celli, 77, 'A2:2 E3:1 | G2:2 C3:1 | C3:2 G3:1 | E3:3 | G2:2 D3:1 | E3:2 B2:1 | A2:2 D3:1 | A2:2 E3:1', 84, 'arrival', unit=1, lift=4)
sing(celli, 85, 'C3:2 G3:1 | B2:2 D3:1 | F#2:2 D3:1 | G2:2 D3:1 | B2:2 F#3:1 | F#2:2 C#3:1 | G2:2 D3:1 | A2:2 E3:1 | Bb2:2 F3:1 | C3:2 G3:1 | D3:3 | G3:3 | D3:7', 92, 'harbour', unit=1, lift=8)


# violas: three voices led from chord to chord; on the moor two, soft, from the third bar
def overlapping(parts, a, z, least=.45):
    out = []
    for p in parts:
        for n in p.track['notes']:
            if min(z, n['on'] + n['duration']) - max(a, n['on']) >= least:
                out.append(n['pitch'])
    return sorted(set(out))


def led(first, last, voices, lo, hi, parts, start=None, ceilings=None):
    """Voicings for the chords of bars first to last, voiced against what `parts` sound there."""
    chords = spans(first, last)
    return chords, voice_lead([c['symbol'] for _, _, c in chords], voices=voices, low=lo, high=hi, start=start, thin=voices < 3,
                              against=[overlapping(parts, a, a + b) for a, b, _ in chords], ceilings=ceilings)


chords, voicing = led(55, 60, 2, 53, 65, [flute, fiddle_song, cello, bow])
for (a, beats, _), v in zip(chords, voicing):
    for j, p in enumerate(v):                      # the lower voice enters a dotted quarter after the upper
        late = 1.5 if j == 0 and a < START[60] else 0
        put(violas, a + late, p, beats - late - .05, 50 + (a - START[55]) / 3)
chords, voicing = led(69, 97, 3, 52, 70, [whistle, fiddle_song, violins, horn, cello, celli, bow])
for (a, beats, info), v in zip(chords, voicing):
    bar = at(a)[0]
    vel = 74 + (bar - 69) * .9
    for j, p in enumerate(v):
        if bar == 97:
            put(violas, a, p, 7, vel)
        elif beats >= 2.9 and j == 1 and bar % 2 == 0 and bar < 93:   # the middle voice re-bows on the third beat of the even bars
            put(violas, a, p, 1.95, vel)
            put(violas, a + 2, p, .95, vel - 4)
        else:
            put(violas, a, p, beats - .05, vel)

# tremolo on the way down: the chord tones gather from below
for bar, tones, v in [(63, ['C4', 'E4'], 46), (64, ['C4', 'E4', 'G4'], 52), (65, ['C4', 'F4', 'A4'], 60), (66, ['D4', 'G4', 'Bb4'], 66),
                      (67, ['D4', 'F4', 'Bb4'], 72)]:
    for p in tones:
        put(trem, START[bar], p, 2.95, v)
for p in ['E4', 'G4', 'C5']:
    put(trem, START[68], p, 1.9, 82)


# ------------------------------------------------------------------------------------------------ harp
def ladder(info, floor, top):
    """The chord's tones from its bass upward; none within a fourth of the bass, and no third under a tenth."""
    b = near(info['bass'], floor)
    third = {(info['root'] + i) % 12 for i in (3, 4)}
    return [b] + [p for p in range(b + 5, top + 1) if p % 12 in info['pcs'] and not (p < b + 10 and p % 12 in third)]


CHANGES = sorted(START[b] + beat - 1 for b, beat, _, _ in song.changes()) + [START[BARS + 1]]


def damped(beat, beats):
    """A harp tone's length: it rings, and the hand damps it where the chord changes."""
    return min(beats, next(c for c in CHANGES if c > beat + 1e-6) - beat)


def harp_run(a, info, floor, top, steps, velocity, ring=1.4):
    """`steps`: (offset, rung, velocity offset[, beats])."""
    rungs = ladder(info, floor, top)
    for s in steps:
        off, k, dv = s[:3]
        put(harp, a + off, rungs[min(k, len(rungs) - 1)], damped(a + off, s[3] if len(s) > 3 else ring), velocity + dv)


ROLL6 = [(0, 0, 10, 2.8), (.5, 1, -4), (1, 2, 0), (1.5, 3, 3), (2, 2, -5, .9), (2.5, 4, -2)]
ROLL6B = [(0, 0, 10, 2.8), (.5, 2, -4), (1, 3, 0, .9), (1.5, 4, 4), (2, 3, -4, .9), (2.5, 2, -3)]
HALF6 = [(0, 0, 8), (.5, 1, -4), (1, 2, 0)]
for bar in range(1, 5):                            # the wheel: open fifths, a little fuller each bar
    info = parse(song.chord_at(bar, 1))
    harp_run(START[bar], info, 50, 76, [(0, 0, 10, 2.8), (.5, 1, -4, .9), (1, 2, 0, .9), (1.5, 1, 2, 1), (2, 2, -5, 1), (2.5, 3, -2)][:6 if bar > 1 else 5], 58 + bar * 2)
for a, beats, info in spans(5, 12):
    bar = at(a)[0]
    if beats < 2:
        harp_run(a, info, 50, 74, HALF6, 58)
    else:
        harp_run(a, info, 50, 76, ROLL6 if bar % 2 else ROLL6B, 60)
# under the fiddle's low tune the harp goes up: dyads between its notes
chords, voicing = led(13, 20, 2, 71, 81, [fiddle, cello])
for (a, beats, info), v in zip(chords, voicing):
    bar = at(a)[0]
    put(harp, a, near(info['bass'], 55), min(beats, 2.6), 58)
    for off, dv in ([(1, 0), (2.5, -5)] if bar % 2 else [(.5, -6), (1.5, 2), (2.5, -3)]):
        if off < beats - .4:
            for p in v:
                put(harp, a + off, p, .9, 54 + dv)
# the crossing: sweeps up over two beats, then down
for a, beats, info in spans(21, 27):
    bar = at(a)[0]
    order = [0, 1, 2, 3, 4, 5] if bar % 2 else [0, 4, 3, 2, 3, 1]
    harp_run(a, info, 50, 79, [(.5 * k, r, 9 if k == 0 else (2 if k == 3 else -3), 2.4 if k == 0 else .95) for k, r in enumerate(order)], 64)
harp_run(START[28], parse('A'), 50, 76, [(0, 0, 10, 1.2), (.5, 2, 0, .8), (1, 3, 4, .6)], 70)
# the fair: silent through the fiddle's dance; under the whistle's, dyads on the two short beats
chords, voicing = led(37, 44, 2, 64, 76, [whistle, fiddle, cello])
for (a, beats, info), v in zip(chords, voicing):
    bar = at(a)[0]
    off0 = a - START[bar]
    for off in ((1.5, 2.5) if bar < 41 else (0, 2.5)):   # with the thirds of bars 41-44 they leave the passing beat free
        if off0 - 1e-6 <= off < off0 + beats - .4:
            for p in v:
                put(harp, START[bar] + off, p, .8, 58 + (4 if off == 2.5 else 0))
# volley: one spread chord a bar on the long beat, thrown higher each time
for k, bar in enumerate(range(45, 51)):
    info = parse(song.chord_at(bar, 1))
    for j, p in enumerate(ladder(info, 52 + k, 84)[0:5]):
        put(harp, START[bar], p, 1.6, 60 + 2 * k, timing_ms=12 * j)
for j, p in enumerate([57, 64, 69, 73, 76, 81]):
    put(harp, START[52], p, 3.2, 76, timing_ms=13 * j)
# the moor: a slow hand
for a, beats, info in spans(53, 60):
    bar = at(a)[0]
    floor = 46 if bar not in (56, 59) else 48
    if bar % 2:
        steps = [(0, 0, 6, 4.4), (.5, 1, -2, 3.8), (1, 2, 0, 3.4), (1.5, 3, 2, .9), (3, 4, 3, 1.5), (3.5, 3, -4, 1)]
    else:
        steps = [(0, 0, 6, 4.4), (.75, 2, -2, 3.4), (1.5, 3, 2, 2.4), (2.5, 4, -2, 2), (3, 5, 3, 1.5), (4, 3, -4, .5)]
    harp_run(a, info, floor, 74, steps, 54)
# the descent: the wheel again, gathering
for a, beats, info in spans(61, 67):
    bar = at(a)[0]
    harp_run(a, info, 50, 76, ROLL6 if bar % 2 else ROLL6B, 52 + (bar - 61) * 4)
harp_run(START[68], parse('C'), 48, 76, [(0, 0, 8, 1.4), (.5, 2, 0, 1), (1, 4, 4, .5)], 82)
# arrival: two octaves in eighths, up and over; in the harbour from lower and higher
for a, beats, info in spans(69, 92):
    bar = at(a)[0]
    top = 78 if bar < 85 else 84
    order = [0, 1, 2, 3, 4, 3] if bar % 2 else [0, 2, 3, 4, 3, 2]
    if bar >= 85:
        order = [0, 1, 3, 4, 5, 6] if bar % 2 else [0, 2, 4, 6, 5, 3]
    harp_run(a, info, 50, top, [(.5 * k, r, 10 if k == 0 else (3 if k == 3 else -2), 2.6 if k == 0 else .95) for k, r in enumerate(order)],
             62 + (bar - 69) * .6)
for bar in (93, 94):                               # sixteenths up and over into the last turn
    info = parse(song.chord_at(bar, 1))
    rungs = ladder(info, 46, 84)
    for k in range(12):
        put(harp, START[bar] + .25 * k, rungs[min(k, len(rungs) - 1)] if k < 9 else rungs[max(0, len(rungs) - 1 - (k - 8))], .24 if k else 2.5, 72 + k)
for j, p in enumerate([38, 50, 57, 62, 69, 74, 81]):
    put(harp, START[95], p, 2.9, 84, timing_ms=11 * j)
for j, p in enumerate([38, 50, 57, 62, 66, 69, 74, 78, 81, 86]):      # up through the last chord
    put(harp, START[97] + .16 * j, p, 3.4 - .16 * j, 84 - j)
for j, p in enumerate([62, 66, 69, 74, 69, 66, 62, 69, 74, 78, 81]):
    put(harp, START[98] + .5 * j + .5, p, min(2.5, 6 - .5 * j - .5), 76 - 2 * j + (4 if j == 10 else 0))


# ------------------------------------------------------------------------------------------------ plucked strings
def strums(first, last, lo, hi, pattern, velocity, voices=3):
    chords, voicing = led(first, last, voices, lo, hi, [whistle, fiddle, flute, cello, bass])
    for (a, beats, info), v in zip(chords, voicing):
        bar = at(a)[0]
        off0 = a - START[bar]
        for off, up, dv in pattern(bar):
            if not off0 - 1e-6 <= off < off0 + beats - 1e-6:
                continue
            strings = sorted(v, reverse=up)
            if up:
                strings = strings[:2]
            elif dv >= 0 and bar % 2:              # the drone string under the strong strokes
                low_d = near(info['root'], 48)
                if low_d < min(strings) - 4:
                    strings = [low_d] + strings
            for j, p in enumerate(strings):
                drone = not up and len(strings) > voices and j == 0
                put(strum, START[bar] + off, p, 1.4 if drone else .46 if up else .48, velocity + dv - (2 * j if up else 0), timing_ms=(6 if up else 8) * j)


def six(bar):
    base = [(0, False, 6), (1, True, -12), (1.5, False, 0), (2.5, True, -8)]
    return base + ([(2, True, -16)] if bar % 4 == 0 else [])


def seven(bar):
    base = [(0, False, 6), (1, True, -10), (1.5, False, 2), (2.5, False, 4), (3, True, -10)]
    return base + ([(2, True, -14)] if bar % 2 == 0 else [])


def three(bar):
    return [(0, False, 8), (1, False, -4), (1.5, True, -10), (2, False, -2), (2.5, True, -10)] if bar % 2 else [(0, False, 6), (.5, True, -14), (1.5, False, 2), (2.5, True, -8)]


strums(13, 20, 52, 67, six, 68)
strums(21, 27, 55, 69, six, 74)
for j, p in enumerate([57, 62, 64, 69]):
    put(strum, START[28], p, .9, 84, timing_ms=8 * j)
for j, p in enumerate([57, 61, 64, 69]):
    put(strum, START[28] + 1, p, .3, 86, timing_ms=7 * j)
strums(29, 36, 52, 67, seven, 74)
strums(37, 44, 54, 69, seven, 77)
strums(45, 51, 54, 70, seven, 82)
for j, p in enumerate([57, 61, 64, 69]):
    put(strum, START[52], p, 2.5, 96, timing_ms=9 * j)
strums(65, 67, 54, 69, six, 66)
strums(69, 84, 57, 71, three, 74)
strums(85, 92, 57, 72, three, 82)
for bar, tones in [(93, [58, 62, 65, 70]), (94, [60, 64, 67, 72]), (95, [57, 62, 69, 74]), (96, [59, 62, 67, 71]), (97, [57, 62, 66, 69])]:
    for off in ((0, 1, 2) if bar < 95 else (0,)):
        for j, p in enumerate(tones):
            put(strum, START[bar] + off, p, .9 if bar < 95 else 2.6, 92 - (8 if off else 0), timing_ms=9 * j)

# violas pizzicato: the two short beats of the fair, off the bass
chords, voicing = led(29, 50, 2, 55, 66, [whistle, fiddle, cello, bass])
for (a, beats, info), v in zip(chords, voicing):
    bar = at(a)[0]
    off0 = a - START[bar]
    for off, dv in ([(1.5, 0), (2.5, 4)] if bar < 37 else [(1, -10), (1.5, 0), (2.5, 4), (3, -8)]):
        if off0 - 1e-6 <= off < off0 + beats - 1e-6:
            for p in v:
                put(pizz, START[bar] + off, p, .4, 66 + dv + (6 if bar >= 45 else 0))
# and in the crossing they answer on the half bar
chords, voicing = led(21, 27, 2, 55, 66, [whistle, fiddle, cello, bass, strum])
for (a, beats, info), v in zip(chords, voicing):
    for off in (1, 2.5):
        for p in v:
            put(pizz, a + off, p, .4, 60 if off == 1 else 66)

# ------------------------------------------------------------------------------------------------ hand drum
L, LM, S_, SM = 35, 36, 37, 38          # frame drum large, large muted, small, small muted


def hit(part, bar, off, key, velocity):
    put(part, START[bar] + off, key, .2, velocity)


def stroke(bar, off, key, v):
    """A stroke of the hand drum at strength v (about 30 to 120), on the velocities that play it evenly: the open strokes stay in the
    recorded loud take (64 up; the soft one lies 18 dB under it), the small drum higher than the large, the damped strokes apart."""
    if key == L:
        hit(drum, bar, off, key, min(122, 68 + (v - 40) * .6))
    elif key == S_:
        hit(drum, bar, off, key, min(125, 78 + (v - 40) * .62))
    elif key == LM:
        hit(tips, bar, off, key, min(100, 46 + (v - 40) * .7))
    else:
        hit(tips, bar, off, key, min(124, 92 + (v - 36) * .9))


JIG_A = [(0, L, 92), (.5, SM, 40), (1, S_, 60), (1.5, LM, 72), (2, SM, 38), (2.5, S_, 64)]
JIG_B = [(0, L, 88), (.5, SM, 38), (1, SM, 48), (1.5, L, 78), (2, S_, 52), (2.5, S_, 74)]
JIG_F = [(0, L, 92), (.5, SM, 42), (1, S_, 64), (1.5, S_, 70), (1.75, SM, 46), (2, S_, 66), (2.25, SM, 50), (2.5, L, 84)]
LIGHT = [(0, L, 74), (1, S_, 44), (1.5, LM, 56), (2.5, S_, 50)]


def jig(first, last, scale=1.0, light=False):
    for bar in range(first, last + 1):
        if light:
            pattern = LIGHT if bar % 2 else LIGHT + [(2, SM, 36)]
        else:
            pattern = JIG_F if (bar - first) % 8 == 7 else JIG_B if bar % 2 == 0 else JIG_A
        for off, key, v in pattern:
            stroke(bar, off, key, v * scale)


for off, key, v in [(1.5, LM, 60), (2.5, S_, 54)]:
    stroke(2, off, key, v)
jig(3, 4, .86, light=True)
jig(5, 12, .9, light=True)
jig(13, 20, .94)
jig(21, 27, 1.0)
for off, key, v in [(0, L, 100), (1, L, 104), (1.5, S_, 70), (1.75, SM, 56), (2, S_, 78), (2.25, S_, 84), (2.5, L, 92), (2.75, S_, 98)]:
    stroke(28, off, key, v)
SEVEN_A = [(0, L, 96), (.5, SM, 42), (1, S_, 58), (1.5, L, 82), (2, S_, 52), (2.5, LM, 84), (3, S_, 62)]
SEVEN_B = [(0, L, 92), (.5, SM, 44), (1, S_, 62), (1.5, LM, 76), (2, SM, 46), (2.5, L, 88), (3, S_, 58), (3.25, S_, 66)]
SEVEN_F = [(0, L, 96), (.5, S_, 60), (1, S_, 70), (1.5, L, 86), (2, S_, 68), (2.5, S_, 76), (2.75, S_, 62), (3, S_, 82), (3.25, S_, 88)]
for bar in range(29, 51):
    pattern = SEVEN_F if bar in (36, 44, 48) else SEVEN_B if bar % 2 == 0 else SEVEN_A
    for off, key, v in pattern:
        stroke(bar, off, key, v * (.92 if bar < 37 else 1.0 if bar < 45 else 1.06))
for k in range(14):                                # bar 51: both drums climb with the run
    stroke(51, .25 * k, S_ if k % 2 else L, 50 + 3.6 * k)
stroke(52, 0, L, 120)
stroke(52, 0, S_, 108)
# the moor: a heart under the fiddle, then the wheel far off
for bar, off, v in [(57, 0, 66), (57, 3, 54), (58, 0, 70), (58, 3, 56), (59, 0, 70), (59, 3, 58), (60, 0, 72), (60, 3, 66), (60, 3.5, 54), (60, 4, 72)]:
    stroke(bar, off, LM, v)
for bar in range(61, 68):
    pattern = LIGHT if bar < 63 else JIG_B if bar % 2 == 0 else JIG_A
    for off, key, v in pattern:
        stroke(bar, off, key, v * (.8 + .045 * (bar - 61)))
for k in range(4):
    stroke(68, .375 * k, S_ if k % 2 else L, 80 + 5 * k)
THREE_A = [(0, L, 100), (1, S_, 62), (1.5, SM, 46), (2, S_, 70), (2.5, S_, 58)]
THREE_B = [(0, L, 92), (.5, SM, 44), (1, S_, 56), (1.5, L, 84), (2, SM, 48), (2.5, S_, 76)]   # the old six-eight inside the three
for bar in range(69, 93):
    pattern = THREE_B if bar % 4 == 0 else THREE_A
    if bar in (76, 84, 92):
        pattern = [(0, L, 100), (.5, S_, 62), (1, S_, 72), (1.5, S_, 80), (1.75, S_, 66), (2, S_, 84), (2.25, S_, 74), (2.5, S_, 92), (2.75, S_, 98)]
    for off, key, v in pattern:
        stroke(bar, off, key, v * (.94 if bar < 77 else 1.0 if bar < 85 else 1.08))
for bar in (93, 94):
    for off, key, v in [(0, L, 112), (1, S_, 84), (1.5, S_, 72), (2, L, 100), (2.5, S_, 90)]:
        stroke(bar, off, key, v)
stroke(95, 0, L, 120)
stroke(96, 0, L, 92)
for k in range(8):
    stroke(96, 1 + .25 * k, S_, 50 + 8 * k)
stroke(97, 0, L, 122)
stroke(97, 0, S_, 100)

# shaker (a brush in a tin cup), claps, the carpenter's wood
SHAKE = [(0, 66), (.5, 34), (1, 46), (1.5, 58), (2, 32), (2.5, 50)]
for bar in list(range(3, 28)):
    for off, v in SHAKE:
        if 5 <= bar < 13 and off in (.5, 2):
            continue
        hit(shaker, bar, off, 71, v * (.8 if bar < 13 else 1) + (8 if (bar % 4 == 0 and off == 2.5) else 0))
for bar in range(37, 51):
    for off, v in [(0, 60), (.5, 36), (1, 46), (1.5, 60), (2, 40), (2.5, 62), (3, 44)]:
        hit(shaker, bar, off, 71, v)
for bar in range(41, 51):                          # the fair claps on the two short beats
    hit(hands, bar, 1.5, 39, 66 if bar < 45 else 78)
    hit(hands, bar, 2.5, 39, 74 if bar < 45 else 86)
for bar in range(21, 28):                          # knocks in the crossing: where the other player throws
    hit(wood, bar, 1.5, 77, 78)
    if bar % 2 == 0:
        hit(wood, bar, 2.5, 76, 72)
for bar in range(45, 51):
    hit(wood, bar, 0 if bar % 2 else 1, 76, 84)
    hit(wood, bar, 3, 77, 80)
for bar in range(65, 68):
    for off, v in SHAKE:
        hit(shaker, bar, off, 71, v * .9)
for bar in range(69, 95):
    for off, v in [(.5, 36), (1, 54), (1.5, 40), (2, 60), (2.5, 46)] + ([(0, 48)] if bar % 2 else []):
        hit(shaker, bar, off, 71, v + (6 if bar >= 85 else 0))

# bass drum, cymbals, tambourine, timpani: only where the road opens
put(big, seconds_before(START[69], 1.5), 28, 2, 92)                        # the swell that peaks on the arrival
for k in range(8):
    put(big, START[67] + .375 * k, 35, .3, 50 + 5 * k)
for bar in range(69, 93):
    if bar % 2:
        hit(big, bar, 0, 35, 108 if bar in (69, 85) else 84 if bar < 85 else 96)
    if bar >= 77:
        hit(big, bar, 1, 54, 84)
        hit(big, bar, 2, 54, 88)
for bar in (69, 85):
    hit(big, bar, 0, 49, 96 if bar == 69 else 102)
put(big, seconds_before(START[85], 1.5), 28, 2, 86)
put(big, seconds_before(START[95], 1.5), 28, 2, 100)
for bar, v in [(93, 100), (94, 104), (95, 118), (97, 112)]:
    hit(big, bar, 0, 35, v)
hit(big, 95, 0, 49, 110)
hit(big, 97, 0, 55, 100)


def drum_note(pc):
    return near(pc, 43)          # G2 to F sharp 3


for bar in list(range(69, 93)):
    info = parse(song.chord_at(bar, 1))
    put(timp, START[bar], drum_note(info['bass']), 1.5, (98 if bar in (69, 85) else 76 if bar % 2 else 60) + (8 if bar >= 85 else 0))
    if bar in (76, 84, 92):
        for k in range(4):
            put(timp, START[bar] + 1 + .5 * k, drum_note(info['root']), .4, 60 + 8 * k)
for bar in (93, 94):
    info = parse(song.chord_at(bar, 1))
    for k, off in enumerate((0, 1, 2, 2.5)):
        put(timp, START[bar] + off, drum_note(info['root']), .48, 90 - (10 if off else 0))
put(timp, START[95], 50, 2, 112)
for k in range(10):
    put(timp, START[96] + .3 * k, 50, .28, 56 + 4 * k)
put(timp, START[97], 50, 6, 112)

# glass on the moor: one high tone a bar, held
for bar, p, v in [(53, 'D6', 50), (54, 'Eb6', 50), (55, 'D6', 52), (56, 'C6', 52), (57, 'C6', 54), (58, 'Eb6', 54), (59, 'E6', 56), (60, 'C6', 48)]:
    put(glass, START[bar], p, 4.3, v)

# ------------------------------------------------------------------------------------------------ the project's record
assoc = json.loads((FOLDER / 'association.json').read_text(encoding='utf-8'))
song.project['association'] = {
    'source': assoc['source'], 'seed': assoc['seed'], 'words': assoc['words'],
    'whole': "A carpenter drives her wagon from a hill village down to the sea. Her girl rides on the tailboard, chin on her fist, her hair in a "
             "braid of three strands; a toothbrush rattles in its tin cup between a sack of potatoes and a tin of scones and keeps time with the "
             "wheel. At the crossroads fair two villages play tennis with no net: they volley the ball from far, then from near, then hand to hand, "
             "until it goes up and does not come down. While everyone looks up an armadillo rolls itself shut across the road, so they go round "
             "by the high moor, where there is only lichen on the stones. Down at the harbour the night's lantern is a pufferfish: it is blown up, "
             "a little wider with each breath, and lit, and by its light the three strands of the braid are seen at once.",
    'gives': [
        {'level': 'form', 'what': 'three roads in three meters (six-eight, seven-eight, nine-eight), each with a tune of its own, and the harbour in three-four, where the three tunes are plaited: the road in long notes, the air in triplets in its held bars, the dance in eighths', 'where': 'all sections; the braid in bars 69-92'},
        {'level': 'rhythm', 'what': 'the wheel: three and three on the road, a spoke more at the fair (three, two, two); the volley: exchanges of two bars, one bar, half a bar', 'where': 'bars 5-52'},
        {'level': 'melody', 'what': 'a cell thrown down and caught back up (A G E, D E G); the pufferfish: the air opens by a third, a fifth, a sixth, an octave', 'where': 'the tune from bar 5; the air in bars 53-58 and 70-76'},
        {'level': 'harmony', 'what': 'the ball that does not come down: the dominant held at bar 52 goes to B flat, not D; the lichen moor is the road\'s own chord roots a third lower; the same turn (A, B flat, C, D) brings the last cadence home', 'where': 'bars 52-58, 61-69, 92-95'},
        {'level': 'sounds', 'what': 'a brush in a tin cup (the small shaker), the carpenter\'s knocks (slit drums), wet glass for the lichen', 'where': 'bars 3-51, 53-60'}]}
song.project['style'] = {'primary': 'folk/celtic', 'borrow': {'form': 'game/overworld'}}
song.project['plan'] = {
    'identity': 'one cell (A G E thrown down, D E G caught up) that two players trade on three roads in three meters, and a last road where the three tunes sound at once',
    'high_point': {'section': 'harbour', 'means': 'the head of the tune a fifth higher, the widest range and the fullest texture; its top note A6 only at the last tonic, as the first note of the cell'},
    'sections': [
        {'section': 'setoff', 'sounds': ['harp', 'cello', 'whistle', 'drum', 'tips', 'shaker'], 'intensity': .2},
        {'section': 'road', 'sounds': ['whistle', 'fiddle', 'harp', 'strum', 'drum', 'tips', 'shaker', 'bass', 'cello'], 'intensity': .4, 'dynamics': 'louder',
         'leads': [{'part': 'whistle', 'from': [5, 1], 'to': [13, 1]}, {'part': 'fiddle', 'from': [13, 1], 'to': [21, 1]}],
         'differs': 'the tune itself; whistle over harp and light drum, then the fiddle an octave lower with the plucked strings'},
        {'section': 'crossing', 'sounds': ['whistle', 'fiddle', 'harp', 'strum', 'pizz', 'drum', 'tips', 'wood', 'shaker', 'bass', 'cello'], 'intensity': .5,
         'dynamics': 'louder',
         'leads': [{'part': 'whistle', 'from': [21, 1], 'to': [23, 1]}, {'part': 'fiddle', 'from': [23, 1], 'to': [25, 1]},
                   {'part': 'whistle', 'from': [25, 1], 'to': [26, 1]}, {'part': 'fiddle', 'from': [26, 1], 'to': [27, 1]}],
         'differs': 'running eighths passed over two bars, one bar, half a bar; a stop'},
        {'section': 'fair', 'sounds': ['fiddle', 'whistle', 'harp', 'strum', 'pizz', 'drum', 'tips', 'hands', 'shaker', 'bass', 'cello'], 'intensity': .6,
         'leads': [{'part': 'fiddle', 'from': [29, 1], 'to': [37, 1]}, {'part': 'whistle', 'from': [37, 1], 'to': [45, 1]}],
         'differs': 'seven-eight, E dorian, the dance'},
        {'section': 'volley', 'sounds': ['fiddle', 'whistle', 'harp', 'strum', 'pizz', 'drum', 'tips', 'hands', 'wood', 'shaker', 'bass', 'cello'], 'intensity': .75, 'dynamics': 'louder',
         'leads': [{'part': 'whistle', 'from': [45, 1], 'to': [46, 1]}, {'part': 'fiddle', 'from': [46, 1], 'to': [47, 1]},
                   {'part': 'whistle', 'from': [47, 1], 'to': [48, 1]}, {'part': 'fiddle', 'from': [48, 1], 'to': [49, 1]},
                   {'part': 'whistle', 'from': [51, 1], 'to': [53, 1]}],
         'differs': 'the dance cell thrown bar by bar on rising roots; everything stops on one held note'},
        {'section': 'moor', 'sounds': ['flute', 'fiddle_song', 'harp', 'cello', 'bow', 'violas', 'glass', 'tips'], 'intensity': .25, 'dynamics': 'softer', 'feel': 'free',
         'leads': [{'part': 'flute', 'from': [53, 1], 'to': [57, 1]}, {'part': 'fiddle_song', 'from': [57, 1], 'to': [60, 1]}, {'part': 'flute', 'from': [60, 1], 'to': [61, 1]}],
         'differs': 'nine-eight, B flat, no plucked rhythm, the flute and the bowed strings'},
        {'section': 'descent', 'sounds': ['fiddle', 'whistle', 'flute', 'harp', 'cello', 'bow', 'trem', 'strum', 'drum', 'tips', 'shaker', 'big'], 'intensity': .5, 'dynamics': 'builds',
         'leads': [{'part': 'fiddle', 'from': [61, 1], 'to': [63, 1]}, {'part': 'whistle', 'from': [63, 1], 'to': [65, 1]},
                   {'part': 'fiddle', 'from': [65, 1], 'to': [66, 1]}, {'part': 'whistle', 'from': [66, 1], 'to': [67, 1]}, {'part': 'fiddle', 'from': [67, 1], 'to': [69, 1]}],
         'differs': 'six-eight again, from C, the tempo gathering; the strings tremble upward'},
        {'section': 'arrival', 'intensity': .85, 'dynamics': 'louder', 'leads': 'whistle', 'answers': ['horn', 'cello'],
         'differs': 'three-four; the tune in long notes, whistle and fiddle together for the first time; horn and cello answer with the air; low strings, timpani'},
        {'section': 'harbour', 'intensity': 1.0, 'dynamics': 'louder', 'leads': 'whistle', 'answers': ['horn'], 'register': {'whistle': 'higher'},
         'differs': 'the tune a fifth higher in three octaves with air and dance inside it'}]}
song.project['mix'].update({'chain': 'bus', 'rules': 2, 'target_lufs': -15, 'c80_db': 12})
if (FOLDER / 'decisions.md').is_file():
    song.decisions_from('decisions.md')



def levels(part, steps, ease=.4):
    """`steps`: (bar, dB) from that bar on, each change eased over the last `ease` beats before it."""
    points, last = [], None
    for bar, db in steps:
        if last is None:
            points.append([0.0 if bar == 1 else round(START[bar] - ease, 4), db])
        else:
            points += [[round(START[bar] - ease, 4), last], [round(START[bar], 4), db]]
        last = db
    part.track['mix']['automation'] = points


levels(whistle, [(1, 0), (21, 2), (29, 1), (45, .5), (53, 1), (68, -1), (69, -1.8), (85, -5)])
levels(fiddle, [(1, 1), (21, 1.6), (29, .8), (37, -1.5), (45, -1.2), (53, 0), (67, 1.5), (77, -2.5), (85, -2.5)])
levels(fiddle_song, [(1, 6), (69, 1.5), (93, -1)])
levels(flute, [(1, 1.5), (60, 3), (67, 3), (77, 0), (85, -1.5)])
levels(cello, [(1, -5), (5, -1.5), (21, -2), (51, -5), (53, -3.5), (61, -4), (69, 1), (85, 0), (93, -3)])
levels(harp, [(1, 0), (53, 1), (61, -3), (65, -5), (69, 0), (98, 2)])
levels(drum, [(1, -2), (13, 0), (45, -1), (61, -1.5), (69, 1.5)])
levels(tips, [(1, 0), (57, -5), (61, 0)])
levels(strum, [(1, 0), (45, -1), (53, 0)])
levels(violins, [(1, 0.2), (77, 1.6), (85, 1)])
levels(bow, [(1, -1), (61, -2), (69, 0)])
levels(big, [(1, -1), (69, 0)])
levels(celli, [(1, 0)])
levels(violas, [(1, 0)])
levels(horn, [(1, 0)])
levels(trem, [(1, 0)])
for part in (whistle, flute, violins, fiddle_song, horn, cello, bow, celli, violas):      # the last chord lets go over four beats
    points = part.track['mix']['automation']
    points += [[START[98] + 1, points[-1][1]], [START[99] + 1.8, points[-1][1] - 18]]

# the solo violin's own tuning, measured in the first render (cents to add, by the pitch its sample is struck on)
TUNE_FIDDLE = {66: 7, 67: 5, 68: 12, 69: 17, 70: 12, 76: 23, 77: 23}
TUNE_SONG = {75: 23, 76: 21, 77: 23, 79: 9, 80: 11, 81: 9, 83: 19, 84: -13, 85: -12}

previous = FOLDER / 'song.json'
expression.apply(song.project, {
    'strum': {'spread': 0, 'timing_sd': 4},
    'harp': {'spread': 3, 'lead': 4},
    'drum': {'timing_sd': 3}, 'tips': {'timing_sd': 3}, 'wood': {'timing_sd': 4}, 'hands': {'timing_sd': 4}, 'shaker': {'timing_sd': 4},
    'trem': {'spread': 12}, 'violas': {'spread': 12}, 'celli': {'spread': 8}, 'violins': {'timing_sd': 5},
    'whistle': {'arch': 5, 'high_loud': .25}, 'fiddle': {'arch': 5, 'high_loud': .2},
}, seed=SEED, drift='time', keep=previous if previous.is_file() and '--fresh' not in sys.argv else None)
# The fiddle's bend: each slur is tuned by the sample it is struck on, and a slide is a short scoop from under the note.
clock = Clock(song.project)
marks = sorted([(n['tick'] / TPQ, 'head', TUNE_FIDDLE.get(n['pitch'], 0) / 100)
                for n in legato_notes(fiddle.track, performed(fiddle.track, clock), clock)[0]]
               + [(on, 'slide', 0) for on, _ in sorted(set(slides))], key=lambda m: (m[0], m[1]))
curve, now = [[0.0, 0.0]], 0.0
for b, kind, value in marks:
    b = max(b, curve[-1][0] + .031)
    if kind == 'head':
        if abs(value - now) > 1e-9:
            curve += [[round(b - .03, 4), now], [round(b - .02, 4), value]]
            now = value
    else:
        curve += [[round(b - .012, 4), now], [round(b - .008, 4), now - .9], [round(b + .22, 4), now]]
fiddle.track['performance']['bend'] = curve
curve, now = [[0.0, 0.0]], 0.0
for n in sorted(fiddle_song.track['notes'], key=lambda n: n['on']):
    value = TUNE_SONG.get(n['pitch'], 0) / 100
    if abs(value - now) > 1e-9:
        b = max(n['on'], curve[-1][0] + .05)
        curve += [[round(b - .05, 4), now], [round(b - .03, 4), value]]
        now = value
fiddle_song.track['performance']['bend'] = curve
summary = song.save(previous)
print({k: summary[k] for k in summary if k in ('seconds', 'notes', 'tracks', 'warnings')})
