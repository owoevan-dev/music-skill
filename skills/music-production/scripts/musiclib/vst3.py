"""MIT. The skill's side of the general VST3 host: a part of engine `vst3` played by
a configured VST3 instrument from a saved state.  The host, scripts/vst3_host.py (GPL-3.0-or-later, as the Surge XT
hosts), runs as its own program and exchanges only files with the skill.

A plugin is configured by path and its binary's SHA-256 (`studio.py add-vst3`, or `studio.py install` for an item of the
trusted list), and the binary is checked before every load.  A part's sound is the plugin's saved state, a file named by
its SHA-256 in the project's folder (`vst3/<sha256>.state`), made by `studio.py vst3 setup`; a label (`sound`) only
names it and enters no identity.  Every command that writes the project elsewhere copies the states it references beside
the copy (copy_states), so a round, a render, an audition and an excerpt find them.

The part's synthesis MIDI is forwarded to the plugin in its order, every channel message but bank select, program change
and the bend-range RPN (the sound comes from the state).  The take's cache key holds the binary's hash and component, the
state's hash, the host's and this module's hashes, pedalboard's, the rate, the buffer, the priming length and the digest
of the messages forwarded.  The first take of an identity is made twice, in two fresh processes: equal takes are kept as
`repeat: exact`, unequal ones as `repeat: varying`."""

import hashlib
import json
import os
import re
import shutil
import tempfile
import sys
import threading
import time
from pathlib import Path

from . import files
from .codekey import code_digest

RATE = 48000
BUFFER = 512
# one silent block before the part (the skill's choice: Surge XT sets a state on its first block)
PRIME_SECONDS = BUFFER / RATE
MAX_STATE = 64_000_000
HOST = Path(__file__).resolve().parents[1] / 'vst3_host.py'
NAME = re.compile(r'[a-z][a-z0-9_]{0,47}')
SHA = re.compile(r'[0-9a-f]{64}')
STATES = 'vst3'


def _sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def entry(cfg, name, where='vst3.plugin'):
    """The configured plugin named `name`."""
    table = cfg.get('vst3') if isinstance(cfg, dict) else None
    if not isinstance(table, dict) or name not in table:
        known = ', '.join(sorted(table)) if isinstance(table, dict) and table else 'none is'
        raise ValueError(
            f'{where}: no VST3 plugin {name!r} is configured ({known}; studio.py add-vst3, or install for the trusted list)'
        )
    e = table[name]
    if (
        not isinstance(e, dict)
        or not isinstance(e.get('path'), str)
        or not SHA.fullmatch(str(e.get('executable_sha256')))
    ):
        raise ValueError(
            f'vst3.{name} in the configuration: path and executable_sha256 (studio.py add-vst3 writes them)'
        )
    return e


def part_problems(cfg, t):
    """Why a configuration cannot play a part's VST3 instrument or effects, by their names alone (nothing is loaded): a
    plugin it does not name, or a part or slot with no state yet (render refuses both; validate
    and review passed an unknown instrument and an unknown effect).  [] where it can."""
    out = []
    if t.get('engine') == 'vst3' and isinstance(t.get('vst3'), dict):
        try:
            entry(cfg, t['vst3']['plugin'], f'{t["id"]}.vst3.plugin')
        except ValueError as e:
            out.append(str(e))
        if not t['vst3'].get('state'):
            out.append(
                f'{t["id"]}: the part has no state yet: set its sound with studio.py vst3 setup {t["vst3"]["plugin"]} --project <song.json> '
                f'--part {t["id"]} --sound "<label>" --config <config>'
            )
    for k, slot in enumerate((t.get('mix') or {}).get('vst3_fx') or [], 1):
        if not isinstance(slot, dict):
            continue
        try:
            entry(cfg, slot.get('plugin'), f'{t["id"]}.mix.vst3_fx slot {k}')
        except ValueError as e:
            out.append(str(e))
        if not slot.get('state'):
            out.append(
                f'{t["id"]}.mix.vst3_fx slot {k}: the effect has no state yet: studio.py vst3 setup {slot.get("plugin")} --project <song.json> '
                f'--part {t["id"]} --slot {k} --sound "<label>" --config <config>'
            )
    return out


