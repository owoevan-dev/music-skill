"""The composition script of this piece.  It writes song.json beside it: python compose.py

One piano, two hands, three parts of one instrument: `melody` (whoever plays it), `right` and `left` (what else each
hand plays).  Every note's id ends in the hand that plays it (_R or _L).  The notation below: tokens "pitch+pitch:beats"
with flags  '  staccato   _  held over   >  accent   ^  strong accent   ~  rolled from the bottom   *-5  softer by 5
=  every note of the chord belongs to the melody;  |  asserts a bar line;  r  is a rest.
Bars are counted inside each section from 1; a beat is a quarter note; C4 is 60."""
import os
import sys

HERE = {os.path.normcase(os.path.realpath(d)) for d in (os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.realpath(__file__)))}
sys.path[:] = [p for p in sys.path if os.path.normcase(os.path.realpath(p or os.curdir)) not in HERE]
import json  # noqa: E402
import math  # noqa: E402
import re  # noqa: E402
from fractions import Fraction as Fr  # noqa: E402
from pathlib import Path  # noqa: E402

# Edited for this repository: the skill's scripts are found from this file's place, or on PYTHONPATH, and MUSIC_SKILL_CONFIG names the configuration
# with the sound banks (the agent's own lines named folders of the machine it ran on). The piano is the Salamander (the agent had the
# Steinway), each of its parts at the level that keeps its loudness.
SKILL = next((p for d in Path(__file__).resolve().parents for p in (d / 'skills' / 'music-production' / 'scripts', d / 'music-production' / 'scripts') if p.is_dir()), None)
if SKILL:
    sys.path.insert(0, str(SKILL))
CONFIG = os.environ.get('MUSIC_SKILL_CONFIG')
from musiclib import blocks, expression  # noqa: E402
from musiclib.builder import Song, name, pitch_of  # noqa: E402

FOLDER = Path(__file__).resolve().parent
TITLE = '蒲公英敲響十二點 The Dandelion Strikes Twelve (Waltz Fantasy)'

# ------------------------------------------------------------------ the imagined source (never rendered): its tune
SOURCE = {
    'head': 'F#4:1 C#5:4 A4:.5 F#4:.5 C5:3',          # up a fifth, down the triad, up a tritone
    'head a semitone up': 'G4:1 D5:4 B4:.5 G4:.5 C#5:3',
    'middle': 'G#5:1 C#6:3 B5:1 E5:1  E5:1 B5:3 A5:1 C#5:1  D5:1 A5:3 G5:1 E5:.5 B4:.5  C#5:1 F#5:3 E#5:2',
    'tail': 'C#5:1 C#5:1 C#5:1 F#5:1 E5:1 D5:1 C#5:1 B4:.5 A4:.5 G4:1 F#4:3',
    'harmony of the head': 'F#m F#m D7 G G7/F C#7/E#',  # G7 and C#7 share B and F (= E#): one handle, two doors
}

# ------------------------------------------------------------------ sections
FORM = [
    ('intro', 18, 'six strokes of F sharp, six o\'clock: after each an arpeggio of 2, 4, 6, 8, 10 and 12 notes; then the spring is wound'),
    ('theme', 34, 'the tune alone over a broken-tenth waltz bass that leaves the second beat to it'),
    ('var1', 22, 'the tune in octaves with inner chords, a tenor duet in sixths under its long notes; falls by fifths to A'),
    ('mandolin', 24, 'the bazaar, A major: the tune as octave tremolo over plucked bass; the hands trade missing notes'),
    ('circle', 14, 'falling fifths A to B flat, repeated notes against a falling scale in exchange; C major passes by; the pulse turns to 6/8'),
    ('popcorn', 22, '6/8, E flat minor: the tune in leaps, then in running sixteenths, then in the bass'),
    ('fugato', 25, 'the tail as subject, answer and subject, the head as its countersubject; stretto; three speeds at once'),
    ('cadenza', 13, 'the necklace breaks: chromatic run, two closing wedges, one top note over G7 and over C sharp 7'),
    ('harp', 20, 'pp, F sharp major: harp arpeggios, an inner tune, the theme only as far bells; the spring is wound again'),
    ('climax', 33, 'the brilliant waltz: grand chords and runs, three layers, broad octaves, and a full stop on an open G7'),
    ('epilogue', 16, 'twelve strokes of C, midnight: after them 12, 11, 10 ... 1 notes; the tail completed in C major'),
]
START, _b = {}, 1
for _id, _n, _ in FORM:
    START[_id] = _b
    _b += _n
BARS = _b - 1
SIX_EIGHT = (START['circle'] + 12, START['fugato'])  # from the circle's 13th bar to the fugato

NOTES, HARMONY, TEMPO, PEDAL = [], [], [], []
TOK = re.compile(r"(r|[A-G][#b]?\d(?:\+[A-G][#b]?\d)*):([\d./]+)((?:['_>^~=]|\*[+-]?\d+)*)")


def num(s):
    return Fr(s) if '/' in s else Fr(s if not s.startswith('.') else '0' + s)


class Sec:
    """One section: its bars counted from 1, its dynamic line, its balance, its tempo line, harmony and pedal."""

    def __init__(self, ident):
        self.id, self.bar0 = ident, START[ident]
        self.t0 = Fr((self.bar0 - 1) * 3)
        self.bars = dict((i, n) for i, n, _ in FORM)[ident]
        self.dl, self.off, self.dryspans, self.touches, self.lilt = [(self.t0, 64)], {'m': 0, 'r': -14, 'l': -16}, [], [], (0, 0, 0)
        self.offs, self.lead = {}, 8                                    # lead: ms by which the tune's key goes down before the rest

    def t(self, bar, beat=1):
        return self.t0 + (bar - 1) * 3 + (Fr(beat).limit_denominator(960) - 1)

    def place(self, p):
        bar, _, beat = p.partition('/')
        return self.t(int(bar), num(beat) if beat else 1)

    def points(self, text):
        return [(self.place(a), float(b)) for a, b in (x.split(':') for x in text.split())]

    def dyn(self, text):
        self.dl = self.points(text)

    def bal(self, **kw):
        """Balance of the layers under the melody's level: a number, or points as in dyn."""
        for k, x in kw.items():
            self.offs[k] = self.points(x) if isinstance(x, str) else [(self.t0, float(x))]

    def level(self, layer, t):
        lev = lerp(self.dl, t)
        if layer != 'm':
            lev += lerp(self.offs[layer], t) if layer in self.offs else self.off[layer]
        return lev

    def put(self, layer, hand, bar, text, beat=1, v=0):
        t = self.t(bar, beat)
        for tok in text.split():
            if tok == '|':
                if (t - self.t0) % 3 != 0:
                    raise ValueError(f'{self.id} bar {bar}: a bar line at beat {float((t - self.t0) % 3) + 1:g} of bar {int((t - self.t0) // 3) + 1}: {text[:60]}')
                continue
            m = TOK.fullmatch(tok)
            if not m:
                raise ValueError(f'{self.id} bar {bar}: {tok!r}')
            d, flags = num(m[2]), m[3]
            if m[1] != 'r':
                ps = sorted(pitch_of(x) for x in m[1].split('+'))
                dv = v + (7 if '>' in flags else 0) + (12 if '^' in flags else 0) + sum(int(x) for x in re.findall(r'\*([+-]?\d+)', flags))
                gate = 0.5 if "'" in flags else 1.0 if '_' in flags else None
                spread = min(90, 27 * (len(ps) - 1)) if '~' in flags else 0
                for i, p in enumerate(ps):
                    lay, dd = layer, dv
                    if layer == 'm' and len(ps) > 1 and '=' not in flags and p != ps[-1]:
                        if p == ps[-1] - 12:
                            dd = dv - (9 if ps[-1] < 93 else 3)             # above A6 the lower note of an octave carries the tune
                        else:
                            lay = 'r' if hand == 'R' else 'l'
                    ms = -spread * (1 - i / (len(ps) - 1)) if spread else 0
                    NOTES.append(dict(t=t, d=d, p=p, lay=lay, hand=hand, v=self.level(lay, t) + dd, gate=gate, ms=ms, sec=self.id))
            t += d
        if t > self.t0 + self.bars * 3:
            raise ValueError(f'{self.id} bar {bar}: runs past the section')
        return t

    def m(self, bar, text, hand='R', beat=1, v=0):
        return self.put('m', hand, bar, text, beat, v)

    def r(self, bar, text, beat=1, v=0):
        return self.put('r', 'R', bar, text, beat, v)

    def l(self, bar, text, beat=1, v=0):
        return self.put('l', 'L', bar, text, beat, v)

    def run(self, layer, hand, bar, beat, step, names, v=0, last=None, swell=0, arch=0):
        """Even notes `step` beats apart, a swell of `swell` steps from the first to the last, an arch of `arch` steps over them;
        `last`: the last note's length."""
        ps = names.split()
        t = self.t(bar, 1) + (Fr(beat).limit_denominator(960) - 1)
        for i, n in enumerate(ps):
            d = Fr(step).limit_denominator(960)
            dur = Fr(last).limit_denominator(960) if last and i == len(ps) - 1 else d
            NOTES.append(dict(t=t, d=dur, p=pitch_of(n), lay=layer, hand=hand, v=self.level(layer, t) + v + swell * i / max(1, len(ps) - 1) + arch * math.sin(math.pi * i / max(1, len(ps) - 1)), gate=None, ms=0, sec=self.id))
            t += d
        return t

    def h(self, text):
        """Chords, "bar/beat:symbol"; with & before the place the pedal stays down through the change."""
        for x in text.split():
            p, _, s = x.partition(':')
            HARMONY.append((self.place(p.lstrip('&')), s, not p.startswith('&')))

    def tempo(self, text):
        TEMPO.extend(self.points(text))

    def dry(self, a, b):
        """No pedal from place a to place b (b not included)."""
        self.dryspans.append((self.place(a), self.place(b)))

    def touch(self, a, b, hold, every=3):
        """From place a to place b the pedal only touches: down every `every` beats, up again after `hold` beats."""
        self.touches.append((self.place(a), self.place(b), Fr(hold).limit_denominator(48), Fr(every).limit_denominator(48)))

    def pedal(self, text):
        """Extra pedal changes beside those at each chord."""
        PEDAL.extend(self.place(x) for x in text.split())


def lerp(pts, t):
    if t <= pts[0][0]:
        return pts[0][1]
    for (a, x), (b, y) in zip(pts, pts[1:]):
        if t < b:
            return x + (y - x) * float((t - a) / (b - a))
    return pts[-1][1]


S = {i: Sec(i) for i, _, _ in FORM}

# ================================================================== INTRO, 18 bars: six o'clock
s = S['intro']
s.tempo('1:92 2/3:88 3:96 4/3:90 5:98 6/3:90 7:100 8/3:90 9:100 10/3:86 11:98 12:74 12/3:58 13:100 15:132 17:162 17/3.5:168 18:132 18/3.5:92')
s.dyn('1:54 3:54 5:56 7:59 9:62 11:68 12:62 13:52 15:62 17/3:86 18:74 18/3:56')
s.bal(r=-8, l=-7)
s.lead = 12
s.h('1:F#m &2:F#m7 3:F#m &4:Dmaj7/F# 5:D7/F# 7:Gmaj7/F# 9:C#7b9/F# 11:F#madd9 13:C#7b9 18:C#7')
for k, v in zip((1, 3, 5, 7, 9, 11), (4, 5, 6, 7, 8, 10)):          # the strokes
    s.l(k, 'F#1+F#2:1', v=v)
