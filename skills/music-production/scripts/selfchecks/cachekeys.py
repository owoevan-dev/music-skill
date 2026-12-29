"""selfcheck.py's checks of one area: what the keys of the render cache hold, so that a change of what makes a sound never
leaves the old one in use, and a change of words never makes a sound anew.

Each check is a function of S, named in CHECKS (whatever the configuration) or CONFIG_CHECKS (only with one); S holds
selfcheck.checks' work folder, configuration, judging helpers and bank fixture, and with a configuration the example
render's project, cache and render.  selfcheck runs the checks in its one order (ROSTER, and with a configuration
ROSTER_CONFIG)."""

import ast
import contextlib
import copy
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import types
from pathlib import Path

import numpy as np

from musiclib.model import digest, file_hash, save_json

from .characters import ogg_page

SCRIPTS = Path(__file__).resolve().parents[1]

# A cold process that watches from its start (its hook set before any module of the skill is loaded), given the code's
# digests and the synthesis' closure made elsewhere, loads every module of musiclib and works out the renderer's and the
# synthesis' hashes, then builds every key the check builds, for the first time in the process (a byte hash worked out on
# a key's first use and kept is read there); the fixtures, and what the check holds aside, are made unwatched. It
# prints the Python files the skill's own code read by their bytes. A read by the import system loading a module is
# told apart by the first frame up the stack that is either the import system's or the skill's.
COLD_WATCH = r"""
import os, sys

reads = []
armed = [True]


def hook(event, args):
    if not armed[0]:
        return
    if event != 'open' or not args or not isinstance(args[0], (str, bytes)) or not os.fsdecode(args[0]).endswith('.py'):
        return
    f = sys._getframe(1)
    while f is not None:
        name = f.f_code.co_filename
        if name.startswith('<frozen importlib'):
            return
        if os.path.normcase(os.path.abspath(name)).startswith(SCRIPTS):
            reads.append([os.fsdecode(args[0]), name, f.f_lineno])
            return
        f = f.f_back


SCRIPTS = os.path.normcase(os.path.abspath(sys.argv[1]))
sys.addaudithook(hook)
import importlib, json
from pathlib import Path

given = json.loads(sys.stdin.read())
sys.path.insert(0, sys.argv[1])
from musiclib import codekey

codekey._known.update({Path(k): v for k, v in given['digests'].items()})
for p in sorted(Path(sys.argv[1], 'musiclib').glob('*.py')):
    if p.stem != '__init__':
        importlib.import_module('musiclib.' + p.stem)
from musiclib import render

render.module_closure = lambda names: given['closure']
render.engine_hash()
render.synthesis_hash()
armed[0] = False
import contextlib
from selfchecks.cachekeys import key_fixtures

fixtures = key_fixtures(Path(given['here']))
with contextlib.ExitStack() as stack:
    for a in fixtures.away:
        stack.enter_context(a)
    armed[0] = True
    fixtures.keys()
    armed[0] = False
print(json.dumps(reads))
"""


def cold_reads(digests, closure, here):
    """The Python files the skill's own code reads by their bytes in a cold process (COLD_WATCH), its key fixtures made
    in `here`: [path, reader, line]."""
    r = subprocess.run(
        [sys.executable, '-B', '-X', 'utf8', '-c', COLD_WATCH, str(SCRIPTS)],
        input=json.dumps({'digests': digests, 'closure': closure, 'here': str(here)}),
        capture_output=True,
        text=True,
        encoding='utf-8',
        errors='replace',
        cwd=SCRIPTS,
    )
    assert r.returncode == 0, r.stderr[-1500:]
    return json.loads(r.stdout.strip().splitlines()[-1])


# Sources that must have one digest, and sources that must not: (what, one, the other).
ALIKE = (
    ('a comment, blank lines, spacing', 'x=1+2\n', '# why\n\n\nx = 1 + 2  # three\n'),
    ('a docstring and another', 'def f():\n "a"\n return 1\n', 'def f():\n """b\n c"""\n return 1\n'),
    ('a docstring and none', 'def f():\n "a"\n return 1\n', 'def f():\n return 1\n'),
    ('a file of a docstring alone and an empty one', '"a"\n', ''),
    ('quotes', "x='a'\n", 'x="a"\n'),
    ('CRLF', 'x = """a\nb"""\ny = 1\n', 'x = """a\r\nb"""\r\ny = 1\r\n'),
    ('a byte order mark', b'x = 1\n', b'\xef\xbb\xbfx = 1\n'),
    ('a coding line', b"x = '\xc3\xa9'\n", b"# -*- coding: latin-1 -*-\nx = '\xe9'\n"),
    ('one line or two', 'a=1;b=2\n', 'a = 1\nb = 2\n'),
    ('parentheses that group nothing', 'x = (a + b)\n', 'x = a + b\n'),
    ('a trailing comma', 'f(a, b)\n', 'f(\n    a,\n    b,\n)\n'),
    ("a number's spelling", 'x = 1_000\n', 'x = 1000\n'),
    ('strings side by side', "x = 'a' 'b'\n", "x = 'ab'\n"),
    ("an f-string's quotes", "x = f'{a}b'\n", 'x = f"{a}b"\n'),
)
UNLIKE = (
    ('None and nothing returned', 'def f():\n return None\n', 'def f():\n return\n'),
    ('a default and none', 'def f(a=None): pass\n', 'def f(a): pass\n'),
    ('a keyword-only default and none', 'def f(*, a=None): pass\n', 'def f(*, a): pass\n'),
    ('1 and 1.0', 'x = 1\n', 'x = 1.0\n'),
    ('1 and True', 'x = 1\n', 'x = True\n'),
    ('0 and False', 'x = 0\n', 'x = False\n'),
    ("1 and '1'", 'x = 1\n', "x = '1'\n"),
    ("'a' and b'a'", "x = 'a'\n", "x = b'a'\n"),
    ('grouping that changes the sum', 'x = a * (b + c)\n', 'x = a * b + c\n'),
    ('two arguments and a tuple', 'f(a, b)\n', 'f((a, b))\n'),
    ("a slice's ends", 'x = a[1:]\n', 'x = a[:1]\n'),
    ('{**a} and {None: a}', 'x = {**a}\n', 'x = {None: a}\n'),
    ("an f-string's conversion", "x = f'{a}'\n", "x = f'{a!r}'\n"),
    ('async for and for', 'async def f():\n async for x in y: pass\n', 'async def f():\n for x in y: pass\n'),
    ('the order of statements', 'a = 1\nb = 2\n', 'b = 2\na = 1\n'),
    ('a string statement that is not first', 'def f():\n x = 1\n "a"\n', 'def f():\n x = 1\n'),
    ('from . and from x', 'from . import a\n', 'from x import a\n'),
    ('a decorator and none', '@a\ndef f(): pass\n', 'def f(): pass\n'),
)

