"""Neon Cloverleaf: the composition script.  It writes song.json beside it: python compose.py

Every note is written here.  Bars and beats count from 1; a beat is a quarter note; a pitch is a MIDI number or a
name (C4 is 60).  The harmony is written once (HARMONY) and every chordal part reads it."""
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
from musiclib import blocks, expression, harmony as harm_mod  # noqa: E402
from musiclib.builder import Song, pitch_of  # noqa: E402
from musiclib.voicing import voice_lead  # noqa: E402

FOLDER = Path(__file__).resolve().parent
TITLE = 'Neon Cloverleaf'
SEED = blocks.seed(TITLE)

song = Song(TITLE, bars=68, tempo=108.0, meter=(4, 4), tail_seconds=6, performance={'version': 2},
            config=CONFIG)

# ---------------------------------------------------------------- form
SECTIONS = [
    ('ignition', 4, 'the arpeggio behind a veil that lifts; the pad; drums only as a pickup'),
    ('hook', 8, 'the hook, first time round the leaf: one lead, steady eighth bass, the gated snare'),
    ('verse', 8, 'the side road: bass on an E pedal, a lower tune, a bell answering'),
    ('ramp', 4, 'the bass climbs a rung a bar, the lead climbs with it'),
    ('chorus', 8, 'the hook again: four on the floor, octave bass, chord stabs, a short answer under the lead'),
    ('tunnel', 12, 'half time; hook, bass and arpeggio motion taken away; the intercom asks, the bell answers'),
    ('gate', 4, 'no low end; the call climbs the ladder over the first dominant (B7) of the piece'),
    ('return', 8, 'the hook with octave lead, counter line, high arpeggio, sub and gallop bass'),
    ('upper_deck', 8, 'the same D chord now leads up to G minor: the hook a third higher, harmonised; the peak'),
    ('home', 4, 'the arpeggio slows; the road ends on the major chord of the same G'),
]
START, BARS = {}, {}
_bar = 1
for ident, bars, intent in SECTIONS:
    song.section(ident, bars, intent=intent)
    START[ident], BARS[ident] = _bar, bars
    _bar += bars


def section_of(bar):
    return next(s for s in START if START[s] <= bar < START[s] + BARS[s])


# ---------------------------------------------------------------- harmony, written once
LOOP_E = [(1, 1, 'Em'), (2, 1, 'Gmaj7/D'), (3, 1, 'Cmaj7'), (4, 1, 'Gmaj7/B'),
          (5, 1, 'Am9'), (6, 1, 'Em/G'), (7, 1, 'Cmaj7'), (8, 1, 'Dsus4'), (8, 3, 'D')]
LOOP_G = [(1, 1, 'Gm'), (2, 1, 'Bbmaj7/F'), (3, 1, 'Ebmaj7'), (4, 1, 'Bbmaj7/D'),
          (5, 1, 'Cm9'), (6, 1, 'Gm/Bb'), (7, 1, 'Ebmaj7'), (8, 1, 'Fsus4'), (8, 3, 'F')]
HARMONY = {
    'ignition': [(1, 1, 'Em'), (3, 1, 'Cmaj7'), (4, 1, 'Dsus4'), (4, 3, 'D')],
    'hook': LOOP_E,
    'verse': [(1, 1, 'Em7'), (3, 1, 'Cmaj7/E'), (5, 1, 'Am7/E'), (7, 1, 'Bm7'), (8, 1, 'D')],
    'ramp': [(1, 1, 'Am7'), (2, 1, 'Bm7'), (3, 1, 'Cmaj7'), (4, 1, 'D')],
    'chorus': LOOP_E,
    'tunnel': [(1, 1, 'Cmaj9'), (3, 1, 'G/B'), (5, 1, 'Am9'), (7, 1, 'F'),
               (9, 1, 'Cmaj7'), (10, 1, 'Em/B'), (11, 1, 'Am9'), (12, 1, 'Bm7')],
    'gate': [(1, 1, 'Cmaj7'), (2, 1, 'D'), (3, 1, 'B7sus4'), (4, 1, 'B7')],
    'return': LOOP_E,
    'upper_deck': LOOP_G,
    'home': [(1, 1, 'Gm'), (2, 1, 'Ebmaj7'), (3, 1, 'Cm9'), (4, 1, 'Gadd9')],
}
for ident in START:
    for b, beat, sym in HARMONY[ident]:
        song.harmony(START[ident] + b - 1, beat, sym)


def pcs(symbol):
    return harm_mod.parse(symbol)['pcs']


def bass_pc(symbol):
    return harm_mod.parse(symbol)['bass']


# ---------------------------------------------------------------- parts
def surge(ident, role, preset, **kw):
    return song.part(ident, role, engine='surge', surge={'preset': preset}, **kw)


def kit(ident, style, kit=None, mix=None):
    return song.part(ident, 'drums', engine='drum_synth', drums=True, kit=dict({'style': style}, **(kit or {})), mix=mix)


def duck(depth, release):
    return {'by': 'kick', 'keys': [36], 'depth_db': depth, 'release_ms': release}


lead = surge('lead', 'melody', 'slowboat/leads/some_analog', keys=(64, 90), mix={
    'level_dbfs': -19, 'highpass': 220, 'lowpass': 14000, 'eq': [{'type': 'high_shelf', 'hz': 7000, 'db': -3}], 'reverb_db': -15,
    'delay': {'beats': 0.75, 'feedback': 0.34, 'send_db': -15, 'ping_pong': True, 'highpass': 500, 'lowpass': 7000}})
lead2 = surge('lead2', 'melody', 'vospi/leads/open_retro_lead', keys=(52, 78), mix={
    'level_dbfs': -26, 'highpass': 120, 'reverb_db': -18, 'pan': -0.5})
lead3 = surge('lead3', 'melody', 'notched_saws', keys=(52, 78), mix={
    'level_dbfs': -26.5, 'highpass': 120, 'reverb_db': -18, 'pan': 0.5})
harm = surge('harm', 'countermelody', 'vospi/leads/open_retro_lead', keys=(60, 88), mix={
    'level_dbfs': -27, 'highpass': 200, 'reverb_db': -16, 'pan': 0.28, 'bus': 'lead'})
keys = surge('keys', 'melody', 'vospi/leads/nice_and_elegant_retro', keys=(55, 80), mix={
    'level_dbfs': -18, 'highpass': 150, 'reverb_db': -16,
    'delay': {'beats': 0.5, 'feedback': 0.25, 'send_db': -20, 'ping_pong': True, 'highpass': 500, 'lowpass': 6000}})
counter = surge('counter', 'countermelody', 'factory/brass/reso_brassy', keys=(48, 76), mix={
    'level_dbfs': -26, 'highpass': 110, 'reverb_db': -17, 'pan': 0.2})
intercom = surge('intercom', 'melody', 'malfunction/brass/dirty_trumpet', keys=(60, 82), mix={
    'level_dbfs': -20, 'highpass': 480, 'lowpass': 7000, 'reverb_db': -14, 'pan': -0.2, 'bus': 'ensemble',
    'effects': [{'type': 'bitcrush', 'bits': 9, 'downsample': 3, 'mix': 0.35}],
    'delay': {'beats': 1.5, 'feedback': 0.42, 'send_db': -11, 'ping_pong': True, 'highpass': 500, 'lowpass': 3500}})
bell = surge('bell', 'accent', 'tnmg/bells/mystical_creature', keys=(67, 96), mix={
    'level_dbfs': -28, 'highpass': 350, 'reverb_db': -12, 'pan': 0.3,
    'delay': {'beats': 0.75, 'feedback': 0.3, 'send_db': -16, 'ping_pong': True, 'highpass': 600}})