def locate(cfg, name):
    """(the plugin to load, its binary, its component, pedalboard's folder), the binary checked by its hash."""
    from .surge import board_intact

    e = entry(cfg, name)
    plugin = Path(e['path'])
    binary = plugin / Path(*e['executable'].split('/')) if e.get('executable') else plugin
    if not files.regular_file(binary):
        raise ValueError(
            f'VST3 plugin {name}: its binary {binary.name} is not where the configuration says (install or add-vst3 it again)'
        )
    if _sha(binary) != e['executable_sha256']:
        raise ValueError(
            f'VST3 plugin {name}: its binary {binary.name} changed since it was configured (add-vst3 it again to take it as it is)'
        )
    board = cfg.get('pedalboard') if isinstance(cfg.get('pedalboard'), dict) else None
    if not board or not (Path(board['path']) / 'pedalboard').is_dir():
        raise ValueError('a VST3 part needs pedalboard in the configuration (bootstrap.py installs it with Surge XT)')
    if not board_intact(Path(board['path']), board.get('record_sha256')):
        raise ValueError(
            'pedalboard is not the package bootstrap.py installed (a file is changed, added or missing); run bootstrap.py again'
        )
    # pedalboard loads a bundle by its folder on macOS and Linux, and by the binary inside it on Windows (its scan refused
    # the folder there; the Surge XT host loads the binary too)
    load = binary if os.name == 'nt' else plugin
    return load, binary, e.get('component'), Path(board['path'])


def state_file(folder, sha):
    return Path(folder) / STATES / f'{sha}.state'


def check_state(folder, sha, where):
    """The state file `sha` in the project folder `folder`, checked: a regular file of at most 64 MB with that SHA-256."""
    if not isinstance(sha, str) or not SHA.fullmatch(sha):
        raise ValueError(f'{where}: the part has no state yet: run studio.py vst3 setup for it')
    path = state_file(folder, sha)
    files.no_links(path, below=Path(folder))
    if not files.regular_file(path):
        raise ValueError(
            f'{where}: its state {sha[:12]} is not in {Path(folder) / STATES} (a copy of the project carries its states: vst3 setup again)'
        )
    if path.stat().st_size > MAX_STATE or _sha(path) != sha:
        raise ValueError(f'{where}: its state file {path.name} is not the state its name says')
    return path


def states_of(project, skip=None):
    """The state hashes a project's parts reference: a vst3 part's and each effect slot's (mix.vst3_fx).  `skip`: one
    reference left out, (part id, None) for the part's instrument or (part id, slot from 1) for an effect, as `vst3
    setup` replaces it; a state another part or slot shares is still named."""
    out = set()
    for t in project.get('tracks') or []:
        if not isinstance(t, dict):
            continue
        instrument = (
            t.get('engine') == 'vst3' and isinstance(t.get('vst3'), dict) and SHA.fullmatch(str(t['vst3'].get('state')))
        )
        if instrument and skip != (t.get('id'), None):
            out.add(t['vst3']['state'])
        for k, slot in enumerate(
            ((t.get('mix') or {}).get('vst3_fx') or []) if isinstance(t.get('mix'), dict) else [], 1
        ):
            if isinstance(slot, dict) and SHA.fullmatch(str(slot.get('state'))) and skip != (t.get('id'), k):
                out.add(slot['state'])
    return sorted(out)


def copy_states(project, source, dest):
    """Copy the states `project` references from the folder `source` to `dest`/vst3 (a round's, a render's, an audition
    version's, an excerpt's or a new project file's folder), every one checked in `source` before any is copied, in the
    same folder too; one already there with the same bytes is kept.  A caller copies before it writes the project that
    references them, so a command that cannot carry a state writes nothing (a revised copy was
    written without its state and did not render)."""
    shas = states_of(project)
    sources = {sha: check_state(source, sha, f'state {sha[:12]}') for sha in shas}
    if not shas or Path(source).resolve() == Path(dest).resolve():
        return []
    out = []
    for sha in shas:
        src = sources[sha]
        dst = state_file(dest, sha)
        if files.regular_file(dst) and _sha(dst) == sha:
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        with files.staged(dst, new=True) as f:
            f.write(src.read_bytes())
        out.append(dst)
    return out


