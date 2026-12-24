"""MIT. A plugin's own Surge XT patches measured as the catalog's were (references/surge-catalog.json): `studio.py plugin
measure <folder> --config <config>` plays each patch of a plugin's `surge_patches` through the skill's Surge XT host
(scripts/surge_host.py, a separate GPL program, as a render plays a Surge part) and writes the catalog's figures into
the entry: what it sounds like on one probe note, its pitch flags and the octave it is played at, what its mod wheel
and macros move, what a note's velocity, its key and the other per-note sources move in its envelopes, and the words.

The probe, the figures and the lines that give a word are the catalog's own (the repository's scripts surge_catalog.py,
surge_controls.py and surge_motion.py measured the 3,008 patches so; this module brings their measurement in, outside the
synthesis closure): one note in the role's usual register (C2 for basses, C5 for leads, plucks and brass, C4 otherwise)
at velocity 100, 50 ms after the patch loads, held 1.2 s, then 2.4 s of release, played three times by one process, each
from the patch loaded afresh, every figure their median, those of the held note's course (motion.py) too.  A patch whose
LFOs run from the moment it loads, or one that glides from the note before, reads otherwise at another moment or in a
process of its own.  The figures say what the patch does, never how it sounds to a listener."""

import json
import math
import re
import sys
import tempfile
from pathlib import Path

RATE = 48000
LEAD, HOLD, AFTER = 0.05, 1.2, 2.4
PLAYINGS = 3
STEADY_PCT = 10.0
WHEEL, MACROS = 6, range(7, 15)
# The sources that differ from one note to the next (Surge XT's modulation sources), and what they can move in the course
# of a note's level: an envelope's attack, decay and sustain and their shapes, and a filter's envelope amount.
PER_NOTE = {
    1: 'velocity',
    2: 'key',
    38: 'lowest key',
    39: 'highest key',
    40: 'latest key',
    31: 'random',
    32: 'random',
    33: 'alternate',
    34: 'alternate',
    **{23 + k: f'scene LFO {k + 1}' for k in range(6)},
}
ENVELOPE = re.compile(r'[ab]_(?:env[12]_(?:attack|decay|sustain)(?:_shape)?|filter[12]_envmod)')
NAMES = [
    (r'filter(\d)_cutoff', lambda g: f'filter {g[0]} cutoff'),
    (r'filter(\d)_resonance', lambda g: f'filter {g[0]} resonance'),
    (r'filter(\d)_envmod', lambda g: f'filter {g[0]} envelope amount'),
    (r'filter(\d)_keytrack', lambda g: f'filter {g[0]} key tracking'),
    (r'f_balance', lambda g: 'filter balance'),
    (r'env1_(attack|decay|sustain|release)', lambda g: f'amp envelope {g[0]}'),
    (r'env2_(attack|decay|sustain|release)', lambda g: f'filter envelope {g[0]}'),
    (r'env1_(attack|decay|release)_shape', lambda g: f'amp envelope {g[0]} shape'),
    (r'env2_(attack|decay|release)_shape', lambda g: f'filter envelope {g[0]} shape'),
    (r'vca_level', lambda g: 'level'),
    (r'volume', lambda g: 'scene level'),
    (r'lfo(\d+)_magnitude', lambda g: f'LFO {int(g[0]) + 1} depth'),
    (r'lfo(\d+)_rate', lambda g: f'LFO {int(g[0]) + 1} rate'),
    (r'lfo(\d+)_decay', lambda g: f'LFO {int(g[0]) + 1} decay'),
    (r'fm_depth', lambda g: 'FM depth'),
    (r'ws_drive', lambda g: 'waveshaper drive'),
    (r'osc(\d)_param(\d)', lambda g: f'oscillator {g[0]} parameter {int(g[1]) + 1}'),
    (r'send_fx_(\d)', lambda g: f'send to effect {g[0]}'),
    (r'fx(\d)_p(\d+)', lambda g: f'effect {g[0]} parameter {int(g[1]) + 1}'),
]


def describe(param):
    """A parameter's name in words: the ones a composer reaches for named, the rest by their place in the patch."""
    m = re.fullmatch(r'([ab])_(.+)', param)
    rest = m.group(2) if m else param
    for pattern, name in NAMES:
        g = re.fullmatch(pattern, rest)
        if g:
            return name(g.groups())
    return param


def routes(xml):
    """(source, parameter, depth) for every modulation routing in a patch's XML."""
    out = []
    for m in re.finditer(r'<(\w+) type="\d+" value="[^"]*"[^>]*?(?<!/)>(.*?)</\1>', xml, re.S):
        for src, depth in re.findall(r'<modrouting source="(\d+)" depth="([-\d.e]+)"', m.group(2)):
            out.append((int(src), m.group(1), float(depth)))
    return out


