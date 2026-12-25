"""selfcheck.py's checks of one area. Every kind of part in every command: one piece that holds each engine the model
knows and each thing a plugin can give a piece, taken by every command that reads a piece or a render.

Each check is a function of S, named in CHECKS (whatever the configuration) or CONFIG_CHECKS (only with one); S holds
selfcheck.checks' work folder, configuration, judging helpers and bank fixture.  Paths are the scripts folder's
(SCRIPTS)."""

import copy
import importlib.util
import json
import os
import re
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from musiclib import audition, pluginstall, plugins, surge
from musiclib.model import ENGINES, save_json, validate

SCRIPTS = Path(__file__).resolve().parents[1]  # the skill's scripts folder, selfcheck.py's own

# The parts of the piece, each (its engine, what of a plugin it takes, its sound as audition's --sounds and start's
# --part name it).  A new engine, or a new thing a plugin gives a piece, gets a part here.
KINDS = {
    'keys': ('soundfont', None, None),  # the configuration's own bank
    'bank': ('soundfont', 'bank', 'soundfont:test-pack:piano:0:0'),
    'reed': ('synth', 'preset', 'synth:test-pack:reed'),
    'pad': ('synth', 'effect', 'synth:warm_pad'),
    'lead': ('plugin', 'engine', 'plugin:tone-pack:tone'),
    'own': ('surge', 'surge', 'surge:test-pack:lead'),
    'stab': ('surge', None, 'surge:butter'),
    'host': ('vst3', None, 'vst3:surge_vst3'),
    'reeds': ('sfizz', None, 'sfizz:tone'),
    'box': ('sfizz', 'bank', 'sfizz:test-pack:box'),
    'kit': ('drum_synth', None, 'drum_synth:808'),
    'air': ('noise', None, None),
    'voice': ('additive', None, None),
    'rec': ('clips', None, None),
}
NEEDS_SURGE = ('own', 'stab', 'host')
# What each thing a plugin provides is to a piece: the reference that names it (plugins.REFERENCE_KINDS), `asked` where
# a review reads the piece for it, or None where a piece names nothing of it (written into it as its own, or no part of
# it).
PROVIDED = {
    'styles': 'style',
    'vocabulary': None,
    'synth_presets': 'preset',
    'effects': None,
    'lineups': None,
    'patterns': None,
    'banks': 'bank',
    'surge_patches': 'surge',
    'guides': None,
    'commands': None,
    'functions': None,
    'review': 'asked',
    'engines': ('engine', 'effect'),
}
# The commands that take a piece or a render, each run below, and those that take neither: they write or read a
# configuration, a library or a plugin, draw a piece's words, or hand a plugin the paths it asked for.  A new command
# goes into the one, with its cells, or into the other.
TAKES_A_PIECE = {
    'analyze',
    'audition',
    'clean',
    'compare',
    'export-midi',
    'inspect-midi',
    'plugin',
    'profile',
    'render',
    'review',
    'revise',
    'round',
    'start',
    'still',
    'validate',
    'video',
    'vst3',
}
TAKES_NONE = {
    'add-sfz',
    'add-soundfont',
    'add-tool',
    'add-vst3',
    'configure',
    'doctor',
    'effects',
    'install',
    'instruments',
    'run',
    'sounds',
    'vocabulary',
    'words',
}
# The cells that are refused, each with words of its one ERROR line.  Every other cell passes.
OFF = (
    'which this configuration does not enable; no version of it is installed here, and its pin does not say where it came '
    'from: studio.py plugin add installs one'
)
NO_CONFIGURATION = 'give --config naming a configuration where it is'
REFUSED = {
    'validate, the whole without its plugins': OFF,
    'render, the whole without its plugins': OFF,
    'round, the whole without its plugins': OFF,
    'validate, the whole without a configuration': NO_CONFIGURATION,
    'revise rec': 'rec plays audio files and holds no notes: revise changes one note',
    'audition rec': "rec plays audio files and holds no notes: audition plays a part's notes on other sounds",
    'audition kit': 'audition plays pitched parts',
    'audition air': 'audition plays pitched parts',
}