# The table of the keys: the code each names.  A module added to the synthesis closure, or one a key comes to need, is
# added here as well: the check fails until it is, so that nothing enters or leaves a key unseen.
CLOSURE = {
    'audio',
    'codekey',
    'drums',
    'files',
    'layered',
    'measure',
    'midi',
    'played',
    'rawtake',
    'sf2',
    'sounds',
    'steady',
    'strung',
    'surge',
    'synth',
    'variation',
    'vinyl',
    'wavfile',
}
HOSTS = {'surge_host', 'surgefx_host', 'vst3_host'}
# What each file that a key names by itself imports of musiclib.  Another module here is a question: does the key of what the
# file makes (its rows below) need it?  Values moved into a module that no key names would leave the old sound in use.
READS = {
    'characters': {'audio', 'codekey', 'files', 'layered', 'makeover', 'model', 'render', 'sf2', 'sms'},
    'sms': set(),
    'makeover': {'sms'},
    # (audio.asked, whether an FFmpeg lists libvorbis: a no ends the reading of a compressed sample, and nothing is kept)
    'sf2': {'audio', 'files'},
    'surgefx': {'audio', 'codekey', 'files', 'model', 'played', 'surge'},
    'vst3': {'audio', 'codekey', 'files', 'midi', 'model', 'surge'},
    'audio': {'files', 'played', 'steady', 'vinyl'},
    'vst3check': {'audio', 'codekey', 'files', 'model', 'perform', 'vst3'},
    'sfizz': {'audio', 'codekey', 'files', 'midi', 'model', 'sfz'},
    'surge_host': {'surge'},
    'surgefx_host': set(),
    'vst3_host': set(),
}
# The modules that import a file beside musiclib, in scripts/: no key holds those files, and what they do shapes nothing kept.
BESIDE = {'audition': {'excerpt'}, 'plugins': {'vocabulary'}}
PRESETS = {'data: synth presets', 'data: surge presets'}
SURGE = {'program: surge', 'program: pedalboard', 'surge_host', 'data: surge patch'}
FX = {'program: surge fx', 'program: pedalboard', 'surgefx_host', 'data: surge fx table', 'project: surge chain'}
VST3 = {'program: vst3', 'program: pedalboard', 'vst3_host', 'vst3', 'project: vst3 state'}


@contextlib.contextmanager
def held(holder, name, value):
    """`holder`'s attribute or item `name` at `value` for a while."""
    item = isinstance(holder, dict)
    had = (name in holder) if item else True
    was = holder.get(name) if item else getattr(holder, name)
    put = holder.__setitem__ if item else (lambda k, v: setattr(holder, k, v))
    put(name, value)
    try:
        yield
    finally:
        put(name, was) if had else holder.pop(name)


def layered_bank(path, compressed=False, layers=2, shared=False, looped=False, program=40):
    """A tiny bank with `layers` recorded dynamics of one preset (`program`, banks 0 and 16 on) and their legato presets;
    `compressed`, its takes are streams no decoder is asked for; `shared`, every layer plays the one take; `looped`, its
    takes are two seconds of a held tone, brighter in the louder layer, that loop on whole periods."""
    from musiclib import sf2

    stream = ogg_page(0, b'\x01vorbis header') + ogg_page(3000, b'audio', eos=True, seq=1)
    phase = 2 * np.pi * np.arange(96000 if looped else 3000) / 184  # 260.9 Hz at 48 kHz: the root, middle C
    swell = np.minimum(1, np.arange(len(phase)) / 9600) if looped else 1
    tone = lambda k: (swell * sum(np.sin(h * phase) / h ** (2 - k) for h in range(1, 12)) * 4000).astype(np.int16)
    takes = [
        {
            'name': f't{k}',
            **({'ogg': stream} if compressed else {'data': tone(k)}),
            'rate': 48000,
            'root': 60,
            **({'loop': (184 * 200, 184 * 480)} if looped else {}),
        }
        for k in range(layers)
    ]
    insts = [
        {'name': f'i{k}', 'zones': [{'gens': {54: 1} if looped else {}, 'sample': 0 if shared else k}]}
        for k in range(layers)
    ]
    place = [(0, 0), *((16 + k, k) for k in range(layers)), *((32 + k, k) for k in range(layers))]
    sf2.write(
        path,
        'layers',
        takes,
        insts,
        [{'name': f'p{b}', 'bank': b, 'program': program, 'zones': [{'gens': {}, 'instrument': k}]} for b, k in place],
    )
    return path


def copied(source, to, out):
    """The folder `source` copied to `to` without caches, the eval cases and `out`, the folder a selfcheck writes into: it may
    lie inside the skill, and the copy inside it, which copied whole would hold itself."""
    shutil.copytree(
        source,
        to,
        ignore=lambda folder, names: [
            n for n in names if n in ('__pycache__', 'evals') or Path(folder, n).resolve() == out
        ],
    )