s.m(1, 'F#4:1 C#5:4', beat=2)                                        # 2 notes: the head's first leap
s.l(2, "E4:.5' r:.5 E4:.5'", beat=2, v=-3)
s.l(3, 'C#4:.5', beat=2)                                             # 4
s.r(3, 'A4:.5 F#5:.5', beat=2.5)
s.m(3, 'C#6:3.5', beat=3.5)
s.l(4, "D4:.5' r:.5 D4:.5'", beat=2, v=-3)
s.run('l', 'L', 5, 2, 1 / 3, 'A3 D4')                                # 6
s.run('r', 'R', 5, 2 + 2 / 3, 1 / 3, 'F#4 C5 F#5', swell=3)
s.m(5, 'C6:10/3', beat=2 + 5 / 3)
s.l(6, "C4:.5' r:.5 C4:.5'", beat=2, v=-3)
s.run('l', 'L', 7, 2, .25, 'G3 B3 D4')                               # 8
s.run('r', 'R', 7, 2.75, .25, 'G4 B4 D5 G5', swell=4)
s.m(7, 'D6:13/4', beat=3.75)
s.l(8, "B3:.5' r:.5 B3:.5'", beat=2)
s.run('l', 'L', 9, 2, .2, 'G#3 B3 D4 E#4')                           # 10
s.run('r', 'R', 9, 2.8, .2, 'G#4 B4 D5 E#5 B5', swell=5)
s.m(9, 'C#6:16/5', beat=3.8)
s.l(10, "B3:.5' r:.5 B3:.5'", beat=2)
s.run('l', 'L', 11, 2, 1 / 6, 'F#3 A3 C#4 F#4')                      # 12
s.run('r', 'R', 11, 2 + 4 / 6, 1 / 6, 'G#4 A4 C#5 F#5 G#5 A5 C#6', swell=6)
s.m(11, 'F#6:19/6', beat=2 + 11 / 6, v=3)
s.l(12, "A3:.5' r:.5 A3:.5'", beat=2)
# the spring is wound: a step back, a leap further, each time from a step higher
s.m(13, 'C#4:.5*+4 B3:.5*+2 E#4:.5 D4:.5 C#4:.5 F#4:.5 | E#4:.5 D4:.5 G#4:.5 F#4:.5 E#4:.5 A4:.5')
s.m(15, 'G#4:1/3 F#4:1/3 B4:1/3 A4:1/3 G#4:1/3 C#5:1/3 B4:1/3 A4:1/3 D5:1/3 | C#5:1/3 B4:1/3 E#5:1/3 D5:1/3 C#5:1/3 F#5:1/3 E#5:1/3 D5:1/3 G#5:1/3 | F#5:1/3 E#5:1/3 A5:1/3 G#5:1/3 F#5:1/3 B5:1/3 A5:1/3 G#5:1/3 C#6:1/3')
s.l(13, 'C#2+C#3:3 | B1+B2:3 | G#1+G#2:2 B1+B2:1 | C#2+C#3:1 G#2+G#3:1 B2+B3:1 | C#2+C#3:1 G#2+G#3:1 B2+B3:1')
s.m(18, "C#6:.5' r:.5 C#6:.5' r:.5 C#6:.5' r:.5")                    # three ticks, slower and softer
s.pedal('13/2 13/3 14 14/2 14/3 15 15/2 15/3 16 16/2 16/3 17 17/2 17/3')
s.dry('17/3.6', '19')

# ================================================================== THEME, 34 bars, F sharp minor, p
s = S['theme']
s.tempo('1:158 2:166 7:166 7/3:158 8/3:160 9:166 15:168 16/3:160 17:164 22:166 24:150 24/3:118 25:156 26:164 30:164 30/3:150 31:158 33/2:158 34:150 34/3:158')
s.dyn('1:65 3:63 4:67 6:64 7:57 8:63 9:65 12:72 14:75 15:65 16:71 17:73 19:71 21:69 23:67 24/2:59 25:64 27:65 28:75 30:77 30/3:72 31:59 32:69 33:66 34:59 34/3:71')
s.bal(l=-17)
s.lead = 14
s.h('1:F#m 3:D7 4:G 5:G7/F 6:C#7/E# 7:F#m 8:Bm7 8/3:C#7b9 9:F#m &9/3:F#madd9 10:F#m7/E 11:D7 12:G 13:Em7 14:E7 15:A 16:A/C# 16/2:E/B 16/3:A13 '
    '17:Dmaj7#11 18:E 19:C#m7 20:F#m 21:Bm7 22:G6 23:C#7sus4 24:C#7 25:F#m 26:F#m7/E 27:D7 28:G 29:G7/D 30:C#7 31:F#m/A 32:Bm7 &32/3:Bm6 33:C#7 33/3:C#7b5 34:F#m 34/3:C#7')
s.m(1, "F#4:1 C#5:4 A4:.5 F#4:.5 | C5:2.5 r:.5 | G4:1 D5:4 B4:.5 G4:.5 | C#5:2.5 r:.5 | C#5:.5' r:.5 C#5:.5' r:.5 C#5:.5' r:.5 | F#5:1 E5:1 D5:1 |")
s.m(9, "F#4:1 C#5:4 A4:.5 F#4:.5 | C5:2.5 r:.5 | B4:1 G5:4 E5:.5 B4:.5 | G#5:2.5 r:.5 | E5:.5' r:.5 E5:.5' r:.5 E5:.5' r:.5 | A5:1 G#5:1 F#5:1 |")
s.m(17, 'G#5:1 C#6:3 B5:1 E5:1 | E5:1 B5:3 A5:1 C#5:1 | D5:1 A5:3 G5:1 E5:.5 B4:.5 | C#5:1 F#5:3 E#5:1.5 r:.5 |')
s.m(25, "F#4:1 C#5:4 A4:.5 F#4:.5 | C5:2.5 r:.5 | G4:1 G5:4 D5:.5 B4:.5 | E#5:2.5 r:.5 | C#5:.5' r:.5 C#5:.5' r:.5 C#5:.5' r:.5 | F#5:1 E5:1 D5:1 | C#5:1 B4:.5 A4:.5 G4:1 | F#4:2 C#4+C#5:.5*-4 E#4+E#5:.5")
s.l(1, 'F#2:1 r:.5 C#3:.5 A3:1 | C#3:.5 F#3:.5 A3:1 r:1 | D2:.5 A2:.5 F#3:1 A3:.5 F#3:.5')
s.l(4, 'G2:1 r:.5 D3:.5 B3:1 | F2:.5 D3:.5 B3:1 r:1 | F2:.5 C#3:.5 G#3:1 B3:.5 G#3:.5')
s.l(7, "F#2+C#3:.5' r:2.5 | B2:1 D3+A3:1 C#3+E#3+B3:1")
s.l(9, 'F#2:.5 C#3:.5 A3:1 G#3:1 | E2:.5 C#3:.5 F#3:1 r:1 | D2:.5 A2:.5 F#3:.5 A3:.5 D4:.5 A3:.5')
s.l(12, 'G2:1 r:.5 D3:.5 B3:1 | E2:.5 B2:.5 G3:1 r:1 | E2:.5 B2:.5 E3:1 D3:1')
s.l(15, "A2+E3:.5' r:2.5 | C#3+E3:1 B2+E3:1 A2+G3:1")
s.l(17, 'D2:.5 A2:.5 F#3:.5 A3:.5 D4:.5 A3:.5 | E2:1 B2+G#3:2 | C#2:.5 G#2:.5 E3:.5 G#3:.5 B3:.5 G#3:.5 | F#2:1 C#3+A3:2')
s.l(21, 'B1:.5 F#2:.5 D3:.5 F#3:.5 B3:.5 F#3:.5 | G2:1 D3+B3:2 | C#2:.5 G#2:.5 C#3:.5 F#3:.5 G#3:.5 B3:.5 | r:.5 C#3:.5 G#3+B3:1 r:1')
s.l(25, 'F#2:.5 C#3:.5 A3:.5 C#4:.5 A3:.5 C#3:.5 | E2:.5 C#3:.5 A3:1 r:1 | D2:.5 A2:.5 F#3:.5 A3:.5 F#3:.5 A2:.5')
s.l(28, 'G2:.5 D3:.5 B3:.5 D4:.5 B3:.5 D3:.5 | D2:.5 B2:.5 F3:1 r:1 | C#2:.5 G#2:.5 B2:.5 C#3:.5 G#3:.5 B3:.5')
s.l(31, "A2+F#3:.5' r:2.5 | B2:1 F#3+A3:1 G#3+B3:1 | C#3:1 E#3+B3:2 | F#2:.5 C#3:.5 A3:1 r:1")
s.pedal('32/3 33/2')
for a, b in (('7/1.6', '8'), ('15/1.6', '16'), ('24/2.6', '25'), ('31/1.6', '32')):
    s.dry(a, b)

# ================================================================== VARIATION 1, 22 bars: octaves, inner chords, a tenor duet; f sharp - B - E - A
s = S['var1']
s.tempo('1:164 2:170 8:170 9:172 14:172 14/3:164 15:168 17:168 20:156 21:140 22:116 22/3.5:100')
s.dyn('1:80 4:84 6:80 7:71 8:80 9:82 12:89 14:93 14/3:89 15:78 16:85 17:76 19:70 21:60 22:54')
s.bal(r='1:-20 13/3.9:-20 14:-24 14/3.9:-24 15:-20', l=-19)
s.lilt = (-6, -14, 3)
s.h('1:F#m 2:F#m/A 3:D7 4:G 5:G7/F 6:C#7/E# 7:F#m 8:Bm7 8/3:C#7b9 9:F#m 10:F#m7/E 11:B7 12:E 13:E7/D 14:A/C# 15:A 16:A/C# 16/2:E/B 16/3:A13 17:D 18:D6 19:A/C# 20:Bm7 21:E7sus4 22:E7')
s.m(1, 'F#4+F#5:1 C#5+F#5+A5+C#6:4 A4+A5:.5*-4 F#4+F#5:.5*-4 | C5+F#5+A5+C6:2.5 r:.5 | G4+G5:1 D5+G5+B5+D6:4 B4+B5:.5*-4 G4+G5:.5*-4 | C#5+G#5+B5+C#6:2.5 r:.5 |')
s.m(7, "C#5+C#6:.5' r:.5 C#5+C#6:.5' r:.5 C#5+C#6:.5' r:.5 | F#5+F#6:1 E5+E6:1 D5+D6:1 |")
s.m(9, 'F#4+F#5:1 C#5+F#5+A5+C#6:4 A4+A5:.5*-4 F#4+F#5:.5*-4 | D#5+F#5+A5+D#6:2.5 r:.5 | B4+B5:1 G#5+B5+E6+G#6:4 E5+E6:.5*-4 B4+B5:.5*-4 | A5+C#6+E6+A6:2.5 r:.5 |')
s.m(15, "E5+E6:.5' r:.5 E5+E6:.5' r:.5 E5+E6:.5' r:.5 | A5+A6:1 G#5+G#6:1 F#5+F#6:1 |")
s.l(1, 'F#1+F#2:1 C#3+A3:1 D3+B3:1 | A1+A2:1 E3+C#4:1 C#3+A3:1 | D2+D3:1 F#3+D4:1 C3+A3:1 | G1+G2:1 D3+B3:1 E3+C4:1 | F1+F2:1 F3+D4:1 D3+B3:1 | F1+F2:1 G#3+C#4:1 G#3+B3:1')
s.l(7, "F#1+F#2:1 r:1 F#3+A3:.5' r:.5 | B1+B2:1 D3+F#3+A3:1 C#3+E#3+B3:1")
s.l(9, 'F#2:.5 C#3:.5 A3:.5 F#4:.5 C#4:.5 F#3:.5 | E2:.5 C#3:.5 F#3:.5 A3:.5 r:1 | B1:.5 F#2:.5 B2:.5 F#3:.5 A3:.5 F#3:.5')
s.l(12, 'E2:.5 B2:.5 G#3:.5 E4:.5 B3:.5 E3:.5 | D2:.5 B2:.5 E3:.5 G#3:.5 r:1 | C#2:.5 A2:.5 E3:.5 A3:.5 C#4:.5 A3:.5')
s.l(15, "A1+A2:.5' r:1.5 C#3+E3+A3:.5' r:.5 | C#3+E3+A3:1 B2+E3:1 A2+E3+G3:1")
# the link: the falling line goes from hand to hand and slows
s.m(17, 'E6:.5 D6:.5 C#6:.5 B5:.5 A5:.5 F#5:.5')
s.l(17, 'D2+D3:1 F#3+A3:1 D3+F#3:1')
s.m(18, 'D4:.5 C#4:.5 B3:.5 A3:.5 G#3:.5 F#3:.5', hand='L')
s.r(18, 'F#5+A5+D6:2', v=-4)
s.m(19, 'C#6:.5 B5:.5 A5:.5 G#5:.5 F#5:.5 E5:.5')
s.l(19, 'C#3+E3:1 A3:1 r:1')
s.m(20, 'B3:.5 A3:.5 G#3:.5 F#3:.5 E3:.5 D3:.5', hand='L')
s.r(20, 'D5+F#5+B5:2', v=-5)
s.m(21, 'B5:1 A5:1 E5:1')
s.l(21, 'E2:1 B2+A3:2')
s.m(22, "E5:.5' r:.5 E5:.5' r:.5 E5:.5' r:.5")
s.l(22, "E2+B2:.5' r:.5 G#3+D4:.5' r:1.5")
s.pedal('1/3 4/3')
s.touch('17', '21', 0.6, 1)
s.dry('7/2.5', '8')
s.dry('15/1.6', '16')
s.dry('22', '23')


