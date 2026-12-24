"""MIT. A code plugin's part engines and effects.

An instrument plays a part: `"engine": "plugin", "plugin": {"engine": "<plugin>:<name>", "settings": {...}}`.  Its job
holds the part's effective synthesis MIDI file itself as the authority (`events.mid`, written as the render writes one
for synthesis but for the sections: its ticks per quarter, tempo and meter changes, the same-tick order, pedal,
controllers, the wheel and the bend range), beside it the notes in seconds read from that file's own tempo map, the
sample rate, the frames and the settings; it writes `take.wav`.  An effect takes a part's samples as they enter it
(`in.wav`) and writes `out.wav` of the same length: `"mix": {"plugin_fx": [{"effect": "<plugin>:<name>", "settings":
{...}}]}`, in their order, after the VST3 effects' place and before width and pan; the chain's output is brought back to
the level it entered at, as a VST3 chain's is.  Each runs through the skill's runner (musiclib/pluginrun.py), only where
the user enabled the plugin's `engines` use, and twice the first time, in fresh processes, for its repeat (`exact` or
`varying`).  A take is checked before it is used and again before it is reused: the render's rate, two channels, 32-bit
float, every sample finite, the exact frames.  The plugin checks its settings; the core checks only that they are JSON
of the declared types."""

import hashlib
import json
import re
from pathlib import Path

from . import files
from .codekey import code_digest

ENGINE = re.compile(r'[a-z][a-z0-9_]{0,39}')  # an engine's name, as provides.engines names it
MAX_SLOTS = 8
FX_TAKE = 'plugin_fx_take'  # the chain's kept output in the part's cache entry: FX_TAKE.f32 and FX_TAKE.json
FX_FORMAT = 1
KINDS = {'text': str, 'number': (int, float), 'bool': bool, 'list': list, 'object': dict}
CHUNK = 1 << 20  # frames read at once where a take's samples are checked


def split(ref):
    """(plugin, engine) of `<plugin>:<engine>`, or None."""
    from . import plugins

    q = plugins.split(ref)
    return q if q and ENGINE.fullmatch(q[1]) else None


def code():
    """The digest of this module's code: a take's identity and an effect's hold it, so a change here makes them again."""
    return code_digest(Path(__file__))


def declared(ref, kind):
    """(the plugin, the engine's declaration) for `ref`, an engine of `kind` ('instrument' or 'effect') that a plugin
    enabled with its `engines` use declares; ValueError naming what is missing otherwise."""
    from . import pluginrun

    q = split(ref)
    if q is None:
        raise ValueError(f"{ref!r} names a plugin's engine as <plugin>:<engine>")
    p = pluginrun.enabled(q[0], 'engines')
    engines = p.manifest['provides']['engines']
    spec = engines.get(q[1])
    if spec is None:
        raise ValueError(f'{p.key} declares no engine {q[1]!r}; it declares {", ".join(sorted(engines))}')
    if spec['kind'] != kind:
        raise ValueError(f'{ref} is an {spec["kind"]}, and an {kind} is named here')
    return p, spec


def settings_problem(spec, settings):
    """What is wrong with `settings` against the engine's declaration (its fields and their JSON types), or None."""
    want = spec.get('settings', {})
    if not isinstance(settings, dict):
        return 'settings is an object'
    for k, v in settings.items():
        if k not in want:
            return f'no setting {k!r}; it takes {", ".join(sorted(want)) or "none"}'
        if not isinstance(v, KINDS[want[k]]) or (
            want[k] in ('number', 'text', 'list', 'object') and isinstance(v, bool)
        ):
            return f'{k} is {want[k]}'
    try:
        json.dumps(settings, allow_nan=False)
    except ValueError:
        return 'a setting holds a number that is not finite'
    return None


def validate_part(t):
    """A part a plugin's instrument plays: its form always; where references are resolved (play), the engine declared
    by a plugin enabled for it, its settings of the declared types and its notes within the declared range."""
    from . import plugins

    tid, spec = t['id'], t.get('plugin')
    if not isinstance(spec, dict) or not split(spec.get('engine')) or not isinstance(spec.get('settings', {}), dict):
        raise ValueError(
            f'{tid}: a part a plugin plays names its engine: "plugin": {{"engine": "<plugin>:<engine>", "settings": {{...}}}}'
        )
    if plugins.mode() != 'play':
        return
    _, d = declared(spec['engine'], 'instrument')
    why = settings_problem(d, spec.get('settings', {}))
    if why:
        raise ValueError(f'{tid}.plugin.settings: {why}')
    low, high = d['range']
    outside = [str(n.get('id')) for n in t['notes'] if not low <= n['pitch'] <= high]
    if outside:
        raise ValueError(
            f'{tid}: {spec["engine"]} plays keys {low} to {high}; notes {", ".join(outside[:5])} lie outside'
            + (f' and {len(outside) - 5} more' if len(outside) > 5 else '')
        )


