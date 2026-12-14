"""MIT. `studio.py vst3 check`: the agent's compatibility check of a VST3
plugin's saved state, measured, never judged.  It loads the plugin in the general host, plays probes, and reports what the
measurements show, each figure with "insufficient evidence" where it is; it says nothing of how the plugin sounds.

An instrument's probe: keys every three semitones over the part's range (and an octave round it) at velocities 40, 80 and
120, a second each, then each distinct (key, velocity) the part plays (at most 512: the pairs past that stay unknown),
half a second each, all rendered twice in fresh processes.  Measured per note: its peak, whether it is silent (under
-100 dBFS) and whether that repeats, its onset after the note-on (reported only: it mixes the plugin's latency with the
sound's attack), its release to -60 dB under its peak (censored at the window's end), finite samples; and the level by
velocity (RMS), the first note against the same note played again at the end, repeatability; the pitch at three keys of
the part's range, by two readings that 0.13's study of Surge XT's octave used (the share of the A-weighted harmonic power on
the odd harmonics of the key's frequency, and a subharmonic summation, Hermes 1988); and the plugin's own bend range, from a
held note bent fully up, by two readings (the shift of its spectrum and the subharmonic summation's).  Not measured in this
build: the pedal, chords, long notes, loudness by BS.1770 (reported as such).  The profile, pinned to the binary, the
component, the state, the host and the probe, is written to the profiles folder; review reads it as review.py says.

An effect's probe (--slot): an impulse, a 1 kHz burst at -18 dBFS, pink noise at -18 dBFS and silence, each twice:
the plugin's reported latency (taken out, as in a render) and the first output after it, the level change on the burst and the noise, the tail
to -60 dB after the impulse (censored), noise out of silence, finite samples, repeatability; the host refuses a plugin
that does not return two channels."""

import hashlib
import json
import os
from pathlib import Path

from . import files
from .codekey import code_digest

PROBE_VERSION = 8  # 8: pitch at the part's own keys, the bend range up and down at a key it bends; 2: the release on 10 ms peaks, the whole identity; 3: adapter, pedalboard; 4: probe lengths; 5: the part's own performance; 6: confirmed without the note, at the render's length, kept per performance; 7: pitch at three keys and the bend range
VELOCITIES = (40, 80, 120)
STEP = 3
MAX_PAIRS = 512
SILENT_DB = -100.0
FLAT_DB = 1.0  # a level by velocity that moves no more than this from the softest probe to the loudest is said to be flat: about
#                the smallest change of level a listener notices (Moore, An Introduction to the Psychology of Hearing, on intensity
#                discrimination); said, never asked (-23.8 dB at every velocity was read as numbers only)


def profiles_folder(given=None, cfg=None):
    """Where profiles are kept: the option given, else the configuration's `vst3_profiles`, else ~/.music-skill/vst3-profiles."""
    named = given or ((cfg or {}).get('vst3_profiles') if isinstance(cfg, dict) else None)
    return Path(named) if named else Path.home() / '.music-skill' / 'vst3-profiles'


def profile_name(binary_sha, state_sha, component):
    comp = hashlib.sha256(str(component or '').encode()).hexdigest()[:8]
    return f'{binary_sha[:16]}-{state_sha[:16]}-{comp}.json'


def _db(x):
    import numpy as np

    return float(20 * np.log10(max(float(x), 1e-12)))


def _pairs(track):
    """The distinct (key, velocity) pairs a part plays, as written."""
    perf = (track.get('performance') or {}).get('notes') or {}
    seen = []
    for n in track.get('notes') or []:
        v = int(round((perf.get(n['id']) or {}).get('velocity', 80)))
        pair = (int(n['pitch']), max(1, min(127, v)))
        if pair not in seen:
            seen.append(pair)
    return seen


def silences(a_rows, b_rows):
    """[[key, velocity, seconds]] of each pair every probe of it found silent in both runs, with the longest note so
    probed: the evidence covers a note held that long and no longer.  A pair one probe of any length heard is left out,
    the evidence contradicting itself (a sound that opens after 0.75 s was silent at the
    half-second probe and sounded at the one-second one, and review asked of a one-second note that played)."""
    heard, quiet = set(), {}
    for a, b in zip(a_rows, b_rows):
        pair = (a['key'], a['velocity'])
        if a['silent'] and b['silent']:
            quiet[pair] = max(quiet.get(pair, 0.0), float(a['length_s']))
        else:
            heard.add(pair)
    return [[k, v, s] for (k, v), s in sorted(quiet.items()) if (k, v) not in heard]


def wheel_use(evts):
    """How a part's forwarded messages use the keys and the wheel: {'keys': the keys its note-ons strike, 'up': the keys held
    or struck while the wheel is above its centre, 'down': below it}, each sorted.  A wheel message at its centre (8,192)
    moves nothing (a passage holding only centre messages had been asked about its bends)."""
    keys, up, down, wheel, held = set(), set(), set(), {}, {}
    for hexed, _ in evts:
        b = bytes.fromhex(hexed)
        kind, ch = b[0] >> 4, b[0] & 15
        here = held.setdefault(ch, set())
        if kind == 9 and len(b) > 2 and b[2] > 0:
            here.add(b[1])
            keys.add(b[1])
            v = wheel.get(ch, 8192)
            (up if v > 8192 else down if v < 8192 else set()).add(b[1])
        elif (kind == 8 or (kind == 9 and len(b) > 2 and b[2] == 0)) and len(b) > 1:
            here.discard(b[1])
        elif kind == 14 and len(b) > 2:
            v = (b[2] << 7) | b[1]
            wheel[ch] = v
            (up if v > 8192 else down if v < 8192 else set()).update(here)
    return {'keys': sorted(keys), 'up': sorted(up), 'down': sorted(down)}