def trem(s, bar, text, beat=1, v=0, low=None):
    """Quasi mandolino: each token "pitch:beats" as triplet eighths alternating the pitch and its lower octave (or `low`),
    beginning above; the alternation runs on while the pitch stays."""
    t = s.t(bar, beat)
    for tok in text.split():
        if tok == '|':
            if (t - s.t0) % 3 != 0:
                raise ValueError(f'{s.id} bar {bar}: tremolo bar line')
            continue
        n, d = tok.split(':')
        d = num(d)
        if n != 'r':
            hi = pitch_of(n)
            lo = pitch_of(low) if low else hi - 12
            for i in range(int(d * 3)):
                up = i % 2 == 0
                acc = 4 if i == 0 else 0
                NOTES.append(dict(t=t + Fr(i, 3), d=Fr(1, 3), p=hi if up else lo, lay='m', hand='R', v=s.level('m', t + Fr(i, 3)) + v + acc - (0 if up else 7), gate=0.85, ms=0, sec=s.id))
        t += d


# ================================================================== VARIATION 2, 24 bars, A major: quasi mandolino
s = S['mandolin']
s.tempo('1:152 2:157 8:158 16:157 16/3:146 17:155 22:158 24:163')
s.dyn('1:68 4:73 6:68 7:62 8:70 9:67 13:70 15:64 16:58 17:66 20:74 22:70 23:62 24:78')
s.bal(l='1:-12 16/3.9:-12 17:-16', r=-25)
s.h('1:A 3:F7 4:Bb 5:Bb7/Ab 6:E7/G# 7:A 8:A/C# 8/2:E/B 8/3:A13 9:Dmaj7#11 10:E 11:C#m7 12:F#m 13:Bm7 14:G6 15:E7sus4 16:E7 17:A 19:F7 20:Bb 21:Bb7/Ab 22:E7/G# 23:A 24:A7')
trem(s, 1, 'A5:1 E6:2 | E6:2')
s.m(2, 'E6:1/3 C#6:1/3 A5:1/3', beat=3)
trem(s, 3, 'D#6:3 | A#5:1 F6:2 | F6:2')
s.m(5, 'F6:1/3 D6:1/3 A#5:1/3', beat=3)
trem(s, 6, 'E6:3 |')
s.m(7, "E5+E6:.5' r:.5 E5+E6:.5' r:.5 E5+E6:.5' r:.5")
trem(s, 8, 'A6:1 G#6:1 F#6:1 |')
s.l(1, "A2:.5' r:.5 C#4+E4:.5' r:1.5 | E3:.5' r:.5 C#4+E4:.5' r:1.5 | F2:.5' r:.5 A3+C4:.5' r:.5 C4:1/3' A3:1/3' F3:1/3'")
s.l(4, "Bb2:.5' r:.5 D4+F4:.5' r:1.5 | Ab2:.5' r:.5 D4+F4:.5' r:1.5 | G#2:.5' r:.5 B3+D4:.5' r:.5 E4:1/3' D4:1/3' B3:1/3'")
s.l(7, "A2+E3:.5' r:2.5 | C#3+E3:.5' r:.5 B2+E3:.5' r:.5 A2+G3:.5' r:.5")
trem(s, 9, 'G#5:1 C#6:2 | C#6:1 B5:1 E5:1 | E5:1 B5:2 | B5:1 A5:1 C#5:1 | D5:1 A5:2 | A5:1 G5:1')
s.m(14, 'G5:1/3 E5:1/3 B4:1/3', beat=3)
trem(s, 15, 'E5:1 A5:2 | A5:1 G#5:1')
s.m(16, "G#5:.5' r:.5", beat=3)
s.l(9, "D2:.5' A2:.5' F#3:.5' D3:.5' A3:.5' F#3:.5' | E2:.5' r:.5 B2+G#3:1 r:1 | C#2:.5' G#2:.5' E3:.5' B2:.5' G#3:.5' E3:.5' | F#2:.5' r:.5 C#3+A3:1 r:1")
s.l(13, "B1:.5' F#2:.5' D3:.5' B2:.5' F#3:.5' D3:.5' | G2:.5' r:.5 D3+B3:1 r:1 | E2:.5' B2:.5' A3:.5' E3:.5' B3:.5' A3:.5' | E2:.5' r:.5 D3+B3:1 r:1")
# the hands trade: the left has the tune, the right only a shimmer and the notes the cylinder has lost
s.m(17, 'A2+A3:1 C#4+E4:4 C#4:.5 A3:.5 |', hand='L', v=12)
def shimmer(s, bar, names, answer=0):
    for i, n in enumerate(names.split()):
        s.put('r', 'R', bar, n + ':1/3', beat=1 + Fr(i, 3), v=(0 if i % 2 else 2) + (answer if i < 6 else 0))


shimmer(s, 17, 'C#6 A5 C#6 A5 C#6 A5 C#6 A5 C#6')
shimmer(s, 18, 'E6 C#6 E6 C#6 A5 C#6 A5 E5 A5', answer=6)                          # the long note lies still: the right hand answers
trem(s, 19, 'D#6:3 |', v=3)
s.l(19, "F2:.5' r:.5 A3+C4:.5' r:.5 F3:1/3' A3:1/3' C4:1/3'")
s.m(20, 'Bb2+Bb3:1 D4+F4:3', hand='L', v=12)
s.m(21, 'D4:.5 Bb3:.5', hand='L', beat=3, v=12)
s.l(21, "Ab2:.5'", beat=2)
shimmer(s, 20, 'D6 Bb5 D6 Bb5 D6 Bb5 D6 Bb5 D6')
shimmer(s, 21, 'F6 D6 F6 Ab6 F6 D6 Bb5 D6 F6', answer=6)                           # and the second time it climbs over the top
trem(s, 22, 'E6:3 |', v=3)
s.l(22, "G#2:.5' r:.5 B3+D4:.5' r:.5 B3:1/3' D4:1/3' E4:1/3'")
s.m(23, "E5+E6:.5' r:1.5 E5+E6:.5' r:.5")
s.m(23, "E4:.5'", hand='L', beat=2)
trem(s, 24, 'A6:1 G6:1 F#6:1')
s.l(24, "A2+E3:.5' r:.5 A2+G3:.5' r:.5 G3+C#4:.5' r:.5")
s.touch('1', '7', 0.9)                                                # plucked: the pedal only touches the first beat
s.touch('7', '8', 0.5)
s.touch('8', '9', 0.7, 1)
s.touch('9', '16/3', 0.9)
s.dry('16/3', '17')
s.touch('17', '23', 0.9)
s.dry('23', '24')
s.touch('24', '25', 0.7, 1)

# ================================================================== THE CIRCLE, 14 bars: A7 D7 G7 C | F7 Bb7: ticks against the falling scale
s = S['circle']
s.tempo('1:165 7:170 9:168 9/3:160 10:168 12:170 14:172')
s.dyn('1:78 3:83 5:91 7:102 9:100 10:97 12:92 13:86 14:84 14/3.5:82')
s.bal(l='1:-15 6/3.9:-15 7:-22 11/3.9:-22 12:-15', r='1:-25 6/3.9:-25 7:-26')
s.h('1:A7 3:D7 5:G7 7:C 8:C/G 9:F7b9 10:Bb7 12:Bb7b9')
s.run('m', 'R', 1, 1, .5, 'E6 D6 C#6 B5 A5 G5')
s.l(1, "A2+E3:.5' r:.5 G3+C#4:.5' r:.5 G3+C#4:.5' r:.5")
s.run('m', 'L', 2, 1, .5, 'A3 G3 F#3 E3 D3 C#3', v=4)
s.r(2, "C#5+G5+A5:.5' r:.5 C#5+G5+A5:.5' r:.5 C#5+G5+A5:.5' r:.5")
s.run('m', 'R', 3, 1, 1 / 3, 'D6 C6 B5 A5 G5 F#5 E5 D5')
s.run('m', 'L', 3, 3 + 2 / 3, 1 / 3, 'C5')                               # the left hand takes the end of the scale: the right has to reach its chord
s.l(3, "D3+A3:.5' r:.5 F#3+C4:.5' r:.5 F#3+C4:.5' r:.5")
s.run('m', 'L', 4, 1, 1 / 3, 'D4 C4 B3 A3 G3 F#3 E3 D3 C3', v=4)
s.r(4, "F#5+C6+D6:.5' r:.5 F#5+C6+D6:.5' r:.5 F#5+C6+D6:.5' r:.5")
s.run('m', 'R', 5, 1, .25, 'G6 F6 E6 D6 C6 B5 A5 G5 F5 E5')
s.run('m', 'L', 5, 3.5, .25, 'D5 C5')
s.l(5, "G2+D3:.5' r:.5 F3+B3:.5' r:.5 F3+B3:.5' r:.5")
s.run('m', 'L', 6, 1, .25, 'G4 F4 E4 D4 C4 B3 A3 G3 F3 E3 D3 B2', v=4)
s.r(6, "B5+F6+G6:.5' r:.5 B5+F6+G6:.5' r:.5 B5+F6+G6:.5> r:.5")
# noon goes by: the head in C major, and its tritone, now G flat, carries the wheel on
s.m(7, 'C5+C6:1 G5+C6+E6+G6:4 E5+E6:.5*-4 C5+C6:.5*-4 | Gb5+C6+Eb6+Gb6:3 |')
s.l(7, 'C2+C3:1 E3+G3+C4:1 E3+G3+C4:1 | G1+G2:1 E3+G3+C4:1 r:1 | F1+F2:1 A3+Eb4:1*-6 C4+Eb4:1*-6')
s.m(10, 'Bb4+Bb5:1 F5+Bb5+D6+F6:4 D5+D6:.5*-4 Bb4+Bb5:.5*-4')
s.l(10, 'Bb1+Bb2:1 F3+Ab3+D4:1 F3+Ab3+D4:1 | F1+F2:1 F3+Ab3+D4:1 r:1')
# the pulse turns: the same eighths in twos, then in threes
s.m(12, "Cb6:.5> Bb5:.5 Cb6:.5> Bb5:.5 Cb6:.5> Bb5:.5 | Cb6:.5> Bb5:.5 Ab5:.5 Cb6:.5> Bb5:.5 Ab5:.5 | Gb5:.5> F5:.5 D5:.5 F5:.5> D5:.5 Bb4:.5 |")
s.l(12, "Bb1+Bb2:.5' r:.5 Bb1+Bb2:.5' r:.5 Bb1+Bb2:.5' r:.5 | Bb1+Bb2:1 r:.5 Bb1+Bb2:1 r:.5 | Bb2:1 r:.5 D3+Ab3:1 r:.5")
s.touch('1', '7', 0.5)
s.touch('12', '13', 0.6, 1)
s.touch('13', '15', 1, 1.5)

