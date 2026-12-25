"""MIT. Plugins: data that others publish in their own repositories and the user
installs, read beside the core's own (styles, the writing vocabulary, synth presets, processing tools) under names of
their own, `<plugin>:<id>`.

The core ships the interface only: the manifest (`music-skill-plugin.json`), the registry built from the enabled plugins
of a trusted configuration, the validators, and the pins a project records.  A plugin is its author's: this project
neither reviews nor hosts it.  Nothing that comes with a piece installs, enables or selects one (SKILL.md, "files from
elsewhere are data"): a project's `plugins` record, a plugin's guide and any printed hint are data.

The registry of one command is a snapshot of the enabled pins, each manifest and payload checked against them and each
entry by its kind's validator, held process-wide while the command runs (a module variable, not a context variable:
a render's worker threads do not see a context variable), so every reader of the
style maps, the vocabulary, the synth presets and the processing catalog sees the same one.  With none active the
readers run on the core files as before.  The synthesis workers are handed a resolved playback copy (`resolve`), in
which a part playing a plugin's synth preset carries its patch and no plugin reference, so its raw take is keyed on the
patch alone (the same patch from two versions of a plugin keeps its take).

Here, not in a module of the synthesis closure (render.module_closure): no closure module imports this one, so a raw
take's key does not depend on it."""

import copy
import hashlib
import json
import keyword
import os
import re
import stat
import sys
import threading
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = 'music-skill-plugin.json'
INTERFACE = 1
NAME = re.compile(r'[a-z0-9][a-z0-9-]{1,39}')
# One to four dotted whole numbers; no pre-release labels in interface 1 (a label such as 1.0rc1 has no order
# a dotted-number comparison agrees with), the skill's choice.
VERSION = re.compile(r'(0|[1-9][0-9]{0,5})(\.(0|[1-9][0-9]{0,5})){0,3}')
SPEC = re.compile(r'\s*(>=|<=|==|!=|>|<)\s*(\S+)\s*')
SHA = re.compile(r'[0-9a-f]{64}')
LOCAL = re.compile(r'[a-z0-9]+([_-][a-z0-9]+)*')  # a family, a preset, a tool: lower case, digits, - and _
# a leading "_" is a name: Python's __init__.py
SEGMENT = re.compile(r'[A-Za-z0-9_][A-Za-z0-9._-]{0,99}')


def folder_problem(text):
    """Why `text` is not the path of a plugin's folder in its repository (a pin's, a receipt's, a configuration's,
    --folder's), or None: relative, "/" between its folders, any names but empty, "." and "..", each at most 255
    characters and the whole at most 1000, no ":" (a drive's, or any: no archive member holds one), no backslash, no
    control character of ASCII's or of Unicode's second set (a repository's folders may hold spaces and any script's
    letters: only the plugin's listed files are installed, under their own names)."""
    if not isinstance(text, str) or not text or len(text) > 1000:
        return "the path of the plugin's folder in its repository, such as plugins/drummer"
    if '\\' in text or text.startswith('/') or ':' in text or re.search(r'[\x00-\x1f\x7f-\x9f]', text):
        return 'a relative path with "/" between its folders (no drive or ":", no backslash, no control character)'
    if any(seg in ('', '.', '..') or len(seg) > 255 for seg in text.split('/')):
        return 'no folder named "", "." or "..", each name at most 255 characters'
    return None


RESERVED = {'con', 'prn', 'aux', 'nul', *(f'com{i}' for i in range(1, 10)), *(f'lpt{i}' for i in range(1, 10))}
DATA_KINDS = ('styles', 'vocabulary', 'synth_presets', 'effects', 'lineups', 'patterns', 'banks', 'surge_patches')
# what a plugin's Surge XT patch is measured into (studio.py plugin measure), as the catalog's rows are
PATCH_MEASURED = ('measured', 'flags', 'wheel', 'macros', 'per_note', 'character')
# surge.TOKEN: the render's own name for a resolved patch
SURGE_TOKEN = re.compile(r'plugin-patch:[0-9a-f]{64}\.[0-9a-f]{12}')
BANK_FORMATS = ('zip', 'tar.gz', 'tar.bz2', 'tar.xz')  # the archive formats a bank's recipe names, read by Python alone
MAX_BANK_ARCHIVE = 4_000_000_000  # a recipe's archive at most (the skill's choice): a sampled piano's runs to 1.3 GB
# the uses a plugin that runs code declares: its code runs only for those the user enabled
CODE_USES = ('commands', 'functions', 'review', 'engines')
USE_LINES = {
    'commands': 'commands: when the user runs studio.py run <plugin> <command>',
    'functions': 'functions: when a composition script calls musiclib.plugins.call(<plugin>, <function>)',
    'review': 'review: when review or round reads a project that pins it',
    'engines': 'engines: when a render, a round or an audition plays a part or an effect that names it',
}
PROVIDES = DATA_KINDS + ('guides',) + CODE_USES
MANIFEST_KEYS = {
    'interface',
    'name',
    'version',
    'author',
    'license',
    'homepage',
    'description',
    'needs',
    'runs_code',
    'provides',
    'files',
    'skills',
    'entry',
    'python_needs',
    'timeout_s',
    'optional',
}
# the keys of a command's declaration (`provides.commands.<name>`), which coderun.command_problems checks
COMMAND_KEYS = ('help', 'reads_render', 'reads_project', 'args', 'step')
# the steps of SKILL.md's workflow, in its order: a command names the one it helps (`step`), offered to the user there
STEPS = ('setup', 'brief', 'words', 'form', 'project', 'performance', 'treatment', 'rounds', 'listen', 'deliver')
# a name `optional` may list: a top-level field, a kind of `provides`, or a key of every command's declaration
OPTIONAL = re.compile(r'(provides\.|commands\.)?[a-z][a-z0-9_]{0,39}')
MAX_OPTIONAL = 200
ENVELOPE = {'id', 'basis', 'sources', 'entry'}
# Bounds, the skill's choice: a data pack is text of a few hundred kilobytes; these leave it room without letting a
# payload fill a disk.
MAX_MANIFEST = 1_000_000
MAX_FILES = 2_000
MAX_FILE = 64_000_000
MAX_PAYLOAD = 200_000_000
MAX_DATA = 16_000_000
MAX_TIMEOUT = 14_400
PIN_KEYS = {'version', 'manifest_sha256', 'source', 'commit', 'folder', 'kept'}
# the kinds of reference a project makes to a plugin (reference_kinds); those of NEEDS_PLUGIN cannot sound without it
REFERENCE_KINDS = ('style', 'preset', 'bank', 'surge', 'engine', 'effect')
NEEDS_PLUGIN = ('bank', 'surge', 'engine', 'effect')
PLAYED_PATCHES = 'plugin_patches.json'  # a render's record of the patches its plugin presets played


class PluginProblem(ValueError):
    """A project's plugin reference that this command cannot use: the plugin missing, disabled, enabled at another pin,
    or not pinned.  Its text says what is recorded, what is enabled, and the lines that would change it, as data: the
    agent installs or enables a plugin only on the user's word.  `data` holds the same as fields
    (validate prints it as its JSON document)."""

    def __init__(self, message, data=None):
        super().__init__(message)
        self.data = data or {}


# --- versions -----------------------------------------------------------------------------------------------------


def parse_version(text):
    """A dotted-number version as a tuple of four numbers (missing parts read as 0)."""
    if not isinstance(text, str) or not VERSION.fullmatch(text):
        raise ValueError(f'{text!r} is not a version: one to four dotted whole numbers, such as 0.1.0')
    parts = [int(x) for x in text.split('.')]
    return tuple(parts + [0] * (4 - len(parts)))


def check_range(spec):
    """The clauses of a version range, `>=0.14,<0.15`: (operator, version) pairs; a range that is not one raises."""
    if not isinstance(spec, str) or not spec.strip():
        raise ValueError('a version range is text such as ">=0.14,<0.15"')
    out = []
    for clause in spec.split(','):
        m = SPEC.fullmatch(clause)
        if not m:
            raise ValueError(f'{spec!r}: each clause is >=, <=, >, <, == or != and a dotted-number version')
        out.append((m[1], parse_version(m[2])))
    return out


def satisfies(version, spec):
    """Whether a version is within a range: one comparison of dotted numbers on every installation (no dependency on
    `packaging`)."""
    v = parse_version(version)
    ops = {'>=': v.__ge__, '<=': v.__le__, '==': v.__eq__, '!=': v.__ne__, '>': v.__gt__, '<': v.__lt__}
    return all(ops[op](w) for op, w in check_range(spec))


def skill_version():
    """This skill's version, from SKILL.md's front matter (metadata.version)."""
    text = (ROOT / 'SKILL.md').read_text(encoding='utf-8')
    m = re.search(r'^\s+version:\s*"?([0-9.]+)"?\s*$', text.split('\n---', 1)[0], re.M)
    return m[1] if m else '0'


# --- references in a project --------------------------------------------------------------------------------------


def split(ref):
    """(plugin, local id) of a qualified reference `<plugin>:<id>`, or None for a core one.  A colon is read only in the
    reference fields: a project's style values and a synth part's preset."""
    if isinstance(ref, str) and ':' in ref:
        plugin, _, local = ref.partition(':')
        if NAME.fullmatch(plugin) and local:
            return plugin, local
    return None


def style_values(style):
    """The entries a project's `style` names, the primary first."""
    if isinstance(style, str):
        return [style]
    if isinstance(style, dict):
        borrow = style.get('borrow') if isinstance(style.get('borrow'), dict) else {}
        return [v for v in [style.get('primary'), *borrow.values()] if isinstance(v, str)]
    return []


def scores(project):
    """(prefix, score) of each score a project holds: its own, and a prepared passage's authored one inside it
    (excerpt.py writes both, and validation reads the authored one on its own)."""
    out = [('', project)]
    perf = project.get('performance') if isinstance(project, dict) else None
    prep = perf.get('prepared') if isinstance(perf, dict) else None
    if isinstance(prep, dict) and isinstance(prep.get('authored'), dict):
        out.append(('performance.prepared.authored.', prep['authored']))
    return out


def _synth_ref(t):
    """(plugin, local id) of a synth part's qualified preset, or None."""
    if isinstance(t, dict) and t.get('engine') == 'synth' and isinstance(t.get('synth'), dict):
        return split(t['synth'].get('preset'))
    return None


def reference_kinds(project):
    """{plugin: [(where, kind)]} of a project: where each plugin is named and of what kind, `style` for a style value
    and `preset` for a synth part's preset (REFERENCE_KINDS has the kinds the interface's later data add), in every
    score it holds (a prepared passage's authored one too, its places prefixed)."""
    out = {}
    if not isinstance(project, dict):
        return out
    for prefix, score in scores(project):
        for value in style_values(score.get('style')):
            q = split(value)
            if q:
                out.setdefault(q[0], []).append((f'{prefix}style', 'style'))
        for t in score.get('tracks') or []:
            q = _synth_ref(t)
            if q:
                out.setdefault(q[0], []).append((f'{prefix}{t.get("id")}.synth.preset', 'preset'))
            for where, q in _bank_refs(t):
                out.setdefault(q[0], []).append((f'{prefix}{t.get("id")}.{where}', 'bank'))
            q = _surge_ref(t)
            if q:
                out.setdefault(q[0], []).append((f'{prefix}{t.get("id")}.surge.preset', 'surge'))
            for where, kind, q in _engine_refs(t):
                out.setdefault(q[0], []).append((f'{prefix}{t.get("id")}.{where}', kind))
    return out


def _engine_refs(t):
    """[(where, 'engine' | 'effect', (plugin, engine))] of a part: the code plugin's instrument that plays it and the
    effects on its chain."""
    out = []
    spec = t.get('plugin') if t.get('engine') == 'plugin' else None
    q = split(spec.get('engine')) if isinstance(spec, dict) else None
    if q:
        out.append(('plugin.engine', 'engine', q))
    slots = (t.get('mix') or {}).get('plugin_fx') if isinstance(t.get('mix'), dict) else None
    for k, slot in enumerate(slots if isinstance(slots, list) else []):
        q = split(slot.get('effect')) if isinstance(slot, dict) else None
        if q:
            out.append((f'mix.plugin_fx[{k}].effect', 'effect', q))
    return out


def references(project):
    """{plugin: [where it is named]} of a project: its style values and its synth parts' presets."""
    return {name: [where for where, _ in rows] for name, rows in reference_kinds(project).items()}


def preset_refs(project):
    """{plugin: [local preset ids]} the synth parts of a project's scores name, each once, in the order met."""
    out = {}
    for _, score in scores(project) if isinstance(project, dict) else ():
        for t in score.get('tracks') or []:
            q = _synth_ref(t)
            if q and q[1] not in out.setdefault(q[0], []):
                out[q[0]].append(q[1])
    return out


def named(project):
    """Whether a project names a plugin: a reference, or a pin without one (a plugin's review questions or functions
    are selected by the pin alone), so a command builds the registry for it."""
    return bool(references(project)) or bool(pinned(project))


def pinned(project):
    """The names of the plugins a project's records pin (`plugins`), in every score it holds."""
    records = [score.get('plugins') for _, score in scores(project)] if isinstance(project, dict) else []
    return {name for record in records if isinstance(record, dict) for name in record}


def kept_for(project, name, snap):
    """The `kept` of a pin of `name`: {"synth_presets": {id: patch}} of each of the plugin's presets the project's scores
    name, as the snapshot's enabled version gives it; None where it names none."""
    ids = [local for local in preset_refs(project).get(name, []) if f'{name}:{local}' in snap.presets()]
    if not ids:
        return None
    return {'synth_presets': {local: copy.deepcopy(snap.presets()[f'{name}:{local}']['patch']) for local in ids}}


def kept_patch(pin, local):
    """The patch kept with a pin for the plugin's preset `local`, or None."""
    kept = pin.get('kept') if isinstance(pin, dict) else None
    presets = kept.get('synth_presets') if isinstance(kept, dict) else None
    patch = presets.get(local) if isinstance(presets, dict) else None
    return patch if isinstance(patch, dict) else None


def patch_problem(patch):
    """Why `patch` is no synth patch (None where it is one): the fields a preset's patch takes, checked by synth.validate
    on a test track, as a plugin's preset is."""
    from . import synth
    from .model import KNOWN

    if not isinstance(patch, dict):
        return 'a patch is an object'
    extra = set(patch) - (KNOWN['synth'] - {'preset'})
    if extra:
        return f'unknown field {sorted(extra)[0]!r} (references/schema-sounds.md, synth)'
    try:
        synth.validate({'id': 'kept_patch', 'engine': 'synth', 'synth': copy.deepcopy(patch)})
    except (ValueError, TypeError, KeyError, AttributeError) as e:
        return str(e)
    return None


def pins_shape(record):
    """A project's `plugins` record: {"<name>": {"version", "manifest_sha256", "source", "commit", "folder", "kept"}},
    all but the first two where they apply; `kept` holds the patches of the plugin's synth presets the project names, as
    that version gives them, {"synth_presets": {"<id>": {patch}}}, each checked as a synth patch."""
    form = (
        'plugins is {"<name>": {"version", "manifest_sha256", "source", "commit", "folder", "kept"}} (schema-plan.md)'
    )
    if not isinstance(record, dict):
        raise ValueError(form)
    for name, pin in record.items():
        if (
            not NAME.fullmatch(str(name))
            or not isinstance(pin, dict)
            or set(pin) - PIN_KEYS
            or not {'version', 'manifest_sha256'} <= set(pin)
        ):
            raise ValueError(f'plugins.{name}: {form}')
        parse_version(pin['version'])
        if not isinstance(pin['manifest_sha256'], str) or not SHA.fullmatch(pin['manifest_sha256']):
            raise ValueError(f"plugins.{name}.manifest_sha256 is the SHA-256 of the plugin's manifest (64 hex digits)")
        if pin.get('source') is not None and not isinstance(pin['source'], str):
            raise ValueError(f'plugins.{name}.source is text')
        if pin.get('commit') is not None and not (
            isinstance(pin['commit'], str) and re.fullmatch(r'[0-9a-f]{40}', pin['commit'])
        ):
            raise ValueError(f'plugins.{name}.commit is a full commit id (40 hex digits) or null')
        if pin.get('folder') is not None and (
            folder_problem(pin['folder']) or not (pin.get('source') and pin.get('commit'))
        ):
            raise ValueError(
                f'plugins.{name}.folder is the plugin\'s folder in its repository (relative, "/" between folders), '
                'with the source and commit it was taken from'
            )
        if 'kept' in pin:
            kept = pin['kept']
            presets = kept.get('synth_presets') if isinstance(kept, dict) else None
            if not isinstance(kept, dict) or set(kept) - {'synth_presets'} or not isinstance(presets, dict):
                raise ValueError(
                    f'plugins.{name}.kept is {{"synth_presets": {{"<preset>": {{patch}}}}}}: the patches of the '
                    "plugin's presets the project names, as studio.py writes them"
                )
            for local, patch in presets.items():
                why = 'a preset id is lower-case letters, digits, - and _' if not LOCAL.fullmatch(str(local)) else None
                why = why or patch_problem(patch)
                if why:
                    raise ValueError(f'plugins.{name}.kept.synth_presets.{local}: {why}')


