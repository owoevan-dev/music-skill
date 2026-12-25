"""Set up the renderer's dependencies in a chosen local directory and write a configuration for them.

Windows x64 (default there): downloads the pinned portable FluidSynth and FFmpeg builds and the default sound bank
from their official release pages, checks every size and SHA-256 against references/runtime-lock.json, and
extracts them.  No installer runs; the registry and the system PATH are not touched.

--system (Linux, macOS, or Windows with your own tools): uses the fluidsynth and ffmpeg found on PATH (or given
with --fluidsynth/--ffmpeg) and downloads the default sound bank and its licence notice, checked the same way (Surge XT: below).
Install the tools from your package manager first, e.g. `sudo apt install fluidsynth ffmpeg` or
`brew install fluid-synth ffmpeg`.  FFmpeg 6.0 or newer is required; renders are tested with FFmpeg 6.1 (Ubuntu
24.04) and 9.0 (macOS and the pinned Windows build).  Homebrew's ffmpeg lacks the libvorbis encoder, so a game loop rendered
with it gets no Ogg copy; for one, `brew install ffmpeg-full` and pass --ffmpeg "$(brew --prefix ffmpeg-full)/bin/ffmpeg".

Surge XT (engine "surge") is installed too unless --no-surge: the pinned plugin-only release for Windows or Linux on
x86-64 or for macOS (its VST3 alone is kept), or the bundle given with --surge-vst3; elsewhere (Linux on ARM) a Surge
XT 1.3.4 you installed from https://surge-synthesizer.github.io/, found in the usual VST3 folders; then the pinned pedalboard wheel for this Python, checked against the
hashes PyPI publishes, installed into the runtime folder only, and the fifty factory patches picked by measurement from Surge's
pinned repository commit, each checked by hash.  Then, unless --no-surge-catalog, every patch of the catalog
(references/surge-catalog.json: 3,008 factory and third-party patches, about 217 MB) from the same commit, each checked
by size and hash, for parts that name a catalog patch.  Surge XT Effects, the plugin of Surge XT's effects that a part's
mix.surge_fx chain runs on, comes from the same pinned archive into a folder of its own, its binary checked by its own hash
(beside a Surge XT given with --surge-vst3 or found installed, a Surge XT Effects.vst3 there is taken).  The programs are
GPL-3.0 and run as their own process; without them, Surge parts play their fallback presets on the built-in synth and parts
play without their mix.surge_fx chains.
External files keep their own licences.
"""

import argparse
import contextlib
import hashlib
import http.client
import json
import os
from pathlib import Path, PurePosixPath
import platform
import queue
import re
import shutil
import signal
import tarfile
import subprocess
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
import sys
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from musiclib import files
from musiclib.model import file_hash, save_json

HOSTS = (
    'github.com',
    'raw.githubusercontent.com',
    'release-assets.githubusercontent.com',
    'objects.githubusercontent.com',
    # the last for the pedalboard wheel the lock pins
    'files.pythonhosted.org',
)
MIN_FFMPEG = 6


def safe_extract(path, target, only=None):
    """Extract a zip after checking every member; with `only`, just the members under that prefix.  The members are
    written into a new private folder, then put in `target` (musiclib.files.install_tree): a file the installer did not
    put there is set aside, never written through or lost.  Returns the files set aside."""
    # A target that is a link is refused before it is resolved, which would follow it.
    if files.linked(target):
        raise ValueError(f'{target} is a link; a setup installs only into real folders')
    target = Path(target).resolve()
    staging = None
    try:
        staging = files.staging_folder(target)
        with zipfile.ZipFile(path) as z:
            infos = z.infolist()
            if len(infos) > 10000 or sum(i.file_size for i in infos) > 800_000_000:
                raise ValueError('Archive exceeds limits')
            for i in infos:
                p = PurePosixPath(i.filename)
                if (
                    p.is_absolute()
                    or '..' in p.parts
                    or ':' in i.filename
                    or '\\' in i.filename
                    or ((i.external_attr >> 16) & 0o170000) == 0o120000
                ):
                    raise ValueError('Unsafe archive member')
                if only and not i.filename.startswith(only):
                    continue
                out = (staging / Path(*p.parts)).resolve()
                out.relative_to(staging)
                if i.is_dir():
                    out.mkdir(parents=True, exist_ok=True)
                    continue
                if i.file_size > 350_000_000:
                    raise ValueError('Archive member too large')
                out.parent.mkdir(parents=True, exist_ok=True)
                with z.open(i) as src, out.open('xb') as dst:
                    shutil.copyfileobj(src, dst, 1024 * 1024)
                # Unix permission bits, kept so an extracted plugin stays loadable
                mode = (i.external_attr >> 16) & 0o777
                if os.name != 'nt' and mode:
                    os.chmod(out, mode)
        # handed on inside the cleanup: an error or a Ctrl-C as the files are put in place leaves no staging folder
        return files.install_tree(staging, target)
    except BaseException:
        if staging is not None:
            files.remove_tree(staging)
        raise