# ================================================================== VARIATION 3, 22 bars, 6/8, E flat minor
s = S['popcorn']
s.tempo('1:172 8:174 16:174 21:174 22:170 22/2.5:158')
s.dyn('1:86 3:94 4:90 6:85 7:77 8:86 9:77 11:85 13:81 15:91 16:98 17:99 20:103 21:99 22:96')
s.bal(r='1:-31 3/3.9:-31 4:-33 5/3.9:-33 6:-31 8/3.9:-31 9:-25 16/3.9:-25 17:-28', l='1:-24 3/3.9:-24 4:-27 5/3.9:-27 6:-24 8/3.9:-24 9:-22')
s.h('1:Ebm 3:B7 4:E 5:E7/D 6:Bb7/D 7:Ebm 8:Abm7 8/2.5:Bb7b9 9:Bmaj7 10:Db6 11:Bbm7 12:Ebm 13:Abm7 14:E 15:Bb7sus4 16:Bb7 17:Ebm 19:B7 20:E 21:E7 22:Bb7')
s.m(1, "Eb5:.5' r:1 Bb5:.5'> r:1 | Bb5:.5' r:1.5 Gb5:.5' Eb5:.5' | A5:.5'> r:1 A5:.5' r:1")
s.r(1, "r:.5 Bb5+Eb6:.5' r:1 Eb6+Gb6:.5' r:.5 | r:.5 Eb6+Gb6:.5' r:2 | r:.5 B5+D#6:.5' r:1 D#6+F#6:.5' r:.5")
s.m(4, "E5:.5' r:1 B5:.5'> r:1 | B5:.5' r:1.5 G#5:.5' E5:.5' | Bb5:.5'> r:1 Bb5:.5' r:1")
s.r(4, "r:.5 B5+E6:.5' r:1 E6+G#6:.5' r:.5 | r:.5 E6+G#6:.5' r:2 | r:.5 D6+F6:.5' r:1 F6+Ab6:.5' r:.5")
s.m(7, "Bb4+Bb5:.5' r:.5 Bb4+Bb5:.5' r:.5 Bb4+Bb5:.5' r:.5 | Eb5+Eb6:1 Db5+Db6:1 Cb5+Cb6:1 |")
s.l(1, "Eb2:.5' r:.5 Gb3+Bb3:.5' Bb2:.5' r:.5 Gb3+Bb3:.5' | Eb2:.5' r:.5 Gb3+Bb3:.5' Bb2:.5' r:1 | B1:.5' r:.5 D#3+A3:.5' F#2:.5' r:.5 D#3+A3:.5'")
s.l(4, "E2:.5' r:.5 G#3+B3:.5' B2:.5' r:.5 E3+G#3:.5' | D2:.5' r:.5 G#3+B3:.5' E2:.5' r:1 | D2:.5' r:.5 F3+Bb3:.5' Bb2:.5' r:.5 F3+Ab3:.5'")
s.l(7, "Eb2:.5' r:.5 Gb3+Bb3:.5' Bb2:.5' r:.5 Gb3+Bb3:.5' | Ab2:.5' r:.5 Cb4+Eb4:.5' Bb2:.5' r:.5 D3+Ab3:.5'")


def beads(s, bar, names, marks):
    """Twelve sixteenths a bar; the places in `marks` carry the tune."""
    ps = names.split()
    assert len(ps) == 12, (bar, len(ps))
    for i, n in enumerate(ps):
        t = s.t(bar) + Fr(i, 4)
        on = i in marks
        NOTES.append(dict(t=t, d=Fr(1, 4), p=pitch_of(n), lay='m' if on else 'r', hand='R', v=s.level('m', t) + (14 if on else -20), gate=None, ms=0, sec=s.id))


beads(s, 9, 'F5 Eb5 F5 Gb5 Ab5 A5 Bb5 A5 Bb5 Cb6 Bb5 Gb5', (0, 6))
beads(s, 10, 'Bb5 Cb6 Bb5 Ab5 F5 G5 Ab5 Bb5 Ab5 F5 Db5 C5', (0, 6, 10))
beads(s, 11, 'Db5 C5 Db5 F5 Eb5 Gb5 Ab5 G5 Ab5 Bb5 Ab5 F5', (0, 6))
beads(s, 12, 'Ab5 Bb5 Ab5 Gb5 Eb5 F5 Gb5 Ab5 Gb5 Eb5 Bb4 A4', (0, 6, 10))
beads(s, 13, 'Cb5 Bb4 Cb5 Eb5 Db5 F5 Gb5 F5 Gb5 Ab5 Gb5 Eb5', (0, 6))
beads(s, 14, 'Gb5 Ab5 Gb5 E5 B4 D#5 E5 F#5 E5 C#5 G#4 A4', (0, 6, 10))
beads(s, 15, 'Bb4 A4 Bb4 C5 Db5 D5 Eb5 D5 Eb5 F5 Eb5 Cb5', (0, 6))
beads(s, 16, 'Eb5 F5 Eb5 D5 Bb4 C5 D5 Eb5 F5 Gb5 Ab5 Bb5', (0, 6))
s.l(9, "B1:1 r:.5 F#3+B3:.5' r:1 | Db2:1 r:.5 F3+Ab3:.5' r:1 | Bb1:1 r:.5 Db3+Ab3:.5' r:1 | Eb2:1 r:.5 Gb3+Bb3:.5' r:.5 Bb2:.5'")
s.l(13, "Ab2:1 r:.5 Eb3+B3:.5' r:1 | E2:1 r:.5 G#3+B3:.5' r:1 | Bb1:1 r:.5 F3+Ab3:.5' r:1 | Bb1:.5' r:.5 F3+Ab3:.5' Bb2:.5' r:.5 D3+Ab3:.5'")
# the tune in the bass, the right hand strikes between
s.m(17, 'Eb2+Eb3:1.5> Bb2+Bb3:3.5> Gb2+Gb3:.5> Eb2+Eb3:.5> | A2+A3:3> | E2+E3:1.5> B2+B3:3.5> G#2+G#3:.5> E2+E3:.5> | Bb1+Bb2:1.5^', hand='L', v=3)
s.r(17, "r:.5 Gb4+Bb4+Eb5:.5' Gb4+Bb4+Eb5:.5' r:.5 Bb4+Eb5+Gb5:.5' Bb4+Eb5+Gb5:.5' | r:2 Eb5+Gb5+Bb5:.5' Eb5+Gb5+Bb5:.5'")
s.run('r', 'R', 18, 1, .25, 'Bb5 A5 Bb5 Gb5 Eb5 D5 Eb5 F5', v=9, arch=4)                          # the long bass note gets an answer, falling
s.r(19, "r:.5 B4+D#5+F#5:.5' B4+D#5+F#5:.5' r:.5 D#5+F#5+B5:.5' D#5+F#5+B5:.5'")
s.r(20, "r:.5 G#4+B4+E5:.5' G#4+B4+E5:.5' r:.5 B4+E5+G#5:.5' B4+E5+G#5:.5' | r:2 G#5+B5+D6:.5' G#5+B5+D6:.5' | D5+F5+Ab5+D6:.5> r:2.5")
s.run('r', 'R', 21, 1, .25, 'E5 D#5 E5 G#5 B5 A#5 B5 C#6', v=9, swell=6)                           # and the second time it climbs
s.touch('1', '8', 0.6, 1.5)
s.touch('8', '9', 0.7, 1)
s.touch('9', '17', 0.5, 1.5)
s.touch('17', '18', 1.25, 1.5)
s.touch('18', '19', 0.5, 1.5)
s.touch('19', '21', 1.25, 1.5)
s.touch('21', '22', 0.5, 1.5)
s.dry('22/1.7', '23')

# ================================================================== FUGATO, 25 bars: subject = the tail, countersubject = the head
s = S['fugato']
s.tempo('1:150 4:158 10:162 17:164 22:168 23/3.5:160 24:150 24/3:128 25:104 25/3.5:72')
s.dyn('1:56 4:62 7:70 10:79 13:86 14:90 16:94 17:83 19:90 22:100 23:103 24:104 25:108')
s.bal(r='1:-9 6/3.9:-9 7:-23 9/3.9:-23 10:-24 25:-24', l='1:-11 9:-11 10:-18 23:-20 25:-21')
s.h('1:Ebm 2:Ebm 2/3:Cbmaj7 3:Bb7 3/3:E7 4:Ebm 5:Bbm 5/3:Ebm7 6:F7 6/3:F7b5 7:Ebm/Bb 8:Ebm 8/3:Abm/Cb 9:Bb7 9/3:E7 10:Ebm 11:Abm 12:Dbm 13:F#m 14:F#m/C# 15:F#m 15/2:A/E 15/3:G/D 16:F#m/C# 16/2:Bm7 16/3:G7 '
    '17:F#m/C# 18:G/C# 19:A/C# 20:Bm/F# 21:F#m7/E 22:D7 23:C#7 24:F#m 24/2:Em/G 24/3:G7 25:C#7')
