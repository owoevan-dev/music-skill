"""MIT. A plugin's sound banks: the record of a bank fetched on the user's word (`studio.py plugin fetch`), kept in a
configuration's own section `plugin_banks` ({"<plugin>:<bank>": {"path", "sha256", "plays", "receipt"}}) apart from
`soundfonts`, whose names audio.load_config holds to a form without a colon; its verification against its receipt and
the enabled plugin's recipe; and the one view through which every loader that resolves a named bank finds it (`view`).

Nothing here downloads, and no module of the synthesis closure imports this one: a bank merged into a loaded
configuration is read by audio.soundfont_for, or by sfizz, as any configured bank, its file and hash in the take's key.
A fetched bank lies under ~/.music-skill/plugin-banks/<plugin>@<version>/<bank>/, outside the plugin's payload (plugin
remove leaves it) and outside every render, round and cache folder (clean has no claim on it).  Its receipt names every
file with its SHA-256, and each load hashes each file the project plays again: a file changed at the same size with its
time put back is caught, where a check by size and time alone passed it."""

import copy
import hashlib
import json
from pathlib import Path

from . import files, plugins

RECEIPT = 'receipt.json'
KIND = 'music-skill plugin bank receipt'


def home():
    """Where fetched banks are published, each under <plugin>@<version>/<bank>/."""
    return Path.home() / '.music-skill' / 'plugin-banks'


def recipe_digest(recipe):
    """The SHA-256 of a bank's recipe as its plugin gives it (canonical JSON, the registry's own `plugin` field left
    out): a receipt names it, so a later version's recipe never claims files an earlier one fetched."""
    body = {k: v for k, v in recipe.items() if k != 'plugin'}
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=True).encode('ascii')).hexdigest()


def section(cfg):
    """A configuration's `plugin_banks`, each record checked for its shape ({} where it has none)."""
    sec = cfg.get('plugin_banks') if isinstance(cfg, dict) else None
    if sec is None:
        return {}
    form = (
        'plugin_banks is {"<plugin>:<bank>": {"path", "sha256", "plays", "receipt"}} (studio.py plugin fetch writes it)'
    )
    if not isinstance(sec, dict):
        raise ValueError(form)
    for name, rec in sec.items():
        if (
            not plugins.split(name)
            or not isinstance(rec, dict)
            or set(rec) != {'path', 'sha256', 'plays', 'receipt'}
            or not all(isinstance(rec[k], str) for k in ('path', 'receipt'))
            or not plugins.SHA.fullmatch(str(rec['sha256']))
            or rec['plays'] not in ('soundfont', 'sfizz')
        ):
            raise ValueError(f'plugin_banks.{name}: {form}')
    return sec


def named(project, extra=()):
    """The plugin banks a project's parts name (a SoundFont part's `soundfont`, an sfizz part's instrument, in every
    score it holds), and those `extra` names: what a loader merges."""
    out = {n for n in extra if plugins.split(n)}
    for _, score in plugins.scores(project) if isinstance(project, dict) else ():
        for t in score.get('tracks') or []:
            for _, q in plugins._bank_refs(t):
                out.add(f'{q[0]}:{q[1]}')
    return out


def fetch_line(name):
    plugin, bank = name.split(':', 1)
    return (
        f"fetch it, on the user's word, with studio.py plugin fetch {plugin} {bank} --config <config> --output "
        '<new config> (the command without --yes shows the recipe: its source, size, licence and credit)'
    )


class Unusable(ValueError):
    """A fetched bank that cannot play here: `why`, and what fetches it again after it."""

    def __init__(self, name, why):
        super().__init__(f'the bank {name}{why}: {fetch_line(name)}')
        self.why = f'the bank {name}{why}'


def receipt_of(rec):
    """A fetched bank's receipt, read as the tools read a record (bounded, never through a link)."""
    path = Path(rec['receipt'])
    if not files.regular_file(path):
        raise ValueError(f'{path}: the receipt is missing')
    data = files.read_json(path)
    if not isinstance(data, dict) or data.get('kind') != KIND or not isinstance(data.get('files'), dict):
        raise ValueError(f'{path}: not a plugin bank receipt')
    return data


def check(name, rec, snap):
    """(the entry the configuration's banks take for it, how it plays): the record's receipt for the enabled plugin's
    version and its recipe as that version gives it, and every file it names hashed again and found as received."""
    plugin = name.split(':', 1)[0]
    held = snap.plugins.get(plugin) if snap is not None else None
    if held is None or held.problems:
        raise ValueError(f'the bank {name}: its plugin {plugin} is not enabled and usable in this configuration')
    recipe = snap.bank(name)
    receipt = receipt_of(rec)
    if receipt.get('plugin') != held.key or receipt.get('recipe_sha256') != recipe_digest(recipe):
        raise Unusable(name, f' was fetched for {receipt.get("plugin")} from another recipe than {held.key} gives')
    root = Path(rec['path'])
    if not files.real_folder(root):
        raise Unusable(name, f': its folder {root} is missing')
    for rel, sha in receipt['files'].items():
        path = root / Path(*rel.split('/'))
        files.no_links(path, below=root)
        if not files.regular_file(path) or plugins.file_sha256(path) != sha:
            raise Unusable(name, f': {rel} is missing or changed since it was fetched')
    if rec['plays'] == 'soundfont':
        sf2 = root / receipt['soundfont']
        return {
            'path': str(sf2),
            'sha256': rec['sha256'],
            'license': recipe['license'],
            'version': f'{held.key} {recipe["title"]}',
            'source': recipe['source']['url'],
        }, 'soundfont'
    entry = copy.deepcopy(receipt['registration'])
    entry['root'] = str(root / receipt['sfz_root'])
    return entry, 'sfizz'


def view(cfg, names, snap=None):
    """A copy of a configuration (loaded, or read as data) with each plugin bank `names` names added under its qualified
    name to `soundfonts` or `sfz_instruments`, each checked (check); the configuration itself where none is named.  A
    bank named and not fetched is refused naming the fetch; one an earlier view merged is kept as it is."""
    names = sorted(n for n in set(names) if plugins.split(n))
    if not names:
        return cfg
    snap = snap if snap is not None else plugins.current()
    out = dict(cfg)
    fonts, sfz = dict(cfg.get('soundfonts') or {}), dict(cfg.get('sfz_instruments') or {})
    records = section(cfg)
    for name in names:
        if name in fonts or name in sfz:
            continue  # merged by an earlier view (a configuration's own names hold no colon: audio.load_config)
        rec = records.get(name)
        if rec is None:
            if snap is not None and name in snap._banks:
                raise ValueError(f'the bank {name} is not fetched in this configuration: ' + fetch_line(name))
            raise ValueError(
                f'the bank {name}: no plugin enabled in this configuration gives it (studio.py plugin list)'
            )
        entry, plays = check(name, rec, snap)
        (fonts if plays == 'soundfont' else sfz)[name] = entry
    out['soundfonts'], out['sfz_instruments'] = fonts, sfz
    return out


def listing(cfg, snap):
    """doctor's lines of the fetched banks: each verified, or named with why it cannot be used."""
    lines = []
    for name, rec in sorted(section(cfg).items()):
        try:
            check(name, rec, snap)
            lines.append(f'Plugin bank {files.one_line(name)} | {rec["plays"]} | verified')
        except (OSError, ValueError) as e:
            lines.append(f'Plugin bank {files.one_line(name)} | problem: {files.one_line(str(e))}')
    return lines
