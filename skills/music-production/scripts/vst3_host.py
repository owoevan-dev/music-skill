# SPDX-License-Identifier: GPL-3.0-or-later
"""The general VST3 host: plays one part through a VST3 instrument, or one
part's audio through a VST3 effect, with pedalboard, and writes a 32-bit float WAV; or sets a plugin's sound and saves
its state.

Like the two Surge XT hosts, this program is GPL-3.0-or-later (it loads pedalboard, GPL-3.0) and the skill runs it as a separate
program, exchanging only files with it: a job file in, a WAV or a state file out.  No GPL code runs in the skill's own
processes.  The skill checks the plugin binary's SHA-256 against its configuration before it writes a job; the host
loads the path the job names.

Modes (the job's "mode"):
- "instrument": the saved state restored, a silent priming block played and cut (its length the job's), the part's timed
  MIDI messages played with reset=False to the job's duration;
- "effect": the saved state restored, the input WAV (stereo) processed in buffers, the output collected and flushed with
  silence until it has the input's frames (pedalboard compensates the latency a plugin reports; nothing is moved for an
  effect's pre-delay or reflections), a plugin that does not return two channels refused;
- "setup": the state restored where one is given, a .vstpreset loaded or parameters set by name, the window opened only
  where the job asks for it (the user's own command), and the state written to the job's file;
- "params": every parameter's name, the value it shows and what it takes, the state restored where one is given, written
  as JSON to the job's "out".

The host provides no project transport (pedalboard's instrument call takes no tempo or bar position): a plugin's own
tempo-synced behaviour plays at its default tempo, and the check reports "host tempo: not provided".

The licence text is in ../LICENSES/GPL-3.0-or-later.txt.

Usage: python vst3_host.py <job.json>
"""

import json
import struct
import sys
from pathlib import Path


def write_float_wav(path, x, rate):
    raw = x.astype('<f4').tobytes()
    fmt = struct.pack('<HHIIHH', 3, x.shape[1], rate, rate * x.shape[1] * 4, x.shape[1] * 4, 32)
    with Path(path).open('wb') as f:
        f.write(
            b'RIFF'
            + struct.pack('<I', 36 + len(raw))
            + b'WAVEfmt '
            + struct.pack('<I', 16)
            + fmt
            + b'data'
            + struct.pack('<I', len(raw))
            + raw
        )


def read_float_wav(path, np):
    data = Path(path).read_bytes()
    if data[:4] != b'RIFF' or data[8:12] != b'WAVE':
        raise SystemExit('the effect input is not a WAV file')
    pos, fmt, payload = 12, None, None
    while pos + 8 <= len(data):
        name, size = struct.unpack_from('<4sI', data, pos)
        body = data[pos + 8 : pos + 8 + size]
        if name == b'fmt ':
            fmt = struct.unpack_from('<HHIIHH', body)
        elif name == b'data':
            payload = body
        pos += 8 + size + (size % 2)
    if fmt is None or payload is None or fmt[0] != 3 or fmt[5] != 32:
        raise SystemExit('the effect input is not a 32-bit float WAV')
    return np.frombuffer(payload, dtype='<f4').reshape(-1, fmt[1]), fmt[2]


def _state_property(plugin):
    """The plugin class's own raw_state property: set and read through it, the state skips pedalboard's description of
    every parameter, which it runs again whenever a plugin attribute is set (surge_host.py measured one to five minutes
    for Surge XT's 2855 parameters; pedalboard 0.9.26, pinned).  None where pedalboard lacks it."""
    return next((k.__dict__['raw_state'] for k in type(plugin).__mro__ if 'raw_state' in k.__dict__), None)


def load(job, state=None):
    """pedalboard and the plugin, its state restored from the job's file (or from `state`, bytes, where given)."""
    sys.path.insert(0, job['pylib'])
    import pedalboard

    try:  # no description of every parameter at load: a parameter is built only where a job names it (names, parameter)
        from pedalboard import _pedalboard as pb

        describe = pb._PythonExternalPluginMixin.__set_initial_parameter_values__
        pb._PythonExternalPluginMixin.__set_initial_parameter_values__ = lambda self, values: (
            describe(self, values) if values else None
        )
    except AttributeError:
        pass
    kwargs = {'plugin_name': job['component']} if job.get('component') else {}
    plugin = pedalboard.load_plugin(job['plugin'], **kwargs)
    data = state if state is not None else Path(job['state']).read_bytes() if job.get('state') else None
    if data is not None:
        prop = _state_property(plugin)
        if prop is not None:
            prop.__set__(plugin, data)
        else:
            plugin.raw_state = data
    return pedalboard, plugin


