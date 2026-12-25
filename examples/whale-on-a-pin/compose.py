"""Whale on a Pin: the imagined song, as data.  Nothing in this file is rendered.

The band: voice (with a falsetto peak kept for the last chorus), two distorted guitars, bass, drums, strings, glitch effects,
piano.  compose.py transcribes it for one piano on the same bar grid.  Positions are (bar, beat), both from 1; a beat is a
quarter note; pitches are the sung or played ones."""

TITLE = 'Whale on a Pin'
TITLE_ZH = '圖釘上的鯨'

# ---------------------------------------------------------------------------------------------------- form
SECTIONS = [  # id, first bar, bars
    ('intro', 1, 8),
    ('wall', 9, 5),
    ('riff', 14, 8),
    ('verse1', 22, 12),
    ('pre1', 34, 8),
    ('chorus1', 42, 16),
    ('interlude', 58, 4),
    ('verse2', 62, 8),
    ('pre2', 70, 6),
    ('chorus2', 76, 13),
    ('breakdown', 89, 6),
    ('riffsolo', 95, 14),
    ('quiet', 109, 8),
    ('last', 117, 16),
    ('ending', 133, 4),
]
BARS = 136

# ---------------------------------------------------------------------------------------------------- harmony
# The pin (F#) stands in every chord of the chorus chain: 7, 9, #11, 13, 1, 3, 5.
CHAIN = ['Gmaj7', 'Em9', 'Cmaj7#11', 'A13', 'F#7', 'Dmaj9', 'Bm9']
# the same chain a major third up, round the same pin (now Gb): 5, 7, 9, 11, #5, 1, 3
CHAIN_FAR = ['Bmaj13', 'G#m7', 'Emaj9', 'C#7sus4', 'Bb7#5', 'Gbadd9', 'Ebm9']

CHORDS = []  # (bar, beat, symbol)


def chords(bar, *symbols):
    """One entry a bar: a symbol, or several as 'A@1 B@3'."""
    for k, s in enumerate(symbols):
        for piece in s.split():
            sym, _, beat = piece.partition('@')
            CHORDS.append((bar + k, float(beat or 1), sym))


chords(1, 'Bm@1 Gmaj7@3', 'Em9', 'Cmaj7#11', 'A7sus4@1 A13@3', 'F#7sus4@1 F#7@3', 'Dadd9', 'Bmadd9', 'Bm')
# the wall and the riff: a chord on every knock (3+3+2+3+2+3 sixteenths)
KNOCK = [1.0, 1.75, 2.5, 3.0, 3.75, 4.25]
KNOCK_B = [1.0, 1.75, 2.25, 3.0, 3.5, 4.25]  # the riff's second bar: 3+2+3+2+3+3
for bar in (9, 11, 14, 16, 18, 20):
    for b, s in zip(KNOCK, ['Bm', 'C', 'G', 'F#', 'D', 'C']):
        CHORDS.append((bar, b, s))
for bar in (10, 15, 19):
    for b, s in zip(KNOCK_B, ['Bm', 'C', 'Em', 'D', 'C', 'F#/A#']):
        CHORDS.append((bar, b, s))
for b, s in zip(KNOCK, ['Bm', 'C', 'G', 'F#', 'D', 'C']):
    CHORDS.append((12, b, s))
chords(13, 'F#7@1 Bm@3')
chords(17, 'Bm@1 C@1.75 G@2.5 F#@3')
chords(21, 'Bm@1 F#7@3')
# verse: the tonic never in root position; the second bar is the first one pinched by a semitone
chords(22, 'Bm9/D', 'Bbmaj9/D', 'Gmaj7', 'F#m11', 'Bm9/D', 'Bbmaj9/D', 'G6/B', 'F#7/A#',
       'Bm9/F#', 'Bbmaj7/F', 'GmMaj7', 'B7/D#')
chords(34, 'Em9', 'Dmaj9/F#', 'Gmaj9', 'E7/G#', 'Aadd9', 'A#dim7', 'Bm@1 C@3', 'F#7sus4@1 F#7@3 F#7b9@4')
chords(42, *CHAIN, 'Em9/G@1 F#7/A#@3')
# the release: the whole band comes in an eighth early (4.5) with the voice's long notes; the second time it walks on the beat
CHORDS.append((49, 4.5, 'Bm'))
chords(50, 'D@3 F#m7@4.5', 'A7@3 Cmaj7@4.5', 'Em7@3 G@4.5', 'F#7@3 Bm@4.5', 'Bm@1 D@3', 'F#m7@1 A7@3', 'Cmaj7#11', 'F#7sus4@1 F#7@3')
chords(58, 'Bm@1 Cmaj7#11@1.75 G@2.5 F#@3 D@3.75 C@4.25', 'Bm@1 C@1.75 Em@2.25 D@3 C@3.5 F#/A#@4.25',
       'Bm@1 C@1.75 G@2.5 F#@3 D@3.75 C@4.25', 'F#7')
chords(62, 'Bm9/D', 'Bbmaj9', 'Gmaj7', 'F#m7', 'Bm9/F#', 'Bbmaj7/F', 'GmMaj7', 'B7/D#')
chords(70, 'Em9', 'Dmaj9/F#', 'Gmaj7', 'A#dim7', 'Bm@1 C@3', 'F#7')
chords(76, *CHAIN, 'Em9/G@1 F#7/A#@3')
chords(84, 'Bm@1 D@2.5 F#m7@4.75', 'F#m7@1 A@3 Cmaj7@4.5', 'Cmaj7@1 Em7@2.75', 'G@1 B7b5/F@2 A#dim7/E@2.5 A#dim7/C#@3 B7b5@3.5', 'F#7')
chords(89, 'Bm', 'Bm', 'Cmaj7#11', 'Bm@1 BmMaj7@2.5 Bmaj7@3.75 Ebm/Bb@4.25', 'Bmaj7@1 Ebm/Bb@2.5 Bb+@3 Bb7#5@3.75', 'Ebm')
for bar in (95, 97):
    for b, s in zip(KNOCK, ['Ebm', 'E', 'B', 'Bb', 'Gb', 'E']):
        CHORDS.append((bar, b, s))
for bar in (96, 98):
    for b, s in zip(KNOCK_B, ['Ebm', 'E', 'Abm', 'Gb', 'E', 'Bb/D']):
        CHORDS.append((bar, b, s))
chords(99, 'G#m7', 'E@1 Bb7@3', 'Ebm@1 Gb@3', 'Bbm@1 Db@3', 'E@1 Abm@3', 'B@1 Bb7@3', 'Ebm@1 E@4.25', 'E@1 Ebm@4.25', 'Ebm@1 E@3', 'Bb7#5')
chords(109, *CHAIN_FAR, 'D+')
chords(117, *CHAIN, 'Em9/G@1 F#7/A#@3')
# the last release: first the bass climbs in thirds as before, then it sinks once more while the voice goes on up
chords(125, 'Bm@1 D@3', 'F#m7@1 A@3', 'Cmaj7@1 Em@3', 'G@1 F#7@3', 'Bm@1 Gmaj7@3', 'Em9@1 D@3', 'Cmaj7#11', 'F#7')
chords(133, 'Bm', 'Bm', 'Bm', 'Bm')
CHORDS.sort()

# ---------------------------------------------------------------------------------------------------- the voice
VOICE = []  # (bar, beat, pitch name, beats, tag)


def sing(tag, bar, text):
    """`text`: 'beat pitch beats' separated by ';'.  A beat may carry a bar offset as '+1:2.5'."""
    for item in text.split(';'):
        item = item.split()
        if not item:
            continue
        at, p, d = item
        off = 0
        if ':' in at:
            o, at = at.split(':')
            off = int(o)
        VOICE.append((bar + off, float(at), p, float(d), tag))


# the opening: the "stitch" melody, whispered low
sing('stitch', 1, '3 D4 1.5; 4.5 B3 .5; 5 F#4 1; 6 E4 .5; 6.5 D4 2')  # bar 1 has six beats: the pin alone for two, then the voice
sing('stitch', 2, '2.5 B3 .5; 3 G4 1; 4 F#4 .5; 4.5 E4 2')
sing('stitch', 3, '2.5 C4 .5; 3 B4 1; 4 A4 .5; 4.5 G4 1.5')
sing('stitch', 4, '2 F#4 .5; 2.5 E4 1; 3.5 C#4 1.5')
sing('stitch', 5, '1.5 C#4 .5; 2 C#4 .5; 2.5 D4 .5; 3 E4 1.5; 4.5 F#4 1.5')
sing('stitch', 6, '2 E4 .5; 2.5 D4 1; 3.5 A3 1; 4.5 B3 2.5')

# verse: on the knock rhythm, pinched: it reaches F natural and never the pin
V_a = '1.75 D4 .75; 2.5 D4 .5; 3 C#4 .75; 3.75 D4 .5; 4.25 E4 .5; 4.75 F4 1.25'
V_b = '2 E4 .5; 2.5 D4 .5; 3 C4 .75; 3.75 D4 1.25'
V_c = '1.75 B3 .75; 2.5 D4 .5; 3 D4 .75; 3.75 E4 .5; 4.25 D4 .5; 4.75 C#4 1.25'
V_d = '2 A3 .5; 2.5 C#4 .5; 3 B3 1.5'
V_e = '2 E4 .5; 2.5 D4 .5; 3 C4 .75; 3.75 Bb3 1.25'
V_f = '1.75 D4 .75; 2.5 E4 .5; 3 G4 .75; 3.75 E4 .5; 4.25 D4 .5; 4.75 E4 1.25'
V_g = '2 D4 .5; 2.5 C#4 1; 3.5 A#3 1.5'
V_h = '2 F4 .5; 2.5 F4 .5; 3 E4 .75; 3.75 F4 .5; 4.25 G4 .5; 4.75 A4 .75'
V_i = '2 G4 .5; 2.5 Bb4 1; 3.5 A4 .5; 4 G4 .5; 4.5 A4 1.5'
V_j = '2 G4 .5; 2.5 A4 1; 3.5 D#4 1'
for k, x in enumerate([V_a, V_b, V_c, V_d, V_a, V_e, V_f, V_g, V_a, V_h, V_i, V_j]):
    sing('verse', 22 + k, x)

# pre-chorus: the voice sinks while the bass climbs; then it climbs, step by step, to the pin
sing('pre', 33, '4.5 B4 1.5')
sing('pre', 34, '2.5 A4 .5; 3 B4 .5; 3.5 G4 1; 4.5 A4 1.5')
sing('pre', 35, '2.5 G4 .5; 3 A4 .5; 3.5 E4 1; 4.5 G4 2')
sing('pre', 36, '2.5 E4 .5; 3 G4 .5; 3.5 D4 1; 4.5 E4 1')
sing('pre', 37, '2 D4 .5; 2.5 E4 1; 3.5 B3 1; 4.5 C#4 2')
sing('pre', 38, '2.5 B3 .5; 3 C#4 .5; 3.5 A3 1; 4.5 C#4 1')
sing('pre', 39, '2 C#4 .5; 2.5 C#4 .5; 3 E4 .5; 3.5 C#4 1; 4.5 D4 1.5')
sing('pre', 40, '2 D4 .5; 2.5 D4 .5; 3 E4 1.5; 4.5 F#4 3')

# the hook: pinned on F#, each leap wider than the last (fourth, sixth, seventh; the octave only in the last chorus)
H1 = '2 F#4 .5; 2.5 F#4 .5; 3 E4 .5; 3.5 F#4 1; 4.5 B4 1.5'
H2 = '2 A4 .5; 2.5 G4 1; 3.5 E4 1; 4.5 F#4 1'
H3 = '2 F#4 .5; 2.5 F#4 .5; 3 G4 .5; 3.5 F#4 1; 4.5 D5 1.5'
H4 = '2 C#5 .5; 2.5 B4 1; 3.5 E4 1; 4.5 F#4 1'
H5 = '2 F#4 .5; 2.5 F#4 .5; 3 A#4 .5; 3.5 F#4 1; 4.5 E5 1.5'
H6 = '2 D5 .5; 2.5 C#5 1; 3.5 A4 1; 4.5 B4 2.5'
H8 = '3 F#4 .5; 3.5 G4 .5; 4 A#4 .5; 4.5 B4 2'
# second half: let go of the pin; the stitch rhythm of the opening, now over roots rising in thirds
B1 = '2.5 F#4 .5; 3 D5 1; 4 E5 .5; 4.5 C#5 1.5'
B2 = '2.5 A4 .5; 3 E5 1; 4 D5 .5; 4.5 E5 1.5'
B3 = '2.5 D5 .5; 3 C5 1; 4 B4 .5; 4.5 D5 1.5'
B4 = '2 B4 .5; 2.5 C#5 1; 3.5 A#4 1; 4.5 B4 2'
B6 = '2.5 A4 .5; 3 E5 1; 4 D5 .5; 4.5 E5 2.5'
B7 = '3 D5 .5; 3.5 C5 1; 4.5 B4 1.5'
B8 = '2 C#5 .5; 2.5 B4 .5; 3 A#4 1; 4 F#4 1'
sing('hook', 41, '4.5 F#4 1.5')
for k, x in enumerate([H1, H2, H3, H4, H5, H6, '', H8, B1, B2, B3, B4, B1, B6, B7, B8]):
    sing('hook' if k < 8 else 'release', 42 + k, x)

# verse 2
for k, x in enumerate([V_a, V_b, V_f, '2 D4 .5; 2.5 C#4 1; 3.5 A3 1.5', V_a, V_h, V_i, V_j]):
    sing('verse', 62 + k, x)
# pre-chorus 2, shorter: the climb starts at once
sing('pre', 69, '4.5 B4 2')
sing('pre', 70, '2.5 A4 .5; 3 B4 .5; 3.5 G4 1; 4.5 A4 2')
sing('pre', 71, '2.5 G4 .5; 3 A4 .5; 3.5 E4 1; 4.5 G4 1.5')
sing('pre', 72, '2 G4 .5; 2.5 G4 .5; 3 B4 .5; 3.5 D4 1; 4.5 C#4 1.5')
sing('pre', 73, '2 C#4 .5; 2.5 C#4 .5; 3 E4 .5; 3.5 G4 1; 4.5 D4 1.5')
sing('pre', 74, '2 D4 .5; 2.5 D4 .5; 3 E4 1; 4 F4 .5; 4.5 F#4 3')
# chorus 2: more breathless, every answer comes an eighth early with one more syllable; the leap to the octave is cut off a semitone short (E#)
sing('hook', 75, '4.5 F#4 1.5')
K1 = H1.replace('4.5 B4 1.5', '4.5 B4 1')
K2 = '1.5 A4 .5; 2 A4 .5; 2.5 G4 1; 3.5 E4 1; 4.5 F#4 1'
K3 = H3.replace('4.5 D5 1.5', '4.5 D5 1')
K4 = '1.5 C#5 .5; 2 C#5 .5; 2.5 B4 1; 3.5 E4 1; 4.5 F#4 1'
K5 = H5.replace('4.5 E5 1.5', '4.5 E5 1')
K6 = '1.5 D5 .5; 2 D5 .5; 2.5 C#5 1; 3.5 A4 1; 4.5 B4 2.5'
B3cut = '2.5 D5 .5; 3 C5 .5; 3.5 B4 1; 4.5 D5 1.5'
B4cut = '2 D#5 .5; 2.5 E5 1; 3.5 E#5 .5'
for k, x in enumerate([K1, K2, K3, K4, K5, K6, '', H8, B1, B2, B3cut]):
    sing('hook' if k < 8 else 'release', 76 + k, x)
sing('release', 87, B4cut.replace('E#5', 'F5'))

# the quiet chorus: the same pin, everything round it turned (E flat minor); the leap is a major seventh, a semitone short
Q1 = '2 F#4 .5; 2.5 F#4 .5; 3 F4 .5; 3.5 F#4 1; 4.5 B4 1.5'
Q2 = '2 Bb4 .5; 2.5 Ab4 1; 3.5 F4 1; 4.5 F#4 1'
Q3 = '2 F#4 .5; 2.5 F#4 .5; 3 Ab4 .5; 3.5 F#4 1; 4.5 Eb5 1.5'
Q4 = '2 Db5 .5; 2.5 B4 1; 3.5 F4 1; 4.5 F#4 1'
Q5 = '2 F#4 .5; 2.5 F#4 .5; 3 Bb4 .5; 3.5 F#4 1; 4.5 F5 1.5'
Q6 = '2 Eb5 .5; 2.5 Db5 1; 3.5 Ab4 1; 4.5 Bb4 2.5'
sing('hook', 108, '4.5 F#4 1.5')
for k, x in enumerate([Q1, Q2, Q3, Q4, Q5, Q6]):
    sing('hook', 109 + k, x)

# the last chorus: the octave at last
sing('hook', 116, '4.5 F#4 1.5')
L5 = '2 F#4 .5; 2.5 F#4 .5; 3 A#4 .5; 3.5 C#5 1; 4.5 F#5 2'
L6 = '2.5 E5 .5; 3 D5 .5; 3.5 A4 1; 4.5 B4 2.5'
for k, x in enumerate([H1, H2, H3, H4, L5, L6, '', H8]):
    sing('hook', 117 + k, x)
C5 = '2.5 D5 .5; 3 F#5 1; 4 E5 .5; 4.5 D5 2'
C6 = '2.5 B4 .5; 3 D5 .5; 3.5 E5 1; 4.5 F#5 3'
C7 = '3.5 E5 .5; 4 D5 .5; 4.5 F#5 1.5'
C8 = '2 E5 .5; 2.5 C#5 .5; 3 A#4 .5; 3.5 C#5 .5; 4 A#4 1'
sing('release', 133, '1 B4 1')
for k, x in enumerate([B1, B2, B3, B4, C5, C6, C7, C8]):
    sing('release', 125 + k, x)
VOICE.sort(key=lambda v: (v[0], v[1]))

# ---------------------------------------------------------------------------------------------------- the rest of the band
# riff: two pairs of semitones (B-C, G-F#) in the knock rhythm of a radiator pipe
RIFF_A = ['B', 'C', 'G', 'F#', 'D', 'C']   # on KNOCK
RIFF_B = ['B', 'C', 'E', 'D', 'C', 'A#']   # on KNOCK_B
RIFF_FAR = ['Eb', 'E', 'B', 'Bb', 'F#', 'E']  # the same a major third up, for the guitar solo
# the strings' own line in the chorus: it climbs by semitones while the bass sinks by thirds
STRINGS_LOW = ['B4', 'B4', 'C5', 'C#5', 'C#5', 'D5', 'D5']
STRINGS_HIGH = ['D5', 'D5', 'E5', 'E5', 'E5', 'F#5', 'F#5']
BASS_CHAIN = ['G2', 'E2', 'C2', 'A1', 'F#1', 'D1', 'B0']  # the whale: only the last chorus takes it all the way down
BASS_RISE = ['B1', 'D2', 'F#2', 'A2', 'C3', 'E3', 'G3', 'F#2']  # the release: roots rising in thirds, two a bar
BAND = {
    'voice': 'VOICE above: whisper (intro, verse), chest voice (pre-chorus, chorus), falsetto only from bar 121',
    'guitar 1': 'distorted: the riff in chords (wall, riff, interlude), power chords on 3+3+2 in the choruses',
    'guitar 2': 'palm-muted off-beat eighths on the pin (verse 1), the riff as an arpeggio (riff), the sweep solo (bars 95-108)',
    'bass': 'BASS_CHAIN under the hook, BASS_RISE under the release, E F# G G# A A# B C (F#) in the pre-chorus',
    'drums': {'verse': 'closed hat eighths, side stick on the knocks', 'pre': 'half time, a roll growing from bar 39',
              'chorus': 'kick 1 / 2.5 / 4 (3+3+2), snare 2 and 4, crash on every chord of the chain', 'riff': 'kick and snare on the knocks',
              'last': 'double time from bar 125'},
    'strings': 'STRINGS_LOW and STRINGS_HIGH in the choruses; in the last chorus the opening voice melody returns as their line',
    'glitch': 'bars 89-94: the hook cut into 3+3+2 sixteenths and broken off; bar 87.5: everything cut at once',
    'piano': 'the pin (F#) tapped under the opening voice; the turn to E flat minor (bars 93-94)',
}
"""Bookkeeping for compose.py: a compact notation, the two hands, the pedal, and the checks.  No music in here.

Notation: tokens separated by spaces.  'B4+D5/q.!' is a chord, a dotted quarter, accented; '-/e' a rest; '|' is ignored.
Lengths: w h q e s z (whole .. 32nd), t (triplet eighth), x (sextuplet sixteenth), a dot after each, sums with '+'.
Marks: ! accent, ^ strong accent, ~ ghost, ' staccato, , detached, _ full length."""
import re
import sys