# --- the registry held for a command -------------------------------------------------------------------------------

_lock = threading.Lock()
_active = None
_mode = threading.local()


def current():
    """The snapshot this thread holds for itself (`activate(..., own=True)`), else the one this process holds, or None (the
    readers then run on the core files)."""
    own = getattr(_mode, 'own', None)
    return _active if own is None else own


@contextmanager
def activate(snapshot, own=False):
    """Hold `snapshot` for every reader in this process, its threads included, until the block ends; with `own`, for this
    thread's readers alone: two songs may be saved at once in one process, each read by its own configuration."""
    global _active
    if own:
        before, _mode.own = getattr(_mode, 'own', None), snapshot
        try:
            yield snapshot
        finally:
            _mode.own = before
        return
    with _lock:
        before, _active = _active, snapshot
    try:
        yield snapshot
    finally:
        with _lock:
            _active = before


def mode():
    """How this thread validates plugin references: 'play' (resolved against the held snapshot, pins checked), 'data'
    (a finished render's saved project read for comparison: form and pin shape only) or 'pins' (a composition script's
    save without a configuration: each reference must have a declared pin)."""
    return getattr(_mode, 'value', 'play')


@contextmanager
def reading(how):
    """Validate plugin references in this thread as `how` ('data' or 'pins') within the block."""
    if how not in ('play', 'data', 'pins'):
        raise ValueError(how)
    before = mode()
    _mode.value = how
    try:
        yield
    finally:
        _mode.value = before


def availability(name, pin):
    """How this command holds the plugin a pin names: (state, the plugin held or None, why).  `exact`: enabled at the pin
    and usable; `other`: another version, manifest or commit enabled and usable (`why` names which); `missing`: no
    configuration given, or not enabled in it; `unusable`: enabled, at the pin or not, and not usable."""
    snap = current()
    p = snap.plugins.get(name) if snap is not None else None
    if p is None:
        return 'missing', None, 'no configuration given' if snap is None else 'not enabled in this configuration'
    if p.problems:
        return 'unusable', p, f'{p.key} cannot be used: {p.problems[0][1]} ({p.problems[0][0]})'
    mine = p.pin()
    if all(pin.get(k) and mine.get(k) for k in ('source', 'commit')) and (
        pin['source'],
        pin['commit'],
        pin.get('folder'),
    ) != (mine['source'], mine['commit'], mine.get('folder')):
        if pin['commit'] != mine['commit']:
            return 'other', p, f'another commit (pinned {str(pin["commit"])[:12]}, enabled {str(mine["commit"])[:12]})'
        return 'other', p, 'another source or folder'
    if (pin.get('folder') or None) != (mine.get('folder') or None):  # one plugin of a repository is not another
        return 'other', p, 'another folder of its repository'
    if p.version != pin['version']:
        return 'other', p, 'another version'
    if p.manifest_sha256 != pin['manifest_sha256']:
        return 'other', p, 'another manifest'
    return 'exact', p, None


def _warn(warnings, text):
    if warnings is not None and text not in warnings:
        warnings.append(text)


def _lacking(name, project, snap):
    """The first reference to the plugin `name` in a project's scores that the version this command holds does not
    have (a style entry, a synth preset, a bank, a Surge patch, an engine or an effect): (where, reference), or None.
    Another version enabled is read in the pinned one's place, and its entries are checked as an exact pin's are: a
    version's difference never excuses a missing entry."""
    from . import styles

    known = styles.registry()['styles']
    for prefix, score in scores(project):
        for v in style_values(score.get('style')):
            q = split(v)
            if q and q[0] == name and v not in known:
                return f'{prefix}style', v
    held = snap.plugins.get(name)
    engines = ((getattr(held, 'manifest', None) or {}).get('provides') or {}).get('engines') or {}
    of_kind = lambda local, kind: (engines.get(local) or {}).get('kind') == kind
    has = {
        'preset': lambda ref, local: ref in snap.presets(),
        'bank': lambda ref, local: ref in snap._banks,
        'surge': lambda ref, local: ref in snap._surge,
        'engine': lambda ref, local: of_kind(local, 'instrument'),
        'effect': lambda ref, local: of_kind(local, 'effect'),
    }
    for n, where, kind, local in _reference_rows(project):
        if n == name and kind in has and not has[kind](f'{name}:{local}', local):
            return where, f'{name}:{local}'
    return None


def _other_version(name, pin, held, why, snap):
    """The warning where the configuration enables another version than the pinned one: both named, and whose code
    would run."""
    return (
        f'the project pins {name} {pin["version"]} (manifest {pin["manifest_sha256"][:12]}); this configuration '
        f'enables {held.version} (manifest {held.manifest_sha256[:12]}), {why}, which is read in its place: a pin '
        f'is never moved silently; to pin the enabled one, write {snap.pin_line(name)} in the composition script '
        '(or studio.py plugin pin for a project without one)'
        + (f"; the code that would run is {held.key}'s ({', '.join(held.code_uses)})" if held.code_uses else '')
    )


def _pinned_alone(record, refs, warnings):
    """A plugin the project pins and names nowhere (its review questions, a function's provenance), enabled at
    another version: warned as a referenced one is."""
    snap = current()
    for name in sorted(set(record) - set(refs)):
        pin = record[name]
        if not isinstance(pin, dict) or snap is None:
            continue
        state, held, why = availability(name, pin)
        if state == 'other':
            _warn(warnings, _other_version(name, pin, held, why, snap))


def _reference_rows(project):
    """(plugin, where, kind, local) of each reference in a project's scores; `local` is a preset's id, else None."""
    rows = []
    for prefix, score in scores(project):
        for t in score.get('tracks') or []:
            q = _synth_ref(t)
            if q:
                rows.append((q[0], f'{prefix}{t.get("id")}.synth.preset', 'preset', q[1]))
            for where, q in _bank_refs(t):
                rows.append((q[0], f'{prefix}{t.get("id")}.{where}', 'bank', q[1]))
            q = _surge_ref(t)
            if q:
                rows.append((q[0], f'{prefix}{t.get("id")}.surge.preset', 'surge', q[1]))
            for where, kind, q in _engine_refs(t):
                rows.append((q[0], f'{prefix}{t.get("id")}.{where}', kind, q[1]))
    return rows


def _surge_ref(t):
    """(plugin, local id) of a Surge part naming a plugin's own patch, or None (the render's token for a resolved one,
    `plugin-patch:<SHA-256>.<how it plays>`, names no plugin)."""
    if isinstance(t, dict) and t.get('engine') == 'surge' and isinstance(t.get('surge'), dict):
        name = t['surge'].get('preset')
        return None if isinstance(name, str) and SURGE_TOKEN.fullmatch(name) else split(name)
    return None


def _bank_refs(t):
    """(field, (plugin, bank)) of a part naming a plugin's bank: a SoundFont part's `soundfont`, an sfizz part's
    instrument (a bank fetched on the user's word with studio.py plugin fetch)."""
    out = []
    if isinstance(t, dict) and t.get('engine') == 'soundfont':
        q = split(t.get('soundfont'))
        if q:
            out.append(('soundfont', q))
    spec = t.get('sfizz') if isinstance(t, dict) and t.get('engine') == 'sfizz' else None
    q = split(spec.get('instrument')) if isinstance(spec, dict) else None
    if q:
        out.append(('sfizz.instrument', q))
    return out


def check_project(p, warnings=None):
    """The plugin references of a project against its pins and the held snapshot, by this thread's mode (`mode`).
    Raises PluginProblem where a reference cannot be used: a plugin named without a pin, or one a part needs to sound
    (NEEDS_PLUGIN, or a preset with no patch kept with its pin) missing, off or not usable.  A plugin missing, off or not
    usable whose every reference is a style or a preset with a kept patch, and another version enabled than the one
    pinned (its entries then read as an exact pin's), are warnings appended to `warnings`, once each, and the command
    goes on.  Returns the references."""
    kinds = reference_kinds(p)
    refs = {name: [where for where, _ in rows] for name, rows in kinds.items()}
    record = p.get('plugins')
    if record == [] or record == {}:  # an empty list or object carried before 0.14 as an unknown field: no record
        record = None
    if record is not None:
        pins_shape(record)
    how = mode()
    if how == 'play' and record:
        _pinned_alone(record, refs, warnings)
    if not refs or how == 'data':
        return refs
    for name, where in refs.items():
        if name not in (record or {}):
            snap = current()
            line = snap.pin_line(name) if snap is not None and name in snap.plugins else None
            raise PluginProblem(
                f'{where[0]} names the plugin {name!r}, which the project does not pin: a composition script declares '
                + (
                    f'it ({line})'
                    if line
                    else f'it with song.pin({name!r}, ...) (studio.py plugin list prints the line)'
                )
                + '; a project without a script records it in "plugins" (studio.py plugin pin)',
                {
                    'plugin': name,
                    'recorded': None,
                    'enabled': snap.plugins[name].pin() if snap is not None and name in snap.plugins else None,
                    'reason': 'not pinned',
                    'named_by': where[0],
                    'pin_line': line,
                    'pin_command': 'studio.py plugin pin',
                },
            )
    if how == 'pins':
        return refs
    snap = current()
    presets = _reference_rows(p)
    for name in refs:
        pin = record[name]
        state, held, why = availability(name, pin)
        if state == 'exact':
            continue
        if state == 'other':
            _warn(warnings, _other_version(name, pin, held, why, snap))
            lack = _lacking(name, p, snap)
            if lack:  # refused as an exact pin's missing entry is, with both versions named (validate --json says so)
                where, ref = lack
                raise PluginProblem(
                    f'{where} names {ref!r}, which {held.key}, the version this configuration enables, does not have; the '
                    f"project pins {name} {pin['version']} (manifest {pin['manifest_sha256'][:12]}): a version's "
                    'difference never excuses a missing entry' + to_have(snap, name, pin),
                    {
                        'plugin': name,
                        'recorded': pin,
                        'enabled': held.pin(),
                        'pin_line': snap.pin_line(name),
                        'reason': 'no such entry in the version enabled',
                        'named_by': where,
                        'entry': ref,
                    },
                )
            continue
        bare = [
            w
            for n, w, kind, local in presets
            if n == name and (kind in NEEDS_PLUGIN or (kind == 'preset' and kept_patch(pin, local) is None))
        ]
        if bare:  # a part that cannot sound without the plugin: as before 0.18, named with what to install
            if snap is None:
                raise PluginProblem(
                    f'the project uses the plugin {name!r} ({pin["version"]}, manifest {pin["manifest_sha256"][:12]}): give --config naming '
                    'a configuration where it is enabled (or MUSIC_SKILL_CONFIG)' + _install_hint(pin),
                    {'plugin': name, 'recorded': pin, 'enabled': None, 'reason': 'no configuration given'},
                )
            if held is None:
                snap.check_pin(name, pin)
            raise PluginProblem(
                f'the plugin {held.key} cannot be used: {held.problems[0][1]} ({held.problems[0][0]})'
                + to_have(snap, name, pin),
                {
                    'plugin': name,
                    'recorded': pin,
                    'enabled': held.pin(),
                    'pin_line': snap.pin_line(name),
                    'reason': 'not usable',
                    'problems': [{'where': w, 'problem': m} for w, m in held.problems],
                },
            )
        kept = [w for n, w, kind, _ in presets if n == name and kind == 'preset']
        said = []
        if any(kind == 'style' for _, kind in kinds[name]):
            said.append('its style is read for its form alone, and review does not ask the checks it governs')
        if kept:
            said.append(
                f'{", ".join(kept)} {"plays the patch" if len(kept) == 1 else "play the patches"} kept with the pin'
            )
        whose = (
            'and no configuration is given (--config, or MUSIC_SKILL_CONFIG)'
            if snap is None
            else 'which this configuration does not enable'
            if held is None
            else f'and {held.key}, enabled here, cannot be used ({held.problems[0][1]})'
        )
        _warn(
            warnings,
            f'the project pins the plugin {name} {pin["version"]} (manifest {pin["manifest_sha256"][:12]}), {whose}: '
            + '; '.join(said)
            + to_have(snap, name, pin),
        )
    return refs


def played_report(project):
    """report.json's `plugins` for a project that names a plugin (None otherwise): each plugin as this configuration
    enables it (`enabled`, null where it does not), as the project pinned it where that differs (`pinned`), the parts
    whose kept patch stood in (`kept_patches`), and why the plugin was unavailable where it was (`unavailable`)."""
    record = project.get('plugins') if isinstance(project.get('plugins'), dict) else {}
    names = sorted(set(references(project)) | set(record))
    if not names:
        return None
    snap = current()
    sources = played_sources(project)
    out = {}
    for name in names:
        pin = record.get(name)
        held = snap.plugins.get(name) if snap is not None else None
        state, _, why = availability(name, pin) if pin is not None else ('missing', held, None)
        row = {'enabled': held.pin() if held is not None else None}
        if pin is not None and state != 'exact':
            row['pinned'] = {k: pin.get(k) for k in ('version', 'manifest_sha256', 'source', 'commit')}
            if pin.get('folder'):  # one plugin of a repository: the folder its pin records (none at its top)
                row['pinned']['folder'] = pin['folder']
        kept = sorted(t for t, (n, src) in sources.items() if n == name and src == 'kept')
        if kept:
            row['kept_patches'] = kept
        if state in ('missing', 'unusable') and why:
            row['unavailable'] = why
        out[name] = row
    return out


def unresolved_styles(style, reg=None):
    """{entry: why} of a style's qualified entries that this command's style maps do not hold: their plugin missing,
    off or not usable (in 'play' an entry its usable plugin lacks is refused before this is read).  The checks such an
    entry governs are not asked (styles.limits), and every reader leaves the entry unread."""
    from . import styles

    reg = reg or styles.registry()
    snap = current()
    out = {}
    for v in style_values(style):
        q = split(v)
        if not q or v in reg['styles']:
            continue
        p = snap.plugins.get(q[0]) if snap is not None else None
        out[v] = (
            f'its plugin {q[0]} is named in no configuration given'
            if snap is None
            else f'its plugin {q[0]} is not enabled in this configuration'
            if p is None
            else f'its plugin {p.key} cannot be used ({p.problems[0][1]})'
            if p.problems
            else f'{p.key} does not hold it'
        )
    return out


# What PowerShell reads as a single quote, beside the ASCII one: a word holding one has no spelling both shells read alike
QUOTES = "'\u2018\u2019\u201a\u201b"


def shell_word(text):
    """A word of a printed command line, spelled so that PowerShell and the POSIX shells (bash, Git Bash on Windows) read
    it back the same: as it is where it holds only safe characters, else whole in single quotes, which both read as
    written; None for a word that holds a single quote (or a form PowerShell takes for one), a double quote (Windows
    PowerShell 5.1 drops one inside a word it hands to a program) or a control character, which no spelling gives both
    the same (a quote doubled for PowerShell was two strings to bash)."""
    if re.fullmatch(r'[A-Za-z0-9_@%+=:,./-]+', text):
        return text
    if any(c in QUOTES or c == '"' or ord(c) < 32 or 127 <= ord(c) < 160 for c in text):
        return None
    return "'" + text + "'"


