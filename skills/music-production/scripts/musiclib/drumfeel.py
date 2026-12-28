"""The drums by default: under version 2 a drum part's backbeat sits a hair behind the beat and its
off-beat closed hi-hats a step under the on-beat ones, by a table of styles.

- Rock and pop (the rock, pop and J-pop families) in 4/4: snares on beats 2 and 4 delayed 4 ms; closed hi-hats on the
  off-beat eighths 10 velocity steps under the others.
- Half-time rock (a 4/4 bar of the rock family whose snare falls on beat 3 and on neither 2 nor 4): that snare 8 ms late.
- Funk (jazz/funk): the backbeat snares 3 ms late.
- Every other style, and every bar not in 4/4: nothing.

The roles come from the key that plays (kits.roles: a drum machine, or a kit that follows the General MIDI drum map;
any other kit is left as written).  The depth (perform.depth) scales the milliseconds and the steps.  Each delay is then
bounded on the played grid: it keeps the stroke's order with the strokes around it on its key and at least 15 ms from
them, or their written gap where that was smaller (a flam stays two strokes), else it is shortened, to nothing where
nothing fits, and it stays inside validation's 100 ms.  The hi-hats are lowered only where the part's
`performance.shaped` does not name `cymbals` and a section's closed hi-hats all have one velocity (nothing shaped them:
accents written by hand stay); every velocity changed is rounded and kept in 1-127.  Fixed offsets, nothing random.

And, in a piece that asks for it by name (`performance.on`: "strokes"), the hand that keeps the time played unevenly
(`strokes`, below): drawn, the same on every render."""

import bisect
import hashlib
import statistics
from collections import Counter

ROCK_POP = ('rock', 'pop', 'jpop')
BACKBEAT_MS = 4.0
HALF_TIME_MS = 8.0
FUNK_MS = 3.0
HAT_STEPS = 10
CLEAR_S = 0.015
TIMING_LIMIT_MS = 99.0
# How far a stroke of the time-keeping hand strays from its written loudness, as a share of it (one standard deviation):
# the smallest size that takes the parts agents wrote with this skill into the drummers' middle half (measured:
# performance-and-mix.md).
STRAY = 0.17
MOST = 2.5  # standard deviations
TIME_KEEPERS = (42, 51, 53, 59)  # the closed hi-hat, the ride and its bell, a second ride (the General MIDI drum map)
MACHINE_KITS = ((128, 24), (128, 25))  # the default bank's Electronic and TR-808 kits: a machine's evenness is its own


def feel_of(project):
    """('rock-pop' | 'funk' | None) for the style the project names."""
    from .conductor import style_entry

    entry = style_entry(project)
    if entry == 'jazz/funk':
        return 'funk'
    return 'rock-pop' if entry.split('/')[0] in ROCK_POP else None


def _bars(t, clock, roles):
    """{bar: [(note, role, beats into the bar)]} of the part's strokes in 4/4 bars."""
    out = {}
    for n in t['notes']:
        role = roles.get(n['pitch'])
        if role is None:
            continue
        bar, into = clock.split(n['on'])
        if list(clock.meter_of(bar)) != [4, 4]:
            continue
        out.setdefault(bar, []).append((n, role, into))
    return out


def _bounded(t, n, delay_ms, clock, key_of):
    """The largest delay up to `delay_ms` that keeps the stroke's order and distance with its neighbours on its key."""
    from .played import onset_seconds, swung

    perf, sw = t['performance']['notes'], t['performance'].get('swing')
    at = lambda m: onset_seconds(t, m, clock)  # as played: swing, timing, offset
    written = lambda m: clock.seconds(swung(m['on'], sw, clock.beats_per_bar))
    same = sorted((m for m in t['notes'] if key_of(m) == key_of(n)), key=lambda m: (m['on'], m['id']))
    i = same.index(n)
    room = delay_ms
    if i + 1 < len(same):
        after = same[i + 1]
        gap = min(CLEAR_S, written(after) - written(n))
        room = min(room, (at(after) - gap - at(n)) * 1000)
    room = min(room, TIMING_LIMIT_MS - perf[n['id']].get('timing_ms', 0))
    return max(0.0, room)


def apply(played, t, font, clock, record, note, switched_off):
    """The drums' defaults on one part (perform's `note` and `switched_off`)."""
    from . import kits
    from .review import unpitched

    if not t['notes'] or not unpitched(t):
        return
    kind = feel_of(played)
    if kind is None:
        return
    if switched_off(played, t, 'drums'):
        return note(record, 'skipped', t['id'], 'drums', 'switched off')
    roles = kits.roles(t, font)
    if roles is None:
        return note(record, 'skipped', t['id'], 'drums', 'its kit is not one known to follow the General MIDI drum map')
    mapped = {int(k): v for k, v in (t.get('key_map') or {}).items()}
    key_of = lambda m: mapped.get(m['pitch'], m['pitch'])
    from .conductor import style_entry

    rock = style_entry(played).split('/')[0] == 'rock'
    perf, depth = t['performance']['notes'], record['depth']
    from .conductor import feel_factor

    feel = feel_factor(played)  # 0 on the grid, 1.3 where the plan says "free"
    delayed, lowered = 0, 0
    for bar, strokes in sorted(_bars(t, clock, roles).items()):
        snares = [(n, into) for n, role, into in strokes if role == 'snare']

        def on(beat):  # the snares on a beat of the bar, counted from 0
            return [n for n, into in snares if abs(into - beat) < 1e-6]

        if kind == 'funk':
            targets, ms = on(1) + on(3), FUNK_MS
        elif rock and on(2) and not (on(1) or on(3)):  # half time: the snare on beat 3 alone
            targets, ms = on(2), HALF_TIME_MS
        else:
            targets, ms = on(1) + on(3), BACKBEAT_MS
        for n in sorted(targets, key=lambda n: n['on']):
            d = _bounded(t, n, ms * depth * feel(n['on']), clock, key_of)
            if d > 1e-6:
                perf[n['id']]['timing_ms'] = round(perf[n['id']].get('timing_ms', 0) + d, 3)
                delayed += 1
    if kind == 'rock-pop' and 'cymbals' not in ((t.get('performance') or {}).get('shaped') or []):
        lowered = _hats(played, t, clock, roles, lambda beat: round(HAT_STEPS * depth * feel(beat)))
    if delayed or lowered:
        note(record, 'applied', t['id'], f'drums ({delayed} backbeats delayed, {lowered} off-beat hi-hats lowered)')


