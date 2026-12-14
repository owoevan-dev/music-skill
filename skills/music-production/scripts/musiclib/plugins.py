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
import os
import re
import stat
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
RESERVED = {'con', 'prn', 'aux', 'nul', *(f'com{i}' for i in range(1, 10)), *(f'lpt{i}' for i in range(1, 10))}
DATA_KINDS = ('styles', 'vocabulary', 'synth_presets', 'effects')
PROVIDES = DATA_KINDS + ('guides', 'commands')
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
}
ENVELOPE = {'id', 'basis', 'sources', 'entry'}
# Bounds, the skill's choice: a data pack is text of a few hundred kilobytes; these leave it room without letting a
# payload fill a disk.
MAX_MANIFEST = 1_000_000
MAX_FILES = 2_000
MAX_FILE = 64_000_000
MAX_PAYLOAD = 200_000_000
MAX_DATA = 16_000_000
MAX_TIMEOUT = 14_400
PIN_KEYS = {'version', 'manifest_sha256', 'source', 'commit'}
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


def references(project):
    """{plugin: [where it is named]} of a project: its style values and its synth parts' presets."""
    out = {}
    if not isinstance(project, dict):
        return out
    for value in style_values(project.get('style')):
        q = split(value)
        if q:
            out.setdefault(q[0], []).append('style')
    for t in project.get('tracks') or []:
        if isinstance(t, dict) and t.get('engine') == 'synth' and isinstance(t.get('synth'), dict):
            q = split(t['synth'].get('preset'))
            if q:
                out.setdefault(q[0], []).append(f'{t.get("id")}.synth.preset')
    return out


def pins_shape(record):
    """A project's `plugins` record: {"<name>": {"version", "manifest_sha256", "source", "commit"}}."""
    form = 'plugins is {"<name>": {"version", "manifest_sha256", "source", "commit"}} (schema-plan.md)'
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


# --- the registry held for a command -------------------------------------------------------------------------------

_lock = threading.Lock()
_active = None
_mode = threading.local()


def current():
    """The snapshot this process holds, or None (the readers then run on the core files)."""
    return _active


@contextmanager
def activate(snapshot):
    """Hold `snapshot` for every reader in this process, its threads included, until the block ends."""
    global _active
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


def check_project(p):
    """The plugin references of a project against its pins and the held snapshot, by this thread's mode (`mode`).
    Raises PluginProblem where a reference cannot be used; returns the references."""
    refs = references(p)
    record = p.get('plugins')
    if record == [] or record == {}:  # an empty list or object carried before 0.14 as an unknown field: no record
        record = None
    if record is not None:
        pins_shape(record)
    how = mode()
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
    for name in refs:
        pin = record[name]
        if snap is None:
            raise PluginProblem(
                f'the project uses the plugin {name!r} ({pin["version"]}, manifest {pin["manifest_sha256"][:12]}): give --config naming '
                'a configuration where it is enabled (or MUSIC_SKILL_CONFIG)' + _install_hint(pin),
                {'plugin': name, 'recorded': pin, 'enabled': None, 'reason': 'no configuration given'},
            )
        snap.check_pin(name, pin)
    return refs


def _install_hint(pin):
    if pin.get('source') and pin.get('commit'):
        return (
            f"; recorded source {pin['source']} at {pin['commit']}: installed, on the user's word, with "
            f'studio.py plugin add {pin["source"]}@{pin["commit"]} --config <config> --output <new config>'
        )
    if pin.get('source'):
        return f'; recorded source {pin["source"]}'
    return ''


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


def check_manifest(m):
    """What makes `m` an invalid manifest: a list of messages, empty where it is valid."""
    if not isinstance(m, dict):
        return ['the manifest is a JSON object']
    bad = [f'unknown field {k!r}' for k in sorted(set(m) - MANIFEST_KEYS)]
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
    if not isinstance(provides, dict) or not provides:
        bad.append(f'provides names what the plugin provides: {", ".join(PROVIDES)}')
        provides = {}
    for key, value in provides.items():
        if key not in PROVIDES:
            bad.append(f'provides: {key!r} is none of {", ".join(PROVIDES)}')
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
        elif key == 'commands' and runs is not True:
            bad.append('provides.commands belongs to a plugin that runs code (runs_code true)')
        elif key == 'commands':
            from .coderun import command_problems

            bad += command_problems(value)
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
        self.code_opt_in = bool(entry.get('code_opt_in'))
        self.manifest = None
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
        }