def validate_fx(t):
    """A part's mix.plugin_fx: its form always (1 to MAX_SLOTS slots); where references are resolved (play), each an
    effect a plugin enabled for it declares, its settings of the declared types."""
    from . import plugins

    tid, slots = t['id'], t['mix']['plugin_fx']
    if not isinstance(slots, list) or not 1 <= len(slots) <= MAX_SLOTS:
        raise ValueError(
            f'{tid}.mix.plugin_fx lists 1 to {MAX_SLOTS} effects: [{{"effect": "<plugin>:<engine>", "settings": {{...}}}}]'
        )
    for k, slot in enumerate(slots):
        where = f'{tid}.mix.plugin_fx[{k}]'
        if (
            not isinstance(slot, dict)
            or not split(slot.get('effect'))
            or not isinstance(slot.get('settings', {}), dict)
        ):
            raise ValueError(f'{where}: {{"effect": "<plugin>:<engine>", "settings": {{...}}}}')
        if plugins.mode() == 'play':
            _, d = declared(slot['effect'], 'effect')
            why = settings_problem(d, slot.get('settings', {}))
            if why:
                raise ValueError(f'{where}.settings: {why}')


def write_events(p, clock, t, path):
    """The part's synthesis MIDI file as its program is given it, written to `path` as sfizz's is, at the tempo as played,
    but without the sections, whose names and places the file would mark: they are no sound, and a section renamed or
    added gave a varying instrument another take.  `clock` is Clock(p)."""
    from . import midi

    written = {k: v for k, v in p['clock'].items() if k != 'rubato'}  # its slowings are in the tempo as played
    played = {**p, 'clock': {**written, 'tempo': clock.tempo}, 'sections': []}
    midi.write(played, path, [t], single_stem=True, render=True)


def dependencies(t, events):
    """What a plugin instrument's take depends on beside the part itself: the plugin and its manifest's SHA-256, the
    engine's name, the settings, the digest of the events file it is given, and this module's code."""
    p, _ = declared(t['plugin']['engine'], 'instrument')
    return {
        'plugin': p.key,
        'manifest_sha256': p.manifest_sha256,
        'engine': split(t['plugin']['engine'])[1],
        'settings': t['plugin'].get('settings', {}),
        'events_sha256': hashlib.sha256(Path(events).read_bytes()).hexdigest(),
        'code': code(),
    }


def fx_identity(t):
    """What a part's plugin effect chain is, in its order: each slot's plugin, manifest SHA-256, engine and settings,
    and this module's code (the processed stem's key holds it, so an old stem never skips a new effect)."""
    slots = []
    for slot in t['mix']['plugin_fx']:
        p, _ = declared(slot['effect'], 'effect')
        slots.append(
            {
                'plugin': p.key,
                'manifest_sha256': p.manifest_sha256,
                'engine': split(slot['effect'])[1],
                'settings': slot.get('settings', {}),
            }
        )
    return {'slots': slots, 'code': code()}


def take_fault(path, frames):
    """Why a take a plugin wrote cannot be used, or None: a WAV at the render's rate, float32 stereo, exactly `frames`
    long (audio.take_fault), every sample finite."""
    import numpy as np

    from . import audio

    fault = audio.take_fault(path, frames)
    if fault:
        return fault
    x, _ = audio.read_wav(path)
    for k in range(0, len(x), CHUNK):
        if not np.isfinite(x[k : k + CHUNK]).all():
            return f'a sample that is not finite near {k / audio.RATE:.1f} s'
    del x
    return None