def command_line(words, stream=None):
    """The printed line of `words` (each spelled by shell_word), or None where one has no spelling both shells read alike
    or a character of the line cannot be printed as itself on `stream` (sys.stdout by default): a console in another
    code page printed é as \\xe9, or takes a character and gives another back (• came back as ‧ from Traditional
    Chinese's), and the line copied from it ran with a path of its own; so would an invisible character, printed as its
    escape (files.one_line)."""
    from . import files

    spelled = [shell_word(str(w)) for w in words]
    if None in spelled:
        return None
    line = ' '.join(spelled)
    encoding = getattr(stream if stream is not None else sys.stdout, 'encoding', None) or 'utf-8'
    try:
        same = line.encode(encoding).decode(encoding) == line == files.one_line(line)
    except (UnicodeError, LookupError):
        return None
    return line if same else None


def _install_hint(pin):
    if pin.get('source') and pin.get('commit'):
        place = f', folder {pin["folder"]}' if pin.get('folder') else ''
        line = command_line(
            ['studio.py', 'plugin', 'add', f'{pin["source"]}@{pin["commit"]}']
            + ([f'--folder={pin["folder"]}'] if pin.get('folder') else [])
        )
        how = (
            f'{line} --config <config> --output <new config>'
            if line is not None
            else 'studio.py plugin add with that source, commit and folder (the line is not printed: the folder holds a '
            'quote or a character this console does not print as itself)'
        )
        return f"; recorded source {pin['source']} at {pin['commit']}{place}: installed, on the user's word, with {how}"
    if pin.get('source'):
        return f'; recorded source {pin["source"]}'
    return ''


def enable_line(which):
    """The line that enables an installed plugin, whole, as it is run: `which`, what `plugin enable` takes of it
    (Snapshot.to_enable), and the two files the command asks for (a line printed without them stopped as it was typed)."""
    return f'studio.py plugin enable {which} --config <config> --output <new config>'


def to_have(snap, name, pin):
    """How to have here the version a project pins, as the end of a message: the line that enables it where the
    configuration holds it installed, with those for what it needs, else the one that installs it from where the pin
    says it came, or, where it does not say, that and what there is here ('' without a configuration, which is then what
    to give); where that version is on and cannot be used, enabling it again is refused for the same reason, and only
    what it needs is said."""
    if snap is None:
        return _install_hint(pin)
    if f'{name}@{pin["version"]}' not in snap.installed:
        return _install_hint(pin) or snap._other_hint(name)
    if name in snap.plugins and snap.plugins[name].version == pin['version']:
        return snap.needed([snap.plugins[name].key], '; ')
    line = f"; {enable_line(snap.to_enable(name, pin['version']))} enables it, on the user's word"
    return line + snap.needed(snap.versions(name, pin['version']))


def registry_config(config, environ=None):
    """The configuration a command's registry reads: its --config where given, else the file MUSIC_SKILL_CONFIG names
    (an absolute path, as studio.py's rule for it).  Read only to build the snapshot; a command's own --config keeps its
    meaning (filling it from the environment changed export-midi's output)."""
    if config is not None:
        return Path(config)
    named = (environ if environ is not None else os.environ).get('MUSIC_SKILL_CONFIG', '')
    if not named:
        return None
    from .homepath import at_home

    path = at_home(named)
    return path if path.is_absolute() else None


def read_config(path):
    """A configuration read for its plugin sections: by the name given, bounded, never through a link (as every
    configuration is read)."""
    from . import files

    data = files.read_json(os.path.abspath(path))
    if not isinstance(data, dict):
        raise ValueError(f'{path}: a configuration is a JSON object')
    return data


def plugin_section(cfg):
    """(installed, enabled) of a configuration: {"<name>@<version>": {...}} and {"<name>": "<name>@<version>"}."""
    sec = cfg.get('plugins') if isinstance(cfg, dict) else None
    if sec is None:
        return {}, {}
    if not isinstance(sec, dict) or set(sec) - {'installed', 'enabled'}:
        raise ValueError(
            'plugins in the configuration is {"installed": {...}, "enabled": {...}} (studio.py plugin writes it)'
        )
    installed, enabled = sec.get('installed') or {}, sec.get('enabled') or {}
    if not isinstance(installed, dict) or not isinstance(enabled, dict):
        raise ValueError('plugins.installed and plugins.enabled are objects')
    for key, entry in installed.items():
        if (
            not isinstance(entry, dict)
            or not isinstance(entry.get('folder'), str)
            or not SHA.fullmatch(str(entry.get('manifest_sha256')))
        ):
            raise ValueError(f"plugins.installed.{key} names its folder and its manifest's SHA-256")
        if entry.get('source_folder') is not None and folder_problem(entry['source_folder']):
            raise ValueError(
                f"plugins.installed.{key}.source_folder is the plugin's folder in its repository: {folder_problem(entry['source_folder'])}"
            )
    for name, key in enabled.items():
        if not isinstance(key, str) or key.partition('@')[0] != name:
            raise ValueError(f'plugins.enabled.{name} is "{name}@<version>"')
    return installed, enabled


# --- the manifest and the payload ------------------------------------------------------------------------------------


def check_path(rel):
    """Why a payload path is not one (None where it is): relative, '/' between folders, each name of letters, digits,
    '.', '_' and '-' not starting with '.' or '-' (so Python's __init__.py is one), none a name Windows reserves, and no
    compiled Python (a __pycache__ folder, .pyc or .pyo): the skill runs a plugin's source, and bytecode could run other
    code than the source a reader sees."""
    if not isinstance(rel, str) or not rel or len(rel) > 200:
        return 'a path is text of 1 to 200 characters'
    parts = rel.split('/')
    for seg in parts:
        if not SEGMENT.fullmatch(seg) or seg in ('.', '..'):
            return (
                f'{rel!r}: each name is letters, digits, ".", "_" and "-", not starting with "." or "-", joined by "/"'
            )
        if seg.split('.')[0].lower() in RESERVED:
            return f'{rel!r}: {seg!r} is a name Windows reserves'
        if seg == '__pycache__' or seg.lower().endswith(('.pyc', '.pyo')):
            return (
                f"{rel!r}: compiled Python is no payload file (the skill runs a plugin's source and writes no bytecode)"
            )
    if rel == MANIFEST:
        return 'the manifest is not listed in its own files (its SHA-256 is pinned outside it)'
    return None


def core_families():
    from . import styles

    return set(styles.core_registry()['families'])


def _optional(m):
    """The names a manifest's `optional` lists, and what is wrong with the list."""
    names = m.get('optional', [])
    if (
        not isinstance(names, list)
        or len(names) > MAX_OPTIONAL
        or not all(isinstance(x, str) and OPTIONAL.fullmatch(x) for x in names)
        or len(set(names)) != len(names)
    ):
        return set(), [
            'optional lists distinct names the plugin can do without: a top-level field ("screenshots"), a kind '
            '("provides.lineups") or a key of every command ("commands.icon")'
        ]
    return set(names), []


def manifest_view(m):
    """(the manifest as this skill reads it, the names left out of it).  A name this skill does not know that the
    manifest's `optional` lists is left out: a top-level field, a kind of `provides`, a key of every command's
    declaration.  A name it knows is kept and checked whether listed or not, and an unknown name not listed stays, for
    check_manifest to refuse.  The preview, the install, plugin check, the registry, plugin list and doctor all read this
    one view, so they say the same; the manifest's SHA-256 stays the published file's, and every listed file is still
    installed and checked by its hash."""
    if not isinstance(m, dict):
        return m, []
    listed = _optional(m)[0]
    view, left = dict(m), []
    for k in sorted(set(m) - MANIFEST_KEYS):
        if k in listed:
            del view[k]
            left.append(k)
    provides = m.get('provides')
    if isinstance(provides, dict):
        kept = {k: v for k, v in provides.items() if k in PROVIDES or f'provides.{k}' not in listed}
        left += [f'provides.{k}' for k in provides if k not in kept]
        drop = {n.partition('.')[2] for n in listed if n.startswith('commands.')} - set(COMMAND_KEYS)
        commands = kept.get('commands')
        found = (
            sorted({k for spec in commands.values() if isinstance(spec, dict) for k in spec} & drop)
            if isinstance(commands, dict)
            else []
        )
        if found:
            kept['commands'] = {
                name: {k: v for k, v in spec.items() if k not in drop} if isinstance(spec, dict) else spec
                for name, spec in commands.items()
            }
            left += [f'commands.{k}' for k in found]
        view['provides'] = kept
    return view, left


def left_out_line(left):
    """The line that names what a manifest's view left out, alike in the preview, plugin check, plugin list and doctor."""
    from . import files

    return 'left out as optional, not read by this skill: ' + ', '.join(files.one_line(str(n)) for n in left)


def code_uses(m):
    """The uses a manifest declares, in CODE_USES's order."""
    provides = m.get('provides') if isinstance(m, dict) else None
    return [u for u in CODE_USES if isinstance(provides, dict) and u in provides] if m.get('runs_code') else []


def use_problems(key, value, name):
    """What is wrong with a code use's declaration: `functions` {"<name>": {"help", "args": {"<arg>": type}}}, `review`
    {"help"}, `engines` {"<name>": {"kind": "instrument"|"effect", "help", "settings": {"<field>": type}, "range":
    [lowest, highest] for an instrument}}; a plugin that declares `review` takes no name of the core's question kinds."""
    types = ('text', 'number', 'bool', 'list', 'object')
    if key == 'review':
        if not (isinstance(value, dict) and set(value) == {'help'} and _text(value['help'], 300)):
            return ['provides.review is {"help": text}']
        from .review import QUESTION_KINDS

        return (
            [f"name {name!r} is one of the core's question kinds: a plugin that declares review takes another"]
            if name in QUESTION_KINDS
            else []
        )
    if not isinstance(value, dict) or not value or len(value) > 50:
        return [f'provides.{key} maps names to declarations (1 to 50)']
    bad = []
    for fn, spec in value.items():
        if not re.fullmatch(r'[a-z][a-z0-9_]{0,39}', str(fn)) or not isinstance(spec, dict):
            bad.append(f'provides.{key}: {fn!r} is lower-case letters, digits and _, declared by an object')
            continue
        if not _text(spec.get('help'), 300):
            bad.append(f'provides.{key}.{fn}.help is text')
        fields = spec.get('args' if key == 'functions' else 'settings', {})
        if not isinstance(fields, dict) or not all(
            re.fullmatch(r'[a-z][a-z0-9_]{0,39}', str(k)) and v in types for k, v in fields.items()
        ):
            bad.append(
                f'provides.{key}.{fn}.{"args" if key == "functions" else "settings"} maps names to one of {", ".join(types)}'
            )
        if key == 'functions' and set(spec) - {'help', 'args'}:
            bad.append(f'provides.functions.{fn}: {{"help", "args"}}')
        if key == 'functions' and isinstance(fields, dict):  # each is given by its name in plugins.call(...)
            taken = sorted(str(k) for k in fields if k == 'config' or keyword.iskeyword(str(k)))
            if taken:
                bad.append(
                    f'provides.functions.{fn}.args: {", ".join(taken)}: a composition script gives an argument by its '
                    'name, so it is no word of Python and not `config`, which names the configuration there'
                )
        if key == 'engines':
            if set(spec) - {'kind', 'help', 'settings', 'range'} or spec.get('kind') not in ('instrument', 'effect'):
                bad.append(f'provides.engines.{fn}: {{"kind": "instrument" | "effect", "help", "settings", "range"}}')
            elif spec['kind'] == 'instrument':
                r = spec.get('range')
                if not (
                    isinstance(r, list)
                    and len(r) == 2
                    and all(isinstance(x, int) and not isinstance(x, bool) and 0 <= x <= 127 for x in r)
                    and r[0] <= r[1]
                ):
                    bad.append(f'provides.engines.{fn}.range is [lowest, highest] MIDI keys, 0-127')
            elif 'range' in spec:
                bad.append(f'provides.engines.{fn}: an effect has no range')
    return bad


def _needs_hint(m):
    """Where an unknown name is refused: the skill the plugin says it needs, beside this one's version, so the reader
    knows whether a later skill reads it."""
    spec = (m.get('needs') or {}).get('skill') if isinstance(m.get('needs'), dict) else None
    return f' (the plugin needs the skill {spec}; this is {skill_version()})' if isinstance(spec, str) else ''


def check_manifest(m):
    """What makes `m` an invalid manifest: a list of messages, empty where it is valid.  It checks the view this skill
    reads (manifest_view): a name `optional` lists and this skill does not know is left out, not refused."""
    if not isinstance(m, dict):
        return ['the manifest is a JSON object']
    view, left = manifest_view(m)
    hint = _needs_hint(m)
    bad = _optional(m)[1] + [f'unknown field {k!r}{hint}' for k in sorted(set(view) - MANIFEST_KEYS)]
    m = view
    if m.get('interface') != INTERFACE:
        bad.append(f'interface {m.get("interface")!r}: this skill reads plugins of interface {INTERFACE}')
    name = m.get('name')
    if not (isinstance(name, str) and NAME.fullmatch(name)):
        bad.append('name is 2 to 40 lower-case letters, digits and hyphens')
    elif name == 'core' or name in core_families():
        bad.append(
            f'name {name!r} is taken by the core (core and the style families: {", ".join(sorted(core_families()))})'
        )
    try:
        parse_version(m.get('version'))
    except ValueError as e:
        bad.append(f'version: {e}')
    for key in ('author', 'license'):
        if not (isinstance(m.get(key), str) and 0 < len(m[key].strip()) <= 200):
            bad.append(f'{key} is text')
    if 'homepage' in m and not (
        isinstance(m['homepage'], str) and m['homepage'].startswith('https://') and len(m['homepage']) <= 300
    ):
        bad.append('homepage is an https URL')
    if 'description' in m and not (isinstance(m['description'], str) and len(m['description']) <= 2000):
        bad.append('description is text')
    needs = m.get('needs', {})
    if not isinstance(needs, dict) or set(needs) - {'skill', 'plugins'}:
        bad.append('needs is {"skill": "<range>", "plugins": {"<name>": "<range>"}}')
    else:
        try:
            if 'skill' in needs:
                check_range(needs['skill'])
            if not isinstance(needs.get('plugins', {}), dict):
                raise ValueError('needs.plugins maps names to ranges')
            for other, spec in needs.get('plugins', {}).items():
                if not NAME.fullmatch(str(other)) or other == name:
                    raise ValueError(f"needs.plugins: {other!r} is not another plugin's name")
                check_range(spec)
        except ValueError as e:
            bad.append(f'needs: {e}')
    runs = m.get('runs_code')
    if not isinstance(runs, bool):
        bad.append('runs_code is true or false')
    listed = m.get('files')
    if not isinstance(listed, dict) or not listed:
        bad.append('files maps every file of the payload but the manifest to its SHA-256')
        listed = {}
    elif len(listed) > MAX_FILES:
        bad.append(f'files lists more than {MAX_FILES} files')
    for rel, sha in listed.items():
        why = check_path(rel)
        if why:
            bad.append(f'files: {why}')
        if not (isinstance(sha, str) and SHA.fullmatch(sha)):
            bad.append(f'files.{rel}: a SHA-256 in lower-case hex')
    provides = m.get('provides')
    kinds_left = [n for n in left if n.startswith('provides.')]
    if isinstance(provides, dict) and not provides and kinds_left:
        bad.append(
            f'provides: no kind this skill reads is left once {", ".join(kinds_left)} is left out as optional{hint}'
        )
    elif not isinstance(provides, dict) or not provides:
        bad.append(f'provides names what the plugin provides: {", ".join(PROVIDES)}')
        provides = {}
    for key, value in provides.items():
        if key not in PROVIDES:
            bad.append(f'provides: {key!r} is none of {", ".join(PROVIDES)}{hint}')
        elif key in DATA_KINDS:
            if not (isinstance(value, str) and value in listed and value.endswith('.json')):
                bad.append(f"provides.{key} is a .json file of the payload's files")
        elif key == 'guides':
            if not (
                isinstance(value, list)
                and value
                and all(isinstance(g, str) and g in listed and g.endswith('.md') for g in value)
            ):
                bad.append("provides.guides lists Markdown files of the payload's files")
        elif key in CODE_USES and runs is not True:
            bad.append(f'provides.{key} belongs to a plugin that runs code (runs_code true)')
        elif key == 'commands':
            from .coderun import command_problems

            bad += command_problems(value, hint)
        else:
            bad += use_problems(key, value, name)
    code_keys = {'entry', 'python_needs', 'timeout_s'}
    if runs is True:
        if not (isinstance(m.get('entry'), str) and m['entry'] in listed and m['entry'].endswith('.py')):
            bad.append("entry is a .py file of the payload's files")
        pn = m.get('python_needs', {})
        if not isinstance(pn, dict) or not all(
            re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,63}', str(k)) and isinstance(v, str) for k, v in pn.items()
        ):
            bad.append('python_needs maps package names to version ranges')
        else:
            for spec in pn.values():
                try:
                    check_range(spec)
                except ValueError as e:
                    bad.append(f'python_needs: {e}')
        if not (
            isinstance(m.get('timeout_s'), int)
            and not isinstance(m.get('timeout_s'), bool)
            and 1 <= m['timeout_s'] <= MAX_TIMEOUT
        ):
            bad.append(f'timeout_s is a whole number of seconds from 1 to {MAX_TIMEOUT}')
    elif runs is False and code_keys & set(m):
        bad.append(f'{", ".join(sorted(code_keys & set(m)))}: only a plugin that runs code (runs_code true) has these')
    if 'skills' in m and not isinstance(m['skills'], dict):
        bad.append('skills is an object (reserved for other skills; this skill ignores it)')
    return bad