def safe_extract_tar(path, target, only=None):
    """Extract a .tar.gz after checking every member: regular files and folders only (no link), no absolute path and
    none outside the target.  A leading "./" is dropped from the names, `only` keeps the members under that prefix, and
    the permission bits are kept.  Put in `target` as safe_extract does.  Returns the files set aside."""
    # A target that is a link is refused before it is resolved, which would follow it.
    if files.linked(target):
        raise ValueError(f'{target} is a link; a setup installs only into real folders')
    target = Path(target).resolve()
    staging = None
    try:
        staging = files.staging_folder(target)
        with tarfile.open(path, 'r:gz') as t:
            members = t.getmembers()
            if len(members) > 10000 or sum(m.size for m in members) > 800_000_000:
                raise ValueError('Archive exceeds limits')
            for m in members:
                name = m.name[2:] if m.name.startswith('./') else m.name
                p = PurePosixPath(name)
                if not (m.isfile() or m.isdir()) or p.is_absolute() or '..' in p.parts or ':' in name or '\\' in name:
                    raise ValueError('Unsafe archive member')
                if only and not name.startswith(only):
                    continue
                out = (staging / Path(*p.parts)).resolve()
                out.relative_to(staging)
                if m.isdir():
                    out.mkdir(parents=True, exist_ok=True)
                    continue
                if m.size > 350_000_000:
                    raise ValueError('Archive member too large')
                out.parent.mkdir(parents=True, exist_ok=True)
                with t.extractfile(m) as src, out.open('xb') as dst:
                    shutil.copyfileobj(src, dst, 1024 * 1024)
                if os.name != 'nt':
                    os.chmod(out, m.mode & 0o777)
        # handed on inside the cleanup: an error or a Ctrl-C as the files are put in place leaves no staging folder
        return files.install_tree(staging, target)
    except BaseException:
        if staging is not None:
            files.remove_tree(staging)
        raise


def is_locked(path, item):
    """Whether `path` holds the file a lock names: a regular file of its size and SHA-256."""
    return files.regular_file(path) and path.stat().st_size == item['bytes'] and file_hash(path) == item['sha256']


def note_aside(moved):
    """Name the files an install set aside (musiclib.files.place): they were not put there by bootstrap."""
    for m in moved or []:
        print('SET ASIDE', m, '| bootstrap did not install it there; it is kept under this name', flush=True)


class Allowed(urllib.request.HTTPRedirectHandler):
    """Follows a redirect only to an allowed host over HTTPS, checked before the request is made."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        parts = urllib.parse.urlsplit(newurl)
        if parts.scheme != 'https' or parts.hostname not in HOSTS:
            fp.close()  # urllib closes the redirect's response only when it follows it
            raise ValueError('Redirect to a host that is not allowed: ' + newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class Short(OSError):
    """A download the server ended before its locked size: tried again like a dropped connection."""


class Stopped(Exception):
    """A download not begun, or not tried again, because the setup was stopped (a Ctrl-C while the catalog
    downloads)."""


class Stop:
    """The catalog's stop, given by a signal handler without a lock: the handler only notes the signal, which every
    check sees at once (is_set); the setup's thread then sets the event, which ends the waits to try again.  The handler
    set the event itself until a second signal came while it held the lock that setting takes; and an event set later
    by the setup's thread, while the checks read it alone, let queued patches begin in the meantime."""

    def __init__(self):
        self.noted = []
        self.event = threading.Event()

    def is_set(self):
        return bool(self.noted) or self.event.is_set()

    def set(self):
        self.event.set()

    def wait(self, timeout):
        return self.event.wait(timeout) or bool(self.noted)


def passing(e):
    """Whether what ended a download may pass: a connection dropped, a timeout, a download cut short or a server's error
    (5xx, 429), which is tried again; not a refusal, a file unlike the lock, or a name another run or the user took
    meanwhile (a download is published only where nothing holds its name: files.staged new)."""
    if isinstance(e, urllib.error.HTTPError):
        return e.code >= 500 or e.code == 429
    return isinstance(e, (OSError, http.client.HTTPException)) and not isinstance(e, FileExistsError)


def download(item, archive, offline, tries=4, stop=None):
    """Download to `archive` through a new file of its own (musiclib.files.staged), hashed as it arrives: it takes the
    archive's place only with the locked size and SHA-256, and is removed otherwise.  Two runs never share it.  An
    archive already there is taken if it matches the lock too, else set aside and downloaded, as fetch_soundbanks.cached
    does it (one damaged by a power cut stopped every later run).  A dropped connection, a timeout, a download cut
    short or a server error (5xx, 429) is tried again after 3, 6 and 12 s, as fetch_soundbanks.fetch does; a refused
    host, another HTTP error, a size over the lock or a file that does not match it is not.  Before, one HTTP 504
    from GitHub's servers stopped a whole install, and the error did not say which download (found by CI).  Given
    `stop` (a Stop or a threading.Event), a try not yet past its check is not begun once it is set, and a wait to try
    again ends then, raising Stopped (a try already begun goes on to its end)."""
    there = files.occupied(archive)
    if there and is_locked(archive, item):
        return
    if offline:
        raise ValueError(
            f'Offline, and the cached {archive} does not match the lock'
            if there
            else f'Offline cache missing {archive}'
        )
    if there:
        aside = files.aside(archive).name
        print(f'{archive.name}: the cached copy does not match the lock; set aside as {aside}', flush=True)
    parts = urllib.parse.urlsplit(item['url'])
    if parts.scheme != 'https' or parts.hostname not in HOSTS:
        raise ValueError('Host not allowed: ' + item['url'])
    for attempt in range(tries):
        if stop is not None and stop.is_set():
            raise Stopped(item['url'])
        try:
            return _download_once(item, archive)
        except (OSError, http.client.HTTPException) as e:
            # urllib's HTTPError is the server's response too, open until it is closed: kept on the catalog's futures, a
            # run of refused patches held a connection each, and a system allowing 1,024 open files, or 256, ran out
            # of them before the configuration was written
            if isinstance(e, urllib.error.HTTPError) and e.fp is not None:
                with contextlib.suppress(OSError):
                    e.close()
            if not passing(e) or attempt == tries - 1:
                print(f'download failed: {files.one_line(item["url"])} ({files.one_line(str(e))})', flush=True)
                raise
            if stop is not None and stop.is_set():  # a Ctrl-C taken meanwhile: not tried again
                raise Stopped(item['url']) from e
            print(f'retrying {files.one_line(item["url"])} after {files.one_line(str(e))}', flush=True)
            if stop is None:
                time.sleep(3 * 2**attempt)
            elif stop.wait(3 * 2**attempt):
                raise Stopped(item['url'])