def events(project, track, folder):
    """The part's timed messages for the plugin: its synthesis MIDI, every channel message in its order but bank select
    (CC0, CC32), program change and the bend-range RPN transaction (CC101/100 at 0/0, its data entry 6/38, and the null
    RPN 127/127)."""
    from . import midi
    from .surge import _seconds

    path = Path(folder) / f'{track["id"]}.vst3.mid'
    midi.write(project, path, [track], single_stem=True, render=True)
    song = midi.read_own(path)
    return forwarded(song, _seconds)


def forwarded(song, seconds):
    """The messages of a read MIDI file the host forwards, [[hex, seconds]] in order.  Of the parameter-number messages,
    only the bend-range RPN transaction is left out: its selectors (CC101, CC100 at 0/0) and its data entry (CC6, CC38,
    CC96, CC97); a null selection (127/127), which selects nothing, always goes through.  Each channel's RPN selectors are held until both bytes of
    the selection have come, whatever comes between them, so the transaction is told whole, and a
    whole selection is told before the next one is held; each message keeps its place in the file.  An NRPN
    (CC99, CC98) and its data go through, and so does any other RPN.  The selector bytes the host has
    received are followed, so that data reaches the parameter the file selects: a selector byte the host lacks (one
    left out with a bend-range transaction, or a selection cancelled by a null) is sent just before the data, and
    Reset All Controllers (CC121) sets the selection to null as a receiver does.
    Bank select and program change are left out too."""
    out, chan = [], {}
    stamp = lambda tick: seconds(tick, song['tempos'], song['division'])
    order = iter(range(1 << 62))  # each message keeps its place in the file: a held selector goes back to it

    def send(st, messages):
        for m in messages:
            out.append(m)
            b = bytes.fromhex(m[0])
            if b[0] >> 4 == 11 and b[1] in (101, 100):
                st['host'][0 if b[1] == 101 else 1] = b[2]

    def flush(st, keep):
        if keep:
            send(st, st['pending'])
        st['pending'] = []
        st['fresh'] = set()

    def align(st, status, at, ordinal):
        """The selector bytes the file has selected and the host has not received, sent just before the data at `at`."""
        for i, cc in enumerate((101, 100)):
            if st['sel'][i] is not None and st['host'][i] != st['sel'][i]:
                send(st, [[bytes([0xB0 | (status & 15), cc, st['sel'][i]]).hex(), at, ordinal - 0.5 + i * 0.1]])

    for t in song['tracks']:
        for tick, status, *data in t['events']:
            kind = status >> 4
            if kind == 12 or kind not in (8, 9, 10, 11, 13, 14):  # program change, and anything but a channel message
                continue
            st = chan.setdefault(
                status & 15, {'sel': [None, None], 'host': [None, None], 'mode': None, 'pending': [], 'fresh': set()}
            )
            message = [bytes([status, *data]).hex(), stamp(tick), next(order)]
            if kind == 11:
                cc, value = data[0], data[1] if len(data) > 1 else 0
                if cc in (0, 32):
                    continue
                if cc in (101, 100):
                    if st['pending'] and (st['fresh'] >= {101, 100} or cc in st['fresh']):
                        # a new selection begins, or a byte of this one is written again: the selection before it is told
                        # first, in its place, kept unless it is the bend range (a second low-byte edit
                        # that reselected the bend range had swallowed a coarse-tuning selection before a note); a byte the
                        # file has not written is the host's
                        flush(st, [s if s is not None else h for s, h in zip(st['sel'], st['host'])] != [0, 0])
                    st['sel'][0 if cc == 101 else 1] = value
                    st['mode'] = 'rpn'
                    st['fresh'].add(cc)
                    st['pending'].append(message)
                    if st['sel'] == [127, 127]:
                        # the null selection selects nothing, so it always goes through, in its place: a host that still
                        # had an NRPN or another RPN selected must lose it (an NRPN survived a cancelled bend range)
                        flush(st, True)
                    continue
                if cc == 121:
                    # Reset All Controllers sets a receiver's parameter selection to null (MIDI RP-015): the selection the
                    # data later reaches is followed from there (a byte was invented after a reset)
                    # (a selection before it that is not the bend range goes first, a single byte that changes it too)
                    flush(st, bool(st['pending']) and st['sel'] != [0, 0])
                    st.update(sel=[127, 127], host=[127, 127], mode=None, pending=[], fresh=set())
                    out.append(message)
                    continue
                if cc in (99, 98):  # an NRPN selected: the data that follows is its own, never the bend range
                    if st['pending']:
                        flush(st, st['sel'] != [0, 0])
                    st['mode'] = 'nrpn'
                    out.append(message)
                    continue
                if cc in (6, 38, 96, 97):
                    bend = st['mode'] == 'rpn' and st['sel'] == [0, 0]
                    flush(st, not bend)
                    if st['mode'] == 'rpn' and not bend:
                        align(st, status, message[1], message[2])
                    if not bend:
                        out.append(message)
                    continue
            if st['pending'] and st['fresh'] >= {101, 100} and st['sel'] != [0, 0]:
                flush(st, True)  # a whole selection that is not the bend range goes before what follows on its channel
            out.append(message)
    for st in chan.values():
        flush(st, st['sel'] != [0, 0])
    out.sort(key=lambda e: (e[1], e[2]))  # by time, and same-time messages in their order in the file
    return [m[:2] for m in out]