def file_sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def read_manifest(folder):
    """(the manifest, its SHA-256) of a plugin folder: a regular file, bounded, read as JSON."""
    from . import files

    path = Path(folder) / MANIFEST
    if not files.regular_file(path):
        raise ValueError(f"{folder}: no {MANIFEST} (a plugin's manifest, a regular file at its top)")
    if os.path.getsize(path) > MAX_MANIFEST:
        raise ValueError(f'{path}: a manifest is at most {MAX_MANIFEST} bytes')
    data = path.read_bytes()
    return files.loads(data), hashlib.sha256(data).hexdigest()


def payload_problems(folder, m):
    """What is wrong with a plugin folder against its manifest: a listed file missing, changed, too large or reached
    through a link; a file or a link it does not list (a `__pycache__` too); the payload over its bound."""
    from . import files

    folder = Path(folder)
    if not files.real_folder(folder):
        return [f'{folder}: not a folder (a link to one is not taken)']
    listed = m.get('files') if isinstance(m.get('files'), dict) else {}
    bad, total, seen = [], 0, set()
    for here, dirs, names in os.walk(folder, followlinks=False):
        for d in list(dirs):
            p = Path(here, d)
            if files.linked(p):
                bad.append(f'{p.relative_to(folder).as_posix()}: a link (a payload holds files and folders only)')
                dirs.remove(d)
        for n in names:
            p = Path(here, n)
            rel = p.relative_to(folder).as_posix()
            if rel == MANIFEST:
                continue
            s = files.lstat(p)
            if s is None or not stat.S_ISREG(s.st_mode) or files.linked(p):
                bad.append(f'{rel}: not a regular file')
                continue
            if rel not in listed:
                bad.append(f"{rel}: not listed in the manifest's files")
                continue
            seen.add(rel)
            total += s.st_size
            if s.st_size > MAX_FILE:
                bad.append(f'{rel}: over {MAX_FILE} bytes')
            elif file_sha256(p) != listed[rel]:
                bad.append(f"{rel}: its SHA-256 is not the manifest's")
    bad += [
        f'{rel}: listed but missing'
        for rel in sorted(set(listed) - seen)
        if check_path(rel) is None and not any(b.startswith(f'{rel}:') for b in bad)
    ]
    if total > MAX_PAYLOAD:
        bad.append(f'the payload is over {MAX_PAYLOAD} bytes')
    return bad


def source_problems(folder, m):
    """An author's folder against its manifest, as `plugin add` takes it, which installs the listed files alone and lets
    a repository hold more: each listed file a regular file reached through no link, within its bound and of its hash,
    the listed files within the payload's.  Returns (the problems, the files there it does not list): those stay out of
    an install (a README, tests), so they are no problem; dot-named entries and __pycache__ are not taken (no payload
    holds them)."""
    from . import files

    folder = Path(folder)
    if not files.real_folder(folder):
        return [f'{folder}: not a folder (a link to one is not taken)'], []
    listed = m.get('files') if isinstance(m.get('files'), dict) else {}
    bad, total = [], 0
    for rel, sha in listed.items():
        if check_path(rel) is not None:
            continue  # check_manifest names it
        p = folder / Path(*rel.split('/'))
        try:
            files.no_links(p, below=folder)
        except ValueError:
            bad.append(f'{rel}: reached through a link (a payload holds files and folders only)')
            continue
        s = files.lstat(p)
        if s is None:
            bad.append(f'{rel}: listed but missing')
            continue
        if not stat.S_ISREG(s.st_mode):
            bad.append(f'{rel}: not a regular file')
            continue
        total += s.st_size
        if s.st_size > MAX_FILE:
            bad.append(f'{rel}: over {MAX_FILE} bytes')
        elif file_sha256(p) != sha:
            bad.append(f"{rel}: its SHA-256 is not the manifest's")
    if total > MAX_PAYLOAD:
        bad.append(f'the payload is over {MAX_PAYLOAD} bytes')
    unlisted = []
    for here, dirs, names in os.walk(folder, followlinks=False):
        dirs[:] = sorted(
            d for d in dirs if not d.startswith('.') and d != '__pycache__' and not files.linked(Path(here, d))
        )
        for n in sorted(names):
            rel = Path(here, n).relative_to(folder).as_posix()
            if rel != MANIFEST and rel not in listed and not n.startswith('.'):
                unlisted.append(rel)
    return bad, unlisted


def read_data(folder, rel):
    from . import files

    path = Path(folder, *rel.split('/'))
    if os.path.getsize(path) > MAX_DATA:
        raise ValueError(f'{rel}: a data file is at most {MAX_DATA} bytes')
    return files.loads(path.read_bytes())


# --- the four kinds, each by its own validator --------------------------------------------------------


def _text(x, most=4000):
    return isinstance(x, str) and 0 < len(x.strip()) <= most


def envelope(row, kind):
    """What is wrong with an envelope row: {"id", "basis": "sourced"|"taste", "sources": [{"cite", "url"}], "entry"}."""
    if not isinstance(row, dict):
        return [f'{kind}: each row is an object']
    bad = [f'unknown field {k!r}' for k in sorted(set(row) - ENVELOPE)]
    if not isinstance(row.get('id'), str):
        bad.append('id is text')
    if row.get('basis') not in ('sourced', 'taste'):
        bad.append('basis is "sourced" (with its sources) or "taste" (the author\'s choice)')
    src = row.get('sources', [])
    if not isinstance(src, list) or not all(
        isinstance(s, dict)
        and _text(s.get('cite'), 1000)
        and set(s) <= {'cite', 'url'}
        and (s.get('url') is None or (isinstance(s['url'], str) and s['url'].startswith('https://')))
        for s in src
    ):
        bad.append('sources lists {"cite": text, "url": an https URL (optional)}')
    elif row.get('basis') == 'sourced' and not src:
        bad.append('a sourced row cites at least one source')
    if not isinstance(row.get('entry'), dict):
        bad.append("entry is an object in the core's own shape for the kind")
    return bad


def _rows(data, key, kind):
    rows = data.get(key, []) if isinstance(data, dict) else None
    if not isinstance(rows, list):
        raise ValueError(f'{kind}: "{key}" is a list of rows')
    return rows


def _cites(plugin, owner, row, sep='#'):
    """The row's citations as sources-table entries: a style family's or entry's `<plugin>:<owner>#<n>`, a tool's
    `<plugin>:<tool>.<n>`, so a family and a tool of one name keep their own."""
    return {
        f'{plugin}:{owner}{sep}{n}': {k: v for k, v in s.items() if k in ('cite', 'url')}
        for n, s in enumerate(row.get('sources') or [], 1)
    }


def validate_styles(plugin, data, core, guides, own_tools):
    """(families, entries, sources, problems) of a plugin's style file, qualified: families and entries in the core's
    shape under `<plugin>:<family>` and `<plugin>:<family>/<sub>`; problems as (where, message)."""
    problems, families, entries, sources = [], {}, {}, {}
    if not isinstance(data, dict) or set(data) - {'families', 'entries', 'note'}:
        return {}, {}, {}, [('styles', 'the file is {"families": [rows], "entries": [rows]}')]
    checks = core['checks']
    catalog_kinds, catalog_roles, core_tools = _catalog_words()
    genres = {
        v['published_mix']['genre']
        for v in list(core['families'].values()) + list(core['styles'].values())
        if isinstance(v.get('published_mix'), dict) and v['published_mix'].get('genre')
    }
    local_entries = {r.get('id') for r in _rows(data, 'entries', 'styles') if isinstance(r, dict)}

    def check_overrides(where, over):
        out = []
        if not isinstance(over, dict):
            return ['checks maps a core check to its override']
        for c, o in over.items():
            if c not in checks:
                out.append(f'checks.{c}: not a check of the core ({", ".join(checks)})')
                continue
            if not isinstance(o, dict) or set(o) - {'params', 'ask', 'origin', 'source', 'witnesses_source'}:
                out.append(f'checks.{c}: {{"params", "ask", "origin", "source"}}')
                continue
            if o.get('origin') not in ('source', 'ours') or (
                o.get('origin') == 'source' and not _text(o.get('source'))
            ):
                out.append(f'checks.{c}: origin is "source" (with its source as text) or "ours"')
            if 'ask' in o and not isinstance(o['ask'], bool):
                out.append(f'checks.{c}.ask is true or false')
            params = o.get('params', {})
            known = checks[c].get('params', {})
            if not isinstance(params, dict):
                out.append(f'checks.{c}.params is an object')
                continue
            for k, v in params.items():
                if k not in known:
                    out.append(
                        f'checks.{c}.params.{k}: not a parameter of the check ({", ".join(known) or "it has none"})'
                    )
                elif isinstance(known[k], bool) != isinstance(v, bool) or (
                    not isinstance(known[k], bool)
                    and isinstance(known[k], (int, float))
                    and not (isinstance(v, (int, float)) and v == v and abs(v) != float('inf') and v >= 0)
                ):
                    out.append(
                        f"checks.{c}.params.{k}: a value of the core's kind (the default is {known[k]!r}), in its units"
                    )
                elif isinstance(known[k], str) and not isinstance(v, str):
                    out.append(f"checks.{c}.params.{k}: text, as the core's default {known[k]!r}")
        return out

    def check_mix(spec):
        if not isinstance(spec, dict):
            return ['published_mix is an object']
        if spec.get('slope') is None:
            return (
                []
                if set(spec) <= {'slope', 'why_none'} and _text(spec.get('why_none'))
                else ['published_mix without a slope says why (why_none)']
            )
        if (
            set(spec) - {'genre', 'slope', 'source'}
            or spec.get('genre') not in genres
            or not isinstance(spec.get('slope'), (int, float))
            or not _text(spec.get('source'))
        ):
            return [
                f'published_mix is {{"genre": one of {", ".join(sorted(genres))}, "slope": a number, "source": text}}'
            ]
        return []

    def check_map(value):
        anchorless = value.split('#', 1)[0] if isinstance(value, str) else None
        return (
            []
            if anchorless in guides
            else ['map names a guide of the same plugin (provides.guides), with an optional #anchor']
        )

    for row in _rows(data, 'families', 'styles'):
        bad = envelope(row, 'styles family')
        fid = row.get('id') if isinstance(row, dict) else None
        if isinstance(fid, str) and not LOCAL.fullmatch(fid):
            bad.append('a family id is lower-case letters, digits, - and _')
        entry = row.get('entry') if isinstance(row, dict) else None
        if isinstance(entry, dict):
            bad += [
                f'unknown field {k!r} (a plugin family takes map, checks, treatments and published_mix)'
                for k in sorted(set(entry) - {'map', 'checks', 'treatments', 'published_mix'})
            ]
            if 'map' in entry:
                bad += check_map(entry['map'])
            if 'checks' in entry:
                bad += check_overrides(fid, entry['checks'])
            if 'published_mix' in entry:
                bad += check_mix(entry['published_mix'])
            cites = row.get('sources') or []
            treat = entry.get('treatments', {})
            if not isinstance(treat, dict):
                bad.append('treatments maps a role to its rows')
                treat = {}
            for role, rows in treat.items():
                if role not in catalog_roles or not isinstance(rows, list):
                    bad.append(
                        f'treatments.{role}: a role of the processing catalog ({", ".join(catalog_roles)}) and a list of rows'
                    )
                    continue
                for t in rows:
                    if not isinstance(t, dict) or set(t) - {
                        'kind',
                        'tools',
                        'how',
                        'context',
                        'source',
                        'also',
                        'styles',
                        'none',
                    }:
                        bad.append(
                            f'treatments.{role}: each row is {{"kind", "tools", "how", "context", "source", "also", "styles", "none"}}'
                        )
                        continue
                    if t.get('kind') not in catalog_kinds:
                        bad.append(f'treatments.{role}: kind is one of {", ".join(catalog_kinds)}')
                    tools_named = t.get('tools', [])
                    if not isinstance(tools_named, list) or any(
                        x not in core_tools and x not in own_tools for x in tools_named
                    ):
                        bad.append(f"treatments.{role}: tools are ids of the core catalog or of this plugin's effects")
                    for k in ('how', 'context'):
                        if not _text(t.get(k)):
                            bad.append(f'treatments.{role}: {k} is text')
                    refs = [t.get('source')] + list(
                        t.get('also', []) if isinstance(t.get('also', []), list) else [None]
                    )
                    if any(not (isinstance(r, int) and not isinstance(r, bool) and 1 <= r <= len(cites)) for r in refs):
                        bad.append(
                            f"treatments.{role}: source and also are numbers of the family row's sources (1 for the first)"
                        )
                    if 'styles' in t and (
                        not isinstance(t['styles'], list) or any(s not in local_entries for s in t['styles'])
                    ):
                        bad.append(f"treatments.{role}: styles are entries of this plugin's style file")
                    if 'none' in t and not isinstance(t['none'], bool):
                        bad.append(f'treatments.{role}: none is true or false')
        if isinstance(fid, str) and f'{plugin}:{fid}' in families:
            bad.append('the family is listed twice')
        if bad:
            problems += [(f'styles family {fid}', b) for b in bad]
            continue
        q = f'{plugin}:{fid}'
        e = copy.deepcopy(entry)
        own = _cites(plugin, fid, row)
        keys = list(own)
        for role, rows in e.get('treatments', {}).items():
            for t in rows:
                t['source'] = keys[t['source'] - 1]
                if 'also' in t:
                    t['also'] = [keys[i - 1] for i in t['also']]
                if 'styles' in t:
                    t['styles'] = [f'{plugin}:{s}' for s in t['styles']]
                t['tools'] = list(t.get('tools', []))
        e['plugin'] = plugin
        families[q] = e
        sources.update(own)
    for row in _rows(data, 'entries', 'styles'):
        bad = envelope(row, 'styles entry')
        eid = row.get('id') if isinstance(row, dict) else None
        fam, _, sub = eid.partition('/') if isinstance(eid, str) else ('', '', '')
        if isinstance(eid, str) and (not LOCAL.fullmatch(fam) or not LOCAL.fullmatch(sub)):
            bad.append('an entry id is "<family>/<sub-style>", each part lower-case letters, digits, - and _')
        elif isinstance(eid, str) and f'{plugin}:{fam}' not in families:
            bad.append(f"its family {fam!r} is not one of this plugin's families")
        entry = row.get('entry') if isinstance(row, dict) else None
        if isinstance(entry, dict):
            bad += [
                f'unknown field {k!r} (a plugin entry takes family, map, checks, tempo_bpm and published_mix)'
                for k in sorted(set(entry) - {'family', 'map', 'checks', 'tempo_bpm', 'published_mix'})
            ]
            if 'family' in entry and entry['family'] != fam:
                bad.append(f'family is {fam!r}, as its id says')
            if 'map' in entry:
                bad += check_map(entry['map'])
            if 'checks' in entry:
                bad += check_overrides(eid, entry['checks'])
            if 'published_mix' in entry:
                bad += check_mix(entry['published_mix'])
            if 'tempo_bpm' in entry:
                tb = entry['tempo_bpm']
                rng = tb.get('range') if isinstance(tb, dict) else None
                if not (
                    isinstance(tb, dict)
                    and set(tb) <= {'range', 'source'}
                    and isinstance(rng, list)
                    and len(rng) == 2
                    and all(isinstance(x, (int, float)) and not isinstance(x, bool) and 30 <= x <= 300 for x in rng)
                    and rng[0] <= rng[1]
                    and _text(tb.get('source'))
                ):
                    bad.append(
                        'tempo_bpm is {"range": [lowest, highest] quarter-note BPM from 30 to 300, "source": text}'
                    )
        if isinstance(eid, str) and f'{plugin}:{eid}' in entries:
            bad.append('the entry is listed twice')
        if bad:
            problems += [(f'styles entry {eid}', b) for b in bad]
            continue
        e = copy.deepcopy(entry)
        e['family'] = f'{plugin}:{fam}'
        e['plugin'] = plugin
        entries[f'{plugin}:{eid}'] = e
        sources.update(_cites(plugin, eid, row))
    return families, entries, sources, problems