def _download_once(item, archive):
    request = urllib.request.Request(item['url'], headers={'User-Agent': 'MusicProductionSkill/1.0'})
    with urllib.request.build_opener(Allowed).open(request, timeout=60) as r:
        if urllib.parse.urlsplit(r.url).hostname not in HOSTS:
            raise ValueError('Unexpected download redirect')
        count = 0
        digest = hashlib.sha256()
        with files.staged(archive, new=True) as out:
            while True:
                data = r.read(1024 * 1024)
                if not data:
                    break
                count += len(data)
                if count > item['bytes']:
                    raise ValueError(f'{item["url"]}: the download exceeds its locked size')
                digest.update(data)
                out.write(data)
            # A connection the server closes early ends the reads without an error: the locked size tells.
            if count < item['bytes']:
                raise Short(f'{item["url"]}: {count} of {item["bytes"]} bytes arrived')
            if digest.hexdigest() != item['sha256']:
                raise ValueError(f'{item["url"]}: the download does not match the lock')


def on_path(name):
    """A program on PATH as shutil.which finds it, but not one in the working folder unless PATH names that folder: on
    Windows, before Python 3.12, which looks there first, so a file put there would run in the program's place."""
    found = shutil.which(name)
    here = os.path.normcase(os.path.abspath(os.curdir))
    # PATH as which reads it: unset, the system's default; an empty entry is the working folder (POSIX), which PATH then
    # names (such entries were dropped)
    raw = os.environ.get('PATH')
    if raw is None:
        try:
            raw = os.confstr('CS_PATH') or os.defpath
        except (AttributeError, ValueError):
            raw = os.defpath
    folders = raw.split(os.pathsep)
    if (
        not found
        or os.path.normcase(os.path.dirname(os.path.abspath(found))) != here
        or here in {os.path.normcase(os.path.abspath(p or os.curdir)) for p in folders}
    ):
        return found
    endings = [''] + (
        [e for e in os.environ.get('PATHEXT', '.COM;.EXE;.BAT;.CMD').split(';') if e] if os.name == 'nt' else []
    )
    for folder in folders:
        if not folder or os.path.normcase(os.path.abspath(folder)) == here:
            continue
        for ending in endings:
            candidate = os.path.join(folder, name + ending)
            if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
                return candidate
    return None


def asked(exe, *args):
    """What a program of the setup prints when it is asked something, as musiclib.audio.asked for a render (that module needs
    numpy, which this setup does not): ten minutes for it, since a virus scanner may read a program just unpacked first
    and the computer may be busy, and past them one line."""
    try:
        out = subprocess.run(
            [str(exe), *args],
            capture_output=True,
            text=True,
            errors='replace',
            timeout=600,
            stdin=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0,
        )
    except subprocess.TimeoutExpired:
        raise TimeoutError(f'{exe} did not answer {" ".join(args)} within 600 seconds') from None
    return out.stdout or out.stderr


def system_tool(name, given):
    """A fluidsynth/ffmpeg executable from the system: its path, hash and the first line of its version output."""
    if given:
        path = Path(given).resolve()
        if not path.is_file():
            raise ValueError(f'{name} not found at {path}')
    else:
        found = on_path(name)
        if not found:
            raise ValueError(f'{name} not found on PATH; install it from your package manager or pass --{name}')
        path = Path(found).resolve()
    first = asked(path, '--version' if name == 'fluidsynth' else '-version').strip().partition('\n')[0].rstrip()
    if name == 'ffmpeg':
        m = re.search(r'version\s+n?(\d+)\.', first)
        if m and int(m.group(1)) < MIN_FFMPEG:
            raise ValueError(f'{first}: FFmpeg {MIN_FFMPEG}.0 or newer is required')
    return {
        'path': str(path),
        'sha256': file_hash(path),
        'version': first,
        'license': 'System package; see its distribution',
        'source': 'User system installation; hash is integrity, not provenance',
    }


def has_vorbis(ffmpeg):
    """Whether this FFmpeg has the libvorbis encoder a game loop's Ogg copy needs (musiclib.loop.has_vorbis asks the same)."""
    return ' libvorbis ' in asked(ffmpeg, '-hide_banner', '-encoders')


def surge_platform():
    """This machine's pinned Surge XT build in runtime-lock.json: Windows and Linux on x86-64, and macOS (a universal
    binary for Intel and Apple silicon); None elsewhere (Linux on ARM), where a system install is looked for."""
    if sys.platform == 'darwin':
        return 'macos-universal'
    if platform.machine().lower() not in ('x86_64', 'amd64'):
        return None
    return 'windows-x86_64' if os.name == 'nt' else 'linux-x86_64' if sys.platform.startswith('linux') else None