def notes_in_seconds(events, clock):
    """The notes of a synthesis MIDI file the skill wrote, in seconds by its own tempo map: [{"on", "off", "pitch",
    "velocity", "channel"}], in the order they start.  `clock` is the one the file was written by: of two changes that
    fall on one tick the file's last holds, and reading it back gives them in no order."""
    from . import midi

    parsed = midi.read_own(events)
    div = parsed['division']
    last = {round(beat * midi.TPQ): round(60_000_000 / bpm) for beat, bpm in clock.tempo}
    tempos = sorted({**dict(parsed['tempos']), **last}.items())

    def seconds(tick):
        at, tempo, s = 0, 500000, 0.0
        for t, us in tempos:
            if t >= tick:
                break
            s += (t - at) * tempo / 1e6 / div
            at, tempo = t, us
        return s + (tick - at) * tempo / 1e6 / div

    notes = [n for tr in parsed['tracks'] for n in tr['notes']]
    notes.sort(key=lambda n: (n['tick'], n['pitch']))
    return [
        {
            'on': round(seconds(n['tick']), 6),
            'off': round(seconds(n['end_tick']), 6),
            'pitch': n['pitch'],
            'velocity': n['velocity'],
            'channel': n['channel'],
        }
        for n in notes
    ]


def _stopped():
    """Whether this thread's render was stopped (another part failed): the runner then stops the program."""
    from . import audio

    try:
        audio.check_cancel('a plugin engine')
    except audio.Cancelled:
        return True
    return False


def log_of(logs, tid):
    """The log of a part's instrument, the run whose take the part plays."""
    return Path(logs) / f'{tid}.plugin_engine.0.log'


def render(t, events, clock, out, entry, frames, logs):
    """The part's take from its plugin's instrument, copied to `out` (a staged file in the part's cache entry, which the
    caller publishes through the entry's journal); made twice in fresh processes, the first time a key is made, for its
    repeat, which `entry`, the folder, keeps beside the take (plugin_engine.json).  `clock` is the one `events`, its MIDI
    file, was written by.  Returns whether the take is one to play again: a silent one is not, nor one so quiet or so
    loud that the part's level cannot be set by it (once what silenced its program is put right, it is run again)."""
    import shutil

    from . import audio, pluginrun
    from .played import save_json
    from .render import GAINS_DB

    p, _ = declared(t['plugin']['engine'], 'instrument')
    name = split(t['plugin']['engine'])[1]
    job = {
        'kind': 'instrument',
        'engine': name,
        'settings': t['plugin'].get('settings', {}),
        'rate': audio.RATE,
        'frames': frames,
        'midi': 'events.mid',
        'notes': notes_in_seconds(events, clock),
        'take': 'take.wav',
    }

    def take_file(rel, path):
        return None if rel != 'take.wav' else take_fault(path, frames)

    digests = []
    for k in range(2):
        log = Path(logs) / f'{t["id"]}.plugin_engine.{k}.log'
        with pluginrun.run(
            p.name, 'engines', job, p.manifest['timeout_s'], take_file, _stopped, {'events.mid': events}, log
        ) as (_, got):
            if 'take.wav' not in got:
                raise ValueError(f'{t["id"]}: {p.key} {name} returned no take.wav (its log: {log})')
            if k == 0:
                shutil.copyfile(got['take.wav'], out)
                digests.append(audio.audio_hash(out))
            else:
                digests.append(audio.audio_hash(got['take.wav']))
    fault = take_fault(out, frames)  # the copy as it stands in the entry
    if fault:
        raise ValueError(f'{t["id"]}: the take {p.key} {name} made: {fault}')
    repeat = 'exact' if digests[0] == digests[1] else 'varying'
    save_json(Path(entry) / 'plugin_engine.json', {'plugin': p.key, 'engine': name, 'repeat': repeat})
    try:
        gain = t['mix']['level_dbfs'] - audio.reference_level(out, t['mix'].get('level_mode', 'active_rms'))
    except ValueError:
        return False
    return GAINS_DB[0] <= gain <= GAINS_DB[1]


def _take_key(x, t):
    import numpy as np

    h = hashlib.sha256(json.dumps(fx_identity(t), sort_keys=True).encode())
    h.update(np.ascontiguousarray(x, dtype='<f4').tobytes())
    return h.hexdigest()


def _sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def _kept(folder, key, frames):
    """The chain's take kept in the part's cache entry under `key`, whole, and its record; or None."""
    import numpy as np

    if folder is None:
        return None
    meta, data = Path(folder) / f'{FX_TAKE}.json', Path(folder) / f'{FX_TAKE}.f32'
    try:
        record = files.read_json(meta) if files.regular_file(meta) else None
    except (OSError, ValueError):
        return None
    if (
        not isinstance(record, dict)
        or record.get('key') != key
        or record.get('format') != FX_FORMAT
        or record.get('repeat') not in ('exact', 'varying')
        or not files.regular_file(data)
        or data.stat().st_size != frames * 2 * 4
        or _sha(data) != record.get('sha256')
    ):
        return None
    y = np.fromfile(data, dtype='<f4').reshape(frames, 2)
    return (y, record) if np.isfinite(y).all() else None