import os  # noqa: E402
from pathlib import Path  # noqa: E402

# Edited for this repository: the skill's scripts are found from this file's place, or on PYTHONPATH, and MUSIC_SKILL_CONFIG names the configuration
# with the sound banks (the agent's own lines named folders of the machine it ran on). The piano is the Salamander (the agent had the
# Steinway), each of its parts at the level that keeps its loudness.
SKILL = next((p for d in Path(__file__).resolve().parents for p in (d / 'skills' / 'music-production' / 'scripts', d / 'music-production' / 'scripts') if p.is_dir()), None)
if SKILL:
    sys.path.insert(0, str(SKILL))
CONFIG = os.environ.get('MUSIC_SKILL_CONFIG')
from musiclib.builder import name, pitch_of  # noqa: E402

LEN = {'w': 4.0, 'h': 2.0, 'q': 1.0, 'e': .5, 's': .25, 'z': .125, 't': 1 / 3, 'x': 1 / 6}
TOKEN = re.compile(r"^(-|[A-G][#b]?\d(?:\+[A-G][#b]?\d)*)([!^~',_]*)(?:/([whqesztx.0-9+]+))?([!^~',_]*)$")


def length(text):
    out = 0.0
    for part in text.split('+'):
        m = re.fullmatch(r'([whqesztx])(\.*)', part)
        if m:
            v = LEN[m.group(1)]
            add = v
            for _ in m.group(2):
                add /= 2
                v += add
            out += v
        else:
            out += float(part)
    return out


class Score:
    def __init__(self, bars, meters):
        self.bars = bars
        self.len = {b: 4.0 for b in range(1, bars + 1)}
        for b, n in meters.items():
            self.len[b] = n[0] * 4 / n[1]
        self.start = {}
        at = 0.0
        for b in range(1, bars + 1):
            self.start[b] = at
            at += self.len[b]
        self.total = at
        self.ev = []
        self.ped = []  # (down beat, up beat), absolute
        self.section = ''

    # -------------------------------------------------------------------------------- time
    def abs(self, bar, beat):
        return self.start[bar] + beat - 1

    def place(self, at):
        """(bar, beat) of an absolute beat."""
        at = round(at, 6)
        for b in range(self.bars, 0, -1):
            if at >= self.start[b] - 1e-6:
                return b, round(at - self.start[b] + 1, 6)
        raise ValueError(at)

    # -------------------------------------------------------------------------------- notes
    def put(self, part, hand, bar, beat, pitch, d, v, gate=None):
        at = self.abs(bar, beat)
        k = pitch_of(pitch) if isinstance(pitch, str) else pitch
        self.ev.append(dict(part=part, hand=hand, at=round(at, 6), p=k, d=d, v=int(round(max(1, min(127, v)))),
                            gate=gate, sec=self.section))

    def T(self, part, hand, bar, beat, text, v, to=None, dur='s', gate=None):
        """A line of tokens from (bar, beat); `v` to `to` is a straight change of velocity along it."""
        at = self.abs(bar, beat)
        toks = [t for t in text.split() if t != '|']
        parsed, span = [], 0.0
        for t in toks:
            m = TOKEN.match(t)
            if not m:
                raise ValueError(f'bar {bar}: token {t!r}')
            d = length(m.group(3)) if m.group(3) else length(dur)
            parsed.append((m.group(1), d, m.group(2) + m.group(4), span))
            span += d
        for pit, d, marks, off in parsed:
            if pit == '-':
                continue
            vel = v if to is None else v + (to - v) * (off / max(span, 1e-9))
            g = gate
            for c in marks:
                vel += {'!': 12, '^': 22, '~': -12}.get(c, 0)
                g = {"'": .45, ',': .75, '_': 1.0}.get(c, g)
            b, bt = self.place(at + off)
            for p in pit.split('+'):
                self.put(part, hand, b, bt, p, d, vel, g)
        return self.place(at + span) if at + span < self.total - 1e-6 else (self.bars + 1, 1.0)

    def voice(self, notes, lo, hi, shifts, v, to=None, hand='R', part='mel', drop=5, gate=None, accents=None, skip=()):
        """The sung line from (bar, beat) `lo` up to `hi`, each note at every shift of `shifts` (semitones); the last is the
        top and takes `v`; the others `drop` less.  `accents` {(bar, beat): change of velocity}."""
        a, z = self.abs(*lo), self.abs(*hi)
        for bar, beat, p, d, _ in notes:
            at = self.abs(bar, beat)
            if not a - 1e-6 <= at < z - 1e-6 or (bar, beat) in skip:
                continue
            vel = v if to is None else v + (to - v) * (at - a) / (z - a)
            vel += (accents or {}).get((bar, beat), 0)
            sh = shifts((bar, beat)) if callable(shifts) else shifts
            for i, s in enumerate(sh):
                self.put(part, hand, bar, beat, pitch_of(p) + s, d, vel - (0 if i == len(sh) - 1 else drop), gate)

    # -------------------------------------------------------------------------------- pedal
    def pedal(self, bar, text):
        """'1 3' changes the pedal at beats 1 and 3 (up on the beat, caught .12 beat later) and holds to the bar's end;
        '1-1.6 2.5-3' are explicit downs; '' is a dry bar."""
        items = text.split()
        end = self.abs(bar, 1) + self.len[bar]
        if any('-' in x for x in items):
            for x in items:
                a, z = x.split('-')
                self.ped.append((self.abs(bar, float(a)), self.abs(bar, float(z))))
            return
        beats = [self.abs(bar, float(x)) for x in items]
        for i, a in enumerate(beats):
            z = beats[i + 1] if i + 1 < len(beats) else end
            self.ped.append((round(a + .12, 6), round(z, 6)))

    def pedals(self, points, end):
        """Pedal changes at `points` [(bar, beat), ...], each held to the next, the last to `end`: for harmony that arrives before the bar line."""
        at = [self.abs(*p) for p in points] + [self.abs(*end)]
        for a, z in zip(at, at[1:]):
            self.ped.append((round(a + .12, 6), round(z, 6)))

    def cc64(self):
        out, last = [], None
        for a, z in sorted(self.ped):
            if last is not None and a < last - 1e-9:
                raise ValueError(f'pedal overlaps at {self.place(a)}')
            out.append([round(a, 6), 64, 127])
            out.append([round(z, 6), 64, 0])
            last = z
        merged = []
        for e in out:  # an up and a down on one tick: keep the later state only
            if merged and abs(merged[-1][0] - e[0]) < 1e-9:
                merged[-1] = e
            else:
                merged.append(e)
        return merged

    # -------------------------------------------------------------------------------- tidy
    def tidy(self):
        """One key once at a time: doubles at one onset keep the melody's (else the louder); a key struck again ends the
        note before it."""
        rank = {'mel': 0, 'low': 1, 'inn': 2, 'mid': 3}
        best = {}
        dropped = []
        for e in self.ev:
            k = (e['at'], e['p'])
            if k in best:
                o = best[k]
                keep, lose = (e, o) if (rank[e['part']], -e['v']) < (rank[o['part']], -o['v']) else (o, e)
                keep['d'] = max(keep['d'], lose['d'])
                keep['v'] = max(keep['v'], lose['v'])
                best[k] = keep
                dropped.append((self.place(e['at']), name(e['p']), lose['part'], lose['hand']))
            else:
                best[k] = e
        self.ev = sorted(best.values(), key=lambda e: (e['at'], e['p']))
        last = {}
        for e in self.ev:
            o = last.get(e['p'])
            if o is not None and o['at'] + o['d'] > e['at'] + 1e-6:
                o['d'] = round(e['at'] - o['at'], 6)
            last[e['p']] = e
        for e in self.ev:
            if e['at'] + e['d'] > self.total:
                e['d'] = self.total - e['at']
        return dropped

    def let_go(self, tempo, slow=100):
        """A hand cannot keep a key down and play out of its reach: what it has to leave ends there, and the pedal carries the sound.  It
        keeps an octave (a ninth where the music is slow) and five keys."""
        bpm_at = lambda beat: [t for b, t in tempo if b <= beat + 1e-6][-1]
        left = []
        for h in 'RL':
            ons = {}
            for e in self.ev:
                if e['hand'] == h:
                    ons.setdefault(e['at'], []).append(e)
            held = []
            for at, new in sorted(ons.items()):
                reach = 14 if bpm_at(at) <= slow else 12
                keep = [e['p'] for e in new]
                stay = []
                for e in sorted((e for e in held if e['at'] + e['d'] > at + .02), key=lambda e: max(abs(e['p'] - p) for p in keep)):
                    if max(keep + [e['p']]) - min(keep + [e['p']]) <= reach and len(set(keep + [e['p']])) <= 5:
                        keep.append(e['p'])
                        stay.append(e)
                    else:
                        e['d'] = round(at - e['at'], 6)
                        left.append((h, self.place(at), name(e['p'])))
                held = stay + new
        return left

    # -------------------------------------------------------------------------------- views
    def grid(self, a, z, step=.25):
        """Bars a..z as text: each hand's notes by onset."""
        rows = []
        for b in range(a, z + 1):
            rows.append(f'--- bar {b} ({self.len[b]:g} beats)')
            here = [e for e in self.ev if self.start[b] - 1e-6 <= e['at'] < self.start[b] + self.len[b] - 1e-6]
            for hand in 'RL':
                line = []
                for at in sorted({e['at'] for e in here if e['hand'] == hand}):
                    ns = [e for e in here if e['hand'] == hand and e['at'] == at]
                    s = '+'.join(name(e['p']) + ('*' if e['part'] == 'mel' else '') for e in sorted(ns, key=lambda e: e['p']))
                    line.append(f'{at - self.start[b] + 1:g}:{s}({max(e["v"] for e in ns)})')
                rows.append(f'  {hand} ' + ' '.join(line))
        return '\n'.join(rows)


# ------------------------------------------------------------------------------------ the pianist
def seconds(tempo):
    """beat -> seconds for a step tempo map."""
    pts = [list(x) for x in tempo]

    def at(beat):
        t = 0.0
        for i, (b, bpm) in enumerate(pts):
            end = pts[i + 1][0] if i + 1 < len(pts) else float('inf')
            if beat <= end:
                return t + (beat - b) * 60 / bpm
            t += (end - b) * 60 / bpm
        return t

    return at


def audit(sc, tempo, slow=100):
    """Every strike of each hand: number of notes, span, line speed, leaps, repeated notes, hands crossing, and the time
    between a leap in one hand and a leap in the other."""
    sec = seconds(tempo)
    bpm_at = lambda beat: [t for b, t in tempo if b <= beat + 1e-6][-1]
    hands = {}
    for h in 'RL':
        ons = {}
        for e in sc.ev:
            if e['hand'] == h:
                ons.setdefault(e['at'], []).append(e)
        hands[h] = [(at, sorted(x['p'] for x in ns), ns) for at, ns in sorted(ons.items())]
    out = dict(over_five=[], over_octave=[], ninths=[], fast_line=[], fast_leaps=[], fast_repeats=[], both_leap=[], crossing=[],
               top_leaps=[], unisons=[])
    leaps = {'R': [], 'L': []}
    for h, st in hands.items():
        prev = None
        for i, (at, ps, ns) in enumerate(st):
            where = '%d:%g' % sc.place(at)
            if len(ps) > 5:
                out['over_five'].append((h, where, [name(p) for p in ps]))
            span = ps[-1] - ps[0]
            if span > 12:
                (out['ninths'] if span <= 14 and bpm_at(at) <= slow else out['over_octave']).append(
                    (h, where, span, [name(p) for p in ps]))
            # How far the hand has to travel: against every strike of the last quarter second (and always the last one), the keys of
            # both strikes together may span an octave and a step before the hand has to move; the rest is distance, over the time between.
            worst = None
            j = i - 1
            while j >= 0:
                dt = sec(at) - sec(st[j][0])
                if j < i - 1 and dt > .25:
                    break
                both = st[j][1] + ps
                move = max(0, max(both) - min(both) - 14)
                if move and (worst is None or move / dt > worst[1] / worst[0]):
                    worst = (dt, move, st[j][0], st[j][1])
                j -= 1
            if worst:
                dt, move, a0, before = worst
                leaps[h].append((at, a0, dt, move, where, [name(p) for p in before], [name(p) for p in ps]))
                if move / dt > 80:
                    out['fast_leaps'].append((h, where, round(dt, 3), move, round(move / dt), [name(p) for p in before],
                                              [name(p) for p in ps]))
            if prev:
                dt = sec(at) - sec(prev[0])
                common = set(ps) & set(prev[1])
                if common and dt < 1 / 10.5:
                    out['fast_repeats'].append((h, where, round(1 / dt, 1), [name(p) for p in common]))
            prev = (at, ps)
        # line speed over runs of six strikes
        for i in range(len(st) - 5):
            t = sec(st[i + 5][0]) - sec(st[i][0])
            rate = 5 / t
            if rate > 13.5:
                out['fast_line'].append((h, '%d:%g' % sc.place(st[i][0]), round(rate, 1)))
    # simultaneous leaps
    big = 8
    for a in leaps['R']:
        if a[3] < big:
            continue
        for b in leaps['L']:
            if b[3] < big:
                continue
            if abs(a[0] - b[0]) < 1e-6:
                out['both_leap'].append((a[4], 'R %d st in %.2f s' % (a[3], a[2]), 'L %d st in %.2f s' % (b[3], b[2])))
    for h in 'RL':
        out['top_leaps'] += sorted([(round(x[3] / x[2]), h, x[4], x[3], round(x[2], 3), x[5], x[6]) for x in leaps[h]], reverse=True)[:12]
    # crossing: the left hand's highest key above the right hand's lowest at one onset
    r = {at: ps for at, ps, _ in hands['R']}
    for at, ps, _ in hands['L']:
        if at in r and ps[-1] >= r[at][0]:
            out['crossing'].append(('%d:%g' % sc.place(at), 'L ' + name(ps[-1]), 'R ' + name(r[at][0])))
    return out

# ==================================================================================================== the piano
METERS = {1: (6, 4), 13: (3, 4), 88: (2, 4), 90: (7, 8), 135: (2, 4)}
SC = Score(BARS, METERS)


def curve(*pts):
    """Velocity as a function of the absolute beat, straight lines between (bar, beat, value)."""
    q = [(SC.abs(b, bt), v) for b, bt, v in pts]

    def at(x):
        if x <= q[0][0]:
            return q[0][1]
        for (a, va), (z, vz) in zip(q, q[1:]):
            if x <= z:
                return va + (vz - va) * (x - a) / (z - a)
        return q[-1][1]

    return at


def sing_piano(lo, hi, shifts, v, drop=6, hand='R', gate=None, accents=None, skip=(), part='mel'):
    """The song's voice on the piano: `v` a number or a curve."""
    a, z = SC.abs(*lo), SC.abs(*hi)
    for bar, beat, p, d, _ in VOICE:
        at = SC.abs(bar, beat)
        if not a - 1e-6 <= at < z - 1e-6 or (bar, beat) in skip:
            continue
        vel = (v(at) if callable(v) else v) + (accents or {}).get((bar, beat), 0)
        for i, s in enumerate(shifts):
            SC.put(part, hand, bar, beat, pitch_of(p) + s, d, vel - (0 if i == len(shifts) - 1 else drop), gate)


def M(bar, beat, text, v, **k):
    return SC.T('mel', 'R', bar, beat, text, v, **k)


def I(bar, beat, text, v, **k):
    return SC.T('inn', 'R', bar, beat, text, v, **k)


def L(bar, beat, text, v, **k):
    return SC.T('mid', 'L', bar, beat, text, v, **k)


def B(bar, beat, text, v, **k):
    return SC.T('low', 'L', bar, beat, text, v, **k)


def RC(bar, beat, chord, d, v, drop=12, gate=None, lead=True):
    """A right-hand chord: its top note is the tune, and so is its lowest where the two make an octave."""
    ps = chord.split('+')
    octave = lead and pitch_of(ps[-1]) - pitch_of(ps[0]) == 12
    for i, p in enumerate(ps[:-1]):
        if octave and i == 0:
            SC.put('mel', 'R', bar, beat, p, d, v - min(drop, 9), gate)
        else:
            SC.put('inn', 'R', bar, beat, p, d, v - drop, gate)
    SC.put('mel' if lead else 'inn', 'R', bar, beat, ps[-1], d, v, gate)


def LC(bar, beat, chord, d, v, gate=None, drop=6):
    """A left-hand chord or octave: its lowest note is the bass."""
    ps = chord.split('+')
    SC.put('low', 'L', bar, beat, ps[0], d, v, gate)
    for p in ps[1:]:
        SC.put('mid', 'L', bar, beat, p, d, v - drop, gate)


def LM(bar, beat, chord, d, v, gate=None, drop=8):
    """A left-hand octave that has the tune: its upper note leads."""
    for i, p in enumerate(chord.split('+')):
        SC.put('mel', 'L', bar, beat, p, d, v - (drop if i == 0 else 0), gate)


def roll(bar, groups, v, heads=(98, 84, 84), to=None):
    """Left-hand sixteenths in groups [(beat, 'notes')]: the first note of a group (or octave, 'B1+B2') is the bass and has a weight of its own."""
    n, i = sum(len(g.split()) for _, g in groups), 0
    for (beat, g), head in zip(groups, heads):
        for k, c in enumerate(g.split()):
            ps = c.split('+')
            for j, p in enumerate(ps):
                if k == 0:
                    SC.put('low' if j == 0 else 'mid', 'L', bar, beat, p, .25 if len(ps) == 1 else .5, head - 6 * j)
                else:
                    SC.put('mid', 'L', bar, beat + k * .25, p, .25, v if to is None else v + (to - v) * i / (n - 1))
            i += 1


def cells(bar, beat, text, v, bass, lean=9):
    """Left-hand sixteenths in small cells divided by '|': the first note is the bass, the head of every other cell leans."""
    k = 0
    for i, cell in enumerate(text.split('|')):
        for j, p in enumerate(cell.split()):
            first = i == 0 and j == 0
            SC.put('low' if first else 'mid', 'L', bar, beat + k * .25, p, .25, bass if first else v + (lean if j == 0 else 0))
            k += 1


def hits(fn, bar, beats, chords_, v, d=None, end=5.0, **k):
    """Chords on a list of beats, each held to the next."""
    vs = v if isinstance(v, (list, tuple)) else [v] * len(beats)
    for i, (b, c) in enumerate(zip(beats, chords_)):
        nxt = beats[i + 1] if i + 1 < len(beats) else end
        fn(bar, b, c, d if d else nxt - b, vs[i], **k)


