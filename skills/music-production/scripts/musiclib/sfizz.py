"""MIT. The `sfizz` engine: a part played by an SFZ instrument through sfizz's command-line renderer, `sfizz_render`, a
program the user installed (or, on Windows, the one the trusted list installs), named by the configuration with its
SHA-256.  The skill hands out no sfizz file.

An instrument is registered once (`studio.py add-sfz`): its main .sfz file is read below a root folder with the
importer's parser (musiclib/sfz.py: #include, #define and default_path, nothing read from outside the root), and the
configuration records every SFZ text read and every sample resolved, each with its size, modification time and SHA-256,
and the digest of that list.  Before a part is taken from the cache or synthesized, the files are checked again (the
size and time first, a hash where either changed): an included file can move a region with the main file and the
samples unchanged.  A part: `{"engine": "sfizz", "sfizz": {"instrument": "<name>"}}`.

Synthesis writes the part's synthesis MIDI as a SoundFont part's, runs the program on it, and checks the take (stereo
at 48 kHz, float32 or 16- or 24-bit PCM, never at an integer file's full scale, finite, reaching the end of the part's last
note, not silent where the part plays) before its samples, as float32, take the raw file's place; a failed run publishes
nothing, so the next render runs the program again.  The take's cache key holds the
program's hash, the instrument's digest, this module's own hash and the options.

The program's options (`--sfz`, `--midi`, `--wav`, `--samplerate`) are sfizz 1.2.3's, read from its `--help`
(2026-12-06), where its take proved to be 16-bit PCM; the selfcheck also runs a stand-in renderer that writes known
takes."""

import hashlib
import json
import os
import re
from pathlib import Path

from . import files
from .codekey import code_digest

OPTIONS = ('--samplerate', '48000')
NAME = re.compile(r'[a-z][a-z0-9_]{0,47}')
MAX_FILES = 20_000
# The opcodes that decide which region plays (key switches, sequences, triggers, controller ranges): where the parser
# ignored any, the regions' keys do not tell which notes sound, and review asks no range question of the part.
CONTROL = re.compile(
    r'(sw_.*|seq_.*|trigger|lo(cc|hdcc|bend|chanaft|polyaft|bpm|rand|timer|chan|prog)\d*|hi(cc|hdcc|bend|chanaft|polyaft|bpm|rand|timer|chan|prog)\d*|(on|start)_(lo|hi).*)'
)


def _record(path, base):
    s = os.stat(path)
    with open(path, 'rb') as f:
        h = (
            hashlib.file_digest(f, 'sha256').hexdigest()
            if hasattr(hashlib, 'file_digest')
            else hashlib.sha256(f.read()).hexdigest()
        )
    return {'size': s.st_size, 'mtime_ns': s.st_mtime_ns, 'sha256': h}


def _digest(texts, samples):
    return hashlib.sha256(
        json.dumps(
            {
                'texts': {k: v['sha256'] for k, v in sorted(texts.items())},
                'samples': {k: v['sha256'] for k, v in sorted(samples.items())},
            },
            sort_keys=True,
        ).encode()
    ).hexdigest()


def register(root, main, license, source):
    """A configuration entry for the instrument whose main file is `main` (relative to `root`): every SFZ text and sample
    it reads, recorded; runs no program."""
    from . import sfz

    root = Path(root).absolute()
    if not files.real_folder(root):
        raise ValueError(f"--root {root}: the instrument's folder (not a link to one)")
    rel = str(main).replace('\\', '/')
    if Path(rel).is_absolute() or '..' in rel.split('/'):
        raise ValueError(f"--main {main}: the main .sfz file's path relative to --root")
    path = root / Path(*rel.split('/'))
    visited = []
    parsed = sfz.read(path, root, visited=visited)
    real = root.resolve()
    texts = {Path(p).resolve().relative_to(real).as_posix(): None for p in visited}  # an include read twice once
    samples = {Path(r['sample']).resolve().relative_to(real).as_posix(): None for r in parsed['regions'] if r['sample']}
    if len(texts) + len(samples) > MAX_FILES:
        raise ValueError(f'the instrument reads more than {MAX_FILES} files')
    for table in (texts, samples):
        for name in table:
            table[name] = _record(real / Path(*name.split('/')), real)
    return {
        'root': str(real),
        'main': rel,
        'texts': texts,
        'samples': samples,
        'digest': _digest(texts, samples),
        'not_used': parsed['not_used'],
        'keys': span_of(key_runs(parsed['regions'])),
        'key_ranges': key_runs(parsed['regions']),
        'license': license,
        'source': source,
    }