def every_command_and_kind_is_in_the_table(S):
    """The table of the check below names every command of studio.py, every engine a part can have, and every thing a
    plugin provides: one added to the skill fails here until its cells, or its place among those without any, are
    written."""
    import studio

    commands = set(studio.COMMANDS) | set(studio.PROJECT_COMMANDS)
    assert not TAKES_A_PIECE & TAKES_NONE and TAKES_A_PIECE | TAKES_NONE == commands, commands ^ (
        TAKES_A_PIECE | TAKES_NONE
    )
    engines = {engine for engine, *_ in KINDS.values()}
    assert engines == set(ENGINES), engines ^ set(ENGINES)
    # and audition is given every sound its --sounds takes, by the table's own words for it
    said = {sound.split(':')[0] for _, _, sound in KINDS.values() if sound}
    refused = {'vst3', 'drum_synth'}
    for kind in sorted(refused):
        try:
            audition.parse_sound(f'{kind}:x')
            raise AssertionError(f'audition takes {kind}: its cells are not run')
        except ValueError:
            pass
    assert set(LISTENED) == said - refused, (LISTENED, said)
    assert set(PROVIDED) == set(plugins.PROVIDES), set(PROVIDED) ^ set(plugins.PROVIDES)
    given = {x for v in PROVIDED.values() if v for x in (v if isinstance(v, tuple) else (v,))} - {'asked'}
    taken = {of_plugin for _, of_plugin, _ in KINDS.values() if of_plugin} | {'style'}
    assert given == taken == set(plugins.REFERENCE_KINDS), (given, taken)
    return {'commands': len(commands), 'engines': len(engines), 'provided': len(PROVIDED)}


def _run(folder, script, *argv):
    env = {k: v for k, v in os.environ.items() if k != 'MUSIC_SKILL_CONFIG'}
    return subprocess.run(
        [sys.executable, str(SCRIPTS / script), *map(str, argv)],
        cwd=folder,
        capture_output=True,
        text=True,
        encoding='utf-8',
        errors='replace',  # a message in the console's code page (Windows' own, in its language) shown, not lost
        env=env,
        stdin=subprocess.DEVNULL,
    )


def _players(work, cfg_file, with_vst3):
    """The configuration with an SFZ instrument played by a stand-in for sfizz_render, and with Surge XT once more as a
    VST3 plugin where the configuration can host one."""
    from musiclib import sfizz
    from musiclib.audio import absolute_paths, load_config
    from musiclib.model import file_hash

    from . import plugins as fixtures

    prog = fixtures.make_stand_in(work / 'sfizz_stand_in')
    cfg = json.loads(Path(cfg_file).read_text(encoding='utf-8'))
    cfg = absolute_paths(cfg, Path(cfg_file).resolve().parent, cfg_file)
    about = {'version': 'stand-in', 'license': 'MIT', 'source': 'selfcheck'}
    cfg['sfizz'] = {'path': str(prog), 'sha256': file_hash(prog), **about}
    library = fixtures.make_sfz_library(work / 'sfz_library')
    cfg['sfz_instruments'] = {'tone': sfizz.register(library, 'Programs/main.sfz', 'CC0-1.0', 'selfcheck')}
    out = work / 'cfg_players.json'
    save_json(out, cfg)
    if not with_vst3:
        return out
    hosted = work / 'cfg_hosted.json'
    argv = [*fixtures.vst3_args(load_config(cfg_file)['surge']['path']), '--name', 'surge_vst3', '--license']
    argv += ['GPL-3.0-or-later', '--source', 'the configured Surge XT', '--config', out, '--output', hosted]
    r = _run(work, 'studio.py', 'add-vst3', *argv)
    assert r.returncode == 0, r.stderr[-800:]
    return hosted


