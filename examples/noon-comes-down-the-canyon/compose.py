"""Noon Comes Down the Canyon: an indie folk-pop song for a band, instrumental.  Every note is written here.

    python compose.py           writes song.json beside it
    python compose.py --keep    keeps the performance of every note the previous song.json holds unchanged

Bars and beats count from 1; a beat is a quarter note.  Offsets named `off` count quarter notes from 0 at bar 1."""
import json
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
from musiclib import blocks, expression  # noqa: E402
from musiclib.builder import Song  # noqa: E402

FOLDER = Path(__file__).resolve().parent
TITLE = 'Noon Comes Down the Canyon'
SEED = blocks.seed(TITLE)
song = Song(TITLE, bars=84, tempo=134.0, meter=(4, 4), tail_seconds=6, performance={'version': 2}, config=CONFIG,
            brief='Indie rock and folk-pop instrumental, about two and a half minutes: jangly clean guitars and a grittier one, '
                  'acoustic strumming, drum kit, melodic bass; verses, a lift, a chorus carried by instruments; the riff at once; '
                  'a bridge in another colour; the last chorus the largest.')

FORM = [('intro', 8, 'the riff alone on one clean guitar, then the band under it'),
        ('verse1', 8, 'the tune low on an edge-of-breakup guitar, the riff answering in its rests'),
        ('lift1', 4, 'two-beat units climbing by step over a climbing bass; a stop'),
        ('chorus1', 8, 'the hook in guitar octaves over a falling bass'),
        ('turn', 4, 'the riff with the whole band'),
        ('verse2', 8, 'the tune on a trumpet, the guitar answering; arpeggios throughout, shaker'),
        ('lift2', 4, 'the climb in two voices'),
        ('chorus2', 8, 'the hook on guitar octaves and trumpet; eighths in the gritty guitar'),
        ('bridge', 8, 'into the lagoon: the hook in the minor and at half speed on a cello, half time, the riff under water'),
        ('climb', 4, 'the riff surfacing over a dominant pedal; drums and trumpet grow; a stop'),
        ('chorus3', 16, 'everything: the hook, the riff under it, voices, brass; the seventh note; the arrival'),
        ('outro', 4, 'the riff alone again, one shadow from the lagoon, the last chord')]
S, _b = {}, 1
for ident, bars, intent in FORM:
    song.section(ident, bars, intent)
    S[ident] = _b
    _b += bars

# ---------------------------------------------------------------------------------------------------- harmony
# Six notes, A B C# D E F#, until the last chorus: every E chord is a sus4 and G# is not written before the push into bar 78.
RIFF = ['Aadd9', 'Aadd9/C#', 'Dadd9', 'Bm7']
RIFF_E = ['Aadd9', 'Aadd9/C#', 'Dadd9', 'E7sus4']
CHORUS = ['Dadd9', 'Aadd9/C#', 'Bm11', 'Aadd9', 'Dadd9', 'Aadd9/C#', 'Bm11', 'E7sus4']
LIFT = [('Bm11', 'Aadd9/C#'), ('Dadd9', 'E7sus4'), ('F#m7',), ('E7sus4',)]


def chords(bar, symbols):
    for k, sy in enumerate(symbols):
        for j, x in enumerate(sy if isinstance(sy, tuple) else (sy,)):
            song.harmony(bar + k, 1 + 2 * j, x)


chords(S['intro'], RIFF + RIFF_E)
chords(S['verse1'], RIFF + RIFF_E)
chords(S['lift1'], LIFT)
chords(S['chorus1'], CHORUS)
chords(S['turn'], RIFF_E)
chords(S['verse2'], RIFF + RIFF_E)
chords(S['lift2'], LIFT)
chords(S['chorus2'], CHORUS)
chords(S['bridge'], ['Fmaj7', 'Fmaj7', 'C6/E', 'C6/E', 'Dm9', 'Dm9', 'E7sus4', 'E7sus4'])
chords(S['climb'], ['A/E', 'D/E', 'Bm7/E', 'E7sus4'])
chords(S['chorus3'], CHORUS + ['Dadd9', 'Aadd9/C#', 'Bm11', 'F#m7', 'Dadd9', 'E', 'Aadd9', 'Aadd9/C#'])
chords(S['outro'], ['Dadd9', 'Dm6', 'Aadd9', 'Aadd9'])
CHANGES = [((b - 1) * 4 + bt - 1, sy.replace('Aadd9', 'A')) for b, bt, sy, _ in song.changes()]      # one hand shape
END = 84 * 4


def sym(off):
    return [s for o, s in CHANGES if o <= off + 1e-9][-1]


def to_change(off):
    """Beats from `off` to the next chord."""
    nxt = [o for o, _ in CHANGES if o > off + 1e-9]
    return (nxt[0] if nxt else END) - off


def B(bar, beat=1.0):
    return (bar - 1) * 4 + beat - 1