def target(param, depth):
    unit = ' semitones' if param.endswith('cutoff') else ''
    return f'{describe(param)} {depth:+.0f}{unit}' if unit else f'{describe(param)} {depth:+.2f}'


def per_note(rs):
    """What the sources that differ from note to note move in a patch's envelopes, by source, each target once."""
    out = {}
    for s, p, d in rs:
        if s in PER_NOTE and ENVELOPE.fullmatch(p):
            hits = out.setdefault(PER_NOTE[s], [])
            if target(p, d) not in hits:
                hits.append(target(p, d))
    return out


def kinds(rel, blob):
    """(whether a patch is built for MPE, whether one key of it plays a chord), as the catalog knows its patches' kinds: by
    the category they lie in.  A plugin's patch lies in folders of its author's own naming, so its category is read from
    both places that may state it: those folders (`rel`, its path in the plugin; its own name too for MPE) and the patch's
    metadata, which Surge XT writes as it saves one."""
    xml = blob[blob.find(b'<?xml') :].decode('utf-8', 'replace')
    meta = re.search(r'<meta\b[^>]*>', xml)
    stated = re.search(r'\bcategory="([^"]*)"', meta.group(0)) if meta else None
    category = stated.group(1) if stated else ''
    # words of their own: "trumpet" holds the letters of MPE too, and "harpsichord" those of chord
    said = lambda word, text: re.search(rf'(?i)(?<![a-z]){word}(?![a-z])', text) is not None
    return said('mpe', f'{category}/{rel}'), said('chords?', f'{category}/{rel.rpartition("/")[0]}')


def controls(blob):
    """(wheel, macros, per_note, flags of the patch's text) read from a patch file."""
    xml = blob[blob.find(b'<?xml') :].decode('utf-8', 'replace')
    rs = routes(xml)
    labels = dict(re.findall(r'<entry i="(\d)" bipolar="\d" v="[-\d.]+" label="([^"]*)"', xml))
    macros = {}
    for k, src in enumerate(MACROS, start=1):
        hits = [target(p, d) for s, p, d in rs if s == src]
        if hits:
            label = labels.get(str(k - 1), '-')
            macros[str(k)] = {'label': None if label == '-' else label, 'targets': hits}
    flags = (['microtonal'] if re.search(r'<tuning\b|\.scl', xml) else []) + (
        ['tempo-synced'] if 'temposync="1"' in xml else []
    )
    return [target(p, d) for s, p, d in rs if s == WHEEL], macros, per_note(rs), flags


def analyse(y, pitch):
    """One playing's figures on the held note (the catalog's): level, centroid, the shares above 2 and 5 kHz, attack,
    tail, width and the pitch as a ratio to the written note's."""
    import numpy as np

    mono = y.mean(axis=1)
    hop = int(0.01 * RATE)
    env = np.array([np.sqrt(np.mean(mono[i : i + hop] ** 2)) for i in range(0, len(mono) - hop, hop)])
    peak = float(env.max()) if len(env) else 0.0
    if peak < 1e-5:
        return {'silent': True}
    on, off = int(LEAD / 0.01), int((LEAD + HOLD) / 0.01)
    half = next((i for i in range(on, len(env)) if env[i] >= peak / 2), on)
    floor = peak * 10 ** (-60 / 20)
    after = [i for i in range(off, len(env)) if env[i] < floor]
    tail = (after[0] - off) * 0.01 if after else None
    held = mono[int((LEAD + min(0.3, HOLD / 2)) * RATE) : int((LEAD + HOLD) * RATE)]
    n = 1 << int(math.log2(len(held)))
    p = np.abs(np.fft.rfft(held[:n] * np.hanning(n))) ** 2
    f = np.fft.rfftfreq(n, 1 / RATE)
    band = (f >= 50) & (f <= 16000)
    total = p[band].sum() or 1e-30
    f0 = 440 * 2 ** ((pitch - 69) / 12)
    ac = np.fft.irfft(np.abs(np.fft.rfft(held[:n], 2 * n)) ** 2)[:n]
    lo, hi = int(RATE / (f0 * 2.5)), min(n - 1, int(RATE / (f0 * 0.4)))
    lag = lo + int(np.argmax(ac[lo:hi])) if hi > lo else 0
    ratio = round(RATE / lag / f0, 3) if lag and ac[lag] > 0.3 * ac[0] else None
    side, mid = ((y[:, 0] - y[:, 1]) / 2) ** 2, ((y[:, 0] + y[:, 1]) / 2) ** 2
    return {
        'rms_db': round(20 * math.log10(max(1e-12, float(np.sqrt(np.mean(mono[int(LEAD * RATE) :] ** 2))))), 1),
        'centroid_hz': round(float((f[band] * p[band]).sum() / total)),
        'above_2k_pct': round(float(100 * p[band & (f >= 2000)].sum() / total), 2),
        'above_5k_pct': round(float(100 * p[band & (f >= 5000)].sum() / total), 2),
        'attack_s': round((half - on) * 0.01, 2),
        'tail_s': None if tail is None else round(tail, 2),
        'width_db': round(10 * math.log10(max(1e-12, side.sum()) / max(1e-12, mid.sum())), 1),
        'pitch_ratio': ratio,
    }