held_note = {
    'soundfont': 'xf',
    'patch': {'bank': 0, 'program': 48},
    'program': 48,
    'bank': 0,
    'role': 'melody',
    'range': [55, 75],
}


# the fixture's preset, listed for a character here only
listed = {'soundfont': 'xf', 'bank': 0, 'program': 48, 'name': 'held', 'family': 'strings'}


rows = lambda folder: {x['track']: x for x in json.loads((folder / 'stem_receipts.json').read_text(encoding='utf-8'))}


# What may run while a kept thing is made and stand in no file of its key, each with its reason.
# the cache entry's own books, and the keys themselves
BOOKS = {
    'files.*',
    'render.check_entry',
    'render.entry_lock',
    'played.digest',
    'played.file_hash',
    'played.save_json',
    'codekey.code_digest',
    'codekey.digest_of',
}


# they find what the key holds: the presets, a bank by its hash
ANSWERS = {'layered.wanted', 'audio.soundfont_for', 'audio._verified', 'audio._stamp'}


STARTS = {'audio.run', 'audio.check_cancel'}  # a program, started; its hash is in the key


ONWARD = {'audio.level_of', 'audio.rms', 'audio.write_wav'}  # the part on its way to the stem, not what is kept


def a_key_reads_the_code_and_not_the_words(S):
    work = S['work']
    from musiclib import clips, codekey, plugengine

    one = lambda s: codekey.digest_of(s if isinstance(s, bytes) else s.encode('utf-8'))
    wrong = [w for w, a, b in ALIKE if one(a) != one(b)] + [w for w, a, b in UNLIKE if one(a) == one(b)]
    assert not wrong and len(ALIKE) == 14 and len(UNLIKE) == 18, wrong
    # a file that is no Python has the hash of its bytes, and says so
    assert (
        one('def f(:\n').startswith('bytes:')
        and one('def f(:\n') != one('def f(: \n')
        and not one('x = 1\n').startswith('bytes:')
    )
    # read once in a process, which runs the code it loaded: a file changed under it keeps the digest it had
    f = work / 'codekey_once.py'
    f.write_text('x = 1\n', encoding='utf-8')
    first = codekey.code_digest(f)
    f.write_text('x = 2\n', encoding='utf-8')
    assert codekey.code_digest(f) == first == one('x = 1\n') and codekey.code_digest(str(f)) == first
    # no module takes its own code by its bytes, or a comment would make again what it keys (a part that plays audio files
    # and a plugin's instrument were)
    assert clips.code() == codekey.code_digest(clips.__file__), 'clips.code reads the words'
    assert plugengine.code() == codekey.code_digest(plugengine.__file__), 'plugengine.code reads the words'
    modules = sorted(Path(codekey.__file__).parent.glob('*.py'))
    by_bytes = [p.name for p in modules if re.search(r'__file__\)*\.read_bytes', p.read_text(encoding='utf-8'))]
    assert len(modules) > 50 and not by_bytes, by_bytes
    return {'alike': len(ALIKE), 'unlike': len(UNLIKE)}


