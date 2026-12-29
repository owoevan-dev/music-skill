"""selfcheck.py's checks of 0.14's plugins: the manifest and the payload, the kinds'
validators, the registry held for a command (its threads included), the playback copy, the pins a composition script
declares, the historical reads, the commands that write new configurations, and core projects read alike with plugins
on, off and broken.

Every plugin here is a test pack built in the work folder (make_pack); nothing is fetched."""

import contextlib
import copy
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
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
# a part's own envelope over the reed's: the fixture's parts override a field the patch has, so the order of the two is held
PART_AMP = {'attack': 0.05, 'decay': 0.3, 'sustain': 0.6, 'release': 0.4}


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


STAND_IN = """import hashlib, json, math, os, re, struct, sys, time
import numpy as np
args = dict(zip(sys.argv[1::2], sys.argv[2::2]))
main, out, mid = args['--sfz'], args['--wav'], args['--midi']
rate = int(args.get('--samplerate', '48000'))
kind = os.path.basename(main)
here = os.path.dirname(os.path.abspath(__file__))
# the SFZ text with what it includes, wherever on a line sfizz takes an #include, and the last word on how samples are read
def text_of(path):
    text = open(path, encoding='utf-8', errors='replace').read()
    def pulled(m):
        part = os.path.join(os.path.dirname(main), m[1])
        if os.path.exists(part):
            return text_of(part)
        print('Parse error in "' + kind + '" at line 1: Cannot open file for reading: ' + part)
        return ''
    return re.sub(r'#include[ \\t]*"([^"]+)"', pulled, re.sub(r'//.*|/[*](.|\\n)*?[*]/', ' ', text))
text = text_of(main)
found = sum(os.path.exists(os.path.join(os.path.dirname(main), m)) for m in re.findall(r'sample=(\\S+)', text))
whole = ([''] + re.findall(r'hint_ram_based=(\\d)', text))[-1] == '1'
if '-v' in sys.argv and kind != 'mute.sfz':
    print(found, 'regions in the SFZ.')
copied = main.find('.sfizz_copy')
if copied >= 0 and kind == 'home.sfz':
    sys.exit('it plays at home only')
if copied >= 0 and os.path.exists(os.path.join(here, 'watch')):  # what this copy holds, and how many lie there with it
    top = main[:copied + len('.sfizz_copy')]
    held = [os.path.join(d, n) for d, _, names in os.walk(top) for n in names]
    digest = lambda f: hashlib.sha256(open(f, 'rb').read()).hexdigest()
    row = {os.path.relpath(f, top).replace(os.sep, '/'): digest(f) for f in held}
    beside = [n for n in os.listdir(os.path.dirname(top)) if n.endswith('.sfizz_copy')]
    with open(os.path.join(here, 'watched.jsonl'), 'a') as f:
        f.write(json.dumps({'main': os.path.relpath(main, top).replace(os.sep, '/'), 'files': row, 'copies': len(beside)}) + '\\n')
    time.sleep(0.5)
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
if kind == 'none.sfz' and spans:  # it ends well and has written nothing
    sys.exit(0)
n = int(math.ceil((max((e for _, e, _, _ in spans), default=0) + release) * rate))
y = np.zeros(n)
for s, e, key, vel in spans:
    a, cut = int(s * rate), int(e * rate)
    b = min(n, int((e + release) * rate))
    if b <= a:
        continue
    k = np.arange(a, b)
    env = np.minimum(1.0, (k - a) / 480) * np.where(k < cut, 1.0, np.maximum(0.0, 1 - (k - cut) / (release * rate)))
    if kind == 'race.sfz' and not whole:  # the rest of its sample came too late: the note ends with what was read first
        env = np.where(k < a + 8192, env, 0.0)
    y[a:b] += 0.15 * (vel / 127) * np.sin(2 * np.pi * 440 * 2 ** ((key - 69) / 12) * (k - a) / rate) * env
flaky = os.path.join(here, 'flaky_failed_once')
if kind == 'short.sfz':
    y = y[:len(y) // 2]
if kind == 'empty.sfz' or (kind == 'flaky.sfz' and spans and not os.path.exists(flaky)):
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
print('stand-in sfizz_render wrote', len(spans), 'notes')
"""


def make_stand_in(folder):
    """A stand-in for sfizz_render (its options as the engine passes them): it reads the synthesis MIDI and plays each note as
    a tone at its key (so two scores give two takes), and says with -v how many regions it finds, with the faults its main
    file's name asks for (mono, nan, pcm16, loud, empty, short, silent, flaky: empty on its first notes only, race: each
    note cut short where its samples are not read whole, mute: no count, home: not from a copy, none: no take of notes);
    with a file `watch` beside it, it notes what each copy it plays from holds (watched.jsonl).  On Windows a .cmd that runs this Python on it,
    elsewhere an executable script."""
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


from musiclib import pluginstall


@contextlib.contextmanager
def held_by_a_scanner():
    """What Windows refuses while a virus scanner reads a file just written: the first rename of each folder that holds
    one, and the first removal of a downloaded archive.  The folder's rename is tried again for up to a second
    (files.move_new) and the archive left for the staging folder's own removal, so an install of minutes is not lost at
    its last step.  Elsewhere no folder's rename is refused.  Yields the paths refused."""
    rename, unlink, refused = os.rename, os.unlink, []

    def refuse(path):
        refused.append(str(path))
        raise PermissionError(13, 'held by another program', str(path))

    def renamed(src, dst, **k):
        return refuse(src) if os.path.isdir(src) and str(src) not in refused else rename(src, dst, **k)

    def removed(path, **k):
        # (elsewhere a folder's removal names each file in it by its last part and `dir_fd`: no removal of the archive alone)
        archive = os.path.basename(path).startswith('archive.') and k.get('dir_fd') is None
        return refuse(path) if archive and str(path) not in refused else unlink(path, **k)

    os.rename, os.unlink = renamed if os.name == 'nt' else rename, removed
    try:
        yield refused
    finally:
        os.rename, os.unlink = rename, unlink


def home(S):
    work = S['work']
    h = work / 'plugins_home'
    h.mkdir(exist_ok=True)
    return h


def fresh_config(S, name):
    work = S['work']
    path = work / f'{name}.json'
    if not path.exists():
        save_json(path, {'note': 'a selfcheck configuration with plugins only'})
    return path


def installed_config(S, tag, **pack):
    """A configuration with a test pack installed and enabled, through plugin add --yes from a folder."""
    work = S['work']
    src = make_pack(work / f'pack_src_{tag}', **pack)
    out = work / f'cfg_{tag}.json'
    if not out.exists():
        pluginstall.add(str(src), fresh_config(S, f'base_{tag}'), out, home(S) / tag, yes=True)
    return out


def manifest_and_payload(S):
    work = S['work']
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
    base_preview = fresh_config(S, 'base_preview')
    said = pluginstall.add(str(authored), base_preview, work / 'cfg_preview.json', preview_home)
    assert 'Nothing is installed' in said and not preview_home.exists() and not (work / 'cfg_preview.json').exists(), (
        said
    )
    # nor does an install that fails; an empty folder that was there stays
    (authored / 'styles.json').write_bytes((authored / 'styles.json').read_bytes() + b'\n')
    for made_before in (False, True):
        if made_before:
            preview_home.mkdir()
        try:
            pluginstall.add(str(authored), base_preview, work / 'cfg_preview.json', preview_home, yes=True)
            raise AssertionError('a file changed since its hash was written was installed')
        except ValueError as e:
            assert 'styles.json' in str(e), e
        assert preview_home.exists() == made_before and not (made_before and list(preview_home.iterdir()))
    # a list shown as text, not as Python's
    assert 'guides (guides/rag.md)' in said and "['" not in said, said
    return {'manifest_faults': 6, 'payload_faults': len(found), 'not_installed_named': 2}


def _optional_pack(folder, name, tweak=None):
    """A code pack whose manifest names a top-level field, a kind and a command key no skill knows today, each listed
    in `optional`, and a known kind listed there as well."""

    def more(data):
        data['scenes.json'] = json.dumps({'entries': []}).encode()
        if tweak:
            tweak(data)

    folder = make_pack(folder, name=name, runs_code=True, tweak=more)
    path = folder / plugins.MANIFEST
    m = json.loads(path.read_text(encoding='utf-8'))
    m['screenshots'] = ['shot.png']
    m['provides'].update(
        scenes='scenes.json', commands={'hello': {'help': 'says hello', 'icon': 'wave', 'reads_project': True}}
    )
    m['optional'] = ['screenshots', 'provides.scenes', 'commands.icon', 'provides.styles', 'commands.reads_project']
    path.write_text(json.dumps(m, indent=1), encoding='utf-8')
    return folder, m


def optional_names_left_out(S):
    """A name this skill does not know that the manifest's `optional` lists is left out with a warning (a top-level
    field, a kind, a key of every command); one it does not list is refused, naming the skill the plugin needs; a known
    name is checked whether listed or not; the preview, plugin check, plugin list and doctor say the same."""
    work = S['work']
    from musiclib import coderun
    import studio

    folder, m = _optional_pack(work / 'pack_optional', 'opt-pack')
    assert plugins.check_manifest(m) == [], plugins.check_manifest(m)
    names = ['screenshots', 'provides.scenes', 'commands.icon']
    # written out, not built by the formatter it checks (one that printed the first name alone passed)
    line = 'left out as optional, not read by this skill: screenshots, provides.scenes, commands.icon'
    assert plugins.left_out_line(names) == line, plugins.left_out_line(names)
    view, left = plugins.manifest_view(m)
    assert left == names and 'screenshots' not in view and 'scenes' not in view['provides'], (view, left)
    # a known key listed as optional is kept, and checked as if it were not listed
    assert view['provides']['commands'] == {'hello': {'help': 'says hello', 'reads_project': True}}, view
    assert 'scenes.json' in view['files'], view
    bad = copy.deepcopy(m)
    bad['provides']['commands']['hello']['reads_project'] = 'yes'
    assert plugins.check_manifest(bad), 'a known key of the wrong type passed because optional lists it'
    assert m['provides']['commands']['hello']['icon'] == 'wave'  # the manifest itself is never changed
    for drop, said in (
        ('screenshots', "unknown field 'screenshots'"),
        ('provides.scenes', "provides: 'scenes' is none of"),
        ('commands.icon', 'provides.commands.hello: {'),
    ):
        bad = plugins.check_manifest({**m, 'optional': [n for n in m['optional'] if n != drop]})
        assert any(said in b and 'the plugin needs the skill >=0.13; this is ' in b for b in bad), (drop, bad)
    broken = copy.deepcopy(m)
    broken['provides']['styles'] = 'missing.json'  # a known kind listed as optional is still read and checked
    assert any('provides.styles is a .json file' in b for b in plugins.check_manifest(broken)), broken
    only = {k: v for k, v in m.items() if k not in ('entry', 'python_needs', 'timeout_s')}
    only.update(runs_code=False, provides={'scenes': 'scenes.json'})
    assert any('no kind this skill reads is left once provides.scenes' in b for b in plugins.check_manifest(only)), (
        plugins.check_manifest(only)
    )
    for wrong in (['screenshots', 'screenshots'], 'screenshots', ['Shots'], ['provides.']):
        assert any(b.startswith('optional lists') for b in plugins.check_manifest({**m, 'optional': wrong})), wrong
    # the four readers say the same
    checked = pluginstall.check(folder)
    assert line in checked and checked.splitlines()[-1].startswith('PASS'), checked
    assert json.loads(pluginstall.check(folder, as_json=True))['left_out'] == names
    base, h = fresh_config(S, 'base_optional'), home(S) / 'optional'
    said = pluginstall.add(str(folder), base, work / 'cfg_optional_preview.json', h)
    assert line in said and 'Nothing is installed' in said, said
    cfg = work / 'cfg_optional.json'
    pluginstall.add(str(folder), base, cfg, h, yes=True)
    assert (h / 'opt-pack@0.1.0' / 'scenes.json').is_file()  # every listed file installed, by its hash
    said = pluginstall.listing(cfg)
    assert line in said and 'installed, not enabled' in said, said
    said = studio.doctor_plugin_lines(json.loads(cfg.read_text(encoding='utf-8')))
    assert said == [f'Plugin opt-pack@0.1.0 | installed, not enabled | {line}'], said
    on = work / 'cfg_optional_on.json'
    pluginstall.enable('opt-pack', cfg, on, code=True)
    snap = plugins.snapshot_for(on)
    assert snap.problems() == [] and snap.plugins['opt-pack'].left_out == names, snap.problems()
    assert 'test-pack' not in str(snap.styles()['styles']) and 'opt-pack:rag/stride' in snap.styles()['styles']
    assert line in pluginstall.listing(on)
    assert json.loads(pluginstall.listing(on, as_json=True))['plugins'][0]['left_out'] == names
    said = studio.doctor_plugin_lines(json.loads(on.read_text(encoding='utf-8')))
    assert said == [f'Plugin opt-pack@0.1.0 | enabled | {line}'], said
    said = coderun.command_help('opt-pack', 'hello', on)
    assert 'command hello: says hello' in said and 'icon' not in said, said

    # one bad data entry is still reported and left out while the rest installs
    def typo(data):
        d = json.loads(data['synth_presets.json'])
        d['entries'][0]['entry']['patch']['oscillators'][0]['wave'] = 'pulze'
        data['synth_presets.json'] = json.dumps(d).encode()

    bad_folder, _ = _optional_pack(work / 'pack_optional_typo', 'opt-typo', tweak=typo)
    cfg2 = work / 'cfg_optional_typo.json'
    said = pluginstall.add(str(bad_folder), base, cfg2, h, yes=True)
    assert 'problem: synth preset reed' in said and line in said, said
    pluginstall.enable('opt-typo', cfg2, work / 'cfg_optional_typo_on.json', code=True)
    snap = plugins.snapshot_for(work / 'cfg_optional_typo_on.json')
    p = snap.plugins['opt-typo']
    assert not p.problems and any(w == 'synth preset reed' for w, _ in p.entry_problems), p.entry_problems
    assert 'opt-typo:rag/stride' in snap.styles()['styles'] and 'opt-typo:reed' not in snap.presets()
    return {'left_out': len(names), 'refused_unlisted': 3, 'readers_alike': 4}


def registry_kinds_and_threads(S):
    from musiclib import effectscatalog, render, styles
    import vocabulary

    snap = plugins.snapshot_for(installed_config(S, 'reg'))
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
            S, 'reg2', version='0.2.0', tweak=lambda d: d.update({'guides/rag.md': d['guides/rag.md'] + b'v2 added'})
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


def pins_declared_kept_checked(S):
    rejects_with, work = S['rejects_with'], S['work']
    from musiclib.builder import Song

    snap = plugins.snapshot_for(installed_config(S, 'reg'))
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
        assert validate(p)['warnings'] == []
        other = copy.deepcopy(p)
        other['plugins']['test-pack'] = {**pin, 'manifest_sha256': 'b' * 64}
        # another version enabled than the one pinned (0.18): read in its place, with a warning naming both
        said = validate(other)['warnings']
        assert len(said) == 1 and 'manifest bbbbbbbbbbbb' in said[0] and 'never moved silently' in said[0], said
        # the warning says which differs (another version, another manifest; another commit in the folder checks): its
        # reason kept for another commit alone passed
        assert ', another manifest, which is read in its place' in said[0], said
        older = copy.deepcopy(p)
        older['plugins']['test-pack'] = {**pin, 'version': '0.0.9'}
        said = validate(older)['warnings']
        assert len(said) == 1 and 'pins test-pack 0.0.9' in said[0] and ', another version, which is read' in said[0], (
            said
        )
    # no configuration, the style alone naming the pack: read for its form, with a warning (0.18)
    said = validate(p)['warnings']  # no snapshot held, in play mode
    assert len(said) == 1 and '--config' in said[0] and 'review does not ask' in said[0], said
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
    # with a configuration, the script's save resolves the pack and checks the pin against what is enabled: another
    # version is written as the enabled one, with its patches and a warning (0.18; a real part, as a project has one)
    song = Song('Pinned', bars=4, tempo=100, config=str(installed_config(S, 'reg')))
    song.section('a', 4, 'a section')
    song.project['style'] = 'test-pack:rag/stride'
    song.pin('test-pack', **{**pin, 'manifest_sha256': 'c' * 64})
    song.part('lead', 'melody', engine='synth', synth={'preset': 'test-pack:reed'}).note(1, 1, 60, 1)
    said = song.save(folder / 'song_other.json')['warnings']
    written = json.loads((folder / 'song_other.json').read_text(encoding='utf-8'))['plugins']['test-pack']
    assert len(said) == 1 and 'manifest cccccccccccc' in said[0] and 'song.pin(' in said[0], said
    assert written == {**pin, 'kept': {'synth_presets': {'reed': REED}}}, written
    declared = {**pin, 'manifest_sha256': 'c' * 64}

    def other_pinned(preset):
        song = Song('Pinned', bars=4, tempo=100, config=str(installed_config(S, 'reg')))
        song.section('a', 4, 'a section')
        song.project['style'] = 'test-pack:rag/stride'
        song.pin('test-pack', **declared)
        synth = {'preset': preset}
        song.part('lead', 'melody', engine='synth', synth=synth).note(1, 1, 60, 1)
        return song

    # a save refused and tried again on the same Song: the declared pin is back after the refusal, and the second save
    # moves it again and says so (the pin moved before validation gave the second save no warning)
    song = other_pinned('test-pack:reed')
    title, song.project['title'] = song.project['title'], ''
    rejects_with(ValueError, lambda: song.save(folder / 'song_retry.json'))
    assert song.project['plugins'] == {'test-pack': declared}, song.project['plugins']
    song.project['title'] = title
    said = song.save(folder / 'song_retry.json')['warnings']
    assert len(said) == 1 and 'manifest cccccccccccc' in said[0] and 'song.pin(' in said[0], said
    # a preset the enabled version lacks: the pin is not moved, and the refusal names both versions, as validate's
    # (moved first, it named the enabled one alone)
    song = other_pinned('test-pack:nope')
    try:
        song.save(folder / 'song_lacking.json')
        raise AssertionError('a preset the enabled version lacks was saved')
    except plugins.PluginProblem as err:
        said = str(err)
        assert (
            'the version this configuration enables' in said and 'pins test-pack 0.1.0 (manifest cccccccccccc)' in said
        )
    assert song.project['plugins'] == {'test-pack': declared} and not (folder / 'song_lacking.json').exists()
    # a plugin the piece names by its style alone, beside one whose presets it plays: its pin stays as declared (only a
    # plugin whose presets the piece plays has its pin moved with their patches), read with the enabled version and a
    # warning (a save that moved it too passed while the piece named that plugin alone)
    two = work / 'cfg_two_packs.json'
    if not two.exists():
        style_src = make_pack(work / 'pack_style_only', name='style-pack')
        pluginstall.add(str(style_src), installed_config(S, 'reg'), two, home(S) / 'two_packs', yes=True)
    style_pin = {**plugins.snapshot_for(two).plugins['style-pack'].pin(), 'manifest_sha256': 'd' * 64}
    song = Song('Pinned', bars=4, tempo=100, config=str(two))
    song.section('a', 4, 'a section')
    song.project['style'] = 'style-pack:rag/stride'
    song.pin('style-pack', **style_pin)
    song.pin('test-pack', **pin)
    song.part('lead', 'melody', engine='synth', synth={'preset': 'test-pack:reed'}).note(1, 1, 60, 1)
    said = song.save(folder / 'song_style_only.json')['warnings']
    written = json.loads((folder / 'song_style_only.json').read_text(encoding='utf-8'))['plugins']
    assert written['style-pack'] == style_pin and written['test-pack'] == {
        **pin,
        'kept': {'synth_presets': {'reed': REED}},
    }
    assert len(said) == 1 and 'pins style-pack' in said[0] and 'never moved silently' in said[0], said
    # a project without a script is pinned into a new file (plugin pin); a folder's path never goes into the pin
    raw = example()
    raw['style'] = 'test-pack:rag/stride'
    save_json(work / 'unpinned.json', raw)
    pluginstall.pin(work / 'unpinned.json', 'test-pack', installed_config(S, 'reg'), work / 'pinned.json')
    written = json.loads((work / 'pinned.json').read_text(encoding='utf-8'))['plugins']
    assert written == {'test-pack': pin} and pin['source'] is None and pin['commit'] is None, written
    # every enabled one it names
    pluginstall.pin(work / 'unpinned.json', [], installed_config(S, 'reg'), work / 'pinned_all.json')
    assert json.loads((work / 'pinned_all.json').read_text(encoding='utf-8'))['plugins'] == {'test-pack': pin}
    return {'declared': 1, 'refused': 1, 'warned': 3, 'pinned_by_command': 1}


def commands_write_new_configs(S):
    rejects_with, work = S['rejects_with'], S['work']
    src = make_pack(work / 'pack_cmd')
    base = fresh_config(S, 'base_cmd')
    h = home(S) / 'cmd'
    text = pluginstall.add(str(src), base, work / 'cmd_preview.json', h, yes=False)
    assert (
        'Nothing is installed' in text
        and not (work / 'cmd_preview.json').exists()
        and not (h / 'test-pack@0.1.0').exists()
    )
    assert not any((h / '.staging').iterdir()) if (h / '.staging').exists() else True
    out1 = work / 'cmd_1.json'
    with held_by_a_scanner() as refused:
        text = pluginstall.add(str(src), base, out1, h, yes=True)
    assert len(refused) == (1 if os.name == 'nt' else 0), refused  # the payload's folder
    cfg1 = json.loads(out1.read_text(encoding='utf-8'))
    pinned_key = 'test-pack@0.1.0'
    assert (
        cfg1['plugins']['enabled'] == {'test-pack': pinned_key} and (h / '.receipts' / f'{pinned_key}.json').is_file()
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
    # another version beside the one enabled: the line that switches to it, whole, as each line that enables a plugin is
    later = make_pack(work / 'pack_cmd_later', version='0.2.0')
    said = pluginstall.add(str(later), out1, work / 'cmd_later.json', h, yes=True)
    assert (
        'installed, not enabled: test-pack@0.1.0 is enabled; studio.py plugin enable test-pack@0.2.0 --config <config> '
        '--output <new config> switches to this one' in said
    ), said
    pluginstall.disable('test-pack', out1, work / 'cmd_off.json')
    assert json.loads((work / 'cmd_off.json').read_text(encoding='utf-8'))['plugins']['enabled'] == {}
    assert 'test-pack@0.1.0' in json.loads((work / 'cmd_off.json').read_text(encoding='utf-8'))['plugins']['installed']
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
    later = make_pack(work / 'pack_code_later', name='code-pack', version='0.2.0', runs_code=True)
    # the install ends with the line that enables it, whole, its version named where there are two
    for source, given, new, which in (
        (code, base, 'cmd_code.json', 'code-pack'),
        (later, work / 'cmd_code.json', 'cmd_code_two.json', 'code-pack@0.2.0'),
    ):
        said = pluginstall.add(str(source), given, work / new, h, yes=True)
        line = f'only studio.py plugin enable {which} --code --config <config> --output <new config> enables it'
        assert 'installed, not enabled: it runs code' in said and line in said, said
        assert json.loads((work / new).read_text(encoding='utf-8'))['plugins']['enabled'] == {}
    rejects_with(ValueError, lambda: pluginstall.enable('code-pack', work / 'cmd_code.json', work / 'cmd_code_on.json'))
    pluginstall.enable('code-pack', work / 'cmd_code.json', work / 'cmd_code_on.json', code=True)
    assert (
        json.loads((work / 'cmd_code_on.json').read_text(encoding='utf-8'))['plugins']['installed']['code-pack@0.1.0'][
            'code_opt_in'
        ]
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
    # @main is read as a tag (0.18), previewed only: a missing one is refused, the fetch served here (no branch is looked up)
    with _github_stand_in({}):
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
    h2 = home(S) / 'cmd_other'
    rejects_with(
        ValueError,
        lambda: pluginstall.add(str(other), work / 'cmd_dep_base.json', work / 'cmd_other.json', h2, yes=True),
    )
    assert not (h2 / 'test-pack@0.1.0').exists() and not (work / 'cmd_other.json').exists()
    return {'commands': 7, 'needs': 'checked against the configuration'}


def _breaks_off(n=-1):
    """The `read` of a response whose connection closes inside a chunk."""
    import http.client

    raise http.client.IncompleteRead(b'', 5)


class _github_stand_in:
    """GitHub's archives served from memory through pluginstall's transport (`_open`): {url path: zip bytes, or a list of
    what each request in turn gets, None a response that breaks off}; any other path is a 404, as a missing tag or commit
    is.  A response ends at codeload.github.com, as GitHub's do."""

    def __init__(self, served):
        self.served, self.asked = served, []

    def __enter__(self):
        import io
        import urllib.error

        def opened(request, timeout):
            path = request.full_url.split('github.com', 1)[1]
            self.asked.append(path)
            if path not in self.served:
                raise urllib.error.HTTPError(request.full_url, 404, 'Not Found', {}, None)
            answer = self.served[path].pop(0) if isinstance(self.served[path], list) else self.served[path]
            body = io.BytesIO(answer)
            if answer is None:
                body.read = _breaks_off
            body.url = 'https://codeload.github.com' + path
            return body

        self.before, pluginstall._open = getattr(pluginstall, '_open', None), opened
        return self

    def __exit__(self, *exc):
        if self.before is None:
            del pluginstall._open
        else:
            pluginstall._open = self.before


def _repo_zip(root, top, comment, plugins_at):
    """A repository's archive as GitHub serves it: one top folder, a README beside the plugins, each plugin's folder
    (path -> folder made by make_pack) under it, and the zip's comment (git archive writes the commit there)."""
    import io
    import zipfile

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w') as z:
        z.writestr(f'{top}/README.md', 'a repository of plugins')
        for at, folder in plugins_at.items():
            for f in sorted(Path(folder).rglob('*')):
                if f.is_file():
                    z.writestr(f'{top}/{at + "/" if at else ""}{f.relative_to(folder).as_posix()}', f.read_bytes())
        z.comment = comment
    return buf.getvalue()


def command_names_its_step(S):
    """A command's declaration names the step of SKILL.md's workflow it helps (`step`); plugin list and run --help
    print it, doctor too of a plugin whose commands may run, an unknown step is refused with the list, and a command
    without one reads as before."""
    work = S['work']
    from musiclib import coderun
    import studio

    folder = make_code_pack(work / 'pack_step', name='step-pack')
    m = json.loads((folder / plugins.MANIFEST).read_text(encoding='utf-8'))
    m['provides']['commands']['write']['step'] = 'rounds'
    (folder / plugins.MANIFEST).write_text(json.dumps(m, indent=1), encoding='utf-8')
    assert plugins.check_manifest(m) == [], plugins.check_manifest(m)
    wrong = copy.deepcopy(m)
    wrong['provides']['commands']['write']['step'] = 'mixing'
    said = plugins.check_manifest(wrong)
    assert any(
        'one of setup, brief, words, form, project, performance, treatment, rounds, listen, deliver' in b for b in said
    ), said
    cfg = work / 'cfg_step.json'
    if not cfg.exists():
        pluginstall.add(str(folder), fresh_config(S, 'base_step'), cfg, home(S) / 'step', yes=True)
    line_of_step = "step: rounds (SKILL.md's step 7; it runs only on the user's word)"
    listed = pluginstall.listing(cfg)
    assert line_of_step in listed and listed.count('step:') == 1, listed  # the command without one says none
    said = coderun.command_help('step-pack', 'write', cfg)
    assert line_of_step in said, said
    assert 'step:' not in coderun.command_help('step-pack', 'fail', cfg)
    for n, step in enumerate(plugins.STEPS):  # every step, by its number in SKILL.md's workflow (0, setup, to 9)
        spec = {**m['provides']['commands']['write'], 'step': step}
        assert plugins.check_manifest({**m, 'provides': {**m['provides'], 'commands': {'write': spec}}}) == [], step
        said = '\n'.join(coderun.command_lines('write', spec))
        assert f"step: {step} (SKILL.md's step {n}; it runs only on the user's word)" in said, said
    # doctor, which the workflow runs first, names the step of a plugin enabled for its commands, and of no other
    said = lambda c: [x for x in studio.doctor_plugin_lines(c) if 'step-pack' in x]
    assert said(json.loads(cfg.read_text(encoding='utf-8'))) == ['Plugin step-pack@0.1.0 | installed, not enabled']
    on = work / 'cfg_step_on.json'
    if not on.exists():
        pluginstall.enable('step-pack', cfg, on, code=True)
    c = json.loads(on.read_text(encoding='utf-8'))
    assert said(c) == ['Plugin step-pack@0.1.0 | enabled | step rounds: run step-pack write'], said(c)
    other = copy.deepcopy(c)
    other['plugins']['installed']['step-pack@0.1.0']['code_uses'] = ['engines']
    assert said(other) == ['Plugin step-pack@0.1.0 | enabled'], said(other)
    entry = Path(c['plugins']['installed']['step-pack@0.1.0']['folder']) / m['entry']
    whole = entry.read_bytes()
    try:
        entry.write_bytes(whole + b'#')
        damaged = said(c)
    finally:
        entry.write_bytes(whole)
    assert len(damaged) == 1 and '| problem:' in damaged[0] and 'step rounds' not in damaged[0], damaged
    # one entry that does not check leaves the commands, which run as before: the line names both
    mixed = copy.deepcopy(m)
    mixed['name'] = 'step-mixed'
    mixed['provides']['synth_presets'] = 'presets.json'
    (folder / 'presets.json').write_bytes(b'[]')  # not {"entries": [rows]}
    mixed['files']['presets.json'] = _sha(b'[]')
    (folder / plugins.MANIFEST).write_text(json.dumps(mixed), encoding='utf-8')
    c['plugins']['installed']['step-mixed@0.1.0'] = {
        'folder': str(folder),
        'manifest_sha256': plugins.file_sha256(folder / plugins.MANIFEST),
        'code_opt_in': True,
        'code_uses': ['commands'],
    }
    c['plugins']['enabled']['step-mixed'] = 'step-mixed@0.1.0'
    line = [x for x in studio.doctor_plugin_lines(c) if 'step-mixed' in x]
    assert len(line) == 1 and '| problem: synth_presets: ' in line[0], line
    assert line[0].endswith('| step rounds: run step-mixed write'), line
    # a package its code asks for that this Python lacks: run refuses the command, so the line names that and no step
    lacking = {**mixed, 'python_needs': {'no-such-package-here': '>=1', 'nor-this-one': '>=2'}}
    (folder / plugins.MANIFEST).write_text(json.dumps(lacking), encoding='utf-8')
    c['plugins']['installed']['step-mixed@0.1.0']['manifest_sha256'] = plugins.file_sha256(folder / plugins.MANIFEST)
    line = [x for x in studio.doctor_plugin_lines(c) if 'step-mixed' in x]
    lacks = '; '.join(coderun.dependency_problems(lacking['python_needs']))
    assert (
        len(line) == 1 and line[0].endswith(f'| its code cannot run: {lacks}') and lacks.count('not installed') == 2
    ), line
    assert '| problem: synth_presets: ' in line[0] and 'step rounds' not in line[0], line
    # one enabled but not installed is named with its problem
    c['plugins']['enabled']['step-gone'] = 'step-gone@1.0.0'
    gone = [x for x in studio.doctor_plugin_lines(c) if 'step-gone' in x]
    assert len(gone) == 1 and 'enabled but not installed' in gone[0], gone
    # and a manifest that is anything, changed since or pinned so, stays that plugin's problem: the others are read
    row = c['plugins']['installed']['step-mixed@0.1.0']
    for text in (
        '[1]',
        '"x"',
        '{"needs": "typo"}',
        '{"needs": {"plugins": [1]}}',
        '{"provides": 1, "runs_code": true}',
    ):
        (folder / plugins.MANIFEST).write_text(text, encoding='utf-8')
        for row['manifest_sha256'] in ('0' * 64, _sha(text.encode('utf-8'))):
            save_json(work / 'cfg_step_changed.json', c)
            said = studio.doctor_plugin_lines(c)
            assert any(x.startswith('Plugin step-mixed@0.1.0 | enabled | problem: ') for x in said), (text, said)
            assert any(x.endswith('| step rounds: run step-pack write') for x in said), (text, said)
            listed = pluginstall.listing(work / 'cfg_step_changed.json')
            assert 'step-mixed@0.1.0: enabled' in listed and line_of_step in listed, (text, listed)
            # nor does a message about enabling it read what it needs from such a manifest
            asked = plugins.registry(c)
            assert asked.needed(['step-mixed@0.1.0']) == '' and asked.to_enable('step-mixed') == 'step-mixed', text
    # nor from a manifest that is one, but not the one recorded as installed
    text = json.dumps({**mixed, 'needs': {**(mixed.get('needs') or {}), 'plugins': {'not-here': '>=1'}}})
    (folder / plugins.MANIFEST).write_text(text, encoding='utf-8')
    for row['manifest_sha256'], reads in (('0' * 64, False), (_sha(text.encode('utf-8')), True)):
        said = plugins.registry(c).needed(['step-mixed@0.1.0'])
        assert ('not-here' in said) == reads and bool(said) == reads, (reads, said)
    return {'step': 'rounds', 'refused': 'mixing', 'steps': len(plugins.STEPS)}


def _shells():
    """The shells here that read a printed command line back: bash (Git Bash on Windows too), and PowerShell on
    Windows; each as a function from a line to the argv that runs it."""
    import shutil

    out = []
    bash = shutil.which('bash')
    if bash:
        out.append(('bash', lambda line: [bash, '-c', line]))
    ps = shutil.which('powershell') or shutil.which('pwsh') if os.name == 'nt' else None
    if ps:
        out.append(('powershell', lambda line: [ps, '-NoProfile', '-NonInteractive', '-Command', '& ' + line]))
    return out


def tag_previews_and_installs_its_commit(S):
    """A version tag previews only: its archive's commit read from the zip's comment, the preview ending with the line
    that installs that commit, read back alike by bash and PowerShell (each word whole: spaces, other scripts, a value
    starting with "-"), and no line where a path holds a quote no spelling gives both; the line run as printed installs
    what the preview showed. Refused, each on a source that would otherwise install and before any request: --yes with
    a tag, a --folder that is not a relative path. Refused after the request: a comment that is not a commit, a kept
    archive gone before the install. A tag is fetched as a tag (40 letters that are not hex too), never as a branch. The
    archive's top and a folder named "top" keep records of their own; a preview after the kept archive changed fetches
    again and records anew. --folder takes one plugin of two, with spaces and any script in its folders' names; a pin's
    folder goes through every reader of pins and is compared by availability; an installed folder added again into
    a fresh --into keeps its repository folder."""
    rejects_with, work = S['rejects_with'], S['work']
    import io
    from argparse import Namespace

    import studio
    from musiclib.builder import Song

    commit = 'c0ffee' + '0' * 34
    other = 'beef' + '1' * 36
    a = make_pack(work / 'tag_src_a', name='alpha-pack')
    b = make_pack(work / 'tag_src_b', name='beta-pack')
    good = _repo_zip(work, 'repo-v1', commit.encode(), {'plugins/alpha': a, 'plugins/beta': b})
    rooted = _repo_zip(work, 'two-v1', other.encode(), {'': a, 'top': b})
    named = _repo_zip(work, 'names-v1', commit.encode(), {'Music Packs/Ragtime': a, '\u92fc\u7434': b})
    served = {
        '/o/one/archive/refs/tags/v1.zip': _repo_zip(work, 'one-v1', commit.encode(), {'': a}),
        '/o/repo/archive/refs/tags/v1.zip': good,
        f'/o/repo/archive/{commit}.zip': good,
        '/o/repo/archive/refs/tags/short.zip': _repo_zip(work, 'r', b'c0ffee', {'': a}),
        '/o/repo/archive/refs/tags/upper.zip': _repo_zip(work, 'r', commit.upper().encode(), {'': a}),
        '/o/repo/archive/refs/tags/none.zip': _repo_zip(work, 'r', b'', {'': a}),
        '/o/plain/archive/' + 'd' * 40 + '.zip': _repo_zip(work, 'plain-x', b'', {'': a}),
        f'/o/two/archive/{other}.zip': rooted,
        f'/o/names/archive/{commit}.zip': named,
        '/o/names/archive/refs/tags/release/v1.0.zip': named,
    }
    import urllib.parse

    # two tags of one commit whose archives differ in their top folder's name alone, and tags of Git's ordinary forms
    served['/o/two/archive/refs/tags/v1.zip'] = rooted
    served['/o/two/archive/refs/tags/stable.zip'] = _repo_zip(work, 'two-stable', other.encode(), {'': a, 'top': b})
    forms = ('ragtime-pack@0.1.0', 'v1-\u03b2', '_v1', '\u92fc\u7434\u3000v1.0', 'v1\u3000', '@')
    for tag in forms:
        served[f'/o/repo/archive/refs/tags/{urllib.parse.quote(tag, safe="/")}.zip'] = good
    base, h = fresh_config(S, 'base_tag'), work / 'tag_home'
    with _github_stand_in(served) as net:
        # a repository of one plugin, by its tag: previewed, its commit named, nothing installed
        said = pluginstall.add('https://github.com/o/one@v1', base, work / 'cfg_tag_one.json', work / 'tag_home_one')
        assert f'tag: v1, which names the commit {commit} now' in said and 'Nothing is installed' in said, said
        assert not (work / 'cfg_tag_one.json').exists()
        # a download that breaks off is tried again, and one that never comes whole ends in one line (in a traceback both)
        one, asks = served['/o/one/archive/refs/tags/v1.zip'], {}
        for tag, answers in (('late', [None, one]), ('never', [None] * 3), ('half', [one[: len(one) // 2]])):
            served[f'/o/one/archive/refs/tags/{tag}.zip'] = answers
            asks[tag] = Namespace(action='add', source=f'https://github.com/o/one@{tag}', config=base, yes=False)
            asks[tag].output, asks[tag].into = work / f'cfg_tag_{tag}.json', work / f'tag_home_{tag}'
        waited, clock = [], pluginstall.time
        pluginstall.time = Namespace(**{**vars(clock), 'sleep': waited.append})
        try:
            with contextlib.redirect_stdout(io.StringIO()) as said:
                studio.cmd_plugin(asks['late'])
            for tag, why in (('never', 'IncompleteRead'), ('half', 'BadZipFile')):
                try:
                    studio.cmd_plugin(asks[tag])
                    raise AssertionError(f'{tag}: a download that never came whole was previewed')
                except ValueError as e:
                    assert why in str(e) and str(e).endswith('try again'), e
        finally:
            pluginstall.time = clock
        assert 'Nothing is installed' in said.getvalue() and waited == [3, 3, 6], (waited, said.getvalue())
        out = work / 'cfg_tag.json'
        said = pluginstall.add('https://github.com/o/repo@v1', base, out, h, folder='plugins/alpha')
        assert f'tag: v1, which names the commit {commit} now' in said and 'folder plugins/alpha' in said, said
        assert 'archive SHA-256 ' + hashlib.sha256(good).hexdigest() in said and not out.exists(), said
        assert 'manifest SHA-256: ' + plugins.file_sha256(a / plugins.MANIFEST) in said, said
        expected, printed = pluginstall.install_line('o', 'repo', commit, base, out, h, 'plugins/alpha'), None
        if expected is None:  # this run's paths hold a quote, or a character this console does not print as itself
            assert 'The line is not printed' in said, said
        else:
            printed = said.splitlines()[-1]
            assert printed == expected and printed.startswith('python ') and printed.endswith(' --yes'), printed
        # refused before any request, each on a source that would otherwise install
        asked = len(net.asked)
        try:
            pluginstall.add('https://github.com/o/repo@v1', base, out, h, yes=True, folder='plugins/alpha')
            raise AssertionError('--yes with a tag passed')
        except ValueError as e:
            assert 'a tag is previewed, never installed' in str(e), e
        for bad in (
            '../plugins/alpha',
            'plugins//alpha',
            'plugins\\alpha',
            'C' + ':/plugins/alpha',
            '/plugins/alpha',
            '.',
            'plugins/./alpha',
            'plugins/alpha\n',
            'plugins/alpha\x85',  # a control character of Unicode's second set
            'plugins/C' + ':/alpha',  # a drive inside: no archive member holds ":"
        ):
            try:
                pluginstall.add('https://github.com/o/repo@v1', base, out, h, folder=bad)
                raise AssertionError(f'--folder {bad!r} passed')
            except ValueError as e:
                assert str(e).startswith(f'--folder {bad!r}:'), e
        for tag in ('rel..ease', 'release/', '/v1', 'a//b', 'x.lock', '-v1', 'v1~2', 'v1:2', 'a/.b', 'v1 b'):
            rejects_with(ValueError, lambda: pluginstall.add(f'https://github.com/o/repo@{tag}', base, out, h))
        assert len(net.asked) == asked, net.asked[asked:]
        # refused after the request: a comment that is not a commit; a missing tag
        for tag in ('short', 'upper', 'none', 'missing', 'g' * 40):
            rejects_with(ValueError, lambda: pluginstall.add(f'https://github.com/o/repo@{tag}', base, out, h))
        assert net.asked[-1] == '/o/repo/archive/refs/tags/' + 'g' * 40 + '.zip', net.asked[
            -1
        ]  # 40 letters, not hex: a tag
        # a commit whose archive has no comment installs as before
        plain = work / 'cfg_tag_plain.json'
        pluginstall.add('https://github.com/o/plain@' + 'd' * 40, base, plain, work / 'tag_home_plain', yes=True)
        assert json.loads(plain.read_text(encoding='utf-8'))['plugins']['enabled'] == {'alpha-pack': 'alpha-pack@0.1.0'}
        # the archive's top and a folder named "top": a record each, so both install after both previews
        h3 = work / 'tag_home_3'
        for folder, cfg_name in ((None, 'cfg_two_root.json'), ('top', 'cfg_two_top.json')):
            pluginstall.add(f'https://github.com/o/two@{other}', base, work / cfg_name, h3, folder=folder)
        for folder, cfg_name, name in (
            (None, 'cfg_two_root.json', 'alpha-pack'),
            ('top', 'cfg_two_top.json', 'beta-pack'),
        ):
            pluginstall.add(f'https://github.com/o/two@{other}', base, work / cfg_name, h3, yes=True, folder=folder)
            assert name in json.loads((work / cfg_name).read_text(encoding='utf-8'))['plugins']['enabled'], cfg_name
        # folders named with spaces and another script, and a tag with "/" in its name
        h4 = work / 'tag_home_4'
        for folder, name in (('Music Packs/Ragtime', 'alpha-pack'), ('\u92fc\u7434', 'beta-pack')):
            cfg4 = work / f'cfg_names_{name}.json'
            pluginstall.add(f'https://github.com/o/names@{commit}', base, cfg4, h4, folder=folder)
            pluginstall.add(f'https://github.com/o/names@{commit}', base, cfg4, h4, yes=True, folder=folder)
            got = json.loads(cfg4.read_text(encoding='utf-8'))['plugins']['installed'][f'{name}@0.1.0']
            assert got['source_folder'] == folder, got
        said = pluginstall.add(
            'https://github.com/o/names@release/v1.0',
            base,
            work / 'cfg_names_tag.json',
            h4,
            folder='Music Packs/Ragtime',
        )
        assert f'which names the commit {commit} now' in said, said
        assert all('/refs/heads/' not in x for x in net.asked)
        tags = [x for x in net.asked if '/archive/' in x and not re.search(r'/archive/[0-9a-f]{40}\.zip$', x)]
        assert tags and all('/archive/refs/tags/' in x for x in tags), tags  # every other ref asked as a tag
        # tags of Git's ordinary forms, asked for as tags, their characters escaped in the path (refused before the
        # request: "@" in a tag of one plugin of several, another script's letters, a leading "_", a full-width space;
        # one at the tag's end was left out of the request, which asked for another tag)
        for tag in forms:
            said = pluginstall.add(
                f'https://github.com/o/repo@{tag}',
                base,
                work / 'cfg_tag_form.json',
                work / 'tag_home_forms',
                folder='plugins/alpha',
            )
            assert f'which names the commit {commit} now' in said, (tag, said)
            assert net.asked[-1] == f'/o/repo/archive/refs/tags/{urllib.parse.quote(tag, safe="/")}.zip', net.asked[-1]
        # two tags of one commit whose archives differ in their top folder alone: a preview of each, then both installs
        # (the second preview's archive took the first's place, and the first install found it changed)
        h5 = work / 'tag_home_5'
        pluginstall.add('https://github.com/o/two@v1', base, work / 'cfg_tags_root.json', h5)
        pluginstall.add('https://github.com/o/two@stable', base, work / 'cfg_tags_top.json', h5, folder='top')
        for folder, cfg_name, name in (
            (None, 'cfg_tags_root.json', 'alpha-pack'),
            ('top', 'cfg_tags_top.json', 'beta-pack'),
        ):
            pluginstall.add(f'https://github.com/o/two@{other}', base, work / cfg_name, h5, yes=True, folder=folder)
            assert name in json.loads((work / cfg_name).read_text(encoding='utf-8'))['plugins']['enabled'], cfg_name
        # the same plugin previewed by both tags: the install takes the last preview's archive, as each preview says
        h7, last = work / 'tag_home_7', hashlib.sha256(served['/o/two/archive/refs/tags/stable.zip']).hexdigest()
        for tag in ('v1', 'stable'):
            said = pluginstall.add(f'https://github.com/o/two@{tag}', base, work / 'cfg_tags_last.json', h7)
            assert '(or by a later preview of the same commit and folder)' in said, said
        pluginstall.add(f'https://github.com/o/two@{other}', base, work / 'cfg_tags_last.json', h7, yes=True)
        receipt = json.loads(next((h7 / '.receipts').glob('alpha-pack@*.json')).read_text(encoding='utf-8'))
        assert (receipt['tag'], receipt['archive_sha256']) == ('stable', last), receipt
        # one preview's line run for two configurations: the second takes the archive the preview checked and asks for
        # nothing (the first install removed the record and the archive, and the second fetched the commit's, unchecked)
        h6 = work / 'tag_home_6'
        for cfg_name in ('cfg_twice_a.json', 'cfg_twice_b.json'):
            pluginstall.add('https://github.com/o/repo@v1', base, work / cfg_name, h6, folder='plugins/alpha')
        # (the folder beside it previewed last, whose record is its own)
        pluginstall.add('https://github.com/o/repo@v1', base, work / 'cfg_beside.json', h6, folder='plugins/beta')
        asked = len(net.asked)
        for cfg_name in ('cfg_twice_a.json', 'cfg_twice_b.json'):
            pluginstall.add(
                f'https://github.com/o/repo@{commit}', base, work / cfg_name, h6, yes=True, folder='plugins/alpha'
            )
            assert 'alpha-pack' in json.loads((work / cfg_name).read_text(encoding='utf-8'))['plugins']['enabled'], (
                cfg_name
            )
        assert len(net.asked) == asked, net.asked[asked:]

    # a line a console cannot print as itself, or a word holding a double quote, is not printed: a console in another
    # code page printed \u00e9 as \\xe9 and the line ran with a path of its own; Windows PowerShell 5.1 drops a double quote
    class Console:
        encoding = 'cp950'

    assert plugins.command_line(['python', 'studio.py', '--output=Caf\u00e9/result.json'], Console()) is None
    assert plugins.command_line(['python', 'studio.py', '--output=\u92fc\u7434/result.json'], Console()) is not None
    # a character the code page takes and gives back as another (a bullet, as a hyphenation point), and an invisible
    # one, printed as its escape on any console: the line ran and wrote under another name
    bullet, unseen = ['python', 'studio.py', '--output=Songs \u2022 Live/r.json'], ['python', '--output=a\u200bb.json']
    assert plugins.command_line(bullet, Console()) is None
    assert pluginstall.install_line('o', 'repo', commit, base, out, h, 'Music "Old"/Rags') is None
    # a pin's folder in the install hint, one word in both shells, and in report.json's pin of a plugin not played
    pinned = {'version': '0.1.0', 'manifest_sha256': 'a' * 64, 'source': 'https://github.com/o/names', 'commit': commit}
    pinned['folder'] = 'Music Packs/Ragtime'
    hint = plugins._install_hint(pinned)
    assert 'add https://github.com/o/names@' + commit + " '--folder=Music Packs/Ragtime' --config <config>" in hint, (
        hint
    )
    row = plugins.played_report({**example(), 'plugins': {'alpha-pack': pinned}})['alpha-pack']
    assert row['enabled'] is None and row['pinned']['folder'] == 'Music Packs/Ragtime', row
    hint = plugins._install_hint({**pinned, 'folder': 'Music "Old"/Rags'})  # said where no line can be printed
    assert 'folder Music "Old"/Rags' in hint and 'the line is not printed' in hint and '--folder' not in hint, hint

    # the printed line, read back by each shell here as the words the install takes (a program printing its argv in
    # place of studio.py), its paths with a space, another script and a value starting with "-"
    # (its paths relative to the work folder, which may hold a quote itself, and the line taken as UTF-8 whatever this
    # console prints: the console's own part is checked above)
    class Utf8:
        encoding = 'utf-8'

    assert plugins.command_line(bullet, Utf8()) is not None and plugins.command_line(unseen, Utf8()) is None

    echo = work / 'echo_args.py'
    echo.write_text('import json, sys\nprint(json.dumps(sys.argv[1:]))\n', encoding='utf-8')
    config, into = Path('with space') / 'c.json', Path('\u92fc\u7434 home')
    line = pluginstall.install_line(
        'o', 'repo', commit, config, '-result.json', into, 'Music Packs/Ragtime', [sys.executable, echo.name], Utf8()
    )
    assert line is not None or plugins.shell_word(sys.executable) is None, line  # Python's own path may hold a quote
    want = ['plugin', 'add', f'https://github.com/o/repo@{commit}', f'--config={config}', '--output=-result.json']
    want += [f'--into={into}', '--folder=Music Packs/Ragtime', '--yes']
    shells = _shells()
    for name, argv in shells if line is not None else ():
        r = subprocess.run(argv(line), capture_output=True, text=True, encoding='utf-8', cwd=work)
        assert r.returncode == 0 and json.loads(r.stdout) == want, (name, line, r.stdout, r.stderr[-300:])
    for quote in ("O'Brien", 'O\u2019Brien'):  # no spelling both shells read alike: no line, a sentence
        assert pluginstall.install_line('o', 'repo', commit, work / quote / 'c.json', 'x.json', None, None) is None
    # the printed line, run as printed by a shell here (the archive the preview kept, nothing fetched): that folder's
    # plugin alone
    exe = pluginstall._shell_word(sys.executable)
    if printed is None or exe is None:
        # no line printed here (a path holds a quote, or a character this console does not print): the install the line
        # stands for, which takes the archive the preview kept and asks for nothing
        with _github_stand_in({}) as net:
            pluginstall.add(f'https://github.com/o/repo@{commit}', base, out, h, yes=True, folder='plugins/alpha')
        assert net.asked == [], net.asked
    else:
        run_line = exe + printed[len('python') :]
        env = {k: v for k, v in os.environ.items() if k != 'MUSIC_SKILL_CONFIG'}
        argv = shells[0][1](run_line) if shells else [sys.executable] + __import__('shlex').split(printed)[1:]
        r = subprocess.run(argv, capture_output=True, text=True, encoding='utf-8', env=env)
        assert r.returncode == 0, (run_line, r.stderr[-600:])
    installed = json.loads(out.read_text(encoding='utf-8'))['plugins']['installed']['alpha-pack@0.1.0']
    assert installed['source'] == 'https://github.com/o/repo' and installed['commit'] == commit, installed
    assert installed['source_folder'] == 'plugins/alpha' and Path(installed['folder']) == h / 'alpha-pack@0.1.0'
    got = {f.relative_to(h / 'alpha-pack@0.1.0').as_posix() for f in (h / 'alpha-pack@0.1.0').rglob('*') if f.is_file()}
    assert got == set(json.loads((a / plugins.MANIFEST).read_text(encoding='utf-8'))['files']) | {plugins.MANIFEST}, got
    assert not (h / 'beta-pack@0.1.0').exists()
    key = 'alpha-pack@0.1.0'
    receipt = json.loads((h / '.receipts' / f'{key}.json').read_text(encoding='utf-8'))
    assert receipt['folder'] == 'plugins/alpha' and receipt['tag'] == 'v1' and receipt['commit'] == commit, receipt
    # an installed folder added again into a fresh --into, with a fresh configuration and with its own: its repository
    # folder kept, so its pin and install hint name it
    for cfg_from, tag_ in ((base, 'fresh'), (out, 'own')):
        moved = work / f'cfg_moved_{tag_}.json'
        pluginstall.add(str(h / key), cfg_from, moved, work / f'moved_home_{tag_}', yes=True)
        rec = json.loads(moved.read_text(encoding='utf-8'))['plugins']['installed'][key]
        assert rec['source_folder'] == 'plugins/alpha' and rec['commit'] == commit, rec
        receipt = json.loads((work / f'moved_home_{tag_}' / '.receipts' / f'{key}.json').read_text(encoding='utf-8'))
        assert receipt['folder'] == 'plugins/alpha', receipt
    # a kept archive gone between the preview and the install: a fresh preview is asked for, nothing fetched silently;
    # the kept archive changed: a preview fetches again, records anew, and the install takes it
    with _github_stand_in(served) as net:
        out2, h2 = work / 'cfg_tag_2.json', work / 'tag_home_2'
        pluginstall.add('https://github.com/o/repo@v1', base, out2, h2, folder='plugins/beta')
        archives = h2 / '.staging' / 'archives'
        kept = next(iter(archives.glob(f'o-repo-{commit}.*.zip')), None)  # kept by its own SHA-256 beside the commit
        assert kept is not None and kept.is_file(), sorted(archives.iterdir())
        os.remove(kept)
        try:
            pluginstall.add(f'https://github.com/o/repo@{commit}', base, out2, h2, yes=True, folder='plugins/beta')
            raise AssertionError('an install fetched what its preview had not checked')
        except ValueError as e:
            assert 'run the preview again' in str(e), e
        assert len(net.asked) == 1 and not out2.exists(), net.asked
        kept.write_bytes(
            _repo_zip(work, 'repo-x', commit.encode(), {'plugins/beta': a})
        )  # another archive in its place
        rejects_with(
            ValueError,
            lambda: pluginstall.add(
                f'https://github.com/o/repo@{commit}', base, out2, h2, yes=True, folder='plugins/beta'
            ),
        )
        said = pluginstall.add(f'https://github.com/o/repo@{commit}', base, out2, h2, folder='plugins/beta')
        assert 'beta-pack' in said and len(net.asked) == 2, (said[-200:], net.asked)  # fetched again
        # an archive in the kept one's place that gives the same manifest (its top folder renamed): not the archive the
        # preview checked, refused
        saved = kept.read_bytes()
        kept.write_bytes(_repo_zip(work, 'repo-v2', commit.encode(), {'plugins/alpha': a, 'plugins/beta': b}))
        try:
            pluginstall.add(f'https://github.com/o/repo@{commit}', base, out2, h2, yes=True, folder='plugins/beta')
            raise AssertionError('an archive the preview had not checked was installed (its manifest the same)')
        except ValueError as e:
            assert 'gone or changed' in str(e), e
        kept.write_bytes(saved)
        # a record edited: another manifest's hash in it, then null in its place (read as no record, it installed
        # unchecked): refused, a fresh preview asked for
        rec_path = pluginstall._preview_path(kept.parent, 'o', 'repo', commit, 'plugins/beta')
        rec = json.loads(rec_path.read_text(encoding='utf-8'))
        for edited, said_by in (
            (json.dumps({**rec, 'manifest_sha256': 'f' * 64}), 'the manifest the preview showed'),
            ('null', 'run the preview again'),
        ):
            rec_path.write_text(edited, encoding='utf-8')
            try:
                pluginstall.add(f'https://github.com/o/repo@{commit}', base, out2, h2, yes=True, folder='plugins/beta')
                raise AssertionError(f'an edited record was taken: {edited[:40]}')
            except ValueError as e:
                assert said_by in str(e), e
        assert len(net.asked) == 2 and not out2.exists(), net.asked
        pluginstall.add(f'https://github.com/o/repo@{commit}', base, out2, h2, folder='plugins/beta')  # recorded anew
        pluginstall.add(f'https://github.com/o/repo@{commit}', base, out2, h2, yes=True, folder='plugins/beta')
        assert 'beta-pack' in json.loads(out2.read_text(encoding='utf-8'))['plugins']['enabled']
    # a pin's folder: pins_shape, song.pin, start's script line, plugin pin, availability
    snap = plugins.snapshot_for(out)
    pin = snap.plugins['alpha-pack'].pin()
    assert pin['folder'] == 'plugins/alpha' and "folder='plugins/alpha'" in snap.pin_line('alpha-pack'), pin
    plugins.pins_shape({'alpha-pack': pin})
    for bad in ({**pin, 'folder': '../x'}, {**pin, 'commit': None}, {**pin, 'folder': 'x' * 1001}):
        rejects_with(ValueError, lambda: plugins.pins_shape({'alpha-pack': bad}))
    with plugins.activate(snap):
        state, _, why = plugins.availability('alpha-pack', {**pin, 'folder': 'plugins/other'})
        assert state == 'other' and 'folder' in why, (state, why)
    # held from a local folder (no commit): a pin of one folder of a repository is still another plugin's
    local_cfg = work / 'cfg_tag_local.json'
    if not local_cfg.exists():
        pluginstall.add(str(a), base, local_cfg, work / 'tag_home_local', yes=True)
    local = plugins.snapshot_for(local_cfg)
    with plugins.activate(local):
        state, _, why = plugins.availability(
            'alpha-pack', {**local.plugins['alpha-pack'].pin(), 'commit': commit, 'folder': 'plugins/alpha'}
        )
        assert state == 'other' and 'folder' in why, (state, why)
    song = Song('Folder', bars=2, tempo=100)
    song.section('a', 2, 'a section')
    song.pin('alpha-pack', **pin)
    assert song.project['plugins']['alpha-pack']['folder'] == 'plugins/alpha'
    from musiclib.starter import script

    text = script('Folder', [('a', 2)], [], 100, (4, 4), None, None, {'alpha-pack': pin})
    assert "folder='plugins/alpha')" in text, text
    raw = example()
    raw['style'] = 'alpha-pack:rag/stride'
    save_json(work / 'tag_unpinned.json', raw)
    pluginstall.pin(work / 'tag_unpinned.json', 'alpha-pack', out, work / 'tag_pinned.json')
    assert json.loads((work / 'tag_pinned.json').read_text(encoding='utf-8'))['plugins']['alpha-pack'] == pin
    # a pin without one keeps its four fields, and its install hint names the folder only where it has one
    assert 'folder' not in plugins.snapshot_for(plain).plugins['alpha-pack'].pin()
    assert '--folder=plugins/alpha' in plugins._install_hint(pin)  # one word, as both shells read it
    return {'tag': 'v1', 'commit': commit, 'shells': [n for n, _ in shells], 'folder': 'plugins/alpha'}


def lineups_start_a_piece(S):
    """A plugin's line-up gives start the --part lines a user would: its project and script the same files as those
    lines given by hand, with a core sound and with the pack's preset; a --part of the same id replaces the line-up's
    where it stands (a part replaced is never resolved, so its sound need not be there); an unknown line-up is refused
    naming the plugin's; a part naming no configured sound is refused as --part is; the line-up's plugin is not pinned.
    A plugin's own instrument is named by --part and by a line-up as plugin:<plugin>:<instrument>."""
    rejects_with, work = S['rejects_with'], S['work']
    from musiclib.starter import start

    def lineups(data):
        rows = [
            (
                'trio',
                ['lead melody synth:test-pack:reed', 'keys harmony synth:pwm_strings', 'bass bass synth:sub_bass'],
            ),
            ('core', ['keys harmony synth:pwm_strings', 'bass bass synth:sub_bass']),
            ('ghost', ['lead melody synth:gone-pack:x', 'bass bass synth:sub_bass']),
        ]
        data['lineups.json'] = json.dumps(
            {
                'entries': [
                    {'id': i, 'basis': 'taste', 'sources': [], 'entry': {'use': 'a test line-up', 'parts': p}}
                    for i, p in rows
                ]
            }
        ).encode()

    cfg = installed_config(S, 'lineup', tweak=lineups)
    snap = plugins.snapshot_for(cfg)
    assert snap.problems() == [] and sorted(snap._lineups) == ['test-pack:core', 'test-pack:ghost', 'test-pack:trio']

    def started(tag, parts, lineup=None):
        folder = work / f'lineup_{tag}'
        with plugins.activate(snap):
            start(folder, 'Line-up', ['a:2'], parts, config=str(cfg), lineup=lineup)
        return {n: (folder / n).read_bytes() for n in ('compose.py', 'song.json')}

    by_hand = started(
        'hand', ['lead melody synth:test-pack:reed', 'keys harmony synth:pwm_strings', 'bass bass synth:sub_bass']
    )
    assert started('trio', None, 'test-pack:trio') == by_hand
    replaced = started('swap', ['keys harmony synth:warm_pad', 'pad texture synth:trance_pad'], 'test-pack:trio')
    assert replaced == started(
        'swap_hand',
        [
            'lead melody synth:test-pack:reed',
            'keys harmony synth:warm_pad',
            'bass bass synth:sub_bass',
            'pad texture synth:trance_pad',
        ],
    )
    core = json.loads(started('core', None, 'test-pack:core')['song.json'])
    assert 'plugins' not in core, core.get('plugins')  # a line-up leaves nothing of its plugin in the project
    pinned = json.loads(by_hand['song.json'])['plugins']
    assert set(pinned) == {'test-pack'}  # the pack's preset a part names pins it, as --part does
    started(
        'ghost_swap', ['lead melody synth:pwm_strings'], 'test-pack:ghost'
    )  # the missing sound replaced: never looked up
    with plugins.activate(snap):
        rejects_with(
            ValueError,
            lambda: start(work / 'lineup_ghost', 'G', ['a:2'], None, config=str(cfg), lineup='test-pack:ghost'),
        )
        try:
            start(work / 'lineup_unknown', 'U', ['a:2'], None, config=str(cfg), lineup='test-pack:quartet')
            raise AssertionError('an unknown line-up passed')
        except ValueError as e:
            assert 'test-pack:core, test-pack:ghost, test-pack:trio' in str(e), e
        rejects_with(ValueError, lambda: start(work / 'lineup_none', 'N', ['a:2'], None, config=str(cfg)))
    # whatever is asked of a plugin by its name where it is off, not here, or not usable: refused with what there is to do
    held = json.loads(cfg.read_text(encoding='utf-8'))
    held['plugins']['enabled'] = {}
    odd = plugins.snapshot_for(cfg)
    odd.plugins['test-pack'].problems.append(('files', 'styles.json changed'))
    for none, end in (
        (
            plugins.registry(held),
            "; studio.py plugin enable test-pack --config <config> --output <new config> enables it, on the user's word",
        ),
        (plugins.registry({}), "; studio.py plugin add installs one, on the user's word"),
        (odd, 'the plugin test-pack@0.1.0 cannot be used here: styles.json changed (files)'),
    ):
        for take in (none.lineup, none.pattern, none.bank, none.surge_patch, none.preset):
            try:
                take('test-pack:nothing')
                raise AssertionError(f'{take.__name__}: something of a plugin that is not to be had')
            except ValueError as e:
                assert str(e).endswith(end), (take.__name__, e)
    listed = pluginstall.listing(cfg)
    assert 'line-ups (start --lineup): test-pack:trio, test-pack:core, test-pack:ghost' in listed, listed
    _instrument_named_by_start(S)
    return {'lineups': 3, 'same_as_by_hand': True, 'its_own_instrument': True}


def _instrument_named_by_start(S):
    """`start` writes a part on a plugin's instrument (plugin:<plugin>:<instrument>), named by --part or by the plugin's
    own line-up, at the command line too: its engine, its pin, and a placeholder note on a key it declares; an instrument
    no plugin declares, an effect, a name that is none, no configuration, and a plugin whose engines use is off are each
    refused before anything is written."""
    work = S['work']
    from musiclib.starter import start

    src = make_tone_pack(work / 'lineup_tone_src')
    parts = ['lead melody plugin:tone-pack:tone', 'low bass plugin:tone-pack:low']
    entry = {'use': 'a test line-up', 'parts': parts}
    rows = json.dumps({'entries': [{'id': 'duo', 'basis': 'taste', 'sources': [], 'entry': entry}]}).encode()
    (src / 'lineups.json').write_bytes(rows)
    manifest = json.loads((src / plugins.MANIFEST).read_text(encoding='utf-8'))
    manifest['provides']['engines']['low'] = {'kind': 'instrument', 'help': 'its low keys', 'range': [24, 48]}
    manifest['provides']['lineups'] = 'lineups.json'
    manifest['files']['lineups.json'] = _sha(rows)
    (src / plugins.MANIFEST).write_text(json.dumps(manifest, indent=1), encoding='utf-8')
    off, cfg = work / 'lineup_tone_off.json', work / 'lineup_tone_on.json'
    if not cfg.exists():
        pluginstall.add(str(src), fresh_config(S, 'base_lineup_tone'), off, home(S) / 'lineup_tone', yes=True)
        pluginstall.enable('tone-pack', off, cfg, code=True)

    def started(tag, given, lineup=None, config=cfg):
        folder = work / f'lineup_tone_{tag}'
        with plugins.activate(plugins.snapshot_for(config) if config else None):
            start(folder, 'Tones', ['a:2'], given, config=str(config) if config else None, lineup=lineup)
        return {n: (folder / n).read_bytes() for n in ('compose.py', 'song.json')}

    by_hand = started('hand', parts)
    assert started('duo', None, 'tone-pack:duo') == by_hand
    song = json.loads(by_hand['song.json'])
    assert [(t['engine'], t['plugin'], t['notes'][0]['pitch']) for t in song['tracks']] == [
        ('plugin', {'engine': 'tone-pack:tone'}, 60),
        ('plugin', {'engine': 'tone-pack:low'}, 48),  # the declared key nearest middle C
    ], song['tracks']
    assert set(song['plugins']) == {'tone-pack'}
    assert b"engine='plugin', plugin={'engine': 'tone-pack:tone'})" in by_hand['compose.py']
    folder = work / 'lineup_tone_command'
    argv = [sys.executable, str(SCRIPTS / 'studio.py'), 'start', str(folder), '--title', 'Tones', '--tempo', '100']
    argv += ['--section', 'a:2', '--config', str(cfg)]
    env = {k: v for k, v in os.environ.items() if k != 'MUSIC_SKILL_CONFIG'}
    r = subprocess.run(
        argv + [x for given in parts for x in ('--part', given)],
        capture_output=True,
        text=True,
        encoding='utf-8',
        env=env,
    )
    assert r.returncode == 0, r.stderr[-900:]
    assert {n: (folder / n).read_bytes() for n in by_hand} == by_hand
    for tag, given, config, words in (
        ('unknown', 'plugin:tone-pack:bell', cfg, "declares no engine 'bell'; it declares low, soften, tone"),
        ('effect', 'plugin:tone-pack:soften', cfg, 'tone-pack:soften is an effect'),
        ('empty', 'plugin:', cfg, 'a plugin part is plugin:<plugin>:<its instrument>, one word'),
        ('bare', 'plugin:tone', cfg, '<plugin>:<engine>'),
        ('without', 'plugin:tone-pack:tone', None, 'give --config'),
        ('off', 'plugin:tone-pack:tone', off, 'studio.py plugin enable tone-pack --code'),
    ):
        try:
            started(tag, [f'lead melody {given}'], config=config)
            raise AssertionError(f'{given} passed ({tag})')
        except (ValueError, plugins.PluginProblem) as e:
            assert words in str(e), (tag, e)
        assert not (work / f'lineup_tone_{tag}').exists(), tag
    _instrument_read_unrendered(S, song, off, cfg)


def _instrument_read_unrendered(S, song, off, cfg):
    """A piece with a part on a plugin's instrument, read without a renderer: the take's key holds what its program is
    given, the engine, the settings, the notes and the length, so a name for the part, a comment, a note's new id, a
    section renamed or added, a tempo written another way or settings written empty make nothing again, nor does another
    program that does not play it, and a second part that plays the same has a take of its own (a varying instrument
    doubled is two takes); the notes in seconds its job gives agree with its MIDI file where two tempo changes fall on
    one tick; a plugin installed and off is refused with the line that enables it, `--code` in it; and a version whose
    engine of that name is another kind is refused as one that lacks it, `validate --json` in one document.  Each line
    it is told to run, run as it stands, opens the piece."""
    from musiclib import midi, plugengine, pluginrun, render

    work, p = S['work'], copy.deepcopy(song)
    for bpm, before in ((60, 120), (120, 60)):  # both on the first tick, where the file's second one holds
        p['clock']['tempo'] = [[0, before], [0.0001, bpm]]
        lead, clock, events = p['tracks'][0], Clock(p), work / f'lineup_tone_events_{bpm}.mid'
        plugengine.write_events(p, clock, lead, events)
        parsed = midi.read_own(events)
        (note,) = [n for t in parsed['tracks'] for n in t['notes']]
        (told,) = plugengine.notes_in_seconds(events, clock)
        ends = [note[k] / parsed['division'] * 60 / bpm for k in ('tick', 'end_tick')]
        assert abs(told['on'] - ends[0]) < 1e-6 and abs(told['off'] - ends[1]) < 1e-6 and ends[1] > ends[0], (
            told,
            ends,
        )

    # the file is the one the skill's own samplers are given, its tempo with the slowings laid, but for the sections
    turns = [[1, p['clock']['meter']], [2, [3, 4]]]
    slowed = {**p, 'clock': {**p['clock'], 'meters': turns, 'rubato': {'final_beats': 3, 'final_ratio': 0.7}}}
    moved = {'cc': [[0, 64, 127], [2, 64, 0], [0, 1, 90]], 'bend': [[0, 0], [1, 2], [2, 0]]}
    ridden = {**lead, 'performance': {**lead['performance'], **moved}}
    plugengine.write_events(slowed, Clock(slowed), ridden, work / 'lineup_tone_slowed.mid')
    midi.write(slowed, work / 'lineup_tone_whole.mid', [ridden], single_stem=True, render=True)
    given, whole = (midi.read_own(work / f'lineup_tone_{x}.mid') for x in ('slowed', 'whole'))
    given['events'] += len(p['sections'])  # a marker each, all that is left out
    assert given == whole and len(given['tempos']) > 20 and p['sections'], (given, whole)

    def made(fluidsynth='a', part=None, performance=None, clock=None, sections=None, piece=None, **plugin):
        q = {**copy.deepcopy(p), 'sections': sections or p['sections'], **(piece or {})}
        q['clock'].update({'tail_seconds': 1, **(clock or {})})
        q['tracks'][0] = t = {**q['tracks'][0], **(part or {}), 'plugin': {'engine': 'tone-pack:tone', **plugin}}
        file = work / 'lineup_tone_key.mid'
        plugengine.write_events(q, Clock(q), t, file)  # as the render writes it
        deps = render.take_programs({'fluidsynth': {'path': 'fluidsynth', 'sha256': fluidsynth * 64}}, t, None)
        deps['plugin'] = plugengine.dependencies(t, file)
        return q, t, render.digest(render.synthesis_identity(q, Clock(q), t, deps, 'r', performance))

    def key(**k):
        return made(**k)[2]

    def stem(**k):
        cfg = {'ffmpeg': {'sha256': 'f' * 64}}
        return render.digest(render.stem_identity(*made(**k), 'its samples', 9600, 'r', cfg))

    (written,) = lead['notes']
    renamed = {**lead['performance'], 'notes': {'another': lead['performance']['notes'][written['id']]}}
    with plugins.activate(plugins.snapshot_for(cfg)):
        same = {
            key(),
            key(settings={}),
            key(comment='near and dry'),
            key(fluidsynth='b'),
            key(part={'name': 'Concert reed'}),
            key(part={'role': 'countermelody', 'description': 'the reed', 'comment': 'for the legend'}),
            key(part={'notes': [{**written, 'id': 'another', 'comment': 'the first'}], 'performance': renamed}),
            key(performance={'version': 2, 'depth': 1, 'off': [], 'applied': ['a device of another part']}),
            key(sections=[{**s, 'id': f'{s["id"]}_named_again'} for s in p['sections']]),
            key(sections=[*p['sections'], {'id': 'one_more', 'start_bar': 1, 'bars': 1}]),
            key(clock={'tempo': [[float(b), float(v)] for b, v in p['clock']['tempo']], 'rubato': {}}),
        }
        others = [
            key(settings={'brightness': 0.3}),
            key(engine='tone-pack:low'),
            key(part={'notes': [{**written, 'pitch': written['pitch'] + 1}]}),
            key(clock={'tail_seconds': 2}),
            key(clock={'tempo': [[0, 90]]}),
            key(part={'id': 'lead_right'}),
        ]
        assert len(same) == 1 and len({*same, *others}) == 7, (same, others)
        # what a sampler draws its recordings by in a passage is nothing to a plugin, drums or not
        cut = {'performance': {'version': 2, 'prepared': {'start_tick': 960, 'repeats': {'lead': {'60': [0]}}}}}
        assert key(part={'drums': True}) == key(part={'drums': True}, piece=cut) != key()
        # two tempo maps the file, written in ticks, holds alike: one take, and a stem each, for an automation or a
        # delay lies on the clock itself (the map written exactly was given the stem of the rounded one)
        maps = [{'tempo': [[0, 120], [beat, 80], [beat + 4, 120]]} for beat in (0.333, 1 / 3)]
        assert key(clock=maps[0]) == key(clock=maps[1]) and stem(clock=maps[0]) != stem(clock=maps[1])
        assert stem() == stem(comment='near and dry') == stem(part={'name': 'Concert reed'})
    # where no level can be set by its take, the message names its log only where this render ran its program, and its
    # notes only where the take is too quiet
    logs = work / 'lineup_tone_render' / 'logs'
    logs.mkdir(parents=True, exist_ok=True)
    said = [render._engine_log(lead, work / 'lineup_tone_render', quiet=q) for q in (True, False)]
    plugengine.log_of(logs, 'lead').write_bytes(b'')
    said += [render._engine_log(lead, work / 'lineup_tone_render', quiet=q) for q in (True, False)]
    assert [('its log' in x, 'long and loud enough' in x) for x in said] == [
        (False, True),
        (False, False),
        (True, True),
        (True, False),
    ], said

    def as_told(said, config, tag):
        """The line a message gives, run as it stands, its two files named (it was printed without them, and stopped as it
        was typed): the configuration it writes."""
        (line,) = re.findall(r'studio\.py (plugin enable .+?) enables it', said)
        out = work / f'lineup_tone_told_{tag}.json'
        named = {'<config>': str(config), '<new config>': str(out)}
        argv = [
            sys.executable,
            str(SCRIPTS / 'studio.py'),
            *(named.get(w, w) for w in re.findall(r'<[^>]+>|\S+', line)),
        ]
        r = subprocess.run(argv, capture_output=True, text=True, encoding='utf-8')
        assert r.returncode == 0, (tag, line, r.stderr)
        return out

    softened = copy.deepcopy(song)
    softened['tracks'] = [{**softened['tracks'][0], 'engine': 'synth', 'synth': {'preset': 'warm_pad'}}]
    del softened['tracks'][0]['plugin']
    softened['tracks'][0]['mix'] = {**song['tracks'][0]['mix'], 'plugin_fx': [{'effect': 'tone-pack:soften'}]}
    with plugins.activate(plugins.snapshot_for(cfg)):
        validate(softened)
    with plugins.activate(plugins.snapshot_for(off)):
        for tag, q in (('an instrument', song), ('an effect', softened)):
            try:
                validate(q)
                raise AssertionError(f'{tag} of a plugin that is off passed')
            except plugins.PluginProblem as e:
                assert 'plugin enable tone-pack --code --config <config> --output <new config> enables it' in str(e), (
                    tag,
                    e,
                )
                said = str(e)
    with plugins.activate(plugins.snapshot_for(as_told(said, off, 'off'))):
        assert validate(softened)['warnings'] == []
    # a piece that takes only a preset of a plugin that runs code: the line holds --code all the same (without it the
    # command it gave was refused), and one of a plugin that runs none does not
    src = make_tone_pack(work / 'lineup_tone_src_reeds', name='reed-pack')
    m = json.loads((src / plugins.MANIFEST).read_text(encoding='utf-8'))
    reeds = make_pack(work / 'lineup_tone_reeds', name='reed-pack')
    (src / 'synth_presets.json').write_bytes((reeds / 'synth_presets.json').read_bytes())
    m['provides']['synth_presets'] = 'synth_presets.json'
    m['files']['synth_presets.json'] = _sha((src / 'synth_presets.json').read_bytes())
    (src / plugins.MANIFEST).write_text(json.dumps(m, indent=1), encoding='utf-8')
    both = {'reed-pack@0.1.0': {'folder': str(reeds)}, 'reed-pack@0.2.0': {'folder': str(src)}}
    both = plugins.Snapshot({}, {}, {}, {}, both)
    assert [both.to_enable('reed-pack', v) for v in ('0.1.0', '0.2.0', '0.3.0')] == [
        'reed-pack@0.1.0',
        'reed-pack@0.2.0 --code',
        '<reed-pack@0.1.0 or reed-pack@0.2.0> --code',
    ]
    # for a use of its program, the versions that have it to choose from; where none has, no line is given
    assert both.to_enable('reed-pack', use='engines') == 'reed-pack@0.2.0 --code'
    with plugins.activate(both):
        for use, words in (('engines', 'enable reed-pack@0.2.0 --code --config'), ('commands', 'declares commands')):
            try:
                pluginrun.enabled('reed-pack', use)
                raise AssertionError(f'{use} of a plugin that is off')
            except ValueError as e:
                assert words in str(e) and ('plugin enable' in str(e)) == (use == 'engines'), (use, e)
    for tag, folder, flag in (('code', src, ' --code'), ('data', reeds, '')):
        added, shut = work / f'lineup_tone_reeds_{tag}.json', work / f'lineup_tone_reeds_{tag}_off.json'
        if not added.exists():
            pluginstall.add(str(folder), fresh_config(S, f'base_{tag}'), added, home(S) / f'reeds_{tag}', yes=True)
        held = json.loads(added.read_text(encoding='utf-8'))
        held['plugins']['enabled'] = {}
        save_json(shut, held)
        opened = work / f'lineup_tone_reeds_{tag}_on.json'
        if not opened.exists():
            pluginstall.enable('reed-pack', shut, opened, code=True)
        snap = plugins.snapshot_for(opened)
        reed = copy.deepcopy(song)
        reed['tracks'] = [{**song['tracks'][0], 'engine': 'synth', 'synth': {'preset': 'reed-pack:reed'}}]
        del reed['tracks'][0]['plugin']
        kept = {'kept': {'synth_presets': {'reed': copy.deepcopy(REED)}}}
        reed['plugins'] = {'reed-pack': {**snap.plugins['reed-pack'].pin(), **kept}}
        with plugins.activate(plugins.snapshot_for(shut)):
            (said,) = validate(reed)['warnings']
        line = f'studio.py plugin enable reed-pack{flag} --config <config> --output <new config>'
        assert said.endswith(f"; {line} enables it, on the user's word"), said
        with plugins.activate(plugins.snapshot_for(as_told(said, shut, f'reeds_{tag}'))):
            assert validate(reed)['warnings'] == []
    turned = work / 'lineup_tone_turned.json'
    if not turned.exists():
        src = make_tone_pack(work / 'lineup_tone_src_turned', version='0.2.0')
        m = json.loads((src / plugins.MANIFEST).read_text(encoding='utf-8'))
        m['provides']['engines'] = {
            'tone': {'kind': 'effect', 'help': 'the same name, now an effect'},
            'soften': {'kind': 'instrument', 'help': 'the same name, now an instrument', 'range': [24, 108]},
        }
        (src / plugins.MANIFEST).write_text(json.dumps(m, indent=1), encoding='utf-8')
        added = work / 'lineup_tone_turned_off.json'
        pluginstall.add(str(src), fresh_config(S, 'base_lineup_tone2'), added, home(S) / 'lineup_tone', yes=True)
        pluginstall.enable('tone-pack', added, turned, code=True)
    save_json(work / 'lineup_tone_softened.json', softened)
    env = {**os.environ, 'MUSIC_SKILL_CONFIG': str(turned)}
    for file, entry in (('lineup_tone_hand/song.json', 'tone'), ('lineup_tone_softened.json', 'soften')):
        argv = [sys.executable, str(SCRIPTS / 'studio.py'), 'validate', str(work / file), '--json']
        r = subprocess.run(argv, capture_output=True, text=True, encoding='utf-8', env=env)
        doc = json.loads(r.stdout)['plugin_problem']
        assert r.returncode == 2 and (doc['entry'], doc['enabled']['version']) == (f'tone-pack:{entry}', '0.2.0'), (
            entry,
            r.stdout,
        )
    # with the pinned version installed beside it, the refusal ends with the line that enables that one
    beside = work / 'lineup_tone_beside.json'
    if not beside.exists():
        pluginstall.add(str(work / 'lineup_tone_src'), turned, beside, home(S) / 'lineup_tone_beside', yes=True)
    with plugins.activate(plugins.snapshot_for(beside)):
        try:
            validate(song)
            raise AssertionError('an instrument that is now an effect passed')
        except plugins.PluginProblem as e:
            assert 'studio.py plugin enable tone-pack@0.1.0 --code --config <config> --output ' in str(e), e
            said = str(e)
    with plugins.activate(plugins.snapshot_for(as_told(said, beside, 'beside'))):
        assert validate(song)['warnings'] == []


def patterns_play_as_inline(S):
    """A plugin's rhythm pattern played by bass, accompaniment and drums gives the notes its marks given inline give,
    with the same seed; its accents raise only the accented hits' velocities, by ACCENT; it plays only in bars of its
    own meter (a 6/8 pattern refused in 3/4, as a 4/4 one is); a drums pattern naming a voice drums does not play is
    refused with the list; a pattern of another length is the plugin's problem, left out."""
    rejects_with = S['rejects_with']
    from musiclib import blocks

    groove = {'kick': 'x...x...x...x...', 'snare': '....x.......x...', 'closed_hat': 'xoxoxoxoxoxoxoxo'}
    ride = {'crash': 'x...............', 'kick': 'x...x...x...x...'}
    line = 'x..x..x.o..x....'

    def patterns(data):
        rows = [
            ('groove', {'meter': [4, 4], 'steps': 16, 'voices': groove}),
            (
                'groove_accents',
                {
                    'meter': [4, 4],
                    'steps': 16,
                    'voices': groove,
                    'accents': {'snare': '....>.......>...', 'kick': '>...............'},
                },
            ),
            (
                'ride_accents',
                {'meter': [4, 4], 'steps': 16, 'voices': ride, 'accents': {'crash': '>...............'}},
            ),
            ('line', {'meter': [4, 4], 'steps': 16, 'voices': {'bass': line}}),
            (
                'line_accents',
                {
                    'meter': [4, 4],
                    'steps': 16,
                    'voices': {
                        'bass': line,
                        'keys': 'x.......x.......',
                        'pad': 'x.......x.......',
                        'stab': 'x.......x.......',
                        'late': 'x.......x.......',
                    },
                    'accents': {
                        'bass': '>..>............',
                        'keys': '>.......>.......',
                        'stab': '>...............',
                        'late': '........>.......',
                    },
                },
            ),
            (
                'probable_accents',
                {
                    'meter': [4, 4],
                    'steps': 16,
                    'voices': {'bass': 'x.o.x.o.x.o.x.o.'},
                    'accents': {'bass': '..>...>...>...>.'},
                },
            ),
            ('rested', {'meter': [4, 4], 'steps': 16, 'voices': {'bass': line, 'rest': '.' * 16}}),
            ('waltz', {'meter': [6, 8], 'steps': 12, 'voices': {'kick': 'x.....x.....'}}),
            ('cowbell', {'meter': [4, 4], 'steps': 16, 'voices': {'cowbell': 'x...x...x...x...'}}),
            ('short', {'meter': [4, 4], 'steps': 12, 'voices': {'kick': 'x...x...x...'}}),
        ]
        data['patterns.json'] = json.dumps(
            {
                'entries': [
                    {'id': i, 'basis': 'taste', 'sources': [], 'entry': {**e, 'use': 'a test pattern'}} for i, e in rows
                ]
            }
        ).encode()

    cfg = str(installed_config(S, 'patterns', tweak=patterns))
    snap = plugins.snapshot_for(cfg)
    assert [w for _, w, _ in snap.problems()] == ['pattern short'], snap.problems()  # 12 steps is no bar of 4/4
    assert (
        blocks.pattern('test-pack:groove', config=cfg) == groove
        and blocks.pattern('test-pack:line', 'bass', config=cfg) == line
    )
    with plugins.activate(plugins.registry({})):  # whatever the process holds
        assert blocks.pattern('test-pack:groove', config=cfg) == groove
    base = dict(seed=7, feel='rock', complexity=0.5, intensity=0.6, fills=0)
    inline = blocks.drums(4, [4, 4], pattern=groove, **base)
    packed = blocks.drums(4, [4, 4], pattern='test-pack:groove', config=cfg, **base)
    assert packed['notes'] == inline['notes'] and packed['record']['pattern_from'] == 'test-pack:groove'
    accented = blocks.drums(4, [4, 4], pattern='test-pack:groove_accents', config=cfg, **base)['notes']
    raised = 0
    for a, b in zip(inline['notes'], accented):
        assert (a['on'], a['pitch'], a['duration']) == (b['on'], b['pitch'], b['duration']), (a, b)
        step = round((a['on'] % 4) * 4)
        marked = (a['pitch'] == 38 and step in (4, 12)) or (a['pitch'] == 36 and step == 0)
        assert b['velocity'] == (min(127, a['velocity'] + 10) if marked else a['velocity']), (a, b)
        raised += marked
    assert raised >= 8 and len(accented) == len(inline['notes']), raised
    # a crash marked on the downbeat a fill ends on: the note that stood there without the accent stands with it, raised
    # (the accent made the pattern's short crash the louder, and the fill's long one went)
    long_ones = 0
    for seed in range(1, 9):
        filled = {**base, 'seed': seed, 'intensity': 0.6, 'fills': 1}
        plain = blocks.drums(4, [4, 4], pattern=ride, **filled)['notes']
        hit = blocks.drums(4, [4, 4], pattern='test-pack:ride_accents', config=cfg, **filled)['notes']
        lift = lambda n: 10 if n['pitch'] == 49 and n['on'] % 4 == 0 else 0
        assert hit == [{**n, 'velocity': min(127, n['velocity'] + lift(n))} for n in plain], seed
        long_ones += sum(n['pitch'] == 49 and n['duration'] == 1.0 for n in plain)
    assert long_ones, 'no crash of a fill stood on a marked downbeat'
    chords = ['C', 'Am', 'F', 'G']
    bass = lambda pat, **k: blocks.bass(
        chords,
        [4, 4],
        seed=5,
        figure='pattern',
        complexity=0.5,
        intensity=0.6,
        low=28,
        high=52,
        push='none',
        fills=0,
        pattern=pat,
        **k,
    )
    assert bass('test-pack:line', config=cfg)['notes'] == bass(line)['notes']

    def accents_alone(plain, accented, marked_steps, what):
        """Each note as without the accents but its velocity, raised by 10 exactly at a marked step (an
        inequality alone passed a line whose every velocity was raised by one, and a comping without its accents)."""
        assert len(plain) == len(accented), (what, len(plain), len(accented))
        raised = 0
        for a, b in zip(plain, accented):
            assert (a['on'], a['pitch'], a['duration']) == (b['on'], b['pitch'], b['duration']), (what, a, b)
            marked = round((a['on'] % 4) * 4) in marked_steps
            assert b['velocity'] == (min(127, a['velocity'] + 10) if marked else a['velocity']), (what, a, b)
            raised += marked
        assert raised >= 4, (what, raised)

    accents_alone(
        bass(line)['notes'],
        bass('test-pack:line_accents', pattern_voice='bass', config=cfg)['notes'],
        (0, 3),
        'bass',
    )
    # with octaves, at the ghost's level: the accented probable hits draw no octave of their own (read after the accent,
    # one moved from 48 to 60 and every later draw with it)
    low_bass = lambda pat, **k: blocks.bass(
        chords,
        [4, 4],
        seed=1,
        figure='pattern',
        complexity=0.7,
        intensity=0,
        low=28,
        high=60,
        octaves=0.5,
        push='none',
        fills=0,
        pattern=pat,
        **k,
    )
    accents_alone(
        low_bass('x.o.x.o.x.o.x.o.')['notes'],
        low_bass('test-pack:probable_accents', config=cfg)['notes'],
        (2, 6, 10, 14),
        'bass with octaves',
    )
    rejects_with(ValueError, lambda: bass('test-pack:line_accents', config=cfg))  # two voices: name one
    rejects_with(ValueError, lambda: bass(line, pattern_voice='bass'))
    # a voice of rests alone is refused where the same bar given inline is
    rejects_with(ValueError, lambda: bass('.' * 16))
    rejects_with(ValueError, lambda: bass('test-pack:rested', pattern_voice='rest', config=cfg))
    acc = lambda pat, push='none', chords=chords, **k: blocks.accompaniment(
        chords,
        [4, 4],
        seed=3,
        figure='pattern',
        complexity=0.5,
        intensity=0.6,
        low=48,
        high=72,
        voices=3,
        push=push,
        pattern=pat,
        **k,
    )
    assert acc('test-pack:line', config=cfg)['notes'] == acc(line)['notes']
    pad = acc('test-pack:line_accents', pattern_voice='pad', config=cfg)['notes']
    assert pad == acc('x.......x.......')['notes']  # a voice without accents plays as written
    keys = acc('test-pack:line_accents', pattern_voice='keys', config=cfg)['notes']
    accents_alone(acc('x.......x.......')['notes'], keys, (0, 8), 'comping')
    # a change struck an eighth early is its own step's hit, with that step's accent or none (the pushed chord had none): the
    # changes on a downbeat raised, the one on the third beat not
    moved = dict(push='changes', chords=['C', [(0, 'Am'), (2, 'F')], 'G', 'C'])
    early = acc('test-pack:line_accents', pattern_voice='stab', config=cfg, **moved)['notes']
    assert any(n['on'] == 5.5 for n in early), early
    accents_alone(acc('x.......x.......', **moved)['notes'], early, (0, 14), 'comping, pushed')
    # and the other way about: the change on the third beat raised where it is struck, half a beat before it
    early = acc('test-pack:line_accents', pattern_voice='late', config=cfg, **moved)['notes']
    accents_alone(acc('x.......x.......', **moved)['notes'], early, (6, 8), 'comping, pushed to a third beat')
    # its own meter only: 3/4 and 6/8 both have twelve steps, the meter decides
    rejects_with(ValueError, lambda: blocks.drums(2, [3, 4], pattern='test-pack:waltz', config=cfg, **base))
    rejects_with(ValueError, lambda: blocks.drums(2, [3, 4], pattern='test-pack:groove', config=cfg, **base))
    blocks.drums(
        2,
        [6, 8],
        pattern='test-pack:waltz',
        config=cfg,
        **{**base, 'feel': 'rock_shuffle' if 'rock_shuffle' in blocks.FEELS else base['feel']},
    )
    try:
        blocks.drums(2, [4, 4], pattern='test-pack:cowbell', config=cfg, **base)
        raise AssertionError('a voice drums does not play passed')
    except ValueError as e:
        assert 'cowbell' in str(e) and 'closed_hat' in str(e), e
    rejects_with(ValueError, lambda: blocks.drums(2, [4, 4], pattern='test-pack:nothing', config=cfg, **base))
    rejects_with(ValueError, lambda: blocks.drums(2, [4, 4], pattern='test-pack:groove', **base))  # no configuration
    listed = pluginstall.listing(cfg)
    assert 'rhythm patterns (blocks): test-pack:groove' in listed, listed
    return {'patterns': 8, 'accents_raised': raised}


def _bank_archives(root, outside=False, link=False, escape=False, dotted=False, twice=False):
    """A stand-in bank's archive in each of the four formats: one top folder, a README beside the bank's folder, and in
    it an SFZ and 60 short WAVs (keys 36 to 95).  With `dotted`, as `tar czf bank.tar.gz .` packs a folder: a member for
    the folder itself, and each name after a ./ (one with another inside it); with `twice`, one file under both of its
    names.  Returns {format: bytes}."""
    import io
    import math
    import struct
    import tarfile
    import wave
    import zipfile

    members = {'bank-1.0/README.txt': b'a stand-in bank'}
    regions = []
    for key in range(36, 96):
        buf = io.BytesIO()
        with wave.open(buf, 'wb') as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(48000)
            hz = 440 * 2 ** ((key - 69) / 12)
            w.writeframes(
                b''.join(struct.pack('<h', int(9000 * math.sin(2 * math.pi * hz * i / 48000))) for i in range(2400))
            )
        members[f'bank-1.0/samples/s{key}.wav'] = buf.getvalue()
        regions.append(f'<region> sample=s{key}.wav pitch_keycenter={key} lokey={key} hikey={key}')
    # a take for each key's release and a pedal's noise, which no key starts, as sampled pianos have them
    regions.append('<region> sample=s60.wav pitch_keycenter=60 trigger=release')
    regions.append('<region> sample=s60.wav lokey=-1 hikey=-1 on_locc64=64 on_hicc64=127')
    regions.append('<region> sample=*silence group=1 lokey=0 hikey=20')  # the player's own silence: no file, and no key
    if outside:
        regions.append('<region> sample=../outside.wav pitch_keycenter=96 lokey=96 hikey=96')
        members['bank-1.0/outside.wav'] = members['bank-1.0/samples/s60.wav']
    members['bank-1.0/samples/piano.sfz'] = ('\n'.join(regions) + '\n').encode()
    if dotted:
        members = {'./' + name.replace('/s36.wav', '/./s36.wav'): data for name, data in members.items()}
    if twice:
        members['bank-1.0/samples/s60.wav'] = members['./bank-1.0/samples/s60.wav']
    out = {}
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w') as z:
        for name, data in members.items():
            z.writestr(name, data)
        if link:
            info = zipfile.ZipInfo('bank-1.0/samples/link.wav')
            info.external_attr = 0o120777 << 16
            z.writestr(info, 's60.wav')
        if escape:
            z.writestr('bank-1.0/samples/../../escape.wav', b'x')
    out['zip'] = buf.getvalue()
    for fmt, mode in (('tar.gz', 'w:gz'), ('tar.bz2', 'w:bz2'), ('tar.xz', 'w:xz')):
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode=mode) as t:
            for name in ('.', './bank-1.0', './bank-1.0/samples') if dotted else ():
                info = tarfile.TarInfo(name)
                info.type = tarfile.DIRTYPE
                t.addfile(info)
            for name, data in members.items():
                info = tarfile.TarInfo(name)
                info.size = len(data)
                t.addfile(info, io.BytesIO(data))
            if link:
                info = tarfile.TarInfo('bank-1.0/samples/link.wav')
                info.type, info.linkname = tarfile.SYMTYPE, 's60.wav'
                t.addfile(info)
        out[fmt] = buf.getvalue()
    return out


class _bank_transport:
    """A transport for fetch_soundbanks' code: {url: bytes}, each answered as from the recipe's host and ended at
    cdn.example.org, as a redirect would leave it; any other URL a 404."""

    def __init__(self, served):
        self.served, self.asked = served, []

    def open(self, request, timeout=None):
        import io
        import urllib.error

        url = request.full_url
        self.asked.append(url)
        if url not in self.served:
            raise urllib.error.HTTPError(url, 404, 'Not Found', {}, None)
        body = io.BytesIO(self.served[url])
        body.url = url.replace('banks.example.org', 'cdn.example.org')
        body.headers = {'Content-Length': str(len(self.served[url] or b''))}
        if self.served[url] is None:
            body.read = _breaks_off
        return body


def _bank_recipe(fmt, data, plays='soundfont', **change):
    recipe = {
        'title': 'Stand-in Piano',
        'author': 'selfcheck',
        'license': 'CC0 1.0',
        'license_url': 'https://creativecommons.org/publicdomain/zero/1.0/',
        'credit': 'none asked',
        'source': {
            'url': f'https://banks.example.org/piano.{fmt}',
            'size': len(data),
            'sha256': _sha(data),
            'format': fmt,
        },
        'sfz': 'bank-1.0/samples/piano.sfz',
        'folder': 'bank-1.0/samples',
        'preset': 'Stand In',
        'program': 0,
        'plays': plays,
    }
    recipe.update(change)
    return recipe


def bank_fetched_from_its_recipe(S):
    """A plugin's bank fetched from its recipe on the user's word: without --yes the recipe alone, nothing fetched; with
    it the archive (each of the four formats) downloaded through the core's fetch code with a host policy of its own
    (the redirect logged, the setup's hosts unchanged), checked, its folder unpacked by Python alone, built into a
    SoundFont or registered for sfizz, and recorded apart; a wrong size or hash, a link, an unsafe member, an SFZ
    reference outside its folder and too many members are refused; a configuration recording banks loads for a piece
    that names none, a missing file too; a bank changed after its fetch, or not fetched, is refused where a part names it."""
    rejects_with, work = S['rejects_with'], S['work']
    from argparse import Namespace

    import fetch_soundbanks
    import studio
    from musiclib import audio, instruments, pluginbank, sf2, starter

    good = _bank_archives(work)
    bad_link, bad_escape = _bank_archives(work, link=True), _bank_archives(work, escape=True)
    outside = _bank_archives(work, outside=True)
    rows = [(f'piano_{f.replace(".", "_")}', _bank_recipe(f, d)) for f, d in good.items()]
    rows += [
        ('piano_sfizz', _bank_recipe('zip', good['zip'], plays='sfizz')),
        (
            'wrong_size',
            _bank_recipe(
                'zip', good['zip'], source={**_bank_recipe('zip', good['zip'])['source'], 'size': len(good['zip']) + 1}
            ),
        ),
        (
            'wrong_hash',
            _bank_recipe('zip', good['zip'], source={**_bank_recipe('zip', good['zip'])['source'], 'sha256': '0' * 64}),
        ),
        (
            'linked',
            _bank_recipe(
                'tar.gz',
                bad_link['tar.gz'],
                source={
                    **_bank_recipe('tar.gz', bad_link['tar.gz'])['source'],
                    'url': 'https://banks.example.org/linked.tar.gz',
                },
            ),
        ),
        (
            'escaping',
            _bank_recipe(
                'zip',
                bad_escape['zip'],
                source={
                    **_bank_recipe('zip', bad_escape['zip'])['source'],
                    'url': 'https://banks.example.org/escaping.zip',
                },
            ),
        ),
        (
            'outside',
            _bank_recipe(
                'zip',
                outside['zip'],
                source={
                    **_bank_recipe('zip', outside['zip'])['source'],
                    'url': 'https://banks.example.org/outside.zip',
                },
            ),
        ),
    ]
    served = {
        r['source']['url']: d
        for (_, r), d in zip(
            rows, list(good.values()) + [good['zip']] * 3 + [bad_link['tar.gz'], bad_escape['zip'], outside['zip']]
        )
    }

    def banks(data):
        data['banks.json'] = json.dumps(
            {'entries': [{'id': i, 'basis': 'taste', 'sources': [], 'entry': r} for i, r in rows]}
        ).encode()

    cfg = installed_config(S, 'banks', tweak=banks)
    assert plugins.snapshot_for(cfg).problems() == [], plugins.snapshot_for(cfg).problems()
    hosts = set(fetch_soundbanks.HOSTS)
    home_b = work / 'bank_home'
    net = _bank_transport(served)

    def fetched(bank, out, yes=True, config=cfg):
        args = Namespace(name='test-pack', bank=bank, config=Path(config), output=Path(out), into=home_b, yes=yes)
        return studio.plugin_fetch(args, net)

    said = fetched('piano_zip', work / 'bank_cfg_preview.json', yes=False)
    assert 'Nothing is fetched' in said and 'host banks.example.org' in said and not net.asked, said
    assert f'credit its author asks for: {dict(rows)["piano_zip"]["credit"]}' in said, said
    assert not (work / 'bank_cfg_preview.json').exists() and not home_b.exists()
    # named before it is fetched, by a search and by start, with or without a word of a preset: the fetch, not "no preset"
    for words in (['test-pack:piano_zip'], ['stand', 'test-pack:piano_zip'], ['test-pack:piano_sfizz']):
        try:
            instruments.search(cfg, words)
            raise AssertionError(f'{words}: a bank not fetched was searched')
        except ValueError as e:
            assert f'plugin fetch test-pack {words[-1].partition(":")[2]}' in str(e), (words, e)
    parts = ['keys harmony test-pack:piano_zip']
    with plugins.activate(studio.command_snapshot(Namespace(command='start', part=parts, config=str(cfg)))):
        try:
            starter.start(work / 'bank_too_early', 'Bank', ['a:2'], parts, config=str(cfg))
            raise AssertionError('start named a bank not fetched')
        except ValueError as e:
            assert 'plugin fetch test-pack piano_zip' in str(e), e
    assert not (work / 'bank_too_early').exists()
    current = cfg
    for i, (bank, _) in enumerate(rows[:5]):
        out = work / f'bank_cfg_{i}.json'
        with held_by_a_scanner() as refused:
            said = fetched(bank, out, config=current)
        # the archive; the unpacked files set aside from the SoundFont built of them; the bank's folder
        assert len(refused) == 1 + (1 + (bank != 'piano_sfizz') if os.name == 'nt' else 0), refused
        assert f'test-pack:{bank} fetched and checked' in said and 'redirected to: cdn.example.org' in said, said
        # what the SoundFont built from it does not hold, on the lines of the fetch; the instrument itself holds it all
        assert ('  1 region left out for starting as a key is released' in said) == (bank != 'piano_sfizz'), said
        current = out
    assert set(fetch_soundbanks.HOSTS) == hosts  # the setup's hosts are left as they are
    recorded = json.loads(Path(current).read_text(encoding='utf-8'))['plugin_banks']
    assert sorted(recorded) == sorted(f'test-pack:{b}' for b, _ in rows[:5]), sorted(recorded)
    # the recipe of a bank fetched already is shown as before it was, its licence and credit with it; --yes is refused
    asked_before = len(net.asked)
    said = fetched('piano_zip', work / 'bank_cfg_preview.json', yes=False, config=current)
    recipe = dict(rows)['piano_zip']
    assert recipe['license'] in said and recipe['credit'] in said and 'fetched in this configuration already' in said, (
        said
    )
    assert len(net.asked) == asked_before and not (work / 'bank_cfg_preview.json').exists()
    receipt = json.loads(Path(recorded['test-pack:piano_zip']['receipt']).read_text(encoding='utf-8'))
    assert receipt['redirects'] == ['cdn.example.org'] and receipt['plugin'] == 'test-pack@0.1.0', receipt
    loaded = json.loads(Path(current).read_text(encoding='utf-8'))
    snap = plugins.snapshot_for(current)
    viewed = pluginbank.view(loaded, {'test-pack:piano_zip', 'test-pack:piano_sfizz'}, snap)
    font = viewed['soundfonts']['test-pack:piano_zip']
    tables = sf2.read(font['path'])
    assert [p['name'] for p in tables['presets']] == ['Stand In'] and font['sha256'] == recorded['test-pack:piano_zip'][
        'sha256'
    ]
    assert viewed['sfz_instruments']['test-pack:piano_sfizz']['keys'] == [36, 95], viewed['sfz_instruments'][
        'test-pack:piano_sfizz'
    ].get('keys')
    # found by the names a part uses: plugin list gives them, instruments takes them (a SoundFont's presets, an sfizz
    # bank's SFZ instrument), start's words too
    listed = pluginstall.listing(cfg)
    assert all(f'test-pack:{b}' in listed for b, _ in rows[:5]), listed
    seen = instruments.search(current, ['test-pack:piano_zip'])
    assert [(r['bank'], r['preset']) for r in seen['presets']] == [('test-pack:piano_zip', 'Stand In')], seen
    assert instruments.search(current, ['stand', 'test-pack:piano_zip'])['count'] == 1
    seen = instruments.search(current, ['test-pack:piano_sfizz'])
    assert [(r['instrument'], r['keys_midi']) for r in seen['sfz']] == [('test-pack:piano_sfizz', [36, 95])], seen
    parts = ['keys harmony test-pack:piano_zip 0:0']
    with plugins.activate(studio.command_snapshot(Namespace(command='start', part=parts, config=str(current)))):
        starter.start(work / 'bank_started', 'Bank', ['a:2'], parts, config=str(current))
    begun = json.loads((work / 'bank_started' / 'song.json').read_text(encoding='utf-8'))
    assert begun['tracks'][0]['soundfont'] == 'test-pack:piano_zip' and set(begun['plugins']) == {'test-pack'}, begun
    # a download that is not what the recipe says is tried again after 3, 6 and 12 seconds (counted here, not waited)
    waited, clock = [], fetch_soundbanks.time
    fetch_soundbanks.time = Namespace(**{**vars(clock), 'sleep': waited.append})
    try:
        for bank, _ in rows[5:]:
            rejects_with(
                (ValueError, OSError), lambda: fetched(bank, work / f'bank_cfg_bad_{bank}.json', config=current)
            )
        # so is one that breaks off inside a chunk, and the command ends in one line (a traceback)
        own, studio.plugin_fetch = studio.plugin_fetch, lambda args: own(args, _bank_transport(broken))
        broken = {dict(rows)['piano_zip']['source']['url']: None}
        ask = Namespace(action='fetch', name='test-pack', bank='piano_zip', config=Path(cfg), into=home_b, yes=True)
        ask.output = work / 'bank_cfg_broken.json'
        try:
            studio.cmd_plugin(ask)
            raise AssertionError('a bank whose download never came whole was taken')
        except ValueError as e:
            assert 'IncompleteRead' in str(e) and not ask.output.exists(), e
        finally:
            studio.plugin_fetch = own
    finally:
        fetch_soundbanks.time = clock
    assert waited == [3, 6, 12] * 3, (
        waited
    )  # the wrong size, the wrong hash, the broken one; the others are refused as they are read
    # more members than the limit, in each archive format (each counts its own), into a folder of its own: refused by the
    # count (the same home's published bank refused it first, and the count's two tests could go unnoticed)
    real = fetch_soundbanks.BANK_MEMBERS
    fetch_soundbanks.BANK_MEMBERS = 10
    try:
        for bank, _ in rows[:4]:
            args = Namespace(
                name='test-pack',
                bank=bank,
                config=Path(cfg),
                output=work / f'bank_cfg_many_{bank}.json',
                into=work / f'bank_home_many_{bank}',
                yes=True,
            )
            try:
                studio.plugin_fetch(args, net)
                raise AssertionError(f'{bank}: an archive of more members than the limit was taken')
            except ValueError as e:
                assert 'holds more than 10 members' in str(e), (bank, e)
    finally:
        fetch_soundbanks.BANK_MEMBERS = real
    # an archive whose names begin with ./, as `tar czf bank.tar.gz .` writes them, holds the same files (it was refused,
    # as holding none under the recipe's folder); one that holds a file under both of its names is refused
    dotted, twice = _bank_archives(work, dotted=True), _bank_archives(work, dotted=True, twice=True)
    for fmt in good:
        held = []
        for tag, packed in (('plain', good), ('dotted', dotted), ('twice', twice)):
            archive = work / f'bank_{tag}.{fmt}'
            archive.write_bytes(packed[fmt])
            if tag == 'twice':
                rejects_with(ValueError, lambda: fetch_soundbanks.bank_members(archive, fmt, 'bank-1.0/samples'))
                continue
            chosen = fetch_soundbanks.bank_members(archive, fmt, 'bank-1.0/samples')
            into = work / f'bank_{tag}_{fmt.replace(".", "_")}'
            fetch_soundbanks.unpack_bank(archive, fmt, chosen, into)
            held.append(
                (
                    sorted(chosen),
                    {p.relative_to(into).as_posix(): _sha(p.read_bytes()) for p in into.rglob('*') if p.is_file()},
                )
            )
        assert held[0] == held[1] and len(held[0][1]) == 61, (fmt, len(held[0][1]), len(held[1][1]))
    # a bank changed since it was fetched: the fetch the review advises takes it again, into a folder of its own beside
    # the first, which is kept (it refused, "fetched in this configuration already"); one whole is still refused
    rejects_with(ValueError, lambda: fetched('piano_zip', work / 'bank_cfg_again.json', config=current))
    some = Path(font['path'])
    kept_bytes = some.read_bytes()
    some.write_bytes(kept_bytes[:-1] + bytes([kept_bytes[-1] ^ 1]))
    # the preview says what is wrong with it and that --yes fetches it again (its reason ended in the same command, cut)
    said = fetched('piano_zip', work / 'bank_cfg_preview.json', yes=False, config=current)
    told = next(x for x in said.splitlines() if 'is not usable' in x)
    assert told.endswith('changed since it was fetched): --yes fetches it again, its earlier files kept'), told
    said = fetched('piano_zip', work / 'bank_cfg_repaired.json', config=current)
    again = json.loads((work / 'bank_cfg_repaired.json').read_text(encoding='utf-8'))['plugin_banks'][
        'test-pack:piano_zip'
    ]
    assert 'fetched again, its earlier files kept' in said and Path(again['path']).name == 'piano_zip.2', (said, again)
    assert some.is_file() and pluginbank.check('test-pack:piano_zip', again, snap)[1] == 'soundfont'
    some.write_bytes(kept_bytes)
    # the next version of the pack with the same recipe: the bank the earlier one fetched is not claimed by it
    later = installed_config(S, 'banks_later', tweak=banks, version='0.2.0')
    try:
        pluginbank.view(loaded, {'test-pack:piano_zip'}, plugins.snapshot_for(later))
        raise AssertionError("another version's bank passed")
    except ValueError as e:
        assert 'was fetched for test-pack@0.1.0' in str(e) and 'plugin fetch test-pack piano_zip' in str(e), e
    # a configuration recording banks loads for a piece naming none of them, a missing file too
    full = S.get('config')
    sf2_path = Path(font['path'])
    moved = sf2_path.with_name('moved.sf2')
    os.rename(sf2_path, moved)
    try:
        if full:
            merged = {**json.loads(Path(full).read_text(encoding='utf-8')), 'plugin_banks': loaded['plugin_banks']}
            save_json(work / 'bank_full_cfg.json', merged)
            audio.load_config(work / 'bank_full_cfg.json')
        assert pluginbank.view(loaded, set(), snap) is loaded
        rejects_with(ValueError, lambda: pluginbank.view(loaded, {'test-pack:piano_zip'}, snap))
    finally:
        os.rename(moved, sf2_path)
    # an sfizz bank's sample changed after its fetch, at the same size and with its time put back: refused
    sample = Path(recorded['test-pack:piano_sfizz']['path']) / 'files' / 'bank-1.0' / 'samples' / 's60.wav'
    stat = sample.stat()
    data = bytearray(sample.read_bytes())
    data[-2:] = b'\x01\x02'
    sample.write_bytes(bytes(data))
    os.utime(sample, ns=(stat.st_atime_ns, stat.st_mtime_ns))
    try:
        pluginbank.view(loaded, {'test-pack:piano_sfizz'}, snap)
        raise AssertionError('a changed sample passed')
    except ValueError as e:
        assert 's60.wav is missing or changed' in str(e) and 'plugin fetch' in str(e), e
    # doctor lists every bank fetched: verified, or why it cannot be used (a file changed; its plugin off, or removed)
    kept_cfg = json.loads(Path(current).read_text(encoding='utf-8'))
    off, gone = copy.deepcopy(kept_cfg), copy.deepcopy(kept_cfg)
    off['plugins']['enabled'] = {}
    gone['plugins'] = {'installed': {}, 'enabled': {}}
    said_of = lambda c: {
        x.split(' | ')[0].removeprefix('Plugin bank '): x
        for x in studio.doctor_plugin_lines(c)
        if x.startswith('Plugin bank ')
    }
    here = said_of(kept_cfg)
    assert set(here) == set(recorded) and here['test-pack:piano_zip'].endswith('| soundfont | verified'), here
    assert 's60.wav is missing or changed' in here['test-pack:piano_sfizz'], here
    for c in (off, gone):
        assert set(said_of(c)) == set(recorded), said_of(c)
        assert all('its plugin test-pack is not enabled' in x for x in said_of(c).values()), said_of(c)
    # a part naming a bank not fetched, with its pack present: refused naming the fetch
    try:
        pluginbank.view(
            json.loads(Path(cfg).read_text(encoding='utf-8')), {'test-pack:piano_zip'}, plugins.snapshot_for(cfg)
        )
        raise AssertionError('a bank not fetched passed')
    except ValueError as e:
        assert 'studio.py plugin fetch test-pack piano_zip' in str(e), e
    # an sfizz part naming one: each line validate prints names the fetch, and none add-sfz, whose names take no colon
    p = example()
    part = next(t for t in p['tracks'] if t['engine'] == 'soundfont')
    part.pop('soundfont', None)
    part.update(engine='sfizz', sfizz={'instrument': 'test-pack:piano_sfizz'})
    p['plugins'] = {'test-pack': plugins.snapshot_for(cfg).plugins['test-pack'].pin()}
    save_json(work / 'bank_unfetched.json', p)
    r = subprocess.run(
        [sys.executable, '-B', str(Path(studio.__file__)), 'validate', 'bank_unfetched.json', '--config', str(cfg)],
        cwd=work,
        capture_output=True,
        text=True,
        encoding='utf-8',
    )
    told = r.stdout + r.stderr
    assert 'plugin fetch test-pack piano_sfizz' in told and 'piano_sfizz' in told.split('plugin fetch', 1)[1], told
    assert 'add-sfz' not in told, told
    p = example()
    next(t for t in p['tracks'] if t['engine'] == 'soundfont')['soundfont'] = 'test-pack:piano_zip'
    p['plugins'] = {'test-pack': snap.plugins['test-pack'].pin()}
    rejects_with(plugins.PluginProblem, lambda: validate(p))  # no configuration: a bank part cannot sound without it
    with plugins.activate(snap):
        assert validate(p)['warnings'] == []
    return {'formats': 4, 'sfizz': 1, 'refused': len(rows[5:]) + 1, 'redirects': receipt['redirects']}


def _surge_pack(data, flags, measured=True, blob=b'not played by these checks'):
    """A test pack's surge_patches: a closed hat (its patch file a stand-in) measured with `flags`, one not measured, and
    one file five entries play: a lead and a bass, each with the figures of its own role's probe note, a second lead played
    as the first is and measured apart from it, a bass dark enough for the sub's fallback, and a lead built for MPE."""
    data['patches/hat.fxp'] = blob
    data['patches/raw.fxp'] = blob + b'2'
    data['patches/two.fxp'] = blob + b'3'
    played_as = lambda role, probe, hz, words, attack=0.01, flags=(): {
        'file': 'patches/two.fxp',
        'role': role,
        'transpose': 0,
        'measured': {'probe_pitch': probe, 'attack_s': attack, 'tail_s': 0.2, 'hold_end_db': -1.0, 'centroid_hz': hz},
        'flags': list(flags),
        'wheel': [],
        'macros': {'1': {'label': None, 'targets': []}},
        'per_note': {},
        'character': words,
    }
    row = {'file': 'patches/hat.fxp', 'role': 'percussion', 'transpose': 0}
    if measured:
        row.update(
            measured={'probe_pitch': 60, 'attack_s': 0.0, 'tail_s': 0.2, 'hold_end_db': -30.0},
            flags=flags,
            wheel=[],
            macros={'1': {'label': None, 'targets': []}},  # every field plugin measure writes, as it writes them
            per_note={},
            character='bright, fast attack, short tail, mono',
        )
    data['surge_patches.json'] = json.dumps(
        {
            'entries': [
                {'id': 'hat', 'basis': 'taste', 'sources': [], 'entry': row},
                {
                    'id': 'raw',
                    'basis': 'taste',
                    'sources': [],
                    'entry': {'file': 'patches/raw.fxp', 'role': 'percussion'},
                },
                {
                    'id': 'high',
                    'basis': 'taste',
                    'sources': [],
                    'entry': played_as('lead', 72, 1077, 'mid, fast attack, short tail, mono, brightness swings'),
                },
                {
                    'id': 'low',
                    'basis': 'taste',
                    'sources': [],
                    'entry': played_as('bass', 36, 300, 'dark, fast attack, short tail, mono'),
                },
                *[
                    {'id': i, 'basis': 'taste', 'sources': [], 'entry': played_as(*entry)}
                    for i, *entry in (
                        ('twin', 'lead', 72, 1500, 'bright, soft attack, short tail, mono', 0.2),
                        ('deep', 'bass', 36, 90, 'dark, fast attack, short tail, mono'),
                        ('pressed', 'lead', 72, 700, 'warm, fast attack, short tail, mono', 0.01, ['MPE']),
                    )
                ],
            ]
        }
    ).encode()


def surge_patch_played_by_token(S):
    """A plugin's own Surge XT patch: a project names it <plugin>:<id> and pins the plugin; the playing copy holds a
    path-free token whose row (role, transpose, fallback, the measured figures) the readers take; parts that play one file
    by an entry each keep its name, figures and fallback, in either order, played alike or not; a token written in a project
    is refused in every mode, one this process made for the same patch too, where the project is read, where a script saves
    it and where plugin pin does; a patch not measured is the plugin's problem, named; a part naming it without the plugin
    stops; review reads the measured flags, so a closed hat measured with no clear pitch draws no `vertical` or `clash`
    above a sustained note, where the same patch measured pitched does; sounds searches the patches with the catalog's, one
    count and one limit for both, and a configuration that plays them is told so."""
    rejects_with, work = S['rejects_with'], S['work']
    from argparse import Namespace
    from contextlib import redirect_stdout
    from io import StringIO

    import numpy as np
    import studio
    from musiclib import patchmeasure, review, surge
    from musiclib.builder import Song
    from musiclib.model import load_project

    cfg = installed_config(S, 'surge_own', tweak=lambda d: _surge_pack(d, ['no clear pitch']))
    snap = plugins.snapshot_for(cfg)
    assert [w for _, w, _ in snap.problems()] == ['Surge patch raw'], snap.problems()  # not measured: left out, named
    p = example()
    keys = next(t for t in p['tracks'] if t['engine'] == 'soundfont' and not t.get('drums'))
    keys['notes'] = [{'id': 'held', 'on': 0.0, 'duration': 8.0, 'pitch': 60}]
    keys['performance']['notes'] = {'held': {'velocity': 80}}
    hat = {
        'id': 'hat',
        'role': 'rhythm',
        'engine': 'surge',
        'surge': {'preset': 'test-pack:hat'},
        'notes': [],
        'performance': {'notes': {}},
        'mix': copy.deepcopy(keys['mix']),
    }
    for i in range(4):
        hat['notes'].append({'id': f'h{i}', 'on': float(i * 2), 'duration': 1.5, 'pitch': 61})
        hat['performance']['notes'][f'h{i}'] = {'velocity': 90}
    p['tracks'] = [t for t in p['tracks'] if t is keys] + [hat]
    p['plugins'] = {'test-pack': snap.plugins['test-pack'].pin()}
    rejects_with(plugins.PluginProblem, lambda: validate(p))  # without the plugin a Surge part of it cannot sound
    with plugins.activate(snap):
        assert validate(p)['warnings'] == []
        played = plugins.resolve(p)
    part = next(t for t in played['tracks'] if t['id'] == 'hat')
    token = part['surge']['preset']
    assert surge.TOKEN.fullmatch(token) and token.startswith('plugin-patch:' + _sha(b'not played by these checks')), (
        token
    )
    # a token for each entry and each way of playing: every one of what it is made of tells two apart
    entry = ('test-pack:hat', 'a' * 64, 'lead', 0, 'soft_lead')
    others = ('own-pack:hat', 'b' * 64, 'bass', 12, 'sub_bass')
    made = {surge.token_of(*entry), *(surge.token_of(*entry[:i], v, *entry[i + 1 :]) for i, v in enumerate(others))}
    assert len(made) == 6, made
    assert str(Path(cfg).parent) not in json.dumps(part) and 'patches' not in json.dumps(part), (
        part
    )  # no path in the part
    row = surge.entry(token)
    assert (
        row['folder'] == 'plugin' and row['fallback'] == surge.FALLBACK_BY_ROLE['percussion'] and row['patch'] is None
    ), row
    assert next(t for t in p['tracks'] if t['id'] == 'hat')['surge']['preset'] == 'test-pack:hat'  # as written
    # what review says of the part, as it plays, names the patch as the score does, where Surge XT plays it and where
    # its fallback does
    for held, words in (
        (None, 'the Surge patch test-pack:hat'),
        ({}, 'the fallback of the Surge patch test-pack:hat,'),
    ):
        told = review.sound_of(part, held)
        assert words in told['what'] and 'plugin-patch:' not in json.dumps(told['what']), told
    # one file played by several entries: each part by its own name, role, fallback and figures, in either order (one token
    # for the file gave every part those of whichever was resolved last; one for each way of playing it, the name of the last
    # of two entries that play it alike).  A bass whose probe note lies under 120 Hz falls back to the sub
    own = {
        'high': ('test-pack:high', surge.FALLBACK_BY_ROLE['lead'], 72, 1077),
        'low': ('test-pack:low', surge.FALLBACK_BY_ROLE['bass'], 36, 300),
        'twin': ('test-pack:twin', surge.FALLBACK_BY_ROLE['lead'], 72, 1500),
        'deep': ('test-pack:deep', 'sub_bass', 36, 90),
    }
    for order in (list(own), list(own)[::-1]):
        both = copy.deepcopy(p)
        both['tracks'] = [t for t in both['tracks'] if t['id'] == keys['id']]
        for patch in order:
            both['tracks'].append({**copy.deepcopy(hat), 'id': patch, 'surge': {'preset': f'test-pack:{patch}'}})
        with plugins.activate(snap):
            made = {t['id']: t['surge']['preset'] for t in plugins.resolve(both)['tracks'] if t['engine'] == 'surge'}
        row_of = lambda v: surge.row(v)['measured']
        as_played = {
            k: (surge.called(v), surge.entry(v)['fallback'], row_of(v)['probe_pitch'], row_of(v)['centroid_hz'])
            for k, v in made.items()
        }
        assert as_played == own, (order, as_played)
    # a token written in a project is refused, in play and as data: one no process made, and the very one this process made
    # for the patch another part of the project names, where the project is read and where a script saves it
    unknown = f'plugin-patch:{"e" * 64}.{"0" * 12}'
    for written in (unknown, token):
        forged = copy.deepcopy(p)
        part = next(t for t in forged['tracks'] if t['id'] == 'hat')
        forged['tracks'].append({**copy.deepcopy(part), 'id': 'hat_2', 'surge': {'preset': written}})
        at = work / f'surge_forged_{written == token}.json'
        save_json(at, forged)
        with plugins.activate(snap):
            rejects_with(ValueError, lambda: load_project(at))
        with plugins.reading('data'):
            rejects_with(ValueError, lambda: load_project(at))
        song = Song('Forged', bars=2, tempo=100, config=str(cfg))
        song.project = forged
        pinned = work / f'surge_forged_pinned_{written == token}.json'
        for what, wrote in (
            ('a script saved', lambda: song.save(work / 'surge_forged_saved.json')),
            ('plugin pin wrote', lambda: pluginstall.pin(at, [], cfg, pinned)),
            ('plugin pin of a name wrote', lambda: pluginstall.pin(at, ['test-pack'], cfg, pinned)),
        ):
            try:
                wrote()
                raise AssertionError(f'{what} a project holding a token')
            except ValueError as e:
                assert "render's own token" in str(e), (what, e)
        assert not pinned.exists()
    with plugins.reading('data'):
        validate(p)  # a finished render's project read as data: the name checked for its form alone
    # Surge XT plays a plugin's patch where the configuration holds it (its file is in no folder of the skill's own: review
    # and round stopped on it); without the plugin's file, and without Surge XT, its fallback plays
    binary = work / 'surge_stand_in'
    binary.write_bytes(b'stands for Surge XT')
    (work / 'board' / 'pedalboard').mkdir(parents=True, exist_ok=True)
    with_surge = {'surge': {'path': str(binary)}, 'pedalboard': {'path': str(work / 'board')}}
    held = surge.entry(token)
    assert review.surge_plays(with_surge, held) and not review.surge_plays({}, held), held
    assert not review.surge_plays(with_surge, {**held, 'file': None})

    # sounds: the plugin's patches searched with the catalog's, through the same filters, as one list
    def told(**asked):
        args = dict(id=None, role=None, character='', name=None, source=None, limit=25, all=False, seed=None)
        args.update(centroid=None, attack=None, without='', json=True, config=str(cfg))
        said = StringIO()
        with redirect_stdout(said):
            studio.cmd_sounds(Namespace(**{**args, **asked}))
        return said.getvalue()

    listed = lambda **asked: json.loads(told(**asked))

    def ids(**asked):
        got = listed(**{'source': 'test-pack', **asked})
        assert got['count'] == len(got['shown']), got
        return [r['id'].partition(':')[2] for r in got['shown']]

    assert ids() == ['deep', 'low', 'high', 'twin', 'hat'], ids()  # dark to bright, the one with no figure last
    assert ids(all=True) == ['deep', 'low', 'pressed', 'high', 'twin', 'hat'], ids(
        all=True
    )  # MPE: hidden unless asked for
    assert ids(centroid='1-2') == [] and ids(centroid='1000-1100') == ['high'], ids(centroid='1-2')
    assert ids(attack='0.1-0.3') == ['twin'] and ids(without='mid') == ['deep', 'low', 'twin', 'hat'], ids(
        without='mid'
    )
    assert (
        ids(character='brightness swings') == ['high']
        and ids(role='bass') == ['deep', 'low']
        and ids(name='lo') == ['low']
    )
    # one count and one limit (a plugin's matches stood in a list of their own, beside a count of 0 and past the limit)
    one = listed(source='test-pack', limit=1)
    assert one['count'] == 5 and len(one['shown']) == 1 and 'own patches: test-pack 5' in one['note'], one
    named = "start and audition name one surge:<plugin>:<id>, a part's surge.preset <plugin>:<id>"
    assert named in one['note'], one['note']
    said = told(source='test-pack', json=False)
    assert said.startswith('5 patches match, 5 shown:') and '  test-pack:high: mid, fast attack' in said, said
    core = listed(role='bass', config=None)
    both = listed(role='bass')
    assert (
        both['count'] == core['count'] + 2 and len(both['shown']) == 25 and 'own patches: test-pack 2.' in both['note']
    ), both['note']
    everything = {r['id']: r for r in listed(role='bass', limit=10**6)['shown']}
    assert set(everything) == {r['id'] for r in listed(role='bass', limit=10**6, config=None)['shown']} | {
        'test-pack:low',
        'test-pack:deep',
    }
    assert set(everything['test-pack:low']) == set(core['shown'][0]), everything['test-pack:low']  # rows of one form
    picks = lambda seed: [r['id'] for r in listed(role='bass', seed=seed)['shown']]
    assert picks(1) == picks(1) != picks(2)  # the piece's seed picks among both
    assert 'own patches' not in core['note'] and not any(':' in r['id'] for r in listed(source='factory')['shown'])
    # a plugin's whole name lists its patches alone (`aurora` listed `aurora-keys` too, and `luna` a hundred patches of a
    # designer whose name holds it); any other text is looked for inside the names, as in the catalog's
    from musiclib import motion, shortlist, sounds

    sky = snap.surge_patch('test-pack:high')
    own_rows = {k: sky for k in ('aurora:sky', 'aurora-keys:sky', 'luna:sky')}
    of = lambda source: [r['id'] for r in shortlist.search(source=source, limit=10**6, own=own_rows)['shown']]
    theirs = sounds.search(source='luna', limit=10**6)['count']
    assert of('aurora') == ['aurora:sky'] and of('Luna') == ['luna:sky'] and theirs > 50, (of('aurora'), theirs)
    assert sorted(of('ora')) == ['aurora-keys:sky', 'aurora:sky'] and of('ora-k') == ['aurora-keys:sky'], of('ora')
    assert len(of('una')) == theirs + 1, len(of('una'))
    # one held note's figure that could not be read is not known to lack its word, a plugin's patch as the catalog's
    blind = {**sky, 'character': 'mid', 'measured': {**sky['measured'], motion.FIGURES['brightness swings']: None}}
    left = lambda row: shortlist.search(source='aurora', without=('brightness swings',), own={'aurora:sky': row})[
        'count'
    ]
    level = {**blind, 'measured': {**blind['measured'], motion.FIGURES['brightness swings']: 0.0}}
    assert left(blind) == 0 and left(level) == 1, (left(blind), left(level))
    core_id = next(iter(surge.catalog()))
    assert listed(id=core_id)['id'] == core_id and listed(id='test-pack:low')['id'] == 'test-pack:low'
    # review takes the measured flags: no clear pitch, no `vertical` or `clash` of the hat over the held C
    asked = lambda r: {q['id'].split(':')[0] for q in r['questions']}
    with plugins.activate(snap):
        quiet = review.review(plugins.resolve(p), work / 'surge_own_review')
    assert not {'vertical', 'clash'} & asked(quiet), asked(quiet)
    pitched_cfg = installed_config(S, 'surge_own_pitched', tweak=lambda d: _surge_pack(d, [], blob=b'pitched stand-in'))
    pitched = plugins.snapshot_for(pitched_cfg)
    q = {**p, 'plugins': {'test-pack': pitched.plugins['test-pack'].pin()}}
    with plugins.activate(pitched):
        loud = review.review(plugins.resolve(q), work / 'surge_own_review_pitched')
    assert {'vertical', 'clash'} & asked(loud), asked(loud)
    from musiclib import audition

    for sound in (('surge', 'test-pack:hat'), ('surge', 'test-pack:hat', (('glide_ms', 80),))):
        assert ':' not in audition.label(sound), audition.label(sound)  # a folder name on every system
    # plugin measure (a tone standing for what Surge XT plays): a patch whose category is of MPE is flagged so, and one that
    # plays a chord on one key gets no inharmonic share, whether its folder or its own metadata gives the category
    t = np.arange(int(4 * 48000)) / 48000
    tone = sum(np.sin(2 * np.pi * 261.626 * k * t) / k for k in (1, 2, 3)) * 0.2 * ((t > 0.05) & (t < 1.25))
    real, patchmeasure.play = patchmeasure.play, lambda cfg, path, sha, note: [np.stack([tone, tone], 1)] * 3
    try:
        for rel, category, mpe, chord in (
            ('patches/air.fxp', 'Pads', False, False),
            ('patches/trumpet.fxp', 'Brass/Trumpets', False, False),
            ('patches/harpsichords/small.fxp', 'Keys/Clavichord', False, False),
            ('patches/linnstrument_mpe/flute.fxp', 'Winds', True, False),
            ('patches/flute_MPE.fxp', '', True, False),
            ('patches/air.fxp', 'Luna\\MPE', True, False),
            ('patches/chords/minor.fxp', 'Rozzer', False, True),
            ('patches/minor.fxp', 'All\\Chords', False, True),
        ):
            fxp = work / 'surge_category.fxp'
            fxp.write_bytes(f'CcnK<?xml version="1.0"?><patch><meta name="x" category="{category}"/></patch>'.encode())
            got = patchmeasure.measure({}, fxp, '0' * 64, 'keys', rel)
            assert ('MPE' in got['flags']) == mpe, (rel, category, got['flags'])
            assert (got['measured']['inharmonic_pct'] is None) == chord, (rel, category, got['measured'])

        def of_mpe(data):
            data['patches/linnstrument_mpe/flute.fxp'] = b'CcnK<?xml version="1.0"?><patch/>'
            row = {'file': 'patches/linnstrument_mpe/flute.fxp', 'role': 'lead'}
            data['surge_patches.json'] = json.dumps(
                {'entries': [{'id': 'flute', 'basis': 'taste', 'sources': [], 'entry': row}]}
            ).encode()

        written = patchmeasure.measure_folder(make_pack(work / 'surge_measured', tweak=of_mpe), {})
        assert written[0].startswith('flute: ') and 'MPE' in written[0], written
    finally:
        patchmeasure.play = real
    return {'token': token[:24], 'no_vertical_or_clash_unpitched': True}


DRUMMER_ENTRY = b"""import json, os, sys
job = json.load(open(sys.argv[1], encoding='utf-8'))
out = job['output']
def done(status, names, message=''):
    with open(os.path.join(out, 'result.json'), 'w', encoding='utf-8') as f:
        json.dump({'result': 1, 'status': status, 'files': names, 'message': message}, f)
if job.get('use') == 'functions' and job['function'] == 'groove':
    bars = int(job['args'].get('bars', 2))
    notes = []
    for b in range(bars):
        for beat in range(4):
            notes.append({'on': b * 4 + beat, 'duration': 0.25, 'pitch': 36 if beat % 2 == 0 else 38, 'velocity': 100})
    with open(os.path.join(out, 'value.json'), 'w', encoding='utf-8') as f:
        json.dump({'notes': notes, 'record': {'block': 'groove', 'bars': bars}}, f)
    done('ok', ['value.json'])
elif job.get('use') == 'functions' and job['function'] == 'broken':
    done('ok', [])
elif job.get('use') == 'functions' and job['function'] in ('turn', 'odd'):
    form = job['args'].get('form')
    note = {'on': 0, 'duration': {'short': 0.99 / 960, 'shortest': 1 / 960}.get(form, 1), 'pitch': 60}
    record = {'a list': [1], 'an empty list': [], 'null': None}.get(form, {'asked': job['args']})
    with open(os.path.join(out, 'value.json'), 'w', encoding='utf-8') as f:
        json.dump({'notes': [note], **({} if form == 'no record' else {'record': record})}, f)
    done('ok', ['value.json'])
elif job.get('use') == 'functions' and job['function'] == 'hang':
    import subprocess, time
    child = subprocess.Popen([job['python'], '-c', 'import time; time.sleep(120)'])
    with open(job['args']['pids'], 'w', encoding='utf-8') as f:
        f.write(f'{os.getpid()} {child.pid}')
    time.sleep(120)
elif job.get('use') == 'functions' and job['function'] == 'leave':
    import subprocess
    quiet = {k: subprocess.DEVNULL for k in ('stdin', 'stdout', 'stderr')}
    child = subprocess.Popen([job['python'], '-c', 'import time; time.sleep(120)'], **quiet)
    with open(job['args']['pids'], 'w', encoding='utf-8') as f:
        f.write(str(child.pid))
    done('ok', [])
elif job.get('use') == 'functions' and job['function'] == 'escape':
    with open(os.path.join(out, 'value.json'), 'w', encoding='utf-8') as f:
        f.write('{}')
    done('ok', ['../value.json'])
else:
    done('failed', [], 'unknown call')
"""


def make_drummer_pack(folder, name='drummer-pack', version='0.1.0'):
    """A plugin that runs code with one function use: `groove` returns a kick and snare block, `broken` no value, `turn`
    what it was asked, `odd` a value in the form asked for."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / 'plugin_entry.py').write_bytes(DRUMMER_ENTRY)
    manifest = {
        'interface': 1,
        'name': name,
        'version': version,
        'author': 'self\ncheck',
        'license': 'MIT',
        'description': 'grooves of a stand-in\ndrummer',
        'runs_code': True,
        'entry': 'plugin_entry.py',
        'python_needs': {},
        'timeout_s': 60,
        'provides': {
            'functions': {
                'groove': {'help': 'a kick and snare groove', 'args': {'bars': 'number'}},
                'broken': {'help': 'returns no value'},
                'turn': {'help': 'a fill where its section goes', 'args': {'function': 'text', 'plugin': 'text'}},
                'odd': {'help': 'a value in an odd form', 'args': {'form': 'text'}},
            }
        },
        'files': {'plugin_entry.py': _sha(DRUMMER_ENTRY)},
    }
    (folder / plugins.MANIFEST).write_text(json.dumps(manifest, indent=1), encoding='utf-8')
    return folder


def functions_for_scripts(S):
    """A plugin's function called from a composition script (plugins.call) runs through the runner only where its
    `functions` use is enabled (refused off, and installed without --code, each naming the line that enables it); its
    notes are those it returned, checked as a block's, the record naming the plugin; nothing is written in the plugin's
    folder; a function that returns no value is refused; the piece needs no plugin afterwards."""
    rejects_with, work = S['rejects_with'], S['work']
    from musiclib import blocks, coderun, pluginrun
    from musiclib.builder import Song

    src = make_drummer_pack(work / 'drummer_src')
    base, h = fresh_config(S, 'base_drummer'), home(S) / 'drummer'
    installed = work / 'drummer_installed.json'
    if not installed.exists():
        said = pluginstall.add(str(src), base, work / 'drummer_preview.json', h)
        assert plugins.USE_LINES['functions'] in said, said  # the preview lists each use and when it would run
        # and what each holds, as `plugin list` does (it printed the declaration as Python writes a dictionary)
        assert '\n  provides: functions\n' in said, said
        assert '\n    function groove: a kick and snare groove\n      args: bars <number>\n' in said, said
        # what its author says it is, on a line of its own; and the files first, so that the last thing on the screen is
        # what its code may do (fifty files with their hashes pushed that off)
        assert (
            r"""
  description: grooves of a stand-in\ndrummer
"""
            in said
        ), said
        order = [said.index(f'\n  {x}') for x in ('files (1):', 'runs code: yes', 'provides: ', 'its code would run')]
        assert order == sorted(order), said
        pluginstall.add(str(src), base, installed, h, yes=True)
    try:
        plugins.call('drummer-pack', 'groove', config=str(installed), bars=2)
        raise AssertionError('a function ran without --code')
    except ValueError as e:
        assert 'studio.py plugin enable drummer-pack --code' in str(e), e  # the refusal prints the line that enables it
    on = work / 'drummer_on.json'
    if not on.exists():
        said = pluginstall.enable('drummer-pack', installed, on, code=True)
        assert plugins.USE_LINES['functions'] in said, said
    cfg = json.loads(on.read_text(encoding='utf-8'))['plugins']['installed']['drummer-pack@0.1.0']
    assert cfg['code_opt_in'] is True and cfg['code_uses'] == ['functions'], cfg
    # the list says it too, of a plugin that is on or off, and whose it is: what the user is told before its code runs
    for path, state in ((installed, 'installed, not enabled'), (on, 'enabled to run its code for: functions')):
        said = pluginstall.listing(path)
        assert said.startswith(rf'drummer-pack@0.1.0: {state}; by self\ncheck; from '), said
        assert (
            r"""
  description: grooves of a stand-in\ndrummer
"""
            in said
        ), said
        row = json.loads(pluginstall.listing(path, as_json=True))['plugins'][0]
        assert row['description'].endswith('drummer') and row['author'] == 'self\ncheck', row
    said = pluginstall.listing(on)
    assert 'drummer-pack@0.1.0: enabled to run its code for: functions' in said, said
    # each function by its name, its help and its arguments (its author's guide was the only place that gave them)
    assert '\n  function groove: a kick and snare groove\n    args: bars <number>\n' in said, said
    assert '\n  function broken: returns no value\n' in said, said
    # and an instrument with the keys it plays, an effect, each with its settings
    tone = json.loads((make_tone_pack(work / 'tone_listed') / plugins.MANIFEST).read_text(encoding='utf-8'))
    assert coderun.use_lines('tone-pack', tone['provides'], indent='  ') == [
        '  effect tone-pack:soften: a moving average mixed in',
        '    settings: amount <number>, mode <text>',
        '  instrument tone-pack:tone (keys 24 to 108): a sine and its octave',
        '    settings: brightness <number>, mode <text>, seconds <number>, pidfile <text>',
    ]
    said = pluginstall.add(str(work / 'tone_listed'), base, work / 'drummer_preview.json', h).splitlines()
    assert set(coderun.use_lines('tone-pack', tone['provides'], indent='    ')) <= set(said), said
    # a manifest that is wrong is listed too (it is enabled, and changed since): whatever it declares, on lines of its
    # own
    for odd in (None, [], {'engines': []}, {'engines': {'x': 3}}, {'functions': {'f\n  pin: x': {'args': ['a']}}}):
        assert all('\n' not in x for x in coderun.use_lines('odd', odd)), odd
    assert json.loads(pluginstall.listing(on, as_json=True))['plugins'][0]['code_uses'] == ['functions']
    folder = h / 'drummer-pack@0.1.0'
    before = sorted(p.relative_to(folder).as_posix() for p in folder.rglob('*'))
    got = plugins.call('drummer-pack', 'groove', config=str(on), bars=2)
    assert [n['pitch'] for n in got['notes']] == [36, 38, 36, 38] * 2 and got['record'][
        'plugin'
    ] == 'drummer-pack@0.1.0', got
    assert sorted(p.relative_to(folder).as_posix() for p in folder.rglob('*')) == before  # no file in its folder
    # the configuration a call names decides, whatever this process holds, and the call holds nothing for the others: of
    # two threads with two configurations one ran a function its own had off, and what the process held stayed changed
    held, real = [], pluginrun._new_folder
    pluginrun._new_folder = lambda: (held.append(plugins.current()), real())[1]
    try:
        plugins.call('drummer-pack', 'groove', config=str(on), bars=1)
        with plugins.activate(plugins.snapshot_for(on)) as snap:
            rejects_with(ValueError, lambda: plugins.call('drummer-pack', 'groove', config=str(installed), bars=1))
            assert len(plugins.call('drummer-pack', 'groove', bars=1)['notes']) == 4  # with none named, the held one
    finally:
        pluginrun._new_folder = real
    assert held == [None, snap] and plugins.current() is None, held
    # nor does a registry the process holds, where it is off, stop the call
    with plugins.activate(plugins.snapshot_for(installed)):
        assert len(plugins.call('drummer-pack', 'groove', config=str(on), bars=1)['notes']) == 4
    rejects_with(ValueError, lambda: plugins.call('drummer-pack', 'broken', config=str(on)))
    for given, kind in (('two', 'str'), (True, 'bool')):  # the type asked for and the one given
        try:
            plugins.call('drummer-pack', 'groove', config=str(on), bars=given)
            raise AssertionError(f'{given!r} taken as a number')
        except ValueError as e:
            assert str(e).endswith(f'groove: bars is declared as "number", and what was given is a {kind}'), e
    rejects_with(ValueError, lambda: plugins.call('drummer-pack', 'solo', config=str(on)))
    try:  # one that is not installed at all: nothing there could be enabled
        plugins.call('bass-pack', 'line', config=str(on))
        raise AssertionError('a function of a plugin that is not installed ran')
    except ValueError as e:
        assert 'bass-pack is not installed' in str(e) and 'plugin enable' not in str(e), e
    # an argument named as the call's own first two are is the function's (`function='turnaround'` stopped the script
    # with a TypeError); one a script cannot give by its name is refused in the manifest, and in no other place
    asked = {'function': 'turnaround', 'plugin': 'any'}
    turned = plugins.call('drummer-pack', 'turn', config=str(on), **asked)
    assert turned['record'] == {'asked': asked, 'plugin': 'drummer-pack@0.1.0', 'function': 'turn'}, turned
    m = json.loads((src / plugins.MANIFEST).read_text(encoding='utf-8'))
    for args, words in (
        ({'config': 'text', 'bars': 'number'}, 'config'),
        ({'lambda': 'text', 'from': 'number'}, 'from, lambda'),
    ):
        m['provides']['functions']['turn']['args'] = args
        said = plugins.check_manifest(m)
        assert len(said) == 1 and said[0].startswith(f'provides.functions.turn.args: {words}: '), said
    tone['provides']['engines']['tone']['settings'] |= {'config': 'text', 'from': 'number'}
    assert plugins.check_manifest(tone) == []  # a setting is a key of the part's settings
    # what it returned is checked whole: a record that is no object, and a note shorter than a project takes, are
    # refused where they come from (the first was dropped without a word, the second refused by the piece's own check)
    forms = {'short': "odd: a note's duration"} | dict.fromkeys(
        ('a list', 'an empty list', 'null'), "the value is {'notes'"
    )
    for form, words in forms.items():
        try:
            plugins.call('drummer-pack', 'odd', config=str(on), form=form)
            raise AssertionError(f'{form}: taken')
        except ValueError as e:
            assert words in str(e), (form, e)
    whole = plugins.call('drummer-pack', 'odd', config=str(on), form='no record')
    assert whole['record'] == {'plugin': 'drummer-pack@0.1.0', 'function': 'odd'}, whole
    shortest = plugins.call('drummer-pack', 'odd', config=str(on), form='shortest')
    # a block's notes go in whole or not at all: an id taken further on leaves the part as it was
    track = {'id': 'x', 'notes': [{'id': 'z1', 'on': 0, 'duration': 1, 'pitch': 60}]}
    before_add = copy.deepcopy(track)
    rejects_with(ValueError, lambda: blocks.add(track, got, 'z'))
    assert track == before_add, track
    # a 0.17 grant reads as its commands alone: a code_opt_in with no list of uses runs no function
    old = json.loads(on.read_text(encoding='utf-8'))
    del old['plugins']['installed']['drummer-pack@0.1.0']['code_uses']
    save_json(work / 'drummer_old_grant.json', old)
    rejects_with(
        ValueError, lambda: plugins.call('drummer-pack', 'groove', config=str(work / 'drummer_old_grant.json'), bars=1)
    )
    # nor does a list of uses beside a code_opt_in that is false (a configuration changed by hand)
    shut = json.loads(on.read_text(encoding='utf-8'))
    shut['plugins']['installed']['drummer-pack@0.1.0']['code_opt_in'] = False
    save_json(work / 'drummer_shut.json', shut)
    rejects_with(ValueError, lambda: plugins.call('drummer-pack', 'groove', config=str(work / 'drummer_shut.json')))
    # with two versions installed, the line that enables one names a version, as `plugin enable` asks
    two = work / 'drummer_two.json'
    if not two.exists():
        later = make_drummer_pack(work / 'drummer_src_later', version='0.2.0')
        pluginstall.add(str(later), installed, two, h, yes=True)
    old_two = json.loads(two.read_text(encoding='utf-8'))
    old_two['plugins'].setdefault('enabled', {})['drummer-pack'] = 'drummer-pack@0.2.0'
    old_two['plugins']['installed']['drummer-pack@0.2.0'].update(code_opt_in=True)
    save_json(work / 'drummer_two_old.json', old_two)
    for cfg_two, words in (
        (two, 'plugin enable <drummer-pack@0.1.0 or drummer-pack@0.2.0> --code --config'),
        (work / 'drummer_two_old.json', 'plugin enable drummer-pack@0.2.0 --code --config'),
    ):
        try:
            plugins.call('drummer-pack', 'groove', config=str(cfg_two))
            raise AssertionError('a function ran without --code')
        except ValueError as e:
            assert words in str(e), (words, e)
    pin = plugins.snapshot_for(on).plugins['drummer-pack'].pin()
    try:
        plugins.snapshot_for(two).check_pin('drummer-pack', pin)
        raise AssertionError('a plugin that is not enabled passed the pin check')
    except plugins.PluginProblem as e:
        assert 'plugin enable drummer-pack@0.1.0 --code --config <config> --output <new config> enables it' in str(e), e
    # `plugin pin` pins a plugin for its functions alone: where a script's notes came from
    save_json(work / 'drummer_piece.json', example())
    pluginstall.pin(work / 'drummer_piece.json', ['drummer-pack'], on, work / 'drummer_piece_pinned.json')
    try:
        pluginstall.pin(work / 'drummer_piece.json', ['drummer-pack'], installed, work / 'drummer_piece_off.json')
        raise AssertionError('a plugin that is off was pinned')
    except ValueError as e:
        assert 'studio.py plugin enable drummer-pack --code --config <config> --output <new config> enables it' in str(
            e
        ), e
    assert json.loads((work / 'drummer_piece_pinned.json').read_text(encoding='utf-8'))['plugins'] == {
        'drummer-pack': pin
    }
    # the notes are the script's own: the piece validates and exports with no plugin
    song = Song('Drummer', bars=2, tempo=100)
    song.section('a', 2, 'a section')
    drums = song.part('drums', 'drums', engine='drum_synth', kit={'style': '808'})
    blocks.add(drums.track, got, 'g')
    blocks.add(song.part('keys', 'harmony', engine='soundfont', program=0).track, shortest, 's')
    p = song.project
    with plugins.reading('pins'):
        validate(p)
    validate(p)
    assert plugins.named(p) is False
    return {'notes': len(got['notes']), 'uses': cfg['code_uses']}


def make_reviewer_pack(folder, name, mode='ok', timeout_s=30, version='0.1.0', keep=None):
    """A plugin that runs code with one review use: `ok` asks two questions of the score it is given (one per part
    with notes, its title in each), `crash` fails, `overrun` sleeps past its timeout, `malformed` returns an id with a
    space, `more` a question with a field of its own; its job is copied to `keep` where one is given."""
    entry = (
        b'import json, os, sys, time\n'
        b"job = json.load(open(sys.argv[1], encoding='utf-8'))\n"
        b"out = job['output']\n" + f'MODE = {mode!r}\nKEEP = {str(keep) if keep else None!r}\n'.encode() + b'if KEEP:\n'
        b"    json.dump(job, open(KEEP, 'w', encoding='utf-8'))\n"
        b"if MODE == 'crash':\n    raise RuntimeError('no hands were found')\n"
        b"if MODE == 'overrun':\n    print('still looking for the hands', flush=True)\n    time.sleep(60)\n"
        b"parts = [t['id'] for t in job['score']['tracks'] if t.get('notes')][:2]\n"
        b"rows = [{'id': f'hands:{p}', 'text': f'{p}: a question of the stand-in reviewer on {job[\"score\"][\"title\"]} (performance given: {job[\"performance\"] is not None})'} for p in parts]\n"
        b"if MODE == 'malformed':\n    rows = [{'id': 'hands:left hand', 'text': 'a space in its target'}]\n"
        b"if MODE == 'more':\n    rows = [{**r, 'severity': 'high', 'bar': 3} for r in rows]\n"
        b"json.dump({'result': 1, 'status': 'ok', 'questions': rows}, open(os.path.join(out, 'result.json'), 'w', encoding='utf-8'))\n"
    )
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / 'plugin_entry.py').write_bytes(entry)
    manifest = {
        'interface': 1,
        'name': name,
        'version': version,
        'author': 'selfcheck',
        'license': 'MIT',
        'runs_code': True,
        'entry': 'plugin_entry.py',
        'python_needs': {},
        'timeout_s': timeout_s,
        'provides': {'review': {'help': 'questions of a stand-in reviewer'}},
        'files': {'plugin_entry.py': _sha(entry)},
    }
    (folder / plugins.MANIFEST).write_text(json.dumps(manifest, indent=1), encoding='utf-8')
    return folder


def programs_start_together(S):
    """Plugin programs started at once from several threads (a render's parts, each through the runner) each start, run
    and end: on Windows each starts suspended and is resumed by its threads, which the system's thread list names (six at
    once, three times; one start set the list's prototypes while another read with its own, and was refused)."""
    from musiclib import coderun

    code = 'import sys, time; time.sleep(0.3); sys.exit(0)'
    for _ in range(3):
        got, errors = [], []

        def start():
            try:
                tree = coderun._Tree(
                    [sys.executable, '-c', code],
                    str(S['work']),
                    dict(os.environ),
                    subprocess.DEVNULL,
                    subprocess.DEVNULL,
                )
                try:
                    got.append(tree.proc.wait(timeout=60))
                finally:
                    tree.close()
            except Exception as e:  # noqa: BLE001 (the check reports whatever a start raised)
                errors.append(f'{type(e).__name__}: {e}')

        with ThreadPoolExecutor(6) as pool:
            for f in [pool.submit(start) for _ in range(6)]:
                f.result()
        assert not errors and got == [0] * 6, (errors, got)
    return {'programs': 18, 'at_once': 6}


def _group_stopped_at_its_end():
    """Where a program's tree is a POSIX process group, closing it stops what is left of the group, as closing a Windows
    job does (a program that ended by itself left its helper running), and a group with nothing left is no error."""
    from types import SimpleNamespace

    from musiclib import coderun

    real, asked = (coderun.os, coderun.signal), []

    def killpg(group, sig):
        asked.append((group, sig))
        if len(asked) > 1:
            raise ProcessLookupError(group)

    tree = coderun._Tree.__new__(coderun._Tree)
    tree.job, tree.proc = None, SimpleNamespace(pid=4321)
    coderun.os, coderun.signal = SimpleNamespace(name='posix', killpg=killpg), SimpleNamespace(SIGKILL=9)
    try:
        tree.close()
        tree.close()
    finally:
        coderun.os, coderun.signal = real
    assert asked == [(4321, 9)] * 2, asked


def _runs_stopped(work, rejects_with):
    """The runs of runner_stops_its_tree: each ends with nothing left of what it started."""
    from musiclib import pluginrun

    snap = plugins.snapshot_for(work / 'drummer_on.json')
    with plugins.activate(snap):
        for how in ('timeout', 'cancel'):
            pids = work / f'runner_{how}.pids'
            began = time.monotonic()
            cancel = (lambda: time.monotonic() - began > 3) if how == 'cancel' else None
            try:
                with pluginrun.run(
                    'drummer-pack',
                    'functions',
                    {'function': 'hang', 'args': {'pids': str(pids)}},
                    3 if how == 'timeout' else 60,
                    cancel=cancel,
                ):
                    pass
                raise AssertionError(f'a program that hangs passed its {how}')
            except pluginrun.Cancelled:
                assert how == 'cancel'
            except ValueError as e:
                assert how == 'timeout' and 'ran past' in str(e), e
            assert time.monotonic() - began < 30
            for pid in pids.read_text(encoding='utf-8').split():
                for _ in range(50):
                    if not _alive(pid):
                        break
                    time.sleep(0.1)
                assert not _alive(pid), f'a process of the plugin outlived its {how}'
        # one that ends by itself and leaves a helper it started: the helper is stopped with it
        pids = work / 'runner_leave.pids'
        with pluginrun.run('drummer-pack', 'functions', {'function': 'leave', 'args': {'pids': str(pids)}}, 60):
            pass
        for _ in range(50):
            if not _alive(pids.read_text(encoding='utf-8')):
                break
            time.sleep(0.1)
        assert not _alive(pids.read_text(encoding='utf-8')), 'a helper outlived the program that started it'
        rejects_with(
            ValueError,
            lambda: pluginrun.run('drummer-pack', 'functions', {'function': 'escape', 'args': {}}, 30).__enter__(),
        )
        rejects_with(
            ValueError, lambda: pluginrun.run('drummer-pack', 'commands', {}, 30).__enter__()
        )  # not enabled for it


def runner_stops_its_tree(S):
    """The runner (musiclib/pluginrun.py) stops a plugin's program and everything it started at its timeout, at a
    cancel and at its own end, each time leaving no process and no scratch folder; a returned file outside its scratch
    folder is refused; and two reviews into one folder at once: the second is refused, the first's folder whole."""
    rejects_with, work = S['rejects_with'], S['work']
    from musiclib import pluginrun

    if not (work / 'drummer_on.json').exists():
        functions_for_scripts(S)
    # its scratch folders in a home of its own: another command's come and go in the user's while this check looks
    scratch, real = work / 'runner_scratch', pluginrun.scratch_home
    pluginrun.scratch_home = lambda: scratch
    try:
        _runs_stopped(work, rejects_with)
    finally:
        pluginrun.scratch_home = real
    assert not list(scratch.iterdir()), 'the runner left a scratch folder'
    _group_stopped_at_its_end()
    # two reviews into one folder at once: the first's plugin takes 3 s, the second starts meanwhile and is refused
    if not (work / 'reviewer_slow-review-pack_on.json').exists():
        installed = work / 'reviewer_slow-review-pack.json'
        src = make_reviewer_pack(work / 'reviewer_src_slow-review', 'slow-review-pack', 'ok', 30)
        entry = (src / 'plugin_entry.py').read_bytes().replace(b"MODE = 'ok'\n", b"MODE = 'ok'\ntime.sleep(3)\n")
        (src / 'plugin_entry.py').write_bytes(entry)
        m = json.loads((src / plugins.MANIFEST).read_text(encoding='utf-8'))
        m['files']['plugin_entry.py'] = _sha(entry)
        (src / plugins.MANIFEST).write_text(json.dumps(m, indent=1), encoding='utf-8')
        pluginstall.add(str(src), fresh_config(S, 'base_slow_review'), installed, home(S) / 'reviewer', yes=True)
        pluginstall.enable('slow-review-pack', installed, work / 'reviewer_slow-review-pack_on.json', code=True)
    on = work / 'reviewer_slow-review-pack_on.json'
    q = {**example(), 'plugins': {'slow-review-pack': plugins.snapshot_for(on).plugins['slow-review-pack'].pin()}}
    save_json(work / 'two_reviews' / 'song.json', q)
    out = work / 'two_reviews' / 'review'
    # studio.py with a registry of no file: this configuration names no renderer to play the piece for the plugin with
    wrapper = work / 'two_reviews' / 'studio_of_no_file.py'
    wrapper.write_text(
        'import runpy, sys\n'
        f'sys.path.insert(0, {str(SCRIPTS)!r})\n'
        'from musiclib import plugins\n'
        'plugins.snapshot_for = lambda path: None if path is None else plugins.registry(plugins.read_config(path))\n'
        f'sys.argv = [{str(SCRIPTS / "studio.py")!r}] + sys.argv[1:]\n'
        f'runpy.run_path({str(SCRIPTS / "studio.py")!r}, run_name="__main__")\n',
        encoding='utf-8',
    )
    argv = [
        sys.executable,
        '-E',
        '-B',
        str(wrapper),
        'review',
        str(work / 'two_reviews' / 'song.json'),
        '--output',
        str(out),
    ]
    env = {**os.environ, 'MUSIC_SKILL_CONFIG': str(on)}  # the registry's configuration (review's own needs a renderer)
    first = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8', env=env)
    for _ in range(1200):  # (a minute: a slow computer may take seconds to load the skill)
        if out.exists():
            break
        time.sleep(0.05)
    second = subprocess.run(argv, capture_output=True, text=True, encoding='utf-8', timeout=120, env=env)
    said, err = first.communicate(timeout=120)
    assert first.returncode == 0 and second.returncode == 2 and 'exists' in second.stderr, (
        first.returncode,
        err[-500:],
        second.stderr[-500:],
    )
    assert json.loads((out / 'score_review.json').read_text(encoding='utf-8'))['questions'][-1]['id'].startswith(
        'slow-review-pack.hands:'
    )
    return {'stopped': ['timeout', 'cancel'], 'second_review': 'refused'}


# What a program may leave by mistake: (result.json, value.json or None), as bytes.
ODD_FORMS = {
    'files a number': (b'{"result": 1, "status": "ok", "files": 5}', None),
    'a message that is no text': (b'{"result": 1, "status": "failed", "files": [], "message": {"a": 1}}', None),
    'not JSON': (b'{oops', None),
    'nested too deeply': (b'[' * 100_000 + b']' * 100_000, None),
    'half a surrogate pair': (b'{"result": 1, "status": "ok", "files": [], "message": "\\ud800"}', None),
    'a file outside': (b'{"result": 1, "status": "ok", "files": ["../value.json"]}', b'{}'),
    'a value not JSON': (b'{"result": 1, "status": "ok", "files": ["value.json"]}', b'{oops'),
    'a value with half a pair': (
        b'{"result": 1, "status": "ok", "files": ["value.json"]}',
        b'{"notes": [], "record": {"x": "\\udfff"}}',
    ),
    'a pitch of 200': (
        b'{"result": 1, "status": "ok", "files": ["value.json"]}',
        b'{"notes": [{"on": 0, "duration": 1, "pitch": 200}]}',
    ),
    'a note with a field more': (
        b'{"result": 1, "status": "ok", "files": ["value.json"]}',
        b'{"notes": [{"on": 0, "duration": 1, "pitch": 60, "hand": "left"}]}',
    ),
    'a value with a field more': (
        b'{"result": 1, "status": "ok", "files": ["value.json"]}',
        b'{"notes": [], "pedal": []}',
    ),
    'a note that is a number': (b'{"result": 1, "status": "ok", "files": ["value.json"]}', b'{"notes": [60]}'),
    'nothing': (None, None),
    'one line': (None, None),
    'not a word': (None, None),
    'a failure without a word': (b'{"result": 1, "status": "failed", "files": []}', None),
    'a failure in its own words': (b'{"result": 1, "status": "failed", "files": [], "message": "no left hand"}', None),
    'a question with half a pair': (
        b'{"result": 1, "status": "ok", "questions": [{"id": "a:b", "text": "\\ud800"}]}',
        None,
    ),
    'a control character in an id': (
        b'{"result": 1, "status": "ok", "questions": [{"id": "a:b\\u0007c", "text": "x"}]}',
        None,
    ),
    'an id that turns the text around': (
        b'{"result": 1, "status": "ok", "questions": [{"id": "a:b\\u202ec", "text": "x"}]}',
        None,
    ),
    'a question that is a number': (b'{"result": 1, "status": "ok", "questions": [5]}', None),
    'a file beside its questions': (b'{"result": 1, "status": "ok", "files": ["value.json"], "questions": []}', b'{}'),
}


def make_odd_pack(folder, name='odd-pack'):
    """A plugin that runs code whose function `leaves` and whose review leave the result ODD_FORMS holds: the function
    by its argument `form`, the review by the score's title, which is the last line it prints (`one line`: the only one;
    `not a word`: none)."""
    entry = (
        'import json, os, sys\n'
        "job = json.load(open(sys.argv[1], encoding='utf-8'))\n"
        f'FORMS = {ODD_FORMS!r}\n'
        "form = job['args']['form'] if job['use'] == 'functions' else job['score']['title']\n"
        "lines = {'one line': ['left: one line'], 'not a word': []}.get(form, ['a line before it', 'left: ' + form, ''])\n"
        'for line in lines:\n'
        '    print(line)\n'
        "for name, data in zip(('result.json', 'value.json'), FORMS[form]):\n"
        '    if data is not None:\n'
        "        open(os.path.join(job['output'], name), 'wb').write(data)\n"
    ).encode()
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / 'plugin_entry.py').write_bytes(entry)
    manifest = {
        'interface': 1,
        'name': name,
        'version': '0.1.0',
        'author': 'selfcheck',
        'license': 'MIT',
        'runs_code': True,
        'entry': 'plugin_entry.py',
        'python_needs': {},
        'timeout_s': 30,
        'provides': {
            'functions': {'leaves': {'help': 'leaves the form asked for', 'args': {'form': 'text'}}},
            'review': {'help': 'leaves the form its score is named by'},
        },
        'files': {'plugin_entry.py': _sha(entry)},
    }
    (folder / plugins.MANIFEST).write_text(json.dumps(manifest, indent=1), encoding='utf-8')
    return folder


def odd_results_named(S):
    """A result a plugin leaves in no form of ours is refused in words that name the plugin, its version and the use,
    and the file where one is wrong, whatever is in it (`"files": 5` ended in a TypeError, and a file that is no JSON
    was named by its folder, gone by then): from a function, the composition script's call stops there; from a review,
    the core's review is written whole (half of a surrogate pair stopped it as it was written) and the plugin is named
    under plugin_problems, an id holding a control character or one that turns the text around among them.  A log that
    cannot be written where the caller asked for it hides nothing of this."""
    work = S['work']
    from musiclib import pluginrun, review

    on = work / 'odd_on.json'
    if not on.exists():
        src = make_odd_pack(work / 'odd_src')
        pluginstall.add(str(src), fresh_config(S, 'base_odd'), work / 'odd.json', home(S) / 'odd', yes=True)
        pluginstall.enable('odd-pack', work / 'odd.json', on, code=True)
    snap = plugins.registry(plugins.read_config(on))  # (of no file: its review is asked without a performance)
    key, said = 'odd-pack@0.1.0', {}
    want = {
        'files a number': 'left no result.json of the form',
        'a message that is no text': 'left no result.json of the form',
        'not JSON': 'result.json: ',
        'nested too deeply': 'result.json: ',
        'half a surrogate pair': 'result.json: it holds text that is no Unicode',
        'a file outside': "result.json names '../value.json'",
        'a value not JSON': 'value.json: ',
        'a value with half a pair': 'value.json: it holds text that is no Unicode',
        'a pitch of 200': "leaves: a note's pitch",
        'a note with a field more': "'velocity'} (this one also holds hand)",
        'a value with a field more': "as a block's result (this one also holds pedal)",
        'a note that is a number': "each note is {'on', 'duration', 'pitch', 'velocity'}",
        'nothing': 'exited with 0; the last line it printed: left: nothing; it left no result.json of the form',
        'one line': 'exited with 0; the last line it printed: left: one line; it left no result.json of the form',
        'not a word': 'exited with 0; it left no result.json of the form',
        'a failure without a word': 'failed (exit 0): no message; the last line it printed: left: a failure',
        'a failure in its own words': 'failed (exit 0): no left hand',
    }
    # the last line the program printed is in what is said of a run that left no result or no word of its own (it went by
    # on the terminal alone), before the form a result has, which is long; and in nothing else
    shown = ('files a number', 'a message that is no text', 'nothing', 'one line', 'a failure without a word')
    with plugins.activate(snap):
        for form, words in want.items():
            try:
                plugins.call('odd-pack', 'leaves', form=form)
                raise AssertionError(f'{form}: taken')
            except ValueError as e:
                said[form] = str(e)
            assert said[form].startswith(key) and words in said[form], (form, said[form])
            assert 'plugin-scratch' not in said[form], (form, said[form])
            assert ' leaves' in said[form], (form, said[form])  # the function, by its name
            before, printed, after = said[form].partition(f'; the last line it printed: left: {form}')
            assert bool(printed) == (form in shown) and 'of the form' not in (before if printed else ''), said[form]
        (work / 'odd_no_folder').write_text('a file where the log was to go', encoding='utf-8')
        try:
            job = {'function': 'leaves', 'args': {'form': 'not JSON'}}
            with pluginrun.run('odd-pack', 'functions', job, 30, log_to=work / 'odd_no_folder' / 'x.log'):
                raise AssertionError('taken')
        except ValueError as e:
            assert str(e).startswith(key) and 'result.json: ' in str(e) and 'its log' not in str(e), e
        core, whole = None, 0
        for form in (None, *[k for k in ODD_FORMS if k not in want], 'files a number'):
            p = example()
            if form is not None:
                p['plugins'] = {'odd-pack': snap.plugins['odd-pack'].pin()}
                p['title'] = form
            out = work / f'odd_review_{form}'.replace(' ', '_')
            r = review.review(p, out)
            kept = json.loads((out / 'score_review.json').read_text(encoding='utf-8'))
            ids = [q['id'] for q in kept['questions']]
            core = ids if core is None else core
            assert ids == core, (form, [i for i in ids if i not in core])
            if form is not None:
                assert [x['plugin'] for x in r['plugin_problems']] == [key], (form, r['plugin_problems'])
                printed = f'; the last line it printed: left: {form}'
                assert (printed in r['plugin_problems'][0]['problem']) == (form in shown), r['plugin_problems']
                whole += 1
    return {'refused': len(said), 'reviews_whole': whole}


def scratch_folders_cleared(S):
    """A command killed outright leaves its plugin's scratch folder (a long part's take can be in it): the next run
    removes those begun a day ago or more, and no other: not one begun since, which may be a run's, nor a folder of
    another name, nor what a link leads to.  A run killed before its job was written goes by its folder's own time, any
    other by its job's; one that another command clears at that moment, or that cannot be removed (Windows: a file in it
    is open), stops neither the run nor the rest.  The first run makes the folder above.  Where none can be made in the
    home folder (an agent's sandbox keeps a program out of it), or a link leads there, a run works in the temporary
    folder, by the same rule."""
    work = S['work']
    from musiclib import pluginrun

    if not (work / 'drummer_on.json').exists():
        functions_for_scripts(S)
    scratch, real = work / 'scratch_home', pluginrun.scratch_home
    old = time.time() - 2 * 86_400

    def left(name, at, base=scratch):
        (base / name).mkdir(parents=True)
        (base / name / 'take.wav').write_bytes(bytes(1000))
        (base / name / 'job.json').write_text('{}', encoding='utf-8')
        for f in (base / name / 'job.json', base / name / 'take.wav', base / name):
            os.utime(f, (at, at))

    def killed():
        """The folder of a run killed before its job was written, two days ago, as a run makes it."""
        folder = pluginrun._new_folder()
        os.utime(folder, (old, old))
        return folder

    held, gone = scratch / '0000000000000000', scratch / '00000000000000ff'  # the first looked at
    for name in (held.name, gone.name, '0123456789abcdef'):
        left(name, old)
    os.utime(scratch / '0123456789abcdef')  # its job of two days ago counts, not what was written beside it since
    left('fedcba9876543210', time.time() - 3600)
    left('my own notes', old)
    left('beyond', old, work / 'scratch_beyond')

    def link(at, to):
        if os.name != 'nt':
            os.symlink(to, at, target_is_directory=True)
            return True
        return subprocess.run(['cmd', '/c', 'mklink', '/J', str(at), str(to)], capture_output=True).returncode == 0

    linked = link(scratch / 'aaaaaaaaaaaaaaaa', work / 'scratch_beyond' / 'beyond')
    groove = ('drummer-pack', 'functions', {'function': 'groove', 'args': {'bars': 1}}, 30)
    lstat = pluginrun.files.lstat

    def cleared_by_another(path):
        if Path(path).parent == gone:
            shutil.rmtree(gone)
        return lstat(path)

    try:
        with plugins.activate(plugins.snapshot_for(work / 'drummer_on.json')):
            first = work / 'scratch_first' / '.music-skill' / 'plugin-scratch'  # on a computer that has neither folder
            pluginrun.scratch_home = lambda: first
            with pluginrun.run(*groove):
                assert len(list(first.iterdir())) == 1
            assert list(first.iterdir()) == []
            pluginrun.scratch_home, pluginrun.files.lstat = lambda: scratch, cleared_by_another
            with open(held / 'take.wav', 'rb'):
                assert killed().parent == scratch
            assert not gone.exists() and held.exists() == (os.name == 'nt')
            assert not (scratch / '0123456789abcdef').exists()
            if held.exists():
                os.utime(held, (old, old))  # its job is gone, and it is as old as it was
            assert plugins.call('drummer-pack', 'groove', bars=1)['notes']
    finally:
        pluginrun.scratch_home, pluginrun.files.lstat = real, lstat
    there = sorted(d.name for d in scratch.iterdir())
    assert there == sorted(['fedcba9876543210', 'my own notes', *(['aaaaaaaaaaaaaaaa'] if linked else [])]), there
    assert (work / 'scratch_beyond' / 'beyond' / 'take.wav').is_file()
    # the home folder closed to it: a file stands where its folder would be; then a link does
    temp, real_temp = work / 'scratch_temp', tempfile.tempdir
    left('music-skill-plugin-0123456789abcdef', old, temp)
    stay = ['0123456789abcdef', 'music-skill-plugin-fedcba9876543210', 'music-skill-plugin-notes']
    for name, at in zip(stay, (old, time.time() - 3600, old), strict=True):
        left(name, at, temp)
    (work / 'scratch_file').write_text('no folder', encoding='utf-8')
    closed = [work / 'scratch_file' / 'plugin-scratch']
    if link(work / 'scratch_linked', work / 'scratch_beyond'):
        closed.append(work / 'scratch_linked' / 'plugin-scratch')
    # the temporary folder reached through a link, as macOS reaches its own
    tempfile.tempdir = str(work / 'scratch_temp_link' if link(work / 'scratch_temp_link', temp) else temp)
    beyond = sorted(d.name for d in (work / 'scratch_beyond').iterdir())
    try:
        with plugins.activate(plugins.snapshot_for(work / 'drummer_on.json')):
            for place in closed:
                pluginrun.scratch_home = lambda place=place: place
                assert killed().parent == temp.resolve()
                call = pluginrun.run(*groove)
                with call:
                    at = call.scratch
                    assert at.parent == temp.resolve() and at.name.startswith('music-skill-plugin-'), at
                    assert os.name == 'nt' or at.stat().st_mode & 0o777 == 0o700, oct(at.stat().st_mode)
                assert plugins.call('drummer-pack', 'groove', bars=1)['notes']
                assert sorted(d.name for d in temp.iterdir()) == sorted(stay), place
    finally:
        pluginrun.scratch_home, tempfile.tempdir = real, real_temp
    assert sorted(d.name for d in (work / 'scratch_beyond').iterdir()) == beyond
    return {'cleared': 4 + 2 * len(closed), 'kept': len(there) + len(stay), 'home_closed': len(closed)}


def installs_at_once(S):
    """A plugin command makes its staging folder again where another, as it ended, removed the empty folder above it in
    between (two installs at once stopped on "the system cannot find the path", with nothing installed)."""
    work = S['work']
    src = make_odd_pack(work / 'once_src', 'once-pack')
    real, taken = Path.mkdir, []

    def mkdir(path, *args, **kw):
        real(path, *args, **kw)
        # another command ends here, and takes the empty folder (a path's mkdir calls itself where the parent is missing:
        # the outer call finds it gone)
        if path.name == '.staging' and path.is_dir() and len(taken) < 2:
            taken.append(str(path))
            os.rmdir(path)

    Path.mkdir = mkdir  # not os.mkdir: Python 3.10's paths keep the one they were loaded with
    try:
        pluginstall.add(str(src), fresh_config(S, 'base_once'), work / 'once.json', home(S) / 'once', yes=True)
    finally:
        Path.mkdir = real
    added = json.loads((work / 'once.json').read_text(encoding='utf-8'))['plugins']['installed']
    assert len(taken) == 2 and 'once-pack@0.1.0' in added, (taken, list(added))
    assert not (home(S) / 'once' / '.staging').exists()
    return {'made_again': len(taken)}


def review_questions_of_a_plugin(S):
    """A plugin's review questions, asked where its review use is enabled: in the summary, score_review.json and a file
    of its own, each as <plugin>.<kind>:<target>, a decision answering one as the core's are answered; a crashing, an
    overrunning and a malformed plugin each leave the core's review whole and are named under plugin_problems; a
    project pinning the plugin with its review use not enabled runs nothing and names it under not_asked; a plugin named
    as one of the core's question kinds is refused review questions."""
    work = S['work']
    from musiclib import review, revision, summary

    base = fresh_config(S, 'base_reviewer')
    cfgs = {}
    for name, mode, timeout_s in (
        ('hands-pack', 'ok', 30),
        ('crash-pack', 'crash', 30),
        ('slow-pack', 'overrun', 2),
        ('bad-pack', 'malformed', 30),
        ('more-pack', 'more', 30),
    ):
        installed, on = work / f'reviewer_{name}.json', work / f'reviewer_{name}_on.json'
        if not on.exists():
            job = work / 'reviewer_job.json' if mode == 'ok' else None
            pluginstall.add(
                str(make_reviewer_pack(work / f'reviewer_src_{name}', name, mode, timeout_s, keep=job)),
                base,
                installed,
                home(S) / 'reviewer',
                yes=True,
            )
            pluginstall.enable(name, installed, on, code=True)
        cfgs[name] = (installed, on)
    p = example()
    core = review.review(copy.deepcopy(p), work / 'reviewer_core')
    core_ids = [q['id'] for q in core['questions']]
    # every kind of question the core puts is one of review.QUESTION_KINDS (a plugin of that name is refused review)
    src = ''.join(
        (SCRIPTS / 'musiclib' / f).read_text(encoding='utf-8')
        for f in ('review.py', 'plan.py', 'association.py', 'loop.py')
    )
    put = set(re.findall(r"identifier\(\s*'([a-z][a-z0-9_]*)", src)) | set(
        re.findall(r"put\(\s*f?'([a-z][a-z0-9_]*)[.:']", src)
    )
    said = (SCRIPTS / 'musiclib' / 'association.py').read_text(encoding='utf-8')  # its (identifier, text) pairs
    put |= set(re.findall(r"^\s*'([a-z][a-z0-9_]*)\.[a-z_]+',$", said, re.M))
    assert put and put <= review.QUESTION_KINDS, put - review.QUESTION_KINDS
    assert all(i.split(':')[0].split('.')[0] in review.QUESTION_KINDS for i in core_ids), core_ids

    # what it asks, in the preview the user decides by and in the list
    for said in (
        pluginstall.add(str(work / 'reviewer_src_hands-pack'), base, work / 'never.json', home(S) / 'reviewer'),
        pluginstall.listing(cfgs['hands-pack'][1]),
    ):
        assert '  review questions: questions of a stand-in reviewer\n' in said and 'function' not in said, said

    snapshot_of = {name: plugins.snapshot_for(on) for name, (_, on) in cfgs.items()}

    def reviewed(name, enabled=True, decisions=(), title=p['title']):
        installed, on = cfgs[name]
        snap = plugins.registry(plugins.read_config(on if enabled else installed))  # of no file: no performance to give
        pin = snapshot_of[name].plugins[name].pin()
        q = {**copy.deepcopy(p), 'title': title, 'plugins': {name: pin}, 'decisions': list(decisions)}
        out = work / f'reviewer_out_{name}_{int(enabled)}_{len(decisions)}_{len(title)}'
        with plugins.activate(snap):
            return review.review(q, out), out

    r, out = reviewed('hands-pack')
    mine = [q['id'] for q in r['questions'] if q['id'].startswith('hands-pack.')]
    assert len(mine) == 2 and all(i.startswith('hands-pack.hands:') for i in mine), r['questions']
    assert [
        q['id'] for q in r['questions'] if not q['id'].startswith('hands-pack.')
    ] == core_ids  # the core's as before
    assert json.loads((out / 'score_review.json').read_text(encoding='utf-8'))['questions'] == r['questions']
    assert len(json.loads((out / 'plugin_questions_hands-pack.json').read_text(encoding='utf-8'))) == 2
    assert 'performance given: False' in r['questions'][-1]['text']  # no renderer configuration: no performance
    job = json.loads((work / 'reviewer_job.json').read_text(encoding='utf-8'))  # nor what is read from it
    assert job['performance'] is None and job['parts'] is None and job['score']['title'] == p['title'], job.keys()
    # a command's registry has its file: the plugin is given the piece as that configuration plays it (it was asked of
    # the score alone, less, and without a word), so one that plays nothing is named, and the core's questions stand
    with plugins.activate(snapshot_of['hands-pack']):
        q = {**copy.deepcopy(p), 'plugins': {'hands-pack': snapshot_of['hands-pack'].plugins['hands-pack'].pin()}}
        r = review.review(q, work / 'reviewer_out_plugins_only')
    assert [x['id'] for x in r['questions']] == core_ids, r['questions']
    assert 'fluidsynth' in r['plugin_problems'][0]['problem'], r['plugin_problems']
    answered, _ = reviewed('hands-pack', decisions=[f'{mine[0]}: meant so'])
    assert mine[0] not in [q['id'] for q in answered['questions']] and mine[0] in [
        a['id'] for a in answered['answered']
    ]
    # a plugin's findings lie in its text alone: an answered question that reads otherwise later has moved, though no
    # number in it has (the text of the stand-in's names the piece); one that reads the same has not
    later, _ = reviewed('hands-pack', decisions=[f'{mine[0]}: meant so'], title='Another study')
    assert revision.answered_moved(answered, later) == [{'id': mine[0], 'was': None, 'now': None}], later['answered']
    assert not revision.answered_moved(answered, answered), answered['answered']
    for name, words in (
        ('crash-pack', 'left no result.json of the form'),
        ('slow-pack', 'review ran past its 2 s and was stopped with everything it started; the last line it printed: '),
        ('bad-pack', "control character: {'id': 'hands:left hand'"),
        ('more-pack', 'control character (this one also holds bar, severity): '),
    ):
        r, _ = reviewed(name)
        assert [q['id'] for q in r['questions']] == core_ids and r['plugin_problems'][0]['plugin'] == f'{name}@0.1.0', (
            name,
            r.get('plugin_problems'),
        )
        assert words in r['plugin_problems'][0]['problem'], (name, r['plugin_problems'])
        if name == 'crash-pack':  # the program's own error, the last line it printed, before all else
            assert r['plugin_problems'][0]['problem'].startswith(
                'crash-pack@0.1.0 review exited with 1; the last line it printed: RuntimeError: no hands were found; it left'
            ), r['plugin_problems']
    r, _ = reviewed('hands-pack', enabled=False)  # installed, its code not enabled: nothing runs, the pin is named
    assert [q['id'] for q in r['questions']] == core_ids and r['not_asked'][0]['plugin'] == 'hands-pack', r.get(
        'not_asked'
    )
    said = summary.review(r, out)
    # with how to have it: of a plugin the pin alone names, no other line says so
    turn_on = 'studio.py plugin enable hands-pack --code --config <config> --output <new config>'
    how = f"this configuration does not enable it; {turn_on} enables it, on the user's word"
    assert f'questions of hands-pack, which the project pins, since {how} (' in said, said
    # and one enabled whose folder changed since: why it cannot be used is said, of the version enabled, not the one pinned
    changed = json.loads(cfgs['hands-pack'][1].read_text(encoding='utf-8'))
    entry = changed['plugins']['installed']['hands-pack@0.1.0']
    shutil.copytree(entry['folder'], work / 'reviewer_changed')
    (work / 'reviewer_changed' / 'plugin_entry.py').write_bytes(b'# another program\n')
    entry['folder'] = str(work / 'reviewer_changed')
    save_json(work / 'reviewer_changed.json', changed)
    with plugins.activate(plugins.snapshot_for(work / 'reviewer_changed.json')) as snap:
        pin = {**snap.plugins['hands-pack'].pin(), 'version': '0.0.9'}
        r = review.review({**copy.deepcopy(p), 'plugins': {'hands-pack': pin}}, work / 'reviewer_out_changed')
    why = r['not_asked'][0]['why']
    assert why.startswith('hands-pack@0.1.0, enabled here, cannot be used: ') and 'plugin_entry.py' in why, why
    # enabled with a 0.17 grant (its commands alone): its review use is not enabled, and nothing runs
    old = json.loads(cfgs['hands-pack'][1].read_text(encoding='utf-8'))
    del old['plugins']['installed']['hands-pack@0.1.0']['code_uses']
    save_json(work / 'reviewer_old_grant.json', old)
    snap = plugins.snapshot_for(work / 'reviewer_old_grant.json')
    with plugins.activate(snap):
        q = {**copy.deepcopy(p), 'plugins': {'hands-pack': snap.plugins['hands-pack'].pin()}}
        r = review.review(q, work / 'reviewer_out_old_grant')
    why = f"its review use is not enabled; {turn_on.replace(' --code', '@0.1.0 --code')} enables it, on the user's word"
    assert [q['id'] for q in r['questions']] == core_ids and r['not_asked'][0]['why'] == why, r.get('not_asked')
    # and where neither the pinned version nor any other is here, and the pin does not say where it came from, that
    with plugins.activate(plugins.registry({})):
        r = review.review(q, work / 'reviewer_out_nowhere')
    why = (
        'this configuration does not enable it; no version of it is installed here, and its pin does not say where it '
    )
    why += "came from: studio.py plugin add installs one, on the user's word"
    assert r['not_asked'] == [{'plugin': 'hands-pack', 'why': why}], r['not_asked']
    q = {
        **copy.deepcopy(p),
        'plugins': {'hands-pack': plugins.snapshot_for(cfgs['hands-pack'][1]).plugins['hands-pack'].pin()},
    }
    r = review.review(q, work / 'reviewer_out_none')  # a piece from elsewhere, no configuration: nothing runs
    assert r['not_asked'] == [{'plugin': 'hands-pack', 'why': 'no configuration is given'}], r.get('not_asked')
    q['plugins']['hands-pack'].update(source='https://github.com/example/hands', commit='a' * 40)
    r = review.review(q, work / 'reviewer_out_none_from')  # nor is it validate's to say: the piece opens as it is
    line = f'studio.py plugin add https://github.com/example/hands@{"a" * 40} --config <config> --output <new config>'
    assert r['not_asked'][0]['why'].endswith(f"installed, on the user's word, with {line}"), r['not_asked']
    assert not validate(q)['warnings'], validate(q)['warnings']
    assert 'not_asked' not in core and 'plugin_problems' not in core  # a project naming no plugin: no such key
    # another version enabled than the one pinned: the warning names the version whose code would run, and its uses
    v2 = work / 'reviewer_hands_v2_on.json'
    if not v2.exists():
        src2 = make_reviewer_pack(work / 'reviewer_src_hands_v2', 'hands-pack', 'ok', 30, version='0.2.0')
        added = work / 'reviewer_hands_v2.json'
        pluginstall.add(str(src2), fresh_config(S, 'base_reviewer_v2'), added, home(S) / 'reviewer', yes=True)
        pluginstall.enable('hands-pack', added, v2, code=True)
    pin1 = plugins.snapshot_for(cfgs['hands-pack'][1]).plugins['hands-pack'].pin()
    with plugins.activate(plugins.snapshot_for(v2)):
        said = validate({**copy.deepcopy(p), 'plugins': {'hands-pack': pin1}})['warnings']
    assert any("the code that would run is hands-pack@0.2.0's (review)" in w for w in said), said
    # a script's save says so too, its pin left as it is written (it checked only a plugin the piece names)
    from musiclib.builder import Song

    song = Song('Hands', bars=2, tempo=100, config=str(v2), performance={'version': 2})
    song.section('a', 2, 'a section')
    song.pin('hands-pack', **pin1)
    song.part('keys', 'harmony', engine='soundfont', program=0).note(1, 1, 60, 6)
    said = song.save(work / 'reviewer_song.json')['warnings']
    assert len(said) == 1 and 'pins hands-pack 0.1.0' in said[0] and "is hands-pack@0.2.0's (review)" in said[0], said
    assert json.loads((work / 'reviewer_song.json').read_text(encoding='utf-8'))['plugins'] == {'hands-pack': pin1}
    # `plugin pin` pins it where the project pins it already or it is named, in both scores of a passage, though no
    # style or part names it (it found nothing to pin); a pack the piece names nothing of is still nothing to pin
    from excerpt import extract_played

    v1 = cfgs['hands-pack'][1]
    pin2 = plugins.snapshot_for(v2).plugins['hands-pack'].pin()
    bare = {k: v for k, v in song.project.items() if k != 'plugins'}
    first, moved, named = (work / f'reviewer_pin_{k}.json' for k in ('first', 'moved', 'named'))
    save_json(work / 'reviewer_pin_none.json', bare)
    pluginstall.pin(work / 'reviewer_pin_none.json', ['hands-pack'], v1, first)
    pluginstall.pin(first, [], v2, moved)
    pluginstall.pin(first, ['hands-pack'], v2, named)
    pinned = {f: json.loads(f.read_text(encoding='utf-8'))['plugins'] for f in (first, moved, named)}
    assert pinned == {first: {'hands-pack': pin1}, moved: {'hands-pack': pin2}, named: {'hands-pack': pin2}}, pinned
    save_json(work / 'reviewer_cut.json', extract_played(bare, 2, 1))
    pluginstall.pin(work / 'reviewer_cut.json', ['hands-pack'], v1, work / 'reviewer_cut_pinned.json')
    cut = json.loads((work / 'reviewer_cut_pinned.json').read_text(encoding='utf-8'))
    assert [score['plugins'] for _, score in plugins.scores(cut)] == [{'hands-pack': pin1}] * 2
    with plugins.activate(plugins.registry(plugins.read_config(v1))):
        r = review.review(cut, work / 'reviewer_out_cut')
    assert any(q['id'] == 'hands-pack.hands:keys' for q in r['questions']), r['questions']
    cut['plugins'] = {}  # a passage pinned within alone (by hand) still has its registry built
    assert plugins.named(cut) and not plugins.named(bare)
    for names, words in ((['test-pack'], 'names nothing of test-pack'), ([], 'names no plugin')):
        try:
            pluginstall.pin(work / 'reviewer_pin_none.json', names, installed_config(S, 'reg'), work / 'never.json')
            raise AssertionError('pinned a plugin the piece has no use for')
        except ValueError as e:
            assert words in str(e) and 'nothing to pin' in str(e), e
    # a version enabled in its place that asks nothing: named under not_asked, and the warning says both versions,
    # though none of its code would run (both were silent); its own version, or a style pack's, is no such case
    quiet = work / 'reviewer_quiet_on.json'
    if not quiet.exists():
        src5 = make_pack(work / 'reviewer_src_quiet', name='hands-pack', version='0.5.0')
        pluginstall.add(str(src5), installed_config(S, 'reg'), quiet, home(S) / 'reviewer', yes=True)
    snap = plugins.snapshot_for(quiet)
    styled = {**copy.deepcopy(p), 'style': 'test-pack:rag/stride'}
    old_style = {**snap.plugins['test-pack'].pin(), 'version': '0.0.9'}
    with plugins.activate(snap):
        said = validate({**copy.deepcopy(p), 'plugins': {'hands-pack': pin1}})['warnings']
        asked = {
            tag: review.review({**q, 'plugins': pins}, work / f'reviewer_out_quiet_{tag}').get('not_asked')
            for tag, q, pins in (
                ('other', copy.deepcopy(p), {'hands-pack': pin1}),
                ('own', copy.deepcopy(p), {'hands-pack': snap.plugins['hands-pack'].pin()}),
                ('style', styled, {'test-pack': old_style}),
            )
        }
    assert len(said) == 1 and 'pins hands-pack 0.1.0' in said[0] and 'enables 0.5.0' in said[0], said
    why = 'hands-pack@0.5.0, enabled here in place of the one pinned (0.1.0: another version), asks none'
    nowhere = '; the version pinned is not installed here, and its pin does not say where it came from'
    assert asked == {'other': [{'plugin': 'hands-pack', 'why': why + nowhere}], 'own': None, 'style': None}, asked
    # with the pinned version installed beside it, what that one asks is known: said though the piece takes something
    # else of the plugin too (its questions went without a word), and not of one that never asked any, on or off
    beside = work / 'reviewer_quiet_beside.json'
    if not beside.exists():
        pluginstall.add(str(work / 'reviewer_src_hands-pack'), quiet, beside, home(S) / 'reviewer_beside', yes=True)
    snap = plugins.snapshot_for(beside)
    key, sha = 'hands-pack@0.1.0', pin1['manifest_sha256']
    assert snap.manifest_of(key, sha) == snap.manifest_of(key) and 'review' in snap.manifest_of(key)['provides']
    assert snap.manifest_of(key, '0' * 64) is None and snap.manifest_of('hands-pack@0.3.0') is None  # none to read
    held = json.loads(beside.read_text(encoding='utf-8'))
    entry = held['plugins']['installed']['test-pack@0.1.0']
    held['plugins']['installed']['test-pack@0.0.9'] = {**entry, 'folder': str(work / 'reviewer_src_older')}
    older, sha = plugins.read_manifest(make_pack(work / 'reviewer_src_older', version='0.0.9'))
    held['plugins']['installed']['test-pack@0.0.9']['manifest_sha256'] = sha
    save_json(work / 'reviewer_quiet_both.json', held)
    del held['plugins']['enabled']['test-pack']
    save_json(work / 'reviewer_quiet_off.json', held)
    taken = {**copy.deepcopy(p), 'style': 'hands-pack:rag/stride'}
    old_pin = {**old_style, 'manifest_sha256': sha}
    asked = {}
    for tag, q, pins, config in (
        ('taken', taken, {'hands-pack': pin1}, 'both'),
        ('never', copy.deepcopy(p), {'test-pack': old_pin}, 'both'),
        ('off', copy.deepcopy(p), {'test-pack': old_pin}, 'off'),
    ):
        with plugins.activate(plugins.snapshot_for(work / f'reviewer_quiet_{config}.json')):
            r = review.review({**q, 'plugins': pins}, work / f'reviewer_out_beside_{tag}')
        asked[tag] = r.get('not_asked')
    why += f"; {turn_on.replace(' --code', '@0.1.0 --code')} enables it, on the user's word"
    assert asked == {'taken': [{'plugin': 'hands-pack', 'why': why}], 'never': None, 'off': None}, asked
    # nor of one whose version pinned asks none, where the one read in its place may not ask its own
    held = json.loads(beside.read_text(encoding='utf-8'))
    held['plugins']['enabled']['hands-pack'] = 'hands-pack@0.1.0'
    held['plugins']['installed']['hands-pack@0.1.0'].update(code_opt_in=True, code_uses=[])
    quiet_pin = plugins.snapshot_for(quiet).plugins['hands-pack'].pin()
    with plugins.activate(plugins.registry(held)):
        asked = {
            tag: review.review({**copy.deepcopy(p), 'plugins': {'hands-pack': pin}}, work / f'reviewer_out_shut_{tag}')
            for tag, pin in (('asks', pin1), ('none', quiet_pin))
        }
    asked = {tag: [x['plugin'] for x in r.get('not_asked', ())] for tag, r in asked.items()}
    assert asked == {'asks': ['hands-pack'], 'none': []}, asked
    m = json.loads(
        (make_reviewer_pack(work / 'reviewer_src_plan', 'plan') / plugins.MANIFEST).read_text(encoding='utf-8')
    )
    assert any('core' in b and 'question kinds' in b for b in plugins.check_manifest(m)), plugins.check_manifest(m)
    return {'asked': len(mine), 'problems_named': 3}


def _reed_piece(snap, kept=True):
    """The example with a pack style and a part playing the pack's reed preset under a field of its own, pinned at the
    snapshot's enabled version, with the preset's patch kept with the pin (or, as 0.17 saved it, without)."""
    p = example()
    p['style'] = 'test-pack:rag/stride'
    t = copy.deepcopy(p['tracks'][2])
    t.update(id='reed', engine='synth', synth={'preset': 'test-pack:reed', 'glide_ms': 30, 'amp': dict(PART_AMP)})
    for k in ('program', 'bank', 'soundfont', 'patch'):
        t.pop(k, None)
    p['tracks'].append(t)
    p['plugins'] = {'test-pack': snap.plugins['test-pack'].pin()}
    if kept:
        p['plugins']['test-pack']['kept'] = {'synth_presets': {'reed': copy.deepcopy(REED)}}
    return p


def other_version_without_an_entry(S):
    """Another version enabled than the one pinned, without an entry the project names (a style entry renamed, a preset
    renamed): refused as an exact pin's missing entry is, the problem naming the plugin, both versions, the line that
    pins the enabled one and the entry, so that validate --json prints it as one document, as 0.17 did for any other
    version; a commit-only difference names both commits."""
    work = S['work']

    def renamed(data):
        styles = json.loads(data['styles.json'])
        styles['entries'][0]['id'] = 'rag/revival'
        data['styles.json'] = json.dumps(styles).encode()
        presets = json.loads(data['synth_presets.json'])
        presets['entries'][0]['id'] = 'oboe'
        data['synth_presets.json'] = json.dumps(presets).encode()

    cfg1, cfg2 = installed_config(S, 'lack_v1'), installed_config(S, 'lack_v2', version='0.2.0', tweak=renamed)
    pin1 = plugins.snapshot_for(cfg1).plugins['test-pack'].pin()
    base = {**example(), 'plugins': {'test-pack': pin1}}
    styled = {**copy.deepcopy(base), 'style': 'test-pack:rag/stride'}
    voiced = copy.deepcopy(base)
    lead = next(t for t in voiced['tracks'] if t['engine'] == 'soundfont' and not t.get('drums'))
    for k in ('soundfont', 'patch', 'key_map', 'character'):
        lead.pop(k, None)
    lead.update(engine='synth', synth={'preset': 'test-pack:reed'})
    # a pin keeping the preset's patch (as 0.18 saves it) is refused alike: the kept patch stands in for a missing plugin,
    # never for an entry the version enabled lacks (refusing only pins without `kept` lost the problem's details)
    kept_voiced = copy.deepcopy(voiced)
    kept_voiced['plugins']['test-pack']['kept'] = {'synth_presets': {'reed': copy.deepcopy(REED)}}
    snap2 = plugins.snapshot_for(cfg2)
    for project, where, entry in (
        (styled, 'style', 'test-pack:rag/stride'),
        (voiced, f'{lead["id"]}.synth.preset', 'test-pack:reed'),
        (kept_voiced, f'{lead["id"]}.synth.preset', 'test-pack:reed'),
    ):
        with plugins.activate(plugins.snapshot_for(cfg1)):
            validate(project)  # at its pin: whole
        with plugins.activate(snap2):
            try:
                validate(project)
                raise AssertionError(f'{entry}: another version without it passed')
            except plugins.PluginProblem as e:
                d = e.data
                assert d['plugin'] == 'test-pack' and d['recorded']['version'] == '0.1.0', d
                assert d['enabled']['version'] == '0.2.0' and d['entry'] == entry and d['named_by'] == where, d
                assert d['pin_line'] == snap2.pin_line('test-pack'), d
    # the command line: one JSON document, as 0.17 printed for another version
    save_json(work / 'lack_styled.json', styled)
    env = {k: v for k, v in os.environ.items() if k != 'MUSIC_SKILL_CONFIG'}
    r = subprocess.run(
        [sys.executable, str(SCRIPTS / 'studio.py'), 'validate', str(work / 'lack_styled.json'), '--json'],
        capture_output=True,
        text=True,
        encoding='utf-8',
        env={**env, 'MUSIC_SKILL_CONFIG': str(cfg2)},
    )
    doc = json.loads(r.stdout)
    assert r.returncode == 2 and doc['valid'] is False and doc['plugin_problem']['entry'] == 'test-pack:rag/stride', (
        r.stdout,
        r.stderr[-400:],
    )
    # another commit alone (the same version and manifest): the reason names both commits
    snap1 = plugins.snapshot_for(cfg1)
    held = snap1.plugins['test-pack']
    held.pin = lambda: {**pin1, 'source': 'https://github.com/o/r', 'commit': 'b' * 40}
    with plugins.activate(snap1):
        state, _, why = plugins.availability(
            'test-pack', {**pin1, 'source': 'https://github.com/o/r', 'commit': 'a' * 40}
        )
    assert state == 'other' and why == 'another commit (pinned aaaaaaaaaaaa, enabled bbbbbbbbbbbb)', (state, why)
    # the warning of a project read at the enabled commit carries that reason (left out, the warning passed)
    at_a = {**styled, 'plugins': {'test-pack': {**pin1, 'source': 'https://github.com/o/r', 'commit': 'a' * 40}}}
    with plugins.activate(snap1):
        said = validate(at_a)['warnings']
    assert len(said) == 1 and (
        'another commit (pinned aaaaaaaaaaaa, enabled bbbbbbbbbbbb), which is read in its place' in said[0]
    ), said
    try:  # the strict primitive (song.pin's, plugin pin's) refuses it, naming the reason
        snap1.check_pin('test-pack', {**pin1, 'source': 'https://github.com/o/r', 'commit': 'a' * 40})
        raise AssertionError('another commit passed the strict pin check')
    except plugins.PluginProblem as e:
        assert e.data['reason'] == 'another commit', e.data
    # a plugin that is not enabled: what to run next is said, whether or not the pin records where it came from
    known = {**pin1, 'source': 'https://github.com/o/r', 'commit': 'a' * 40}
    for pin, line in (
        (pin1, "does not say where it came from: studio.py plugin add installs one, on the user's word"),
        (known, "installed, on the user's word, with studio.py plugin add https://github.com/o/r@" + 'a' * 40),
    ):
        try:
            plugins.Snapshot({}, {}, {}, {}).check_pin('test-pack', pin)
            raise AssertionError('a plugin that is not enabled passed the strict pin check')
        except plugins.PluginProblem as e:
            assert line in str(e) and e.data['reason'] == 'not enabled' and 'plugin enable' not in str(e), str(e)
    later = json.loads(cfg2.read_text(encoding='utf-8'))  # another version of it installed, and off
    later['plugins']['enabled'] = {}
    try:
        plugins.registry(later).check_pin('test-pack', pin1)
        raise AssertionError('a plugin that is not enabled passed the strict pin check')
    except plugins.PluginProblem as e:
        assert (
            'studio.py plugin enable test-pack --config <config> --output <new config> enables another version of it'
            in str(e)
        ), str(e)
    # every kind of reference the later phases added is checked as a preset is, where another version is enabled: a
    # bank, a Surge patch, an engine and an effect the version lacks are named; those it has pass (phases 2 to 5 merged
    # with this refusal, which knew styles and presets alone)

    class Held:
        manifest = {'provides': {'engines': {'eng': {'kind': 'instrument'}, 'fx': {'kind': 'effect'}}}}

    class Version:
        plugins = {'test-pack': Held()}
        _banks = {'test-pack:bank': {}}
        _surge = {'test-pack:patch': {}}

        def presets(self):
            return {'test-pack:reed': {}}

    parts = {
        'preset': (lambda x: {'id': 'a', 'engine': 'synth', 'synth': {'preset': x}}, 'reed', 'a.synth.preset'),
        'bank': (lambda x: {'id': 'a', 'engine': 'soundfont', 'soundfont': x}, 'bank', 'a.soundfont'),
        'surge': (lambda x: {'id': 'a', 'engine': 'surge', 'surge': {'preset': x}}, 'patch', 'a.surge.preset'),
        'engine': (lambda x: {'id': 'a', 'engine': 'plugin', 'plugin': {'engine': x}}, 'eng', 'a.plugin.engine'),
        'effect': (
            lambda x: {'id': 'a', 'engine': 'synth', 'mix': {'plugin_fx': [{'effect': x}]}},
            'fx',
            'a.mix.plugin_fx[0].effect',
        ),
    }
    for kind, (part, held_id, where) in parts.items():
        assert plugins._lacking('test-pack', {'tracks': [part(f'test-pack:{held_id}')]}, Version()) is None, kind
        got = plugins._lacking('test-pack', {'tracks': [part('test-pack:gone')]}, Version())
        assert got == (where, 'test-pack:gone'), (kind, got)
    _needs_said_with_the_line(S)
    return {'refused': ['style', 'preset', 'bank', 'surge', 'engine', 'effect'], 'json': True}


def _needs_said_with_the_line(S):
    """The line that enables a plugin comes with those for what it needs that is off, in the order to run them, wherever
    it is printed (a warning, a refused pin, a preset, a use of its program): run as they stand, each on the
    configuration the last wrote, they have the piece read whole, where the line alone was refused.  A plugin that is on
    over one that is off names that one's; what no line gives is said (no version that fits, a later skill, a plugin
    that is on and broken, two that need each other)."""
    from musiclib import pluginrun

    work = S['work']

    def pack(name, version='0.1.0', skill='>=0.13', code=False, **needs):
        folder = make_pack(work / f'needs_{name}_{version}', name=name, version=version, runs_code=code)
        m = json.loads((folder / plugins.MANIFEST).read_text(encoding='utf-8'))
        m['needs'] = {'skill': skill, 'plugins': {k.replace('_', '-'): v for k, v in needs.items()}}
        if code:
            m['provides']['commands'] = {'write': {'help': 'writes a file'}}
        (folder / plugins.MANIFEST).write_text(json.dumps(m, indent=1), encoding='utf-8')
        return folder

    last, h = fresh_config(S, 'base_needs'), home(S) / 'needs'
    for k, folder in enumerate((pack('low'), pack('mid', low='>=0.1'), pack('top', code=True, mid='>=0.1'))):
        out = work / f'needs_on_{k}.json'
        if not out.exists():
            pluginstall.add(str(folder), last, out, h, yes=True)
        last = out
    on = work / 'needs_on.json'
    if not on.exists():
        pluginstall.enable('top', last, on, code=True)
    held = plugins.snapshot_for(on).plugins
    assert not any(p.problems for p in held.values()) and len(held) == 3, held
    p = example()
    lead = next(t for t in p['tracks'] if t['engine'] == 'soundfont' and not t.get('drums'))
    for k in ('soundfont', 'patch', 'key_map', 'character'):
        lead.pop(k, None)
    lead.update(engine='synth', synth={'preset': 'top:reed'})
    p['plugins'] = {'top': {**held['top'].pin(), 'kept': {'synth_presets': {'reed': copy.deepcopy(REED)}}}}
    bare = {**p, 'plugins': {'top': held['top'].pin()}}
    later = {'top': {**held['top'].pin(), 'version': '0.0.9'}}

    def told(snap):
        """What each place that names the plugin says of it, as it is off or cannot be used."""
        said = []
        with plugins.activate(snap):
            said += validate(p)['warnings']
            for refused in (
                lambda: validate(bare),
                lambda: snap.check_pin('top', later['top']),
                lambda: snap.preset('top:reed'),
                lambda: pluginrun.enabled('top', 'commands'),
            ):
                try:
                    refused()
                    raise AssertionError('a plugin that is off was taken')
                except ValueError as e:
                    said.append(str(e))
        return said

    whole = json.loads(on.read_text(encoding='utf-8'))
    files_ = '--config <config> --output <new config>'
    first, on_from = f'for what top@0.1.0 needs: studio.py plugin enable low {files_}', ', each line with the '
    on_from += 'configuration the one before it wrote'
    for tag, off, ends, lines in (
        ('all', ('top', 'mid', 'low'), f'; before it, {first}, then studio.py plugin enable mid {files_}{on_from}', 3),
        ('two', ('top', 'low'), f'; before it, {first}{on_from}', 2),
    ):
        shut = work / f'needs_off_{tag}.json'
        kept = {k: v for k, v in whole['plugins']['enabled'].items() if k not in off}
        save_json(shut, {**whole, 'plugins': {**whole['plugins'], 'enabled': kept}})
        said = told(plugins.snapshot_for(shut))
        assert len(said) == 5 and all(x.endswith(ends) for x in said), (tag, said)
        for k, text in enumerate(said):
            main, before = text.split('; before it, ')
            words = r'studio\.py plugin enable ([\w@.-]+)( --code)?'
            run, config = [*re.findall(words, before), *re.findall(words, main)], shut
            assert len(run) == lines, (tag, k, run)
            for n, (name, code) in enumerate(run):
                out = work / f'needs_told_{tag}_{k}_{n}.json'
                if not out.exists():
                    pluginstall.enable(name, config, out, code=bool(code))
                config = out
            with plugins.activate(plugins.snapshot_for(config)):
                assert validate(p)['warnings'] == [] and pluginrun.enabled('top', 'commands'), (tag, k)
    # on, over one that is off, or over two: only what is off is said, for enabling it again changes nothing
    for kept, ends in (
        (('mid', 'top'), f'; {first}'),
        (('top',), f'; {first}, then studio.py plugin enable mid {files_}{on_from}'),
    ):
        shut = {**whole, 'plugins': {**whole['plugins'], 'enabled': {k: f'{k}@0.1.0' for k in kept}}}
        said = told(plugins.registry(shut))
        del said[2]  # (another version pinned is refused as that)
        assert len(said) == 4 and all(x.endswith(ends) and 'enable top' not in x for x in said), (kept, said)

    def holding(installed, enabled=(), skill='0.17.0'):
        entries = {}
        for k, (folder, changed) in installed.items():
            sha = plugins.read_manifest(folder)[1]
            entries[k] = {'folder': str(folder), 'manifest_sha256': 'd' * 64 if changed else sha}
        chosen = {k.partition('@')[0]: k for k in enabled}
        return plugins.registry({'plugins': {'installed': entries, 'enabled': chosen}}, skill)

    def before(key, *installed, **more):
        return holding(*installed, **more)._before(key)

    # the latest that fits and can be had itself; a version that is on and does not fit is changed for one that does
    top = (pack('high', dep='>=0.2'), False)
    deps = {f'dep@{v}': (pack('dep', v, **more), False) for v, more in (('0.1.0', {}), ('0.2.0', {}), ('0.10.0', {}))}
    deps['dep@0.11.0'] = (pack('dep', '0.11.0', absent='>=1'), False)
    have = {'high@0.1.0': top, **deps}
    line = f'studio.py plugin enable dep@0.10.0 {files_}'
    assert before('high@0.1.0', have) == ([line], [])
    assert before('high@0.1.0', have, ['dep@0.1.0']) == ([line], [])
    assert before('high@0.1.0', have, ['dep@0.2.0']) == ([], [])
    # what no line gives
    lacks = 'high@0.1.0 needs the plugin dep >=0.2, and none that fits is installed here'
    alone = {'high@0.1.0': top, 'dep@0.1.0': deps['dep@0.1.0']}
    assert before('high@0.1.0', alone) == ([], [lacks])
    said = holding(alone).why_not('high')
    assert said.endswith(f"studio.py plugin enable high {files_} enables it, on the user's word; {lacks}"), said
    ((), (said,)) = map(tuple, before('high@0.1.0', {**have, 'dep@0.2.0': (deps['dep@0.2.0'][0], True)}, ['dep@0.2.0']))
    assert said.startswith('high@0.1.0 needs dep@0.2.0, which cannot be used here: '), said
    newer = {'newer@0.1.0': (pack('newer', skill='>=0.19'), False)}
    assert before('newer@0.1.0', newer) == ([], ['newer@0.1.0 needs the skill >=0.19, and this is 0.17.0'])
    assert before('newer@0.1.0', newer, skill='0.19.0') == ([], [])
    ring = {f'{a}@0.1.0': (pack(a, **{b: '>=0.1'}), False) for a, b in (('ring', 'rang'), ('rang', 'ring'))}
    lines, (said,) = before('ring@0.1.0', ring)
    assert said == 'rang@0.1.0 needs the plugin ring >=0.1, and none that fits is installed here', (lines, said)


def piece_opens_without_its_plugin(S):
    """A piece whose plugin is missing, off or not usable opens with a warning where its references can do without it
    (a style, read for its form, the checks it governs not asked; a preset playing the patch kept with its pin), and
    stops where a part cannot sound without it; another version enabled than the one pinned is read with a warning
    naming both; a prepared passage's two scores play from their kept patches; report.plugins says what played."""
    rejects_with, work = S['rejects_with'], S['work']
    from argparse import Namespace

    from musiclib import analysis, render, review, styles, summary, views
    from musiclib.builder import Song
    import excerpt
    import studio

    snap = plugins.snapshot_for(installed_config(S, 'reg'))
    p = _reed_piece(snap)
    resolved_reed = lambda q: next(t for t in plugins.resolve(q)['tracks'] if t['id'] == 'reed')
    key = lambda q, t: render.synthesis_identity(q, Clock(q), t, {}, 'r')
    with plugins.activate(snap):
        assert validate(p)['warnings'] == [] and plugins.played_report(p) == {
            'test-pack': {'enabled': snap.plugins['test-pack'].pin()}
        }
        with_pack = resolved_reed(p)
    said = validate(p)['warnings']  # no configuration: the style read for its form, the part from its kept patch
    assert (
        len(said) == 1
        and 'review does not ask the checks it governs' in said[0]
        and 'reed.synth.preset plays the patch kept with the pin' in said[0]
    ), said
    without = resolved_reed(p)
    assert without == with_pack and without['synth'] == {**REED, 'glide_ms': 30, 'amp': PART_AMP}, without
    # a finished render read as data: the patch it saved is the one read over the kept one (a render of another version
    # played that version's patch); without the file, the kept patch under the part's fields
    rd = work / 'p1_render_read'
    rd.mkdir(exist_ok=True)
    played = {**REED, 'oscillators': [{**REED['oscillators'][0], 'width': 0.5}], 'glide_ms': 30, 'amp': PART_AMP}
    save_json(
        rd / plugins.PLAYED_PATCHES,
        {'version': 1, 'parts': {'reed': {'preset': 'test-pack:reed', 'patch': played, 'source': 'plugin'}}},
    )
    read_back = lambda folder: next(
        x for x in plugins.resolve_for_reading(p, folder, strip=False)['tracks'] if x['id'] == 'reed'
    )
    assert read_back(rd)['synth'] == played, read_back(rd)
    (work / 'p1_render_none').mkdir(exist_ok=True)
    assert read_back(work / 'p1_render_none')['synth'] == {**REED, 'glide_ms': 30, 'amp': PART_AMP}
    assert key(p, without) == key(p, with_pack)  # the same take: the same samples
    report = plugins.played_report(p)['test-pack']
    assert report['enabled'] is None and report['kept_patches'] == ['reed'] and report['unavailable'], report
    assert summary.plugins_line({'test-pack': report}) == (
        'Plugins the project records: test-pack 0.1.0 was not read (no configuration given), and reed played the patch '
        'the project keeps.'
    ), summary.plugins_line({'test-pack': report})
    with plugins.activate(snap):  # as recorded: nothing to say
        assert summary.plugins_line(plugins.played_report(p)) is None is summary.plugins_line(None)
    # off in its configuration, or not usable: the same warning, saying which
    on_word = "--config <config> --output <new config> enables it, on the user's word"
    cfg_off = work / 'cfg_p1_off.json'
    if not cfg_off.exists():
        pluginstall.disable('test-pack', installed_config(S, 'reg'), cfg_off)
    with plugins.activate(plugins.snapshot_for(cfg_off)):
        said = validate(p)['warnings']
        assert len(said) == 1 and 'which this configuration does not enable' in said[0], said
        # where it is installed at the pinned version, the warning and a refusal give the line that enables it, not one
        # that installs it again, whatever the pin says of where it came from
        origin = {'source': 'https://github.com/someone/test-pack', 'commit': 'c' * 40}
        q = {**p, 'plugins': {'test-pack': {**p['plugins']['test-pack'], **origin}}}
        (said,) = validate(q)['warnings']
        assert said.endswith(f'; studio.py plugin enable test-pack {on_word}'), said
        q = _reed_piece(snap, kept=False)
        q['plugins']['test-pack'].update(origin)
        try:
            validate(q)
            raise AssertionError('a part with no kept patch passed')
        except plugins.PluginProblem as e:
            assert f'plugin enable test-pack {on_word}' in str(e) and 'plugin add' not in str(e), e

    def wider(data):  # the pack's next version, its reed another patch
        d = json.loads(data['synth_presets.json'])
        d['entries'][0]['entry']['patch']['oscillators'][0]['width'] = 0.5
        data['synth_presets.json'] = json.dumps(d).encode()

    broken = json.loads(installed_config(S, 'reg').read_text(encoding='utf-8'))
    broken['plugins']['installed']['test-pack@0.1.0']['manifest_sha256'] = 'd' * 64
    with plugins.activate(plugins.registry(broken)):
        said = validate({**p, 'plugins': {'test-pack': {**p['plugins']['test-pack'], 'manifest_sha256': 'd' * 64}}})[
            'warnings'
        ]
        assert len(said) == 1 and 'test-pack@0.1.0, enabled here, cannot be used (' in said[0], said
        # it is on already: the line that enables it, given here too, was refused for the reason just named
        assert 'plugin enable' not in said[0], said
        lost = {**_reed_piece(snap, kept=False), 'plugins': {'test-pack': plugins.current().plugins['test-pack'].pin()}}
        try:
            validate(lost)
            raise AssertionError('a part with no kept patch passed on a plugin that cannot be used')
        except plugins.PluginProblem as e:
            assert e.data['reason'] == 'not usable' and 'plugin enable' not in str(e), e
    # another version on, and that one broken, the pinned one installed beside it: the broken one is named, and the line
    # enables the pinned one
    beside = json.loads(installed_config(S, 'reg').read_text(encoding='utf-8'))
    second = json.loads(installed_config(S, 'p1_v2', version='0.2.0', tweak=wider).read_text(encoding='utf-8'))
    beside['plugins']['installed']['test-pack@0.2.0'] = {
        **second['plugins']['installed']['test-pack@0.2.0'],
        'manifest_sha256': 'd' * 64,
    }
    beside['plugins']['enabled']['test-pack'] = 'test-pack@0.2.0'
    with plugins.activate(plugins.registry(beside)):
        (said,) = validate(p)['warnings']
        line = f'; studio.py plugin enable test-pack@0.1.0 {on_word}'
        assert 'test-pack@0.2.0, enabled here, cannot be used (' in said and said.endswith(line), said
        try:
            validate(_reed_piece(snap, kept=False))
            raise AssertionError('a part with no kept patch passed on another version that cannot be used')
        except plugins.PluginProblem as e:
            assert 'the plugin test-pack@0.2.0 cannot be used: ' in str(e) and str(e).endswith(line), e
    # what stays hard: a part with no kept patch (0.17's save), a reference without a pin, an entry the plugin lacks
    bare = _reed_piece(snap, kept=False)
    rejects_with(plugins.PluginProblem, lambda: validate(bare))
    try:
        validate(bare)
    except plugins.PluginProblem as e:
        assert e.data['plugin'] == 'test-pack' and e.data['reason'] == 'no configuration given', e.data
    rejects_with(plugins.PluginProblem, lambda: validate({**p, 'plugins': {}}))
    with plugins.activate(snap):
        rejects_with(ValueError, lambda: validate({**p, 'style': 'test-pack:rag/missing'}))
    rejects_with(
        ValueError,
        lambda: validate(
            {
                **p,
                'plugins': {
                    'test-pack': {**p['plugins']['test-pack'], 'kept': {'synth_presets': {'reed': {'oscillators': []}}}}
                },
            }
        ),
    )

    # another version enabled: its patch under the part's own field, with a warning naming both
    snap2 = plugins.snapshot_for(installed_config(S, 'p1_v2', version='0.2.0', tweak=wider))
    with plugins.activate(snap2):
        said = validate(p)['warnings']
        assert len(said) == 1 and 'test-pack 0.1.0' in said[0] and 'enables 0.2.0' in said[0], said
        later = resolved_reed(p)
        assert later['synth']['oscillators'][0]['width'] == 0.5 and later['synth']['glide_ms'] == 30, later
        report = plugins.played_report(p)['test-pack']
        assert report['enabled']['version'] == '0.2.0' and report['pinned']['version'] == '0.1.0', report
        assert 'kept_patches' not in report and 'unavailable' not in report, report
        told = 'Plugins the project records: test-pack 0.2.0 was read in place of 0.1.0.'
        assert summary.plugins_line({'test-pack': report}) == told, report
        same = {'test-pack': {**report, 'enabled': {**report['enabled'], 'version': '0.1.0'}}}
        assert 'test-pack 0.1.0 was read from other files or another commit' in summary.plugins_line(same)
        # the preset alone names it: it is no plugin the pin is there for, and review does not say that it asks none (the
        # copy review reads has the preset resolved)
        alone = {k: v for k, v in p.items() if k != 'style'}
        assert 'not_asked' not in review.review_written(
            alone, work / 'p1_review_other', None, validate(alone)['warnings']
        )

    # review without the pack: the checks the style governs are not asked, listed, and the summary says so
    plain = review.review(example(), work / 'p1_review_plain')
    assert 'pushes' in [q['id'] for q in plain['questions']] and 'not_applied' not in plain
    with plugins.activate(snap):
        held = review.review(plugins.resolve(p), work / 'p1_review_with')
    assert 'pushes' not in [q['id'] for q in held['questions']] and 'not_applied' not in held  # the family's exemption
    missing = review.review(plugins.resolve(p), work / 'p1_review_without')
    asked = [q['id'] for q in missing['questions']]
    unread = {r['check'] for r in missing['not_applied']}
    assert 'pushes' not in asked and not any(q.startswith('melody_velocities') for q in asked), asked
    assert {'pushes', 'melody_velocities', 'stiffness', 'sections_alike', 'literal_returns'} <= unread, unread
    assert 'transposed_samples' not in unread and 'highpass' not in unread  # no axis: no entry governs them
    text = summary.review(missing, work / 'p1_review_without')
    assert f'Not asked: the {len(unread)} checks the style entry test-pack:rag/stride governs' in text, text
    # a piece whose preset alone names the pack, reviewed without it: score_review.json keeps the warning, taken from the
    # project as written (the copy review reads has its preset resolved, and named no plugin)
    voiced = {k: v for k, v in p.items() if k != 'style'}
    save_json(work / 'p1_voiced.json', voiced)
    out = work / 'p1_voiced_review'
    if not out.exists():
        env = {k: v for k, v in os.environ.items() if k != 'MUSIC_SKILL_CONFIG'}
        r = subprocess.run(
            [sys.executable, str(SCRIPTS / 'studio.py'), 'review', str(work / 'p1_voiced.json'), '--output', str(out)],
            capture_output=True,
            text=True,
            encoding='utf-8',
            env=env,
        )
        assert r.returncode == 0, r.stderr[-500:]
    said = json.loads((out / 'score_review.json').read_text(encoding='utf-8'))['validation']['warnings']
    assert len(said) == 1 and 'reed.synth.preset plays the patch kept with the pin' in said[0], said
    assert views.treatment(p)['style'] is None and analysis.published_genre(p) is None
    # a core mix with a missing borrowed form keeps its treatments; only the form's checks are not asked
    rock = {
        **example(),
        'style': {'primary': 'rock/punk', 'borrow': {'form': 'gone-pack:x/y'}},
        'plugins': {'gone-pack': {'version': '0.1.0', 'manifest_sha256': 'a' * 64}},
    }
    assert len(validate(rock)['warnings']) == 1
    tv = views.treatment(rock)
    assert tv['style'] == 'rock/punk' and any(r['documented'] for r in tv['parts']), tv
    axes = {r['axis'] for r in styles.limits(rock).values() if 'unapplied' in r}
    assert axes == {'form'}, axes
    # a project naming no plugin: no warning, no report entry, nothing unapplied
    core = example()
    assert validate(core)['warnings'] == [] and plugins.played_report(core) is None
    assert not any('unapplied' in r for r in styles.limits(core).values())

    # a prepared passage repinned by plugin pin with the pack, then opened without it: both scores play
    piece = _reed_piece(snap, kept=False)
    piece['tracks'] = [t for t in piece['tracks'] if t.get('engine') == 'synth' or t['id'] == 'reed']
    piece['performance'] = {'version': 2}
    with plugins.activate(snap):
        q = excerpt.extract_played(piece, 1, 2, {}, None)
    assert plugins.kept_patch(q['plugins']['test-pack'], 'reed') is None
    save_json(work / 'p1_passage.json', q)
    pluginstall.pin(work / 'p1_passage.json', 'test-pack', installed_config(S, 'reg'), work / 'p1_passage_pinned.json')
    q = json.loads((work / 'p1_passage_pinned.json').read_text(encoding='utf-8'))
    inner = q['performance']['prepared']['authored']
    assert (
        plugins.kept_patch(q['plugins']['test-pack'], 'reed')
        == REED
        == plugins.kept_patch(inner['plugins']['test-pack'], 'reed')
    )
    said = validate(q)['warnings']
    assert len(said) == 1 and 'performance.prepared.authored.reed.synth.preset' in said[0], said
    # and saved by a script with the configuration: both scores keep the patch (the authored one, which is read on its own
    # as well, kept none, and the passage did not open without the plugin); a save that fails leaves both as they were
    song = Song('Passage', bars=2, config=str(installed_config(S, 'reg')))
    song.project = json.loads((work / 'p1_passage.json').read_text(encoding='utf-8'))
    before, song.project['mix']['target_lufs'] = copy.deepcopy(song.project), 'loud'
    rejects_with(ValueError, lambda: song.save(work / 'p1_passage_saved.json'))
    song.project['mix'] = before['mix']
    assert song.project == before
    song.save(work / 'p1_passage_saved.json')
    saved = json.loads((work / 'p1_passage_saved.json').read_text(encoding='utf-8'))
    assert [plugins.kept_patch(s['plugins']['test-pack'], 'reed') for _, s in plugins.scores(saved)] == [REED] * 2
    assert validate(saved)['warnings'] == said, validate(saved)['warnings']
    # each score plays its own fields over its own kept patch (a written score with another glide than its played copy)
    next(t for t in inner['tracks'] if t['id'] == 'reed')['synth']['glide_ms'] = 50
    both = plugins.resolve(q)
    outer_reed = next(t for t in both['tracks'] if t['id'] == 'reed')['synth']
    inner_reed = next(t for t in both['performance']['prepared']['authored']['tracks'] if t['id'] == 'reed')['synth']
    assert outer_reed['glide_ms'] == 30 and inner_reed['glide_ms'] == 50, (outer_reed, inner_reed)
    assert {k: v for k, v in inner_reed.items() if k != 'glide_ms'} == {**REED, 'amp': PART_AMP}, inner_reed
    # and each from its own pin: a written score pinned with another patch than its played copy plays its own (the
    # played copy's pin read for both scores passed while the two kept the same patch)
    wider = copy.deepcopy(REED)
    wider['oscillators'][0]['width'] = 0.42
    inner['plugins']['test-pack']['kept']['synth_presets']['reed'] = wider
    both = plugins.resolve(q)
    widths = [
        next(t for t in score['tracks'] if t['id'] == 'reed')['synth']['oscillators'][0]['width']
        for score in (both, both['performance']['prepared']['authored'])
    ]
    assert widths == [REED['oscillators'][0]['width'], 0.42], widths
    review.review(
        plugins.resolve(q), work / 'p1_passage_review'
    )  # the authored score validates from its own kept patch

    # a script without a configuration keeps the kept patches of the song.json it wrote, at the same pin; a fresh one
    # writes none; with the configuration it writes them from the enabled version
    folder = work / 'p1_song'
    folder.mkdir(exist_ok=True)

    def script(config=None):
        song = Song('Kept', bars=4, tempo=100, config=config)
        song.section('a', 4, 'a section')
        song.project['style'] = 'test-pack:rag/stride'
        song.pin('test-pack', **snap.plugins['test-pack'].pin())
        song.part('reed', 'melody', engine='synth', synth={'preset': 'test-pack:reed', 'glide_ms': 30}).note(
            1, 1, 60, 1
        )
        return song

    script().save(folder / 'fresh.json')
    assert 'kept' not in json.loads((folder / 'fresh.json').read_text(encoding='utf-8'))['plugins']['test-pack']
    script(str(installed_config(S, 'reg'))).save(folder / 'song.json')
    first = json.loads((folder / 'song.json').read_text(encoding='utf-8'))['plugins']['test-pack']
    assert first['kept'] == {'synth_presets': {'reed': REED}}, first
    said = script().save(folder / 'song.json')[
        'warnings'
    ]  # its pins declared: the plugin is the next command's to read
    assert json.loads((folder / 'song.json').read_text(encoding='utf-8'))['plugins']['test-pack'] == first
    assert said == [], said
    # two songs saved at once in one process, each by a configuration of its own: each is written with the version and the
    # patches its own enables, and nothing is held for the process meanwhile, whether the other is at its patches or at
    # its validation (a song saved then took the other's version, its hash and its patches)
    from musiclib import builder

    for module, step in ((plugins, 'kept_for'), (builder, 'validate')):
        inside, saved, real = threading.Event(), threading.Event(), getattr(module, step)

        def waits(*given, inside=inside, saved=saved, real=real):
            if threading.current_thread() is not threading.main_thread():
                inside.set()
                saved.wait(60)
            return real(*given)

        at_once = [folder / f'{step}_{name}.json' for name in ('now', 'later')]
        other = threading.Thread(target=script(str(work / 'cfg_p1_v2.json')).save, args=(at_once[1],))
        setattr(module, step, waits)
        try:
            other.start()
            assert inside.wait(60), f'the other save never came to {step}'
            held = plugins.current()
            script(str(installed_config(S, 'reg'))).save(at_once[0])
        finally:
            saved.set()
            other.join()
            setattr(module, step, real)
        now, later = (json.loads(f.read_text(encoding='utf-8'))['plugins']['test-pack'] for f in at_once)
        assert now == first and held is None, (step, now['version'], held)
        width = later['kept']['synth_presets']['reed']['oscillators'][0]['width']
        assert (later['version'], width) == ('0.2.0', 0.5), (step, later)
    # export-midi and profile as with the pack (the profile of a piece whose style is missing, and its written MIDI)
    save_json(work / 'p1_reed.json', p)
    outs = {}
    for tag, extra in (('with', ['--config', str(installed_config(S, 'reg'))]), ('without', [])):
        for cmd, out in (('export-midi', f'p1_{tag}.mid'), ('profile', f'p1_{tag}_profile.json')):
            r = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS / 'studio.py'),
                    cmd,
                    str(work / 'p1_reed.json'),
                    '--output',
                    str(work / out),
                ]
                + extra,
                capture_output=True,
                text=True,
                env={k: v for k, v in os.environ.items() if k != 'MUSIC_SKILL_CONFIG'},
            )
            assert r.returncode == 0, (cmd, tag, r.stderr[-500:])
            outs[cmd, tag] = (work / out).read_bytes()
    assert outs['export-midi', 'with'] == outs['export-midi', 'without']
    assert outs['profile', 'with'] == outs['profile', 'without']
    # a pin without a reference builds the registry (a plugin's review use or functions are selected by it)
    save_json(work / 'p1_pins_only.json', {**example(), 'plugins': {'test-pack': snap.plugins['test-pack'].pin()}})
    found = studio.command_snapshot(
        Namespace(command='validate', project=work / 'p1_pins_only.json', config=installed_config(S, 'reg'))
    )
    assert found is not None and 'test-pack' in found.plugins
    return {'warned': 6, 'refused': 4, 'not_applied': len(unread), 'scores_kept': 2}


def core_alike_on_off_broken(S):
    work = S['work']
    from argparse import Namespace

    import studio
    from musiclib import render

    # start reads the plugins only where a part names a plugin's sound: the core's own, named by their engine, were taken
    # for one's (a piece of built-in sounds stopped at an installed plugin that could not be read)
    ours = [
        'synth:chip_pulse25',
        'surge:a_liv/basses/bonsai_808+swell',
        'drum_synth:808',
        'soundfont:vcsl:0:0',
        'flute',
    ]
    ours += ['sfizz:one', 'vst3:one', 'piano_salamander 0:0', 'warm pad 0:88']
    theirs = [
        'synth:pp:reed',
        'surge:pp:hat+swell',
        'sfizz:pp:bank',
        'soundfont:pp:bank:0:0',
        'plugin:pp:tone',
        'grand pp:bank',
    ]
    theirs += ['stand synth:piano 0:0', 'synth:piano 0:0', 'synth:piano']  # words for the bank of a plugin named synth
    read = lambda **said: studio.command_snapshot(Namespace(**said, config=str(installed_config(S, 'reg'))))
    start = lambda w: read(command='start', part=[f'x melody {w}'])
    assert [w for w in [*ours, *theirs] if start(w) is not None] == theirs
    heard = ['synth:chip_pulse25,surge:a_liv/basses/bonsai_808+swell', 'soundfont:vcsl:0:0, synth:pp:reed']
    assert [read(command='audition', sounds=w) is not None for w in heard] == [False, True]

    p = example()
    plain = validate(p)
    key = lambda: [render.synthesis_identity(p, Clock(p), t, {}, 'r') for t in p['tracks']]
    keys = key()
    snap = plugins.snapshot_for(installed_config(S, 'reg'))
    with plugins.activate(snap):
        assert validate(p) == plain and key() == keys
    broken_cfg = json.loads(installed_config(S, 'reg').read_text(encoding='utf-8'))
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
    for i, env in enumerate(({}, {'MUSIC_SKILL_CONFIG': str(installed_config(S, 'reg').resolve())})):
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


def start_style_and_names(S):
    work = S['work']
    from musiclib import audition

    cfg = installed_config(S, 'reg')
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
    no_config = {k: v for k, v in os.environ.items() if k != 'MUSIC_SKILL_CONFIG'}
    r = subprocess.run(
        [sys.executable, str(SCRIPTS / 'studio.py'), 'validate', str(folder / 'song.json')],
        capture_output=True,
        text=True,
        env=no_config,
    )
    # without the pack (0.18): the style read for its form, the part playing the patch start kept with the pin
    doc = json.loads(r.stdout)
    assert (
        r.returncode == 0
        and len(doc['warnings']) == 1
        and 'lead.synth.preset plays the patch kept' in doc['warnings'][0]
    ), (
        r.stdout,
        r.stderr,
    )
    bare = json.loads((folder / 'song.json').read_text(encoding='utf-8'))
    del bare['plugins']['test-pack']['kept']  # as 0.17 saved it: the part cannot sound without the pack
    save_json(work / 'start_pack_bare.json', bare)
    r = subprocess.run(
        [sys.executable, str(SCRIPTS / 'studio.py'), 'validate', str(work / 'start_pack_bare.json')],
        capture_output=True,
        text=True,
        env=no_config,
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


def expression_keys(S):
    rejects_with = S['rejects_with']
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


def code_runs_on_opt_in(S):
    rejects_with, work = S['rejects_with'], S['work']
    from musiclib import coderun

    base = fresh_config(S, 'base_code')
    h = home(S) / 'code'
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
    # not enabled, or not there: the line that enables it, or that installs it
    for name, words in (
        ('code-run', 'studio.py plugin enable code-run --code --config'),
        ('code-walk', 'code-walk is not installed in this configuration'),
    ):
        try:
            coderun.run(name, 'write', ['--output', str(work / 'job_off')], cfg_off)
            raise AssertionError(f'a command of {name} ran')
        except ValueError as e:
            assert words in str(e) and not (work / 'job_off').exists(), (name, e)
    # a command's options from its manifest, before it is enabled too; nothing runs or is made
    helped = coderun.run('code-run', 'write', ['--help', '--output', str(work / 'job_help')], cfg_off)
    assert (
        '--word <text>' in helped
        and 'Nothing was run' in helped
        and 'studio.py plugin enable code-run@0.1.0 --code --config <config> --output <new config>' in helped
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
    # nor where the configuration has it on without its opt-in (edited by hand): the line that enables it says its version
    data = json.loads(cfg.read_text(encoding='utf-8'))
    data['plugins']['installed']['code-run@0.1.0']['code_opt_in'] = False
    save_json(work / 'code_no_opt_in.json', data)
    try:
        coderun.run('code-run', 'write', ['--output', str(work / 'job_off')], work / 'code_no_opt_in.json')
        raise AssertionError('a command ran without its opt-in')
    except ValueError as e:
        assert 'plugin enable code-run@0.1.0 --code' in str(e) and not (work / 'job_off').exists(), e
    text = coderun.run(
        'code-run', 'write', ['--word', 'there', '--times', '3', '--output', str(work / 'job_write')], cfg
    )
    assert 'ok' in text and (work / 'job_write' / 'hello.txt').read_text(encoding='utf-8') == 'hello there 3.0', text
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
    assert 'ok' in coderun.run('code-run', 'write', ['--output', str(work / 'job_readded')], work / 'code_readded.json')
    job = json.loads((work / 'job_write' / 'job.json').read_text(encoding='utf-8'))
    # `args` as given, `values` as read
    assert job['job'] == 1 and job['args'] == ['--word', 'there', '--times', '3'] and job['python'] == sys.executable, (
        job
    )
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
    rejects_with(ValueError, lambda: coderun.run('code-run', 'badshape', ['--output', str(work / 'job_badshape')], cfg))
    rejects_with(ValueError, lambda: coderun.run('code-run', 'nofiles', ['--output', str(work / 'job_nofiles')], cfg))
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
        not sat('2.0rc1', '<2.0') and sat('1.9.9', '<2.0') and sat('2.1.2+cpu', '==2.1.2') and sat('2.1.2', '>=1.26,<3')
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
        studio + ['run', 'code-run', 'write', '--word', 'w', '--config', '~/code_on.json', '--output', '~/job_home'],
        capture_output=True,
        encoding='utf-8',
        env=env,
        cwd=str(cwd_jobs),
    )
    assert r.returncode == 0 and (fake / 'job_home' / 'hello.txt').is_file() and not (cwd_jobs / '~').exists(), r.stderr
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
        studio + ['install', 'surge_xt', '--runtime', '~/rt', '--config', '~/code_on.json', '--output', '~/with.json'],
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


def contract_says_what_it_wrote(S):
    work = S['work']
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
    assert all(r2['files'][n] for n in guaranteed) and all(r2['files'][f'stems/{t["id"]}.wav'] for t in v2['tracks']), (
        r2
    )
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


def sfizz_s3_fixture(S):
    """The fixture of regions (a key switch, a two-step sequence, a release region, each sample a tone of its own):
    its registration, and the synthesis MIDI's events; with a configuration naming the real sfizz_render, each
    note's tone read from the take."""
    work = S['work']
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
        (n['tick'], n['end_tick'], n['pitch']) for tr in midi.read_own(work / 's3.mid')['tracks'] for n in tr['notes']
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
        x = np.asarray(read_wav(work / f's3_cache_{tag}' / receipt['cache_key'] / 'raw.wav')[0], dtype=np.float64).mean(
            axis=1
        )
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


def sfizz_engine_with_a_stand_in(S):
    rejects_with, work = S['rejects_with'], S['work']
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
    assert any(q['id'] == 'outside_keys' and 'SFZ instrument' in q['text'] for q in reviewed['questions']), reviewed[
        'questions'
    ]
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
    # the receipt names the SFZ instrument played, whose credit goes with the music (it was named nowhere)
    assert {t: r['sfz_instrument'] for t, r in r1.items() if 'sfz_instrument' in r} == {'lead': 'tone'}, r1['lead']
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
    assert r.returncode == 2 and '--replace' in r.stderr and not (work / 'cfg_sfizz_refused.json').exists(), r.stderr
    r = subprocess.run(
        again + ['--replace', '--output', str(work / 'cfg_sfizz_replaced.json')], capture_output=True, text=True
    )
    assert r.returncode == 0 and 'Nothing plays it yet' not in r.stdout, r.stdout + r.stderr
    # an instrument registered where no player is configured: the command says so and doctor too, which still passes
    # (both had passed without a word, and the part was refused only once it was written)
    save_json(work / 'cfg_no_player.json', {k: v for k, v in cfg.items() if k not in ('sfizz', 'sfz_instruments')})
    bare = [str(work / 'cfg_no_player.json') if x == str(cfg_path) else x for x in again]
    r = subprocess.run(bare + ['--output', str(work / 'cfg_unplayed.json')], capture_output=True, text=True)
    assert r.returncode == 0 and f'Nothing plays it yet: {sfizz.NO_PLAYER}.' in r.stdout, r.stdout + r.stderr
    save_json(work / 'cfg_other_player.json', {**cfg, 'sfizz': {**cfg['sfizz'], 'sha256': '0' * 64}})
    save_json(work / 'cfg_unnamed_player.json', {**cfg, 'sfizz': {**cfg['sfizz'], 'version': '', 'license': ''}})
    good = 'its binary matches its configured SHA-256 | SFZ instruments registered: 3'
    other = f'sfizz_render at {prog} changed since it was configured: add-tool sfizz again to take it as it is'
    for path, line in (
        (cfg_path, f'sfizz | stand-in | MIT | {good}'),
        (work / 'cfg_unnamed_player.json', f'sfizz | {good}'),
        (work / 'cfg_unplayed.json', f'sfizz | cannot play: {sfizz.NO_PLAYER} | SFZ instruments registered: 1'),
        (work / 'cfg_other_player.json', f'sfizz | cannot play: {other} | SFZ instruments registered: 3'),
        (work / 'cfg_no_player.json', None),
    ):
        r = subprocess.run(studio + ['doctor', '--config', str(path)], capture_output=True, text=True)
        said = [x for x in r.stdout.splitlines() if x.startswith('sfizz')]
        assert r.returncode == 0 and said == ([line] if line else []), (said, r.stderr)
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


def sfz_samples_read_whole(S):
    """An sfizz part is played from a copy of its instrument that has the program read every sample before the first note,
    so that no note ends where a sample came too late: the copy byte for byte but for the main file's last line, one on
    the disk at a time, gone after the take and after a failed one, the instrument's folder as it was.  Where that
    cannot be, the part plays from the instrument's own files, which is said each time; a take whose copy failed is not
    kept.  Whether the samples are read whole is in the take's key and follows the machine's memory, not the mix."""
    import types
    from musiclib import files, sfizz, summary, render as renderer
    from musiclib.clean import clean
    from musiclib.audio import absolute_paths, audio_hash, load_config
    from musiclib.model import file_hash

    if not S.get('config'):
        raise AssertionError('needs a configuration')
    folder = S['work'] / 'sfz_whole'
    prog = make_stand_in(folder / 'program')
    again = '<region> sample=../Samples/tone.wav key=40\n'

    def library(name, file='race.sfz', head='', extra=''):
        root = make_sfz_library(folder / name, name=file, extra=extra)
        text = root / 'Programs' / file
        text.write_bytes(head.encode() + text.read_bytes())
        (root / 'Programs' / 'low.inc').write_text(again, encoding='utf-8')
        return root

    def registered(root, main='Programs/race.sfz'):
        return sfizz.register(root, main, 'CC0-1.0', 'selfcheck')

    # `#include` after a header, two on a line with no space before a name, and what stands after one
    inline = registered(
        library('inline', extra='<group> #include"low.inc" #include "low.inc" ' + again.replace('40', '36'))
    )
    assert set(inline['texts']) == {'Programs/race.sfz', 'Programs/group.inc', 'Programs/low.inc'}, inline['texts']
    assert inline['key_ranges'] == [[36, 36], [40, 40], [48, 72]], inline['key_ranges']
    two = library('two', extra=again.replace('tone', 'second'))
    shutil.copyfile(two / 'Samples' / 'tone.wav', two / 'Samples' / 'second.wav')
    two = registered(two)
    marked = library('marked', head='\ufeff// <control> default_path=../Old/\n')
    entries = {
        'plain': registered(
            library('plain', 'main.sfz'), 'Programs/main.sfz'
        ),  # played without the fault, however read
        'race': registered(library('race')),
        'marked': registered(marked, 'Programs/./race.sfz'),
        'inline': inline,
        # as 0.19 registered it: without the file its reader passed over
        'before': {**inline, 'texts': {k: v for k, v in inline['texts'].items() if not k.endswith('low.inc')}},
        'bare': {**inline, 'texts': {k: v for k, v in inline['texts'].items() if not k.endswith('group.inc')}},
        'two': {**two, 'samples': {k: v for k, v in two['samples'].items() if not k.endswith('second.wav')}},
        'asks': registered(library('asks', extra='<control> hint_ram_based=1\n')),
        'hidden': registered(library('hidden', head='\ufeff<control> hint_ram_based=1\n')),
        'older': registered(library('older')),
        **{k: registered(library(k, f'{k}.sfz'), f'Programs/{k}.sfz') for k in ('mute', 'home', 'nan', 'none')},
    }
    cfg = absolute_paths(
        json.loads(Path(S['config']).read_text(encoding='utf-8')), Path(S['config']).resolve().parent, S['config']
    )
    cfg['sfizz'] = {
        'path': str(prog),
        'sha256': file_hash(prog),
        'version': 'stand-in',
        'license': 'MIT',
        'source': 'x',
    }
    cfg['sfz_instruments'] = entries
    save_json(folder / 'cfg.json', cfg)
    # as if an earlier version had registered it, whose reader passed over what this one refuses
    with open(folder / 'older' / 'Programs' / 'race.sfz', 'a', encoding='utf-8') as f:
        f.write('<group> #include "gone.inc"\n')
    S['rejects'](lambda: registered(folder / 'older'))
    p = example()
    lead = next(t for t in p['tracks'] if t['id'] == 'lead')
    for k in ('program', 'bank'):
        lead.pop(k, None)
    lead.update(engine='sfizz')
    count = iter(range(99))

    def play(*names, memory=None, mix=None, again=None):
        q, out = copy.deepcopy(p), folder / (again or f'r{next(count)}')
        q['tracks'] = [
            {**copy.deepcopy(lead), 'id': f'lead_{i}', 'sfizz': {'instrument': name}} for i, name in enumerate(names)
        ]
        for t in q['tracks']:
            t['mix'].update(mix or {})
        save_json(folder / f'{out.name}.json', q)
        had = renderer.total_memory
        renderer.total_memory = (lambda: memory) if memory else had
        try:
            renderer.render(
                folder / f'{out.name}.json',
                out,
                folder / 'cfg.json',
                folder / 'cache',
                resume=again is not None,
                draft=True,
                quiet=('summary',),
            )
        finally:
            renderer.total_memory = had
        assert not list((out / 'logs').glob('*.sfizz_copy')), 'a copy was left'
        report = json.loads((out / 'report.json').read_text(encoding='utf-8'))
        rows = json.loads((out / 'stem_receipts.json').read_text(encoding='utf-8'))
        said = {r['track']: r['sfz_streamed'] for r in rows if 'sfz_streamed' in r}
        assert report.get('sfz_streamed', {}) == said and ('still reading' in summary.render(report, out)) == bool(said)
        return rows if len(names) > 1 else rows[0]

    loaded, clock, usage = load_config(folder / 'cfg.json'), Clock(p), shutil.disk_usage
    frames = round((clock.end + clock.tail) * 48000)

    def alone(name, whole=True, free=None):  # the take by itself: its samples, and why they were read as they played
        t = {**copy.deepcopy(lead), 'sfizz': {'instrument': name}}
        out, place = folder / name / 'entry' / 'raw.wav', folder / name / 'x.sfizz_copy'
        out.parent.mkdir(exist_ok=True)
        shutil.disk_usage = usage if free is None else lambda _: types.SimpleNamespace(free=free)
        try:
            why = sfizz.render({**p, 'tracks': [t]}, t, out, out.parent, loaded, frames, whole, place)
            return audio_hash(out), why
        finally:
            shutil.disk_usage = usage
            assert not place.exists(), 'a copy was left'

    stands = {f: f.read_bytes() for name in entries for f in (folder / name).rglob('*') if f.is_file()}
    right, cut = alone('plain')[0], alone('race', whole=False)[0]
    raced = play('race')
    assert right != cut and raced['raw_sha256'] == right, 'the ends of notes are missing, as where samples come late'
    assert 'sfz_streamed' not in raced
    # so little memory that the part would take over half of it: read as they play, said from the cache too, where a mix
    # with another filter finds the take; not said where the instrument asks to have them read whole
    for hit in (False, True):
        little = play('race', memory=1_000_000_000, mix={'highpass': 200} if hit else None)
        assert little['cache_hit'] == hit and 'GB of memory' in little['sfz_streamed'], little
        assert little['raw_sha256'] == cut and little['cache_key'] != raced['cache_key'], little
    # not sure whether it asks (a byte order mark, under which sfizz passes over the word; a text this reader refuses):
    # its samples are counted, the part is named, and it plays
    held = 2 * entries['asks']['samples']['Samples/tone.wav']['size']
    for name, sure in (('asks', True), ('hidden', False), ('older', False)):
        how = sfizz.reading(entries[name], 48000 * 30, 1_000_000_000)
        assert how == {**how, 'whole': False, 'bytes': held} and (how['why'] is None) == sure, (name, how)
    # a registration that lacks a file its text brings in: the program finds fewer regions in the copy
    for _ in range(2):
        before = play('before')
        assert not before['cache_hit'] and 'register it again' in before['sfz_streamed'], before
        assert '4 regions' in before['sfz_streamed'] and str(folder) not in before['sfz_streamed'], before

    # a render stopped as it copied: the journal has a file's new name, not yet that it was made, and the render's own it
    # is all the same, for --resume and for clean; a file of the user's there is kept, as anywhere in the folder
    def stopped(name, *made):
        half = folder / name / 'logs' / f'lead_0{sfizz.COPY}' / 'Samples' / '.tone.wav.0123456789ab.part'
        half.parent.mkdir(parents=True)
        with files.journaled(folder / name) as journal:
            for row in ({'t': files.relative(folder / name, half)}, *made):
                journal.append(row)
        half.write_bytes(b'')
        return half

    (stopped('r0').parent / 'mine.txt').write_text('mine', encoding='utf-8')
    S['rejects'](lambda: play('race', again='r0'))
    (folder / 'r0' / 'logs' / f'lead_0{sfizz.COPY}' / 'Samples' / 'mine.txt').unlink()
    assert play('race', again='r0')['raw_sha256'] == right
    # nor is a file the render's for its name alone where the journal says which file was made under it
    half = f'logs/lead_0{sfizz.COPY}/Samples/.tone.wav.0123456789ab.part'
    another = stopped('r0', {'c': half, 'i': 1})
    S['rejects'](lambda: play('race', again='r0'))
    another.unlink()
    another.parent.rmdir()
    another.parent.parent.rmdir()
    assert play('race', again='r0')['raw_sha256'] == right
    stopped('r0')
    clean(folder, [folder / 'r1'], remove=True)
    assert not (folder / 'r0').exists() and (folder / 'r1').exists(), 'clean left the copy'
    # what each copy holds, and that two parts have none at once
    (folder / 'program' / 'watch').touch()
    copying, loose = shutil.copyfileobj, []

    def unshown():
        """What lies in a folder with a journal that the journal does not show to be the render's own."""
        those = set()
        for journal in folder.rglob(files.JOURNAL):
            home, found = journal.parent, files.proofs(journal.parent)
            for f in files.tree(home):
                record = f.name in (files.JOURNAL, files.RECORD) or files.is_lock_file(f)
                half = sfizz.half_copied(files.relative(home, f), found)
                if not record and not half and not files.proven(home, f, found):
                    those.add(files.relative(folder, f))
        return those

    def watched(*args):
        """As a file of a copy is written: a render stopped now would leave what no journal shows, for --resume to refuse
        and clean to keep.  What is found is looked for again: the render's other part is at work meanwhile, and a file
        of its own that came after the journal was read is in the journal by the next look."""
        those, looks = unshown(), 0
        while those and looks < 100:
            time.sleep(0.05)
            those, looks = those & unshown(), looks + 1
        loose.extend(those)
        return copying(*args)

    shutil.copyfileobj = watched
    try:
        both = play('marked', 'inline')
        (folder / 'program' / 'watch').unlink()
        # where the cache's entry cannot be locked, the take is made in the render's own folder
        locked, renderer.entry_lock = renderer.entry_lock, lambda *a, **k: contextlib.nullcontext(False)
        try:
            assert play('race')['raw_sha256'] == right
        finally:
            renderer.entry_lock = locked
    finally:
        shutil.copyfileobj = copying
    assert not loose, f'files no journal shows to be the own of a render that copies: {sorted(set(loose))}'
    assert not list(folder.rglob('*sfizz_take*'))  # and what the program wrote goes once it is read
    assert {r['raw_sha256'] for r in both} == {right} and not any('sfz_streamed' in r for r in both), both
    seen = [json.loads(x) for x in (folder / 'program' / 'watched.jsonl').read_text(encoding='utf-8').splitlines()]
    assert len(seen) == 2 and all(x['copies'] == 1 and x['main'] == 'Programs/race.sfz' for x in seen), seen
    for name in ('marked', 'inline'):
        want = {
            rel: hashlib.sha256((folder / name / rel).read_bytes() + (sfizz.WHOLE if rel.endswith('race.sfz') else b''))
            for rel in (*entries[name]['texts'], *entries[name]['samples'])
        }
        assert {k: h.hexdigest() for k, h in want.items()} in [x['files'] for x in seen], (name, seen)
    # where it cannot be: no room, a program that counts no regions, one that does not play the copy; and a take refused
    full = alone('race', free=1000)
    assert full[0] == cut and 'GB free' in full[1], full
    assert 'how many regions' in alone('mute')[1] and 'did not play a copy' in alone('home')[1]
    # a file of opcodes missing: as many regions, but the program names the file; a sample: a region fewer, without a word
    (folder / 'bare').mkdir()
    for name, count in (('bare', '4 of its 4'), ('two', '1 of its 2')):
        lacks = alone(name)
        assert lacks[0] == cut and f'holds {count} regions' in lacks[1], (name, lacks)
    # what the samples hold in memory is counted by their kind, against half of the machine's
    kinds = {}
    for kind in ('wav', 'aiff', 'flac', 'ogg'):
        big = {**entries['race'], 'samples': {f'Samples/tone.{kind}': {'size': 2_000_000_000}}}
        kinds[kind] = [sfizz.reading(big, frames, n * 1_000_000_000)['whole'] for n in (8, 10, 24, 26, 100, 102)]
    assert kinds == {
        'wav': [False] + [True] * 5,
        'aiff': [False] + [True] * 5,
        'flac': [False] * 3 + [True] * 3,
        'ogg': [False] * 5 + [True],
    }, kinds
    S['rejects_with'](ValueError, lambda: alone('nan'))
    # a program that wrote nothing: the take of the count before it, of no notes, is not the part's
    try:
        alone('none')
    except ValueError as e:
        assert 'wrote no take' in str(e), e
    else:
        raise AssertionError('a take that no program wrote was kept')
    assert all(f.read_bytes() == b for f, b in stands.items()), "the instrument's folder was written to"
    return {'copies_seen': len(seen), 'said': little['sfz_streamed']}


def vst3_check_reads_pitch_and_bend_range(S):
    """vst3 check's pitch at three keys and its bend range, read on tones of known pitch; the probe that
    plays them; and review's questions from a profile that holds them."""
    work = S['work']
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
    assert v.octave_of(at, 6) == 'at pitch' and v.octave_of(over, 6) == 'over' and v.octave_of(under, 6) == 'under', (
        at,
        over,
        under,
    )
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
        bent[cut : cut + int((v.BEND_NOTE - v.BEND_AT) * rate)] = glide(freq(key) * 2 ** (st / 12), v.BEND_NOTE, rise)[
            cut : cut + int((v.BEND_NOTE - v.BEND_AT) * rate)
        ]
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
    assert key == max(53, min(80, own[len(own) // 2])) and all(kinds[k][0][2] == key for k in ('bend_up', 'bend_down'))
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


def vst3_host_limits_hangs_and_crashes(S):
    """The general host's time limit follows the job: a hung host is stopped at it and the
    plugin named; one that ends without its own message is named as a crash; its own message is said alone.  And an
    instrument's reported latency is taken out of what it plays (a stand-in plugin: the host's play())."""
    rejects_with, work = S['rejects_with'], S['work']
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


def vst3_host_compensates_reported_latency(S):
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


def trusted_install_offline(S):
    rejects_with, work = S['rejects_with'], S['work']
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
    base = fresh_config(S, 'base_trusted')
    rt = work / 'trusted_runtime'
    text = trusted.install('fake', rt, base, work / 'trusted_preview.json', items=items, system_key='windows-x86_64')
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
    with held_by_a_scanner() as refused:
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
    assert len(refused) == (1 if os.name == 'nt' else 0), refused  # the extracted folder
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


def fixes_of_review_p014g(S):
    """Regression cases, each one that runs without a plugin binary."""
    work = S['work']
    import numpy as np
    from musiclib import vst3, vst3check
    from musiclib.review import review

    # 1 and 2. a null always goes through, so an NRPN the host holds is cancelled; Reset All Controllers leaves the
    # selection null, and no byte is invented after it
    cc = lambda t, c, v, ch=0: [t, 0xB0 | ch, c, v]
    run = lambda ev: [
        list(bytes.fromhex(h)[1:])
        for h, _ in vst3.forwarded({'tracks': [{'events': ev}], 'tempos': [], 'division': 480}, lambda t, a, b: t / 10)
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
                return 'null' if family == 'rpn' and rpn == [127, 127] else (family, rpn if family == 'rpn' else nrpn)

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


def fixes_of_review_p014h(S):
    """Regression cases, each one that runs without a plugin binary or a render."""
    work = S['work']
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
    # A profile is taken only where every field of its identity is today's: the eleven named, each changed alone and each
    # left out (where today's is not empty) loses the profile, which is taken as measured.
    assert sorted(ident) == sorted(
        [
            'probe',
            'mode',
            'binary_sha256',
            'component',
            'state_sha256',
            'host_sha256',
            'rate',
            'buffer',
            'prime_seconds',
            'adapter_sha256',
            'pedalboard',
        ]
    ), sorted(ident)
    alone = {**cfg, 'vst3_profiles': str(work / 'p014h_identity')}
    taken = {**ident, 'silent_notes': [], 'performance': measured}
    at = work / 'p014h_identity' / vst3check.profile_name(binary, state, None)
    save_json(at, taken)
    assert vst3check.profile_of(alone, 'known', state, None) == taken
    for k in ident:
        for other in [{**taken, k: 'another'}] + (
            [{x: v for x, v in taken.items() if x != k}] if ident[k] is not None else []
        ):
            save_json(at, other)
            assert vst3check.profile_of(alone, 'known', state, None) is None, k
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
    assert set(both) == {vst3check.performance_key(digest, frames), vst3check.performance_key('e' * 64, frames)}, both
    assert vst3check.kept_performances(None, second) == {vst3check.performance_key('e' * 64, frames): second}
    assert vst3check.kept_performances({'performances': ['not a map']}, None) == {}
    # 3. a selection that is not the bend range, sent before Reset All Controllers, reaches the host in its place, a
    # single byte that changes it too
    cc = lambda t, c, v, ch=0: [t, 0xB0 | ch, c, v]
    run = lambda ev: [
        list(bytes.fromhex(h)[1:])
        for h, _ in vst3.forwarded({'tracks': [{'events': ev}], 'tempos': [], 'division': 480}, lambda t, a, b: t / 10)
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


def fixes_of_walkthrough_014b(S):
    """Cases from following the documents step by step, those that run without a plugin binary (the nearest step on a real plugin is
    in vst3_instrument_through_the_general_host, the builder-form chain line in vst3_effects_on_a_part_chain)."""
    work = S['work']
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
    plugins.snapshot_for, instruments.banks = (lambda path: Snap()), (lambda config_file, names=(): {})
    try:
        instruments.search(cfg, ['night_pad'])
        raise AssertionError('a word no bank has was found')
    except ValueError as e:
        assert "'night-keys:night_pad' is a synth preset of an enabled plugin" in str(e) and 'did you mean' not in str(
            e
        ), e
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
    # the documents: the nearest step, the effect's slot, where the profiles go, where the render's other files are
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
    assert "the part's `mix.vst3_fx`" in skill_md and '(references/setup.md#measuring-a-sound-vst3-check)' in skill_md
    assert 'give `review` and `round` the same `--profiles`' in setup_md
    assert (
        'described below' not in outputs_md
        and '`vst3_fx` (a part with `mix.vst3_fx`' in outputs_md
        and '`perceptual_quality`' in outputs_md
    )
    return {'cases': 6}


def fixes_of_walkthrough_014c(S):
    """More cases from following the documents step by step, those that run without a plugin binary; the report's
    plugins by hash, the stale check and doctor's count are in the configured VST3 checks."""
    work = S['work']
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
    instruments.banks = lambda config_file, names=(): {}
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
        'profile_r2.json --config <config.json>' in skill_md and 'profile_r2.json --config <config.json>' in commands_md
    )
    assert 'these two only where they name a part' in outputs_md and 'in a draft only, what it leaves out' in outputs_md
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


def fixes_of_walkthrough_014d(S):
    """Further cases from following the documents step by step, those that run without a plugin
    binary; the slot that holds another plugin is in vst3_effects_on_a_part_chain, review's three named patches in
    review_asks_about_loops_returns_arrivals_and_blocks."""
    work = S['work']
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
    # start names the setup and the check a vst3 part needs before the first render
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
            f'--config "{cfg}" before the first render'
        )
        in r.stdout
    ), (r.stdout, r.stderr)
    assert '<name>' not in r.stdout and '<id>' not in r.stdout and 'pad: set its sound' not in r.stdout, r.stdout
    # excerpt.py and selfcheck.py answer --help with an example, as every command does
    for script in ('excerpt.py', 'selfcheck.py'):
        r = subprocess.run([sys.executable, str(SCRIPTS / script), '--help'], capture_output=True, text=True, env=env)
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


def fixes_of_review_p014i(S):
    """Regression cases that run without a plugin binary (the scoping cases are in
    vst3_check_reads_pitch_and_bend_range)."""
    import numpy as np
    from musiclib import sfizz, vst3

    # 5. a selection written again before its data: the known one before it goes first, in its place
    cc = lambda t, c, v, ch=0: [t, 0xB0 | ch, c, v]
    run = lambda ev: [
        list(bytes.fromhex(h)[1:])
        for h, _ in vst3.forwarded({'tracks': [{'events': ev}], 'tempos': [], 'division': 480}, lambda t, a, b: t / 10)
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


def fixes_of_review_p014f(S):
    """Regression cases, each one that runs without a plugin binary or a render."""
    work = S['work']
    from musiclib import perform, vst3, vst3check
    from musiclib.review import review

    # 5 and 6. data reaches the parameter the file selects: a cancelled selection leaves none; a changed low byte with
    # the high byte of a left-out bend selection addresses fine tuning
    cc = lambda t, c, v, ch=0: [t, 0xB0 | ch, c, v]
    run = lambda ev: [
        list(bytes.fromhex(h)[1:])
        for h, _ in vst3.forwarded({'tracks': [{'events': ev}], 'tempos': [], 'division': 480}, lambda t, a, b: t / 10)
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
    t['notes'] = [{'id': 'piano_x', 'on': 0, 'duration': 1.0 / (clock.seconds(1.0) - clock.seconds(0.0)), 'pitch': 60}]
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


def fixes_of_review_p014e(S):
    """Regression cases, each one that runs without a plugin binary."""
    work = S['work']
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
        for h, _ in vst3.forwarded({'tracks': [{'events': ev}], 'tempos': [], 'division': 480}, lambda t, a, b: t / 10)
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
        '#include "group.inc"\n<region> sample=../Samples/tone.wav key=60 end=-1\n<region> sample=*silence key=61\n'
        '<region> sample=../Samples/tone.wav key=72\n<region> sample=*sine key=74\n',
        encoding='utf-8',
    )
    entry = sfizz.register(lib, 'Programs/main.sfz', 'CC0-1.0', 'selfcheck')
    # (the player's own sounds are no files; its silence plays no key)
    assert entry['keys'] == [72, 74] and entry['key_ranges'] == [[72, 72], [74, 74]], entry
    assert [Path(name).name for name in entry['samples']] == ['tone.wav'], entry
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
    shown = pluginstall.add(str(lone), work / 'p014e_cfg.json', work / 'p014e_out.json', home(S) / 'p014e')
    assert 'https://github.com/example/pack' in shown, shown
    pluginstall.add(str(lone), work / 'p014e_cfg.json', work / 'p014e_out.json', home(S) / 'p014e', yes=True)
    receipt = json.loads((home(S) / 'p014e' / '.receipts' / f'{key_name}.json').read_text(encoding='utf-8'))
    assert (receipt['source'], receipt['commit'], receipt['archive_sha256']) == (
        rec['source'],
        rec['commit'],
        rec['archive_sha256'],
    ), receipt
    return {'cases': 7}


def fixes_of_review_p014d(S):
    """Regression cases, each one that runs without a plugin binary."""
    rejects_with, work = S['rejects_with'], S['work']
    key_name = 'test-pack' + '@' + '0.1.0'  # a receipt's name, built so that no line reads as an address
    from musiclib import compare, contract, coderun, sfizz, vst3

    # 3. (a note under controllers changed while it sounds: review reads the part's own measured performance)
    # 4. an NRPN after the bend range keeps its data; a note between a bend transaction's selectors lets none leak
    cc = lambda t, c, v, ch=0: [t, 0xB0 | ch, c, v]
    run = lambda ev: [
        list(bytes.fromhex(h)[1:])
        for h, _ in vst3.forwarded({'tracks': [{'events': ev}], 'tempos': [], 'division': 480}, lambda t, a, b: t / 10)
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
        base = fresh_config(S, 'base_p014d')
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
    assert coderun.package_satisfies('2.0-1', '==2.0') is False and coderun.package_satisfies('1!2.0', '>=2.0') is True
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
    listed = compare._files({'folder': odd, 'project': example(), 'report': {'outputs': {'stems/piano.wav': False}}})
    assert 'piano' not in listed['stems'], listed['stems']
    # can wait, done: channel selectors make a library's coverage uncertain; a region whose sample ends at -1 covers nothing
    assert sfizz.has_control({'not_used': {'opcodes': {'lochan': 1}}})
    # (-1 however it is written), nor does one of key=-1; one from lokey=-1 plays from the lowest key there is, and one
    # that names no key plays them all
    for none in ('-1', '-01', '-001'):
        silent = [{'lokey': 60, 'hikey': 60, 'end': none}, {'lokey': none, 'hikey': none}]
        assert sfizz.key_runs([*silent, {'lokey': 72, 'hikey': 72}]) == [[72, 72]], none
        assert sfizz.key_runs([{'lokey': none, 'hikey': '10'}]) == [[0, 10]], none
    assert sfizz.key_runs([{}]) == [[0, 127]]
    # nor one a controller starts in the key's place (a pedal's noise made a one-key instrument play every key), with -1
    # for none; where the reading ignores such a word the keys are uncertain
    for op in ('start_locc64', 'start_hicc64', 'on_locc64', 'on_hicc64'):
        assert sfizz.key_runs([{op: '64'}, {'lokey': 60, 'hikey': 60}]) == [[60, 60]], op
        assert sfizz.key_runs([{op: '-1', 'lokey': 60, 'hikey': 60}]) == [[60, 60]], op
        assert sfizz.has_control({'not_used': {'opcodes': {op: 1}}}), op
    return {'cases': 9}


def fixes_of_review_p014c(S):
    """Regression cases, each one that runs without a plugin binary."""
    rejects_with, work = S['rejects_with'], S['work']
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
        for h, _ in vst3.forwarded({'tracks': [{'events': ev}], 'tempos': [], 'division': 480}, lambda t, a, b: t / 10)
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
    base = fresh_config(S, 'base_p014c')
    h = home(S) / 'p014c'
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
        pluginstall.add(str(needing('dep-top', 'dep-mid')), work / 'p014c_n3.json', work / 'p014c_n4.json', h, yes=True)
        raise AssertionError('a plugin over an unusable dependency was added')
    except ValueError as e:
        assert 'not usable' in str(e) and not (work / 'p014c_n4.json').exists(), e
    # 14. the same version from another source, into a fresh folder: refused by the configuration's own record
    pluginstall.add(str(src), base, work / 'p014c_p1.json', h, yes=True)
    twin = work / 'p014c_twin'
    shutil.copytree(src, twin)
    try:
        pluginstall.add(str(twin), work / 'p014c_p1.json', work / 'p014c_p2.json', home(S) / 'p014c_other', yes=True)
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


def fixes_of_review_p014a(S):
    rejects_with, work = S['rejects_with'], S['work']
    import shutil
    from musiclib import analysis, effectscatalog, surge
    from musiclib.builder import Song

    base = fresh_config(S, 'base_p014a')
    h = home(S) / 'p014a'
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
        ) == ("references/schema.md (a part's level, pan, EQ and sends) and references/schema-mix.md (a part's mix)"), (
            text
        )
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
            pages = (
                "references/schema.md (a part's level, pan, EQ and sends) and references/schema-mix.md (a part's mix)"
            )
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
        plugins.unresolved(read) == [] and next(x for x in read['tracks'] if x['id'] == 'reed')['synth']['mono'] is True
    )

    # its Surge parts by the measured rows it kept, no plugin and no configuration given (they were dropped, and analyze
    # gave no clarity and no early decay): two entries of one file stay two sounds; a row that is not one is not read
    row = {'sha256': 'ab' * 32, 'role': 'lead', 'transpose': -12, 'fallback': 'supersaw_lead', 'measured': {}}
    row.update(flags=[], wheel=[], macros={})
    q = {**p, 'tracks': [t for t in p['tracks'] if t['id'] != 'reed']}
    for i in ('sky', 'sea'):
        q['tracks'].append({**copy.deepcopy(t), 'id': i, 'engine': 'surge', 'surge': {'preset': f'test-pack:{i}'}})
        del q['tracks'][-1]['synth']
    rd2 = work / 'p014a_render_surge'
    kept_as = lambda r: {
        'version': 1,
        'parts': {i: {'preset': f'test-pack:{i}', 'surge': r, 'source': 'plugin'} for i in ('sky', 'sea')},
    }
    save_json(rd2 / plugins.PLAYED_PATCHES, kept_as(row))
    read = plugins.resolve_for_reading(q, rd2, strip=False)
    tokens = {x['id']: x['surge']['preset'] for x in read['tracks'] if x['engine'] == 'surge'}
    assert plugins.unresolved(read) == [] and len(set(tokens.values())) == 2, tokens
    for i, token in tokens.items():
        played = surge.entry(token)
        assert surge.called(token) == f'test-pack:{i}' and played['transpose'] == -12, (i, played)
        assert played['fallback'] == 'supersaw_lead', played
    for damaged in (
        *({**row, k: v} for k, v in (('sha256', 'x'), ('sha256', 7), ('role', ['lead']), ('role', 'none'))),
        *({**row, k: v} for k, v in (('transpose', 'up'), ('transpose', True), ('transpose', 400), ('measured', [1]))),
        *({**row, k: v} for k, v in (('fallback', {}), ('fallback', 'nothing'), ('flags', 5), ('macros', []))),
        'no row',
        None,
    ):
        save_json(rd2 / plugins.PLAYED_PATCHES, kept_as(damaged))
        read = plugins.resolve_for_reading(q, rd2, strip=False)
        assert plugins.unresolved(read) == ['sky', 'sea'], damaged
        plugins.resolve_for_reading(q, rd2)  # a drawing of it needs none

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
        # 0.18: the version the render played is the one its report.plugins names (P1 reads another version in the
        # pinned one's place): the enabled version's reference where it played, none where no version played
        played = {'test-pack': {'enabled': snap3.plugins['test-pack'].pin(), 'pinned': q2['plugins']['test-pack']}}
        assert analysis.published_genre(q2, played)['slope'] == -0.9
        assert (
            analysis.published_genre(q2, {'test-pack': {'enabled': None, 'pinned': q2['plugins']['test-pack']}}) is None
        )
        assert analysis.published_genre(q, {'test-pack': {'enabled': q2['plugins']['test-pack']}}) is None
        # a row marked unavailable names the version enabled at the render, which could not be used there and played
        # nothing: no reference, though that version is usable and the same now (a dependency disabled at the render
        # and enabled again gave the render the genre); the full analyze in
        # plugin_piece_renders_alike_without_its_plugin
        why = 'test-pack@0.1.0 cannot be used: it needs the plugin dep-pack >=0.1.0 (needs)'
        here = snap3.plugins['test-pack'].pin()
        assert analysis.published_genre(q, {'test-pack': {'enabled': here, 'unavailable': why}}) is None
        assert analysis.published_genre(q, {'test-pack': {'enabled': here, 'pinned': here, 'unavailable': why}}) is None
        assert analysis.published_genre(q, {'test-pack': {'enabled': here}})['slope'] == -0.9
    # 7. a script's save with a configuration that enables nothing: its style alone names the pack, so it is saved with
    # a warning (0.18; a real part, as a project has one); a part playing the pack's preset with no kept patch fails
    # before song.json is written
    song = Song('No pack', bars=4, tempo=100, config=str(base))
    song.section('a', 4, 'a section')
    song.project['style'] = 'test-pack:rag/stride'
    song.pin('test-pack', **snap3.plugins['test-pack'].pin())
    song.part('keys', 'harmony', engine='synth', synth={'preset': 'pwm_strings'}).note(1, 1, 60, 1)
    said = song.save(work / 'p014a_song.json')['warnings']
    assert len(said) == 1 and 'does not enable' in said[0], said
    song.part('lead', 'melody', engine='synth', synth={'preset': 'test-pack:reed'}).note(1, 1, 64, 1)
    rejects_with(plugins.PluginProblem, lambda: song.save(work / 'p014a_song_2.json'))
    assert not (work / 'p014a_song_2.json').exists()
    # 9. the same version from another source is another pin: refused before anything is published
    copy_src = work / 'p014a_src_copy'
    if not copy_src.exists():
        shutil.copytree(src, copy_src)
    h3 = home(S) / 'p014a_b'
    pluginstall.add(str(src), base, work / 'p014a_b1.json', h3, yes=True)
    rejects_with(ValueError, lambda: pluginstall.add(str(copy_src), base, work / 'p014a_b2.json', h3, yes=True))
    assert not (work / 'p014a_b2.json').exists()
    return {'cases': 9}


def plugin_cases_through_the_cli(S):
    # The entry points run as an agent runs them, with a renderer configuration (they had been run
    # only by hand): excerpt.py on a pack-style project, and an audition that names a pack's preset only on its command line
    work = S['work']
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
                str(home(S) / 'cli'),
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


def piece_renders_without_its_plugin(S):
    """A piece played with its pack, then without it (the part playing the patch kept with its pin), renders the same
    master from the same takes; with a later version enabled it plays that version's patch, and report.json's `plugins`
    says what each render played; a round without the pack keeps, in its review, the warning of the project as written.
    `studio.py analyze` takes a pack's genre reference only for a render the pack played: none for one made while the pack
    could not be used, also once it can again."""
    work = S['work']
    if not S.get('config'):
        raise AssertionError('needs a configuration')
    from musiclib import audio
    from musiclib.builder import Song

    env = {k: v for k, v in os.environ.items() if k != 'MUSIC_SKILL_CONFIG'}

    def configured(tag, **pack):
        out = work / f'kept_cfg_{tag}.json'
        if not out.exists():
            src = make_pack(work / f'kept_pack_{tag}', **pack)
            pluginstall.add(str(src), S['config'], out, home(S) / f'kept_{tag}', yes=True)
        return out

    def wider(data):
        d = json.loads(data['synth_presets.json'])
        d['entries'][0]['entry']['patch']['oscillators'][0]['width'] = 0.5
        data['synth_presets.json'] = json.dumps(d).encode()

    cfg1, cfg2 = configured('v1'), configured('v2', version='0.2.0', tweak=wider)
    song_path = work / 'kept_piece' / 'song.json'
    song_path.parent.mkdir(exist_ok=True)
    song = Song('Kept Patch', bars=2, tempo=100, config=str(cfg1))
    song.section('a', 2, 'a section')
    song.project['style'] = 'test-pack:rag/stride'
    song.pin('test-pack', **plugins.snapshot_for(cfg1).plugins['test-pack'].pin())
    lead = song.part('lead', 'melody', engine='synth', synth={'preset': 'test-pack:reed', 'glide_ms': 30})
    for i, pitch in enumerate((60, 62, 64, 67)):
        lead.note(1 + i // 2, 1 + 2 * (i % 2), pitch, 2)
    song.save(song_path)
    cache = work / 'kept_cache'
    reports = {}
    for tag, cfg in (('with', cfg1), ('without', S['config']), ('later', cfg2)):
        out = work / f'kept_render_{tag}'
        if not out.exists():
            r = subprocess.run(
                [sys.executable, str(SCRIPTS / 'studio.py'), 'render', str(song_path), '--output', str(out)]
                + ['--config', str(cfg), '--cache', str(cache), '--draft'],
                capture_output=True,
                text=True,
                env=env,
            )
            assert r.returncode == 0, r.stderr[-800:]
            line = {'without': 'test-pack 0.1.0 was not read', 'later': 'test-pack 0.2.0 was read in place of 0.1.0'}
            said = [x for x in r.stdout.splitlines() if x.startswith('Plugins the project records: ')]
            assert len(said) == (tag != 'with') and line.get(tag, '') in ''.join(said), (tag, said)
        reports[tag] = json.loads((out / 'report.json').read_text(encoding='utf-8'))
    master = lambda tag: audio.read_wav(work / f'kept_render_{tag}' / 'master.wav')[0]
    alike = lambda a, b: a.shape == b.shape and bool((a == b).all())
    assert alike(master('with'), master('without')), 'the kept patch played other samples'
    assert reports['without']['cache_hits'] >= 1  # the same take, from the cache
    assert not alike(master('with'), master('later')), 'the later version played the earlier patch'
    pin1 = plugins.snapshot_for(cfg1).plugins['test-pack'].pin()
    assert reports['with']['plugins'] == {'test-pack': {'enabled': pin1}}, reports['with'].get('plugins')
    got = reports['without']['plugins']['test-pack']
    assert got['enabled'] is None and got['kept_patches'] == ['lead'] and got['pinned'] == pin1, got
    got = reports['later']['plugins']['test-pack']
    assert got['enabled']['version'] == '0.2.0' and got['pinned'] == pin1 and 'kept_patches' not in got, got
    said = reports['later']['validation']['warnings']
    assert len(said) == 1 and 'enables 0.2.0' in said[0], said
    played = json.loads((work / 'kept_render_without' / plugins.PLAYED_PATCHES).read_text(encoding='utf-8'))
    assert played['parts']['lead']['source'] == 'kept', played
    # a round without the pack: its review keeps the warning of the project as written (the copy it reviews has the
    # preset resolved and names the pack by its style alone; a round that did not hand the warnings on passed)
    rounded = work / 'kept_round_without'
    if not rounded.exists():
        r = subprocess.run(
            [sys.executable, str(SCRIPTS / 'studio.py'), 'round', str(song_path), '--output', str(rounded)]
            + ['--config', str(S['config']), '--cache', str(cache)],
            capture_output=True,
            text=True,
            env=env,
        )
        assert r.returncode == 0, r.stderr[-800:]
    said = json.loads((rounded / 'review' / 'score_review.json').read_text(encoding='utf-8'))['validation']['warnings']
    assert any('lead.synth.preset plays the patch kept with the pin' in w for w in said), said

    # A render made while the pack was enabled but could not be used (a plugin it needs disabled) played none of it:
    # `studio.py analyze` gives it no genre from the pack, also read once that plugin is enabled again, when the pack is
    # usable and the very version pinned; a render made with the pack usable takes its reference (analyze read
    # report.plugins' `enabled` and passed over its `unavailable`).  Through the whole command, so
    # that analyze's own reading of the report is held too (handing published_genre no report kept the genre).
    def mixed(data):
        d = json.loads(data['styles.json'])
        d['families'][0]['entry']['published_mix'] = {'genre': 'pop', 'slope': -0.9, 'source': 'a test source'}
        data['styles.json'] = json.dumps(d).encode()

    on, off = work / 'genre_cfg_on.json', work / 'genre_cfg_off.json'
    if not off.exists():
        pluginstall.add(
            str(make_pack(work / 'genre_pack_dep', name='dep-pack')),
            S['config'],
            work / 'genre_cfg_dep.json',
            home(S) / 'genre_dep',
            yes=True,
        )
        mix = make_pack(work / 'genre_pack_mix', tweak=mixed)
        m = json.loads((mix / plugins.MANIFEST).read_text(encoding='utf-8'))
        m['needs']['plugins'] = {'dep-pack': '>=0.1.0'}
        (mix / plugins.MANIFEST).write_text(json.dumps(m, indent=1), encoding='utf-8')
        pluginstall.add(str(mix), work / 'genre_cfg_dep.json', on, home(S) / 'genre_mix', yes=True)
        pluginstall.disable('dep-pack', on, off)
    assert not plugins.snapshot_for(on).plugins['test-pack'].problems
    assert plugins.snapshot_for(off).plugins['test-pack'].problems, 'the pack stayed usable without its dependency'
    genre_song = work / 'genre_piece' / 'song.json'
    genre_song.parent.mkdir(exist_ok=True)
    g = Song('Genre Played', bars=2, tempo=100, config=str(on))
    g.section('a', 2, 'a section')
    g.project['style'] = 'test-pack:rag/stride'
    g.pin('test-pack', **plugins.snapshot_for(on).plugins['test-pack'].pin())
    keys = g.part('keys', 'harmony', engine='synth', synth={'preset': 'pwm_strings'})
    for i, pitch in enumerate((60, 64, 67, 72)):
        keys.note(1 + i // 2, 1 + 2 * (i % 2), pitch, 2)
    g.save(genre_song)
    genres = {}
    for tag, cfg in (('usable', on), ('unusable', off)):
        out = work / f'genre_render_{tag}'
        if not out.exists():
            r = subprocess.run(
                [sys.executable, str(SCRIPTS / 'studio.py'), 'render', str(genre_song), '--output', str(out)]
                + ['--config', str(cfg), '--cache', str(cache), '--draft'],
                capture_output=True,
                text=True,
                env=env,
            )
            assert r.returncode == 0, r.stderr[-800:]
        row = json.loads((out / 'report.json').read_text(encoding='utf-8'))['plugins']['test-pack']
        assert ('unavailable' in row) == (tag == 'unusable') and row['enabled'] is not None, row
        n = 0
        while (work / f'genre_analysis_{tag}_{n}.json').exists():
            n += 1
        measured = work / f'genre_analysis_{tag}_{n}.json'
        r = subprocess.run(
            [sys.executable, str(SCRIPTS / 'studio.py'), 'analyze', str(out), '--output', str(measured)]
            + ['--config', str(on)],  # the dependency enabled again: the pack usable, at the version pinned
            capture_output=True,
            text=True,
            env=env,
        )
        assert r.returncode == 0, r.stderr[-800:]
        genres[tag] = json.loads(measured.read_text(encoding='utf-8'))['published_genre']
    assert genres['usable'] is not None and (genres['usable']['genre'], genres['usable']['slope']) == ('pop', -0.9), (
        genres
    )
    assert genres['unusable'] is None, ('a render the pack did not play was given its genre', genres)

    # a render made with another version enabled than the one pinned (read in its place) takes the reference of the
    # version it played, the enabled one (one that preferred the pin lost a 0.1.0 project's reference played at 0.2.0)
    def mixed_later(data):
        d = json.loads(data['styles.json'])
        d['families'][0]['entry']['published_mix'] = {'genre': 'pop', 'slope': -0.91, 'source': 'a test source'}
        data['styles.json'] = json.dumps(d).encode()

    later = work / 'genre_cfg_later.json'
    if not later.exists():
        src = make_pack(work / 'genre_pack_later', version='0.2.0', tweak=mixed_later)
        pluginstall.add(str(src), S['config'], later, home(S) / 'genre_later', yes=True)
    out = work / 'genre_render_later'
    if not out.exists():
        r = subprocess.run(
            [sys.executable, str(SCRIPTS / 'studio.py'), 'render', str(genre_song), '--output', str(out)]
            + ['--config', str(later), '--cache', str(cache), '--draft'],
            capture_output=True,
            text=True,
            env=env,
        )
        assert r.returncode == 0, r.stderr[-800:]
    row = json.loads((out / 'report.json').read_text(encoding='utf-8'))['plugins']['test-pack']
    assert row['enabled']['version'] == '0.2.0' and row['pinned']['version'] == '0.1.0', row
    n = 0
    while (work / f'genre_analysis_later_{n}.json').exists():
        n += 1
    measured = work / f'genre_analysis_later_{n}.json'
    r = subprocess.run(
        [sys.executable, str(SCRIPTS / 'studio.py'), 'analyze', str(out), '--output', str(measured)]
        + ['--config', str(later)],
        capture_output=True,
        text=True,
        env=env,
    )
    assert r.returncode == 0, r.stderr[-800:]
    got = json.loads(measured.read_text(encoding='utf-8'))['published_genre']
    assert got is not None and (got['genre'], got['slope']) == ('pop', -0.91), ('not the version played', got)
    return {'renders': 6, 'same_master_without_the_pack': True, 'genre_only_where_the_pack_played': True}


TONE_ENTRY = b"""import json, os, struct, sys, time
import numpy as np
job = json.load(open(sys.argv[1], encoding='utf-8'))
out = job['output']
def done(status, names, message=''):
    with open(os.path.join(out, 'result.json'), 'w', encoding='utf-8') as f:
        json.dump({'result': 1, 'status': status, 'files': names, 'message': message}, f)
def write_wav(path, x, rate):
    raw = np.ascontiguousarray(x, dtype='<f4').tobytes()
    fmt = struct.pack('<HHIIHH', 3, 2, rate, rate * 8, 8, 32)
    with open(path, 'wb') as f:
        f.write(b'RIFF' + struct.pack('<I', 36 + len(raw)) + b'WAVEfmt ' + struct.pack('<I', 16) + fmt + b'data' + struct.pack('<I', len(raw)) + raw)
def read_wav(path):
    data = open(path, 'rb').read()
    pos = 12
    while pos + 8 <= len(data):
        tag, size = data[pos:pos + 4], struct.unpack('<I', data[pos + 4:pos + 8])[0]
        if tag == b'data':
            return np.frombuffer(data[pos + 8:pos + 8 + size], dtype='<f4').reshape(-1, 2).astype(np.float64)
        pos += 8 + size + (size & 1)
    raise SystemExit('no data chunk')
s = job['settings']
mode = s.get('mode', 'ok')
print(f"{job['kind']} {job['engine']}: {mode}", flush=True)
if s.get('pidfile'):
    with open(s['pidfile'], 'w', encoding='utf-8') as f:
        f.write(str(os.getpid()))
if mode == 'crash':
    time.sleep(float(s.get('seconds', 0)))
    raise SystemExit('a crash on purpose')
if mode == 'overrun':
    time.sleep(120)
if mode == 'slow':
    time.sleep(float(s.get('seconds', 20)))
rate, frames = job['rate'], job['frames']
if job['kind'] == 'instrument':
    x = np.zeros((frames, 2))
    bright = float(s.get('brightness', 0.0))
    for n in job['notes']:
        a, b = int(n['on'] * rate), min(frames, int(n['off'] * rate) + int(0.05 * rate))
        if a >= frames:
            continue
        t = np.arange(b - a) / rate
        f = 440.0 * 2 ** ((n['pitch'] - 69) / 12)
        env = np.minimum(1, t / 0.01) * np.exp(-2 * t)
        tone = (np.sin(2 * np.pi * f * t) + bright * np.sin(4 * np.pi * f * t)) * env * n['velocity'] / 127 * 0.2
        x[a:b, 0] += tone
        x[a:b, 1] += tone
    if mode in ('silent', 'faint', 'soft', 'scaled'):
        x *= {'silent': 0, 'faint': 5e-4, 'soft': 3e-3, 'scaled': 32768}[mode]
    if mode == 'short':
        x = x[:-1]
    if mode == 'nan':
        x[100, 0] = np.nan
    if mode == 'varying':
        x += np.random.default_rng().normal(0, 1e-5, x.shape)
    write_wav(os.path.join(out, job['take']), x, rate)
    done('ok', [job['take']])
else:
    x = read_wav(os.path.join(out, job['input']))
    amount = float(s.get('amount', 0.5))
    soft = np.stack([np.convolve(x[:, c], np.ones(16) / 16, mode='same') for c in range(2)], axis=1)
    y = (1 - amount) * x + amount * soft
    if mode == 'silent':
        y[:] = 0
    if mode == 'short':
        y = y[:-1]
    if mode == 'varying':
        y += np.random.default_rng().normal(0, 1e-5, y.shape)
    write_wav(os.path.join(out, job['take']), y, rate)
    done('ok', [job['take']])
"""


def make_tone_pack(folder, name='tone-pack', version='0.1.0', timeout_s=60):
    """A plugin that runs code with an instrument (`tone`: a sine and its octave, keys 24 to 108) and an effect
    (`soften`: a moving average mixed in), NumPy only; settings `mode` make it crash, overrun, return a take one frame
    short or with a sample that is not finite, vary, or sleep."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / 'plugin_entry.py').write_bytes(TONE_ENTRY)
    manifest = {
        'interface': 1,
        'name': name,
        'version': version,
        'author': 'selfcheck',
        'license': 'MIT',
        'runs_code': True,
        'entry': 'plugin_entry.py',
        'python_needs': {'numpy': '>=1.20'},
        'timeout_s': timeout_s,
        'provides': {
            'engines': {
                'tone': {
                    'kind': 'instrument',
                    'help': 'a sine and its octave',
                    'settings': {'brightness': 'number', 'mode': 'text', 'seconds': 'number', 'pidfile': 'text'},
                    'range': [24, 108],
                },
                'soften': {
                    'kind': 'effect',
                    'help': 'a moving average mixed in',
                    'settings': {'amount': 'number', 'mode': 'text'},
                },
            }
        },
        'files': {'plugin_entry.py': _sha(TONE_ENTRY)},
    }
    (folder / plugins.MANIFEST).write_text(json.dumps(manifest, indent=1), encoding='utf-8')
    return folder


def _tone_config(S, tag, version='0.1.0', timeout_s=60, code=True):
    """The real configuration with tone-pack added (and enabled with --code unless `code` is false)."""
    work = S['work']
    out = work / f'tone_cfg_{tag}.json'
    if not out.exists():
        src = make_tone_pack(work / f'tone_src_{tag}', version=version, timeout_s=timeout_s)
        added = work / f'tone_cfg_{tag}_added.json'
        pluginstall.add(str(src), S['config'], added, home(S) / f'tone_{tag}', yes=True)
        if code:
            pluginstall.enable('tone-pack', added, out, code=True)
        else:
            shutil.copyfile(added, out)
    return out


def _tone_piece(path, cfg, settings=None, fx=None, eq=None, notes=((60, 1), (64, 2), (67, 3), (72, 4)), named='a'):
    """A two-bar piece: a lead the plugin's instrument plays, and a synth pad with the plugin's effect on its chain."""
    from musiclib.builder import Song

    song = Song('Tone Pack', bars=2, tempo=100, config=str(cfg))
    song.section(named, 2, 'a section')
    song.pin('tone-pack', **plugins.snapshot_for(cfg).plugins['tone-pack'].pin())
    lead = song.part('lead', 'melody', engine='plugin', plugin={'engine': 'tone-pack:tone', 'settings': settings or {}})
    for pitch, beat in notes:
        lead.note(1, beat, pitch, 1)
    pad = song.part('pad', 'harmony', engine='synth', synth={'preset': 'warm_pad'})
    pad.note(1, 1, 48, 8)
    pad.track['mix']['plugin_fx'] = [
        {'effect': 'tone-pack:soften', 'settings': fx if fx is not None else {'amount': 0.5}}
    ]
    if eq:
        pad.track['mix']['eq'] = eq
    path.parent.mkdir(parents=True, exist_ok=True)
    song.save(path)
    return path


def _render(S, song, out, cfg, cache, extra=()):
    env = {k: v for k, v in os.environ.items() if k != 'MUSIC_SKILL_CONFIG'}
    return subprocess.run(
        [sys.executable, str(SCRIPTS / 'studio.py'), 'render', str(song), '--output', str(out), '--config', str(cfg)]
        + ['--cache', str(cache), '--draft', *extra],
        capture_output=True,
        text=True,
        encoding='utf-8',
        env=env,
    )


def engine_and_effect_render(S):
    """A code plugin's instrument and effect in a real piece: each run through the runner, the take checked and cached,
    the effect's chain in the stem's key; a second render reuses both, its section renamed; new settings make the take
    again, an EQ change before the effect makes the effect again and keeps the take, a new version makes both again;
    refused where the plugin's engines use is not enabled; report.json names what played and its repeat; notes outside
    the declared range are refused."""
    work = S['work']
    if not S.get('config'):
        raise AssertionError('needs a configuration')
    from musiclib import audio

    cfg, cfg2 = _tone_config(S, 'v1'), _tone_config(S, 'v2', version='0.2.0')
    cache = work / 'tone_cache'
    runs = {}
    for tag, kwargs, use in (
        ('first', {}, cfg),
        ('again', {'named': 'verse'}, cfg),
        ('brighter', {'settings': {'brightness': 0.3}}, cfg),
        ('eq', {'settings': {'brightness': 0.3}, 'eq': [[800, -3]]}, cfg),
        ('later', {'settings': {'brightness': 0.3}, 'eq': [[800, -3]]}, cfg2),
    ):
        song = _tone_piece(work / f'tone_piece_{tag}' / 'song.json', use, **kwargs)
        out = work / f'tone_render_{tag}'
        if not out.exists():
            r = _render(S, song, out, use, cache)
            assert r.returncode == 0, (tag, r.stderr[-1500:])
        runs[tag] = json.loads((out / 'report.json').read_text(encoding='utf-8'))
    first = runs['first']
    assert (
        first['plugin_engines']['lead']['repeat'] == 'exact'
        and first['plugin_engines']['lead']['plugin'] == 'tone-pack@0.1.0'
    ), first.get('plugin_engines')
    assert first['plugin_fx']['pad']['repeat'] == 'exact' and first['plugin_fx']['pad']['slots'] == [
        'tone-pack:soften'
    ], first.get('plugin_fx')
    deps = first['dependencies']['parts']
    assert (
        deps['lead']['plugin']['plugin'] == 'tone-pack@0.1.0'
        and deps['pad']['plugin_fx']['slots'][0]['engine'] == 'soften'
    ), deps
    lead = audio.read_wav(work / 'tone_render_first' / 'stems' / 'lead.wav')[0]
    assert float(abs(lead).max()) > 0.01  # the plugin's take is heard in the stem
    assert runs['again']['cache_hits'] == 2, runs['again'].get('cache_hits')  # both parts' takes from the cache
    assert (first['plugin_fx']['pad']['take_reused'], runs['again']['plugin_fx']['pad']['take_reused']) == (False, True)
    assert runs['brighter']['cache_hits'] == 1, runs['brighter'].get(
        'cache_hits'
    )  # the lead made again, the pad's take kept
    assert runs['eq']['cache_hits'] == 2 and runs['eq']['plugin_fx']['pad']['take_reused'] is False, runs['eq'].get(
        'plugin_fx'
    )
    assert runs['later']['cache_hits'] == 1 and runs['later']['plugin_engines']['lead']['plugin'] == 'tone-pack@0.2.0'
    # refused where the plugin's engines use is not enabled: added only, and enabled with a 0.17 grant
    off = _tone_config(S, 'off', code=False)
    r = _render(S, _tone_piece(work / 'tone_piece_off' / 'song.json', cfg), work / 'tone_render_off', off, cache)
    assert r.returncode == 2 and 'tone-pack' in r.stderr and not (work / 'tone_render_off' / 'master.wav').exists(), (
        r.stderr[-600:]
    )
    old = json.loads(cfg.read_text(encoding='utf-8'))
    del old['plugins']['installed']['tone-pack@0.1.0']['code_uses']
    save_json(work / 'tone_cfg_old_grant.json', old)
    r = _render(
        S,
        _tone_piece(work / 'tone_piece_old' / 'song.json', cfg),
        work / 'tone_render_old',
        work / 'tone_cfg_old_grant.json',
        cache,
    )
    assert r.returncode == 2 and 'is not enabled to run its engines' in r.stderr, r.stderr[-600:]
    # audition reaches the engines use too: the lead as the plugin plays it beside another sound, and the pad with its
    # plugin effect
    env = {k: v for k, v in os.environ.items() if k != 'MUSIC_SKILL_CONFIG'}
    song = work / 'tone_piece_first' / 'song.json'
    for track in ('lead', 'pad'):
        aud = work / f'tone_audition_{track}'
        if not aud.exists():
            r = subprocess.run(
                [sys.executable, str(SCRIPTS / 'studio.py'), 'audition', str(song), '--track', track]
                + ['--sounds', 'synth:warm_pad', '--bars', '1-2', '--output', str(aud), '--config', str(cfg), '--json'],
                capture_output=True,
                text=True,
                encoding='utf-8',
                env=env,
            )
            assert r.returncode == 0, (track, r.stderr[-900:])
        versions = sorted(x.name for x in aud.iterdir() if x.is_dir() and x.name[:2].isdigit())
        assert len(versions) == 2, (track, versions)
    _instrument_among_alternatives(S, cfg, env)
    # notes outside the instrument's declared keys are refused before anything is made
    try:
        with plugins.activate(plugins.snapshot_for(cfg)):
            _tone_piece(work / 'tone_piece_range' / 'song.json', cfg, notes=((20, 1),))
        raise AssertionError('a note under the declared keys passed')
    except ValueError as e:
        assert 'plays keys 24 to 108' in str(e), e
    return {'renders': 5, 'refused_without_the_use': 2}


def _instrument_among_alternatives(S, cfg, env):
    """audition --sounds plugin:<plugin>:<instrument>: a piece that names no plugin heard on a plugin's instrument, the
    version's own copy pinning the plugin and the piece left as it was; an effect named there is refused."""
    from musiclib.builder import Song

    work = S['work']
    plain = work / 'tone_piece_plain' / 'song.json'
    if not plain.exists():
        song = Song('Plain', bars=2, tempo=100, config=str(cfg))
        song.section('a', 2, 'a section')
        song.part('lead', 'melody', engine='synth', synth={'preset': 'warm_pad'}).note(1, 1, 60, 4)
        plain.parent.mkdir(exist_ok=True)
        song.save(plain)
    before = plain.read_bytes()

    def heard(sound, out):
        argv = [sys.executable, str(SCRIPTS / 'studio.py'), 'audition', str(plain), '--track', 'lead']
        argv += ['--sounds', sound, '--bars', '1-2', '--output', str(out), '--config', str(cfg)]
        return subprocess.run(argv, capture_output=True, text=True, encoding='utf-8', env=env)

    out = work / 'tone_audition_named'
    if not out.exists():
        r = heard('plugin:tone-pack:tone', out)
        assert r.returncode == 0, r.stderr[-900:]
    version = next(x for x in out.iterdir() if x.is_dir() and x.name.startswith('01_plugin_tone-pack'))
    played = json.loads((version / 'song.json').read_text(encoding='utf-8'))
    assert played['tracks'][0]['plugin'] == {'engine': 'tone-pack:tone'} and set(played['plugins']) == {'tone-pack'}
    report = json.loads((version / 'render' / 'report.json').read_text(encoding='utf-8'))
    assert report['plugin_engines']['lead']['plugin'] == 'tone-pack@0.1.0', report.get('plugin_engines')
    assert plain.read_bytes() == before and 'plugins' not in json.loads(before)
    r = heard('plugin:tone-pack:soften', work / 'tone_audition_effect')
    assert r.returncode == 2 and 'tone-pack:soften is an effect' in r.stderr, r.stderr[-600:]
    assert not (work / 'tone_audition_effect').exists()


def engine_failures_stop_the_render(S):
    """A code plugin's instrument that crashes, overruns, or returns a take one frame short or with a sample that is not
    finite stops the render, naming the plugin and its log, and the report names the part; where one part fails, a part
    still in its plugin is stopped with it; a render stopped while a plugin ran (after its first write) is taken up by
    --resume, which makes the take, with the cache locked and with it unlocked (the part made in the render's own
    folder); a foreign file in a stopped render's folder still stops --resume."""
    work = S['work']
    if not S.get('config'):
        raise AssertionError('needs a configuration')
    from musiclib.builder import Song

    env = {k: v for k, v in os.environ.items() if k != 'MUSIC_SKILL_CONFIG'}
    cfg, quick = _tone_config(S, 'v1'), _tone_config(S, 'quick', version='0.3.0', timeout_s=5)
    studio = [sys.executable, str(SCRIPTS / 'studio.py')]
    wrapper = work / 'tone_unlocked_studio.py'  # studio.py where no cache entry can be locked
    wrapper.write_text(
        'import contextlib, runpy, sys\n'
        f'sys.path.insert(0, {str(SCRIPTS)!r})\n'
        'import musiclib.render as rd\n'
        '@contextlib.contextmanager\n'
        'def unlocked(folder, wait=True, create=True):\n'
        '    yield False\n'
        'rd.entry_lock = unlocked\n'
        f'sys.argv = [{str(SCRIPTS / "studio.py")!r}] + sys.argv[1:]\n'
        f'runpy.run_path({str(SCRIPTS / "studio.py")!r}, run_name="__main__")\n',
        encoding='utf-8',
    )
    # the pieces first, one after another, then their renders side by side, each with a cache of its own
    said = {
        'crash': (cfg, 'tone-pack@0.1.0 instrument tone exited with 1 (its log: '),
        'short': (cfg, 'frames'),
        'nan': (cfg, 'not finite'),
        'overrun': (quick, 'tone-pack@0.3.0 instrument tone ran past its 5 s'),
        # a take of silence, one all but silent, or one with its samples to 32,768 and not to 1: the engine is named, its
        # settings and its log, not a bank and a patch the part has none of; a chain that leaves its part silent, with its
        # effects and theirs
        'silent': (
            cfg,
            'lead: tone-pack:tone made silence of it: check its settings (plugin list names them), its log ',
        ),
        'faint': (cfg, 'dB): check its settings (plugin list names them), its log '),  # too much gain to its level
        'scaled': (cfg, 'dB over its level_dbfs: check its settings (plugin list names them), its log '),
        'silent_fx': (cfg, 'pad: its mix.plugin_fx chain (tone-pack:soften) leaves it silent'),
    }
    quiet = ('silent', 'faint', 'scaled', 'silent_fx')  # the render's own refusals
    songs = {
        mode: _tone_piece(
            work / f'tone_fail_{mode}' / 'song.json',
            use,
            **({'fx': {'mode': 'silent'}} if mode == 'silent_fx' else {'settings': {'mode': mode}}),
        )
        for mode, (use, _) in said.items()
    }
    songs['soft'] = _tone_piece(work / 'tone_soft' / 'song.json', cfg, settings={'mode': 'soft'})
    # one part fails after 3 s; the other, in its plugin by then, is stopped with the render
    pidfile = work / 'tone_cancel.pid'
    song = Song('Tone Cancel', bars=2, tempo=100, config=str(cfg))
    song.section('a', 2, 'a section')
    song.pin('tone-pack', **plugins.snapshot_for(cfg).plugins['tone-pack'].pin())
    for pid, settings in (
        ('lead', {'mode': 'crash', 'seconds': 3}),
        ('slow', {'mode': 'slow', 'seconds': 90, 'pidfile': str(pidfile)}),
    ):
        song.part(pid, 'melody', engine='plugin', plugin={'engine': 'tone-pack:tone', 'settings': settings}).note(
            1, 1, 60, 1
        )
    songs['cancel'] = work / 'tone_cancel' / 'song.json'
    songs['cancel'].parent.mkdir(exist_ok=True)
    song.save(songs['cancel'])
    for tag in ('resume', 'foreign', 'unlocked'):
        slow = {'mode': 'slow', 'seconds': 4, 'pidfile': str(work / f'tone_{tag}.pid')}
        songs[tag] = _tone_piece(work / f'tone_{tag}' / 'song.json', cfg, settings=slow)

    def fails(mode):
        use, words = said[mode]
        out = work / f'tone_fail_render_{mode}'
        r = _render(S, songs[mode], out, use, work / f'tone_fail_cache_{mode}')
        assert r.returncode == 2 and words in r.stderr, (mode, r.returncode, r.stderr[-900:])
        assert not (out / 'master.wav').exists() and (out / 'logs' / 'lead.plugin_engine.0.log').is_file(), mode
        log = 'lead.plugin_engine.0.log' if mode != 'silent_fx' else 'pad.plugin_fx.<its place>.0.log'
        assert log in r.stderr and 'the last line it printed' not in r.stderr, (mode, r.stderr[-900:])
        if mode not in quiet:  # the plugin's own failure: the report names the part
            failed = json.loads((out / 'report.json').read_text(encoding='utf-8'))['failed']
            assert failed['part'] == 'lead' and 'tone-pack' in failed['error'], (mode, failed)
        if mode in ('silent', 'faint', 'scaled'):  # a take no level can be set by is not kept to be played again
            again = work / f'tone_fail_render_{mode}_again'  # the next render runs its program, and has its log
            r = _render(S, songs[mode], again, use, work / f'tone_fail_cache_{mode}')
            assert r.returncode == 2 and (again / 'logs' / 'lead.plugin_engine.0.log').is_file(), r.stderr[-900:]

    def soft_plays():  # a take 51 dB under its level is within what a part may ask for
        out = work / 'tone_soft_render'
        r = _render(S, songs['soft'], out, cfg, work / 'tone_soft_cache')
        assert r.returncode == 0, r.stderr[-900:]
        gains = {x['track']: x['gain_db'] for x in json.loads((out / 'stem_receipts.json').read_text(encoding='utf-8'))}
        assert 45 < gains['lead'] < 60, gains

    def ended(pid):
        for _ in range(50):
            if not _alive(pid):
                return True
            time.sleep(0.1)
        return not _alive(pid)

    def cancelled():
        began = time.monotonic()
        r = _render(S, songs['cancel'], work / 'tone_cancel_render', cfg, work / 'tone_cancel_cache')
        took = time.monotonic() - began  # under the slow part's own 90 s: it was not waited for
        assert r.returncode == 2 and took < 90 and pidfile.is_file(), (r.stderr[-600:], took, pidfile.is_file())
        assert ended(int(pidfile.read_text(encoding='utf-8'))), 'the part in its plugin ran on after another failed'

    # a render that is killed leaves its plugin's run folder behind: in a home of the check's own, not in the user's
    own = work / 'tone_stopped_home'
    own.mkdir()
    own_env = {**env, 'USERPROFILE': str(own), 'HOME': str(own)}

    def stopped_then_resumed(tag, argv_head, foreign=False):
        """A render killed once its plugin has written, then taken up by --resume: (the folder, --resume's result)."""
        pid_at, out = work / f'tone_{tag}.pid', work / f'tone_{tag}_render'
        argv = [*argv_head, 'render', str(songs[tag]), '--output', str(out), '--config', str(cfg), '--draft']
        argv += ['--cache', str(work / f'tone_{tag}_cache')]
        proc = subprocess.Popen(argv, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=own_env)
        for _ in range(1200):
            if pid_at.is_file() and pid_at.read_text(encoding='utf-8').strip():
                break
            time.sleep(0.05)
        time.sleep(0.5)  # the plugin has made its first write
        proc.kill()
        proc.wait()
        # its job object stops the plugin with the render; a POSIX group runs on to its end, in its own folder
        assert os.name != 'nt' or ended(int(pid_at.read_text(encoding='utf-8'))), 'the plugin outlived its render'
        if foreign:
            (out / 'foreign.txt').write_text("not the render's", encoding='utf-8')
        return out, subprocess.run([*argv, '--resume'], capture_output=True, text=True, encoding='utf-8', env=own_env)

    with ThreadPoolExecutor(max(2, min(5, (os.cpu_count() or 2) // 4))) as pool:
        resumes = {
            tag: pool.submit(stopped_then_resumed, tag, studio, tag == 'foreign') for tag in ('resume', 'foreign')
        }
        # the cache entry not locked: the part made in the render's own folder, stopped, then taken up there
        resumes['unlocked'] = pool.submit(stopped_then_resumed, 'unlocked', [sys.executable, str(wrapper)])
        for done in [pool.submit(fails, mode) for mode in said] + [pool.submit(cancelled), pool.submit(soft_plays)]:
            done.result()
    out, r = resumes['resume'].result()
    assert r.returncode == 0, (r.returncode, r.stderr[-900:])
    report = json.loads((out / 'report.json').read_text(encoding='utf-8'))
    assert report['plugin_engines']['lead']['plugin'] == 'tone-pack@0.1.0'
    out, r = resumes['foreign'].result()  # a foreign file in a stopped render's folder still stops --resume
    assert r.returncode == 2 and 'foreign.txt' in r.stderr, (r.returncode, r.stderr[-600:])
    out, r = resumes['unlocked'].result()
    assert r.returncode == 0, (r.returncode, r.stderr[-900:])
    receipts = {x['track']: x for x in json.loads((out / 'stem_receipts.json').read_text(encoding='utf-8'))}
    lead = receipts['lead']
    assert lead.get('unlocked_cache') is True and (out / 'unlocked_cache' / lead['cache_key'] / 'raw.wav').is_file(), (
        lead
    )
    assert (own / '.music-skill' / 'plugin-scratch').is_dir(), 'the stopped renders worked in the home of who runs this'
    return {'stopped': list(said), 'cancelled': True, 'resumed': ['locked', 'unlocked']}


def review_given_the_played_performance(S):
    """With a renderer configuration, review gives a plugin's questions the performance the render plays (its effective
    copy) beside the score as written, and of each part the name its bank gives the preset it plays (a drum part's kit;
    none for another engine) and its notes in seconds, those of the MIDI file its render plays, the strum and the tempo's
    line of version 2 in them; round asks them as review does, of the same."""
    work, kept = S['work'], S['work'] / 'reviewer_real_job.json'
    if not S.get('config'):
        raise AssertionError('needs a configuration')
    from musiclib import midi, sf2

    env = {k: v for k, v in os.environ.items() if k != 'MUSIC_SKILL_CONFIG'}
    cfg = work / 'reviewer_real_on.json'
    if not cfg.exists():
        src = make_reviewer_pack(work / 'reviewer_real_src', 'hands-pack', keep=kept)
        pluginstall.add(str(src), S['config'], work / 'reviewer_real.json', home(S) / 'reviewer_real', yes=True)
        pluginstall.enable('hands-pack', work / 'reviewer_real.json', cfg, code=True)
    q = {**example(), 'plugins': {'hands-pack': plugins.snapshot_for(cfg).plugins['hands-pack'].pin()}}
    q['performance'] = {'version': 2}
    guitar = copy.deepcopy(q['tracks'][0])  # its chords struck at once: version 2 strums them
    guitar.update(id='guitar', name='guitar', program=25)
    for n in guitar['notes']:
        n['on'] = n['on'] // 4 * 4
    q['tracks'].append(guitar)
    save_json(work / 'reviewer_real' / 'song.json', q)
    asked, given = {}, {}
    for command in ('review', 'round'):
        out = work / f'reviewer_real_{command}'
        r = subprocess.run(
            [sys.executable, str(SCRIPTS / 'studio.py'), command, str(work / 'reviewer_real' / 'song.json')]
            + ['--output', str(out), '--config', str(cfg)]
            + (['--draft'] if command == 'render' else []),
            capture_output=True,
            text=True,
            encoding='utf-8',
            env=env,
        )
        assert r.returncode == 0, (command, r.stderr[-800:])
        found = out / ('score_review.json' if command == 'review' else 'review/score_review.json')
        given[command] = json.loads(kept.read_text(encoding='utf-8'))
        asked[command] = [
            x for x in json.loads(found.read_text(encoding='utf-8'))['questions'] if x['id'].startswith('hands-pack.')
        ]
        assert asked[command] and all('performance given: True' in x['text'] for x in asked[command]), (
            command,
            asked[command],
        )
    assert [x['id'] for x in asked['review']] == [x['id'] for x in asked['round']]
    # and a review given no --config, where MUSIC_SKILL_CONFIG names the one that enables the plugin: the same (it was
    # asked without the performance and the parts, and nothing said so)
    out = work / 'reviewer_real_named'
    r = subprocess.run(
        [sys.executable, str(SCRIPTS / 'studio.py'), 'review', str(work / 'reviewer_real' / 'song.json')]
        + ['--output', str(out)],
        capture_output=True,
        text=True,
        encoding='utf-8',
        env={**env, 'MUSIC_SKILL_CONFIG': str(cfg)},
    )
    assert r.returncode == 0, r.stderr[-800:]
    given['named'] = json.loads(kept.read_text(encoding='utf-8'))
    rows = json.loads((out / 'score_review.json').read_text(encoding='utf-8'))['questions']
    assert [x for x in rows if x['id'].startswith('hands-pack.')] == asked['review'], rows
    assert all(given['named'][k] == given['review'][k] for k in ('score', 'performance', 'parts')), given[
        'named'
    ].keys()
    parts = given['review']['parts']
    assert parts == given['round']['parts'] and given['review']['performance'] == given['round']['performance']
    font = json.loads(Path(S['config']).read_text(encoding='utf-8'))['soundfont']['path']
    names = {(x['bank'], x['program']): x['name'] for x in sf2.read(font)['presets']}
    plays = {'piano': (0, 0), 'bass': (0, 33), 'lead': None, 'drums': (128, 0), 'fx': None, 'guitar': (0, 25)}
    assert {k: x['preset'] for k, x in parts.items()} == {k: names[at] if at else None for k, at in plays.items()}, (
        parts
    )

    def in_seconds(path):
        """[(start, end, pitch, velocity)] of a MIDI file's notes, by the file's own tempo events."""
        m = midi.read(path)

        def at(tick):
            out, last, tempo = 0.0, 0, 500_000
            for t, us in m['tempos']:
                if t >= tick:
                    break
                out, last, tempo = out + (t - last) * tempo / m['division'] / 1e6, t, us
            return out + (tick - last) * tempo / m['division'] / 1e6

        return sorted(
            (at(n['tick']), at(n['end_tick']), n['pitch'], n['velocity']) for t in m['tracks'] for n in t['notes']
        )

    for part, x in parts.items():
        played = in_seconds(work / 'reviewer_real_round' / 'render' / 'midi' / f'{part}.mid')
        told = sorted((n['on'], n['off'], n['pitch'], n['velocity']) for n in x['notes'])
        apart = [max(abs(a[0] - b[0]), abs(a[1] - b[1])) for a, b in zip(played, told)]
        assert len(played) == len(told) and max(apart) < 0.001, (part, played[:3], told[:3])
        assert [a[2:] for a in played] == [b[2:] for b in told], (part, played[:3], told[:3])
        ids = {n['id'] for n in next(t for t in q['tracks'] if t['id'] == part)['notes']}
        assert {n['id'] for n in x['notes']} == ids, (part, x['notes'][:2])
    chord = [n['on'] for n in parts['guitar']['notes'][:3]]
    assert len(set(chord)) == 3 and max(chord) < 0.1, chord  # a strum: what the score's beats do not say
    return {'asked': len(asked['review']), 'parts': len(parts)}


def bank_plays_in_a_render(S):
    """A plugin's bank fetched into the real configuration plays in a render (its file and hash named in the report,
    the pack in report.plugins) and is offered by audition as an alternative from a core piece, its folder without ':'."""
    work = S['work']
    if not S.get('config'):
        raise AssertionError('needs a configuration')
    from argparse import Namespace

    import studio
    from musiclib.builder import Song

    env = {k: v for k, v in os.environ.items() if k != 'MUSIC_SKILL_CONFIG'}
    data = _bank_archives(work)['zip']
    recipe = _bank_recipe('zip', data)

    def banks(files_):
        files_['banks.json'] = json.dumps(
            {'entries': [{'id': 'piano', 'basis': 'taste', 'sources': [], 'entry': recipe}]}
        ).encode()

    with_pack = work / 'bank_render_pack.json'
    if not with_pack.exists():
        pluginstall.add(
            str(make_pack(work / 'bank_render_src', tweak=banks)),
            S['config'],
            with_pack,
            home(S) / 'bank_render',
            yes=True,
        )
    fetched = work / 'bank_render_cfg.json'
    if not fetched.exists():
        args = Namespace(
            name='test-pack', bank='piano', config=with_pack, output=fetched, into=work / 'bank_render_home', yes=True
        )
        studio.plugin_fetch(args, _bank_transport({recipe['source']['url']: data}))
    folder = work / 'bank_piece'
    folder.mkdir(exist_ok=True)
    song = Song('Bank Piece', bars=2, tempo=100)
    song.section('a', 2, 'a section')
    song.pin('test-pack', **plugins.snapshot_for(fetched).plugins['test-pack'].pin())
    keys = song.part(
        'keys', 'harmony', engine='soundfont', soundfont='test-pack:piano', patch={'bank': 0, 'program': 0}
    )
    for i, pitch in enumerate((60, 64, 67, 72)):
        keys.note(1 + i // 2, 1 + 2 * (i % 2), pitch, 2)
    with plugins.reading('pins'):
        save_json(folder / 'song.json', song.project)
    out = work / 'bank_render'
    if not out.exists():
        r = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / 'studio.py'),
                'render',
                str(folder / 'song.json'),
                '--output',
                str(out),
                '--config',
                str(fetched),
                '--draft',
            ],
            capture_output=True,
            text=True,
            encoding='utf-8',
            env=env,
        )
        assert r.returncode == 0, r.stderr[-800:]
    report = json.loads((out / 'report.json').read_text(encoding='utf-8'))
    named = report['dependencies']['soundfonts']
    assert 'test-pack:piano' in named and named['test-pack:piano']['sha256'], named
    assert report['plugins']['test-pack']['enabled']['version'] == '0.1.0', report.get('plugins')
    # another plugin's questions on it, asked with the configuration MUSIC_SKILL_CONFIG names: they are given the bank's own
    # preset, so that configuration too is read with the banks the piece names
    kept, asks = work / 'bank_asked_job.json', work / 'bank_asked_cfg.json'
    if not asks.exists():
        src, off = make_reviewer_pack(work / 'bank_asked_src', 'hands-pack', keep=kept), work / 'bank_asked_off.json'
        pluginstall.add(str(src), fetched, off, home(S) / 'bank_render', yes=True)
        pluginstall.enable('hands-pack', off, asks, code=True)
    song.pin('hands-pack', **plugins.snapshot_for(asks).plugins['hands-pack'].pin())
    with plugins.reading('pins'):
        save_json(folder / 'asked.json', song.project)
    r = subprocess.run(
        [sys.executable, str(SCRIPTS / 'studio.py'), 'review', str(folder / 'asked.json')]
        + ['--output', str(work / 'bank_asked')],
        capture_output=True,
        text=True,
        encoding='utf-8',
        env={**env, 'MUSIC_SKILL_CONFIG': str(asks)},
    )
    assert r.returncode == 0, r.stderr[-800:]
    asked = json.loads((work / 'bank_asked' / 'score_review.json').read_text(encoding='utf-8'))
    assert 'plugin_problems' not in asked, asked.get('plugin_problems')
    assert json.loads(kept.read_text(encoding='utf-8'))['parts']['keys']['preset'] == 'Stand In'
    core = work / 'bank_core.json'
    save_json(core, example())
    lead = next(t['id'] for t in example()['tracks'] if t['engine'] == 'soundfont' and not t.get('drums'))
    aud = work / 'bank_audition'
    if not aud.exists():
        r = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS / 'studio.py'),
                'audition',
                str(core),
                '--track',
                lead,
                '--sounds',
                'soundfont:test-pack:piano:0:0',
            ]
            + ['--bars', '1-2', '--output', str(aud), '--config', str(fetched), '--json'],
            capture_output=True,
            text=True,
            encoding='utf-8',
            env=env,
        )
        assert r.returncode == 0, r.stderr[-800:]
    names = sorted(x.name for x in aud.iterdir() if x.is_dir() and x.name[:2].isdigit())
    assert len(names) == 2 and names[1].startswith('01_soundfont_test-pack__piano-') and ':' not in names[1], names
    # a passage prepared from a version-2 piece (excerpt.py): the written score inside it pins the plugin too, as the
    # played one does (its validation stopped the audition before anything played)
    v2 = example()
    v2['performance'] = {**(v2.get('performance') or {}), 'version': 2}
    core2, prepared, aud2 = work / 'bank_core_v2.json', work / 'bank_prepared.json', work / 'bank_audition_prepared'
    save_json(core2, v2)
    for argv, made in (
        (
            [str(SCRIPTS / 'excerpt.py'), str(core2), '--first-bar', '1', '--bars', '2', '--output', str(prepared)]
            + ['--config', str(fetched)],
            prepared,
        ),
        (
            [str(SCRIPTS / 'studio.py'), 'audition', str(prepared), '--track', lead, '--sounds']
            + ['soundfont:test-pack:piano:0:0', '--bars', '1-2', '--output', str(aud2), '--config', str(fetched)],
            aud2,
        ),
    ):
        if not made.exists():
            r = subprocess.run([sys.executable] + argv, capture_output=True, text=True, encoding='utf-8', env=env)
            assert r.returncode == 0, r.stderr[-800:]
    names2 = sorted(x.name for x in aud2.iterdir() if x.is_dir() and x.name[:2].isdigit())
    assert len(names2) == 2, names2
    saved = json.loads((aud2 / names2[1] / 'song.json').read_text(encoding='utf-8'))
    authored = saved['performance']['prepared']['authored']
    assert 'test-pack' in saved['plugins'] and 'test-pack' in authored.get('plugins', {}), (
        saved.get('plugins'),
        authored.get('plugins'),
    )
    return {'rendered': True, 'audition_versions': names, 'prepared_audition_versions': names2}


def surge_patch_measured_and_rendered(S):
    """Patches saved from Surge XT here (curated patches' files, copied into a pack, one of them given two roles): measured
    by plugin measure, given a relative folder, as the catalog's are (each role at its own probe note, the words those of
    the catalog); listed by sounds --config; rendered by Surge XT with no path in the receipts, which name each patch as
    the score does; reviewed with the configuration that rendered them; auditioned from a core piece (a folder without
    ':'), the version saved read again by validate, analyze and compare; a patch's file changed after the install, the
    render stops before any fallback could play."""
    work = S['work']
    if not S.get('config'):
        raise AssertionError('needs a configuration')
    from musiclib import audio, motion, surge
    from musiclib.builder import Song

    cfg_full = audio.load_config(S['config'])
    if not surge.installed(cfg_full):
        # as every check that needs Surge XT: a configuration without it (the default bank's alone, as the repository's
        # tests run one) skips it; raising stopped that selfcheck before its later checks
        return {'skipped': 'the configuration has no Surge XT'}
    env = {k: v for k, v in os.environ.items() if k != 'MUSIC_SKILL_CONFIG'}
    curated = surge.presets()['presets']
    file_of = lambda name: (Path(cfg_full['surge']['patches']) / curated[name]['patch']).read_bytes()

    def studio(*args, code=0):
        r = subprocess.run(
            [sys.executable, str(SCRIPTS / 'studio.py'), *map(str, args)],
            capture_output=True,
            text=True,
            encoding='utf-8',
            env=env,
            cwd=work,
        )
        assert r.returncode == code, (args[:2], r.returncode, r.stdout[-400:], r.stderr[-800:])
        return r

    src = work / 'own_patch_src'
    if not src.exists():

        def patches(data):
            data['patches/lead.fxp'], data['patches/keys.fxp'] = file_of('butter'), file_of('ep_1')
            data['surge_patches.json'] = json.dumps(
                {
                    'entries': [
                        {'id': i, 'basis': 'taste', 'sources': [], 'entry': {'file': f'patches/{f}.fxp', 'role': role}}
                        for i, f, role in (('lead', 'lead', 'lead'), ('low', 'lead', 'bass'), ('keys', 'keys', 'keys'))
                    ]
                }
            ).encode()

        make_pack(src, tweak=patches)
        r = studio(
            'plugin', 'measure', src.name, '--config', S['config']
        )  # from the folder above it, as an author gives it
        assert all(f'{i}:' in r.stdout for i in ('lead', 'low', 'keys')), r.stdout[-600:]
        pluginstall.write_hashes(src)
    rows = json.loads((src / 'surge_patches.json').read_text(encoding='utf-8'))['entries']
    measured = {x['id']: x['entry'] for x in rows}
    entry = measured['lead']
    probes = {i: x['measured']['probe_pitch'] for i, x in measured.items()}
    assert probes == {'lead': 72, 'low': 36, 'keys': 60}, probes
    known = {w for x in surge.catalog().values() for w in x.get('character', '').split(', ')}
    words = {i: set(x['character'].split(', ')) for i, x in measured.items()}
    # the words of what a held note does, as the catalog writes them (they stood as a list's text, and none was found)
    assert all(w <= known for w in words.values()) and words['keys'] & set(motion.WORDS), words
    # the figures of the catalog's rows of the same files: the electric piano's tremolo runs from the moment the patch
    # loads, so a note 100 ms later than the catalog's read 3 dB off at its end; the lead glides from the note before, so in
    # a process of its own each playing began seven semitones off its pitch
    catalogued = {
        i: next(r['measured'] for r in surge.catalog().values() if r['sha256'] == curated[n]['sha256'])
        for i, n in (('lead', 'butter'), ('keys', 'ep_1'))
    }
    figure = lambda i, k: (measured[i]['measured'][k], catalogued[i][k])
    for i, k, near in (('keys', 'hold_end_db', 1), ('keys', 'rms_db', 0.4), ('lead', 'onset_pitch_cents', 50)):
        own, theirs = figure(i, k)
        assert abs(own - theirs) <= near, (i, k, own, theirs)
    cfg = work / 'own_patch_cfg.json'
    if not cfg.exists():
        pluginstall.add(str(src), S['config'], cfg, home(S) / 'own_patch', yes=True)
    of_pack = ('sounds', '--source', 'test-pack', '--config', cfg)
    assert 'test-pack:lead' in studio(*of_pack).stdout
    moving = sorted(words['keys'] & set(motion.WORDS))[0]
    assert 'test-pack:keys' in studio(*of_pack, '--character', moving).stdout, moving
    folder = work / 'own_patch_piece'
    folder.mkdir(exist_ok=True)
    song = Song('Own Patch', bars=2, tempo=100)
    song.section('a', 2, 'a section')
    song.pin('test-pack', **plugins.snapshot_for(cfg).plugins['test-pack'].pin())
    lead = song.part('lead', 'melody', engine='surge', surge={'preset': 'test-pack:lead'}, mix={'reverb_db': -12})
    low = song.part('low', 'bass', engine='surge', surge={'preset': 'test-pack:low'}, mix={'reverb_db': -24})
    for i, pitch in enumerate((60, 62, 64, 67)):
        lead.note(1 + i // 2, 1 + 2 * (i % 2), pitch, 2)
        low.note(1 + i // 2, 1 + 2 * (i % 2), pitch - 24, 2)
    save_json(folder / 'song.json', song.project)
    out = work / 'own_patch_render'
    if not out.exists():
        studio('render', folder / 'song.json', '--output', out, '--config', cfg, '--draft')
    receipts = (out / 'stem_receipts.json').read_text(encoding='utf-8')
    heard = {r['track']: (r['surge']['preset'], r['surge']['rendered_with']) for r in json.loads(receipts)}
    assert heard == {i: (f'test-pack:{i}', 'Surge XT') for i in ('lead', 'low')}, heard
    assert 'plugin-patch:' not in receipts, 'a receipt names the token, not the patch'
    # the configuration that rendered the piece reviews it (review and round joined a folder to a patch in none)
    if not (work / 'own_patch_review').exists():
        studio('review', folder / 'song.json', '--output', work / 'own_patch_review', '--config', cfg)
    asked = json.loads((work / 'own_patch_review' / 'score_review.json').read_text(encoding='utf-8'))['questions']
    assert not [q for q in asked if 'does not play' in q['text']], asked
    installed = str(home(S) / 'own_patch')
    assert installed not in receipts and installed.replace('\\', '/') not in receipts and 'lead.fxp' not in receipts, (
        'a path in the receipts'
    )
    for part, kept in json.loads((out / plugins.PLAYED_PATCHES).read_text(encoding='utf-8'))['parts'].items():
        assert (
            kept['preset'] == f'test-pack:{part}'
            and kept['surge']['measured'] == measured[part]['measured']
            and 'file' not in kept['surge']
        ), (part, kept)
    # analyze without a configuration, on the rows the render kept: the clarity is that of the parts as they played
    read = work / 'own_patch_read.json'
    if not read.exists():
        studio('analyze', out, '--output', read)
    space = json.loads(read.read_text(encoding='utf-8'))['reverb']
    assert space['clarity_c80_db'] is not None is not space['early_decay_time_s'] and 'why_not' not in space, space
    core = work / 'own_patch_core.json'
    save_json(core, example())
    track = next(t['id'] for t in example()['tracks'] if t['engine'] == 'soundfont' and not t.get('drums'))
    aud = work / 'own_patch_audition'
    if not aud.exists():
        args = ['--track', track, '--sounds', 'surge:test-pack:lead', '--bars', '1-2', '--output', aud]
        studio('audition', core, *args, '--config', cfg, '--json')
    names = sorted(x.name for x in aud.iterdir() if x.is_dir() and x.name[:2].isdigit())
    assert len(names) == 2 and ':' not in names[1], names
    # the version saved names the patch and pins its plugin, so the commands that take it read it (it held the render's
    # token, which each refused); the report gives the patch's words, wheel and macros
    first, second = aud / names[0], aud / names[1]
    kept = json.loads((second / 'song.json').read_text(encoding='utf-8'))
    named = next(t for t in kept['tracks'] if t['id'] == track)['surge']['preset']
    assert named == 'test-pack:lead' and 'test-pack' in kept['plugins'], (named, kept.get('plugins'))
    studio('validate', second / 'song.json', '--config', cfg)
    if not (work / 'own_patch_analysis').exists():
        studio('analyze', second / 'render', '--output', work / 'own_patch_analysis')
        studio('compare', first / 'render', second / 'render', '--output', work / 'own_patch_compare')
    told = json.loads((aud / 'audition.json').read_text(encoding='utf-8'))
    row = told['versions'][1]
    assert row['rendered_with'] == 'Surge XT' and row['surge_character'] == entry['character'], row
    assert row['surge_controls']['wheel'] == entry['wheel'], row
    # the installed patch changed: the plugin no longer checks, and the part stops, before any fallback could play
    played = home(S) / 'own_patch' / 'test-pack@0.1.0' / 'patches' / 'lead.fxp'
    keep = played.read_bytes()
    played.write_bytes(keep + b'\0')
    changed = work / 'own_patch_changed'
    try:
        r = studio('render', folder / 'song.json', '--output', changed, '--config', cfg, '--draft', code=2)
        assert 'test-pack' in r.stderr and not (changed / 'report.json').exists(), r.stderr[-600:]
    finally:
        played.write_bytes(keep)
    return {'measured': {i: x['character'] for i, x in measured.items()}, 'audition': names}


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


def vst3_instrument_through_the_general_host(S):
    # With the installed Surge XT as the plugin: add-vst3 loads nothing; a part without a state is refused;
    # vst3 setup writes the state and the builder line; the render plays it through the general host, the first take
    # twice for its repeat; a label edit keeps the take; the forwarded messages leave out bank, program and the bend RPN
    work = S['work']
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
    assert 'Traceback' not in r.stderr and len(r.stderr) < 3500 and not (folder / 'song_bad.json').exists(), r.stderr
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
    assert r.returncode == 0 and 'checked as part of the saved state' in r.stdout and 'held them already' in r.stdout, (
        r.stdout,
        r.stderr,
    )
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
        r.returncode != 0 and 'did not keep bypass_surge_xt' in r.stderr and not (folder / 'song_bypass.json').exists()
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
    assert 'held them already' in r.stdout and quiet('song_switch_again.json') == quiet('song_switch.json'), r.stdout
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
    assert r.returncode != 0 and 'give the unit' in r.stderr and not (folder / 'song_unitless.json').exists(), r.stderr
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
    assert [x['name'] for x in listed] == ['global_volume'] and listed[0]['takes'] and listed[0]['shown'] is not None, (
        listed,
        r.stderr,
    )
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
    renderer.render(folder / 'song_set.json', work / 'v3_r1', cfg, work / 'v3_cache', draft=True, quiet=('summary',))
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
    assert 'vst3_silent:piano' not in [x['id'] for x in reviewed['questions']], [x['id'] for x in reviewed['questions']]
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
        t for t in json.loads((other / 'set_again.json').read_text(encoding='utf-8'))['tracks'] if t['id'] == 'piano'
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
        home(S) / 'v3_pack',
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


def vst3_effects_on_a_part_chain(S):
    # With Surge XT Effects' VST3 as the slot: the chain is applied once with its level returned; a pan edit
    # (after the chain) reuses the kept take, an EQ edit (before it) makes a new one, a label edit reuses the stem; a part
    # with mix.surge_fx and mix.vst3_fx together is refused in this build
    rejects_with, work = S['rejects_with'], S['work']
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
        return next(t for t in json.loads((folder / name).read_text(encoding='utf-8'))['tracks'] if t['id'] == 'piano')[
            'mix'
        ]['vst3_fx'][0]['state']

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
    assert r.returncode == 0 and slot_state('dist_again.json') == slot_state('dist.json') != slot_state('set.json'), (
        r.stderr
    )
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
            x['track']: x for x in json.loads((work / f'v7_{name}' / 'stem_receipts.json').read_text(encoding='utf-8'))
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
    next(t for t in eq['tracks'] if t['id'] == 'piano')['mix']['eq'] = [{'type': 'peak', 'hz': 800, 'db': -3, 'q': 1}]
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
    chain = json.loads((work / 'v7_a' / 'report.json').read_text(encoding='utf-8'))['dependencies']['parts']['piano'][
        'vst3_fx'
    ]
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
    assert r.returncode != 0 and "that slot of the part's mix.vst3_fx holds 'fx_vst3', not 'other_fx'" in r.stderr, (
        r.stderr
    )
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


# The checks of this area by name: CHECKS whatever the configuration, CONFIG_CHECKS only with one.
CHECKS = {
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
    'sfizz_s3_fixture_events_and_native_tones': sfizz_s3_fixture,
    'code_plugin_runs_on_opt_in_and_stops_its_tree': code_runs_on_opt_in,
    'expression_refuses_values_it_does_not_read': expression_keys,
    'plugin_manifest_payload_and_entries_are_checked': manifest_and_payload,
    'plugin_manifest_leaves_out_what_it_lists_as_optional': optional_names_left_out,
    'plugin_registry_merges_kinds_and_threads_see_it': registry_kinds_and_threads,
    'plugin_pins_are_declared_kept_and_checked': pins_declared_kept_checked,
    'plugin_piece_opens_without_its_plugin_or_with_another_version': piece_opens_without_its_plugin,
    'plugin_other_version_without_an_entry_names_both': other_version_without_an_entry,
    'plugin_commands_write_new_configurations': commands_write_new_configs,
    'plugin_command_names_its_step': command_names_its_step,
    'plugin_tag_previews_and_installs_its_commit': tag_previews_and_installs_its_commit,
    'plugin_lineups_start_a_piece': lineups_start_a_piece,
    'plugin_patterns_play_as_inline': patterns_play_as_inline,
    'plugin_bank_fetched_from_its_recipe_and_checked': bank_fetched_from_its_recipe,
    'plugin_surge_patch_played_by_token': surge_patch_played_by_token,
    'plugin_functions_run_for_scripts_where_enabled': functions_for_scripts,
    'plugin_review_questions_asked_where_enabled': review_questions_of_a_plugin,
    'plugin_programs_start_together': programs_start_together,
    'plugin_runner_stops_its_tree': runner_stops_its_tree,
    'plugin_odd_results_named': odd_results_named,
    'plugin_scratch_folders_cleared': scratch_folders_cleared,
    'plugin_installs_at_once': installs_at_once,
    'core_projects_read_alike_with_plugins_on_off_broken': core_alike_on_off_broken,
    'plugin_style_and_preset_named_on_the_command_line': start_style_and_names,
}
# these stop without a renderer (each says it needs a configuration): selfcheck.py runs them in ROSTER_CONFIG
CONFIG_CHECKS = {
    'vst3_effects_on_a_part_chain': vst3_effects_on_a_part_chain,
    'vst3_instrument_through_the_general_host': vst3_instrument_through_the_general_host,
    'plugin_cases_through_the_cli': plugin_cases_through_the_cli,
    'plugin_piece_renders_alike_without_its_plugin': piece_renders_without_its_plugin,
    'plugin_bank_plays_in_a_render': bank_plays_in_a_render,
    'plugin_surge_patch_measured_and_rendered': surge_patch_measured_and_rendered,
    'plugin_engine_and_effect_render': engine_and_effect_render,
    'plugin_engine_failures_stop_the_render': engine_failures_stop_the_render,
    'plugin_review_given_the_played_performance': review_given_the_played_performance,
    'vst3_host_compensates_reported_latency': vst3_host_compensates_reported_latency,
    'sfizz_engine_with_a_stand_in': sfizz_engine_with_a_stand_in,
    'sfz_samples_read_whole_from_a_copy': sfz_samples_read_whole,
    'render_folder_contract_says_what_it_wrote': contract_says_what_it_wrote,
}
