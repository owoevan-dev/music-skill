"""The imaginary source song, kept as data (method step 1), and the "basic sheet" made from it (method step 2).

Nothing here is rendered.  compose.py transcribes this song for two hands and reads the tune and the chords from here,
so that every statement of the tune comes from one place.

The song: a vocal ballad at 132, felt at half that here.  It begins with a piano and one held string note, grows to a
full band with choir, and ends with the piano alone.  All of it is invented for this piece.

Notation: a bar of tune is "beat:pitch:beats ..." with beats counted from 1; E# is written F and B# is written C.
"""

# ---------------------------------------------------------------- the vocal line, by section, at sung pitch
VERSE = {
    # the yo-yo: a note held in the hand (G#), the drop, and the climb back; four phrases, each a bar of motion and a
    # long note to breathe on.  The drops: a fourth, a fifth, a fourth, a sixth
    1: '1.5:G#4:1 2.5:D#4:.5 3:E4:.5 3.5:F#4:.5 4:G#4:1.5',
    2: '1.5:F#4:.5 2:E4:2.5',
    3: '1.5:G#4:1 2.5:C#4:.5 3:D#4:.5 3.5:F#4:1 4.5:F4:2.5',
    4: '3:F#4:2',
    5: '1.5:G#4:1 2.5:D#4:.5 3:E4:.5 3.5:G#4:1.5',
    6: '1:B4:.5 1.5:C#5:.5 2:G#4:2.5',
    7: '1.5:C#5:1 2.5:E4:.5 3:F#4:.5 3.5:G#4:.5 4:A4:1.5',
    8: '1.5:G#4:.5 2:D#4:2.5',
}
PRE = {
    # three short calls, each a step higher (C#, D#, E), that climb to the F# under the chorus's G#
    1: '1.5:C#5:.5 2:B4:.5 2.5:C#5:.5 3.5:E5:.5 4:C#5:1',
    2: '1.5:D#5:.5 2:C#5:.5 2.5:D#5:.5 3.5:F#5:.5 4:E5:1',
    3: '1.5:E5:.5 2:D#5:.5 2.5:E5:.5 3.5:G#5:.5 4:F#5:3',
}
# the build: four false starts of the hook, from E, F, F sharp and G, over a B that does not move, so that the drop is a
# fourth, a tritone, a fifth, a minor sixth (the true one, a bar later, is a major sixth); the third at double speed and
# twice, the fourth in pieces of a beat
BUILD = {
    1: '1:E4:1.5 2.5:B3:.5 3:C#4:.75 3.75:E4:.75 4.5:F4:.5',
    2: '1:F4:1.5 2.5:B3:.5 3:D4:.75 3.75:F4:.75 4.5:F#4:.5',
    3: '1:F#5:.75 1.75:B4:.25 2:D#5:.375 2.375:F#5:.375 2.75:F#5:.25 3:F#5:.75 3.75:B4:.25 4:D#5:.375 4.375:F#5:.375 4.75:G5:.25',
    4: '1:G5:.5 1.5:B4:.25 1.75:D#5:.25 2:G5:.5 2.5:B4:.25 2.75:D#5:.25 3:G5:.25 3.25:G5:.25 3.5:G5:.25 3.75:G5:.25',
}
CHORUS = {
    # the same gesture opened out in the major: the drops are a sixth, a seventh, (a sixth in passing) and a seventh
    1: '1:G#5:1.5 2.5:B4:.5 3:C#5:.75 3.75:E5:.75 4.5:F#5:1',
    2: '1.5:E5:.5 2:D#5:2.5',
    3: '1:F#5:1.5 2.5:G#4:.5 3:B4:.75 3.75:D#5:.75 4.5:E5:1',
    4: '1.5:D#5:.5 2:C#5:2.5',
    5: '1:C#5:.75 1.75:E5:.75 2.5:F#5:.5 3:G#5:.75 3.75:E5:.75 4.5:F#5:.5',
    6: '1:G#5:.75 1.75:B4:.75 2.5:C#5:.5 3:E5:.75 3.75:F#5:.75 4.5:G#5:.5',
    7: '1:A5:1.5 2.5:B4:.5 3:C#5:.75 3.75:D#5:.75 4.5:E5:3',
}
# the last chorus: the drop has reached the octave (bar 7); then the hook itself climbs by whole steps, C, D, E, until
# the G# it began on is the third of the home chord
LAST = {**{k: CHORUS[k] for k in range(1, 7)},
    7: '1:B5:1.5 2.5:B4:.5 3:C#5:.75 3.75:D#5:.75 4.5:E5:2',
    8: '2.5:G4:.5 3:B4:.75 3.75:E5:.75 4.5:F#5:2',
    9: '2.5:A4:.5 3:C#5:.75 3.75:F#5:.75 4.5:G#5:4.5',
}
# the chorus tune in half notes, over the verse's chromatic bass played backwards (the epilogue)
WOUND_UP = {1: '1:G#4:2 3:B4:2', 2: '1:C#5:2 3:E5:2', 3: '1:F#5:2 3:E5:2', 4: '1:D#5:2 3:F5:2'}