class Snapshot:
    """The registry of one command: the enabled plugins, each checked, and the merged views the core's readers take."""

    def __init__(self, plugins, core_styles, core_vocabulary, core_catalog):
        self.plugins = plugins
        self.identity = hashlib.sha256(
            json.dumps(sorted((p.key, p.manifest_sha256) for p in plugins.values())).encode()
        ).hexdigest()[:16]
        self._styles = copy.deepcopy(core_styles)
        self._vocabulary = copy.deepcopy(core_vocabulary)
        self._catalog = copy.deepcopy(core_catalog)
        self._presets = {}

    def usable(self, name):
        p = self.plugins.get(name)
        return p is not None and not p.problems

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

    def preset(self, ref, where='synth.preset'):
        found = self._presets.get(ref)
        if found is None:
            name = split(ref)[0] if split(ref) else ref
            p = self.plugins.get(name)
            if p is None:
                raise PluginProblem(f'{where} {ref!r}: the plugin {name!r} is not enabled in this configuration')
            why = next((m for w, m in p.problems), None) or next(
                (m for w, m in p.entry_problems if w == f'synth preset {ref.partition(":")[2]}'), None
            )
            raise PluginProblem(
                f'{where} {ref!r}: '
                + (f'the plugin {name!r} cannot be used ({why})' if why else f'no such preset in {p.key}')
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
                'configuration does not enable' + _install_hint(pin),
                {**data, 'reason': 'not enabled'},
            )
        mine = p.pin()
        provenance = all(pin.get(k) and mine.get(k) for k in ('source', 'commit')) and (
            pin['source'],
            pin['commit'],
        ) != (mine['source'], mine['commit'])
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
            f'commit={pin["commit"]!r})'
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
        p.manifest = m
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
    snap = Snapshot(plugins, styles.core_registry(), vocabulary.load(vocabulary.FILE), effectscatalog.core_catalog())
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
    return registry(read_config(config_path))


# --- what the core's readers take ---------------------------------------------------------------------------------------


def track_for_validation(t):
    """A synth part as its validation reads it: a plugin preset resolved against the held snapshot ('play'); in the
    other modes its own fields alone, the plugin's patch left to the command that takes the configuration."""
    spec = t.get('synth')
    q = split(spec.get('preset')) if isinstance(spec, dict) else None
    if not q:
        return t
    if mode() != 'play':
        out = dict(t)
        out['synth'] = {k: v for k, v in spec.items() if k != 'preset'}
        return out
    return resolved_track(t)


def resolved_track(t):
    snap = current()
    spec = dict(t['synth'])
    ref = spec.pop('preset')
    if snap is None:
        raise PluginProblem(
            f"{t.get('id')}.synth.preset {ref!r} is a plugin's preset: give --config naming a configuration where it is enabled"
        )
    patch = copy.deepcopy(snap.preset(ref, f'{t.get("id")}.synth.preset')['patch'])
    out = dict(t)
    out['synth'] = {**patch, **spec}  # the part's own fields over the preset's, as synth.patch_of lays them
    return out


def resolve(project):
    """The playback copy: each synth part naming a plugin's preset carries the preset's patch as its own
    fields (the part's own over it) and no plugin reference.  A core named preset is left as written (a named track and
    its explicit equivalent have different raw keys).  The project itself where it names no plugin preset."""
    tracks = project.get('tracks') or []
    if not any(
        isinstance(t, dict)
        and t.get('engine') == 'synth'
        and isinstance(t.get('synth'), dict)
        and split(t['synth'].get('preset'))
        for t in tracks
    ):
        return project
    out = dict(project)
    out['tracks'] = [
        resolved_track(t)
        if isinstance(t, dict)
        and t.get('engine') == 'synth'
        and isinstance(t.get('synth'), dict)
        and split(t['synth'].get('preset'))
        else t
        for t in tracks
    ]
    return out


def parse_style(style):
    """A project's style as styles.parse reads it, by this thread's mode: in 'play' against the merged maps (a plugin's
    entry that its validator refused is named with why); in 'data' and 'pins' a plugin's entries for their form only,
    their maps being the next configured command's to read."""
    from . import styles

    values = style_values(style)
    qualified = [v for v in values if split(v)]
    if not qualified or mode() == 'play':
        try:
            return styles.parse(style)
        except ValueError:
            snap = current()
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
    for v in qualified:
        local = split(v)[1]
        fam, _, sub = local.partition('/')
        if not (LOCAL.fullmatch(fam) and LOCAL.fullmatch(sub)):
            raise ValueError(f'style: {v!r} is not "<plugin>:<family>/<sub-style>"')
    known = dict(reg)
    known['styles'] = {**reg['styles'], **{v: {'family': v.split('/')[0]} for v in qualified}}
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
            kept = {
                k: v
                for k, v in data['parts'].items()
                if isinstance(v, dict) and isinstance(v.get('patch'), dict) and isinstance(v.get('preset'), str)
            }
    out = dict(project)
    rows = []
    for t in tracks:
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
        if kept.get(t.get('id'), {}).get('preset') == t['synth']['preset']:
            rows.append({**t, 'synth': copy.deepcopy(kept[t['id']]['patch'])})
        elif (
            held is not None
            and not held.problems
            and pin.get('manifest_sha256') == held.manifest_sha256
            and t['synth']['preset'] in snap.presets()
        ):
            rows.append(resolved_track(t))
        elif strip:
            rows.append({**t, 'synth': {k: v for k, v in t['synth'].items() if k != 'preset'}})
        else:
            rows.append(t)
    out['tracks'] = rows
    return out


def unresolved(project):
    """The parts of a project read for a measurement whose plugin preset could not be read as the render played it."""
    return [
        t.get('id')
        for t in project.get('tracks') or []
        if isinstance(t, dict)
        and t.get('engine') == 'synth'
        and isinstance(t.get('synth'), dict)
        and split(t['synth'].get('preset'))
    ]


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