def validate_vocabulary(plugin, data, families, styles_all):
    """(the plugin's vocabulary in the core's shape under its qualified families, problems): each row is projected to
    the core shape and the core's own check (vocabulary.check) runs on it with the merged families and styles."""
    vocabulary = _vocabulary_module()
    if not isinstance(data, dict) or set(data) - {'entries', 'gaps', 'note'}:
        return {}, [('vocabulary', 'the file is {"entries": [rows], "gaps": [rows]}')]
    problems, out = [], {}
    own_families = {f.partition(':')[2] for f in families if f.startswith(plugin + ':')}
    for row in _rows(data, 'entries', 'vocabulary'):
        bad = envelope(row, 'vocabulary')
        vid = row.get('id') if isinstance(row, dict) else None
        fam = vid.split('.', 1)[0] if isinstance(vid, str) else None
        entry = row.get('entry') if isinstance(row, dict) else None
        if isinstance(vid, str) and fam not in own_families:
            bad.append(f"its family {fam!r} is not one of this plugin's style families")
        if isinstance(entry, dict):
            if entry.get('id') != vid:
                bad.append("entry.id is the row's id")
            if (row.get('basis') == 'sourced') != (entry.get('status') == 'documented'):
                bad.append(
                    'a sourced row is a documented entry (status "documented"), a taste row a chosen one (status "choice")'
                )
        if bad:
            problems += [(f'vocabulary {vid}', b) for b in bad]
            continue
        e = copy.deepcopy(entry)
        e['id'] = f'{plugin}:{vid}'
        if isinstance(e.get('styles'), list) and e['styles'] != ['*']:
            e['styles'] = [f'{plugin}:{s}' for s in e['styles']]
        single = {'version': 1, 'families': {f'{plugin}:{fam}': {'entries': [e]}}}
        msgs = vocabulary.check(single, list(families), list(styles_all))
        if msgs:
            problems += [(f'vocabulary {vid}', m) for m in msgs]
            continue
        out.setdefault(f'{plugin}:{fam}', {'entries': [], 'gaps': []})['entries'].append(e)
    for g in _rows(data, 'gaps', 'vocabulary'):
        if (
            not isinstance(g, dict)
            or g.get('family') not in own_families
            or set(g) - {'family', 'looked_for', 'where', 'note'}
            or not _text(g.get('looked_for'))
            or not _text(g.get('where'))
        ):
            problems.append(
                (
                    'vocabulary gap',
                    '{"family": one of this plugin\'s families, "looked_for", "where", "note" (optional)}',
                )
            )
            continue
        out.setdefault(f'{plugin}:{g["family"]}', {'entries': [], 'gaps': []})['gaps'].append(
            {k: v for k, v in g.items() if k != 'family'}
        )
    counts = {}
    for body in out.values():
        for e in body['entries']:
            counts[e['id']] = counts.get(e['id'], 0) + 1
    for fam, body in out.items():
        twice = [e for e in body['entries'] if counts[e['id']] > 1]
        problems += [(f'vocabulary {e["id"]}', 'the id is used twice') for e in twice[::2]]
        body['entries'] = [e for e in body['entries'] if counts[e['id']] == 1]
    return out, problems


def validate_lineups(plugin, data):
    """({`<plugin>:<id>`: {"use", "parts"}}, problems): each line-up's parts, each a `--part` of `start` as starter.parse
    reads it ("<id> <role> <instrument words or sound>"), 1 to 64 of them, each id once."""
    from .starter import parse

    if not isinstance(data, dict) or set(data) - {'entries', 'note'}:
        return {}, [('lineups', 'the file is {"entries": [rows]}')]
    out, problems = {}, []
    for row in _rows(data, 'entries', 'lineups'):
        bad = envelope(row, 'line-up')
        lid = row.get('id') if isinstance(row, dict) else None
        entry = row.get('entry') if isinstance(row, dict) else None
        if isinstance(lid, str) and not LOCAL.fullmatch(lid):
            bad.append('a line-up id is lower-case letters, digits, - and _')
        if isinstance(entry, dict):
            parts = entry.get('parts')
            if (
                set(entry) - {'use', 'parts'}
                or not _text(entry.get('use'), 300)
                or not isinstance(parts, list)
                or not 1 <= len(parts) <= 64
                or not all(isinstance(x, str) and 0 < len(x) <= 300 for x in parts)
            ):
                bad.append(
                    'entry is {"use": text, "parts": ["<id> <role> <instrument words or sound>", ...]}, 1 to 64 parts'
                )
            else:
                try:
                    ids = [ident for ident, _, _ in parse([], parts)[1]]
                    if len(set(ids)) != len(ids):
                        raise ValueError('a part id is given twice')
                except ValueError as e:
                    bad.append(f'parts: {e}')
        if isinstance(lid, str) and f'{plugin}:{lid}' in out:
            bad.append('the line-up is listed twice')
        if bad:
            problems += [(f'line-up {lid}', b) for b in bad]
            continue
        out[f'{plugin}:{lid}'] = {'use': entry['use'], 'parts': list(entry['parts']), 'plugin': plugin}
    return out, problems


def validate_patterns(plugin, data):
    """({`<plugin>:<id>`: {"meter", "steps", "voices", "accents", "use"}}, problems): each pattern one bar of its meter's
    steps (blocks' grid: sixteenths, twelve in 6/8 as in 3/4) per voice, x a hit, o a probable hit, . a rest, as the
    blocks read an inline pattern; `accents` a mask of its own per voice, > an accent and . none."""
    from .blocks import _grid

    if not isinstance(data, dict) or set(data) - {'entries', 'note'}:
        return {}, [('patterns', 'the file is {"entries": [rows]}')]
    out, problems = {}, []
    for row in _rows(data, 'entries', 'patterns'):
        bad = envelope(row, 'pattern')
        pid = row.get('id') if isinstance(row, dict) else None
        entry = row.get('entry') if isinstance(row, dict) else None
        if isinstance(pid, str) and not LOCAL.fullmatch(pid):
            bad.append('a pattern id is lower-case letters, digits, - and _')
        if isinstance(entry, dict):
            meter, steps = entry.get('meter'), entry.get('steps')
            voices, accents = entry.get('voices'), entry.get('accents', {})
            try:
                if set(entry) - {'meter', 'steps', 'voices', 'accents', 'use'} or not _text(entry.get('use'), 300):
                    raise ValueError(
                        'entry is {"meter": [beats, unit], "steps": n, "voices": {...}, "accents": {...}, "use": text}'
                    )
                if not (
                    isinstance(meter, list)
                    and len(meter) == 2
                    and all(isinstance(x, int) and not isinstance(x, bool) for x in meter)
                ):
                    raise ValueError('meter is [beats, unit], such as [4, 4] or [6, 8]')
                grid = _grid(tuple(meter))[1]
                if steps != grid:
                    raise ValueError(f"steps is the bar of {meter[0]}/{meter[1]} in the blocks' steps: {grid}")
                if (
                    not isinstance(voices, dict)
                    or not voices
                    or not all(
                        LOCAL.fullmatch(str(v))
                        and isinstance(bar, str)
                        and len(bar) == steps
                        and not set(bar) - set('xo.')
                        for v, bar in voices.items()
                    )
                    or not any(set(bar) & set('xo') for bar in voices.values())
                ):
                    raise ValueError(
                        f'voices maps a voice to one bar of {steps} steps, each x, o or ., with a hit somewhere'
                    )
                if not isinstance(accents, dict) or not all(
                    v in voices and isinstance(bar, str) and len(bar) == steps and not set(bar) - set('>.')
                    for v, bar in accents.items()
                ):
                    raise ValueError(f'accents maps a voice of voices to one bar of {steps} steps, each > or .')
            except ValueError as e:
                bad.append(str(e))
        if isinstance(pid, str) and f'{plugin}:{pid}' in out:
            bad.append('the pattern is listed twice')
        if bad:
            problems += [(f'pattern {pid}', b) for b in bad]
            continue
        out[f'{plugin}:{pid}'] = {
            'meter': list(entry['meter']),
            'steps': entry['steps'],
            'voices': dict(entry['voices']),
            'accents': dict(entry.get('accents', {})),
            'use': entry['use'],
            'plugin': plugin,
        }
    return out, problems


def bank_problem(entry):
    """Why a bank's recipe is not one (None where it is): who made it and under what licence, the credit its author asks
    for, the archive (an https URL, its exact size and SHA-256, one of BANK_FORMATS), the SFZ in it and the folder its
    samples lie in, a short preset name for a SoundFont (19 Latin-1 characters, as soundbank.py requires) and its program,
    and how it plays: built into a SoundFont (`soundfont`) or played by sfizz (`sfizz`)."""
    keys = {
        'title',
        'author',
        'license',
        'license_url',
        'credit',
        'source',
        'sfz',
        'folder',
        'preset',
        'program',
        'plays',
    }
    if not isinstance(entry, dict) or set(entry) - keys:
        return f'entry is {{{", ".join(sorted(keys))}}}'
    for k in ('title', 'author', 'license', 'credit'):
        if not _text(entry.get(k), 300):
            return f'{k} is text'
    if not (isinstance(entry.get('license_url'), str) and entry['license_url'].startswith('https://')):
        return 'license_url is an https URL'
    src = entry.get('source')
    if (
        not isinstance(src, dict)
        or set(src) != {'url', 'size', 'sha256', 'format'}
        or not (isinstance(src['url'], str) and src['url'].startswith('https://') and len(src['url']) <= 500)
        or not (
            isinstance(src['size'], int) and not isinstance(src['size'], bool) and 0 < src['size'] <= MAX_BANK_ARCHIVE
        )
        or not (isinstance(src['sha256'], str) and SHA.fullmatch(src['sha256']))
        or src['format'] not in BANK_FORMATS
    ):
        return f'source is {{"url": an https URL, "size": its bytes (at most {MAX_BANK_ARCHIVE}), "sha256", "format": one of {", ".join(BANK_FORMATS)}}}'
    for k in ('sfz', 'folder'):
        v = entry.get(k)
        if (
            not isinstance(v, str)
            or not v
            or any(seg in ('', '.', '..') or not SEGMENT.fullmatch(seg) for seg in v.split('/'))
        ):
            return f'{k} is a path inside the archive, "/" between its folders'
    if not entry['sfz'].startswith(entry['folder'] + '/') or not entry['sfz'].lower().endswith('.sfz'):
        return 'sfz is the .sfz file inside folder'
    preset = entry.get('preset')
    if not (
        isinstance(preset, str) and 0 < len(preset) <= 19 and all(32 <= ord(c) <= 255 and c != '\x7f' for c in preset)
    ):
        return 'preset is a SoundFont preset name: 1 to 19 Latin-1 characters'
    if not (
        isinstance(entry.get('program', 0), int)
        and not isinstance(entry.get('program', 0), bool)
        and 0 <= entry.get('program', 0) <= 127
    ):
        return 'program is a General MIDI program, 0-127 (0 where the recipe gives none)'
    if entry.get('plays') not in ('soundfont', 'sfizz'):
        return 'plays is "soundfont" (built by soundbank.py sfz, played by FluidSynth) or "sfizz" (played by sfizz)'
    return None


def validate_banks(plugin, data):
    """({`<plugin>:<id>`: recipe}, problems): each bank's recipe (bank_problem); no sample is in a pack, which names the
    author's own page to fetch from on the user's word (studio.py plugin fetch)."""
    if not isinstance(data, dict) or set(data) - {'entries', 'note'}:
        return {}, [('banks', 'the file is {"entries": [rows]}')]
    out, problems = {}, []
    for row in _rows(data, 'entries', 'banks'):
        bad = envelope(row, 'bank')
        bid = row.get('id') if isinstance(row, dict) else None
        if isinstance(bid, str) and not re.fullmatch(r'[a-z][a-z0-9_]{0,47}', bid):
            bad.append('a bank id is lower-case letters, digits and _, starting with a letter')
        why = bank_problem(row.get('entry')) if isinstance(row, dict) and isinstance(row.get('entry'), dict) else None
        if why:
            bad.append(why)
        if isinstance(bid, str) and f'{plugin}:{bid}' in out:
            bad.append('the bank is listed twice')
        if bad:
            problems += [(f'bank {bid}', b) for b in bad]
            continue
        out[f'{plugin}:{bid}'] = {
            **copy.deepcopy(row['entry']),
            'program': row['entry'].get('program', 0),
            'plugin': plugin,
        }
    return out, problems


def validate_surge_patches(plugin, data, files_listed):
    """({`<plugin>:<id>`: row}, problems): each a Surge XT patch of the pack (`file`, an .fxp of its payload), its role,
    its transpose and the catalog's measured fields (PATCH_MEASURED, which studio.py plugin measure writes); a patch not
    yet measured is named and left out, as the readers of a Surge part read its measured row."""
    if not isinstance(data, dict) or set(data) - {'entries', 'note'}:
        return {}, [('surge_patches', 'the file is {"entries": [rows]}')]
    out, problems = {}, []
    for row in _rows(data, 'entries', 'surge_patches'):
        bad = envelope(row, 'Surge patch')
        pid = row.get('id') if isinstance(row, dict) else None
        entry = row.get('entry') if isinstance(row, dict) else None
        if isinstance(pid, str) and not LOCAL.fullmatch(pid):
            bad.append('a patch id is lower-case letters, digits, - and _')
        if isinstance(entry, dict):
            if set(entry) - {'file', 'role', 'transpose', *PATCH_MEASURED}:
                bad.append(f'entry is {{"file", "role", "transpose", {", ".join(PATCH_MEASURED)}}}')
            elif not (
                isinstance(entry.get('file'), str)
                and entry['file'] in files_listed
                and entry['file'].lower().endswith('.fxp')
            ):
                bad.append("file is an .fxp of the payload's files")
            elif _surge_way(entry):
                bad.append(_surge_way(entry))
            elif not isinstance(entry.get('measured'), dict):
                bad.append(
                    'not measured: studio.py plugin measure <the plugin folder> --config <a configuration with Surge XT> writes its figures'
                )
        if isinstance(pid, str) and f'{plugin}:{pid}' in out:
            bad.append('the patch is listed twice')
        if bad:
            problems += [(f'Surge patch {pid}', b) for b in bad]
            continue
        out[f'{plugin}:{pid}'] = {
            'file': entry['file'],
            'sha256': files_listed[entry['file']],
            'role': entry['role'],
            'transpose': entry.get('transpose', 0),
            **{k: copy.deepcopy(entry.get(k)) for k in PATCH_MEASURED if k in entry},
            'plugin': plugin,
        }
    return out, problems