arp = surge('arp', 'texture', 'factory/plucks/pie', keys=(45, 80), mix={
    'level_dbfs': -24, 'highpass': 80, 'reverb_db': -22, 'duck': duck(3, 180),
    'delay': {'beats': 0.75, 'feedback': 0.3, 'send_db': -15, 'ping_pong': True, 'highpass': 400, 'lowpass': 8000}})
spark = surge('spark', 'texture', 'fantasy_bell', keys=(60, 90), mix={
    'level_dbfs': -32, 'highpass': 170, 'reverb_db': -16, 'move': {'type': 'swing', 'beats': 4, 'width': 0.6}})
stabs = surge('stabs', 'rhythm', 'factory/brass/synth_brass_3', keys=(52, 76), mix={
    'level_dbfs': -26, 'highpass': 110, 'reverb_db': -17, 'duck': duck(3, 180),
    'surge_fx': [{'type': 'chorus', 'params': {'modulation_rate': 0.5, 'output_mix': 35}}]})
pad = surge('pad', 'harmony', 'juno_60_strings', keys=(48, 79), mix={
    'level_dbfs': -24, 'highpass': 90, 'reverb_db': -16, 'duck': duck(5, 280),
    'surge_fx': [{'type': 'chorus', 'params': {'modulation_rate': 0.4, 'output_mix': 30}}]})
gauze = surge('gauze', 'harmony', 'tnmg/pads/translucent', keys=(55, 84), mix={
    'level_dbfs': -29, 'highpass': 150, 'reverb_db': -12, 'duck': duck(5, 280)})
bass = surge('bass', 'bass', 'giana_brotherz/basses/x0x_bassline', keys=(26, 60), mix={
    'level_dbfs': -19, 'highpass': 25, 'reverb_db': None, 'width': 0.3, 'saturate': 0.2, 'duck': duck(4, 180)})
sub = song.part('sub', 'bass', engine='synth', synth={'preset': 'sub_bass'}, keys=(24, 48), mix={
    'level_dbfs': -25, 'highpass': 20, 'lowpass': 160, 'reverb_db': None, 'duck': duck(4, 180)})

kick = kit('kick', '909', {'tune': -1}, {'level_dbfs': -18.5, 'reverb_db': None, 'saturate': 0.15})
snare = kit('snare', '909', {'tune': -2, 'decay': 1.2, 'gated_ms': 330, 'gated_db': 0}, {
    'level_dbfs': -20, 'highpass': 110, 'lowpass': 12000, 'eq': [{'type': 'high_shelf', 'hz': 6000, 'db': -3}, [200, 2]],
    'reverb_db': -18, 'space': 'plate'})
snare2 = song.part('snare2', 'drums', 'default 128:16', drums=True, mix={
    'level_dbfs': -25, 'highpass': 130, 'reverb_db': None,
    'surge_fx': [{'type': 'reverb_2', 'params': {'pre_delay': 5, 'reverb_decay_time': 1.4, 'reverb_room_size': -20, 'output_mix': 48}}],
    'gate': {'pattern': '....xxx.....xxx.', 'step_beats': 0.25, 'depth_db': 50}})
tile = kit('tile', '808', {'tune': -3, 'decay': 1.5, 'gated_ms': 560, 'gated_db': 0}, {
    'level_dbfs': -18, 'highpass': 100, 'lowpass': 11000, 'reverb_db': -14, 'space': 'hall'})
roll = kit('roll', '909', None, {'level_dbfs': -26, 'highpass': 220, 'reverb_db': -20, 'space': 'plate'})
hats = kit('hats', '909', None, {'level_dbfs': -31, 'highpass': 400, 'reverb_db': -26, 'pan': 0.15})
toms = kit('toms', '808', {'decay': 0.8}, {'level_dbfs': -18, 'highpass': 55, 'reverb_db': -12, 'space': 'plate'})
crash = kit('crash', '909', None, {'level_dbfs': -12, 'level_mode': 'peak', 'highpass': 300, 'reverb_db': -18, 'space': 'hall'})
thimble = kit('thimble', '808', None, {
    'level_dbfs': -32, 'highpass': 500, 'reverb_db': -16, 'pan': -0.35,
    'delay': {'beats': 0.75, 'feedback': 0.4, 'send_db': -10, 'ping_pong': True, 'highpass': 600}})
riser = song.part('riser', 'effect', engine='synth', synth={'preset': 'noise_riser'}, keys=(48, 84), mix={
    'level_dbfs': -15, 'level_mode': 'peak', 'highpass': 250, 'reverb_db': -18})
rev = song.part('rev', 'effect', engine='synth', synth={'preset': 'reverse_cymbal'}, keys=(48, 84), mix={
    'level_dbfs': -13, 'level_mode': 'peak', 'highpass': 400, 'reverb_db': -20})
fall = song.part('fall', 'effect', engine='synth', synth={'preset': 'downlifter'}, keys=(36, 84), mix={
    'level_dbfs': -13, 'level_mode': 'peak', 'highpass': 120, 'reverb_db': -14})

# ---------------------------------------------------------------- the hook
# (bar of 8, beat, pitch in E minor, beats, velocity).  Three rungs up, hold over the bar line, two rungs back.
RUNG1 = [(1, 1, 'B4', .5, 92), (1, 1.5, 'D5', .5, 92), (1, 2, 'E5', 1.5, 102), (1, 3.5, 'F#5', 1, 98),
         (1, 4.5, 'G5', 2.25, 108)]
TAIL1 = [(2, 3, 'F#5', .5, 94), (2, 3.5, 'D5', 1, 92)]
TAIL1B = [(2, 3, 'F#5', .5, 95), (2, 3.5, 'D5', .5, 92), (2, 4, 'E5', .75, 94)]
RUNG2 = [(3, 1, 'B4', .5, 93), (3, 1.5, 'D5', .5, 93), (3, 2, 'E5', 1.5, 103), (3, 3.5, 'G5', 1, 100),
         (3, 4.5, 'A5', 1.5, 110), (4, 2, 'G5', 1, 100)]
TAIL2 = [(4, 3, 'F#5', .5, 94), (4, 3.5, 'B4', 1, 92)]
TAIL2B = [(4, 3, 'F#5', .5, 95), (4, 3.5, 'D5', .5, 92), (4, 4, 'B4', .75, 92)]
STEP5 = [(5, 1, 'C5', .5, 92), (5, 1.5, 'E5', .5, 94), (5, 2, 'G5', 1, 102), (5, 3, 'F#5', .5, 95), (5, 3.5, 'E5', 1.25, 94)]
STEP6 = [(6, 1, 'B4', .5, 93), (6, 1.5, 'E5', .5, 95), (6, 2, 'G5', 1, 103)]
CLIMB_LOW = [(6, 3, 'F#5', .5, 96), (6, 3.5, 'G5', 1, 100), (6, 4.5, 'A5', 1.5, 110),
             (7, 2, 'G5', 1, 100), (7, 3, 'E5', .5, 94), (7, 3.5, 'G5', 1.25, 98)]
CLIMB_HIGH = [(6, 3, 'G5', .5, 98), (6, 3.5, 'A5', 1, 104), (6, 4.5, 'B5', 1.5, 116),
              (7, 2, 'A5', .5, 104), (7, 2.5, 'G5', 1, 102), (7, 3.5, 'E5', .5, 94), (7, 4, 'G5', .75, 98)]