def surge_plugin(lock, runtime, cache, args, system):
    """The Surge XT VST3 to load and the binary inside it to hash: the bundle given with --surge-vst3, else the pinned
    plugin-only build for this machine (surge_platform), else a system install in the usual VST3 folders."""
    s = lock['optional']['surge_xt']
    key = None if args.surge_vst3 else surge_platform()
    if key in s:
        item = s[key]
        archive = cache / item['filename']
        download(item, archive, args.offline)
        target = runtime / 'surge_xt'
        note_aside(
            (safe_extract_tar if item['filename'].endswith('.tar.gz') else safe_extract)(
                archive, target, item['extract']
            )
        )
        binary = target / item['executable']
        if file_hash(binary) != item['executable_sha256']:
            raise ValueError('Executable integrity failed: surge_xt')
        return (binary if key == 'windows-x86_64' else target / item['extract'].rstrip('/')), binary, item['url']
    kind = 'darwin' if sys.platform == 'darwin' else 'windows' if os.name == 'nt' else 'linux'
    for bundle in (
        [args.surge_vst3]
        if args.surge_vst3
        else [Path(os.path.expandvars(p)).expanduser() for p in s['system_bundles'].get(kind, [])]
    ):
        for inner in s['bundle_binaries'].get(kind, []):
            if (Path(bundle) / inner).is_file():
                return (
                    Path(bundle).resolve(),
                    (Path(bundle) / inner).resolve(),
                    'User system installation; hash is integrity, not provenance',
                )
    return None, None, None


def surge_effects(lock, runtime, cache, args):
    """The Surge XT Effects VST3 to load and the binary inside it to hash (mix.surge_fx): from the pinned archive
    surge_plugin has just fetched and checked for this machine, extracted into a folder of its own and checked by its own
    hash; else a Surge XT Effects.vst3 beside the bundle given with --surge-vst3, or in the usual VST3 folders."""
    e = lock['optional']['surge_xt_effects']
    key = None if args.surge_vst3 else surge_platform()
    if key in e:
        item = lock['optional']['surge_xt'][key]
        part = e[key]
        archive = cache / item['filename']
        if not is_locked(archive, item):
            raise ValueError('Archive integrity failed: surge_xt')
        target = runtime / 'surge_xt_effects'
        note_aside(
            (safe_extract_tar if item['filename'].endswith('.tar.gz') else safe_extract)(
                archive, target, part['extract']
            )
        )
        binary = target / part['executable']
        if file_hash(binary) != part['executable_sha256']:
            raise ValueError('Executable integrity failed: surge_xt_effects')
        return (binary if key == 'windows-x86_64' else target / part['extract'].rstrip('/')), binary, item['url']
    kind = 'darwin' if sys.platform == 'darwin' else 'windows' if os.name == 'nt' else 'linux'
    for bundle in (
        [Path(args.surge_vst3).parent / 'Surge XT Effects.vst3']
        if args.surge_vst3
        else [Path(os.path.expandvars(p)).expanduser() for p in e['system_bundles'].get(kind, [])]
    ):
        for inner in e['bundle_binaries'].get(kind, []):
            if (Path(bundle) / inner).is_file():
                return (
                    Path(bundle).resolve(),
                    (Path(bundle) / inner).resolve(),
                    'User system installation; hash is integrity, not provenance',
                )
    return None, None, None


def wheel_tags():
    """The wheel tags this Python installs, best first, as pip ranks them when it picks a wheel (pip's own copy of the
    packaging library); none where pip cannot be imported, as then it could not install the wheel either."""
    try:
        from pip._vendor.packaging.tags import sys_tags
    except ImportError:
        return []
    return [str(t) for t in sys_tags()]


PIP_HELP = (
    'run the setup with a Python that has pip: a virtual environment made by `python -m venv` has it (one made by '
    '`uv venv` needs `--seed`, or `uv pip install pip` in it), or add pip to this Python with `python -m ensurepip '
    '--upgrade` (on Debian and Ubuntu, whose system Python refuses that: `sudo apt install python3-pip python3-venv`)'
)


def pip_missing():
    """Why this Python cannot install the pinned pedalboard wheel Surge XT runs through, or None.  pip installs the wheel
    and ranks its tags (wheel_tags), so a Python without pip (a Debian or Ubuntu system python3, a virtual environment made
    without it) is told so before any download, not after the Surge XT archive as "no pinned wheel" (a user's report
    against 0.12.1 to 0.14.0)."""
    import importlib.util

    if importlib.util.find_spec('pip') is None:
        return f'this Python ({sys.executable}) has no pip, which installs the pinned pedalboard wheel Surge XT runs through: {PIP_HELP}'
    try:
        from pip._vendor.packaging.tags import sys_tags  # noqa: F401  what wheel_tags reads
    except ImportError as e:
        return f"this Python's pip cannot rank wheel tags ({files.one_line(str(e))}), which the setup needs to choose the pedalboard wheel: {PIP_HELP}"
    return None