def key_span(regions):
    """The lowest and highest key any region plays, or None."""
    from .sfz import key

    lows, highs = [], []
    for r in regions:
        try:
            lows.append(key(str(r.get('lokey', 0)), 'lokey'))
            highs.append(key(str(r.get('hikey', 127)), 'hikey'))
        except ValueError:
            return None
    return [min(lows), max(highs)] if lows else None


def span_of(runs):
    """The lowest and highest key of the playable runs, or None where there are none (or they could not be read): a
    region that plays nothing is not advertised."""
    return [runs[0][0], runs[-1][1]] if runs else None


def key_runs(regions):
    """The keys the regions play, as [low, high] runs in order, or None where a region's keys cannot be read."""
    from .sfz import key, none

    played = set()
    for r in regions:
        lo, hi = (str(r.get(op, d)).strip() for op, d in (('lokey', 0), ('hikey', 127)))
        # a region whose sample ends at -1 or is *silence plays nothing; no key starts one whose hikey is -1 (a pedal's
        # noise), nor one a key's release starts, nor one a controller starts (on_loccN, start_loccN: by the format's
        # documentation; sfizz 1.2.3 sounds it at its keys too, so CONTROL calls such an instrument's keys uncertain)
        if none(r.get('end', '')) or none(hi) or r.get('made') == '*silence':
            continue
        if any(op.startswith(('on_', 'start_')) and not none(v) for op, v in r.items()):
            continue
        if str(r.get('trigger', '')).lower().startswith('release'):
            continue
        try:
            played.update(range(0 if none(lo) else key(lo, 'lokey'), key(hi, 'hikey') + 1))
        except ValueError:
            return None
    out = []
    for k in sorted(played):
        if out and k == out[-1][1] + 1:
            out[-1][1] = k
        else:
            out.append([k, k])
    return out


def part_problem(cfg, t):
    """Why a configuration cannot play an sfizz part, by its names alone (no file is read or run): its instrument is
    not registered, or no sfizz_render is configured; None where both are (configured validate and review ask: an
    unregistered name passed both, and render then refused it)."""
    try:
        instrument(cfg, t['sfizz']['instrument'], f'{t["id"]}.sfizz.instrument')
    except ValueError as e:
        return str(e)
    entry = cfg.get('sfizz') if isinstance(cfg, dict) else None
    if not isinstance(entry, dict) or not isinstance(entry.get('path'), str):
        return (
            f'{t["id"]}: an sfizz part needs sfizz_render in the configuration (studio.py add-tool sfizz --path <sfizz_render>, '
            "the user's own install)"
        )
    return None


def valid_runs(runs):
    """`runs` where they are runs of MIDI keys, [[first, last], ...], each key a whole number 0-127, each first no higher
    than its last and each run above the one before ([] too); else None, so that a record changed by hand is read as the
    span it records, in discovery and in review alike."""
    ok = lambda v: isinstance(v, int) and not isinstance(v, bool) and 0 <= v <= 127
    if not isinstance(runs, list) or not all(
        isinstance(r, list) and len(r) == 2 and ok(r[0]) and ok(r[1]) and r[0] <= r[1] for r in runs
    ):
        return None
    return runs if all(a[1] < b[0] for a, b in zip(runs, runs[1:])) else None


def covered_keys(cfg, t):
    """The runs of keys the registered instrument of an sfizz part plays, or None where that does not tell which notes
    sound: the instrument not registered, or a region-choosing opcode the reading left unread (then review asks nothing
    of the part's range).  A registration before its runs were kept gives its lowest and highest key."""
    try:
        entry = instrument(cfg, t['sfizz']['instrument'])
    except ValueError:
        return None
    if has_control(entry):
        return None
    runs = valid_runs(entry.get('key_ranges'))
    if runs is not None:
        return runs  # [] too: an instrument whose regions play no key is known coverage, every note outside it
    return valid_runs([entry.get('keys')])  # the span it records, where that is one


def has_control(entry):
    """Whether the parser ignored an opcode that decides which region plays."""
    return any(CONTROL.fullmatch(op) for op in (entry.get('not_used') or {}).get('opcodes', {}))