def digest(evts):
    return hashlib.sha256(json.dumps(evts, separators=(',', ':')).encode()).hexdigest()


def module_hash():
    return code_digest(Path(__file__))


def reader_hash():
    """audio.py's code, which reads the WAV the host wrote (read_wav): in the identity of what is kept of a chain's
    output, and of what `vst3 check` measures.  A part's own take holds it with the synthesis's code."""
    return code_digest(Path(__file__).with_name('audio.py'))


def dependencies(cfg, project, track, project_folder, scratch):
    """What a vst3 part's take depends on beside the track: the binary and component, the state, the host, this module,
    pedalboard, the rate, buffer and priming, and the messages forwarded."""
    name = track['vst3']['plugin']
    plugin, binary, component, pylib = locate(cfg, name)
    state = check_state(project_folder, track['vst3'].get('state'), f'{track["id"]}.vst3.state')
    evts = events(project, track, scratch)
    board = cfg['pedalboard']
    return {
        'binary': entry(cfg, name)['executable_sha256'],
        'component': component,
        'state': track['vst3']['state'],
        'host': code_digest(HOST),
        'module': module_hash(),
        'pedalboard': board.get('record_sha256') or board.get('sha256'),
        'rate': RATE,
        'buffer': BUFFER,
        'prime_seconds': PRIME_SECONDS,
        'events': digest(evts),
    }, (plugin, component, pylib, state, evts)


HOSTS_AT_ONCE = threading.BoundedSemaphore(2)  # at most two host processes at once (four ran)


SETUP_SECONDS = 900  # a setup loads the plugin, sets its parameters (Surge XT describes its 2,855 in one to five minutes) and checks the state anew
WINDOW_SECONDS = 24 * 3600  # a setup with the plugin's window open waits for the user to close it


def host_timeout(job):
    """How long the host may take on a job before it is stopped as hung: a setup 15 minutes (a day with the window open,
    which waits for the user); a job of audio 2 minutes and twice the audio's length, so that a plugin rendering at half of
    real time still finishes (Dexed rendered a part about 25 times faster than real time, 2026-12-06).  Every job had 30
    minutes before, so a plugin that hung held a short render that long."""
    if job.get('mode') == 'setup':
        return WINDOW_SECONDS if job.get('window') else SETUP_SECONDS
    return 120.0 + 2.0 * float(job.get('duration') or 0.0)