# ---------------------------------------------------------------------------------------- 1-8  the card on the wall
def intro():
    SC.section = 'intro'
    M(1, 1, 'F#5/h', 56)       # the pin, before anything hangs on it: as firm as when it is left alone at the end
    top = curve((1, 3, 60), (2, 1, 62), (3, 1, 66), (3, 3, 74), (4, 1, 70), (4, 3.5, 60), (5, 1.5, 58), (5, 3, 66), (5, 4.5, 70),
                (6, 2.5, 60), (6, 4.5, 54))
    sing_piano((1, 3), (7, 1), (12, 24), top, drop=9)
    # the pin, tapped inside the octaves (the chorus's rhythm, hidden): F# F#, then the note the hook will leap to
    I(1, 4, 'F#5/e F#5/e -/e B5/e', 44)
    I(2, 2, 'F#5/e F#5/e -/e D6/e', 45)
    I(3, 2, 'F#5/e F#5/e -/e D6/e', 49)
    I(4, 1.5, 'D6/e', 50)
    I(4, 3, 'C#6/e -/e F#5/e F#5/e', 46)
    I(5, 3.5, 'A#5/e C#6/e', 48)
    I(6, 1.5, 'D6/e', 48)
    I(6, 3, 'F#5/e -/e E5/e', 42)
    # the hook's first wave, whispered whole before anything breaks
    M(7, 2, 'F#5/e F#5/e E5/e F#5/q', 50, to=54)
    M(7, 4.5, 'B5/q.', 56)
    # left hand: steady eighths; the bass sinks by thirds, the pin (F#3) stands in every bar, the thumb climbs B C C# D
    v = 42
    B(1, 3, 'G2/q', v + 4); L(1, 3.5, 'D3 F#3 B3 A3 F#3 B3 D3', v, dur='e')
    B(2, 1, 'E2/q', v + 4); L(2, 1.5, 'B2 F#3 G3 B3 F#3 D3 G3', v, dur='e')
    B(3, 1, 'C2/q', v + 7); L(3, 1.5, 'G2 E3 F#3 C4 G3 F#3 E3', v + 4, dur='e')
    B(4, 1, 'A1/q', v + 7); L(4, 1.5, 'E2 D3 F#3 G3 C#4 F#3 E3', v + 3, dur='e')
    B(5, 1, 'F#2/q', v + 3); L(5, 1.5, 'C#3 F#3 B3 A#3 E3 C#4 F#3', v, to=v + 6, dur='e')
    B(6, 1, 'D2/q', v + 4); L(6, 1.5, 'A2 F#3 D4 E3 A3 F#3 D3', v, to=v - 4, dur='e')
    B(7, 1, 'B1/q', v); L(7, 1.5, 'F#2 C#3 D3 B2 F#3 C#4 D4', v - 5, dur='e')
    # the pipe starts to knock: 3+3+2+3+2+3, at half the speed it will have in the wall
    B(8, 1, "F#2/e.' F#2/e.' F#2/e' F#2/e.' F#2/e' F#2/e.'", 40, to=60)
    I(8, 3, "F#3/e.' F#3/e' F#3/e.'", 40, to=54)
    SC.pedal(1, '1 3')
    for b in (2, 3, 6, 7):
        SC.pedal(b, '1')
    SC.pedal(4, '1 3')
    SC.pedal(5, '1 3')


# ---------------------------------------------------------------------------------------- 9-13  the wall
def wall():
    SC.section = 'wall'
    hits(RC, 9, KNOCK, ['D3+F#3+B3', 'E3+F#3+C4', 'B3+D4+G4', 'A#3+C#4+F#4', 'F#3+B3+D4', 'E3+G3+C4'],
         [96, 90, 98, 100, 92, 92], gate=.8, drop=14)
    hits(LC, 9, KNOCK, ['B0+B1', 'C2+G2+C3', 'G1+D2+G2', 'F#1+C#2+F#2', 'D2+A2+D3', 'C2+G2+C3'],
         [100, 84, 90, 92, 84, 84], gate=.8)
    hits(RC, 10, KNOCK_B, ['D3+F#3+B3', 'E3+G3+C4', 'G3+B3+E4', 'F#3+A3+D4', 'E3+F#3+C4', 'C#3+F#3+A#3'],
         [100, 94, 104, 98, 98, 102], gate=.75, drop=14)
    hits(LC, 10, KNOCK_B, ['B1+F#2+B2', 'C2+G2+C3', 'E2+B2+E3', 'D2+A2+D3', 'C2+G2+C3', 'A#1+F#2+A#2'],
         [92, 86, 92, 88, 88, 94], gate=.75)
    hits(RC, 11, KNOCK, ['B3+D4+F#4+B4', 'C4+E4+F#4+C5', 'G4+B4+D5+G5', 'F#4+A#4+C#5+F#5', 'D4+F#4+B4+D5', 'C4+E4+G4+C5'],
         [108, 100, 110, 112, 104, 106], gate=.8, drop=10)
    hits(LC, 11, KNOCK, ['B0+B1', 'C1+C2', 'G1+D2+G2', 'F#1+C#2+F#2', 'D1+D2', 'C1+C2'],
         [100, 92, 98, 100, 94, 94], gate=.8)
    # the octave leaps: never both hands at once.  Left: the riff in the lowest octave, on the knocks.  Right: the pin, thrown through four
    # registers in the gaps
    hits(LC, 12, KNOCK, ['B0+B1', 'C1+C2', 'G1+G2', 'F#1+F#2', 'D1+D2', 'C1+C2'], [106, 98, 104, 106, 100, 100], gate=.6)
    for b, c, v in ((1.5, 'F#5+F#6', 108), (2.25, 'F#4+F#5', 102), (2.75, 'F#5+F#6', 108), (3.5, 'F#6+F#7', 112),
                    (4, 'F#5+F#6', 106), (4.5, 'G5+G6', 110)):
        RC(12, b, c, .25, v, drop=4, gate=.8)
    # down through the riff's notes in alternating octaves
    for i, (r, l) in enumerate((('F#5+F#6', 'D3+D4'), ('C5+C6', 'B2+B3'), ('A#4+A#5', 'G2+G3'), ('F#4+F#5', 'E2+E3'),
                                ('D4+D5', 'C2+C3'), ('B3+B4', 'A#1+A#2'))):
        RC(13, 1 + i * .5, r, .25, 112 - i, drop=4)
        LC(13, 1.25 + i * .5, l, .25, 104 - i)
    for b in (9, 10, 11, 12):
        ks = KNOCK_B if b == 10 else KNOCK
        SC.pedal(b, ' '.join('%g-%g' % (k + .06, k + .38) for k in ks))
    SC.pedal(13, '1-1.9 2-2.9 3-3.8')


# ---------------------------------------------------------------------------------------- 14-21  the band comes in
def riff():
    SC.section = 'riff'
    A = ['B4+D5+F#5+B5', 'C5+E5+F#5+C6', 'G5+B5+D6+G6', 'F#5+A#5+C#6+F#6', 'D5+F#5+B5+D6', 'C5+E5+G5+C6']
    Bb = ['B4+D5+F#5+B5', 'C5+E5+G5+C6', 'E5+G5+B5+E6', 'D5+F#5+A5+D6', 'C5+E5+F#5+C6', 'A#4+C#5+F#5+A#5']
    hits(RC, 14, KNOCK, A, [112, 104, 110, 108, 104, 104], gate=.7)
    B(14, 1, 'B1! F#2 B2 C2! G2 C3 G1! G2 F#1! C#2 F#2 D2! D3 C2! G2 C3', 80)
    hits(RC, 15, KNOCK_B, Bb, [112, 104, 112, 106, 104, 110], gate=.7)
    B(15, 1, 'B1! F#2 B2 C2! G2 E2! B2 E3 D2! D3 C2! G2 C3 A#1! F#2 A#2', 80)
    # again, with the pin struck back between the chords
    hits(RC, 16, KNOCK, A, [114, 104, 112, 114, 104, 104], d=.25, gate=1)
    I(16, 1.25, 'F#5 B5 -/s F#5 C6 -/s G5 -/s C#6 F#5 -/s F#5 -/s G5 E5', 84)
    B(16, 1, 'B1! B2 F#2 C2! C3 F#2 G1! D2 F#1! F#2 C#2 D2! A2 C2! C3 F#2', 82)
    # and broken open: the hands run apart
    hits(RC, 17, [1.0, 1.75, 2.5], [A[0], A[1], A[2]], [114, 106, 114], end=3.0, gate=.7)
    B(17, 1, 'B1! F#2 B2 C2! G2 C3 G1! G2', 84)
    RC(17, 3, 'F#5+A#5+C#6+F#6', .25, 110)
    M(17, 3.25, 'E6 C#6 A#5 G5 F#5 E5 C#5', 100, to=92)
    B(17, 3, 'F#1^ C#2 F#2 A#2 C#3 E3 C#3 F#2', 82, to=92)
    # second time: the guitar's arpeggio on top, the band's weight below
    M(18, 1, 'B5!/s -/e C6!/s -/e G6!/s -/s F#6!/s -/e D6!/s -/s C6!/s -/e', 98)
    I(18, 1.25, 'F#5 D5 -/s E5 B5 -/s D6 -/s C#6 A#5 -/s B5 -/s G5 E5', 82)
    hits(LC, 18, KNOCK, ['B1+F#2+B2', 'C2+G2+C3', 'G1+D2+G2', 'F#1+C#2+F#2', 'D2+A2+D3', 'C2+G2+C3'],
         [96, 86, 92, 94, 86, 86], gate=.55)
    M(19, 1, 'B5!/s -/e C6!/s -/s E6!/s -/e D6!/s -/s C6!/s -/e A#5!/s -/e', 98)
    I(19, 1.25, 'F#5 D5 -/s G5 -/s B5 G5 -/s A5 -/s F#5 E5 -/s F#5 C#5', 82)
    hits(LC, 19, KNOCK_B, ['B1+F#2+B2', 'C2+G2+C3', 'E2+B2+E3', 'D2+A2+D3', 'C2+G2+C3', 'A#1+F#2+A#2'],
         [96, 86, 92, 88, 86, 94], gate=.55)
    # the pair G-F# sticks (the first glitch)
    M(20, 1, 'B5!/s -/e C6!/s -/e', 100)
    I(20, 1.25, 'F#5 D5 -/s E5 B5', 84)
    LC(20, 1, 'B1+F#2+B2', .5, 98, gate=.6)
    LC(20, 1.75, 'C2+G2+C3', .5, 90, gate=.6)
    for i, (r, l) in enumerate((('G5+B5+D6+G6', 'G1+G2'), ('F#5+A#5+C#6+F#6', 'F#1+F#2')) * 2):
        RC(20, 2.5 + i * .5, r, .25, 106 + 2 * i, gate=.8)
        LC(20, 2.75 + i * .5, l, .25, 100 + i, gate=.8)
    RC(20, 4.5, 'G5+B5+D6+G6', .25, 112, gate=.8)
    LC(20, 4.75, 'F#1+F#2', .25, 106, gate=.8)
    # struck once, and gone: forte to pianissimo
    RC(21, 1, 'B4+D5+F#5+B5', .5, 120, gate=.8)
    LC(21, 1, 'B0+B1', .5, 110, gate=.8)
    I(21, 2.5, 'F#6/e C#6/e A#5/e F#5/e C#5/e', 48, to=38)
    for b in (14, 16, 18):
        SC.pedal(b, ' '.join('%g-%g' % (k + .06, k + .42) for k in KNOCK))
    for b in (15, 19):
        SC.pedal(b, ' '.join('%g-%g' % (k + .06, k + .42) for k in KNOCK_B))
    SC.pedal(17, '1.06-1.6 1.81-2.4 2.56-2.95 3.06-3.9 4-4.9')
    SC.pedal(20, '1.06-1.6 1.81-2.4')
    SC.pedal(21, '2.5-4.8')


# ---------------------------------------------------------------------------------------- 22-33  verse 1
def verse1():
    SC.section = 'verse1'
    # bars 22-25: whisper; muted guitar in the left hand: the off-beats hold one note, the on-beats a small tune;
    # bar 23 is bar 22 with every note but the D pinched down a semitone
    sing_piano((22, 1), (26, 1), (12,), curve((22, 1, 60), (22, 4.75, 66), (23, 3.75, 58), (24, 1.75, 60), (24, 4.75, 66), (25, 3, 56)))
    B(22, 1, "D2/e'", 50); L(22, 1.5, "F#3 B2 F#3 C#3 F#3 B2 F#3", 42, dur='e', gate=.5)
    B(23, 1, "D2/e'", 48); L(23, 1.5, "F3 Bb2 F3 C3 F3 Bb2 F3", 42, dur='e', gate=.5)
    B(24, 1, "G1/e'", 50); L(24, 1.5, "D3 B2 D3 G3 D3 B2 G2", 42, dur='e', gate=.5)
    B(25, 1, "F#1/e'", 48); L(25, 1.5, "C#3 A2 C#3 E3 C#3 A2 E2", 42, dur='e', gate=.5)
    I(23, 4.25, 'C6 F6 A6', 40); I(24, 1, "F#6/e'", 46)       # the answer slips from F to F#: what the voice cannot do
    I(24, 2.25, 'G4/e.+e F#4/q.', 42); I(25, 1, 'E4/h', 40)       # a second voice under the tune, always off the beat, sinking by step
    I(25, 3.5, 'F#6 E6 C#6 A5 F#5 E5', 42, to=36)
    # bars 26-29: the strings come in under the voice (F#, F, E, E), the left hand starts to run
    sing_piano((26, 1), (30, 1), (12,), curve((26, 1, 64), (26, 4.75, 70), (27, 3.75, 62), (28, 1.75, 66), (28, 3, 74), (28, 4.75, 70), (29, 3.5, 64)))
    I(26, 1, 'F#4/h. E4/q', 44)
    I(27, 1, 'F4/h. F4/q', 44)
    I(28, 1, 'E4/h B4/h', 46)
    I(29, 1, 'E4/h E4/h', 46)
    B(26, 1, 'D2/s', 50); L(26, 1.25, 'B2 F#3 B3 C#4 B3 F#3 B2 C#3 F#3 B3 D4 C#4 B3 F#3', 42)
    B(27, 1, 'D2/s', 50); L(27, 1.25, 'Bb2 F3 Bb3 C4 Bb3 F3 Bb2 C3 F3 A3 D4 C4 A3 F3 C3', 42)
    B(28, 1, 'B1/s', 52); L(28, 1.25, 'G2 D3 G3 B3 G3 D3 G2 B2 D3 G3 A3 B3 G3 D3 B2', 44)
    B(29, 1, 'A#1/s', 54); L(29, 1.25, 'F#2 C#3 F#3 A#3 F#3 C#3 F#2 A#2 C#3 E3 F#3 A#3 C#4 F#3 C#3', 44, to=52)
    # bars 30-33: the drums; a gallop, the tune doubled in sixths, then in octaves; the bass creeps F#, F, G, D#
    sing_piano((30, 1), (32, 2), (12,), curve((30, 1, 72), (30, 4.75, 82), (31, 3, 82), (31, 4.75, 92)))
    I(30, 1.75, 'F#4/e. F#4/e E4/e. F#4/e G4/e A4/e.+e', 58, to=66)
    I(31, 2, 'A4/e A4/e G4/e. A4/e Bb4/e C5/e.+e', 66, to=74)
    B(30, 1, 'F#2/e', 66); L(30, 1.5, 'D3/s F#3/s B3/e F#3/s D3/s C#4/e F#3/s D3/s B3/s F#3/s D3/s B2/s', 54, to=58, gate=.8)
    B(31, 1, 'F2/e', 70); L(31, 1.5, 'D3/s F3/s Bb3/e F3/s D3/s C4/e A3/s F3/s Bb3/s A3/s F3/s D3/s', 60, to=66, gate=.8)
    sing_piano((32, 2), (33, 4.5), (0, 12), curve((32, 2, 92), (32, 4.5, 100), (33, 3.5, 98)))
    I(32, 2, 'Bb4+D5/e D5+F#5/e -/e C5+D5/e Bb4+D5/e C5+D#5/e', 74)
    I(33, 1, 'F#5/s D#5/s B4/s F#5/s B4/s D#5/s F#5/s D#5/s B4/s F#5/s F#4/s A4/s B4/s', 72)
    B(32, 1, 'G1+G2/e', 78); L(32, 1.5, 'D3/s F#3/s Bb3/e F#3/s D3/s Bb2/s D3/s F#3/s Bb3/s D4/s Bb3/s F#3/s D3/s', 66, gate=.85)
    B(33, 1, 'D#2+D#3/e', 84); L(33, 1.5, 'A3/s B3/s D#4/s B3/s A3/s F#3/s D#3/s B2/s A2/s F#2/s D#2/s B1/s A1/s F#1/s', 72, to=80)
    SC.pedal(23, '4.25-4.95')
    SC.pedal(25, '3.5-4.95')
    for b in (26, 27, 28, 29):
        SC.pedal(b, '1 3')
    for b in (30, 31, 32, 33):
        SC.pedal(b, '1 3')


# ---------------------------------------------------------------------------------------- 34-41  pre-chorus 1: the pinch
def pre1():
    SC.section = 'pre1'
    # The hands start five octaves apart and are squeezed together, a bar at a time, until both land on the pin (41:4.5).
    # Half time: triplet waves in the left hand, long falling sighs in the right, with an inner line in quarters.
    sing_piano((33, 4.5), (36, 4.5), (12, 24), curve((33, 4.5, 84), (34, 3, 74), (36, 4, 70)), drop=8)
    I(34, 1, 'E6/q D6/e -/q. F#6/t E6/t D6/t', 50)
    I(35, 1, 'D6/q C#6/e -/q. E6/t D6/t A5/t', 50)
    I(36, 1, 'B5/q A5/e -/q. D6/t B5/t F#5/t', 50)
    B(34, 1, 'E1/t', 66); L(34, 4 / 3, 'B1 G2 B2 F#3 G3 B3 G3 F#3 B2 G2 B1', 50, dur='t')
    B(35, 1, 'F#1/t', 64); L(35, 4 / 3, 'D2 A2 D3 F#3 A3 E4 A3 F#3 D3 A2 D2', 50, dur='t')
    B(36, 1, 'G1/t', 64); L(36, 4 / 3, 'D2 B2 D3 F#3 B3 D4 B3 A3 F#3 D3 B2', 50, dur='t')
    # sixteenths; one octave in the tune; the tenor answers in the gaps
    sing_piano((36, 4.5), (39, 4.5), (12,), curve((36, 4.5, 76), (38, 1, 82), (39, 4, 94)))
    I(37, 1, 'B4/s G#4/s B4/e -/e D5/s B4/s -/e G#4/s B4/s D5/s G#4/s -/e', 56)
    I(38, 1, 'A4/s E4/s A4/e -/e E4/s A4/s -/s G4/s -/s E4/s A4/s E4/s G4/s A4/s', 60)
    B(37, 1, 'G#1/s', 68); L(37, 1.25, 'E2 B2 D3 G#3 D3 B2 E2 G#2 B2 D3 E3 B3 E3 D3 B2', 56)
    B(38, 1, 'A1/s', 72); L(38, 1.25, 'E2 A2 C#3 E3 C#3 A2 E2 C#3 E3 B3 C#4 B3 E3 C#3 A2', 60)
    # the voice hammers one note and climbs; both hands in chords and broken chords, close together now
    I(39, 1, 'G4+Bb4/s E4/s G4+Bb4/e G4+Bb4/s E4/s G4+Bb4/s E4/s G4+C#5/s E4/s G4+Bb4/s E4/s G4/s Bb4/s E4/s G4/s', 66, to=72)
    B(39, 1, 'A#1+A#2/e', 80); L(39, 1.5, 'E3/s G3/s C#4/s G3/s E3/s A#2/s C#3/s E3/s G3/s C#4/s G3/s E3/s C#3/s A#2/s', 64, to=70)
    sing_piano((39, 4.5), (40, 4.5), (0, 12), curve((39, 4.5, 98), (40, 3, 106)))
    I(40, 1, 'F#4/s B4/s F#4/e F#4+B4/s B4/s F#4+B4/s A4/s G4+C5/s B4/s C5/s G4/s', 74, to=80)
    B(40, 1, 'B1+B2/e', 88); L(40, 1.5, 'D3/s F#3/s A3/s B3/s A3/s F#3/s', 72, to=76)
    B(40, 3, 'C2+C3/e', 92); L(40, 3.5, 'E3/s G3/s C4/s B3/s', 76, to=80)
    # the dominant: opened wide for one bar and closed on the pin
    RC(40, 4.5, 'F#5+B5+C#6+F#6', 1.5, 112, drop=10)
    LC(41, 1, 'F#1+F#2', .5, 104)
    L(41, 1.5, 'C#3 F#3 B3 C#4 F#4 C#4', 78)
    I(41, 2, 'B5 C#6 F#5 B5', 84)
    M(41, 3, 'F#6! E6 C#6 A#5 G5! E5', 104, to=100)
    B(41, 3, 'F#2! A#2 C#3 E3 G3! A#3', 88, to=92)
    for b in (34, 35, 36):
        SC.pedal(b, '1 3')
    for b in (37, 38, 39, 40, 41):
        SC.pedal(b, '1 3')