def validate_presets(plugin, data):
    """({`<plugin>:<name>`: {"use", "patch"}}, problems): each patch checked on a test track through synth.validate,
    called and not changed (the track has an id, without one a typo raised KeyError)."""
    from . import synth
    from .model import KNOWN

    if not isinstance(data, dict) or set(data) - {'entries', 'note'}:
        return {}, [('synth_presets', 'the file is {"entries": [rows]}')]
    out, problems = {}, []
    for row in _rows(data, 'entries', 'synth_presets'):
        bad = envelope(row, 'synth preset')
        pid = row.get('id') if isinstance(row, dict) else None
        entry = row.get('entry') if isinstance(row, dict) else None
        if isinstance(pid, str) and not LOCAL.fullmatch(pid):
            bad.append('a preset id is lower-case letters, digits, - and _')
        if isinstance(entry, dict):
            if (
                set(entry) - {'use', 'patch'}
                or not _text(entry.get('use'), 300)
                or not isinstance(entry.get('patch'), dict)
            ):
                bad.append('entry is {"use": text, "patch": {...}}, as references/synth-presets.json')
            else:
                extra = set(entry['patch']) - (KNOWN['synth'] - {'preset'})
                if extra:
                    bad.append(f'patch: unknown field {sorted(extra)[0]!r} (references/schema-sounds.md, synth)')
                else:
                    try:
                        synth.validate({'id': 'plugin_test', 'engine': 'synth', 'synth': copy.deepcopy(entry['patch'])})
                    except (ValueError, TypeError, KeyError, AttributeError) as e:
                        bad.append(f'patch: {e}')
        if isinstance(pid, str) and f'{plugin}:{pid}' in out:
            bad.append('the preset is listed twice')
        if bad:
            problems += [(f'synth preset {pid}', b) for b in bad]
            continue
        out[f'{plugin}:{pid}'] = {'use': entry['use'], 'patch': copy.deepcopy(entry['patch']), 'plugin': plugin}
    return out, problems


TOOL_FIELDS = {
    'kinds',
    'summary',
    'character',
    'roles',
    'where',
    'needs',
    'fragment',
    'repeat',
    'watch',
    'name',
    'prefer',
}


def validate_effects(plugin, data):
    """({`<plugin>:<tool>`: a catalog tool}, sources, problems): each tool's fragment applied to a complete small
    project and that project validated (validate takes a project, not a track)."""
    if not isinstance(data, dict) or set(data) - {'entries', 'note'}:
        return {}, {}, [('effects', 'the file is {"entries": [rows]}')]
    kinds, roles, _ = _catalog_words()
    out, sources, problems = {}, {}, []
    for row in _rows(data, 'entries', 'effects'):
        bad = envelope(row, 'effect')
        tid = row.get('id') if isinstance(row, dict) else None
        entry = row.get('entry') if isinstance(row, dict) else None
        if isinstance(tid, str) and not LOCAL.fullmatch(tid):
            bad.append('a tool id is lower-case letters, digits, - and _')
        if isinstance(entry, dict):
            bad += [
                f'unknown field {k!r} (a tool takes {", ".join(sorted(TOOL_FIELDS))})'
                for k in sorted(set(entry) - TOOL_FIELDS)
            ]
            if not (
                isinstance(entry.get('kinds'), list) and entry['kinds'] and all(k in kinds for k in entry['kinds'])
            ):
                bad.append(f'kinds lists kinds of the catalog: {", ".join(kinds)}')
            if not (
                isinstance(entry.get('roles'), list) and entry['roles'] and all(r in roles for r in entry['roles'])
            ):
                bad.append(f'roles lists roles of the catalog: {", ".join(roles)}')
            for k in ('summary', 'where'):
                if not _text(entry.get(k), 600):
                    bad.append(f'{k} is text')
            if entry.get('needs') not in (None, 'surge_fx'):
                bad.append('needs is null (the skill\'s own fields) or "surge_fx" (a Surge XT Effects chain)')
            if entry.get('repeat', 'exact') not in ('exact', 'varies'):
                bad.append('repeat is "exact" or "varies"')
            if 'character' in entry and not (
                isinstance(entry['character'], list) and all(_text(c, 60) for c in entry['character'])
            ):
                bad.append('character lists words')
            for k, most in (('name', 100), ('watch', 600), ('prefer', 600)):
                if k in entry and not _text(entry[k], most):
                    bad.append(f'{k} is text')
            frag = entry.get('fragment')
            if not (
                isinstance(frag, dict)
                and len(frag) == 1
                and set(frag) <= {'mix', 'kit'}
                and isinstance(next(iter(frag.values())), dict)
            ):
                bad.append('fragment is {"mix": {...}} or {"kit": {...}}')
            elif not bad:
                why = fragment_fault(frag, entry['roles'][0])
                if why:
                    bad.append(f'fragment: {why}')
        if isinstance(tid, str) and f'{plugin}:{tid}' in out:
            bad.append('the tool is listed twice')
        if bad:
            problems += [(f'effect {tid}', b) for b in bad]
            continue
        own = _cites(plugin, tid, row, sep='.')
        tool = copy.deepcopy(entry)
        tool.update(id=f'{plugin}:{tid}', sources=list(own), plugin=plugin)
        tool.setdefault('repeat', 'exact')
        tool.setdefault('character', [])
        tool.setdefault('needs', None)
        out[tool['id']] = tool
        sources.update(own)
    return out, sources, problems


def test_project(role, engine, fields):
    """A complete small project with the tested part (`fields` over its own) and a second part, `source`, that a duck
    may name: what an effect fragment is validated in."""
    notes = [{'id': 'n1', 'on': 0, 'duration': 2, 'pitch': 36 if engine == 'drum_synth' else 60}]
    played = {'notes': {'n1': {'velocity': 90}}}
    tested = {
        'id': 'tested',
        'role': role,
        'engine': engine,
        'notes': copy.deepcopy(notes),
        'performance': copy.deepcopy(played),
        'mix': {'level_dbfs': -18},
    }
    if engine == 'synth':
        tested['synth'] = {'preset': 'warm_pad'}
    if engine == 'drum_synth':
        tested['kit'] = {'style': '808'}
    for key, value in fields.items():
        if key == 'mix':
            tested['mix'] = {**tested['mix'], **copy.deepcopy(value)}
        else:
            tested[key] = {**tested.get(key, {}), **copy.deepcopy(value)}
    source = {
        'id': 'source',
        'role': 'drums',
        'engine': 'drum_synth',
        'kit': {'style': '808'},
        'notes': copy.deepcopy(notes),
        'performance': copy.deepcopy(played),
        'mix': {'level_dbfs': -18},
    }
    source['notes'][0]['pitch'] = 36
    return {
        'schema': 'music-production/v1',
        'title': 'plugin check',
        'clock': {'bars': 2, 'meter': [4, 4], 'tempo': [[0, 100]]},
        'sections': [{'id': 'a', 'start_bar': 0, 'bars': 2}],
        'mix': {'chain': 'bus', 'target_lufs': -16},
        'tracks': [tested, source],
    }


def fragment_fault(fragment, role):
    """Why a tool's fragment is not valid on a part of its role (None where it is)."""
    from .model import validate

    engine = 'drum_synth' if 'kit' in fragment else 'synth'
    try:
        summary = validate(test_project(role, engine, fragment))
    except (ValueError, TypeError, KeyError, AttributeError) as e:
        return str(e) or type(e).__name__
    unknown = [w for w in summary.get('warnings', []) if 'tested' in w]
    return unknown[0] if unknown else None


def _catalog_words():
    from . import effectscatalog

    core = effectscatalog.core_catalog()
    return list(core['kinds']), list(core['roles']), {e['id'] for e in core['tools']}


def _vocabulary_module():
    try:
        import vocabulary  # scripts/, as studio.py runs it; read-only, outside the synthesis closure
    except ImportError:
        import importlib.util

        spec = importlib.util.spec_from_file_location('vocabulary', ROOT / 'scripts' / 'vocabulary.py')
        vocabulary = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(vocabulary)
    return vocabulary


# --- the snapshot ------------------------------------------------------------------------------------------------------


class Plugin:
    """One enabled plugin as the snapshot read it: its pin, manifest, folder, guides, and problems."""

    def __init__(self, key, entry):
        self.key = key
        self.name, _, self.version = key.partition('@')
        self.folder = Path(entry['folder'])
        self.manifest_sha256 = entry['manifest_sha256']
        self.source = entry.get('source')
        self.commit = entry.get('commit')
        self.source_folder = entry.get('source_folder')  # the plugin's folder in its repository, where it has one
        self.code_opt_in = bool(entry.get('code_opt_in'))
        # the uses the user enabled; a 0.17 configuration's opt-in reads as its commands alone, and a use a later
        # skill comes to know that a grant did not list is never enabled by itself
        uses = entry.get('code_uses') if isinstance(entry.get('code_uses'), list) else ['commands']
        self.code_uses = [u for u in uses if u in CODE_USES] if self.code_opt_in else []
        self.manifest = None  # the manifest as this skill reads it (manifest_view)
        self.left_out = []  # the names that view left out, as `optional` lists them
        self.problems = []  # (where, message): the plugin's own, which make all of it unusable
        self.entry_problems = []  # (where, message): one entry's, which leave the rest
        self.guides = []

    def pin(self):
        # a project records a repository's URL, never a local folder's path: a shared piece carries no folder of this machine
        public = isinstance(self.source, str) and self.source.startswith('https://')
        return {
            'version': self.version,
            'manifest_sha256': self.manifest_sha256,
            'source': self.source if public else None,
            'commit': self.commit if public else None,
            # only for a repository's plugin taken from a folder of it: every other pin keeps its four fields
            **({'folder': self.source_folder} if public and self.source_folder else {}),
        }


class Snapshot:
    """The registry of one command: the enabled plugins, each checked, and the merged views the core's readers take."""

    def __init__(self, plugins, core_styles, core_vocabulary, core_catalog, installed=None, skill=None):
        self.plugins = plugins
        self.config = None  # the configuration file it was read from (snapshot_for)
        self.skill = skill or skill_version()
        self.installed = dict(sorted((installed or {}).items()))  # {`<name>@<version>`: its entry}, enabled or not
        self.identity = hashlib.sha256(
            json.dumps(sorted((p.key, p.manifest_sha256) for p in plugins.values())).encode()
        ).hexdigest()[:16]
        self._styles = copy.deepcopy(core_styles)
        self._vocabulary = copy.deepcopy(core_vocabulary)
        self._catalog = copy.deepcopy(core_catalog)
        self._presets = {}
        self._lineups = {}
        self._patterns = {}
        self._banks = {}
        self._surge = {}

    def manifest_of(self, key, sha=None):
        """The manifest of an installed version (`<name>@<version>`), enabled or not, read from its folder when a message
        asks; None where it is not installed, is not the one of this SHA-256 (`sha`), cannot be read, or is no valid one
        (check_manifest: a `needs` that is no object ended the message in a traceback)."""
        try:
            m, found = read_manifest(self.installed[key]['folder'])
        except (KeyError, OSError, ValueError):
            return None
        return m if sha in (None, found) and not check_manifest(m) else None

    def versions(self, name, version=None, use=None):
        """The installed versions of `name` to choose from: `version` (a pin's) alone where that is one of them, else all;
        for `use`, a use of a program (code_uses), those that declare it."""
        keys = [k for k in self.installed if k.partition('@')[0] == name]
        if f'{name}@{version}' in keys:
            return [f'{name}@{version}']
        return [k for k in keys if use is None or (m := self.manifest_of(k)) is None or use in code_uses(m)]

    def to_enable(self, name, version=None, use=None):
        """What `plugin enable` takes for `name` in this configuration: the name alone where at most one version is
        installed, else the version, or the versions to choose from (see `versions`); and `--code` where one of those
        holds a program (it refuses such a plugin without it, whatever the piece uses of it), or for a `use` of one."""
        keys = self.versions(name, version, use)
        alone = sum(k.partition('@')[0] == name for k in self.installed) < 2
        which = name if alone else keys[0] if len(keys) == 1 else f'<{" or ".join(keys)}>'
        code = use or any((self.manifest_of(k) or {}).get('runs_code') for k in keys)
        return which + (' --code' if code else '')

    def needed(self, keys, lead='; before it, '):
        """What `keys`, installed versions, need that this configuration does not give, as the end of a message: the lines
        that give it, in the order to run them, and what no line here gives ('' for nothing).  `plugin enable` refuses
        them until then: a line printed without this failed where a plugin was off and the one it needs too."""
        said = ''
        for key in keys:
            lines, lacks = self._before(key)
            if lines:
                said += f'{lead}for what {key} needs: {", then ".join(lines)}'
                if len(lines) > 1 or lead != '; ':  # (another line follows these: the one they come before)
                    said += ', each line with the configuration the one before it wrote'
            said += ''.join(f'; {x}' for x in lacks)
        return said

    def _before(self, key, above=()):
        """([the lines to run, in order], [what no line here gives]) before the installed version `key` can be enabled, or
        used where it is on: what it needs, and what that needs, of each plugin the latest version within the range that
        can be had.  `above`: the versions this is asked for, none of which can give what it waits for."""
        lines, lacks = [], []
        m = self.manifest_of(key, self.installed.get(key, {}).get('manifest_sha256')) or {}
        needs = m.get('needs') or {}
        if needs.get('skill') and not satisfies(self.skill, needs['skill']):
            lacks.append(f'{key} needs the skill {needs["skill"]}, and this is {self.skill}')
        for other, spec in (needs.get('plugins') or {}).items():
            on = self.plugins.get(other)
            held = on is not None and satisfies(on.version, spec)
            if held and not on.problems:
                continue
            version = lambda k: parse_version(k.partition('@')[2])
            fit = [on.key] if held else [k for k in self.versions(other) if satisfies(k.partition('@')[2], spec)]
            fit = [k for k in sorted(fit, key=version, reverse=True) if k not in (*above, key)]
            if not fit:
                lacks.append(f'{key} needs the plugin {other} {spec}, and none that fits is installed here')
                continue
            found = [(k, *self._before(k, (*above, key))) for k in fit]
            k, more, lack = next((x for x in found if not x[2]), found[0])
            if not held:
                more = [*more, enable_line(self.to_enable(other, k.partition('@')[2]))]
            elif not more and not lack:
                lack = [f'{key} needs {k}, which cannot be used here: {on.problems[0][1]}']
            lines += [x for x in more if x not in lines]
            lacks += lack
        return lines, lacks

    def _other_hint(self, name):
        """What there is to run for a plugin whose pinned version is not here, and whose pin does not say where it was."""
        if name in self.plugins:  # another version is on: none to enable
            return '; the version pinned is not installed here, and its pin does not say where it came from'
        if any(k.partition('@')[0] == name for k in self.installed):
            return (
                f'; {enable_line(self.to_enable(name))} enables another version of it, read in its place, on the '
                "user's word" + self.needed(self.versions(name))
            )
        return (
            '; no version of it is installed here, and its pin does not say where it came from: studio.py plugin add '
            "installs one, on the user's word"
        )

    def usable(self, name):
        p = self.plugins.get(name)
        return p is not None and not p.problems

    def why_not(self, name):
        """Why nothing of the plugin `name` can be taken here, and what there is to run, as the end of a message."""
        p = self.plugins.get(name)
        if p is not None:
            why = f'the plugin {p.key} cannot be used here: {p.problems[0][1]} ({p.problems[0][0]})'
            return why + self.needed([p.key], '; ')
        if any(k.partition('@')[0] == name for k in self.installed):
            return (
                f'the plugin {name!r} is not enabled in this configuration; {enable_line(self.to_enable(name))} '
                "enables it, on the user's word" + self.needed(self.versions(name))
            )
        return (
            f"the plugin {name!r} is not installed in this configuration; studio.py plugin add installs one, on the user's "
            'word'
        )

    def styles(self):
        return self._styles

    def vocabulary(self):
        return self._vocabulary

    def vocabulary_maps(self):
        return list(self._styles['families']), sorted(self._styles['styles'])

    def catalog(self):
        return self._catalog

    def presets(self):
        return self._presets

    def surge_patch(self, ref):
        """A plugin's own Surge XT patch, or a refusal naming the plugin's patches."""
        if ref in self._surge:
            return self._surge[ref]
        q = split(ref)
        name = q[0] if q else ref
        p = self.plugins.get(name)
        if p is None or p.problems:
            raise ValueError(f'the Surge patch {ref!r}: {self.why_not(name)}')
        have = sorted(k for k in self._surge if k.startswith(f'{name}:'))
        raise ValueError(
            f'the Surge patch {ref!r}: {p.key} has ' + (f'the patches {", ".join(have)}' if have else 'no Surge patch')
        )

    def bank(self, ref):
        """A plugin's bank recipe, or a refusal naming the plugin's banks."""
        if ref in self._banks:
            return self._banks[ref]
        q = split(ref)
        name = q[0] if q else ref
        p = self.plugins.get(name)
        if p is None or p.problems:
            raise ValueError(f'the bank {ref!r}: {self.why_not(name)}')
        have = sorted(k for k in self._banks if k.startswith(f'{name}:'))
        raise ValueError(f'the bank {ref!r}: {p.key} has ' + (f'the banks {", ".join(have)}' if have else 'no bank'))

    def pattern(self, ref):
        """A plugin's rhythm pattern for the blocks, or a refusal naming the plugin's patterns."""
        if ref in self._patterns:
            return self._patterns[ref]
        q = split(ref)
        name = q[0] if q else ref
        p = self.plugins.get(name)
        if p is None or p.problems:
            raise ValueError(f'the pattern {ref!r}: {self.why_not(name)}')
        have = sorted(k for k in self._patterns if k.startswith(f'{name}:'))
        raise ValueError(
            f'the pattern {ref!r}: {p.key} has ' + (f'the patterns {", ".join(have)}' if have else 'no pattern')
        )

    def lineup(self, ref):
        """A plugin's line-up for `start --lineup`, or a refusal naming the plugin's line-ups."""
        if ref in self._lineups:
            return self._lineups[ref]
        q = split(ref)
        name = q[0] if q else ref
        p = self.plugins.get(name)
        if p is None or p.problems:
            raise ValueError(f'--lineup {ref!r}: {self.why_not(name)}')
        have = sorted(k for k in self._lineups if k.startswith(f'{name}:'))
        raise ValueError(
            f'--lineup {ref!r}: {p.key} has ' + (f'the line-ups {", ".join(have)}' if have else 'no line-up')
        )

    def preset(self, ref, where='synth.preset'):
        found = self._presets.get(ref)
        if found is None:
            name = split(ref)[0] if split(ref) else ref
            p = self.plugins.get(name)
            if p is None or p.problems:
                raise PluginProblem(f'{where} {ref!r}: {self.why_not(name)}')
            why = next((m for w, m in p.entry_problems if w == f'synth preset {ref.partition(":")[2]}'), None)
            raise PluginProblem(
                f'{where} {ref!r}: '
                + (f"{p.key}'s preset cannot be used ({why})" if why else f'no such preset in {p.key}')
            )
        return found

    def check_pin(self, name, pin):
        p = self.plugins.get(name)
        data = {
            'plugin': name,
            'recorded': pin,
            'enabled': p.pin() if p is not None else None,
            'pin_line': self.pin_line(name) if p is not None else None,
        }
        if p is None:
            raise PluginProblem(
                f'the project uses the plugin {name!r} ({pin["version"]}, manifest {pin["manifest_sha256"][:12]}), which this '
                'configuration does not enable' + to_have(self, name, pin),
                {**data, 'reason': 'not enabled'},
            )
        mine = p.pin()
        provenance = all(pin.get(k) and mine.get(k) for k in ('source', 'commit')) and (
            pin['source'],
            pin['commit'],
            pin.get('folder'),
        ) != (mine['source'], mine['commit'], mine.get('folder'))
        if provenance:  # the same content from another commit is another pin
            raise PluginProblem(
                f'the project pins {name} from {pin["source"]} at {pin["commit"]}; this configuration enables it from '
                f'{mine["source"]} at {mine["commit"]}: a pin is never moved silently',
                {**data, 'reason': 'another commit'},
            )
        if p.manifest_sha256 != pin['manifest_sha256'] or p.version != pin['version']:
            raise PluginProblem(
                f'the project pins {name} {pin["version"]} (manifest {pin["manifest_sha256"][:12]}); this configuration enables '
                f'{p.version} (manifest {p.manifest_sha256[:12]}): a pin is never moved silently; to use the enabled one, '
                f'write {self.pin_line(name)} in the composition script (or studio.py plugin pin for a project without one)'
                + _install_hint(pin),
                {
                    **data,
                    'reason': 'another version' if p.version != pin['version'] else 'another manifest',
                    'pin_command': 'studio.py plugin pin',
                },
            )
        if p.problems:
            raise PluginProblem(
                f'the plugin {p.key} cannot be used: {p.problems[0][1]} ({p.problems[0][0]})',
                {**data, 'reason': 'not usable', 'problems': [{'where': w, 'problem': m} for w, m in p.problems]},
            )

    def pin_line(self, name):
        pin = self.plugins[name].pin()
        return (
            f'song.pin({name!r}, version={pin["version"]!r}, manifest_sha256={pin["manifest_sha256"]!r}, source={pin["source"]!r}, '
            f'commit={pin["commit"]!r}' + (f', folder={pin["folder"]!r}' if pin.get('folder') else '') + ')'
        )

    def problems(self):
        return [(p.key, w, m) for p in self.plugins.values() for w, m in p.problems + p.entry_problems]