CLOSE = [(8, 1, 'G5', 2, 104), (8, 3, 'F#5', 1.25, 98)]
CLOSE_ON = [(8, 1, 'G5', 2, 108), (8, 3, 'F#5', 2, 104)]
HOOK_1 = RUNG1 + TAIL1 + RUNG2 + TAIL2 + STEP5 + STEP6 + CLIMB_LOW + CLOSE
HOOK_2 = RUNG1 + TAIL1B + RUNG2 + TAIL2B + STEP5 + STEP6 + CLIMB_LOW + CLOSE
HOOK_3 = RUNG1 + TAIL1 + RUNG2 + TAIL2B + STEP5 + STEP6 + CLIMB_HIGH + CLOSE
HOOK_4 = RUNG1 + TAIL1B + RUNG2 + TAIL2B + STEP5 + STEP6 + CLIMB_HIGH + CLOSE_ON


def play(part, notes, first_bar, shift=0, gain=0, phrase=None):
    for b, beat, p, beats, v in notes:
        part.note(first_bar + b - 1, beat, pitch_of(p) + shift, beats, velocity=max(1, min(127, round(v + gain))),
                  **({'phrase': phrase(b)} if phrase else {}))


def phrases(name):
    return lambda b: f'{name}_{1 if b <= 2 else 2 if b <= 4 else 3 if b <= 6 else 4}'


play(lead, HOOK_1, START['hook'], phrase=phrases('hook'))
play(lead, HOOK_2, START['chorus'], gain=2, phrase=phrases('chorus'))
play(lead, HOOK_3, START['return'], gain=4, phrase=phrases('return'))
play(lead, HOOK_4, START['upper_deck'], shift=3, gain=7, phrase=phrases('upper'))
lead.note(START['home'], 1, 'G5', 4, velocity=108, phrase='upper_4')
# the last look back: the first rung once more, under the slowing arpeggio
for beat, p, beats, v in [(1, 'D5', .5, 74), (1.5, 'F5', .5, 72), (2, 'G5', 2.5, 78)]:
    lead.note(START['home'] + 2, beat, p, beats, velocity=v, phrase='home')
lead.note(START['home'] + 3, 1, 'B4', 3, velocity=70, phrase='home')

# the ramp: the same three rungs, each bar one rung higher, then shorter
RAMP = [(1, 1, 'C5', .5, 84), (1, 1.5, 'D5', .5, 84), (1, 2, 'E5', 1.5, 92),
        (2, 1, 'D5', .5, 87), (2, 1.5, 'E5', .5, 87), (2, 2, 'F#5', 1.5, 95),
        (3, 1, 'E5', .5, 90), (3, 1.5, 'F#5', .5, 90), (3, 2, 'G5', 1, 97), (3, 3, 'E5', .5, 92), (3, 3.5, 'F#5', .5, 94),
        (3, 4, 'G5', 1, 99), (4, 1, 'F#5', .5, 98), (4, 1.5, 'G5', .5, 98), (4, 2, 'A5', 1.5, 106)]
play(lead, RAMP, START['ramp'], phrase=lambda b: f'ramp_{b}')

# octave below in the return and the upper deck
for double in (lead2, lead3):       # the same line on two sounds, one to each side
    play(double, HOOK_3, START['return'], shift=-12, gain=-4, phrase=phrases('return'))
    play(double, HOOK_4, START['upper_deck'], shift=3 - 12, gain=-2, phrase=phrases('upper'))
    double.note(START['home'], 1, 'G4', 4, velocity=96, phrase='upper_4')

# the harmony voice of the upper deck, written under the lead (G minor, already at pitch)
HARM = [(1, 1, 'Bb4', .5, 84), (1, 1.5, 'Bb4', .5, 84), (1, 2, 'D5', 1.5, 92), (1, 3.5, 'D5', 1, 90), (1, 4.5, 'F5', 2.25, 96),
        (2, 3, 'F5', .5, 88), (2, 3.5, 'D5', .5, 86), (2, 4, 'D5', .75, 86),
        (3, 1, 'Bb4', .5, 85), (3, 1.5, 'Bb4', .5, 85), (3, 2, 'D5', 1.5, 93), (3, 3.5, 'G5', 1, 92), (3, 4.5, 'F5', 1.5, 98),
        (4, 2, 'F5', 1, 92), (4, 3, 'F5', .5, 88), (4, 3.5, 'D5', .5, 86), (4, 4, 'Bb4', .75, 84),
        (5, 1, 'C5', .5, 85), (5, 1.5, 'Eb5', .5, 86), (5, 2, 'G5', 1, 94), (5, 3, 'F5', .5, 90), (5, 3.5, 'Eb5', 1.25, 88),
        (6, 1, 'Bb4', .5, 86), (6, 1.5, 'D5', .5, 88), (6, 2, 'G5', 1, 95), (6, 3, 'G5', .5, 92), (6, 3.5, 'A5', 1, 96),
        (6, 4.5, 'Bb5', 1.5, 106),
        (7, 2, 'G5', .5, 98), (7, 2.5, 'G5', 1, 96), (7, 3.5, 'Bb4', .5, 90), (7, 4, 'G5', .75, 92),
        (8, 1, 'F5', 2, 98), (8, 3, 'F5', 2, 96)]
play(harm, HARM, START['upper_deck'], phrase=phrases('upper'))
harm.note(START['home'], 1, 'D5', 4, velocity=92, phrase='upper_4')

# the verse tune: repeated notes, as one speaks into a grille; the last phrase opens upwards
VERSE = [(1, 2, 'B4', .5, 84), (1, 2.5, 'B4', .5, 80), (1, 3, 'A4', .5, 84), (1, 3.5, 'G4', 1, 90), (1, 4.5, 'E4', .5, 80),
         (2, 1, 'G4', 1.5, 88), (2, 2.5, 'B4', 1, 86),
         (3, 2, 'C5', .5, 85), (3, 2.5, 'C5', .5, 81), (3, 3, 'B4', .5, 85), (3, 3.5, 'G4', 1, 90), (3, 4.5, 'E4', .5, 80),
         (4, 1, 'G4', 1.5, 88), (4, 2.5, 'E4', 1, 82),
         (5, 2, 'C5', .5, 88), (5, 2.5, 'C5', .5, 84), (5, 3, 'D5', .5, 88), (5, 3.5, 'E5', 1, 96), (5, 4.5, 'D5', .5, 88),
         (6, 1, 'C5', 1.5, 92), (6, 2.5, 'A4', 1, 86),
         (7, 2, 'D5', .5, 90), (7, 2.5, 'D5', .5, 86), (7, 3, 'E5', .5, 90), (7, 3.5, 'F#5', 1, 98), (7, 4.5, 'D5', .5, 90),
         (8, 1, 'E5', 1, 96), (8, 2, 'D5', 1.5, 92)]
play(keys, VERSE, START['verse'], phrase=phrases('verse'))

# the bell: answers in the verse and in the tunnel
BELL = [('verse', [(2, 3.5, 'E5', .5, 72), (2, 4, 'G5', .5, 76), (2, 4.5, 'B5', .75, 82),
                   (4, 3.5, 'G5', .5, 74), (4, 4, 'E5', .5, 72), (4, 4.5, 'C5', .75, 76),
                   (6, 3.5, 'E5', .5, 74), (6, 4, 'A5', .5, 80), (6, 4.5, 'C6', .75, 86)]),
        ('tunnel', [(2, 2, 'G5', .5, 72), (2, 2.5, 'E5', .5, 70), (2, 3, 'D5', 1.5, 76),
                    (4, 2, 'G5', .5, 74), (4, 2.5, 'D5', .5, 70), (4, 3, 'B5', 1.5, 78),
                    (6, 2, 'B5', .5, 76), (6, 2.5, 'G5', .5, 72), (6, 3, 'E5', 1.5, 78),
                    (8, 2, 'C6', .5, 80), (8, 2.5, 'A5', .5, 76), (8, 3, 'F5', 1.5, 80)]),
        ('home', [(2, 3, 'D6', .5, 70), (2, 3.5, 'Bb5', .5, 66), (2, 4, 'G5', 1, 64), (4, 2, 'D6', 2.5, 62)])]