def instrument(cfg, name, where='sfizz.instrument'):
    """The configured instrument named `name`."""
    table = cfg.get('sfz_instruments') if isinstance(cfg, dict) else None
    if not isinstance(table, dict) or name not in table:
        known = ', '.join(sorted(table)) if isinstance(table, dict) and table else 'none is'
        # add-sfz's names take no colon: a plugin's bank is fetched
        how = (
            "studio.py plugin fetch fetches a plugin's bank" if ':' in str(name) else 'studio.py add-sfz registers one'
        )
        raise ValueError(f'{where}: no SFZ instrument {name!r} is configured ({known}; {how})')
    entry = table[name]
    if not isinstance(entry, dict) or not all(isinstance(entry.get(k), str) for k in ('root', 'main', 'digest')):
        raise ValueError(
            f'sfz_instruments.{name} in the configuration: root, main and digest (studio.py add-sfz writes it)'
        )
    return entry


def again(entry, name):
    """The command that registers the instrument `name` again as its files are now, into a new configuration (the advice
    to run add-sfz again was refused under the name the piece uses); for a plugin's bank, the fetch."""
    if ':' in name:
        return (
            f'python <skill>/scripts/studio.py plugin fetch {" ".join(name.split(":", 1))} --config <this configuration> '
            "--output <a new configuration>, on the user's word"
        )
    q = lambda x: '"' + str(x).replace('"', "'") + '"'
    return (
        f'python <skill>/scripts/studio.py add-sfz --replace --name {name} --root {q(entry.get("root", ""))} --main {q(entry.get("main", ""))} '
        f'--license {q(entry.get("license") or "")} --source {q(entry.get("source") or "")} --config <this configuration> --output <a new configuration>'
    )


def verify(entry, name):
    """Check the instrument's files against the configuration (the size and time first, the hash where either changed);
    a changed, missing or linked file stops the part, named, with the command that registers it again."""
    root = Path(entry['root'])
    for kind in ('texts', 'samples'):
        for rel, rec in (entry.get(kind) or {}).items():
            path = root / Path(*rel.split('/'))
            files.no_links(path, below=root)
            if not files.regular_file(path):
                raise ValueError(
                    f'SFZ instrument {name}: {rel} is missing; where the library changed, register it again: {again(entry, name)}'
                )
            s = os.stat(path)
            if (s.st_size, s.st_mtime_ns) != (rec.get('size'), rec.get('mtime_ns')) and _record(path, root)[
                'sha256'
            ] != rec.get('sha256'):
                raise ValueError(
                    f'SFZ instrument {name}: {rel} changed since it was registered; to take it as it is now, register it again: {again(entry, name)}'
                )
    return entry['digest']


def program(cfg):
    """The configured sfizz_render, its hash checked; ValueError where none is configured."""
    entry = cfg.get('sfizz') if isinstance(cfg, dict) else None
    if not isinstance(entry, dict) or not isinstance(entry.get('path'), str):
        raise ValueError(
            "an sfizz part needs sfizz_render in the configuration: studio.py add-tool sfizz --path <sfizz_render> (the user's "
            'own install), or on Windows studio.py install sfizz, from the trusted list (references/setup.md)'
        )
    path = Path(entry['path'])
    if not files.regular_file(path):
        raise ValueError(f'sfizz_render is not at {path}: install it again, or add-tool sfizz with its new path')
    from .model import file_hash

    if file_hash(path) != entry.get('sha256'):
        raise ValueError(
            f'sfizz_render at {path} changed since it was configured: add-tool sfizz again to take it as it is'
        )
    return path


def module_hash():
    return code_digest(Path(__file__))


def dependencies(cfg, t):
    """What an sfizz part's take depends on beside the track: the program, the instrument and this module.  The program and
    the instrument's files are checked here, so a part whose take is in the cache stops too where one of them changed."""
    name = t['sfizz']['instrument']
    entry = instrument(cfg, name)
    program(cfg)
    return {
        'program': cfg['sfizz']['sha256'],
        'instrument': verify(entry, name),
        'module': module_hash(),
        'options': list(OPTIONS),
    }


def performed_seconds(path):
    """When the last note of a synthesis MIDI the skill wrote ends, in seconds by its tempo map (0 without notes)."""
    from . import midi

    parsed = midi.read_own(path)
    div = parsed['division']
    last = max((n['end_tick'] for tr in parsed['tracks'] for n in tr['notes']), default=0)
    seconds, at, tempo = 0.0, 0, 500000
    for tick, us in sorted(parsed['tempos']):
        if tick >= last:
            break
        seconds += (tick - at) * tempo / 1e6 / div
        at, tempo = tick, us
    return seconds + (last - at) * tempo / 1e6 / div