def instrument_probe(track, use=None):
    """(notes [(start, length, key, velocity, kind)], total seconds, the pairs past the bound) for a vst3 part; `use`
    (wheel_use of the part's own messages, where they could be made) gives the keys it plays and bends."""
    pitches = [int(n['pitch']) for n in track.get('notes') or []] or [60]
    lo, hi = max(0, min(pitches) - 12), min(127, max(pitches) + 12)
    notes, t = [], 0.0
    for key in range(lo, hi + 1, STEP):
        for vel in VELOCITIES:
            notes.append((t, 1.0, key, vel, 'grid'))
            t += 1.6
    pairs = _pairs(track)
    for key, vel in pairs[:MAX_PAIRS]:
        notes.append((t, 0.5, key, vel, 'part'))
        t += 1.0
    first = notes[0]
    # the first note played again: does the plugin change after a note?
    notes.append((t, first[1], first[2], first[3], 'again'))
    t += 2.0
    # the pitch at the part's own lowest, middle and highest keys (probes an octave round the part, read across a
    # keyboard split, had been asked of keys the part plays on the other side of it)
    own = sorted((use or {}).get('keys') or set(pitches))
    for key in sorted({own[0], own[len(own) // 2], own[-1]}):
        notes.append((t, 1.0, key, 80, 'pitch'))
        t += 1.6
    # the bend range up and down at a key the part bends (else its middle key): the same held note alone, bent fully up and
    # bent fully down at BEND_AT (the wheel back at its centre after the release), each read against the note alone at the same
    # time into it, since a pitch envelope moves both alike (Dexed's first voice read 27 semitones against its own start)
    key = bend_key(use, own)
    for kind in ('bend_control', 'bend_up', 'bend_down'):
        notes.append((t, BEND_NOTE, key, 80, kind))
        t += BEND_NOTE + 1.5
    return notes, t + 1.0, pairs[MAX_PAIRS:]


BEND_AT, BEND_NOTE = 0.8, 2.0  # seconds into the bend probe's note where the wheel goes fully up, and the note's length


# the bend probe's keys: two octaves either way read right on Surge XT from 53 up and from 80 down (40 Hz to 4 kHz)
BEND_KEYS = (53, 80)


def bend_key(use, own):
    """The key of the bend probe: the middle of the keys the part bends, else of the keys it plays, within BEND_KEYS."""
    bent = sorted(set((use or {}).get('up') or []) | set((use or {}).get('down') or []))
    pool = bent or own or [60]
    return max(BEND_KEYS[0], min(BEND_KEYS[1], pool[len(pool) // 2]))


def pitch_keys(notes):
    """The keys of the pitch probes, in order."""
    return sorted({k for _, _, k, _, kind in notes if kind == 'pitch'})


def events_of(notes):
    out = []
    for start, length, key, vel, kind in notes:
        out.append([bytes([0x90, key, vel]).hex(), start])
        out.append([bytes([0x80, key, 0]).hex(), start + length])
        if kind in ('bend_up', 'bend_down'):
            # fully up, or down
            out.append([bytes([0xE0, 0x7F, 0x7F] if kind == 'bend_up' else [0xE0, 0x00, 0x00]).hex(), start + BEND_AT])
            out.append([bytes([0xE0, 0x00, 0x40]).hex(), start + length + 1.0])  # the centre again, the note released
    return sorted(out, key=lambda e: e[1])


# --- pitch: two readings, as the study of Surge XT's octave read it ---------------------------

OCTAVE_ODD = 0.05  # under 5% of the harmonic power on the odd harmonics of the key's frequency: an octave over
# semitones the subharmonic summation may read from an octave (or from the key) and still count as it
OCTAVE_CENTS = 0.5
SPECTRUM = 1 << 16


def _a_weight(f):
    """IEC 61672-1's A-weighting as an amplitude factor (0 dB at 1 kHz)."""
    import numpy as np

    f2 = np.maximum(f, 1e-6) ** 2
    ra = 12194.0**2 * f2**2 / ((f2 + 20.6**2) * np.sqrt((f2 + 107.7**2) * (f2 + 737.9**2)) * (f2 + 12194.0**2))
    return ra * 10 ** (2.0 / 20)


def spectrum(y, rate, weighted=True):
    """(frequencies, the magnitude, A-weighted unless asked not to) of a mono segment, Hann-windowed and zero-padded to
    SPECTRUM points."""
    import numpy as np

    seg = np.asarray(y, dtype=np.float64)[:SPECTRUM]
    mag = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), SPECTRUM))
    freqs = np.fft.rfftfreq(SPECTRUM, 1 / rate)
    return freqs, mag * _a_weight(freqs) if weighted else mag


def odd_share(freqs, amp, f0):
    """The share of the A-weighted harmonic power of `f0` that lies on its odd harmonics (None where there is none)."""
    import numpy as np

    p = amp**2
    odd = even = 0.0
    for k in range(1, 33):
        fk = f0 * k
        if fk > 15000:
            break
        v = float(p[np.abs(freqs - fk) < max(5.0, fk * 0.012)].sum())
        if k % 2:
            odd += v
        else:
            even += v
    return odd / (odd + even) if odd + even > 0 else None


def shs(freqs, amp, f0, lo=-24.0, hi=24.0, step=0.25):
    """Subharmonic summation (Hermes 1988): the candidate, in semitones from `f0`, whose first 15 harmonics (each weighted
    0.84 times the one before) hold the most A-weighted amplitude; candidates between 40 Hz and 4 kHz."""
    import numpy as np

    df = freqs[1] - freqs[0]
    best, where = -1.0, None
    for st in np.arange(lo, hi + step / 2, step):
        c = f0 * 2 ** (st / 12)
        if not 40 <= c <= 4000:
            continue
        s = 0.0
        for k in range(1, 16):
            fk = c * k
            if fk > 12000:
                break
            j = int(round(fk / df))
            s += 0.84 ** (k - 1) * float(amp[max(0, j - 3) : j + 4].max())
        if s > best:
            best, where = s, float(st)
    return where


def pitch_reading(mono, rate, start, stop, key):
    """The readings of one played key: the subharmonic summation in semitones from the key, and the odd-harmonic shares
    of the key's frequency and of the octave under it; None where the segment is silent."""
    import numpy as np

    seg = np.asarray(mono[int(start * rate) : int(stop * rate)], dtype=np.float64)
    if not len(seg) or _db(float(np.abs(seg).max())) < SILENT_DB:
        return None
    freqs, amp = spectrum(seg, rate)
    f0 = 440.0 * 2 ** ((key - 69) / 12)
    odd, half = odd_share(freqs, amp, f0), odd_share(freqs, amp, f0 / 2)
    return {
        'key': key,
        'shs': shs(freqs, amp, f0),
        'odd': None if odd is None else round(odd, 4),
        'odd_under': None if half is None else round(half, 4),
    }


def octave_of(readings, expected):
    """'at pitch', 'over' or 'under' where every playing agrees by both readings (an octave over: the summation reads +12
    and under 5% of the power lies on the key's odd harmonics; under: it reads -12 and 5% or more lies on the odd harmonics of
    the octave below, which a sound at the key leaves empty); 'insufficient evidence' where a playing is missing or silent;
    'unclear' otherwise.  `expected` is the number of playings asked for (three keys, twice)."""
    if len(readings) < expected or any(r is None or r.get('shs') is None for r in readings):
        return 'insufficient evidence'
    near = lambda r, st: abs(r['shs'] - st) <= OCTAVE_CENTS
    if all(near(r, 0) for r in readings):
        return 'at pitch'
    if all(near(r, 12) and r['odd'] is not None and r['odd'] < OCTAVE_ODD for r in readings):
        return 'over'
    if all(near(r, -12) and r['odd_under'] is not None and r['odd_under'] >= OCTAVE_ODD for r in readings):
        return 'under'
    return 'unclear'


# --- the bend range: a held note bent fully up, read two ways ------------------------------------------------------


def spectral_shift(freqs, before, after, lo=-1.0, hi=50.0, step=0.125):
    """The shift in semitones that best lays the spectrum before the bend on the one after it: both on a log-frequency axis
    of `step` semitones from 40 Hz to 8 kHz, compared by normalized correlation."""
    import numpy as np

    grid = 40.0 * 2 ** (np.arange(0, 12 * np.log2(8000 / 40), step) / 12)
    b, a = np.interp(grid, freqs, before), np.interp(grid, freqs, after)
    b, a = b / (np.linalg.norm(b) or 1.0), a / (np.linalg.norm(a) or 1.0)
    best, where = -2.0, None
    for s in np.arange(lo, hi + step / 2, step):
        k = int(round(s / step))
        if abs(k) >= len(b):
            continue
        v = float(np.dot(b[: len(b) - k], a[k:])) if k >= 0 else float(np.dot(b[-k:], a[: len(a) + k]))
        if v > best:
            best, where = v, float(s)
    return where


def bend_reading(mono, rate, control, start, key, down=False):
    """The bend probe's two readings in semitones, the note bent (at `start`, up or `down`) against the same note alone (at
    `control`), each read from BEND_AT + 0.4 s to its end: the spectrum's shift, and the subharmonic summation's difference;
    None where either is silent."""
    import numpy as np

    pick = lambda at: np.asarray(
        mono[int((at + BEND_AT + 0.4) * rate) : int((at + BEND_NOTE - 0.05) * rate)], dtype=np.float64
    )
    before, after = pick(control), pick(start)
    if not len(before) or not len(after) or min(_db(float(np.abs(x).max())) for x in (before, after)) < SILENT_DB:
        return None
    f0 = 440.0 * 2 ** ((key - 69) / 12)
    # both readings on the plain spectra: A-weighted, a fall of two octaves read an octave short in each (the curve sets the
    # two notes' envelopes apart and buries a low fundamental: Surge XT set to 24 down, at keys 53 to 57); the lower note is
    # laid up onto the higher for the shift
    freqs, pb = spectrum(before, rate, weighted=False)
    _, pa = spectrum(after, rate, weighted=False)
    first, second = shs(freqs, pb, f0, -12.0, 12.0), shs(freqs, pa, f0, *((-50.0, 12.0) if down else (-12.0, 50.0)))
    shift = -spectral_shift(freqs, pa, pb, -1.0, 50.0) if down else spectral_shift(freqs, pb, pa, -1.0, 50.0)
    return {'shift': shift, 'shs': None if first is None or second is None else round(second - first, 3)}


def bend_range_of(readings, down=False):
    """The plugin's bend range one way, in whole semitones (a range down given as its size), where both readings of both runs
    agree within half a semitone of one whole number on the side the wheel was moved ({'semitones': n, 'state': 'measured'},
    n = 0 where it does not follow the wheel); 'insufficient evidence' where a run is silent; 'unclear' otherwise."""
    if len(readings) < 2 or any(r is None or r.get('shs') is None or r.get('shift') is None for r in readings):
        return {'state': 'insufficient evidence', 'semitones': None, 'readings': readings}
    values = [v for r in readings for v in (r['shift'], r['shs'])]
    n = round(sum(values) / len(values))
    if all(abs(v - n) <= 0.5 for v in values) and (n <= 0 if down else n >= 0):
        return {'state': 'measured', 'semitones': abs(int(n)), 'readings': readings}
    return {'state': 'unclear', 'semitones': None, 'readings': readings}


def release_of(tail, peak, rate):
    """The release after a note-off: where the level last falls under -60 dB below the note's peak, read on its 10 ms
    peaks (the first sample under it was often a zero crossing of a wave still sounding); 0 where it
    is under at once; None where it is still over at the window's end (censored)."""
    import numpy as np

    hop = max(1, rate // 100)
    n = len(tail) // hop
    if not n:
        return None
    env = np.asarray(tail[: n * hop]).reshape(n, hop).max(axis=1)
    over = np.flatnonzero(env >= peak * 1e-3)
    if not len(over):
        return 0.0
    if over[-1] == n - 1:
        return None
    return round(float((over[-1] + 1) * hop) / rate, 3)


def measure_notes(x, notes, rate):
    """Per probe note: peak dBFS, silent, onset after the note-on (s), release to -60 dB under the peak after the note-off
    (release_of: s, or None where it stays over that to the window's end), finite."""
    import numpy as np

    mono = np.abs(np.asarray(x, dtype=np.float64)).max(axis=1)
    rows = []
    for i, (start, length, key, vel, kind) in enumerate(notes):
        a = int(start * rate)
        b = int((notes[i + 1][0] if i + 1 < len(notes) else start + length + 1.0) * rate)
        w = mono[a:b]
        peak = float(w.max()) if len(w) else 0.0
        row = {
            'key': key,
            'velocity': vel,
            'kind': kind,
            'length_s': length,
            'peak_dbfs': round(_db(peak), 1),
            'silent': _db(peak) < SILENT_DB,
            'finite': bool(np.isfinite(w).all()),
        }
        if not row['silent']:
            on = np.flatnonzero(w >= peak * 0.5)
            row['onset_s'] = round(float(on[0]) / rate, 4) if len(on) else None
            off = int(length * rate)
            row['release_s'] = release_of(w[off:], peak, rate)
            seg = np.asarray(x, dtype=np.float64)[a : a + off]
            row['rms_db'] = round(_db(np.sqrt(np.mean(seg**2))) if len(seg) else -240.0, 1)
        rows.append(row)
    return rows


def performed(project, track_id, cfg, folder):
    """(the part as played, its forwarded messages, their digest, the render's frames) from the copy the render plays (plugins resolved by the
    caller; version 2's defaults applied; a prepared passage's own copy), or None where that copy cannot be made or the
    part is no vst3 part: what `vst3 check` measures and review compares."""
    from . import audio, perform, vst3

    try:
        heard = perform.effective(
            project,
            {x['id']: audio.soundfont_for(cfg, x)[1] for x in project['tracks'] if x['engine'] == 'soundfont'},
            cfg,
        )[0]
    except (ValueError, KeyError, OSError):
        return None
    t = next((x for x in heard['tracks'] if x['id'] == track_id), None)
    if t is None or t.get('engine') != 'vst3':
        return None
    evts = vst3.events(heard, t, folder)
    from .model import Clock

    clock = Clock(heard)  # the render's length, as render.py counts it: the played copy's end and its tail
    return t, evts, vst3.digest(evts), round((clock.end + clock.tail) * vst3.RATE)


def note_windows(evts, tail=0.5):
    """[(note-on seconds, key, velocity, from, to)] of each note in forwarded messages: from its note-on to its note-off
    and `tail` seconds after it (its release), a note struck again before its note-off ending there."""
    out, open_ = [], {}
    for hexed, at in evts:
        b = bytes.fromhex(hexed)
        kind, key = b[0] >> 4, (b[0] & 15, b[1] if len(b) > 1 else None)
        if kind == 9 and len(b) > 2 and b[2] > 0:
            if key in open_:
                on, vel = open_.pop(key)
                out.append((on, key[1], vel, on, at))
            open_[key] = (at, b[2])
        elif (kind == 8 or (kind == 9 and len(b) > 2 and b[2] == 0)) and key in open_:
            on, vel = open_.pop(key)
            out.append((on, key[1], vel, on, at + tail))
    return sorted(out)


PRIMING_SECONDS = 2.0  # the first probe note (a second long) and its release, played again with no priming block

# the notes of a part a check confirms, each by two runs without it (the skill's choice: a check's time)
MAX_CONFIRMED = 8


def without_note(evts, at, key, vel):
    """The messages with one note left out: its note-on (at `at`, as a report rounds it to 0.1 ms, its key and velocity)
    and the note-off that ends it; None where no such note is there (then nothing can be confirmed of it)."""
    out, gone, chan = [], False, None
    for hexed, when in evts:
        b = bytes.fromhex(hexed)
        kind = b[0] >> 4
        if not gone and kind == 9 and len(b) > 2 and b[2] == vel and b[1] == key and abs(when - at) <= 1e-4:
            gone, chan = True, b[0] & 15
            continue
        if (
            gone
            and chan is not None
            and b[0] & 15 == chan
            and len(b) > 1
            and b[1] == key
            and (kind == 8 or (kind == 9 and len(b) > 2 and b[2] == 0))
        ):
            chan = None  # its note-off, taken once
            continue
        out.append([hexed, when])
    return out if gone else None


def performance_silences(runs, evts, rate):
    """[[seconds, key, velocity]] of the part's own notes silent in both runs of its own messages, from note-on to a
    half-second past note-off: the candidates.  A note is called silent only once the part played without it gives the
    same takes (check_instrument): sound that comes later, from an echo or a held pedal, can be the note's."""
    import numpy as np

    level = [np.abs(np.asarray(x, dtype=np.float64)).max(axis=1) for x in runs]
    out = []
    for on, key, vel, a, b in note_windows(evts):
        i, j = int(a * rate), max(int(a * rate) + 1, int(b * rate))
        if all(len(m) > i and _db(float(m[i:j].max())) < SILENT_DB for m in level):
            out.append([round(on, 4), key, vel])
    return out


def confirm_silences(full, evts, candidates, take):
    """[[seconds, key, velocity]] of the candidates the part's two takes (`full`) show made no sound: played without the
    note (`take(messages, tag)` gives two takes), both takes are the same as before, sample for sample to SILENT_DB.  A
    note whose echo, pedal or release sounds after its own window changes them, so it is not called silent;
    none is confirmed where the part's own two takes differ, since a varying plugin's takes cannot tell a note's
    sound from its variation.  At most MAX_CONFIRMED are tried."""
    import numpy as np

    if len(full) != 2 or not np.array_equal(full[0], full[1]):
        return []
    out = []
    for i, (at, key, vel) in enumerate(candidates[:MAX_CONFIRMED]):
        rest = without_note(evts, at, key, vel)
        if rest is None:
            continue  # not found: its take would be the part's own
        alone = take(rest, f'without_{i}')
        if len(alone) == len(full) and all(
            a.shape == f.shape
            and (a.size == 0 or float(np.max(np.abs(np.asarray(a, dtype=np.float64) - f))) < 10 ** (SILENT_DB / 20))
            for a, f in zip(alone, full)
        ):
            out.append([at, key, vel])
    return out


def kept_performances(kept, performance):
    """The performances a state's profile keeps: those of the profile there (measured under the same identity, else
    none) and this one, each under its messages' digest and its length in frames, so that a second part on the same
    sound, or the same part at another length, keeps the others'."""
    out = dict((kept or {}).get('performances') or {}) if isinstance((kept or {}).get('performances'), dict) else {}
    if performance is not None:
        out[performance_key(performance['events_sha256'], performance['frames'])] = performance
    return out


def check_instrument(cfg, name, project_file, track, work, profiles=None, project=None):
    import numpy as np
    from . import audio, vst3

    folder = Path(project_file).resolve().parent
    plugin, binary, component, pylib = vst3.locate(cfg, name)
    state = vst3.check_state(folder, track['vst3'].get('state'), f'{track["id"]}.vst3.state')
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    played = performed(project, track['id'], cfg, work) if project is not None else None
    notes, seconds, unknown = instrument_probe(track, wheel_use(played[1]) if played is not None else None)
    evts = events_of(notes)
    runs = []
    for k in range(2):
        out, said = work / f'check_{k}.wav', work / f'check_{k}.latency.json'
        for f in (out, said):
            if files.occupied(f):
                os.remove(f)
        vst3._run(
            {
                'mode': 'instrument',
                'plugin': str(plugin),
                'component': component,
                'pylib': str(pylib),
                'state': str(state),
                'rate': vst3.RATE,
                'buffer': vst3.BUFFER,
                'prime_seconds': vst3.PRIME_SECONDS,
                'events': evts,
                'duration': seconds,
                'out': str(out),
                'report': str(said),
            },
            work,
            f'check_{k}',
        )
        latency = (
            json.loads(said.read_text(encoding='utf-8')).get('reported_latency_samples')
            if files.regular_file(said)
            else None
        )
        if files.occupied(said):
            os.remove(said)
        mapped, _ = audio.read_wav(out)
        runs.append(np.array(mapped, dtype=np.float32))
        del mapped
        os.remove(out)
    a_rows, b_rows = measure_notes(runs[0], notes, vst3.RATE), measure_notes(runs[1], notes, vst3.RATE)
    # the part's own messages as the render plays them, at the render's length, run twice; a note silent in its own window
    # is confirmed silent only where the part played without it gives the same two takes
    performance = None
    if played is not None:
        _, part_evts, part_digest, part_frames = played

        def take(evts, tag):
            got = []
            for k in range(2):
                out = work / f'{tag}_{k}.wav'
                if files.occupied(out):
                    os.remove(out)
                vst3._run(
                    {
                        'mode': 'instrument',
                        'plugin': str(plugin),
                        'component': component,
                        'pylib': str(pylib),
                        'state': str(state),
                        'rate': vst3.RATE,
                        'buffer': vst3.BUFFER,
                        'prime_seconds': vst3.PRIME_SECONDS,
                        'events': evts,
                        'duration': part_frames / vst3.RATE,
                        'out': str(out),
                    },
                    work,
                    f'{tag}_{k}',
                )
                mapped, _ = audio.read_wav(out)
                got.append(np.array(mapped, dtype=np.float32))
                del mapped
                os.remove(out)
            return got

        full = take(part_evts, 'part')
        exact = bool(np.array_equal(full[0], full[1]))
        candidates = performance_silences(full, part_evts, vst3.RATE)
        confirmed = confirm_silences(full, part_evts, candidates, take)
        performance = {
            'events_sha256': part_digest,
            'frames': part_frames,
            'notes': len(note_windows(part_evts)),
            'repeat': 'exact' if exact else 'varying',
            'silent': confirmed,
            'unconfirmed': len(candidates) - len(confirmed),
        }
    repeat = bool(np.array_equal(runs[0], runs[1]))
    # does the state need its priming block ?  The first probe note played once more with none, against the
    # primed run's same seconds; a plugin whose two runs differ cannot tell priming from its own variation
    out = work / 'unprimed.wav'
    if files.occupied(out):
        os.remove(out)
    vst3._run(
        {
            'mode': 'instrument',
            'plugin': str(plugin),
            'component': component,
            'pylib': str(pylib),
            'state': str(state),
            'rate': vst3.RATE,
            'buffer': vst3.BUFFER,
            'prime_seconds': 0,
            'events': events_of(notes[:1]),
            'duration': PRIMING_SECONDS,
            'out': str(out),
        },
        work,
        'unprimed',
    )
    mapped, _ = audio.read_wav(out)
    bare = np.array(mapped, dtype=np.float64)
    del mapped
    os.remove(out)
    # up to the next note-on of the primed run, which the unprimed job does not play (its second grid note, at
    # 1.6 s, was read as the priming's effect)
    upto = int(round((notes[1][0] if len(notes) > 1 else PRIMING_SECONDS) * vst3.RATE))
    span = min(len(bare), len(runs[0]), upto)
    gap = float(np.max(np.abs(bare[:span] - runs[0][:span]))) if span else 0.0
    priming = (
        {'state': 'insufficient evidence', 'why': 'the two primed runs differ'}
        if not repeat
        else {
            'state': 'same' if gap < 10 ** (SILENT_DB / 20) else 'differs',
            'largest_difference_dbfs': round(_db(gap), 1),
        }
    )
    for a, b in zip(a_rows, b_rows):
        a['repeatable_silence'] = a['silent'] and b['silent']
    by_vel = {}
    for r in a_rows:
        if r['kind'] == 'grid' and not r['silent']:
            by_vel.setdefault(r['velocity'], []).append(r['rms_db'])
    first, again = a_rows[0], next(r for r in a_rows if r['kind'] == 'again')
    # pitch at three keys and the bend range, each read in both runs
    keys = pitch_keys(notes)
    readings, ups, downs = [], [], []
    control = next((n[0] for n in notes if n[4] == 'bend_control'), None)
    for x in runs:
        mono = np.asarray(x, dtype=np.float64).mean(axis=1)
        for start, length, key, vel, kind in notes:
            if kind == 'pitch':
                readings.append(pitch_reading(mono, vst3.RATE, start + 0.3, start + length, key))
            elif kind in ('bend_up', 'bend_down') and control is not None:
                (ups if kind == 'bend_up' else downs).append(
                    bend_reading(mono, vst3.RATE, control, start, key, down=kind == 'bend_down')
                )
    pitch = {
        'keys': keys,
        'octave': octave_of(readings, 2 * len(keys)) if keys else 'insufficient evidence',
        'readings': readings,
    }
    bend = {
        'key': next((k for _, _, k, _, kind in notes if kind == 'bend_control'), None),
        'up': bend_range_of(ups),
        'down': bend_range_of(downs, down=True),
    }
    if performance is not None:
        # each performance keeps the pitch and bend readings taken at its own keys, and review reads a part's from its own
        # (a wider part checked on the same sound replaced the readings review then asked of the first part)
        performance.update(pitch=pitch, bend_range=bend)
    made_with = identity(cfg, name, track['vst3']['state'], component)
    report = {
        'plugin': name,
        **made_with,
        'host_tempo': 'not provided',
        'repeat': 'exact' if repeat else 'varying',
        'reported_latency_samples': latency,
        'finite': all(r['finite'] for r in a_rows + b_rows),
        'silent_notes': silences(a_rows, b_rows),
        'performance': performance,
        'sounding_notes': sum(1 for r in a_rows if not r['silent']),
        'probed_notes': len(a_rows),
        'level_by_velocity_db': {str(v): round(sum(x) / len(x), 1) for v, x in sorted(by_vel.items())}
        or 'insufficient evidence',
        'onset_s': sorted({r['onset_s'] for r in a_rows if r.get('onset_s') is not None})[:1]
        + sorted({r['onset_s'] for r in a_rows if r.get('onset_s') is not None})[-1:]
        or 'insufficient evidence',
        'release_s_longest': max((r['release_s'] for r in a_rows if r.get('release_s') is not None), default=None),
        'release_censored': any(not r['silent'] and r.get('release_s') is None for r in a_rows),
        'first_against_again_db': (
            round(again['peak_dbfs'] - first['peak_dbfs'], 1)
            if not (first['silent'] or again['silent'])
            else 'insufficient evidence'
        ),
        'unknown_pairs': [list(p) for p in unknown],
        'pitch': pitch,
        'bend_range': bend,
        'primed_against_unprimed': priming,
        'not_measured': ['pedal', 'chords', 'long notes', 'loudness (BS.1770)'],
        'notes': a_rows,
    }
    out = profiles_folder(profiles, cfg)
    out.mkdir(parents=True, exist_ok=True)
    path = out / profile_name(made_with['binary_sha256'], track['vst3']['state'], component)
    from .model import save_json

    # one file per state: its probes as this run measured them, and each performance measured on it, by its messages and
    # length, so a second part on the same sound keeps the first one's
    report['performances'] = kept_performances(
        profile_of(cfg, name, track['vst3']['state'], component, profiles), performance
    )
    save_json(path, report)
    return report, path


def performance_key(digest, frames):
    return f'{digest}:{frames}'


def effect_signals(rate):
    import numpy as np

    rng = np.random.default_rng(1)
    n = rate * 2
    impulse = np.zeros((n, 2), dtype=np.float32)
    impulse[0] = 0.5
    t = np.arange(rate // 2) / rate
    burst = np.zeros((n, 2), dtype=np.float32)
    burst[: len(t)] = (10 ** (-18 / 20) * np.sqrt(2) * np.sin(2 * np.pi * 1000 * t))[:, None]
    white = rng.standard_normal(n)
    spectrum = np.fft.rfft(white) / np.sqrt(np.maximum(np.arange(n // 2 + 1), 1))
    pink = np.fft.irfft(spectrum, n)
    pink = (pink / np.sqrt(np.mean(pink**2)) * 10 ** (-18 / 20)).astype(np.float32)
    noise = np.repeat(pink[:, None], 2, axis=1)
    silence = np.zeros((n, 2), dtype=np.float32)
    return {'impulse': impulse, 'burst': burst, 'pink_noise': noise, 'silence': silence}


def check_effect(cfg, name, project_file, track, slot, work, profiles=None):
    import numpy as np
    from . import audio, vst3

    folder = Path(project_file).resolve().parent
    spec = track['mix']['vst3_fx'][slot - 1]
    plugin, binary, component, pylib = vst3.locate(cfg, name)
    state = vst3.check_state(folder, spec.get('state'), f'{track["id"]}.mix.vst3_fx[{slot - 1}].state')
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    rows = {}
    for sig, x in effect_signals(vst3.RATE).items():
        outs, reports = [], []
        src = work / f'{sig}.in.wav'
        audio.write_wav(src, x)
        for k in range(2):
            out, rep = work / f'{sig}.{k}.wav', work / f'{sig}.{k}.json'
            for f in (out, rep):
                if files.occupied(f):
                    os.remove(f)
            vst3._run(
                {
                    'mode': 'effect',
                    'pylib': str(pylib),
                    'plugin': str(plugin),
                    'component': component,
                    'state': str(state),
                    'rate': vst3.RATE,
                    'buffer': vst3.BUFFER,
                    'finish': False,
                    'input': str(src),
                    'out': str(out),
                    'report': str(rep),
                    'duration': len(x) / vst3.RATE,
                },
                work,
                f'{sig}.{k}',
            )
            mapped, _ = audio.read_wav(out)
            outs.append(np.array(mapped, dtype=np.float64))
            del mapped
            reports.append(json.loads(rep.read_text(encoding='utf-8')))
            os.remove(out)
            os.remove(rep)
        os.remove(src)
        y = outs[0]
        row = {
            'repeat': 'exact' if np.array_equal(outs[0], outs[1]) else 'varying',
            'finite': bool(np.isfinite(y).all()),
            'peak_dbfs': round(_db(np.abs(y).max()), 1),
            'reported_latency_samples': reports[0]['reported_latency_samples'],
            'first_output_frame': reports[0]['first_output_frame'],
        }
        if sig in ('burst', 'pink_noise'):
            xin = np.asarray(x, dtype=np.float64)
            row['level_change_db'] = round(_db(np.sqrt(np.mean(y**2))) - _db(np.sqrt(np.mean(xin**2))), 1)
        if sig == 'impulse':
            env = np.abs(y).max(axis=1)
            peak = env.max()
            above = np.flatnonzero(env >= peak * 1e-3)
            row['tail_to_minus_60_db_s'] = (
                round(float(above[-1]) / vst3.RATE, 3) if len(above) and above[-1] < len(env) - 1 else None
            )
            row['tail_censored'] = bool(len(above) and above[-1] >= len(env) - 1)
        if sig == 'silence':
            row['noise_out_of_silence_dbfs'] = row['peak_dbfs']
        rows[sig] = row
    made_with = identity(cfg, name, spec['state'], component, mode='effect')
    report = {
        'plugin': name,
        **made_with,
        'channels': 'stereo in, stereo out',
        'signals': rows,
        'not_measured': [
            'a mono or side-chain input',
            'loudness (BS.1770)',
            'frequency response',
            'parameter automation',
        ],
    }
    out = profiles_folder(profiles, cfg)
    out.mkdir(parents=True, exist_ok=True)
    path = out / ('fx-' + profile_name(made_with['binary_sha256'], spec['state'], component))
    from .model import save_json

    save_json(path, report)
    return report, path


def adapter_sha():
    """The skill's side of a measurement, as Python parses it: the module that forwards the messages, the one that reads
    what the host wrote, and this check's own."""
    from . import vst3

    return hashlib.sha256((vst3.module_hash() + vst3.reader_hash() + code_digest(Path(__file__))).encode()).hexdigest()


def identity(cfg, name, state_sha, component, mode='instrument'):
    """What a measurement is made with, as its profile names it: one made with anything else is no measurement of this
    state (profile_of).  `mode`: 'instrument', or 'effect', which is given no priming."""
    from . import vst3

    return {
        'probe': PROBE_VERSION,
        'mode': mode,
        'binary_sha256': vst3.entry(cfg, name)['executable_sha256'],
        'component': component,
        'state_sha256': state_sha,
        'host_sha256': code_digest(vst3.HOST),
        'rate': vst3.RATE,
        'buffer': vst3.BUFFER,
        **({'prime_seconds': vst3.PRIME_SECONDS} if mode == 'instrument' else {}),
        'adapter_sha256': adapter_sha(),
        'pedalboard': board_identity(cfg),
    }


def board_identity(cfg):
    """The configured pedalboard, by the hash of its record (else of its wheel), as the chain's key names it."""
    board = (cfg or {}).get('pedalboard') or {}
    return board.get('record_sha256') or board.get('sha256')


def profile_of(cfg, name, state_sha, component, profiles=None):
    """A state's instrument profile, or None where no profile is there, or where the one there was measured under another
    identity: another binary, component, state, host, rate, buffer, priming, adapter or pedalboard, or another probe
    (the reader had taken an obsolete record by its file name)."""
    try:
        now = identity(cfg, name, state_sha, component)
    except ValueError:
        return None
    path = profiles_folder(profiles, cfg) / profile_name(now['binary_sha256'], state_sha, component)
    try:
        data = files.read_json(path) if files.regular_file(path) else None
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or any(data.get(k) != v for k, v in now.items()):
        return None
    return data


def summary(report, path):
    if report['mode'] == 'effect':
        lines = [
            f'vst3 check of the effect {report["plugin"]} (state {report["state_sha256"][:12]}), measured, not judged:'
        ]
        for sig, r in report['signals'].items():
            bits = [
                f'repeat {r["repeat"]}',
                f'peak {r["peak_dbfs"]} dBFS',
                f'reported latency {r["reported_latency_samples"]} samples',
                f'first output at frame {r["first_output_frame"]}',
            ]
            if 'level_change_db' in r:
                bits.append(f'level change {r["level_change_db"]:+} dB')
            if 'tail_to_minus_60_db_s' in r:
                bits.append(
                    'tail to -60 dB '
                    + (
                        f'{r["tail_to_minus_60_db_s"]} s'
                        if r['tail_to_minus_60_db_s'] is not None
                        else 'past the window (censored)'
                    )
                )
            if not r['finite']:
                bits.append('NON-FINITE samples')
            lines.append(f'  {sig}: ' + ', '.join(bits))
        if report.get('not_measured'):  # as the instrument's summary says it
            lines.append(f'  not measured in this build: {", ".join(report["not_measured"])}')
        lines.append(
            f'Channels: {report["channels"]}. The latency a plugin reports is taken out, as in a render; its own pre-delay and first output are reported, not moved. Profile: {path}'
        )
        return files.joined(lines)
    lines = [
        f'vst3 check of {report["plugin"]} (state {report["state_sha256"][:12]}), measured, not judged:',
        f'  {report["probed_notes"]} probe notes, {report["sounding_notes"]} sounding; repeat {report["repeat"]}; finite samples: {report["finite"]}',
        f'  repeatably silent at {len(report["silent_notes"])} (key, velocity, longest note probed) triples'
        + (f': {report["silent_notes"][:12]}' if report['silent_notes'] else ''),
        (
            f'  the part as the render plays it, run twice ({report["performance"]["repeat"]}): {report["performance"]["notes"]} notes; '
            'made no sound (the two takes the same with each left out): '
            + (', '.join(f'{k}/{v} at {at:g} s' for at, k, v in report['performance']['silent'][:12]) or 'none')
            + (
                f'; {report["performance"]["unconfirmed"]} quiet in their own window, not confirmed'
                if report['performance'].get('unconfirmed')
                else ''
            )
            + ' (review asks only of the confirmed, while the part is as measured)'
            if report.get('performance')
            else '  the part as the render plays it: not measured (its played copy could not be made)'
        ),
        f'  level by velocity (dB RMS): {report["level_by_velocity_db"]}; onset after the note-on (s, the attack, with the {report.get("reported_latency_samples")} samples of latency the plugin reports taken out): {report["onset_s"]}',
        f'  longest release to -60 dB: {report["release_s_longest"]} s'
        + (' (some notes ring past the window: censored)' if report['release_censored'] else ''),
        f'  the first note against the same note played again: {report["first_against_again_db"]} dB',
        f'  pitch at keys {report["pitch"]["keys"]}, two readings in both runs: {report["pitch"]["octave"]}',
        f"  the plugin's own bend range at key {report['bend_range']['key']} (a held note bent fully up and down against the same note alone, two readings in both runs): "
        + ', '.join(
            f'{way} '
            + (
                f'{r["semitones"]} semitones' + (' (it does not follow the wheel)' if r['semitones'] == 0 else '')
                if r['state'] == 'measured'
                else r['state']
            )
            for way, r in (('up', report['bend_range']['up']), ('down', report['bend_range']['down']))
        ),
        f'  the first probe note played with no priming block against the primed run: {report["primed_against_unprimed"]["state"]}'
        + (
            f' (largest difference {report["primed_against_unprimed"]["largest_difference_dbfs"]} dBFS)'
            if 'largest_difference_dbfs' in report['primed_against_unprimed']
            else ''
        )
        + (f' ({report["primed_against_unprimed"]["why"]})' if report['primed_against_unprimed'].get('why') else ''),
        f'  host tempo: {report["host_tempo"]}; not measured in this build: {", ".join(report["not_measured"])}',
    ]
    level = report['level_by_velocity_db']
    if isinstance(level, dict) and len(level) >= 2 and max(level.values()) - min(level.values()) <= FLAT_DB:
        soft, loud = min(level, key=int), max(level, key=int)
        at = next(k for k, x in enumerate(lines) if x.startswith('  level by velocity'))
        lines.insert(
            at + 1,
            f"  the level by velocity is flat (within {FLAT_DB:g} dB from velocity {soft} to {loud}): the part's written velocities "
            'change its level little or not at all on this sound; its dynamics come from its level_dbfs and automation, '
            'or from a sound whose level follows velocity',
        )
    if report['unknown_pairs']:
        lines.append(
            f"  {len(report['unknown_pairs'])} of the part's (key, velocity) pairs past the probe's 512: unknown"
        )
    lines.append(
        f'Profile: {path}. review asks of a part at the notes its own performance confirmed silent, of a sound read an octave off at every '
        "key tried while the part's notes stay within them, and of a part that bends one way where the plugin's range that way, measured "
        'at a key it bends that way, is not its bend_range, each only while the part plays as measured; the rest is reported only.'
    )
    return files.joined(lines)