def registry(cfg, skill=None, check_needs=True):
    """The snapshot of a configuration's enabled plugins: each manifest and payload against its pin, each
    plugin's needs, then each kind by its validator, merged under qualified names into copies of the core's data.  A
    problem stays with the plugin or the entry it concerns."""
    from . import effectscatalog, styles

    installed, enabled = plugin_section(cfg)
    skill = skill or skill_version()
    plugins = {}
    for name, key in sorted(enabled.items()):
        if key not in installed:
            p = Plugin(key, {'folder': '', 'manifest_sha256': '0' * 64})
            p.problems.append(('configuration', f'{key} is enabled but not installed'))
            plugins[name] = p
            continue
        p = Plugin(key, installed[key])
        plugins[name] = p
        try:
            m, sha = read_manifest(p.folder)
        except (OSError, ValueError) as e:
            p.problems.append(('manifest', str(e)))
            continue
        if sha != p.manifest_sha256:
            p.problems.append(
                (
                    'manifest',
                    f'its SHA-256 {sha[:12]} is not the pinned {p.manifest_sha256[:12]}: the folder changed since it was installed',
                )
            )
            continue
        bad = check_manifest(m) or (
            []
            if (m.get('name'), m.get('version')) == (p.name, p.version)
            else [f'the manifest says {m.get("name")}@{m.get("version")}']
        )
        if not bad:  # only the manifest installed, and whole: a changed one can hold anything, a list for an object
            p.manifest, p.left_out = manifest_view(m)
        bad = bad or payload_problems(p.folder, m)
        if bad:
            p.problems += [('payload', b) for b in bad]
            continue
        spec = (m.get('needs') or {}).get('skill')
        if check_needs and spec and not satisfies(skill, spec):
            p.problems.append(('needs', f'it needs the skill {spec}; this is {skill}'))
        p.guides = [str(p.folder / Path(*g.split('/'))) for g in (m['provides'].get('guides') or [])]
    if check_needs:
        needs_of = {n: ((p.manifest or {}).get('needs') or {}).get('plugins') or {} for n, p in plugins.items()}
        # a cycle among the needs is refused, every plugin in it named
        state = {}

        def visit(n, path):
            state[n] = 'open'
            for other in needs_of.get(n, {}):
                if other not in plugins:
                    continue
                if state.get(other) == 'open':
                    ring = path[path.index(other) :] + [other]
                    for member in ring[:-1]:
                        if not any(w == 'needs' and 'cycle' in m for w, m in plugins[member].problems):
                            plugins[member].problems.append(('needs', 'its needs form a cycle: ' + ' -> '.join(ring)))
                elif other not in state:
                    visit(other, path + [other])
            state[n] = 'done'

        for n in sorted(plugins):
            if n not in state:
                visit(n, [n])
        # a needed plugin missing, out of range or itself unusable makes the plugin that needs it unusable, however deep
        changed = True
        while changed:
            changed = False
            for name, p in plugins.items():
                if p.problems or p.manifest is None:
                    continue
                for other, spec in needs_of[name].items():
                    q = plugins.get(other)
                    why = (
                        f'it needs the plugin {other} {spec}, which is not enabled and usable here (it is never installed for it)'
                        if q is None or q.problems
                        else f'it needs {other} {spec}; {q.version} is enabled'
                        if not satisfies(q.version, spec)
                        else None
                    )
                    if why:
                        p.problems.append(('needs', why))
                        changed = True
                        break
    vocabulary = _vocabulary_module()
    snap = Snapshot(
        plugins,
        styles.core_registry(),
        vocabulary.load(vocabulary.FILE),
        effectscatalog.core_catalog(),
        installed,
        skill,
    )
    usable = [p for p in plugins.values() if not p.problems]
    # effects first: a style family's treatments may name the plugin's own tools
    tools_of = {}
    for p in usable:
        rel = p.manifest['provides'].get('effects')
        if rel:
            tools, sources, bad = validate_effects(p.name, _load(p, rel))
            p.entry_problems += bad
            snap._catalog['tools'] += list(tools.values())
            snap._catalog['sources'].update(sources)
            tools_of[p.name] = set(tools)
    for p in usable:
        rel = p.manifest['provides'].get('styles')
        if rel:
            guides = set(p.manifest['provides'].get('guides') or [])
            fams, ents, sources, bad = validate_styles(
                p.name, _load(p, rel), snap._styles, guides, tools_of.get(p.name, set())
            )
            p.entry_problems += bad
            snap._styles['families'].update(fams)
            snap._styles['styles'].update(ents)
            snap._catalog['sources'].update(sources)
    families, styles_all = snap.vocabulary_maps()
    for p in usable:
        rel = p.manifest['provides'].get('vocabulary')
        if rel:
            vocab, bad = validate_vocabulary(p.name, _load(p, rel), families, styles_all)
            p.entry_problems += bad
            snap._vocabulary.setdefault('families', {}).update(vocab)
        rel = p.manifest['provides'].get('synth_presets')
        if rel:
            presets, bad = validate_presets(p.name, _load(p, rel))
            p.entry_problems += bad
            snap._presets.update(presets)
        rel = p.manifest['provides'].get('lineups')
        if rel:
            lineups, bad = validate_lineups(p.name, _load(p, rel))
            p.entry_problems += bad
            snap._lineups.update(lineups)
        rel = p.manifest['provides'].get('patterns')
        if rel:
            patterns, bad = validate_patterns(p.name, _load(p, rel))
            p.entry_problems += bad
            snap._patterns.update(patterns)
        rel = p.manifest['provides'].get('banks')
        if rel:
            banks, bad = validate_banks(p.name, _load(p, rel))
            p.entry_problems += bad
            snap._banks.update(banks)
        rel = p.manifest['provides'].get('surge_patches')
        if rel:
            patches, bad = validate_surge_patches(p.name, _load(p, rel), p.manifest['files'])
            p.entry_problems += bad
            snap._surge.update({k: {**v, 'folder': str(p.folder)} for k, v in patches.items()})
    return snap


def needs_problems(m, cfg, skill=None):
    """What a manifest needs that a configuration does not give: the skill's version range, and each needed plugin enabled
    there at a version within its range and usable, as the configuration's registry finds it (its own needs met, its
    payload as pinned, all the way down: a pack had been enabled over a dependency whose own dependency
    was disabled).  A needed plugin is named, never installed for it."""
    out = []
    skill = skill or skill_version()
    needs = m.get('needs') or {}
    if needs.get('skill') and not satisfies(skill, needs['skill']):
        out.append(f'it needs the skill {needs["skill"]}; this is {skill}')
    installed, enabled = plugin_section(cfg)
    snap = None
    for other, spec in (needs.get('plugins') or {}).items():
        key = enabled.get(other)
        if key is None or key not in installed:
            out.append(
                f'it needs the plugin {other} {spec}, which this configuration does not enable (it is never installed for it)'
            )
        elif not satisfies(key.partition('@')[2], spec):
            out.append(f'it needs {other} {spec}; {key} is enabled')
        else:
            snap = snap or registry(cfg, skill)
            p = snap.plugins.get(other)
            if p is None or p.problems:
                why = p.problems[0][1] if p is not None and p.problems else 'the registry holds none'
                out.append(f'it needs {other} {spec}; {key} is enabled but not usable in this configuration ({why})')
    return out


def _load(p, rel):
    try:
        return read_data(p.folder, rel)
    except (OSError, ValueError) as e:
        p.entry_problems.append((rel, str(e)))
        return {}


def snapshot_for(config_path):
    """The snapshot of the configuration at `config_path`, or None where it names none."""
    if config_path is None:
        return None
    snap = registry(read_config(config_path))
    snap.config = Path(config_path)
    return snap


# --- what the core's readers take ---------------------------------------------------------------------------------------


def track_for_validation(t, record=None):
    """A synth part as its validation reads it: a plugin preset resolved against the held snapshot, or from the patch
    kept with the project's pin (`record`, its `plugins`) where the plugin is not held usable ('play'); in the other
    modes its own fields alone, the plugin's patch left to the command that takes the configuration."""
    spec = t.get('synth')
    q = split(spec.get('preset')) if isinstance(spec, dict) else None
    if not q:
        return t
    if mode() != 'play':
        out = dict(t)
        out['synth'] = {k: v for k, v in spec.items() if k != 'preset'}
        return out
    return resolved_track(t, record)


def played_patch(ref, record, where='synth.preset'):
    """(the patch a plugin's preset plays, its source): the enabled plugin's (`plugin`) where the held snapshot has it
    usable, at the project's pin or another version (the enabled one is read, as every reader of a pin reads it), else the patch
    kept with the pin (`kept`).  Raises where neither is there."""
    snap = current()
    name, local = split(ref)
    if snap is not None and snap.usable(name):
        return copy.deepcopy(snap.preset(ref, where)['patch']), 'plugin'
    pin = record.get(name) if isinstance(record, dict) else None
    kept = kept_patch(pin, local)
    if kept is not None:
        return copy.deepcopy(kept), 'kept'
    if snap is None:
        raise PluginProblem(
            f"{where} {ref!r} is a plugin's preset: give --config naming a configuration where it is enabled"
        )
    snap.preset(ref, where)  # raises, naming why: the plugin not enabled, or not usable
    raise PluginProblem(f'{where} {ref!r}: no patch of it can be played')


def resolved_track(t, record=None):
    spec = dict(t['synth'])
    ref = spec.pop('preset')
    patch, _ = played_patch(ref, record, f'{t.get("id")}.synth.preset')
    out = dict(t)
    out['synth'] = {**patch, **spec}  # the part's own fields over the preset's, as synth.patch_of lays them
    return out


def refuse_tokens(project):
    """Refuse a project as written (read from its file, or about to be saved by a script) that names a plugin's patch by
    the render's own token, whatever this process has resolved: a token stands in the playing copy alone, which
    `resolve` makes from the project after this."""
    for prefix, score in scores(project):
        for t in score.get('tracks') or []:
            spec = t.get('surge') if isinstance(t, dict) else None
            name = spec.get('preset') if isinstance(spec, dict) else None
            if isinstance(name, str) and SURGE_TOKEN.fullmatch(name):
                raise ValueError(_own_token(f'{prefix}{t.get("id")}', name))


def _own_token(part, name):
    return (
        f"{part}.surge.preset: {name!r} is the render's own token for a plugin's patch; a project names the patch as "
        '<plugin>:<id>'
    )


def surge_token(ref, where='surge.preset'):
    """The path-free token a Surge part plays a plugin's own patch by: its file in the enabled plugin, checked by its
    hash, registered in surge.RESOLVED (token -> its row and file) for this process; the token alone enters the
    playing copy or a key, a receipt names the entry.  Raises where the plugin or the patch is not there, or the file
    changed."""
    from . import surge

    snap = current()
    if snap is None:
        raise PluginProblem(
            f"{where} {ref!r} is a plugin's Surge patch: give --config naming a configuration where it is enabled"
        )
    row = snap.surge_patch(ref)
    path = Path(row['folder'], *row['file'].split('/'))
    if not path.is_file() or file_sha256(path) != row['sha256']:
        raise ValueError(f'{where} {ref!r}: its file changed since the plugin was installed')
    measured = row.get('measured') or {}
    fallback = surge.FALLBACK_BY_ROLE.get(row['role'], 'warm_pad')
    if row['role'] == 'bass' and measured.get('centroid_hz', 999) < 120:
        fallback = 'sub_bass'
    token = surge.token_of(ref, row['sha256'], row['role'], row.get('transpose', 0), fallback)
    surge.RESOLVED[token] = {
        **{k: v for k, v in row.items() if k not in ('folder', 'file')},
        'fallback': fallback,
        'file': str(path),
        'name': ref,
    }
    return token


