"""Writes references/compose-helpers.md and compose-helpers-blocks.md from the docstrings of the helpers a
composition script calls.

    python tests/helpers_reference.py            # says whether the pages are in step with the code
    python tests/helpers_reference.py --write    # writes them

A page gives each helper's call as its signature stands and its docstring as written, so it is changed in the
docstring and written again here; tests/test_repository.py fails while the two differ.  The modules are read as text:
nothing of the skill is imported, so this runs where numpy is not installed.
"""

import ast
import json
import re
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / 'skills' / 'music-production'

# A module's line on the page: what it is for, and the guide that says how to use it.
MODULES = {
    'builder': (
        'The song, its parts and their notes: what `compose.py` from `studio.py start` is written on '
        '([commands.md](commands.md#writing-with-the-builder)).'
    ),
    'expression': (
        'The performance written after the notes: timing, velocity and gate as players shape them '
        '([performance-and-mix.md](performance-and-mix.md)).'
    ),
    'voicing': (
        'Chords voiced so that the voices move little and are spaced as arrangers space them '
        '([development-and-groove.md](development-and-groove.md)).'
    ),
    'harmony': 'Chord symbols as `song.harmony` and `review` read them.',
    'plugins': (
        "A plugin's function a composition script calls, where the user enabled its code ([plugins.md](plugins.md)); the "
        "module's other names are the plugin interface's own working parts."
    ),
    'clips': (
        "A clip of an audio file for a part that plays audio files ([schema-sounds.md](schema-sounds.md)); the module's "
        "other names are the engine's own working parts."
    ),
    'blocks': (
        "A drum groove, a bass line or an accompaniment as notes to start from, from the piece's own settings and "
        'seed ([building-blocks.md](building-blocks.md)).'
    ),
}
# The helpers of each module, in the order a script meets them.  A class is followed by its methods.
HELPERS = {
    'builder': [
        'Song',
        'Song.section',
        'Song.part',
        'Song.harmony',
        'Song.changes',
        'Song.chord_at',
        'Song.decisions_from',
        'Song.answer',
        'Song.pin',
        'Song.validated',
        'Song.save',
        'Part',
        'Part.note',
        'Part.chord',
        'Part.fret',
        'Part.shape',
        'Part.playable',
        'pitch_of',
        'name',
    ],
    'expression': ['apply', 'swell'],
    'plugins': ['call'],
    'clips': ['clip'],
    'voicing': ['voice_lead', 'chord_tones', 'GivenUp'],
    'harmony': ['parse'],
    'blocks': [
        'seed',
        'drums',
        'bass',
        'accompaniment',
        'pattern',
        'candidates',
        'add',
        'slides',
        'articulate',
        'euclid',
        'syncopation',
    ],
}
# Public names of those modules that a composition script does not call: the modules' own working parts.
INTERNAL = {
    'builder': {'spans'},
    'expression': {
        'strum_offsets',
        'rng_for',
        'kept_to_the_beat',
        'lrc',
        'arch_shape',
        'phrase_positions',
        'profile_for',
        'value_at',
    },
    'voicing': {'candidates'},
    'harmony': {'timeline', 'chord_at'},
    'blocks': {'statistics'},
}
# Modules of which the pages give a few names only: their other public names are the module's own working parts (the
# plugin interface's registry, validators and readers), never called by a composition script.
FEW = {'plugins', 'clips'}
# The values the helpers' arguments take, given by name in the docstrings.
VALUES = {
    'harmony': [
        (
            'QUALITIES',
            'the chord qualities a symbol may name after its root (`C`, `Cm7`, `C6/9`); a slash and a note name add a bass',
        )
    ],
    'blocks': [
        ('FEELS', "`drums`' `feel`"),
        ('BACKBEATS', "`drums`' `backbeat`"),
        ('KICKS', "`drums`' `kick`"),
        ('PULSES', "`drums`' `pulse`"),
        ('CYMBALS', "`drums`' `cymbal`"),
        ('PATTERN_VOICES', "the voices of `drums`' `pattern`"),
        ('BASS_FIGURES', "`bass`' `figure`"),
        ('ACCOMPANIMENTS', "`accompaniment`'s `figure`"),
        ('PUSHES', "`bass`' and `accompaniment`'s `push`"),
        ('DYNAMICS', 'the velocity of each dynamic marking'),
    ],
}
# How a call is written: the name a script gives the object.
RECEIVER = {'Song': 'song', 'Part': 'part'}