def together(playings):
    """The medians of the playings, and how far the centroid moved between them; silent in any, silent."""
    if any(p.get('silent') for p in playings):
        return {'silent': True}

    def median(key, digits):
        values = sorted(p[key] for p in playings if p[key] is not None)
        if not values:
            return None
        k = len(values) // 2
        middle = values[k] if len(values) % 2 else (values[k - 1] + values[k]) / 2
        return round(middle, digits) if digits else round(middle)

    out = {
        key: median(key, d)
        for key, d in (
            ('rms_db', 1),
            ('centroid_hz', 0),
            ('above_2k_pct', 2),
            ('above_5k_pct', 2),
            ('attack_s', 2),
            ('tail_s', 2),
            ('width_db', 1),
            ('pitch_ratio', 3),
        )
    }
    centroids = [p['centroid_hz'] for p in playings]
    out['centroid_spread_pct'] = round(100 * (max(centroids) / min(centroids) - 1), 1) if min(centroids) > 0 else None
    return out


def words(m):
    """The catalog's words for the figures: brightness, attack, tail, width and whether it held still."""
    c = m['centroid_hz']
    bright = None if not c else 'dark' if c < 400 else 'warm' if c < 800 else 'mid' if c < 1500 else 'bright'
    a = m['attack_s']
    attack = 'fast attack' if a < 0.03 else 'soft attack' if a < 0.25 else 'slow swell'
    t = m['tail_s']
    tail = 'long tail' if t is None else 'dry' if t < 0.1 else 'short tail' if t < 1.2 else 'long tail'
    width = 'mono' if m['width_db'] < -40 else 'narrow' if m['width_db'] < -12 else 'wide'
    spread = m['centroid_spread_pct']
    still = '' if spread is None else ', steady' if spread <= STEADY_PCT else ', moving'
    return ', '.join(w for w in (bright, attack, tail, width) if w) + still


def octave_of(ratio):
    """The transpose a measured pitch ratio gives: +12 an octave under its key, -12 an octave over, else 0."""
    if ratio and abs(ratio - 0.5) < 0.03:
        return 12
    if ratio and abs(ratio - 2) < 0.1:
        return -12
    return 0


def probe_of(role):
    return 36 if role == 'bass' else 72 if role in ('lead', 'pluck', 'brass') else 60


def play(cfg, path, sha, note):
    """The playings of a patch's probe note through the skill's Surge XT host, as the catalog's were made: one process, the
    patch loaded afresh for each, the note LEAD seconds after it.  Returns each one's samples, stereo."""
    import numpy as np
    from . import audio, surge

    token = surge.token_of('probe', sha, 'pad', 0, 'warm_pad')
    surge.RESOLVED[token] = {
        'sha256': sha,
        'role': 'pad',
        'transpose': 0,
        'fallback': 'warm_pad',
        'file': str(path),
        'name': str(path),
    }
    plugin, pylib, patch = surge.locate(cfg, {'id': 'probe', 'surge': {'preset': token}})
    with tempfile.TemporaryDirectory(prefix='patch-measure-') as work:
        outs, job = [Path(work) / f'probe_{k}.wav' for k in range(PLAYINGS)], Path(work) / 'job.json'
        job.write_text(
            json.dumps(
                {
                    'plugin': str(plugin),
                    'pylib': str(pylib),
                    'patch': str(patch),
                    'out': str(outs[0]),
                    'again': [str(p) for p in outs[1:]],
                    'rate': RATE,
                    'events': [[bytes([0x90, note, 100]).hex(), LEAD], [bytes([0x80, note, 0]).hex(), LEAD + HOLD]],
                    'duration': LEAD + HOLD + AFTER,
                    'trim': 0,
                    'macros': {},
                    'bend_range': 2,
                }
            ),
            encoding='utf-8',
        )
        audio.run(
            [sys.executable, str(surge.SCRIPTS / 'surge_host.py'), str(job)],
            work,
            'surge',
            timeout=600,
            cwd=surge.SCRIPTS,
        )
        return [np.asarray(audio.read_wav(p)[0], dtype=np.float64) for p in outs]