def pedalboard_wheel(lock, cache, offline):
    """The pinned pedalboard wheel for this Python and platform: of the wheels the lock lists, the one whose tags pip
    ranks first here, from the cache while its bytes match the lock (a cache shared by several Pythons or machines
    holds each one's wheel), else downloaded from its locked URL, no larger than its locked size and hashed as it
    arrives (download).  `pip download` would have fetched whatever the index served before anything could check it."""
    board = lock['optional']['pedalboard']
    wheels = board['wheels']
    rank = {t: i for i, t in enumerate(wheel_tags())}

    def best(name):
        py, abi, plat = name[: -len('.whl')].split('-')[-3:]
        return min(
            (
                rank[t]
                for t in (f'{a}-{b}-{c}' for a in py.split('.') for b in abi.split('.') for c in plat.split('.'))
                if t in rank
            ),
            default=None,
        )

    fitting = sorted((r, n) for n in wheels for r in [best(n)] if r is not None)
    if not fitting:
        return None, None
    name = fitting[0][1]
    w = wheels[name]
    dest = cache / name
    download(w, dest, offline)
    return dest, w


def install_surge(lock, runtime, cache, args, system, config):
    """Surge XT, pedalboard and the curated patches; a missing piece is reported and leaves Surge parts on fallbacks."""
    try:
        return _install_surge(lock, runtime, cache, args, system, config)
    # http.client's errors are no OSError: a response cut short inside a chunk (IncompleteRead) ended the whole setup
    # with no configuration written, where install_catalog and fetch_soundbanks already took it as a failed download
    except (ValueError, OSError, subprocess.SubprocessError, http.client.HTTPException) as e:
        config.pop('surge', None)
        config.pop('pedalboard', None)
        config.pop('surge_fx', None)
        print(f'SKIPPED surge_xt | {files.one_line(str(e))}; Surge parts use their fallback presets', flush=True)


def _install_surge(lock, runtime, cache, args, system, config):
    no_pip = pip_missing()  # before the Surge XT archive is downloaded: without pip nothing of it could be used
    if no_pip:
        print(
            f'SKIPPED surge_xt | {no_pip}; Surge parts use their fallback presets and parts play without their mix.surge_fx chains',
            flush=True,
        )
        return
    plugin, binary, source = surge_plugin(lock, runtime, cache, args, system)
    if plugin is None:
        print(
            'SKIPPED surge_xt | not found: install Surge XT 1.3.4 from https://surge-synthesizer.github.io/ or pass --surge-vst3; Surge parts use their fallback presets',
            flush=True,
        )
        return
    wheel, meta = pedalboard_wheel(lock, cache, args.offline)
    if wheel is None:
        print(
            'SKIPPED pedalboard | no pinned wheel for this Python and platform; Surge parts use their fallback presets',
            flush=True,
        )
        return
    flags = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
    pylib = runtime / 'pylib'
    # pip writes where its target leads: no link in it (the runtime's own folders are checked in main).
    odd = files.links_in(pylib) if files.real_folder(pylib) else []
    if odd:
        raise ValueError(f'{odd[0]} is a link; pedalboard is installed only into real folders')
    # python -m puts its working folder first on the import path, where a pip.py would run in pip's place: pip runs in a
    # new empty folder, never the caller's
    with tempfile.TemporaryDirectory() as empty:
        done = subprocess.run(
            [
                sys.executable,
                '-m',
                'pip',
                'install',
                '--no-deps',
                '--no-index',
                '--no-cache-dir',
                '--target',
                str(pylib.resolve()),
                str(Path(wheel).resolve()),
                '-q',
            ],
            capture_output=True,
            text=True,
            timeout=600,
            stdin=subprocess.DEVNULL,
            creationflags=flags,
            cwd=empty,
        )
    if done.returncode or not (pylib / 'pedalboard').is_dir():
        raise ValueError('pedalboard install failed: ' + (done.stderr or '').strip()[-300:])
    # pip's RECORD lists every file it installed with its hash (PEP 376, the wheel format); its own hash goes in the
    # configuration, and a render checks the installed files against it (musiclib.surge.board_intact).
    records = sorted(pylib.glob('pedalboard-*.dist-info/RECORD'))
    from musiclib.surge import board_intact

    if len(records) != 1 or not board_intact(pylib):
        raise ValueError('pedalboard installed without a RECORD that matches its files')
    presets = json.loads(
        (Path(__file__).resolve().parents[1] / 'references' / 'surge-presets.json').read_text(encoding='utf-8')
    )
    src = presets['source']
    patches = runtime / 'surge_patches'
    # The patches the server refused, or whose bytes are not the lock's, each with why: the others are still fetched, into
    # the cache, for a second run to fetch what it lacks.  A connection lost ends it at once: the next would wait as long.
    missing, staging = [], None
    try:
        staging = files.staging_folder(patches)
        for name, p in presets['presets'].items():
            local = files.cache_file(cache, 'surge_patches', *PurePosixPath(p['patch']).parts)
            url = (
                f'https://raw.githubusercontent.com/surge-synthesizer/surge/{src["commit"]}/{src["path"]}/'
                + urllib.parse.quote(p['patch'])
            )
            try:
                download({'url': url, 'bytes': p['bytes'], 'sha256': p['sha256']}, local, args.offline)
            except (ValueError, urllib.error.HTTPError) as e:
                if passing(e):
                    raise
                missing.append(f'{name}: {e}')
                continue
            out = staging / p['patch']
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(local, out)  # the bytes alone, as the catalog's: a read-only flag kept the staging folder
        if missing:
            raise ValueError(
                f'{len(missing)} of its {len(presets["presets"])} patches could not be had, the first {missing[0]}; the '
                'setup run again fetches only what its cache lacks'
            )
        # put in place inside the cleanup: a Ctrl-C as install_tree read the record left all fifty in the staging folder
        note_aside(files.install_tree(staging, patches))
    except BaseException:
        if staging is not None:
            files.remove_tree(staging)
        raise
    # Surge XT Effects: a failure here leaves Surge XT and its patches installed, and only the effects chains out.
    try:
        fx_plugin, fx_binary, fx_source = surge_effects(lock, runtime, cache, args)
        if fx_plugin is None:
            print(
                'SKIPPED surge_xt_effects | not found beside Surge XT; parts play without their mix.surge_fx chains',
                flush=True,
            )
    except (ValueError, OSError, http.client.HTTPException) as err:
        fx_plugin = None
        print(
            f'SKIPPED surge_xt_effects | {files.one_line(str(err))}; parts play without their mix.surge_fx chains',
            flush=True,
        )
    s = lock['optional']['surge_xt']
    board = lock['optional']['pedalboard']
    config['surge'] = {
        'path': str(plugin),
        'binary': str(binary),
        'sha256': file_hash(binary),
        'version': s['version'] if source.startswith('https://') else 'system install (version not checked)',
        'license': s['license'],
        'source': source,
        'patches': str(patches),
    }
    config['pedalboard'] = {
        'path': str(pylib),
        'sha256': meta['sha256'],
        'record_sha256': file_hash(records[0]),
        'version': board['version'],
        'license': board['license'],
        'source': meta['url'],
    }
    print('VERIFIED surge_xt |', len(presets['presets']), 'patches picked by measurement', flush=True)
    if fx_plugin is not None:
        e = lock['optional']['surge_xt_effects']
        config['surge_fx'] = {
            'path': str(fx_plugin),
            'binary': str(fx_binary),
            'sha256': file_hash(fx_binary),
            'version': e['version'] if fx_source.startswith('https://') else 'system install (version not checked)',
            'license': e['license'],
            'source': fx_source,
        }
        print('VERIFIED surge_xt_effects |', fx_binary.name, flush=True)