SECTIONS = [  # id, bars, first bar
    ('intro', 5), ('verse1', 8), ('verse2', 8), ('prechorus', 5), ('chorus1', 9), ('interlude', 4), ('verse3', 6),
    ('build', 4), ('chorus2a', 8), ('chorus2b', 10), ('hush', 2), ('benediction', 6), ('epilogue', 6)]
FIRST = {}
_b = 1
for _sid, _n in SECTIONS:
    FIRST[_sid] = _b
    _b += _n
BARS = _b - 1

# where each section's words come from: (section, its bar) -> the bar of tune sung there
SUNG = {
    'verse1': VERSE,
    'verse2': VERSE,
    'prechorus': PRE,
    'chorus1': CHORUS,
    'verse3': {1: VERSE[1], 2: VERSE[2], 3: VERSE[5], 4: VERSE[6], 5: VERSE[7], 6: '1.5:G#4:.5 2:F#4:2.5'},
    'chorus2a': CHORUS,
    'chorus2b': LAST,
    'benediction': {1: VERSE[1], 2: VERSE[2], 3: VERSE[5], 4: VERSE[6], 5: VERSE[7], 6: VERSE[8]},
    'epilogue': WOUND_UP,
}

# ---------------------------------------------------------------- the chords, by bar: "beat:symbol ..."
CHORDS = {
    # the bass walks down eight notes by half steps (A3 to D3) and slips on into the verse's C#
    2: '1:Amaj9 3:G#m7', 3: '1:C#7b5/G 3:F#m9', 4: '1:C#7/F 3:Emaj9', 5: '1:D#m7b5 3:Dmaj9#11',
    # verse 1: C# down to F#, eight notes by half steps, the string let out; the second time it stops on the dominant
    6: '1:C#m9 3:G#7b13/C', 7: '1:E/B 3:A#m7b5', 8: '1:Amaj9 3:G#m7', 9: '1:C#7b5/G 3:F#m9',
    10: '1:C#m9 3:G#7b13/C', 11: '1:E/B 3:A#m7b5', 12: '1:Amaj9 3:E/G# 4:Esus4/G#', 13: '1:F#m7 3:G#7sus4 4:G#7',
    # verse 2: other chords; down to F# by the scale, a push into C# (the chord comes with the tune's anticipation), then up
    # from F# to E#
    14: '1:C#m9 3:E/B', 15: '1:Amaj9 3:Eadd9/G#', 16: '1:F#m9 3:B9 4.5:C#9', 17: '3:F#m9',
    18: '1:G#m7 3:Amaj9', 19: '1:E/B 3:C#m7', 20: '1:Dmaj9#11', 21: '1:D#m7b5 3:C#9/F',
    # pre-chorus: the bass climbs F# G G# A A# B
    22: '1:F#m9 3:Gdim7', 23: '1:G#m7 3:Amaj9', 24: '1:A#m7b5 3:B9sus4', 26: '1:B13',
    # chorus 1: IV V iii vi, then the climb through the raised fourth to the cadence
    27: '1:Amaj9', 28: '1:Badd9', 29: '1:G#m7 4:G#7b13/C', 30: '1:C#m9 3:C#m7/B', 31: '1:Amaj9 3:A#m7b5',
    32: '1:E/B 3:C#m7', 33: '1:F#m9 3:B9sus4 4:B7', 34: '1:Emaj9', 35: '1:D#m7b5 3:Dmaj9#11',
    # interlude: the same slide, broken off on the chord a half step above home
    36: '1:C#m9 3:E/B', 37: '1:A#m7b5 3:Amaj9', 38: '1:Dmaj9#11',
    # verse 3: slow harmony, the bass rising into the dominant
    40: '1:C#m9', 41: '1:Amaj9 3:C#m7', 42: '1:G#m7 3:C#m7', 43: '1:Amaj13 2.5:G#m7', 44: '1:F#m9 3:E/G#', 45: '1:Amaj9 3:B7sus4',
    # build: B in the bass; the chord changes with the tune's anticipation of its next first note, E F F# G towards G#
    46: '1:A/B 4.5:Bm7b5', 47: '4.5:B7', 48: '4.75:B7#5',
    # chorus 2, first half: the chorus's own chords
    50: '1:Amaj13', 51: '1:Badd9', 52: '1:G#m7', 53: '1:C#m9 3:C#m7/B', 54: '1:Amaj9 3:A#m7b5',
    55: '1:E/B 3:C#m7', 56: '1:F#m9 3:B9', 57: '1:E6/9 3:E9',
    # second half: the same tune over a bass that climbs D D# E E# F# G# A A# B, then C D E
    58: '1:Dmaj9#11', 59: '1:B/D#', 60: '1:Emaj9', 61: '1:C#m9/E 3:C#9/F', 62: '1:F#m9 3:E/G#', 63: '1:Amaj9 3:A#m7b5',
    64: '1:E/B 3:B9', 65: '1:Cmaj9#11', 66: '1:Dmaj9#11', 67: '1:E',
    68: '1:Amaj9', 69: '1:B13sus4',
    # the verse tune in the major: the same G# is now the third
    70: '1:Emaj9', 71: '1:Amaj7/E', 72: '1:C#m9', 73: '1:Amaj9 3:AmMaj7', 74: '1:E6/G# 3:F#m9', 75: '1:Amaj9#11',
    # the verse's eight bass notes walked back up, F# to C#, to the major
    76: '1:F#m9 3:C#7#11/G', 77: '1:C#m/G# 3:Amaj9', 78: '1:F#9/A# 3:E/B', 79: '1:G#7/C 3:C#',
}