def _packs(work, cfg_file, synth):
    """The configuration with three test plugins: one of data (a style, a synth preset, a bank as a SoundFont and one
    for sfizz, both fetched from a stand-in archive, and a Surge XT patch, measured as the catalog measured the same
    file), one whose code plays a part and an effect, and one whose code asks review's questions."""
    from argparse import Namespace

    import studio

    from . import plugins as fixtures

    archive = fixtures._bank_archives(work)['zip']
    banks = {'piano': fixtures._bank_recipe('zip', archive)}
    banks['box'] = fixtures._bank_recipe('zip', archive, plays='sfizz')
    entries = lambda rows: json.dumps(
        {'entries': [{'id': i, 'basis': 'taste', 'sources': [], 'entry': e} for i, e in rows.items()]}
    ).encode()

    def data(held):
        held['banks.json'] = entries(banks)
        if synth:
            own = surge.presets()['presets']['butter']
            row = next(r for r in surge.catalog().values() if r['sha256'] == own['sha256'])
            held['patches/lead.fxp'] = (Path(synth['patches']) / own['patch']).read_bytes()
            patch = {'file': 'patches/lead.fxp', 'role': 'lead', 'transpose': 0}
            held['surge_patches.json'] = entries({'lead': patch | {k: row[k] for k in plugins.PATCH_MEASURED}})

    at = [Path(cfg_file)]

    def step(name, make):
        out = work / f'cfg_{len(at)}_{name}.json'
        make(at[-1], out)
        at.append(out)

    def install(name, make, **how):
        src = make(work / f'src_{name}', name, **how)
        step(name, lambda cfg, out: pluginstall.add(str(src), cfg, out, work / 'home', yes=True))

    install('test-pack', fixtures.make_pack, tweak=data)
    for bank in banks:
        served = fixtures._bank_transport({banks[bank]['source']['url']: archive})
        ask = {'name': 'test-pack', 'bank': bank, 'into': work / f'bank_{bank}', 'yes': True}
        step(bank, lambda cfg, out: studio.plugin_fetch(Namespace(**ask, config=cfg, output=out), served))
    for name, make in (('tone-pack', fixtures.make_tone_pack), ('asks-pack', fixtures.make_reviewer_pack)):
        install(name, make)
        step(f'{name}_on', lambda cfg, out: pluginstall.enable(name, cfg, out, code=True))
    return at[-1]