def module_tree(skill, module):
    return ast.parse((skill / 'scripts' / 'musiclib' / f'{module}.py').read_text(encoding='utf-8'))


def public_names(tree):
    """The module's public functions, classes and the classes' public methods, as the page names them."""
    names = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and not node.name.startswith('_'):
            names.append(node.name)
            if isinstance(node, ast.ClassDef):
                names += [
                    f'{node.name}.{m.name}'
                    for m in node.body
                    if isinstance(m, ast.FunctionDef) and not m.name.startswith('_')
                ]
    return names


def find(tree, name):
    cls, _, method = name.partition('.')
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name == cls:
            if not method:
                return node, None
            for m in node.body:
                if isinstance(m, ast.FunctionDef) and m.name == method:
                    return m, node
    raise KeyError(name)


def call(module, name, node, owner):
    """The helper's call as a script writes it: the constructor for a class, the object's name before a method."""
    if isinstance(node, ast.ClassDef):
        init = next((m for m in node.body if isinstance(m, ast.FunctionDef) and m.name == '__init__'), None)
        if node.name == 'Part':
            return 'part = song.part(...)'
        if init is None:
            return f'{module}.{node.name}'
        return f'{node.name}({arguments(init, True)})'
    if owner is not None:
        prop = any(isinstance(d, ast.Name) and d.id == 'property' for d in node.decorator_list)
        receiver = RECEIVER.get(owner.name, owner.name.lower())
        return f'{receiver}.{node.name}' if prop else f'{receiver}.{node.name}({arguments(node, True)})'
    return f'{module}.{node.name}({arguments(node, False)})'


def arguments(node, method):
    text = ast.unparse(node.args)
    return re.sub(r'^self(, )?', '', text) if method else text


def values(skill, module, tree, name):
    """A constant as the code holds it: a literal, or the feels the drum statistics list."""
    if (module, name) == ('blocks', 'FEELS'):
        return sorted(json.loads((skill / 'references' / 'drum-statistics.json').read_text(encoding='utf-8'))['feels'])
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, 'id', '') == name for t in node.targets):
            return ast.literal_eval(node.value)
    raise KeyError(name)


def cells(value):
    """A constant's values for the table: each name as code, with its number where the constant gives one a name."""
    if isinstance(value, dict) and all(isinstance(v, (int, float)) for v in value.values()):
        return [f'`{k}` {v}' for k, v in value.items()]
    return [f'`{v}`' if v != '' else 'none (a major triad)' for v in value]


# The pages: what every script calls on the first, the blocks (the largest module, called by some pieces) on their own.
PAGES = {
    'compose-helpers.md': ['builder', 'expression', 'voicing', 'harmony', 'plugins', 'clips'],
    'compose-helpers-blocks.md': ['blocks'],
}
# the pages whose docstrings cite a work (builder.py: the guardrail at the moment of writing)
CITING = ('compose-helpers.md',)
TITLES = {
    'compose-helpers.md': '# The helpers a composition script calls',
    'compose-helpers-blocks.md': '# The helpers a composition script calls: `musiclib.blocks`',
}


def anchor(module, name):
    return re.sub(r'[^\w\- ]', '', f'{module}.{name}'.lower()).replace(' ', '-')