def _run(job, folder, label, timeout=None):
    """The host on one job, stopped at host_timeout(job) (or `timeout`); a failure raises naming the plugin: with the host's
    own message where it wrote one (a plugin's printing on loading is no part of it: acceptance, 2026-12-06), as a crash
    where the host ended without one, as hung where it ran past its time.  Nothing of a failed job is kept; its log stays."""
    from . import audio

    path = Path(folder) / f'{label}.job.json'
    said = Path(folder) / f'{label}.error.txt'
    if files.occupied(said):
        os.remove(said)
    with files.staged(path, 'w', encoding='utf-8') as f:
        f.write(json.dumps({**job, 'error': str(said)}))
    limit = float(timeout if timeout is not None else host_timeout(job))
    names = ', '.join(Path(s['plugin']).name for s in (job.get('slots') or [job]) if s.get('plugin')) or 'the plugin'
    log = Path(folder) / f'{label}.log'
    with HOSTS_AT_ONCE:
        try:
            audio.run([sys.executable, '-B', str(HOST), str(path)], folder, label, timeout=limit, cwd=HOST.parent)
        except TimeoutError:
            raise TimeoutError(
                f'{label}: {names} did not finish within {limit:g} s and was stopped (a plugin waiting for a window, '
                f'a licence or a lock looks so); nothing is kept; its log: {log}'
            ) from None
        except RuntimeError:
            message = (
                said.read_text(encoding='utf-8', errors='replace').strip()[:3000] if files.regular_file(said) else ''
            )
            if message:
                raise RuntimeError(f'{label} failed: {message}') from None
            raise RuntimeError(
                f'{label} failed: {names} stopped the host without a message of its own (a crash inside the plugin '
                f'looks so); nothing is kept; its log: {log}'
            ) from None


def render(track, raw, folder, frames, located):
    """Synthesize the part into `raw` through the host: two fresh runs at a first take, the repeat recorded; the take
    checked (stereo, finite) and made exactly `frames` long before it is written.  Returns {'repeat': ...}."""
    import numpy as np
    from . import audio

    plugin, component, pylib, state, evts = located
    takes = []
    for k in range(2):
        out = Path(folder) / f'vst3_take_{k}.wav'
        if files.occupied(out):
            os.remove(out)
        job = {
            'mode': 'instrument',
            'plugin': str(plugin),
            'component': component,
            'pylib': str(pylib),
            'state': str(state),
            'rate': RATE,
            'buffer': BUFFER,
            'prime_seconds': PRIME_SECONDS,
            'events': evts,
            'duration': frames / RATE,
            'out': str(out),
        }
        _run(job, folder, f'vst3_{k}')
        try:
            mapped, info = audio.read_wav(out)
        except ValueError as e:
            raise ValueError(f"{track['id']}: the VST3 host's take cannot be used: {e}") from None
        data = np.array(mapped, dtype=np.float32)
        del mapped
        os.remove(out)
        # stereo float32 as the host writes it, and the length asked within a frame of rounding (a take of
        # another length had been padded or cut and published)
        if (info.get('format'), info.get('bits'), info.get('channels')) != (3, 32, 2) or not np.isfinite(data).all():
            raise ValueError(f"{track['id']}: the VST3 host's take is not finite stereo float32 audio")
        if abs(len(data) - frames) > 1:
            raise ValueError(f'{track["id"]}: the VST3 host returned {len(data)} frames for {frames}')
        if len(data) < frames:
            data = np.concatenate([data, np.zeros((frames - len(data), 2), dtype=np.float32)])
        takes.append(data[:frames])
    repeat = 'exact' if np.array_equal(takes[0], takes[1]) else 'varying'
    audio.write_wav(raw, takes[0])
    return {'repeat': repeat}