def _hats(played, t, clock, roles, steps):
    """Lower the off-beat closed hi-hats of each section whose closed hi-hats all share one velocity, by steps(beat) at
    each (none in a section on the grid)."""
    perf = t['performance']['notes']
    bounds = [clock.bar_beat(s['start_bar']) for s in played['sections']]
    by_section = {}
    for n in t['notes']:
        if roles.get(n['pitch']) != 'hat_closed':
            continue
        bar, into = clock.split(n['on'])
        if list(clock.meter_of(bar)) != [4, 4]:
            continue
        sec = max(0, bisect.bisect_right(bounds, n['on'] + 1e-9) - 1)
        by_section.setdefault(sec, []).append((n, into))
    lowered = 0
    for hats in by_section.values():
        if len({perf[n['id']]['velocity'] for n, _ in hats}) != 1:
            continue
        for n, into in hats:
            if abs((into % 1) - 0.5) < 1e-6 and steps(n['on']) > 0:
                perf[n['id']]['velocity'] = int(max(1, min(127, round(perf[n['id']]['velocity'] - steps(n['on'])))))
                lowered += 1
    return lowered


def stray(seed, beat, key):
    """A normal number cut at MOST, from the piece's seed, a stroke's written place in the piece and the key that sounds:
    a stroke added or moved leaves the others' as they were, and a passage's are its piece's."""
    drawn = hashlib.sha256(f'{seed}:stroke:{round(beat * 1_000_000)}:{key}'.encode()).digest()[:8]
    u = (int.from_bytes(drawn, 'big') + 0.5) / 2**64
    return max(-MOST, min(MOST, statistics.NormalDist().inv_cdf(u)))


def strokes(played, t, font, start, clock, record, note, switched_off):
    """Each stroke of the hand that keeps the time (closed hi-hat, ride) its own loudness, in a piece that asks for it by
    name (`performance.on`): a velocity v plays at v x (1 + STRAY x stray).  `start` is the beat of its piece a passage
    begins on.

    On a sampled kit known to follow the General MIDI drum map, but for the kits sampled from machines; not where the
    rhythm is electronic music's.  A section's feel changes nothing here: it is about when the notes fall, and the
    drummers measured played to a click.  Two strokes that sound as one (one key at one moment, through a `key_map`) stay
    as written: the louder of them plays (midi.remap), with its length and its take."""
    from .review import unpitched

    if 'strokes' not in (played.get('performance') or {}).get('on', ()) or not t['notes'] or not unpitched(t):
        return
    from . import kits, plugins, styles
    from .perform import seed
    from .played import sounded

    left = lambda why: note(record, 'skipped', t['id'], 'strokes', why)
    if switched_off(played, t, 'strokes'):
        return left('switched off')
    if t['engine'] != 'soundfont' or not kits.trusted(t, font):
        return left('not a sampled kit known to follow the General MIDI drum map')
    if kits.kit_program(t, font) in MACHINE_KITS:
        return left("a kit sampled from a drum machine: a machine's evenness is its own")
    rhythm = styles.governing(plugins.parse_style(played.get('style')), 'rhythm') or ''
    if rhythm.split(':')[-1].split('/')[0] == 'electronic':  # (a plugin's entry: "<plugin>:<family>/<sub-style>")
        return left(f"the rhythm is {rhythm}: a machine's evenness is its own")
    mapped = {int(k): v for k, v in (t.get('key_map') or {}).items()}
    key_of = lambda n: mapped.get(n['pitch'], n['pitch'])
    heard = sounded(t, clock)
    at = Counter((n['tick'], key_of(n)) for n in heard)
    alone = {n['id'] for n in heard if at[n['tick'], key_of(n)] == 1}
    perf, number, drawn = t['performance']['notes'], seed(played), 0
    for n in t['notes']:
        key = key_of(n)
        if key in TIME_KEEPERS and n['id'] in alone:
            v = perf[n['id']]['velocity'] * (1 + STRAY * stray(number, start + n['on'], key))
            perf[n['id']]['velocity'] = int(max(1, min(127, round(v))))
            drawn += 1
    if not drawn:
        return left('no closed hi-hat or ride')
    note(record, 'applied', t['id'], f'strokes ({drawn} drawn)')