def place(off):
    return int(off // 4) + 1, off % 4 + 1


# ------------------------------------------------------------------------------------------------------ parts
def levels(**by):
    """mix.automation from dB by section (or a (bar, beat) start given as _b79=...): held, with a half-beat ramp before each change."""
    starts = sorted((B(int(k[2:])) if k.startswith('_b') else B(S[k]), v) for k, v in by.items())
    pts, last = [], 0.0
    for at, v in starts:
        if at > 0:
            pts.append([at - 1.0, last])
            pts.append([at - .5, v])
        else:
            pts.append([0, v])
        last = v
    if not pts or pts[0][0] > 0:
        pts.insert(0, [0, 0.0])
    out = []
    for q in pts:
        if not out or q[0] > out[-1][0]:
            out.append(q)
    return out


GTR = ['E2', 'A2', 'D3', 'G3', 'B3', 'E4']
CAPO2 = ['F#2', 'B2', 'E3', 'A3', 'C#4', 'F#4']
drums = song.part('drums', 'drums', 'rusty 0:0', mix={
    'level_dbfs': -18, 'reverb_db': -19, 'highpass': 28, 'automation': levels(verse1=-1.5, lift1=-1.5, chorus1=0, turn=1, verse2=-1.5, lift2=-1.5, chorus2=0), 'eq': [{'type': 'low_shelf', 'hz': 85, 'db': 1.5}, {'type': 'high_shelf', 'hz': 8000, 'db': 2.5}],
    'compressor': {'threshold_db': -17.5, 'ratio': 3.0, 'attack_ms': 18, 'release_ms': 110, 'mix': 0.6},
    'surge_fx': [{'type': 'airwindows', 'algorithm': 'ToTape6',
                  'params': {'input_gain': 1.5, 'soften': 25, 'head_bump': 25, 'flutter': 0, 'mix': 70}}]})
tamb = song.part('tamb', 'drums', 'vcsl 128:48', mix={'level_dbfs': -31.5, 'pan': 0.28, 'reverb_db': -20, 'highpass': 1200})
shaker = song.part('shaker', 'drums', 'vcsl_world 128:25', mix={'level_dbfs': -36.5, 'pan': -0.34, 'reverb_db': -22, 'highpass': 900})
swell = song.part('swell', 'drums', 'vcsl 128:48', mix={'level_dbfs': -26, 'level_mode': 'peak', 'reverb_db': -16, 'highpass': 250, 'bus': 'fx'})
bass = song.part('bass', 'bass', 'bass_pick 0:0', performance={'round_robin': True}, mix={
    'level_dbfs': -19, 'reverb_db': None, 'highpass': 20, 'automation': levels(climb=-1.5, chorus3=0, outro=-5), 'amp': {'voice': 'bass', 'drive': 0.45},
    'compressor': {'threshold_db': -21.5, 'ratio': 4.0, 'attack_ms': 18, 'release_ms': 130},
    'eq': [{'type': 'peak', 'hz': 1000, 'db': 3.0, 'q': 0.8}, {'type': 'high_shelf', 'hz': 2200, 'db': 3.0}],
    'duck': {'by': 'drums', 'keys': [36], 'depth_db': 2, 'attack_ms': 4, 'hold_ms': 20, 'release_ms': 90}})
ac1 = song.part('ac1', 'rhythm', 'guitar_shiny 0:25', strings=CAPO2, mix={
    'level_dbfs': -26.5, 'pan': -0.32, 'reverb_db': -23, 'highpass': 65, 'eq': [[260, -2.0], {'type': 'high_shelf', 'hz': 5000, 'db': 5.0}], 'automation': levels(intro=2, verse1=4.5, lift1=1.5, chorus1=0.5, turn=2, verse2=3.5, lift2=1.5, chorus2=0, climb=1, chorus3=-1, outro=2)})
ac2 = song.part('ac2', 'rhythm', 'default 8:25', strings=CAPO2, mix={
    'level_dbfs': -29, 'pan': 0.36, 'reverb_db': -23, 'highpass': 80, 'eq': [ {'type': 'high_shelf', 'hz': 6000, 'db': 2.5}]})
riff = song.part('riff', 'rhythm', 'fsbs_direct 0:0', strings=GTR, mix={
    'level_dbfs': -22.5, 'pan': -0.6, 'reverb_db': -20, 'space': 'plate', 'highpass': 75,
    'automation': levels(lift1=-2, chorus1=-3, turn=2, verse2=0, lift2=-2, chorus2=-3, bridge=1, climb=1.5, chorus3=-2, _b79=1, outro=0),
    'amp': {'voice': 'clean', 'drive': 0.55},
    'compressor': {'threshold_db': -25.5, 'ratio': 3.0, 'attack_ms': 25, 'release_ms': 140},
    'eq': [{'type': 'high_shelf', 'hz': 3200, 'db': 3.0}],
    'surge_fx': [{'type': 'chorus', 'params': {'modulation_rate': 0.5, 'modulation_depth': 22, 'delay_time': 12,
                                               'delay_feedback': 5, 'eq_high_cut': 9000, 'output_mix': 34}}],
    'filter_sweep': {'type': 'lowpass', 'points': [[0, 17000], [B(52, 4.5), 17000], [B(53, 1.5), 950], [B(60, 4.9), 1300], [B(64, 3), 17000]]}})
arp = song.part('arp', 'rhythm', 'fsbs_clean 0:0', strings=GTR, mix={
    'level_dbfs': -27, 'pan': 0.6, 'reverb_db': -21, 'highpass': 60, 'automation': levels(chorus1=-1, turn=-1, verse2=0, chorus2=-1, climb=0, chorus3=-1.5, outro=0), 'eq': [[320, -2.0], {'type': 'high_shelf', 'hz': 3500, 'db': 2.0}],
    'surge_fx': [{'type': 'spring_reverb', 'params': {'reverb_decay': 1.2, 'output_mix': 16}}]})
trem = song.part('trem', 'harmony', 'fsbs_direct 0:0', strings=GTR, mix={
    'level_dbfs': -27, 'pan': 0.45, 'reverb_db': -14, 'highpass': 60, 'amp': {'voice': 'edge', 'drive': 0.35},
    'effects': [{'type': 'tremolo', 'rate_hz': 4.467, 'depth': 0.62}]})
grit = song.part('grit', 'rhythm', 'fsbs_direct 0:0', strings=GTR, mix={
    'level_dbfs': -27, 'pan': 0.78, 'reverb_db': -26, 'highpass': 95, 'amp': {'voice': 'crunch', 'drive': 0.5}, 'eq': [[420, -1.5]],
    'automation': levels(chorus1=0, turn=-3, lift2=0, chorus2=2, bridge=0, outro=-2)})
grit2 = song.part('grit2', 'rhythm', 'fsbs_direct 0:0', strings=GTR, mix={
    'level_dbfs': -27, 'pan': -0.8, 'reverb_db': -26, 'highpass': 95, 'amp': {'voice': 'crunch', 'drive': 0.6}, 'eq': [[420, -1.5]]})
lead = song.part('lead', 'melody', 'fsbs_direct 0:0',
                 performance={'legato': {'max_interval': 3, 'glide_ms': 28, 'gap_ms': 40, 'max_notes': 3}, 'bend_range': 12},
                 mix={'level_dbfs': -22, 'pan': 0.0, 'reverb_db': -18, 'highpass': 110, 'amp': {'voice': 'edge', 'drive': 0.6},
                      'automation': levels(verse1=3.5, lift1=1, verse2=1, lift2=-1),
                      'delay': {'beats': 0.75, 'feedback': 0.22, 'send_db': -20, 'highpass': 300, 'lowpass': 4500}})
hook = song.part('hook', 'melody', 'fsbs_direct 0:0', strings=GTR, performance={'bend_range': 12}, mix={
    'level_dbfs': -19.2, 'pan': 0.0, 'reverb_db': -19, 'highpass': 100, 'amp': {'voice': 'crunch', 'drive': 0.62},
    'eq': [{'type': 'peak', 'hz': 420, 'db': 1.5, 'q': 0.8}],
    'delay': {'beats': 1.5, 'feedback': 0.25, 'send_db': -21, 'ping_pong': True, 'highpass': 400, 'lowpass': 4000}})
tpt = song.part('tpt', 'melody', 'vsco 0:56', performance={'legato': {'mode': 'crossfade', 'crossfade_ms': 60, 'max_interval': 7}}, mix={
    'level_dbfs': -22, 'pan': 0.08, 'reverb_db': -16, 'highpass': 120, 'width': 0.6,
    'automation': levels(verse2=5, lift2=1, chorus2=0, climb=-1, chorus3=-1)})
tpt2 = song.part('tpt2', 'countermelody', 'vsco 0:56', performance={'legato': {'mode': 'crossfade', 'crossfade_ms': 60, 'max_interval': 7}}, mix={
    'level_dbfs': -25.5, 'pan': 0.3, 'reverb_db': -15, 'highpass': 160, 'width': 0.6, 'bus': 'lead'})
cello = song.part('cello', 'countermelody', 'cello_bigcat 0:42', performance={'legato': {'mode': 'crossfade', 'crossfade_ms': 110}}, mix={
    'level_dbfs': -22, 'pan': -0.1, 'reverb_db': -14, 'space': 'hall', 'highpass': 80, 'bus': 'lead',
    'automation': levels(bridge=1, climb=-3, chorus3=-4.5)})
voices = song.part('voices', 'texture', 'vocal_ah 0:52', mix={
    'level_dbfs': -26.5, 'pan': 0.0, 'reverb_db': -11, 'highpass': 55, 'effects': [{'type': 'chorus', 'depth': 0.7}]})
glass = song.part('glass', 'texture', 'vcsl_world 0:92', mix={'level_dbfs': -33, 'pan': -0.2, 'reverb_db': -10, 'highpass': 250})

# ------------------------------------------------------------------------------------------------- the melodies
OCT = {'A4': 5, 'B4': 7, 'C#5': 9, 'D5': 10, 'E5': 12, 'F#5': 14, 'G#5': 16, 'A5': 17}   # frets on string 1; string 3 three frets lower


def line(part, start, notes, phrase, scale=0):
    """notes: (offset from start, pitch, beats, velocity[, gate])."""
    for n in notes:
        off, p, d, v = n[:4]
        bar, beat = place(start + off)
        part.note(bar, beat, p, d, max(1, min(127, v + scale)), phrase=phrase, **({'gate': n[4]} if len(n) > 4 else {}))


def octaves(start, notes, phrase, scale=0):
    """The hook as a guitarist's octaves: strings 1 and 3, the string between them damped on the long notes."""
    for n in notes:
        off, p, d, v = n[:4]
        bar, beat = place(start + off)
        f, long = OCT[p], d * (n[4] if len(n) > 4 else 1)
        hook.fret(bar, beat, 3, f - 3, long, min(127, v + scale - 4), phrase=phrase)
        if d >= 1:
            hook.fret(bar, beat, 2, max(0, f - 3), 0.25, min(127, v + scale - 22), mute='dead', phrase=phrase)
        hook.fret(bar, beat, 1, f, long, min(127, v + scale), phrase=phrase)


# verse tune: E circled wider and wider, F# above, C# and B below (a bee round one flower), each line ending on a push
VERSE = [
    ('a', [(.5, 'E4', .5, 82), (1, 'F#4', .5, 88), (1.5, 'E4', .5, 84), (2, 'C#4', .5, 82), (2.5, 'E4', .5, 86), (3, 'B3', .5, 78), (3.5, 'C#4', 2.0, 88)]),
    ('a2', [(8.5, 'E4', .5, 84), (9, 'F#4', .5, 90), (9.5, 'E4', .5, 86), (10, 'A4', .5, 94), (10.5, 'F#4', .5, 88), (11, 'E4', .5, 82), (11.5, 'F#4', 2.0, 90)]),
    ('a3', [(16.5, 'E4', .5, 84), (17, 'F#4', .5, 90), (17.5, 'E4', .5, 86), (18, 'C#4', .5, 84), (18.5, 'E4', .5, 88), (19, 'B3', .5, 80), (19.5, 'C#4', 1.5, 88)]),
    ('c', [(21.5, 'E4', .5, 84), (22, 'F#4', .5, 88), (22.5, 'A4', .5, 92), (23, 'B4', .5, 96), (23.5, 'A4', 1.5, 96),
           (25, 'F#4', .5, 88), (25.5, 'E4', .5, 84), (26, 'F#4', 1.0, 88), (27, 'D4', .5, 80), (27.5, 'E4', 2.5, 88)])]
# the trumpet's: the second line reaches B4, the third turns above instead of below
VERSE_2 = [
    VERSE[0],
    ('a2', [(8.5, 'E4', .5, 84), (9, 'F#4', .5, 90), (9.5, 'E4', .5, 86), (10, 'A4', .5, 94), (10.5, 'B4', .5, 96), (11, 'A4', .5, 90), (11.5, 'F#4', 2.5, 92)]),
    ('a3', [(16.5, 'E4', .5, 84), (17, 'F#4', .5, 90), (17.5, 'E4', .5, 86), (18, 'A4', .5, 94), (18.5, 'F#4', .5, 88), (19, 'B3', .5, 80), (19.5, 'C#4', 1.5, 88)]),
    VERSE[3]]
# lift: one two-beat unit, climbing by step, then the long notes and the stop
LIFT_TUNE = [('climb', [(0, 'D4', .5, 86), (.5, 'D4', .5, 82), (1, 'B3', .5, 78), (1.5, 'D4', .5, 86),
                        (2, 'E4', .5, 88), (2.5, 'E4', .5, 84), (3, 'C#4', .5, 80), (3.5, 'E4', .5, 88),
                        (4, 'F#4', .5, 92), (4.5, 'F#4', .5, 88), (5, 'D4', .5, 84), (5.5, 'F#4', .5, 92),
                        (6, 'A4', .5, 96), (6.5, 'A4', .5, 92), (7, 'E4', .5, 86), (7.5, 'C#5', 2.0, 104)]),
             ('hang', [(9.5, 'B4', .5, 98), (10, 'A4', .5, 94), (10.5, 'F#4', 1.0, 92), (11.5, 'B4', 2.5, 102)])]
# chorus hook: 2 3 4 | 6 -- 5 1 5 (question: a fifth down and back, the call), 2 3 4 | 6 -- 5 2 1 (answer)
PICKUP = [(-2, 'B4', .5, 100, .78), (-1.5, 'C#5', .5, 102, .78), (-1, 'D5', .5, 106, .78)]
H_A = [(-.5, 'F#5', 2.0, 116), (1.5, 'E5', 1.0, 106), (2.5, 'A4', 1.0, 104), (3.5, 'E5', 1.5, 110)]
P_2 = [(6, 'B4', .5, 98, .78), (6.5, 'C#5', .5, 100, .78), (7, 'D5', .5, 104, .78)]
H_B = [(7.5, 'F#5', 2.0, 114), (9.5, 'E5', 1.0, 104), (10.5, 'B4', 1.0, 102), (11.5, 'A4', 2.0, 108)]
# rising fourths in the riff's threes
FOURTHS = [(16, 'A4', .5, 98, .78), (16.5, 'D5', 1.0, 106), (17.5, 'B4', .5, 100, .78), (18, 'E5', 1.0, 108),
           (19, 'C#5', .5, 102, .78), (19.5, 'F#5', 1.5, 114), (21, 'E5', 1.0, 106)]
P_3 = [(22, 'B4', .5, 98, .78), (22.5, 'C#5', .5, 100, .78), (23, 'D5', .5, 104, .78)]
H_C = [(23.5, 'F#5', 2.0, 114), (25.5, 'E5', 1.0, 106), (26.5, 'D5', 1.0, 102), (27.5, 'B4', 2.5, 108)]
HOOK = [('q', PICKUP + H_A), ('ans', P_2 + H_B), ('fourths', FOURTHS), ('close', P_3 + H_C)]
# last chorus, second half: the question, the answer turned to F#m7, the fourths going on to G# (bar 78) and A (the arrival)
TOP = [('q2', [(30, 'B4', .5, 102, .78), (30.5, 'C#5', .5, 104, .78), (31, 'D5', .5, 108, .78), (31.5, 'F#5', 2.0, 118), (33.5, 'E5', 1.0, 108), (34.5, 'A4', 1.0, 106), (35.5, 'E5', 1.5, 112)]),
       ('ans2', [(38, 'B4', .5, 102, .78), (38.5, 'C#5', .5, 104, .78), (39, 'D5', .5, 108, .78), (39.5, 'F#5', 2.0, 118), (41.5, 'E5', 1.0, 108), (42.5, 'B4', 1.0, 106), (43.5, 'A4', 2.0, 110)]),
       ('top', [(48, 'A4', .5, 104, .78), (48.5, 'D5', 1.0, 110), (49.5, 'B4', .5, 106, .78), (50, 'E5', 1.0, 112), (51, 'C#5', .5, 108, .78), (51.5, 'F#5', 1.5, 118),
                (53, 'E5', .5, 112, .85), (53.5, 'G#5', 2.0, 122), (55.5, 'A5', 5.5, 124)])]

for ph, ns in VERSE:
    line(lead, B(S['verse1']), ns, 'v1' + ph)
for ph, ns in LIFT_TUNE:
    line(lead, B(S['lift1']), ns, 'l1' + ph, 2)
for ph, ns in HOOK:
    octaves(B(S['chorus1']), ns, 'c1' + ph, -4)
for ph, ns in VERSE_2:
    line(tpt, B(S['verse2']), ns, 'v2' + ph)
for ph, ns in LIFT_TUNE:
    line(tpt, B(S['lift2']), ns, 'l2' + ph, 2)
    line(lead, B(S['lift2']), ns, 'l2' + ph, 2)
for ph, ns in HOOK:
    octaves(B(S['chorus2']), ns, 'c2' + ph, 0)
    line(tpt, B(S['chorus2']), ns, 'c2' + ph, -8)
for ph, ns in HOOK + TOP:
    octaves(B(S['chorus3']), ns, 'c3' + ph, 3)
    line(tpt, B(S['chorus3']), ns, 'c3' + ph, -2)

# the guitar answers the trumpet in verse 2 (the riff guitar answers in bar 34)
ANSWERS = [('r2', [(14, 'D5', .5, 80), (14.5, 'B4', .5, 78), (15, 'A4', .5, 80), (15.5, 'F#4', .5, 74)]),
           ('r3', [(29.5, 'A4', .5, 80), (30, 'B4', .5, 84), (30.5, 'D5', .5, 88), (31, 'B4', 1.0, 84)])]
for ph, ns in ANSWERS:
    line(lead, B(S['verse2']), ns, 'v2' + ph)

# second trumpet, last chorus: under the hook, its long notes holding the A or the chord below
HARM = [('h1', [(-.5, 'D5', 2.0, 92), (1.5, 'A4', 1.0, 88), (2.5, 'F#4', 1.0, 86), (3.5, 'C#5', 1.5, 92)]),
        ('h2', [(7.5, 'D5', 2.0, 92), (9.5, 'B4', 1.0, 88), (10.5, 'F#4', 1.0, 86), (11.5, 'E4', 2.0, 88)]),
        ('h3', [(19.5, 'C#5', 2.5, 92)]),
        ('h4', [(23.5, 'D5', 2.0, 92), (25.5, 'B4', 1.0, 90), (26.5, 'A4', 1.0, 88), (27.5, 'E4', 2.5, 90)]),
        ('h5', [(31.5, 'D5', 2.0, 94), (33.5, 'A4', 1.0, 90), (34.5, 'F#4', 1.0, 88), (35.5, 'C#5', 1.5, 94)]),
        ('h6', [(39.5, 'D5', 2.0, 94), (41.5, 'B4', 1.0, 90), (42.5, 'F#4', 1.0, 88), (43.5, 'E4', 2.0, 90)]),
        ('h7', [(51.5, 'B4', 2.0, 98), (53.5, 'E5', 2.0, 104), (55.5, 'E5', 2.5, 104), (58, 'F#5', 1.0, 100), (59, 'E5', 2.0, 100)])]
for ph, ns in HARM:
    line(tpt2, B(S['chorus3']), ns, 'c3' + ph)
# the trumpet holds up the climb
line(tpt, B(S['climb']), [(8, 'E4', 4.0, 74), (12, 'A4', 1.0, 88), (13, 'B4', 1.0, 96)], 'clb')

# bridge: the hook's letters with the lagoon's naturals, at half speed, on the cello
line(cello, B(S['bridge']), [(1, 'B3', 1.0, 70), (2, 'C4', 1.0, 74), (3, 'D4', 1.0, 78), (4, 'F4', 4.0, 92), (8, 'E4', 2.0, 86), (10, 'C4', 2.0, 80), (12, 'E4', 3.0, 86)], 'br1')
line(cello, B(S['bridge']), [(17, 'C4', 1.0, 76), (18, 'D4', 1.0, 80), (19, 'F4', 1.0, 84), (20, 'A4', 3.0, 100), (23, 'F4', 1.0, 92),
                             (24, 'E4', 2.0, 88), (26, 'F#4', 2.0, 94), (28, 'B4', 4.0, 104)], 'br2')
line(cello, B(S['climb']), [(0, 'A4', 4.0, 92), (4, 'F#4', 4.0, 88), (8, 'D4', 3.0, 86)], 'clb')
# ... and under the last chorus, a line of its own in long notes that climbs where the hook falls
line(cello, B(S['chorus3']), [(0, 'F#3', 3.5, 92), (3.5, 'E3', 2.5, 90), (6, 'A3', 2.0, 94), (8, 'B3', 3.0, 96), (11, 'A3', 1.0, 92), (12, 'C#4', 3.0, 98)], 'c3l1')
line(cello, B(S['chorus3']), [(16, 'D4', 2.0, 98), (18, 'B3', 2.0, 94), (20, 'C#4', 2.0, 96), (22, 'A3', 2.0, 92), (24, 'B3', 2.0, 94), (26, 'D4', 2.0, 98), (28, 'E4', 3.0, 102)], 'c3l2')
line(cello, B(S['chorus3']), [(32, 'F#4', 3.0, 102), (35, 'E4', 1.0, 96), (36, 'E4', 2.0, 98), (38, 'C#4', 1.5, 94), (39.5, 'D4', 3.5, 98), (43, 'B3', 1.0, 94), (44, 'C#4', 3.0, 96)], 'c3l3')
line(cello, B(S['chorus3']), [(48, 'D4', 2.0, 100), (50, 'F#4', 2.0, 104), (52, 'E4', 2.0, 104), (54, 'B3', 2.0, 104), (56, 'C#4', 4.0, 108), (60, 'E4', 3.0, 104)], 'c3l4')

# ------------------------------------------------------------------------------------------------------ the riff
# Six eighths make one cell, twice, then four to close: 6 + 6 + 4 in two bars.  On the top three strings, the top
# notes C# B E C# B A, then D C# E D B A, the two lower notes rolling between them.
TOP_AT = [0, 3, 6, 9, 12, 14]
LOWER = {1: 0, 2: 1, 4: 0, 5: 1, 7: 0, 8: 1, 10: 0, 11: 1, 13: 1, 15: 1}   # eighth -> middle (0) or low (1) string


def riff_bars(bar, tops, lows, vel=88, octave_low=False, half=None):
    """Two bars of the riff.  `tops`: six frets on the top string of the hand (a pair names another string); `lows`: per
    bar the frets of the middle and the low string.  half=1 or 2 plays that half alone (2 from the second cell's end)."""
    strs = (3, 4, 5) if octave_low else (1, 2, 3)
    for e in range(16):
        if (half == 2 and e < 9) or (half == 1 and e > 7):
            continue
        off = B(bar) + e * .5
        bar_, beat = place(off)
        ring = min(3.0, to_change(off), END - off)
        if e in TOP_AT:
            t = tops[TOP_AT.index(e)]
            s, f = t if isinstance(t, tuple) else (strs[0], t)
            riff.fret(bar_, beat, s, f, min(1.5 if not isinstance(t, tuple) else 1.0, ring), vel + (6 if e in (0, 6, 9) else 2))
        else:
            j = LOWER[e]
            riff.fret(bar_, beat, strs[1 + j], lows[e // 8][j], min(2.0, ring), vel - (11 if j == 0 else 14))


A_TOPS = [9, 7, 12, 9, 7, (2, 10)]
D_TOPS = [10, 9, 12, 10, 7, (2, 10)]


def riff4(bar, last='Bm7', vel=88):
    riff_bars(bar, A_TOPS, [(10, 9), (10, 9)], vel)
    riff_bars(bar + 2, D_TOPS, [(10, 11), (10, 11) if last == 'Bm7' else (10, 9)], vel + 2)


riff4(S['intro'], 'Bm7', 92)
riff4(S['intro'] + 4, 'E7sus4', 92)
riff4(S['turn'], 'E7sus4', 96)
# verses: only the riff's second half, in the tune's rests
riff_bars(S['verse1'], A_TOPS, [(10, 9), (10, 9)], 80, half=2)
riff_bars(S['verse1'] + 2, D_TOPS, [(10, 11), (10, 11)], 80, half=2)
riff_bars(S['verse1'] + 6, D_TOPS, [(10, 11), (10, 9)], 82, half=2)
riff_bars(S['verse2'], A_TOPS, [(10, 9), (10, 9)], 82, half=2)


def hum(bar, n, vel):
    """E and A, the two notes every chord of the song has or can hold, ringing in the riff's accents."""
    for k in range(n):
        for bt, v in ((1, 6), (2.5, 0), (4, 2)) if k % 2 == 0 else ((1.5, 0), (3, 4), (4, 0)):
            riff.fret(bar + k, bt, 2, 5, 1.5 if bt < 4 else 1.0, vel + v)
            riff.fret(bar + k, bt, 1, 5, 1.5 if bt < 4 else 1.0, vel + v - 4)


hum(S['lift1'], 2, 78)
hum(S['lift2'], 2, 82)
for c, v in (('chorus1', 86), ('chorus2', 90)):
    hum(S[c], 3, v)
    riff_bars(S[c] + 2, A_TOPS, [(10, 9), (10, 9)], v, half=2)      # bar 4, in the hook's rest
    hum(S[c] + 4, 3, v + 2)
# bridge: the riff's hand with the lagoon's notes (low-passed)
BR = S['bridge']
riff_bars(BR, [8, 7, 12, 8, 7, (2, 10)], [(10, 9), (10, 10)], 80)
riff_bars(BR + 2, [8, 7, 12, 8, 7, (2, 10)], [(10, 9), (10, 9)], 80)
riff_bars(BR + 4, [10, 8, 12, 10, 8, (2, 10)], [(10, 10), (10, 10)], 80)
riff_bars(BR + 6, [10, 7, 12, 10, 7, (2, 10)], [(10, 9), (10, 9)], 84)
# climb: surfacing
riff_bars(S['climb'], A_TOPS, [(10, 9), (10, 11)], 88)
riff_bars(S['climb'] + 2, [10, 9, 12, 10, 7, (2, 10)], [(10, 11), (10, 9)], 94, half=1)
# last chorus: the riff itself under the hook, an octave down, then at pitch at the arrival
LOW_D = [7, 4, 9, 6, 4, (4, 7)]
for k in (0, 2, 4, 8, 10):
    riff_bars(S['chorus3'] + k, LOW_D, [(7, 9), (7, 9) if k == 10 else (7, 7)], 92, octave_low=True)
riff_bars(S['chorus3'] + 6, [7, 4, 9, 7, 4, (4, 7)], [(7, 9), (7, 7)], 92, octave_low=True)
riff_bars(S['chorus3'] + 12, [7, 4, 9, 9, 4, 9], [(7, 9), (6, 7)], 98, octave_low=True)     # Dadd9, E with its third
riff_bars(S['chorus3'] + 14, A_TOPS, [(10, 9), (10, 9)], 104)
# outro: the riff alone once more, its F# turned to F for a bar (the lagoon), and home
riff_bars(S['outro'], [10, 9, 12, 10, 7, (2, 10)], [(10, 11), (10, 10)], 84)
for off, st, f, d_, v in [(0, 1, 9, 8, 86), (.5, 2, 10, 7.5, 72), (1, 3, 9, 7, 70)]:
    bar_, beat = place(B(83) + off)
    riff.fret(bar_, beat, st, f, d_, v)

# ----------------------------------------------------------------------------------------- second clean guitar
# Open-position shapes on the top four strings, low to high; picked in 3 + 3 + 2 (the pleat).
ARP = {'A': [(4, 2), (3, 2), (2, 0), (1, 0)], 'A/C#': [(4, 2), (3, 2), (2, 2), (1, 0)],
       'Dadd9': [(4, 0), (3, 2), (2, 3), (1, 0)], 'Bm7': [(4, 4), (3, 2), (2, 0), (1, 2)], 'Bm11': [(4, 4), (3, 2), (2, 0), (1, 0)],
       'E7sus4': [(4, 2), (3, 2), (2, 0), (1, 0)], 'F#m7': [(4, 4), (3, 2), (2, 2), (1, 0)],
       'E': [(4, 2), (3, 1), (2, 0), (1, 0)], 'D/E': [(4, 2), (3, 2), (2, 3), (1, 2)], 'A/E': [(4, 2), (3, 2), (2, 2), (1, 0)],
       'Bm7/E': [(4, 2), (3, 2), (2, 0), (1, 2)]}
UP = (0, 2, -1, 1, -2, -1, 2, -2)
DOWN = (0, -1, -2, 1, -1, 2, -2, -1)


def picked(bar, n, vel, order, accents=(0, 3, 6), push=False):
    for k in range(n):
        for e in range(8):
            off = B(bar + k) + e * .5
            sh = ARP[sym(off + .5) if push and e == 7 and k < n - 1 else sym(off)]
            st, f = sh[min(len(sh) - 1, order[e])] if order[e] >= 0 else sh[order[e]]
            bar_, beat = place(off)
            arp.fret(bar_, beat, st, f, min(2.5, to_change(off)), vel + (8 if e in accents else 0) + (3 if k % 4 == 3 else 0))


def ringing(bar, beat, symbol, beats, vel, top=None):
    off = B(bar, beat)
    arp.shape(bar, beat, ARP[symbol][-top:] if top else ARP[symbol], min(beats, END - off), vel)


def arp_band(bar, n, vel):
    """The band's let-ring chords in the riff bars: the downbeat, then the push to four."""
    for k in range(n):
        b = bar + k
        ringing(b, 1, sym(B(b)), 2.5, vel)
        ringing(b, 3.5, sym(B(b)), .5, vel - 12, 3)
        ringing(b, 4, sym(B(b)), 1.0, vel - 7, 4)


arp_band(S['intro'] + 4, 4, 92)
picked(S['verse1'] + 4, 4, 74, UP)
for sec_, v in (('lift1', 82), ('lift2', 86)):
    picked(S[sec_], 2, v, DOWN)
    ringing(S[sec_] + 2, 1, 'F#m7', 4, v + 10)
    ringing(S[sec_] + 3, 1, 'E7sus4', 1.0, v + 13)
picked(S['chorus1'], 8, 84, DOWN, (0, 3, 5, 7), push=True)
arp_band(S['turn'], 4, 94)
picked(S['verse2'], 8, 76, UP)
# chorus 2 and 3: strummed in 3 + 3 + 2, pushed with the band
for c, n, v in (('chorus2', 8, 97), ('chorus3', 14, 103)):
    for k in range(n):
        b = S[c] + k
        here = sym(B(b))
        if k == 0 or (c, k) == ('chorus3', 13):
            ringing(b, 1, here, 1.5, v)
        ringing(b, 2.5, here, 1.5, v - 4)
        ringing(b, 4, here, .5, v - 8, 3)
        if k < n - 1 or c == 'chorus3':
            ringing(b, 4.5, sym(B(b + 1)), 2.0, v + 2)
ringing(S['chorus2'] + 7, 4.5, 'E7sus4', .5, 90, 4)
arp_band(S['chorus3'] + 14, 2, 104)
for k, v in enumerate((78, 82, 88)):
    picked(S['climb'] + k, 1, v, UP)
ringing(S['climb'] + 3, 1, 'E7sus4', 2.0, 100)
ringing(83, 1, 'A', 8, 84)

# bridge: the tremolo guitar
TREM = [[(4, 3), (3, 2), (1, 0)], [(4, 2), (3, 2), (2, 1), (1, 3)], [(5, 5), (4, 3), (3, 5), (2, 3)], [(5, 2), (4, 2), (3, 2), (2, 3), (1, 0)]]
for k, sh in enumerate(TREM):      # Fmaj7, C6/E, Dm9, E7sus4
    trem.shape(BR + 2 * k, 1, sh, 4 if k < 3 else 6, 86)
    if k < 3:      # the second bar: the top three strings again (F for E under the cello's F)
        trem.shape(BR + 2 * k + 1, 1.5, [(3, 2), (2, 1), (1, 1)] if k == 0 else sh[-3:], 3.5, 78)

# --------------------------------------------------------------------------------------------- acoustic guitars
# Capo at the second fret: folk shapes in G sound in A; the two top strings keep E and A through them.
AC = {'A': [(6, 3), (4, 0), (3, 0), (2, 3), (1, 3)], 'A/C#': [(5, 2), (4, 0), (3, 0), (2, 3), (1, 3)],
      'Dadd9': [(5, 3), (4, 2), (3, 0), (2, 3), (1, 3)], 'Bm7': [(5, 0), (4, 2), (3, 0), (2, 1), (1, 3)], 'Bm11': [(5, 0), (4, 2), (3, 0), (2, 3), (1, 3)],
      'E7sus4': [(5, 0), (4, 0), (3, 2), (2, 3), (1, 3)], 'F#m7': [(6, 0), (5, 2), (4, 2), (3, 0), (2, 3), (1, 3)],
      'E': [(5, 0), (4, 0), (3, 2), (2, 3), (1, 2)], 'A/E': [(4, 0), (3, 0), (2, 0), (1, 3)], 'D/E': [(4, 0), (3, 0), (2, 1), (1, 0)],
      'Bm7/E': [(4, 0), (3, 2), (2, 1), (1, 0)]}


def strum(part, off, sy, beats, vel, up=False, dead=False):
    sh = AC[sy] if part is not ac2 else AC[sy][-4:]
    if up:
        sh = sh[-4:] if len(sh) > 4 else sh[-3:]
    bar_, beat = place(off)
    part.shape(bar_, beat, sh, min(beats, END - off), vel, **({'mute': 'dead'} if dead else {}))


# patterns: (beat, beats, velocity, up, dead)
P_VERSE = [(1, 1.0, 0, 0, 0), (2, .5, -10, 0, 1), (2.5, 1.0, -12, 1, 0), (3.5, .5, -8, 1, 0), (4, .5, -6, 0, 1), (4.5, .5, -14, 1, 0)]
P_VERSE_B = [(1, 1.5, 0, 0, 0), (2.5, .5, -12, 1, 0), (3, .5, -14, 0, 1), (3.5, .5, -8, 1, 0), (4, .5, -4, 0, 0), (4.5, .5, -14, 1, 0)]
P_LIFT = [(1, .5, 0, 0, 0), (1.5, .5, -14, 1, 0), (2, .5, -6, 0, 0), (2.5, .5, -10, 1, 0), (3, .5, 0, 0, 0), (3.5, .5, -14, 1, 0), (4, .5, -4, 0, 0), (4.5, .5, -10, 1, 0)]
P_CHOR = [(1, 1.0, 0, 0, 0), (2, .5, 2, 0, 0), (2.5, .5, -10, 1, 0), (3, .5, -12, 0, 1), (3.5, .5, -8, 1, 0), (4, .5, 4, 0, 0), (4.5, .5, -4, 1, 0)]
P_CHOR_2 = [(1, .5, 0, 0, 0), (1.5, .5, -14, 1, 0), (2, .5, 4, 0, 0), (2.5, .5, -8, 1, 0), (3, .5, -8, 0, 0), (3.5, .5, -8, 1, 0), (4, .5, 4, 0, 0), (4.5, .5, -4, 1, 0)]
P_12 = [(1, 1.5, 0, 0, 0), (2.5, 1.0, -8, 1, 0), (4, .5, 2, 0, 0), (4.5, .5, -4, 1, 0)]
P_12B = [(1, 1.0, 0, 0, 0), (2, 1.0, 2, 0, 0), (3, 1.0, -4, 0, 0), (4, .5, 4, 0, 0), (4.5, .5, -4, 1, 0)]


def strums(part, bar, n, pats, vel, push=False, on=False):
    for k in range(n):
        b = bar + k
        for bt, beats, dv, up, dead in pats[k % len(pats)]:
            off = B(b, bt)
            sy = sym(off + .5) if push and bt == 4.5 and (on or k < n - 1) else sym(off)
            strum(part, off, sy, beats, vel + dv + (3 if k % 4 == 3 else 0), up, dead)


# intro: one ringing chord a bar from bar 3, then the strum
for b, v in ((3, 74), (4, 78)):
    strum(ac1, B(b), sym(B(b)), 4, v)
strums(ac1, S['intro'] + 4, 4, [P_CHOR, P_VERSE_B], 92)
strums(ac1, S['verse1'], 8, [P_VERSE, P_VERSE, P_VERSE, P_VERSE_B], 86)
for sec_, v in (('lift1', 86), ('lift2', 88)):
    strums(ac1, S[sec_], 3, [P_LIFT], v)
    strum(ac1, B(S[sec_] + 3), 'E7sus4', 1.0, v + 10)
    strum(ac1, B(S[sec_] + 3, 2.5), 'E7sus4', .5, v + 6)
    strum(ac1, B(S[sec_] + 3, 4.5), 'Dadd9', .5, v + 10)
strums(ac1, S['chorus1'], 8, [P_CHOR], 98, push=True)
strums(ac1, S['turn'], 4, [P_CHOR, P_VERSE_B], 96)
strums(ac1, S['verse2'], 8, [P_VERSE_B, P_VERSE], 88)
strums(ac1, S['chorus2'], 8, [P_CHOR_2, P_CHOR], 104, push=True)
for k in range(3):     # climb: quarters, then eighths
    for e in range(4 if k == 0 else 8):
        bt = 1 + e * (1 if k == 0 else .5)
        strum(ac1, B(S['climb'] + k, bt), sym(B(S['climb'] + k)), .5 if k else 1.0, 74 + 7 * k + (6 if bt in (1, 3) else 0), up=bt % 1 > 0)
strum(ac1, B(S['climb'] + 3), 'E7sus4', 1.5, 104)
strum(ac1, B(S['climb'] + 3, 4.5), 'Dadd9', .5, 106)
strums(ac1, S['chorus3'], 14, [P_CHOR_2, P_CHOR_2, P_CHOR, P_CHOR_2], 110, push=True, on=True)
strums(ac1, S['chorus3'] + 14, 2, [P_CHOR_2], 110)
strum(ac1, B(81), 'Dadd9', 4, 84)
strum(ac1, B(83), 'A', 8, 88)
# the twelve-string: choruses and the turn, half as many strokes
strums(ac2, S['chorus1'], 8, [P_12], 88, push=True)
strums(ac2, S['turn'], 4, [P_12], 88)
strums(ac2, S['chorus2'], 8, [P_12B, P_12], 96, push=True)
strums(ac2, S['chorus3'], 14, [P_12B], 98, push=True, on=True)
strums(ac2, S['chorus3'] + 14, 2, [P_CHOR_2], 100)
strum(ac2, B(83), 'A', 8, 80)

# ----------------------------------------------------------------------------------------------- gritty guitars
PW = {'Dadd9': [(5, 5), (4, 7), (3, 7)], 'A/C#': [(5, 7), (4, 7), (3, 9)], 'A': [(6, 5), (5, 7), (4, 7)], 'Bm11': [(5, 2), (4, 4), (3, 4)],
      'E7sus4': [(6, 0), (5, 2), (4, 2)], 'F#m7': [(6, 2), (5, 4), (4, 4)], 'E': [(6, 0), (5, 2), (4, 2)]}


def power(part, off, sy, beats, vel, mute=None, strings=3):
    bar_, beat = place(off)
    part.shape(bar_, beat, PW[sy][:strings], min(beats, END - off), vel, **({'mute': mute} if mute else {}))


def chugs(part, bar, n, vel, grow=0):
    for k in range(n):
        for e in range(8):
            off = B(bar + k) + e * .5
            power(part, off, sym(off), .45, round(vel + grow * (k * 8 + e) / (n * 8)) + (6 if e % 4 == 0 else 0), 'palm', 2)


# lifts: palm-muted eighths that grow, the stop, the push
for sec_, v, w in (('lift1', 74, 104), ('lift2', 78, 106)):
    chugs(grit, S[sec_], 3, v, 18)
    power(grit, B(S[sec_] + 3), 'E7sus4', 1.0, w)
    power(grit, B(S[sec_] + 3, 2.5), 'E7sus4', .45, w - 4)
    power(grit, B(S[sec_] + 3, 4.5), 'Dadd9', .5, w + 4)
# chorus 1: held, struck with the hook's off-beats
for k in range(8):
    b = S['chorus1'] + k
    here = sym(B(b))
    if k in (0, 3, 7):
        power(grit, B(b), here, 1.5, 102)
    if k == 3:
        power(grit, B(b, 3), here, 1.5, 96)
    elif k == 7:
        power(grit, B(b, 2.5), here, 2.0, 98)
    else:
        power(grit, B(b, 2.5), here, 1.0, 98)
        power(grit, B(b, 3.5), here, 1.0, 96)
    if k < 7:
        power(grit, B(b, 4.5), sym(B(b + 1)), 2.0 if k + 1 not in (3, 7) else .5, 106)
# turn and arrival: the riff's accents


def riff_hits(part, bar, n, vel):
    for k in range(n):
        for bt, beats in (((1, 1.5), (2.5, 1.5), (4, 1.0)) if k % 2 == 0 else ((1.5, 1.5), (3, 1.0), (4, 1.0))):
            power(part, B(bar + k, bt), sym(B(bar + k)), beats, vel if bt < 2 else vel - 5)


riff_hits(grit, S['turn'], 4, 100)
# chorus 2: eighths, palm-muted between open accents; chorus 3: open eighths


def drive8(part, bar, n, vel, open_all, on=False):
    for k in range(n):
        for e in range(8):
            off = B(bar + k) + e * .5
            sy = sym(off + .5) if e == 7 and (on or k < n - 1) else sym(off)
            if open_all:
                power(part, off, sy, .5, vel + {0: 4, 3: 6, 7: 8}.get(e, -4 if e % 2 else 0))
            elif e in (0, 3, 5, 7):
                power(part, off, sy, .5, vel + {0: 2, 3: 4, 7: 8}.get(e, 0))
            else:
                power(part, off, sy, .45, vel - 14, 'palm', 2)


drive8(grit, S['chorus2'], 8, 98, False)
for e in range(8):      # climb, bar 63: the low E, palm-muted, growing
    grit.fret(S['climb'] + 2, 1 + e * .5, 6, 0, .45, 84 + 3 * e + (5 if e % 4 == 0 else 0), mute='palm')
power(grit, B(S['climb'] + 3), 'E7sus4', 1.5, 112)
power(grit, B(S['climb'] + 3, 4.5), 'Dadd9', .5, 114)
power(grit2, B(S['climb'] + 3, 4.5), 'Dadd9', .5, 112)
drive8(grit, S['chorus3'], 14, 104, True, on=True)
for k in range(14):      # the second one holds: two chords a bar, with the push
    b = S['chorus3'] + k
    if k in (0, 13):
        power(grit2, B(b), sym(B(b)), 1.5, 106)
    power(grit2, B(b, 2.5), sym(B(b)), 2.0, 102)
    power(grit2, B(b, 4.5), sym(B(b + 1)), 2.0 if k < 13 else .5, 108)
riff_hits(grit, S['chorus3'] + 14, 2, 110)
riff_hits(grit2, S['chorus3'] + 14, 2, 110)
power(grit, B(81), 'Dadd9', 3.5, 92)
power(grit2, B(81), 'Dadd9', 3.5, 90)

# ------------------------------------------------------------------------------------------------------- bass


def bl(bar, notes, scale=0):
    """(beat, pitch, beats, velocity) in one bar."""
    for bt, p, beats, v in notes:
        bass.note(bar, bt, p, beats, min(127, v + scale))


R_A = [(1, 'A1', 1.4, 108), (2.5, 'A1', .45, 96), (3, 'E2', .45, 102), (3.5, 'F#2', .45, 98), (4, 'E2', .45, 102), (4.5, 'B1', .45, 96)]
R_C = [(1, 'C#2', 1.4, 106), (2.5, 'C#2', .45, 96), (3, 'E2', .45, 102), (3.5, 'A2', .45, 104), (4, 'F#2', .45, 100), (4.5, 'E2', .45, 98)]
R_D = [(1, 'D2', 1.4, 108), (2.5, 'D2', .45, 96), (3, 'A2', .45, 106), (3.5, 'F#2', .45, 100), (4, 'E2', .45, 100), (4.5, 'C#2', .45, 96)]
R_E = [(1, 'E1', 1.4, 110), (2.5, 'E1', .45, 98), (3, 'B1', .45, 100), (3.5, 'D2', .45, 102), (4, 'E2', .45, 106), (4.5, 'B1', .45, 98)]
for k, r in enumerate((R_A, R_C, R_D, R_E)):
    bl(S['intro'] + 4 + k, r)
    bl(S['turn'] + k, r, 4)
# verse 1: long roots, and the bass speaks in the tune's rests
V1 = [[(1, 'A1', 2.9, 100), (4, 'E1', .45, 88), (4.5, 'B1', .45, 92)],
      [(1, 'C#2', 1.9, 98), (3, 'E2', .45, 92), (3.5, 'F#2', .45, 94), (4, 'A2', .45, 98), (4.5, 'F#2', .45, 92)],
      [(1, 'D2', 2.9, 100), (4, 'F#2', .45, 90), (4.5, 'C#2', .45, 92)],
      [(1, 'B1', 1.9, 98), (3, 'D2', .45, 92), (3.5, 'E2', .45, 94), (4, 'F#2', .45, 96), (4.5, 'E2', .45, 92)],
      [(1, 'A1', 1.4, 102), (2.5, 'A1', .9, 92), (3.5, 'E2', .9, 94), (4.5, 'B1', .45, 92)],
      [(1, 'C#2', 1.4, 100), (2.5, 'E2', .9, 92), (3.5, 'F#2', .45, 94), (4, 'E2', .45, 94), (4.5, 'C#2', .45, 92)],
      [(1, 'D2', 1.4, 102), (2.5, 'A2', .9, 98), (3.5, 'F#2', .45, 94), (4, 'E2', .45, 94), (4.5, 'D2', .45, 92)],
      [(1, 'E2', 1.4, 102), (2.5, 'B1', .9, 94), (3.5, 'E1', .45, 98), (4, 'F#1', .45, 98), (4.5, 'A1', .45, 98)]]
V2 = [[(1, 'A1', 1.4, 104), (2.5, 'E2', .45, 94), (3, 'A1', .9, 96), (4, 'A2', .45, 100), (4.5, 'E2', .45, 92)],
      [(1, 'C#2', 1.4, 102), (2.5, 'C#2', .45, 92), (3, 'E2', .45, 94), (3.5, 'F#2', .45, 96), (4, 'A2', .45, 102), (4.5, 'E2', .45, 94)],
      [(1, 'D2', 1.4, 104), (2.5, 'A2', .45, 98), (3, 'D2', .9, 96), (4, 'F#2', .45, 98), (4.5, 'E2', .45, 92)],
      [(1, 'B1', 1.4, 102), (2.5, 'F#2', .45, 94), (3, 'E2', .45, 96), (3.5, 'D2', .45, 94), (4, 'B1', .45, 96), (4.5, 'E1', .45, 92)],
      [(1, 'A1', 1.4, 104), (2.5, 'E2', .45, 94), (3, 'A1', .45, 96), (3.5, 'C#2', .45, 94), (4, 'E2', .45, 98), (4.5, 'B1', .45, 92)],
      [(1, 'C#2', 1.4, 102), (2.5, 'E2', .9, 96), (3.5, 'A2', .45, 102), (4, 'F#2', .45, 98), (4.5, 'E2', .45, 94)],
      [(1, 'D2', 1.4, 104), (2.5, 'F#2', .45, 96), (3, 'A2', .9, 102), (4, 'F#2', .45, 98), (4.5, 'D2', .45, 94)],
      [(1, 'E2', .9, 106), (2, 'E2', .45, 96), (2.5, 'B1', .9, 98), (3.5, 'E1', .45, 102), (4, 'F#1', .45, 102), (4.5, 'A1', .45, 104)]]
for k in range(8):
    bl(S['verse1'] + k, V1[k])
    bl(S['verse2'] + k, V2[k])
for sec_, sc in (('lift1', 0), ('lift2', 3)):
    b = S[sec_]
    bl(b, [(1 + .5 * e, 'B1' if e < 4 else 'C#2', .45, 94 + 2 * e + (6 if e % 4 == 0 else 0)) for e in range(8)], sc)
    bl(b + 1, [(1 + .5 * e, 'D2' if e < 4 else 'E2', .45, 98 + e + (6 if e % 4 == 0 else 0)) for e in range(8)], sc)
    bl(b + 2, [(1 + .5 * e, 'F#2' if e < 5 else ('A2', 'F#2', 'E2')[e - 5], .45, 102 + e + (4 if e == 0 else 0)) for e in range(8)], sc)
    bl(b + 3, [(1, 'E1', 1.0, 114), (2.5, 'E1', .45, 110), (4.5, 'D2', .45, 112)], sc)


def chorus_bass(bar, end, scale=0, busy=False):
    d1 = [(1, 'D2', .45, 108), (1.5, 'D2', .45, 96), (2, 'D2', .45, 102), (2.5, 'A2', .45, 106), (3, 'F#2', .45, 100), (3.5, 'E2', .45, 98), (4, 'D2', .45, 102), (4.5, 'C#2', .45, 108)]
    d2 = [(1, 'D2', .45, 108), (1.5, 'D2', .45, 96), (2, 'F#2', .45, 102), (2.5, 'A2', .9, 108), (3.5, 'F#2', .45, 100), (4, 'E2', .45, 102), (4.5, 'C#2', .45, 108)]
    c1 = [(1, 'C#2', .45, 106), (1.5, 'C#2', .45, 96), (2, 'C#2', .45, 102), (2.5, 'E2', .45, 102), (3, 'A2', .45, 106), (3.5, 'E2', .45, 98), (4, 'C#2', .45, 102), (4.5, 'B1', .45, 108)]
    c2 = [(1, 'C#2', .45, 106), (1.5, 'E2', .45, 98), (2, 'A2', .9, 106), (3, 'F#2', .45, 100), (3.5, 'E2', .45, 98), (4, 'C#2', .45, 102), (4.5, 'B1', .45, 108)]
    b1 = [(1, 'B1', .45, 106), (1.5, 'B1', .45, 96), (2, 'B1', .45, 102), (2.5, 'F#2', .45, 104), (3, 'E2', .45, 100), (3.5, 'D2', .45, 98), (4, 'B1', .45, 102), (4.5, 'A1', .45, 108)]
    a1 = [(1, 'A1', .45, 106), (1.5, 'A1', .45, 96), (2, 'E2', .45, 104), (2.5, 'A2', .9, 108), (3.5, 'E2', .45, 100), (4, 'F#2', .45, 102), (4.5, 'E2', .45, 100)]
    b2 = [(1, 'B1', .45, 106), (1.5, 'B1', .45, 98), (2, 'D2', .45, 102), (2.5, 'F#2', .9, 106), (3.5, 'E2', .45, 100), (4, 'D2', .45, 102), (4.5, 'E2', .45, 108)]
    for k, r in enumerate([d1, c1, b1, a1, d2 if busy else d1, c2 if busy else c1, b2, end]):
        bl(bar + k, r, scale)


E_TURN = [(1, 'E2', .45, 106), (1.5, 'E2', .45, 96), (2, 'D2', .45, 102), (2.5, 'B1', .9, 104), (3.5, 'E1', .45, 104), (4, 'F#1', .45, 104), (4.5, 'E1', .45, 100)]
E_DIVE = [(1, 'E2', .45, 108), (1.5, 'E2', .45, 98), (2, 'D2', .45, 102), (2.5, 'B1', .9, 104), (3.5, 'A1', .45, 102), (4, 'E1', .95, 106)]
E_ON = [(1, 'E2', .45, 108), (1.5, 'E2', .45, 98), (2, 'E1', .45, 106), (2.5, 'B1', .9, 106), (3.5, 'E2', .45, 104), (4, 'B1', .45, 104), (4.5, 'D2', .45, 110)]
chorus_bass(S['chorus1'], E_TURN)
chorus_bass(S['chorus2'], E_DIVE, 3, True)
# bridge: the low lagoon, two bars a note
for k, (p, up) in enumerate((('F1', 'C2'), ('E1', 'G1'), ('D1', 'A1'), ('E1', 'B1'))):
    bl(BR + 2 * k, [(1, p, 3.4, 104), (4.5, up, .45, 90)])
    bl(BR + 2 * k + 1, [(1, p, 1.9, 98), (3, up, 1.4, 92), (4.5, p, .45, 88)])
for k in range(3):
    bl(S['climb'] + k, [(1 + .5 * e, 'E1' if e < 6 or k < 2 else 'E2', .45, 82 + 7 * k + e // 2 + (6 if e % 4 == 0 else 0)) for e in range(8)])
bl(S['climb'] + 3, [(1, 'E1', 1.5, 114), (4.5, 'D2', .45, 114)])
C3 = S['chorus3']
chorus_bass(C3, E_ON, 6, True)
for k, r in enumerate([
        [(1, 'D2', .45, 108), (1.5, 'D2', .45, 98), (2, 'F#2', .45, 104), (2.5, 'A2', .9, 108), (3.5, 'F#2', .45, 100), (4, 'D2', .45, 104), (4.5, 'C#2', .45, 108)],
        [(1, 'C#2', .45, 106), (1.5, 'E2', .45, 98), (2, 'A2', .9, 108), (3, 'E2', .45, 100), (3.5, 'C#2', .45, 100), (4, 'A1', .45, 102), (4.5, 'B1', .45, 108)],
        [(1, 'B1', .45, 106), (1.5, 'B1', .45, 98), (2, 'D2', .45, 104), (2.5, 'F#2', .9, 106), (3.5, 'E2', .45, 100), (4, 'D2', .45, 102), (4.5, 'F#2', .45, 108)],
        [(1, 'F#2', .45, 106), (1.5, 'F#2', .45, 98), (2, 'A2', .45, 106), (2.5, 'F#2', .9, 104), (3.5, 'E2', .45, 100), (4, 'C#2', .45, 104), (4.5, 'D2', .45, 108)],
        [(1 + .5 * e, 'E2' if e == 7 else 'D2', .45, (110, 100, 104, 106, 104, 106, 108, 112)[e]) for e in range(8)],
        [(1, 'E2', .45, 112), (1.5, 'E2', .45, 104), (2, 'E2', .45, 106), (2.5, 'E2', .45, 108), (3, 'E1', .45, 112), (3.5, 'E1', .45, 108), (4, 'G#1', .45, 112), (4.5, 'A1', .45, 116)],
        [(1, 'A1', 1.4, 114), (2.5, 'A1', .45, 106), (3, 'E2', .45, 110), (3.5, 'F#2', .45, 106), (4, 'A2', .45, 112), (4.5, 'E2', .45, 106)],
        [(1, 'C#2', 1.4, 112), (2.5, 'C#2', .45, 106), (3, 'E2', .45, 110), (3.5, 'A2', .45, 112), (4, 'F#2', .45, 108), (4.5, 'E2', .45, 106)]]):
    bl(C3 + 8 + k, r, 6)
bl(81, [(1, 'D2', 3.8, 104)])
bl(82, [(1, 'D2', 1.9, 92), (3, 'F1', 1.8, 90)])
bl(83, [(1, 'A1', 7.5, 100)])

# ------------------------------------------------------------------------------------------------------- drums
K, SN, SS, T1, T2, T3, FT, HH, PH, OH, CR, CR2, RD, BELL = 36, 38, 37, 47, 45, 43, 41, 42, 44, 46, 49, 57, 51, 53


def d(bar, beat, key, vel, beats=.25):
    drums.note(bar, beat, key, beats, max(1, min(127, vel)))


def hats(bar, key, hi, lo, skip=(), openers=()):
    for e in range(8):
        bt = 1 + e * .5
        if bt not in skip:
            d(bar, bt, OH if bt in openers else key, (hi if e % 2 == 0 else lo) + (6 if bt in openers else 0) + (3 if e == 0 else 0))


def ghosts(bar, places, vel=34):
    for bt in places:
        d(bar, bt, SN, vel)


def groove(bar, kicks, sn=SN, snv=106, kv=108, backs=(2, 4)):
    for bt in kicks:
        d(bar, bt, K, kv if bt % 1 == 0 else kv - 8)
    for bt in backs:
        d(bar, bt, sn, snv)


FILLS = {'in': [(3, FT, -6), (3.5, T2, -8), (4, SN, 4), (4.25, SN, -16), (4.5, SN, 8)],
         'short': [(4, SN, 4), (4.25, SN, -14), (4.5, T1, -2), (4.75, FT, 2)],
         'toms': [(3, T1, -2), (3.25, T1, -14), (3.5, T2, -4), (3.75, T2, -12), (4, T3, 0), (4.25, SN, -8), (4.5, FT, 4), (4.75, FT, 2)],
         'fall': [(2.5, T1, 0), (3, SN, 2), (3.25, T1, -8), (3.5, T2, 0), (4, FT, 4), (4.5, FT, 0)]}


def fill(bar, kind, v=100):
    for bt, key, dv in FILLS[kind]:
        d(bar, bt, key, v + dv)


def riff_groove(bar, n, v=0):
    """The kick follows the riff's threes: 1, 2+, 3+ | 1+, 3."""
    for k in range(n):
        groove(bar + k, (1.5, 3) if k % 2 else (1, 2.5, 3.5), snv=108 + v, kv=110 + v)
        hats(bar + k, HH, 88 + v, 70 + v, openers=(4.5,) if k % 2 else ())
        ghosts(bar + k, (2.75,) if k % 2 else (1.75,), 36 + v // 2)
    d(bar, 1, CR, 108 + v)


# intro: bar 4 brings the band in
fill(4, 'in', 98)
riff_groove(5, 3)
groove(8, (1.5, 3), snv=108, kv=110, backs=(2,))
hats(8, HH, 88, 70, skip=(4, 4.5))
fill(8, 'short', 100)
# verse 1: side stick, closed hats, the kick leaving room
for k in range(8):
    b = S['verse1'] + k
    if k < 4:
        groove(b, (1, 3) if k % 2 == 0 else (1, 2.5, 3), sn=SS, snv=92, kv=100)
        hats(b, HH, 76, 56)
    else:
        groove(b, (1, 2.5, 3) if k % 2 == 0 else (1, 2.5, 3, 4.5), sn=SS, snv=96, kv=102, backs=(2,) if k == 7 else (2, 4))
        hats(b, HH, 80, 60, openers=(4.5,) if k == 5 else (), skip=(4, 4.5) if k == 7 else ())
d(S['verse1'], 1, RD, 84)
fill(S['verse1'] + 7, 'short', 92)


def lift_drums(b, v):
    for k in range(2):      # floor tom eighths under the backbeat, growing
        for e in range(8):
            d(b + k, 1 + e * .5, FT, 64 + v + 4 * k + 2 * e + (6 if e % 2 == 0 else -4))
        groove(b + k, (1, 3), snv=102 + v + 2 * k, kv=102 + v)
    for e in range(8):      # snare eighths over the kick's quarters
        d(b + 2, 1 + e * .5, SN, 80 + v + 3 * e + (8 if e % 2 == 0 else -8))
    for q in range(4):
        d(b + 2, 1 + q, K, 102 + v)
        d(b + 2, 1 + q, PH, 80)
    d(b + 2, 4.75, SN, 96 + v)
    for bt in (1, 2.5):     # the stop
        d(b + 3, bt, K, 114 + v)
        d(b + 3, bt, SN, 110 + v)
        d(b + 3, bt, CR if bt == 1 else CR2, 104 + v)
    d(b + 3, 4.25, SN, 84 + v)
    d(b + 3, 4.5, K, 116)
    d(b + 3, 4.5, SN, 104 + v)
    d(b + 3, 4.5, CR, 116)


lift_drums(S['lift1'], -6)


def chorus_drums(bar, n, cym, hi, lo, v, kicks=((1, 2.5, 3, 4.5), (1, 2.5, 3, 4.5), (1, 2.5, 3, 4.5), (1, 2.5, 3, 3.5)), crashes=()):
    for k in range(n):
        b = bar + k
        groove(b, kicks[k % 4], snv=112 + v, kv=112 + v)
        for e in range(8):
            d(b, 1 + e * .5, cym, (hi if e % 2 == 0 else lo) + v)
        ghosts(b, ((1.75,), (3.25,), (1.75, 3.75), ())[k % 4], 38)
        if k in crashes:
            d(b, 1, CR if k % 8 == 0 else CR2, 108 + v)


C1, C2 = S['chorus1'], S['chorus2']
chorus_drums(C1, 7, OH, 90, 74, 0, crashes=(4,))
groove(C1 + 7, (1, 2.5), snv=112, kv=112, backs=(2,))
for bt in (1, 1.5, 2, 2.5):
    d(C1 + 7, bt, OH, 88 if bt % 1 == 0 else 74)
fill(C1 + 7, 'toms', 104)
riff_groove(S['turn'], 3, 4)
groove(S['turn'] + 3, (1.5, 3), snv=110, kv=112)
hats(S['turn'] + 3, HH, 88, 70, skip=(4.5,))
d(S['turn'] + 3, 4.5, SN, 88)
d(S['turn'] + 3, 4.75, FT, 92)
# verse 2: the snare itself; the kick syncopated
for k in range(8):
    b = S['verse2'] + k
    groove(b, (1, 2.5, 3.5) if k % 2 == 0 else (1, 2.5, 4.5), snv=98, kv=104, backs=(2,) if k == 7 else (2, 4))
    hats(b, HH, 82, 62, openers=(4.5,) if k == 3 else (), skip=(4, 4.5) if k == 7 else ())
    ghosts(b, ((2.75,), (1.75, 3.75))[k % 2], 32)
fill(S['verse2'] + 7, 'short', 96)
lift_drums(S['lift2'], -3)
chorus_drums(C2, 7, RD, 100, 80, 2, crashes=(4,))
for k in range(7):
    d(C2 + k, 3, BELL, 92)
groove(C2 + 7, (1, 2), snv=114, kv=114, backs=(2,))
for bt in (1, 1.5, 2):
    d(C2 + 7, bt, RD, 100 if bt % 1 == 0 else 80)
fill(C2 + 7, 'fall', 106)
# bridge: half time
d(BR, 1, CR2, 104)
for k in range(8):
    b = BR + k
    d(b, 1, K, 100)
    if k % 2:
        d(b, 2.5, K, 84)
    d(b, 3, SS if k < 6 else SN, 92 if k < 6 else 96)
    if k < 7:
        for q in range(4):
            d(b, 1 + q, RD, 70 if q % 2 == 0 else 60)
        if k % 2:
            d(b, 4.5, RD, 54)
for bt, v, key in ((3.5, 78, FT), (4, 86, FT), (4.25, 78, T3), (4.5, 92, FT), (4.75, 94, FT)):
    d(BR + 7, bt, key, v)
# climb
CB = S['climb']
for k in range(3):
    for q in range(4):
        d(CB + k, 1 + q, K, 92 + 6 * k + q)
for e in range(8):
    d(CB, 1 + e * .5, FT, 64 + 2 * e + (6 if e % 2 == 0 else 0))
    d(CB + 1, 1 + e * .5, SN, 66 + 3 * e + (6 if e % 2 == 0 else -4))
for e in range(16):
    d(CB + 2, 1 + e * .25, SN, 70 + 2 * e + (8 if e % 4 == 0 else -4 if e % 2 else 0))
for key, v in ((K, 118), (SN, 114), (CR, 112)):
    d(CB + 3, 1, key, v)
d(CB + 3, 4, FT, 96)
d(CB + 3, 4.25, SN, 92)
for key, v in ((K, 120), (SN, 112), (CR, 120)):
    d(CB + 3, 4.5, key, v)
# last chorus
chorus_drums(C3, 7, RD, 106, 86, 6, kicks=((1, 2.5, 3, 4.5), (1, 1.5, 2.5, 3, 4.5), (1, 2.5, 3, 4.5), (1, 2.5, 3, 3.5)), crashes=(2, 4, 6))
for k in range(7):
    d(C3 + k, 3, BELL, 98)
groove(C3 + 7, (1, 2.5, 3), snv=118, kv=118, backs=(2,))
for bt in (1, 1.5, 2, 2.5):
    d(C3 + 7, bt, RD, 104)
fill(C3 + 7, 'toms', 108)
chorus_drums(C3 + 8, 4, OH, 98, 84, 6, kicks=((1, 1.5, 2.5, 3, 4.5), (1, 2.5, 3, 4.5), (1, 1.5, 2.5, 3, 4.5), (1, 2.5, 3, 3.5, 4.5)), crashes=(0,))
for q in range(4):      # the climb to the seventh note: every beat, then sixteenths
    d(C3 + 12, 1 + q, K, 116)
    d(C3 + 12, 1 + q, SN, 108 + q)
    d(C3 + 12, 1 + q, CR2 if q == 0 else OH, 104)
    d(C3 + 12, 1.5 + q, OH, 88)
    d(C3 + 13, 1 + q, K, 116)
for e in range(14):
    d(C3 + 13, 1 + e * .25, SN, 84 + 2 * e + (8 if e % 4 == 0 else -6 if e % 2 else 0))
for key, v in ((K, 122), (SN, 118), (CR, 122)):
    d(C3 + 13, 4.5, key, v)
for k in range(2):
    b = C3 + 14 + k
    groove(b, ((1, 2.5, 3.5), (1.5, 3))[k], snv=118, kv=118)
    for e in range(8):
        d(b, 1 + e * .5, RD, 108 if e % 2 == 0 else 88)
    d(b, 1, CR2 if k == 0 else CR, 114)
d(C3 + 15, 4.5, SN, 104)
d(C3 + 15, 4.75, FT, 108)
for bar_, key, v in ((81, K, 112), (81, CR, 108), (81, SN, 90), (83, K, 92), (83, RD, 66)):
    d(bar_, 1, key, v)

# ---------------------------------------------------------------------------------- tambourine, shaker, cymbal
for k in range(4):
    for bt, v in ((2, 92), (4, 96)):
        tamb.note(S['intro'] + 4 + k, bt, 54, .25, v)
for k in range(8):
    for bt, v in ((2, 100), (4, 104)):
        tamb.note(S['chorus1'] + k, bt, 54, .25, v)
for k in range(4):
    for e in range(8):
        tamb.note(S['turn'] + k, 1 + e * .5, 54, .25, 102 if e in (2, 6) else 70 if e % 2 == 0 else 62)
for sec_, n, plus in (('chorus2', 8, 8), ('chorus3', 16, 12)):
    for k in range(n):
        for e in range(8):
            tamb.note(S[sec_] + k, 1 + e * .5, 54, .25, min(120, plus + (102 if e in (2, 6) else 76 if e % 2 == 0 else 64)))
        if sec_ == 'chorus3':
            tamb.note(S[sec_] + k, 4.75, 54, .25, 70)
for k in range(8):
    for s in range(16):
        shaker.note(S['verse2'] + k, 1 + s * .25, 71, .2, 84 if s % 4 == 2 else 66 if s % 4 == 0 else 50)
for k in range(3):
    for s in range(16):
        shaker.note(S['lift2'] + k, 1 + s * .25, 71, .2, min(112, 70 + 8 * k + (14 if s % 4 == 2 else 0) - (10 if s % 2 else 0)))
for k in range(8):
    for e in range(8):
        shaker.note(S['bridge'] + k, 1 + e * .5, 71, .4, 62 if e % 2 == 0 else 46)
# cymbal swells that peak on the push into each chorus (1.2, 1.5 and 3.7 s after they start) and on the dive
for lands, key, rise, v in ((B(21) - .5, 28, 1.5, 92), (B(45) - .5, 28, 1.5, 92), (B(65) - .5, 29, 3.7, 104), (B(53), 27, 1.2, 84)):
    bar_, beat = place(round((lands - rise * 134 / 60) * 48) / 48)
    swell.note(bar_, round(beat, 4), key, 8 if key == 29 else 4, v)

# ------------------------------------------------------------------------------------------------ voices, glass
VO = {'Dadd9': ['D3', 'F#3', 'A3'], 'A/C#': ['C#3', 'E3', 'A3'], 'Bm11': ['B2', 'F#3', 'A3'], 'A': ['A2', 'E3', 'A3'], 'E7sus4': ['B2', 'E3', 'A3'],
      'F#m7': ['C#3', 'F#3', 'A3'], 'E': ['B2', 'E3', 'G#3']}
BREATH = (4, 8, 12, 16)       # the voices breathe before these bars of the chorus
vo_bars = [VO[sym(B(C3 + k))] for k in range(16)]
for k in range(16):
    for j, p in enumerate(vo_bars[k]):
        if k and k not in BREATH and p in vo_bars[k - 1]:     # common tones are held, not struck again
            continue
        run = 1
        while k + run < 16 and (k + run) not in BREATH and p in vo_bars[k + run]:
            run += 1
        early = .5 if k else 0
        end = run * 4 - (1.0 if (k + run) in BREATH else .5)
        bar_, beat = place(B(C3 + k) - early)
        voices.note(bar_, beat, p, end + early, 78 + (6 if k >= 8 else 0) + j * 2)
for b, p, beats, v in ((BR, 'E5', 16, 62), (BR, 'A5', 16, 60), (BR + 4, 'E5', 12, 66), (BR + 4, 'A5', 12, 64), (BR + 7, 'D5', 4, 64), (BR + 7, 'A5', 4, 66)):
    glass.note(b, 1, p, beats, v)

# --------------------------------------------------------------------------------------------- bends on the leads


def vibrato(start, length, cents, rate_per_beat=2.6):
    """Guitar vibrato: the string only goes up; from 0 to `cents` and back, after a wait."""
    x = start + min(.75, length * .45)
    end = start + length - .12
    pts = [[round(start, 4), 0.0], [round(x, 4), 0.0]]
    step, up = 1 / rate_per_beat / 2, True
    while x + step < end:
        x += step
        pts.append([round(x, 4), cents / 100 if up else 0.0])
        up = not up
    return pts + [[round(end, 4), 0.0]]


def bends(track, longest, scoop, cents):
    pts, seen = [[0, 0.0]], set()
    for n in sorted(track['notes'], key=lambda n: n['on']):
        if n.get('mute') or n['on'] in seen or n['duration'] < longest:
            continue
        seen.add(n['on'])
        if scoop and n['duration'] >= 2:
            pts += [[round(n['on'] - .03, 4), 0.0], [round(n['on'] - .02, 4), -scoop], [round(n['on'] + .16, 4), 0.0]]
            pts += vibrato(n['on'] + .18, n['duration'] - .18, cents)
        else:
            pts += vibrato(n['on'], n['duration'], cents)
    out = []
    for p in pts:
        if not out or p[0] > out[-1][0]:
            out.append(p)
    return out


hook.track['performance']['bend'] = bends(hook.track, 1.5, 1.0, 22)
lead.track['performance']['bend'] = bends(lead.track, 1.5, 0, 28)

# ------------------------------------------------------------------------------------------- words, style, plan
assoc = json.loads((FOLDER / 'association.json').read_text(encoding='utf-8'))
song.project['association'] = {
    'source': assoc['source'], 'seed': assoc['seed'], 'words': assoc['words'],
    'whole': 'Before anyone else is up, someone in a matte green beret sits on the bench by a flooded quarry at the bottom of a canyon, the lagoon, '
             'the pleats of her skirt soaked and clammy from the night, a bowl of peelings on her knees for the compost beside the beehive. '
             'One bee circles one flower, and then another bee. The canyon is in shadow, everything matte; the sun comes down the wall one stripe '
             'of rock at a time. She sings, and the canyon answers. Once she goes into the lagoon, where the same song is green and slow and in '
             'another key; she comes up, and the last stripe is hers: noon, the whole hive, every colour with its shine.',
    'gives': [
        {'level': 'rhythm', 'what': 'the beehive: a six-sided cell, so the riff runs in sixes against the bar (6 + 6 + 4 eighths), and the kick, the gritty guitar and the chorus\'s fourths take its threes', 'where': 'riff, bars 1-8, 29-32, 79-80; chorus bars 5-6; the kick in the riff bars'},
        {'level': 'harmony', 'what': 'matte: six notes only (A B C# D E F#), every E chord a sus4; the seventh, G#, and the first true E-A cadence are noon', 'where': 'G# first with the push into bar 78; the cadence of bars 78-79'},
        {'level': 'form', 'what': 'the sun coming down by stripes: a layer a section, a chorus bass falling by step D C# B A under a climbing tune; the lagoon as the bridge', 'where': 'the plan; chorus bars 1-4; bars 53-60'},
        {'level': 'melody', 'what': 'the canyon answers: each line rests and something replies; the bee: the verse tune circles E; the bridge is the hook seen in the lagoon (its letters with C and F natural, at half speed)', 'where': 'verses; bars 24 and 48; cello, bars 53-60'},
        {'level': 'sounds', 'what': 'the bowl: a rim of glass holds E and A through the bridge, the two notes the song\'s chords share; soaked: spring reverb and tremolo; the beret: the gritty guitar dry and without shine', 'where': 'glass and trem, bars 53-60; arp; grit'},
        {'level': 'mix', 'what': 'the dive: the riff goes under a low-pass at bar 53 and comes up out of it by bar 64; the hook alone has the canyon echo, from side to side', 'where': 'riff, bars 53-64; hook'}]}
song.project['style'] = {'primary': 'rock/alternative', 'borrow': {'harmony': 'pop/uptempo', 'melody': 'pop/uptempo'}}


def plan(ident, sounds, leads, differs, intensity, **kw):
    return {'section': ident, 'sounds': sounds, 'leads': leads, 'differs': differs, 'intensity': intensity, **kw}


BAND = ['riff', 'ac1', 'arp', 'bass', 'drums']
song.project['plan'] = {
    'identity': 'A riff in sixes over a tune that answers itself; six notes until the last chorus gives the seventh.',
    'high_point': {'section': 'chorus3', 'means': 'the fourths climb on past F# to G# (unheard until the push into bar 78) and A5 over the first true E-A cadence, with every part in and the riff at pitch under the held note'},
    'sections': [
        plan('intro', BAND + ['tamb'], 'riff', 'the riff alone for four bars, then the band', .45),
        plan('verse1', BAND + ['lead'], 'lead', 'the tune low; side stick; the riff only answers', .35, answers=['riff'], dynamics='softer'),
        plan('lift1', BAND + ['lead', 'grit', 'swell', 'hook'], 'lead', 'two-beat units climbing, chords faster, floor tom, a stop; the hook enters in the silence', .55, dynamics='louder', harmony='faster'),
        plan('chorus1', BAND + ['hook', 'ac2', 'grit', 'tamb', 'swell'], 'hook', 'the hook in octaves, higher; a second acoustic; open hats', .75, answers=['riff'], dynamics='louder'),
        plan('turn', BAND + ['ac2', 'grit', 'tamb'], 'riff', 'the riff with the whole band', .65),
        plan('verse2', BAND + ['tpt', 'lead', 'shaker'], 'tpt', 'the tune on the trumpet, the guitar answering; shaker, the snare itself', .45, answers=['lead', 'riff'], dynamics='softer'),
        plan('lift2', BAND + ['tpt', 'lead', 'grit', 'shaker', 'swell', 'hook'], 'tpt', 'the climb in two voices', .65, dynamics='louder', harmony='faster'),
        plan('chorus2', BAND + ['hook', 'tpt', 'ac2', 'grit', 'tamb', 'swell'], 'hook', 'the trumpet on the hook; eighths in the grit; ride', .85, dynamics='louder'),
        plan('bridge', ['cello', 'trem', 'glass', 'riff', 'bass', 'drums', 'shaker', 'swell'], 'cello', 'half time, the natural notes, no strummed guitar, the riff under water', .3, dynamics='softer', harmony='slower'),
        plan('climb', BAND + ['cello', 'tpt', 'tpt2', 'swell', 'grit', 'grit2', 'hook'], 'riff', 'the riff surfaces over a dominant pedal; everything grows; a stop', .6, dynamics='builds'),
        plan('chorus3', BAND + ['hook', 'tpt', 'tpt2', 'cello', 'voices', 'ac2', 'grit', 'grit2', 'tamb'], 'hook', 'every part, the riff under the hook, the seventh note', 1.0, dynamics='louder'),
        plan('outro', BAND + ['ac2', 'grit', 'grit2'], 'riff', 'the riff alone again, one shadow, the last chord', .25, dynamics='softer')]}

if (FOLDER / 'decisions.md').is_file():
    song.decisions_from('decisions.md')

# ------------------------------------------------------------------------------------------------- performance
report = expression.apply(song.project, {
    'ac1': {'strum': 9, 'strum_grid': .5, 'feel': 2}, 'ac2': {'strum': 11, 'strum_grid': .5, 'feel': 5},
    'arp': {'strum': 7, 'feel': 3}, 'trem': {'strum': 22}, 'riff': {'feel': -2, 'timing_sd': 4},
    'grit': {'strum': 4, 'feel': 1}, 'grit2': {'strum': 5, 'feel': 5}, 'bass': {'feel': 3, 'timing_sd': 3},
    'hook': {'timing_sd': 4, 'feel': 1, 'strum': 3}, 'lead': {'timing_sd': 6, 'feel': 3}, 'tpt': {'timing_sd': 6, 'feel': 2}, 'tpt2': {'timing_sd': 7, 'feel': 6},
    'voices': {'spread': 14}, 'swell': None, 'tamb': {'timing_sd': 3, 'feel': 1}, 'shaker': {'timing_sd': 3}},
    seed=SEED, drift='time', keep=str(FOLDER / 'song.json') if '--keep' in sys.argv else None)

print(song.save(FOLDER / 'song.json'))