def setup(cfg, name, project_folder, state_in, label_folder, preset=None, params=None, window=False, role=None):
    """A state for the plugin `name`: from `state_in` (a checked state file) or the plugin's own default, a .vstpreset or
    parameters by name applied, the window opened where asked; written as `vst3/<sha256>.state` in the project folder (a
    new file; the same bytes again reuse it).  `role` ('instrument' for a part, 'effect' for a slot) refuses a plugin of
    the other kind before anything is saved.  Returns (the state's SHA-256, how the values set were checked: 'readout', or
    'state' for a plugin that shows a host none of a restored state's values, whose saved state was checked instead, or
    'held' where that state held them already and is saved unchanged, and each parameter set as the plugin then showed it:
    a number on a grid of steps takes the nearest step)."""
    plugin, binary, component, pylib = locate(cfg, name)
    if preset:
        # by its absolute path: the host runs in the skill's own folder, and a relative name was read from there
        preset = Path(preset).absolute()
        if not files.regular_file(preset):
            raise ValueError(f'--preset {preset}: a .vstpreset file')
    # a scratch folder of this run's own beside the states, so two setups at once do not share one
    base = Path(label_folder)
    base.mkdir(parents=True, exist_ok=True)
    work = base / f'.setup-{os.getpid()}-{time.monotonic_ns()}'
    work.mkdir()
    try:
        staged = work / 'setup.state'
        job = {
            'mode': 'setup',
            'plugin': str(plugin),
            'component': component,
            'pylib': str(pylib),
            'state': str(state_in) if state_in else None,
            'preset': str(preset) if preset else None,
            'params': params or {},
            'window': bool(window),
            'save_state': str(staged),
            'rate': RATE,
            'buffer': BUFFER,
            'role': role,
            'report': str(work / 'setup.report.json'),
        }
        _run(job, work, 'vst3_setup')
        report = files.read_json(work / 'setup.report.json') if files.regular_file(work / 'setup.report.json') else {}
        checked = report.get('checked', 'readout') if isinstance(report, dict) else 'readout'
        chosen = report.get('chosen', {}) if isinstance(report, dict) and isinstance(report.get('chosen'), dict) else {}
        if not files.regular_file(staged) or staged.stat().st_size > MAX_STATE:
            raise ValueError(f'the plugin {name} wrote no state, or one over {MAX_STATE // 1_000_000} MB')
        sha = _sha(staged)
        dest = state_file(project_folder, sha)
        if not (files.regular_file(dest) and _sha(dest) == sha):
            dest.parent.mkdir(parents=True, exist_ok=True)
            try:
                files.publish_new(staged, dest)
            except (FileExistsError, ValueError):
                # another setup published the same bytes meanwhile
                if not (files.regular_file(dest) and _sha(dest) == sha):
                    raise
        return sha, checked, chosen
    finally:
        shutil.rmtree(work, ignore_errors=True)


def parameters(cfg, name, state_in=None, label_folder=None, find=None):
    """`vst3 params`: every parameter of the configured plugin `name` (its state restored from `state_in`, a checked
    state file, where given) as [{"name", "shown", "takes", "choices"}], read by the host; nothing is saved.  With
    `find`, the host describes only the parameters whose name holds it (describing one sweeps its values, and
    Surge XT has 2,855)."""
    plugin, binary, component, pylib = locate(cfg, name)
    base = Path(label_folder) if label_folder else Path(tempfile.gettempdir())
    base.mkdir(parents=True, exist_ok=True)
    work = base / f'.params-{os.getpid()}-{time.monotonic_ns()}'
    work.mkdir()
    try:
        out = work / 'params.json'
        _run(
            {
                'mode': 'params',
                'plugin': str(plugin),
                'component': component,
                'pylib': str(pylib),
                'state': str(state_in) if state_in else None,
                'rate': RATE,
                'buffer': BUFFER,
                'out': str(out),
                **({'find': find} if find else {}),
            },
            work,
            'vst3_params',
            timeout=SETUP_SECONDS,
        )
        rows = files.read_json(out) if files.regular_file(out) else None
        if not isinstance(rows, list):
            raise ValueError(f'the plugin {name} listed no parameters')
        return rows
    finally:
        shutil.rmtree(work, ignore_errors=True)