# ---------------------------------------------------------------------------------------- 42-57  chorus 1
def chorus1():
    SC.section = 'chorus1'
    # The hook in octaves in the middle of the keyboard; the strings' line (B B C C# C# D D) opens each bar inside the hand;
    # left hand: bass octaves on 3+3+2 with single notes of the guitar between them
    top = curve((41, 4.5, 112), (42, 4.5, 116), (43, 3.5, 104), (44, 1, 110), (44, 4.5, 118), (45, 3.5, 106), (46, 1, 112), (46, 4.5, 122),
                (47, 3.5, 110), (47, 4.5, 112))
    sing_piano((41, 4.5), (49, 3), (0, 12), top, drop=8)
    I(41, 4.5, 'B4+C#5/s D5/s', 78)
    I(42, 1, 'B4+D5/e B4/s D5/s -/s B4/s -/s D5/s -/s B4/s -/s A4/s B4/s D5/s -/s F#5/s', 76)
    LC(42, 1, 'G1+G2', .5, 92); L(42, 1.5, 'B3/e D3/e', 68)
    LC(42, 2.5, 'G1+G2', .5, 84); L(42, 3, 'F#3/e D3/e', 68)
    LC(42, 4, 'G1+G2', .5, 86); L(42, 4.5, 'D3/e', 70)
    I(43, 1, 'D5+G5/e B5/s D5/s -/s D5/s -/s B4/s D5/s B4/s -/s G4/s B4/s G4/s -/s B4/s', 76)
    LC(43, 1, 'E1+E2', .5, 92); L(43, 1.5, 'G3/e B2/e', 68)
    LC(43, 2.5, 'E1+E2', .5, 84); L(43, 3, 'D3/e B2/e', 68)
    LC(43, 4, 'E1+E2', .5, 86); L(43, 4.5, 'F#3/e', 70)
    I(44, 1, 'C5+E5/e B4/s C5/s -/s E5/s -/s C5/s -/s E5/s -/s B4/s C5/s E5/s -/s F#5/s', 78)
    LC(44, 1, 'C2+C3', .5, 92); L(44, 1.5, 'G3/e E3/e', 70)
    LC(44, 2.5, 'C2+C3', .5, 84); L(44, 3, 'E4/e G3/e', 70)
    LC(44, 4, 'C2+C3', .5, 86); L(44, 4.5, 'B2/e', 74)
    I(45, 1, 'F#5+A5/e G5/s E5/s -/s G5/s -/s E5/s G5/s E5/s -/s C#5/s A4/s C#5/s -/s A4/s', 78)
    LC(45, 1, 'A1+A2', .5, 94); L(45, 1.5, 'G3/e E3/e', 70)
    LC(45, 2.5, 'A1+A2', .5, 86); L(45, 3, 'C#4/e E3/e', 70)
    LC(45, 4, 'G1+G2', .5, 88); L(45, 4.5, 'E3/e', 74)
    # third wave: the same 3+3+2 in the left hand, now filled with sixteenths; the bass walks into each new chord
    I(46, 1, 'C#5+E5/e A#4/s C#5/s -/s A#4/s -/s E5/s -/s C#5/s -/s A#4/s C#5/s E5/s -/s A#5/s', 80)
    roll(46, [(1, 'F#1 C#2 A#2 E3 C#3 A#2'), (2.5, 'F#1 C#2 A#2 F#3 E3 C#3'), (4, 'A#1 F#2 C#3 E3')], 66, to=72)
    I(47, 1, 'F#5+A5/e D6/s A5/s -/s A5/s -/s F#5/s A5/s F#5/s -/s D5/s F#5/s D5/s -/s F#5/s', 82)
    roll(47, [(1, 'D2 A2 F#3 A3 F#3 E3'), (2.5, 'D2 A2 F#3 D4 A3 F#3'), (4, 'F#2 D3 A3 D3')], 70)
    # the voice rests; the strings let their line down in a zigzag (a needle going in and out)
    I(48, 1, 'D5+F#5/e', 78)
    M(48, 2, "D6! B5 C#6 F#5", 96); M(48, 3, 'C#6! F#5 B5 D5 B5! D5 F#5 C#5', 94, to=88)
    roll(48, [(1, 'B1 F#2 D3 F#3 B3 F#3'), (2.5, 'B1 F#2 D3 C#4 B3 F#3'), (4, 'A1 F#2 D3 A2')], 68)
    M(49, 1, 'E5+G5+B5/e!', 98); M(49, 1.5, 'G5 F#5 D5 B4 G4 B4', 88, to=80)
    roll(49, [(1, 'G1 D2 B2 E3 B3 E3 B2 G2'), (3, 'A#1 F#2 C#3 E3 A#3 F#3')], 70, heads=(96, 98), to=76)
    sing_piano((49, 3), (49, 4.5), (0, 12), curve((49, 3, 100), (49, 4.5, 112)), drop=8)
    # second half: the voice lets go of the pin; the bass climbs in thirds and comes in with the voice, an eighth before the bar line
    top2 = curve((49, 4.5, 116), (50, 3, 118), (51, 3, 121), (52, 1, 121), (52, 4.5, 116), (53, 3.5, 112))
    sing_piano((49, 4.5), (53, 4.5), (0, 12), top2, drop=8)
    I(49, 4.5, 'D5+F#5/s -/s', 86)
    # inside the octaves the strings have a line of their own: the pin and its semitone turn round each other and step down, a third higher every bar
    I(50, 1.25, 'F#5/s G5/s F#5/s E5/s D5/s -/s D5/s F#5+A5/s B5/s A5/s F#5/s -/s A5/s F#5+A5/s E5/s', 82)
    I(51, 1.25, 'A5/s B5/s A5/s G5/s F#5/s -/s C#5/s A5+C#6/s D6/s C#6/s A5/s -/s A5/s G5+C6/s A5/s', 82)
    I(52, 1.25, 'C6/s D6/s C6/s B5/s G5/s -/s G5/s E5+G5/s A5/s G5/s E5/s -/s G5/s G5+B5/s G5/s', 82)
    I(53, 1.25, 'B5/s C6/s B5/s -/s G5/s E5+A#5/s F#5/s E5/s F#5/s C#5+E5/s F#5/s C#5/s E5/s D5+F#5/s D5/s', 82)
    LC(49, 4.5, 'B1+B2', .5, 102)
    L(50, 1, 'F#3 B3 D4 B3 F#3 B3 D4 B3', 68); LC(50, 3, 'D2+D3', .5, 90); L(50, 3.5, 'A3 D4 F#4 A3', 68)
    LC(50, 4.5, 'F#2+F#3', .5, 98)
    L(51, 1, 'E4 C#4 A3 C#4 E4 C#4 A3 E3', 68); LC(51, 3, 'A2+A3', .5, 90); L(51, 3.5, 'C#4 E4 A3 E3', 68)
    LC(51, 4.5, 'C2+C3', .5, 102)
    L(52, 1, 'G3 C4 E4 G4 E4 C4 G3 E3', 70); LC(52, 3, 'E2+E3', .5, 90); L(52, 3.5, 'B3 E4 G3 B3', 70)
    LC(52, 4.5, 'G2+G3', .5, 100)
    L(53, 1, 'D4 B3 G3 B3 D4 B3 G3 D3', 70); LC(53, 3, 'F#1+F#2', .5, 98); L(53, 3.5, 'C#3 E3 A#3 E3 C#3 A#2', 74)
    # again, and now the bass walks in octaves, on the beat
    top3 = curve((53, 4.5, 117), (54, 3, 119), (55, 3, 122), (55, 4.5, 125), (56, 3.5, 116), (57, 1, 112), (57, 4, 108))
    sing_piano((53, 4.5), (57, 5), (0, 12), top3, drop=8)
    # the strings' line the other way up: it climbs into every note of the voice
    I(54, 1, 'D5+F#5/e D5/s E5/s F#5/s G5/s -/s B4/s F#5+A5/e A5/s F#5/s -/s A5/s F#5+A5/e', 82)
    I(55, 1, 'F#5+A5/e F#5/s G5/s A5/s B5/s -/s E5/s A5+C#6/e C#6/s A5/s -/s A5/s G5+C6/e', 82)
    hits(LC, 54, [1 + .5 * i for i in range(8)],
         ['B1+B2', 'C#2+C#3', 'D2+D3', 'F#2+F#3', 'D2+D3', 'E2+E3', 'F#2+F#3', 'A2+A3'], [94, 82, 84, 86, 92, 82, 84, 88], gate=.8)
    hits(LC, 55, [1 + .5 * i for i in range(8)],
         ['F#2+F#3', 'E2+E3', 'F#2+F#3', 'G#2+G#3', 'A2+A3', 'G2+G3', 'E2+E3', 'D2+D3'], [94, 82, 84, 86, 92, 84, 86, 90], gate=.8)
    I(56, 1, 'G5+C6/e B5/s G5/s F#5/s G5/s B5/s C6/s -/s G5/s -/s E5/s F#5/s G5/s E5+F#5/s E5/s', 82)
    roll(56, [(1, 'C2 G2 E3 B3 G3 E3'), (2.5, 'C2 G2 F#3 C4 G3 E3'), (4, 'G1 E2 C3 G2')], 72, heads=(108, 88, 90))
    I(57, 1, 'E5+F#5/e C#5/s E5/s -/s E5/s -/s F#5/s C#5+E5/s F#5/s E5/s C#5/s -/s C#5/s B4/s A#4/s', 80)
    LC(57, 1, 'F#1+F#2', .5, 98); L(57, 1.5, 'C#3 F#3 B3 F#3 C#3 B2', 74)
    LC(57, 3, 'F#1+F#2', .5, 96); L(57, 3.5, 'A#2 C#3 E3 F#3 E3 C#3', 74, to=84)
    for b in (42, 43, 44, 45):
        SC.pedal(b, '1 2.5 4')
    for b in (46, 47, 48, 57):
        SC.pedal(b, '1 2.5 4' if b < 57 else '1 3')
    SC.pedals([(49, 1), (49, 3), (49, 4.5), (50, 3), (50, 4.5), (51, 3), (51, 4.5), (52, 3), (52, 4.5), (53, 3)], (54, 1))
    for b in (54, 55):
        SC.pedal(b, '1 2 3 4')
    SC.pedal(56, '1 2.5 4')


# ---------------------------------------------------------------------------------------- 58-61  interlude
def interlude():
    SC.section = 'interlude'
    # the riff goes into the left hand's octaves; the right hand answers with the pin in broken octaves
    hits(LM, 58, KNOCK, ['B1+B2', 'C2+C3', 'G2+G3', 'F#2+F#3', 'D2+D3', 'C2+C3'], [116, 108, 114, 116, 108, 108], gate=.75)
    RC(58, 1, 'B4+D5+F#5+B5', .25, 108, lead=False)
    I(58, 1.25, 'F#5 B5+F#6! -/s F#5 C6+F#6! -/s D6+F#6! -/s F#5 C#6+F#6! -/s B5+F#6! -/s F#5 C6+F#6!', 90)
    hits(LM, 59, KNOCK_B, ['B1+B2', 'C2+C3', 'E2+E3', 'D2+D3', 'C2+C3', 'A#1+A#2'], [116, 108, 114, 110, 108, 114], gate=.75)
    I(59, 1.25, 'F#5 B5+F#6! -/s G5+E6! -/s G5 B5+E6! -/s A5+D6! -/s G5 C6+E6! -/s F#5 A#5+C#6!', 92)
    # both hands on the riff, two octaves of it, then the pinned pair again, and out
    hits(RC, 60, KNOCK, ['B4+D5+F#5+B5', 'C5+E5+F#5+C6', 'G5+B5+D6+G6', 'F#5+A#5+C#6+F#6', 'D5+F#5+B5+D6', 'C5+E5+G5+C6'],
         [114, 108, 112, 108, 108, 108], gate=.7)
    B(60, 1, 'B1! F#2 B2 C2! G2 C3 G1! D2 F#1! C#2 F#2 D2! A2 C2! G2 C3', 86)
    RC(61, 1, 'A#4+C#5+F#5+A#5', .25, 118); LC(61, 1, 'F#1+F#2', .25, 110)
    RC(61, 1.75, 'A#4+C#5+E5+A#5', .25, 112); LC(61, 1.75, 'F#1+F#2', .25, 104)
    RC(61, 2.5, 'G4+C#5+E5+G5', .25, 116); LC(61, 2.5, 'F#1+F#2', .25, 108)
    # cut; and one bar line later everything is small
    I(61, 3.5, "F#6/e' C#6/e' F#6/e'", 44, to=40)
    for b, ks in ((58, KNOCK), (59, KNOCK_B), (60, KNOCK)):
        SC.pedal(b, ' '.join('%g-%g' % (k + .06, k + .42) for k in ks))


# ---------------------------------------------------------------------------------------- 62-69  verse 2
def verse2():
    SC.section = 'verse2'
    # the voice sinks into the tenor and is played by the left hand, which also has the bass; above it the needle:
    # one note tapped on top (F#, then pinched to F), a small tune stitched under it
    sing_piano((62, 1), (67, 4.75), (0,), curve((62, 1, 72), (62, 4.75, 80), (63, 3.75, 70), (64, 3, 80), (65, 3.5, 70), (66, 4.75, 84),
                                             (67, 3, 80), (67, 4.75, 92)), hand='L')
    sing_piano((67, 4.75), (68, 2), (0, 12), 92)
    B(62, 1, 'D2/s', 56); L(62, 1.25, 'B2 F#3 -/s F#3 -/s -/s -/s -/s F#3', 46)
    B(63, 1.25, 'Bb2/s', 54); L(63, 1.5, 'F3/s Bb3/s -/s -/s -/s -/s -/s F3/s -/s -/s Bb3/s F3/s D3/s Bb2/s', 44)
    B(64, 1, 'G1/s', 56); L(64, 1.25, 'G2 D3 -/s B3 -/s -/s -/s -/s D4', 46)
    B(65, 1.25, 'F#2/s', 54); L(65, 1.5, 'C#3/s E3/s -/s -/s -/s A3/s F#3/s E3/s -/s C#3/s E3/s A2/s F#2/s C#2/s', 44)
    B(66, 1, 'F#1/s', 58); L(66, 1.25, 'F#2 D3 -/s F#3 -/s -/s -/s -/s F#3', 48)
    B(67, 1.25, 'F2/s', 60); L(67, 1.5, 'D3/s Bb3/s -/s -/s -/s -/s -/s Bb3/s', 52)
    I(62, 1, 'D6 F#6 C#6 F#6 B5 F#6 C#6 F#6 D6 F#6 E6 F#6 C#6 F#6 B5 F#6', 40)
    I(63, 1, 'D6 F6 C6 F6 Bb5 F6 C6 F6 D6 F6 E6 F6 C6 F6 Bb5 F6', 40)
    I(64, 1, 'B5 F#6 D6 F#6 G6 F#6 D6 B5 A5 F#6 D6 F#6 G6 F#6 D6 B5', 42)
    I(65, 1, 'A5 E6 C#6 E6 F#6 E6 C#6 A5 G#5 E6 C#6 E6 F#6 C#6 A5 E5', 42)
    I(66, 1, 'F#5+D6 F#6 C#6 B5 F#5+D6 F#6 C#6 B5 F#5+E6 F#6 D6 B5 F#5+D6 C#6 B5 F#5', 46, to=50)
    I(67, 1, 'F5+D6 F6 C6 A5 F5+D6 F6 C6 A5 G5+E6 F6 D6 Bb5 A5+F6 E6 C6', 50, to=60)
    # the right hand takes the tune back, in octaves; the left hand falls away and gathers
    sing_piano((68, 2), (69, 4.5), (0, 12), curve((68, 2, 96), (68, 4.5, 104), (69, 3.5, 102)))
    I(68, 1, 'C5/s Bb4/s G4/s D5/s', 66)
    I(68, 2.25, 'D5/s -/s F#5/s D5/s F#5/s -/s D5/s -/s C5/s', 70)
    I(69, 1, 'F#5/s D#5/s B4/s F#5/s -/s D#5/s -/s F#5/s D#5/s B4/s -/s A4/s', 74)
    B(68, 1, 'G1/s!', 74); L(68, 1.25, 'D2 G2 Bb2 D3 F#3 G3 Bb3 D4 Bb3 G3 F#3 D3 Bb2 G2 D2', 62)
    B(69, 1, 'D#2/s!', 78); L(69, 1.25, 'F#2 A2 B2 D#3 F#3 A3 B3 A3 F#3 D#3 B2 A2 F#2 D#2 B1', 66, to=78)
    for b in (62, 64, 66, 68, 69):
        SC.pedal(b, '1 3')
    for b in (63, 65, 67):
        SC.pedal(b, '1 3')