def take_is_kept(folder, key, frames, sha=None):
    """Whether the chain's take kept under `key` in the cache entry `folder` is whole and the one its run would use
    again: a cached stem whose chain varies is used only beside it, so that the headphone version plays that take too;
    `sha`, the digest of the take the stem was made from."""
    found = _kept(folder, key, frames)
    return found is not None and (sha is None or found[1].get('sha256') == sha)


def apply_fx(src, dst, t, logs, keep=None):
    """The part's audio `src` through its plugin effects in order, then back to the level it entered at (a VST3 chain's
    arithmetic), written to `dst`.  The chain's output is kept in the part's cache entry (`keep`) under a key of its
    identity and the samples entering it; the first run of a key is made twice in fresh processes for its repeat.
    Returns what the receipt keeps."""
    import numpy as np

    from . import audio, pluginrun

    tid = t['id']
    x = np.array(audio.read_wav(src)[0], dtype=np.float32)
    frames = len(x)
    key = _take_key(x, t)
    found = _kept(keep, key, frames)
    take_sha = None
    if found is not None:
        y, record = found
        repeat, reused, take_sha = record['repeat'], True, record['sha256']
    else:
        runs = []
        for k in range(2):
            y = x
            for n, slot in enumerate(t['mix']['plugin_fx']):
                p, _ = declared(slot['effect'], 'effect')
                name = split(slot['effect'])[1]
                job = {
                    'kind': 'effect',
                    'engine': name,
                    'settings': slot.get('settings', {}),
                    'rate': audio.RATE,
                    'frames': frames,
                    'input': 'in.wav',
                    'take': 'out.wav',
                }

                def out_file(rel, path):
                    return None if rel != 'out.wav' else take_fault(path, frames)

                def entering(path, y=y):
                    audio.write_wav(path, y)

                log = Path(logs) / f'{tid}.plugin_fx.{n}.{k}.log'
                with pluginrun.run(
                    p.name, 'engines', job, p.manifest['timeout_s'], out_file, _stopped, {'in.wav': entering}, log
                ) as (_, got):
                    if 'out.wav' not in got:
                        raise ValueError(f'{tid}: {p.key} {name} returned no out.wav (its log: {log})')
                    y = np.array(audio.read_wav(got['out.wav'])[0], dtype=np.float32)
            runs.append(y)
        y = runs[0]
        repeat, reused = ('exact' if np.array_equal(runs[0], runs[1]) else 'varying'), False
        del runs
    # the level returned before anything is kept: a chain that leaves the part silent stops the render, and the entry
    # keeps the take it had
    mode, change = t['mix'].get('level_mode', 'active_rms'), None
    try:
        before = audio.level_of(x, mode)
    except ValueError:
        before = None
    if before is not None:
        try:
            change = audio.level_of(y, mode) - before
        except ValueError:
            chain = ', '.join(s['effect'] for s in t['mix']['plugin_fx'])
            raise ValueError(
                f"{tid}: its mix.plugin_fx chain ({chain}) leaves it silent: check the effects' settings, and the log of "
                f'each, {Path(logs) / f"{tid}.plugin_fx.<its place>.0.log"}'
            ) from None
    if not reused and keep is not None:
        data, meta = Path(keep) / f'{FX_TAKE}.f32', Path(keep) / f'{FX_TAKE}.json'
        with files.staged(data) as f:
            f.write(np.ascontiguousarray(y, dtype='<f4').tobytes())
        from .model import save_json

        take_sha = _sha(data)
        save_json(
            meta,
            {'key': key, 'format': FX_FORMAT, 'frames': frames, 'sha256': take_sha, 'repeat': repeat, 'track': tid},
        )
    if change is not None:
        y = y * np.float32(10 ** (-change / 20))
    audio.write_wav(dst, y)
    return {
        'state': 'applied',
        'repeat': repeat,
        'take_reused': reused,
        'take_key': key,
        'take_sha256': take_sha,
        'slots': [s['effect'] for s in t['mix']['plugin_fx']],
        'level_change_db': None if change is None else round(change, 2),
    }