# --- effects on a part's chain: mix.vst3_fx, a chain of VST3 effects alone ---------------------------------------

FX_TAKE = 'vst3_fx_take'  # the chain's kept output in the part's cache entry: FX_TAKE.f32 and FX_TAKE.json
FX_FORMAT = 1


def fx_identity(track, cfg):
    """What a part's VST3 effect chain gives, for the stem's key: per slot in order its binary, component and state, and
    the host, this module and the one that reads the host's output, pedalboard, the rate, the buffer and the finishing
    path; the labels are left out."""
    slots = []
    for slot in track['mix'].get('vst3_fx') or []:
        e = entry(cfg, slot['plugin'], f'{track["id"]}.mix.vst3_fx')
        slots.append({'binary': e['executable_sha256'], 'component': e.get('component'), 'state': slot.get('state')})
    board = cfg.get('pedalboard') or {}
    return {
        'slots': slots,
        'host': code_digest(HOST),
        'module': module_hash(),
        'reader': reader_hash(),
        'pedalboard': board.get('record_sha256') or board.get('sha256'),
        'rate': RATE,
        'buffer': BUFFER,
        'finish': 'vst3_only',
        'format': FX_FORMAT,
    }


def _take_key(x, track, cfg):
    import numpy as np

    h = hashlib.sha256(json.dumps(fx_identity(track, cfg), sort_keys=True).encode())
    h.update(np.ascontiguousarray(x, dtype='<f4').tobytes())
    return h.hexdigest()


def _report_shape(r):
    whole = lambda v: isinstance(v, int) and not isinstance(v, bool) and v >= 0
    return (
        isinstance(r, dict)
        and set(r) == {'reported_latency_samples', 'flushes', 'first_output_frame'}
        and whole(r['reported_latency_samples'])
        and whole(r['flushes'])
        and (r['first_output_frame'] is None or whole(r['first_output_frame']))
    )


def _kept(folder, key, frames, count=None):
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
        or not files.regular_file(data)
    ):
        return None
    if data.stat().st_size != frames * 2 * 4 or _sha(data) != record.get('sha256'):
        return None
    # one report a slot, each the shape the host writes (a reader takes the kept reports as the take's)
    # (and as many as the chain has slots, each field of its type)
    slots = record.get('slots')
    shaped = (
        isinstance(slots, list)
        and slots
        and (count is None or len(slots) == count)
        and all(_report_shape(r) for r in slots)
    )
    if not shaped or record.get('repeat') not in ('exact', 'varying'):
        return None
    return np.fromfile(data, dtype='<f4').reshape(frames, 2), record


def take_is_kept(folder, key, frames, sha=None, count=None):
    """Whether the chain's take kept under `key` in the cache entry `folder` is whole and the one its run would use again: a
    cached stem whose chain varies is used only beside it, so the headphone version plays that take too;
    `sha`, the take's digest the stem was made from, where its receipt records it (two takes of one key from two runs
    are told apart)."""
    found = _kept(folder, key, frames, count)
    return found is not None and (sha is None or found[1].get('sha256') == sha)