SUBJ = "Bb4:.5' r:.5 Bb4:.5' r:.5 Bb4:.5' r:.5 | Eb5:1 Db5:1 Cb5:1 | Bb4:1 Ab4:.5 Gb4:.5 Fb4:1 |"
s.m(1, SUBJ)                                                                                     # subject, middle voice
s.m(4, "Eb5:.5' r:.5 Eb5:.5' r:.5 Eb5:.5' r:.5 | Bb5:1 Ab5:1 Gb5:1 | F5:1 Eb5:.5 Db5:.5 Cb5:1 |")  # answer, upper voice
s.l(4, 'Eb4:1 Bb4:4 Gb4:.5 Eb4:.5 | A4:3 |')                                                       # countersubject: the head
s.m(7, "Bb2:.5'*+6 r:.5 Bb2:.5'*+8 r:.5 Bb2:.5'*+6 r:.5 | Eb3:1 Db3:1 Cb3:1 | Bb2:1*+3 Ab2:.5 Gb2:.5 Fb2:1 |", hand='L', v=15)  # subject, bass
s.r(7, 'Bb4:1 Eb5:4 Cb5:.5 Ab4:.5 | D5:3 |')                                                       # countersubject again
s.r(7, 'Gb5:.5 F5:.5 Gb5:.5 Ab5:.5 | Bb5:.5 Ab5:.5 Gb5:.5 F5:.5 Eb5:.5 F5:.5 | Ab5:.5 Gb5:.5 F5:.5 Ab5:.5 Cb6:.5 Ab5:.5 |', beat=2, v=-4)  # the third timer, in eighths
# falling fifths: each hand strikes the next key's ticks while the other walks down
s.m(10, 'Eb5+Eb6:1 Db5+Db6:1 Cb5+Cb6:1 |')
s.l(10, "Eb2+Eb3:1 Gb3+Bb3:.5' r:.5 Gb3+Eb4:.5' r:.5 |")
s.m(11, 'G#2+G#3:1= F#2+F#3:1= E2+E3:1= |', hand='L')
s.r(11, "G#4+B4+D#5+G#5:.5' r:.5 G#4+B4+D#5+G#5:.5' r:.5 G#4+B4+D#5+G#5:.5' r:.5 |")
s.m(12, 'C#5+C#6:1 B4+B5:1 A4+A5:1 |')
s.l(12, "C#2+C#3:.5' r:.5 C#2+C#3:.5' r:.5 C#2+C#3:.5' r:.5 |")
s.m(13, "C#5+F#5+A5+C#6:.5' r:.5 C#5+F#5+A5+C#6:.5' r:.5 C#5+F#5+A5+C#6:.5' r:.5 | F#5+F#6:1 E5+E6:1 D5+D6:1 | C#5+C#6:1 B4+B5:.5 A4+A5:.5 G4+G5:1 |")
s.l(13, "F#2+F#3:1 E2+E3:1 D2+D3:1 | C#2+C#3:.5' r:.5 C#2+C#3:.5' r:.5 C#2+C#3:.5' r:.5 | F#2+F#3:1 E2+E3:1 D2+D3:1 | C#2+C#3:1 B1+B2:.5 A1+A2:.5 G1+G2:1 |", v=6)
s.m(16, 'F#4+A4+C#5+F#5:1 F#4+B4+D5+F#5:1 F4+B4+D5+F5:1')
# three speeds: the bass holds the subject at a bar a note, the ticks keep quarters, the right hand runs it in eighths
for k, tops in enumerate(('C#5 C#5 C#5 F#5 E5 D5', 'D5 D5 D5 G5 F#5 E5', 'E5 E5 E5 A5 G#5 F#5', 'F#5 F#5 F#5 B5 A5 G#5')):
    tops = tops.split()
    s.m(17 + k, ' '.join(f"{name(pitch_of(x) - 12)}+{x}:.5" + ("'" if i < 3 else '') + ('>' if i in (0, 3) else '') for i, x in enumerate(tops)))
s.m(21, 'C#5+C#6:.5> B4+B5:.5 A4+A5:.5 D5+D6:.5> C#5+C#6:.5 B4+B5:.5 | E5+E6:.5> D5+D6:.5 C5+C6:.5 F#5+F#6:.5> E5+E6:.5 D5+D6:.5')
s.l(17, "C#1+C#2:1^ F#3+A3:.5' r:.5 F#3+A3:.5' r:.5 | C#1+C#2:1^ G3+B3:.5' r:.5 G3+B3:.5' r:.5 | C#1+C#2:1^ A3+C#4:.5' r:.5 A3+C#4:.5' r:.5")
s.l(20, "F#1+F#2:1^ F#3+B3+D4:.5' r:.5 F#3+B3+D4:.5' r:.5 | E1+E2:1^ F#3+A3+C#4:.5' r:.5 F#3+A3+C#4:.5' r:.5 | D1+D2:1^ F#3+A3+C4:.5' r:.5 F#3+A3+C4:.5' r:.5")
s.m(23, "C#5+E#5+G#5+C#6:.5> r:.5 C#5+E#5+G#5+C#6:.5> r:.5 C#5+E#5+G#5+C#6:.5> r:.5 | F#5+A5+C#6+F#6:1 E5+G5+B5+E6:1 D5+F5+B5+D6:1 | C#5+E#5+B5+C#6:3")
s.l(23, "C#2+G#2+C#3:.5^ r:.5 C#2+G#2+C#3:.5> r:.5 C#2+G#2+C#3:.5> r:.5 | F#1+F#2:1> G1+G2:1^ G1+D2+G2:1^ | C#1+C#2:3^*-3")
s.dry('1', '10')
s.touch('10', '16/2', 0.75, 1)
s.dry('16/2', '16/3')
s.touch('16/3', '17', 0.75, 1)
s.pedal('17/3 18/3 19/3 20/3 21/2.5 22/2.5')
s.dry('23/1.6', '24')

# ================================================================== CADENZA, 13 bars, free: the necklace breaks
s = S['cadenza']
s.tempo('1:138 1/3:160 4:168 4/1.5:96 5:112 5/3:124 6/2:92 6/3.5:64 7:104 7/3:116 8/2:84 8/3.5:58 9:84 9/2:94 10:84 10/3:66 11:80 11/2:90 12:76 12/3:58 13:62 13/3:48')
s.dyn('1:74 3:92 4:106 5:86 6:66 7:72 8:52 9:66 10:72 11:62 12:66 13:52 13/3:44')
s.bal(l=-13, r=-9)
s.lead = 10
s.h('1:C#7 2:G7 3:C#7 5:C#7b5 6/2:G7 8/2:C#7 9:G7 11:C#7 13:C#7')
CHROM = [name(p) for p in range(pitch_of('C#4'), pitch_of('C#7'))]
s.run('m', 'R', 1, 1, .25, ' '.join(CHROM))
s.m(4, 'C#7:3_>')
s.l(1, 'C#2+C#3:1 F3+B3:2 | G1+G2:1 F3+B3:2 | C#2+C#3:1 F3+B3:2 | r:3')
s.run('m', 'R', 5, 1, 1 / 3, 'C#7 C#6 C7 D6 B6 D#6 Bb6 E6 A6 F6 G#6 F#6 G6', last=2)             # the wedge closes on G
s.l(6, 'G2+D3:.5 F3+B3:1.5', beat=2, v=-8)
s.run('m', 'R', 7, 1, 1 / 3, 'G5 G4 F#5 G#4 F5 A4 E5 Bb4 Eb5 B4 D5 C5 C#5', last=2)               # and on C sharp
s.l(8, 'C#2+C#3:.5 F3+B3:1.5', beat=2, v=-8)
s.l(9, 'G1+G2:1', v=6)                                                                            # one top note ...
s.run('l', 'L', 9, 2, 1 / 6, 'D3 G3 B3 D4')
s.run('r', 'R', 9, 2 + 4 / 6, 1 / 6, 'F4 G4 B4 D5 F5 G5 B5', swell=5)
s.m(9, 'F6:19/6', beat=2 + 11 / 6)
s.l(10, "B3:.5' r:.5 B3:.5'", beat=2, v=0)
s.l(11, 'C#1+C#2:1', v=6)                                                                         # ... and the same key as E sharp
s.run('l', 'L', 11, 2, 1 / 6, 'C#3 G#3 B3 C#4')
s.run('r', 'R', 11, 2 + 4 / 6, 1 / 6, 'E#4 G#4 B4 C#5 E#5 G#5 B5', swell=5)
s.m(11, 'E#6:19/6', beat=2 + 11 / 6)
s.l(12, "B3:.5' r:.5 B3:.5'", beat=2, v=0)
s.m(13, 'C#6:1 B5:1 G#5:1')
s.l(13, 'E#3+B3:2', beat=2, v=-6)
s.pedal('2/2 2/3 3/2 3/3 5/2 5/3 6 7 7/2 7/3 8')
s.dry('1/2', '2')                                                                                # the run starts dry and gets wetter as it climbs
s.dry('4/3', '5')

# ================================================================== VARIATION 4, 20 bars, F sharp major, pp: the harp, then the spring again
s = S['harp']
s.tempo('1:124 2:134 8:134 8/3:124 9:132 15:136 16/2:126 16/3:120 17:138 19:164 20:168 20/3.5:158')
s.dyn('1:50 4:54 7:48 8:52 9:55 13:62 15:64 16:56 17:62 19:86 20:98')
s.bal(l='1:-15 3/3.9:-15 4:-18 4/3.9:-18 5:-15 8/3.9:-15 9:-17 16/3.9:-17 17:-15', r='1:-11 8/3.9:-11 9:-11')
s.lead = 16
s.h('1:F# 3:D7 4:G 5:G7/F 6:C#7/E# 7:F# 8:F#7/A# 9:Bmaj7#11 10:C# 11:A#m7 12:D#m 13:G#m7 14:E6 15:C#7sus4 16:C#7 17:C#7b9')


def harp(s, bar, *bars, swell=0, arch=0):
    for k, names in enumerate(bars):
        ps = names.split()
        n = len(ps)
        s.run('l', 'L', bar + k, 1, Fr(3, n), names, swell=swell, arch=arch)
        NOTES[-n]['v'] += 7


harp(s, 1, 'F#2 C#3 F#3 A#3 C#4 F#4 C#4 A#3 F#3', 'C#3 F#3 A#3 C#4 F#4 A#3', 'D2 A2 D3 F#3 A3 D4 C4 A3 F#3', 'G2 D3 G3 B3 D4 G4 D4 B3 G3 B3 G3 D3',
     'F2 D3 G3 B3 D4 F4 D4 B3 G3', 'F2 C#3 G#3 B3 C#4 F4', arch=5)                       # more notes where the tune climbs, fewer where it rests
s.run('l', 'L', 7, 1, 1 / 3, 'F#2 C#3 F#3 A#3 C#4 F#4', arch=3)                          # and it stops for the ticks, as the hand does everywhere else
NOTES[-6]['v'] += 7
harp(s, 8, 'A#2 E3 F#3 C#4 E4 C#4 A#3 F#3 E3', arch=5)
s.m(1, 'A#4:3 | G#4:2 A#4:1 | A4:2 F#4:1 | B4:3 | A4:2 B4:1 | B4:2 G#4:1 | A#4:3 |', v=6)
s.r(1, 'F#5:1 C#6:3 r:1 A#5:.5 F#5:.5 | r:1 C6:2 | G5:1 D6:3 r:1 B5:.5 G5:.5 | r:1 C#6:2 |')
s.r(7, "C#6:.5' r:.5 C#6:.5' r:.5", beat=2)
s.m(8, 'F#6:1 E6:1 D#6:1', v=-3)
s.m(9, 'E#5:1 A#5:3 G#5:1 C#5:1 | C#5:1 G#5:3 F#5:1 A#4:1 | B4:1 F#5:3 E5:1 C#5:.5 G#4:.5 | C#5:1 F#5:3 E#5:2 |')
# the second half: under each long note a chord runs down like sand, and in the next bar the glass is turned over; the thumb sinks a step at a time
for b, names in ((9, 'B1 B2 F#3 D#4 A#3 F#3 D#3 B2 F#2'), (11, 'A#1 A#2 E#3 C#4 G#3 E#3 C#3 A#2 E#2'), (13, 'G#1 G#2 D#3 B3 F#3 D#3 B2 G#2 D#2'), (15, 'C#2 C#3 F#3 C#4 B3 F#3 C#3 B2 G#2')):
    harp(s, b, names, swell=-7, arch=5)
