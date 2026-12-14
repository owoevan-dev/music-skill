"""selfcheck.py's checks of 0.14's plugins: the manifest and the payload, the kinds'
validators, the registry held for a command (its threads included), the playback copy, the pins a composition script
declares, the historical reads, the commands that write new configurations, and core projects read alike with plugins
on, off and broken.

Every plugin here is a test pack built in the work folder (make_pack); nothing is fetched."""

import copy
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from make_example import example
from musiclib import plugins
from musiclib.model import Clock, save_json, validate

SCRIPTS = Path(__file__).resolve().parents[1]
REED = {
    'oscillators': [{'wave': 'pulse', 'width': 0.3, 'level': 0.8}],
    'amp': {'attack': 0.02, 'decay': 0.2, 'sustain': 0.7, 'release': 0.25},
}


def _sha(b):
    return hashlib.sha256(b).hexdigest()


def make_pack(folder, name='test-pack', version='0.1.0', tweak=None, runs_code=False):
    """A plugin folder with one entry of each kind and a guide, its manifest listing every file with its hash; `tweak`
    changes the files' bytes (a dict of path -> bytes) before the manifest is written."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    data = {'guides/rag.md': b'# The rag family (a test pack)\n\n## stride\n\nA test guide.\n'}
    data['styles.json'] = json.dumps(
        {
            'families': [
                {
                    'id': 'rag',
                    'basis': 'taste',
                    'sources': [{'cite': 'a test citation'}],
                    'entry': {
                        'map': 'guides/rag.md',
                        'checks': {'pushes': {'ask': False, 'origin': 'ours'}},
                        'treatments': {
                            'melody': [
                                {
                                    'kind': 'correction',
                                    'tools': ['mix.eq', f'{name}:warm_cut'],
                                    'how': 'documented',
                                    'context': 'a test treatment',
                                    'source': 1,
                                }
                            ]
                        },
                    },
                }
            ],
            'entries': [
                {
                    'id': 'rag/stride',
                    'basis': 'sourced',
                    'sources': [{'cite': 'a test citation', 'url': 'https://example.org/rag'}],
                    'entry': {
                        'map': 'guides/rag.md#stride',
                        'tempo_bpm': {'range': [80, 120], 'source': 'a test source'},
                    },
                }
            ],
        }
    ).encode()
    data['vocabulary.json'] = json.dumps(
        {
            'entries': [
                {
                    'id': 'rag.progression.circle',
                    'basis': 'taste',
                    'sources': [],
                    'entry': {
                        'id': 'rag.progression.circle',
                        'kind': 'progression',
                        'function': 'drive',
                        'name': 'Circle of dominants',
                        'what': 'III7 VI7 II7 V7 I',
                        'when': "into a strain's cadence",
                        'turn': ['start it on VI7'],
                        'styles': ['rag/stride'],
                        'status': 'choice',
                        'source': None,
                        'why': 'a test entry',
                    },
                }
            ],
            'gaps': [{'family': 'rag', 'looked_for': 'a test gap', 'where': 'nowhere'}],
        }
    ).encode()
    data['synth_presets.json'] = json.dumps(
        {'entries': [{'id': 'reed', 'basis': 'taste', 'sources': [], 'entry': {'use': 'a reedy lead', 'patch': REED}}]}
    ).encode()
    data['effects.json'] = json.dumps(
        {
            'entries': [
                {
                    'id': 'warm_cut',
                    'basis': 'taste',
                    'sources': [],
                    'entry': {
                        'kinds': ['correction'],
                        'summary': 'A gentle cut of the low mids.',
                        'roles': ['melody', 'harmony'],
                        'where': 'mix.eq',
                        'fragment': {'mix': {'eq': [{'type': 'peak', 'hz': 350, 'db': -2, 'q': 1}]}},
                    },
                },
                {
                    'id': 'pump',
                    'basis': 'taste',
                    'sources': [],
                    'entry': {
                        'kinds': ['dynamics'],
                        'summary': 'Ducks under the kick.',
                        'roles': ['harmony'],
                        'where': 'mix.duck',
                        'fragment': {'mix': {'duck': {'by': 'source', 'depth_db': 6}}},
                    },
                },
            ]
        }
    ).encode()
    files_extra = {}
    if runs_code:
        files_extra['plugin_entry.py'] = b'print("never run by these checks")\n'
    data.update(files_extra)
    if tweak:
        tweak(data)
    for rel, b in data.items():
        p = folder / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b)
    provides = {k: f'{k}.json' for k in plugins.DATA_KINDS if f'{k}.json' in data}
    provides['guides'] = ['guides/rag.md']
    manifest = {
        'interface': 1,
        'name': name,
        'version': version,
        'author': 'selfcheck',
        'license': 'MIT',
        'needs': {'skill': '>=0.13'},
        'runs_code': runs_code,
        'provides': provides,
        'files': {rel: _sha(b) for rel, b in data.items()},
    }
    if runs_code:
        manifest.update(entry='plugin_entry.py', python_needs={'numpy': '>=1.20'}, timeout_s=60)
    (folder / plugins.MANIFEST).write_text(json.dumps(manifest, indent=1), encoding='utf-8')
    return folder


CODE_ENTRY = b"""import json, os, subprocess, sys, time
job = json.load(open(sys.argv[1], encoding='utf-8'))
out, cmd, args = job['output'], job['command'], dict((k, v) for k, v in job['values'])
def result(status, names, message=''):
    with open(os.path.join(out, 'result.json'), 'w', encoding='utf-8') as f:
        json.dump({'result': 1, 'status': status, 'files': names, 'message': message}, f)
if cmd == 'write':
    print('writing hello', file=sys.stderr)
    print('\\u6210\\u529f', file=sys.stderr)
    with open(os.path.join(out, 'hello.txt'), 'w', encoding='utf-8') as f:
        f.write('hello ' + str(args.get('--word', '')) + ' ' + str(args.get('--times', '')))
    result('ok', ['hello.txt'], 'wrote hello')
elif cmd == 'escape':
    result('ok', ['../outside.txt'])
elif cmd == 'fail':
    result('failed', [], 'it failed on purpose')
elif cmd == 'badshape':
    with open(os.path.join(out, 'result.json'), 'w', encoding='utf-8') as f:
        json.dump({'result': True, 'status': 'ok', 'files': [], 'message': 5}, f)
elif cmd == 'nofiles':
    with open(os.path.join(out, 'result.json'), 'w', encoding='utf-8') as f:
        json.dump({'result': 1, 'status': 'ok'}, f)
elif cmd == 'hang':
    child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])
    with open(os.path.join(out, 'child.pid'), 'w', encoding='utf-8') as f:
        f.write(str(child.pid))
    time.sleep(60)
"""


def make_code_pack(folder, name='code-run', needs=None):
    """A plugin that runs code: six commands (write, escape, fail, hang, badshape, nofiles) for the runner's checks."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / 'plugin_entry.py').write_bytes(CODE_ENTRY)
    commands = {
        c: {
            'help': f'the {c} case',
            'args': [{'name': '--word', 'type': 'text'}, {'name': '--times', 'type': 'number'}] if c == 'write' else [],
        }
        for c in ('write', 'escape', 'fail', 'hang', 'badshape', 'nofiles')
    }
    manifest = {
        'interface': 1,
        'name': name,
        'version': '0.1.0',
        'author': 'selfcheck',
        'license': 'MIT',
        'runs_code': True,
        'entry': 'plugin_entry.py',
        'python_needs': needs if needs is not None else {'numpy': '>=1.20'},
        'timeout_s': 60,
        'provides': {'commands': commands},
        'files': {'plugin_entry.py': _sha(CODE_ENTRY)},
    }
    (folder / plugins.MANIFEST).write_text(json.dumps(manifest, indent=1), encoding='utf-8')
    return folder


def _alive(pid):
    """Whether a process runs (read, never signalled: on Windows os.kill would end it)."""
    if os.name == 'nt':
        import ctypes

        k = ctypes.windll.kernel32
        h = k.OpenProcess(0x1000, False, int(pid))
        if not h:
            return False
        code = ctypes.c_ulong()
        k.GetExitCodeProcess(h, ctypes.byref(code))
        k.CloseHandle(h)
        return code.value == 259
    try:
        os.kill(int(pid), 0)
        return True
    except OSError:
        return False


STAND_IN = """import math, os, struct, sys
import numpy as np
args = dict(zip(sys.argv[1::2], sys.argv[2::2]))
main, out, mid = args['--sfz'], args['--wav'], args['--midi']
rate = int(args.get('--samplerate', '48000'))
kind = os.path.basename(main)
# the synthesis MIDI read as sfizz_render reads it: each note a tone at its key's pitch, from its note-on to its note-off
# and a 0.3 s release, the take running to the last release's end (sfizz_render plays on while voices sound)
data = open(mid, 'rb').read()
ntracks, div = struct.unpack_from('>HH', data, 10)
pos, notes, tempos = 14, [], []
def vlq(pos):
    n = 0
    while True:
        b = data[pos]; pos += 1; n = (n << 7) | (b & 127)
        if b < 128:
            return n, pos
for _ in range(ntracks):
    size = struct.unpack_from('>I', data, pos + 4)[0]; pos += 8; end = pos + size; tick = 0; status = 0; held = {}
    while pos < end:
        d, pos = vlq(pos); tick += d; b = data[pos]
        if b == 0xFF:
            what = data[pos + 1]; n, pos = vlq(pos + 2)
            if what == 0x51:
                tempos.append((tick, int.from_bytes(data[pos:pos + 3], 'big')))
            pos += n; continue
        if b in (0xF0, 0xF7):
            n, pos = vlq(pos + 1); pos += n; continue
        if b & 0x80:
            status = b; pos += 1
        hi = status & 0xF0
        if hi in (0xC0, 0xD0):
            pos += 1; continue
        a, v = data[pos], data[pos + 1]; pos += 2
        if hi == 0x90 and v > 0:
            held.setdefault(a, []).append((tick, v))
        elif hi in (0x80, 0x90) and held.get(a):
            on, vel = held[a].pop(0); notes.append((on, tick, a, vel))
def secs(t):
    s, at, tempo = 0.0, 0, 500000
    for tk, us in sorted(tempos):
        if tk >= t:
            break
        s += (tk - at) * tempo / 1e6 / div; at, tempo = tk, us
    return s + (t - at) * tempo / 1e6 / div
release = 0.3
spans = [(secs(on), secs(off), key, vel) for on, off, key, vel in notes]
n = int(math.ceil((max((e for _, e, _, _ in spans), default=0) + release) * rate))
y = np.zeros(n)
for s, e, key, vel in spans:
    a, cut = int(s * rate), int(e * rate)
    b = min(n, int((e + release) * rate))
    if b <= a:
        continue
    k = np.arange(a, b)
    env = np.minimum(1.0, (k - a) / 480) * np.where(k < cut, 1.0, np.maximum(0.0, 1 - (k - cut) / (release * rate)))
    y[a:b] += 0.15 * (vel / 127) * np.sin(2 * np.pi * 440 * 2 ** ((key - 69) / 12) * (k - a) / rate) * env
flaky = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'flaky_failed_once')
if kind == 'short.sfz':
    y = y[:len(y) // 2]
if kind == 'empty.sfz' or (kind == 'flaky.sfz' and not os.path.exists(flaky)):
    if kind == 'flaky.sfz':
        open(flaky, 'w').close()
    y = y[:0]
if kind == 'silent.sfz':
    y = np.zeros_like(y)
if kind == 'nan.sfz' and len(y) > 100:
    y[100] = float('nan')
channels = 1 if kind == 'mono.sfz' else 2
frames = np.repeat(y[:, None], channels, axis=1)
if kind in ('pcm16.sfz', 'loud.sfz'):
    body = (np.clip(frames * (20 if kind == 'loud.sfz' else 1), -1, 1) * 32767).astype('<i2').tobytes(); fmt, bits = 1, 16
else:
    body = frames.astype('<f4').tobytes(); fmt, bits = 3, 32
with open(out, 'wb') as f:
    f.write(b'RIFF' + struct.pack('<I', 36 + len(body)) + b'WAVE')
    f.write(b'fmt ' + struct.pack('<IHHIIHH', 16, fmt, channels, rate, rate * channels * bits // 8, channels * bits // 8, bits))
    f.write(b'data' + struct.pack('<I', len(body)) + body)
print('stand-in sfizz_render wrote', out, len(spans), 'notes')
"""


def make_stand_in(folder):
    """A stand-in for sfizz_render (its options as the engine passes them): it reads the synthesis MIDI and plays each note as
    a tone at its key (so two scores give two takes), with the faults its main file's name asks for (mono, nan, pcm16, loud, empty,
    short, silent, and flaky: empty on its first run only); on Windows a .cmd that runs this Python on it, elsewhere an
    executable script."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    script = folder / 'stand_in_sfizz.py'
    script.write_text(STAND_IN, encoding='utf-8')
    if os.name == 'nt':
        prog = folder / 'sfizz_render.cmd'
        prog.write_text(f'@echo off\r\n"{sys.executable}" "{script}" %*\r\n', encoding='utf-8', newline='')
    else:
        prog = folder / 'sfizz_render'
        prog.write_text(f'#!{sys.executable}\n' + STAND_IN, encoding='utf-8')
        prog.chmod(0o755)
    return prog


S3_TONES = {'sw1': 330.0, 'sw2': 495.0, 'seq_a': 440.0, 'seq_b': 660.0, 'held': 550.0, 'release': 880.0}


def make_s3_fixture(root):
    """The sfizz checks' fixture: an SFZ instrument whose samples are tones of their own frequency (S3_TONES), with a
    key switch (keys 24 and 25 choose the sample key 60 plays), a two-step sequence (key 62 alternates two samples) and
    a release region (key 64 sounds its tone while held and a release tone at its note-off).  Native proof needs the
    real sfizz_render; without it the synthesis MIDI's events are checked."""
    import math
    import wave as wavmod

    root = Path(root)
    (root / 'Programs').mkdir(parents=True, exist_ok=True)
    (root / 'Samples').mkdir(parents=True, exist_ok=True)
    for name, hz in S3_TONES.items():
        with wavmod.open(str(root / 'Samples' / f'{name}.wav'), 'wb') as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(48000)
            w.writeframes(
                b''.join(
                    int(9000 * math.sin(2 * math.pi * hz * i / 48000)).to_bytes(2, 'little', signed=True)
                    for i in range(24000)
                )
            )
    (root / 'Programs' / 's3.sfz').write_text(
        '<global> ampeg_release=0.05\n'
        '<region> sample=../Samples/sw1.wav key=60 pitch_keycenter=60 sw_lokey=24 sw_hikey=25 sw_last=24 sw_default=24\n'
        '<region> sample=../Samples/sw2.wav key=60 pitch_keycenter=60 sw_lokey=24 sw_hikey=25 sw_last=25\n'
        '<region> sample=../Samples/seq_a.wav key=62 pitch_keycenter=62 seq_length=2 seq_position=1\n'
        '<region> sample=../Samples/seq_b.wav key=62 pitch_keycenter=62 seq_length=2 seq_position=2\n'
        '<region> sample=../Samples/held.wav key=64 pitch_keycenter=64\n'
        '<region> sample=../Samples/release.wav key=64 pitch_keycenter=64 trigger=release\n',
        encoding='utf-8',
    )
    return root


def s3_plays_natively(entry):
    """Whether a configuration's sfizz entry names a program to play the fixture of regions with: a path, and not the
    stand-in a selfcheck marks as such (an empty version, as add-tool writes one given none, included)."""
    return isinstance(entry, dict) and bool(entry.get('path')) and entry.get('version') != 'stand-in'


def s3_project():
    """A short piece for the fixture: switch to sw2 and play key 60, switch back to sw1 and play it; key 62 twice; key 64
    held, then released.  [(beat, its expected tone)] of what each note should sound, by S3_TONES."""
    p = example()
    lead = next(t for t in p['tracks'] if t['id'] == 'lead')
    for k in ('program', 'bank'):
        lead.pop(k, None)
    plan = [
        ('ks2', 0.0, 25, 0.25, None),
        ('n1', 0.5, 60, 1.0, 'sw2'),
        ('ks1', 2.0, 24, 0.25, None),
        ('n2', 2.5, 60, 1.0, 'sw1'),
        ('s1', 4.0, 62, 1.0, 'seq_a'),
        ('s2', 5.5, 62, 1.0, 'seq_b'),
        ('h', 7.0, 64, 1.0, 'held'),
    ]
    lead['notes'] = [{'id': f'lead_{i}', 'on': on, 'duration': d, 'pitch': key} for i, on, key, d, _ in plan]
    lead['performance'] = {'notes': {f'lead_{i}': {'velocity': 100} for i, *_ in plan}, 'cc': []}
    lead['engine'], lead['sfizz'] = 'sfizz', {'instrument': 's3'}
    p['tracks'] = [t for t in p['tracks'] if t['id'] == 'lead']
    return p, [(on, tone) for _, on, _, _, tone in plan if tone] + [(8.0, 'release')]


def make_sfz_library(root, name='main.sfz', extra=''):
    """A small SFZ library: Programs/<name> including Programs/group.inc, one 48 kHz sample under Samples/."""
    import wave as wavmod

    root = Path(root)
    (root / 'Programs').mkdir(parents=True, exist_ok=True)
    (root / 'Samples').mkdir(parents=True, exist_ok=True)
    sample = root / 'Samples' / 'tone.wav'
    if not sample.exists():
        with wavmod.open(str(sample), 'wb') as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(48000)
            w.writeframes(
                b''.join(
                    int(8000 * __import__('math').sin(2 * 3.14159 * 440 * i / 48000)).to_bytes(2, 'little', signed=True)
                    for i in range(4800)
                )
            )
    (root / 'Programs' / 'group.inc').write_text('<group> ampeg_release=0.3\n', encoding='utf-8')
    (root / 'Programs' / name).write_text(
        '#include "group.inc"\n<region> sample=../Samples/tone.wav lokey=48 hikey=72 pitch_keycenter=69\n' + extra,
        encoding='utf-8',
    )
    return root