# ---------------------------------------------------------------------------------------- 70-75  pre-chorus 2
def pre2():
    SC.section = 'pre2'
    # no half time now: the drum roll is in the left hand (broken octaves climbing E F# G A# B C), the voice in full chords
    sing_piano((69, 4.5), (74, 4.5), (0, 12), curve((69, 4.5, 100), (70, 3, 96), (71, 4.5, 100), (73, 1, 104), (74, 4, 116)))
    I(69, 4.5, 'E5+G5/s -/s', 78)
    I(70, 1.5, 'E5+G5/s -/s D5+F#5/s -/s -/s D5/s E5+G5/s -/s B4/s D5/s B4/s -/s D5+F#5/s -/s', 74)
    I(71, 1.5, 'D5+F#5/s -/s C#5+E5/s -/s -/s B4/s D5+F#5/s -/s A4/s C#5/s A4/s -/s B4+D5/s -/s', 74)
    I(72, 1.5, 'B4+D5/s D5/s B4+D5/s F#5/s B4+D5/s F#5/s D5+F#5/s G5/s F#4+B4/s D4/s F#4/s B4/s E4+G4/s A#4/s', 76)
    I(73, 1.5, 'E4+G4/s A#4/s E4+A#4/s G4/s E4+A#4/s G4/s G4+A#4/s C#5/s A#4+E5/s G5/s E5/s A#4/s F#4+B4/s D4/s', 80)
    I(74, 1.5, 'F#4+B4/s D5/s F#4+B4/s B4/s F#4+B4/s D5/s G4+C5/s E5/s C5/s G4/s A4+C5/s', 84)
    B(70, 1, 'E1! E2 B1 E2 G2 E2 B1 E2 E1! E2 B1 E2 G2 F#2 E2 B1', 68, to=72)
    B(71, 1, 'F#1! F#2 D2 F#2 A2 F#2 D2 F#2 F#1! F#2 D2 A2 F#2 A2 G2 D2', 72, to=76)
    B(72, 1, 'G1! G2 D2 G2 B2 G2 D2 G2 G1! G2 B2 D3 B2 G2 D2 G2', 76, to=80)
    B(73, 1, 'A#1! A#2 E2 A#2 C#3 A#2 G2 A#2 A#1! A#2 C#3 E3 C#3 A#2 G2 E2', 80, to=84)
    B(74, 1, 'B1! B2 F#2 B2 D3 B2 F#2 D2 C2! C3 G2 C3 E3 C3 G2 E2', 84, to=92)
    # this time the hands fly apart
    RC(74, 4.5, 'F#4+B4+C#5+F#5', .75, 118, drop=10)
    LC(75, 1, 'F#1+F#2', .25, 108)
    B(75, 1.25, 'C#3 A#2 F#2 E2 C#2 A#1 F#1', 84, to=92)
    M(75, 1.5, 'A#4 C#5 E5 F#5 A#5 C#6', 98, to=108)
    LC(75, 3, 'F#1+F#2', .25, 106)
    RC(75, 3, 'F#5+A#5+C#6+F#6', .5, 120)
    LC(75, 3.5, 'G1+G2', .25, 100); LC(75, 4, 'F#1+F#2', .25, 108)
    I(75, 3.5, 'E6 C#6 A#5 C#6', 96)
    B(75, 4.25, 'C#2 F#2 C#2', 88)
    for b in (70, 71, 72, 73):
        SC.pedal(b, '1 2 3 4')
    SC.pedal(74, '1 2 3 4')
    SC.pedal(75, '1 3')


# ---------------------------------------------------------------------------------------- 76-88  chorus 2
def chorus2():
    SC.section = 'chorus2'
    # The hook an octave higher, its answers an eighth early and one syllable longer; the strings climb inside the octaves in off-beat dyads;
    # the left hand is one long wave a bar over three octaves (the whale's back), never the same twice; under the widest leap (80-81) it climbs
    # and falls again in cells of three against the four of the tune
    top = curve((75, 4.5, 116), (76, 4.5, 119), (77, 3.5, 108), (78, 4.5, 121), (79, 3.5, 110), (80, 4.5, 124), (81, 3.5, 113), (81, 4.5, 116))
    sing_piano((75, 4.5), (83, 3), (12, 24), top, drop=8)
    I(75, 4.75, 'B5+D6/s', 80)
    I(76, 1.25, 'B5+D6/s -/s A5/s -/s B5/s -/s D6/s -/s B5/s -/s B5+D6/s -/s A5/s -/s F#6/s', 80)
    I(77, 1.25, 'D6+G6/s -/s F#6/s -/s D6/s -/s B5/s -/s D6/s -/s G5+B5/s -/s G5/s -/s B5/s', 80)
    I(78, 1.25, 'C6+E6/s -/s B5/s -/s C6/s -/s E6/s -/s C6/s -/s C6+E6/s -/s B5/s -/s G6/s', 82)
    I(79, 1.25, 'G6+A6/s -/s E6/s -/s G6/s -/s E6/s -/s G6/s -/s A5+C#6/s -/s G5/s -/s C#6/s', 82)
    I(80, 1.25, 'C#6+E6/s -/s A#5/s -/s C#6/s -/s E6/s -/s C#6/s -/s C#6+E6/s -/s A#5/s -/s A#6/s', 84)
    I(81, 1.25, 'F#6+A6/s -/s A6/s -/s A6/s -/s F#6/s -/s A6/s -/s D6+F#6/s -/s D6/s -/s F#6/s', 84)
    B(76, 1, 'G1!/s', 92); L(76, 1.25, 'D2 G2 B2 D3 F#3 B3 D4 F#4! D4 B3 F#3 D3 B2 G2 D2', 70)
    B(77, 1, 'E1!/s', 92); L(77, 1.25, 'B1 E2 G2 B2 D3 F#3 G3 B3! D4 B3 G3 F#3 D3 B2 G2', 70)
    B(78, 1, 'C2!/s', 94); L(78, 1.25, 'G2 C3 E3 F#3 B3 C4 E4 F#4! E4 C4 B3 F#3 E3 C3 E2', 72)
    B(79, 1, 'A1!/s', 94); L(79, 1.25, 'E2 A2 C#3 G3 E3 A3 C#4 F#4! G4 E4 C#4 G3 E3 C#3 A2', 72)
    cells(80, 1, 'F#1 C#2 A#2 | F#2 C#3 E3 | A#2 E3 F#3 | C#3 F#3 A#3 | E3 A#3 C#4 F#3', 72, 108)
    cells(81, 1, 'D2 A2 D3 F#3 | D4 A3 F#3 | A3 F#3 D3 | F#3 D3 A2 | D3 A2 F#2', 70, 106)
    # the strings answer with the opening's line (D . B F# . E), still half hidden
    I(82, 1, 'D6+F#6/e', 86)
    M(82, 1.5, 'D6+D7/q B5+B6/e F#6/q.', 100); M(82, 4.5, 'E6/e', 96)
    I(82, 2.75, 'F#5/s -/s B5/s D6/s B5/s F#5/s D5/s -/s B5/s', 80)
    B(82, 1, 'B1!/s', 94); L(82, 1.25, 'F#2 B2 D3 F#3 B3 C#4 D4 F#4! D4 C#4 B3 F#3 D3 C#3 B2', 72)
    M(83, 1, 'D6/e B5/e G5/e E5/e', 96, to=92)
    I(83, 1.25, 'G5/s -/s E5/s -/s D5/s -/s B4/s', 78)
    roll(83, [(1, 'G1 D2 G2 B2 E3 B2 G2 D2')], 72, heads=(98,))
    hits(LC, 83, [3, 3.5, 4, 4.5], ['A#1+A#2', 'C#2+C#3', 'E2+E3', 'F#2+F#3'], [98, 96, 100, 106], gate=.85)    # both hands in octaves
    sing_piano((83, 3), (83, 4.5), (0, 12), curve((83, 3, 104), (83, 4.5, 116)), drop=8)
    # the release: the right hand sweeps up into every long note; the left hand goes round in threes: an octave every dotted eighth for three
    # bars, sixteen of them, against the four of the tune, so that the bass reaches each new chord early
    top2 = curve((83, 4.5, 120), (84, 3, 122), (85, 3, 124), (86, 1, 124), (86, 3.5, 120), (87, 2, 124), (87, 3.5, 127))
    sing_piano((83, 4.5), (88, 1), (12, 24), top2, drop=8)
    I(84, 1, 'F#5 B5 D6 F#6 D6 B5 -/s A5 -/s A5 F#5 A5 -/s A5 -/s F#6', 86)
    I(85, 1, 'A5 C#6 F#6 A6 F#6 C#6 -/s C#6 -/s C#6 A5 C#6 -/s A5 -/s C6', 86)
    I(86, 1, 'G6 E6 C6 G5 C6 E6 -/s G6 -/s E6 -/s E6 G5 B5 -/s G6', 88)
    I(87, 1, 'B5 D6 G6 B5 -/s B5 -/s A#6 C#7 A#6 -/s C#7', 90, to=98)
    for i, (c, v) in enumerate((('B1+B2', 104), ('F#2+F#3', 88), ('D2+D3', 98), ('A2+A3', 88), ('D2+D3', 92), ('F#2+F#3', 100), ('C#2+C#3', 88), ('F#1+F#2', 94),
                                ('A1+A2', 104), ('E2+E3', 88), ('C2+C3', 102), ('G2+G3', 90), ('C2+C3', 96), ('E2+E3', 102), ('B1+B2', 92), ('E2+E3', 98))):
        b, bt = SC.place(SC.abs(84, 1) + i * .75)
        LC(b, bt, c, .75, v, gate=1)
    # chromatic: everything climbs towards the octave, and the knife comes down one semitone short of it
    hits(LC, 87, [1, 1.5, 2, 2.5, 3, 3.5], ['G2+G3', 'F#2+F#3', 'F2+F3', 'E2+E3', 'C#2+C#3', 'B1+B2'],
         [104, 100, 104, 106, 108, 114], end=4.0, gate=.8)
    for b in (76, 77, 78, 79, 81, 82):
        SC.pedal(b, '1 3')
    SC.pedal(80, '1 3')
    # (the pedal is caught on the early B: the hand can leave its octave and the note goes on)
    SC.pedals([(83, 1), (83, 3), (83, 4.5), (84, 2.5), (84, 4.75), (85, 3), (85, 4.5), (86, 2.75)], (87, 1))
    SC.pedal(87, '1-1.9 2-2.9 3-3.95')


# ---------------------------------------------------------------------------------------- 89-94  breakdown
def breakdown():
    SC.section = 'breakdown'
    # (87:4 to 89:1 is silence.)  The hook's first notes, alone; then the tape sticks: 3+3+2
    M(89, 1, "F#5/e' F#5/e' E5/e' F#5/e'", 54)
    M(89, 3, "F#5' F#5' E5' F#5' F#5' E5'", 56, to=46)
    # the wall, one blow
    RC(90, 1, 'D3+F#3+B3', .25, 112, gate=.7, drop=6); LC(90, 1, 'B0+B1', .25, 108, gate=.7)
    M(90, 2, "F#5' F#5' F5' F#5' F#5' F5'", 54, to=48)      # the neighbour slips up a semitone: a quarter of the way to E flat minor
    # two blows
    RC(91, 1, 'E3+F#3+C4', .25, 114, gate=.7, drop=6); LC(91, 1, 'C1+C2', .25, 110, gate=.7)
    RC(91, 1.75, 'E3+G3+C4', .25, 116, gate=.7, drop=6); LC(91, 1.75, 'C1+C2', .25, 112, gate=.7)
    M(91, 3, "F#6/s' F#6/s' -/s F#6/s' -/e F#6/e'", 50, to=42)
    # the turn: B minor and E flat minor share this one note, and the card swings round it a semitone and a finger at a time, on the knocks of
    # the pipe: B-Bb, D-Eb, and the bass B-Bb; then the cadence of the new key (B major seventh, B flat with the pin as its raised fifth)
    M(92, 1, 'F#5/h F#5/h', 52, to=48)
    for bar, beat, p, d, v in ((92, 1, 'D5', 2.75, 40), (92, 1, 'B4', 1.5, 40), (92, 2.5, 'Bb4', 2.5, 44), (92, 3.75, 'Eb5', 1.25, 46),
                               (93, 1, 'Bb4', 2.75, 40), (93, 1, 'Eb5', 2, 38), (93, 3, 'D5', 2, 44), (93, 3.75, 'Ab4', 1.25, 42)):
        SC.put('inn', 'R', bar, beat, p, d, v, 1)
    L(92, 1, 'F#3/w', 38); B(92, 1, 'B2/3.25 Bb2/.75', 42)
    M(93, 1, 'F#5/h F#5/h', 50, to=46)
    B(93, 1, 'B1/q. Bb1/2.5', 43); L(93, 1.75, 'F#3+Bb3/.75', 37); L(93, 4.25, 'F#3+Bb3/.75', 36)
    # and the pin starts to tremble: eighths, triplets, sixteenths, sextuplets
    B(94, 1, 'Eb1/w', 46)
    L(94, 1.5, 'Bb2/e F#3/e Bb3/e Eb4/e Bb3/e F#3/e Bb2/e', 40, to=60)
    M(94, 1, 'F#5/e F#5/e F#5/t F#5/t F#5/t', 46, to=54)
    M(94, 3, 'F#5/s F#5/s F#5/s F#5/s F#5/s F#5/s F#5/s F#5/s', 58, to=78)
    SC.pedal(89, '')
    SC.pedals([(92, 1), (92, 2.5), (92, 3.75), (92, 4.25), (93, 1), (93, 2.5), (93, 3), (93, 3.75)], (94, 1))
    SC.pedal(94, '1')


# ---------------------------------------------------------------------------------------- 95-108  the guitar solo
def sweep(bar, beat, right, left, v, up=False, top=8):
    """A 32nd-note sweep across both hands, each hand in one position: right then left (down), or left then right (up).  The first
    note carries the riff."""
    r, l = right.split(), left.split()
    order = [('L', p) for p in l] + [('R', p) for p in r] if up else [('R', p) for p in r] + [('L', p) for p in l]
    for i, (h, p) in enumerate(order):
        lead = i == 0
        SC.put('mel' if lead else ('inn' if h == 'R' else 'mid'), h, bar, beat + i * .125, p, .125 if not lead else .25,
               v + top if lead else v - 12 - (i % 2) * 2)