def key_fixtures(here):
    """The keys the cache-key check builds, each with what it is made of, the things it changes one at a time and what
    it holds aside while it builds them, from fixtures made in `here`: (rows, things, away, keys, every). A cold process
    builds the same keys (COLD_WATCH)."""
    from musiclib import (
        amp,
        audio,
        characters,
        editions,
        layered,
        render,
        sfizz,
        surge,
        surgefx,
        synth,
        vst3,
        vst3check,
    )
    from musiclib.played import Clock

    pcm = layered_bank(here / 'full.sf2')
    lite = layered_bank(here / 'lite.sf3', True)
    single = layered_bank(here / 'single.sf3', True, layers=1)
    shared = layered_bank(here / 'shared.sf3', True, shared=True)
    zero = layered_bank(here / 'zero.sf3', True, program=0)  # for a part that names no program, which plays program 0
    assert layered.banks(pcm, 40) == ([16, 17], [32, 33]) and layered.banks(single, 40) == ([16], [32])
    hx = lambda c: c * 64
    guitar = amp.BANK_FILES['fsbs_direct']
    lite_guitar = editions.lite_hashes()[guitar]
    cfg = {
        'fluidsynth': {'path': 'fluidsynth', 'sha256': hx('1')},
        'ffmpeg': {'path': 'ffmpeg', 'sha256': hx('2')},
        'surge': {'path': 'surge', 'sha256': hx('3')},
        'surge_fx': {'path': 'surge_fx', 'sha256': hx('4')},
        'pedalboard': {'path': 'pedalboard', 'sha256': hx('5')},
        'sfizz': {'sha256': hx('6')},
        'vst3': {'synth': {'path': 'synth.vst3', 'executable_sha256': hx('7'), 'component': None}},
        'erhu': hx('9'),
        'guitar': {'path': str(lite), 'sha256': lite_guitar},
    }
    bank, instrument = {'sha256': hx('8')}, {'files': hx('c')}
    # an SFZ instrument of no samples, read whole where the computer has the memory for it
    (here / 'i.sfz').write_text('<region> sample=*sine\n', encoding='utf-8')
    placed, computer = {'root': str(here), 'main': 'i.sfz'}, {'memory': 64e9}
    piece = {
        'clock': {'bars': 2, 'meter': [4, 4], 'tempo': [[0, 120]]},
        'sections': [{'id': 'a', 'start_bar': 0, 'bars': 2}],
        'tracks': [],
    }
    clock = Clock(piece)
    note = [{'id': 'n', 'on': 0, 'duration': 1, 'pitch': 60}]
    loud = {'notes': {'n': {'velocity': 90}}}
    curve, slurred = {**loud, 'dynamics': [[0, 40], [4, 100]]}, {**loud, 'legato': {'mode': 'crossfade'}}

    def part(engine='soundfont', perf=loud, mix=None, **more):
        return {
            'id': 'x',
            'engine': engine,
            'notes': note,
            'performance': perf,
            'program': 40,
            'bank': 0,
            'mix': mix or {},
            **more,
        }

    surge_part = part('surge', surge={'preset': 'juno_60_strings'})
    patch = surge.presets()['presets']['juno_60_strings']
    chain = {'surge_fx': [{'type': 'tape'}]}
    state = {'plugin': 'synth', 'state': hx('a')}
    slots = {'vst3_fx': [state]}
    audio_in = np.ones((64, 2), dtype=np.float32)
    table = characters.table()
    erhu_preset, erhu_family = table['makeovers']['toward_erhu']['needs'], table['families']['erhu']
    family = next(k for k in table['families'] if k != 'erhu')

    def take(t, font=None):
        deps = render.take_programs(cfg, t, font and {'path': font, 'sha256': bank['sha256']})
        if t['engine'] == 'surge':
            deps['surge'] = surge.dependencies(cfg, t)
        if t['engine'] == 'sfizz':
            deps['sfizz'], _ = sfizz.dependencies(cfg, t, 9600, computer['memory'])
        if t['engine'] == 'vst3':
            deps['vst3'] = vst3.dependencies(cfg, piece, t, here, here)[0]
        return digest(render.synthesis_identity(piece, clock, t, deps, code))

    def stem(mix, **more):
        return digest(
            render.stem_identity(piece, part(mix=mix, **more), "the take's key", 'its samples', 9600, engine, cfg)
        )

    def small_bank(character, font=pcm):
        """The key under which a render finds the bank of a part with `character`."""
        t = part(soundfont='mine', character=character)
        (key,) = characters.wanted(
            {'tracks': [t]}, {'x': {'path': font, 'sha256': bank['sha256']}}, cfg['ffmpeg']['sha256'], cfg
        )
        return key

    sampled = CLOSURE | PRESETS | {'program: fluidsynth', 'data: bank'}
    every = {p.stem for p in (SCRIPTS / 'musiclib').glob('*.py')} | HOSTS
    processed = every | {'program: ffmpeg', 'numpy'}
    small = {'characters', 'sms', 'sf2', 'data: bank', 'data: its family'}
    profile = VST3 | {'audio', 'vst3check'}
    ROWS = {
        'the renderer': (lambda: engine, every),
        'a take: a sampled part': (lambda: take(part(), pcm), sampled),
        'a take: dynamics by takes, a full bank': (lambda: take(part(perf=curve), pcm), sampled),
        'a take: dynamics by takes, a lite bank': (
            lambda: take(part(perf=curve), lite),
            sampled | {'program: ffmpeg'},
        ),
        'a take: crossfaded legato without a curve, a lite bank': (
            lambda: take(part(perf=slurred), lite),
            sampled | {'program: ffmpeg'},
        ),
        'a take: a render patch apart from the exported program, a lite bank': (
            lambda: take(part(perf=curve, program=1, patch={'bank': 0, 'program': 40}), lite),
            sampled | {'program: ffmpeg'},
        ),
        'a take: dynamics by takes, a lite bank, the part naming no program': (
            lambda: take({k: v for k, v in part(perf=curve).items() if k != 'program'}, zero),
            sampled | {'program: ffmpeg'},
        ),
        'a take: one recorded dynamic, a lite bank': (lambda: take(part(perf=curve), single), sampled),
        'a take: dynamics that share their takes, a lite bank': (lambda: take(part(perf=curve), shared), sampled),
        'a take: dynamics by crossfade, a lite bank': (
            lambda: take(part(perf={**curve, 'dynamics_mode': 'crossfade'}), lite),
            sampled,
        ),
        'a take: no recorded dynamics, a lite bank': (lambda: take(part(), lite), sampled),
        'a take: the built-in synth': (
            lambda: take(part('synth', synth={'preset': 'warm_pad'})),
            sampled - {'data: bank'},
        ),
        'a take: Surge XT': (lambda: take(surge_part), (sampled - {'data: bank'}) | SURGE),
        'a take: sfizz': (
            lambda: take(part('sfizz', sfizz={'instrument': 'i'})),
            CLOSURE | PRESETS | {'sfizz', 'program: sfizz', 'data: sfizz instrument', 'computer: its memory'},
        ),
        'a take: a VST3 part': (lambda: take(part('vst3', vst3=dict(state))), CLOSURE | PRESETS | VST3),
        'a stem': (lambda: stem({}), processed),
        'a stem: an amplifier on a lite bank': (
            lambda: stem({'amp': {'voice': 'crunch'}}, soundfont='guitar', program=0),
            processed | {'data: lite banks'},
        ),
        'a stem: a Surge chain': (lambda: stem(copy.deepcopy(chain)), processed | FX),
        'a stem: a VST3 chain': (lambda: stem(copy.deepcopy(slots)), processed | VST3),
        "a Surge chain's take": (
            lambda: surgefx._take_key(audio_in, part(mix=copy.deepcopy(chain)), cfg),
            FX | {'surgefx'},
        ),
        "a VST3 chain's take": (
            lambda: vst3._take_key(audio_in, part(mix=copy.deepcopy(slots)), cfg),
            VST3 | {'audio'},
        ),
        "a character's bank": (lambda: small_bank({'seed': 'x'}), small),
        "a character's bank, from a lite one": (
            lambda: small_bank({'seed': 'x'}, lite),
            small | {'program: ffmpeg'},
        ),
        "a makeover's bank": (lambda: small_bank({'makeover': 'glass'}), small | {'makeover'}),
        "a makeover's bank, toward the erhu": (
            lambda: small_bank({'makeover': 'toward_erhu'}),
            small | {'makeover', 'data: erhu bank', 'data: erhu preset', 'data: erhu family'},
        ),
        "an instrument's vst3 profile": (
            lambda: digest(vst3check.identity(cfg, 'synth', state['state'], None)),
            profile,
        ),
        "an effect's vst3 profile": (
            lambda: digest(vst3check.identity(cfg, 'synth', state['state'], None, 'effect')),
            profile,
        ),
    }

    def another(path):
        """A copy of a data file with one byte more."""
        out = here / f'another_{path.name}'
        out.write_bytes(path.read_bytes() + b'\n')
        return out

    tape = chain['surge_fx'][0]
    THINGS = {
        'program: fluidsynth': (cfg['fluidsynth'], 'sha256', hx('b')),
        'program: ffmpeg': (cfg['ffmpeg'], 'sha256', hx('b')),
        'program: surge': (cfg['surge'], 'sha256', hx('b')),
        'program: surge fx': (cfg['surge_fx'], 'sha256', hx('b')),
        'program: pedalboard': (cfg['pedalboard'], 'sha256', hx('b')),
        'program: sfizz': (cfg['sfizz'], 'sha256', hx('b')),
        'program: vst3': (cfg['vst3']['synth'], 'executable_sha256', hx('b')),
        'numpy': (np, '__version__', 'another'),
        'data: bank': (bank, 'sha256', hx('b')),
        'data: erhu bank': (cfg, 'erhu', hx('b')),
        'data: sfizz instrument': (instrument, 'files', hx('b')),
        'computer: its memory': (computer, 'memory', 1e9),  # half of it does not hold an SFZ part read whole
        'computer: memory to spare': (computer, 'memory', 65e9),  # (in no row: how the samples are read stays)
        'data: surge patch': (patch, 'sha256', hx('b')),
        'data: synth presets': (synth, 'PRESETS_FILE', another(synth.PRESETS_FILE)),
        'data: surge presets': (surge, 'PRESETS_FILE', another(surge.PRESETS_FILE)),
        'data: surge fx table': (surgefx, 'TABLE_FILE', another(surgefx.TABLE_FILE)),
        # a release that puts another lite edition of a bank in the lock: the one this configuration names is no longer known
        'data: lite banks': (editions.lite_hashes(), guitar, hx('b')),
        'data: erhu preset': (erhu_preset, 'program', 111),
        'data: erhu family': (erhu_family, 'periods', erhu_family['periods'] + 1),
        'data: its family': (table['families'][family], 'periods', table['families'][family]['periods'] + 1),
        'project: surge chain': (tape, 'type', 'chorus'),
        'project: vst3 state': (state, 'state', hx('b')),
    }
    # what looks for files on the disk is not what is tried here
    away = (
        held(vst3, 'locate', lambda cfg, name: ('p', 'b', None, 'l')),
        held(vst3, 'check_state', lambda *a, **k: 's'),
        held(vst3, 'events', lambda *a, **k: []),
        held(sfizz, 'instrument', lambda cfg, name: placed),
        held(sfizz, 'verify', lambda entry, name: dict(instrument)),
        held(sfizz, 'program', lambda cfg: 'sfizz_render'),
        held(audio, 'soundfont_for', lambda cfg, t: ('guitar', cfg['guitar'])),
        held(
            characters,
            'needed',
            lambda needs, cfg, tid: ({'path': "the erhu's bank", 'sha256': cfg['erhu']}, {'samples': []}),
        ),
        held(table, 'presets', [{'soundfont': 'mine', 'bank': 0, 'program': 40, 'name': 'p0', 'family': family}]),
    )
    code = engine = None

    def keys():
        nonlocal code, engine
        code, engine = render.synthesis_hash(), render.engine_hash()
        return {name: key() for name, (key, _) in ROWS.items()}

    return types.SimpleNamespace(rows=ROWS, things=THINGS, away=away, keys=keys, every=every)