def catalog_doc():
    """The Surge catalog as references/surge-catalog.json holds it: each patch's path, size and hash, and where they
    come from."""
    return json.loads(
        (Path(__file__).resolve().parents[1] / 'references' / 'surge-catalog.json').read_text(encoding='utf-8')
    )


AT_ONCE = 8  # the catalog's downloads at one time, and how many in a row may be lost before the rest are left


def install_catalog(runtime, cache, args, config):
    """Every patch of the Surge catalog, each checked by size and hash, into the runtime folder; a failure is reported and
    leaves parts that name a catalog patch on their fallback presets, while the curated patches keep working.  A patch
    that cannot be had stops nothing else: the others are still fetched, into the cache for the next run.  A connection
    lost for good does: once eight in a row have spent their tries on it, none downloaded between them, the rest are left
    (3,008 patches of four tries each took hours to say so).  A Ctrl-C drops
    the patches still queued and cuts short the waits to try again; the setup ends once the downloads already open have
    ended, with nothing left running and no staging folder."""
    doc = catalog_doc()
    origin = doc['origin']
    target = runtime / 'surge_patches_all'
    total = len(doc['presets'])
    # set once a Ctrl-C is taken: a try not yet past its check is not begun, and a wait to try again ends
    stop = Stop()
    taken = stop.noted  # what the handler notes, and an interrupt raised inside a download
    staging, failed, skipped, lost, outage = None, None, None, 0, None

    def one(e):  # whether the patch was downloaded now, not found in the cache
        try:
            if stop.is_set():
                raise Stopped(e['path'])
            local = files.cache_file(cache, 'surge_patches_all', *PurePosixPath(e['path']).parts)
            now = not is_locked(local, e)
            url = (
                f'https://raw.githubusercontent.com/surge-synthesizer/surge/{origin["commit"]}/{origin["path"]}/'
                + urllib.parse.quote(e['path'])
            )
            download({'url': url, 'bytes': e['bytes'], 'sha256': e['sha256']}, local, args.offline, stop=stop)
            if stop.is_set():  # the staging folder is about to go: nothing more is put in it
                raise Stopped(e['path'])
            out = staging / e['path']
            out.parent.mkdir(parents=True, exist_ok=True)
            # the bytes alone: a copy keeping a read-only cached file's flag could not be removed on Windows
            shutil.copyfile(local, out)
            return now
        except BaseException as err:
            if not isinstance(err, Exception):  # an interrupt raised inside a download stops the others at once
                taken.append(signal.SIGINT)
                stop.set()
            raise

    def ctrl_c(signum, frame):
        taken.append(signum)  # nothing else (no lock: one taken here could be the one this thread already holds)

    # While the patches download, a Ctrl-C is only noted: this thread then stops the downloads, drops the queued
    # patches, waits for the downloads still open, removes the staging folder and raises the interrupt itself.  An
    # interrupt raised at whatever step this thread was on cut the pool's own steps short (its end, the start of a
    # worker), past this function's handlers, and a worker left running made the staging folder again.  Where SIGINT has
    # another handler, or this is not the main thread, it is left as it is.
    own = (
        threading.current_thread() is threading.main_thread()
        and signal.getsignal(signal.SIGINT) is signal.default_int_handler
    )
    if own:
        signal.signal(signal.SIGINT, ctrl_c)
    try:
        staging = files.staging_folder(target)
        # queue.Queue, not SimpleQueue: a Ctrl-C while SimpleQueue.get waited skipped this function's handlers and its
        # pool's end, and the downloads went on (Windows, Python 3.13)
        finished = queue.Queue()
        with ThreadPoolExecutor(AT_ONCE) as pool:
            started = []
            for e in doc['presets'].values():
                if taken or stop.is_set():
                    break
                started.append(pool.submit(one, e))
                started[-1].add_done_callback(finished.put)
            ended = 0
            while ended < len(started) and not taken and not stop.is_set():
                # each as it ends, in waits of 0.05 s: a wait with no time limit is not interrupted on Windows, and a
                # Ctrl-C's handler runs between waits.  After a patch that cannot be had the others are still waited
                # for here, where a Ctrl-C is taken, and not in the pool's end.
                try:
                    f = finished.get(timeout=0.05)
                except queue.Empty:
                    continue
                ended += 1
                err = f.exception()
                if err is None:
                    lost = 0 if f.result() else lost  # (one from the cache says nothing of the connection)
                    # a progress line every 100 patches (3,008 take a while), until a patch cannot be had
                    if failed is None and ended % 100 == 0 and ended < total:
                        print(f'... surge_catalog | {ended} of {total} patches', flush=True)
                elif not isinstance(err, Exception):  # an interrupt raised inside a download
                    taken.append(signal.SIGINT)
                elif not isinstance(err, Stopped):
                    failed = err if failed is None else failed  # the first as it ended; the others are still fetched
                    lost += passing(err)  # (a refusal, or a file unlike the lock, is the patch's own)
                    if lost == AT_ONCE:
                        outage = err
                        stop.set()  # what is queued is dropped, and no wait to try again goes on
            if taken or stop.is_set():
                stop.set()
                for f in started:
                    f.cancel()
        # the pool's end has waited for every download still open
        if taken:
            files.remove_tree(staging)
        elif outage is not None:
            path = lambda e: Path(cache, 'surge_patches_all', *PurePosixPath(e['path']).parts)
            held = sum(is_locked(path(e), e) for e in doc['presets'].values())
            raise ValueError(
                f'{AT_ONCE} patches in a row could not be fetched, the last: {outage}; the rest were left. The cache '
                f'keeps {held} of the {total}, and the setup run again fetches what it lacks'
            )
        elif failed is not None:
            raise failed
        else:
            note_aside(files.install_tree(staging, target))
    except (ValueError, OSError, http.client.HTTPException) as err:
        if staging is None:  # the staging folder could not be made: as any setup step's error, not the catalog's
            raise
        skipped = err
        files.remove_tree(staging)
    except BaseException:
        # an error of this thread's own, or a Ctrl-C where the handler is not this function's: no staging folder left
        stop.set()
        if staging is not None:
            files.remove_tree(staging)
        raise
    finally:
        if own:
            signal.signal(signal.SIGINT, signal.default_int_handler)
    if taken:
        raise KeyboardInterrupt
    if skipped is not None:
        print(
            f'SKIPPED surge_catalog | {files.one_line(str(skipped))}; parts that name a catalog patch use their fallback presets',
            flush=True,
        )
        return
    config['surge']['catalog'] = str(target)
    print('VERIFIED surge_catalog |', len(doc['presets']), 'patches', flush=True)