def _piece(folder, cfg, kinds):
    """The piece of `kinds`, two bars, as its script saves it (song_unset.json: its VST3 part has no sound yet)."""
    from make_example import example
    from musiclib.builder import Song

    from . import clips as sounds

    core = next(t for t in example()['tracks'] if t['engine'] == 'soundfont' and not t.get('drums'))
    recorded = folder / 'clips' / 'take 1.wav'
    sounds.write_wav(recorded, sounds.tone(1.5, 330))
    clip = {'file': 'clips/take 1.wav', 'sha256': sounds._sha_of(recorded), 'at': {'bar': 1, 'beat': 2}}
    soften = {'effect': 'tone-pack:soften', 'settings': {'amount': 0.5}}
    play = {
        'keys': ('harmony', {k: core[k] for k in ('soundfont', 'patch', 'program', 'bank') if k in core}),
        'bank': ('harmony', {'soundfont': 'test-pack:piano', 'patch': {'bank': 0, 'program': 0}}),
        'reed': ('countermelody', {'synth': {'preset': 'test-pack:reed'}}),
        'pad': ('harmony', {'synth': {'preset': 'warm_pad'}, 'mix': {'plugin_fx': [soften]}}),
        'lead': ('melody', {'plugin': {'engine': 'tone-pack:tone', 'settings': {}}}),
        'own': ('melody', {'surge': {'preset': 'test-pack:lead'}}),
        'stab': ('rhythm', {'surge': {'preset': 'butter'}}),
        'host': ('harmony', {'vst3': {'plugin': 'surge_vst3'}}),
        'reeds': ('countermelody', {'sfizz': {'instrument': 'tone'}}),
        'box': ('harmony', {'sfizz': {'instrument': 'test-pack:box'}}),
        'kit': ('drums', {'drums': True}),
        'air': ('texture', {}),
        'voice': ('texture', {}),
        'rec': ('texture', {'clips': [clip]}),
    }
    song = Song('Every Kind', bars=2, tempo=100, config=str(cfg))
    song.section('a', 1, 'a section')
    song.section('b', 1, 'another')
    song.project['style'] = {'primary': 'test-pack:rag/stride'}
    enabled = plugins.snapshot_for(cfg).plugins
    for name in ('test-pack', 'tone-pack', 'asks-pack'):
        song.pin(name, **enabled[name].pin())
    for i, tid in enumerate(kinds):
        role, fields = play[tid]
        part = song.part(tid, role, engine=KINDS[tid][0], **fields)
        for k in range(0 if tid == 'rec' else 4):
            part.note(1 + k // 2, 1 + 2 * (k % 2), 38 if tid == 'kit' else 60 + (0, 4, 7, 12)[(i + k) % 4], 2)
    song.save(folder / 'song_unset.json')


def every_kind_in_every_command(S):
    """One piece with a part of every engine and every thing a plugin gives a piece, in a folder whose name holds a
    space, a quote and another script, every path given relative to it: each command that takes a piece or a render
    takes it, as pinned, pinned at another version of its plugins, and, for the parts that need no plugin to sound,
    without its plugins and without a configuration; or refuses it in the words of the table (REFUSED).  What a command
    writes names every part, is read again where it is a piece, and holds no token of the render's own and no path of
    this computer's."""
    if not S.get('config'):
        raise AssertionError('needs a configuration')
    from musiclib.audio import load_config

    work = Path(S['work']).resolve() / 'every_kind'
    work.mkdir()
    base = load_config(S['config'])
    synth = base.get('surge') if surge.installed(base) else None
    hosts = bool(synth and base.get('pedalboard'))
    kinds = [k for k in KINDS if (synth or k not in NEEDS_SURGE) and (hosts or k != 'host')]
    alone = _players(work, S['config'], hosts)  # what plays the piece's own sounds, with none of its plugins
    full = _packs(work, alone, synth)
    folder = work / "O'Brien \u92fc\u7434 piece"
    folder.mkdir()
    _piece(folder, full, kinds)
    cells, lock = {}, threading.Lock()

    def cell(name, script, *argv):
        r = _run(folder, script, *argv)
        error = next((x for x in r.stderr.splitlines() if x.startswith('ERROR: ')), None)
        said = 'ok' if r.returncode == 0 else f'exit {r.returncode}: {r.stderr[-1500:]}'
        if r.returncode == 2 and error and 'Traceback' not in r.stderr:
            said = error
        with lock:
            assert name not in cells, name
            cells[name] = {'said': said, 'printed': r.stdout + r.stderr, 'command': argv[0]}
        return said == 'ok'

    def chain(steps):
        """Steps one after another, as far as each passes: (name, script, arguments...)."""
        for name, script, *argv in steps:
            if not cell(name, script, *argv):
                break

    def at_once(chains):
        with ThreadPoolExecutor(max(2, min(8, (os.cpu_count() or 4) // 3))) as pool:
            list(pool.map(chain, chains))

    here = lambda path: os.path.relpath(path, folder)
    ON, ALONE, STUDIO, EXCERPT = ['--config', here(full)], ['--config', here(alone)], 'studio.py', 'excerpt.py'
    # the VST3 part's sound first: the command that sets it writes the piece the others take
    if hosts:
        how = ['--project', 'song_unset.json', '--part', 'host', '--sound', 'as it loads', '--output', 'song.json']
        assert cell('vst3 setup', STUDIO, 'vst3', 'setup', 'surge_vst3', *how, *ON), cells
    else:
        os.replace(folder / 'song_unset.json', folder / 'song.json')
    song = json.loads((folder / 'song.json').read_text(encoding='utf-8'))
    refs = {kind for rows in plugins.reference_kinds(song).values() for _, kind in rows}
    assert refs == set(plugins.REFERENCE_KINDS) - ({'surge'} if not synth else set()), refs
    note = song['tracks'][0]['notes'][0]['id']
    older = copy.deepcopy(song)
    for pin in older['plugins'].values():
        pin.update(version='0.0.9', manifest_sha256='0' * 64)
    needs = [k for k in kinds if KINDS[k][1] in plugins.NEEDS_PLUGIN]
    light = {**song, 'tracks': [t for t in song['tracks'] if t['id'] not in needs]}
    light['plugins'] = {k: v for k, v in song['plugins'].items() if k != 'tone-pack'}
    core = {k: v for k, v in song.items() if k not in ('plugins', 'style')}  # a piece that names no plugin
    core['tracks'] = [t for t in song['tracks'] if t['id'] == 'keys']
    version_2 = lambda p: {**p, 'performance': {**(p.get('performance') or {}), 'version': 2}}
    made = {'older': older, 'light': light, 'core': core, 'song_v2': version_2(song), 'core_v2': version_2(core)}
    for name, project in made.items():
        save_json(folder / f'{name}.json', project)

    # what reads the score alone, of each piece in each state
    cut = ['--first-bar', '1', '--bars', '1', '--output']
    change = ['--track', 'keys', '--note', note, '--velocity', '70', '--output']
    states = {
        'as pinned': ('song.json', ON, 'on'),
        'pinned at another version': ('older.json', ON, 'older'),
        'without its plugins': ('light.json', ALONE, 'light'),
        'without a configuration': ('light.json', [], 'none'),
    }
    reading = []
    for state, (p, C, n) in states.items():
        cell_of = lambda command, *argv, script=STUDIO: (f'{command}, {state}', script, *argv)
        reading += [
            [cell_of('validate', 'validate', p, *C)],
            [cell_of('profile', 'profile', p, '--output', f'profile_{n}.json', *C)],
            [cell_of('review', 'review', p, '--output', f'review_{n}', *C)],
            [
                cell_of('export-midi', 'export-midi', p, '--output', f'{n}.mid', *C),
                cell_of('inspect-midi', 'inspect-midi', f'{n}.mid'),
            ],
            [
                cell_of('revise', 'revise', p, *change, f'revised_{n}/song.json', *C),
                cell_of('validate the revision', 'validate', f'revised_{n}/song.json', *C),
            ],
            [
                cell_of('excerpt', p, *cut, f'cut_{n}/song.json', *C, script=EXCERPT),
                cell_of('validate the excerpt', 'validate', f'cut_{n}/song.json', *C),
            ],
        ]
    parts = [x for k in kinds if KINDS[k][2] for x in ('--part', f'{k} harmony {KINDS[k][2]}')]
    begin = ['begun', '--title', 'Begun', '--section', 'a:2', '--style', 'test-pack:rag/stride', *parts]
    reading += [
        [('validate, the whole without its plugins', STUDIO, 'validate', 'song.json', *ALONE)],
        [('validate, the whole without a configuration', STUDIO, 'validate', 'song.json')],
        [('revise rec', STUDIO, 'revise', 'song.json', '--track', 'rec', *change[2:], 'rec.json', *ON)],
        [
            ('excerpt of version 2', EXCERPT, 'song_v2.json', *cut, 'cut_v2/song.json', *ON),
            ('review a prepared passage', STUDIO, 'review', 'cut_v2/song.json', '--output', 'review_cut', *ON),
        ],
        [('excerpt of a core piece of version 2', EXCERPT, 'core_v2.json', *cut, 'cut_core/song.json', *ON)],
        [
            ('plugin pin', STUDIO, 'plugin', 'pin', 'older.json', '--output', 'pinned/song.json', *ON),
            ('validate the piece pinned', STUDIO, 'validate', 'pinned/song.json', *ON),
        ],
        [
            ('start', STUDIO, 'start', *begin, *ON),
            ('validate the piece begun', STUDIO, 'validate', 'begun/song.json', *ON),
        ],
    ]
    at_once(reading)

    # every part on every sound audition names, as the piece and a core piece that names no plugin would play it
    named = {k: KINDS[k][2] for k in kinds if (KINDS[k][2] or '').split(':')[0] in LISTENED}
    pairs = 0
    with plugins.activate(plugins.snapshot_for(full)):
        for project in (song, core):
            for t in project['tracks']:
                if KINDS[t['id']][0] in ('noise', 'drum_synth', 'clips'):
                    continue
                for sound in map(audition.parse_sound, named.values()):
                    p = copy.deepcopy(project)
                    audition.with_sound(next(x for x in p['tracks'] if x['id'] == t['id']), sound)
                    audition.pin_for(p, sound)
                    validate(p)
                    plugins.resolve(p)
                    pairs += 1

    # what renders, and what reads a render (one at a time: each holds the render it reads): a part of a plugin's in its
    # passage, a core piece and a passage of it prepared by excerpt.py, each auditioned on a plugin's sounds; a round of
    # the piece pinned at another version, with one note changed, compared with a render of its parts that need no
    # plugin
    draft = lambda p, out, C: ('render', p, '--output', out, '--cache', 'cache', '--draft', *C)
    again = ['round', 'revised_older/song.json', '--output', 'r1', '--previous', 'r_light', '--clip', 'r_r1.mp3']

    def heard(name, p, track, sound):
        out = '_'.join(['heard', *name.split()[1:]])
        argv = [p, '--track', track, '--sounds', named[sound], '--bars', '1-1', '--output', out]
        return [(name, STUDIO, 'audition', *argv, *ON)]

    own = 'own' if synth else 'box'
    drawn = [
        ('still', STUDIO, 'still', 'r', '--at', '1', '--output', 'still.png'),
        ('video', STUDIO, 'video', 'r', '--output', 'r.webm', '--size', '320x240', '--fps', '10', *ON),
    ]
    if not importlib.util.find_spec('PIL'):  # Pillow, which draws them, is the user's to install
        drawn = []
    at_once(
        [
            [
                ('render, without its plugins', STUDIO, *draft('light.json', 'r_light', ALONE)),
                ('round, pinned at another version and changed', STUDIO, *again, '--cache', 'cache', *ON),
            ],
            [
                ('render, as pinned', STUDIO, *draft('song.json', 'r', ON)),
                ('analyze', STUDIO, 'analyze', 'r', '--output', 'analysis'),
                *drawn,
                ('compare', STUDIO, 'compare', 'r', 'r', '--output', 'compared'),
            ],
            heard('audition pad', 'song.json', 'pad', 'bank'),
            *(heard(f'audition core {k}', 'core.json', 'keys', k) for k in ('reed', 'box')),
            *(heard(f'audition prepared {k}', 'cut_core/song.json', 'keys', k) for k in ('bank', own)),
            *(heard(f'audition {k}', 'song.json', k, 'reed') for k in ('rec', 'kit', 'air')),
            [('render, the whole without its plugins', STUDIO, *draft('song.json', 'r_whole', ALONE))],
            [('round, the whole without its plugins', STUDIO, 'round', 'song.json', '--output', 'r3', *ALONE)],
        ]
    )
    # each version an audition saved is a piece the commands read
    at_once(
        [(f'validate {p.relative_to(folder).as_posix()}', STUDIO, 'validate', here(p), *ON)]
        for p in sorted(folder.glob('heard_*/*/song.json'))
    )

    wrong = {}
    for name, c in cells.items():
        want = REFUSED.get(name)
        if c['said'] != 'ok' if want is None else want not in c['said']:
            wrong[name] = c['said']
    assert not wrong, json.dumps(wrong, indent=1, ensure_ascii=False)
    assert set(REFUSED) <= set(cells), set(REFUSED) - set(cells)
    ran = {c['command'] for c in cells.values()} & (TAKES_A_PIECE | TAKES_NONE)
    not_run = {'clean', 'vst3'} if drawn else {'clean', 'vst3', 'still', 'video'}
    assert ran | not_run == TAKES_A_PIECE, ran ^ TAKES_A_PIECE
    # what each command wrote names every part of its piece; export-midi says which it left out
    for path in (
        'profile_on.json',
        'review_on/score_review.json',
        'r/stem_receipts.json',
        'r1/review/score_review.json',
    ):
        told = (folder / path).read_text(encoding='utf-8')
        assert not [k for k in kinds if f'"{k}"' not in told], (path, [k for k in kinds if f'"{k}"' not in told])
    assert 'rec, which plays audio files' in cells['export-midi, as pinned']['printed'], cells['export-midi, as pinned']
    said = json.loads((folder / 'r1' / 'render' / 'report.json').read_text(encoding='utf-8'))['plugins']['test-pack']
    assert (said['enabled']['version'], said['pinned']['version']) == ('0.1.0', '0.0.9'), said
    # no token of the render's own, in what was printed or written, and no path of this computer's in what is shared: a
    # cache and the logs are the tools' own, and compose.py names its configuration
    token = re.compile(r'plugin-patch:')
    here_only = re.compile(re.escape(json.dumps(str(work))[1:-1]) + '|' + re.escape(work.as_posix()), re.I)
    for name, c in cells.items():
        assert not token.search(c['printed']), (name, c['printed'][-1500:])
    for p in folder.rglob('*'):
        inside = p.relative_to(folder).as_posix()
        if p.suffix not in ('.json', '.md', '.csv', '.txt', '.py') or 'cache/' in inside or p.name == 'compose.py':
            continue
        told = p.read_text(encoding='utf-8', errors='replace')
        assert not token.search(told), inside
        assert p.name.endswith('.process.json') or not here_only.search(told), (inside, here_only.search(told).group(0))
    # clean, last: it leaves the piece, whose clip and state are still there for the next command
    assert cell('clean', STUDIO, 'clean', '.', '--keep', 'r', '--remove'), cells['clean']
    left = [p for at in ('heard_*/*/*', 'r1/render') for p in folder.glob(at)]
    assert not left, ('clean left', left)
    assert cell('validate after clean', STUDIO, 'validate', 'song.json', *ON), cells['validate after clean']
    no_pictures = {} if drawn else {'pillow': 'not installed here: no picture and no video is made'}
    return {'kinds': len(kinds), 'cells': len(cells), 'refused': len(REFUSED), 'parts_on_sounds': pairs, **no_pictures}


LISTENED = ('soundfont', 'synth', 'surge', 'sfizz', 'plugin')  # the sounds audition's --sounds names
# The checks of this area by name: CHECKS whatever the configuration, CONFIG_CHECKS only with one.
CHECKS = {'every_command_and_kind_is_in_the_table': every_command_and_kind_is_in_the_table}
CONFIG_CHECKS = {'every_kind_in_every_command': every_kind_in_every_command}
