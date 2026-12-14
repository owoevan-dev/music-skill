"""MIT. `studio.py install`: a program or a plugin from the trusted list
(references/trusted-sources.json), each pinned per system by its file's size and SHA-256 and its binary's SHA-256, run
only when the user asked for that item.  Without `--yes` nothing is fetched: the entry holds the size and the hash in
advance, so the item is described from the list alone.  With `--yes`, on the user's word: the pinned file is fetched (or
taken from an archive cache, where it matches its pin), its `extract` member is unpacked into private staging, its binary
checked, and the whole folder published as `<runtime>/<id>/` by one rename on the same file system; then the receipt and,
last, the new configuration.  No installer program runs and no administrator rights are needed.  A retry after an
interruption adopts an identical, checked folder and finishes the receipt and the configuration; a different one in the
way is refused.  An item's initial, redirect and final hosts come from its own entry only."""

import hashlib
import json
import os
import platform
import secrets
import shutil
import tarfile
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath

from . import files

LIST = Path(__file__).resolve().parents[2] / 'references' / 'trusted-sources.json'
KINDS = ('vst3', 'tool')
SYSTEM_FIELDS = {
    'id',
    'filename',
    'url',
    'sha256',
    'bytes',
    'checksum_evidence',
    'extract',
    'executable',
    'executable_sha256',
}
MAX_MEMBERS = 20_000
MAX_EXTRACTED = 1_500_000_000


def load(path=LIST):
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    problems = check_list(data)
    if problems:
        raise ValueError(f'{path}: ' + '; '.join(problems[:5]))
    return data['items']


def check_list(data):
    """What makes a trusted list invalid (its own check, run on every load and in the selfcheck)."""
    if not isinstance(data, dict) or not isinstance(data.get('items'), dict):
        return ['the list is {"note": ..., "items": {"<id>": {...}}}']
    bad = []
    for ident, item in data['items'].items():
        if not isinstance(item, dict) or item.get('kind') not in KINDS:
            bad.append(f'{ident}: kind is one of {", ".join(KINDS)}')
            continue
        for k in ('name', 'version', 'license', 'home'):
            if not isinstance(item.get(k), str) or not item[k]:
                bad.append(f'{ident}: {k} is text')
        hosts = item.get('hosts')
        if not (isinstance(hosts, list) and hosts and all(isinstance(h, str) and h and '/' not in h for h in hosts)):
            bad.append(f'{ident}: hosts lists the host names its file may come from')
            hosts = []
        systems = [k for k in item if k in ('windows-x86_64', 'linux-x86_64', 'macos-universal')]
        if not systems:
            bad.append(f'{ident}: no system')
        for s in systems:
            e = item[s]
            if (
                not isinstance(e, dict)
                or set(e) - SYSTEM_FIELDS
                or not SYSTEM_FIELDS - {'id', 'checksum_evidence'} <= set(e)
            ):
                bad.append(f'{ident}.{s}: filename, url, sha256, bytes, extract, executable and executable_sha256')
                continue
            parts = urllib.parse.urlsplit(e['url'])
            if parts.scheme != 'https' or parts.hostname not in hosts:
                bad.append(f'{ident}.{s}: its url is https on one of its own hosts')
            if (
                not (isinstance(e['bytes'], int) and e['bytes'] > 0)
                or len(str(e['sha256'])) != 64
                or len(str(e['executable_sha256'])) != 64
            ):
                bad.append(f'{ident}.{s}: bytes, sha256 and executable_sha256 as pinned')
            for k in ('extract', 'executable'):
                p = PurePosixPath(str(e[k]))
                if p.is_absolute() or '..' in p.parts or '\\' in str(e[k]):
                    bad.append(f'{ident}.{s}: {k} is a path inside the archive')
            if not str(e['executable']).startswith(str(e['extract']).rstrip('/')):
                bad.append(f'{ident}.{s}: the executable lies inside what is extracted')
    return bad


def system():
    """This machine's key in the list: windows-x86_64, linux-x86_64 or macos-universal; None elsewhere."""
    machine = platform.machine().lower()
    if os.name == 'nt' and machine in ('amd64', 'x86_64'):
        return 'windows-x86_64'
    if platform.system() == 'Linux' and machine in ('x86_64', 'amd64'):
        return 'linux-x86_64'
    if platform.system() == 'Darwin':
        return 'macos-universal'
    return None


def describe(ident, item, entry, runtime):
    return [
        f'{item["name"]} {item["version"]} ({ident}, a {"VST3 plugin" if item["kind"] == "vst3" else "program"}), licence {item["license"]}, {item["home"]}',
        f'  file: {entry["filename"]}, {entry["bytes"]:,} bytes, SHA-256 {entry["sha256"]}',
        f'  from: {entry["url"]}' + (f' ({entry["checksum_evidence"]})' if entry.get('checksum_evidence') else ''),
        f'  takes: {entry["extract"]} (its binary {entry["executable"]}, SHA-256 {entry["executable_sha256"]})',
        f'  into: {Path(runtime) / ident}',
    ]