for ident, notes in BELL:
    play(bell, notes, START[ident], phrase=lambda b, i=ident: f'bell_{i}_{b}')

# the intercom: the hook's first three notes and no more, asked again each time from another place
CALL = [(1, 2, 'B4', .5, 88), (1, 2.5, 'D5', .5, 88), (1, 3, 'E5', 2, 96),
        (3, 2, 'B4', .5, 86), (3, 2.5, 'D5', .5, 88), (3, 3, 'G5', 2, 96),
        (5, 2, 'C5', .5, 88), (5, 2.5, 'E5', .5, 90), (5, 3, 'G5', 2, 98),
        (7, 2, 'C5', .5, 88), (7, 2.5, 'E5', .5, 90), (7, 3, 'F5', 2, 100),
        (9, 2, 'B4', .5, 88), (9, 2.5, 'D5', .5, 88), (9, 3, 'E5', 1.5, 94),
        (10, 2, 'B4', .5, 90), (10, 2.5, 'E5', .5, 90), (10, 3, 'G5', 1.5, 96),
        (11, 2, 'C5', .5, 92), (11, 2.5, 'E5', .5, 92), (11, 3, 'G5', 1.5, 98),
        (12, 2, 'D5', .5, 94), (12, 2.5, 'E5', .5, 94), (12, 3, 'F#5', 1.5, 100)]
play(intercom, CALL, START['tunnel'], phrase=lambda b: f'call_{b}')
CALL_GATE = [(1, 1, 'C5', .5, 92), (1, 1.5, 'D5', .5, 92), (1, 2, 'E5', 1.5, 98),
             (2, 1, 'D5', .5, 95), (2, 1.5, 'E5', .5, 95), (2, 2, 'F#5', 1.5, 101),
             (3, 1, 'E5', .5, 98), (3, 1.5, 'F#5', .5, 98), (3, 2, 'A5', 1, 104), (3, 3, 'E5', .5, 99), (3, 3.5, 'F#5', .5, 100),
             (3, 4, 'A5', 1, 106), (4, 1, 'F#5', .5, 104), (4, 1.5, 'D#5', .5, 104), (4, 2, 'B4', .5, 104),
             (4, 2.5, 'D#5', .5, 106), (4, 3, 'F#5', .75, 112)]
play(intercom, CALL_GATE, START['gate'], phrase=lambda b: f'gate_{b}')

# the counter line: short answers in the chorus, a line of its own in the return and above
COUNTER_CH = [(2, 1, 'D4', .5, 88), (2, 1.5, 'E4', .5, 88), (2, 2, 'G4', 1.5, 96),
              (4, 1, 'B3', .5, 88), (4, 1.5, 'D4', .5, 88), (4, 2, 'G4', 1.5, 96),
              (7, 1, 'C4', .5, 90), (7, 1.5, 'E4', .5, 90), (7, 2, 'G4', 1.5, 98),
              (8, 3, 'D4', .5, 92), (8, 3.5, 'F#4', .5, 94), (8, 4, 'A4', 1, 100)]
COUNTER_RT = [(1, 1, 'E4', 3, 88), (1, 4, 'D4', 1, 86), (2, 1, 'G4', 1, 92), (2, 2, 'B4', 1, 96), (2, 3, 'A4', 1, 92), (2, 4, 'G4', 1, 88),
              (3, 1, 'G4', 2, 88), (3, 3, 'E4', 2, 86), (4, 1, 'D4', 1, 90), (4, 2, 'E4', 1, 88), (4, 3, 'D4', 1, 88), (4, 4, 'G3', 1, 86),
              (5, 1, 'C4', 2, 88), (5, 3, 'E4', 1, 88), (5, 4, 'F#4', 1, 88), (6, 1, 'G4', 2, 94), (6, 3, 'B4', 2, 98),
              (7, 1, 'E4', 1, 92), (7, 2, 'G4', 1, 94), (7, 3, 'B4', 1, 98), (7, 4, 'A4', 1, 94), (8, 1, 'A4', 2, 96)]
play(counter, COUNTER_CH, START['chorus'], phrase=lambda b: f'answer_{b}')
play(counter, COUNTER_RT + [(8, 3, 'A4', 1, 94), (8, 4, 'F#4', 1, 94)], START['return'], phrase=phrases('counter'))
play(counter, COUNTER_RT + [(8, 3, 'A4', 2, 100)], START['upper_deck'], shift=3, gain=4, phrase=phrases('counter_up'))
counter.note(START['home'], 1, 'Bb4', 3, velocity=90, phrase='counter_up_4')

# ---------------------------------------------------------------- chordal parts
CHANGES = song.changes()
SYMBOLS = [s for _, _, s, _ in CHANGES]
TUNES = ('lead', 'lead2', 'harm', 'keys', 'intercom', 'counter', 'bell')


def heard(parts, least=0.5):
    """For each chord, the pitches these parts sound in it for at least `least` beats."""
    out = []
    for bar, beat, _, beats in CHANGES:
        a = (bar - 1) * 4 + beat - 1
        found = set()
        for t in song.project['tracks']:
            if t['id'] in parts:
                found |= {n['pitch'] for n in t['notes'] if min(n['on'] + n['duration'], a + beats) - max(n['on'], a) >= least - 1e-6}
        out.append(sorted(found))
    return out


TUNE_PITCHES = heard(TUNES)


def plain(symbol, bar, part):
    """What the chordal parts play of a chord: the major sevenths of G and B flat are the tune's own, left to it."""
    s = symbol.replace('Gmaj7', 'G').replace('Bbmaj7', 'Bb')
    if part != 'pad':
        if symbol == 'Am9' and part == 'gauze' and section_of(bar) == 'tunnel':
            return 'Em'             # its upper half: E G B over the pad's A
        s = s.replace('Am9', 'Am7').replace('Cm9', 'Cm7').replace('Cmaj9', 'Cmaj7')
    return 'Cm7' if symbol == 'Cm9' and section_of(bar) == 'home' else s


def voiced(part, voices, low, high, against):
    return voice_lead([plain(sym, bar, part) for bar, _, sym, _ in CHANGES], voices=voices, low=low, high=high, against=against)


PAD_V = voiced('pad', 4, 53, 69, TUNE_PITCHES)
GAUZE_V = voiced('gauze', 3, 64, 79, [a + b for a, b in zip(TUNE_PITCHES, PAD_V)])
STAB_V = voiced('stabs', 3, 55, 71, TUNE_PITCHES)