def apply_fx(src, dst, track, cfg, project_folder, logs, keep=None):
    """The part's audio `src` through its VST3 effect slots in order, then the 5 Hz high-pass once, then back to the level it
    entered at (surgefx._finish's arithmetic), written to `dst`.  The chain's output is kept in the part's cache entry
    (`keep`) under a key of its identity and the audio entering it; the first run of a key is made twice in fresh processes
    for its repeat.  Returns what the receipt keeps."""
    import numpy as np
    from . import audio

    tid = track['id']
    x = np.array(audio.read_wav(src)[0], dtype=np.float32)
    frames = len(x)
    key = _take_key(x, track, cfg)
    found = _kept(keep, key, frames, len(track['mix']['vst3_fx']))
    take_sha = None
    if found is not None:
        y, record = found
        repeat, reports, reused, take_sha = record.get('repeat'), record.get('slots'), True, record.get('sha256')
    else:
        _, _, _, pylib = locate(cfg, track['mix']['vst3_fx'][0]['plugin'])
        slots = []
        for slot in track['mix']['vst3_fx']:
            plugin, binary, component, _ = locate(cfg, slot['plugin'])
            state = check_state(project_folder, slot.get('state'), f'{tid}.mix.vst3_fx {slot["plugin"]}.state')
            slots.append({'plugin': str(plugin), 'component': component, 'state': str(state)})
        work = Path(logs)
        work.mkdir(parents=True, exist_ok=True)
        entry_wav = work / f'{tid}.vst3_fx.in.wav'
        audio.write_wav(entry_wav, x)
        outs = []  # (the output, the slot reports of the same run): each run's own
        try:
            for k in range(2):
                out, report = work / f'{tid}.vst3_fx.{k}.wav', work / f'{tid}.vst3_fx.{k}.json'
                for f in (out, report):
                    if files.occupied(f):
                        os.remove(f)
                job = {
                    'mode': 'effect',
                    'pylib': str(pylib),
                    'slots': slots,
                    'rate': RATE,
                    'buffer': BUFFER,
                    'finish': True,
                    'input': str(entry_wav),
                    'out': str(out),
                    'report': str(report),
                    'duration': frames / RATE,
                }
                _run(job, work, f'{tid}.vst3_fx.{k}')
                mapped, _ = audio.read_wav(out)
                y_k = np.array(mapped, dtype=np.float32)
                del mapped
                reports = json.loads(report.read_text(encoding='utf-8'))
                for f in (out, report):
                    os.remove(f)
                if y_k.shape != x.shape or not np.isfinite(y_k).all():
                    raise ValueError(
                        f'{tid}: its mix.vst3_fx chain returned {y_k.shape} for {x.shape}, or samples that are not finite'
                    )
                if not isinstance(reports, list) or len(reports) != len(slots):
                    raise ValueError(
                        f'{tid}: its mix.vst3_fx host reported {len(reports) if isinstance(reports, list) else "no"} slots for {len(slots)}'
                    )
                outs.append((y_k, reports))
        finally:
            if files.occupied(entry_wav):
                os.remove(entry_wav)
        y, reports = outs[0]
        repeat, reused = ('exact' if np.array_equal(outs[0][0], outs[1][0]) else 'varying'), False
    # the level returned before anything is kept: a chain that leaves the part silent fails and the entry keeps the take it
    # had (a failed edit replaced a valid take, and the headphone version then played another)
    mode, change = track['mix'].get('level_mode', 'active_rms'), None
    try:
        before = audio.level_of(x, mode)
    except ValueError:
        before = None
    if before is not None:
        try:
            change = audio.level_of(y, mode) - before
        except ValueError:
            # the first slot whose report shows it gave no output, where the reports say so
            mute = next(
                (
                    k
                    for k, r in enumerate(reports or [], 1)
                    if isinstance(r, dict) and r.get('first_output_frame') is None
                ),
                None,
            )
            where = f' (slot {mute}, {track["mix"]["vst3_fx"][mute - 1]["plugin"]}, gives no output)' if mute else ''
            raise ValueError(f"{tid}: its mix.vst3_fx chain leaves it silent{where}: check the slots' sounds") from None
    if not reused and keep is not None:
        data, meta = Path(keep) / f'{FX_TAKE}.f32', Path(keep) / f'{FX_TAKE}.json'
        with files.staged(data) as f:
            f.write(np.ascontiguousarray(y, dtype='<f4').tobytes())
        from .model import save_json

        take_sha = _sha(data)
        save_json(
            meta,
            {
                'key': key,
                'format': FX_FORMAT,
                'frames': frames,
                'sha256': take_sha,
                'repeat': repeat,
                'slots': reports,
                'track': tid,
            },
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
        'slots': reports,
        'level_change_db': None if change is None else round(change, 2),
    }