def surge_for_validation(t):
    """A Surge part as its validation reads it: a plugin's own patch by its token where this command holds the plugin
    ('play'); in the other modes its fields' bounds alone, a curated patch standing in for the name, never the pack; a
    token a project writes is refused in every mode (the render's resolver alone makes one)."""
    from . import surge

    spec = t.get('surge')
    name = spec.get('preset') if isinstance(spec, dict) else None
    if isinstance(name, str) and surge.TOKEN.fullmatch(name) and name not in surge.RESOLVED:
        raise ValueError(_own_token(t.get('id'), name))
    if not (isinstance(name, str) and split(name)) or SURGE_TOKEN.fullmatch(name):
        return t  # a core name, or a token this process's resolver made (the playing copy)
    if mode() == 'play':
        return {**t, 'surge': {**spec, 'preset': surge_token(name, f'{t.get("id")}.surge.preset')}}
    return {**t, 'surge': {**spec, 'preset': next(iter(surge.presets()['presets']))}}


def _played_part(t, record):
    """A part as the playback copy holds it: a synth part's plugin preset as its patch, a Surge part's plugin patch as
    its token; any other part as written."""
    if _synth_ref(t):
        return resolved_track(t, record)
    if _surge_ref(t):
        return {
            **t,
            'surge': {**t['surge'], 'preset': surge_token(t['surge']['preset'], f'{t.get("id")}.surge.preset')},
        }
    return t


def resolve(project):
    """The playback copy: each synth part naming a plugin's preset carries the patch it plays (the enabled plugin's, else
    the one kept with the pin) as its own fields, the part's own over it, and no plugin reference; each Surge part naming a
    plugin's own patch plays it by its path-free token (surge_token); a prepared passage's authored score likewise, from
    its own pins, as review reads that score (its performance is not applied again).  A core named preset is left as
    written (a named track and its explicit equivalent have different raw keys).  The project itself where it names no
    plugin preset or patch."""
    if not preset_refs(project) and not any(
        _surge_ref(t) for _, score in scores(project) for t in score.get('tracks') or []
    ):
        return project
    out = dict(project)
    for prefix, score in scores(project):
        tracks = [_played_part(t, score.get('plugins')) for t in score.get('tracks') or []]
        if not prefix:
            out['tracks'] = tracks
        elif any(_synth_ref(t) or _surge_ref(t) for t in score.get('tracks') or []):
            perf = dict(out['performance'])
            perf['prepared'] = {**perf['prepared'], 'authored': {**score, 'tracks': tracks}}
            out['performance'] = perf
    return out


def played_sources(project):
    """{part id: (plugin, 'plugin' | 'kept')} of the synth parts of a project's own score that name a plugin's preset:
    where each one's patch comes from in this command (played_patch)."""
    record = project.get('plugins')
    return {
        t['id']: (_synth_ref(t)[0], played_patch(t['synth']['preset'], record)[1])
        for t in project.get('tracks') or []
        if _synth_ref(t)
    }


def parse_style(style):
    """A project's style as styles.parse reads it, by this thread's mode: in 'play' against the merged maps (a plugin's
    entry that its validator refused is named with why), but for an entry whose plugin this command does not hold usable
    (no configuration, not enabled, not usable), read for its form alone; in 'data' and 'pins' every plugin's entry for
    its form alone, their maps being the next configured command's to read."""
    from . import styles

    values = style_values(style)
    qualified = [v for v in values if split(v)]
    snap = current()
    if mode() == 'play':
        loose = [v for v in qualified if snap is None or not snap.usable(split(v)[0])]
    else:
        loose = qualified
    if not loose:
        try:
            return styles.parse(style)
        except ValueError:
            for v in qualified:
                name, local = split(v)
                p = snap.plugins.get(name) if snap is not None else None
                why = next((m for w, m in (p.entry_problems if p else []) if w == f'styles entry {local}'), None)
                if why:
                    raise ValueError(
                        f"style: {v!r} was refused by its plugin's check ({why}); studio.py plugin list shows its problems"
                    ) from None
            raise
    reg = styles.registry()
    for v in loose:
        local = split(v)[1]
        fam, _, sub = local.partition('/')
        if not (LOCAL.fullmatch(fam) and LOCAL.fullmatch(sub)):
            raise ValueError(f'style: {v!r} is not "<plugin>:<family>/<sub-style>"')
    known = dict(reg)
    known['styles'] = {**reg['styles'], **{v: {'family': v.split('/')[0]} for v in loose if v not in reg['styles']}}
    return styles.parse(style, known)


def resolve_for_reading(project, render_dir=None, strip=True):
    """A finished render's project as its readers take it (analysis, the roll): a plugin's preset played as the render
    played it, from the patches the render kept (plugin_patches.json), else from the held snapshot where it has the
    preset at the project's own pin; else, with `strip`, the part's own fields alone (a drawing), or the preset left as
    written for the reader to say what it could not measure (the defaults standing in changed a
    measurement).  Never raises for a plugin: a render read as data needs no plugin."""
    tracks = project.get('tracks') or []
    if not any(
        isinstance(t, dict)
        and t.get('engine') == 'synth'
        and isinstance(t.get('synth'), dict)
        and split(t['synth'].get('preset'))
        or _surge_ref(t)
        for t in tracks
    ):
        return project
    snap, record = current(), project.get('plugins') if isinstance(project.get('plugins'), dict) else {}
    kept = {}
    if render_dir is not None:
        from . import files

        path = Path(render_dir) / PLAYED_PATCHES
        try:
            data = files.read_json(path) if files.regular_file(path) else None
        except (OSError, ValueError):
            data = None
        if isinstance(data, dict) and isinstance(data.get('parts'), dict):
            kept = {k: v for k, v in data['parts'].items() if isinstance(v, dict) and isinstance(v.get('preset'), str)}
    out = dict(project)
    rows = []
    for t in tracks:
        if _surge_ref(t):
            rows.append(_surge_for_reading(t, kept, snap, record, strip))
            continue
        q = (
            split(t['synth'].get('preset'))
            if isinstance(t, dict) and t.get('engine') == 'synth' and isinstance(t.get('synth'), dict)
            else None
        )
        if not q:
            rows.append(t)
            continue
        held = snap.plugins.get(q[0]) if snap is not None else None
        pin = record.get(q[0]) if isinstance(record.get(q[0]), dict) else {}
        played = kept.get(t.get('id'), {})
        if played.get('preset') == t['synth']['preset'] and isinstance(played.get('patch'), dict):
            rows.append({**t, 'synth': copy.deepcopy(played['patch'])})
        elif (
            held is not None
            and not held.problems
            and pin.get('manifest_sha256') == held.manifest_sha256
            and t['synth']['preset'] in snap.presets()
        ):
            rows.append(resolved_track(t, record))
        elif kept_patch(pin, q[1]) is not None and (held is None or held.problems):
            # the patch kept with the pin, which a render plays where the plugin is missing
            spec = {k: v for k, v in t['synth'].items() if k != 'preset'}
            rows.append({**t, 'synth': {**copy.deepcopy(kept_patch(pin, q[1])), **spec}})
        elif strip:
            rows.append({**t, 'synth': {k: v for k, v in t['synth'].items() if k != 'preset'}})
        else:
            rows.append(t)
    out['tracks'] = rows
    return out


def _kept_row(row):
    """A Surge patch's row as a render kept it (plugin_patches.json) where every field is what its readers take, else
    None: a render's folder may be anyone's, and reading one never raises for what stands in it."""
    from . import surge

    names = {*surge.FALLBACK_BY_ROLE.values(), 'sub_bass'}
    ok = (
        isinstance(row, dict)
        and isinstance(row.get('sha256'), str)
        and SHA.fullmatch(row['sha256'])
        and _surge_way(row) is None
        and isinstance(row.get('measured', {}), dict)
        and (row.get('fallback') is None or (isinstance(row['fallback'], str) and row['fallback'] in names))
    )
    return row if ok else None


def _surge_way(entry):
    """What is wrong with how an entry says its Surge patch is played and read (its role, its transpose and the shape of
    its measured fields), or None: one rule for a pack's file and for a row a render kept."""
    from . import surge

    role, shift = entry.get('role'), entry.get('transpose', 0)
    if not isinstance(role, str) or role not in surge.FALLBACK_BY_ROLE:
        return f'role is one of {", ".join(sorted(surge.FALLBACK_BY_ROLE))}'
    if isinstance(shift, bool) or not isinstance(shift, int) or shift not in (-12, 0, 12):
        return 'transpose is -12, 0 or 12 (the semitones a part plays it by, so the written pitch sounds)'
    lists = all(isinstance(entry.get(k, []), list) for k in ('flags', 'wheel'))
    if not lists or not all(isinstance(entry.get(k, {}), dict) for k in ('macros', 'per_note')):
        return 'flags and wheel are lists, macros and per_note objects, as plugin measure writes them'
    return None


def _surge_for_reading(t, kept, snap, record, strip):
    """A finished render's Surge part naming a plugin's own patch, as its readers take it: by a token of the measured
    row the render kept (plugin_patches.json), else of the patch the held snapshot verifies at the project's pin; else,
    with `strip`, a stand-in row (a drawing needs no measurement), or the name left for the reader to say what it could
    not measure.  Never raises for a plugin."""
    from . import surge

    name = t['surge']['preset']
    saved = kept.get(t.get('id'), {})
    row = _kept_row(saved.get('surge')) if saved.get('preset') == name else None
    q = split(name)
    held = snap.plugins.get(q[0]) if snap is not None else None
    pin = record.get(q[0]) if isinstance(record.get(q[0]), dict) else {}
    if row is None and held is not None and not held.problems and pin.get('manifest_sha256') == held.manifest_sha256:
        try:
            return {**t, 'surge': {**t['surge'], 'preset': surge_token(name)}}
        except (ValueError, PluginProblem):
            row = None
    if row is None and strip:
        row = {'sha256': '0' * 64, 'role': 'pad', 'transpose': 0, 'measured': {}, 'flags': [], 'wheel': []}
    if row is None:
        return t
    fallback = row.get('fallback') or surge.FALLBACK_BY_ROLE[row['role']]
    token = surge.token_of(name, row['sha256'], row['role'], row.get('transpose', 0), fallback)
    surge.RESOLVED.setdefault(token, {**row, 'fallback': fallback, 'file': None, 'name': name})
    return {**t, 'surge': {**t['surge'], 'preset': token}}


def unresolved(project):
    """The parts of a project read for a measurement whose plugin preset or Surge patch could not be read as the render
    played it."""
    return [
        t.get('id')
        for t in project.get('tracks') or []
        if isinstance(t, dict)
        and (
            t.get('engine') == 'synth'
            and isinstance(t.get('synth'), dict)
            and split(t['synth'].get('preset'))
            or _surge_ref(t)
        )
    ]


def call(plugin, function, /, config=None, **args):
    """Run a plugin's function for a composition script and return what it returned, checked as a block's result is
    ({'notes': [{'on', 'duration', 'pitch', 'velocity'}], 'record': {...}}, which blocks.add takes); the record names
    the plugin, its version and the function.  The plugin is the one the configuration enables with its `functions` use
    (plugin enable --code, on the user's word); it runs through the skill's runner (musiclib/pluginrun.py) in a
    process of its own, so nothing of it is imported into the script's (an import would write bytecode into its folder,
    whose files are checked by their hashes).  The script pins nothing by this: the notes, once added to a part, are
    saved in its score, and the render needs no plugin for them.  `args` are the function's, each by its name, as its
    declaration types them."""
    from . import pluginrun

    # the configuration named decides, and nothing is held for this process: two threads of a script may each name one
    snap = snapshot_for(Path(config)) if config else current()
    if snap is None:
        raise ValueError(
            f'plugins.call({plugin!r}, ...): give config= naming a configuration where the plugin is enabled'
        )
    p = pluginrun.enabled(plugin, 'functions', snap)
    declared = p.manifest['provides']['functions']
    if function not in declared:
        raise ValueError(f'{p.key} has no function {function!r}; it has {", ".join(sorted(declared))}')
    want = declared[function].get('args', {})
    kinds = {'text': str, 'number': (int, float), 'bool': bool, 'list': list, 'object': dict}
    for k, v in args.items():
        if k not in want:
            raise ValueError(f'{p.key} {function}: no argument {k!r}; it takes {", ".join(sorted(want)) or "none"}')
        if not isinstance(v, kinds[want[k]]) or (want[k] == 'number' and isinstance(v, bool)):
            raise ValueError(
                f'{p.key} {function}: {k} is declared as "{want[k]}", and what was given is a {type(v).__name__}'
            )
    job = {'function': function, 'args': json.loads(json.dumps(args))}

    def value_file(rel, path):
        return (
            None
            if rel == 'value.json' and path.stat().st_size <= MAX_DATA
            else 'the value is value.json, at most 16 MB'
        )

    ran = pluginrun.run(plugin, 'functions', job, p.manifest['timeout_s'], value_file, snap=snap)
    with ran as (_, got):
        if 'value.json' not in got:
            raise ValueError(f'{p.key} {function}: it returned no value.json')
        value = ran.read('value.json', got['value.json'])
    return _block_value(value, p.key, function)


def beyond(row, *fields):
    """What a refusal says of the fields `row` holds beside `fields` ('' where there is none): a row is refused for one,
    since a field misspelled would do nothing without a word."""
    more = sorted(str(k) for k in row if k not in fields) if isinstance(row, dict) else []
    return f' (this one also holds {", ".join(more)})' if more else ''


def _block_value(value, key, function):
    """A function's value checked as a block's result: notes within the project's bounds, and a record of its own
    (none given: only what is added here)."""
    from .played import TPQ, number

    if (
        not isinstance(value, dict)
        or set(value) - {'notes', 'record'}
        or not isinstance(value.get('notes'), list)
        or not isinstance(value.get('record', {}), dict)
    ):
        raise ValueError(
            f"{key} {function}: the value is {{'notes': [...], 'record': {{...}}}}, as a block's result"
            + beyond(value, 'notes', 'record')
        )
    if len(value['notes']) > 100_000:
        raise ValueError(f'{key} {function}: more than 100000 notes')
    notes = []
    for n in value['notes']:
        if (
            not isinstance(n, dict)
            or set(n) - {'on', 'duration', 'pitch', 'velocity'}
            or not {'on', 'duration', 'pitch'} <= set(n)
        ):
            raise ValueError(
                f"{key} {function}: each note is {{'on', 'duration', 'pitch', 'velocity'}}"
                + beyond(n, 'on', 'duration', 'pitch', 'velocity')
            )
        note = f"{key} {function}: a note's"
        number(n['on'], 0, 100_000, f'{note} on')
        number(n['duration'], 1 / TPQ, 100_000, f'{note} duration')  # the shortest a project takes
        number(n['pitch'], 0, 127, f'{note} pitch', True)
        number(n.get('velocity', 80), 1, 127, f'{note} velocity', True)
        notes.append({'on': n['on'], 'duration': n['duration'], 'pitch': n['pitch'], 'velocity': n.get('velocity', 80)})
    record = json.loads(json.dumps(value.get('record', {})))
    return {'notes': notes, 'record': {**record, 'plugin': key, 'function': function}}


def preset_names():
    """The synth presets a part may name: the core's and the held snapshot's."""
    from . import synth

    snap = current()
    return list(synth.presets()) + (sorted(snap.presets()) if snap else [])


def has_preset(name):
    from . import synth

    snap = current()
    return name in synth.presets() or (snap is not None and name in snap.presets())


def safe_name(text, most=48):
    """A logical id as a file or folder name: [a-z0-9_.-], ':' written '__', with a 10-hex digest where
    the result passes `most` characters or loses characters (the skill's choice; a ':' in a folder name failed on
    Windows with error 267)."""
    s = str(text)
    clean = re.sub(r'[^a-z0-9_.-]', '-', s.replace(':', '__').lower()).strip('.') or 'x'
    # a qualified id always takes the digest, so `pack:reed` never meets a core id written `pack__reed`
    if clean != s or len(clean) > most:
        clean = clean[: most - 11].rstrip('.') + '-' + hashlib.sha256(s.encode('utf-8')).hexdigest()[:10]
    return clean