def kind_problem(plugin, role, name):
    """Why the plugin cannot take the role a part gives it, or None: a part's instrument plays notes (an effect takes
    audio only), and a slot of a part's chain takes audio (an instrument takes notes only).  A plugin that is both passes."""
    if role == 'instrument' and not getattr(plugin, 'is_instrument', True):
        return (
            f"{name} is an effect, which plays no notes: set it on a part's chain (vst3 setup with --slot), or choose an "
            'instrument for the part'
        )
    if role == 'effect' and not getattr(plugin, 'is_effect', True):
        return f'{name} is an instrument, which takes no audio: choose an effect for the slot, or play a part with it (engine "vst3")'
    return None


def play(plugin, job, np):
    """The part's messages through an instrument: (frames x 2 at the job's length, the latency the plugin reports).  The
    plugin is primed with silence, then plays without a reset, so pedalboard does not take its reported latency out (it does
    so only in a call that resets): the host renders that much longer and drops it from the start, the latency the plugin
    reports and no more (a sound's own attack stays)."""
    rate, buffer = job['rate'], job['buffer']
    prime = int(round(job.get('prime_seconds', 0) * rate))
    if prime:
        plugin([], duration=prime / rate, sample_rate=rate, num_channels=2, buffer_size=buffer, reset=True)
    reported = int(getattr(plugin, 'reported_latency_samples', 0) or 0)
    late = reported if prime else 0
    events = [(bytes.fromhex(data), seconds) for data, seconds in job['events']]
    out = plugin(
        events,
        duration=job['duration'] + late / rate,
        sample_rate=rate,
        num_channels=2,
        buffer_size=buffer,
        reset=not prime,
    )
    x = np.asarray(out, dtype=np.float32)
    if x.ndim != 2 or x.shape[0] != 2:
        raise SystemExit(f'the plugin returned {x.shape} for two channels')
    x = x.T[late:]
    if not np.isfinite(x).all():
        raise SystemExit('non-finite samples')
    return x, reported


def instrument(job, np):
    _, plugin = load(job)
    fault = kind_problem(plugin, 'instrument', Path(job['plugin']).name)
    if fault:
        raise SystemExit(fault)
    x, reported = play(plugin, job, np)
    write_float_wav(job['out'], x, job['rate'])
    if job.get('report'):
        Path(job['report']).write_text(json.dumps({'reported_latency_samples': reported}), encoding='utf-8')


DC_HZ = 5.0  # the first-order high-pass a chain ends with, as the Surge XT Effects host's (surgefx_host.py)