def pages(skill=SKILL):
    """The two pages as their tool writes them: {file name: text}."""
    trees = {module: module_tree(skill, module) for module in HELPERS}
    rows = {module: [(name, *find(trees[module], name)) for name in HELPERS[module]] for module in HELPERS}
    out = {}
    for page, modules in PAGES.items():
        other = next(p for p in PAGES if p != page)
        lines = [TITLES[page], '']
        if page == 'compose-helpers.md':
            lines += [
                'The helpers of `musiclib.builder`, `expression`, `voicing` and `harmony`, `plugins.call` and `clips.clip`: each call with every argument and its '
                'default, and what its docstring says. Read the helper you are about to call. A script imports them as '
                "`from musiclib.builder import Song` or `from musiclib import expression`, with the skill's `scripts` folder on "
                'its path, as the script `studio.py start` writes does. `musiclib.blocks` (a drum groove, a bass line or an '
                f'accompaniment as notes to start from) is on [{other}]({other}).',
                '',
            ]
        else:
            lines += [
                'The helpers of `musiclib.blocks` and the values their arguments take by name: each call with every argument '
                f'and its default, and what its docstring says. The builder and the other helpers are on [{other}]({other}); '
                'how to use the blocks is in [building-blocks.md](building-blocks.md).',
                '',
            ]
        lines += [
            "These pages are written from the docstrings in `scripts/musiclib/` (the repository's `tests/helpers_reference.py`), so "
            'they say what the code says.',
            '',
        ]
        for module in modules:
            lines.append(
                f'- `musiclib.{module}`: '
                + ', '.join(f'[`{name}`](#{anchor(module, name)})' for name, _, _ in rows[module])
            )
        lines.append('')
        for module in modules:
            lines += [f'## `musiclib.{module}`', '', MODULES[module], '']
            if module == 'builder':
                lines += [ast.get_docstring(trees[module]), '']
            for name, node, owner in rows[module]:
                lines += [
                    f'### `{module}.{name}`',
                    '',
                    '```python',
                    call(module, name, node, owner),
                    '```',
                    '',
                    ast.get_docstring(node) or '',
                    '',
                ]
            if module in VALUES:
                lines += [
                    f'### Values `musiclib.{module}` takes by name',
                    '',
                    '| Name | For | Values |',
                    '|---|---|---|',
                ]
                for name, what in VALUES[module]:
                    lines.append(
                        f'| `{module}.{name}` | {what} | '
                        + ', '.join(cells(values(skill, module, trees[module], name)))
                        + ' |'
                    )
                lines.append('')
        # a docstring there cites a work by author and year: its entry stands in sources.md, as a guide's
        if page in CITING:
            lines += [
                '## Sources',
                '',
                'The works cited here by author and year are listed in full in '
                f'[sources.md](sources.md#{page.replace(".", "")}).',
                '',
            ]
        out[page] = '\n'.join(lines).rstrip('\n') + '\n'
    return out


def unlisted(skill=SKILL):
    """Public names of the modules that the pages neither give nor declare a working part, and listed names that are gone."""
    problems = []
    for module, names in HELPERS.items():
        public = set(public_names(module_tree(skill, module)))
        if module in FEW:  # the names given must be there; the rest are the module's own
            problems += [f'{module}.{n}: listed, and not in the module' for n in sorted(set(names) - public)]
            continue
        listed = set(names) | INTERNAL[module]
        problems += [
            f'{module}.{n}: public, and neither on a page nor declared a working part' for n in sorted(public - listed)
        ]
        problems += [f'{module}.{n}: listed, and not in the module' for n in sorted(listed - public)]
    return problems


if __name__ == '__main__':
    skill = Path(sys.argv[sys.argv.index('--skill') + 1]) if '--skill' in sys.argv else SKILL
    made = pages(skill)
    for problem in unlisted(skill):
        print(problem)
    same = True
    for name, text in made.items():
        target = skill / 'references' / name
        if '--write' in sys.argv:
            target.write_text(text, encoding='utf-8', newline='\n')
            print(f'written: {target} ({len(text)} characters)')
        else:
            same = same and target.is_file() and target.read_text(encoding='utf-8') == text
    if '--write' not in sys.argv:
        print('in step' if same else 'out of step: run with --write')
        sys.exit(0 if same and not unlisted(skill) else 1)