def tied(part, voicings, sections, vel, longest=16.0):
    """Hold each chord; a tone the next chord shares is not struck again (up to `longest` beats) within a section."""
    live = {}   # pitch -> (start in beats, velocity)

    def close(p, at):
        s, v = live.pop(p)
        part.note(int(s // 4) + 1, s % 4 + 1, p, at - s, velocity=v)
    before = None
    for (bar, beat, _, _), voicing in zip(CHANGES, voicings):
        at = (bar - 1) * 4 + beat - 1
        sec = section_of(bar)
        if sec != before:              # the gate's chords stop a beat early: a breath before the return
            for p in list(live):
                close(p, at - (1 if before == 'gate' else 0))
        before = sec
        if sec not in sections:
            continue
        for p in list(live):
            if p not in voicing or at - live[p][0] >= longest:
                close(p, at)
        for k, p in enumerate(voicing):
            if p not in live:
                live[p] = (at, vel[sec] + (3 if k == len(voicing) - 1 else 0))
    for p in list(live):
        close(p, 68 * 4)


tied(pad, PAD_V, set(START), {'ignition': 62, 'hook': 72, 'verse': 62, 'ramp': 70, 'chorus': 78, 'tunnel': 74, 'gate': 78,
                              'return': 84, 'upper_deck': 88, 'home': 70})
GAUZE_VEL = {'tunnel': 74, 'gate': 80, 'return': 82, 'upper_deck': 88, 'home': 66}
tied(gauze, GAUZE_V, set(GAUZE_VEL), GAUZE_VEL)

VOICE = {(bar, beat): v for (bar, beat, _, _), v in zip(CHANGES, STAB_V)}


def stab_at(bar, beat):
    return VOICE[max(k for k in VOICE if k <= (bar, beat))]


for ident, hits in [('chorus', [(1, .5, 92), (2.5, .5, 84), (4, .5, 88)]), ('return', [(1, .5, 98), (2.5, .5, 90), (4, .5, 94)]),
                    ('upper_deck', [(1, .5, 102), (2.5, .5, 94), (4, .5, 98)])]:
    for i in range(8):
        bar = START[ident] + i
        for beat, beats, v in hits:
            if (i in (3, 7) if ident != 'chorus' else i == 7) and beat == 4:
                continue
            stabs.chord(bar, beat, stab_at(bar, beat), beats, velocity=v)
        if ident == 'chorus' and i == 3:
            stabs.chord(bar, 3.5, stab_at(bar, 3.5), .4, velocity=86)
        if ident != 'chorus' and i == 1:
            stabs.chord(bar, 3.5, stab_at(bar, 3.5), .4, velocity=hits[1][2])
        if ident != 'chorus' and i == 3:       # the push: the next chord an eighth early
            stabs.chord(bar, 4.5, stab_at(bar + 1, 1), .5, velocity=hits[0][2])
        if ident != 'chorus' and i == 7:
            stabs.chord(bar, 4, stab_at(bar, 4), 1, velocity=hits[0][2])
stabs.chord(START['home'], 1, stab_at(START['home'], 1), 1.5, velocity=100)
for i in range(4):                             # the ramp: off-beat stabs, closer together
    for beat in ([2.5, 4.5] if i < 2 else [1.5, 2.5, 3.5, 4.5] if i == 2 else [1.5, 2.5]):
        stabs.chord(START['ramp'] + i, beat, stab_at(START['ramp'] + i, beat), .4, velocity=66 + 4 * i)


# ---------------------------------------------------------------- arpeggio: the ball and the bumper
def arp_tones(bar, beat):
    """Four rungs and the bumper: the note the loop's chords share (B4 in E minor, D5 in G minor) where the chord has it."""
    s = pcs(song.chord_at(bar, beat))
    top = 74 if section_of(bar) in ('upper_deck', 'home') else 71
    bumper = top if top % 12 in s else max(p for p in range(60, top + 1) if p % 12 in s)
    below = [p for p in range(52, bumper) if p % 12 in s][:4]
    while len(below) < 4:
        below.insert(0, max(p for p in range(40, below[0]) if p % 12 in s))
    return below, bumper


# sixteen steps: B the bumper, 0-3 the rungs below it, . a rest
P_BUMP = 'B01B12B2B02B1332'      # 3+3+2+3+3+2: the bumper starts each group
P_RISE = '01B12B2B02B13B32'      # the same grouping, the bumper ends it
P_CLIMB = '0123123B23B3B3BB'
P_TRES = '0..2..B.1..3..2.'      # tresillo, for the verse
P_SPARSE = '0.....B.....2...'    # dotted quarters, for the tunnel
P_EIGHTH = '0.2.B.3.1.3.B.2.'


def arpeggio(bar, pattern, accent, soft, length=.24, part=arp, shift=0):
    for step, c in enumerate(pattern):
        if c == '.':
            continue
        beat = 1 + step * .25
        rungs, bumper = arp_tones(bar, beat)
        p = bumper if c == 'B' else rungs[int(c)]
        v = accent if (c == 'B' or step == 0) else soft + (4 if step % 4 == 0 else 0)
        part.note(bar, beat, p + shift, length, velocity=v)


for i in range(4):
    arpeggio(START['ignition'] + i, P_BUMP if i % 2 == 0 else P_RISE, 84 + 2 * i, 64 + 2 * i)
for i in range(8):
    arpeggio(START['hook'] + i, P_CLIMB if i == 7 else (P_BUMP, P_BUMP, P_RISE, P_BUMP)[i % 4], 88, 68)
for i in range(8):
    arpeggio(START['verse'] + i, P_EIGHTH if i in (3, 7) else P_TRES, 82, 68, length=.4)
for i in range(4):
    arpeggio(START['ramp'] + i, P_CLIMB if i % 2 == 0 else P_CLIMB[::-1], 80 + 3 * i, 64 + 3 * i)
for i in range(8):
    arpeggio(START['chorus'] + i, P_CLIMB if i == 7 else (P_RISE, P_BUMP, P_RISE, P_CLIMB)[i % 4], 94, 75)
for i in range(2, 8):
    arpeggio(START['tunnel'] + i, P_SPARSE, 76, 66, length=.5)
for i in range(8, 12):
    arpeggio(START['tunnel'] + i, P_EIGHTH, 78, 66, length=.4)
for i in range(4):
    arpeggio(START['gate'] + i, (P_RISE, P_RISE, P_CLIMB, P_CLIMB[:12] + '....')[i], 84 + 5 * i, 68 + 5 * i)
for ident in ('return', 'upper_deck'):
    for i in range(8):
        arpeggio(START[ident] + i, P_CLIMB if i == 7 else (P_BUMP, P_RISE)[i % 2], *((95, 74) if ident == 'return' else (102, 83)))
arpeggio(START['home'], P_BUMP, 84, 66)
arpeggio(START['home'] + 1, P_EIGHTH, 76, 62, length=.4)
arpeggio(START['home'] + 2, '0..2..B.....2...', 70, 58, length=.5)
arpeggio(START['home'] + 3, '0...2...B.......', 62, 54, length=1.0)
# the high arpeggio of the return: an octave up, answering the tresillo
for ident in ('return', 'upper_deck'):
    for i in range(8):
        arpeggio(START[ident] + i, '..B..2..B..3..B.' if i % 2 == 0 else '..3..B..2..B..3.', *((82, 74) if ident == 'return' else (90, 82)), length=.3, part=spark, shift=12)


# ---------------------------------------------------------------- bass
def root(bar, beat):
    pc = bass_pc(song.chord_at(bar, beat))
    if section_of(bar) == 'upper_deck' and pc == 7:
        return 43
    return 36 + pc if pc <= 6 else 24 + pc        # G1 (31) to F#2 (42)


def eighths(bar, accents, base, last=(), octave=(), length=.36):
    for k in range(8):
        beat = 1 + k * .5
        p = root(bar, beat) + (12 if k in octave else 0)
        if k >= 8 - len(last):
            p = pitch_of(last[k - (8 - len(last))])
        bass.note(bar, beat, p, length, velocity=base + (14 if k in accents else 0))


for i in range(8):       # hook: steady eighths, pillars by the road; approach notes into the leaps
    eighths(START['hook'] + i, (0, 3, 6), 84, last={5: ['A1', 'B1'], 7: ['F#2']}.get(i, ()))
for i in range(8):       # verse: an E pedal under the changing chords
    bar = START['verse'] + i
    if i < 6:
        for k in range(8):
            bass.note(bar, 1 + k * .5, 28 + (12 if k % 2 else 0), .34, velocity=84 if k in (0, 4) else 74 if k in (3, 7) else 68)
    else:
        eighths(bar, (0, 3, 6), 78, octave=(3,), last={7: ['C2', 'B1']}.get(i, ()))
for i in range(4):       # ramp: a rung a bar, A B C D
    eighths(START['ramp'] + i, (0, 4), 77 + 3 * i, last={3: ['D2', 'F#2']}.get(i, ()))
for i in range(8):       # chorus: octaves in eighths
    eighths(START['chorus'] + i, (0, 2, 4, 6), 84, octave=(1, 3, 5, 7), last={5: ['B1']}.get(i, ()))


def gallop(bar, base):
    """One eighth and two sixteenths a beat, the second sixteenth an octave up on beats 2 and 4."""
    for q in range(4):
        r = root(bar, 1 + q)
        bass.note(bar, 1 + q, r, .34, velocity=base + 12)
        bass.note(bar, 1.5 + q, r, .16, velocity=base - 2)
        bass.note(bar, 1.75 + q, r + 12 if q in (1, 3) else r, .16, velocity=base + (4 if q in (1, 3) else -4))


for ident in ('return', 'upper_deck'):
    for i in range(8):
        gallop(START[ident] + i, 86 if ident == 'return' else 93)
for k in range(8):       # home: eighths, then long, then out
    bass.note(START['home'], 1 + k * .5, 31 + (12 if k in (3, 7) else 0), .36, velocity=92 - 3 * k)
bass.note(START['home'] + 1, 1, 'Eb2', 2.5, velocity=76)
bass.note(START['home'] + 1, 3.5, 'D2', .5, velocity=70)
bass.note(START['home'] + 2, 1, 'C2', 3, velocity=72)
bass.note(START['home'] + 2, 4, 'A1', 1, velocity=68)
bass.note(START['home'] + 3, 1, 'G1', 4, velocity=70)


def sub_pitch(bar, beat):
    p = root(bar, beat)
    while p > 39:
        p -= 12
    return p


for i in range(12):      # tunnel: half time
    bar = START['tunnel'] + i
    sub.note(bar, 1, sub_pitch(bar, 1), 2.25, velocity=96)
    sub.note(bar, 3.5, sub_pitch(bar, 3.5), 1.25 if i % 2 == 0 else .5, velocity=88)
    if i % 2 == 1:
        sub.note(bar, 4.25, sub_pitch(bar, 4), .75, velocity=86)
for ident in ('return', 'upper_deck'):
    for i in range(8):
        bar = START[ident] + i
        for beat, beats in ([(1, 3.9)] if i != 7 else [(1, 1.95), (3, 1.9)]):
            sub.note(bar, beat, sub_pitch(bar, beat), beats, velocity=96)


# ---------------------------------------------------------------- drums
def hit(part, bar, beats, key, vel, length=.2):
    for b in beats:
        beat, v = b if isinstance(b, tuple) else (b, vel)
        part.note(bar, beat, key, length, velocity=v)


FULL_FILL = [(3, 50, 92), (3.25, 50, 84), (3.5, 48, 96), (3.75, 48, 86), (4, 47, 100), (4.25, 45, 94), (4.5, 43, 106), (4.75, 41, 100)]
SHORT_FILL = [(4, 48, 92), (4.25, 47, 88), (4.5, 45, 98), (4.75, 43, 96)]


def fill(bar, notes, gain=0):
    for beat, key, v in notes:
        toms.note(bar, beat, key, .24, velocity=v + gain)


# ignition: a pickup only
fill(4, FULL_FILL)
hit(snare, 4, [2], 38, 88)
hit(hats, 3, [(1 + .5 * k, 62 if k % 2 else 74) for k in range(8)], 42, 70)
hit(hats, 4, [(1 + .5 * k, 66 if k % 2 else 78) for k in range(4)], 42, 70)
for i in range(8):       # hook
    bar, last = START['hook'] + i, i == 7
    hit(kick, bar, [(1, 110), (3, 106), (3.5, 92)] if i % 2 == 0 else [(1, 110), (2.75, 90), (3, 104)], 36, 108)
    hit(snare, bar, [2] if last else [2, 4], 38, 104)
    hit(hats, bar, [(1 + .5 * k, 62 if k % 2 else 80) for k in range(4 if last else 8) if not (i % 2 == 1 and k == 7)], 42, 70)
    if i % 2 == 1 and not last:
        hit(hats, bar, [4.5], 46, 78, length=.45)
fill(START['hook'] + 7, FULL_FILL)
for i in range(8):       # verse
    bar = START['verse'] + i
    hit(kick, bar, [(1, 98), (3, 92)] + ([(2.75, 76)] if i % 2 else []), 36, 100)
    hit(snare, bar, [2, 4], 38, 88)
    hit(hats, bar, [(1.5, 66), (2.5, 60), (3.5, 68), (4.5, 62)], 42, 64)
    hit(thimble, bar, [(1.75, 66), (2.5, 78), (3.75, 64), (4.5, 80)] if i % 2 == 0 else [(1.75, 66), (2.5, 78), (3.25, 60), (4, 82), (4.75, 66)], 37, 70)
fill(START['verse'] + 7, SHORT_FILL)
for i in range(4):       # ramp
    bar = START['ramp'] + i
    hit(kick, bar, [1, 2, 3, 4] if i < 3 else [1, 1.5, 2, 2.5], 36, 94 + 3 * i)
    hit(snare, bar, [2, 4] if i < 3 else [2, 2.75], 38, 94 + 3 * i)
    if i < 2:
        hit(hats, bar, [(1 + .5 * k, 64 if k % 2 else 78) for k in range(8)], 42, 70)
    else:
        hit(hats, bar, [(1 + .25 * k, 81 if k % 4 == 0 else 59) for k in range(16 if i == 2 else 8)], 42, 70)
fill(START['ramp'] + 3, FULL_FILL, 4)
for i in range(8):       # chorus: four on the floor
    bar, last = START['chorus'] + i, i == 7
    hit(kick, bar, [(1, 112), (2, 102), (3, 106)] if last else [(1, 112), (2, 102), (3, 110), (4, 102)], 36, 108)
    hit(snare, bar, [2] if last else [2, 4], 38, 108)
    hit(snare2, bar, [2] if last else [2, 4], 38, 100)
    hit(hats, bar, [(1 + .25 * k, 82 if k % 4 == 0 else 72 if k % 4 == 2 else 54) for k in range(8 if last else 16) if not (i == 3 and k in (14, 15))], 42, 70)
    if i == 3:
        hit(hats, bar, [4.5], 46, 82, length=.45)
fill(START['chorus'] + 3, [(4, 47, 92), (4.5, 43, 98)])
fill(START['chorus'] + 7, FULL_FILL)
for i in range(12):      # tunnel: half time
    bar = START['tunnel'] + i
    hit(kick, bar, [(1, 108)] + ([(2.75, 86)] if i % 2 else []) + ([(4.5, 78)] if i % 4 == 2 else []), 36, 108)
    hit(tile, bar, [(3, 116 if i % 4 == 3 else 112)], 38, 110)
    hit(thimble, bar, [(1.75, 70), (2.5, 82), (4, 72)] if i % 2 == 0 else [(1.75, 70), (2.5, 80), (3.75, 60), (4.5, 84)], 37, 70)
    if i >= 4:
        hit(hats, bar, [(1.5, 56), (2.5, 62), (3.5, 56), (4.5, 64)] if i < 8 else [(1 + .5 * k, 52 if k % 2 == 0 else 68) for k in range(8)], 42, 60)
fill(START['tunnel'] + 7, [(4, 45, 84), (4.5, 41, 92)])
fill(START['tunnel'] + 11, [(3.5, 50, 84), (4, 47, 90), (4.5, 43, 98)])
g = START['gate']        # gate: the roll doubles and stops a beat before the downbeat
for q in range(4):
    roll.note(g, 1 + q, 38, .2, velocity=64 + 2 * q)
for k in range(8):
    roll.note(g + 1, 1 + k * .5, 38, .2, velocity=(70 if k % 2 == 0 else 64) + 2 * k)
for k in range(16):
    roll.note(g + 2, 1 + k * .25, 38, .15, velocity=(74 if k % 2 == 0 else 64) + k)
for k in range(8):
    roll.note(g + 3, 1 + k * .25, 38, .15, velocity=(86 if k % 2 == 0 else 78) + 2 * k)
for k in range(6):
    roll.note(g + 3, 3 + k * .125, 38, .1, velocity=100 + 3 * k)
for i in range(3):
    hit(thimble, g + i, [(1.75, 70), (2.5, 80), (3.25, 70), (4, 82), (4.75, 70)], 37, 70)
for ident in ('return', 'upper_deck'):
    for i in range(8):
        bar, last = START[ident] + i, i == 7
        hit(kick, bar, [(1, 116), (2, 106), (3, 110), (3.5, 98)] if last else [(1, 116), (2, 106), (3, 114), (4, 106)] + ([(4.75, 88)] if i % 2 else []), 36, 110)
        hit(snare, bar, [(2, 112)] if last else [(2, 112), (4, 114), (3.75, 62) if i % 2 == 0 else (1.75, 60)], 38, 112)
        hit(snare, bar, [2] if last else [2, 4], 39, 84)
        hit(snare2, bar, [2] if last else [2, 4], 38, 108)
        hit(hats, bar, [(1 + .25 * k, 80 if k % 4 == 0 else 56) for k in range(8 if last else 16) if k % 4 != 2], 42, 70)
        hit(hats, bar, [1.5 + q for q in range(2 if last else 4)], 46, 74 if ident == 'return' else 80, length=.22)
    fill(START[ident] + 3, SHORT_FILL)
    fill(START[ident] + 7, FULL_FILL, 6)
h = START['home']
hit(kick, h, [(1, 112), (3, 92)], 36, 108)
hit(kick, h + 1, [(1, 92)], 36, 108)
hit(snare, h, [(4, 84)], 38, 90)
hit(hats, h, [(1.5 + q, 64 - 5 * q) for q in range(4)], 42, 60)
hit(hats, h + 1, [(1.5, 44), (2.5, 40)], 42, 40)
hit(thimble, h + 1, [(1.75, 64), (2.5, 72), (4, 66)], 37, 60)
hit(thimble, h + 2, [(2.5, 60), (4, 54)], 37, 60)
hit(tile, h + 2, [(3, 84)], 38, 84)
for bar, v in [(START['hook'], 100), (START['verse'], 72), (START['chorus'], 104), (START['tunnel'], 96), (START['return'], 112),
               (START['return'] + 4, 88), (START['upper_deck'], 116), (START['upper_deck'] + 4, 96), (START['home'], 108)]:
    crash.note(bar, 1, 49, 2, velocity=v)

# ---------------------------------------------------------------- transitions
riser.note(START['ramp'], 1, 60, 14, velocity=84)
riser.note(START['gate'], 1, 62, 15, velocity=100)
for ident, v in [('hook', 84), ('chorus', 92), ('return', 104), ('upper_deck', 100)]:
    rev.note(START[ident] - 1, 1, 60, 4, velocity=v)
fall.note(START['tunnel'], 1, 60, 8, velocity=96)
fall.note(START['home'], 1, 60, 8, velocity=80)

# ---------------------------------------------------------------- processes over the bars (the gauze lifting)
B = {s: (START[s] - 1) * 4 for s in START}
END = 68 * 4
by_id = {t['id']: t for t in song.project['tracks']}
by_id['arp']['mix']['filter_sweep'] = {'type': 'lowpass', 'resonance': 0.25, 'points': [
    [0, 450], [B['hook'] - 1, 5200], [B['verse'] - 1, 6500], [B['verse'], 2600], [B['ramp'], 3000], [B['chorus'] - 1, 9000],
    [B['tunnel'] - 1, 9000], [B['tunnel'], 1300], [B['tunnel'] + 32, 1800], [B['gate'], 2200], [B['return'] - 1, 11000],
    [B['home'], 11000], [END, 1200]]}
by_id['pad']['mix']['filter_sweep'] = {'type': 'lowpass', 'resonance': 0.1, 'points': [
    [0, 700], [B['hook'], 4200], [B['verse'], 2600], [B['ramp'], 3000], [B['chorus'], 6500], [B['tunnel'], 6500],
    [B['tunnel'] + 4, 3200], [B['gate'], 3600], [B['return'] - 1, 9000], [B['home'], 9000], [END, 2000]]}
by_id['intercom']['mix']['filter_sweep'] = {'type': 'lowpass', 'resonance': 0.2, 'points': [
    [0, 2400], [B['gate'], 2400], [B['return'] - 1, 9000]]}


def arc(part, levels, end=None):
    """The part's level by section, in dB: held through each section, changed in a quarter of a beat at its downbeat."""
    points, now = [], None
    for sec in START:
        new = levels.get(sec, now if now is not None else 0)
        if now is None:
            points.append([0, new])
        elif new != now:
            points += [[B[sec] - 0.25, now], [B[sec], new]]
        now = new
    if end is not None:
        points += [[B['home'] + 4, now], [END, end]]
    by_id[part]['mix']['automation'] = points


arc('kick', {'hook': -1.0, 'verse': -1.6, 'ramp': -0.8, 'chorus': -0.4, 'tunnel': 0, 'return': 0.5, 'upper_deck': 0.8})
arc('snare', {'hook': -1.0, 'verse': -1.6, 'ramp': -0.8, 'chorus': -0.4, 'tunnel': 0, 'return': 0.6, 'upper_deck': 1.0, 'home': 0})
arc('bass', {'hook': -1.2, 'verse': -2.6, 'ramp': -1.6, 'chorus': -0.6, 'return': 0.4, 'upper_deck': 0.8, 'home': -2}, end=-5)
arc('arp', {'ignition': -0.5, 'hook': -0.8, 'verse': 0, 'ramp': -0.8, 'chorus': -0.5, 'tunnel': 0, 'gate': -0.5, 'return': 0, 'upper_deck': -0.6, 'home': -1}, end=-3)
arc('lead', {'hook': -0.8, 'ramp': -1.0, 'chorus': -0.3, 'return': 0.8, 'upper_deck': 1.3, 'home': 0.5}, end=-3)
arc('pad', {'ignition': 0, 'hook': -0.8, 'verse': -1, 'ramp': -0.6, 'chorus': 0, 'tunnel': -0.6, 'gate': 0, 'return': 1.6, 'upper_deck': 2, 'home': 0}, end=-2)
by_id['intercom']['mix']['automation'] = [[0, 0], [B['gate'] - .25, 0], [B['gate'], -2.5], [B['return'] - 1, -1.0], [END, -1.0]]
by_id['bell']['mix']['automation'] = [[0, 0], [B['tunnel'] - .5, 0], [B['tunnel'], 2], [END, 2]]

song.project['mix'] = {'chain': 'bus', 'rules': 2, 'target_lufs': -12, 'loudness': 'loud', 'mono_below_hz': 120}

# the long notes of the lead: a vibrato that comes in after half a beat (5.6 Hz, up to 16 cents each way), as bends
def vibrato(part, least=1.4, delay=0.6, hz=5.6, cents=16):
    step = 108 / 60 / hz / 4           # a quarter of a cycle, in beats
    points = [[0, 0]]
    for n in sorted(by_id[part]['notes'], key=lambda n: n['on']):
        if n['duration'] < least:
            continue
        t, k = n['on'] + delay, 0
        points.append([round(t, 3), 0])
        while t + step < n['on'] + n['duration'] - 0.1:
            t, k = t + step, k + 1
            points.append([round(t, 3), round((0, 1, 0, -1)[k % 4] * cents / 100 * min(1, k / 8), 3)])
        points.append([round(n['on'] + n['duration'] - 0.05, 3), 0])
    by_id[part]['performance']['bend'] = points


vibrato('lead')

# ---------------------------------------------------------------- style, words, plan
song.project['brief'] = ('A synthwave track of about two and a half minutes, an evening drive in neon light: driving arpeggio, big gated '
                         'snare, steady bass, lush pads, a bright lead with a melody that can be sung back. The hook within fifteen '
                         'seconds, taken away for a half-time breakdown, back larger than before.')
song.project['style'] = 'electronic/synthwave'
words = json.loads((FOLDER / 'association.json').read_text(encoding='utf-8'))
song.project['association'] = {
    'source': words['source'], 'seed': words['seed'], 'words': words['words'],
    'whole': ('The last delivery of the evening: a small milk van, a crate of turnips beside the cans, drives from the dairy to the zoo. '
              'The ring road stands on concrete pillars that pass at equal distances; rain lies on the windscreen like gauze until the wiper '
              'lifts it; on the corner the pinball arcade throws its ball from bumper to bumper in neon. The way over is a cloverleaf: '
              'four loops that look the same and leave by four different roads, filled in like a crossword where one letter serves the road '
              'across and the road down. Halfway the van goes under, into a tiled tunnel, where a thimble on the dashboard taps and every '
              'sound comes back off the tiles; at the gate the driver presses the intercom, asks, is answered, asks again a rung higher on '
              'the ladder, until the gate opens and the same road goes up to the upper deck.'),
    'gives': [
        {'level': 'form', 'what': 'a cloverleaf: the hook goes round four times over the same approach (D, at last F) and leaves by four different roads: '
                                  'to the verse on E, to C in the tunnel, up to G minor, home to G', 'where': 'bars 13, 33, 57, 65-68'},
        {'level': 'harmony', 'what': 'the crossword: one letter for two words. B sounds through the E minor loop (the arpeggio strikes it, '
                                     'the pad holds it) and D through the G minor loop; G is the letter shared by E minor, G minor and G major',
         'where': 'bars 5-12, 25-32, 49-68'},
        {'level': 'melody', 'what': 'the ladder: the hook climbs rung by rung and slips two back, while the bass goes down a rung a bar; the ramp and the gate '
                                    'climb one rung a bar', 'where': 'bars 5-12, 21-24, 45-48'},
        {'level': 'rhythm', 'what': 'the pinball: the arpeggio strikes its bumper in groups of 3+3+2 sixteenths over the pillars, steady eighths in the bass',
         'where': 'bars 1-32, 49-64'},
        {'level': 'sounds', 'what': "the gauze (a pad patch named translucent, low-passes that open over the intro and the gate), the intercom (the hook's first three "
                                    'notes, band-limited and bit-crushed), the tiles (a longer gated snare of their own), the thimble (a rim click with echoes)',
         'where': 'bars 1-4, 13-20, 33-48'},
    ],
}
RH = ['kick', 'snare', 'hats', 'bass']
BIG = ['kick', 'snare', 'snare2', 'hats', 'toms', 'crash', 'bass', 'sub', 'pad', 'gauze', 'arp', 'spark', 'stabs', 'counter', 'lead', 'lead2', 'lead3']
song.project['plan'] = {
    'identity': 'a singable hook that climbs a ladder by step while the bass descends one; a 3+3+2 arpeggio striking one note that all the chords share; '
                'the same turn of road leaving four ways',
    'high_point': {'section': 'upper_deck', 'means': 'the hook a minor third higher after an exit the ear has learned to expect elsewhere, its highest note (D6) held for it, '
                                                     'the harmony voice and the octave below, the fullest texture, the loudest written dynamics'},
    'sections': [
        {'section': 'ignition', 'sounds': ['arp', 'pad', 'snare', 'hats', 'toms', 'rev'], 'dynamics': 'builds', 'intensity': 0.25},
        {'section': 'hook', 'sounds': RH + ['toms', 'crash', 'pad', 'arp', 'lead'], 'leads': 'lead', 'dynamics': 'louder', 'intensity': 0.6,
         'differs': 'the drums, the bass and the hook enter at once'},
        {'section': 'verse', 'sounds': RH + ['toms', 'crash', 'thimble', 'pad', 'arp', 'keys', 'bell'], 'leads': 'keys', 'answers': ['bell'],
         'harmony': 'slower', 'dynamics': 'softer', 'intensity': 0.45, 'differs': 'an E pedal, a lower tune on another sound, the arpeggio thinned to a tresillo'},
        {'section': 'ramp', 'sounds': RH + ['toms', 'riser', 'rev', 'pad', 'arp', 'stabs', 'lead'], 'leads': 'lead', 'harmony': 'faster',
         'dynamics': 'louder', 'intensity': 0.6, 'differs': 'bass and lead climb together, one rung a bar'},
        {'section': 'chorus', 'sounds': RH + ['snare2', 'toms', 'crash', 'pad', 'arp', 'stabs', 'counter', 'lead'], 'leads': 'lead', 'answers': ['counter'],
         'dynamics': 'louder', 'intensity': 0.75, 'differs': 'four on the floor, octave bass, chord stabs, answers under the lead'},
        {'section': 'tunnel', 'sounds': ['kick', 'tile', 'hats', 'toms', 'crash', 'thimble', 'fall', 'sub', 'pad', 'gauze', 'arp', 'intercom', 'bell'],
         'leads': 'intercom', 'answers': ['bell'], 'harmony': 'slower', 'dynamics': 'softer', 'intensity': 0.35,
         'differs': 'half time, the hook and the bass line taken away, a borrowed F major chord'},
        {'section': 'gate', 'sounds': ['roll', 'thimble', 'riser', 'rev', 'pad', 'gauze', 'arp', 'intercom'], 'leads': 'intercom', 'dynamics': 'builds',
         'intensity': 0.55, 'differs': 'no low end, the roll, the only B7'},
        {'section': 'return', 'sounds': BIG + ['rev'], 'leads': 'lead', 'answers': ['counter'], 'dynamics': 'louder', 'intensity': 0.9,
         'differs': 'sub, gallop bass, octave lead, counter line, high arpeggio, open hats'},
        {'section': 'upper_deck', 'sounds': BIG + ['harm'], 'leads': 'lead', 'answers': ['counter'], 'register': {'lead': 'higher'}, 'dynamics': 'louder',
         'intensity': 1.0, 'differs': 'up a minor third, with the harmony voice and the peak'},
        {'section': 'home', 'leads': 'lead', 'dynamics': 'fades', 'intensity': 0.2, 'differs': 'the parts leave one by one; minor turns to major'},
    ],
}

# ---------------------------------------------------------------- performance: sequenced parts stay on the grid, played ones move a little
GRID = ['kick', 'snare', 'snare2', 'tile', 'roll', 'toms', 'crash', 'thimble', 'riser', 'rev', 'fall', 'arp', 'spark', 'bass', 'sub']
overrides = {p: None for p in GRID}
overrides.update({'hats': {'timing_sd': 1.0, 'short_sd': 0.5}, 'stabs': {'timing_sd': 2, 'short_sd': 1, 'spread': 3},
                  'lead': {'timing_sd': 4}, 'lead2': {'timing_sd': 4}, 'lead3': {'timing_sd': 4}, 'harm': {'timing_sd': 4}})
expression.apply(song.project, overrides, SEED % 100000, drift='time')

if (FOLDER / 'decisions.md').is_file():
    song.decisions_from('decisions.md')
print(song.save(FOLDER / 'song.json'))