def course_of(played, pitch, ratio):
    """The held note's course over the playings (motion.measure), as the catalog's: each figure the median of the playings
    it was read for, given only where more than half were, the inharmonic share only where those fall on one side of its
    line; {} where every playing is silent."""
    import numpy as np
    from . import motion

    rows = [motion.measure(y, RATE, pitch, ratio, LEAD, HOLD) for y in played]
    heard = [r for r in rows if not r.get('silent')]
    out = {}
    for key in heard[0] if heard else ():
        values = [float(r[key]) for r in heard if r.get(key) is not None]
        out[key] = float(np.median(values)) if 2 * len(values) > len(rows) else None
        if key == 'inharmonic_pct' and len({v >= motion.LINES['inharmonic'] for v in values}) > 1:
            out[key] = None
    return out


def measure(cfg, path, sha, role, rel=''):
    """A patch's row as the catalog's are: its transpose, flags, wheel, macros, per-note routes, measured figures and
    words, from its playings at the role's probe note (a patch whose pitch reads an octave off is played again where its
    transpose plays it, its pitch ratio kept from the first).  `rel`, its path in the plugin, and its own metadata say its
    category (kinds): a patch built for MPE is flagged so, and one that plays a chord on one key has no inharmonic share,
    its partials lying on several pitches' harmonics."""
    from . import motion

    pitch = probe_of(role)
    blob = Path(path).read_bytes()
    wheel, macros, routes_per_note, flags = controls(blob)
    mpe, chord = kinds(rel, blob)
    flags = ['MPE'] * mpe + flags
    played = play(cfg, path, sha, pitch)
    m = together([analyse(y, pitch) for y in played])
    transpose = octave_of(m.get('pitch_ratio')) if not m.get('silent') else 0
    if transpose:
        ratio = m['pitch_ratio']
        played = play(cfg, path, sha, max(0, min(127, pitch + transpose)))
        m = {**together([analyse(y, pitch) for y in played]), 'pitch_ratio': ratio}
    if m.get('silent'):
        return {
            'transpose': 0,
            'flags': flags + ['silent on a plain note'],
            'wheel': wheel,
            'macros': macros,
            'per_note': routes_per_note,
            'measured': {'probe_pitch': pitch},
            'character': 'silent on a plain note',
        }
    ratio = m.get('pitch_ratio')
    if not transpose and ratio and abs(ratio - 1) > 0.03:
        flags.append('off its written pitch')
    elif not transpose and ratio is None:
        flags.append('no clear pitch')
    # its pitch is followed where the ratio puts it as played (moved by the transpose), and not at all where none is sure
    sure = ratio is not None and not {'no clear pitch', 'off its written pitch'} & set(flags)
    course = course_of(played, pitch, ratio * 2 ** (transpose / 12) if sure else None)
    if chord and course:
        course['inharmonic_pct'] = None
    figures = {k: v if v is None else round(v, 3 if k.endswith('_oct') else 1) for k, v in course.items()}
    measured = {'probe_pitch': pitch, **{k: v for k, v in m.items() if k != 'silent'}, **figures}
    moving = ', '.join(motion.words(course))  # as the catalog writes them (a list's text broke the exact-word match)
    character = words(m) + (f', {moving}' if moving else '')
    return {
        'transpose': transpose,
        'flags': flags,
        'wheel': wheel,
        'macros': macros,
        'per_note': routes_per_note,
        'measured': measured,
        'character': character,
    }


def measure_folder(folder, cfg):
    """Each Surge patch of the plugin in `folder` (its manifest's `surge_patches`) measured, its entry's fields written
    into the data file as the catalog holds them; the manifest's hash of that file is then the author's to write
    (studio.py plugin check --write-files).  Returns the lines that say what was measured."""
    from . import files, plugins

    folder = Path(folder).resolve()  # the host opens each patch by its path, from its own folder: never a relative one
    m, _ = plugins.read_manifest(folder)
    rel = (m.get('provides') or {}).get('surge_patches') if isinstance(m, dict) else None
    if not isinstance(rel, str):
        raise ValueError(f'{folder}: the plugin provides no surge_patches')
    path = folder / Path(*rel.split('/'))
    data = files.read_json(path)
    lines = []
    for row in data.get('entries') or []:
        entry = row.get('entry') if isinstance(row, dict) else None
        if not isinstance(entry, dict) or not isinstance(entry.get('file'), str):
            continue
        fxp = folder / Path(*entry['file'].split('/'))
        files.no_links(fxp, below=folder)
        if not files.regular_file(fxp):
            raise ValueError(f'{entry["file"]}: no such patch file in {folder}')
        got = measure(cfg, fxp, plugins.file_sha256(fxp), entry.get('role'), entry['file'])
        entry.update(got)
        lines.append(f'{row.get("id")}: {got["character"]}' + (f' [{", ".join(got["flags"])}]' if got['flags'] else ''))
    tmp = path.with_name(path.name + '.measured.tmp')
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8', newline='\n')
    files.replace(tmp, path)
    return lines + [
        f'Wrote the figures into {rel}; write its hash into the manifest with studio.py plugin check {folder} --write-files'
    ]