TAKE_FORMATS = ((3, 32, 2), (1, 16, 2), (1, 24, 2))  # (WAV format, bits, channels) a take may have: read_wav reads each


def take_problem(info, data, least, sounding):
    """Why sfizz_render's take cannot be the part's raw take, or None: it is stereo, float32 or 16- or 24-bit PCM (at 48
    kHz, which the reader holds it to; sfizz 1.2.3's sfizz_render writes 16-bit PCM, as its takes of 2026-12-06 had it),
    finite, never at an integer file's full scale (a louder sound was cut off there: it is refused, not kept clipped),
    long enough to reach the end of the part's last note (`least` frames: sfizz_render plays the MIDI to its end and on
    while voices sound, so a shorter take is a run that stopped early), and not silent where the part plays notes
    (`sounding`).  A longer take is cut at the render's length with its tail ceiling, as every engine's take is.  (An
    empty take was padded to a silent raw take and kept in the cache.)"""
    import numpy as np

    kind = (info.get('format'), info.get('bits'), info.get('channels'))
    if kind not in TAKE_FORMATS:
        return (
            f'it is format {info.get("format")}, {info.get("bits")} bits, {info.get("channels")} channels, not stereo float32 or 16- or '
            '24-bit PCM'
        )
    if not len(data):
        return 'it holds no frames'
    if len(data) < least:
        return f"it ends at {len(data) / 48000:.3f} s, before the part's last note ends ({least / 48000:.3f} s): the run stopped early"
    if not np.isfinite(data).all():
        return 'it holds samples that are not finite'
    if kind[0] == 1:
        # each rail on its own side: +32,767 and -32,768 in 16 bits (one code inside the negative rail is a sample like
        # any other: -32,767 was refused in a real take)
        top = (2 ** (kind[1] - 1) - 1) / 2 ** (kind[1] - 1)
        cut = int(np.count_nonzero(data >= top)) + int(np.count_nonzero(data <= -1.0))
        if cut:
            return (
                f'{cut} of its samples are at full scale: sfizz_render writes {kind[1]}-bit PCM, which holds nothing louder, so the '
                "instrument played louder than the file and was cut off there; lower the instrument's own level (its SFZ volume, "
                'registered again with add-sfz --replace) or play the part softer'
            )
    if sounding and not np.any(data):
        return 'it is silent: the notes may lie on keys no region of the instrument plays (review --config names them)'
    return None


def render(p, t, out, folder, cfg, frames):
    """Synthesize the part into `out`: its synthesis MIDI through sfizz_render, the take checked (take_problem) and made
    exactly `frames` long (the render's length with its tail ceiling) before it is written; a take that fails publishes
    nothing, so the next render runs the program again.  The staged file goes whatever happens, a failed run's too."""
    import math
    import numpy as np
    from . import audio, midi

    entry = instrument(cfg, t['sfizz']['instrument'])
    verify(entry, t['sfizz']['instrument'])
    prog = program(cfg)
    synth_midi = Path(folder) / 'synth.mid'
    midi.write(p, synth_midi, [t], single_stem=True, render=True)
    least = math.floor(performed_seconds(synth_midi) * audio.RATE)
    staged = Path(folder) / 'sfizz_take.wav'
    if files.occupied(staged):
        os.remove(staged)
    main = Path(entry['root']) / Path(*entry['main'].split('/'))
    try:
        audio.run([prog, '--sfz', main, '--midi', synth_midi, '--wav', staged, *OPTIONS], folder, 'sfizz', timeout=1800)
        if not files.regular_file(staged):
            raise ValueError(f'{t["id"]}: sfizz_render wrote no take (its log: {Path(folder) / "sfizz.log"})')
        try:  # the header read as every take is read (audio.wav_layout's policy: 48 kHz, whole frames)
            mapped, info = audio.read_wav(staged)
        except ValueError as e:
            raise ValueError(f"{t['id']}: sfizz_render's take cannot be used: {e}") from None
        data = np.array(mapped, dtype=np.float32)  # a copy: the map is let go before the staged file is removed
        del mapped
        fault = take_problem(info, data, least, bool(t['notes']))
        if fault:
            raise ValueError(
                f"{t['id']}: sfizz_render's take cannot be used: {fault}; nothing is kept, and the next render runs it again "
                f'(its log: {Path(folder) / "sfizz.log"})'
            )
        if len(data) < frames:
            data = np.concatenate([data, np.zeros((frames - len(data), 2), dtype=np.float32)])
        audio.write_wav(out, data[:frames])
    finally:
        if files.occupied(staged):
            os.remove(staged)