def every_key_holds_what_its_kept_thing_is_made_of(S):
    # Each key of the cache is worked out with everything it is made of, then again after one thing at a time is
    # changed: the code of one file, one program's or bank's hash, one value from a table.  The keys whose row names
    # that thing must move and no other.  So a file or a value left out of a key fails, and so do one hashed another
    # way, one read and then dropped, and one too many (a key that moves without need makes a varying effect's take
    # anew, which is kept under its part's key).
    from musiclib import codekey, render

    here = S['work'] / 'cache_keys'
    here.mkdir(exist_ok=True)
    fixtures = key_fixtures(here)
    ROWS, THINGS, away, keys, every = fixtures.rows, fixtures.things, fixtures.away, fixtures.keys, fixtures.every
    opened, watching = [], []

    def watch(event, args):
        """A hook stays as long as the process does: this one looks only while `watching` holds something."""
        if watching and event == 'open' and isinstance(args[0], (str, bytes)) and os.fsdecode(args[0]).endswith('.py'):
            opened.append(os.fsdecode(args[0]))

    with contextlib.ExitStack() as stack:
        for a in away:
            stack.enter_context(a)
        # an import is followed in whichever form it stands
        forms = here / 'forms'
        forms.mkdir(exist_ok=True)
        for m in 'bcdefgh':
            (forms / f'{m}.py').write_text('', encoding='utf-8')
        (forms / 'a.py').write_text(
            'from . import b, c as x\nfrom .d import y\nimport os, musiclib.e as z\nfrom musiclib import f\n'
            'from musiclib.g import w\nfrom os import path\nimport h\n',
            encoding='utf-8',
        )
        followed = render.module_closure(['a.py'], forms)
        assert followed == [f'{m}.py' for m in 'abcdefg'], followed
        for name in sorted(every):
            tree = ast.parse((SCRIPTS / ('' if name in HOSTS else 'musiclib') / f'{name}.py').read_bytes())
            now = {m for node in ast.walk(tree) for m in render.siblings(node)}
            assert now == READS.get(name, now), (
                f'{name}.py imports {sorted(now ^ READS[name])} otherwise than READS says'
            )
            tops = {a.name.split('.')[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
            tops |= {n.module.split('.')[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and not n.level}
            beside = {t for t in tops - {'musiclib'} if (SCRIPTS / f'{t}.py').is_file() or (SCRIPTS / t).is_dir()}
            assert beside <= BESIDE.get(name, set()), (
                f'{name}.py imports {sorted(beside)} from scripts/, which no key holds: put it in musiclib'
            )
        closure = render.module_closure(render.SYNTHESIS)
        assert {Path(m).stem for m in closure} == CLOSURE, sorted({Path(m).stem for m in closure} ^ CLOSURE)
        # (read from the files each time)
        stack.enter_context(held(render, 'module_closure', lambda names: closure))
        before = keys()
        # every digest is known by now: a code file opened here goes into a key by its bytes, which a comment would move
        sys.addaudithook(watch)
        watching.append(True)
        try:
            again = keys()
        finally:
            watching.clear()
        assert again == before, 'a key that does not repeat'
        assert not opened, f'a key reads code by its bytes and not by codekey: {sorted(set(opened))}'
        assert set().union(*(row for _, row in ROWS.values())) - every <= set(THINGS), (
            'a row names a thing the check does not change'
        )
        files = sorted([*(SCRIPTS / 'musiclib').glob('*.py'), *SCRIPTS.glob('*.py')])
        changes = [(p.stem, codekey._known, p.resolve(), 'another digest') for p in files] + [
            (thing, *how) for thing, how in THINGS.items()
        ]
        wrong = []
        for thing, holder, name, value in changes:
            with held(holder, name, value):
                now = keys()
            for row, (_, made_of) in ROWS.items():
                if (now[row] != before[row]) != (thing in made_of):
                    wrong.append(f'{row}: {"does not move" if thing in made_of else "moves"} with {thing}')
        assert not wrong, '; '.join(wrong[:12]) + (f' and {len(wrong) - 12} more' if len(wrong) > 12 else '')
        assert keys() == before
    # and from a process's start: a byte hash worked out once as a module is loaded, or on a key's first use, was read
    # before the watch above began (the digests made here first, so that codekey reads no file there, nor the closure's
    # reading of imports)
    files_known = [*(SCRIPTS / 'musiclib').glob('*.py'), *SCRIPTS.glob('*.py')]
    cold = here / 'cold'
    cold.mkdir(exist_ok=True)
    reads = cold_reads({str(f.resolve()): codekey.code_digest(f) for f in files_known}, closure, cold)
    assert reads == [], f'read by their bytes in a cold process: {reads[:6]}'
    return {'keys': len(ROWS), 'things changed': len(changes)}


def own_config(S, name, **banks):
    """The configuration with `banks` ({name: path}) for its named ones, its programs by their absolute paths."""
    work, config = S['work'], S['config']
    cfg = json.loads(Path(config).read_text(encoding='utf-8'))
    for key in ('fluidsynth', 'ffmpeg', 'soundfont'):
        value = Path(cfg[key]['path'])
        cfg[key]['path'] = str(value if value.is_absolute() else Path(config).resolve().parent / value)
    cfg['soundfonts'] = {k: {'path': str(v), 'sha256': file_hash(v)} for k, v in banks.items()}
    save_json(work / name, cfg)
    return work / name


def small_piece(S, *parts):
    """Two bars of the example with `parts` in place of its own."""
    p = S['p']
    q = copy.deepcopy(p)
    q['clock'] = {'bars': 2, 'meter': [4, 4], 'tempo': [[0, 120]], 'tail_seconds': 1}
    q['sections'] = [{'id': 'a', 'start_bar': 0, 'bars': 2, 'intent': 'A few notes'}]
    q['mix'] = {'chain': 'bus', 'dynamics': 'wide', 'target_lufs': -20}
    q['tracks'] = list(parts)
    return q


def small_part(S, ident, like=0, perf=None, **fields):
    """A part of four notes made from the example's track `like`, `perf` added to its performance."""
    p = S['p']
    t = copy.deepcopy(p['tracks'][like])
    for k in ('character', 'reverse', 'strings', 'key_map'):
        t.pop(k, None)
    notes = (
        t['notes'][:4]
        if t.get('drums')
        else [{'id': f'n{i}', 'on': 2 * i, 'duration': 1.5, 'pitch': x} for i, x in enumerate((60, 64, 67, 62))]
    )
    t.update(
        id=ident,
        notes=notes,
        performance={'notes': {n['id']: {'velocity': 80} for n in notes}, **(perf or {})},
        **fields,
    )
    t['mix'] = {'level_dbfs': -24, **fields.get('mix', {})}
    return t


def words_keep_the_cache_and_a_change_of_code_does_not(S):
    # A copy of the skill renders a small piece, then again on the same cache after the words of every code file and the
    # layout of one changed: every part, stem and bank comes from the cache.  After one change of the code that plays notes backwards, and of
    # nothing else, the reversed part is made again and is what a render on a new cache gives.
    work, xf_bank = S['work'], S['xf_bank']
    here = work / 'cache_words'
    here.mkdir(exist_ok=True)
    skill, nest = here / 'skill', here / 'nest'
    for d in ('a/work', 'a/kept', 'evals'):
        (nest / d).mkdir(parents=True)
    # a work folder inside what is copied
    copied(nest, nest / 'a' / 'work' / 'copy', (nest / 'a' / 'work').resolve())
    assert sorted(p.name for p in (nest / 'a' / 'work' / 'copy').rglob('*')) == ['a', 'kept']
    copied(SCRIPTS.parent, skill, work)
    table = skill / 'references' / 'characters.json'
    known = json.loads(table.read_text(encoding='utf-8'))
    known['presets'].append(listed)
    table.write_text(json.dumps(known, ensure_ascii=False), encoding='utf-8')
    cfg = own_config(S, 'cache_words_config.json', xf=xf_bank())
    save_json(
        here / 'song.json',
        small_piece(
            S,
            small_part(S, 'plain', **held_note),
            small_part(S, 'back', reverse=True, **held_note),
            small_part(S, 'own', character={'seed': 'a word more'}, **held_note),
            small_part(S, 'surge', engine='surge', surge={'preset': 'juno_60_strings'}),
        ),
    )

    def played(out, cache='cache'):
        r = subprocess.run(
            [
                sys.executable,
                '-B',
                '-X',
                'utf8',
                str(skill / 'scripts' / 'studio.py'),
                'render',
                str(here / 'song.json'),
                '--config',
                str(cfg),
                '--output',
                str(here / out),
                '--cache',
                str(here / cache),
                '--draft',
            ],
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
        )
        assert r.returncode == 0, (out, (r.stderr or r.stdout)[-1500:])
        return rows(here / out)

    first = played('first')
    code = skill / 'scripts'
    for f in [*(code / 'musiclib').glob('*.py'), *code.glob('*.py')]:
        f.write_bytes(b'# a word before\n' + f.read_bytes() + b'\n\n# and a word after\n')
    layout = code / 'musiclib' / 'layered.py'
    layout.write_bytes(layout.read_bytes().replace(b'\r\n', b'\n').replace(b'\n', b'\r\n'))
    again = played('again')
    made = {
        k: [
            n
            for n, yes in (
                ('take', not r['cache_hit']),
                ('stem', not r['stem_reused']),
                ('bank', 'character' in r and not r['character']['reused']),
            )
            if yes
        ]
        for k, r in again.items()
    }
    assert not any(made.values()), f'made again after a change of words: {made}'
    # three times the fade for the reversed part, set at the module's end: its own line may be laid out in any way
    raw = code / 'musiclib' / 'rawtake.py'
    raw.write_bytes(raw.read_bytes() + b'\n\nREVERSE_FADE_S *= 3\n')
    warm, cold = played('warm'), played('cold', 'cache_cold')
    assert warm['back']['raw_sha256'] == cold['back']['raw_sha256'] != first['back']['raw_sha256'], (
        first['back'],
        warm['back'],
        cold['back'],
    )
    assert warm['own']['character']['reused'] and not cold['own']['character']['reused'], (
        "the bank is none of the reversed part's code"
    )
    for name in ('plain', 'own'):
        assert first[name]['raw_sha256'] == warm[name]['raw_sha256'] == cold[name]['raw_sha256'], name
    return {
        'parts from the cache after a change of words': len(again),
        'surge': first['surge']['surge']['rendered_with'],
    }


def what_makes_a_kept_take_stands_in_its_key(S):
    # While raw takes, a character's small bank and a Surge XT Effects chain's take are made, every function of the
    # skill that runs, and every program that starts, is named: one that stands in no file of the thing's key, and a
    # program the key holds no hash of, could change the sound and leave the old one in use.
    work, config, render, xf_bank = S['work'], S['config'], S['render'], S['xf_bank']
    from musiclib import audio, characters, files, render as renderer, sf3, surgefx

    here = work / 'cache_makers'
    here.mkdir(exist_ok=True)
    programs = audio.load_config(config)
    banks, lite = (
        {'xf': xf_bank(), 'looped': layered_bank(here / 'looped.sf2', looped=True)},
        sf3.has_encoder(programs['ffmpeg']['path']),
    )
    if lite:
        banks['xf_lite'] = here / 'xf_lite.sf3'
        sf3.convert(banks['xf'], banks['xf_lite'], programs['ffmpeg']['path'], jobs=1)
    cfg = own_config(S, 'cache_makers_config.json', **banks)
    swell = {'dynamics': [[0, 30], [8, 120]]}
    made_over = ('glass', 'toward_erhu')
    players = {
        'own': {'seed': 'named'},
        **{m: {'makeover': m, 'purpose': 'every function of it runs'} for m in made_over},
    }
    parts = [
        small_part(S, 'plain', **held_note),
        small_part(S, 'back', reverse=True, **held_note),
        small_part(S, 'guitar', strings=[40, 45, 50, 55, 59, 64], **held_note),
        small_part(S, 'robin', perf={'round_robin': True}, **held_note),
        small_part(S, 'kit', like=3),
        small_part(S, 'additive', like=2),
        small_part(S, 'noise', engine='noise'),
        small_part(S, 'synth', engine='synth', synth={'preset': 'warm_pad'}, mix={'surge_fx': [{'type': 'tape'}]}),
        small_part(S, 'machine', like=3, engine='drum_synth', kit={'style': '808'}),
        small_part(S, 'takes', perf=swell, **held_note),
        small_part(
            S, 'cross', perf={**swell, 'dynamics_mode': 'crossfade', 'legato': {'mode': 'crossfade'}}, **held_note
        ),
        *(
            small_part(
                S,
                c,
                **{**held_note, 'soundfont': 'looped', 'patch': {'bank': 0, 'program': 40}, 'program': 40},
                character=how,
            )
            for c, how in players.items()
        ),
        small_part(S, 'surge', engine='surge', surge={'preset': 'juno_60_strings'}),
    ]
    if lite:
        parts.append(small_part(S, 'lite', perf=swell, **{**held_note, 'soundfont': 'xf_lite'}))
    for n, string in zip(parts[2]['notes'], (3, 2, 1, 3)):
        n['string'] = string
    for t in parts:
        if t['engine'] != 'soundfont':
            for k in ('program', 'bank', 'patch'):
                t.pop(k, None)
    save_json(here / 'song.json', small_piece(S, *parts))
    state, ran, started, hashes, names, inside = threading.local(), {}, {}, {}, {}, {}
    top = str(SCRIPTS / 'musiclib').lower() + os.sep

    def name_of(code):
        """`module.function` of a code object of the skill, what is nested in a function (a lambda, a comprehension)
        by that function, as Python names it from 3.11 (co_qualname) and an earlier one does not; None for a
        module's own body and for other code."""
        file = code.co_filename
        if not file.lower().startswith(top) or code.co_name == '<module>':
            return None
        if file not in inside:
            inside[file] = [
                (min(n.lineno, *(d.lineno for d in n.decorator_list or [n])), n.end_lineno, n.name)
                for n in ast.parse(Path(file).read_bytes()).body
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
            ]
        return f'{Path(file).stem}.' + next(
            (name for first, last, name in inside[file] if first <= code.co_firstlineno <= last), code.co_name
        )

    def named(frame, event, arg):
        on = getattr(state, 'on', None)
        if event != 'call' or on is None:
            return
        code = frame.f_code
        if code not in names:
            names[code] = name_of(code)
        if names[code]:
            ran.setdefault(on, set()).add(names[code])

    class Popen(subprocess.Popen):
        def __init__(self, args, *a, **k):
            if getattr(state, 'on', None):
                started.setdefault(state.on, set()).add(
                    next((x for x in map(str, args) if x.endswith('_host.py')), str(args[0]))
                )
            super().__init__(args, *a, **k)

    stage, replace, build, identity = files.stage_name, files.replace, characters.build, renderer.synthesis_identity
    kept, keep = surgefx._kept_take, surgefx._keep_take

    def opened(path, suffix, *a, **k):
        out = stage(path, suffix, *a, **k)
        if Path(path).name == 'raw.wav':
            state.on = 'take', sys._getframe(1).f_locals['t']['id']
        return out

    def closed(source, target, *a, **k):
        if Path(target).name == 'raw.wav':
            state.on = None
        return replace(source, target, *a, **k)

    def built(*a, **k):
        state.on = 'bank', 'every character'
        try:
            return build(*a, **k)
        finally:
            state.on = None

    def looked(folder, key, frames, track):
        out = kept(folder, key, frames, track)
        if out is None:
            state.on = 'chain', track['id']
        return out

    def stored(*a, **k):
        state.on = None
        return keep(*a, **k)

    def keyed(piece, clock, t, deps, *a, **k):
        hashes[t['id']] = deps
        return identity(piece, clock, t, deps, *a, **k)

    table = characters.table()
    was = sys.getprofile()
    with contextlib.ExitStack() as stack:
        for how in (
            (files, 'stage_name', opened),
            (files, 'replace', closed),
            (characters, 'build', built),
            (surgefx, '_kept_take', looked),
            (surgefx, '_keep_take', stored),
            (renderer, 'synthesis_identity', keyed),
            (subprocess, 'Popen', Popen),
            (
                table,
                'presets',
                table['presets']
                + [{'soundfont': 'looped', 'bank': 0, 'program': 40, 'name': 'p0', 'family': 'strings'}],
            ),
            *(
                (table['makeovers'][m], 'presets', table['makeovers'][m]['presets'] + [['looped', 0, 40]])
                for m in made_over
            ),
            (
                table['makeovers']['toward_erhu'],
                'needs',
                {'soundfont': 'looped', 'bank': 0, 'program': 40, 'name': 'p0'},
            ),
        ):
            stack.enter_context(held(*how))
        threading.setprofile(named)
        sys.setprofile(named)
        try:
            render(here / 'song.json', here / 'out', cfg, here / 'cache', draft=True, jobs=1)
        finally:
            sys.setprofile(was)
            threading.setprofile(None)
    in_key = {'take': CLOSURE, 'bank': {'characters', 'sms', 'sf2', 'makeover'}, 'chain': {'surgefx'}}
    allowed = {'take': set(), 'bank': BOOKS | ANSWERS, 'chain': BOOKS | STARTS | ONWARD}
    strange = [
        f'{what} {who}: {f}'
        for (what, who), fs in ran.items()
        for f in sorted(fs)
        if f.split('.')[0] not in in_key[what]
        and f not in allowed[what]
        and f'{f.split(".")[0]}.*' not in allowed[what]
    ]
    assert not strange, f'in no file of its key: {strange[:20]}'
    deps = {
        str(programs['fluidsynth']['path']): lambda d: d.get('fluidsynth') == programs['fluidsynth']['sha256'],
        str(programs['ffmpeg']['path']): lambda d: d.get('decoder') == programs['ffmpeg']['sha256'],
        str(SCRIPTS / 'surge_host.py'): lambda d: bool(d.get('surge', {}).get('surge')),
    }
    unkept = [
        f'{what} {who}: {x}'
        for (what, who), xs in started.items()
        for x in xs
        if not (
            x.endswith('surgefx_host.py') if what == 'chain' else what == 'take' and x in deps and deps[x](hashes[who])
        )
    ]
    assert not unkept, f'a program its key holds no hash of: {unkept}'
    assert {who for what, who in ran if what == 'take'} == {t['id'] for t in parts} and (
        'bank',
        'every character',
    ) in ran, sorted(ran)
    assert {'makeover.rebuild', 'makeover.survey_job', 'sms.rebuild_job'} <= ran['bank', 'every character'], (
        'a character or a makeover was not rebuilt here'
    )
    assert not lite or str(programs['ffmpeg']['path']) in started['take', 'lite'], started.get(('take', 'lite'))
    return {
        'takes': sum(1 for w, _ in ran if w == 'take'),
        'functions': len(set().union(*ran.values())),
        'a chain varied': ('chain', 'synth') in ran,
    }


# The checks of this area by name: CHECKS whatever the configuration, CONFIG_CHECKS only with one.
CHECKS = {
    'a_key_reads_the_code_and_not_the_words': a_key_reads_the_code_and_not_the_words,
    'every_key_holds_what_its_kept_thing_is_made_of': every_key_holds_what_its_kept_thing_is_made_of,
}
CONFIG_CHECKS = {
    'words_keep_the_cache_and_a_change_of_code_does_not': words_keep_the_cache_and_a_change_of_code_does_not,
    'what_makes_a_kept_take_stands_in_its_key': what_makes_a_kept_take_stands_in_its_key,
}