def define(S):
    """The checks of this area, {name: function}."""
    rejects_with, work = S['rejects_with'], S['work']
    from musiclib import pluginstall

    def home():
        h = work / 'plugins_home'
        h.mkdir(exist_ok=True)
        return h

    def fresh_config(name):
        path = work / f'{name}.json'
        if not path.exists():
            save_json(path, {'note': 'a selfcheck configuration with plugins only'})
        return path

    def installed_config(tag, **pack):
        """A configuration with a test pack installed and enabled, through plugin add --yes from a folder."""
        src = make_pack(work / f'pack_src_{tag}', **pack)
        out = work / f'cfg_{tag}.json'
        if not out.exists():
            pluginstall.add(str(src), fresh_config(f'base_{tag}'), out, home() / tag, yes=True)
        return out

    def manifest_and_payload():
        folder = make_pack(work / 'pack_manifest')
        m, sha = plugins.read_manifest(folder)
        assert plugins.check_manifest(m) == [] and plugins.payload_problems(folder, m) == []
        bad = lambda **kw: plugins.check_manifest({**m, **kw})
        assert any('taken by the core' in x for x in bad(name='rock'))
        assert any('version' in x for x in bad(version='1.0rc1'))  # dotted numbers only
        assert any("'..'" in x or 'each name' in x for x in bad(files={**m['files'], '../escape.json': '0' * 64}))
        assert any('not listed in its own files' in x for x in bad(files={**m['files'], plugins.MANIFEST: '0' * 64}))
        assert any('only a plugin that runs code' in x for x in bad(entry='x.py'))
        assert any('interface' in x for x in bad(interface=2))
        assert (
            plugins.satisfies('0.14.0', '>=0.14,<0.15')
            and not plugins.satisfies('0.15', '>=0.14,<0.15')
            and plugins.satisfies('1.2', '!=1.3')
        )
        (folder / 'styles.json').write_bytes((folder / 'styles.json').read_bytes() + b' ')
        (folder / 'stray.txt').write_text('x', encoding='utf-8')
        (folder / '__pycache__').mkdir()
        (folder / '__pycache__' / 'x.pyc').write_bytes(b'\0')
        found = plugins.payload_problems(folder, m)
        assert any(x.startswith('styles.json: its SHA-256') for x in found) and any(
            x.startswith('stray.txt') for x in found
        )
        assert any('__pycache__' in x for x in found), found

        # a misspelt oscillator wave is a diagnostic, not KeyError; a duck fragment validates in a whole project
        def typo(data):
            d = json.loads(data['synth_presets.json'])
            d['entries'][0]['entry']['patch']['oscillators'][0]['wave'] = 'pulze'
            data['synth_presets.json'] = json.dumps(d).encode()

        typo_pack = make_pack(work / 'pack_typo', tweak=typo)
        try:
            pluginstall.check(typo_pack)
            raise AssertionError('a misspelt wave passed')
        except ValueError as e:
            assert 'problem' in str(e)
        tm, tsha = plugins.read_manifest(typo_pack)
        problems, _ = pluginstall.entry_problems(typo_pack, tm, tsha)
        assert any(w == 'synth preset reed' and 'wave' in msg for w, msg in problems), problems
        assert not any(w.startswith('effect') for w, _ in problems), problems  # mix.eq and mix.duck fragments pass
        text = pluginstall.check(make_pack(work / 'pack_good'))
        assert text.splitlines()[-1].startswith('PASS'), text
        # the example plugins.md points to
        shipped = pluginstall.check(SCRIPTS.parent / 'references' / 'plugin-example')
        assert shipped.splitlines()[-1].startswith('PASS'), shipped
        # a leading "_" is a name (Python's __init__.py) while compiled Python and a leading "." or "-" are not; an
        # author's folder may hold files its manifest does not list (a README, tests), named as staying out of an
        # install, as plugin add has always taken them; --write-files writes the listed files' hashes; a preview leaves
        # no folder of its own
        assert plugins.check_path('pkg/__init__.py') is None and plugins.check_path('__main__.py') is None
        assert all(
            plugins.check_path(r)
            for r in ('pkg/__pycache__/a.cpython-313.pyc', 'a.pyc', 'b.PYO', '-x.py', '.hidden', 'pkg/.x')
        )
        source_bad, extra = plugins.source_problems(folder, m)
        assert any(x.startswith('styles.json: its SHA-256') for x in source_bad) and extra == ['stray.txt'], (
            source_bad,
            extra,
        )
        authored = make_pack(work / 'pack_authored')
        (authored / 'README.md').write_text('a repository holds more than it installs', encoding='utf-8')
        (authored / 'tests').mkdir()
        (authored / 'tests' / 'test_pack.py').write_text('', encoding='utf-8')
        said = pluginstall.check(authored)
        assert (
            said.splitlines()[-1].startswith('PASS')
            and 'not installed: 2 files' in said
            and 'README.md, tests/ (1 file)' in said
        ), said
        am = json.loads((authored / plugins.MANIFEST).read_text(encoding='utf-8'))
        (authored / 'pkg').mkdir()
        (authored / 'pkg' / '__init__.py').write_text('', encoding='utf-8')
        am['files']['pkg/__init__.py'] = ''  # a file just added, its hash for --write-files to fill in
        (authored / plugins.MANIFEST).write_text(json.dumps(am, indent=1), encoding='utf-8')
        (authored / 'styles.json').write_bytes((authored / 'styles.json').read_bytes() + b'\n')
        said = pluginstall.check(authored, write_files=True)
        am = json.loads((authored / plugins.MANIFEST).read_text(encoding='utf-8'))
        assert said.splitlines()[0].startswith(
            f'{plugins.MANIFEST}: wrote the SHA-256 of 2 listed files'
        ) and said.splitlines()[-1].startswith('PASS'), said
        assert (
            am['files']['pkg/__init__.py'] == plugins.file_sha256(authored / 'pkg' / '__init__.py')
            and am['name'] == 'test-pack'
        ), am
        assert 'nothing was written' in pluginstall.write_hashes(authored)
        preview_home = work / 'preview_home'
        said = pluginstall.add(str(authored), fresh_config('base_preview'), work / 'cfg_preview.json', preview_home)
        assert (
            'Nothing is installed' in said and not preview_home.exists() and not (work / 'cfg_preview.json').exists()
        ), said
        # a list shown as text, not as Python's
        assert 'guides (guides/rag.md)' in said and "['" not in said, said
        return {'manifest_faults': 6, 'payload_faults': len(found), 'not_installed_named': 2}

    def registry_kinds_and_threads():
        from musiclib import effectscatalog, render, styles
        import vocabulary

        snap = plugins.snapshot_for(installed_config('reg'))
        assert snap.problems() == [], snap.problems()
        with plugins.activate(snap):
            assert (
                'test-pack:rag/stride' in styles.registry()['styles']
                and styles.registry()['styles']['test-pack:rag/stride']['family'] == 'test-pack:rag'
            )
            lims = styles.limits({'style': 'test-pack:rag/stride'})
            assert lims['pushes']['ask'] is False and lims['pushes']['set_by'] == 'test-pack:rag'
            found = vocabulary.shortlist('test-pack:rag/stride')
            assert [e['id'] for e in found['entries']] == ['test-pack:rag.progression.circle'] and found['gaps'] == [
                'a test gap'
            ]
            assert (
                effectscatalog.describe('test-pack:warm_cut')['sources'] == []
                and 'test-pack:warm_cut' in effectscatalog.tools()
            )
            rows, owner, _ = effectscatalog.treatments('test-pack:rag/stride', 'melody')
            assert (
                owner == 'test-pack:rag/stride'
                and rows[0]['tools'] == ['mix.eq', 'test-pack:warm_cut']
                and rows[0]['source'] in effectscatalog.catalog()['sources']
            )
            effectscatalog.search(role='melody', style='test-pack:rag/stride', seed=3)
            # the render's worker threads see the held snapshot (a context variable did not)
            with ThreadPoolExecutor(2) as pool:
                assert (
                    pool.submit(lambda: styles.parse({'primary': 'test-pack:rag/stride'})['primary']).result()
                    == 'test-pack:rag/stride'
                )
            p = example()
            t = copy.deepcopy(p['tracks'][2])
            t.update(id='reed', engine='synth', synth={'preset': 'test-pack:reed', 'glide_ms': 30})
            for k in ('program', 'bank'):
                t.pop(k, None)
            p['tracks'].append(t)
            p['style'] = 'test-pack:rag/stride'
            p['plugins'] = {'test-pack': snap.plugins['test-pack'].pin()}
            validate(p)
            played = plugins.resolve(p)
            reed = next(x for x in played['tracks'] if x['id'] == 'reed')
            assert reed['synth'] == {**REED, 'glide_ms': 30} and plugins.references(played) == {'test-pack': ['style']}
            # the authored project as written
            assert next(x for x in p['tracks'] if x['id'] == 'reed')['synth']['preset'] == 'test-pack:reed'
        # the raw key hashes the patch: another version of the pack with the same preset keys the part alike
        snap2 = plugins.snapshot_for(
            installed_config(
                'reg2', version='0.2.0', tweak=lambda d: d.update({'guides/rag.md': d['guides/rag.md'] + b'v2 added'})
            )
        )
        p2 = copy.deepcopy(p)
        p2['plugins'] = {'test-pack': snap2.plugins['test-pack'].pin()}
        with plugins.activate(snap2):
            validate(p2)
            reed2 = next(x for x in plugins.resolve(p2)['tracks'] if x['id'] == 'reed')
        clock = Clock(p)
        assert snap2.plugins['test-pack'].manifest_sha256 != snap.plugins['test-pack'].manifest_sha256
        assert render.synthesis_identity(p, clock, reed, {}, 'r') == render.synthesis_identity(
            p2, Clock(p2), reed2, {}, 'r'
        )
        assert plugins.current() is None and 'test-pack:rag/stride' not in styles.registry()['styles']
        return {'styles': 1, 'vocabulary': 1, 'presets': 1, 'tools': 2}

    def pins_declared_kept_checked():
        from musiclib.builder import Song

        snap = plugins.snapshot_for(installed_config('reg'))
        pin = snap.plugins['test-pack'].pin()
        p = example()
        p['style'] = 'test-pack:rag/stride'
        with plugins.activate(snap):
            rejects_with(plugins.PluginProblem, lambda: validate(p))
            try:
                validate(p)
            except plugins.PluginProblem as err:
                assert 'song.pin(' in str(err) and "'test-pack'" in str(err)
            p['plugins'] = {'test-pack': pin}
            validate(p)
            other = copy.deepcopy(p)
            other['plugins']['test-pack'] = {**pin, 'manifest_sha256': 'b' * 64}
            try:
                validate(other)
                raise AssertionError('another pin passed')
            except plugins.PluginProblem as err:
                assert 'never moved silently' in str(err)
        try:
            validate(p)  # no snapshot held, in play mode
            raise AssertionError('a pack style passed without a configuration')
        except plugins.PluginProblem as err:
            assert '--config' in str(err)
        with plugins.reading('data'):  # a finished render's project read for comparison: its pins are data
            validate(other)
        # a composition script declares its pins: two runs keep them; a reference with none fails and leaves song.json
        folder = work / 'pin_song'
        folder.mkdir(exist_ok=True)
        target = folder / 'song.json'
        for run in range(2):
            song = Song('Pinned', bars=4, tempo=100)
            song.section('a', 4, 'a section')
            song.project['style'] = 'test-pack:rag/stride'
            song.pin('test-pack', **pin)
            lead = song.part('lead', 'melody', engine='synth', synth={'preset': 'test-pack:reed'})
            lead.note(1, 1, 60, 1)
            song.save(target)
        saved = json.loads(target.read_text(encoding='utf-8'))
        assert saved['plugins'] == {'test-pack': pin} and saved['style'] == 'test-pack:rag/stride'
        song = Song('Pinned', bars=4, tempo=100)
        song.section('a', 4, 'a section')
        song.project['style'] = 'other-pack:x/y'
        try:
            song.save(target)
            raise AssertionError('an undeclared pin was saved')
        except plugins.PluginProblem as err:
            assert 'song.pin' in str(err)
        assert json.loads(target.read_text(encoding='utf-8')) == saved
        # with a configuration, the script's save resolves the pack and checks the pin against what is enabled
        song = Song('Pinned', bars=4, tempo=100, config=str(installed_config('reg')))
        song.section('a', 4, 'a section')
        song.project['style'] = 'test-pack:rag/stride'
        song.pin('test-pack', **{**pin, 'manifest_sha256': 'c' * 64})
        rejects_with(plugins.PluginProblem, lambda: song.save(folder / 'song_other.json'))
        # a project without a script is pinned into a new file (plugin pin); a folder's path never goes into the pin
        raw = example()
        raw['style'] = 'test-pack:rag/stride'
        save_json(work / 'unpinned.json', raw)
        pluginstall.pin(work / 'unpinned.json', 'test-pack', installed_config('reg'), work / 'pinned.json')
        written = json.loads((work / 'pinned.json').read_text(encoding='utf-8'))['plugins']
        assert written == {'test-pack': pin} and pin['source'] is None and pin['commit'] is None, written
        # every enabled one it names
        pluginstall.pin(work / 'unpinned.json', [], installed_config('reg'), work / 'pinned_all.json')
        assert json.loads((work / 'pinned_all.json').read_text(encoding='utf-8'))['plugins'] == {'test-pack': pin}
        return {'declared': 1, 'refused': 3, 'pinned_by_command': 1}

    def commands_write_new_configs():
        src = make_pack(work / 'pack_cmd')
        base = fresh_config('base_cmd')
        h = home() / 'cmd'
        text = pluginstall.add(str(src), base, work / 'cmd_preview.json', h, yes=False)
        assert (
            'Nothing is installed' in text
            and not (work / 'cmd_preview.json').exists()
            and not (h / 'test-pack@0.1.0').exists()
        )
        assert not any((h / '.staging').iterdir()) if (h / '.staging').exists() else True
        out1 = work / 'cmd_1.json'
        text = pluginstall.add(str(src), base, out1, h, yes=True)
        cfg1 = json.loads(out1.read_text(encoding='utf-8'))
        pinned_key = 'test-pack@0.1.0'
        assert (
            cfg1['plugins']['enabled'] == {'test-pack': pinned_key}
            and (h / '.receipts' / f'{pinned_key}.json').is_file()
        )
        # the input stays
        assert json.loads(base.read_text(encoding='utf-8')) == {'note': 'a selfcheck configuration with plugins only'}
        # a retry (an interrupted install) adopts the identical payload; another payload under the same version is refused
        pluginstall.add(str(src), base, work / 'cmd_2.json', h, yes=True)
        changed = make_pack(
            work / 'pack_cmd_changed', tweak=lambda d: d.update({'guides/rag.md': d['guides/rag.md'] + b'more\n'})
        )
        rejects_with(ValueError, lambda: pluginstall.add(str(changed), base, work / 'cmd_3.json', h, yes=True))
        listed = pluginstall.listing(out1)
        assert 'test-pack@0.1.0: enabled' in listed and "song.pin('test-pack'" in listed and 'guide:' in listed
        pluginstall.disable('test-pack', out1, work / 'cmd_off.json')
        assert json.loads((work / 'cmd_off.json').read_text(encoding='utf-8'))['plugins']['enabled'] == {}
        assert (
            'test-pack@0.1.0' in json.loads((work / 'cmd_off.json').read_text(encoding='utf-8'))['plugins']['installed']
        )
        pluginstall.enable('test-pack', work / 'cmd_off.json', work / 'cmd_on.json')
        # a file the user added beside the payload is left and named
        (h / 'test-pack@0.1.0' / 'notes.txt').write_text('mine', encoding='utf-8')
        text = pluginstall.remove('test-pack@0.1.0', work / 'cmd_on.json', work / 'cmd_removed.json')
        assert (
            'notes.txt' in text
            and not (h / 'test-pack@0.1.0' / 'styles.json').exists()
            and (h / 'test-pack@0.1.0' / 'notes.txt').exists()
        )
        assert json.loads((work / 'cmd_removed.json').read_text(encoding='utf-8'))['plugins'] == {
            'installed': {},
            'enabled': {},
        }
        # a plugin that runs code is installed off and enabled only with --code
        code = make_pack(work / 'pack_code', name='code-pack', runs_code=True)
        pluginstall.add(str(code), base, work / 'cmd_code.json', h, yes=True)
        assert json.loads((work / 'cmd_code.json').read_text(encoding='utf-8'))['plugins']['enabled'] == {}
        rejects_with(
            ValueError, lambda: pluginstall.enable('code-pack', work / 'cmd_code.json', work / 'cmd_code_on.json')
        )
        pluginstall.enable('code-pack', work / 'cmd_code.json', work / 'cmd_code_on.json', code=True)
        assert (
            json.loads((work / 'cmd_code_on.json').read_text(encoding='utf-8'))['plugins']['installed'][
                'code-pack@0.1.0'
            ]['code_opt_in']
            is True
        )
        # an archive's one top folder is stripped and only the listed files are taken
        import zipfile

        z = work / 'pack.zip'
        with zipfile.ZipFile(z, 'w') as w:
            for f in sorted(src.rglob('*')):
                if f.is_file():
                    w.write(f, 'repo-abc/' + f.relative_to(src).as_posix())
            w.writestr('repo-abc/README.md', 'not in the payload')
        staging = work / 'zip_staging'
        staging.mkdir(exist_ok=True)
        with zipfile.ZipFile(z) as zz:
            m, sha = pluginstall.assemble(zz, staging)
        assert not (staging / 'payload' / 'README.md').exists() and (staging / 'payload' / 'styles.json').is_file()
        # a full commit id only
        rejects_with(ValueError, lambda: pluginstall.add('https://github.com/a/b@main', base, work / 'cmd_bad.json', h))

        # a plugin that needs another: checked on its own entries whatever it needs (a typo was hidden behind the need), and
        # installed where the configuration enables what it needs, refused where it does not
        def dependent(data):
            d = json.loads(data['synth_presets.json'])
            d['entries'][0]['entry']['patch']['oscillators'][0]['wave'] = 'pulze'
            data['synth_presets.json'] = json.dumps(d).encode()

        dep = make_pack(work / 'pack_dep', name='dep-pack', tweak=dependent)
        mm = json.loads((dep / plugins.MANIFEST).read_text(encoding='utf-8'))
        mm['needs']['plugins'] = {'test-pack': '>=0.1'}
        (dep / plugins.MANIFEST).write_text(json.dumps(mm), encoding='utf-8')
        try:
            pluginstall.check(dep)
            raise AssertionError('a typo of a dependent plugin was hidden')
        except ValueError:
            pass
        clean = make_pack(work / 'pack_dep_clean', name='dep-clean')
        mc = json.loads((clean / plugins.MANIFEST).read_text(encoding='utf-8'))
        mc['needs']['plugins'] = {'test-pack': '>=0.1'}
        (clean / plugins.MANIFEST).write_text(json.dumps(mc), encoding='utf-8')
        rejects_with(ValueError, lambda: pluginstall.add(str(clean), base, work / 'cmd_dep_no.json', h, yes=True))
        # its preview said "the same command with --yes installs it" of what --yes then refuses: it says what is refused
        said = pluginstall.add(str(clean), base, work / 'cmd_dep_no.json', h)
        assert 'would be refused' in said and 'installs it' not in said and 'test-pack' in said, said
        pluginstall.add(str(src), base, work / 'cmd_dep_base.json', h / 'dep', yes=True)
        pluginstall.add(str(clean), work / 'cmd_dep_base.json', work / 'cmd_dep_yes.json', h / 'dep', yes=True)
        assert (
            json.loads((work / 'cmd_dep_yes.json').read_text(encoding='utf-8'))['plugins']['enabled']['dep-clean']
            == 'dep-clean@0.1.0'
        )
        # another manifest under an installed version is refused before anything is published
        other = make_pack(
            work / 'pack_cmd_other', tweak=lambda d: d.update({'guides/rag.md': d['guides/rag.md'] + b'other'})
        )
        h2 = home() / 'cmd_other'
        rejects_with(
            ValueError,
            lambda: pluginstall.add(str(other), work / 'cmd_dep_base.json', work / 'cmd_other.json', h2, yes=True),
        )
        assert not (h2 / 'test-pack@0.1.0').exists() and not (work / 'cmd_other.json').exists()
        return {'commands': 7, 'needs': 'checked against the configuration'}

    def core_alike_on_off_broken():
        from musiclib import render

        p = example()
        plain = validate(p)
        key = lambda: [render.synthesis_identity(p, Clock(p), t, {}, 'r') for t in p['tracks']]
        keys = key()
        snap = plugins.snapshot_for(installed_config('reg'))
        with plugins.activate(snap):
            assert validate(p) == plain and key() == keys
        broken_cfg = json.loads(installed_config('reg').read_text(encoding='utf-8'))
        for entry in broken_cfg['plugins']['installed'].values():
            entry['manifest_sha256'] = 'd' * 64
        broken = plugins.registry(broken_cfg)
        assert broken.problems() and not broken.usable('test-pack')
        with plugins.activate(broken):
            assert validate(p) == plain and key() == keys
        # export-midi writes what it wrote with MUSIC_SKILL_CONFIG set to a configuration (an environment-filled
        # --config changed it); the plain command and the set environment give the same bytes
        song = work / 'export_song.json'
        save_json(song, {**p, 'performance': {'version': 2}})
        outs = []
        for i, env in enumerate(({}, {'MUSIC_SKILL_CONFIG': str(installed_config('reg').resolve())})):
            out = work / f'export_{i}.mid'
            e = {**os.environ, **env}
            if not env:
                e.pop('MUSIC_SKILL_CONFIG', None)
            subprocess.run(
                [sys.executable, str(SCRIPTS / 'studio.py'), 'export-midi', str(song), '--output', str(out)],
                check=True,
                env=e,
                capture_output=True,
            )
            outs.append(out.read_bytes())
        assert outs[0] == outs[1]
        return {'core_projects': 1}

    def start_style_and_names():
        from musiclib import audition

        cfg = installed_config('reg')
        folder = work / 'start_pack'
        if not folder.exists():
            r = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS / 'studio.py'),
                    'start',
                    str(folder),
                    '--title',
                    'Rag Test',
                    '--section',
                    'a:4',
                    '--part',
                    'lead melody synth:test-pack:reed',
                    '--style',
                    'test-pack:rag/stride',
                    '--config',
                    str(cfg),
                ],
                capture_output=True,
                text=True,
            )
            assert r.returncode == 0, r.stderr
        script = (folder / 'compose.py').read_text(encoding='utf-8')
        assert "song.pin('test-pack', version='0.1.0'" in script and "style='test-pack:rag/stride'" in script
        first = json.loads((folder / 'song.json').read_text(encoding='utf-8'))
        assert set(first['plugins']) == {'test-pack'}
        r = subprocess.run([sys.executable, str(folder / 'compose.py')], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        assert json.loads((folder / 'song.json').read_text(encoding='utf-8'))['plugins'] == first['plugins']
        r = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / 'studio.py'),
                'validate',
                str(folder / 'song.json'),
                '--config',
                str(cfg),
                '--json',
            ],
            capture_output=True,
            text=True,
        )
        assert r.returncode == 0 and json.loads(r.stdout)['tracks'] == 1, r.stderr
        r = subprocess.run(
            [sys.executable, str(SCRIPTS / 'studio.py'), 'validate', str(folder / 'song.json')],
            capture_output=True,
            text=True,
            env={k: v for k, v in os.environ.items() if k != 'MUSIC_SKILL_CONFIG'},
        )
        doc = json.loads(r.stdout)  # one JSON document where a plugin cannot be used, and exit 2
        assert (
            r.returncode == 2
            and 'test-pack' in r.stderr
            and doc['valid'] is False
            and doc['plugin_problem']['plugin'] == 'test-pack'
        ), (r.stdout, r.stderr)
        r = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / 'studio.py'),
                'effects',
                '--role',
                'melody',
                '--style',
                'test-pack:rag/stride',
                '--config',
                str(cfg),
                '--json',
            ],
            capture_output=True,
            text=True,
        )
        assert r.returncode == 0 and 'test-pack:warm_cut' in r.stdout, r.stderr
        r = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / 'studio.py'),
                'vocabulary',
                '--style',
                'test-pack:rag',
                '--config',
                str(cfg),
                '--json',
            ],
            capture_output=True,
            text=True,
        )
        assert r.returncode == 0 and 'test-pack:rag.progression.circle' in r.stdout, r.stderr
        assert audition.label(('synth', 'test-pack:reed')).startswith(
            'synth_test-pack__reed-'
        ) and ':' not in audition.label(('synth', 'test-pack:reed'))

        # start names a vst3 or sfizz part as vst3:<name> / sfizz:<name>, only with the configuration that
        # names it, and a malformed or unknown one is refused (never looked up as a preset's words)
        def started(tag, part, *more):
            return subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS / 'studio.py'),
                    'start',
                    str(work / f'start_{tag}'),
                    '--title',
                    'V',
                    '--section',
                    'a:4',
                    '--part',
                    part,
                    *more,
                ],
                capture_output=True,
                text=True,
                env={k: v for k, v in os.environ.items() if k != 'MUSIC_SKILL_CONFIG'},
            )

        r = started('v3_nocfg', 'lead melody vst3:surge')
        assert r.returncode == 2 and 'give --config' in r.stderr, r.stderr
        r = started('v3_empty', 'lead melody vst3:', '--config', str(cfg))
        assert r.returncode == 2 and 'a vst3 part is vst3:<the name' in r.stderr, r.stderr
        r = started('v3_unknown', 'lead melody vst3:nosuch', '--config', str(cfg))
        assert (
            r.returncode == 2
            and 'names no such VST3 plugin' in r.stderr
            and not (work / 'start_v3_unknown' / 'compose.py').exists()
        ), r.stderr
        r = started('sfz_unknown', 'lead melody sfizz:nosuch', '--config', str(cfg))
        assert r.returncode == 2 and 'names no such SFZ instrument' in r.stderr, r.stderr
        return {'started': True, 'vst3_spellings_refused': 4}

    def expression_keys():
        from musiclib import expression

        p = example()
        try:
            expression.apply(copy.deepcopy(p), {'piano': {'timming_sd': 3}}, seed=1)
            raise AssertionError('a misspelt shaping value passed')
        except ValueError as e:
            assert "'timming_sd'" in str(e) and "'timing_sd'" in str(e), e
        rejects_with(ValueError, lambda: expression.apply(copy.deepcopy(p), {'piano': 5}))
        expression.apply(copy.deepcopy(p), {'piano': {'timing_sd': 3}, 'fx': None}, seed=1)
        return {'refused': 2}

    def code_runs_on_opt_in():
        from musiclib import coderun

        base = fresh_config('base_code')
        h = home() / 'code'
        src = make_code_pack(work / 'code_src')
        m = json.loads((src / plugins.MANIFEST).read_text(encoding='utf-8'))
        assert plugins.check_manifest(m) == []
        bad = copy.deepcopy(m)
        bad['provides']['commands']['write']['args'].append({'name': '--output', 'type': 'text'})
        assert any('the skill' in x for x in plugins.check_manifest(bad))  # a reserved option
        bad = copy.deepcopy(m)
        bad['provides']['commands']['write']['args'].append({'name': '--help', 'type': 'flag'})
        # --help is the skill's
        assert any('the skill' in x for x in plugins.check_manifest(bad))
        # the preview shows a command with its options, as plugin list does, not a dict
        said = pluginstall.add(str(src), base, work / 'code_preview.json', work / 'code_preview_home')
        assert '    command write: the write case' in said and '--word <text>' in said and "{'" not in said, said
        pluginstall.add(str(src), base, work / 'code_installed.json', h, yes=True)
        assert not (h / '.staging').exists()  # no empty staging folder after an install either
        cfg_off = work / 'code_installed.json'
        # not enabled
        rejects_with(ValueError, lambda: coderun.run('code-run', 'write', ['--output', str(work / 'job_off')], cfg_off))
        # a command's options from its manifest, before it is enabled too; nothing runs or is made
        helped = coderun.run('code-run', 'write', ['--help', '--output', str(work / 'job_help')], cfg_off)
        assert (
            '--word <text>' in helped
            and 'Nothing was run' in helped
            and 'plugin enable code-run --code' in helped
            and not (work / 'job_help').exists()
        ), helped
        listed_off = pluginstall.listing(cfg_off)
        assert (
            'command write: the write case' in listed_off
            and '--times <number>' in listed_off
            and f'folder: {(h / "code-run@0.1.0").absolute()}' in listed_off
        ), listed_off
        pluginstall.enable('code-run', cfg_off, work / 'code_on.json', code=True)
        cfg = work / 'code_on.json'
        text = coderun.run(
            'code-run', 'write', ['--word', 'there', '--times', '3', '--output', str(work / 'job_write')], cfg
        )
        assert 'ok' in text and (work / 'job_write' / 'hello.txt').read_text(encoding='utf-8') == 'hello there 3.0', (
            text
        )
        # its output, kept whole as it came
        assert 'writing hello' in (work / 'job_write' / 'log.txt').read_text(encoding='utf-8')
        # in UTF-8 whatever the code page
        assert '\u6210\u529f' in (work / 'job_write' / 'log.txt').read_text(encoding='utf-8')
        assert 'enabled to run its code' in pluginstall.listing(cfg)
        # the same version added again where it is enabled stays enabled with its opt-in, and says so
        said = pluginstall.add(str(src), cfg, work / 'code_readded.json', h, yes=True)
        row = next(
            r
            for r in json.loads(pluginstall.listing(work / 'code_readded.json', as_json=True))['plugins']
            if r['plugin'] == 'code-run@0.1.0'
        )
        assert 'stays enabled' in said and row['enabled'] and row['code_opt_in'], (said, row)
        assert 'ok' in coderun.run(
            'code-run', 'write', ['--output', str(work / 'job_readded')], work / 'code_readded.json'
        )
        job = json.loads((work / 'job_write' / 'job.json').read_text(encoding='utf-8'))
        # `args` as given, `values` as read
        assert (
            job['job'] == 1 and job['args'] == ['--word', 'there', '--times', '3'] and job['python'] == sys.executable
        ), job
        assert job['values'] == [['--word', 'there'], ['--times', 3.0]], job
        assert not list((h / 'code-run@0.1.0').rglob('__pycache__'))  # python -B: no bytecode in the payload
        rejects_with(
            ValueError,
            lambda: coderun.run('code-run', 'write', ['--times', 'many', '--output', str(work / 'job_bad_arg')], cfg),
        )
        rejects_with(
            ValueError,
            lambda: coderun.run('code-run', 'write', ['--colour', 'x', '--output', str(work / 'job_bad_opt')], cfg),
        )
        rejects_with(ValueError, lambda: coderun.run('code-run', 'escape', ['--output', str(work / 'job_escape')], cfg))
        # a result of another form, by its JSON types, is a failure
        rejects_with(
            ValueError, lambda: coderun.run('code-run', 'badshape', ['--output', str(work / 'job_badshape')], cfg)
        )
        rejects_with(
            ValueError, lambda: coderun.run('code-run', 'nofiles', ['--output', str(work / 'job_nofiles')], cfg)
        )
        # PEP 440's order for the installed packages: a pre-release of 2.0 does not meet >=2.0
        sat = coderun.package_satisfies
        assert sat('2.0.0rc1', '>=2.0') is False and sat('2.0.0', '>=2.0') and sat('2.0.dev3', '>=2.0') is False
        assert (
            sat('2.0.post1', '>=2.0')
            and not sat('2.0.post1', '<=2.0')
            and not sat('2.0.post1', '>2.0')
            and sat('2.0.1', '>2.0')
        )
        assert (
            not sat('2.0rc1', '<2.0')
            and sat('1.9.9', '<2.0')
            and sat('2.1.2+cpu', '==2.1.2')
            and sat('2.1.2', '>=1.26,<3')
        )
        assert sat('weird', '>=1') is None
        # ~/ as the user's home in the CLI's path options and the run's own, and a new job folder in the
        # working folder where no --output is given
        fake = work / 'fake_home'
        fake.mkdir()
        (fake / 'code_on.json').write_bytes(cfg.read_bytes())
        # the CLI writes its output in UTF-8 here and it is read so: a selfcheck run with -X utf8 read the CLI's code page as
        # UTF-8 and lost the whole of its stderr (on Windows)
        env = {
            **os.environ,
            'USERPROFILE': str(fake),
            'HOME': str(fake),
            'PYTHONDONTWRITEBYTECODE': '1',
            'PYTHONIOENCODING': 'utf-8',
        }
        env.pop('MUSIC_SKILL_CONFIG', None)
        cwd_jobs = work / 'cwd_jobs'
        cwd_jobs.mkdir()
        studio = [sys.executable, '-B', str(SCRIPTS / 'studio.py')]
        r = subprocess.run(
            studio
            + ['run', 'code-run', 'write', '--word', 'w', '--config', '~/code_on.json', '--output', '~/job_home'],
            capture_output=True,
            encoding='utf-8',
            env=env,
            cwd=str(cwd_jobs),
        )
        assert r.returncode == 0 and (fake / 'job_home' / 'hello.txt').is_file() and not (cwd_jobs / '~').exists(), (
            r.stderr
        )
        # shown as it runs, marked as the plugin's
        assert '  [code-run] writing hello' in r.stderr, r.stderr
        assert '  [code-run] \u6210\u529f' in r.stderr, r.stderr  # a line in Chinese, whole (CP950 read as UTF-8)
        r = subprocess.run(
            studio + ['run', 'code-run', 'write', '--word', 'x', '--config', '~/code_on.json'],
            capture_output=True,
            encoding='utf-8',
            env=env,
            cwd=str(cwd_jobs),
        )
        made = [p for p in cwd_jobs.iterdir() if p.name.startswith('run-code-run-write-')]
        assert r.returncode == 0 and len(made) == 1 and (made[0] / 'hello.txt').is_file(), (r.stderr, made)
        r = subprocess.run(
            studio
            + ['install', 'surge_xt', '--runtime', '~/rt', '--config', '~/code_on.json', '--output', '~/with.json'],
            capture_output=True,
            encoding='utf-8',
            env=env,
            cwd=str(cwd_jobs),
        )
        assert r.returncode == 0 and str(fake / 'rt') in r.stdout and not (cwd_jobs / '~').exists(), (
            r.stdout,
            r.stderr,
        )
        try:
            coderun.run('code-run', 'fail', ['--output', str(work / 'job_fail')], cfg)
            raise AssertionError('a failed job passed')
        except ValueError as e:
            assert 'it failed on purpose' in str(e) and (work / 'job_fail' / 'log.txt').exists()
        began = time.monotonic()
        rejects_with(
            ValueError,
            lambda: coderun.run('code-run', 'hang', ['--timeout', '4', '--output', str(work / 'job_hang')], cfg),
        )
        assert time.monotonic() - began < 30
        child = int((work / 'job_hang' / 'child.pid').read_text(encoding='utf-8'))
        for _ in range(50):
            if not _alive(child):
                break
            time.sleep(0.1)
        assert not _alive(child), "the plugin's child outlived the timeout"
        if os.name == 'nt':
            # the program runs only once it is in its job: with the job made 2 s late, the child it starts at once is
            # still in it and stopped with it (the job was made after the program had begun)
            real_job = coderun._windows_job

            def late_job(proc):
                time.sleep(2)
                return real_job(proc)

            coderun._windows_job = late_job
            try:
                rejects_with(
                    ValueError,
                    lambda: coderun.run(
                        'code-run', 'hang', ['--timeout', '4', '--output', str(work / 'job_hang_late')], cfg
                    ),
                )
            finally:
                coderun._windows_job = real_job
            late = int((work / 'job_hang_late' / 'child.pid').read_text(encoding='utf-8'))
            for _ in range(50):
                if not _alive(late):
                    break
                time.sleep(0.1)
            assert not _alive(late), 'a child the plugin started while its job was being made outlived the timeout'
        # a package the plugin needs and this Python lacks stops the run before anything runs
        need = make_code_pack(work / 'code_need', name='code-need', needs={'no-such-package-for-selfcheck': '>=1'})
        pluginstall.add(str(need), base, work / 'need_installed.json', h, yes=True)
        pluginstall.enable('code-need', work / 'need_installed.json', work / 'need_on.json', code=True)
        try:
            coderun.run('code-need', 'write', ['--output', str(work / 'job_need')], work / 'need_on.json')
            raise AssertionError('a missing package passed')
        except ValueError as e:
            assert 'no-such-package-for-selfcheck' in str(e) and not (work / 'job_need').exists()
        return {'commands_run': 9, 'tree_stopped': True, 'home_paths': True}

    def contract_says_what_it_wrote():
        from musiclib import contract, render as renderer
        from musiclib.compare import load as compare_load

        if not S.get('config'):
            raise AssertionError('needs a configuration')
        cfg, cache = S['config'], work / 'contract_cache'

        def made(name, project, draft):
            song = work / f'contract_{name}.json'
            save_json(song, project)
            out = work / f'contract_{name}'
            try:
                renderer.render(song, out, cfg, cache, draft=draft, quiet=('summary',))
            except ValueError:
                pass
            return out, contract.read(out)

        v1, r1 = made('v1_full', example(), False)
        assert (
            r1['contract'] == 1
            and r1['status'] == 'TECHNICAL_PASS_AUDITION_PENDING'
            and r1['files']['master.flac']
            and not r1['files']['effective.json']
        )
        receipts = json.loads((v1 / 'stem_receipts.json').read_text(encoding='utf-8'))
        assert all(chr(92) not in r['processed_stem'] for r in receipts) and all(
            r1['files'][r['processed_stem']] for r in receipts
        )
        assert all((v1 / Path(*n.split('/'))).is_file() == ok for n, ok in r1['files'].items())
        # what a passing render guarantees is listed as written, independently of the files (a missing
        # guarantee could agree with its own false flag)
        guaranteed = ('report.json', 'master.wav', 'preview.mp3', 'stem_receipts.json', 'project.json')
        assert all(r1['files'][n] for n in guaranteed) and all(
            r1['files'][f'stems/{t["id"]}.wav'] for t in example()['tracks']
        ), r1
        v2 = {**example(), 'performance': {'version': 2}}
        d2, r2 = made('v2_draft', v2, True)
        assert r2['status'] == 'DRAFT_PASS' and not r2['files']['master.flac'] and r2['files']['effective.json']
        assert all(r2['files'][n] for n in guaranteed) and all(
            r2['files'][f'stems/{t["id"]}.wav'] for t in v2['tracks']
        ), r2
        # a completed render that fails a delivery check: no `failed`, still a previous round and a reference
        loud = example()
        loud['clock']['tail_seconds'] = 1  # a pad whose 2 s release still sounds when the file ends
        pad = {
            'id': 'pad',
            'role': 'texture',
            'engine': 'synth',
            'synth': {'preset': 'warm_pad'},
            'notes': [{'id': f'pad_{k}', 'on': 12, 'duration': 4, 'pitch': p} for k, p in enumerate((48, 55, 64))],
            'performance': {'notes': {f'pad_{k}': {'velocity': 110} for k in range(3)}},
            'mix': {'level_dbfs': -14},
        }
        loud['tracks'].append(pad)
        f3, r3 = made('full_fail', loud, False)
        report = json.loads((f3 / 'report.json').read_text(encoding='utf-8'))
        assert r3['status'] == 'FAIL' and not r3['interrupted'] and 'failed' not in report and r3['failed_checks'], r3
        assert renderer.stopped(f3) is None and r3['files']['master.flac'] and all(r3['files'][n] for n in guaranteed)
        compare_load(f3)
        # a strict draft that fails its tail check: no `failed`, its draft's files, no FLAC
        save_json(work / 'contract_strict.json', loud)
        try:
            renderer.render(
                work / 'contract_strict.json',
                work / 'contract_strict',
                cfg,
                cache,
                draft=True,
                tail_fails=True,
                quiet=('summary',),
            )
        except ValueError:
            pass
        r7 = contract.read(work / 'contract_strict')
        assert (
            r7['status'] == 'FAIL' and not r7['interrupted'] and r7['failed_checks'] and not r7['files']['master.flac']
        ), r7
        assert all(r7['files'][n] for n in guaranteed), r7
        # an interrupted render: `failed` and only what its completed stages wrote
        real = renderer.synthesis_identity

        def broken(*a, **k):
            raise ValueError('a stop for the contract check')

        renderer.synthesis_identity = broken
        try:
            f4, r4 = made('stopped', example(), False)
        finally:
            renderer.synthesis_identity = real
        assert (
            r4['interrupted'] and r4['contract'] == 1 and r4['files']['project.json'] and not r4['files']['master.wav']
        ), r4
        # every part named, written or not
        assert {f'stems/{t["id"]}.wav' for t in example()['tracks']} <= set(r4['files']), r4
        # a resume of the render that failed its check, stopped before any part: the earlier run's master,
        # stems and receipts lie in the folder still, and its report names none of them as written
        renderer.synthesis_identity = broken
        try:
            try:
                renderer.render(work / 'contract_full_fail.json', f3, cfg, cache, resume=True, quiet=('summary',))
            except ValueError:
                pass
        finally:
            renderer.synthesis_identity = real
        r6 = contract.read(f3)
        assert (
            r6['interrupted']
            and r6['files']['project.json']
            and (f3 / 'master.wav').is_file()
            and (f3 / 'master.flac').is_file()
        ), r6
        assert not any(r6['files'][n] for n in ('master.wav', 'master.flac', 'preview.mp3', 'stem_receipts.json')), r6
        stems6 = {k: v for k, v in r6['files'].items() if k.startswith('stems/')}
        assert set(stems6) == {f'stems/{t["id"]}.wav' for t in loud['tracks']} and not any(stems6.values()), r6
        # a report of a contract version this skill does not read, or a map that is not one, is refused; the readers
        # honour a false flag
        from musiclib import analysis

        odd = work / 'contract_odd'
        odd.mkdir()
        for name in ('master.wav', 'project.json', 'stem_receipts.json'):
            (odd / name).write_bytes((v1 / name).read_bytes())
        full = json.loads((v1 / 'report.json').read_text(encoding='utf-8'))
        for change, refused in (
            ({'outputs_contract': 2}, contract.read),
            ({'outputs': {**full['outputs'], 'master.wav': 'false'}}, contract.read),
            ({'outputs': {**full['outputs'], 'master.wav': False}}, compare_load),
            ({'outputs': {**full['outputs'], 'master.wav': False}}, lambda f: analysis.load_reference(str(f))),
        ):
            (odd / 'report.json').write_text(json.dumps({**full, **change}), encoding='utf-8')
            try:
                refused(odd)
            except ValueError:
                pass
            else:
                raise AssertionError(f'a report with {change} was read')
        # a report from before the contract is read by the files present
        old = json.loads((d2 / 'report.json').read_text(encoding='utf-8'))
        old.pop('outputs_contract')
        old.pop('outputs')
        legacy = work / 'contract_legacy'
        legacy.mkdir()
        for name in ('report.json', 'master.wav', 'project.json'):
            (legacy / name).write_bytes(json.dumps(old).encode() if name == 'report.json' else (d2 / name).read_bytes())
        r5 = contract.read(legacy)
        assert r5['contract'] is None and r5['files']['master.wav'] and not r5['files']['preview.mp3']
        return {'kinds': 7, 'failed_checks': r3['failed_checks'], 'refused_reports': 4}

    def sfizz_s3_fixture():
        """The fixture of regions (a key switch, a two-step sequence, a release region, each sample a tone of its own):
        its registration, and the synthesis MIDI's events; with a configuration naming the real sfizz_render, each
        note's tone read from the take."""
        import numpy as np
        from musiclib import midi, sfizz, render as renderer
        from musiclib.audio import absolute_paths, load_config, read_wav

        lib = make_s3_fixture(work / 's3_lib')
        entry = sfizz.register(lib, 'Programs/s3.sfz', 'CC0-1.0', 'selfcheck')
        # review asks no range question
        assert sfizz.has_control(entry) and set(entry['samples']) == {f'Samples/{n}.wav' for n in S3_TONES}, entry
        p, expected = s3_project()
        validate(p)
        t = p['tracks'][0]
        midi.write(p, work / 's3.mid', [t], single_stem=True, render=True)
        notes = sorted(
            (n['tick'], n['end_tick'], n['pitch'])
            for tr in midi.read_own(work / 's3.mid')['tracks']
            for n in tr['notes']
        )
        tpq = midi.read_own(work / 's3.mid')['division']
        want = [
            (round(on * tpq), round((on + d) * tpq), k)
            for on, d, k in sorted((n['on'], n['duration'], n['pitch']) for n in t['notes'])
        ]
        assert notes == want, (notes, want)  # each note's onset, its note-off (where the release region sounds) and key
        cfg = load_config(S['config']) if S.get('config') else {}

        def native(cfg_file, tag):
            """The fixture played by the sfizz_render `cfg_file` names: the tone of each note read from its take, an
            assertion failing at the first wrong one."""
            raw = json.loads(Path(cfg_file).read_text(encoding='utf-8'))
            raw = absolute_paths(raw, Path(cfg_file).resolve().parent, cfg_file)
            raw.setdefault('sfz_instruments', {})['s3'] = entry
            save_json(work / f's3_cfg_{tag}.json', raw)
            save_json(work / f's3_song_{tag}.json', p)
            renderer.render(
                work / f's3_song_{tag}.json',
                work / f's3_render_{tag}',
                work / f's3_cfg_{tag}.json',
                work / f's3_cache_{tag}',
                draft=True,
                quiet=('summary',),
            )
            receipt = json.loads((work / f's3_render_{tag}' / 'stem_receipts.json').read_text(encoding='utf-8'))[0]
            x = np.asarray(
                read_wav(work / f's3_cache_{tag}' / receipt['cache_key'] / 'raw.wav')[0], dtype=np.float64
            ).mean(axis=1)
            clock, heard = Clock(p), []
            for beat, tone in expected:
                a = int((clock.seconds(beat) + 0.06) * 48000)
                w = x[a : a + 9600] * np.hanning(9600)
                f = np.fft.rfftfreq(9600, 1 / 48000)[int(np.argmax(np.abs(np.fft.rfft(w))))]
                heard.append((tone, round(float(f), 1)))
                assert abs(f - S3_TONES[tone]) <= S3_TONES[tone] * 0.03, ('wrong tone', tone, f, heard)
            return heard

        if s3_plays_natively(cfg.get('sfizz')):
            return {
                'native': 'the switch selected, the sequence alternated and the release sounded',
                'tones': native(S['config'], 'real'),
            }
        if S.get('config'):
            # a program registered as add-tool writes it (no version given) is played (one was taken for none):
            # the stand-in, which plays each note at its key's pitch, enters the playback and fails at the first tone
            prog = make_stand_in(work / 's3_stand_in')
            r = subprocess.run(
                [
                    sys.executable,
                    '-B',
                    str(SCRIPTS / 'studio.py'),
                    'add-tool',
                    'sfizz',
                    '--path',
                    str(prog),
                    '--config',
                    str(S['config']),
                    '--output',
                    str(work / 's3_tool.json'),
                ],
                capture_output=True,
                text=True,
            )
            assert r.returncode == 0, r.stderr
            registered = json.loads((work / 's3_tool.json').read_text(encoding='utf-8'))['sfizz']
            assert registered.get('version') == '' and s3_plays_natively(registered), registered
            try:
                native(work / 's3_tool.json', 'stand_in')
                raise AssertionError("the stand-in played the fixture's own tones")
            except AssertionError as e:
                assert 'wrong tone' in str(e) and "'sw2'" in str(e), e
        return {
            'native': 'not run: the configuration names no sfizz_render',
            'notes': len(notes),
            'playback_entered_for_a_registration': bool(S.get('config')),
        }

    def sfizz_engine_with_a_stand_in():
        from musiclib import audition, sfizz, render as renderer
        from musiclib.audio import load_config

        if not S.get('config'):
            raise AssertionError('needs a configuration')
        lib = make_sfz_library(work / 'sfz_lib')
        entry = sfizz.register(lib, 'Programs/main.sfz', 'CC0-1.0', 'selfcheck')
        assert set(entry['texts']) == {'Programs/main.sfz', 'Programs/group.inc'} and set(entry['samples']) == {
            'Samples/tone.wav'
        }, entry
        assert entry['keys'] == [48, 72] and not sfizz.has_control(entry)
        switched = sfizz.register(
            make_sfz_library(work / 'sfz_lib_sw', extra='<region> sample=../Samples/tone.wav key=24 sw_last=24\n'),
            'Programs/main.sfz',
            'CC0-1.0',
            'selfcheck',
        )
        assert sfizz.has_control(switched), switched['not_used']  # a key switch the reading ignores: no range question
        prog = make_stand_in(work / 'sfizz_stand_in')
        cfg = json.loads(Path(S['config']).read_text(encoding='utf-8'))
        from musiclib.audio import absolute_paths

        cfg = absolute_paths(cfg, Path(S['config']).resolve().parent, S['config'])
        from musiclib.model import file_hash

        cfg['sfizz'] = {
            'path': str(prog),
            'sha256': file_hash(prog),
            'version': 'stand-in',
            'license': 'MIT',
            'source': 'selfcheck',
        }
        cfg['sfz_instruments'] = {
            'tone': entry,
            'switched': switched,
            'nan': sfizz.register(
                make_sfz_library(work / 'sfz_lib_nan', name='nan.sfz'), 'Programs/nan.sfz', 'CC0-1.0', 'selfcheck'
            ),
        }
        cfg_path = work / 'cfg_sfizz.json'
        save_json(cfg_path, cfg)
        p = example()
        lead = next(x for x in p['tracks'] if x['id'] == 'lead')
        for k in ('program', 'bank'):
            lead.pop(k, None)
        lead.update(engine='sfizz', sfizz={'instrument': 'tone'})
        validate(p)
        bad = copy.deepcopy(p)
        next(x for x in bad['tracks'] if x['id'] == 'piano')['sfizz'] = {'instrument': 'tone'}
        rejects_with(ValueError, lambda: validate(bad))  # the object belongs to its engine
        song = work / 'sfizz_song.json'
        save_json(song, p)
        # a registered instrument is found by instruments; configured validate warns of an unregistered name and review
        # names it as one that cannot render; review counts the notes no region plays, and none of a part whose
        # instrument chooses its regions by an opcode the reading leaves unread
        from musiclib import instruments
        from musiclib.review import review

        found = instruments.search(cfg_path, ['tone'])
        assert [r['instrument'] for r in found['sfz']] == ['tone'] and found['sfz'][0]['keys_midi'] == [48, 72], found[
            'sfz'
        ]
        assert found['sfz'][0]['audition'] == 'sfizz:tone' and 'SFZ instrument tone' in instruments.summary(found)
        assert entry['key_ranges'] == [[48, 72]] and not found['sfz'][0]['keys_uncertain']
        studio = [sys.executable, '-B', str(SCRIPTS / 'studio.py')]
        unreg = copy.deepcopy(p)
        next(x for x in unreg['tracks'] if x['id'] == 'lead')['sfizz'] = {'instrument': 'not_registered'}
        save_json(work / 'sfizz_unreg.json', unreg)
        r = subprocess.run(
            studio + ['validate', str(work / 'sfizz_unreg.json'), '--config', str(cfg_path)],
            capture_output=True,
            text=True,
        )
        assert r.returncode == 0 and any('not_registered' in w for w in json.loads(r.stdout)['warnings']), (
            r.stdout + r.stderr
        )
        r = subprocess.run(studio + ['validate', str(song), '--config', str(cfg_path)], capture_output=True, text=True)
        assert r.returncode == 0 and json.loads(r.stdout)['warnings'] == [], r.stdout + r.stderr
        loaded = load_config(cfg_path)
        assert any('not_registered' in m for m in review(unreg, work / 'sfizz_review_unreg', loaded)['cannot_render'])
        low = copy.deepcopy(p)
        lt = next(x for x in low['tracks'] if x['id'] == 'lead')
        lt['notes'].append({'id': 'lead_low', 'on': 0, 'duration': 1, 'pitch': 24})
        lt['performance']['notes']['lead_low'] = {'velocity': 80}
        expected = sum(1 for n in lt['notes'] if not 48 <= n['pitch'] <= 72)
        reviewed = review(low, work / 'sfizz_review_low', loaded)
        mine = [x for x in reviewed['transposed_samples']['outside_preset'] if x.get('sfz')]
        assert len(mine) == min(expected, 40) and expected >= 1 and reviewed['cannot_render'] == [], (
            expected,
            mine,
            reviewed['cannot_render'],
        )
        assert any(q['id'] == 'outside_keys' and 'SFZ instrument' in q['text'] for q in reviewed['questions']), (
            reviewed['questions']
        )
        lt['sfizz'] = {'instrument': 'switched'}
        reviewed = review(low, work / 'sfizz_review_switched', loaded)
        assert not [x for x in reviewed['transposed_samples']['outside_preset'] if x.get('sfz')], reviewed[
            'transposed_samples'
        ]
        cache = work / 'sfizz_cache'
        renderer.render(song, work / 'sfizz_r1', cfg_path, cache, draft=True, quiet=('summary',))
        r1 = {r['track']: r for r in json.loads((work / 'sfizz_r1' / 'stem_receipts.json').read_text(encoding='utf-8'))}
        renderer.render(song, work / 'sfizz_r2', cfg_path, cache, draft=True, quiet=('summary',))
        r2 = {r['track']: r for r in json.loads((work / 'sfizz_r2' / 'stem_receipts.json').read_text(encoding='utf-8'))}
        assert r2['lead']['cache_hit'] and r2['lead']['raw_sha256'] == r1['lead']['raw_sha256']
        # an included file changed under the same main file stops the part, named (a key moved 60 to 72)
        (lib / 'Programs' / 'group.inc').write_text('<group> ampeg_release=0.9\n', encoding='utf-8')
        try:
            renderer.render(song, work / 'sfizz_r3', cfg_path, cache, draft=True, quiet=('summary',))
            raise AssertionError('a changed include passed')
        except ValueError as e:
            assert 'group.inc changed' in str(e) and 'add-sfz --replace --name tone' in str(e), e
        # the command it names registers the instrument again under the same name, into a new configuration that keeps
        # the rest; without --replace the name is refused
        again = studio + [
            'add-sfz',
            '--config',
            str(cfg_path),
            '--root',
            str(lib),
            '--main',
            'Programs/main.sfz',
            '--name',
            'tone',
            '--license',
            'CC0-1.0',
            '--source',
            'selfcheck',
        ]
        r = subprocess.run(again + ['--output', str(work / 'cfg_sfizz_refused.json')], capture_output=True, text=True)
        assert r.returncode == 2 and '--replace' in r.stderr and not (work / 'cfg_sfizz_refused.json').exists(), (
            r.stderr
        )
        r = subprocess.run(
            again + ['--replace', '--output', str(work / 'cfg_sfizz_replaced.json')], capture_output=True, text=True
        )
        assert r.returncode == 0, r.stderr
        replaced = json.loads((work / 'cfg_sfizz_replaced.json').read_text(encoding='utf-8'))['sfz_instruments']
        assert replaced['tone']['digest'] != entry['digest'] and replaced['nan'] == json.loads(
            json.dumps(cfg['sfz_instruments']['nan'])
        )
        assert sfizz.verify(replaced['tone'], 'tone') == replaced['tone']['digest']
        (lib / 'Programs' / 'group.inc').write_text('<group> ampeg_release=0.3\n', encoding='utf-8')
        # a take with a sample that is not finite publishes nothing
        nan = copy.deepcopy(p)
        next(x for x in nan['tracks'] if x['id'] == 'lead')['sfizz'] = {'instrument': 'nan'}
        save_json(work / 'sfizz_nan.json', nan)
        try:
            renderer.render(work / 'sfizz_nan.json', work / 'sfizz_r4', cfg_path, cache, draft=True, quiet=('summary',))
            raise AssertionError('a non-finite take passed')
        except ValueError as e:
            assert 'not finite' in str(e), e
        # the take is checked before it is kept: its format, its frames against the part's last
        # note, finite samples, not silent where notes play; a 16-bit take, as sfizz_render writes it, is read to scale,
        # and one at full scale (cut off) is refused; a take that failed leaves nothing in the cache, so the next render
        # runs the program again, and the take follows the score
        import numpy as np

        ok_info, good = {'format': 3, 'bits': 32, 'channels': 2}, np.full((4800, 2), 0.1, dtype=np.float32)
        tp = sfizz.take_problem
        assert tp(ok_info, good, 4800, True) is None and tp(ok_info, np.zeros((4800, 2), np.float32), 0, False) is None
        pcm_info = {'format': 1, 'bits': 16, 'channels': 2}
        assert tp(pcm_info, good, 4800, True) is None and 'float32' in tp(
            {**ok_info, 'channels': 1}, good[:, :1], 4800, True
        )
        assert 'full scale' in tp(pcm_info, np.full((4800, 2), 32767 / 32768, np.float32), 4800, True)
        assert 'full scale' in tp(pcm_info, np.full((4800, 2), -1.0, np.float32), 4800, True)
        # a float take holds louder: not cut off
        assert tp(ok_info, np.full((4800, 2), 1.0, np.float32), 4800, True) is None
        assert 'float32' in tp({'format': 1, 'bits': 8, 'channels': 2}, good, 4800, True)
        assert 'no frames' in tp(ok_info, good[:0], 0, True) and 'stopped early' in tp(ok_info, good[:2400], 4800, True)
        assert 'silent' in tp(ok_info, np.zeros((4800, 2), np.float32), 4800, True)
        nan_take = good.copy()
        nan_take[5, 0] = np.nan
        assert 'not finite' in tp(ok_info, nan_take, 4800, True)
        faults = {
            **cfg,
            'sfz_instruments': {
                **cfg['sfz_instruments'],
                **{
                    k: sfizz.register(
                        make_sfz_library(work / f'sfz_lib_{k}', name=f'{k}.sfz'),
                        f'Programs/{k}.sfz',
                        'CC0-1.0',
                        'selfcheck',
                    )
                    for k in ('pcm16', 'loud', 'flaky')
                },
            },
        }
        save_json(work / 'cfg_sfizz_faults.json', faults)
        pcm = copy.deepcopy(p)
        next(x for x in pcm['tracks'] if x['id'] == 'lead')['sfizz'] = {'instrument': 'pcm16'}
        save_json(work / 'sfizz_pcm16.json', pcm)
        renderer.render(
            work / 'sfizz_pcm16.json',
            work / 'sfizz_r5',
            work / 'cfg_sfizz_faults.json',
            cache,
            draft=True,
            quiet=('summary',),
        )
        r5 = {r['track']: r for r in json.loads((work / 'sfizz_r5' / 'stem_receipts.json').read_text(encoding='utf-8'))}
        from musiclib.audio import read_wav

        as_float = np.asarray(read_wav(cache / r1['lead']['cache_key'] / 'raw.wav')[0], dtype=np.float64)
        as_pcm = np.asarray(read_wav(cache / r5['lead']['cache_key'] / 'raw.wav')[0], dtype=np.float64)
        assert as_pcm.shape == as_float.shape and float(np.max(np.abs(as_pcm - as_float))) < 1e-4, float(
            np.max(np.abs(as_pcm - as_float))
        )
        loud = copy.deepcopy(p)
        next(x for x in loud['tracks'] if x['id'] == 'lead')['sfizz'] = {'instrument': 'loud'}
        save_json(work / 'sfizz_loud.json', loud)
        try:
            renderer.render(
                work / 'sfizz_loud.json',
                work / 'sfizz_r5b',
                work / 'cfg_sfizz_faults.json',
                cache,
                draft=True,
                quiet=('summary',),
            )
            raise AssertionError('a 16-bit take cut off at full scale passed')
        except ValueError as e:
            assert 'full scale' in str(e) and 'runs it again' in str(e), e
        flaky = copy.deepcopy(p)
        ft = next(x for x in flaky['tracks'] if x['id'] == 'lead')
        ft['sfizz'] = {'instrument': 'flaky'}
        for n in ft['notes']:
            n['pitch'] += 2  # another score: another take
        save_json(work / 'sfizz_flaky.json', flaky)
        try:
            renderer.render(
                work / 'sfizz_flaky.json',
                work / 'sfizz_r6',
                work / 'cfg_sfizz_faults.json',
                cache,
                draft=True,
                quiet=('summary',),
            )
            raise AssertionError('an empty take passed')
        except ValueError as e:
            assert 'no frames' in str(e) and 'runs it again' in str(e), e
        renderer.render(
            work / 'sfizz_flaky.json',
            work / 'sfizz_r7',
            work / 'cfg_sfizz_faults.json',
            cache,
            draft=True,
            quiet=('summary',),
        )
        r7 = {r['track']: r for r in json.loads((work / 'sfizz_r7' / 'stem_receipts.json').read_text(encoding='utf-8'))}
        assert not r7['lead']['cache_hit'] and r7['lead']['raw_sha256'] != r1['lead']['raw_sha256'], (
            r7['lead'],
            r1['lead'],
        )
        assert audition.parse_sound('sfizz:tone') == ('sfizz', 'tone')
        # a changed program is refused
        rejects_with(ValueError, lambda: sfizz.program({'sfizz': {'path': str(prog), 'sha256': '0' * 64}}))
        # and one replaced in place (an update) stops a part whose take is in the cache too: the old program made that take
        had = prog.read_bytes()
        prog.write_bytes(had + b'\n')
        try:
            renderer.render(song, work / 'sfizz_r8', cfg_path, cache, draft=True, quiet=('summary',))
            raise AssertionError('a take the replaced sfizz_render had made was used')
        except ValueError as e:
            assert 'changed since it was configured' in str(e), e
        finally:
            prog.write_bytes(had)
        return {
            'raw_reused': True,
            'include_change_stopped': True,
            'registered_again': True,
            'outside_notes': expected,
            'failed_take_run_again': True,
        }

    def vst3_check_reads_pitch_and_bend_range():
        """vst3 check's pitch at three keys and its bend range, read on tones of known pitch; the probe that
        plays them; and review's questions from a profile that holds them."""
        import numpy as np
        from musiclib import vst3check as v
        from musiclib.review import review

        rate = 48000
        freq = lambda key: 440.0 * 2 ** ((key - 69) / 12)

        def saw(f, secs):
            t = np.arange(int(secs * rate)) / rate
            return 0.2 * sum(np.sin(2 * np.pi * f * k * t) / k for k in range(1, 30) if f * k < 20000)

        # the two readings: at the key, an octave over (no power on the key's odd harmonics), an octave under (power on the
        # odd harmonics of the octave below); all six playings must agree, a missing one is no evidence
        at = [v.pitch_reading(saw(freq(k), 1.2), rate, 0.3, 1.0, k) for k in (48, 60, 72) for _ in range(2)]
        over = [v.pitch_reading(saw(freq(k + 12), 1.2), rate, 0.3, 1.0, k) for k in (48, 60, 72) for _ in range(2)]
        under = [v.pitch_reading(saw(freq(k - 12), 1.2), rate, 0.3, 1.0, k) for k in (48, 60, 72) for _ in range(2)]
        assert (
            v.octave_of(at, 6) == 'at pitch' and v.octave_of(over, 6) == 'over' and v.octave_of(under, 6) == 'under'
        ), (at, over, under)
        assert all(r['odd'] < v.OCTAVE_ODD for r in over) and all(r['odd_under'] >= v.OCTAVE_ODD for r in under)
        assert v.octave_of(over[:5] + at[:1], 6) == 'unclear' and v.octave_of(over[:5], 6) == 'insufficient evidence'
        assert v.octave_of(over[:5] + [None], 6) == 'insufficient evidence'
        assert v.pitch_reading(np.zeros(rate * 2), rate, 0.3, 1.0, 60) is None  # silence: no reading
        # the bend range: the note bent at BEND_AT against the same note alone, read at the same time into each, by the
        # spectrum's shift and the summation; a pitch that moves through the note by itself (a pitch envelope) moves both

        def glide(f, secs, rise):  # a saw whose pitch rises `rise` semitones over the note
            t = np.arange(int(secs * rate)) / rate
            ph = 2 * np.pi * np.cumsum(f * 2 ** (rise * t / secs / 12)) / rate
            return 0.2 * sum(np.sin(k * ph) / k for k in range(1, 30) if f * k * 2 ** (rise / 12) < 20000)

        def pair(key, st, rise=0.0):
            alone = np.concatenate([glide(freq(key), v.BEND_NOTE, rise), np.zeros(rate)])
            bent = alone.copy()
            cut = int(v.BEND_AT * rate)
            bent[cut : cut + int((v.BEND_NOTE - v.BEND_AT) * rate)] = glide(
                freq(key) * 2 ** (st / 12), v.BEND_NOTE, rise
            )[cut : cut + int((v.BEND_NOTE - v.BEND_AT) * rate)]
            return np.concatenate([alone, bent]), len(alone) / rate

        for st, rise in ((0, 0.0), (2, 0.0), (12, 0.0), (24, 0.0), (2, 12.0)):
            mono, second = pair(48, st, rise)
            got = v.bend_reading(mono, rate, 0.0, second, 48)
            assert v.bend_range_of([got, got]) == {'state': 'measured', 'semitones': st, 'readings': [got, got]}, (
                st,
                rise,
                got,
            )
        for st in (2, 7, 24):  # the wheel down, read the other way (an upward range had been read for a downward bend)
            mono, second = pair(60, -st)
            got = v.bend_reading(mono, rate, 0.0, second, 60, down=True)
            assert v.bend_range_of([got, got], down=True) == {
                'state': 'measured',
                'semitones': st,
                'readings': [got, got],
            }, (st, got)
            assert v.bend_range_of([got, got])['state'] == 'unclear'  # a fall read as a range up is no evidence
        m2, s2 = pair(48, 2)
        m12, s12 = pair(48, 12)
        assert (
            v.bend_range_of([v.bend_reading(m2, rate, 0.0, s2, 48), v.bend_reading(m12, rate, 0.0, s12, 48)])['state']
            == 'unclear'
        )
        assert v.bend_range_of([None, None])['state'] == 'insufficient evidence'
        # the probe: one bend note at C3, the wheel fully up at BEND_AT and back at its centre after the release; three keys
        p = example()
        t = next(x for x in p['tracks'] if x['id'] == 'piano')
        notes, seconds, _ = v.instrument_probe(t)
        own = sorted({int(n['pitch']) for n in t['notes']})
        kinds = {k: [n for n in notes if n[4] == k] for k in ('bend_control', 'bend_up', 'bend_down', 'pitch')}
        assert [len(kinds[k]) for k in ('bend_control', 'bend_up', 'bend_down')] == [1, 1, 1], kinds
        key = kinds['bend_control'][0][2]
        assert key == max(53, min(80, own[len(own) // 2])) and all(
            kinds[k][0][2] == key for k in ('bend_up', 'bend_down')
        )
        assert seconds > kinds['bend_down'][0][0] + v.BEND_NOTE + 1.0
        wheel = [(h, at_) for h, at_ in v.events_of(notes) if bytes.fromhex(h)[0] >> 4 == 14]
        up0, dn0 = kinds['bend_up'][0][0], kinds['bend_down'][0][0]
        assert wheel == [
            ('e07f7f', up0 + v.BEND_AT),
            ('e00040', up0 + v.BEND_NOTE + 1.0),
            ('e00000', dn0 + v.BEND_AT),
            ('e00040', dn0 + v.BEND_NOTE + 1.0),
        ], wheel
        assert (
            v.pitch_keys(notes) == sorted({own[0], own[len(own) // 2], own[-1]})
            and [n[4] for n in notes].count('again') == 1
        )
        # the keys and the wheel a part's messages use: a centre message moves nothing
        on = lambda at, k: [bytes([0x90, k, 80]).hex(), at]
        off = lambda at, k: [bytes([0x80, k, 0]).hex(), at]
        wh = lambda at, value: [bytes([0xE0, value & 127, value >> 7]).hex(), at]
        assert v.wheel_use([on(0, 60), wh(0.1, 8192), off(0.5, 60), wh(0.6, 8192)]) == {
            'keys': [60],
            'up': [],
            'down': [],
        }
        assert v.wheel_use(
            [on(0, 60), wh(0.2, 10240), on(0.3, 64), wh(0.4, 6144), off(0.5, 60), wh(0.6, 8192), on(0.7, 67)]
        ) == {'keys': [60, 64, 67], 'up': [60, 64], 'down': [60, 64]}
        # review asks of a sound read an octave off, and of a part that bends where the plugin's range is not its own
        state, binary = 'c' * 64, 'a' * 64
        cfg = {
            'vst3': {'known': {'path': 'x.vst3', 'executable_sha256': binary}},
            'pedalboard': {'sha256': 'b' * 64},
            'vst3_profiles': str(work / 'pb_profiles'),
        }
        (work / 'pb_profiles').mkdir(exist_ok=True)
        ident = v.identity(cfg, 'known', state, None)
        p['tracks'] = [t]
        for k in ('program', 'bank'):
            t.pop(k, None)
        t.update(engine='vst3', vst3={'plugin': 'known', 'state': state})
        bends = copy.deepcopy(p)
        bends['tracks'][0]['performance']['bend'] = [[0, 0], [1, 1], [2, 0]]
        asked = lambda song, tag: [
            q['id'] for q in review(song, work / f'pb_{tag}', cfg)['questions'] if q['id'].startswith('vst3')
        ]
        lower = copy.deepcopy(p)
        for n in lower['tracks'][0]['notes']:
            n['pitch'] -= 12  # below the keys tried: unknown there (a keyboard split)
        falls = copy.deepcopy(p)
        falls['tracks'][0]['performance']['bend'] = [[0, 0], [1, -1], [2, 0]]
        flat = copy.deepcopy(p)
        flat['tracks'][0]['performance']['bend'] = [[0, 0], [2, 0]]
        two = copy.deepcopy(bends)
        two['tracks'][0]['performance']['bend_range'] = 12
        # each song's performance as the render plays it, measured into the profile: review asks only of a part as it was
        # measured (an octave read at one part's keys was asked of the sound reused between them, across a split)
        (work / 'pb_events').mkdir(exist_ok=True)
        played = {
            name: v.performed(song, 'piano', cfg, work / 'pb_events')
            for name, song in (
                ('p', p),
                ('bends', bends),
                ('lower', lower),
                ('falls', falls),
                ('flat', flat),
                ('two', two),
            )
        }
        bent_up = v.wheel_use(played['bends'][1])['up']
        assert bent_up, 'the bends song bends up'
        tried = sorted({own[0], own[len(own) // 2], own[-1]})

        def profile(octave, up, down=2, at=None, measured=tuple(played), octaves=None, readings=True):
            # each performance with the readings its own check took (`octaves` gives some another octave), and at the top the
            # latest check's, as vst3 check writes them; `readings=False` writes performances measured before they were kept
            way = lambda n: {'state': 'measured' if n is not None else 'unclear', 'semitones': n, 'readings': []}
            reading = lambda o: {'keys': tried, 'octave': o, 'readings': []}
            bend = {'key': bent_up[len(bent_up) // 2] if at is None else at, 'up': way(up), 'down': way(down)}
            perfs = {
                v.performance_key(played[name][2], played[name][3]): {
                    'events_sha256': played[name][2],
                    'frames': played[name][3],
                    'notes': 1,
                    'repeat': 'exact',
                    'silent': [],
                    'unconfirmed': 0,
                    **({'pitch': reading((octaves or {}).get(name, octave)), 'bend_range': bend} if readings else {}),
                }
                for name in measured
            }
            save_json(
                work / 'pb_profiles' / v.profile_name(binary, state, None),
                {**ident, 'pitch': reading(octave), 'bend_range': bend, 'performances': perfs},
            )

        profile('over', 2)
        assert asked(p, 'a') == ['vst3_octave:piano'] and asked(bends, 'b') == ['vst3_octave:piano']
        assert asked(lower, 'a2') == []
        # a part as it was not measured (the sound reused, a key between the keys tried) is asked nothing, only named
        profile('over', 2, measured=('bends',))
        r = review(p, work / 'pb_a3', cfg)
        assert [q['id'] for q in r['questions'] if q['id'].startswith('vst3')] == [] and r.get('vst3_unmeasured') == [
            'piano'
        ], r.get('vst3_unmeasured')
        # two parts on one sound, each checked: a part's octave is its own check's, not the latest check's of the sound
        # (a wider part read an octave over, checked after a part read at pitch, had review ask the first to move)
        profile('over', 2, octaves={'p': 'at pitch'})
        assert asked(p, 'a4') == [] and asked(bends, 'a5') == ['vst3_octave:piano']
        profile('over', 2, readings=False)  # performances measured before the readings were kept with them: unknown
        assert asked(p, 'a6') == [] and asked(bends, 'a7') == []
        profile('at pitch', 12)
        assert asked(p, 'c') == [] and asked(bends, 'd') == ['vst3_bend_range:piano']  # only a part that bends is asked
        assert asked(falls, 'd2') == []  # it bends down, where the plugin's range is the part's
        assert asked(flat, 'd3') == []  # the wheel never leaves its centre
        profile('at pitch', 12, at=bent_up[0] + 30)
        assert asked(bends, 'd4') == []  # measured far from the keys it bends: unknown
        profile('at pitch', 12, at=max(bent_up) + 1)
        assert asked(bends, 'd5') == []  # measured a key away from them (across a split, another range): unknown
        profile('unclear', 0)
        q = [x for x in review(bends, work / 'pb_e', cfg)['questions'] if x['id'] == 'vst3_bend_range:piano']
        assert q and 'does not follow the wheel up' in q[0]['text'], q
        profile('under', None)
        assert asked(bends, 'f') == ['vst3_octave:piano']  # an unclear bend range asks nothing
        profile('at pitch', 12, 12)
        assert asked(two, 'g') == []  # the part's own range is the plugin's
        return {'readings': 'at pitch, over, under; bends up 0, 2, 12, 24 and down 2, 7, 24', 'questions': 4}

    def vst3_host_limits_hangs_and_crashes():
        """The general host's time limit follows the job: a hung host is stopped at it and the
        plugin named; one that ends without its own message is named as a crash; its own message is said alone.  And an
        instrument's reported latency is taken out of what it plays (a stand-in plugin: the host's play())."""
        import numpy as np
        import vst3_host
        from musiclib import vst3

        class Late:  # plays an impulse at each note-on, `lat` samples late, and says so
            def __init__(self, lat):
                self.reported_latency_samples = lat

            def __call__(self, events, duration, sample_rate, num_channels, buffer_size, reset):
                y = np.zeros((2, int(round(duration * sample_rate))), dtype=np.float32)
                for msg, at in events:
                    if msg and msg[0] >> 4 == 9:
                        y[:, int(round(at * sample_rate)) + self.reported_latency_samples] = 0.5
                return y

        job_ = {
            'rate': 48000,
            'buffer': 512,
            'prime_seconds': 512 / 48000,
            'duration': 1.0,
            'events': [[bytes([0x90, 60, 80]).hex(), 0.5]],
        }
        for lat in (0, 256, 4096):
            played, said = vst3_host.play(Late(lat), job_, np)
            hit = np.flatnonzero(np.abs(played).max(axis=1) > 0)
            assert said == lat and len(played) == 48000 and list(hit) == [24000], (lat, said, len(played), hit[:3])
        assert (
            vst3.host_timeout({'mode': 'setup'}) == vst3.SETUP_SECONDS
            and vst3.host_timeout({'mode': 'setup', 'window': True}) == vst3.WINDOW_SECONDS
        )
        assert (
            vst3.host_timeout({'mode': 'instrument', 'duration': 60}) == 240
            and vst3.host_timeout({'mode': 'effect'}) == 120
        )
        stand = work / 'host_stand_ins'
        stand.mkdir(exist_ok=True)
        for sub in ('hang', 'hang2', 'crash', 'says'):
            (stand / sub).mkdir(exist_ok=True)
        (stand / 'hang.py').write_text('import time\ntime.sleep(120)\n', encoding='utf-8')
        (stand / 'crash.py').write_text('import os\nos._exit(3)\n', encoding='utf-8')
        (stand / 'says.py').write_text(
            'import json, sys\njob = json.load(open(sys.argv[1], encoding="utf-8"))\n'
            'open(job["error"], "w", encoding="utf-8").write("the plugin said no")\nprint("a banner the plugin prints")\n'
            'sys.exit(1)\n',
            encoding='utf-8',
        )
        real = vst3.HOST
        job = {'mode': 'instrument', 'plugin': str(stand / 'Fake Synth.vst3'), 'duration': 1.0}
        try:
            vst3.HOST = stand / 'hang.py'
            started = time.monotonic()
            rejects_with(TimeoutError, lambda: vst3._run(job, stand / 'hang', 'vst3_0', timeout=2))
            assert time.monotonic() - started < 30
            try:
                vst3._run(job, stand / 'hang2', 'vst3_0', timeout=2)
            except TimeoutError as e:
                assert 'Fake Synth.vst3 did not finish within 2 s' in str(e) and 'nothing is kept' in str(e), e
            vst3.HOST = stand / 'crash.py'
            try:
                vst3._run(job, stand / 'crash', 'vst3_0')
                raise AssertionError('a crash passed')
            except RuntimeError as e:
                assert 'Fake Synth.vst3 stopped the host without a message of its own' in str(e), e
            vst3.HOST = stand / 'says.py'
            try:
                vst3._run(job, stand / 'says', 'vst3_setup')
                raise AssertionError('a failure passed')
            except RuntimeError as e:
                assert str(e) == 'vst3_setup failed: the plugin said no', e  # the banner stays in the log
        finally:
            vst3.HOST = real
        return {'hang_stopped_s': 2, 'crash_named': True}

    def vst3_host_compensates_reported_latency():
        """An effect's reported latency is taken out of a part's chain: the host gives pedalboard the whole
        part in one call, whose compensation then applies; fed in buffers it had put the part late by the latency.  Run in a
        process of its own with pedalboard's latency test plugin, as the hosts run (GPL code apart)."""
        from musiclib.audio import load_config

        if not S.get('config'):
            raise AssertionError('needs a configuration')
        base = load_config(S['config'])
        if not base.get('pedalboard'):
            return {'skipped': 'the configuration has no pedalboard'}
        code = (
            'import json, sys\nsys.path.insert(0, sys.argv[1]); sys.path.insert(0, sys.argv[2])\nimport numpy as np\nimport vst3_host\n'
            'from pedalboard_native._internal import AddLatency\nx = np.zeros((48000, 2), dtype=np.float32); x[1000] = 0.5\nout = {}\n'
            'for n in (0, 480, 2048):\n    y, flushes = vst3_host.process(AddLatency(n), x, 48000, 512, np)\n'
            '    out[n] = [int(np.flatnonzero(np.abs(y).max(axis=1) > 1e-6)[0]), len(y)]\n'
            'old = []\nplug = AddLatency(2048)\nfor i in range(0, 48000, 512):\n'
            '    old.append(np.asarray(plug(x[i:i + 512].T.copy(), sample_rate=48000, buffer_size=512, reset=i == 0)).T)\n'
            'old = np.concatenate(old)\nout["buffered"] = int(np.flatnonzero(np.abs(old).max(axis=1) > 1e-6)[0])\nprint(json.dumps(out))\n'
        )
        r = subprocess.run(
            [sys.executable, '-B', '-c', code, str(base['pedalboard']['path']), str(SCRIPTS)],
            capture_output=True,
            text=True,
        )
        assert r.returncode == 0, r.stderr[-2000:]
        got = json.loads(r.stdout.strip().splitlines()[-1])
        assert all(got[str(n)] == [1000, 48000] for n in (0, 480, 2048)), got
        assert got['buffered'] == 3048, got  # the old way: 2,048 samples late
        return {'compensated': [0, 480, 2048], 'buffered_was_late_by': got['buffered'] - 1000}

    def trusted_install_offline():
        import zipfile
        from musiclib import trusted

        # the shipped list holds together
        assert trusted.check_list(json.loads(trusted.LIST.read_text(encoding='utf-8'))) == []
        folder = work / 'trusted'
        folder.mkdir(exist_ok=True)
        archive = folder / 'fake-plugin.zip'
        binary = b'not a real plugin, only bytes to hash'
        with zipfile.ZipFile(archive, 'w') as z:
            z.writestr('Fake.vst3/Contents/x86_64-win/Fake.vst3', binary)
            z.writestr('Fake.vst3/Contents/Resources/readme.txt', 'x')
            z.writestr('README.md', 'not taken')
        data = archive.read_bytes()
        entry = {
            'id': 'fake',
            'filename': archive.name,
            'url': 'https://example.org/fake-plugin.zip',
            'sha256': _sha(data),
            'bytes': len(data),
            'extract': 'Fake.vst3/',
            'executable': 'Fake.vst3/Contents/x86_64-win/Fake.vst3',
            'executable_sha256': _sha(binary),
        }
        items = {
            'fake': {
                'kind': 'vst3',
                'name': 'Fake',
                'version': '1.0',
                'license': 'MIT',
                'home': 'https://example.org/',
                'hosts': ['example.org'],
                'windows-x86_64': entry,
            }
        }
        assert trusted.check_list({'items': items}) == []
        base = fresh_config('base_trusted')
        rt = work / 'trusted_runtime'
        text = trusted.install(
            'fake', rt, base, work / 'trusted_preview.json', items=items, system_key='windows-x86_64'
        )
        assert 'Nothing is fetched' in text and not rt.exists() and not (work / 'trusted_preview.json').exists()
        rejects_with(
            ValueError,
            lambda: trusted.install(
                'fake',
                rt,
                base,
                work / 'trusted_offline.json',
                yes=True,
                archive_cache=work / 'nowhere',
                offline=True,
                items=items,
                system_key='windows-x86_64',
            ),
        )
        trusted.install(
            'fake',
            rt,
            base,
            work / 'trusted_1.json',
            yes=True,
            archive_cache=folder,
            offline=True,
            items=items,
            system_key='windows-x86_64',
        )
        cfg = json.loads((work / 'trusted_1.json').read_text(encoding='utf-8'))
        assert (
            cfg['vst3']['fake']['executable'] == 'Contents/x86_64-win/Fake.vst3'
            and (rt / 'fake' / 'Fake.vst3' / 'Contents' / 'x86_64-win' / 'Fake.vst3').is_file()
        )
        assert not (rt / 'fake' / 'README.md').exists() and not any((rt / '.staging').iterdir())
        # adopted
        trusted.install(
            'fake',
            rt,
            base,
            work / 'trusted_2.json',
            yes=True,
            archive_cache=folder,
            offline=True,
            items=items,
            system_key='windows-x86_64',
        )
        # a retry finds a changed file beside the pinned binary: refused, not adopted
        readme = rt / 'fake' / 'Fake.vst3' / 'Contents' / 'Resources' / 'readme.txt'
        readme.write_text('changed', encoding='utf-8')
        rejects_with(
            ValueError,
            lambda: trusted.install(
                'fake',
                rt,
                base,
                work / 'trusted_2b.json',
                yes=True,
                archive_cache=folder,
                offline=True,
                items=items,
                system_key='windows-x86_64',
            ),
        )
        assert not (work / 'trusted_2b.json').exists()
        readme.write_text('x', encoding='utf-8')
        extra = rt / 'fake' / 'Fake.vst3' / 'Contents' / 'added_empty'
        extra.mkdir()
        # an added empty folder
        rejects_with(
            ValueError,
            lambda: trusted.install(
                'fake',
                rt,
                base,
                work / 'trusted_2c.json',
                yes=True,
                archive_cache=folder,
                offline=True,
                items=items,
                system_key='windows-x86_64',
            ),
        )
        extra.rmdir()
        other = {k: dict(v) for k, v in items.items()}
        other['fake']['windows-x86_64'] = {**entry, 'executable_sha256': '0' * 64}
        # something else in the way
        rejects_with(
            ValueError,
            lambda: trusted.install(
                'fake',
                rt,
                base,
                work / 'trusted_3.json',
                yes=True,
                archive_cache=folder,
                offline=True,
                items=other,
                system_key='windows-x86_64',
            ),
        )
        wrong = {k: dict(v) for k, v in items.items()}
        wrong['fake']['windows-x86_64'] = {**entry, 'sha256': '1' * 64}
        # a file that is not its pin
        rejects_with(
            ValueError,
            lambda: trusted.install(
                'fake',
                work / 'trusted_runtime_b',
                base,
                work / 'trusted_4.json',
                yes=True,
                archive_cache=folder,
                offline=True,
                items=wrong,
                system_key='windows-x86_64',
            ),
        )
        assert json.loads(base.read_text(encoding='utf-8')) == {'note': 'a selfcheck configuration with plugins only'}
        return {'installed': 1, 'adopted': 1, 'refused': 4}

    def fixes_of_review_p014g():
        """Regression cases, each one that runs without a plugin binary."""
        import numpy as np
        from musiclib import vst3, vst3check
        from musiclib.review import review

        # 1 and 2. a null always goes through, so an NRPN the host holds is cancelled; Reset All Controllers leaves the
        # selection null, and no byte is invented after it
        cc = lambda t, c, v, ch=0: [t, 0xB0 | ch, c, v]
        run = lambda ev: [
            list(bytes.fromhex(h)[1:])
            for h, _ in vst3.forwarded(
                {'tracks': [{'events': ev}], 'tempos': [], 'division': 480}, lambda t, a, b: t / 10
            )
        ]

        def selected_at_data(stream):
            rpn, nrpn, family = [None, None], [None, None], None
            for b in stream:
                if b[0] in (101, 100):
                    rpn[0 if b[0] == 101 else 1], family = b[1], 'rpn'
                elif b[0] in (99, 98):
                    nrpn[0 if b[0] == 99 else 1], family = b[1], 'nrpn'
                elif b[0] == 121:
                    rpn, family = [127, 127], 'rpn'
                elif b == [6, 73]:
                    return (
                        'null' if family == 'rpn' and rpn == [127, 127] else (family, rpn if family == 'rpn' else nrpn)
                    )

        assert (
            selected_at_data(
                run(
                    [
                        cc(0, 101, 127),
                        cc(0, 100, 127),
                        cc(1, 99, 1),
                        cc(1, 98, 2),
                        cc(1, 6, 65),
                        cc(2, 101, 0),
                        cc(2, 100, 0),
                        cc(3, 101, 127),
                        cc(3, 100, 127),
                        cc(4, 6, 73),
                    ]
                )
            )
            == 'null'
        )
        assert (
            selected_at_data(
                run(
                    [
                        cc(1, 99, 1),
                        cc(1, 98, 2),
                        cc(1, 6, 65),
                        cc(2, 101, 0),
                        cc(2, 100, 0),
                        cc(2, 6, 12),
                        cc(3, 101, 127),
                        cc(3, 100, 127),
                        cc(4, 6, 73),
                    ]
                )
            )
            == 'null'
        )
        assert selected_at_data(
            run([cc(0, 101, 0), cc(0, 100, 0), cc(0, 6, 12), cc(1, 121, 0), cc(2, 100, 1), cc(3, 6, 73)])
        ) == ('rpn', [127, 1])
        assert (
            selected_at_data(
                run([cc(0, 101, 0), cc(0, 100, 0), cc(0, 6, 12), cc(1, 121, 0), cc(2, 100, 127), cc(3, 6, 73)])
            )
            == 'null'
        )
        # 4. the part's own performance, run twice: a note is silent only where both runs are, from its note-on to half a
        # second past its note-off (a note struck again ends there)
        on = lambda t, k, v: [bytes([0x90, k, v]).hex(), t]
        off = lambda t, k: [bytes([0x80, k, 0]).hex(), t]
        evts = [
            on(0.5, 60, 80),
            off(1.0, 60),
            on(2.0, 62, 80),
            off(2.5, 62),
            on(3.5, 64, 80),
            on(3.8, 64, 90),
            off(4.0, 64),
        ]
        assert [w[:3] for w in vst3check.note_windows(evts)] == [
            (0.5, 60, 80),
            (2.0, 62, 80),
            (3.5, 64, 80),
            (3.8, 64, 90),
        ]
        quiet, loud = np.zeros((5 * 48000, 2), np.float32), np.zeros((5 * 48000, 2), np.float32)
        loud[int(2.2 * 48000) : int(2.4 * 48000)] = 0.5  # the second note sounds, in one run only for the third
        other = loud.copy()
        other[int(3.6 * 48000)] = 0.5
        assert vst3check.performance_silences([loud, other], evts, 48000) == [[0.5, 60, 80], [3.8, 64, 90]]
        assert vst3check.performance_silences([quiet, quiet], evts, 48000) == [
            [0.5, 60, 80],
            [2.0, 62, 80],
            [3.5, 64, 80],
            [3.8, 64, 90],
        ]
        # 3 and 4. review asks only of a performance measured as it now plays, with the state it now has: another state (a
        # passage given another sound) or changed messages ask nothing
        state, binary = 'c' * 64, 'a' * 64
        cfg = {
            'vst3': {'known': {'path': 'x.vst3', 'executable_sha256': binary}},
            'pedalboard': {'sha256': 'b' * 64},
            'vst3_profiles': str(work / 'p014g_profiles'),
        }
        (work / 'p014g_profiles').mkdir(exist_ok=True)
        ident = vst3check.identity(cfg, 'known', state, None)
        p = example()
        t = next(x for x in p['tracks'] if x['id'] == 'piano')
        p['tracks'] = [t]
        for k in ('program', 'bank'):
            t.pop(k, None)
        t.update(engine='vst3', vst3={'plugin': 'known', 'state': state})
        (work / 'p014g_events').mkdir(exist_ok=True)
        _, played, digest, frames = vst3check.performed(p, 'piano', cfg, work / 'p014g_events')
        first = vst3check.note_windows(played)[0]
        measured = {
            'events_sha256': digest,
            'frames': frames,
            'notes': 1,
            'repeat': 'exact',
            'silent': [[first[0], first[1], first[2]]],
            'unconfirmed': 0,
        }
        save_json(
            work / 'p014g_profiles' / vst3check.profile_name(binary, state, None),
            {
                **ident,
                'silent_notes': [],
                'performance': measured,
                'performances': {vst3check.performance_key(digest, frames): measured},
            },
        )
        asked = lambda r: [q['id'] for q in r['questions'] if q['id'].startswith('vst3')]
        assert asked(review(p, work / 'p014g_r1', cfg)) == ['vst3_silent:piano']
        moved = copy.deepcopy(p)
        moved['tracks'][0]['notes'][0]['pitch'] += 1  # its messages changed since the check
        assert asked(review(moved, work / 'p014g_r2', cfg)) == []
        other_sound = copy.deepcopy(p)
        other_sound['tracks'][0]['vst3']['state'] = 'd' * 64  # another state: its own profile, none here
        assert asked(review(other_sound, work / 'p014g_r3', cfg)) == []
        return {'cases': 9}

    def fixes_of_review_p014h():
        """Regression cases, each one that runs without a plugin binary or a render."""
        import numpy as np
        from musiclib import instruments, sfizz, vst3, vst3check
        from musiclib.review import review

        rate = 48000
        # 1. a note is called silent only where the part played without it gives the same two takes: one whose echo
        # sounds after its own window (from its note-on to half a second past its note-off) is not
        on = lambda t, k, v: [bytes([0x90, k, v]).hex(), t]
        off = lambda t, k: [bytes([0x80, k, 0]).hex(), t]
        evts = [on(0.5, 60, 80), off(1.0, 60), on(2.0, 62, 80), off(2.5, 62), on(3.5, 64, 80), off(3.8, 64)]
        assert vst3check.without_note(evts, 2.0, 62, 80) == [
            on(0.5, 60, 80),
            off(1.0, 60),
            on(3.5, 64, 80),
            off(3.8, 64),
        ]
        assert vst3check.without_note(evts, 2.0, 62, 81) is None  # another velocity: no such note, nothing to confirm
        # a report's rounding
        assert vst3check.without_note(evts, 2.00005, 62, 80) == vst3check.without_note(evts, 2.0, 62, 80)

        def played(messages, tag=None, vary=False):
            x = np.zeros((5 * rate, 2), np.float32)
            for hexed, at in messages:
                b = bytes.fromhex(hexed)
                if b[0] >> 4 == 9 and b[2] > 0 and b[1] == 62:
                    x[int((at + 1.2) * rate)] = 0.25  # its echo only, past its window
                elif b[0] >> 4 == 9 and b[2] > 0 and b[1] == 64:
                    x[int(at * rate) : int((at + 0.1) * rate)] = 0.5
            y = x.copy()
            if vary:
                y[4 * rate] = 0.01
            return [x, y]

        full = played(evts)
        candidates = vst3check.performance_silences(full, evts, rate)
        assert candidates == [[0.5, 60, 80], [2.0, 62, 80]], candidates
        assert vst3check.confirm_silences(full, evts, candidates, played) == [[0.5, 60, 80]]
        # a note not there is never confirmed
        assert vst3check.confirm_silences(full, evts, [[2.5, 66, 80]], played) == []
        # takes that vary: none
        assert vst3check.confirm_silences(played(evts, vary=True), evts, candidates, played) == []
        many = [[0.5, 60, 80]] * (vst3check.MAX_CONFIRMED + 3)
        assert len(vst3check.confirm_silences(full, evts, many, played)) == vst3check.MAX_CONFIRMED
        # 2 and 5. the render's length goes with the performance: another length (a longer tail) asks nothing; a second
        # performance on the same state keeps the first one's
        state, binary = 'c' * 64, 'a' * 64
        cfg = {
            'vst3': {'known': {'path': 'x.vst3', 'executable_sha256': binary}},
            'pedalboard': {'sha256': 'b' * 64},
            'vst3_profiles': str(work / 'p014h_profiles'),
        }
        (work / 'p014h_profiles').mkdir(exist_ok=True)
        ident = vst3check.identity(cfg, 'known', state, None)
        p = example()
        t = next(x for x in p['tracks'] if x['id'] == 'piano')
        p['tracks'] = [t]
        for k in ('program', 'bank'):
            t.pop(k, None)
        t.update(engine='vst3', vst3={'plugin': 'known', 'state': state})
        (work / 'p014h_events').mkdir(exist_ok=True)
        _, got, digest, frames = vst3check.performed(p, 'piano', cfg, work / 'p014h_events')
        assert frames == round((Clock(p).end + Clock(p).tail) * vst3.RATE)
        first = vst3check.note_windows(got)[0]
        measured = {
            'events_sha256': digest,
            'frames': frames,
            'notes': 1,
            'repeat': 'exact',
            'silent': [[first[0], first[1], first[2]]],
            'unconfirmed': 0,
        }
        profile = work / 'p014h_profiles' / vst3check.profile_name(binary, state, None)
        asked = lambda r: [q['id'] for q in r['questions'] if q['id'].startswith('vst3')]
        save_json(
            profile,
            {
                **ident,
                'silent_notes': [],
                'performance': measured,
                'performances': {vst3check.performance_key(digest, frames + 1): measured},
            },
        )
        assert asked(review(p, work / 'p014h_r1', cfg)) == []  # measured at another length
        save_json(
            profile,
            {
                **ident,
                'silent_notes': [],
                'performance': measured,
                'performances': {vst3check.performance_key(digest, frames): measured},
            },
        )
        assert asked(review(p, work / 'p014h_r2', cfg)) == ['vst3_silent:piano']
        longer = copy.deepcopy(p)
        was = float(longer['clock'].get('tail_seconds', 5))
        # the tail alone: the same messages, another length
        longer['clock']['tail_seconds'] = was + 1 if was <= 14 else was - 1
        again = vst3check.performed(longer, 'piano', cfg, work / 'p014h_events')
        assert again[2] == digest and again[3] != frames, (again[2:], digest, frames)
        assert asked(review(longer, work / 'p014h_r3', cfg)) == []
        kept = {**ident, 'performances': {vst3check.performance_key(digest, frames): measured}}
        second = {**measured, 'events_sha256': 'e' * 64, 'silent': [[9.0, 64, 80]]}
        both = vst3check.kept_performances(kept, second)
        assert set(both) == {vst3check.performance_key(digest, frames), vst3check.performance_key('e' * 64, frames)}, (
            both
        )
        assert vst3check.kept_performances(None, second) == {vst3check.performance_key('e' * 64, frames): second}
        assert vst3check.kept_performances({'performances': ['not a map']}, None) == {}
        # 3. a selection that is not the bend range, sent before Reset All Controllers, reaches the host in its place, a
        # single byte that changes it too
        cc = lambda t, c, v, ch=0: [t, 0xB0 | ch, c, v]
        run = lambda ev: [
            list(bytes.fromhex(h)[1:])
            for h, _ in vst3.forwarded(
                {'tracks': [{'events': ev}], 'tempos': [], 'division': 480}, lambda t, a, b: t / 10
            )
        ]
        sent = run(
            [
                cc(0, 101, 0),
                cc(0, 100, 1),
                cc(1, 6, 64),
                cc(8, 100, 2),
                [9.5, 0x90, 60, 80],
                cc(10, 121, 0),
                [11, 0x80, 60, 0],
            ]
        )
        assert sent == [[101, 0], [100, 1], [6, 64], [100, 2], [60, 80], [121, 0], [60, 0]], sent
        bend = run([cc(0, 101, 0), cc(0, 100, 0), cc(1, 121, 0), [2, 0x90, 60, 80]])
        assert [100, 0] not in bend and [101, 0] not in bend, bend  # the bend range's selection still goes unsent
        # 4. renderability is that of the copy the render plays: a passage given its first sound after it was cut is not
        # told to set one, and one given a plugin the configuration lacks is told
        authored = copy.deepcopy(p)
        authored['tracks'][0]['vst3'] = {'plugin': 'known'}  # cut before its first sound was set
        cut = copy.deepcopy(p)
        cut['performance'] = {**(cut.get('performance') or {}), 'prepared': {'authored': authored}}
        cannot = lambda r: [q['text'] for q in r['questions'] if q['id'] == 'cannot_render']
        assert cannot(review(cut, work / 'p014h_r4', cfg)) == [], cannot(review(cut, work / 'p014h_r4b', cfg))
        missing = copy.deepcopy(cut)
        missing['tracks'][0]['vst3'] = {'plugin': 'unknown', 'state': state}
        assert cannot(review(missing, work / 'p014h_r5', cfg)), 'a plugin the configuration lacks was not asked'
        # and a SoundFont part's: the program the passage plays, not the one its written score kept
        from musiclib import sf2

        tone = (0.4 * np.sin(2 * np.pi * 440 * np.arange(4800) / 48000)).astype(np.float32)
        tiny = work / 'p014h_tiny.sf2'
        sf2.write(
            tiny,
            'tiny',
            [{'name': 'A4', 'data': tone, 'rate': 48000, 'root': 69}],
            [
                {
                    'name': 'inst',
                    'global': {38: sf2.timecents(0.2)},
                    'zones': [{'gens': {43: (0, 127), 44: (1, 127)}, 'sample': 0}],
                }
            ],
            [{'name': 'tiny', 'bank': 0, 'program': 0, 'global': {}, 'zones': [{'gens': {}, 'instrument': 0}]}],
        )
        sf_cfg = {**cfg, 'soundfont': {'path': str(tiny)}}
        sf_song = example()
        part = next(x for x in sf_song['tracks'] if x['id'] == 'piano')
        sf_song['tracks'] = [part]
        for k in ('soundfont', 'patch'):
            part.pop(k, None)
        part.update(bank=0, program=0)
        part['performance'] = {'notes': part['performance']['notes'], 'cc': []}
        written = copy.deepcopy(sf_song)
        written['tracks'][0]['program'] = 5  # the score as cut; the passage was given program 0 afterwards
        sf_cut = copy.deepcopy(sf_song)
        sf_cut['performance'] = {**(sf_cut.get('performance') or {}), 'prepared': {'authored': written}}
        assert cannot(review(sf_cut, work / 'p014h_r6', sf_cfg)) == []
        sf_gone = copy.deepcopy(sf_cut)
        sf_gone['tracks'][0]['program'] = 5
        sf_gone['performance']['prepared']['authored'] = sf_song
        assert any('no preset at bank 0 program 5' in m for m in cannot(review(sf_gone, work / 'p014h_r7', sf_cfg)))
        # 6. a registration's runs are MIDI keys in order, or its recorded span is read, in discovery and review alike
        assert sfizz.valid_runs([[60, 60], [72, 72]]) == [[60, 60], [72, 72]] and sfizz.valid_runs([]) == []
        for bad in (
            [[72, 60]],
            [[140, 160]],
            [[False, True]],
            [[60, 'b']],
            [[]],
            [[60, 64], [62, 70]],
            [[70, 72], [60, 62]],
            'x',
        ):
            assert sfizz.valid_runs(bad) is None, bad
        lib = make_sfz_library(work / 'p014h_sfz', extra='')
        entry = sfizz.register(lib, 'Programs/main.sfz', 'CC0-1.0', 'selfcheck')
        for bad in ([[72, 60]], [[140, 160]], [[False, True]]):
            save_json(
                work / 'p014h_sfz_cfg.json',
                {'sfz_instruments': {'tone': {**entry, 'keys': [60, 72], 'key_ranges': bad}}},
            )
            row = instruments.search(work / 'p014h_sfz_cfg.json', ['tone'])['sfz'][0]
            assert row['keys_midi'] == [60, 72], (bad, row)
            assert sfizz.covered_keys(
                {'sfz_instruments': {'tone': {**entry, 'keys': [60, 72], 'key_ranges': bad}}},
                {'sfizz': {'instrument': 'tone'}},
            ) == [[60, 72]], bad
        save_json(
            work / 'p014h_sfz_cfg.json',
            {'sfz_instruments': {'tone': {**entry, 'keys': [72, 60], 'key_ranges': [[False, True]]}}},
        )
        # no span either: unknown
        assert instruments.search(work / 'p014h_sfz_cfg.json', ['tone'])['sfz'][0]['keys_midi'] is None
        return {'cases': 13}

    def fixes_of_walkthrough_014b():
        """Cases from following the documents step by step, those that run without a plugin binary (the nearest step on a real plugin is
        in vst3_instrument_through_the_general_host, the builder-form chain line in vst3_effects_on_a_part_chain)."""
        from musiclib import instruments, vst3check

        # a level by velocity within 1 dB is said to be flat, under the numbers; a level that follows velocity is not
        rep = {
            'plugin': 'p',
            'state_sha256': 'a' * 64,
            'probed_notes': 3,
            'sounding_notes': 3,
            'repeat': 'exact',
            'finite': True,
            'silent_notes': [],
            'performance': None,
            'level_by_velocity_db': {'40': -23.8, '80': -23.8, '120': -23.9},
            'reported_latency_samples': 0,
            'onset_s': [0.007],
            'release_s_longest': 0.2,
            'release_censored': False,
            'first_against_again_db': 0.0,
            'pitch': {'keys': [60], 'octave': 'at pitch'},
            'bend_range': {
                'key': 60,
                'up': {'state': 'measured', 'semitones': 2},
                'down': {'state': 'measured', 'semitones': 2},
            },
            'primed_against_unprimed': {'state': 'same'},
            'host_tempo': 'not provided',
            'not_measured': ['the pedal'],
            'unknown_pairs': [],
            'mode': 'instrument',
        }
        lines = vst3check.summary(rep, 'x.json').splitlines()
        at = next(k for k, x in enumerate(lines) if x.startswith('  level by velocity'))
        assert lines[at + 1].startswith('  the level by velocity is flat (within 1 dB from velocity 40 to 120)'), lines
        rep['level_by_velocity_db'] = {'40': -30.0, '80': -24.0, '120': -20.0}
        assert 'is flat' not in vst3check.summary(rep, 'x.json')
        rep['level_by_velocity_db'] = 'insufficient evidence'
        assert 'is flat' not in vst3check.summary(rep, 'x.json')
        # A listing loads nothing, so a plugin is given both places, each with its command
        cfg = work / 'w014b_cfg.json'
        save_json(cfg, {'vst3': {'synth_a': {'path': str(work / 'Synth A.vst3'), 'component': 'Synth A'}}})
        said = instruments.summary({'count': 0, 'vst3': instruments.vst3_rows(cfg, []), 'sfz': []})
        assert 'an instrument is a part\'s sound, "engine": "vst3", "vst3": {"plugin": "synth_a"}' in said, said
        assert (
            "an effect is a slot of a part's mix.vst3_fx" in said
            and '--slot <n>' in said
            and 'refuses it in the wrong place' in said
        ), said
        # The nearest step of a grid of numbers, in the host's own process (it is GPL-3.0-or-later and runs apart)
        probe = (
            'import json, sys\n'
            'sys.path.insert(0, sys.argv[1])\n'
            'import vst3_host as h\n'
            'cents = {(i / 1001, (i + 1) / 1001): f"{i / 10:.2f} cents" for i in range(1001)}\n'
            'times = {(i / 6, (i + 1) / 6): t for i, t in enumerate(["3.91 ms", "62.50 ms", "250.00 ms", "467.49 ms", "1.00 s", "32.00 s"])}\n'
            'out = {"cents": h.nearest_step("d", cents, 14.0)[1], "cents_text": h.nearest_step("d", cents, "14 cents")[1],\n'
            '       "ms": h.nearest_step("t", times, "470 ms")[1], "s": h.nearest_step("t", times, "0.47 s")[1],\n'
            '       "far": h.nearest_step("t", times, "40 s")[1], "grid": h.numeric_grid(times), "named": h.numeric_grid({(0, 1): "Off", (1, 2): "1.00 s"})}\n'
            'for bad in ((times, 470.0), (times, "470 Hz"), (cents, "nonsense")):\n'
            '    try:\n'
            '        h.nearest_step("t", *bad)\n'
            '        out.setdefault("refused", []).append(None)\n'
            '    except SystemExit as err:\n'
            '        out.setdefault("refused", []).append(str(err))\n'
            'print(json.dumps(out))\n'
        )
        r = subprocess.run([sys.executable, '-I', '-B', '-c', probe, str(SCRIPTS)], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        got = json.loads(r.stdout)
        assert (
            got['cents'] == got['cents_text'] == '14.00 cents'
            and got['ms'] == got['s'] == '467.49 ms'
            and got['far'] == '32.00 s'
        ), got
        assert got['grid'] is True and got['named'] is False, got
        unitless, other_family, words = got['refused']
        assert unitless and 'give the unit, as "470 ms"' in unitless and 'ms and s' in unitless, got
        assert other_family and 'not hz' in other_family and words and 'takes a number in its range' in words, got
        # A word that names an enabled plugin's synth preset is told so, with the spelling a part takes
        from musiclib import plugins

        class Snap:
            def presets(self):
                return {'night-keys:night_pad': {}}

        real, real_banks = plugins.snapshot_for, instruments.banks
        # no bank: the message alone
        plugins.snapshot_for, instruments.banks = (lambda path: Snap()), (lambda config_file: {})
        try:
            instruments.search(cfg, ['night_pad'])
            raise AssertionError('a word no bank has was found')
        except ValueError as e:
            assert "'night-keys:night_pad' is a synth preset of an enabled plugin" in str(
                e
            ) and 'did you mean' not in str(e), e
            # as a part is named, not only as a project writes it
            assert 'start and audition take it as synth:night-keys:night_pad' in str(e), e
        finally:
            plugins.snapshot_for, instruments.banks = real, real_banks
        # Where a part's processing is chosen, the configuration's VST3 plugins are named for mix.vst3_fx (none without one)
        env = {k: v for k, v in os.environ.items() if k != 'MUSIC_SKILL_CONFIG'}
        r = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / 'studio.py'),
                'effects',
                '--role',
                'bass',
                '--seed',
                '1',
                '--config',
                str(cfg),
            ],
            capture_output=True,
            text=True,
            env=env,
        )
        assert (
            r.returncode == 0
            and 'the configuration names the VST3 plugin synth_a.' in r.stdout
            and "a part's mix.vst3_fx" in r.stdout
        ), r.stdout[-700:]
        r = subprocess.run(
            [sys.executable, str(SCRIPTS / 'studio.py'), 'effects', '--role', 'bass', '--seed', '1'],
            capture_output=True,
            text=True,
            env=env,
        )
        assert r.returncode == 0 and 'Beyond the catalog' not in r.stdout, r.stdout[-700:]
        # the documents: the nearest step, the effect's slot and the profiles in SKILL.md, where the render's other files are
        docs = SCRIPTS.parent
        setup_md, skill_md = (
            (docs / 'references' / 'setup.md').read_text(encoding='utf-8'),
            (docs / 'SKILL.md').read_text(encoding='utf-8'),
        )
        outputs_md = (docs / 'references' / 'outputs.md').read_text(encoding='utf-8')
        assert 'which takes the nearest step' in setup_md and 'with its unit where the steps change units' in setup_md
        assert (
            "write the slot with its plugin alone (`mix={'vst3_fx': [{'plugin': '<name>'}]}`)" in setup_md
            and 'a state no part names stays in `vst3/`' in setup_md
        )
        assert "the part's `mix.vst3_fx`" in skill_md and 'unless `--profiles` names another folder' in skill_md
        assert (
            'described below' not in outputs_md
            and '`vst3_fx` (a part with `mix.vst3_fx`' in outputs_md
            and '`perceptual_quality`' in outputs_md
        )
        return {'cases': 6}

    def fixes_of_walkthrough_014c():
        """More cases from following the documents step by step, those that run without a plugin binary; the report's
        plugins by hash, the stale check and doctor's count are in the configured VST3 checks."""
        from musiclib import effectscatalog, instruments, vst3, vst3check
        from musiclib.render import shareable

        env = {k: v for k, v in os.environ.items() if k != 'MUSIC_SKILL_CONFIG'}
        # a report names no path of this machine: a bank installed with --prebuilt-from kept its archive's path; a URL stays
        # (the invented paths are put together here, so that no line of the public tree reads as a path of a machine)
        drive, home, sep = 'D:' + chr(92), '/' + 'home/u/', chr(92)
        kept = shareable(
            {
                'path': 'C:/x.sf2',
                'prebuilt': drive + 'banks' + sep + 'vsco-b5.sf2.xz',
                'share': sep * 2 + 'server' + sep + 'b',
                'posix': home + 'b',
                'sha256': 'a' * 64,
                'source': 'https://example.org/b',
                'version': 'b5',
            }
        )
        assert kept == {'sha256': 'a' * 64, 'source': 'https://example.org/b', 'version': 'b5'}, kept
        volume, system, tilde = (
            '/' + 'Volumes/Studio Samples/private/tone.sf2',
            '/' + 'usr/local/share/sounds/sf2/tone.sf2',
            '~' + '/banks/b.sf2',
        )
        said = shareable(
            {
                'source': 'already installed at ' + drive + 'work' + sep + 'tone.sf2',
                'made': 'made here from ' + home + 'b.sf2',
                'disk': 'already installed at ' + volume,
                'shared': 'made here from ' + system,
                'own': 'made here from ' + tilde,
                'ratio': 'played at 1/2 speed, mono and/or stereo',
                'words': 'VSCO 2 Community Edition, built by soundbank.py',
                'url': 'the release https://example.org/files' + home + 'b.sf2',
            }
        )
        # the installer's sentences that name a local path; a macOS volume, a Linux system folder, a home
        assert sorted(said) == ['ratio', 'url', 'words'], said
        # the priming probe's third outcome says why
        rep = {
            'plugin': 'p',
            'state_sha256': 'a' * 64,
            'probed_notes': 3,
            'sounding_notes': 3,
            'repeat': 'varying',
            'finite': True,
            'silent_notes': [],
            'performance': None,
            'level_by_velocity_db': 'insufficient evidence',
            'reported_latency_samples': 0,
            'onset_s': [0.007],
            'release_s_longest': 0.2,
            'release_censored': False,
            'first_against_again_db': 0.0,
            'pitch': {'keys': [60], 'octave': 'at pitch'},
            'bend_range': {
                'key': 60,
                'up': {'state': 'measured', 'semitones': 2},
                'down': {'state': 'measured', 'semitones': 2},
            },
            'host_tempo': 'not provided',
            'not_measured': ['the pedal'],
            'primed_against_unprimed': {'state': 'insufficient evidence', 'why': 'the two primed runs differ'},
            'unknown_pairs': [],
            'mode': 'instrument',
        }
        assert 'insufficient evidence (the two primed runs differ)' in vst3check.summary(rep, 'x.json')
        # a plugin's tool asked of without its configuration says how to describe it
        try:
            effectscatalog.describe('night-keys:night_tape')
            raise AssertionError('a plugin tool was described without its plugin')
        except ValueError as e:
            assert "A plugin's tool (plugin:tool) is described with --config" in str(e), e
        # a slot named by its number, as --slot counts it ([1] was read as a JSON index)
        said = vst3.part_problems(
            {'vst3': {'fx_a': {'path': 'x.vst3', 'executable_sha256': 'b' * 64}}},
            {'id': 'lead', 'engine': 'synth', 'mix': {'vst3_fx': [{'plugin': 'fx_a'}]}},
        )
        assert said == [
            'lead.mix.vst3_fx slot 1: the effect has no state yet: studio.py vst3 setup fx_a --project <song.json> --part lead '
            '--slot 1 --sound "<label>" --config <config>'
        ], said
        # the refusal's first sentence ends before the next begins
        save_json(work / 'w014c_cfg.json', {})
        real_banks = instruments.banks
        instruments.banks = lambda config_file: {}
        try:
            instruments.search(work / 'w014c_cfg.json', ['qqqq'])
            raise AssertionError('a word no bank has was found')
        except ValueError as e:
            assert "No configured preset matches 'qqqq'. Words match" in str(e), e
        finally:
            instruments.banks = real_banks
        # the help: start names vst3: and sfizz: parts; the three vst3 actions give an example each
        r = subprocess.run(
            [sys.executable, str(SCRIPTS / 'studio.py'), 'start', '--help'], capture_output=True, text=True, env=env
        )
        assert r.returncode == 0 and 'vst3:<name>' in r.stdout and 'sfizz:<name>' in r.stdout, r.stdout[-600:]
        for action in ('setup', 'params', 'check'):
            r = subprocess.run(
                [sys.executable, str(SCRIPTS / 'studio.py'), 'vst3', action, '--help'],
                capture_output=True,
                text=True,
                env=env,
            )
            assert r.returncode == 0 and 'Example' in r.stdout and f'python studio.py vst3 {action} ' in r.stdout, (
                action,
                r.stdout[:600],
            )
        # the host says where the whole of a long list is (its own process: it is GPL-3.0-or-later and runs apart)
        probe = (
            'import sys\n'
            'sys.path.insert(0, sys.argv[1])\n'
            'import vst3_host as h\n'
            'class Plug:\n'
            '    ranges = {(i / 32, (i + 1) / 32): f"Program {i}" for i in range(32)}\n'
            'print(h.takes(Plug()))\n'
        )
        r = subprocess.run([sys.executable, '-I', '-B', '-c', probe, str(SCRIPTS)], capture_output=True, text=True)
        assert r.returncode == 0 and '(32 values; vst3 params --json lists them all)' in r.stdout, (r.stdout, r.stderr)
        # the documents
        docs = SCRIPTS.parent
        read = lambda *parts: (docs.joinpath(*parts)).read_text(encoding='utf-8')
        skill_md, commands_md, outputs_md = (
            read('SKILL.md'),
            read('references', 'commands.md'),
            read('references', 'outputs.md'),
        )
        assert (
            'profile_r2.json --config <config.json>' in skill_md
            and 'profile_r2.json --config <config.json>' in commands_md
        )
        assert (
            'these two only where they name a part' in outputs_md
            and 'in a draft only, what it leaves out' in outputs_md
        )
        assert (
            '`dependencies.parts` (0.14)' in outputs_md
            and '`vst3_unmeasured`' in outputs_md
            and 'musiclib.contract.read(<render folder>)' in outputs_md
        )
        assert '[--executable Contents/x86_64-win/<name>.vst3]' in commands_md and 'without the shared reverbs' in read(
            'references', 'game-music.md'
        )
        assert "Review reads an instrument's profile only" in read('references', 'setup.md')
        return {'cases': 9}

    def fixes_of_walkthrough_014d():
        """Further cases from following the documents step by step, those that run without a plugin
        binary; the slot that holds another plugin is in vst3_effects_on_a_part_chain, review's three named patches in
        review_asks_about_loops_returns_arrivals_and_blocks."""
        from musiclib import summary, vst3

        env = {k: v for k, v in os.environ.items() if k != 'MUSIC_SKILL_CONFIG'}
        # a part with no state yet is told the whole command
        said = vst3.part_problems(
            {'vst3': {'synth_a': {'path': 'x.vst3', 'executable_sha256': 'b' * 64}}},
            {'id': 'keys', 'engine': 'vst3', 'vst3': {'plugin': 'synth_a'}, 'mix': {}},
        )
        assert said == [
            'keys: the part has no state yet: set its sound with studio.py vst3 setup synth_a --project <song.json> --part keys '
            '--sound "<label>" --config <config>'
        ], said
        # a new take from the same inputs is a varying sound's, not a Surge XT part's alone
        told = summary.compare(
            {'before': 'a', 'after': 'b', 'master_lufs': [-14.0, -14.0], 'summary': {'same_inputs_new_take': ['bell']}},
            'x.json',
        )
        assert 'Same inputs, a new take (a sound that varies: Surge XT, a VST3 plugin): bell.' in told, told
        # start names the setup and the check a vst3 part needs before round one
        cfg = work / 'w014d_cfg.json'
        save_json(cfg, {'vst3': {'synth_a': {'path': str(work / 'Synth A.vst3'), 'executable_sha256': 'b' * 64}}})
        piece = work / 'w014d_piece'
        r = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / 'studio.py'),
                'start',
                str(piece),
                '--title',
                'W',
                '--section',
                'a:4',
                '--part',
                'keys melody vst3:synth_a',
                '--part',
                'pad harmony synth:warm_pad',
                '--config',
                str(cfg),
            ],
            capture_output=True,
            text=True,
            env=env,
        )
        # each of the two commands with what start knows filled in: the plugin, the part, the project and the configuration
        # (it printed <name> and <id> for an agent to work out); the label is left to the user, and the synth part gets no line
        song = piece / 'song.json'
        assert (
            r.returncode == 0
            and (
                f'keys: set its sound with studio.py vst3 setup synth_a --project "{song}" --part keys --sound "<label>" '
                f'--config "{cfg}", and measure it with studio.py vst3 check synth_a --project "{song}" --part keys '
                f'--config "{cfg}" before round one'
            )
            in r.stdout
        ), (r.stdout, r.stderr)
        assert '<name>' not in r.stdout and '<id>' not in r.stdout and 'pad: set its sound' not in r.stdout, r.stdout
        # excerpt.py and selfcheck.py answer --help with an example, as every command does
        for script in ('excerpt.py', 'selfcheck.py'):
            r = subprocess.run(
                [sys.executable, str(SCRIPTS / script), '--help'], capture_output=True, text=True, env=env
            )
            assert r.returncode == 0 and 'Example:' in r.stdout and f'python {script} ' in r.stdout, (
                script,
                r.stdout[-400:],
            )
        # the documents
        docs = SCRIPTS.parent
        read = lambda *parts: (docs.joinpath(*parts)).read_text(encoding='utf-8')
        assert 'such a part counts as dry here' in read('references', 'measuring.md')
        assert "no reverb's decay time" in read('references', 'processing.md')
        assert 'and no stuck note' in read('references', 'outputs.md') and '(`files.json` itself apart)' in read(
            'references', 'outputs.md'
        )
        assert "is added here on the user's word" in read('SKILL.md') and 'but for its first 5 ms' in read(
            'references', 'commands.md'
        )
        return {'cases': 6}

    def fixes_of_review_p014i():
        """Regression cases that run without a plugin binary (the scoping cases are in
        vst3_check_reads_pitch_and_bend_range)."""
        import numpy as np
        from musiclib import sfizz, vst3

        # 5. a selection written again before its data: the known one before it goes first, in its place
        cc = lambda t, c, v, ch=0: [t, 0xB0 | ch, c, v]
        run = lambda ev: [
            list(bytes.fromhex(h)[1:])
            for h, _ in vst3.forwarded(
                {'tracks': [{'events': ev}], 'tempos': [], 'division': 480}, lambda t, a, b: t / 10
            )
        ]
        sent = run(
            [
                cc(0, 101, 0),
                cc(0, 100, 1),
                cc(1, 6, 64),
                cc(8, 100, 2),
                [9.5, 0x90, 60, 80],
                cc(10, 100, 0),
                cc(11, 6, 12),
                [12, 0x80, 60, 0],
            ]
        )
        # 0/2 told; the bend range left out
        assert sent == [[101, 0], [100, 1], [6, 64], [100, 2], [60, 80], [60, 0]], sent
        # a bend-range selection changed before any data
        again = run([cc(0, 101, 0), cc(0, 100, 0), cc(1, 100, 1), cc(2, 6, 64)])
        assert again == [[100, 1], [101, 0], [6, 64]], again  # it is left out; the data still reaches 0/1
        # 1. each rail of an integer take on its own side: one code inside the negative rail is a sample like any other
        tp = sfizz.take_problem
        for bits in (16, 24):
            info = {'format': 1, 'bits': bits, 'channels': 2}
            scale = 2 ** (bits - 1)
            assert tp(info, np.full((4800, 2), -(scale - 1) / scale, np.float32), 4800, True) is None, bits
            assert 'full scale' in tp(info, np.full((4800, 2), -1.0, np.float32), 4800, True)
            assert 'full scale' in tp(info, np.full((4800, 2), (scale - 1) / scale, np.float32), 4800, True)
        # 6. a vst3 part is not told of slurs (legato is a SoundFont part's setting)
        guide = (SCRIPTS.parent / 'references' / 'setup.md').read_text(encoding='utf-8')
        assert '`performance.bend` or a slur' not in guide and "legato is a SoundFont part's setting" in guide
        return {'cases': 4}

    def fixes_of_review_p014f():
        """Regression cases, each one that runs without a plugin binary or a render."""
        from musiclib import perform, vst3, vst3check
        from musiclib.review import review

        # 5 and 6. data reaches the parameter the file selects: a cancelled selection leaves none; a changed low byte with
        # the high byte of a left-out bend selection addresses fine tuning
        cc = lambda t, c, v, ch=0: [t, 0xB0 | ch, c, v]
        run = lambda ev: [
            list(bytes.fromhex(h)[1:])
            for h, _ in vst3.forwarded(
                {'tracks': [{'events': ev}], 'tempos': [], 'division': 480}, lambda t, a, b: t / 10
            )
        ]

        def selected_at_data(stream):
            sel = [None, None]
            for b in stream:
                if b[0] in (101, 100):
                    sel[0 if b[0] == 101 else 1] = b[1]
                if b == [6, 73]:
                    return sel

        cancel = run(
            [
                cc(0, 101, 0),
                cc(0, 100, 0),
                cc(0, 6, 12),
                cc(1, 101, 0),
                cc(1, 100, 1),
                cc(2, 101, 127),
                cc(2, 100, 127),
                cc(3, 6, 73),
            ]
        )
        assert selected_at_data(cancel) == [127, 127], cancel
        low = run(
            [cc(0, 101, 127), cc(0, 100, 127), cc(1, 101, 0), cc(1, 100, 0), cc(1, 6, 12), cc(2, 100, 1), cc(3, 6, 73)]
        )
        assert selected_at_data(low) == [0, 1], low
        # 4. (legato and re-struck keys: review now reads only the part's own measured performance)
        # 3. review reads a vst3 part's notes as the render plays them (its effective copy), not as written
        state, binary = 'c' * 64, 'a' * 64
        cfg = {
            'vst3': {'known': {'path': 'x.vst3', 'executable_sha256': binary}},
            'pedalboard': {'sha256': 'b' * 64},
            'vst3_profiles': str(work / 'p014f_profiles'),
        }
        (work / 'p014f_profiles').mkdir(exist_ok=True)
        ident = vst3check.identity(cfg, 'known', state, None)
        p = example()
        t = next(x for x in p['tracks'] if x['id'] == 'piano')
        p['tracks'] = [t]
        for k in ('program', 'bank'):
            t.pop(k, None)
        t.update(engine='vst3', vst3={'plugin': 'known', 'state': state})
        clock = Clock(p)
        # one second
        t['notes'] = [
            {'id': 'piano_x', 'on': 0, 'duration': 1.0 / (clock.seconds(1.0) - clock.seconds(0.0)), 'pitch': 60}
        ]
        t['performance'] = {'notes': {'piano_x': {'velocity': 80}}, 'cc': []}
        (work / 'p014f_events').mkdir(exist_ok=True)
        _, evts, digest, frames = vst3check.performed(p, 'piano', cfg, work / 'p014f_events')
        measured = {
            'events_sha256': digest,
            'frames': frames,
            'notes': 1,
            'repeat': 'exact',
            'silent': [[0.0, 60, 80]],
            'unconfirmed': 0,
        }
        save_json(
            work / 'p014f_profiles' / vst3check.profile_name(binary, state, None),
            {
                **ident,
                'silent_notes': [],
                'performance': measured,
                'performances': {vst3check.performance_key(digest, frames): measured},
            },
        )
        asked = lambda r: [q['id'] for q in r['questions'] if q['id'].startswith('vst3')]
        assert asked(review(p, work / 'p014f_r1', cfg)) == ['vst3_silent:piano']
        real = perform.effective

        def played_longer(project, fonts=None, config=None):
            q = copy.deepcopy(project)
            for n in q['tracks'][0]['notes']:
                n['duration'] *= 1.1
            return q, {'version': 2}

        perform.effective = played_longer
        try:
            assert asked(review(p, work / 'p014f_r2', cfg)) == []  # played 1.1 s: not the performance measured
        finally:
            perform.effective = real
        return {'cases': 6}

    def fixes_of_review_p014e():
        """Regression cases, each one that runs without a plugin binary."""
        key_name = 'test-pack' + '@' + '0.1.0'  # a receipt's name, built so that no line reads as an address
        import shutil
        from musiclib import sfizz, vst3, vst3check
        from musiclib.review import sfz_outside

        # 1. a pair any probe heard is no evidence (the report's silent notes; review reads the part's own performance)
        rows = [
            {'key': 60, 'velocity': 80, 'length_s': 1.0, 'silent': False},
            {'key': 60, 'velocity': 80, 'length_s': 0.5, 'silent': True},
            {'key': 62, 'velocity': 80, 'length_s': 0.5, 'silent': True},
        ]
        assert vst3check.silences(rows, rows) == [[62, 80, 0.5]]
        # 2. a held selector keeps its place before a note at the same time; a bend-range selection followed by another
        # selection before any data is left out
        cc = lambda t, c, v, ch=0: [t, 0xB0 | ch, c, v]
        run = lambda ev: [
            list(bytes.fromhex(h))
            for h, _ in vst3.forwarded(
                {'tracks': [{'events': ev}], 'tempos': [], 'division': 480}, lambda t, a, b: t / 10
            )
        ]
        assert run([cc(5, 101, 0), [5, 0x90, 60, 80], cc(6, 100, 1), cc(7, 6, 64), [9, 0x80, 60, 0]]) == [
            [176, 101, 0],
            [144, 60, 80],
            [176, 100, 1],
            [176, 6, 64],
            [128, 60, 0],
        ]
        assert run([cc(0, 101, 0), cc(0, 100, 0), cc(1, 101, 0), cc(1, 100, 1), cc(2, 6, 64)]) == [
            [176, 101, 0],
            [176, 100, 1],
            [176, 6, 64],
        ]
        # 3. a state another part shares stays named when one of its references is set anew
        s_ = 'a' * 64
        two = {
            'tracks': [
                {'id': 'piano', 'engine': 'synth', 'mix': {'vst3_fx': [{'plugin': 'fx', 'state': s_}]}},
                {'id': 'bass', 'engine': 'synth', 'mix': {'vst3_fx': [{'plugin': 'fx', 'state': s_}]}},
            ]
        }
        assert (
            vst3.states_of(two, skip=('piano', 1)) == [s_]
            and vst3.states_of({'tracks': two['tracks'][:1]}, skip=('piano', 1)) == []
        )
        # can wait, done: an instrument advertises the keys it plays; one that plays none is known coverage, every note outside
        lib = make_sfz_library(work / 'p014e_sfz', extra='')
        (lib / 'Programs' / 'main.sfz').write_text(
            '#include "group.inc"\n<region> sample=../Samples/tone.wav key=60 end=-1\n'
            '<region> sample=../Samples/tone.wav key=72\n',
            encoding='utf-8',
        )
        entry = sfizz.register(lib, 'Programs/main.sfz', 'CC0-1.0', 'selfcheck')
        assert entry['keys'] == [72, 72] and entry['key_ranges'] == [[72, 72]], entry
        (lib / 'Programs' / 'main.sfz').write_text(
            '#include "group.inc"\n<region> sample=../Samples/tone.wav key=60 end=-1\n', encoding='utf-8'
        )
        mute = sfizz.register(lib, 'Programs/main.sfz', 'CC0-1.0', 'selfcheck')
        assert mute['keys'] is None and mute['key_ranges'] == [], mute
        p = example()
        lead = next(t for t in p['tracks'] if t['id'] == 'lead')
        lead.update(engine='sfizz', sfizz={'instrument': 'mute'})
        st = {'outside_preset': [], 'outside_count': 0}
        sfz_outside(p, Clock(p), {'sfz_instruments': {'mute': mute}}, st)
        assert st['outside_count'] == len(lead['notes']), st
        # can wait, done: a folder the configuration records without a receipt beside it shows its recorded source in the
        # preview, and the install keeps the source, commit and archive hash recorded
        src = make_pack(work / 'p014e_src')
        m_, sha_ = plugins.read_manifest(src)
        lone = work / 'p014e_lone' / 'test-pack@0.1.0'
        shutil.copytree(src, lone)
        rec = {
            'folder': str(lone),
            'manifest_sha256': sha_,
            'source': 'https://github.com/example/pack',
            'commit': 'c' * 40,
            'archive_sha256': 'd' * 64,
            'code_opt_in': False,
        }
        save_json(
            work / 'p014e_cfg.json',
            {
                'note': 'p014e',
                'plugins': {'installed': {'test-pack@0.1.0': rec}, 'enabled': {'test-pack': 'test-pack@0.1.0'}},
            },
        )
        shown = pluginstall.add(str(lone), work / 'p014e_cfg.json', work / 'p014e_out.json', home() / 'p014e')
        assert 'https://github.com/example/pack' in shown, shown
        pluginstall.add(str(lone), work / 'p014e_cfg.json', work / 'p014e_out.json', home() / 'p014e', yes=True)
        receipt = json.loads((home() / 'p014e' / '.receipts' / f'{key_name}.json').read_text(encoding='utf-8'))
        assert (receipt['source'], receipt['commit'], receipt['archive_sha256']) == (
            rec['source'],
            rec['commit'],
            rec['archive_sha256'],
        ), receipt
        return {'cases': 7}

    def fixes_of_review_p014d():
        """Regression cases, each one that runs without a plugin binary."""
        key_name = 'test-pack' + '@' + '0.1.0'  # a receipt's name, built so that no line reads as an address
        from musiclib import compare, contract, coderun, sfizz, vst3

        # 3. (a note under controllers changed while it sounds: review reads the part's own measured performance)
        # 4. an NRPN after the bend range keeps its data; a note between a bend transaction's selectors lets none leak
        cc = lambda t, c, v, ch=0: [t, 0xB0 | ch, c, v]
        run = lambda ev: [
            list(bytes.fromhex(h)[1:])
            for h, _ in vst3.forwarded(
                {'tracks': [{'events': ev}], 'tempos': [], 'division': 480}, lambda t, a, b: t / 10
            )
        ]
        assert run(
            [
                cc(0, 101, 0),
                cc(0, 100, 0),
                cc(0, 6, 12),
                cc(0, 38, 0),
                cc(5, 99, 1),
                cc(5, 98, 2),
                cc(5, 6, 33),
                cc(5, 38, 5),
            ]
        ) == [[99, 1], [98, 2], [6, 33], [38, 5]]
        assert run(
            [
                cc(0, 101, 127),
                cc(0, 100, 127),
                cc(1, 101, 0),
                [2, 0x90, 60, 90],
                cc(3, 100, 0),
                cc(3, 6, 12),
                [4, 0x80, 60, 0],
            ]
        ) == [[101, 127], [100, 127], [60, 90], [60, 0]]
        # 5 and 6. ~/ in excerpt.py and in a re-added installed folder; the folder moved keeps the source its receipt records
        fake = work / 'p014d_home'
        fake.mkdir()
        saved = {k: os.environ.get(k) for k in ('USERPROFILE', 'HOME')}
        os.environ.update(USERPROFILE=str(fake), HOME=str(fake))
        try:
            base = fresh_config('base_p014d')
            src = make_pack(work / 'p014d_src')
            pluginstall.add(str(src), base, work / 'p014d_1.json', fake / 'plugins_a', yes=True)
            pluginstall.add(
                '~/plugins_a/test-pack@0.1.0',
                work / 'p014d_1.json',
                work / 'p014d_2.json',
                fake / 'plugins_b',
                yes=True,
            )
            moved = json.loads((work / 'p014d_2.json').read_text(encoding='utf-8'))['plugins']['installed'][
                'test-pack@0.1.0'
            ]
            receipt = json.loads((fake / 'plugins_b' / '.receipts' / f'{key_name}.json').read_text(encoding='utf-8'))
            assert moved['source'] == str(src.absolute()) == receipt['source'] and moved['folder'] == str(
                fake / 'plugins_b' / 'test-pack@0.1.0'
            ), (moved, receipt)
            save_json(work / 'p014d_song.json', example())
            r = subprocess.run(
                [
                    sys.executable,
                    '-B',
                    str(SCRIPTS / 'excerpt.py'),
                    str(work / 'p014d_song.json'),
                    '--first-bar',
                    '1',
                    '--bars',
                    '2',
                    '--output',
                    '~/passage.json',
                ],
                capture_output=True,
                text=True,
                cwd=str(work),
                env={**os.environ, 'USERPROFILE': str(fake), 'HOME': str(fake)},
            )
            assert r.returncode == 0 and (fake / 'passage.json').is_file() and not (work / '~').exists(), r.stderr
        finally:
            for k, v in saved.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
        # can wait, done: PEP 440's epoch and implicit post-release; a failure's files left out, never null
        assert (
            coderun.package_satisfies('2.0-1', '==2.0') is False and coderun.package_satisfies('1!2.0', '>=2.0') is True
        )
        assert not coderun.result_shape({'result': 1, 'status': 'failed', 'files': None}) and coderun.result_shape(
            {'result': 1, 'status': 'failed'}
        )
        # can wait, done: a report that says outputs_contract null is not read as before the contract; compare leaves out a
        # stem its report says it did not write
        odd = work / 'p014d_null'
        odd.mkdir()
        save_json(odd / 'report.json', {'status': 'DRAFT_PASS', 'outputs_contract': None})
        rejects_with(ValueError, lambda: contract.read(odd))
        (odd / 'stems').mkdir()
        (odd / 'stems' / 'piano.wav').write_bytes(b'RIFF')
        listed = compare._files(
            {'folder': odd, 'project': example(), 'report': {'outputs': {'stems/piano.wav': False}}}
        )
        assert 'piano' not in listed['stems'], listed['stems']
        # can wait, done: channel selectors make a library's coverage uncertain; a region whose sample ends at -1 covers nothing
        assert sfizz.has_control({'not_used': {'opcodes': {'lochan': 1}}})
        assert sfizz.key_runs([{'lokey': 60, 'hikey': 60, 'end': '-1'}, {'lokey': 72, 'hikey': 72}]) == [[72, 72]]
        return {'cases': 9}

    def fixes_of_review_p014c():
        """Regression cases, each one that runs without a plugin binary."""
        import shutil
        import numpy as np
        from musiclib import analysis, audition, vst3, vst3check

        # 7. only the bend-range RPN transaction is left out; tuning RPNs keep their selectors and order, per channel
        cc = lambda t, c, v, ch=0: [t, 0xB0 | ch, c, v]
        ev = [
            cc(0, 101, 0),
            cc(0, 100, 1),
            cc(0, 6, 63),
            cc(0, 38, 127),
            cc(10, 101, 0),
            cc(10, 100, 2),
            cc(10, 6, 65),
            cc(20, 101, 127),
            cc(20, 100, 127),
            cc(30, 74, 90),
            cc(40, 101, 0),
            cc(40, 100, 0),
            cc(40, 6, 12),
            cc(40, 38, 0),
            cc(40, 101, 127),
            cc(40, 100, 127),
            [50, 0x90, 60, 100],
            [60, 0xC0, 5],
            cc(60, 0, 1),
            cc(70, 101, 0, 1),
            cc(70, 100, 0, 1),
            cc(70, 6, 2, 1),
        ]
        got = [
            list(bytes.fromhex(h)[1:])
            for h, _ in vst3.forwarded(
                {'tracks': [{'events': ev}], 'tempos': [], 'division': 480}, lambda t, a, b: t / 10
            )
        ]
        assert got == [
            [101, 0],
            [100, 1],
            [6, 63],
            [38, 127],
            [101, 0],
            [100, 2],
            [6, 65],
            [101, 127],
            [100, 127],
            [74, 90],
            # (the null after the bend range goes through)
            [101, 127],
            [100, 127],
            [60, 100],
        ], got
        # 5. (a note under controllers the probe did not play: review reads the part's own measured performance)
        # 6. the release is read on the envelope's last crossing, zero kept, a tail past the window censored
        rate = 48000
        t_ = np.arange(rate) / rate
        decay = np.sin(2 * np.pi * 220 * t_) * np.exp(-t_ / 0.05)  # -60 dB at 0.345 s
        assert abs(vst3check.release_of(np.abs(decay), 1.0, rate) - 0.35) < 0.02, vst3check.release_of(
            np.abs(decay), 1.0, rate
        )
        assert (
            vst3check.release_of(np.zeros(4800), 1.0, rate) == 0.0
            and vst3check.release_of(np.full(4800, 0.5), 1.0, rate) is None
        )
        # 9. configured validation names an unknown instrument, an unknown effect and a part without a state
        cfgv = {'vst3': {'known': {'path': 'x', 'executable_sha256': 'a' * 64}}}
        part = {
            'id': 'k',
            'engine': 'vst3',
            'vst3': {'plugin': 'unknown'},
            'mix': {'vst3_fx': [{'plugin': 'nope', 'state': 'b' * 64}, {'plugin': 'known'}]},
        }
        found = vst3.part_problems(cfgv, part)
        assert (
            len(found) == 4
            and "'unknown'" in found[0]
            and 'no state yet' in found[1]
            and "'nope'" in found[2]
            and 'slot 2' in found[3]
        ), found
        # discovery: a configured VST3 plugin is found by instruments
        from musiclib import instruments

        save_json(work / 'p014c_vst3_cfg.json', cfgv)
        assert [r['plugin'] for r in instruments.search(work / 'p014c_vst3_cfg.json', ['known'])['vst3']] == ['known']
        # 2. a state the project names and its folder lacks stops the copy before anything is written, in the same folder too
        lone = work / 'p014c_lone'
        lone.mkdir(exist_ok=True)
        rejects_with(
            ValueError,
            lambda: vst3.copy_states({'tracks': [part | {'vst3': {'plugin': 'known', 'state': 'c' * 64}}]}, lone, lone),
        )
        # 8. a VST3 part given another sound keeps no vst3 object
        sub = {
            'id': 'k',
            'engine': 'vst3',
            'vst3': {'plugin': 'known', 'state': 'c' * 64},
            'notes': [],
            'performance': {'notes': {}},
            'mix': {},
        }
        audition.with_sound(sub, audition.parse_sound('synth:warm_pad'))
        assert sub['engine'] == 'synth' and 'vst3' not in sub, sub
        base = fresh_config('base_p014c')
        h = home() / 'p014c'
        key = 'test-pack@0.1.0'
        # 15. a project pinned to another manifest, and one that pins nothing, give their fields as data
        src = make_pack(work / 'p014c_src')
        ms, ss = plugins.read_manifest(src)
        snap = plugins.registry(
            {
                'plugins': {
                    'installed': {key: {'folder': str(src), 'manifest_sha256': ss}},
                    'enabled': {'test-pack': key},
                }
            }
        )
        pin = snap.plugins['test-pack'].pin()
        try:
            snap.check_pin('test-pack', {**pin, 'manifest_sha256': 'e' * 64})
            raise AssertionError('another manifest passed')
        except plugins.PluginProblem as e:
            assert (
                e.data.get('reason') == 'another manifest'
                and e.data['recorded']['manifest_sha256'] == 'e' * 64
                and e.data['enabled'] == pin
            ), e.data
        with plugins.activate(snap), plugins.reading('play'):
            try:
                plugins.check_project({**example(), 'style': 'test-pack:rag/stride'})
                raise AssertionError('an unpinned plugin passed')
            except plugins.PluginProblem as e:
                assert e.data.get('reason') == 'not pinned' and e.data.get('pin_line'), e.data

        # 11. a dependency usable only through a disabled one of its own: add refuses the plugin that needs it
        def needing(name, other=None):
            folder = make_pack(work / f'p014c_{name}', name=name)
            mm = json.loads((folder / plugins.MANIFEST).read_text(encoding='utf-8'))
            if other:
                mm['needs']['plugins'] = {other: '>=0.1'}
            (folder / plugins.MANIFEST).write_text(json.dumps(mm), encoding='utf-8')
            return folder

        pluginstall.add(str(needing('dep-low')), base, work / 'p014c_n1.json', h, yes=True)
        pluginstall.add(str(needing('dep-mid', 'dep-low')), work / 'p014c_n1.json', work / 'p014c_n2.json', h, yes=True)
        pluginstall.disable('dep-low', work / 'p014c_n2.json', work / 'p014c_n3.json')
        try:
            pluginstall.add(
                str(needing('dep-top', 'dep-mid')), work / 'p014c_n3.json', work / 'p014c_n4.json', h, yes=True
            )
            raise AssertionError('a plugin over an unusable dependency was added')
        except ValueError as e:
            assert 'not usable' in str(e) and not (work / 'p014c_n4.json').exists(), e
        # 14. the same version from another source, into a fresh folder: refused by the configuration's own record
        pluginstall.add(str(src), base, work / 'p014c_p1.json', h, yes=True)
        twin = work / 'p014c_twin'
        shutil.copytree(src, twin)
        try:
            pluginstall.add(str(twin), work / 'p014c_p1.json', work / 'p014c_p2.json', home() / 'p014c_other', yes=True)
            raise AssertionError('a version moved to another source')
        except ValueError as e:
            assert 'another source or commit' in str(e) and not (work / 'p014c_p2.json').exists(), e
        # 12. a borrowed plugin entry this command does not hold leaves the core's mix reference
        q = {
            **example(),
            'style': {'primary': 'electronic/house', 'borrow': {'rhythm': 'absent-pack:x/y'}},
            'plugins': {'absent-pack': {**pin, 'version': '0.1.0'}},
        }
        core = analysis.published_genre({**example(), 'style': 'electronic/house'})
        assert core is not None and analysis.published_genre(q) == core, (core, analysis.published_genre(q))
        # 13. a render whose plugin preset's patch is not kept keeps its spaces and a single space's early decay
        rd = work / 'p014c_render'
        (rd / 'returns').mkdir(parents=True, exist_ok=True)
        from musiclib import audio

        noise = np.random.default_rng(1).standard_normal((rate, 2)) * np.exp(-np.arange(rate) / rate / 0.1)[:, None]
        audio.write_wav(rd / 'returns' / 'room_ir.wav', noise.astype(np.float32))
        audio.write_wav(rd / 'returns' / 'bus_lead.wav', np.zeros((rate, 2), dtype=np.float32))
        pr = example()
        reed = copy.deepcopy(pr['tracks'][2])
        reed.update(id='reed', engine='synth', synth={'preset': 'absent-pack:reed'})
        for k_ in ('program', 'bank'):
            reed.pop(k_, None)
        pr['tracks'].append(reed)
        mixed = analysis.mix_measures(
            rd, {'chain': 'bus', 'buses': {'returns': ['room_return.wav'], 'assignment': {'reed': 'lead'}}}, pr
        )
        rv = mixed['reverb']
        assert (
            rv
            and rv['spaces'] == ['room']
            and rv['early_decay_time_s']
            and rv['clarity_c80_db'] is None
            and 'clarity_c80_db' in rv['not_measured']
        ), mixed
        assert 'reed' in mixed['reverb_unavailable']
        return {'cases': 13}

    def fixes_of_review_p014a():
        import shutil
        from musiclib import analysis, effectscatalog
        from musiclib.builder import Song

        base = fresh_config('base_p014a')
        h = home() / 'p014a'
        # 1. remove deletes only what the install put there, by its receipt: a file the user edited (and the manifest they
        # refreshed for it) and an empty folder of theirs stay
        src = make_pack(work / 'p014a_src')
        pluginstall.add(str(src), base, work / 'p014a_1.json', h, yes=True)
        dest = h / 'test-pack@0.1.0'
        (dest / 'guides' / 'rag.md').write_bytes(b'# mine now\n')
        m = json.loads((dest / plugins.MANIFEST).read_text(encoding='utf-8'))
        m['files']['guides/rag.md'] = _sha(b'# mine now\n')
        (dest / plugins.MANIFEST).write_text(json.dumps(m), encoding='utf-8')
        (dest / 'my_empty_folder').mkdir()
        pluginstall.remove('test-pack@0.1.0', work / 'p014a_1.json', work / 'p014a_2.json')
        assert (
            (dest / 'guides' / 'rag.md').read_bytes() == b'# mine now\n'
            and (dest / 'my_empty_folder').is_dir()
            and (dest / plugins.MANIFEST).exists()
        )
        assert not (dest / 'styles.json').exists()

        # 2. needs: a cycle and a chain to a missing plugin leave the plugins that need them unusable
        def needing(name, other):
            folder = make_pack(work / f'p014a_{name}', name=name)
            mm = json.loads((folder / plugins.MANIFEST).read_text(encoding='utf-8'))
            mm['needs']['plugins'] = {other: '>=0.1'}
            (folder / plugins.MANIFEST).write_text(json.dumps(mm), encoding='utf-8')
            return folder, plugins.read_manifest(folder)[1]

        fa, sa = needing('ring-a', 'ring-b')
        fb, sb = needing('ring-b', 'ring-a')
        fc, sc = needing('chain-c', 'chain-d')
        fd, sd = needing('chain-d', 'chain-missing')
        cfg = {
            'plugins': {
                'installed': {
                    f'{n}@0.1.0': {'folder': str(f), 'manifest_sha256': s_}
                    for n, f, s_ in (('ring-a', fa, sa), ('ring-b', fb, sb), ('chain-c', fc, sc), ('chain-d', fd, sd))
                },
                'enabled': {n: f'{n}@0.1.0' for n in ('ring-a', 'ring-b', 'chain-c', 'chain-d')},
            }
        }
        snap = plugins.registry(cfg)
        assert not any(snap.usable(n) for n in ('ring-a', 'ring-b', 'chain-c', 'chain-d')), snap.problems()
        assert any('cycle' in m_ for _, _, m_ in snap.problems())

        # 4. an effect's optional fields are checked where it is admitted; the description formats what is there
        def preferring(data):
            d = json.loads(data['effects.json'])
            d['entries'][0]['entry']['prefer'] = ['mix.eq']
            d['entries'][1]['entry']['repeat'] = 'varies'
            data['effects.json'] = json.dumps(d).encode()

        pref = make_pack(work / 'p014a_pref', tweak=preferring)
        mp, sp = plugins.read_manifest(pref)
        found, _ = pluginstall.entry_problems(pref, mp, sp)
        assert any(w == 'effect warm_cut' and 'prefer' in msg for w, msg in found), found

        # 10. a family and a tool of one name keep their own citations
        def same_name(data):
            d = json.loads(data['effects.json'])
            d['entries'][1]['id'] = 'rag'
            d['entries'][1]['sources'] = [{'cite': 'Effect citation'}]
            data['effects.json'] = json.dumps(d).encode()

        named = make_pack(work / 'p014a_named', tweak=same_name)
        mn, sn = plugins.read_manifest(named)
        key = 'test-pack@0.1.0'
        snap2 = plugins.registry(
            {
                'plugins': {
                    'installed': {key: {'folder': str(named), 'manifest_sha256': sn}},
                    'enabled': {'test-pack': key},
                }
            }
        )
        with plugins.activate(snap2):
            described = effectscatalog.describe('test-pack:rag')
            assert [s_['cite'] for s_ in described['sources']] == ['Effect citation'], described['sources']
            # no watch: the text describes it
            text = effectscatalog.describe_lines(effectscatalog.describe('test-pack:warm_cut'))
            assert "author's choice" in text
            # its page is the one that has the fields it sets, not one page for every pack's tool; two where they stand on two
            page = "Its fields and their limits: references/schema.md (a part's level, pan, EQ and sends)."
            assert page in text and effectscatalog.fields_page(
                {'fragment': {'mix': {'saturate': 0.2, 'lowpass': 10000}}}
            ) == (
                "references/schema.md (a part's level, pan, EQ and sends) and references/schema-mix.md (a part's mix)"
            ), text
            # a tool that needs a plugin and sets fields of both pages, in both forms
            real_tools = effectscatalog.tools
            both = {
                **real_tools()['test-pack:warm_cut'],
                'id': 'test-pack:both',
                'needs': 'surge_fx',
                'fragment': {'mix': {'lowpass': 10000, 'surge_fx': [{'type': 'reverb_1', 'params': {}}]}},
            }
            effectscatalog.tools = lambda: {**real_tools(), both['id']: both}
            try:
                entry = effectscatalog.describe('test-pack:both')
                pages = "references/schema.md (a part's level, pan, EQ and sends) and references/schema-mix.md (a part's mix)"
                told = effectscatalog.describe_lines(entry)
                assert entry['fields'] == pages and f'Its fields and their limits: {pages}.' in told, told
            finally:
                effectscatalog.tools = real_tools
        # 5 and 6. a finished render read as data: the patches it kept, and a reference only from its own pin
        p = example()
        t = copy.deepcopy(p['tracks'][2])
        t.update(id='reed', engine='synth', synth={'preset': 'test-pack:reed'})
        for k_ in ('program', 'bank'):
            t.pop(k_, None)
        p['tracks'].append(t)
        rd = work / 'p014a_render'
        rd.mkdir(exist_ok=True)
        assert plugins.unresolved(plugins.resolve_for_reading(p, rd, strip=False)) == ['reed']
        save_json(
            rd / plugins.PLAYED_PATCHES,
            {'version': 1, 'parts': {'reed': {'preset': 'test-pack:reed', 'patch': {**REED, 'mono': True}}}},
        )
        read = plugins.resolve_for_reading(p, rd, strip=False)
        assert (
            plugins.unresolved(read) == []
            and next(x for x in read['tracks'] if x['id'] == 'reed')['synth']['mono'] is True
        )

        def with_mix(data):
            d = json.loads(data['styles.json'])
            d['families'][0]['entry']['published_mix'] = {'genre': 'pop', 'slope': -0.9, 'source': 'a test source'}
            data['styles.json'] = json.dumps(d).encode()

        mixed = make_pack(work / 'p014a_mix', tweak=with_mix)
        mm2, sm2 = plugins.read_manifest(mixed)
        snap3 = plugins.registry(
            {
                'plugins': {
                    'installed': {key: {'folder': str(mixed), 'manifest_sha256': sm2}},
                    'enabled': {'test-pack': key},
                }
            }
        )
        q = {**example(), 'style': 'test-pack:rag/stride', 'plugins': {'test-pack': snap3.plugins['test-pack'].pin()}}
        with plugins.activate(snap3):
            assert analysis.published_genre(q)['slope'] == -0.9
            q2 = {**q, 'plugins': {'test-pack': {**snap3.plugins['test-pack'].pin(), 'manifest_sha256': 'e' * 64}}}
            assert analysis.published_genre(q2) is None  # made with another version: no reference
        # 7. a script's save with a configuration that enables nothing fails before song.json is written
        song = Song('No pack', bars=4, tempo=100, config=str(base))
        song.section('a', 4, 'a section')
        song.project['style'] = 'test-pack:rag/stride'
        song.pin('test-pack', **snap3.plugins['test-pack'].pin())
        rejects_with(plugins.PluginProblem, lambda: song.save(work / 'p014a_song.json'))
        assert not (work / 'p014a_song.json').exists()
        # 9. the same version from another source is another pin: refused before anything is published
        copy_src = work / 'p014a_src_copy'
        if not copy_src.exists():
            shutil.copytree(src, copy_src)
        h3 = home() / 'p014a_b'
        pluginstall.add(str(src), base, work / 'p014a_b1.json', h3, yes=True)
        rejects_with(ValueError, lambda: pluginstall.add(str(copy_src), base, work / 'p014a_b2.json', h3, yes=True))
        assert not (work / 'p014a_b2.json').exists()
        return {'cases': 9}

    def plugin_cases_through_the_cli():
        # The entry points run as an agent runs them, with a renderer configuration (they had been run
        # only by hand): excerpt.py on a pack-style project, and an audition that names a pack's preset only on its command line
        if not S.get('config'):
            raise AssertionError('needs a configuration')
        env = {k: v for k, v in os.environ.items() if k != 'MUSIC_SKILL_CONFIG'}
        cfg = work / 'cli_cfg.json'
        if not cfg.exists():
            r = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS / 'studio.py'),
                    'plugin',
                    'add',
                    str(make_pack(work / 'cli_pack_src')),
                    '--config',
                    str(S['config']),
                    '--output',
                    str(cfg),
                    '--into',
                    str(home() / 'cli'),
                    '--yes',
                ],
                capture_output=True,
                text=True,
                env=env,
            )
            assert r.returncode == 0, r.stderr
        folder = work / 'cli_piece'
        if not folder.exists():
            r = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS / 'studio.py'),
                    'start',
                    str(folder),
                    '--title',
                    'CLI Cases',
                    '--section',
                    'a:4',
                    '--part',
                    'lead melody synth:test-pack:reed',
                    '--part',
                    'keys harmony synth:warm_pad',
                    '--style',
                    'test-pack:rag/stride',
                    '--config',
                    str(cfg),
                ],
                capture_output=True,
                text=True,
                env=env,
            )
            assert r.returncode == 0, r.stderr
        passage = work / 'cli_passage.json'
        r = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / 'excerpt.py'),
                str(folder / 'song.json'),
                '--first-bar',
                '1',
                '--bars',
                '2',
                '--output',
                str(passage),
                '--config',
                str(cfg),
            ],
            capture_output=True,
            text=True,
            env=env,
        )
        assert r.returncode == 0, r.stderr
        q = json.loads(passage.read_text(encoding='utf-8'))
        assert q['style'] == 'test-pack:rag/stride' and set(q['plugins']) == {'test-pack'}
        assert next(t for t in q['tracks'] if t['id'] == 'lead')['synth']['preset'] == 'test-pack:reed'
        core = work / 'cli_core.json'
        p = example()
        save_json(core, p)
        r = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / 'studio.py'),
                'audition',
                str(core),
                '--track',
                'lead',
                '--sounds',
                'synth:test-pack:reed',
                '--bars',
                '1-2',
                '--output',
                str(work / 'cli_audition'),
                '--config',
                str(cfg),
                '--json',
            ],
            capture_output=True,
            text=True,
            env=env,
        )
        assert r.returncode == 0, r.stderr
        names = sorted(x.name for x in (work / 'cli_audition').iterdir() if x.is_dir() and x.name[:2].isdigit())
        assert len(names) == 2 and names[1].startswith('01_synth_test-pack__reed-') and ':' not in names[1], names
        return {'excerpt': 'kept the style, the pins and the preset', 'audition_versions': names}

    def vst3_args(path):
        """add-vst3's --path for a configured plugin, and --executable where it is a bundle folder, as Linux and macOS install
        them (setup.md): the binary inside, in this system's folder of the bundle (0.14's first CI run: the Ubuntu and macOS
        jobs gave Surge XT's bundle folder alone, which add-vst3 refuses; Windows' configuration names the binary itself)."""
        path = Path(path)
        if not path.is_dir():
            return ['--path', str(path)]
        inside = {'linux': ('x86_64-linux', 'aarch64-linux'), 'darwin': ('MacOS',)}.get(sys.platform, ('x86_64-win',))
        found = sorted(p for name in inside for p in (path / 'Contents' / name).glob('*') if p.is_file())
        assert found, f'no binary for this system inside {path}'
        return ['--path', str(path), '--executable', found[0].relative_to(path).as_posix()]

    def surge_patch(state):
        """The patch of a Surge XT VST3 state, parsed (xml.etree): the state's component is JUCE base64 (its byte count, a
        dot, then 6-bit groups, least significant first), holding Surge XT's 'sub3' header (the patch XML's length at
        bytes 4-8, the XML from byte 32)."""
        import xml.etree.ElementTree as ET

        found = re.search(rb'<IComponent>(\d+)\.([^<]*)</IComponent>', state)
        assert found, 'no component in the state'
        alphabet = '.ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+'
        blob, pos = bytearray(int(found[1])), 0
        for ch in found[2].decode('ascii'):
            v = alphabet.index(ch)
            for b in range(6):
                if v >> b & 1 and (pos + b) // 8 < len(blob):
                    blob[(pos + b) // 8] |= 1 << ((pos + b) % 8)
            pos += 6
        assert blob[:4] == b'sub3', bytes(blob[:4])
        return ET.fromstring(bytes(blob[32 : 32 + int.from_bytes(blob[4:8], 'little')]))

    def patch_changes(a, b):
        """Every difference between two Surge XT states' patches: [(element, attribute or 'text', in a, in b)]; the two
        must hold the same elements at the same places, each named by its tag and its position under its parent all the
        way up (a sequence of tags alone let an element moved inside its neighbour pass)."""

        def placed(e, where):
            yield where, e
            for i, child in enumerate(e):
                yield from placed(child, f'{where}/{i}:{child.tag}')

        ra, rb = surge_patch(a), surge_patch(b)
        x, y = dict(placed(ra, ra.tag)), dict(placed(rb, rb.tag))  # the root by its own tag too (a renamed root passed)
        assert list(x) == list(y), 'the patches hold other elements, or hold them elsewhere'
        out = []
        for where, e in x.items():
            f = y[where]
            out += [
                (e.tag, k, e.attrib.get(k), f.attrib.get(k))
                for k in sorted(set(e.attrib) | set(f.attrib))
                if e.attrib.get(k) != f.attrib.get(k)
            ]
            if (e.text or '').strip() != (f.text or '').strip() or (e.tail or '').strip() != (f.tail or '').strip():
                out.append((e.tag, 'text', e.text, f.text))
        return out

    def vst3_instrument_through_the_general_host():
        # With the installed Surge XT as the plugin: add-vst3 loads nothing; a part without a state is refused;
        # vst3 setup writes the state and the builder line; the render plays it through the general host, the first take
        # twice for its repeat; a label edit keeps the take; the forwarded messages leave out bank, program and the bend RPN
        from musiclib import render as renderer, vst3
        from musiclib.audio import load_config

        if not S.get('config'):
            raise AssertionError('needs a configuration')
        base = load_config(S['config'])
        if not base.get('surge') or not base.get('pedalboard'):
            return {'skipped': 'the configuration has no Surge XT and pedalboard'}
        env = {k: v for k, v in os.environ.items() if k != 'MUSIC_SKILL_CONFIG'}
        cfg = work / 'v3_cfg.json'
        if not cfg.exists():
            r = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS / 'studio.py'),
                    'add-vst3',
                    *vst3_args(base['surge']['path']),
                    '--name',
                    'surge_vst3',
                    '--license',
                    'GPL-3.0-or-later',
                    '--source',
                    'the configured Surge XT',
                    '--config',
                    str(S['config']),
                    '--output',
                    str(cfg),
                ],
                capture_output=True,
                text=True,
                env=env,
            )
            assert r.returncode == 0 and 'nothing loaded' in r.stdout, r.stderr
        folder = work / 'v3_piece'
        folder.mkdir(exist_ok=True)
        p = example()
        keys = next(t for t in p['tracks'] if t['id'] == 'piano')
        for k in ('program', 'bank'):
            keys.pop(k, None)
        keys.update(engine='vst3', vst3={'plugin': 'surge_vst3'})
        keys['performance']['bend'] = [[0, 0], [1, 0.5], [2, 0]]
        save_json(folder / 'song.json', p)
        try:
            renderer.render(
                folder / 'song.json', work / 'v3_nostate', cfg, work / 'v3_cache', draft=True, quiet=('summary',)
            )
            raise AssertionError('a part without a state rendered')
        except ValueError as e:
            assert 'no state yet' in str(e), e
        r = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / 'studio.py'),
                'vst3',
                'setup',
                'surge_vst3',
                '--project',
                str(folder / 'song.json'),
                '--part',
                'piano',
                '--sound',
                'Surge default',
                '--config',
                str(cfg),
                '--output',
                str(folder / 'song_set.json'),
            ],
            capture_output=True,
            text=True,
            env=env,
        )
        assert r.returncode == 0 and "vst3={'plugin': 'surge_vst3', 'state': '" in r.stdout, r.stderr
        q = json.loads((folder / 'song_set.json').read_text(encoding='utf-8'))
        sha = next(t for t in q['tracks'] if t['id'] == 'piano')['vst3']['state']
        assert vst3.state_file(folder, sha).is_file()
        # a failed setup says the host's own message alone: what a plugin prints on loading stays in the log (acceptance,
        # 2026-12-06: Dexed's banner came before the message)
        r = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / 'studio.py'),
                'vst3',
                'setup',
                'surge_vst3',
                '--project',
                str(folder / 'song.json'),
                '--part',
                'piano',
                '--sound',
                'x',
                '--param',
                'no_such_parameter=1',
                '--config',
                str(cfg),
                '--output',
                str(folder / 'song_bad.json'),
            ],
            capture_output=True,
            text=True,
            env=env,
        )
        assert r.returncode != 0 and "vst3_setup failed: the plugin has no parameter 'no_such_parameter'" in r.stderr, (
            r.stderr
        )
        assert 'Traceback' not in r.stderr and len(r.stderr) < 3500 and not (folder / 'song_bad.json').exists(), (
            r.stderr
        )
        assert 'studio.py vst3 params lists' in r.stderr, r.stderr  # where the names are
        # Surge XT shows its defaults after a restore while the restored state plays the change, so a
        # value it keeps was refused ("did not keep"); its state is checked instead, and the setup says so
        r = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / 'studio.py'),
                'vst3',
                'setup',
                'surge_vst3',
                '--project',
                str(folder / 'song.json'),
                '--part',
                'piano',
                '--sound',
                'quieter',
                '--param',
                'global_volume=-6',
                '--config',
                str(cfg),
                '--output',
                str(folder / 'song_quiet.json'),
            ],
            capture_output=True,
            text=True,
            env=env,
        )
        assert r.returncode == 0 and 'checked as part of the saved state' in r.stdout, (r.stdout, r.stderr)
        assert 'Set: global_volume = -6' in r.stdout, r.stdout
        # the same setting applied again to the state that holds it changed nothing and was refused; it is the
        # state's already (moved away, it changes the state; set again, the state is the same bytes)
        r = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / 'studio.py'),
                'vst3',
                'setup',
                'surge_vst3',
                '--project',
                str(folder / 'song_quiet.json'),
                '--part',
                'piano',
                '--sound',
                'quieter',
                '--param',
                'global_volume=-6',
                '--config',
                str(cfg),
                '--output',
                str(folder / 'song_quiet_again.json'),
            ],
            capture_output=True,
            text=True,
            env=env,
        )
        assert (
            r.returncode == 0 and 'checked as part of the saved state' in r.stdout and 'held them already' in r.stdout
        ), (r.stdout, r.stderr)
        quiet = lambda f: next(
            t for t in json.loads((folder / f).read_text(encoding='utf-8'))['tracks'] if t['id'] == 'piano'
        )['vst3']['state']
        assert quiet('song_quiet_again.json') == quiet('song_quiet.json')  # the same state: nothing changed
        # A setup changes only what it is asked to set.  0.14's host built every parameter to set one, which left
        # Surge XT's fx_disable at -2147483648 in every state set with a value, marked a patch that already held the
        # value asked as changed, and read a filter subtype's choices before its type was set (and refused Clean).
        default_state = vst3.state_file(folder, sha).read_bytes()
        changed = patch_changes(default_state, vst3.state_file(folder, quiet('song_quiet.json')).read_bytes())
        # the value set, the patch marked edited
        assert [(e, k) for e, k, _, _ in changed] == [('volume', 'value'), ('isDirty', 'v')], changed
        assert float(changed[0][3]) == -6.0 and changed[1][3] == '1', changed
        r = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / 'studio.py'),
                'vst3',
                'setup',
                'surge_vst3',
                '--project',
                str(folder / 'song.json'),
                '--part',
                'piano',
                '--sound',
                'unity',
                '--param',
                'global_volume=0',
                '--config',
                str(cfg),
                '--output',
                str(folder / 'song_unity.json'),
            ],
            capture_output=True,
            text=True,
            env=env,
        )
        assert r.returncode == 0, (r.stdout, r.stderr)
        assert quiet('song_unity.json') == sha  # the value the patch holds: the default state, byte for byte
        r = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / 'studio.py'),
                'vst3',
                'setup',
                'surge_vst3',
                '--project',
                str(folder / 'song.json'),
                '--part',
                'piano',
                '--sound',
                'clean filter',
                '--param',
                'a_filter_1_type=LP 12 dB',
                '--param',
                'a_filter_1_subtype=Clean',
                '--config',
                str(cfg),
                '--output',
                str(folder / 'song_filter.json'),
            ],
            capture_output=True,
            text=True,
            env=env,
        )
        assert r.returncode == 0, (r.stdout, r.stderr)  # the subtype set after its type takes the type's choices
        changed = patch_changes(default_state, vst3.state_file(folder, quiet('song_filter.json')).read_bytes())
        assert [(e, k, v) for e, k, _, v in changed] == [
            ('a_filter1_type', 'value', '1'),
            ('a_filter1_subtype', 'value', '2'),
            ('isDirty', 'v', '1'),
        ], changed
        # the saved filter set again on the state that holds it was refused: the subtype, moved away to one its type lacks,
        # changed nothing, which read as a parameter the plugin keeps nowhere; a subtype its type has is tried, and the
        # same bytes are saved (the pair, and the subtype alone)
        for out, again in (
            ('song_filter_again.json', ('--param', 'a_filter_1_type=LP 12 dB', '--param', 'a_filter_1_subtype=Clean')),
            ('song_filter_subtype.json', ('--param', 'a_filter_1_subtype=Clean')),
        ):
            r = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS / 'studio.py'),
                    'vst3',
                    'setup',
                    'surge_vst3',
                    '--project',
                    str(folder / 'song_filter.json'),
                    '--part',
                    'piano',
                    '--sound',
                    'clean filter',
                    *again,
                    '--config',
                    str(cfg),
                    '--output',
                    str(folder / out),
                ],
                capture_output=True,
                text=True,
                env=env,
            )
            assert r.returncode == 0 and 'held them already' in r.stdout, (out, r.stdout, r.stderr)
            assert quiet(out) == quiet('song_filter.json'), out
        # a text the plugin lists for values it does not offer (a filter's subtype 'None' where the type has subtypes) was
        # reported as set while the patch held the type's last subtype, Clean: on the saved Clean, alone and beside the
        # second filter's Clean, and on a filter saved Standard, which it changed to Clean.  It is refused with the text the
        # state keeps it as, and nothing is saved
        pair = (
            '--param',
            'a_filter_1_type=LP 12 dB',
            '--param',
            'a_filter_1_subtype={0}',
            '--param',
            'a_filter_2_type=LP 12 dB',
            '--param',
            'a_filter_2_subtype={0}',
        )
        for subtype, out in (('Clean', 'song_pair_clean.json'), ('Standard', 'song_pair_standard.json')):
            r = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS / 'studio.py'),
                    'vst3',
                    'setup',
                    'surge_vst3',
                    '--project',
                    str(folder / 'song.json'),
                    '--part',
                    'piano',
                    '--sound',
                    'pair',
                    *(p.format(subtype) for p in pair),
                    '--config',
                    str(cfg),
                    '--output',
                    str(folder / out),
                ],
                capture_output=True,
                text=True,
                env=env,
            )
            assert r.returncode == 0, (out, r.stdout, r.stderr)
        r = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / 'studio.py'),
                'vst3',
                'params',
                'surge_vst3',
                '--project',
                str(folder / 'song_pair_clean.json'),
                '--part',
                'piano',
                '--find',
                'a_filter_1_subtype',
                '--json',
                '--config',
                str(cfg),
            ],
            capture_output=True,
            text=True,
            env=env,
        )
        # the plugin's own list
        assert r.returncode == 0 and '"None"' in r.stdout and '"Clean"' in r.stdout, (r.stdout, r.stderr)
        for given, asked, out in (
            ('song_pair_clean.json', ('--param', 'a_filter_1_subtype=None'), 'song_none.json'),
            (
                'song_pair_clean.json',
                ('--param', 'a_filter_1_subtype=None', '--param', 'a_filter_2_subtype=Clean'),
                'song_none_beside.json',
            ),
            ('song_pair_standard.json', ('--param', 'a_filter_1_subtype=None'), 'song_none_standard.json'),
        ):
            r = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS / 'studio.py'),
                    'vst3',
                    'setup',
                    'surge_vst3',
                    '--project',
                    str(folder / given),
                    '--part',
                    'piano',
                    '--sound',
                    'none',
                    *asked,
                    '--config',
                    str(cfg),
                    '--output',
                    str(folder / out),
                ],
                capture_output=True,
                text=True,
                env=env,
            )
            assert r.returncode != 0 and "keeps it as it keeps 'Clean'" in r.stderr and not (folder / out).exists(), (
                out,
                r.stdout,
                r.stderr,
            )
        # a value put back to the one the plugin shows after a restore moved nothing and was reported as set: -6 dB set
        # back to 0 dB left -6 dB in the patch.  Set through another value, the patch holds 0 dB and nothing else changed
        r = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / 'studio.py'),
                'vst3',
                'setup',
                'surge_vst3',
                '--project',
                str(folder / 'song_quiet.json'),
                '--part',
                'piano',
                '--sound',
                'unity again',
                '--param',
                'global_volume=0',
                '--config',
                str(cfg),
                '--output',
                str(folder / 'song_quiet_back.json'),
            ],
            capture_output=True,
            text=True,
            env=env,
        )
        assert r.returncode == 0 and 'checked as part of the saved state: they changed it' in r.stdout, (
            r.stdout,
            r.stderr,
        )
        changed = patch_changes(
            vst3.state_file(folder, quiet('song_quiet.json')).read_bytes(),
            vst3.state_file(folder, quiet('song_quiet_back.json')).read_bytes(),
        )
        assert [(e, k) for e, k, _, _ in changed] == [('volume', 'value')] and float(changed[0][3]) == 0.0, changed
        # a value the plugin keeps nowhere in its state (the host's bypass) was reported as set where another value changed
        # the state beside it: it is refused, and nothing is saved
        r = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / 'studio.py'),
                'vst3',
                'setup',
                'surge_vst3',
                '--project',
                str(folder / 'song.json'),
                '--part',
                'piano',
                '--sound',
                'x',
                '--param',
                'global_volume=-9',
                '--param',
                'bypass_surge_xt=Bypassed',
                '--config',
                str(cfg),
                '--output',
                str(folder / 'song_bypass.json'),
            ],
            capture_output=True,
            text=True,
            env=env,
        )
        assert (
            r.returncode != 0
            and 'did not keep bypass_surge_xt' in r.stderr
            and not (folder / 'song_bypass.json').exists()
        ), (r.stdout, r.stderr)
        # two switches set again were refused: moved halfway round, a switch at either end sat on its middle,
        # which it read as the value it held; moved to its other end, it changes the state, and the same bytes are saved
        switches = ('--param', 'a_osc_1_keytrack=false', '--param', 'a_osc_1_retrigger=true')
        for given, out in (('song.json', 'song_switch.json'), ('song_switch.json', 'song_switch_again.json')):
            r = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS / 'studio.py'),
                    'vst3',
                    'setup',
                    'surge_vst3',
                    '--project',
                    str(folder / given),
                    '--part',
                    'piano',
                    '--sound',
                    'switches',
                    *switches,
                    '--config',
                    str(cfg),
                    '--output',
                    str(folder / out),
                ],
                capture_output=True,
                text=True,
                env=env,
            )
            assert r.returncode == 0, (given, r.stdout, r.stderr)
        assert 'held them already' in r.stdout and quiet('song_switch_again.json') == quiet('song_switch.json'), (
            r.stdout
        )
        # and a switch put back to the end the plugin shows after a restore is moved there in the state (set to the end
        # the state holds first, which changes nothing, it changes the state when it is brought back)
        r = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / 'studio.py'),
                'vst3',
                'setup',
                'surge_vst3',
                '--project',
                str(folder / 'song_switch.json'),
                '--part',
                'piano',
                '--sound',
                'keytrack back',
                '--param',
                'a_osc_1_keytrack=true',
                '--config',
                str(cfg),
                '--output',
                str(folder / 'song_switch_back.json'),
            ],
            capture_output=True,
            text=True,
            env=env,
        )
        assert r.returncode == 0, (r.stdout, r.stderr)
        changed = patch_changes(
            vst3.state_file(folder, quiet('song_switch.json')).read_bytes(),
            vst3.state_file(folder, quiet('song_switch_back.json')).read_bytes(),
        )
        assert [(e, k, v) for e, k, _, v in changed] == [('a_osc1_keytrack', 'value', '1')], changed
        # a selector with its control after it, set again on the state that holds both, was refused: to show that the state
        # held them the selector was moved on the sound itself, which put its control back.  Each value has its own proof
        osc = ('--param', 'a_osc_1_type=Classic', '--param', 'a_osc_1_shape=40')
        for given, out in (('song.json', 'song_osc.json'), ('song_osc.json', 'song_osc_again.json')):
            r = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS / 'studio.py'),
                    'vst3',
                    'setup',
                    'surge_vst3',
                    '--project',
                    str(folder / given),
                    '--part',
                    'piano',
                    '--sound',
                    'shape',
                    *osc,
                    '--config',
                    str(cfg),
                    '--output',
                    str(folder / out),
                ],
                capture_output=True,
                text=True,
                env=env,
            )
            assert r.returncode == 0, (given, r.stdout, r.stderr)
        assert 'held them already' in r.stdout and quiet('song_osc_again.json') == quiet('song_osc.json'), r.stdout
        # a parameter that exists only under another's value may come later than the value: a wavetable's morph, asked for
        # after the oscillator's type in one command, was said to be missing
        r = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / 'studio.py'),
                'vst3',
                'setup',
                'surge_vst3',
                '--project',
                str(folder / 'song.json'),
                '--part',
                'piano',
                '--sound',
                'wavetable',
                '--param',
                'a_osc_1_type=Wavetable',
                '--param',
                'a_osc_1_morph=75',
                '--config',
                str(cfg),
                '--output',
                str(folder / 'song_wavetable.json'),
            ],
            capture_output=True,
            text=True,
            env=env,
        )
        assert r.returncode == 0 and 'a_osc_1_morph = 75' in r.stdout, (r.stdout, r.stderr)
        # a control shown on a grid of numbers (Surge XT's detune in cents, its envelope times from
        # ms to s) took only the exact text of one of its steps; a number in the units it shows, or with a unit word, now sets
        # the nearest step, a grid that changes units asks for the unit, and the setup says what it set
        r = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / 'studio.py'),
                'vst3',
                'setup',
                'surge_vst3',
                '--project',
                str(folder / 'song.json'),
                '--part',
                'piano',
                '--sound',
                'grid',
                '--param',
                'a_osc_1_unison_detune=14',
                '--param',
                'a_amp_eg_release=400 ms',
                '--config',
                str(cfg),
                '--output',
                str(folder / 'song_grid.json'),
            ],
            capture_output=True,
            text=True,
            env=env,
        )
        assert r.returncode == 0 and 'a_osc_1_unison_detune = 14.00 cents' in r.stdout, (r.stdout, r.stderr)
        release = re.search(r'a_amp_eg_release = ([0-9.]+) ms', r.stdout)
        # the step nearest 400 ms (the grid's steps there: about 1%)
        assert release and abs(float(release[1]) - 400) < 12, r.stdout
        r = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / 'studio.py'),
                'vst3',
                'setup',
                'surge_vst3',
                '--project',
                str(folder / 'song.json'),
                '--part',
                'piano',
                '--sound',
                'x',
                '--param',
                'a_amp_eg_release=400',
                '--config',
                str(cfg),
                '--output',
                str(folder / 'song_unitless.json'),
            ],
            capture_output=True,
            text=True,
            env=env,
        )
        assert r.returncode != 0 and 'give the unit' in r.stderr and not (folder / 'song_unitless.json').exists(), (
            r.stderr
        )
        r = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / 'studio.py'),
                'vst3',
                'params',
                'surge_vst3',
                '--config',
                str(cfg),
                '--find',
                'global_volume',
                '--json',
            ],
            capture_output=True,
            text=True,
            env=env,
        )
        listed = json.loads(r.stdout) if r.returncode == 0 else []
        assert (
            [x['name'] for x in listed] == ['global_volume'] and listed[0]['takes'] and listed[0]['shown'] is not None
        ), (listed, r.stderr)
        # doctor names the configured VST3 plugins, each binary checked by its hash, none loaded
        r = subprocess.run(
            [sys.executable, str(SCRIPTS / 'studio.py'), 'doctor', '--config', str(cfg)],
            capture_output=True,
            text=True,
            env=env,
        )
        assert (
            r.returncode == 0
            and 'VST3 plugin surge_vst3 | GPL-3.0-or-later | its binary matches its configured SHA-256' in r.stdout
        ), (r.stdout[-800:], r.stderr)
        assert not base.get('surge_fx') or '19 effect types and the Airwindows algorithms' in r.stdout, r.stdout[-800:]
        r = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / 'studio.py'),
                'start',
                str(work / 'v3_started'),
                '--title',
                'V',
                '--section',
                'a:4',
                '--part',
                'lead melody vst3:surge_vst3',
                '--config',
                str(cfg),
            ],
            capture_output=True,
            text=True,
            env=env,
        )
        assert r.returncode == 0 and "engine='vst3', vst3={'plugin': 'surge_vst3'}" in (
            work / 'v3_started' / 'compose.py'
        ).read_text(encoding='utf-8'), r.stderr
        renderer.render(
            folder / 'song_set.json', work / 'v3_r1', cfg, work / 'v3_cache', draft=True, quiet=('summary',)
        )
        r1 = {x['track']: x for x in json.loads((work / 'v3_r1' / 'stem_receipts.json').read_text(encoding='utf-8'))}
        assert vst3.state_file(work / 'v3_r1', sha).is_file()  # the render's project carries its state
        # the report names the plugin that played the part, by hash, and no path of this machine
        from musiclib.render import LOCAL_PATH

        rep1 = json.loads((work / 'v3_r1' / 'report.json').read_text(encoding='utf-8'))
        played = rep1['dependencies']['parts']['piano']['vst3']
        assert (
            played['binary'] == json.loads(cfg.read_text(encoding='utf-8'))['vst3']['surge_vst3']['executable_sha256']
            and played['state'] == sha
        ), played

        def strings(x):
            if isinstance(x, dict):
                for v in x.values():
                    yield from strings(v)
            elif isinstance(x, list):
                for v in x:
                    yield from strings(v)
            elif isinstance(x, str):
                yield x

        assert not [v for v in strings(rep1['dependencies']) if LOCAL_PATH.match(v)], rep1['dependencies']
        repeat = json.loads((work / 'v3_cache' / r1['piano']['cache_key'] / 'vst3.json').read_text(encoding='utf-8'))[
            'repeat'
        ]
        assert repeat in ('exact', 'varying')
        relabelled = copy.deepcopy(q)
        next(t for t in relabelled['tracks'] if t['id'] == 'piano')['vst3']['sound'] = 'another name'
        save_json(folder / 'song_relabelled.json', relabelled)
        renderer.render(
            folder / 'song_relabelled.json', work / 'v3_r2', cfg, work / 'v3_cache', draft=True, quiet=('summary',)
        )
        r2 = {x['track']: x for x in json.loads((work / 'v3_r2' / 'stem_receipts.json').read_text(encoding='utf-8'))}
        assert r2['piano']['cache_hit'] and r2['piano']['cache_key'] == r1['piano']['cache_key']
        evts = vst3.events(q, next(t for t in q['tracks'] if t['id'] == 'piano'), work / 'v3_cache')
        kinds = [bytes.fromhex(h) for h, _ in evts]
        assert not any(b[0] >> 4 == 12 for b in kinds) and not any(b[0] >> 4 == 11 and b[1] in (0, 32) for b in kinds)
        # the bend range's selectors (its null goes)
        assert not any(b[0] >> 4 == 11 and b[1] in (100, 101) and b[2] == 0 for b in kinds)
        assert any(b[0] >> 4 == 14 for b in kinds) and any(b[0] >> 4 == 9 for b in kinds)  # the bend and the notes go
        # The check measures and writes the state's profile (in a folder of this run's own); review asks a range question
        # only at a repeatable silence at a note's own key and velocity: none here, then one written into a profile copy
        from musiclib import vst3check
        from musiclib.review import review

        profiles = work / 'v3_profiles'
        r = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / 'studio.py'),
                'vst3',
                'check',
                'surge_vst3',
                '--project',
                str(folder / 'song_set.json'),
                '--part',
                'piano',
                '--config',
                str(cfg),
                '--profiles',
                str(profiles),
                '--json',
            ],
            capture_output=True,
            text=True,
            env=env,
        )
        assert r.returncode == 0, r.stderr
        report = json.loads(r.stdout)
        assert (
            report['probed_notes'] > 0
            and report['host_tempo'] == 'not provided'
            and 'pedal' in report['not_measured']
            and 'pitch' not in report['not_measured']
        )
        # the part's own
        assert report['performance'] and len(report['performance']['events_sha256']) == 64, report.get('performance')
        # at the render's length, kept by its messages and length; each silent note confirmed without it
        assert report['performance']['frames'] > 0 and report['performance']['repeat'] in ('exact', 'varying'), report[
            'performance'
        ]
        assert (
            vst3check.performance_key(report['performance']['events_sha256'], report['performance']['frames'])
            in report['performances']
        )
        assert report['performance']['repeat'] == 'exact' or report['performance']['silent'] == []
        # pitch and the bend range: Surge XT's default sound at its keys, its wheel over its own 2 semitones
        assert report['pitch']['octave'] == 'at pitch' and len(report['pitch']['keys']) == 3, report['pitch']
        assert all(
            (report['bend_range'][w]['state'], report['bend_range'][w]['semitones']) == ('measured', 2)
            for w in ('up', 'down')
        ), report['bend_range']
        assert (
            report['primed_against_unprimed']['state'] in ('same', 'differs', 'insufficient evidence')
            and 'primed against unprimed' not in report['not_measured']
        )
        cfgd = {**load_config(cfg), 'vst3_profiles': str(profiles)}
        reviewed = review(q, work / 'v3_review_a', cfgd)
        assert 'vst3_unchecked' not in reviewed and 'vst3_unmeasured' not in reviewed, (
            reviewed.get('vst3_unchecked'),
            reviewed.get('vst3_unmeasured'),
        )
        # a part checked and then changed (another tail) was passed over in silence; it is named
        from musiclib.summary import review as told

        later = copy.deepcopy(q)
        later['clock']['tail_seconds'] = float(q['clock'].get('tail_seconds', 2)) + 1.5
        stale = review(later, work / 'v3_review_stale', cfgd)
        assert stale.get('vst3_unmeasured') == ['piano'] and 'vst3_unchecked' not in stale, (
            stale.get('vst3_unmeasured'),
            stale.get('vst3_unchecked'),
        )
        assert 'Checked before a change: piano' in told(stale, work / 'v3_review_stale'), 'the summary names the part'
        # review and round take vst3 check's --profiles; without them review names the part it found no
        # profile for (a home with no profiles folder)
        bare_home = work / 'v3_bare_home'
        bare_home.mkdir(exist_ok=True)
        home_env = {**env, 'USERPROFILE': str(bare_home), 'HOME': str(bare_home)}
        r = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / 'studio.py'),
                'review',
                str(folder / 'song_set.json'),
                '--output',
                str(work / 'v3_review_cli'),
                '--config',
                str(cfg),
                '--json',
            ],
            capture_output=True,
            text=True,
            env=home_env,
        )
        assert r.returncode == 0 and json.loads(r.stdout).get('vst3_unchecked') == ['piano'], r.stderr
        r = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / 'studio.py'),
                'review',
                str(folder / 'song_set.json'),
                '--output',
                str(work / 'v3_review_cli2'),
                '--config',
                str(cfg),
                '--profiles',
                str(profiles),
                '--json',
            ],
            capture_output=True,
            text=True,
            env=home_env,
        )
        assert r.returncode == 0 and 'vst3_unchecked' not in json.loads(r.stdout), r.stderr
        assert [x for x in reviewed['questions'] if x['id'].startswith('vst3_silent')] == [] or report['performance'][
            'silent'
        ]
        bare = copy.deepcopy(q)
        bp = next(t for t in bare['tracks'] if t['id'] == 'piano')
        bp['performance']['cc'] = []  # the probe's conditions: no controller, the bend at its centre,
        bp['performance'].pop('bend', None)
        bp['notes'] = bp['notes'][:1]  # and the note alone: one begun over another held key is not the probe's
        bp['performance']['notes'] = {bp['notes'][0]['id']: bp['performance']['notes'][bp['notes'][0]['id']]}
        # a profile marking that note silent in the part's own performance, as the render plays it: asked of while the
        # part's messages are those measured, and not once they change
        (work / 'v3_events').mkdir(exist_ok=True)
        _, bare_evts, bare_digest, bare_frames = vst3check.performed(bare, 'piano', cfgd, work / 'v3_events')
        first_note = vst3check.note_windows(bare_evts)[0]
        marked = work / 'v3_profiles_marked'
        marked.mkdir(exist_ok=True)
        save_json(
            marked / vst3check.profile_name(report['binary_sha256'], report['state_sha256'], report['component']),
            {
                **report,
                'performances': {
                    vst3check.performance_key(bare_digest, bare_frames): {
                        'events_sha256': bare_digest,
                        'frames': bare_frames,
                        'notes': 1,
                        'repeat': 'exact',
                        'silent': [[first_note[0], first_note[1], first_note[2]]],
                        'unconfirmed': 0,
                    }
                },
            },
        )
        reviewed = review(bare, work / 'v3_review_b', {**cfgd, 'vst3_profiles': str(marked)})
        assert 'vst3_silent:piano' in [x['id'] for x in reviewed['questions']], [x['id'] for x in reviewed['questions']]
        wheel = copy.deepcopy(bare)
        # not the probe's: unknown
        next(t for t in wheel['tracks'] if t['id'] == 'piano')['performance']['cc'] = [[0, 1, 127]]
        reviewed = review(wheel, work / 'v3_review_c', {**cfgd, 'vst3_profiles': str(marked)})
        assert 'vst3_silent:piano' not in [x['id'] for x in reviewed['questions']], [
            x['id'] for x in reviewed['questions']
        ]
        # copies carry their states: vst3 setup --output and revise into another folder render at once
        other = work / 'v3_other'
        other.mkdir(exist_ok=True)
        r = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / 'studio.py'),
                'vst3',
                'setup',
                'surge_vst3',
                '--project',
                str(folder / 'song_set.json'),
                '--part',
                'piano',
                '--sound',
                'again',
                '--config',
                str(cfg),
                '--output',
                str(other / 'set_again.json'),
            ],
            capture_output=True,
            text=True,
            env=env,
        )
        assert r.returncode == 0, r.stderr
        again_sha = next(
            t
            for t in json.loads((other / 'set_again.json').read_text(encoding='utf-8'))['tracks']
            if t['id'] == 'piano'
        )['vst3']['state']
        # the state survives a restore and a save
        assert again_sha == sha and vst3.state_file(other, sha).is_file(), (again_sha, sha)
        r = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / 'studio.py'),
                'revise',
                str(folder / 'song_set.json'),
                '--track',
                'piano',
                '--note',
                next(t for t in q['tracks'] if t['id'] == 'piano')['notes'][0]['id'],
                '--velocity',
                '90',
                '--output',
                str(work / 'v3_revised' / 'rev.json'),
            ],
            capture_output=True,
            text=True,
            env=env,
        )
        assert r.returncode == 0 and vst3.state_file(work / 'v3_revised', sha).is_file(), r.stderr
        # a project that names a plugin's style is read by vst3 check with the configuration's plugins
        pluginstall.add(
            str(SCRIPTS.parent / 'references' / 'plugin-example'),
            cfg,
            work / 'v3_cfg_pack.json',
            home() / 'v3_pack',
            yes=True,
        )
        from musiclib import plugins as plugin_registry

        snap = plugin_registry.snapshot_for(work / 'v3_cfg_pack.json')
        styled = {
            **copy.deepcopy(q),
            'style': 'example-pack:example/demo',
            'plugins': {'example-pack': snap.plugins['example-pack'].pin()},
        }
        save_json(folder / 'song_styled.json', styled)
        r = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / 'studio.py'),
                'vst3',
                'check',
                'surge_vst3',
                '--project',
                str(folder / 'song_styled.json'),
                '--part',
                'piano',
                '--config',
                str(work / 'v3_cfg_pack.json'),
                '--profiles',
                str(work / 'v3_profiles_styled'),
                '--json',
            ],
            capture_output=True,
            text=True,
            env=env,
        )
        assert r.returncode == 0, r.stderr
        return {
            'repeat': repeat,
            'label_edit_reused': True,
            'check_probes': report['probed_notes'],
            'copies_carry_states': True,
        }

    def vst3_effects_on_a_part_chain():
        # With Surge XT Effects' VST3 as the slot: the chain is applied once with its level returned; a pan edit
        # (after the chain) reuses the kept take, an EQ edit (before it) makes a new one, a label edit reuses the stem; a part
        # with mix.surge_fx and mix.vst3_fx together is refused in this build
        from musiclib import render as renderer, vst3
        from musiclib.audio import load_config

        if not S.get('config'):
            raise AssertionError('needs a configuration')
        base = load_config(S['config'])
        if not base.get('surge_fx') or not base.get('pedalboard'):
            return {'skipped': 'the configuration has no Surge XT Effects and pedalboard'}
        env = {k: v for k, v in os.environ.items() if k != 'MUSIC_SKILL_CONFIG'}
        cfg = work / 'v7_cfg.json'
        if not cfg.exists():
            r = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS / 'studio.py'),
                    'add-vst3',
                    *vst3_args(base['surge_fx']['path']),
                    '--name',
                    'fx_vst3',
                    '--license',
                    'GPL-3.0-or-later',
                    '--source',
                    'the configured Surge XT Effects',
                    '--config',
                    str(S['config']),
                    '--output',
                    str(cfg),
                ],
                capture_output=True,
                text=True,
                env=env,
            )
            assert r.returncode == 0, r.stderr
        folder = work / 'v7_piece'
        folder.mkdir(exist_ok=True)
        p = example()
        piano = next(t for t in p['tracks'] if t['id'] == 'piano')
        piano['mix']['vst3_fx'] = [{'plugin': 'fx_vst3'}]
        save_json(folder / 'song.json', p)
        r = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / 'studio.py'),
                'vst3',
                'setup',
                'fx_vst3',
                '--project',
                str(folder / 'song.json'),
                '--part',
                'piano',
                '--slot',
                '1',
                '--sound',
                'default',
                '--config',
                str(cfg),
                '--output',
                str(folder / 'set.json'),
            ],
            capture_output=True,
            text=True,
            env=env,
        )
        # the whole chain as the builder takes it (mix['vst3_fx'][0] = ... had to be translated by hand)
        assert (
            r.returncode == 0
            and "mix={'vst3_fx': [{'plugin': 'fx_vst3', 'state': '" in r.stdout
            and 'slot 1 of 1)' in r.stdout
        ), (r.stdout, r.stderr)
        q = json.loads((folder / 'set.json').read_text(encoding='utf-8'))
        # an effect is refused as a part's instrument before anything is saved, with the host's own message (acceptance with
        # real plugins, 2026-12-06: Dragonfly Hall Reverb was saved as one, and its render stopped with a traceback)
        inst = copy.deepcopy(p)
        lead = next(t for t in inst['tracks'] if t['id'] == 'lead')
        for k in ('program', 'bank'):
            lead.pop(k, None)
        lead.update(engine='vst3', vst3={'plugin': 'fx_vst3'})
        save_json(folder / 'fx_as_instrument.json', inst)
        r = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / 'studio.py'),
                'vst3',
                'setup',
                'fx_vst3',
                '--project',
                str(folder / 'fx_as_instrument.json'),
                '--part',
                'lead',
                '--sound',
                'not an instrument',
                '--config',
                str(cfg),
                '--output',
                str(folder / 'fx_as_instrument_set.json'),
            ],
            capture_output=True,
            text=True,
            env=env,
        )
        assert r.returncode != 0 and 'is an effect, which plays no notes' in r.stderr and 'Traceback' not in r.stderr, (
            r.stderr
        )
        assert not (folder / 'fx_as_instrument_set.json').exists()

        # headless setup keeps what it sets: a type and a parameter that exists only under it, in one command; a preset; and a
        # state set again unchanged comes back the same (the default state was saved, Distortion came back as
        # another type)
        def setup(out, *extra, project='song.json'):
            return subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS / 'studio.py'),
                    'vst3',
                    'setup',
                    'fx_vst3',
                    '--project',
                    str(folder / project),
                    '--part',
                    'piano',
                    '--slot',
                    '1',
                    '--sound',
                    out,
                    '--config',
                    str(cfg),
                    '--output',
                    str(folder / out),
                    *extra,
                ],
                capture_output=True,
                text=True,
                env=env,
            )

        def slot_state(name):
            return next(
                t for t in json.loads((folder / name).read_text(encoding='utf-8'))['tracks'] if t['id'] == 'piano'
            )['mix']['vst3_fx'][0]['state']

        r = setup('spring.json', '--param', 'fx_type=Spring Reverb', '--param', 'modulation_chaos=75')
        assert r.returncode == 0, r.stderr
        # the saved type set again on the state that holds it leaves what depends on it: this plugin shows what a restored
        # state holds, so the type is known held without a move (moved away and back on the sound being set, it had put the
        # chaos back to 0, and the pair set again was refused)
        for out, again in (
            ('spring_type.json', ('--param', 'fx_type=Spring Reverb')),
            ('spring_again.json', ('--param', 'fx_type=Spring Reverb', '--param', 'modulation_chaos=75')),
        ):
            r = setup(out, *again, project='spring.json')
            assert r.returncode == 0 and slot_state(out) == slot_state('spring.json'), (out, r.stdout, r.stderr)
        r = setup('dist.json', '--param', 'fx_type=Distortion')
        assert r.returncode == 0, r.stderr
        r = setup('dist_again.json', project='dist.json')
        assert r.returncode == 0 and slot_state('dist_again.json') == slot_state('dist.json') != slot_state(
            'set.json'
        ), r.stderr
        preset = folder / 'chorus.vstpreset'
        # pedalboard loads a bundle by its folder on Linux and macOS and by the binary inside it on Windows, as vst3.locate
        # gives it (0.14's second CI run: the Ubuntu jobs gave it the .so inside the bundle, which its scan refused)
        loadable = str(base['surge_fx']['binary'] if os.name == 'nt' else base['surge_fx']['path'])
        made = subprocess.run(
            [
                sys.executable,
                '-B',
                '-c',
                'import sys; sys.path.insert(0, sys.argv[1]); import numpy as np, pedalboard\n'
                'p = pedalboard.load_plugin(sys.argv[2]); par = p.parameters["fx_type"]\n'
                'k = next(k for k, v in par.ranges.items() if v == "Chorus"); par.raw_value = (k[0] + k[1]) / 2\n'
                'p(np.zeros((2, 512), np.float32), sample_rate=48000, buffer_size=512, reset=False)\n'
                'open(sys.argv[3], "wb").write(p.preset_data)',
                str(base['pedalboard']['path']),
                loadable,
                str(preset),
            ],
            capture_output=True,
            text=True,
            env=env,
        )
        assert made.returncode == 0, made.stderr
        r = setup('chorus.json', '--preset', str(preset))
        assert r.returncode == 0 and slot_state('chorus.json') != slot_state('set.json'), r.stderr
        # the plugin's own default as a preset is taken (it was refused as "not taken up"), and a listed value of
        # a continuous control is set where it shows that value (a delay time's middle showed another)
        default_preset, listed = folder / 'default.vstpreset', folder / 'listed.txt'
        made = subprocess.run(
            [
                sys.executable,
                '-B',
                '-c',
                'import sys; sys.path.insert(0, sys.argv[1]); import numpy as np, pedalboard\n'
                'p = pedalboard.load_plugin(sys.argv[2]); p(np.zeros((2, 512), np.float32), sample_rate=48000, buffer_size=512, reset=False)\n'
                'open(sys.argv[3], "wb").write(p.preset_data)\n'
                'values = list(p.parameters["delay_time_left"].ranges.values())\n'
                'open(sys.argv[4], "w", encoding="utf-8").write(str(values[len(values) // 2]))',
                str(base['pedalboard']['path']),
                loadable,
                str(default_preset),
                str(listed),
            ],
            capture_output=True,
            text=True,
            env=env,
        )
        assert made.returncode == 0, made.stderr
        r = setup('default_preset.json', '--preset', str(default_preset))
        assert r.returncode == 0 and slot_state('default_preset.json') == slot_state('set.json'), r.stderr
        r = setup('delay.json', '--param', f'delay_time_left={listed.read_text(encoding="utf-8")}')
        assert r.returncode == 0, r.stderr
        # a copy that cannot carry another part's state writes nothing, not even the new state; a part whose own state is
        # missing is set anew from a preset
        two = copy.deepcopy(q)
        bass = next(t for t in two['tracks'] if t['id'] == 'bass')
        bass['mix']['vst3_fx'] = [{'plugin': 'fx_vst3', 'state': 'd' * 64}]
        save_json(folder / 'two.json', two)
        states_before = sorted((folder / vst3.STATES).iterdir())
        r = setup('two_out.json', '--param', 'fx_type=Chorus', project='two.json')
        assert (
            r.returncode == 2
            and not (folder / 'two_out.json').exists()
            and sorted((folder / vst3.STATES).iterdir()) == states_before
        ), r.stderr
        lost = copy.deepcopy(q)
        next(t for t in lost['tracks'] if t['id'] == 'piano')['mix']['vst3_fx'][0]['state'] = 'e' * 64
        save_json(folder / 'lost.json', lost)
        r = setup('lost_preset.json', '--preset', str(preset), project='lost.json')
        assert r.returncode == 0 and slot_state('lost_preset.json') == slot_state('chorus.json'), r.stderr
        # a missing state two parts share stays a missing state for the part not set
        shared = copy.deepcopy(q)
        for tid in ('piano', 'bass'):
            next(t for t in shared['tracks'] if t['id'] == tid)['mix']['vst3_fx'] = [
                {'plugin': 'fx_vst3', 'state': 'f' * 64}
            ]
        save_json(folder / 'shared.json', shared)
        states_before = sorted((folder / vst3.STATES).iterdir())
        r = setup('shared_out.json', '--preset', str(preset), project='shared.json')
        assert (
            r.returncode == 2
            and not (folder / 'shared_out.json').exists()
            and sorted((folder / vst3.STATES).iterdir()) == states_before
        ), r.stderr
        # an effect's profile holds the identity an instrument's does, and says what it does not measure
        r = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / 'studio.py'),
                'vst3',
                'check',
                'fx_vst3',
                '--project',
                str(folder / 'set.json'),
                '--part',
                'piano',
                '--slot',
                '1',
                '--config',
                str(cfg),
                '--profiles',
                str(work / 'v7_profiles'),
                '--json',
            ],
            capture_output=True,
            text=True,
            env=env,
        )
        assert r.returncode == 0, r.stderr
        fx_report = json.loads(r.stdout)
        assert fx_report['adapter_sha256'] and fx_report['pedalboard'] and fx_report['not_measured'], sorted(fx_report)

        def rendered(name, project):
            song = folder / f'{name}.json'
            save_json(song, project)
            renderer.render(song, work / f'v7_{name}', cfg, work / 'v7_cache', draft=True, quiet=('summary',))
            return {
                x['track']: x
                for x in json.loads((work / f'v7_{name}' / 'stem_receipts.json').read_text(encoding='utf-8'))
            }

        a = rendered('a', q)
        assert (
            a['piano']['vst3_fx']['state'] == 'applied'
            and a['piano']['vst3_fx']['take_reused'] is False
            and a['piano']['vst3_fx']['repeat'] in ('exact', 'varying')
        )
        # a label edit right after: the entry's kept stem is this one, and its key leaves labels out
        label = copy.deepcopy(q)
        next(t for t in label['tracks'] if t['id'] == 'piano')['mix']['vst3_fx'][0]['sound'] = 'another name'
        d = rendered('d', label)
        assert d['piano']['stem_reused'] is True
        panned = copy.deepcopy(q)
        next(t for t in panned['tracks'] if t['id'] == 'piano')['mix']['pan'] = 0.3
        b = rendered('b', panned)
        assert b['piano']['vst3_fx']['take_reused'] is True and not b['piano']['stem_reused']
        eq = copy.deepcopy(q)
        next(t for t in eq['tracks'] if t['id'] == 'piano')['mix']['eq'] = [
            {'type': 'peak', 'hz': 800, 'db': -3, 'q': 1}
        ]
        c = rendered('c', eq)
        assert c['piano']['vst3_fx']['take_reused'] is False
        both = copy.deepcopy(q)
        next(t for t in both['tracks'] if t['id'] == 'piano')['mix']['surge_fx'] = [{'type': 'chorus', 'params': {}}]
        rejects_with(ValueError, lambda: validate(both))
        # a chain that leaves the part silent fails and the entry keeps its valid take: the chain A, a failed edit, A again
        # reuses its stem, and its headphone version plays the same take
        heard = copy.deepcopy(q)
        heard['mix'].update(chain='bus', headphones=True)
        first = rendered('a_heard', heard)
        entry = work / 'v7_cache' / first['piano']['cache_key']
        kept_before = (entry / f'{vst3.FX_TAKE}.json').read_bytes()
        # a Vocoder whose input gate is at its top (0 dB) lets nothing through: a silence the chain makes, whatever its carrier
        # (the ungated Vocoder sounded on one machine)
        r = setup('mute.json', '--param', 'fx_type=Vocoder', '--param', 'input_gate=0', project='set.json')
        assert r.returncode == 0, r.stderr
        mute = copy.deepcopy(heard)
        next(t for t in mute['tracks'] if t['id'] == 'piano')['mix']['vst3_fx'][0]['state'] = slot_state('mute.json')
        try:
            rendered('mute', mute)
            raise AssertionError('a silent chain rendered')
        except ValueError as e:
            assert 'leaves it silent (slot 1' in str(e), e  # the slot that gave no output, named
        assert (entry / f'{vst3.FX_TAKE}.json').read_bytes() == kept_before  # the failed chain kept nothing
        again = rendered('a_heard_again', heard)
        centre = lambda name: (work / f'v7_{name}' / 'headphones' / 'centre' / 'stems' / 'piano.wav').read_bytes()
        assert again['piano']['stem_reused'] and centre('a_heard') == centre('a_heard_again'), again['piano']
        assert vst3.state_file(
            work / 'v7_a', next(t for t in q['tracks'] if t['id'] == 'piano')['mix']['vst3_fx'][0]['state']
        ).is_file()
        chain = json.loads((work / 'v7_a' / 'report.json').read_text(encoding='utf-8'))['dependencies']['parts'][
            'piano'
        ]['vst3_fx']
        # a setup naming another plugin than the slot holds says what the slot holds
        r = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / 'studio.py'),
                'vst3',
                'setup',
                'other_fx',
                '--project',
                str(folder / 'set.json'),
                '--part',
                'piano',
                '--slot',
                '1',
                '--sound',
                'x',
                '--config',
                str(cfg),
            ],
            capture_output=True,
            text=True,
            env=env,
        )
        assert (
            r.returncode != 0 and "that slot of the part's mix.vst3_fx holds 'fx_vst3', not 'other_fx'" in r.stderr
        ), r.stderr
        # params took slot 0, and a slot holding another plugin, and listed that plugin's defaults; it checks a
        # slot as setup does
        for name, slot, said in (
            ('fx_vst3', '0', 'no such slot'),
            ('other_fx', '1', "that slot of the part's mix.vst3_fx holds 'fx_vst3', not 'other_fx'"),
        ):
            r = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS / 'studio.py'),
                    'vst3',
                    'params',
                    name,
                    '--project',
                    str(folder / 'set.json'),
                    '--part',
                    'piano',
                    '--slot',
                    slot,
                    '--config',
                    str(cfg),
                ],
                capture_output=True,
                text=True,
                env=env,
            )
            assert r.returncode != 0 and said in r.stderr, (slot, r.stderr)
        assert (
            chain['slots'][0]['binary']
            == json.loads(cfg.read_text(encoding='utf-8'))['vst3']['fx_vst3']['executable_sha256']
        ), chain
        return {'level_change_db': a['piano']['vst3_fx']['level_change_db'], 'repeat': a['piano']['vst3_fx']['repeat']}

    return {
        'vst3_effects_on_a_part_chain': vst3_effects_on_a_part_chain,
        'vst3_instrument_through_the_general_host': vst3_instrument_through_the_general_host,
        'plugin_cases_through_the_cli': plugin_cases_through_the_cli,
        'plugin_fixes_of_review_p014a_hold': fixes_of_review_p014a,
        'plugin_fixes_of_review_p014c_hold': fixes_of_review_p014c,
        'plugin_fixes_of_review_p014d_hold': fixes_of_review_p014d,
        'plugin_fixes_of_review_p014e_hold': fixes_of_review_p014e,
        'plugin_fixes_of_review_p014f_hold': fixes_of_review_p014f,
        'plugin_fixes_of_review_p014g_hold': fixes_of_review_p014g,
        'plugin_fixes_of_review_p014h_hold': fixes_of_review_p014h,
        'plugin_fixes_of_review_p014i_hold': fixes_of_review_p014i,
        'plugin_fixes_of_walkthrough_014b_hold': fixes_of_walkthrough_014b,
        'plugin_fixes_of_walkthrough_014c_hold': fixes_of_walkthrough_014c,
        'plugin_fixes_of_walkthrough_014d_hold': fixes_of_walkthrough_014d,
        'trusted_install_offline': trusted_install_offline,
        'vst3_check_reads_pitch_and_bend_range': vst3_check_reads_pitch_and_bend_range,
        'vst3_host_limits_hangs_and_crashes': vst3_host_limits_hangs_and_crashes,
        'vst3_host_compensates_reported_latency': vst3_host_compensates_reported_latency,
        'sfizz_engine_with_a_stand_in': sfizz_engine_with_a_stand_in,
        'sfizz_s3_fixture_events_and_native_tones': sfizz_s3_fixture,
        'render_folder_contract_says_what_it_wrote': contract_says_what_it_wrote,
        'code_plugin_runs_on_opt_in_and_stops_its_tree': code_runs_on_opt_in,
        'expression_refuses_values_it_does_not_read': expression_keys,
        'plugin_manifest_payload_and_entries_are_checked': manifest_and_payload,
        'plugin_registry_merges_kinds_and_threads_see_it': registry_kinds_and_threads,
        'plugin_pins_are_declared_kept_and_checked': pins_declared_kept_checked,
        'plugin_commands_write_new_configurations': commands_write_new_configs,
        'core_projects_read_alike_with_plugins_on_off_broken': core_alike_on_off_broken,
        'plugin_style_and_preset_named_on_the_command_line': start_style_and_names,
    }