for b, names in ((10, 'C#2 G#2 E#3 G#3 C#4 G#3'), (12, 'D#2 A#2 F#3 A#3 D#4 A#3'), (14, 'E2 B2 G#3 B3 E4 C#4 B3 G#3 E3'), (16, 'C#2 G#2 B2 E#3 G#3 B3')):
    harp(s, b, names, swell=2, arch=3)
s.r(9, 'F#5:1 | E#5:2', beat=3)
s.r(11, 'E#5:1 | D#5:2', beat=3)
s.r(13, 'D#5:1 | C#5:2', beat=3)
s.r(15, 'C#5:1 | B4:3', beat=3)
s.m(17, 'G#4:1/3 F#4:1/3 B4:1/3 A4:1/3 G#4:1/3 C#5:1/3 B4:1/3 A4:1/3 D5:1/3 | C#5:1/3 B4:1/3 E#5:1/3 D5:1/3 C#5:1/3 F#5:1/3 E#5:1/3 D5:1/3 G#5:1/3 | F#5:1/3 E#5:1/3 A5:1/3 G#5:1/3 F#5:1/3 B5:1/3 A5:1/3 G#5:1/3 C#6:1/3')
s.l(17, 'G#3:1/3 F#3:1/3 B3:1/3 A3:1/3 G#3:1/3 C#4:1/3 B3:1/3 A3:1/3 D4:1/3 | C#4:1/3 B3:1/3 E#4:1/3 D4:1/3 C#4:1/3 F#4:1/3 E#4:1/3 D4:1/3 G#4:1/3 | F#4:1/3 E#4:1/3 A4:1/3 G#4:1/3 F#4:1/3 B4:1/3 A4:1/3 G#4:1/3 C#5:1/3', v=6)
s.m(20, 'C#5+C#6:.5> r:.5 C#5+C#6:.5> r:.5 C#5+C#6:.5> r:.5')
s.l(20, 'C#4:.5> r:.5 C#3+C#4:.5> r:.5 C#2+C#3:.5> r:.5')
s.dry('17/1.5', '21')

# ================================================================== CLIMAX, 33 bars, F sharp minor, ff: the brilliant waltz, and a full stop on an open door
s = S['climax']
s.tempo('1:160 2:168 3:170 8:166 8/3:158 9:170 16:166 17:162 19:168 23:164 24:150 24/3:124 25:150 26:160 28:152 29:160 30:154 31:158 31/3:136 32:118 33:128')
s.dyn('1:109 4:110 6:106 7:98 8:100 9:94 12:103 14:107 15:96 16:102 17:103 19:105 21:106 23:106 24/2:109 25:108 28:110 30:108 30/2:88 31/3:106 32:112 33:112')
s.bal(r='1:-25 8/3.9:-25 9:-17 16/3.9:-17 17:-23 24/3.9:-23 25:-27 27/3.9:-27 28:-32', l='1:-21 8/3.9:-21 9:-25 16/3.9:-25 17:-24 24/3:-24 25:-17')
s.lilt = (-12, -10, 2)
s.h('1:F#m 3:D7 4:G 5:G7/F 6:C#7/E# 7:F#m 8:Bm7 8/3:C#7b9 9:F#m 9/3:F#m7/E 10:D#m7b5 11:D7 12:C#m7b5 13:Cmaj7 14:E7/B 15:A 16:A/C# 16/2:E/B 16/3:A13 17:Dmaj7#11 18:E 19:C#m7 20:F#m 21:Bm7 22:G6 23:C#7sus4 24:C#7 '
    '25:F#m/C# 26:F#m 26/2:F#m7/E 26/3:D 27:D7/C 27/3:D7/A 28:G 29:G7/F 29/2:G7/D 29/3:G7/B 30:G7')
s.m(1, 'F#4+A4+C#5+F#5:1 C#5+F#5+A5+C#6:4 A4+A5:.5*-4 F#4+F#5:.5*-4 | C5+F#5+A5+C6:1')
s.run('r', 'R', 3, 2, .25, 'C7 B6 A6 G6 F#6 E6 D6', v=2, swell=-4)
s.m(4, 'G4+B4+D5+G5:1 D5+G5+B5+D6:4 B4+B5:.5*-4 G4+G5:.5*-4 | C#5+G#5+B5+C#6:1')
s.run('r', 'R', 6, 2, .25, 'B6 A6 G#6 F#6 E#6 D6 C#6', v=2, swell=-4)
s.m(7, "C#5+F#5+A5+C#6:.5' r:.5 C#5+F#5+A5+C#6:.5' r:.5 C#5+F#5+A5+C#6:.5' r:.5 | F#5+B5+D6+F#6:1 E5+A5+D6+E6:1 D5+G#5+B5+D6:1 |")
s.l(1, 'F#1+F#2:1^ C#3+F#3+A3:1*-11 D3+F#3+B3:1 | A1+A2:1> r:2 | D2+D3:1> F#3+A3+D4:1 C3+F#3+A3:1 | G1+G2:1^ D3+G3+B3:1*-4 E3+G3+C4:1 | F1+F2:1 r:2 | F1+F2:1 G#3+B3+C#4:1 F3+G#3+B3:1')
s.run('l', 'L', 2, 2, .25, 'C#3 E3 A3 C#4 E4 C#4 A3 F#3', swell=3)                               # under each long note the left hand answers with a wave
s.run('l', 'L', 5, 2, .25, 'D3 F3 B3 D4 F4 B3 G3', swell=3)
s.l(7, "F#1+F#2:.5' r:.5 C#3+F#3+A3:.5' r:.5 C#3+F#3+A3:.5' r:.5 | B1+B2:1 F#3+A3+D4:1 C#3+E#3+B3:1")


def three(s, bar, names, marks, up=17, down=-24, light=()):
    """Three hands' worth: the thumb carries the tune (`marks`, its passing notes in `light`) under the same hand's sixteenths."""
    ps = names.split()
    assert len(ps) == 12, (bar, len(ps))
    for i, n in enumerate(ps):
        t = s.t(bar) + Fr(i, 4)
        on = i in marks
        nxt = next((k for k in sorted(marks) if k > i), 12)
        NOTES.append(dict(t=t, d=Fr(1, 4) if not on else Fr(min(nxt - i, 2), 4), p=pitch_of(n), lay='m' if on else 'r', hand='R',
                          v=s.level('m', t) + (up if on else down) - (5 if i in light else 0), gate=None, ms=0, sec=s.id))


# the second phrase keeps its tune and loses its harmony: the bass goes down a step at a time to the lowest key of the piano
three(s, 9, 'F#4 C#5 F#5 A5 C#5 F#5 A5 C#6 F#6 C#6 A5 F#5', (0, 4))
three(s, 10, 'C#5 F#5 A5 C#6 D#6 C#6 A5 F#5 A4 D#5 F#4 C#5', (0, 8, 10), light=(8, 10))
three(s, 11, 'C5 F#5 A5 C6 D6 F#6 A6 F#6 D6 C6 A5 F#5', (0,), up=23, down=-25)
three(s, 12, 'B4 E5 G5 B5 G5 B5 C#6 E6 G6 E6 C#6 B5', (0, 4), up=20, down=-31)
three(s, 13, 'G5 B5 C6 E6 G6 E6 C6 B5 E5 G5 B4 E5', (0, 8, 10), up=20, down=-33, light=(8, 10))
three(s, 14, 'G#5 B5 D6 E6 G#6 B6 G#6 E6 D6 B5 G#5 B5', (0,), up=19, down=-26)
three(s, 15, 'E5 A5 C#6 E6 E5 A5 C#6 E6 E5 A5 C#6 E6', (0, 4, 8), up=20, down=-25)
three(s, 16, 'A5 C#6 E6 A6 G#5 B5 E6 G#6 F#5 A5 C#6 F#6', (0, 4, 8), up=19, down=-25)
s.l(9, 'F#1+F#2:1 C#3+F#3+A3:1 E1+E2:1 | D#1+D#2:1 F#3+A3+C#4:2 | D1+D2:1 C3+F#3+A3:1*-5 F#3+A3+C4:1*-7 | C#1+C#2:1 E3+G3+B3:1*-6 G3+B3+C#4:1*-5 | C1+C2:1 E3+G3+B3:2*-4 | B0+B1:1*-3 D3+G#3+B3:1*-3 E3+G#3+D4:1*-2')
s.l(15, "A0+A1:.5' r:.5 C#3+E3+A3:.5' r:.5 C#3+E3+A3:.5' r:.5 | C#2+C#3:1 B1+B2:1 A1+A2:1")
# the middle phrase in octaves: the left hand sweeps under each long note, and where the tune moves it strikes the waltz
s.m(17, 'G#5+G#6:1 C#6+C#7:3 B5+B6:1 E5+E6:1 | E5+E6:1 B5+B6:3 A5+A6:1 C#5+C#6:1 | D5+D6:1 A5+A6:3 G5+G6:1 E5+E6:.5*-4 B4+B5:.5*-4 | C#5+C#6:1 F#5+F#6:3 E#5+E#6:1.5 r:.5 |')
for b, x in ((17, 'F#6+A6:2'), (19, 'E6+G#6:2'), (21, 'D6+F#6:2'), (23, 'B5+C#6:2')):
    s.r(b, x, beat=2)
s.r(24, 'G#5+B5:1', beat=2, v=-6)
s.l(18, 'E1+E2:1^ E3+G#3+B3:1 G#3+B3+E4:1')
s.l(20, 'F#1+F#2:1^ F#3+A3+C#4:1 A3+C#4+F#4:1')
s.l(22, 'G1+G2:1^ D3+G3+B3:1 G3+B3+E4:1')
for b, names in ((17, 'D2 A2 F#3 A3 D4 A3 F#3 D3 A2'), (19, 'C#2 G#2 E3 G#3 C#4 B3 G#3 E3 G#2'), (21, 'B1 F#2 D3 F#3 B3 A3 F#3 D3 F#2'), (23, 'C#2 G#2 C#3 F#3 B3 C#4 B3 F#3 C#3')):
    s.run('l', 'L', b, 1, 1 / 3, names, arch=4)
    NOTES[-9]['v'] += 8