# ---------------------------------------------------------------- what the other players do (words; the arrangement's map)
SCORE_NOTES = {
    'intro': 'music box and a held violin note; the bass descends alone, in half notes',
    'verse1': 'a low voice, nearly spoken; the music box goes on above it',
    'verse2': 'the voice doubled an octave higher; acoustic guitar in wide arpeggios; music box only in the gaps',
    'prechorus': 'voice in short calls; the hi-hat bell begins far away and closes up into a fill; strings climb under it',
    'chorus1': 'the band at half strength: voice with piano chords, bass and guitar arpeggios, the snare on beat 3 only',
    'interlude': 'the music box again, lower; bells spell the chorus tune and stop one note short; the current fails: silence',
    'verse3': 'voice and one cello; the cello plays the chorus tune under the verse tune',
    'build': 'timpani and snare roll on B; the choir tries the hook from E, F, F sharp and G, faster each time',
    'chorus2a': 'everybody: bass and drums below, voice and choir in the middle, violins and bells running above',
    'chorus2b': 'the voice goes up the octave with the brass, new chords under it, the bass climbing by half steps',
    'hush': 'only the bell of the ride cymbal, slowing down',
    'benediction': 'the verse sung by everyone very softly, in the major, organ under it',
    'epilogue': 'cello alone with the chorus tune in long notes; the bells go out one by one',
}


def notes_of(text):
    """'1.5:G#4:1 ...' -> [(beat, pitch name, beats)]."""
    out = []
    for token in text.split():
        beat, pitch, beats = token.split(':')
        out.append((float(beat), pitch, float(beats)))
    return out


def tune(sid):
    """The sung line of a section: [(bar in the piece, beat, pitch name, beats)]."""
    return [(FIRST[sid] + k - 1, *n) for k, text in sorted(SUNG[sid].items()) for n in notes_of(text)]


def changes():
    """The chords in order: [(bar, beat, symbol)]."""
    return [(bar, float(t.split(':', 1)[0]), t.split(':', 1)[1]) for bar, text in sorted(CHORDS.items()) for t in text.split()]