class _Allowed(urllib.request.HTTPRedirectHandler):
    def __init__(self, hosts):
        self.hosts = hosts

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        parts = urllib.parse.urlsplit(newurl)
        if parts.scheme != 'https' or parts.hostname not in self.hosts:
            fp.close()
            raise ValueError(f"a redirect to a host that is not this item's: {newurl}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _matches(path, entry):
    if not files.regular_file(path) or path.stat().st_size != entry['bytes']:
        return False
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest() == entry['sha256']


def fetch(entry, hosts, archive, offline, tries=3):
    """The pinned file at `archive`: one already there that matches its pin, else downloaded through a new file that takes
    the name only with the pinned size and SHA-256."""
    if files.occupied(archive):
        if _matches(archive, entry):
            return archive
        raise ValueError(
            f'{archive} is not the pinned file (its size or SHA-256 differs); move it aside or choose another --archive-cache'
        )
    if offline:
        raise ValueError(f'--offline: {archive} is not there')
    for attempt in range(tries):
        try:
            request = urllib.request.Request(entry['url'], headers={'User-Agent': 'MusicProductionSkill/1.0'})
            with urllib.request.build_opener(_Allowed(hosts)).open(request, timeout=60) as r:
                if urllib.parse.urlsplit(r.url).hostname not in hosts:
                    raise ValueError("the download ended at a host that is not this item's")
                digest, count = hashlib.sha256(), 0
                with files.staged(archive, new=True) as out:
                    while True:
                        block = r.read(1 << 20)
                        if not block:
                            break
                        count += len(block)
                        if count > entry['bytes']:
                            raise ValueError(f'{entry["url"]}: more than its pinned size')
                        digest.update(block)
                        out.write(block)
                    if count != entry['bytes'] or digest.hexdigest() != entry['sha256']:
                        raise ValueError(f'{entry["url"]}: the download does not match its pin')
            return archive
        except urllib.error.HTTPError as e:
            if e.code < 500 and e.code != 429 or attempt == tries - 1:
                raise ValueError(f'{entry["url"]}: HTTP {e.code}') from None
        except (OSError, TimeoutError) as e:
            if isinstance(e, FileExistsError) or attempt == tries - 1:
                raise
        time.sleep(3 * 2**attempt)


def _safe(name):
    p = PurePosixPath(name)
    if p.is_absolute() or '..' in p.parts or ':' in name or '\\' in name:
        raise ValueError(f'an unsafe archive member: {files.one_line(name)}')
    return p


def extract(archive, member, into):
    """The archive's `member` (a file, or a folder ending in '/' with everything under it) unpacked into `into`, every
    member checked: no absolute path, no '..', no link, bounded in number and size."""
    into = Path(into)
    prefix = member if member.endswith('/') else None
    taken, total = 0, 0
    if str(archive).lower().endswith('.zip'):
        with zipfile.ZipFile(archive) as z:
            infos = z.infolist()
            if len(infos) > MAX_MEMBERS:
                raise ValueError('the archive holds too many members')
            for i in infos:
                p = _safe(i.filename)
                if ((i.external_attr >> 16) & 0o170000) == 0o120000:
                    raise ValueError(f'a link in the archive: {files.one_line(i.filename)}')
                if not (i.filename.startswith(prefix) if prefix else i.filename == member):
                    continue
                out = into / Path(*p.parts)
                if i.is_dir():
                    out.mkdir(parents=True, exist_ok=True)
                    continue
                total += i.file_size
                if total > MAX_EXTRACTED:
                    raise ValueError('the member is larger than the install allows')
                out.parent.mkdir(parents=True, exist_ok=True)
                with z.open(i) as src, open(out, 'xb') as dst:
                    shutil.copyfileobj(src, dst, 1 << 20)
                mode = (i.external_attr >> 16) & 0o777
                if os.name != 'nt' and mode:
                    os.chmod(out, mode)
                taken += 1
    else:
        with tarfile.open(archive, 'r:*') as t:
            members = t.getmembers()
            if len(members) > MAX_MEMBERS:
                raise ValueError('the archive holds too many members')
            for m in members:
                name = m.name[2:] if m.name.startswith('./') else m.name
                p = _safe(name)
                if not (m.isfile() or m.isdir()):
                    raise ValueError(f'a link or a device in the archive: {files.one_line(name)}')
                if not (name.startswith(prefix) if prefix else name == member):
                    continue
                out = into / Path(*p.parts)
                if m.isdir():
                    out.mkdir(parents=True, exist_ok=True)
                    continue
                total += m.size
                if total > MAX_EXTRACTED:
                    raise ValueError('the member is larger than the install allows')
                out.parent.mkdir(parents=True, exist_ok=True)
                with t.extractfile(m) as src, open(out, 'xb') as dst:
                    shutil.copyfileobj(src, dst, 1 << 20)
                if os.name != 'nt':
                    os.chmod(out, m.mode & 0o777)
                taken += 1
    if not taken:
        raise ValueError(f'the archive holds no {member}')


def _sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def _tree(folder):
    """{relative path: SHA-256} of every file under `folder`, or None where it holds a link or anything but files and
    folders."""
    folder = Path(folder)
    out = {}
    for p in sorted(folder.rglob('*')):
        if files.linked(p):
            return None
        if p.is_file():
            out[p.relative_to(folder).as_posix()] = _sha(p)
        elif p.is_dir():
            out[p.relative_to(folder).as_posix() + '/'] = None  # an added empty folder is a difference too
        else:
            return None
    return out


def install(ident, runtime, config, output, yes=False, archive_cache=None, offline=False, items=None, system_key=None):
    """Describe a trusted item, or with `yes` install it and write the new configuration."""
    from .audio import absolute_paths
    from .model import save_json

    items = items if items is not None else load()
    if ident not in items:
        raise ValueError(
            f'{ident!r} is not on the trusted list ({", ".join(sorted(items)) or "it is empty"}); a plugin elsewhere is the '
            "user's to install and add (references/setup.md)"
        )
    item = items[ident]
    key = system_key or system()
    if key not in item:
        raise ValueError(
            f'{ident} has no file pinned for this system ({key or "unknown"}); it has {", ".join(k for k in item if "-" in k)}'
        )
    entry = item[key]
    runtime = Path(runtime).absolute()
    lines = describe(ident, item, entry, runtime)
    if not yes:
        return files.joined(
            lines + ["Nothing is fetched or installed: on the user's word, the same command with --yes installs it."]
        )
    files.fresh(output, 'a new configuration is written to a new path (choose another --output)')
    cfg = files.read_json(os.path.abspath(config))
    if not isinstance(cfg, dict):
        raise ValueError(f'{config}: a configuration is a JSON object')
    cfg = absolute_paths(cfg, Path(config).resolve().parent, config)
    runtime.mkdir(parents=True, exist_ok=True)
    files.real_runtime(runtime)
    for sub in ('.staging', '.receipts', '.downloads'):
        (runtime / sub).mkdir(exist_ok=True)
    archive = (
        Path(archive_cache).absolute() / entry['filename']
        if archive_cache
        else runtime / '.downloads' / entry['filename']
    )
    fetch(entry, item['hosts'], archive, offline)
    target = runtime / ident
    staging = runtime / '.staging' / secrets.token_hex(8)
    staging.mkdir()
    try:
        extract(archive, entry['extract'], staging)
        binary = staging / Path(*entry['executable'].split('/'))
        if not files.regular_file(binary) or _sha(binary) != entry['executable_sha256']:
            raise ValueError(f'{entry["executable"]} in the archive is not the pinned binary')
        if files.occupied(target):
            # a retry after an interruption: a folder holding exactly the archive's files is adopted; another is refused
            # (a changed file beside the pinned binary had been adopted)
            if _tree(target) != _tree(staging):
                # (for a plugin the setup installed there too, its copy keeps a record in the folder: Surge XT's)
                there = 'add-vst3' if item['kind'] == 'vst3' else f'add-tool {ident}'
                raise ValueError(
                    f'{target} holds something other than the pinned files of {ident}: give install a --runtime '
                    f'folder of its own, or register what is there with {there}'
                )
        else:
            # the extracted folder becomes the item's folder whole (the member's own top folder kept inside it)
            os.rename(staging, target)
    finally:
        if staging.exists():
            shutil.rmtree(staging, ignore_errors=True)
    receipt = runtime / '.receipts' / f'{ident}.json'
    record = {
        'kind': 'music-skill trusted install',
        'id': ident,
        'version': item['version'],
        'system': key,
        'url': entry['url'],
        'archive_sha256': entry['sha256'],
        'executable_sha256': entry['executable_sha256'],
    }
    if files.regular_file(receipt):
        old = files.read_json(receipt)
        if not isinstance(old, dict) or {k: old.get(k) for k in record} != record:
            raise ValueError(f'{receipt} records another install of {ident}')
    else:
        save_json(receipt, {**record, 'installed': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}, new=True)
    bundle = entry['extract'].rstrip('/')
    inner = PurePosixPath(entry['executable']).relative_to(bundle).as_posix() if entry['executable'] != bundle else ''
    if item['kind'] == 'vst3':
        cfg.setdefault('vst3', {})[ident] = {
            'path': str(target / Path(*bundle.split('/'))),
            'executable': inner,
            'executable_sha256': entry['executable_sha256'],
            'version': item['version'],
            'license': item['license'],
            'source': item['home'],
        }
    else:
        cfg[ident] = {
            'path': str(target / Path(*entry['executable'].split('/'))),
            'sha256': entry['executable_sha256'],
            'version': item['version'],
            'license': item['license'],
            'source': item['home'],
        }
    save_json(output, cfg, new=True)
    return files.joined(lines + [f'{ident} installed: {target}', f'Wrote {output}.'])