s.run('l', 'L', 24, 1, 1 / 3, 'C#2 G#2 E#3 G#3 B3 E#3', v=-4)
s.l(24, "C#2+C#3:.5^", beat=3)
# widest: the head once more, scales falling through its long notes, and no way back: G7 stays
s.m(25, 'F#4+A4+C#5+F#5:1> C#5+F#5+A5+C#6:1>')
s.run('r', 'R', 25, 3, .25, 'E7 D7 C#7 B6 A6 G#6 F#6 E6 D6 C#6 B5', v=4, swell=-3)
s.m(26, 'A4+A5:.5*-4 F#4+F#5:.5*-4 | C5+F#5+A5+C6:1>', beat=3)
s.run('r', 'R', 27, 2, .25, 'C7 A6 F#6 D6 C6 A5 F#5', v=4, swell=-2)
s.m(28, 'G4+B4+D5+G5:1> G5+B5+D6+G6:1>*+3')
s.run('r', 'R', 28, 3, .25, 'G7 F7 E7 D7 C7 B6 A6 G6 F6 E6', v=4, swell=-3)
s.m(29, 'D5+D6:.5*-4 B4+B5:.5*-4 | F5+B5+D6+F6:2>*+2', beat=3)
# both halves of the theme at once: under the head the bass has the tail, three ticks and the falling scale, on down to G
s.l(25, 'C#2+C#3:.5> r:.5 C#2+C#3:.5> r:.5 C#2+C#3:.5> r:.5 | F#2+F#3:1> E2+E3:1 D2+D3:1 | C2+C3:1> B1+B2:1 A1+A2:1 | G1+G2:.5> r:.5 G1+G2:.5> r:.5 G1+G2:.5> r:.5 | F1+F2:1> D2+D3:1 B1+B2:1 | G1+G2:1>')
s.run('l', 'L', 30, 2, .25, 'G1 D2 G2 B2 D3 F3 G3 B3', v=18, swell=4)
s.run('m', 'R', 31, 1, .25, 'D4 F4 G4 B4 D5 F5 G5 B5 D6 F6', swell=2)
s.m(32, 'F5+B5+D6+F6:2.5')
s.l(32, 'G1+D2+G2:2.5', v=1)
s.pedal('1/3 2 4/3 27/2')
s.dry('7/1.6', '8')
s.dry('15/1.6', '16')
s.dry('24/3.6', '25')
s.dry('32/3.6', '34')

# ================================================================== EPILOGUE, 16 bars, C major: midnight
s = S['epilogue']
s.tempo('1:80 2:84 8:76 9:72 12:62 12/3:56 13:60 13/3:46 14:56 15:62 15/3:50 16:42')
s.dyn('1:63 4:65 5:63 6:65 8:58 9:52 10:52 11:49 12:46 13:53 13/3:49 14:48 15:45 16:43')
s.bal(r='1:-23 3:-24 6:-24 8:-21 10:-19 11:-17 12:-14', l='1:-9 9/3.9:-9 10:-16 13:-17 14:-18')
s.lead = 26
s.h('1:Cadd9 4:D7/C 5:G/C 6:G7/C 8:Cmaj9 9:Am7/C 10:Fmaj7/C 11:Dbmaj7/C 12:C 13:Dm7 13/2:G7sus4 13/3:G7 14:C')
BREATHS = ['E4 G4 A4 C5 D5 E5 G5 A5 B5 C6 D6 E6', 'A4 B4 C5 D5 E5 G5 A5 C6 D6 E6 G6', 'G4 A4 C5 D5 E5 G5 A5 C6 D6 E6', 'A4 C5 D5 F#5 A5 C6 D6 E6 F#6', 'B4 D5 G5 A5 B5 D6 E6 G6',
           'F5 G5 A5 B5 D6 E6 F6', 'D5 F5 G5 B5 C6 D6', 'E5 G5 B5 D6 E6', 'G5 C6 E6 G6', 'A5 E6 A6', 'Ab5 F6', 'E6']      # 12, 11, 10 ... 1
for k, names in enumerate(BREATHS):
    n = len(names.split())
    assert n == 12 - k
    s.l(k + 1, 'C1+C2:1', v=(8 if k >= 9 else 0))                                                                          # the stroke
    s.run('r', 'R', k + 1, 2, Fr(2, n), names, last=Fr(2, n) + Fr(4, 5), swell=6)
s.m(1, 'C4:2', hand='L', beat=2)                                                                   # the head, a note a bar
s.m(2, 'G4:2', hand='L', beat=2)
s.m(3, 'E4:1*+2 C4:1*+4', hand='L', beat=2)
s.m(4, 'F#4:2', hand='L', beat=2)
s.m(5, 'G4:2', hand='L', beat=2)
s.m(6, 'D5:2', hand='L', beat=2)
s.m(7, 'B4:1 G4:1', hand='L', beat=2)
s.m(8, 'C5:2', hand='L', beat=2)                                                                   # a fourth, not a tritone: the door opens
s.l(9, 'A3+E4:2', beat=2)
for k, names in ((10, 'F4+A4'), (11, 'Db4+F4'), (12, 'E4+G4')):
    s.l(k, names + ':1.5', beat=2, v=-2)
    s.m(k, 'C5:1.5', hand='L', beat=2, v=6)                                                          # the tail's three ticks, a bar apart
s.m(13, 'A4+F5:1 C5+E5:1 B4+D5:1')
s.l(13, 'D3+C4:1 G2+F3:2')
s.m(14, 'E4+C5:3', v=7)                                                                            # C at last, over the bass of the theme's first bar
s.l(14, 'C2:1.5 G2:.5*-5 E3:7*-3', v=15)
s.m(15, 'r:1 G5:1.5 E5:.5 | C6:3', v=5)                                                             # the head's last leap: not a tritone short, the octave
s.l(16, 'C3+G3:3', v=12)                                                                             # and the last chord has a floor to ring on
s.pedal('2 3 7')

# ================================================================== what the piece is, before its notes
ASSOCIATION = {
    **{k: json.loads((FOLDER / 'association.json').read_text(encoding='utf-8'))[k] for k in ('source', 'seed', 'words')},
    'whole': ('At six in the evening a bazaar opens on the car park beside a laundromat. The tar is still soft from the day and holds every dancer for a moment on the second step. '
              'A clock stall has an hourglass, a wristwatch, a stopwatch and a music box whose cylinder has lost some pins; wound up, it plays one waltz, and the missing notes have to be filled in. '
              'A necklace left in a pocket breaks in the washing machine: beads hit the glass like popcorn, then run down the drain one by one. The three timers go on at their own speeds. '
              'At midnight a child tells the time by blowing a dandelion: twelve breaths. The lights go out; on the screen one word is left: fin.'),
    'gives': [
        {'level': 'harmony', 'what': 'the circle of fifths as a clock face: F sharp at six, C at twelve, A at three, E flat at nine; every change of key turns by falling fifths', 'where': 'all sections'},
        {'level': 'harmony', 'what': 'one door handle, the tritone B-F: G7 and C sharp 7 share it, C sharp 7 always pulls back to F sharp minor, and only the end goes through G7 into C', 'where': 'theme bars 4-6, cadenza, climax bars 30-32, epilogue'},
        {'level': 'melody', 'what': 'the head falls short of the octave by a tritone (F sharp to C, the piece\'s first and last key); the tail is three ticks and four notes falling', 'where': 'all sections'},
        {'level': 'rhythm', 'what': 'tar on the second step: the long notes start on beat 2 and stick across the bar line, into chords that make them resolve', 'where': 'theme, variations, climax'},
        {'level': 'rhythm', 'what': 'three timers: phrases of 3+3+2 bars; at the end of the fugato the subject runs at three speeds at once', 'where': 'theme; fugato bars 17-22'},
        {'level': 'form', 'what': 'six strokes with arpeggios of 2, 4, 6, 8, 10, 12 notes at the start; twelve strokes with 12, 11, 10 ... 1 notes at the end', 'where': 'intro, epilogue'},
        {'level': 'harmony', 'what': 'the drain: in the climax\'s second phrase the tune stays and the bass goes down a step at a time, F sharp to A0, the lowest key of the piano', 'where': 'climax bars 9-15'},
        {'level': 'melody', 'what': 'both halves of the tune at once: the tail (three ticks, a falling scale) as the bass under the head', 'where': 'fugato bars 7-9, climax bars 25-28'},
        {'level': 'texture', 'what': 'the hourglass: under each long note a chord runs down like sand, and in the next bar the glass is turned over and it runs up', 'where': 'harp bars 9-16'},
        {'level': 'texture', 'what': 'the cylinder\'s lost pins: one hand supplies the notes the other leaves out; popcorn in leaps; the necklace as a chromatic run and closing wedges', 'where': 'mandolin bars 17-24, popcorn, cadenza'},
    ],
}
PLAN = {
    'identity': 'a waltz in F sharp minor whose long notes stick to the second beat, told as an evening on a clock face from six (F sharp) to twelve (C)',
    'high_point': {'section': 'climax', 'means': 'the whole width of the keyboard, the head in four-note chords with scales falling through its long notes, then a stop on G7 that does not resolve'},
    'sections': [
        {'section': 'intro', 'sounds': ['melody', 'right', 'left'], 'leads': 'melody', 'feel': 'free', 'intensity': 0.2},
        {'section': 'theme', 'sounds': ['melody', 'left'], 'leads': 'melody', 'intensity': 0.3, 'differs': 'the first whole tune, one line over a broken-tenth bass'},
        {'section': 'var1', 'sounds': ['melody', 'right', 'left'], 'leads': 'melody', 'dynamics': 'louder', 'intensity': 0.55, 'differs': 'octaves and inner chords, a tenor duet under the long notes; ends on the dominant of A'},
        {'section': 'mandolin', 'sounds': ['melody', 'right', 'left'], 'leads': 'melody', 'dynamics': 'softer', 'intensity': 0.45, 'differs': 'octave tremolo over plucked bass, major; the hands trade notes'},
        {'section': 'circle', 'sounds': ['melody', 'right', 'left'], 'leads': 'melody', 'dynamics': 'louder', 'intensity': 0.65, 'differs': 'a sequence, not the tune: ticks against falling scales; the head only in passing, in C'},
        {'section': 'popcorn', 'sounds': ['melody', 'right', 'left'], 'leads': 'melody', 'intensity': 0.6, 'differs': '6/8, a faster pulse, leaps instead of lines'},
        {'section': 'fugato', 'sounds': ['melody', 'right', 'left'], 'leads': 'melody', 'dynamics': 'builds', 'intensity': 0.75, 'differs': 'counterpoint from one voice to eight-note chords'},
        {'section': 'cadenza', 'sounds': ['melody', 'right', 'left'], 'leads': 'melody', 'feel': 'free', 'dynamics': 'fades', 'intensity': 0.45, 'differs': 'no beat: runs, closing wedges, two chords around one key'},
        {'section': 'harp', 'sounds': ['melody', 'right', 'left'], 'leads': 'melody', 'dynamics': 'softer', 'intensity': 0.3, 'differs': 'major and pp: arpeggios, an inner tune, the theme as distant bells'},
        {'section': 'climax', 'sounds': ['melody', 'right', 'left'], 'leads': 'melody', 'dynamics': 'louder', 'intensity': 1.0, 'differs': 'everything at once: chords, runs, three layers'},
        {'section': 'epilogue', 'sounds': ['melody', 'right', 'left'], 'leads': 'melody', 'dynamics': 'softer', 'feel': 'free', 'intensity': 0.1, 'differs': 'C major, slow, one stroke a bar and one note less each time'},
    ],
}