def riffsolo():
    SC.section = 'riffsolo'
    # The riff in E flat minor, every note of it the head of a 32nd sweep through both hands (19.5 notes a second, three or two
    # to a hand); bar 1 of each pair falls, the bass strikes first
    LC(95, 1, 'Eb1+Eb2', .5, 82)
    M(95, 1, 'Eb5/s!', 72); I(95, 1.25, 'Bb4 F#4', 62)
    sweep(95, 1.75, 'E5 B4 G#4', 'E4 B3 G#3', 72)
    sweep(95, 2.5, 'B5 F#5', 'D#4 B3', 76)
    sweep(95, 3, 'Bb5 F5 D5', 'Bb4 F4 D4', 78)
    sweep(95, 3.75, 'F#5 C#5', 'Bb3 F#3', 78)
    M(95, 4.25, 'E5!', 78); I(95, 4.5, 'B4 G#4', 68)
    LC(96, 1, 'Eb1+Eb2', .5, 86)
    M(96, 1, 'Eb5/s!', 80); I(96, 1.25, 'Bb4 F#4', 68)
    sweep(96, 1.75, 'E5 B4', 'G#3 E3', 80)
    sweep(96, 2.25, 'Ab5 Eb5 B4', 'Ab4 Eb4 B3', 82)
    sweep(96, 3, 'F#5 C#5', 'Bb3 F#3', 84)
    sweep(96, 3.5, 'E5 B4 G#4', 'E4 B3 G#3', 86)
    M(96, 4.25, 'D5!', 88); I(96, 4.5, 'F5 Bb5', 76)
    # an octave up, the sweeps twice as deep
    LC(97, 1, 'Eb1+Eb2', .5, 96)
    M(97, 1, 'Eb6/s!', 92); I(97, 1.25, 'Bb5 F#5', 78)
    sweep(97, 1.75, 'E6 B5 G#5', 'E4 B3 G#3', 92)
    sweep(97, 2.5, 'B6 F#6', 'D#5 B4', 94)
    sweep(97, 3, 'Bb6 F6 D6', 'Bb4 F4 D4', 96)
    sweep(97, 3.75, 'F#6 C#6', 'Bb4 F#4', 96)
    M(97, 4.25, 'E6!', 96); I(97, 4.5, 'B5 G#5', 84)
    # turned over: the riff falls into the bass and the sweeps go up from it
    sweep(98, 1, 'F#4 Bb4 Eb5', 'Eb2 Bb2 Eb3', 98, up=True)
    sweep(98, 1.75, 'G#4 E5', 'E2 B2', 98, up=True)
    sweep(98, 2.25, 'B4 Eb5 Ab5', 'Ab2 Eb3 Ab3', 100, up=True)
    sweep(98, 3, 'Bb4 F#5', 'F#2 C#3', 100, up=True)
    sweep(98, 3.5, 'G#4 B4 E5', 'E2 B2 E3', 102, up=True)
    sweep(98, 4.25, 'F4 Bb4 D5', 'D2 Bb2 D3', 104, up=True)
    # sixteenths in both hands: the right one climbs in a zigzag of octave frames and gets to every new top a sixteenth early, the left one rolls
    # under it over three octaves
    B(99, 1, 'G#1! D#2 G#2 B2 D#3 F#3 G#3 B3 D#4! B3 G#3 F#3 D#3 B2 G#2 D#2', 84, to=90)
    M(99, 1, 'D#4 B4 G#4 D#5! F#4 D#5 B4 F#5! G#4 F#5 D#5 G#5! B4 G#5 F#5 B5!', 90, to=98)
    B(100, 1, 'E2! B2 E3 G#3 B3 G#3 E3 B2 Bb1! F2 Bb2 D3 Ab3 D3 Bb2 F2', 84, to=92)
    M(100, 1, 'E5 B5 G#5 E6! G#5 E6 B5 G#6! F5 D6 Bb5 F6! Bb5 F6 D6 Bb6!', 97, to=108)
    # fortissimo tremolo, two bars with the tune itself on top (the little finger on the octave, thumb and index on a third below): the
    # guitar picks the release melody; the bass and the drums hit 3+3+2 in octaves
    def tremolo(bar, beat, third, top, slots, v, lead=True):
        """`slots` sextuplet sixteenths: top, third, top, third ...; an odd last slot is left out, so that the next note can start on top."""
        for i in range(slots // 2 * 2):
            b, bt = SC.place(SC.abs(bar, beat) + i / 6)
            if i % 2 == 0:
                SC.put('mel' if lead else 'inn', 'R', b, bt, top, 1 / 6, v - (0 if i == 0 else 8))
            else:
                for p in third.split('+'):
                    SC.put('inn', 'R', b, bt, p, 1 / 6, v - 30)
    for b, bt, third, top, slots, v in ((101, 1, 'F#5+Bb5', 'Eb6', 9, 116), (101, 2.5, 'Eb5+F#5', 'Bb5', 3, 108), (101, 3, 'Bb5+C#6', 'F#6', 6, 116),
                                        (101, 4, 'Bb5+C#6', 'Ab6', 3, 112), (101, 4.5, 'Bb5+C#6', 'F6', 9, 118), (102, 2, 'F5+Bb5', 'C#6', 3, 108),
                                        (102, 2.5, 'Bb5+C#6', 'F6', 3, 112), (102, 3, 'C#6+F6', 'Ab6', 6, 120), (102, 4, 'Bb5+C#6', 'F#6', 3, 112),
                                        (102, 4.5, 'C#6+F6', 'Ab6', 3, 122), (103, 1, 'B5+E6', 'Ab6', 6, 116)):
        tremolo(b, bt, third, top, slots, v)
    for b, bt, c, v in ((101, 1, 'Eb1+Eb2', 104), (101, 1.75, 'Bb1+Bb2', 90), (101, 2.5, 'Eb2+Eb3', 94), (101, 3, 'F#1+F#2', 104), (101, 3.75, 'C#2+C#3', 90),
                        (101, 4.5, 'F#2+F#3', 94), (102, 1, 'Bb1+Bb2', 104), (102, 1.75, 'F2+F3', 90), (102, 2.5, 'Bb2+Bb3', 94), (102, 3, 'C#2+C#3', 104),
                        (102, 3.75, 'Ab2+Ab3', 90), (102, 4.25, 'F2+F3', 92), (102, 4.75, 'C#2+C#3', 94)):
        LC(b, bt, c, .5, v)
    # then the tune falls three octaves into the left hand, and the tremolo stays above it like feedback
    for b, bt, third, top, slots in ((103, 2, 'Ab5+B5', 'Ab6', 6), (103, 3, 'Ab5+B5', 'Ab6', 6), (103, 4, 'Ab5+B5', 'Ab6', 6),
                                     (104, 1, 'B5+Eb6', 'B6', 6), (104, 2, 'B5+Eb6', 'B6', 6), (104, 3, 'Bb5+D6', 'Bb6', 6), (104, 4, 'Bb5+D6', 'Bb6', 6)):
        tremolo(b, bt, third, top, slots, 98, lead=False)
    for b, bt, c, d, v in ((103, 1, 'Ab2+Ab3', .5, 112), (103, 1.5, 'E2+E3', .5, 104), (103, 2, 'F#2+F#3', .5, 114), (103, 2.5, 'E2+E3', 1, 122), (103, 3.5, 'Eb2+Eb3', 1, 118),
                           (103, 4.5, 'F#2+F#3', 1, 120), (104, 1.5, 'Eb2+Eb3', .5, 114), (104, 2, 'E2+E3', .5, 116), (104, 2.5, 'F2+F3', .5, 122),
                           (104, 3, 'Bb1+Bb2', .5, 112), (104, 3.5, 'D2+D3', .5, 120), (104, 4, 'F2+F3', .5, 114), (104, 4.5, 'Bb2+Bb3', .5, 122)):
        LM(b, bt, c, d, v, drop=6)
    # strumming: whole chords in 32nds from the bottom of the left hand to the top of the right, on the knocks; what the top strings sing is the
    # hook, round the same pin (F# F# F F# ...), then a fourth higher: the shout of what the next section will whisper
    def strum(bar, beat, low, high, v, down=False):
        l, r = low.split(), high.split()
        seq = [('L', p) for p in l] + [('R', p) for p in r]
        if down:
            seq = seq[::-1]
        for i, (h, p) in enumerate(seq):
            last = p == r[-1]
            SC.put('mel' if last else ('low' if p == l[0] else ('inn' if h == 'R' else 'mid')), h, bar, beat + i * .125, p,
                   .5 if last or p == l[0] else .25, v + (12 if last else 2 if i == 0 else -18))
    strum(105, 1, 'Eb2 Bb2 Eb3', 'F#4 Bb4 F#5', 102)
    strum(105, 1.75, 'Eb2 Bb2 Eb3', 'F#4 Bb4 F#5', 102)
    strum(105, 2.5, 'Eb2 Bb2', 'Bb4 F5', 100)
    strum(105, 3, 'Eb2 Bb2 F#3', 'Bb4 Eb5 F#5', 104)
    strum(105, 3.75, 'Eb3 Bb3', 'Eb5 Bb5', 104, down=True)
    strum(105, 4.25, 'E2 B2 E3', 'E5 G#5 B5', 104)
    strum(106, 1, 'E2 B2 E3', 'B4 E5 B5', 104)
    strum(106, 1.75, 'E2 B2 G#3', 'B4 E5 B5', 104)
    strum(106, 2.5, 'E2 B2', 'E5 A#5', 102)
    strum(106, 3, 'E2 B2 G#3', 'E5 G#5 B5', 106)
    strum(106, 3.75, 'E3 B3', 'G#5 E6', 108, down=True)
    strum(106, 4.25, 'Eb2 Bb2 Eb3', 'F#5 Bb5 Eb6', 104)
    # the strumming slows down as it is written (32nds, sextuplets, sixteenths, eighths) and the wrist lets go
    B(107, 1, 'Eb2/x Bb2/x F#3/x', 88); I(107, 1.5, 'Eb5/x F#5/x', 80); M(107, 1 + 5 / 6, 'Bb5/x+q', 94)
    B(107, 3, 'E2/x B2/x E3/x', 76); I(107, 3.5, 'B4/x E5/x', 68); M(107, 3 + 5 / 6, 'G#5/x+q', 80)
    B(108, 1, 'Bb1/s F2/s Bb2/s D3/s', 64); I(108, 2, 'F#4/s Ab4/s', 54); M(108, 2.5, 'D5/e', 60)
    L(108, 3, 'Ab3/e D3/e Bb2/e F2/e', 44, to=36)
    for b in (95, 97):
        SC.pedal(b, ' '.join('%g' % k for k in KNOCK))
    for b in (96, 98):
        SC.pedal(b, ' '.join('%g' % k for k in KNOCK_B))
    SC.pedal(99, '1 3'); SC.pedal(100, '1 3')
    for b in (101, 102, 103, 104):
        SC.pedal(b, '1 3')
    SC.pedal(105, '1 3'); SC.pedal(106, '1 3'); SC.pedal(107, '1 3'); SC.pedal(108, '1 3')


# ---------------------------------------------------------------------------------------- 109-116  the quiet chorus
def quiet():
    SC.section = 'quiet'
    # The hook round the same pin in E flat minor; for the first time the opening's stitch melody goes with it, in the tenor, shared by
    # the thumbs.  Slow broken tenths below.  The third leap is a major seventh: F natural, a semitone short once more.
    top = curve((108, 4.5, 58), (109, 4.5, 64), (110, 3.5, 56), (111, 4.5, 68), (112, 3.5, 58), (113, 1, 62), (113, 4.5, 80), (114, 3.5, 60), (114, 4.5, 56))
    sing_piano((108, 4.5), (115, 1), (12,), top)
    I(109, 1, 'F#4/q.', 44); L(109, 2.5, 'D#4/e', 44); I(109, 3, 'A#4/q G#4/e', 46); L(109, 4.5, 'F#4/e', 44)
    B(109, 1, 'B1/q', 44); L(109, 1.5, 'F#2/e D#3/e', 36); L(109, 3, 'B2/e F#3/e D#3/e', 36)
    I(110, 2, 'D5/e'.replace('D5', 'D#5'), 40); L(110, 2.5, 'D#4/e', 44); I(110, 3, 'B4/q A#4/e', 46); L(110, 4.5, 'G#4/e', 44)
    B(110, 1, 'G#1/q', 44); L(110, 1.5, 'D#2/e B2/e', 36); L(110, 3, 'F#3/e D#3/e B2/e', 36)
    I(111, 1, 'G#4/q', 42); L(111, 2.5, 'E4/e', 46); I(111, 3, 'D#5/q C#5/e', 48); L(111, 4.5, 'B3/e', 46)
    B(111, 1, 'E2/q', 46); L(111, 1.5, 'B2/e G#3/e', 38); L(111, 3, 'D#3/e G#3/e B3/e'.replace('B3', 'E3'), 38)
    I(112, 1.5, 'B4/e A#5/e G#5/q C#5/q', 46)
    B(112, 1, 'C#2/q', 46); L(112, 1.5, 'G#2/e F#3/e B3/e F3/e G#3/e C#4/e', 38)
    I(113, 1, 'D5/q A#4/e C#5/e D5/e -/e A#4/q'.replace('C#5', 'D5'), 46, to=54)
    B(113, 1, 'Bb1/q', 48); L(113, 1.5, 'F2/e D3/e Ab3/e F#3/s Ab3/s D4/s Ab3/s F#3/s Bb3/s D4/s F#4/s', 40, to=54)
    I(114, 1, 'Bb5/q -/e F#5/e -/e F5/e Eb5/e C#5/e', 48, to=40)
    B(114, 1, 'F#2/q', 52); L(114, 1.25, 'C#3/s Ab3/s C#4/s Bb3/s Ab3/s F#3/s C#3/s F3/e C#4/e Bb3/e', 48, to=36)
    # one voice left; the bass slips by a semitone, E flat to D, and the pin starts to pull again
    I(115, 1.5, 'F5/e Eb5/e F#4/e C#5/e Bb4/e F#4/e F4/e'.replace('F4/e', 'Eb4/e'), 40, to=36)
    B(115, 1, 'Eb2/h', 44); L(115, 1.5, 'Bb2/e F#3/e C#4/e Bb3/e F#3/e Bb2/q', 36)
    B(116, 1, 'D2/q', 48); L(116, 1.5, 'A#2/s D3/s F#3/s A#3/s F#3/s', 42, to=60)
    B(116, 3, 'D1+D2/e', 76); L(116, 3.5, 'A#2/s D3/s F#3/s A#3/s', 66, to=80)
    M(116, 1, 'F#4/e F#4/e', 50, to=56); I(116, 2, 'A#4/s D5/s F#5/s D5/s', 56, to=66)
    M(116, 3, 'F#5/s A#5/s D6/s F#6/s A#6/s D7/s', 84, to=108)
    for b in (109, 110, 111, 112, 113, 114, 115):
        SC.pedal(b, '1 3')
    SC.pedal(116, '1 3')


# ---------------------------------------------------------------------------------------- 117-132  the last chorus
def last():
    SC.section = 'last'
    # Right hand: the hook in full octave chords.  Left hand: from the bass, which sinks from G to the lowest B of the piano, up to block chords
    # whose top notes are the opening's stitch melody; the leaps widen bar by bar as the bass goes down.
    RC(116, 4.5, 'F#5+B5+D6+F#6', 1.0, 120, drop=32)
    top = curve((117, 2, 116), (117, 4.5, 122), (118, 3.5, 112), (119, 2, 116), (119, 4.5, 123), (120, 3.5, 113), (121, 2, 117), (121, 4.5, 127))
    def rh(bar, beat, chord, d):
        RC(bar, beat, chord, d, top(SC.abs(bar, beat)), drop=34)
    rh(117, 2, 'F#5+D6+F#6', .5); rh(117, 2.5, 'F#5+B5+F#6', .5); rh(117, 3, 'E5+B5+E6', .5); rh(117, 3.5, 'F#5+B5+D6+F#6', 1); rh(117, 4.5, 'B5+D6+G6+B6', 1.5)
    rh(118, 2, 'A5+D6+A6', .5); rh(118, 2.5, 'G5+B5+D6+G6', 1); rh(118, 3.5, 'E5+G5+B5+E6', 1); rh(118, 4.5, 'F#5+C6+E6+F#6', 1.5)
    rh(119, 2, 'F#5+C6+F#6', .5); rh(119, 2.5, 'F#5+B5+F#6', .5); rh(119, 3, 'G5+B5+E6+G6', .5); rh(119, 3.5, 'F#5+B5+E6+F#6', 1); rh(119, 4.5, 'D6+G6+A6+D7', 1.5)
    rh(120, 2, 'C#6+G6+C#7', .5); rh(120, 2.5, 'B5+E6+G6+B6', 1); rh(120, 3.5, 'E5+A5+C#6+E6', 1); rh(120, 4.5, 'F#5+A#5+C#6+F#6', 1.5)
    rh(121, 2, 'F#5+C#6+F#6', .5); rh(121, 2.5, 'F#5+A#5+F#6', .5); rh(121, 3, 'A#5+C#6+E6+A#6', .5); rh(121, 3.5, 'C#6+E6+A#6+C#7', 1)
    I(117, 1, 'B5+D6/e', 72); I(118, 1, 'D6+G6/e', 72); I(119, 1, 'C6+E6/e', 72); I(120, 1, 'E6+G6/e', 72); I(121, 1, 'C#6+E6/e', 74)
    I(117, 4, 'B5+D6/e', 70); I(118, 3, 'B5+D6/e', 70); I(119, 4, 'B5+E6/e', 70); I(120, 3, 'E6+G6/e', 70); I(121, 4, 'E6+A#6/e', 76)
    def lh(bar, items, v=92):
        for bt, c in items:
            low = pitch_of(c.split('+')[-1]) < 56
            if low:
                LC(bar, bt, c, .45, v + 4, gate=1)
            else:
                ps = c.split('+')
                for p in ps:
                    SC.put('mid', 'L', bar, bt, p, .45, v - (4 if p == ps[-1] else 24), 1)
    lh(117, [(1, 'G1+G2'), (1.5, 'G3+B3+D4'), (2, 'G2+D3'), (2.5, 'D3+G3+B3'), (3, 'B3+D4+F#4'), (3.5, 'G2+G3'), (4, 'G3+B3+E4'), (4.5, 'F#3+B3+D4')])
    lh(118, [(1, 'E2+E3'), (1.5, 'G3+B3+D4'), (2, 'E2+B2'), (2.5, 'E3+G3+B3'), (3, 'B3+D4+G4'), (3.5, 'E2+E3'), (4, 'G3+D4+F#4'), (4.5, 'G3+B3+E4')])
    lh(119, [(1, 'C2+C3'), (1.5, 'G3+C4+E4'), (2, 'C2+G2'), (2.5, 'E3+G3+C4'), (3, 'G3+C4+E4'), (3.5, 'C2+C3'), (4, 'E3+F#3+C4'), (4.5, 'E3+B3+D4')])
    lh(120, [(1, 'A1+A2'), (1.5, 'G3+C#4+E4'), (2, 'G3+C#4+F#4'), (2.5, 'G3+C#4+E4'), (3, 'A2+E3'), (3.5, 'E3+A3+C#4'), (4, 'A1+A2'), (4.5, 'E2+A2')])
    lh(121, [(1, 'F#1+F#2'), (1.5, 'E3+A#3+C#4'), (2, 'E3+A#3+C#4'), (2.5, 'F#3+A#3+D4'), (3, 'F#3+A#3+E4'), (3.5, 'F#2+C#3'), (4, 'E3+A#3+C#4'), (4.5, 'F#1+F#2')], v=96)
    # the octave: F sharp at last, over D major; the note is kept alive as a tremolo
    RC(121, 4.5, 'F#6+A6+D7+F#7', .5, 124, drop=34)
    for i in range(9):
        SC.T('mel', 'R', 122, 1 + i / 6, ('F#6' if i % 2 else 'F#7') + '/x', 118 - i * 2)
    SC.T('mel', 'R', 122, 2.5, 'E6+E7/e', 118)
    SC.T('mel', 'R', 122, 3, 'D6+D7/e', 114)
    RC(122, 3.5, 'A5+D6+F#6+A6', 1, 114, drop=32); RC(122, 4.5, 'B5+D6+F#6+B6', 1.0, 120, drop=32)
    I(122, 4, 'D6+F#6/e', 74)
    lh(122, [(1, 'D1+D2'), (1.5, 'A2+D3'), (2, 'F#3+A3+D4'), (2.5, 'A3+D4+E4'), (3, 'D2+A2'), (3.5, 'F#3+A3+D4'), (4, 'F#3+A3+C#4'), (4.5, 'D2+A2')], v=98)
    # the bottom of the piano; and under the pedal, suddenly almost nothing: the needle goes on alone, both hands sewing towards each other
    LC(123, 1, 'B0+B1', 1, 112, drop=2)
    L(123, 2, 'F#2/s B2/s D3/s F#3/s B3/s C#4/s D4/s F#4/s D4/s B3/s F#3/s D3/s', 44, to=60)
    M(123, 1.5, 'F#6 D6 C#6 B5 F#5 D5 C#5 B4 F#5 B5 C#6 D6 F#6 D6'.replace('F#5 B5 C#6 D6 F#6 D6', 'D5 F#5 B5 C#6 D6 C#6'), 64, to=86)
    lh(124, [(1, 'G1+G2'), (1.5, 'D3+G3+B3'), (2, 'G2+D3'), (2.5, 'D3+G3+B3')], v=86)
    lh(124, [(3, 'F#1+F#2'), (3.5, 'C#3+E3+A#3'), (4, 'F#2+C#3'), (4.5, 'E3+F#3+A#3')], v=99)
    M(124, 1, 'B5! G5 E5 D5 B4 G4 E4 G4', 86, to=100)
    top2 = curve((124, 3, 108), (124, 4.5, 121), (125, 3, 121), (126, 3, 123), (127, 1, 123), (127, 4.5, 118), (128, 3.5, 114), (128, 4.5, 118))
    def rm(bar, beat, chord, d, drop=34):
        RC(bar, beat, chord, d, top2(SC.abs(bar, beat)), drop=drop)
    rm(124, 3, 'F#4+A#4+F#5', .5); rm(124, 3.5, 'G4+A#4+C#5+G5', .5); rm(124, 4, 'A#4+C#5+E5+A#5', .5); rm(124, 4.5, 'B4+D5+F#5+B5', 1)
    # the release: hammered chords, the hands striking in turn on every sixteenth
    rm(125, 2.5, 'F#4+B4+D5+F#5', .5); rm(125, 3, 'D5+F#5+A5+D6', .5); rm(125, 4, 'E5+A5+E6', .5); rm(125, 4.5, 'C#5+F#5+A5+C#6', 1)
    I(125, 1.5, 'B4+D5+F#5/s', 76); I(125, 2, 'A4+C#5+E5/s', 78); I(125, 3.5, 'D5+F#5+A5/s', 78)
    rm(126, 2.5, 'A4+C#5+F#5+A5', .5); rm(126, 3, 'E5+A5+C#6+E6', .5); rm(126, 4, 'D5+A5+D6', .5); rm(126, 4.5, 'E5+G5+C6+E6', 1)
    I(126, 1.5, 'C#5+F#5+A5/s', 76); I(126, 2, 'B4+E5+G5/s', 78); I(126, 3.5, 'E5+A5+C#6/s', 78)
    rm(127, 2.5, 'D5+G5+D6', .5); rm(127, 3, 'C5+E5+G5+C6', .5); rm(127, 4, 'B4+E5+G5+B5', .5); rm(127, 4.5, 'D5+G5+B5+D6', 1)
    I(127, 1.5, 'E5+G5+C6/s', 76); I(127, 2, 'D5+F#5+B5/s', 78); I(127, 3.5, 'C5+E5+G5/s', 78)
    rm(128, 2, 'B4+D5+G5+B5', .5); rm(128, 2.5, 'C#5+E5+A#5+C#6', .5); rm(128, 3.5, 'A#4+C#5+E5+A#5', .5); rm(128, 4.5, 'B4+D5+F#5+B5', 1)
    I(128, 1.5, 'D5+G5+B5/s', 76); I(128, 3, 'C#5+E5+A#5/s', 80); I(128, 4, 'A#4+C#5+E5/s', 80)
    for bar, roots in ((125, 'B1 B1 F#2 B1 D2 D2 A2 E2'), (126, 'F#2 F#1 C#2 F#2 A2 A1 E2 B1'), (127, 'C2 C2 G2 D2 E2 E1 B1 F#1'), (128, 'G1 G1 D2 G1 F#1 F#1 C#2 A#1')):
        for bt, p in zip((1, 1.75, 2.25, 2.75, 3, 3.75, 4.25, 4.75), roots.split()):
            k = pitch_of(p)
            SC.put('low', 'L', bar, bt, k, .25, 100 if bt in (1, 3) else 90, .9)
            SC.put('mid', 'L', bar, bt, k + 12, .25, 86 if bt in (1, 3) else 76, .9)
    # the last wave: the voice goes up to the top of the piano, the bass down to the bottom; C major with the pin on top of it
    top3 = curve((128, 4.5, 120), (129, 3, 124), (130, 2.5, 116), (130, 4.5, 127), (131, 4.5, 127), (132, 2, 120), (132, 4, 116))
    def rt(bar, beat, chord, d):
        RC(bar, beat, chord, d, top3(SC.abs(bar, beat)), drop=34)
    I(129, 1, 'F#5 B5 D6 F#6 D6 B5', 72, to=78)
    rt(129, 2.5, 'D6+F#6+B6+D7', .5); rt(129, 3, 'F#6+B6+D7+F#7', .5); I(129, 3.5, 'D7 B6', 80); rt(129, 4, 'E6+B6+E7', .5); rt(129, 4.5, 'D6+G6+B6+D7', .5)
    I(130, 1, 'G6 D6 B5 G5 B5 D6', 72, to=78)
    rt(130, 2.5, 'B5+D6+G6+B6', .5); rt(130, 3, 'D6+F#6+A6+D7', .5); rt(130, 3.5, 'E6+A6+E7', .5); I(130, 4, 'A6 F#6', 82); rt(130, 4.5, 'F#6+C7+E7+F#7', .5)
    for i in range(14):
        SC.T('mel' if i % 2 == 0 else 'inn', 'R', 131, 1 + i / 6, ('F#7' if i % 2 == 0 else 'F#6+B6') + '/x', (122 if i % 2 == 0 else 84) - i)
    rt(131, 3.5, 'E6+G6+C7+E7', .5); rt(131, 4, 'D6+F#6+B6+D7', .5); rt(131, 4.5, 'F#6+A#6+C#7+F#7', .5)
    I(132, 1, 'C#7 A#6 F#6 E6', 84)
    rt(132, 2, 'E6+A#6+E7', .5); rt(132, 2.5, 'C#6+E6+A#6+C#7', .5); rt(132, 3, 'A#5+C#6+E6+A#6', .5); rt(132, 3.5, 'C#6+E6+C#7', .5); rt(132, 4, 'A#5+E6+A#6', 1)
    # the left hand rolls 3+3+2 twice a bar, the first chorus's rhythm at double speed, a bass note at the head of every group
    w = (108, 90, 86, 106, 90, 86)
    roll(129, [(1, 'B1+B2 F#3 D4'), (1.75, 'F#2 D3 B3'), (2.5, 'B2 D3'), (3, 'G1+G2 D3 B3'), (3.75, 'D2 B2 F#3'), (4.5, 'G2 B2')], 74, heads=w)
    roll(130, [(1, 'E1+E2 B2 G3'), (1.75, 'B1 G2 D3'), (2.5, 'E2 G2'), (3, 'D1+D2 A2 F#3'), (3.75, 'A1 F#2 D3'), (4.5, 'D2 F#2')], 74, heads=w)
    roll(131, [(1, 'C1+C2 G2 E3'), (1.75, 'G1 E2 C3'), (2.5, 'C2 G2'), (3, 'C1+C2 G2 E3'), (3.75, 'G1 E2 B2'), (4.5, 'C2 G2')], 76, heads=(114, 94, 90, 110, 94, 90))
    roll(132, [(1, 'F#1+F#2 C#3 A#3'), (1.75, 'C#2 A#2 E3'), (2.5, 'F#2 C#3')], 78, heads=(114, 94, 92))
    LC(132, 3, 'F#1+F#2', .25, 112); LC(132, 3.5, 'E1+E2', .25, 110); LC(132, 4, 'C#1+C#2', .25, 112); LC(132, 4.5, 'A#0+A#1', .25, 114)
    for b in (117, 118, 119):
        SC.pedal(b, '1 2 3.5')
    SC.pedal(120, '1 3'); SC.pedal(121, '1 2 3.5'); SC.pedal(122, '1 3'); SC.pedal(123, '1'); SC.pedal(124, '1 3')
    for b in (125, 126, 127, 128):
        SC.pedal(b, '1 2 3 4')
    for b in (129, 130, 131, 132):
        SC.pedal(b, '1 3')


# ---------------------------------------------------------------------------------------- 133-136  the fall
def ending():
    SC.section = 'ending'
    RC(133, 1, 'B5+D6+F#6+B6', .5, 114, drop=20); LC(133, 1, 'B0+B1', .5, 112, drop=2)
    # the whole chain of thirds in one breath, three times round, from the top of the piano to its lowest B
    chain = 'G6 E6 C6 A5 F#5 D5 B4 G4 E4 C4 A3 F#3 D3 B2 G2 E2 C2 A1 F#1 D1'.split()
    at = 4 / 3
    for i, p in enumerate(chain):
        h = 'L' if i >= 15 or 6 <= i <= 8 else 'R'
        SC.T('mel' if h == 'R' else 'low', h, 133, at, p + '/x', 106 + i // 2)
        at += 1 / 6
    LC(134, 1, 'B0+B1', .25, 124, drop=2); RC(134, 1, 'B2+D3+F#3+B3', .25, 122, drop=6)
    LC(134, 1.75, 'B0+B1', .25, 118, drop=2); RC(134, 1.75, 'B2+D3+F#3+B3', .25, 116, drop=6)
    LC(134, 2.5, 'B0+B1', .25, 124, drop=2); RC(134, 2.5, 'B2+D3+F#3+B3', .25, 124, drop=6)
    # silence.  The pin.  The pipe knocks on it, three plus three, and stops in the middle of its figure
    M(136, 1, "F#5/e.", 60); M(136, 1.75, "F#5/e.", 56); M(136, 2.5, 'F#5/h+e', 52, gate=1)
    SC.pedal(133, '1-1.3 1.36-4.9')
    SC.pedal(136, '1-1.6 1.75-2.35 2.5-4.95')
# ==================================================================================================== running it
#   python compose.py              writes song.json and playability.json
#   python compose.py basic        writes basic_sheet.json: the voice over plain bass and triads (reviewed before the piano writing)
#   python compose.py audit [n]    the two-hand check in full
#   python compose.py grid a z     bars a..z as text
import json  # noqa: E402
from pathlib import Path  # noqa: E402

FOLDER = Path(__file__).resolve().parent
SECTION_FUNCS = [f for f in ('intro', 'wall', 'riff', 'verse1', 'pre1', 'chorus1', 'interlude', 'verse2', 'pre2', 'chorus2',
                             'breakdown', 'riffsolo', 'quiet', 'last', 'ending') if f in globals()]

# Time.  The opening's eighth is the band's quarter (73 = 146 / 2); inside that the player breathes: (bar, beat), quarters a minute there,
# and at the next point; a point's third value starts a new line (a jump).
TIME = [
    (1, 1, 60, 60), (1, 3, 60, 66), (1, 6, 72), (2, 2, 74), (3, 1, 75), (3, 3, 79), (3, 4.5, 74), (4, 2, 71), (4, 4.5, 67), (5, 1.5, 70), (5, 4, 77), (6, 1, 75),
    (6, 3, 70), (6, 4.5, 64), (7, 2, 67), (7, 4.5, 71), (8, 1, 73),
    # the band: strict in the wall and the riff
    (9, 1, 73, 146), (13, 1, 146), (13, 3, 142), (14, 1, 142, 146), (18, 1, 146), (20, 1, 148), (21, 1, 148, 146), (21, 2.5, 146, 138),
    # verse 1: one person again; every line pushes to its highest note and lets go
    (22, 1, 132, 139), (22, 4.5, 146), (23, 2, 146), (23, 4.5, 138), (24, 1.75, 140), (24, 4.5, 147), (25, 2, 145), (25, 4.5, 134),
    (26, 1, 137, 141), (26, 4.5, 148), (27, 3.5, 140), (28, 1.75, 143), (28, 3, 149), (29, 2, 146), (29, 4.5, 139),
    (30, 1, 139, 143), (31, 1, 147), (32, 2.5, 151), (33, 2.5, 149), (33, 4.5, 138),
    (34, 1, 138, 141), (35, 1, 143), (36, 1, 144), (36, 4.5, 140), (37, 2, 142), (39, 1, 147), (40, 3, 151), (41, 1, 148), (41, 4.5, 134),
    (42, 1, 138, 144), (43, 1, 146), (46, 1, 147), (48, 1, 148), (48, 4.5, 151), (49, 3, 147), (49, 4.5, 140),
    (50, 1, 144, 147), (51, 1, 149), (53, 1, 147), (54, 1, 148), (55, 3, 152), (56, 3, 148), (57, 1, 145), (57, 4.5, 136),
    (58, 1, 138, 147), (61, 3, 148), (61, 3.5, 146, 136),
    (62, 1, 132, 140), (62, 4.5, 147), (63, 2, 146), (63, 4.5, 139), (64, 1.75, 142), (64, 3, 148), (65, 2, 146), (65, 4.5, 138),
    (66, 1, 141), (67, 2, 149), (68, 2, 152), (69, 2, 149), (69, 4.5, 140),
    (70, 1, 141, 146), (72, 1, 148), (74, 4.5, 153), (75, 1.5, 148), (75, 4.5, 138),
    (76, 1, 141, 146), (78, 1, 148), (80, 1, 150), (81, 4.5, 151), (83, 1, 149), (83, 4.5, 142), (84, 1, 146, 151), (87, 1, 154),
    (88, 1, 154, 146), (92, 1, 146, 106), (92, 4, 102), (93, 4, 98), (94, 1, 98, 108), (94, 3, 122),
    (95, 1, 144, 146), (97, 1, 148), (99, 1, 147), (100, 3, 149), (100, 4.5, 139), (101, 1, 141, 143), (103, 1, 144), (104, 1, 146), (104, 4.5, 140),
    (105, 1, 142, 147), (107, 1, 142), (107, 3, 130), (108, 1, 116), (108, 3, 102), (108, 4.5, 94),
    (109, 1, 97), (109, 3, 103), (109, 4.5, 97), (110, 2, 101), (110, 4.5, 95), (111, 1, 99), (111, 3, 105), (111, 4.5, 98), (112, 2, 102), (112, 4.5, 95),
    (113, 1, 100), (113, 3, 108), (113, 4.5, 99), (114, 2, 100), (114, 4.5, 92), (115, 3, 90), (116, 1, 96), (116, 3, 122),
    (117, 1, 144), (119, 1, 147), (120, 4.5, 149), (121, 4, 144), (121, 4.5, 132), (122, 1, 136), (122, 3, 146), (122, 4.5, 140),
    (123, 1, 140, 132), (123, 2, 141), (124, 1, 150), (124, 4.5, 141), (125, 1, 145, 150), (128, 1, 152), (128, 4.5, 145),
    (129, 1, 147, 151), (131, 1, 148), (132, 1, 142), (132, 4.5, 124), (133, 1, 124, 138), (133, 4, 152), (134, 1, 146, 146), (135, 1, 146, 73),
    (136, 1, 72), (136, 4, 66),
]

LEAPS = [(42, 4, .05), (44, 4, .06), (46, 4, .07), (55, 4, .05), (76, 4, .05), (78, 4, .06), (80, 4, .08), (86, 4, .05),
         (111, 4, .06), (113, 4, .1), (116, 4, .08), (117, 1, .07), (117, 4, .06), (119, 4, .08), (120, 1, .07), (121, 1, .07), (121, 4, .07), (129, 2.5, .05), (130, 4, .08)]


def _tempo():
    pts = []
    for p in TIME:
        a = SC.abs(p[0], p[1])
        pts.append((a, p[2], p[3] if len(p) > 3 else p[2]))
    out = []
    for (a, _, va), (z, vz, _) in zip(pts, pts[1:]):
        n = 1 if abs(vz - va) < .5 or z - a < 1e-6 else max(1, int(round((z - a) / .5)))
        if z - a < 1e-6:
            continue
        for i in range(n):
            out.append([round(a + (z - a) * i / n, 6), round(va + (vz - va) * (i + .5) / n, 2)])
    out.append([round(pts[-1][0], 6), pts[-1][2]])
    # the hand waits a moment before a leap: the eighth before it is a little longer
    for bar, beat, less in LEAPS:
        a = SC.abs(bar, beat)
        now = [t for b, t in out if b <= a + 1e-6][-1]
        after = [t for b, t in out if b <= a + .5 + 1e-6][-1]
        out = [x for x in out if not a - 1e-6 <= x[0] < a + .5 - 1e-6] + [[round(a, 6), round(now * (1 - less), 2)]]
        if not any(abs(x[0] - a - .5) < 1e-6 for x in out):
            out.append([round(a + .5, 6), after])
        out.sort()
    slim = []
    for b, t in out:
        if not slim or abs(slim[-1][1] - t) > .4:
            slim.append([b, t])
    return slim


TEMPO = _tempo()
PHRASES = [(1, 1), (1, 3), (2, 2.5), (3, 2.5), (5, 1.5), (7, 2), (9, 1), (14, 1), (18, 1), (22, 1.75), (24, 1.75), (26, 1.75), (28, 1.75), (30, 1.75), (32, 2),
           (33, 4.5), (35, 2.5), (36, 2.5), (37, 2), (38, 2.5), (39, 2), (40, 2), (41, 3), (41, 4.5), (44, 2), (46, 2), (48, 2), (49, 3), (50, 2.5), (51, 2.5),
           (52, 2.5), (54, 2.5), (55, 2.5), (56, 3), (57, 2), (58, 1), (60, 1), (62, 1.75), (64, 1.75), (66, 1.75), (68, 2), (69, 4.5), (71, 2.5), (72, 2),
           (73, 2), (74, 2), (75, 1.5), (75, 4.5), (78, 2), (80, 2), (82, 1.5), (83, 3), (84, 2.5), (85, 2.5), (86, 2.5), (89, 1), (92, 1), (95, 1), (97, 1),
           (99, 1), (101, 1), (102, 2), (103, 2), (105, 1), (106, 1), (107, 1), (108, 4.5), (111, 2), (113, 2), (116, 1), (116, 4.5), (119, 2), (121, 2),
           (123, 1.5), (124, 3), (125, 2.5), (126, 2.5), (127, 2.5), (129, 2.5), (131, 3.5), (133, 1), (134, 1), (136, 1)]
KNOWN = {'basic', 'audit', 'grid'}
AHEAD = {'intro': 10, 'verse1': 8, 'pre1': 4, 'verse2': 6, 'breakdown': 4, 'quiet': 12}  # ms the singing finger falls before the others
TIGHT = {'wall', 'riff', 'chorus1', 'interlude', 'pre2', 'chorus2', 'riffsolo', 'last', 'ending'}  # sections in which one hand keeps one pulse
SWEEPS = (95, 107)   # bars in which both hands share one running figure: one pulse for the two of them, and nobody leads
TREMOLO = [((101, 1), (103, 2)), ((131, 1), (131, 3.4))]  # a tune inside a tremolo: no lead either
ROLLED = {(121, 4.5): 9}  # chords spread upwards on purpose: (bar, beat), ms from note to note; the top note stays on the beat


# The balance, by touch alone (all parts take one gain): factors on the written velocities, bar by bar, for the tune and for everything else,
# joined by straight lines from the middle of one bar to the middle of the next inside a section.  Found from the stems of each round.
TUNE = {1: 1.16, 2: 1.16, 3: 1.16, 4: 1.2, 5: 1.16, 6: 1.18, 7: 1.24, 9: 1.2, 10: 1.18, 11: 1.06, 22: 1.12, 23: 1.12, 24: 1.12, 25: 1.14, 26: 1.12, 27: 1.12, 28: 1.1, 29: 1.13,
        30: 1.08, 31: 1.05, 32: 1.02, 33: 1.03, 34: 1.03, 35: 1.04, 36: 1.08, 37: 1.13, 38: 1.13, 39: 1.09, 40: 1.03, 58: 1.04, 59: 1.02, 60: 1.05, 61: 1.03, 62: 1.05, 63: 1.07, 64: 1.06,
        65: 1.09, 66: 1.07, 67: 1.07, 69: 1.03, 70: 1.03, 71: 1.04, 72: 1.05, 73: 1.06, 74: 1.03, 82: 1.06, 83: 1.04, 89: 1.1, 90: 1.08, 91: 1.1,
        92: 1.24, 93: 1.24, 94: 1.05, 109: 1.17, 110: 1.19, 111: 1.17, 112: 1.18, 113: 1.14, 114: 1.17}
REST = {1: 1.11, 2: 1.09, 3: 1.03, 4: 0.96, 5: 1.01, 6: 1.03, 7: 1.03, 8: 1.05, 9: 0.94, 10: 0.94, 11: 0.96, 15: 0.97, 16: 0.94, 17: 0.99, 20: 0.94,
        21: 0.88, 22: 1.02, 25: 0.97, 26: 0.99, 27: 0.97, 28: 0.93, 29: 0.89, 30: 0.9, 31: 0.82, 32: 0.9, 33: 0.82, 36: 0.96, 37: 0.87, 38: 0.87,
        39: 0.76, 40: 0.76, 41: 0.78, 42: 0.96, 43: 0.89, 44: 0.96, 45: 0.92, 46: 0.97, 47: 0.93, 48: 0.99, 49: 0.98, 50: 0.87, 51: 0.85, 52: 0.81,
        53: 0.88, 54: 0.88, 55: 0.86, 56: 0.79, 57: 0.82, 58: 0.85, 59: 0.9, 60: 0.92, 61: 0.97, 63: 0.98, 65: 0.98, 66: 0.94, 67: 0.98, 68: 0.96, 69: 0.85,
        70: 0.97, 71: 0.93, 72: 0.89, 73: 0.85, 74: 0.8, 75: 0.73, 76: 0.98, 77: 0.96, 78: 0.92, 79: 0.9, 80: 0.92, 81: 0.88, 82: 0.87, 83: 0.93,
        84: 0.83, 85: 0.82, 86: 0.71, 87: 0.75, 88: 0.88, 90: 0.96, 91: 0.87, 92: 0.8, 93: 0.84, 94: 0.88, 95: 0.92, 96: 0.91, 97: 0.92, 98: 0.85,
        99: 0.96, 101: 0.95, 102: 0.9, 103: 0.96, 104: 0.97, 105: 0.81, 106: 0.85, 107: 0.75, 108: 0.86, 109: 1.04, 110: 1.03, 111: 1.03, 112: 1.01,
        113: 0.97, 114: 0.97, 115: 0.98, 116: 0.92, 117: 0.91, 118: 0.84, 119: 0.84, 120: 0.81, 121: 0.9, 122: 0.96, 123: 0.95, 124: 0.93, 125: 0.9,
        126: 0.93, 127: 0.89, 128: 0.85, 129: 0.79, 130: 0.79, 131: 0.83, 132: 0.75}


# the bass drum's side of the choruses: the lowest voice struck harder than the filling, bars from, to, factor
BASS = [(42, 57, 1.17), (76, 85, 1.15), (86, 86, 1.17), (87, 87, 1.15), (117, 122, 1.12), (124, 132, 1.12)]


def _factor(table, at):
    b, bt = SC.place(at)
    s = next(i for i, (_, first, n) in enumerate(SECTIONS) if first <= b < first + n)
    first, n = SECTIONS[s][1:]
    mid = lambda k: SC.start[k] + SC.len[k] / 2
    k = b if at >= mid(b) else b - 1
    lo, hi = max(first, min(first + n - 1, k)), max(first, min(first + n - 1, k + 1))
    if lo == hi:
        return table.get(lo, 1.0)
    x = (at - mid(lo)) / (mid(hi) - mid(lo))
    return table.get(lo, 1.0) * (1 - x) + table.get(hi, 1.0) * x


SUNG = ('intro', 'verse1', 'pre1', 'chorus1', 'verse2', 'pre2', 'chorus2', 'quiet', 'last')


def _near(points, at, width):
    """The mean of (beat, value) points round `at`, weighted by a triangle `width` beats wide on each side."""
    s = w = 0.0
    for a, v in points:
        k = 1 - abs(a - at) / width
        if k > 0:
            s, w = s + k * v, w + k
    return s / w if w else None


def _breathe():
    """The other voices are played, not printed: where somebody sings they swell and fall with the tune (half as much as it does), and
    each running figure leans towards the top of its own line."""
    from bisect import bisect_left, bisect_right
    tune = {}
    for e in SC.ev:
        if e['part'] == 'mel':
            tune[e['at']] = max(tune.get(e['at'], 0), e['v'])
    out = []
    lines = {}
    for e in sorted(SC.ev, key=lambda e: e['at']):
        if e['part'] in ('mid', 'inn'):
            lines.setdefault((e['part'], e['sec']), []).append((e['at'], e['p']))
    for name_, first, n in SECTIONS:
        a, z = SC.start[first], SC.start[first] + sum(SC.len[b] for b in range(first, first + n))
        here = sorted((t, v) for t, v in tune.items() if a - 1e-6 <= t < z - 1e-6)
        mean = sum(v for _, v in here) / len(here) if here else 0
        for e in SC.ev:
            if e['part'] == 'mel' or not a - 1e-6 <= e['at'] < z - 1e-6:
                continue
            k, lean = 1.0, 0.0
            if name_ in SUNG and here:
                m = _near(here, e['at'], 2.0)
                if m:
                    k = max(.93, min(1.07, (m / mean) ** .5))
            line = lines.get((e['part'], e['sec'])) if e['part'] in ('mid', 'inn') else None
            if line and name_ not in ('wall', 'ending', 'breakdown'):
                i, j = bisect_left(line, (e['at'] - 1, 0)), bisect_right(line, (e['at'] + 1, 999))
                centre = _near(line[i:j], e['at'], 1.0)
                lean = max(-6, min(6, (.5 if e['part'] == 'mid' else .3) * (e['p'] - centre)))
            out.append((e, e['v'] * k + lean))
    for e, v in out:
        e['v'] = v


def build():
    for f in SECTION_FUNCS:
        globals()[f]()
    _breathe()
    for e in SC.ev:
        k = _factor(TUNE if e['part'] == 'mel' else REST, e['at'])
        if e['part'] == 'low':
            k *= next((x for a, z, x in BASS if a <= SC.place(e['at'])[0] <= z), 1.0)
        e['v'] = int(round(max(1, min(127, e['v'] * k))))
    dropped = SC.tidy()
    SC.let_go(TEMPO)
    return dropped


def basic_sheet():
    """The song on two staves: what is sung (or the riff), a bass note and a plain triad for each chord."""
    from musiclib.builder import Song
    from musiclib import harmony as H
    song = Song(TITLE + ' (basic sheet)', bars=BARS, tempo=TEMPO, meter=FIRST_METER, tail_seconds=4, meters=METER_CHANGES, performance={'version': 2}, config=CONFIG)
    for ident, first, n in SECTIONS:
        song.section(ident, n, intent=INTENT[ident])
    voice = song.part('voice', 'melody', 'piano_salamander 0:0')
    bass = song.part('bass', 'bass', 'piano_salamander 0:0')
    triads = song.part('triads', 'harmony', 'piano_salamander 0:0')
    changes = [(SC.abs(b, bt), b, bt, s) for b, bt, s in CHORDS]
    for i, (at, b, bt, s) in enumerate(changes):
        song.harmony(b, bt, s)
        end = changes[i + 1][0] if i + 1 < len(changes) else SC.total
        c = H.parse(s)
        low = 36 + (c['bass'] - 0) % 12
        d = min(end - at, SC.start[b] + SC.len[b] - at)
        bass.note(b, bt, low, d, velocity=70)
        steps = sorted((p - c['root']) % 12 for p in c['pcs'])
        third = next((x for x in steps if x in (3, 4, 5, 2)), 7)
        fifth = next((x for x in steps if x in (7, 6, 8)), 7)
        seventh = next((x for x in steps if x in (10, 11, 9)), 0)
        for x in sorted({third, fifth, seventh}):
            p = 48 + (c['root'] + x) % 12
            triads.note(b, bt, p, d, velocity=56)
    for b, bt, p, d, _ in VOICE:
        voice.note(b, bt, p, min(d, SC.total - SC.abs(b, bt)), velocity=88)
    for bar in (9, 11, 12, 14, 16, 18, 58, 60):
        for i, (k, p) in enumerate(zip(KNOCK, RIFF_A)):
            voice.note(bar, k, pitch_of(p + '4'), (KNOCK + [5])[i + 1] - k, velocity=92)
    for bar in (10, 15, 19, 59):
        for i, (k, p) in enumerate(zip(KNOCK_B, RIFF_B)):
            voice.note(bar, k, pitch_of(p + '4'), (KNOCK_B + [5])[i + 1] - k, velocity=92)
    song.project['plan'] = {'identity': 'the song itself, before the piano writing'}
    song.project['association'] = ASSOCIATION
    return song.save(FOLDER / 'basic_sheet.json')


METER_CHANGES = []
for _b, _m in sorted(METERS.items()):
    METER_CHANGES += ([(_b, _m)] if _b > 1 else []) + [(_b + 1, (4, 4))]
FIRST_METER = METERS.get(1, (4, 4))

INTENT = {
    'intro': 'the voice and a piano alone: the stitch melody in octaves with the pin tapped inside, steady eighths below, the bass sinking by thirds',
    'wall': 'the band falls in: thick low chords in both hands on the pipe\'s knocks, then octave leaps, one hand at a time',
    'riff': 'the riff of two semitone pairs; ends struck once and gone (forte to pianissimo)',
    'verse1': 'the pinched melody over a muted guitar, then strings, then the drums; it reaches F natural and never the pin',
    'pre1': 'half time; the hands start far apart and are squeezed together until both land on the pin',
    'chorus1': 'the hook hangs on F sharp while the bass sinks by thirds; second half: the voice lets go, the roots rise by thirds',
    'interlude': 'the riff in the left hand\'s octaves; cut, and small again',
    'verse2': 'the tune in the tenor, the needle above it',
    'pre2': 'the drum roll in broken octaves; the hands fly apart',
    'chorus2': 'the hook an octave higher over long waves; the climb is cut off a semitone short of the octave',
    'breakdown': 'the hook stutters, single blows of the wall answer; the chord turns round the pin into E flat minor',
    'riffsolo': 'the guitar solo: 32nd sweeps through both hands, arpeggios, a tremolo that carries the tune on top and then drops it into the left hand, strumming',
    'quiet': 'the hook as one line in E flat minor round the same pin; the leap is a major seventh, a semitone short',
    'last': 'the octave at last: octave chords over a leaping left hand whose top notes are the opening melody; the bass goes down to the lowest B',
    'ending': 'the whole chain of thirds falls through the keyboard; cut; silence; the pin alone, knocked, broken off in mid-figure',
}

ASSOCIATION = {
    'source': 'draw', 'seed': 2770845395,
    'words': ['sushi', 'scorch', 'whale', 'pivot', 'curry', 'tusk', 'thumbtack', 'radiator', 'sink', 'pufferfish', 'pinch', 'embroider'],
    'count': 12, 'list_words': 1000, 'list_sha256': '775bc710dc88fe8e1626a75c6ea4fdc48420e6cfc9f3dd1bfa740e9af2caa727',
    'whole': ('A rented room over a closed sushi shop, a winter night. On the wall a postcard of a whale hangs on one thumbtack; when the radiator heats, '
              'the draught turns the card round that one point. A pot of curry has scorched and stands in the sink. The pipe knocks all night, never '
              'evenly. On the table lies a half-embroidered narwhal, the needle still in the cloth, the tusk one stitch short. In the window '
              'below, a pufferfish lantern swells. Whoever pinned the card has not come back. At the end the pin holds and the whale falls; '
              'only the pin is left on the wall.'),
    'gives': [
        {'level': 'harmony', 'what': 'the thumbtack is one note, F sharp, in every chord of the chorus while the whale, the bass, sinks by thirds '
                                     '(G E C A F# D B): the pin is 7, 9, #11, 13, root, third, fifth', 'where': 'intro, chorus1, chorus2, last'},
        {'level': 'melody', 'what': 'the pufferfish: the hook\'s leaps swell from a fourth to a sixth, a seventh and, only in the last chorus, the octave; '
                                    'the pinch: the verse melody is held a semitone short of the pin', 'where': 'choruses, verses'},
        {'level': 'rhythm', 'what': 'the radiator pipe knocks 3+3+2+3+2+3 sixteenths: the wall, the riff, the verse voice, the opening\'s and the '
                                    'ending\'s single notes', 'where': 'wall, riff, verses, interlude, riffsolo, intro bar 8, ending'},
        {'level': 'key', 'what': 'the card pivots round its pin: B minor turns into E flat minor, the two minor chords that share only this note', 'where': 'bars 92-116'},
        {'level': 'form', 'what': 'the sushi knife cuts the second chorus off a semitone short; the whale falls at the end and the pin stays', 'where': 'bars 87-88, 133-136'},
        {'level': 'counterpoint', 'what': 'the embroidery: the opening\'s stitch melody comes back as the tenor of the last chorus, sewn into the hook', 'where': 'last'},
    ],
}

PLAN = {
    'identity': ('One note, F sharp, stays where it is and everything heavy hangs on it: the hook starts from it and is pulled back to it while the bass sinks '
                 'under it by thirds. The voice is always a semitone short of its octave until the last chorus.'),
    'high_point': {'section': 'last', 'means': ('the octave the song has been refused twice (F sharp above F sharp, at the top of the piano) over D major; octave chords, a leaping '
                                                'left hand with the opening melody inside, the bass down to the lowest B')},
    'sections': [
        {'section': 'intro', 'leads': 'mel', 'feel': 'free', 'intensity': .15, 'differs': 'voice and piano alone'},
        {'section': 'wall', 'leads': 'mel', 'dynamics': 'louder', 'register': {'mel': 'lower'}, 'feel': 'grid', 'intensity': .8, 'differs': 'low chords in irregular rhythm, then leaping octaves'},
        {'section': 'riff', 'leads': 'mel', 'register': {'mel': 'higher'}, 'feel': 'grid', 'intensity': .75, 'differs': 'the riff on top, sixteenths below; it ends cut off'},
        {'section': 'verse1', 'leads': 'mel', 'dynamics': 'softer', 'intensity': .35, 'differs': 'one voice, dry eighths; it grows three times'},
        {'section': 'pre1', 'leads': 'mel', 'dynamics': 'louder', 'intensity': .55, 'differs': 'half time, long falling sighs, the hands closing in'},
        {'section': 'chorus1', 'leads': 'mel', 'dynamics': 'louder', 'intensity': .75, 'differs': 'the hook in octaves with a running inner voice'},
        {'section': 'interlude', 'leads': 'mel', 'dynamics': 'louder', 'feel': 'grid', 'intensity': .7, 'differs': 'the riff in the left hand'},
        {'section': 'verse2', 'leads': 'mel', 'dynamics': 'softer', 'intensity': .4, 'differs': 'the tune in the tenor under a sixteenth needle'},
        {'section': 'pre2', 'leads': 'mel', 'dynamics': 'louder', 'intensity': .65, 'differs': 'no half time: a roll in broken octaves'},
        {'section': 'chorus2', 'leads': 'mel', 'dynamics': 'louder', 'intensity': .85, 'differs': 'an octave higher, waves over three octaves'},
        {'section': 'breakdown', 'leads': 'mel', 'dynamics': 'softer', 'feel': 'grid', 'intensity': .3, 'differs': 'fragments and holes'},
        {'section': 'riffsolo', 'leads': 'mel', 'dynamics': 'louder', 'feel': 'grid', 'intensity': .9, 'differs': 'the fastest notes of the piece'},
        {'section': 'quiet', 'leads': 'mel', 'dynamics': 'softer', 'feel': 'free', 'intensity': .2, 'differs': 'one bare line, E flat minor, half the speed'},
        {'section': 'last', 'leads': 'mel', 'dynamics': 'louder', 'intensity': 1.0, 'differs': 'octave chords, leaping left hand, the lowest note'},
        {'section': 'ending', 'leads': 'mel', 'intensity': .6, 'differs': 'the fall, the cut, silence, one note'},
    ],
}

PIANO_EQ = [{'type': 'peak', 'hz': 300, 'db': -2, 'q': 1}, {'type': 'peak', 'hz': 1600, 'db': 1.5, 'q': 1}, {'type': 'peak', 'hz': 4000, 'db': 2.5, 'q': .8}]
MIX = {'chain': 'bus', 'rules': 2, 'target_lufs': -17, 'dynamics': 'wide', 'c80_db': 5}
PARTS = [('mel', 'melody', 'Piano: the voice, or the riff where nobody sings'), ('inn', 'countermelody', 'Piano: the other notes of the right hand (strings, second guitar)'),
         ('mid', 'harmony', 'Piano: the left hand above its bass'), ('low', 'bass', 'Piano: the bass')]
# one pianist: small deviations; the tune a few milliseconds ahead of the rest, as a louder note is
SHAPE = {
    'mel': {'timing_sd': 4, 'short_sd': 2, 'feel': -4, 'vel_pct': 2.5, 'high_loud': 0, 'arch': 0, 'spread': 2, 'lead': 0, 'gate_sd': .02, 'contrast': 0},
    'inn': {'timing_sd': 4.5, 'short_sd': 2.5, 'feel': 2, 'vel_pct': 5, 'high_loud': .05, 'arch': 3, 'spread': 4, 'gate_sd': .03},
    'mid': {'timing_sd': 4.5, 'short_sd': 2.5, 'feel': 2, 'vel_pct': 5, 'high_loud': 0, 'arch': 3, 'spread': 4, 'lead': 0, 'gate_sd': .03, 'contrast': 0},
    'low': {'timing_sd': 4, 'short_sd': 2, 'feel': 0, 'vel_pct': 3, 'arch': 3, 'gate_sd': .02},
}


def _one_pianist(parts):
    """Four parts but two hands.  expression draws the slow drift of every part by itself, so a figure that two parts share would limp
    (a tremolo came out 84 and 52 ms).  Where the band plays, the drift belongs to the hand; each note keeps its own small unevenness."""
    from math import exp
    sec = seconds(TEMPO)
    rows = []
    for p, part in parts.items():
        played = part.track['performance']['notes']
        for n in part.track['notes']:
            b, bt = SC.place(n['on'])
            ident = next(i for i, first, k in SECTIONS if first <= b < first + k)
            both = SWEEPS[0] <= b <= SWEEPS[1]
            rows.append(dict(id=n['id'], part=p, at=sec(n['on']), on=n['on'], pitch=n['pitch'], t=played.get(n['id'], {}).get('timing_ms', 0.0),
                             where=(b, bt), tight=ident in TIGHT, group='both' if both else n['comment'], even=both or any(a <= (b, bt) < z for a, z in TREMOLO),
                             row=played.setdefault(n['id'], {})))
    rows.sort(key=lambda r: r['at'])

    def drift(key):
        out, groups = {}, {}
        for r in rows:
            groups.setdefault(r[key], []).append(r)
        for g in groups.values():
            lo = 0
            for i, r in enumerate(g):
                while r['at'] - g[lo]['at'] > .9:
                    lo += 1
                s = w = 0.0
                for q in g[lo:]:
                    d = q['at'] - r['at']
                    if d > .9:
                        break
                    k = exp(-.5 * (d / .3) ** 2)
                    s, w = s + k * q['t'], w + k
                out[r['id']] = s / w
        return out
    own, hand = drift('part'), drift('group')
    for r in rows:
        if r['tight']:
            lead = 0 if r['even'] else -4 if r['part'] == 'mel' else 1.5
            r['new'] = hand[r['id']] + lead + (.7 if r['even'] else 1.0) * (r['t'] - own[r['id']])
        else:
            r['new'] = r['t']
    for place, step in ROLLED.items():
        chord = sorted((r for r in rows if abs(r['on'] - SC.abs(*place)) < 1e-6), key=lambda r: -r['pitch'])
        for i, r in enumerate(chord):
            r['new'] = chord[0]['new'] - i * step
    for r in rows:
        if r['on'] > 0:
            r['row']['timing_ms'] = round(max(-95, min(95, r['new'])), 3)


def write():
    from musiclib.builder import Song
    from musiclib import blocks, expression
    dropped = build()
    song = Song('圖釘上的鯨 (Whale on a Pin)', bars=BARS, tempo=TEMPO, meter=FIRST_METER, tail_seconds=1.2, meters=METER_CHANGES, performance={'version': 2}, config=CONFIG)
    for ident, first, n in SECTIONS:
        song.section(ident, n, intent=INTENT[ident])
    parts = {p: song.part(p, role, 'piano_salamander 0:0', name=nm) for p, role, nm in PARTS}
    for b, bt, s in CHORDS:
        song.harmony(b, bt, s)
    starts = [SC.abs(*p) for p in PHRASES]
    seen = set()
    for e in SC.ev:
        b, bt = SC.place(e['at'])
        ident = f"{e['part']}-{b}-{round((bt - 1) * 48)}-{e['p']}"
        if ident in seen:
            raise ValueError(ident)
        seen.add(ident)
        k = max(i for i, x in enumerate(starts) if x <= e['at'] + 1e-6)
        kw = {'phrase': 'p%02d' % k} if e['part'] == 'mel' else {}
        parts[e['part']].note(b, bt, e['p'], round(e['d'], 6), velocity=e['v'], gate=e['gate'], id=ident, comment=e['hand'], **kw)
    cc = SC.cc64()
    levels = {p: -24.0 for p in parts}
    if (FOLDER / 'levels.json').is_file():
        levels.update(json.loads((FOLDER / 'levels.json').read_text(encoding='utf-8')))
    for p, part in parts.items():
        part.track['performance']['cc'] = [list(x) for x in cc]
        lowest = min(n['pitch'] for n in part.track['notes'])
        part.track['mix'].update({'level_dbfs': levels[p], 'reverb_db': -16, 'space': 'hall', 'pan': 0,
                                  'highpass': max(15, int(440 * 2 ** ((lowest - 69) / 12) / 2)), 'eq': [dict(x) for x in PIANO_EQ]})
        if p != 'mel':
            part.track['mix']['bus'] = 'ensemble'
    song.project['brief'] = ('An original piece for solo piano, two hands on one grand piano: a dark alternative-rock song that exists only as data in compose.py (voice, two guitars, bass, drums, strings, '
                             'glitch effects, piano), transcribed as a concert piece. B minor, the quiet chorus in E flat minor; about 146 quarter notes a minute, the opening at half that.')
    song.project['style'] = {'primary': 'jpop/anime-opening', 'borrow': {'timbre': 'orchestral/romantic', 'mix': 'orchestral/romantic'}}
    song.project['association'] = ASSOCIATION
    song.project['plan'] = PLAN
    song.project['mix'] = MIX
    expression.apply(song.project, SHAPE, seed=blocks.seed(TITLE), drift='time')
    # in the quiet sections the finger that sings falls a little before the others (ms)
    played = parts['mel'].track['performance']['notes']
    for n in parts['mel'].track['notes']:
        ms = AHEAD.get(next(i for i, first, k in SECTIONS if first <= SC.place(n['on'])[0] < first + k), 0)
        if ms and n['on'] > 0:
            row = played.setdefault(n['id'], {})
            row['timing_ms'] = round(row.get('timing_ms', 0) - ms, 3)
    _one_pianist(parts)
    if (FOLDER / 'decisions.md').is_file():
        song.decisions_from(FOLDER / 'decisions.md')
    out = song.save(FOLDER / 'song.json')
    a = audit(SC, TEMPO)
    (FOLDER / 'playability.json').write_text(json.dumps(a, indent=1, ensure_ascii=False), encoding='utf-8')
    print({k: len(v) for k, v in a.items()}, 'doubles merged', len(dropped), 'notes', len(SC.ev))
    print(out)


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'grid':
        build()
        print(SC.grid(int(sys.argv[2]), int(sys.argv[3])))
    elif cmd == 'audit':
        dropped = build()
        for k, v in audit(SC, TEMPO).items():
            print(k, len(v))
            for x in v[:int(sys.argv[2]) if len(sys.argv) > 2 else 14]:
                print('   ', x)
        print('dropped doubles', len(dropped), dropped[:20])
        print('notes', len(SC.ev))
    elif cmd == 'basic':
        print(basic_sheet())
    else:
        write()