# Printed after the configuration is saved, so that whoever ran the setup records where it is.  Here and in
# fetch_soundbanks.py, not in musiclib.files: that module is part of what a cached synthesis depends on (render.SYNTHESIS).
STOPPED = 'STOPPED: a Ctrl-C; the setup run again goes on from the downloads it kept'
LATER_SESSIONS = 'NOTE later sessions | studio.py takes this configuration from MUSIC_SKILL_CONFIG when --config is left out: set that to its absolute path, or name the file in your agent instructions (CLAUDE.md, AGENTS.md), so a later session finds it without searching the disk'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--runtime', type=Path, required=True)
    ap.add_argument('--config', type=Path, required=True)
    ap.add_argument('--archive-cache', type=Path)
    ap.add_argument('--offline', action='store_true')
    ap.add_argument(
        '--system',
        action='store_true',
        help='use the system fluidsynth and ffmpeg; download the default sound bank and, unless --no-surge, Surge XT',
    )
    ap.add_argument('--fluidsynth', type=Path, help='with --system: this executable instead of the one on PATH')
    ap.add_argument('--ffmpeg', type=Path, help='with --system: this executable instead of the one on PATH')
    ap.add_argument(
        '--no-surge',
        action='store_true',
        help='skip Surge XT, Surge XT Effects and pedalboard (Surge parts then play their fallback presets, and parts play without their mix.surge_fx chains)',
    )
    ap.add_argument(
        '--surge-vst3',
        type=Path,
        help='this Surge XT.vst3 bundle instead of the pinned build (or, where none is pinned, the usual VST3 folders); a Surge XT Effects.vst3 beside it is taken for mix.surge_fx',
    )
    ap.add_argument(
        '--no-surge-catalog',
        action='store_true',
        help='skip the full Surge patch set (about 217 MB): only the fifty patches picked by measurement; parts that name a catalog patch play their fallback presets',
    )
    args = ap.parse_args()
    from musiclib.homepath import at_home

    # ~/ as the user's home, as a shell would (~/.music-skill/)
    for name in ('runtime', 'config', 'archive_cache', 'fluidsynth', 'ffmpeg', 'surge_vst3'):
        setattr(args, name, at_home(getattr(args, name)))
    system = args.system or os.name != 'nt'
    files.check_config_path(args.config, '--config')
    # The downloads' folder given as a link is refused before it is resolved, as a render's cache is.
    if args.archive_cache and files.linked(args.archive_cache):
        raise ValueError(f'--archive-cache {args.archive_cache} is a link; give the folder itself')
    if os.path.normcase(str(args.config.resolve())) == os.path.normcase(
        str((args.runtime / 'dependency_receipts.json').resolve())
    ):
        raise ValueError(
            "--config names the runtime folder's dependency_receipts.json; choose another path for the configuration"
        )
    runtime = args.runtime.resolve()
    runtime.mkdir(parents=True, exist_ok=True)
    # One setup at a time in a runtime, and none through a link in it (musiclib.files).
    with files.installing(runtime) as held:
        # Without the lock the setup goes on, as a render does on a drive that cannot lock, and says so.
        if not held:
            print(
                'NOTE runtime | its lock cannot be taken (the drive cannot lock files, or work.lock there is no lock file): make sure no other setup is installing into it',
                flush=True,
            )
        files.real_runtime(runtime)
        _install(args, system, runtime)