def process(plugin, x, rate, buffer, np):
    """`x` (frames x 2) through an effect: (its output at the input's frames, the flushes it needed).  The whole part goes in
    one call with the plugin reset, so that pedalboard takes out the latency the plugin reports:
    fed in buffers with no reset after the first, a plugin reporting 2,048 samples put the part 2,048 samples late
    (2026-12-06).  A plugin that still returns fewer frames than it was given is flushed with silence, as before."""
    frames = len(x)
    out = np.asarray(plugin(x.T.copy(), sample_rate=rate, buffer_size=buffer, reset=True), dtype=np.float32)
    if out.ndim != 2 or out.shape[0] != 2:
        raise SystemExit(f'the plugin returned {out.shape} for stereo input: refused (0.14 plays stereo only)')
    pieces, got, flushes = [out.T], out.shape[1], 0
    silence = np.zeros((buffer, 2), dtype=np.float32)
    # a plugin that buffers returns fewer frames than it was given: flushed with silence until the input's length is out
    while got < frames:
        flushes += 1
        if flushes > max(64, 4 * frames // buffer + 64):
            raise SystemExit('the plugin returned no more audio while it was flushed')
        out = np.asarray(plugin(silence.T.copy(), sample_rate=rate, buffer_size=buffer, reset=False), dtype=np.float32)
        if out.ndim != 2 or out.shape[0] != 2:
            raise SystemExit(f'the plugin returned {out.shape} for stereo input: refused (0.14 plays stereo only)')
        pieces.append(out.T)
        got += out.shape[1]
    return np.concatenate(pieces)[:frames], flushes


def through(job, slot, x, rate, np):
    """`x` (frames x 2) through one effect slot (process()); a plugin that does not return two channels refused.  Returns
    (the output, the slot's report)."""
    _, plugin = load({**job, **slot})
    fault = kind_problem(plugin, 'effect', Path(slot['plugin']).name)
    if fault:
        raise SystemExit(fault)
    y, flushes = process(plugin, x, rate, job['buffer'], np)
    if not np.isfinite(y).all():
        raise SystemExit('non-finite samples')
    nz = np.flatnonzero(np.abs(y).max(axis=1) > 1e-6)
    return y, {
        'reported_latency_samples': int(getattr(plugin, 'reported_latency_samples', 0) or 0),
        'flushes': flushes,
        'first_output_frame': int(nz[0]) if len(nz) else None,
    }


def effect(job, np):
    """The input through the job's slots in order (one slot as the job itself names it, for the check), then, where the
    job finishes the chain, the 5 Hz first-order high-pass once; nothing is moved for an effect's timing."""
    x, rate = read_float_wav(job['input'], np)
    if x.shape[1] != 2:
        raise SystemExit('the effect input is not stereo')
    if rate != job['rate']:
        raise SystemExit(f'the effect input is at {rate} Hz, not {job["rate"]}')
    slots = job.get('slots') or [
        {'plugin': job['plugin'], 'component': job.get('component'), 'state': job.get('state')}
    ]
    reports = []
    y = np.ascontiguousarray(x, dtype=np.float32)
    for k, slot in enumerate(slots, 1):
        try:
            y, report = through(job, slot, y, rate, np)
        except SystemExit as e:  # which slot failed, counted from 1 as mix.vst3_fx is
            raise SystemExit(f'slot {k} ({Path(slot["plugin"]).name}): {e}') from None
        except Exception as e:
            raise SystemExit(f'slot {k} ({Path(slot["plugin"]).name}): {type(e).__name__}: {e}') from None
        reports.append(report)
    if job.get('finish'):
        import pedalboard

        y = np.asarray(
            pedalboard.HighpassFilter(cutoff_frequency_hz=DC_HZ).process(y.T.copy(), rate), dtype=np.float32
        ).T
    write_float_wav(job['out'], y, rate)
    Path(job['report']).write_text(json.dumps(reports if job.get('slots') else reports[0]), encoding='utf-8')


def settle(plugin, np, rate, buffer, blocks=4):
    """Let the plugin take up what was restored, loaded or set: a plugin applies a state, a preset or a parameter on its
    audio thread, so the raw_state read before it processes a block is the one before (Surge XT
    saved its default state for a preset, and Surge XT Effects its old type).  A few silent buffers are processed."""
    if getattr(plugin, 'is_instrument', False):
        for _ in range(blocks):
            plugin([], duration=buffer / rate, sample_rate=rate, num_channels=2, buffer_size=buffer, reset=False)
    else:
        silence = np.zeros((2, buffer), dtype=np.float32)
        for _ in range(blocks):
            plugin(silence, sample_rate=rate, buffer_size=buffer, reset=False)


def read_state(plugin):
    prop = _state_property(plugin)
    return prop.__get__(plugin) if prop is not None else plugin.raw_state


def names(plugin):
    """Each name a parameter goes by, mapped to the plugin's own name for it, without building any: as pedalboard's
    `_get_parameters` names them (in the plugin's order, the names it ignores left out, a later duplicate in place of an
    earlier).  Set as pedalboard's own map too, so that `getattr` and `setattr` build only the parameter they name:
    building one sweeps its 1,001 raw values (0.09 s), and Surge XT has 2,855 (about 70 s for all, twice in a setup)."""
    from pedalboard import _pedalboard as pb

    found = {}
    for p in plugin._parameters:
        if any(r.match(p.name) for r in pb.PARAMETER_NAME_REGEXES_TO_IGNORE):
            continue
        python_name = pb.to_python_parameter_name(p)
        if python_name:
            found[python_name] = p.name
    plugin.__python_to_cpp_names__ = found
    return found


def parameter(plugin, name):
    """pedalboard's object for the parameter `name`, built alone, or None where the plugin has none so named; the map is
    made again first, since a parameter can appear once another is set (an effect's type)."""
    return plugin._get_parameter_by_python_name(name) if name in names(plugin) else None


def shown(plugin, name):
    """A parameter as the plugin shows it (its text, units included), or None where it cannot be read."""
    try:
        if name not in (getattr(plugin, '__python_to_cpp_names__', None) or {}):
            names(plugin)  # so that pedalboard looks it up alone, not by building every parameter
        return str(getattr(plugin, name))
    except Exception:
        return None


def _number(text):
    """The number a listed value shows (units after it dropped: "-6.0 dB", "-inf"), or None."""
    try:
        return float(str(text).split()[0])
    except (ValueError, IndexError):
        return None


def takes(par):
    """What a parameter takes, in words: its listed values, or its range with its units (pedalboard's own message printed
    a range with no units as "0.0None")."""
    ranges = getattr(par, 'ranges', None) or {}
    if ranges:
        values = [str(v) for v in ranges.values()]
        if len(values) > 50 and all(_number(v) is not None for v in values):
            # a control in fine steps (Surge XT's volumes: 1001 of them, shown in dB): its range, set by a number in it
            return f'from {values[0]} to {values[-1]} in {len(values)} steps'
        return (
            'one of '
            + ', '.join(values[:24])
            + (f', ... ({len(values)} values; vst3 params --json lists them all)' if len(values) > 24 else '')
        )
    lo, hi = getattr(par, 'min_value', None), getattr(par, 'max_value', None)
    units = getattr(par, 'units', None) or getattr(par, 'label', None) or ''
    if lo is None or hi is None:
        return 'a value'
    return f'from {lo} to {hi}' + (f' {units}' if units else '')


def describe(plugin, find=None):
    """Every parameter, or those whose name holds `find`: its name, what it shows now and what it takes (vst3 params: there
    had been no way to learn a plugin's names or values without its window)."""
    out = []
    for name in names(plugin):
        if find is not None and str(find).lower() not in name.lower():
            continue
        par = plugin._get_parameter_by_python_name(name)
        ranges = getattr(par, 'ranges', None) or {}
        out.append(
            {
                'name': name,
                'shown': shown(plugin, name),
                'takes': takes(par),
                # every one (200 of 957)
                'choices': [str(v) for v in ranges.values()] if ranges else None,
            }
        )
    return out


def params(job, np):
    """The plugin's parameters, with the part's state restored where one is given, written as JSON to the job's `out`."""
    _, plugin = load(job)
    settle(plugin, np, job.get('rate', 48000), job.get('buffer', 512))
    Path(job['out']).write_text(json.dumps(describe(plugin, job.get('find')), ensure_ascii=False), encoding='utf-8')


UNIT_SCALE = {'ms': 1e-3, 's': 1.0, 'hz': 1.0, 'khz': 1e3}  # units a grid may change between (3.91 ms ... 32.00 s)


def _amount(text):
    """(number, unit in lower case or '') of a value written as a number and a unit word ("400 ms", "-inf dB", "14"), or
    None."""
    import re

    m = re.fullmatch(r'\s*([-+]?(?:\d+(?:\.\d*)?|\.\d+|inf))\s*([A-Za-z%]*)\s*', str(text))
    return (float(m[1]), m[2].lower()) if m else None


def numeric_grid(ranges):
    """Whether every listed value of a parameter is a number with a unit word."""
    return all(_amount(v) is not None for v in ranges.values())


def nearest_step(name, ranges, value):
    """(the raw range, the text) of the listed step nearest `value`, a number in the units the parameter shows: a unit
    word may be given ("400 ms", "0.47 s"), and must be where the steps change units; a number alone is read in the
    grid's one unit."""
    given = (float(value), '') if isinstance(value, (int, float)) and not isinstance(value, bool) else _amount(value)
    if given is None:
        raise SystemExit(
            f'the parameter {name!r} takes a number in its range (as "400 ms"), not {value!r}; nothing is saved'
        )
    steps = [(key, str(v), _amount(v)) for key, v in ranges.items()]
    units = {u for _, _, (_, u) in steps}
    said = ' and '.join(u or 'plain numbers' for u in sorted(units))
    number, unit = given
    if not unit:
        if len(units) > 1:
            raise SystemExit(
                f'the parameter {name!r} shows its values in {said}: give the unit, as '
                f'"{number:g} {next(u for u in sorted(units) if u)}"; nothing is saved'
            )
        unit = next(iter(units))

    def family(u):
        return 'time' if u in ('ms', 's') else 'frequency' if u in ('hz', 'khz') else u

    def base(n, u):
        return n * UNIT_SCALE.get(u, 1.0)

    comparable = [s for s in steps if family(s[2][1]) == family(unit)]
    if not comparable:
        raise SystemExit(f'the parameter {name!r} shows its values in {said}, not {unit}; nothing is saved')
    want = base(number, unit)
    key, text, _ = min(comparable, key=lambda s: 0.0 if base(*s[2]) == want else abs(base(*s[2]) - want))
    return key, text


def choose(plugin, name, value, take_up):
    """Set one parameter; returns what a restore of the state must read back.  A value given as one of the parameter's
    listed values is set at the first raw value that shows it once the plugin has taken it up (`take_up`): the middle of
    its sampled raw range, then the sampled value itself.  A listed choice's edge, where pedalboard sets it, came back on a
    restore as the choice before it (fx_type Distortion as Rotary Speaker), while a continuous
    control's text is a sample of it, its middle showing another value (a delay of 251.04 ms showed 252.18)."""
    par = parameter(plugin, name)
    ranges = getattr(par, 'ranges', None) or {}
    if isinstance(value, str) and ranges:
        for key, v in ranges.items():
            if str(v).lower() == value.lower():
                for raw in ((key[0] + key[1]) / 2, key[0]):
                    par.raw_value = raw
                    take_up(plugin)
                    if str(getattr(plugin, name)).lower() == value.lower():
                        return ('text', str(getattr(plugin, name)))
                raise SystemExit(
                    f'the parameter {name!r} does not show {value!r} at the raw values pedalboard lists for it; nothing is saved'
                )
    if ranges and numeric_grid(ranges):
        # a control shown on a grid of numbers (Surge XT's envelope times, delay times and detune: up to 1000 steps): the
        # step nearest the number given, in the units it shows (only the exact text of a step
        # was taken, and 400 ms or a delay synced to the tempo could not be found)
        key, text = nearest_step(name, ranges, value)
        for raw in ((key[0] + key[1]) / 2, key[0]):
            par.raw_value = raw
            take_up(plugin)
            if str(getattr(plugin, name)).lower() == text.lower():
                return ('text', str(getattr(plugin, name)))
        raise SystemExit(
            f'the parameter {name!r} does not show {text!r} at the raw values pedalboard lists for it; nothing is saved'
        )
    if isinstance(value, str) and ranges:
        raise SystemExit(
            f'the parameter {name!r} takes one of {", ".join(str(v) for v in ranges.values())[:600]}; not {value!r}'
        )
    try:
        setattr(plugin, name, value)
    except (ValueError, TypeError):
        raise SystemExit(
            f'the parameter {name!r} takes {takes(par)}, not {value!r} (studio.py vst3 params lists each parameter); '
            'nothing is saved'
        ) from None
    take_up(plugin)
    return ('raw', float(par.raw_value))


AWAYS = 32  # how many other values a parameter is moved to before it is taken to be kept nowhere in the state
NAME_WAITS = 8  # how many more times the plugin is let to take up what was set before a parameter is said to be missing


def aways(par, was):
    """Raw values at which a parameter may show something other than at `was`, in the order they are tried: the middle of
    its listed range farthest from `was` (a switch's other end), then those of the ranges nearest to it, and last that of
    its own range; with no listed ranges, halfway round its range and a quarter either side.  Halfway round put a switch at
    either end on its middle, which a switch may read as the value it holds (Surge XT's keytrack and retrigger, set again,
    refused).  More than one is tried because a plugin does not take every listed choice at every moment: a filter's
    subtype that its type lacks shows as None and moves nothing, while the subtypes its type has stand next to the one it
    holds.  Its own range comes last for a plugin that shows a host another value than its state holds: a switch whose
    state holds its other end is moved there with no change, and changes the state when it is brought back."""
    listed = [k for k in (getattr(par, 'ranges', None) or {}) if isinstance(k, tuple) and len(k) == 2]
    if len(listed) > 1:
        middles = [(low + high) / 2 for low, high in listed]
        far = max(middles, key=lambda m: abs(m - was))
        own = min(middles, key=lambda m: abs(m - was))
        near = sorted((m for m in middles if m not in (far, own)), key=lambda m: abs(m - was))
        return ([far] + near)[: AWAYS - 1] + [own]
    return [(was + 0.5) % 1.0, (was + 0.25) % 1.0, (was + 0.75) % 1.0]


def set_again(plugin, name, value, state0, take_up):
    """A parameter whose setting changed nothing in the state `state0`, set through another value.  'held': the state held
    the value already (moved away it changes the state, and set again as asked it returns to the same bytes).  'set': the
    state held another value, which the plugin did not show, and holds the one asked now (Surge XT shows its defaults after
    a restore: a volume saved at -6 dB and set to 0 dB, which it showed, was reported as set and stayed at -6 dB).  None:
    no other value changes the state, so the plugin keeps the parameter nowhere in it."""
    par = parameter(plugin, name)
    was = float(par.raw_value)
    moved = False
    for raw in aways(par, was):
        par.raw_value = raw
        take_up(plugin)
        if read_state(plugin) != state0:
            moved = True
            break
    choose(plugin, name, value, take_up)
    if not moved:
        return None
    return 'held' if read_state(plugin) == state0 else 'set'


def probe(job, name, value, state0, take_up):
    """What can be learnt of a parameter on instances of the plugin's own, so that the sound being set is not moved (a
    choice moved away and back put what depends on it back: Surge XT Effects' type, its controls).  The state `state0` is
    restored and the parameter moved to another value.  Returns (kept, shows, returns): whether some other value changes
    the state (else the plugin keeps the parameter nowhere in it); whether a second instance, restored from the state with
    the other value, shows that value (the plugin shows a host what a restored state holds); and whether the parameter, set
    again as asked, returns the state to the same bytes."""
    _, one = load(job, state0)
    take_up(one)
    par = parameter(one, name)
    if par is None:
        return False, None, None
    was, first = float(par.raw_value), shown(one, name)
    for raw in aways(par, was):
        par.raw_value = raw
        take_up(one)
        moved = read_state(one)
        if moved != state0:
            text, shows = shown(one, name), False
            if text != first:  # (a value it showed before the move tells nothing: it may show that after any restore)
                _, two = load(job, moved)
                take_up(two)
                shows = shown(two, name) == text
            choose(one, name, value, take_up)
            return True, shows, read_state(one) == state0
    return False, None, None


# how many times the raw range of a text next to it a listed text's range is before it is tested (kept_as)
STEPS_WIDE = 2.5


def narrower(par, value):
    """The listed texts next to `value` in the parameter's raw order whose raw ranges are much narrower than its own
    (STEPS_WIDE times, and no narrower than the parameter's narrowest step: a list's two ends are half a step, and a
    last value sampled at one point has no width).  A text that stands for several steps beside texts of one step each may
    be the plugin's name for values it does not offer: Surge XT shows 'None' for the thirteen filter subtypes LP 12 dB
    lacks, beside Standard, Driven and Clean."""
    listed = sorted(
        (key, str(text))
        for key, text in (getattr(par, 'ranges', None) or {}).items()
        if isinstance(key, tuple) and len(key) == 2
    )
    at = next((i for i, (_, text) in enumerate(listed) if text.lower() == str(value).lower()), None)
    widths = [high - low for (low, high), _ in listed]
    step = min((w for w in widths if w > 0), default=0.0)
    if at is None or step <= 0:
        return []
    return [
        listed[j][1]
        for j in (at - 1, at + 1)
        if 0 <= j < len(listed) and widths[at] > STEPS_WIDE * max(widths[j], step)
    ]


def kept_as(job, name, value, others, state0, take_up):
    """The text among `others` that the plugin keeps `value` as, or None.  A plugin may show a text for a value it does not
    offer and keep another: Surge XT showed a filter subtype 'None' as set and kept the type's last subtype, Clean, in a
    patch that had held Standard, and the setup reported None.  Its readout cannot tell (the text shown is that of the
    value asked for), so the state is asked, on an instance of its own with `state0` restored (the sound being set is not
    moved): `value` is set, then each of `others` after it, and one that changes nothing in the state is kept as `value`
    is.  Only a text `narrower` names beside it is tried, so that of two texts kept alike the one refused is the one that
    stands for several steps."""
    _, one = load(job, state0)
    take_up(one)
    try:
        for other in others:
            if parameter(one, name) is None:
                return None
            choose(one, name, value, take_up)
            held = read_state(one)
            choose(one, name, other, take_up)
            if read_state(one) == held:
                return other
    except SystemExit:
        pass  # this instance does not show one of the two texts: the setup itself says what the plugin takes
    return None


def setup(job, np):
    """The sound set and its state saved: the given state restored, a preset loaded, the parameters set in the order given,
    the plugin let to take up each before the next is read (a parameter that exists only once an effect's type is set
    is found after it), the window opened where asked; then the state is restored in a fresh instance of the plugin and
    checked to hold each parameter set before it is written."""
    rate, buffer = job.get('rate', 48000), job.get('buffer', 512)

    def take_up(p):
        settle(p, np, rate, buffer)

    _, plugin = load(job)
    fault = kind_problem(plugin, job.get('role'), Path(job['plugin']).name)
    if fault:
        raise SystemExit(fault + '; nothing is saved')
    settle(plugin, np, rate, buffer)
    if job.get('preset'):
        plugin.load_preset(job['preset'])
        settle(plugin, np, rate, buffer)
    base_state = read_state(plugin) if job.get('params') else None
    # What shows that the state took each value (`proof`).  'changed': setting it changed the state.  After a state or a
    # preset, a value whose setting changes nothing is looked at on other instances (probe): where the plugin shows what a
    # restored state holds, or was sent the value (it showed another) and its state did not move, the state 'held' it; where
    # it shows no restored value and showed the value asked, so that nothing was sent to it (Surge XT shows its defaults:
    # a volume saved at -6 dB and set to 0 dB was reported as set and stayed), the value is set through another
    # (set_again), unless that returns the same bytes on the other instance already, and `blind` names those the state
    # then took.  None: no value of the parameter moves the state, which keeps it nowhere (a host's bypass).
    restored = bool(job.get('state') or job.get('preset'))
    expected, before, chosen, proof, blind = {}, {}, {}, {}, []
    for name, value in (job.get('params') or {}).items():
        known = names(plugin)
        for _ in range(NAME_WAITS):
            # a parameter that exists only once another is set may take the plugin longer to show than the values did
            # (Surge XT's wavetable morph, asked for after the oscillator's type, was not there yet and was refused)
            if name in known:
                break
            settle(plugin, np, rate, buffer)
            known = names(plugin)
        if name not in known:
            import difflib

            near = difflib.get_close_matches(name, list(known), n=8, cutoff=0.5)
            raise SystemExit(
                f'the plugin has no parameter {name!r} (after what was set before it)'
                + (f'; near it: {", ".join(near)}' if near else '')
                + f'; it has {len(known)}, which studio.py vst3 params lists (--find narrows them)'
            )
        par = parameter(plugin, name)
        listed = getattr(par, 'ranges', None) or {}
        texty = bool(listed) and (isinstance(value, str) or numeric_grid(listed))  # as choose decides it
        before[name] = ('text', shown(plugin, name)) if texty else ('raw', float(par.raw_value))
        state0 = read_state(plugin)
        if isinstance(value, str) and listed and not numeric_grid(listed):
            # a text the plugin lists and keeps as another is refused before the sound is moved
            others = narrower(par, value)
            same = kept_as(job, name, value, others, state0, take_up) if others else None
            if same is not None:
                raise SystemExit(
                    f'the plugin lists {value!r} for {name} and keeps it as it keeps {same!r} ({same!r} set after it '
                    f'changes nothing in its state): give {same!r}; nothing is saved'
                )
        expected[name] = choose(plugin, name, value, take_up)
        if read_state(plugin) != state0:
            proof[name] = 'changed'
        elif restored:
            kept, shows, returns = probe(job, name, value, state0, take_up)
            if not kept:
                proof[name] = None
            elif shows or before[name] != expected[name] or returns:
                proof[name] = 'held'
            else:
                proof[name] = set_again(plugin, name, value, state0, take_up)
                if proof[name] == 'set':
                    blind.append(name)
        chosen[name] = shown(plugin, name)
    if job.get('window'):
        plugin.show_editor()
        settle(plugin, np, rate, buffer)
    state = read_state(plugin)
    _, fresh = load(job, state)
    settle(fresh, np, rate, buffer)

    def read(name, kind):
        par = parameter(fresh, name)
        return None if par is None else shown(fresh, name) if kind == 'text' else float(par.raw_value)

    def same(got, kind, want):
        return got is not None and (got == want if kind == 'text' else abs(got - want) <= 1e-3)

    unkept = [name for name, (kind, want) in expected.items() if not same(read(name, kind), kind, want)]
    checked = 'readout'
    if unkept or blind:
        # A plugin may show a host none of a restored state's values: Surge XT, measured 2026-12-07, read its defaults after a
        # restore while the restored state played the change (global_volume -12 dB saved and restored: 12.0 dB lower), and
        # this check refused every value it was given.  Where every value set reads, after the restore,
        # as it did before it was set, the readout says nothing: the state is checked instead, to hold a change (it differs
        # from the state before the values were set) and to restore unchanged.  A plugin that shows a different value, or a
        # state the values did not change, is refused as before.  A value in `blind` reads after the restore as it was
        # asked, which is how the plugin showed it while the state held another: its readout says nothing either.  A value
        # the restore does not read back and nothing shows the state to hold (`nowhere`) is refused whatever the others
        # changed: a bypass set beside a volume was reported as set on the volume's change.
        unshown = all(same(read(n, before[n][0]), before[n][0], before[n][1]) for n in expected)
        nowhere = [n for n in unkept if proof.get(n) is None]
        if not nowhere and unshown and state != base_state and read_state(fresh) == state:
            checked = 'state'
        elif not nowhere and unshown and state == base_state and read_state(fresh) == state:
            # the values asked for were the state's already (the same setting applied again was refused): each has its
            # proof, and the state they leave is the one they found.  (The sound is not moved here to show it again: a
            # selector moved away and back put what depends on it back, Surge XT's oscillator type its shape, and a saved
            # type set again with its control after it was refused.)
            checked = 'held'
        else:
            name = (nowhere or unkept or blind)[0]
            raise SystemExit(
                f'the plugin did not keep {name} = {job["params"][name]!r} in its state (a fresh restore reads '
                f'{read(name, expected[name][0])!r}); nothing is saved'
            )
    # (a preset or a state given is not compared with the plugin's default: a preset may be the default, and
    # a genuine default preset was refused so; the plugin is let to take it up before its state is read)
    Path(job['save_state']).write_bytes(state)
    if job.get('report'):
        Path(job['report']).write_text(
            json.dumps({'checked': checked, 'unshown': unkept, 'chosen': chosen}, ensure_ascii=False), encoding='utf-8'
        )


def main(job_file):
    job = json.loads(Path(job_file).read_text(encoding='utf-8'))
    import numpy as np

    try:
        {'instrument': instrument, 'effect': effect, 'setup': setup, 'params': params}[job['mode']](job, np)
    except SystemExit as e:
        # the host's own message in a file of its own, for the error the user reads: a plugin's printing (Dexed's banner on
        # every load) shares the log with it (acceptance with real plugins, 2026-12-06)
        if job.get('error') and e.code not in (None, 0):
            Path(job['error']).write_text(str(e.code), encoding='utf-8')
        raise
    except Exception as e:
        if job.get('error'):
            Path(job['error']).write_text(f'{type(e).__name__}: {e}', encoding='utf-8')
        raise


if __name__ == '__main__':
    main(sys.argv[1])