# ================================================================== playing: from the lists above to the project
MIX = {'level_dbfs': -24, 'reverb_db': -18, 'bus': 'ensemble', 'space': 'hall', 'highpass': 15, 'eq': [[300, -1.5], [1700, 1.5], [4000, 3]]}
LEVELS = {'melody': -24.82, 'right': -29.28, 'left': -28.38}
PART = {'m': 'melody', 'r': 'right', 'l': 'left'}
EASE = {  # small breaths: before the leap to the tritone, and where the 3+3+2 phrases turn: section: ((places, factor), ...), each over half a beat
    'theme': (('2/3.5 5/3.5 10/3.5 13/3.5 26/3.5 29/3.5', 0.92), ('3/3.5 6/3.5 11/3.5 14/3.5 18/3.5 20/3.5 27/3.5', 0.94)),
    'var1': (('2/3.5 5/3.5 10/3.5 13/3.5', 0.96), ('3/3.5 6/3.5 11/3.5 14/3.5', 0.95)),
    'mandolin': (('3/3.5 6/3.5 10/3.5 12/3.5 14/3.5', 0.96),),
    'popcorn': (('2/3 5/3 10/3 12/3 14/3', 0.97),),
    'climax': (('2/3.5 5/3.5 10/3.5 13/3.5 26/3.5 29/3.5', 0.95), ('3/3.5 6/3.5 11/3.5 14/3.5 18/3.5 20/3.5 27/3.5', 0.94)),
    'harp': (('2/3.5 5/3.5', 0.94), ('3/3.5 6/3.5 10/3.5 12/3.5 14/3.5', 0.94)),
}
PHRASES = {  # each phrase begins a little under the tempo, moves on toward its middle and gives the time back: first bars, depth
    'theme': ((1, 9, 17, 21, 25, 35), 0.07), 'var1': ((1, 9, 17, 23), 0.05), 'mandolin': ((1, 9, 17, 23), 0.045), 'popcorn': ((1, 9, 17, 23), 0.025),
    'harp': ((1, 9, 17), 0.08), 'climax': ((1, 9, 17, 21, 25), 0.05),
}
STICK = {'theme': (0.93, 1.03), 'var1': (0.965, 1.015), 'harp': (0.94, 1.03), 'climax': (0.965, 1.015)}  # tar: beat 2 holds the foot where a long note starts on it, beat 3 makes up


def bar_beat(t):
    return int(t // 3) + 1, float(t % 3) + 1


def phrased(t):
    for sec, (bars, depth) in PHRASES.items():
        for a, b in zip(bars, bars[1:]):
            x, y = S[sec].t(a), S[sec].t(b)
            if x <= t < y:
                return 1 + depth * (math.sin(math.pi * float((t - x) / (y - x))) - 2 / math.pi)
    return 1


def tempo_map():
    pts = sorted(TEMPO)
    eased = {}
    for sec, rows in EASE.items():
        for places, f in rows:
            for p in places.split():
                eased[S[sec].place(p)] = f
    for n in NOTES:
        if n['lay'] == 'm' and n['sec'] in STICK and n['t'] % 3 == 1 and n['d'] >= 3:
            on, after = STICK[n['sec']]
            for k, f in ((0, on), (1, on), (2, after), (3, after)):
                eased.setdefault(n['t'] + Fr(k, 2), f)
    out, last = [], None
    for k in range(BARS * 6):
        t = Fr(k, 2)
        bpm = round(lerp(pts, t + Fr(1, 4)) * eased.get(t, 1) * phrased(t + Fr(1, 4)), 1)
        if bpm != last:
            out.append([float(t), bpm])
            last = bpm
    return out


def pedal_events():
    """One foot: up at every change of harmony (and wherever a section asks), down again a moment later; up in the dry spans."""
    end = Fr(BARS * 3)
    marks = sorted({t for t, _, lift in HARMONY if lift} | set(PEDAL) | {s.t0 for s in S.values()})
    dry = sorted(d for s in S.values() for d in s.dryspans + [(a, b) for a, b, _, _ in s.touches])
    inside = lambda t: next((d for d in dry if d[0] <= t < d[1]), None)
    ev, touched = [], []
    for s in S.values():
        for a, b, hold, every in s.touches:
            t = a
            while t < b:
                touched += [(t, 0), (t + Fr(1, 12), 127), (t + hold, 0)]
                t += every
    for t in marks:
        if inside(t) is None:
            ev += [(t, 0), (t + Fr(1, 12), 127)]
    for a, b in dry:
        ev.append((a, 0))
        if b < end and b not in marks and inside(b) is None:
            ev.append((b, 127))
    ev = sorted({(t, x) for t, x in ev if inside(t) is None or x == 0} | set(touched))
    out, state = [], None
    for t, x in ev:
        if x != state or x == 0:
            if out and abs(out[-1][0] - float(t)) < 1e-6:
                out.pop()
            out.append([round(float(t), 4), 64, x])
            state = x
    if out[0][0] > 0:
        out.insert(0, [0.0, 64, 0])
    return out


def written():
    """The notes as written: a key struck again is released first, whichever hand or part holds it."""
    seen = {}
    for n in NOTES:
        key = (n['t'], n['p'])
        if key in seen:
            a = seen[key]
            raise ValueError(f"{n['sec']} bar {bar_beat(n['t'])}: {name(n['p'])} is struck twice ({a['lay']}/{a['hand']} and {n['lay']}/{n['hand']})")
        seen[key] = n
    by = {}
    for n in sorted(NOTES, key=lambda n: (n['p'], n['t'])):
        by.setdefault(n['p'], []).append(n)
    def release(n, at):
        gap = at - n['t']
        n['d'] = min(n['d'], max(gap - Fr(1, 16), gap * Fr(3, 4)))

    for row in by.values():
        for a, b in zip(row, row[1:]):
            if a['t'] + a['d'] > b['t'] - Fr(1, 24):
                release(a, b['t'])
    # a hand that has to go farther than an octave, or needs a sixth finger, lets go of what it holds: the pedal keeps it
    for hand in 'RL':
        held, groups = [], {}
        for n in NOTES:
            if n['hand'] == hand:
                groups.setdefault(n['t'], []).append(n)
        for t in sorted(groups):
            new = groups[t]
            held = [n for n in held if n['t'] + n['d'] > t - Fr(1, 24)]
            while held:
                ps = [n['p'] for n in new]
                far = max(held, key=lambda n: max(abs(n['p'] - p) for p in ps))
                every = ps + [n['p'] for n in held]
                if max(every) - min(every) <= 12 and len(every) <= 5:
                    break
                release(far, t)
                held.remove(far)
            held += new
    return sorted(NOTES, key=lambda n: (n['t'], n['p']))


# The instrument, regulated as a technician would: every key was measured alone at velocity 50, 80 and 110 (30 to 280 ms after the blow,
# mean of A- and K-weighted level).  The table says how many dB each pair of keys (one take plays both) stands above or below a smooth
# curve through its neighbours, in the soft, the middle and the loud layer, which change at velocity 65 and 97.
REGULATION = """A0:.4/.1/0 C1:-1.2/-.3/.4 D1:.5/.6/.1 E1:-1.4/-.6/-.7 F#1:.1/-.2/-.5 G#1:.6/-.9/-.9 A#1:.1/-1.6/-1.3 C2:1.6/1.1/1 D2:-.5/.4/.2
E2:-1.5/.5/.6 F#2:-.8/-1.2/-.6 G#2:-2.3/-1.6/-1.6 A#2:2.8/1.2/1.3 C3:1.3/.5/.5 D3:.3/-.7/-.3 E3:-1.3/-.2/-.9 F#3:.2/.5/.2 G#3:1.3/.8/.9
A#3:-1/-.7/-.1 C4:.7/.1/-.2 D4:-.2/.8/1 E4:.6/.1/-.1 F#4:-.3/-.4/-.3 G#4:-.3/.2/.3 A#4:3.2/2.4/2.3 C5:-1.1/-1.7/-1.3 D5:-.1/-.4/-.4
E5:.7/0/-.4 F#5:-.7/-1.3/-1.3 G#5:.6/1.1/1.2 A#5:.3/.6/.7 C6:1.1/1/1.1 D6:-.1/-.2/-.3 E6:.9/.6/.5 F#6:2.4/2.2/2.3 G#6:3/2.8/2.7
A#6:-.7/-.5/-.8 C7:-1.8/-1.5/-1.5 D7:-1.8/-1.5/-1.6 E7:0/0/0 F#7:0/0/0"""
UNEVEN = {}
for _x in REGULATION.split():
    _k, _, _d = _x.partition(':')
    for _p in ((21, 22, 23) if _k == 'A0' else (pitch_of(_k), pitch_of(_k) + 1)):
        UNEVEN[_p] = [float(y) for y in _d.split('/')]
LAYER_STEP = (0, 1.2, 2.0)                                               # dB by which the middle and the loud layer add to the velocity's own level


def layer_of(v):
    return 0 if v < 65 else 1 if v < 97 else 2


def even(p, v):
    """The velocity at which this key sounds as loud as its neighbours do at velocity v; it leaves the layer only where it must."""
    sounds = lambda x, uneven: 40 * math.log10(x) + LAYER_STEP[layer_of(x)] + uneven
    want = sounds(v, 0)
    return min(range(12, 128), key=lambda x: abs(sounds(x, UNEVEN[p][layer_of(x)]) - want) + (0.5 if layer_of(x) != layer_of(v) else 0))


def velocity(n):
    beats = float(n['d'])
    v = n['v']
    t = float(n['t'])
    if n['lay'] == 'm':
        v += max(-3, min(5, 2.2 * math.log2(max(beats, 0.25)))) if beats >= 0.45 else -1  # long notes must last
    else:
        v += 3 if t % 3 == 0 else 0
    return even(n['p'], max(12, min(127, v)))


def build():
    six, back = SIX_EIGHT
    song = Song(TITLE, bars=BARS, tempo=tempo_map(), meter=(3, 4), meters=[(six, (6, 8)), (back, (3, 4))], tail_seconds=3,
                config=CONFIG, style='orchestral/romantic',
                performance={'version': 2, 'off': ['tempo']}, characters='auto',
                brief='A concert waltz fantasy for piano solo: theme and free variations on an original waltz, in the manner of a Romantic concert paraphrase.')
    for ident, n, intent in FORM:
        song.section(ident, n, intent)
    parts = {k: song.part(PART[k], 'melody' if k == 'm' else 'harmony', 'piano_salamander 0:0', mix={**MIX, 'level_dbfs': LEVELS[PART[k]]}, performance={'defaults': {'piano': False}}) for k in 'mrl'}
    for t, symbol, _ in sorted(HARMONY):
        b, x = bar_beat(t)
        song.harmony(b, x, symbol)
    for n in written():
        b, x = bar_beat(n['t'])
        sec = S[n['sec']]
        ms = n['ms'] - (sec.lead if n['lay'] == 'm' else 0)
        if n['lay'] == 'l':
            ms += {0.0: sec.lilt[0], 1.0: sec.lilt[1], 2.0: sec.lilt[2]}.get(float(n['t'] % 3), 0)
        parts[n['lay']].note(b, x, n['p'], float(n['d']), velocity=velocity(n), gate=n['gate'], timing_ms=ms,
                             id=f"{n['lay']}{b:03d}_{round((x - 1) * 240):03d}_{n['p']}_{n['hand']}")
    pedal = pedal_events()
    for p in parts.values():
        p.track['performance']['cc'] = [list(e) for e in pedal]
    song.project['association'], song.project['plan'] = ASSOCIATION, PLAN
    song.project['mix'].update({'dynamics': 'wide', 'target_lufs': -16, 'range_lu': 15, 'c80_db': 4})
    if (FOLDER / 'decisions.md').is_file():
        song.decisions_from('decisions.md')
    soft = {'timing_sd': 3, 'short_sd': 1.5, 'vel_pct': 2.5, 'arch': 0, 'high_loud': 0, 'contrast': 0, 'gate_sd': 0.01}
    expression.apply(song.project, {'melody': {**soft, 'high_loud': 0.12}, 'right': {**soft, 'spread': 4, 'lead': 0}, 'left': {**soft, 'spread': 5, 'lead': 0}},
                     seed=blocks.seed(TITLE), drift='time')
    return song


if __name__ == '__main__':
    song = build()
    summary = song.save(FOLDER / 'song.json')
    print(json.dumps({k: v for k, v in summary.items() if k != 'warnings'}, ensure_ascii=False)[:900])