def _install(args, system, runtime):
    lock = json.loads(
        (Path(__file__).resolve().parents[1] / 'references' / 'runtime-lock.json').read_text(encoding='utf-8')
    )
    cache = args.archive_cache.resolve() if args.archive_cache else runtime / 'downloads'
    cache.mkdir(parents=True, exist_ok=True)
    # Said before any download, so that whoever runs the setup can stop it and use a Python with pip (install_surge
    # skips Surge XT for the same reason when it comes to it).
    no_pip = None if args.no_surge else pip_missing()
    if no_pip:
        print(
            f'NOTE pedalboard | {no_pip}. Without it this setup skips Surge XT, Surge XT Effects and the patch catalog, and Surge parts play their fallback presets',
            flush=True,
        )
    config = {}
    receipts = []
    if system:
        for name in ('fluidsynth', 'ffmpeg'):
            config[name] = system_tool(name, getattr(args, name))
            print('FOUND', name, '|', config[name]['version'], flush=True)
    for item in lock['downloads']:
        executable = item['filename'].endswith('.zip')
        if system and executable:
            continue  # the portable executables are the Windows builds
        archive = cache / item['filename']
        download(item, archive, args.offline)
        if executable:
            target = runtime / item['id']
            note_aside(safe_extract(archive, target))
            exe = target / item['executable']
            if file_hash(exe) != item['executable_sha256']:
                raise ValueError('Executable integrity failed')
            config[item['id']] = {
                'path': str(exe),
                'sha256': item['executable_sha256'],
                'version': item['version'],
                'license': item['license'],
                'source': item['url'],
            }
        else:
            target = runtime / item['filename']
            if target.resolve() != archive.resolve():
                # A copy of its own first, then put in place (musiclib.files.place): nothing at the name is written through.
                temp = files.stage_name(target, '.copy')
                try:
                    shutil.copyfile(archive, temp)  # the bytes alone: a read-only copy could not be removed
                    moved = files.place(temp, target, runtime)
                except BaseException:
                    files.drop(temp)
                    raise
                note_aside([moved] if moved else [])
                files.register(runtime, [target])
            if item['id'] == 'soundfont':
                config['soundfont'] = {
                    'path': str(target),
                    'sha256': item['sha256'],
                    'version': item['version'],
                    'license': item['license'],
                    'source': item['url'],
                }
        receipts.append({**item, 'local_archive': str(archive)})
        print('VERIFIED', item['id'], flush=True)
    if not has_vorbis(config['ffmpeg']['path']):
        print(
            'NOTE ffmpeg | no libvorbis encoder: a game loop gets loop.wav but no loop.ogg. With Homebrew, brew install '
            'ffmpeg-full and set up again to a new --config with --ffmpeg "$(brew --prefix ffmpeg-full)/bin/ffmpeg"',
            flush=True,
        )
    if not args.no_surge:
        install_surge(lock, runtime, cache, args, system, config)
        if config.get('surge') and not args.no_surge_catalog:
            install_catalog(runtime, cache, args, config)
    files.save_config(args.config, config, '--config')  # never over a bank or record the setup put at that path
    save_receipts(runtime, receipts)
    print('Saved', args.config.resolve())
    print(LATER_SESSIONS, flush=True)


def save_receipts(runtime, receipts):
    """The receipts take their place as an installed file does (files.place): a dependency_receipts.json the bootstrap
    did not write there, or one edited since, is set aside and named, never written over."""
    receipts_file = Path(runtime) / 'dependency_receipts.json'
    written = files.stage_name(receipts_file, '.json')
    try:
        save_json(written, receipts)
        for moved in (files.place(written, receipts_file, runtime), files.register(runtime, [receipts_file])):
            if moved is not None:
                print('SET ASIDE', moved, '| bootstrap did not write it there; it is kept under this name', flush=True)
    finally:
        files.drop(written)


if __name__ == '__main__':
    files.escape_unprintable()
    try:
        main()
    except (ValueError, OSError, http.client.HTTPException) as e:
        # one line, whatever text it carries
        print('ERROR:', files.one_line(str(e)), file=sys.stderr)
        sys.exit(2)
    except KeyboardInterrupt:
        # one line, not Python's traceback
        print(STOPPED, file=sys.stderr)
        sys.exit(130)
