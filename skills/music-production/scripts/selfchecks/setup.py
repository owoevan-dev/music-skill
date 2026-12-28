"""selfcheck.py's checks of one area. The setup: archives, downloads, locks and hosts, prebuilt banks, the configuration and its hashes, pedalboard and Surge XT's catalog, the sources listing.

Each check is a function of S, named in CHECKS (whatever the configuration) or CONFIG_CHECKS (only with one); S holds
selfcheck.checks' work folder, configuration, judging helpers and bank fixture, and with a configuration the example
render's project, cache and render.  selfcheck runs the checks in its one order (ROSTER, and with a configuration
ROSTER_CONFIG).  Paths are the scripts folder's (SCRIPTS), as they were when these checks lived in selfcheck.py."""

import argparse
import copy
import io
import json
import os
import re
import shutil
import sys
import tarfile
import time
import zipfile
from bootstrap import safe_extract, safe_extract_tar, surge_platform
from musiclib import audio
from musiclib.model import file_hash, save_json
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]  # the skill's scripts folder, selfcheck.py's own


def fake_board(pylib, files_=None):
    """A pedalboard folder as pip leaves one: the package's files and a dist-info RECORD naming each with its SHA-256
    and size (the wheel format), so surge.board_intact passes it."""
    import base64, hashlib

    pylib = Path(pylib)
    (pylib / 'pedalboard').mkdir(parents=True, exist_ok=True)
    rows = []
    for name, data in (files_ or {'pedalboard/__init__.py': b'# fake\n'}).items():
        (pylib / name).write_bytes(data)
        digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b'=').decode()
        rows.append(f'{name},sha256={digest},{len(data)}')
    info = pylib / 'pedalboard-0.0.0.dist-info'
    info.mkdir(exist_ok=True)
    (info / 'RECORD').write_bytes(('\n'.join(rows + ['pedalboard-0.0.0.dist-info/RECORD,,']) + '\n').encode())
    return info / 'RECORD'


def zip_traversal(S):
    rejects, work = S['rejects'], S['work']
    z = work / 'bad.zip'
    with zipfile.ZipFile(z, 'w') as f:
        f.writestr('../escaped.txt', 'must not escape')
    rejects(lambda: safe_extract(z, work / 'extract'))
    assert not (work / 'escaped.txt').exists()

    # The Linux Surge build is a .tar.gz: a member outside the target or a link is refused; "./" is dropped from
    # the names, only the asked-for prefix is written, and its permission bits are kept off Windows.
    def tar(name, members):
        path = work / name
        with tarfile.open(path, 'w:gz') as t:
            for m, data in members:
                info = tarfile.TarInfo(m)
                info.mode = 0o755
                if data is None:
                    info.type = tarfile.SYMTYPE
                    info.linkname = '/etc/passwd'
                    t.addfile(info)
                else:
                    info.size = len(data)
                    t.addfile(info, io.BytesIO(data))
        return path

    rejects(lambda: safe_extract_tar(tar('bad.tar.gz', [('../escaped2.txt', b'x')]), work / 'extract_tar'))
    rejects(lambda: safe_extract_tar(tar('link.tar.gz', [('./plugin.vst3/link', None)]), work / 'extract_tar'))
    assert not (work / 'escaped2.txt').exists()
    good = tar(
        'good.tar.gz', [('./plugin.vst3/Contents/x86_64-linux/plugin.so', b'binary'), ('./other.txt', b'left out')]
    )
    safe_extract_tar(good, work / 'extract_good', 'plugin.vst3/')
    out = work / 'extract_good' / 'plugin.vst3' / 'Contents' / 'x86_64-linux' / 'plugin.so'
    assert out.read_bytes() == b'binary' and not (work / 'extract_good' / 'other.txt').exists()
    assert os.name == 'nt' or out.stat().st_mode & 0o777 == 0o755
    # An install folder that is a link is refused before it is resolved, nothing installed behind it, and a setup
    # refuses a runtime holding a link directly in it: resolved first, the link had become the folder it led to
    # and passed the check after.
    import subprocess as sp
    from musiclib import files as fz

    behind = work / 'extract_behind'
    behind.mkdir()
    rtl = work / 'extract_runtime'
    rtl.mkdir()
    fz.real_runtime(rtl)
    with zipfile.ZipFile(work / 'tool.zip', 'w') as f:
        f.writestr('bin/tool.exe', 'the tool')
    linked_folder = (
        sp.run(['cmd', '/c', 'mklink', '/J', str(rtl / 'tool'), str(behind)], capture_output=True).returncode == 0
        if os.name == 'nt'
        else (os.symlink(behind, rtl / 'tool', target_is_directory=True) or True)
    )
    assert linked_folder
    for through in (
        lambda: safe_extract(work / 'tool.zip', rtl / 'tool'),
        lambda: safe_extract_tar(good, rtl / 'tool', 'plugin.vst3/'),
        lambda: fz.real_runtime(rtl),
    ):
        try:
            through()
            raise AssertionError('a setup went through a link')
        except ValueError as e:
            assert 'is a link' in str(e), e
    assert not list(behind.iterdir())
    safe_extract(work / 'tool.zip', rtl / 'plain')
    assert (rtl / 'plain' / 'bin' / 'tool.exe').read_bytes() == b'the tool'
    # The download cache: a folder inside it that is a link is refused before a
    # folder is made or a download written behind it, as the Surge patches' folders were made behind one; folders
    # above the cache are the user's own path; a cache given as a link is refused by both setups before anything
    # is made.
    import sys, contextlib
    import bootstrap as bs

    mk = lambda at, to: (
        sp.run(['cmd', '/c', 'mklink', '/J', str(at), str(to)], capture_output=True).returncode == 0
        if os.name == 'nt'
        else (os.symlink(to, at, target_is_directory=True) or True)
    )
    dl = work / 'dl_cache'
    dl.mkdir()
    dl_behind = work / 'dl_behind'
    dl_behind.mkdir()
    assert fz.cache_file(dl, 'plain', 'a', 'b.fxp') == dl / 'plain' / 'a' / 'b.fxp' and (dl / 'plain' / 'a').is_dir()
    assert mk(dl / 'surge_patches', dl_behind) and mk(dl / 'surge_patches_all', dl_behind)
    try:
        fz.cache_file(dl, 'surge_patches', 'Leads', 'x.fxp')
        raise AssertionError('a download went through a link in the cache')
    except ValueError as e:
        assert 'is a link' in str(e), e
    said = io.StringIO()
    with contextlib.redirect_stdout(said):
        bs.install_catalog(work / 'dl_runtime', dl, argparse.Namespace(offline=True), {})
    assert (
        'SKIPPED surge_catalog' in said.getvalue() and 'is a link' in said.getvalue() and not list(dl_behind.iterdir())
    ), said.getvalue()[-300:]
    (work / 'dl_real' / 'inner').mkdir(parents=True)
    assert mk(work / 'dl_above', work / 'dl_real')
    assert (
        fz.cache_file(work / 'dl_above' / 'inner', 'x', 'y.bin').parent.is_dir()
        and (work / 'dl_real' / 'inner' / 'x').is_dir()
    )
    scripts = SCRIPTS
    for argv in (
        [
            'bootstrap.py',
            '--runtime',
            str(work / 'dl_rt_b'),
            '--config',
            str(work / 'dl_b.json'),
            '--archive-cache',
            str(dl / 'surge_patches'),
            '--offline',
        ],
        [
            'fetch_soundbanks.py',
            '--runtime',
            str(work / 'dl_rt_f'),
            '--config',
            str(work / 'no_config.json'),
            '--output',
            str(work / 'dl_f.json'),
            '--archive-cache',
            str(dl / 'surge_patches'),
            '--offline',
        ],
    ):
        done = sp.run([sys.executable, str(scripts / argv[0]), *argv[1:]], capture_output=True, text=True)
        assert (
            done.returncode == 2
            and 'is a link' in done.stderr
            and 'Traceback' not in done.stderr
            and not Path(argv[2]).exists()
        ), (argv[0], done.stderr[-300:])
    assert not list(dl_behind.iterdir())
    # Every pinned Surge build names its archive, hashes and the binary to check; this machine maps to one or none.
    pinned = json.loads((SCRIPTS.parent / 'references' / 'runtime-lock.json').read_text(encoding='utf-8'))['optional'][
        'surge_xt'
    ]
    for key in ('windows-x86_64', 'linux-x86_64', 'macos-universal'):
        item = pinned[key]
        assert (
            item['url'].endswith('/' + item['filename'])
            and len(item['sha256']) == 64
            and len(item['executable_sha256']) == 64
        )
        assert item['executable'].startswith(item['extract']) and item['bytes'] > 1e7
    assert surge_platform() in (None, 'windows-x86_64', 'linux-x86_64', 'macos-universal')
    # Both setups find a system program on PATH, never in the working folder unless PATH names it
    # (Windows' shutil.which looked there first before Python 3.12), here with which made to answer so
    import shutil
    import fetch_soundbanks as fsb

    tools, here = work / 'path_tools', work / 'path_here'
    tools.mkdir()
    here.mkdir()
    exe = 'tool.exe' if os.name == 'nt' else 'tool'
    for folder in (tools, here):
        (folder / exe).write_bytes(b'')
        os.chmod(folder / exe, 0o755)
    real_which, old_path, old_cwd = shutil.which, os.environ.get('PATH', ''), os.getcwd()
    same = lambda a, b: a is not None and os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))
    try:
        os.chdir(here)
        shutil.which = lambda name, *a, **k: str(here / exe)
        for find in (bs.on_path, fsb.on_path):
            os.environ['PATH'] = str(tools)
            assert same(find('tool'), tools / exe), find('tool')
            os.environ['PATH'] = str(here) + os.pathsep + str(tools)
            assert same(find('tool'), here / exe), find('tool')  # PATH names it: the user's own
            os.environ['PATH'] = os.pathsep + str(work / 'path_none')
            assert same(find('tool'), here / exe), find('tool')  # an empty entry names it too
            os.environ['PATH'] = str(work / 'path_none')
            assert find('tool') is None
    finally:
        shutil.which = real_which
        os.environ['PATH'] = old_path
        os.chdir(old_cwd)
    # the 7-Zip fallback takes Program Files only where the environment names it absolutely, on Windows: with it unset,
    # a 7-Zip/7z.exe in the working folder is not taken
    seven = work / 'path_7z'
    (seven / '7-Zip').mkdir(parents=True)
    (seven / '7-Zip' / '7z.exe').write_bytes(b'')
    held = {k: os.environ.get(k) for k in ('ProgramFiles', 'ProgramFiles(x86)', 'SystemRoot', 'PATH')}
    try:
        for k in ('ProgramFiles', 'ProgramFiles(x86)', 'SystemRoot'):
            os.environ.pop(k, None)
        os.environ['PATH'] = str(work / 'path_none')
        os.chdir(seven)
        try:
            kind, tool = fsb.archive_tool()
        except ValueError:
            tool = None
        assert tool is None or not same(os.path.dirname(os.path.dirname(os.path.abspath(tool))), seven), tool
    finally:
        os.chdir(old_cwd)
        for k, v in held.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    return True


# One case of the catalog's downloads (surge_catalog), run as `python -c CATALOG_CASE <scripts> <work> <case>`: every
# try is a stand-in for the process's whole life, so nothing here reaches the network. Prints one line of JSON.
CATALOG_CASE = r"""
import contextlib, hashlib, http.client, io, json, os, queue, signal, stat, sys, threading, time, types, urllib.error
from pathlib import Path

scripts, work, case = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
sys.path.insert(0, str(scripts))
import bootstrap

real = bootstrap.catalog_doc()
gone = case in ('outage', 'between', 'flicker', 'eight')  # the connection lost
small = gone or case in ('single403', 'complete', 'corrupt')
if small:  # 128 patches whose words this process can give: the first 128 of the catalog's paths, each b'sample'
    data = b'sample'
    digest = hashlib.sha256(data).hexdigest()
    doc = {'origin': real['origin'],
           'presets': {k: dict(v, bytes=len(data), sha256=digest) for k, v in list(real['presets'].items())[:128]}}
    bootstrap.catalog_doc = lambda: doc
else:
    doc = real
listed = len(doc['presets'])
tries, lock, handed, all_handed, waiting = [], threading.Lock(), [], threading.Event(), threading.Event()
pressed, after_press, busy, ends, refusals = [], [], [], [], []
order, dropped, came = {}, [], []  # each patch's place among those tried; the tries that met no connection; what came
stopped = threading.Event()  # the setup gave the rest up
# How many patches have ended as the setup's thread is given them, and the lost ones it is done with. The cases about a
# lost connection wait on these: the order the setup sees is then the case's own, however busy the computer is.
ended, turn = {'lost': 0, 'arrived': 0, 'in a row': 0, 'given': 0, 'handled': 0}, threading.Condition()


def refusal(item):  # a server's refusal with its response, as urllib's error holds it, for the setup to close; kept
    # here, as one collected closes its response by itself (Python 3.13)
    error = urllib.error.HTTPError(item['url'], 403, 'refused here', {}, io.BytesIO(b'refused here'))
    with lock:
        refusals.append(error)
    return error


def until(ready):  # waits for it, or for the setup to give the rest up
    with turn:
        turn.wait_for(lambda: ready() or stopped.is_set(), timeout=60)


def is_lost(future):
    return not future.cancelled() and isinstance(future.exception(), http.client.HTTPException)


def wrong_file(archive):
    Path(archive).parent.mkdir(parents=True, exist_ok=True)
    Path(archive).write_bytes(b'not the patch')  # its size and hash are not the catalog's


def stand_in(item, archive):
    with lock:
        tries.append((time.monotonic(), threading.get_ident()))
        n = len(tries)
    if case == 'offline':  # none may be tried: one that is fails at once and is counted
        raise urllib.error.HTTPError(item['url'], 404, 'not here', None, None)
    if case == 'refused':  # a server's refusal and a wrong file, by turns
        if n % 2:
            raise refusal(item)
        return wrong_file(archive)
    if gone:  # for good after forty patches; from the start, with refusals between; three patches in each four; or eight
        with lock:
            at = order.setdefault(item['url'], len(order))
        if case == 'between' and at % 2:
            raise refusal(item)
        four, last = at // 4, at % 4 == 3
        if case == 'flicker':  # (the fourth arrives once the three before it have ended, the next three begin after it)
            until(lambda: ended['lost'] >= 3 * four + 3 if last else ended['arrived'] >= four)
        if case == 'eight' and at >= 8:
            until(lambda: ended['handled'] >= 8)  # (each after the eight waits for what they decide)
        if case == 'outage' and at >= 40 or case == 'between' or case == 'flicker' and not last or case == 'eight' and at < 8:
            dropped.append(four)
            raise http.client.RemoteDisconnected('dropped here')
    if small:  # the patch itself, but one refused
        if case == 'single403' and n == 64:
            raise refusal(item)
        Path(archive).parent.mkdir(parents=True, exist_ok=True)
        Path(archive).write_bytes(data)
        came.append(item['url'])
        return
    if case == 'draining':  # one refusal, then slow downloads of wrong files: the rest are still fetched
        if n == 1:
            raise refusal(item)
        time.sleep(0.02)
        return wrong_file(archive)
    if case == 'open':  # eight requests open past a second at the Ctrl-C: the setup waits for each to end
        time.sleep(1.75)
        with lock:
            ends.append(time.monotonic())
        raise http.client.RemoteDisconnected('dropped here')
    if case == 'worker':
        if n == 1:
            pressed.append(time.monotonic())
            after_press.append(time.monotonic())
        raise KeyboardInterrupt  # an interrupt from inside a download
    raise http.client.RemoteDisconnected('dropped here')  # tried again after 3, 6 and 12 s


bootstrap._download_once = stand_in
if gone:  # the waits to try again, short
    plain_wait = bootstrap.Stop.wait
    bootstrap.Stop.wait = lambda self, timeout: plain_wait(self, 0.002 if case == 'flicker' else 0.02)
    plain_set = bootstrap.Stop.set

    def give_up(self):
        with turn:
            stopped.set()
            turn.notify_all()
        plain_set(self)

    bootstrap.Stop.set = give_up

# One worker held in its cache lookup across the Ctrl-C ('paused'), let go 0.3 s after it: it must begin no try.
held, release, released = [], threading.Event(), []
plain_occupied = bootstrap.files.occupied


def occupied(path):
    if case == 'paused' and threading.current_thread() is not threading.main_thread():
        with lock:
            first = not held
            held.append(1)
        if first:
            release.wait(30)
            released.append((time.monotonic(), threading.get_ident()))
    return plain_occupied(path)


bootstrap.files.occupied = occupied


class Counted(bootstrap.ThreadPoolExecutor):  # says when every patch is handed to the pool
    def submit(self, *a, **k):
        if case == 'worker':
            time.sleep(0.0005)  # a slow hand-over: a worker's own interrupt must not wait for its end
        future = super().submit(*a, **k)
        future.of = '/' + urllib.parse.quote(a[1]['path'])
        handed.append(1)
        if case == 'submitting' and len(handed) == 50:  # the Ctrl-C while the patches are still being handed over
            pressed.append(time.monotonic())
            signal.raise_signal(signal.SIGINT)
            after_press.append(time.monotonic())
        if len(handed) == listed:
            all_handed.set()
        return future


bootstrap.ThreadPoolExecutor = Counted


class Watched(queue.Queue):  # says when the setup's thread waits for the downloads, and counts what it is given
    def put(self, future, *a, **k):
        if not gone or future.cancelled():
            return super().put(future, *a, **k)
        lost = is_lost(future)
        with turn:
            # an eighth lost in a row waits for a cached one: a count that a cached one starts again never gets to eight
            if case == 'between' and lost:
                turn.wait_for(lambda: ended['in a row'] < 7 or stopped.is_set(), timeout=60)
            if lost:
                ended['lost'] += 1
                ended['in a row'] += 1
            elif future.exception() is None:
                ended['arrived'] += any(url.endswith(future.of) for url in came)  # (not the one the cache had)
                ended['in a row'] = 0
            super().put(future, *a, **k)
            turn.notify_all()

    def get(self, *a, **k):
        if all_handed.is_set():
            waiting.set()
        if gone:  # what it was given is handled once it asks for the next
            with turn:
                ended['handled'] = ended['given']
                turn.notify_all()
        try:
            future = super().get(*a, **k)
            ended['given'] += gone and is_lost(future)
            return future
        finally:
            if case == 'draining' and pressed and not busy:
                busy.append(1)  # the setup's thread busy for a second after the Ctrl-C (a slow progress line); from the
                # press on, not from when `press` goes on: this thread may be the first to go on after the signal
                time.sleep(1.0)


queue.Queue = Watched


def press():
    all_handed.wait(60)
    waiting.wait(60)
    until = time.monotonic() + 60
    while time.monotonic() < until:
        with lock:
            n, workers = len(tries), {t for _, t in tries}
        if (
            (case == 'waiting' and len(workers) >= 8 and n >= 16)  # each tried twice: in its wait of 6 s
            or (case == 'open' and len(workers) >= 8)
            or (case == 'paused' and len(workers) >= 7)
            or (case == 'draining' and n >= 100)
        ):
            break
        time.sleep(0.01)
    time.sleep(0.1)  # inside a wait, not between two
    pressed.append(time.monotonic())
    signal.raise_signal(signal.SIGINT)
    after_press.append(time.monotonic())
    if case == 'paused':
        time.sleep(0.3)
        release.set()


if small:  # one patch already in the cache: read-only, as a copied folder can hold it, or ('corrupt', and one more in
    # 'outage', the last, which no try reaches, and in 'flicker' every other one) of the right size and wrong bytes
    there = list(doc['presets'].values())[: None if case == 'between' else 1 : 2]  # ('between': each second one)
    for v in there + list(doc['presets'].values())[{'outage': 127, 'flicker': 1}.get(case, 128) :]:
        kept = bootstrap.files.cache_file(work / 'cache', 'surge_patches_all', *Path(v['path']).parts)
        kept.parent.mkdir(parents=True, exist_ok=True)
        if case == 'corrupt' or v not in there:
            kept.write_bytes(b'sampLE')
        else:
            kept.write_bytes(data)
            os.chmod(kept, stat.S_IREAD)
signal.signal(signal.SIGINT, signal.default_int_handler)
before = set(threading.enumerate())
if case in ('waiting', 'open', 'paused', 'draining'):
    threading.Thread(target=press, daemon=True).start()
said, interrupted, config = io.StringIO(), False, {'surge': {}}
try:
    with contextlib.redirect_stdout(said):
        given = types.SimpleNamespace(offline=case == 'offline')
        bootstrap.install_catalog(work / 'runtime', work / 'cache', given, config)
except KeyboardInterrupt:
    interrupted = True
back = time.monotonic()
threads_at_return = [t.name for t in threading.enumerate() if t not in before and not t.daemon]
staging_at_return = sorted(p.name for p in (work / 'runtime').glob('.surge_patches_all.*'))
responses_open = sum(not e.fp.closed for e in refusals)
time.sleep(1.0)  # a worker left running would try again in this time
installed = work / 'runtime' / 'surge_patches_all'


def cached_valid():  # the patches the cache holds with the bytes the catalog names ('sample' in the small cases)
    if not small:
        return None
    paths = [
        bootstrap.files.cache_file(work / 'cache', 'surge_patches_all', *Path(v['path']).parts)
        for v in doc['presets'].values()
    ]
    return sum(1 for p in paths if p.is_file() and p.read_bytes() == data)


def usable():  # each patch read through the configuration, as a render finds it
    where = config['surge'].get('catalog')
    if not small or not where:
        return 0
    found = [Path(where) / v['path'] for v in doc['presets'].values()]
    return sum(1 for p in found if p.is_file() and p.read_bytes() == data)


with lock:
    at = after_press[0] if after_press else back
    late = sum(1 for t, _ in tries if t > at + 0.5)  # the setup's thread takes a Ctrl-C between waits of 0.05 s
    before_count = sum(1 for t, _ in tries if t <= at)
print('RESULT ' + json.dumps({
    'interrupted': interrupted,
    'took': round(back - pressed[0], 3) if pressed else None,
    'tries': len(tries),
    'tries_before': before_count,
    'late_tries': late,
    'skipped': 'SKIPPED surge_catalog' in said.getvalue(),
    'line': next((x for x in said.getvalue().splitlines() if x.startswith('SKIPPED surge_catalog')), ''),
    'patches_tried': len(order),
    'tries_dropped': len(dropped),
    'ended': ended,
    'verified': 'VERIFIED surge_catalog' in said.getvalue(),
    'configured': 'catalog' in config['surge'],
    'installed': sum(1 for v in doc['presets'].values() if (installed / v['path']).is_file()),
    'listed': listed,
    'threads_left': [t.name for t in threading.enumerate() if t not in before and not t.daemon],
    'threads_at_return': threads_at_return,
    'staging_at_return': staging_at_return,
    'held_tries_after_release': sum(
        1 for t, who in tries if released and who == released[0][1] and t >= released[0][0]
    ),
    'held_released': bool(released),
    'busy_ran': bool(busy),
    'open_ends_after_return': sum(1 for t in ends if t > back),
    'cached_valid': cached_valid(),
    'aside': [p.read_bytes().decode() for p in (work / 'cache').rglob('*.replaced-*')] if small else [],
    'usable': usable(),
    'refusals': len(refusals),
    'responses_open': responses_open,
    'staging_left': sorted(p.name for p in (work / 'runtime').glob('.surge_patches_all.*')),
}))
"""


def surge_catalog(S):
    # Any patch of the measured catalog is a Surge preset by its id: found by role and measured character (flagged
    # patches left out, dark to bright), falling back by its role, and played only from the full patch set, which
    # bootstrap installs (offline with nothing cached it reports the skip and leaves the configuration without it).
    config, rejects, work = S['config'], S['rejects'], S['work']
    import subprocess
    from musiclib import surge
    from musiclib.audition import label
    from musiclib.sounds import describe, search

    cat = surge.catalog()
    assert len(cat) >= 3000
    assert surge.entry('smooth_lead')['folder'] == 'patches' and surge.entry('no/such/patch') is None
    pads = search('pad', ['warm', 'slow'], limit=1000)
    rows = pads['shown']
    assert pads['count'] == len(rows) > 10 and all(
        r['role'] == 'pad' and 'warm' in r['character'] and 'slow' in r['character'] for r in rows
    )
    assert [r['centroid_hz'] for r in rows] == sorted(r['centroid_hz'] for r in rows)
    assert not any(
        set(r['flags']) & {'silent on a plain note', 'did not render', 'MPE', 'microtonal', 'off its written pitch'}
        for r in rows
    )
    assert search('pad', limit=1, everything=True)['count'] > search('pad', limit=1)['count']
    # A shortlist smaller than the matches spreads over the range and the designers rather than showing the
    # darkest few, and the piece's seed picks within each band (in 0.4.0 one query showed every agent the same
    # first patches).
    every = search('pad', limit=100000)['shown']
    few = search('pad', limit=8)['shown']
    assert len(few) == 8 and [r['centroid_hz'] for r in few] == sorted(r['centroid_hz'] for r in few)
    assert (
        few[0]['centroid_hz'] <= every[len(every) // 8]['centroid_hz']
        and few[-1]['centroid_hz'] >= every[-len(every) // 8]['centroid_hz']
    ), few
    assert len({r['source'] for r in few}) == 8 and '8 of' in search('pad', limit=8)['note']
    one, two = search('pad', limit=8, seed=1)['shown'], search('pad', limit=8, seed=2)['shown']
    assert one == search('pad', limit=8, seed=1)['shown'] and {r['id'] for r in one} != {r['id'] for r in two}
    # A sound is designed by choosing it: a range of the probe's centroid and of its attack, either end
    # open, and whether its brightness held still over the three playings the catalog takes the median of.
    ranged = search('pad', limit=100000, centroid=(600, 900), attack=(0.1, 0.3))['shown']
    assert 0 < len(ranged) < len(every) and all(
        600 <= r['centroid_hz'] <= 900 and 0.1 <= r['attack_s'] <= 0.3 for r in ranged
    ), len(ranged)
    low = search('bass', limit=100000, centroid=(None, 120))['shown']
    high = search('bass', limit=100000, centroid=(120.5, None))['shown']
    assert (
        low
        and high
        and max(r['centroid_hz'] for r in low) <= 120 < min(r['centroid_hz'] for r in high)
        and len(low) + len(high) == search('bass', limit=100000)['count']
    )
    # From the command line a range's ends are plain numbers, finite and not under zero, the lower first
    # (nan-900, 0-inf and --1 were taken as ranges).
    cli = lambda *a: subprocess.run(
        [sys.executable, '-B', str(SCRIPTS.joinpath('studio.py')), 'sounds', '--role', 'pad', '--json', *a],
        capture_output=True,
        text=True,
    )  # noqa: E731
    for bad in (
        '--centroid=nan-900',
        '--centroid=0-inf',
        '--centroid=--1',
        '--attack=-inf-1',
        '--attack=x-1',
        '--centroid=900-600',
        '--centroid=-',
        '--attack=0.1',
    ):
        r = cli(bad)
        assert r.returncode == 2 and 'Traceback' not in r.stderr and bad.split('=')[0] in r.stderr, (
            bad,
            r.returncode,
            r.stderr[-200:],
        )
    r = cli('--centroid=600-900', '--attack=-0.3', '--limit', '5')
    assert r.returncode == 0 and json.loads(r.stdout)['shown'], r.stderr[-200:]
    steady = search('pad', ['steady'], limit=100000)['shown']
    moving = search('pad', ['moving'], limit=100000)['shown']
    assert (
        steady
        and moving
        and len(steady) + len(moving) == len(every)
        and all(r['centroid_spread_pct'] <= 10 for r in steady)
        and all(r['centroid_spread_pct'] > 10 for r in moving)
    )
    # A patch whose probe gave no centroid (nothing sounded in the held part) has no spread: it is called neither
    # steady nor moving and no brightness, and no range of the centroid finds it (one such
    # patch carried a spread of -100% and was called steady and dark).
    spread = lambda v: v['measured']['centroid_spread_pct']  # noqa: E731
    assert all(spread(v) is None or spread(v) >= 0 for v in cat.values() if 'measured' in v)
    assert all((spread(v) is None) == (not v['measured']['centroid_hz']) for v in cat.values() if 'measured' in v)
    assert all(
        ('steady' in v['character']) == (spread(v) is not None and spread(v) <= 10)
        and ('moving' in v['character']) == (spread(v) is not None and spread(v) > 10)
        for v in cat.values()
        if 'measured' in v
    )
    bare = [k for k, v in cat.items() if 'measured' in v and not v['measured']['centroid_hz']]
    assert bare and all(not any(w in cat[k]['character'] for w in ('dark', 'warm', 'mid', 'bright')) for k in bare), (
        bare
    )
    role = cat[bare[0]]['role']
    ids = lambda **k: {r['id'] for r in search(role, limit=100000, everything=True, **k)['shown']}  # noqa: E731
    assert bare[0] in ids() and bare[0] not in ids(centroid=(None, 400)) and bare[0] not in ids(centroid=(0, None))
    # The licence a patch states for itself stays with it, word for word, and the catalog's origin says so with
    # their number (the catalog measured again had lost all 78).
    own = {k: v['license'] for k, v in cat.items() if 'license' in v}
    origin = json.loads(
        (Path(surge.__file__).resolve().parents[2] / 'references' / 'surge-catalog.json').read_text(encoding='utf-8')
    )['origin']['license']
    assert (
        len(own) == 78
        and all('CC0' in text for text in own.values())
        and cat['factory/templates/init_square']['license'] == 'Licensed under the maximally permissive CC0 license'
    )
    assert 'GPL-3.0-or-later' in origin and f'{len(own)} of the {len(cat):,}' in origin and 'each CC0' in origin, origin
    # The octave read an octave low: the 38 patches two readings put at the
    # written pitch in all six playings play with no transpose and say why; the 10 read so in five of six keep their
    # +12 and carry a flag the search shows; a part's cache key holds the transpose, so a take played at the old
    # octave is not reused.
    fixed = [k for k, v in cat.items() if v.get('transpose_note')]
    flag = 'may sound an octave over what is written'
    maybe = [k for k, v in cat.items() if flag in v['flags']]
    assert len(fixed) == 38 and all(
        cat[k]['transpose'] == 0 and 'Hermes 1988' in cat[k]['transpose_note'] for k in fixed
    ), len(fixed)
    assert len(maybe) == 10 and all(cat[k]['transpose'] == 12 and k not in fixed for k in maybe), len(maybe)
    assert 'factory/templates/init_modern' in fixed and 'factory/pads/legacy' in fixed
    shown = {r['id']: r['flags'] for r in search(cat[maybe[0]]['role'], limit=100000, everything=True)['shown']}
    assert flag in shown[maybe[0]] and flag not in {
        'silent on a plain note',
        'did not render',
        'MPE',
        'microtonal',
        'off its written pitch',
    }
    assert surge.dependencies({}, {'id': 'p', 'surge': {'preset': fixed[0]}})['transpose'] == 0
    assert surge.dependencies({}, {'id': 'p', 'surge': {'preset': maybe[0]}})['transpose'] == 12
    key = rows[0]['id']
    found = surge.entry(key)
    assert (
        found['folder'] == 'catalog'
        and found['fallback'] == 'warm_pad'
        and describe(key)['measured']['centroid_hz'] == rows[0]['centroid_hz']
    )
    dark = next(
        k for k, v in cat.items() if v['role'] == 'bass' and v.get('measured', {}).get('centroid_hz', 999) < 120
    )
    assert surge.entry(dark)['fallback'] == 'sub_bass' and rejects(lambda: describe('no/such/patch'))
    t = {'id': 'pad', 'surge': {'preset': key}}
    surge.validate(t)
    assert rejects(lambda: surge.validate({'id': 'pad', 'surge': {'preset': 'no/such/patch'}}))
    assert label(('surge', key)) == 'surge_' + key.replace('/', '.') and '/' not in label(('surge', key))
    fake = work / 'fake_surge_catalog'
    fake_board(fake / 'pylib')
    binary = fake / 'Surge XT.vst3'
    binary.write_bytes(b'surge')
    cfg = {
        'surge': {'path': str(binary), 'sha256': file_hash(binary), 'patches': str(fake)},
        'pedalboard': {'path': str(fake / 'pylib')},
    }
    for where, reason in ((None, 'full Surge XT patch set'), (fake / 'all', 'missing or changed')):
        if where:
            cfg['surge']['catalog'] = str(where)
        try:
            surge.locate(cfg, t)
            raise AssertionError('located ' + key)
        except surge.Unavailable as why:
            assert reason in str(why), why
    # Whether the patch plays here is part of a Surge part's cache key: a fallback rendered before the full set was
    # installed is not reused once it is.
    plays = []
    for where in (None, fake / 'all'):
        c = copy.deepcopy(cfg)
        c['surge'].pop('catalog', None)
        if where:
            c['surge']['catalog'] = str(where)
        plays.append(surge.dependencies(c, t)['plays'])
    assert plays[0] != plays[1] and all(x.startswith('fallback') for x in plays), plays
    real = json.loads(Path(config).read_text(encoding='utf-8')) if config else {}
    if (real.get('surge') or {}).get('catalog'):
        without = copy.deepcopy(real)
        without['surge'].pop('catalog')
        assert surge.dependencies(real, t)['plays'] == 'Surge XT' and surge.dependencies(without, t)[
            'plays'
        ].startswith('fallback')
    # The catalog's setup, each case in a process of its own, whose every try is a stand-in from its start to its end (a
    # check that put the real download back while a worker ran on once fetched the whole catalog), under a deadline (a
    # worker that never ends cannot hold the selfcheck). A Ctrl-C is a real SIGINT, sent once the setup's thread waits
    # for the downloads (or, in 'submitting', while it hands them over), and the tries are counted by when they began.
    listed = len(
        json.loads((SCRIPTS.parent / 'references' / 'surge-catalog.json').read_text(encoding='utf-8'))['presets']
    )
    runs = {}
    cases = (
        'offline',
        'refused',
        'single403',
        'corrupt',
        'complete',
        'waiting',
        'open',
        'paused',
        'draining',
        'submitting',
        'worker',
        'outage',
        'between',
        'flicker',
        'eight',
    )
    for case in cases:
        r = subprocess.run(
            [sys.executable, '-B', '-c', CATALOG_CASE, str(SCRIPTS), str(work / f'catalog_{case}'), case],
            capture_output=True,
            text=True,
            encoding='utf-8',
            timeout=180,
            env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'},
        )
        assert r.returncode == 0, (case, r.returncode, r.stderr[-1500:])
        said = [line for line in r.stdout.splitlines() if line.startswith('RESULT ')]
        assert said, (case, r.stdout[-1500:])
        runs[case] = run = json.loads(said[-1][len('RESULT ') :])
        # nothing left running, no staging folder, whatever happened: at the moment of return and a second later
        assert not run['threads_at_return'] and not run['staging_at_return'], (case, run)
        assert not run['threads_left'] and not run['staging_left'], (case, run)
        # nor a refused patch's response open: each stayed on its download's result, and a run of refusals used up
        # the open files a system allows before the setup wrote its configuration
        assert not run['responses_open'], (case, run)
    # Offline with nothing cached: no download tried, the skip reported, the configuration left without the catalog.
    offline = runs['offline']
    assert offline['tries'] == 0 and offline['skipped'] and not offline['configured'], offline
    # A patch that cannot be had (refused by the server, or not the file the catalog names) skips the catalog and stops
    # nothing else: every other patch is still fetched, into the cache for the next run (one refusal once dropped all
    # but 9 of 3,008, the patches not yet begun). One refusal among patches that all arrive skips it too, and the
    # staging folder goes though a read-only cached patch was copied into it; a skipped install publishes no patch.
    refused, single, corrupt, complete = runs['refused'], runs['single403'], runs['corrupt'], runs['complete']
    assert not refused['interrupted'] and refused['skipped'] and refused['tries'] == listed, refused
    assert refused['refusals'] == (listed + 1) // 2 and single['refusals'] == 1, (refused, single)
    assert single['skipped'] and not single['verified'] and not single['configured'] and single['installed'] == 0, (
        single
    )
    # every other patch still fetched, and kept in the cache for the next run
    assert single['tries'] == single['listed'] - 1 == single['cached_valid'], single
    # A cached patch of the right size and wrong bytes is set aside, never lost, and fetched again (it was refused at
    # every run, though the line said that the setup run again fetches what the cache lacks).
    for run, tries, aside in ((complete, 127, []), (corrupt, 128, ['sampLE'])):
        assert run['verified'] and run['configured'] and run['installed'] == run['listed'] == 128, run
        # (usable: each patch read through the configuration)
        assert run['usable'] == 128 and run['tries'] == tries and run['aside'] == aside, run
    # A connection lost for good ends the catalog once eight patches in a row have spent their tries on it, whatever the
    # refusals and the cached patches between them; the line says so, and how many patches the cache keeps for the next
    # run (each of 3,008 was tried four times, hours of waiting).  One downloaded between them starts the count again, a
    # damaged one of the cache fetched again too.
    outage, between, flicker, eight = (runs[case] for case in ('outage', 'between', 'flicker', 'eight'))
    for run, held in ((outage, 41), (between, 64)):
        assert run['skipped'] and not run['interrupted'] and run['installed'] == 0, run
        assert '| 8 patches in a row could not be fetched, the last: dropped here;' in run['line'], run
        # (counted by their bytes: one the cache holds with others is not kept)
        assert f'keeps {held} of the 128' in run['line'] and run['cached_valid'] == held, run
        # at least eight had all four tries, and some patches were never begun
        assert run['tries_dropped'] >= 32 and run['patches_tried'] < 128 - (1 if held == 41 else 64), run
    assert flicker['patches_tried'] == 127 and flicker['cached_valid'] == 32, flicker  # each fourth, and the one cached
    assert flicker['ended']['lost'] == 96 and flicker['ended']['arrived'] == 31, flicker
    assert '| dropped here;' in flicker['line'] and flicker['aside'] == ['sampLE'] * 127, flicker
    # the eighth ends it: those begun meanwhile (one a worker) are kept, and no other is begun
    assert '| 8 patches in a row could not be fetched' in eight['line'] and eight['tries_dropped'] == 32, eight
    assert eight['patches_tried'] <= 16 and 1 <= eight['cached_valid'] <= 9, eight
    # A Ctrl-C reaches the caller and stops the downloads: while they wait to be tried again (a wait with no time limit
    # is not interrupted on Windows, and the Ctrl-C was taken when a download ended, 21 s on), with a worker held in its
    # cache lookup across it (it begins no try once it goes on), while the others are still fetched after a refusal
    # (the pool's own end then held the setup's thread, past its handler), while the patches are handed to the pool,
    # and from inside a download, the hand-over slow (it stops the others at once).
    for case in ('waiting', 'open', 'paused', 'draining', 'submitting', 'worker'):
        run = runs[case]
        assert run['interrupted'] and run['took'] < 3 and run['late_tries'] == 0, (case, run)
    # each of the eight downloads tried twice, then in a wait of 6 s that the Ctrl-C cuts short (one of 3 s ran out
    # by itself inside the time allowed)
    assert runs['waiting']['tries_before'] >= 16, runs['waiting']
    # the setup waits for each request open at the Ctrl-C to end, though one runs past a second
    assert runs['open']['open_ends_after_return'] == 0 and runs['open']['tries_before'] >= 8, runs['open']
    # the setup's thread was held busy after the Ctrl-C (the patches queued then must not begin)
    assert runs['draining']['busy_ran'], runs['draining']
    # the worker held across the Ctrl-C, let go once it is taken, begins no try of its own (whatever the time)
    assert runs['paused']['held_released'] and runs['paused']['held_tries_after_release'] == 0, runs['paused']
    return {'patches': len(cat), 'warm_slow_pads': pads['count']}


def soundbank_lock(S):
    work = S['work']
    import fetch_soundbanks as fs

    lock = json.loads((SCRIPTS.parent / 'references' / 'soundbank-lock.json').read_text(encoding='utf-8'))
    for item in lock['archives']:
        import urllib.parse

        assert (
            urllib.parse.urlsplit(item['url']).hostname in fs.HOSTS
            and len(item['sha256']) == 64
            and len(item['member_sha256']) == 64
        )
        assert fs.safe_member(item['member']) and all(fs.safe_member(n) for n in item.get('notices', []))
    from musiclib.model import digest

    for item in lock['builds']:
        spec = SCRIPTS.parent / 'references' / item['spec']
        assert len(item['output_sha256']) == 64 and int(item['output_sha256'], 16) >= 0 and spec.is_file(), item['name']
        # each recipe's canonical digest, by which the builder tells the skill's own recipes (their regexes)
        recipe = json.loads(spec.read_text(encoding='utf-8'))
        assert item['spec_digest'] == digest(recipe), item['name']
        # the places it names to be mended are in takes the lock pins and the layer plays, the same in each of its layers
        lists = []
        for layer in (layer for p in recipe['presets'] for layer in p['layers']):
            places = (layer.get('declick') or {}).get('places')
            if places is not None:
                lists.append(places)
                for take in places:
                    name = f'{take}.flac'
                    got = re.fullmatch(layer['pattern'], name)
                    assert got and got['dyn'] in layer['dynamics'], name
                    assert fs.locked(f'{layer["dir"]}/{name}', item['paths']), name
        assert all(x == lists[0] for x in lists), item['name']
        if item['name'] == 'piano_salamander':
            # and the takes are ones that were recorded: thirty keys from A0, a minor third apart, at sixteen strengths each,
            # beside the licence (a name that only looked like one of theirs stopped the build, once all was fetched)
            from soundbank import note_name

            takes = {f'{note_name(21 + 3 * k)}v{v}' for k in range(30) for v in range(1, 17)}
            assert len(takes) + 1 == item['samples'] and lists and set(lists[0]) < takes, set(lists[0]) - takes
    # the skill's piano comes with either group: a piano part in both is played on it
    assert all('piano_salamander' in lock['groups'][g] for g in ('orchestra', 'band'))
    assert not fs.safe_member('../x.sf2') and not fs.safe_member('/abs.sf2') and not fs.safe_member('C:/x.sf2')
    (work / 'crlf.txt').write_bytes(b'line\r\nnext\r\n')
    (work / 'bin.dat').write_bytes(b'\0\r\n')
    lf = __import__('hashlib').sha1(b'blob 10\0line\nnext\n').hexdigest()
    assert lf in fs.git_blob_sha1s(work / 'crlf.txt') and len(fs.git_blob_sha1s(work / 'bin.dat')) == 1
    return {'archives': len(lock['archives']), 'builds': len(lock['builds'])}


def prebuilt_bank(S):
    rejects, work = S['rejects'], S['work']
    import fetch_soundbanks as fs
    import lzma
    import urllib.parse

    # A bank as this project built it is unpacked only when the asset and the bank inside match their locked
    # hashes and size, and is never left half-written; every built bank has an asset and the groups name real banks.
    bank = bytes(range(256)) * 4096
    packed = lzma.compress(bank)
    assets = work / 'prebuilt_assets'
    assets.mkdir(exist_ok=True)
    (assets / 'demo_bank-b3.sf2.xz').write_bytes(packed)
    item = {
        'name': 'demo_bank',
        'version': 'build b3',
        'output_sha256': __import__('hashlib').sha256(bank).hexdigest(),
    }
    asset = {
        'file': 'demo_bank-b3.sf2.xz',
        'bytes': len(packed),
        'sha256': file_hash(assets / 'demo_bank-b3.sf2.xz'),
        'sf2_bytes': len(bank),
    }
    runtime = work / 'prebuilt_runtime'
    out = fs.install_prebuilt(item, asset, runtime, work, '', True, assets)
    assert out.read_bytes() == bank and fs.built(item, runtime) == out
    out.unlink()
    for wrong_asset, wrong_item in (
        ({**asset, 'sha256': '0' * 64}, item),
        ({**asset, 'sf2_bytes': len(bank) - 1}, item),
        (asset, {**item, 'output_sha256': '0' * 64}),
    ):
        rejects(lambda: fs.install_prebuilt(wrong_item, wrong_asset, runtime, work, '', True, assets))
    assert [p.name for p in (runtime / 'build').iterdir()] == ['files.json'], list((runtime / 'build').iterdir())
    # A bank of the user's under the installed bank's name (one edited since, or another so named) is set aside and
    # named, not replaced; the bank put there is recorded as the installer's.
    import contextlib, io

    out.write_bytes(b'MINE')
    said = io.StringIO()
    with contextlib.redirect_stdout(said):
        fs.install_prebuilt(item, asset, runtime, work, '', True, assets)
    kept = [p for p in (runtime / 'build').iterdir() if '.replaced-' in p.name]
    from musiclib import files as owned

    assert (
        out.read_bytes() == bank
        and [p.read_bytes() for p in kept] == [b'MINE']
        and 'SET ASIDE' in said.getvalue()
        and out.name in owned.recorded(runtime / 'build')
    ), (kept, said.getvalue())
    lock = json.loads((SCRIPTS.parent / 'references' / 'soundbank-lock.json').read_text(encoding='utf-8'))
    names = {i['name'] for i in lock['archives'] + lock['builds']}
    pre = lock['prebuilt']['assets']
    assert set(pre) == {i['name'] for i in lock['builds']} and all(
        a['file'].endswith('.sf2.xz') and len(a['sha256']) == 64 for a in pre.values()
    )
    assert (
        all(set(g) <= names for g in lock['groups'].values())
        and set().union(*(lock['groups'][g] for g in ('orchestra', 'band', 'world'))) == names
    )
    assert fs.requested(lock, 'orchestra,rusty') >= {'vsco', 'rusty'} and fs.requested(lock, None) is None
    rejects(lambda: fs.requested(lock, 'nonesuch'))
    assert urllib.parse.urlsplit(lock['prebuilt']['release']).hostname in fs.HOSTS
    # A bank published as an archive comes from its unchanged tar.xz repack when that matches, else from the publisher.
    import io, tarfile

    member, notice = 'Demo SF2/demo.sf2', 'Demo SF2/LICENSE.txt'
    tx = assets / 'Demo-SF2.tar.xz'
    with tarfile.open(tx, 'w:xz') as tar:
        for name, data in ((member, bank), (notice, b'CC0')):
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    arch = {
        'name': 'demo_archive',
        'format': '7z',
        'url': 'https://github.com/x/y/releases/download/1/Demo-SF2.7z',
        'bytes': 1,
        'sha256': '0' * 64,
        'member': member,
        'member_sha256': item['output_sha256'],
        'notices': [notice],
        'license': 'CC0',
        'version': '1',
    }
    mirror = {
        'file': tx.name,
        'bytes': tx.stat().st_size,
        'sha256': file_hash(tx),
        'url': 'https://github.com/x/y/releases/download/1/' + tx.name,
    }
    got = fs.install_archive(arch, work / 'archive_runtime', work / 'archive_cache', True, mirror, assets)
    assert Path(got['path']).read_bytes() == bank and got['source'] == mirror['url']
    rejects(
        lambda: fs.install_archive(
            arch, work / 'archive_runtime2', work / 'archive_cache', True, {**mirror, 'sha256': '0' * 64}, assets
        )
    )
    # A repacked archive with a member outside its folder, or a link, is refused before anything is unpacked.
    for bad in ('../evil.txt', 'link'):
        bx = assets / f'bad_{bad[-4:]}.tar.xz'
        with tarfile.open(bx, 'w:xz') as tar:
            info = tarfile.TarInfo(member)
            info.size = len(bank)
            tar.addfile(info, io.BytesIO(bank))
            extra = tarfile.TarInfo(bad)
            if bad == 'link':
                extra.type, extra.linkname = tarfile.SYMTYPE, '../outside'
            tar.addfile(extra, io.BytesIO(b''))
        rejects(
            lambda: fs._install_archive(
                {**arch, 'format': 'tar.xz', 'bytes': bx.stat().st_size, 'sha256': file_hash(bx)},
                work / 'archive_runtime3',
                work / 'archive_cache',
                True,
                bx,
            )
        )
    assert not (work / 'archive_runtime3' / 'demo_archive').exists() and not (work / 'evil.txt').exists()
    # A link already in the destination, a folder or the bank itself pointing elsewhere, is refused, not written through.
    tx_item = {**arch, 'format': 'tar.xz', 'bytes': tx.stat().st_size, 'sha256': file_hash(tx)}
    links = 0
    for mode in ('folder', 'file'):
        runtime = work / f'link_runtime_{mode}'
        target = runtime / 'demo_archive'
        outside = work / f'outside_{mode}'
        target.mkdir(parents=True)
        outside.mkdir()
        (outside / 'demo.sf2').write_bytes(b'KEEP')
        try:
            if mode == 'folder':
                (target / 'Demo SF2').symlink_to(outside, target_is_directory=True)
            else:
                (target / 'Demo SF2').mkdir()
                (target / 'Demo SF2' / 'demo.sf2').symlink_to(outside / 'demo.sf2')
        except OSError:
            continue  # no right to make links here (Windows without developer mode)
        rejects(lambda: fs._install_archive(tx_item, runtime, work / 'archive_cache', True, tx))
        assert (outside / 'demo.sf2').read_bytes() == b'KEEP'
        links += 1
    mirrors = lock['prebuilt']['archives']
    assert set(mirrors) == {i['name'] for i in lock['archives']} and all(
        a['file'].endswith('.tar.xz') and len(a['sha256']) == 64 for a in mirrors.values()
    )
    return {
        'groups': {k: len(v) for k, v in lock['groups'].items()},
        'prebuilt_assets': len(pre),
        'repacked_archives': len(mirrors),
        'destination_links_refused': links,
    }


def relative_banks(S):
    rejects, work, xf_bank = S['rejects'], S['work'], S['xf_bank']
    import subprocess, sys

    here = SCRIPTS
    old = work / 'cfg_old'
    new = work / 'cfg_new'
    old.mkdir(exist_ok=True)
    new.mkdir(exist_ok=True)
    for name in ('fs.exe', 'ff.exe'):
        (old / name).write_bytes(name.encode())
    bank = xf_bank()
    shutil.copy2(bank, old / 'own.sf2')
    cfg = {
        k: {'path': n, 'sha256': file_hash(old / n)}
        for k, n in (('fluidsynth', 'fs.exe'), ('ffmpeg', 'ff.exe'), ('soundfont', 'own.sf2'))
    }
    cfg['soundfonts'] = {'named': {'path': 'own.sf2', 'sha256': file_hash(old / 'own.sf2')}}
    save_json(old / 'config.json', cfg)
    done = subprocess.run(
        [
            sys.executable,
            str(here / 'studio.py'),
            'add-soundfont',
            '--config',
            str(old / 'config.json'),
            '--name',
            'added',
            '--path',
            str(bank),
            '--license',
            'test',
            '--source',
            'test',
            '--version',
            '1',
            '--output',
            str(new / 'config.json'),
        ],
        capture_output=True,
        text=True,
    )
    assert done.returncode == 0, done.stderr
    # The name is lower-case letters, digits and underscores, and not "default" (the configuration's own bank): either
    # is refused before anything is written.  The test joined by `and` passed both (0.8's mutation analysis, 2026-11-15).
    for name in ('default', 'Bank'):
        done = subprocess.run(
            [
                sys.executable,
                str(here / 'studio.py'),
                'add-soundfont',
                '--config',
                str(old / 'config.json'),
                '--name',
                name,
                '--path',
                str(bank),
                '--license',
                'test',
                '--source',
                'test',
                '--version',
                '1',
                '--output',
                str(new / f'refused_{name}.json'),
            ],
            capture_output=True,
            text=True,
        )
        assert (
            done.returncode == 2
            and 'Name must be lower-case' in done.stderr
            and not (new / f'refused_{name}.json').exists()
        ), (name, done.returncode, done.stderr[-300:])
    loaded = audio.load_config(new / 'config.json')
    assert Path(loaded['soundfonts']['named']['path']) == (old / 'own.sf2').resolve()
    # configure checks its bank's tables as add-soundfont does: a file that is no SoundFont is refused, a bank is
    # configured.
    (old / 'not-a-bank.sf2').write_text('plain text', encoding='utf-8')
    for font, want in ((old / 'not-a-bank.sf2', 2), (bank, 0)):
        out = new / f'configured_{want}.json'
        done = subprocess.run(
            [
                sys.executable,
                str(here / 'studio.py'),
                'configure',
                '--fluidsynth',
                str(old / 'fs.exe'),
                '--ffmpeg',
                str(old / 'ff.exe'),
                '--soundfont',
                str(font),
                '--output',
                str(out),
            ],
            capture_output=True,
            text=True,
        )
        assert done.returncode == want and out.is_file() == (want == 0), (font, done.returncode, done.stderr[-300:])
    # A spec, manifest or configuration that is no JSON object is refused with what it should be (a list stopped
    # the command with a traceback); a configuration given as a link is not read through it (it was resolved
    # first).
    # An object without the fields each reads first is refused the same way (it raised KeyError).
    (old / 'list.json').write_text('[]', encoding='utf-8')
    (old / 'empty.json').write_text('{}', encoding='utf-8')
    (old / 'root').mkdir(exist_ok=True)
    for doc, says in (('list.json', 'JSON object'), ('empty.json', 'needs')):
        for argv in (
            [
                'soundbank.py',
                'build',
                str(old / doc),
                '--root',
                str(old / 'root'),
                '--output',
                str(new / 'x.sf2'),
                '--receipt',
                str(new / 'x.json'),
            ],
            [
                'soundbank.py',
                'split',
                str(old / doc),
                '--root',
                str(old / 'root'),
                '--output',
                str(new / 'x_split'),
            ],
            ['soundbank.py', 'cut', str(old / doc), '--root', str(old / 'root'), '--output', str(new / 'x_cut')],
            [
                'fetch_soundbanks.py',
                '--config',
                str(old / doc),
                '--runtime',
                str(new / 'rt'),
                '--output',
                str(new / 'x_cfg.json'),
                '--offline',
            ],
        ):
            done = subprocess.run([sys.executable, str(here / argv[0]), *argv[1:]], capture_output=True, text=True)
            assert done.returncode == 2 and says in done.stderr and 'Traceback' not in done.stderr, (
                argv[1],
                doc,
                done.returncode,
                done.stderr[-300:],
            )
    # A bank spec without its name, a configuration with a null path, banks given as a list: refused naming the
    # field, by one shape check for every reader of a configuration (they raised KeyError, TypeError and
    # AttributeError).
    (old / 'nameless.json').write_text('{"presets": []}', encoding='utf-8')
    (old / 'null_path.json').write_text(
        json.dumps({'fluidsynth': {'path': None}, 'ffmpeg': {}, 'soundfont': {}}), encoding='utf-8'
    )
    (old / 'bank_list.json').write_text(json.dumps({'soundfonts': []}), encoding='utf-8')
    for argv, says in (
        (
            [
                'soundbank.py',
                'build',
                str(old / 'nameless.json'),
                '--root',
                str(old / 'root'),
                '--output',
                str(new / 'y.sf2'),
                '--receipt',
                str(new / 'y.json'),
            ],
            '"name"',
        ),
        (['studio.py', 'doctor', '--config', str(old / 'null_path.json')], '"fluidsynth"'),
        (
            [
                'studio.py',
                'add-soundfont',
                '--config',
                str(old / 'bank_list.json'),
                '--path',
                str(old / 'own.sf2'),
                '--output',
                str(new / 'z.json'),
                '--name',
                'extra',
                '--license',
                'test',
                '--source',
                'test',
                '--version',
                '1',
            ],
            '"soundfonts"',
        ),
    ):
        done = subprocess.run([sys.executable, str(here / argv[0]), *argv[1:]], capture_output=True, text=True)
        assert done.returncode == 2 and says in done.stderr and 'Traceback' not in done.stderr, (
            argv[1],
            done.returncode,
            done.stderr[-300:],
        )
    assert not [n for n in ('y.sf2', 'y.json', 'z.json') if (new / n).exists()]
    linked_cfg = False
    try:
        os.symlink(old / 'config.json', old / 'linked_config.json')
        linked_cfg = True
    except (OSError, NotImplementedError):
        pass  # symbolic links need a privilege on Windows
    if linked_cfg:
        assert rejects(lambda: audio.load_config(old / 'linked_config.json'))
    # fetch_soundbanks runs the configured FFmpeg only if it is the file the configuration's hash names, as a render
    # does, and says so before it makes anything: it ran the file as found.
    (old / 'some_program.exe').write_bytes(b'not ffmpeg')
    save_json(old / 'unverified.json', {'ffmpeg': {'path': str(old / 'some_program.exe'), 'sha256': '0' * 64}})
    done = subprocess.run(
        [
            sys.executable,
            str(here / 'fetch_soundbanks.py'),
            '--config',
            str(old / 'unverified.json'),
            '--runtime',
            str(new / 'rt_unverified'),
            '--output',
            str(new / 'unverified_out.json'),
            '--offline',
        ],
        capture_output=True,
        text=True,
    )
    assert (
        done.returncode == 2
        and 'hash mismatch' in done.stderr
        and '"Moving to another FluidSynth"' in done.stderr  # the steps that keep the rest of the configuration
        and 'Traceback' not in done.stderr
        and not (new / 'rt_unverified').exists()
    ), done.stderr[-300:]
    audio.verify_tool(
        {'ffmpeg': {'path': str(old / 'some_program.exe'), 'sha256': file_hash(old / 'some_program.exe')}}, 'ffmpeg'
    )
    return {
        'named_bank': 'still found',
        'configure_refuses_a_file_that_is_no_bank': True,
        'linked_config_refused': linked_cfg,
    }


# One setup with stand-ins for what it fetches and runs (short_downloads), as `python -c SETUP_CASE <scripts> <work>
# <case>`: a skill folder of its own with small locked lists, a server whose answers the case gives (in place of urllib's
# opener, so each handler of the setup sees what urllib would raise), and pip and the Surge XT bundle stood in for.  'program'
# runs bootstrap.py as a program; 'surge' prints one line of JSON, a row for each pass.
SETUP_CASE = r"""
import contextlib, hashlib, http.client, importlib.util, io, json, os, runpy, signal, subprocess, sys, time
import urllib.error, urllib.parse, urllib.request
from pathlib import Path

signal.signal(signal.SIGINT, signal.default_int_handler)
scripts, work, case = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
sys.path.insert(0, str(scripts))
from selfchecks.setup import fake_board

work.mkdir()
served, wrong, asked = {}, {}, []


def locked(name, data):  # a file the server has, as a lock names it
    served[name] = data
    return {'url': 'https://github.com/x/' + name, 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}


class Response(io.BytesIO):
    def read(self, n=-1):
        if self.broken:
            raise http.client.IncompleteRead(b'', 5)  # the connection closed inside a chunk
        return super().read(n)


def again(frame, event, arg):
    if event == 'c_return' and arg is os.unlink and frame.f_code.co_filename.endswith('shutil.py'):
        sys.setprofile(None)
        signal.raise_signal(signal.SIGINT)


class Opener:
    def open(self, request, timeout=None):
        url = request.full_url
        name = urllib.parse.unquote(url.rsplit('/', 1)[1])
        answer = wrong.get(name)
        asked.append(name)
        if answer in (404, 503):
            raise urllib.error.HTTPError(url, answer, 'no such answer', {}, io.BytesIO(b''))
        if answer == 'lost':
            raise urllib.error.URLError(ConnectionResetError('lost here'))
        if answer == 'stopped':  # a Ctrl-C, and another as the first file of the staging folder is gone
            sys.setprofile(again)
            raise KeyboardInterrupt
        r = Response(served[name][::-1] if answer == 'other' else served[name])  # as many bytes, not the lock's
        r.url, r.broken = url, answer == 'broken'
        return r


urllib.request.build_opener = lambda *handlers: Opener()
time.sleep = lambda s: None  # the waits to try again
bundles = {k: ['plugin.bin'] for k in ('darwin', 'linux', 'windows')}
system = {'version': '0', 'license': 'x', 'system_bundles': {}, 'bundle_binaries': bundles}
wheel = 'pedalboard-0.0.0-py3-none-any.whl'
patches = {f'p{n:02}': dict(locked(f'p{n:02}.fxp', b'patch %02d' % n), patch=f'Leads/p{n:02}.fxp') for n in range(50)}
more = {f'c{n}': dict(locked(f'c{n}.fxp', b'of the catalog %d' % n), path=f'Pads/c{n}.fxp') for n in range(3)}
lists = {
    'runtime-lock.json': {
        'downloads': [dict(locked('bank.sf3', b'a bank'), id='soundfont', filename='bank.sf3', version='0', license='x')],
        'optional': {
            'surge_xt': system,
            'surge_xt_effects': system,
            'pedalboard': {'version': '0.0.0', 'license': 'x', 'wheels': {wheel: locked(wheel, b'a wheel')}},
        },
    },
    'surge-presets.json': {'source': {'commit': 'c' * 40, 'path': 'x'}, 'presets': patches},
    'surge-catalog.json': {'origin': {'commit': 'c' * 40, 'path': 'x'}, 'presets': more},
}
for folder in ('skill/scripts', 'skill/references', 'Surge XT.vst3', 'Surge XT Effects.vst3'):
    (work / folder).mkdir(parents=True)
for name, held in lists.items():
    (work / 'skill' / 'references' / name).write_text(json.dumps(held), encoding='utf-8')
for bundle in ('Surge XT.vst3', 'Surge XT Effects.vst3'):
    (work / bundle / 'plugin.bin').write_bytes(b'a plugin')
program = work / 'skill' / 'scripts' / 'bootstrap.py'
program.write_bytes((scripts / 'bootstrap.py').read_bytes())
given = ['--system', '--fluidsynth', sys.executable, '--ffmpeg', sys.executable]

if case == 'program':  # the default bank's download breaks at every try
    wrong['bank.sf3'] = 'broken'
    sys.argv = [str(program), '--runtime', str(work / 'rt'), '--config', str(work / 'config.json'), *given]
    runpy.run_path(str(program), run_name='__main__')
    raise SystemExit(0)

spec = importlib.util.spec_from_file_location('bootstrap', program)
setup = importlib.util.module_from_spec(spec)
sys.modules['bootstrap'] = setup
spec.loader.exec_module(setup)
setup.pip_missing, setup.wheel_tags = lambda: None, lambda: ['py3-none-any']  # (this Python may have no pip)
setup.system_tool = lambda name, path: {'path': str(path), 'sha256': '0' * 64, 'version': '0'}
setup.has_vorbis = lambda path: True
plain_run, plain_effects = subprocess.run, setup.surge_effects


def run(argv, **more):
    if 'pip' not in argv:
        return plain_run(argv, **more)
    fake_board(argv[argv.index('--target') + 1])
    return subprocess.CompletedProcess(argv, 0, '', '')


def broken_effects(*a):
    raise http.client.IncompleteRead(b'', 5)


subprocess.run = run
rows = {}
for name, runtime, answers, more_args in (
    ('wheel broken', 'a', {wheel: 'broken'}, []),
    ('effects broken', 'b', {}, []),
    ('three of the fifty', 'c', {'p07.fxp': 404, 'p20.fxp': 'other', 'p49.fxp': 404}, []),
    ('the three, offline', 'c', {}, ['--offline']),
    ('one damaged, offline', 'c', {}, ['--offline']),
    ('the three, again', 'c', {}, []),
    ('lost at the tenth', 'd', {'p10.fxp': 'lost'}, []),
    ('a server error at the tenth', 'e', {'p10.fxp': 503}, []),
    ('offline, no wheel', 'f', {wheel: 'lost'}, ['--offline']),
    ('stopped twice at the tenth', 'g', {'p10.fxp': 'stopped'}, []),
    ('the bank is another file', 'h', {'bank.sf3': 'other'}, []),
    ('the wheel is another file', 'i', {wheel: 'other'}, []),
):
    wrong.clear()
    wrong.update(answers)
    setup.surge_effects = broken_effects if name == 'effects broken' else plain_effects
    config = work / f'config_{len(rows)}.json'
    sys.argv = [str(program), '--runtime', str(work / runtime), '--config', str(config), *given, *more_args]
    sys.argv += ['--surge-vst3', str(work / 'Surge XT.vst3')]
    if name == 'offline, no wheel':  # the bank alone is in the cache, marked read-only
        (work / runtime / 'downloads').mkdir(parents=True)
        (work / runtime / 'downloads' / 'bank.sf3').write_bytes(served['bank.sf3'])
        (work / runtime / 'downloads' / 'bank.sf3').chmod(0o444)
    if (work / runtime / 'bank.sf3').is_file():  # installed before, as 0.17 left one from a read-only cache
        (work / runtime / 'bank.sf3').chmod(0o444)
    if name == 'one damaged, offline':  # the bank and one patch, each of its size and other bytes
        for at in ('bank.sf3', 'surge_patches/Leads/p31.fxp'):
            cached = work / runtime / 'downloads' / at
            cached.write_bytes(cached.read_bytes()[::-1])
    asked.clear()
    said = io.StringIO()
    stopped = False
    with contextlib.redirect_stdout(said):
        try:
            setup.main()
        except KeyboardInterrupt:
            stopped = True
        except ValueError as e:
            stopped = str(e)
        finally:
            sys.setprofile(None)
    kept = work / runtime / 'downloads' / 'surge_patches' / 'Leads'
    rows[name] = {
        'asked': list(asked),
        'said': [x for x in said.getvalue().splitlines() if x.startswith(('SKIPPED', 'VERIFIED surge'))],
        'config': None if stopped else sorted(json.loads(config.read_text(encoding='utf-8'))),
        'stopped': stopped,
        'aside': sorted(p.name.split('.replaced-')[0] for p in (work / runtime / 'downloads').rglob('*.replaced-*')),
        'kept': len(list(kept.glob('p*.fxp'))) if kept.is_dir() else 0,
        'installed': len(list((work / runtime / 'surge_patches').glob('Leads/p*.fxp'))),
        'staging': [p.name for p in (work / runtime).glob('.surge_patches*')],
        'bank': [bool(p.stat().st_mode & 0o200) for p in sorted((work / runtime).rglob('bank.sf3*'))],
    }
for p in work.rglob('bank.sf3'):  # (so that this folder can be removed)
    p.chmod(0o644)
print('RESULT ' + json.dumps(rows))
"""


def broken_setups(work):
    """What a setup does with a response that breaks, a patch refused and a connection lost, through its own handlers."""
    import subprocess

    def case(name):
        return subprocess.run(
            [sys.executable, '-B', '-X', 'utf8', '-c', SETUP_CASE, str(SCRIPTS), str(work / f'setup_{name}'), name],
            capture_output=True,
            text=True,
            encoding='utf-8',
            timeout=180,
            env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'},
        )

    # The program: a piece it cannot do without, its response broken at every try, ends it with one line and no
    # configuration (Python's HTTP library raises an error of its own kind there, which ended it with a traceback).
    r = case('program')
    lines = r.stderr.splitlines()
    assert r.returncode == 2 and len(lines) == 1 and lines[0].startswith('ERROR: IncompleteRead'), (
        r.returncode,
        lines[-5:],
    )
    assert not (work / 'setup_program' / 'config.json').exists() and r.stdout.count('retrying') == 3, r.stdout[-600:]
    r = case('surge')
    said = [x for x in r.stdout.splitlines() if x.startswith('RESULT ')]
    assert r.returncode == 0 and said, (r.returncode, r.stdout[-500:], r.stderr[-1500:])
    rows = json.loads(said[0][len('RESULT ') :])
    whole = ['ffmpeg', 'fluidsynth', 'pedalboard', 'soundfont', 'surge', 'surge_fx']
    without = ['ffmpeg', 'fluidsynth', 'soundfont']
    # nothing half made is left, by a Ctrl-C pressed again while the first one's folder is removed too: held until it is
    # gone (it left the folder in part)
    assert not any(row['staging'] for row in rows.values()), rows
    # a bank is put in place by its bytes, writable where the cached one is marked read-only: Windows removes and
    # replaces no read-only file, so a copy marked so stayed beside it.  One a setup of 0.17 left marked so gives way to
    # the next one's (every later setup stopped at it).  A download that is not the lock's file is not kept.
    for name, bank in (
        ('offline, no wheel', [True, False]),  # (installed, and the cache's own)
        ('the three, offline', [True, True]),
        ('the three, again', [True, True, True]),  # (and the damaged one set aside)
        ('the bank is another file', []),
    ):
        assert rows[name]['bank'] == bank, (name, rows[name])
    row = rows['the bank is another file']
    assert 'bank.sf3: the download does not match the lock' in row['stopped'] and row['config'] is None, row
    row = rows['the wheel is another file']
    assert (
        row['config'] == without and len(row['said']) == 1 and row['asked'][1:] == ['pedalboard-0.0.0-py3-none-any.whl']
    ), row
    assert row['said'][0].startswith('SKIPPED surge_xt | ') and 'does not match the lock' in row['said'][0], row
    row = rows['stopped twice at the tenth']
    assert row['config'] is None and row['kept'] == 10 and row['installed'] == 0, row
    # Surge XT: skipped with its reason, the configuration written without it, nothing after it fetched.
    row = rows['wheel broken']
    assert row['config'] == without and row['asked'][1:] == ['pedalboard-0.0.0-py3-none-any.whl'] * 4, row
    assert len(row['said']) == 1 and row['said'][0].startswith('SKIPPED surge_xt | IncompleteRead'), row
    # Surge XT Effects: Surge XT, its patches and the catalog stay.
    row = rows['effects broken']
    assert row['config'] == whole[:-1] and row['installed'] == 50, row
    assert [x.split(' |')[0] for x in row['said']] == [
        'SKIPPED surge_xt_effects',
        'VERIFIED surge_xt',
        'VERIFIED surge_catalog',
    ], row
    # The fifty: two the server refuses, the last of them all among them, and one that is not the lock's bytes hold up no
    # other; the install stops after the last, names the first and how many, and a second run fetches these alone.  (One
    # refusal left the ones after it to the next run, which stopped at the next.)
    row = rows['three of the fifty']
    assert row['config'] == without and row['installed'] == 0 and row['kept'] == 47, row
    assert row['asked'][2:] == [f'p{n:02}.fxp' for n in range(50)], row
    line = row['said'][0]
    assert len(row['said']) == 1 and line.startswith('SKIPPED surge_xt | 3 of its 50 patches') and 'p07' in line, row
    assert 'HTTP Error 404' in line and 'fetches only what its cache lacks' in line, row
    row = rows['the three, offline']  # the first of them, by the words of every download the cache lacks
    assert row['asked'] == [] and row['config'] == without and 'Offline cache missing' in row['said'][0], row
    assert row['said'][0].startswith('SKIPPED surge_xt | 3 of its 50 patches') and 'p07.fxp' in row['said'][0], row
    # Two files of the cache damaged meanwhile (a power cut as they were written): offline each is refused by its path;
    # else each is set aside and fetched again, as the bank downloads do (every later run stopped at them).
    row = rows['one damaged, offline']
    assert 'bank.sf3 does not match the lock' in row['stopped'] and row['asked'] == row['aside'] == [], row
    row = rows['the three, again']
    assert row['asked'][:5] == ['bank.sf3'] + [f'p{n:02}.fxp' for n in (7, 20, 31, 49)], row
    assert row['aside'] == ['bank.sf3', 'p31.fxp'] and row['config'] == whole and row['installed'] == 50, row
    assert sorted(row['asked'][5:]) == ['c0.fxp', 'c1.fxp', 'c2.fxp'], row  # the catalog's own, eight at a time
    # A connection lost, or a server that fails, its four tries spent, ends it at once: the next would wait as long.
    for name, words in (('lost at the tenth', 'lost here'), ('a server error at the tenth', 'HTTP Error 503')):
        row = rows[name]
        assert row['asked'][2:] == [f'p{n:02}.fxp' for n in range(10)] + ['p10.fxp'] * 4, (name, row)
        assert row['config'] == without and len(row['said']) == 1 and words in row['said'][0], (name, row)
    # Offline without the wheel: the words of every other download the cache lacks, and its path; that no wheel is
    # pinned is said only where the lock lists none for this Python.
    row = rows['offline, no wheel']
    assert row['asked'] == [] and row['config'] == without and len(row['said']) == 1, row
    assert row['said'][0].startswith('SKIPPED surge_xt | Offline cache missing') and '.whl' in row['said'][0], row
    return sorted(rows)


def short_downloads(S):
    work = S['work']
    import http.server, threading
    import fetch_soundbanks as fs

    body = b'x' * 1000

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == '/redirect':
                self.send_response(302)
                self.send_header('Location', 'https://example.invalid/bank.sf2')
                self.end_headers()
                return
            self.send_response(200)
            self.send_header('Content-Length', '1000')
            self.end_headers()
            self.wfile.write(body[:400] if self.path == '/short' else body)

        def log_message(self, *a):
            pass

    server = http.server.HTTPServer(('127.0.0.1', 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f'http://127.0.0.1:{server.server_port}'
    hosts = fs.HOSTS
    try:
        fs.HOSTS = hosts | {'127.0.0.1'}
        dest = work / 'dl.bin'
        # A redirect to a host off the list is refused before any request goes there.
        try:
            fs._fetch_once(base + '/redirect', dest, None, 10**6, None)
            raise AssertionError('followed a redirect off the list')
        except ValueError as e:
            assert 'not allowed' in str(e), e
        try:
            fs._fetch_once(base + '/short', dest, None, 10**6, None)
            raise AssertionError('kept a short download')
        except fs.Damaged:
            pass
        assert not dest.exists() and not dest.with_name('dl.bin.partial').exists()
        # The bootstrap's downloads too: one the server cuts short is a Short, tried again, and leaves nothing.
        import bootstrap

        bh = bootstrap.HOSTS
        bootstrap.HOSTS = bh + ('127.0.0.1',)
        try:
            try:
                bootstrap._download_once({'url': base + '/short', 'bytes': 1000, 'sha256': '0' * 64}, dest)
                raise AssertionError('kept a short download')
            except bootstrap.Short:
                pass
        finally:
            bootstrap.HOSTS = bh
        assert not dest.exists() and not list(work.glob('.dl.bin.*'))
        dest.write_bytes(b'damaged')
        fs.fetch = lambda url, d, size=None, max_bytes=0, tries=4, check=None: fs._fetch_once(
            base + '/ok', d, size, 10**6, check
        )
        fs.cached('https://example.invalid/ok', dest, False, 1000, lambda f: f.read_bytes() == body)
        assert dest.read_bytes() == body
    finally:
        fs.HOSTS = hosts
        server.shutdown()
        import importlib

        importlib.reload(fs)
    # A damaged cached wheel is set aside and the wheel fetched again from its locked address (the download itself is
    # stood in for here), and that is the file handed back.
    import bootstrap, hashlib

    # A stated wheel tag, not this Python's: the check is of the cache and the download, and runs on a Python without
    # pip too (it failed there on the empty ranking; a_python_without_pip_is_told_before_any_download).
    tag = 'cp313-cp313-win_amd64'
    good = b'pedalboard wheel'
    name = f'pedalboard-0.9.26-{tag}.whl'
    wc = work / 'wheel_cache'
    wc.mkdir(exist_ok=True)
    (wc / name).write_bytes(b'damaged')
    lock = {
        'optional': {
            'pedalboard': {
                'version': '0.9.26',
                'wheels': {
                    name: {
                        'url': 'https://files.pythonhosted.org/x/' + name,
                        'bytes': len(good),
                        'sha256': hashlib.sha256(good).hexdigest(),
                    }
                },
            }
        }
    }
    real, real_tags = bootstrap._download_once, bootstrap.wheel_tags

    def fake(item, dest):
        assert item['url'].endswith(name)
        dest.write_bytes(good)

    try:
        bootstrap._download_once = fake
        bootstrap.wheel_tags = lambda: [tag]
        path, meta = bootstrap.pedalboard_wheel(lock, wc, False)
    finally:
        bootstrap._download_once = real
        bootstrap.wheel_tags = real_tags
    assert (
        path == wc / name
        and path.read_bytes() == good
        and file_hash(path) == meta['sha256']
        and len(list(wc.glob(name + '.replaced-*'))) == 1
    )
    # bootstrap.download tries a server error, a download cut short and a timeout again, after 3, 6 and 12 s, as
    # fetch_soundbanks.fetch does, and nothing else: one HTTP 504 from GitHub's servers stopped a whole install,
    # without saying which download (found by CI).
    import types, urllib.error

    item = {'url': 'https://github.com/x/y.zip', 'bytes': len(good), 'sha256': hashlib.sha256(good).hexdigest()}
    status = lambda code: urllib.error.HTTPError(item['url'], code, 'x', {}, None)

    def failing(errors):
        left = list(errors)

        def once(item, dest):
            if left:
                raise left.pop(0)
            dest.write_bytes(good)

        return once

    waits = []
    real_once = bootstrap._download_once
    try:
        bootstrap.time = types.SimpleNamespace(sleep=waits.append)
        for errors, ok, paused in (
            ((status(504), bootstrap.Short('cut'), TimeoutError('slow')), True, [3, 6, 12]),
            ((status(404),), False, []),
            ((ValueError('the download does not match the lock'),), False, []),
            ((status(503),) * 4, False, [3, 6, 12]),
            ((status(429),), True, [3]),
            ((FileExistsError(17, 'taken meanwhile'),), False, []),
        ):
            waits.clear()
            dest = work / 'retried.bin'
            bootstrap._download_once = failing(errors)
            if dest.exists():
                dest.unlink()
            try:
                bootstrap.download(item, dest, False)
                assert ok and dest.read_bytes() == good, errors
            except (OSError, ValueError):
                assert not ok, errors
            assert waits == paused, (errors, waits)
    finally:
        bootstrap.time = time
        bootstrap._download_once = real_once
    return {
        'short_read': 'tried again, never cached',
        'damaged_cache': 'downloaded again',
        'damaged_wheel': 'replaced',
        'bootstrap_retries': 'server errors, short reads and timeouts, after 3, 6 and 12 s',
        'setups': broken_setups(work),
    }


def bootstrap_receipts_set_aside_what_it_did_not_write(S):
    # The dependency receipts take their place as an installed file does: a dependency_receipts.json bootstrap did
    # not write, or one edited since, is set aside under a new name and kept; bootstrap's own is replaced.
    # (an unrelated file there was written over.)
    rejects, work = S['rejects'], S['work']
    import bootstrap, contextlib, io

    rt = work / 'receipts_runtime'
    rt.mkdir()
    (rt / 'dependency_receipts.json').write_text('{"mine": true}', encoding='utf-8')
    said = io.StringIO()
    aside = lambda: sorted(x for x in rt.iterdir() if '.replaced-' in x.name)
    with contextlib.redirect_stdout(said):
        bootstrap.save_receipts(rt, [{'id': 'a'}])
    assert (
        len(aside()) == 1
        and json.loads(aside()[0].read_text(encoding='utf-8')) == {'mine': True}
        and 'SET ASIDE' in said.getvalue()
    ), said.getvalue()
    assert json.loads((rt / 'dependency_receipts.json').read_text(encoding='utf-8')) == [{'id': 'a'}]
    with contextlib.redirect_stdout(said):
        bootstrap.save_receipts(rt, [{'id': 'b'}])
    assert len(aside()) == 1 and json.loads((rt / 'dependency_receipts.json').read_text(encoding='utf-8')) == [
        {'id': 'b'}
    ]
    # The edit is a second later, as a person's is: on Windows the receipts written are 29 bytes with their CRLF, as
    # long as this text, and the edit keeps the file, so within one tick of the file clock (15.6 ms on a CI runner)
    # nothing told it from the setup's own write, and none was set aside.
    edited = rt / 'dependency_receipts.json'
    edited.write_text('[{"id": "b", "edited": true}]', encoding='utf-8')
    s = edited.stat()
    os.utime(edited, ns=(s.st_atime_ns, s.st_mtime_ns + 1_000_000_000))
    with contextlib.redirect_stdout(said):
        bootstrap.save_receipts(rt, [{'id': 'c'}])
    assert len(aside()) == 2 and json.loads((rt / 'dependency_receipts.json').read_text(encoding='utf-8')) == [
        {'id': 'c'}
    ]
    assert not [x for x in rt.iterdir() if x.name.startswith('.')], sorted(x.name for x in rt.iterdir())
    # A file, folder or link set aside never takes a name another setup took since the look (the look is made to see
    # the name free once): os.replace put it over the file set aside first, the only copy.  And a second setup
    # into a runtime another is installing in is refused, and may run once that has ended.
    import subprocess, sys
    from musiclib import files as fz

    set_aside = {}
    for kind in ('file', 'folder', 'link'):
        base = work / f'aside_{kind}'
        base.mkdir()
        dest = base / 'bank.sf2'
        first = base / 'bank.sf2.replaced-STAMP'
        first.write_bytes(b'set aside first')
        if kind == 'folder':
            dest.mkdir()
            (dest / 'in.txt').write_bytes(b'second')
        elif kind == 'file':
            dest.write_bytes(b'second')
        else:
            try:
                os.symlink(base / 'nowhere', dest)
            except (OSError, NotImplementedError):
                continue
        look, stamp, lied = fz.occupied, fz.time.strftime, []

        def once(path, first=first, lied=lied, look=look):
            if Path(path) == first and not lied:
                lied.append(1)
                return False
            return look(path)

        fz.occupied, fz.time.strftime = once, (lambda *a: 'STAMP')
        try:
            moved = fz.aside(dest)
        finally:
            fz.occupied, fz.time.strftime = look, stamp
        assert (
            lied
            and first.read_bytes() == b'set aside first'
            and moved.name == 'bank.sf2.replaced-STAMP-1'
            and not fz.occupied(dest)
        ), (kind, sorted(x.name for x in base.iterdir()))
        assert (
            (moved / 'in.txt').read_bytes() == b'second'
            if kind == 'folder'
            else os.path.islink(moved)
            if kind == 'link'
            else moved.read_bytes() == b'second'
        ), kind
        set_aside[kind] = True
    code = (
        'import sys;sys.path.insert(0,sys.argv[1]);from musiclib import files\n'
        'try:\n with files.installing(sys.argv[2]):print("held")\nexcept ValueError as e:print("refused",e)'
    )
    other = lambda: (
        subprocess.run([sys.executable, '-c', code, str(SCRIPTS), str(rt)], capture_output=True, text=True).stdout
    )
    with fz.installing(rt) as held_runtime:
        assert held_runtime and 'another setup' in other()
    assert other().startswith('held') and not (rt / 'work.lock').exists()
    # Where the lock cannot be taken (here a file of the user's under its name) the setup is told so, to say it,
    # and the file stays as it is.
    (rt / 'work.lock').write_text('mine', encoding='utf-8')
    with fz.installing(rt) as held_runtime:
        assert held_runtime is False
    assert (rt / 'work.lock').read_text(encoding='utf-8') == 'mine'
    # The configuration's path is checked before the install and again when it is written: files.json is refused,
    # and a path the install put a bank at meanwhile keeps the bank (it was written over with the configuration).
    from musiclib import files as fs

    assert rejects(lambda: fs.check_config_path(rt / 'files.json', '--config'))
    bank = rt / 'demo.sf2'
    fs.check_config_path(bank, '--config')
    bank.write_bytes(b'RIFF a bank')
    assert rejects(lambda: fs.save_config(bank, {'a': 1}, '--config')) and bank.read_bytes() == b'RIFF a bank'
    fs.save_config(rt / 'config.json', {'a': 1}, '--config')
    assert json.loads((rt / 'config.json').read_text(encoding='utf-8')) == {'a': 1}
    return {
        'set_aside': len(aside()),
        'own_replaced': True,
        'config_never_over_an_installed_file': True,
        'aside_never_over_another': sorted(set_aside),
        'second_setup_refused': True,
    }


def delete_sources_takes_only_the_installers_files(S):
    # --delete-sources removes a download or a sample only while it is the installer's own (its locked size and
    # hash, or the git blob hash of the tree listing); a changed archive and a file put among the samples stay.
    work = S['work']
    import contextlib, hashlib, io
    import fetch_soundbanks as fb

    rt = work / 'delete_sources' / 'runtime'
    cache = rt / 'cache'
    sources = rt / 'sources'
    cache.mkdir(parents=True)
    sources.mkdir()
    good, bad = cache / 'good.zip', cache / 'bad.zip'
    good.write_bytes(b'archive')
    bad.write_bytes(b'changed!')
    # the downloads of this bank's other builds stay and are named; a file of another name is nobody's here
    earlier = [cache / 'samples-b1.sf2.xz', cache / 'samples-b1-lite.sf3']
    for f in (*earlier, cache / 'notes.txt', cache / 'resamples-b1.sf2.xz'):
        f.write_bytes(b'x')
    commit = 'c' * 40
    folder = sources / f'samples-{commit[:12]}'
    (folder / 'wav').mkdir(parents=True)
    (folder / 'wav' / 'a.wav').write_bytes(b'note a')
    (folder / 'wav' / 'mine.wav').write_bytes(b'user')
    blob = lambda b: hashlib.sha1(b'blob %d\0' % len(b) + b).hexdigest()
    listed = [('wav/a.wav', blob(b'note a'), 6), ('wav/mine.wav', blob(b'theirs'), 6)]
    save_json(
        sources / f'someone_samples_{commit}_tree.json',
        {'sha': commit, 'tree': [{'path': q, 'type': 'blob', 'sha': h, 'size': n} for q, h, n in listed]},
    )
    lock = {
        'archives': [
            {
                'name': 'good',
                'url': 'https://example.org/good.zip',
                'sha256': hashlib.sha256(b'archive').hexdigest(),
                'bytes': 7,
            },
            {
                'name': 'bad',
                'url': 'https://example.org/bad.zip',
                'sha256': hashlib.sha256(b'original').hexdigest(),
                'bytes': 8,
            },
        ],
        'builds': [
            {
                'name': 'samples',
                'kind': 'git',
                'repository': 'someone/samples',
                'commit': commit,
                'paths': ['wav/'],
                'samples': 2,
                'samples_sha256': fb.sample_digest(listed),
            }
        ],
    }
    said = io.StringIO()
    with contextlib.redirect_stdout(said):
        fb.delete_sources(lock, None, rt, cache)
    assert (
        not good.exists()
        and bad.is_file()
        and not (folder / 'wav' / 'a.wav').exists()
        and (folder / 'wav' / 'mine.wav').is_file()
    ), said.getvalue()

    # the paths whose reason says so (a path may hold any words itself)
    def of_other_builds(text):
        told = [line.split(' | ') for line in text.splitlines() if line.startswith('Kept ')]
        return [t[0].removeprefix('Kept ') for t in told if t[-1].startswith("by its name another build's")]

    assert sum(line.startswith('Kept ') for line in said.getvalue().splitlines()) == 4, said.getvalue()
    assert of_other_builds(said.getvalue()) == [str(f) for f in sorted(earlier)], said.getvalue()
    # none is named where no build was asked for, nor a folder of such a name, nor a number in other digits
    (cache / 'samples-b7.sf2.xz').mkdir()
    (cache / '-b8.sf2.xz').write_bytes(b'no bank of the lock')
    (cache / 'samples-b\uff16.sf2.xz').write_bytes(b'a digit no build has')
    for only, names in (({'good'}, []), (None, [str(f) for f in sorted(earlier)])):
        again = io.StringIO()
        with contextlib.redirect_stdout(again):
            fb.delete_sources(lock, only, rt, cache)
        assert of_other_builds(again.getvalue()) == names, again.getvalue()
    assert all(f.is_file() for f in earlier) and (cache / 'samples-b7.sf2.xz').is_dir(), said.getvalue()
    return {'deleted': 2, 'kept': 4}


def pedalboard_checked_against_its_record(S):
    # pedalboard runs Surge in this process's Python, so it must be the files pip installed: each file the RECORD
    # lists with its SHA-256 and size, no code file it does not list, and the RECORD bootstrap saw.
    work = S['work']
    import hashlib
    from musiclib import surge

    lib = work / 'board_cases' / 'pylib'
    record = fake_board(lib, {'pedalboard/__init__.py': b'x = 1\n', 'pedalboard/core.py': b'y = 2\n'})
    assert surge.board_intact(lib, hashlib.sha256(record.read_bytes()).hexdigest())
    surge.VERIFIED_BOARD.clear()
    assert not surge.board_intact(lib, '0' * 64)
    (lib / 'pedalboard' / 'core.py').write_bytes(b'y = 3\n')
    surge.VERIFIED_BOARD.clear()
    assert not surge.board_intact(lib)
    (lib / 'pedalboard' / 'core.py').write_bytes(b'y = 2\n')
    (lib / 'pedalboard' / 'extra.py').write_bytes(b'z = 1\n')
    surge.VERIFIED_BOARD.clear()
    assert not surge.board_intact(lib)
    (lib / 'pedalboard' / 'extra.py').unlink()
    surge.VERIFIED_BOARD.clear()
    assert surge.board_intact(lib)
    return {'changed_added_and_other_record_refused': True}


def source_listing_must_name_the_pinned_samples(S):
    # A source build takes from its listing only the samples the lock pins (each path with its blob hash and size):
    # a listing that adds a path running out of the sample folder, or changes a size, is refused before anything is
    # fetched, and the files are fetched no larger than their pinned size.
    rejects = S['rejects']
    import fetch_soundbanks as fb

    listing = {
        'sha': 'c' * 40,
        'tree': [
            {'path': 'wav/a.wav', 'type': 'blob', 'sha': '1' * 40, 'size': 10},
            {'path': 'wav/b.wav', 'type': 'blob', 'sha': '2' * 40, 'size': 20},
            {'path': 'docs/readme.txt', 'type': 'blob', 'sha': '3' * 40, 'size': 5},
        ],
    }
    item = {
        'name': 'demo',
        'paths': ['wav/'],
        'samples': 2,
        'samples_sha256': fb.sample_digest([('wav/a.wav', '1' * 40, 10), ('wav/b.wav', '2' * 40, 20)]),
    }
    assert fb.pinned_samples(item, listing) == [('wav/a.wav', '1' * 40, 10), ('wav/b.wav', '2' * 40, 20)]
    out = copy.deepcopy(listing)
    out['tree'].append({'path': 'wav/../../../scripts/soundbank.py', 'type': 'blob', 'sha': '4' * 40, 'size': 9})
    grown = copy.deepcopy(listing)
    grown['tree'][0]['size'] = 10**9
    cut = copy.deepcopy(listing)
    cut['truncated'] = True
    for bad in (out, grown, cut):
        rejects(lambda bad=bad: fb.pinned_samples(item, bad))
    assert (
        not fb.safe_member('wav/../x')
        and not fb.safe_member('C:/x.sf2')
        and not fb.safe_member('wav/a\0.wav')
        and fb.safe_member('wav/a b.wav')
    )
    # Samples in a copy of the repository the user has (--vsco-source) are copied from there, by their bytes alone (one
    # marked read-only could not be removed on Windows), and a copy that cannot take its place leaves nothing.
    import hashlib

    work, blob = S['work'] / 'own_copy', b'RIFF a sample'
    (work / 'theirs' / 'wav').mkdir(parents=True)
    (work / 'theirs' / 'wav' / 'a.wav').write_bytes(blob)
    (work / 'theirs' / 'wav' / 'a.wav').chmod(0o444)
    sha = hashlib.sha1(b'blob %d\0' % len(blob) + blob).hexdigest()
    held = {'sha': 'c' * 40, 'tree': [{'path': 'wav/a.wav', 'type': 'blob', 'sha': sha, 'size': len(blob)}]}
    held['tree'].append({'path': 'wav/b.wav', 'type': 'blob', 'sha': '2' * 40, 'size': 20})
    pinned = [('wav/a.wav', sha, len(blob)), ('wav/b.wav', '2' * 40, 20)]
    item |= {'repository': 'their/VSCO-2-CE', 'commit': 'c' * 40, 'version': 'build b1', 'output_sha256': '0' * 64}
    item['samples_sha256'] = fb.sample_digest(pinned)
    real_replace = fb.files.replace

    def refused(src, dst):
        raise OSError('not now (a stand-in)')

    try:
        for name, replace, words in (('whole', real_replace, 'Offline cache missing'), ('refused', refused, 'not now')):
            runtime = work / name
            (runtime / 'sources').mkdir(parents=True)
            (runtime / 'sources' / f'their_VSCO-2-CE_{"c" * 40}_tree.json').write_text(
                json.dumps(held), encoding='utf-8'
            )
            fb.files.replace = replace
            try:
                fb.install_build(item, runtime, work / 'theirs', True)
                raise AssertionError(name)
            except (OSError, ValueError) as e:  # (the second sample is nowhere)
                assert words in str(e), (name, e)
            got = [p for p in (runtime / 'sources').rglob('*') if p.is_file() and p.suffix != '.json']
            assert [(p.name, bool(p.stat().st_mode & 0o200)) for p in got] == [('a.wav', True)] * (name == 'whole'), got
    finally:
        fb.files.replace = real_replace
        (work / 'theirs' / 'wav' / 'a.wav').chmod(0o644)
    lock = json.loads((SCRIPTS.parent / 'references' / 'soundbank-lock.json').read_text(encoding='utf-8'))
    assert all(
        len(b.get('samples_sha256', '')) == 64 and b['samples'] > 0 for b in lock['builds'] if b.get('kind') != 'split'
    )
    return {'refused': 3}


def pedalboard_wheel_fetched_by_its_lock(S):
    # The wheel is the lock's best one for this Python by pip's own tag ranking, taken from the cache while its
    # bytes match the lock, else fetched from its locked address (bootstrap.download: at most its locked size,
    # hashed as it arrives); offline with nothing cached it is named as any download the cache lacks is (0.17 said that
    # no wheel is pinned for this Python).  A damaged copy is named offline too and left where it is; with a network it
    # is set aside and fetched again.
    work = S['work']
    import contextlib, hashlib, importlib.util, io
    import bootstrap

    # Where pip is here, its ranking must be readable (a pip whose tags moved would make the setup skip Surge XT).  The
    # choice itself is tried on a stated ranking, so that the check runs on a Python without pip too, whose setup is
    # told so instead (a_python_without_pip_is_told_before_any_download).
    here = bootstrap.wheel_tags()
    if importlib.util.find_spec('pip') is not None:
        assert here, 'pip is here but ranks no wheel tags'
    tags = ['cp313-cp313-win_amd64', 'cp313-abi3-win_amd64', 'py3-none-any']
    name = f'pedalboard-0.0.0-{tags[0]}.whl'
    data = b'not a real wheel'
    lock = {
        'optional': {
            'pedalboard': {
                'version': '0.0.0',
                'wheels': {
                    name: {
                        'url': 'https://files.pythonhosted.org/x/' + name,
                        'sha256': hashlib.sha256(data).hexdigest(),
                        'bytes': len(data),
                    },
                    'pedalboard-0.0.0-py3-none-any.whl': {
                        'url': 'https://files.pythonhosted.org/x/any.whl',
                        'sha256': '0' * 64,
                        'bytes': 1,
                    },
                    'pedalboard-0.0.0-cp27-cp27m-win32.whl': {
                        'url': 'https://files.pythonhosted.org/x/old.whl',
                        'sha256': '0' * 64,
                        'bytes': 1,
                    },
                },
            }
        }
    }
    cache = work / 'wheel_cache_lock'
    cache.mkdir()
    real_tags = bootstrap.wheel_tags

    def lacking(words):
        try:
            found = bootstrap.pedalboard_wheel(lock, cache, offline=True)
        except ValueError as e:
            assert str(e) == words.format(cache / name), e
        else:
            raise AssertionError(found)

    bootstrap.wheel_tags = lambda: list(tags)
    real_once = bootstrap._download_once
    try:
        lacking('Offline cache missing {}')
        # the best-ranked wheel is taken, not the one that also fits further down (py3-none-any)
        (cache / name).write_bytes(data)
        found, w = bootstrap.pedalboard_wheel(lock, cache, offline=True)
        assert found == cache / name and w['bytes'] == len(data)
        (cache / name).write_bytes(b'damaged')
        lacking('Offline, and the cached {} does not match the lock')
        assert [f.read_bytes() for f in cache.iterdir()] == [b'damaged']
        bootstrap._download_once = lambda item, archive: archive.write_bytes(data)
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            found, w = bootstrap.pedalboard_wheel(lock, cache, offline=False)
        assert found.read_bytes() == data and 'set aside' in said.getvalue()
        assert [f.read_bytes() for f in cache.glob(name + '.replaced-*')] == [b'damaged']
        # none that this Python can install: there is none to name
        bootstrap.wheel_tags = lambda: ['cp399-cp399-win_amd64']
        assert bootstrap.pedalboard_wheel(lock, cache, offline=True) == (None, None)
    finally:
        bootstrap.wheel_tags, bootstrap._download_once = real_tags, real_once
    return {'tag': here[0] if here else tags[0]}


def a_python_without_pip_is_told_before_any_download(S):
    # 0.15 (a user's report against 0.12.1 to 0.14.0): pip installs the pedalboard wheel and ranks its tags, so a Python
    # without it (a Debian or Ubuntu system python3, a virtual environment made without pip) is told so before any
    # download, with what to do, and the setup skips Surge XT without fetching its archive.  Before, the archive came
    # first and the line blamed the platform ("no pinned wheel for this Python and platform").  A Python started with -S
    # has no site-packages, so no pip: the setup runs there with its downloads and system tools stood in for.
    work = S['work']
    import importlib.util, subprocess
    import bootstrap

    probe = (
        'import argparse,contextlib,io,json,sys\n'
        'sys.dont_write_bytecode=True;sys.path.insert(0,sys.argv[1])\n'
        'from pathlib import Path\n'
        'import bootstrap\n'
        'calls=[]\n'
        'class Stop(Exception):pass\n'
        'def download(item,dest,offline):\n'
        "    calls.append(item['url']);raise Stop()\n"
        'bootstrap.download=download\n'
        "bootstrap.system_tool=lambda name,given:{'path':name,'version':'0','sha256':'0'*64}\n"
        'args=argparse.Namespace(no_surge=False,no_surge_catalog=False,archive_cache=None,offline=False,surge_vst3=None,fluidsynth=None,ffmpeg=None)\n'
        'runtime=Path(sys.argv[2]);runtime.mkdir(parents=True,exist_ok=True)\n'
        'setup=io.StringIO()\n'
        'with contextlib.redirect_stdout(setup):\n'
        '    try:bootstrap._install(args,True,runtime)\n'
        '    except Stop:pass\n'
        'before=len(calls);surge=io.StringIO();config={}\n'
        "lock=json.loads((Path(sys.argv[1]).parent/'references'/'runtime-lock.json').read_text(encoding='utf-8'))\n"
        "with contextlib.redirect_stdout(surge):bootstrap._install_surge(lock,runtime,runtime/'downloads',args,True,config)\n"
        "print(json.dumps({'missing':bootstrap.pip_missing(),'setup':setup.getvalue(),'surge':surge.getvalue(),'before':before,'after':len(calls),'config':sorted(config)}))\n"
    )
    done = subprocess.run(
        [sys.executable, '-I', '-S', '-B', '-X', 'utf8', '-c', probe, str(SCRIPTS), str(work / 'nopip_runtime')],
        capture_output=True,
        text=True,
        encoding='utf-8',
        timeout=120,
    )
    assert done.returncode == 0, done.stderr[-2000:]
    got = json.loads(done.stdout.strip().splitlines()[-1])
    missing = got['missing']
    assert (
        missing
        and 'has no pip' in missing
        and 'python -m venv' in missing
        and 'ensurepip' in missing
        and 'python3-pip' in missing
    ), missing
    lines = got['setup'].splitlines()
    assert lines and lines[0].startswith('NOTE pedalboard | ') and missing in lines[0], lines[:3]  # said first
    # the first download (the sound bank) came after the note and stopped the run here
    assert got['before'] == 1, got['before']
    assert got['surge'].startswith('SKIPPED surge_xt | ') and missing in got['surge'], got['surge']
    # no Surge XT archive, nothing of it configured
    assert got['after'] == got['before'] and got['config'] == [], (got['after'], got['config'])
    # Where pip is here, the setup says nothing of it.
    if importlib.util.find_spec('pip') is not None:
        assert bootstrap.pip_missing() is None, bootstrap.pip_missing()
    return {
        'without_pip': 'told first, before any download',
        'surge_archive': 'not fetched',
        'configured': 'nothing of Surge XT',
    }


def the_selfcheck_keeps_its_temporary_files_and_bytecode_in_its_work_folder(S):
    # Everything a selfcheck writes belongs in --work.  Before, its temporary files went to the system's temporary
    # folder and the programs it started compiled their bytecode beside the installed scripts.  This process and a
    # program it starts must both take their temporary folder and their bytecode folder inside the work folder.
    work = S['work']
    import subprocess, tempfile

    top = Path(work).resolve()
    inside = lambda p: bool(p) and top in Path(p).resolve().parents  # noqa: E731
    assert sys.dont_write_bytecode and inside(tempfile.gettempdir()), (
        sys.dont_write_bytecode,
        tempfile.gettempdir(),
    )
    for name in ('TMPDIR', 'TMP', 'TEMP', 'PYTHONPYCACHEPREFIX'):
        assert inside(os.environ.get(name)), (name, os.environ.get(name))
    probe = 'import json,sys,tempfile;sys.path.insert(0,sys.argv[1]);import musiclib.homepath;print(json.dumps([tempfile.gettempdir(),sys.pycache_prefix,musiclib.homepath.__spec__.cached]))'
    done = subprocess.run([sys.executable, '-c', probe, str(SCRIPTS)], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr[-800:]
    temp, prefix, cached = json.loads(done.stdout.strip().splitlines()[-1])
    # The place the program keeps the bytecode of one of the skill's modules, not whether the file is there: a program
    # told to write none (PYTHONDONTWRITEBYTECODE in the caller's environment) writes none anywhere, and neither does
    # one whose place lies past 260 characters on a Windows without long paths (a deep --work with a deep skill folder),
    # where Python leaves the bytecode unwritten and compiles again.
    assert inside(temp) and inside(prefix) and inside(cached), (temp, prefix, cached)
    return {'temporary': "the work folder's tmp", 'bytecode': "the work folder's pycache"}


def surge_xt_effects_come_from_the_pinned_archive(S):
    # Surge XT Effects (mix.surge_fx): the lock names, for each pinned Surge XT build, the effects bundle in the
    # same archive and its binary's own hash (a record of its own beside surge_xt's, never a list in one field); setup
    # extracts that bundle alone into a folder of its own and checks the binary, refuses one whose hash differs, and
    # beside a Surge XT given with --surge-vst3 takes a Surge XT Effects.vst3 there, or none.
    work = S['work']
    import hashlib
    import bootstrap

    lock = json.loads((SCRIPTS.parent / 'references' / 'runtime-lock.json').read_text(encoding='utf-8'))['optional']
    fx, synth = lock['surge_xt_effects'], lock['surge_xt']
    for key in ('windows-x86_64', 'linux-x86_64', 'macos-universal'):
        part = fx[key]
        assert (
            key in synth
            and part['extract'] == 'Surge XT Effects.vst3/'
            and part['executable'].startswith(part['extract'])
        )
        assert (
            len(part['executable_sha256']) == 64
            and part['executable_sha256'] != synth[key]['executable_sha256']
            and 'filename' not in part
        )
    assert (
        set(fx['system_bundles']) == set(fx['bundle_binaries']) == {'darwin', 'linux', 'windows'}
        and fx['version'] == synth['version']
    )
    key = surge_platform()  # None where no build is pinned (Linux on ARM): then only the bundle beside a given one
    inner = 'Surge XT Effects.vst3/Contents/x86_64-win/Surge XT Effects.vst3'
    binary = b'effects plugin'

    def archive(name, members):
        path = work / 'fx_cache' / name
        path.parent.mkdir(exist_ok=True)
        with zipfile.ZipFile(path, 'w') as z:
            for member, data in members.items():
                z.writestr(member, data)
        return path

    made = archive(
        'fx.zip',
        {
            'Surge XT.vst3/Contents/x86_64-win/Surge XT.vst3': b'synth',
            inner: binary,
            'Surge XT Effects.exe': b'standalone',
        },
    )
    fake = {
        'surge_xt': {
            key: {
                'filename': 'fx.zip',
                'bytes': made.stat().st_size,
                'sha256': file_hash(made),
                'url': 'https://github.com/x/fx.zip',
            }
        },
        'surge_xt_effects': {
            'version': '1.3.4',
            key: {
                'extract': 'Surge XT Effects.vst3/',
                'executable': inner,
                'executable_sha256': hashlib.sha256(binary).hexdigest(),
            },
            'system_bundles': {},
            'bundle_binaries': {},
        },
    }
    runtime = work / 'fx_runtime'
    runtime.mkdir()
    if key is not None:
        plugin, found, source = bootstrap.surge_effects(
            {'optional': fake}, runtime, work / 'fx_cache', argparse.Namespace(surge_vst3=None)
        )
        assert (
            found == runtime / 'surge_xt_effects' / inner
            and found.read_bytes() == binary
            and source == 'https://github.com/x/fx.zip'
        )
        assert plugin == (found if key == 'windows-x86_64' else runtime / 'surge_xt_effects' / 'Surge XT Effects.vst3')
        kept = sorted(
            p.relative_to(runtime / 'surge_xt_effects').as_posix()
            for p in (runtime / 'surge_xt_effects').rglob('*')
            if p.is_file()
        )
        # the bundle alone, with the record of what setup installed there
        assert sorted(kept) == sorted([inner, 'files.json']), kept
        wrong = copy.deepcopy(fake)
        wrong['surge_xt_effects'][key]['executable_sha256'] = '0' * 64
        try:
            bootstrap.surge_effects(
                {'optional': wrong},
                work / 'fx_runtime_wrong',
                work / 'fx_cache',
                argparse.Namespace(surge_vst3=None),
            )
            raise AssertionError('a changed binary was taken')
        except ValueError as e:
            assert 'Executable integrity failed: surge_xt_effects' in str(e), str(e)
    given = work / 'fx_given'
    (given / 'Surge XT.vst3').mkdir(parents=True)
    lone = {
        'optional': {
            **fake,
            'surge_xt_effects': {
                **fake['surge_xt_effects'],
                'bundle_binaries': {
                    'darwin': ['Contents/MacOS/Surge XT Effects'],
                    'linux': ['Contents/x86_64-linux/Surge XT Effects.so'],
                    'windows': ['Contents/x86_64-win/Surge XT Effects.vst3'],
                },
            },
        }
    }
    assert bootstrap.surge_effects(
        lone, runtime, work / 'fx_cache', argparse.Namespace(surge_vst3=given / 'Surge XT.vst3')
    ) == (None, None, None)
    kind = 'darwin' if sys.platform == 'darwin' else 'windows' if os.name == 'nt' else 'linux'
    beside = given / 'Surge XT Effects.vst3' / lone['optional']['surge_xt_effects']['bundle_binaries'][kind][0]
    beside.parent.mkdir(parents=True)
    beside.write_bytes(binary)
    plugin, found, source = bootstrap.surge_effects(
        lone, runtime, work / 'fx_cache', argparse.Namespace(surge_vst3=given / 'Surge XT.vst3')
    )
    assert (
        found == beside.resolve()
        and plugin == (given / 'Surge XT Effects.vst3').resolve()
        and 'not provenance' in source
    )
    return {'platforms': 3, 'pinned_here': key, 'refused_changed': key is not None, 'beside_given': True}


def _keys_and_ends_fluidsynth_is_not_safe_with(w, bankcheck):
    """The three that FluidSynth 2.6.4 answers (GHSA-3h4j-9xqh-rhp2, GHSA-98rq-5q6c-cvfm, GHSA-pxcf-p2rm-2g6g) and one of 2.6.3
    (GHSA-g4r7-g73m-843m): banks of one sample and one zone, a value changed in each, and beside each the value that plays."""
    import struct
    import numpy as np
    from musiclib import sf2

    tone = np.sin(np.arange(4800) * 0.06) * 0.5

    def made(
        label,
        gens=None,
        shared=None,
        mods=(),
        preset=(),
        more=(),
        two=False,
        head=None,
        major=2,
        put=None,
        moved=False,
        dmod=None,
        empty=False,
        after=(),
    ):
        p = w / f'{label}.sf2'
        zones = [{'gens': {54: 1, **(gens or {})}, 'sample': 0}, *more]
        bare = [{'name': 'bare', 'zones': [{'gens': {54: 1}, 'sample': 0}]}] if two else []
        sf2.write(
            p,
            'one',
            [{'name': 'tone', 'data': tone, 'rate': 48000, 'root': 69, 'loop': (0, 4800)}],
            [{'name': 'tone', 'global': shared or {}, 'mods': list(mods), 'zones': zones}, *bare],
            [{'name': 'one', 'bank': 0, 'program': 0, 'mods': list(preset), 'zones': [{'gens': {}, 'instrument': 0}]}],
        )
        raw = bytearray(p.read_bytes())
        struct.pack_into('<H', raw, raw.index(b'ifil') + 8, major)
        at = raw.index(b'shdr') + 8
        names = ('name', 'start', 'end', 'loop', 'loop_end', 'rate', 'root', 'correction', 'link', 'kind')
        fields = {**dict(zip(names, sf2.SHDR.unpack_from(raw, at))), **(head or {})}
        raw[at : at + sf2.SHDR.size] = sf2.SHDR.pack(*fields.values())
        for row, generator in (put or {}).items():
            struct.pack_into('<HH', raw, raw.index(b'igen') + 8 + 4 * row, *generator)
        if moved:  # the one zone's generators begin at 1, and the table has no terminal record
            zone = raw.index(b'ibag') + 8
            assert struct.unpack_from('<4H', raw, zone) == (0, 0, 2, 0) and raw[zone + 8 :].startswith(b'imod')
            struct.pack_into('<4H', raw, zone, 1, 0, 3, 0)
        if dmod is not None:  # its default modulators, in the list FluidSynth reads
            end = 20 + struct.unpack_from('<I', raw, 16)[0]
            raw[end:end] = b'DMOD' + struct.pack('<I', len(dmod)) + dmod
            struct.pack_into('<I', raw, 16, end - 12 + len(dmod))
        for table in (b'pmod', b'imod') if empty else ():  # no terminal record in either, which FluidSynth takes too
            at, whole = raw.index(table), raw.index(b'pdta') - 4
            assert struct.unpack_from('<I', raw, at + 4)[0] == 10
            struct.pack_into('<I', raw, at + 4, 0)
            del raw[at + 8 : at + 18]
            struct.pack_into('<I', raw, whole, struct.unpack_from('<I', raw, whole)[0] - 10)
        for kind, name, data in after:  # another list, after the ones FluidSynth reads
            raw += b'LIST' + struct.pack('<I', 12 + len(data)) + kind + name + struct.pack('<I', len(data)) + data
        struct.pack_into('<I', raw, 4, len(raw) - 8)
        p.write_bytes(raw)
        return p

    def said(path, version):
        try:
            bankcheck.refuse_unsafe(path, {'version': version})
        except ValueError as e:
            assert str(e).startswith(str(path)), e
            why = str(e)[len(str(path)) :]  # after the path, which may hold a bracket of its own
            return why.partition('(')[2][:9] or why

    words = 4800 + 46  # the sound and the zeros the writer puts after it
    old, new = ('FluidSynth runtime version 2.3.4', '2.5.9'), ('2.6.4', 'FluidSynth runtime version 2.10.0', '3.0.0')
    either = ('2.6.0', 'FluidSynth runtime version 2.6.1', '2.6.2', None, 'a build of my own')
    ends, ogg = 'GHSA-3h4j', 'GHSA-98rq'
    # refused by the version: what the message names, and the versions that are not safe with it
    keys, loops = ('GHSA-pxcf', (*either, '2.6.3')), ('GHSA-g4r7', (*old, *either))
    wider = (b'sdta', b'smpl', bytes(2 * words + 200))
    moves, turns, writes = (sf2.MOD.pack(2, dest, 10, 0, 0) + bytes(10) for dest in (46, 50, 63))
    for label, given, broken, *by in (
        ('as it is written', {}, None),
        # a sample's end: one word past the sound is read past the buffer, and further past FluidSynth leaves it out
        ('an end at the last word', {'head': {'end': words}}, None),
        ('an end one word past', {'head': {'end': words + 1}}, ends),
        ('an end two words past', {'head': {'end': words + 2}}, None),
        ('an end past the first sound', {'head': {'end': words + 1}, 'after': [wider]}, ends),
        ('an end past another sound', {'head': {'end': words}, 'after': [(b'sdta', b'smpl', bytes(20))]}, None),
        # a compressed sample: only a bank whose first INFO says version 3 has one
        ('compressed in version 2', {'head': {'kind': 0x11}}, ogg),
        ('compressed in version 3', {'head': {'kind': 0x11}, 'major': 3}, None),
        # there its end counts bytes, so one word past the sound is an end like any other
        ('compressed in version 3 to a later byte', {'head': {'kind': 0x11, 'end': words + 1}, 'major': 3}, None),
        ('compressed in version 4', {'head': {'kind': 0x14}, 'major': 4}, ogg),
        # on either side of a stereo pair as well
        ('compressed, a right side, in version 3', {'head': {'kind': 0x12}, 'major': 3}, None),
        ('compressed, a left side, in version 3', {'head': {'kind': 0x14}, 'major': 3}, None),
        ('compressed, a right side, in version 2', {'head': {'kind': 0x12}}, ogg),
        (
            'compressed and called 3 later',
            {'head': {'kind': 0x11}, 'after': [(b'INFO', b'ifil', bytes((3, 0, 1, 0)))]},
            ogg,
        ),
        (
            'compressed and called 2 later',
            {'head': {'kind': 0x11}, 'major': 3, 'after': [(b'INFO', b'ifil', bytes((2, 0, 1, 0)))]},
            None,
        ),
        # a root key past 127: the sample's own (255 is the format's for a sound without a pitch) or the zone's
        ('a root key of 127', {'head': {'root': 127}}, None),
        ('a root key of 128', {'head': {'root': 128}}, None, keys),
        ('a sound without a pitch', {'head': {'root': 255}}, None, keys),
        ('its root key in the zone', {'head': {'root': 255}, 'gens': {58: 60}}, None),
        ('its root key in the global zone', {'head': {'root': 255}, 'shared': {58: 60}}, None),
        (
            'its root key after the sample',
            {'head': {'root': 255}, 'gens': {58: 60}, 'put': {1: (53, 0), 2: (58, 60)}},
            None,
            keys,
        ),
        ('its root key taken back', {'head': {'root': 255}, 'gens': {58: -1}, 'shared': {58: 60}}, None, keys),
        (
            'one instrument with it and one without',
            {'head': {'root': 255}, 'shared': {58: 60}, 'two': True},
            None,
            keys,
        ),
        (
            'a root key in a later zone without a sound',
            {'more': [{'gens': {58: 200}}, {'gens': {54: 1}, 'sample': 0}]},
            None,
        ),
        ('a sound the bank does not have', {'head': {'root': 255}, 'put': {1: (53, 5)}}, None),
        ('a zone root key of -2', {'gens': {58: -2}}, None),
        ('a zone root key of 127', {'gens': {58: 127}}, None),
        ('a zone root key of 128', {'gens': {58: 128}}, None, keys),
        ('a zone root key of 32767', {'gens': {58: 32767}}, None, keys),
        ('a global root key of 128', {'shared': {58: 128}}, None, keys),
        # a key number: the zone's, or moved by a modulator, which can pass 127
        ('a key number of 127', {'gens': {46: 127}}, None),
        ('a key number of 128', {'gens': {46: 128}}, None, keys),
        ('a global key number of 128', {'shared': {46: 128}}, None, keys),
        ('no key number', {'gens': {46: -1}, 'shared': {46: 128}}, None),
        ('a key number of -2', {'gens': {46: -2}}, None),
        ('a modulator on the key number', {'mods': [(2, 46, 10, 0, 0)]}, None, keys),
        ('a modulator on the velocity', {'mods': [(2, 47, 10, 0, 0)]}, None),
        ("a preset's modulator on the key number", {'preset': [(2, 46, 10, 0, 0)]}, None, keys),
        ('a default modulator on the key number', {'dmod': moves}, None, keys),
        # a modulator on a loop's start or end; the sound's own start and end are held to it by every version
        *((f'a modulator on generator {g}', {'mods': [(0x81, g, 10, 0, 0)]}, None, loops) for g in (2, 3, 45, 50)),
        *((f'a modulator on generator {g}', {'mods': [(0x81, g, 10, 0, 0)]}, None) for g in (0, 1, 4, 12)),
        ("a preset's modulator on a loop", {'preset': [(0x81, 3, 10, 0, 0)]}, None, loops),
        ('a default modulator on a loop', {'dmod': turns}, None, loops),
        ('a default modulator on a loop in a later list', {'after': [(b'INFO', b'DMOD', turns)]}, None),
        ('modulators on both', {'mods': [(2, 46, 10, 0, 0), (0x81, 3, 10, 0, 0)]}, None, keys, loops),
        ('a loop moved and no pitch', {'mods': [(0x81, 3, 10, 0, 0)], 'head': {'root': 255}}, None, loops, keys),
        # FluidSynth 2.5.0 to 2.5.5 counts from a table without a record to 2 ** 32 (CVE-2026-61720); later ones do not load it
        ('default modulators, the terminal record alone', {'dmod': bytes(10)}, None),
        ('default modulators without a record', {'dmod': b''}, ": bad b'DMOD' table size"),
        ('the other modulators without one', {'empty': True}, None),
        # in a list FluidSynth does not read, as a later one: a destination past its generators is refused there too
        ('a default modulator in a later list', {'after': [(b'INFO', b'DMOD', moves)]}, None),
        ('a modulator in a later list', {'after': [(b'pdta', b'imod', moves)]}, None),
        ('a destination past the generators there', {'after': [(b'INFO', b'DMOD', writes)]}, 'CVE-2026-'),
        # a zone's generators are the next ones, as many as its indices say, wherever these begin
        (
            'a root key before the first index',
            {'moved': True, 'put': {0: (58, 200), 1: (53, 0), 2: (54, 1)}},
            None,
            keys,
        ),
        (
            'a root key after the sample, at the first index',
            {'moved': True, 'put': {0: (53, 0), 1: (58, 200), 2: (53, 0)}},
            None,
        ),
    ):
        path = made(label, **given)
        got = {v: said(path, v) for v in (*old, *either, '2.6.3', *new)}
        assert got == {v: broken or next((what for what, which in by if v in which), None) for v in got}, (label, got)


def _a_version_not_recorded_is_asked(w, bankcheck):
    """Where the configuration records no version (`configure` writes none), the program says it: asked only for a bank that
    meets such a rule, and only where the file is the one its hash names.  What says none is taken for one that is not safe."""
    from musiclib import audio

    pitchless, plain = w / 'a sound without a pitch.sf2', w / 'as it is written.sf2'
    looped = w / 'a default modulator on a loop.sf2'
    program = w / 'fluidsynth of my own'
    program.write_bytes(b'a program')
    entry = {'path': str(program), 'sha256': file_hash(program)}
    calls, before = [], audio.run

    def says(answer):
        def run(argv, _, __, timeout=audio.RUN_SECONDS):
            calls.append(argv)
            assert timeout == audio.RUN_SECONDS, 'on a busy computer an answer took over half a minute'
            if isinstance(answer, Exception):
                raise answer
            return answer

        audio.run = run

    def refused(bank, given):
        calls.clear()
        try:
            bankcheck.refuse_unsafe(bank, given)
        except ValueError as e:
            return str(e)

    line, more = 'FluidSynth runtime version ', '\nCopyright (C) 2000-2026\n\nFluidSynth executable version 2.6.4\n'
    try:
        for answer, named in (
            (line + '2.6.4' + more, None),
            ('socket(): Operation not permitted\n' + line + '2.3.4' + more, None),
            (line + '2.6.2' + more, "the configuration's is 2.6.2"),  # the library it runs, not the program around it
            ('pipewire 2.6.4: no such device' + more, "the configuration's is of a version it does not say"),
            # what another program prints before it, whatever it says
            ('pipewire 1.6.4: no such device\n' + line + '2.6.2' + more, "the configuration's is 2.6.2"),
            ('another runtime version 2.6.4\n' + line + '2.6.3' + more, "the configuration's is 2.6.3"),
            ('made for ' + line + '2.6.4\n' + line + '2.6.3' + more, "the configuration's is 2.6.3"),
            (line + '2.6.10' + more, None),
            (RuntimeError('it failed'), 'a version it does not say'),
            (OSError('no program'), 'a version it does not say'),
            (TimeoutError('no answer'), 'a version it does not say'),
        ):
            says(answer)
            for record in (
                *(None, '', 'fluidsynth: warning: no network', 'pipewire 1.6.4: no such device', '2.6'),
                *('another runtime version 2.6.4', 'made for ' + line + '2.6.4', '2.6.4: no such device'),
            ):
                given = entry if record is None else {**entry, 'version': record}
                got = refused(pitchless, given)
                assert (named in (got or '')) if named else got is None, (answer, record, got)
                assert calls == [[str(program), '--version']], (record, calls)
        for answer, named in ((line + '2.3.4' + more, "the configuration's is 2.3.4"), (line + '2.6.3' + more, None)):
            says(answer)
            got = refused(looped, entry)
            assert (named in (got or '')) if named else got is None, (answer, got)
            assert calls == [[str(program), '--version']], calls
        says(line + '2.6.4' + more)
        assert refused(plain, entry) is None and not calls, 'asked for a bank that every version plays'
        for record in ('2.6.1', line + '2.6.1', line + '2.6.1 (my own build)'):
            got = refused(pitchless, {**entry, 'version': record})
            assert "the configuration's is 2.6.1" in (got or '') and not calls, ('asked in spite of the record', record)
        changed = refused(pitchless, {**entry, 'sha256': '0' * 64})
        assert 'hash mismatch' in changed and not calls, changed
        for given in (None, {}, {'path': 5}, 'fluidsynth'):
            assert 'a version it does not say' in refused(pitchless, given) and not calls, given
    finally:
        audio.run = before


def a_bank_fluidsynth_is_not_safe_with_is_refused(S):
    # a modulator's destination past FluidSynth's 63 generators writes outside a voice in
    # FluidSynth up to 2.6.2 (CVE-2026-111123; the setup's is newer, and a system's may be older), so no route hands such a
    # bank to it: add-soundfont, configure, doctor, and a render or audition, whatever the configuration says.  61 and
    # 62 are FluidSynth's own and play.  So for the three that 2.6.4 answers and a loop that a modulator moves, the last two
    # by the version the configuration records.
    rejects, work, xf_bank = S['rejects'], S['work'], S['xf_bank']
    import struct, subprocess, sys
    from concurrent.futures import ThreadPoolExecutor
    from make_example import example
    from musiclib import bankcheck
    from musiclib.render import module_closure, SYNTHESIS
    from musiclib.sf2 import PDTA

    assert 'bankcheck.py' not in module_closure(SYNTHESIS), (
        'the check must not change what a cached synthesis depends on'
    )
    here = SCRIPTS
    w = work / 'unsafe_bank'
    w.mkdir()
    bank = xf_bank()
    whole = bank.read_bytes()

    def table(name):
        """Where the bank's table `name` starts, walked as the file is laid out."""
        with open(bank, 'rb') as f:
            from musiclib.sf2 import _chunks

            for cid, off, size in _chunks(f, 12, len(whole)):
                f.seek(off)
                if cid == b'LIST' and f.read(4) == b'pdta':
                    return next(t for sub, t, _ in _chunks(f, off + 4, off + size) if sub == name)

    def crafted(name, dest, label=None):
        raw = bytearray(whole)
        struct.pack_into('<H', raw, table(name) + 2, dest)
        out = w / (label or f'{name.decode()}_{dest}.sf2')
        out.write_bytes(raw)
        return out

    bankcheck.refuse_unsafe(bank)
    for name in (b'pmod', b'imod'):
        for dest in (0, 60, 61, 62):
            bankcheck.refuse_unsafe(crafted(name, dest))
        for dest in (63, 64, 255, 256, 319, 0x8000, 0xFFFF):
            rejects(lambda: bankcheck.refuse_unsafe(crafted(name, dest)))
    # A chunk of odd size, padded as RIFF pads it: a walk that pads reads the tables after it, and FluidSynth's, which does not, reads others.
    with open(bank, 'rb') as f:
        from musiclib.sf2 import _chunks

        at = next(
            off - 8
            for cid, off, _ in _chunks(f, 12, len(whole))
            if cid == b'LIST' and (f.seek(off), f.read(4))[1] == b'pdta'
        )
    odd = bytearray(whole[:at] + b'JUNK' + struct.pack('<I', 1) + b'x' + b'\0' + whole[at:])
    struct.pack_into('<I', odd, 4, len(odd) - 8)
    (w / 'odd.sf2').write_bytes(odd)
    rejects(lambda: bankcheck.refuse_unsafe(w / 'odd.sf2'))
    # A file that does not hold what its RIFF header says, the preset tables past the end it declares among them: FluidSynth compares the two in 32 bits.
    past = bytearray(whole)
    struct.pack_into('<I', past, 4, at - 8)
    for name, raw in (('longer', whole + bytes(2)), ('shorter', whole[:-2]), ('tables_past_its_end', past)):
        (w / f'{name}.sf2').write_bytes(raw)
        rejects(lambda: bankcheck.refuse_unsafe(w / f'{name}.sf2'))
    # Default modulators (INFO/DMOD): FluidSynth reads them through the same importer, so the same bound holds, and sound ones pass.
    with open(bank, 'rb') as f:
        info, info_size = next(
            (off, size)
            for cid, off, size in _chunks(f, 12, len(whole))
            if cid == b'LIST' and (f.seek(off), f.read(4))[1] == b'INFO'
        )

    def with_dmod(dest):
        body = struct.pack('<HHhHH', 2, dest, 10, 0, 0) + bytes(10)
        sub = b'DMOD' + struct.pack('<I', len(body)) + body
        raw = bytearray(whole[: info + info_size] + sub + whole[info + info_size :])
        struct.pack_into('<I', raw, info - 4, info_size + len(sub))
        struct.pack_into('<I', raw, 4, len(raw) - 8)
        out = w / f'dmod_{dest}.sf2'
        out.write_bytes(raw)
        return out

    for dest in (0, 62):
        bankcheck.refuse_unsafe(with_dmod(dest))
    for dest in (63, 255, 256, 0xFFFF):
        rejects(lambda: bankcheck.refuse_unsafe(with_dmod(dest)))
    # The first pdta list begins with the nine tables in FluidSynth's order: its count of the bytes left is 32 bits, so a table of over 2 GiB can stand past the
    # end of a list and FluidSynth reads on into it.  Here, at a small size, the same layout: the tables outside an empty list, a clean list after them.
    size = struct.unpack_from('<I', whole, at + 4)[0]
    tail = at + 8 + size
    inner = whole[at + 12 : tail]

    def rebuilt(name, data):
        raw = bytearray(whole[:at] + data + whole[tail:])
        struct.pack_into('<I', raw, 4, len(raw) - 8)
        (w / name).write_bytes(raw)
        return w / name

    swapped = bytearray(whole)
    swapped[table(b'pbag') - 8 : table(b'pbag') - 4] = b'pgen'
    swapped[table(b'pgen') - 8 : table(b'pgen') - 4] = b'pbag'
    (w / 'order.sf2').write_bytes(swapped)
    rejects(lambda: bankcheck.refuse_unsafe(w / 'order.sf2'))
    outside = bytearray(inner)
    struct.pack_into('<H', outside, table(b'pmod') - (at + 12) + 2, 200)
    rejects(
        lambda: bankcheck.refuse_unsafe(
            rebuilt('past_the_list.sf2', b'LIST' + struct.pack('<I', 4) + b'pdta' + bytes(outside) + whole[at:tail])
        )
    )
    # what FluidSynth never reads plays: more after the nine tables, and a second list
    extra = b'JUNK' + struct.pack('<I', 2) + b'ab'
    bankcheck.refuse_unsafe(
        rebuilt('more_in_the_list.sf2', b'LIST' + struct.pack('<I', size + len(extra)) + whole[at + 8 : tail] + extra)
    )
    bankcheck.refuse_unsafe(rebuilt('second_list.sf2', whole[at:tail] + b'LIST' + struct.pack('<I', 4) + b'pdta'))
    # a table's size that is no whole number of records, the nine tables still in their order
    for name in bankcheck.ORDER:
        t = table(name)
        n = struct.unpack_from('<I', whole, t - 4)[0]
        body = bytearray(whole[at : t + n] + bytes(2) + whole[t + n : tail])
        struct.pack_into('<I', body, 4, size + 2)
        struct.pack_into('<I', body, t - 4 - at, n + 2)
        try:
            bankcheck.refuse_unsafe(rebuilt('not_whole.sf2', bytes(body)))
            raise AssertionError('a table of no whole number of records passed')
        except ValueError as e:
            assert 'table size' in str(e), e
    # more records than any bank holds, refused before the table is read (the modulators' tables are held apart, and here
    # they are the shorter ones); and tables that do not hold together
    held = {n: struct.unpack_from('<I', whole, table(n) - 4)[0] // PDTA[n].size for n in bankcheck.ORDER}
    most, bankcheck.MAX_RECORDS = bankcheck.MAX_RECORDS, max(held[b'pmod'], held[b'imod'])
    assert max(held.values()) > bankcheck.MAX_RECORDS, held
    try:
        bankcheck.refuse_unsafe(bank)
        raise AssertionError('a table of too many records passed')
    except ValueError as e:
        assert 'table size' in str(e), e
    finally:
        bankcheck.MAX_RECORDS = most
    back = bytearray(whole)
    struct.pack_into('<H', back, table(b'ibag'), 0xFFFF)
    (w / 'backwards.sf2').write_bytes(back)
    try:
        bankcheck.refuse_unsafe(w / 'backwards.sf2')
        raise AssertionError('zones that go backwards passed')
    except ValueError as e:
        assert 'defective' in str(e) and str(w / 'backwards.sf2') in str(e), e
    _keys_and_ends_fluidsynth_is_not_safe_with(w, bankcheck)
    _a_version_not_recorded_is_asked(w, bankcheck)
    unsafe = crafted(b'imod', 63, 'unsafe.sf2')
    tools = lambda **more: {
        k: {'path': str(w / n), 'sha256': file_hash(w / n), **(more if k == 'fluidsynth' else {})}
        for k, n in (('fluidsynth', 'fs.exe'), ('ffmpeg', 'ff.exe'))
    }
    for n in ('fs.exe', 'ff.exe'):
        (w / n).write_bytes(n.encode())
    run = lambda *a: subprocess.run(
        [sys.executable, '-X', 'utf8', str(here / 'studio.py'), *map(str, a)],
        capture_output=True,
        text=True,
        encoding='utf-8',
    )
    clean_cfg = w / 'clean.json'
    save_json(clean_cfg, {**tools(), 'soundfont': {'path': str(bank), 'sha256': file_hash(bank)}})
    said = run(
        'add-soundfont',
        '--config',
        clean_cfg,
        '--name',
        'unsafe',
        '--path',
        unsafe,
        '--license',
        'x',
        '--source',
        'x',
        '--version',
        '1',
        '--output',
        w / 'added.json',
    )
    assert said.returncode == 2 and 'CVE-2026-111123' in said.stderr and not (w / 'added.json').exists(), said.stderr[
        -300:
    ]
    said = run(
        'configure',
        '--fluidsynth',
        w / 'fs.exe',
        '--ffmpeg',
        w / 'ff.exe',
        '--soundfont',
        unsafe,
        '--output',
        w / 'configured.json',
    )
    assert said.returncode == 2 and 'CVE-2026-111123' in said.stderr and not (w / 'configured.json').exists(), (
        said.stderr[-300:]
    )
    # A configuration written by hand: doctor names the bank; a render and an audition stop before any program runs (fs.exe is no program).
    entry = {'path': str(unsafe), 'sha256': file_hash(unsafe)}
    save_json(w / 'as_default.json', {**tools(), 'soundfont': entry})
    save_json(
        w / 'as_named.json',
        {**tools(), 'soundfont': {'path': str(bank), 'sha256': file_hash(bank)}, 'soundfonts': {'unsafe': entry}},
    )
    for cfg in ('as_default.json', 'as_named.json'):
        said = run('doctor', '--config', w / cfg)
        assert said.returncode == 2 and 'CVE-2026-111123' in said.stderr, said.stderr[-300:]
    q = example()
    sampled = next(t for t in q['tracks'] if t['engine'] == 'soundfont' and t['notes'])
    save_json(w / 'plays_default.json', q)
    said = run('render', w / 'plays_default.json', '--output', w / 'r_default', '--config', w / 'as_default.json')
    assert said.returncode == 2 and 'CVE-2026-111123' in said.stderr, said.stderr[-300:]
    q = example()
    next(t for t in q['tracks'] if t['id'] == sampled['id'])['soundfont'] = 'unsafe'
    save_json(w / 'plays_named.json', q)
    said = run('render', w / 'plays_named.json', '--output', w / 'r_named', '--config', w / 'as_named.json')
    assert said.returncode == 2 and 'CVE-2026-111123' in said.stderr, said.stderr[-300:]
    said = run(
        'audition',
        w / 'plays_default.json',
        '--track',
        sampled['id'],
        '--sounds',
        'soundfont:unsafe:0:0',
        '--bars',
        '1-2',
        '--output',
        w / 'aud',
        '--config',
        w / 'as_named.json',
    )
    assert said.returncode == 2 and 'CVE-2026-111123' in said.stderr and not list((w / 'aud').glob('[0-9]*')), (
        said.stderr[-300:]
    )
    # A sound without a pitch is refused by the FluidSynth the configuration names: every route hands on its entry, and with
    # 2.6.4, recorded or asked of the program, none of them stops at the bank.
    pitchless = {'path': str(w / 'a sound without a pitch.sf2'), 'sha256': file_hash(w / 'a sound without a pitch.sf2')}
    clean = {'path': str(bank), 'sha256': file_hash(bank)}
    answers = w / ('answers.cmd' if os.name == 'nt' else 'answers')
    answers.write_text(
        '@echo FluidSynth runtime version 2.6.4\r\n'
        if os.name == 'nt'
        else '#!/bin/sh\necho FluidSynth runtime version 2.6.4\n',
        encoding='ascii',
        newline='',
    )
    answers.chmod(0o755)

    def routes(version):
        given = tools(version=version) if version in ('2.6.3', '2.6.4') else tools()
        if version == 'asked':
            given['fluidsynth'] = {'path': str(answers), 'sha256': file_hash(answers)}
        name = lambda kind: w / f'pitchless_{version}_{kind}.json'
        save_json(name('default'), {**given, 'soundfont': pitchless})
        save_json(name('named'), {**given, 'soundfont': clean, 'soundfonts': {'unsafe': pitchless}})
        save_json(name('clean'), {**given, 'soundfont': clean})
        at = ('--output', w / f'pitchless_{version}_r1', '--config')
        return [
            (
                'add-soundfont',
                '--config',
                name('clean'),
                '--name',
                'sound',
                '--path',
                pitchless['path'],
                '--license',
                'x',
            )
            + ('--source', 'x', '--version', '1', '--output', name('added')),
            ('doctor', '--config', name('named')),
            (
                'render',
                w / 'plays_default.json',
                '--output',
                w / f'pitchless_{version}_r0',
                '--config',
                name('default'),
            ),
            ('audition', w / 'plays_default.json', '--track', sampled['id'], '--sounds', 'soundfont:unsafe:0:0')
            + ('--bars', '1-2', *at, name('named')),
        ]

    given = [(v, c) for v in ('2.6.3', '2.6.4', 'asked', 'silent') for c in routes(v)]
    for version, program in (('asked', answers), ('silent', w / 'fs.exe')):
        own = ('configure', '--fluidsynth', program, '--ffmpeg', w / 'ff.exe', '--soundfont', pitchless['path'])
        given.append((version, (*own, '--output', w / f'pitchless_{version}_own.json')))
    names = {'2.6.3': "the configuration's is 2.6.3", 'silent': "the configuration's is of a version it does not say"}
    way_out = 'Moving to another FluidSynth'
    # past the bank a command goes on: to the presets this small bank does not have, and in doctor to the programs
    further = {'doctor': 'NumPy', 'render': 'would play another', 'audition': 'would play another'}
    assert f'\n## {way_out}\n' in (here.parent / 'references/setup.md').read_text(encoding='utf-8')
    with ThreadPoolExecutor(4) as pool:
        for (version, command), said in zip(given, pool.map(lambda x: run(*x[1]), given)):
            stopped = 'GHSA-pxcf-p2rm-2g6g' in said.stderr
            assert stopped == (version in names), (version, command[0], said.stderr[-300:])
            assert not stopped or (said.returncode == 2 and names[version] in said.stderr and way_out in said.stderr), (
                said.stderr[-400:]
            )
            assert stopped or further.get(command[0], '') in said.stdout + said.stderr, (version, command[0], said)
    for version, kind in (('2.6.4', 'added'), ('asked', 'added'), ('asked', 'own')):
        assert (w / f'pitchless_{version}_{kind}.json').is_file(), (version, kind)
    for version, kind in (('2.6.3', 'added'), ('silent', 'added'), ('silent', 'own')):
        assert not (w / f'pitchless_{version}_{kind}.json').exists(), (version, kind)
    # what doctor asks the two programs may take as long as their other runs
    import argparse, contextlib, io
    import studio
    from musiclib import audio

    waits, before = [], audio.run
    audio.run = lambda _, __, label, timeout=audio.RUN_SECONDS: waits.append((label, timeout)) or 'a version'
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.suppress(OSError):  # after them it starts ff.exe
            studio.cmd_doctor(argparse.Namespace(config=str(clean_cfg), banks=False))
    finally:
        audio.run = before
    assert waits == [('fluidsynth', audio.RUN_SECONDS), ('ffmpeg', audio.RUN_SECONDS)], waits
    # doctor prints the line of a program's version that names it: in a sandbox without sockets a warning came first

    warned = 'socket(): Operation not permitted\nFluidSynth runtime version 2.4.3\nCopyright (C) 2000-2024'
    assert studio.version_line('fluidsynth', warned) == 'FluidSynth runtime version 2.4.3'
    own = 'fluidsynth: warning: No networking stack found\nFluidSynth runtime version 2.4.3\nCopyright (C) 2000-2024'
    assert studio.version_line('fluidsynth', own) == 'FluidSynth runtime version 2.4.3'
    assert studio.version_line('ffmpeg', 'ffmpeg version 7.1 Copyright (c) 2000-2024\nbuilt with gcc') == (
        'ffmpeg version 7.1 Copyright (c) 2000-2024'
    )
    assert studio.version_line('fluidsynth', 'one\ntwo') == 'one' and studio.version_line('ffmpeg', '') == ''
    assert studio.version_line('fluidsynth', 'one\nfluidsynth: no version here') == 'fluidsynth: no version here'
    # and doctor prints it: the command whole, in a process of its own, the two programs answering as given (FluidSynth
    # its own warning first) on a configuration of a safe bank
    save_json(w / 'safe.json', {**tools(), 'soundfont': {'path': str(bank), 'sha256': file_hash(bank)}})
    child = '\n'.join(
        [
            'import runpy, sys',
            f'sys.path.insert(0, {str(here)!r})',
            'from musiclib import audio, loop',
            f'answers = {{"fluidsynth": {own!r}, "ffmpeg": "ffmpeg version 7.1 Copyright (c) 2000-2024"}}',
            'audio.run = lambda argv, folder, label, *a, **k: answers[label]',
            'loop.has_vorbis = lambda cfg: True',
            f'sys.argv = ["studio.py", "doctor", "--config", {str(w / "safe.json")!r}]',
            f'runpy.run_path({str(here / "studio.py")!r}, run_name="__main__")',
        ]
    )
    said = subprocess.run(
        [sys.executable, '-X', 'utf8', '-c', child], capture_output=True, text=True, encoding='utf-8', errors='replace'
    )
    printed = said.stdout.splitlines()
    assert (
        said.returncode == 0
        and 'FluidSynth runtime version 2.4.3' in printed
        and 'ffmpeg version 7.1 Copyright (c) 2000-2024' in printed
        and not [x for x in printed if 'warning' in x.lower()]
    ), said.stdout[-600:] + said.stderr[-600:]
    return {'destinations_refused': 14, 'routes': 6}


def doctor_reads_the_other_banks_whole_when_asked(S):
    # doctor reads the programs and the default bank whole. Of each other bank it reads the tables, says that it did no
    # more, and --banks reads them all: a render checks each bank it plays (named_bank_verified_at_first_use).
    work, xf_bank = S['work'], S['xf_bank']
    import contextlib, io
    import studio
    from musiclib import loop

    w = work / 'doctor_banks'
    w.mkdir()
    whole = xf_bank().read_bytes()
    at = whole.index(b'smpl') + 8  # the first byte of its sound: no table holds it
    for n in ('fs.exe', 'ff.exe', 'main.sf2', 'one.sf2', 'two.sf2'):
        (w / n).write_bytes(whole if n.endswith('sf2') else n.encode())
    entry = lambda n: {'path': str(w / n), 'sha256': file_hash(w / n)}
    cfg = {'fluidsynth': entry('fs.exe'), 'ffmpeg': entry('ff.exe'), 'soundfont': entry('main.sf2')}
    save_json(w / 'alone.json', cfg)
    save_json(w / 'three.json', {**cfg, 'soundfonts': {'one': entry('one.sf2'), 'two': entry('two.sf2')}})

    def says(config, *more):
        """doctor's last line, or what stopped it."""
        out, args = io.StringIO(), studio.build_parser().parse_args(['doctor', '--config', str(w / config), *more])
        try:
            with contextlib.redirect_stdout(out):
                studio.cmd_doctor(args)
        except ValueError as e:
            return str(e)
        return out.getvalue().splitlines()[-1]

    before = audio.run, loop.has_vorbis
    audio.run, loop.has_vorbis = (lambda _, __, label, *a, **k: 'a version'), (lambda c: True)
    try:
        read = 'PASS: paths and pinned checksums verified; no malware scan implied'
        assert says('alone.json') == says('alone.json', '--banks') == says('three.json', '--banks') == read
        left = says('three.json')
        assert left.startswith('PASS') and 'default (2) are there, not read whole' in left and '--banks' in left, left
        for name, banks_alone in (('two.sf2', True), ('main.sf2', False), ('ff.exe', False)):
            held = bytearray((w / name).read_bytes())
            place = at if name.endswith('sf2') else 0
            held[place] ^= 1
            kept = (w / name).read_bytes()
            (w / name).write_bytes(held)
            assert 'hash mismatch' in says('three.json', '--banks'), name
            assert (says('three.json') == left) is banks_alone, (name, says('three.json'))
            assert banks_alone or 'hash mismatch' in says('three.json'), name
            (w / name).write_bytes(kept)
        # its tables are read all the same, and a bank that is gone is gone
        (w / 'two.sf2').write_bytes(whole + b'xx')
        assert 'RIFF header' in says('three.json'), says('three.json')
        (w / 'two.sf2').unlink()
        assert 'Missing dependency: soundfonts.two' in says('three.json'), says('three.json')
    finally:
        audio.run, loop.has_vorbis = before
    return {'banks': 3, 'changed': 3}


def lite_banks_install_only_by_their_locked_hash(S):
    rejects, work = S['rejects'], S['work']
    import fetch_soundbanks as fs

    hashlib = __import__('hashlib')
    # a lite asset (the SF3 itself) takes its place beside the builds only with its locked size and SHA-256,
    # never half-written; a lite edition in place is found by its hash (a later run fetches and makes nothing); an archive
    # bank's lite edition lies beside its member; --delete-sources counts a downloaded lite asset as the installer's
    data = b'SF3 ' + bytes(range(256)) * 512
    assets = work / 'lite_assets'
    assets.mkdir(exist_ok=True)
    (assets / 'demo_bank-b3-lite.sf3').write_bytes(data)
    item = {
        'name': 'demo_bank',
        'version': 'build b3',
        'license': 'CC0 1.0',
        'repository': 'x/y',
        'commit': 'c' * 40,
        'paths': [],
    }
    lite = {
        'file': 'demo_bank-b3-lite.sf3',
        'bytes': len(data),
        'sha256': hashlib.sha256(data).hexdigest(),
        'from_sha256': '1' * 64,
    }
    runtime = work / 'lite_runtime'
    out = fs.install_lite_asset(item, lite, '', runtime, work, True, assets)
    assert (
        out == runtime / 'build' / 'demo_bank-b3-lite.sf3'
        and out.read_bytes() == data
        and fs.have_lite(out, lite) == out
    )
    for wrong in ({**lite, 'sha256': '0' * 64}, {**lite, 'bytes': len(data) - 1}):
        rejects(lambda: fs.install_lite_asset(item, wrong, '', work / 'lite_runtime_wrong', work, True, assets))
    assert not (work / 'lite_runtime_wrong' / 'build').exists(), list((work / 'lite_runtime_wrong' / 'build').iterdir())
    font = fs.lite_font(item, out, lite, 6, 'here')
    assert (
        font['sha256'] == lite['sha256']
        and font['tier'] == 'lite'
        and 'quality 6' in font['version']
        and font['path'] == str(out)
    )
    assert (
        fs.lite_path({'name': 'fsbs_clean', 'member': 'FSBS-EGuitar Clean Br.sf2'}, runtime, True)
        == runtime / 'fsbs_clean' / 'FSBS-EGuitar Clean Br-lite.sf3'
    )
    lock = {'archives': [], 'builds': [item], 'prebuilt': {'lite': {'builds': {'demo_bank': lite}}}}
    archives, _ = fs.source_files(lock, None, runtime, assets)
    assert any(path == assets / lite['file'] and check(path) for path, check in archives), archives
    # fetch_soundbanks._install on fixture banks, offline, its FFmpeg's libvorbis
    # decoder stated and the conversion replaced by one that writes the locked lite bytes
    import types, io, contextlib, lzma
    from musiclib import sf2

    sha = lambda b: hashlib.sha256(b).hexdigest()
    full = b'full bank ' + bytes(range(256)) * 64
    small = b'lite bank ' + bytes(range(256)) * 16
    packed = lzma.compress(full)
    given = work / 'b013d_assets'
    given.mkdir(exist_ok=True)
    (given / 'demo-b1.sf2.xz').write_bytes(packed)
    (given / 'demo-b1-lite.sf3').write_bytes(small)
    nolite = work / 'b013d_assets_nolite'
    nolite.mkdir(exist_ok=True)
    (nolite / 'demo-b1.sf2.xz').write_bytes(packed)
    build = {
        'name': 'demo',
        'version': 'build b1',
        'license': 'CC0 1.0',
        'repository': 'x/y',
        'commit': 'c' * 40,
        'paths': [],
        'spec': 'none.json',
        'output_sha256': sha(full),
    }
    arch = {
        'name': 'arch',
        'version': 'v1',
        'license': 'CC0 1.0',
        'url': 'https://example.invalid/arch.7z',
        'format': '7z',
        'bytes': 1,
        'sha256': '0' * 64,
        'member': 'Bank/arch.sf2',
        'notices': ['Bank/LICENSE'],
        'member_sha256': sha(full),
    }
    made = {'bytes': len(small), 'sha256': sha(small), 'from_sha256': sha(full)}
    flock = {
        'archives': [arch],
        'builds': [build],
        'groups': {},
        'prebuilt': {
            'release': 'https://example.invalid/',
            'archives': {},
            'assets': {
                'demo': {
                    'file': 'demo-b1.sf2.xz',
                    'bytes': len(packed),
                    'sha256': sha(packed),
                    'sf2_bytes': len(full),
                }
            },
            'lite': {
                'release': 'https://example.invalid/',
                'quality': 6,
                'builds': {'demo': {**made, 'file': 'demo-b1-lite.sf3'}},
                'archives': {'arch': made},
            },
        },
    }
    ffmpeg = str(work / 'fixture_ffmpeg')

    def converted(source, target, lite, quality, ff):
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(small)
        return target

    def run(tier, rt, where, decoder=True, delete=False, only=None, out='out.json', fonts0=None):
        sf2._decoders[ffmpeg] = decoder
        args = types.SimpleNamespace(
            tier=tier,
            from_source=False,
            offline=True,
            prebuilt_from=where,
            archive_cache=None,
            vsco_source=None,
            output=rt / out,
            delete_sources=delete,
        )
        cfg = {'ffmpeg': {'path': ffmpeg}, 'soundfonts': dict(fonts0 or {})}
        said = io.StringIO()
        saved = fs.convert_lite
        fs.convert_lite = converted
        try:
            with contextlib.redirect_stdout(said):
                fs._install(args, flock, only, flock['prebuilt']['assets'], cfg, rt)
        finally:
            fs.convert_lite = saved
        return cfg['soundfonts'], said.getvalue()

    # 1: an FFmpeg that cannot read a lite bank gets the full banks
    fonts, said = run('lite', work / 'b013d_rt1', given, decoder=False, only={'demo'})
    assert (
        fonts['demo'].get('tier') != 'lite'
        and fonts['demo']['path'].endswith('demo-b1.sf2')
        and 'no libvorbis decoder' in said
    ), (fonts, said)
    # 9: a full bank this run made to convert is removed once its lite edition is in place; one there before stays
    fonts, said = run('lite', work / 'b013d_rt2', nolite, only={'demo'})
    assert (
        fonts['demo']['tier'] == 'lite'
        and not (work / 'b013d_rt2' / 'build' / 'demo-b1.sf2').exists()
        and 'is removed' in said
    ), (fonts, said)
    run('full', work / 'b013d_rt3', nolite, only={'demo'})
    fonts, said = run('lite', work / 'b013d_rt3', nolite, only={'demo'}, out='out_lite.json')
    assert (
        fonts['demo']['tier'] == 'lite'
        and (work / 'b013d_rt3' / 'build' / 'demo-b1.sf2').is_file()
        and 'is removed' not in said
    ), (fonts, said)
    # 2: an archive bank's member verified in place is made lite offline, its archive deleted since; the member stays
    rt4 = work / 'b013d_rt4'
    (rt4 / 'arch' / 'Bank').mkdir(parents=True, exist_ok=True)
    (rt4 / 'arch' / 'Bank' / 'arch.sf2').write_bytes(full)
    (rt4 / 'arch' / 'Bank' / 'LICENSE').write_bytes(b'CC0')
    fonts, said = run('lite', rt4, None, only={'arch'})
    assert (
        fonts['arch']['tier'] == 'lite'
        and (rt4 / 'arch' / 'Bank' / 'arch.sf2').is_file()
        and 'already installed' in said
    ), (fonts, said)
    # a repeat full install of that member names no archive it did not open; where the configuration still
    # holds what the install that unpacked it recorded (the release's repack), that stays
    fonts, said = run('full', rt4, None, only={'arch'}, out='out_full.json')
    assert (
        'archive sha256' not in fonts['arch']['version']
        and fonts['arch']['source'] != arch['url']
        and 'already installed' in fonts['arch']['source']
    ), fonts
    kept = {
        'path': str(rt4 / 'arch' / 'Bank' / 'arch.sf2'),
        'sha256': sha(full),
        'source': 'https://example.invalid/repack.tar.xz',
        'version': 'v1 (archive sha256 ' + '1' * 64 + ')',
    }
    fonts, said = run('full', rt4, None, only={'arch'}, out='out_full2.json', fonts0={'arch': kept})
    assert fonts['arch']['source'] == kept['source'] and fonts['arch']['version'] == kept['version'], fonts
    # 3: --delete-sources keeps what --prebuilt-from gave, staged in the cache folder itself
    staged = work / 'b013d_rt5' / 'archives'
    staged.mkdir(parents=True, exist_ok=True)
    (staged / 'demo-b1-lite.sf3').write_bytes(small)
    fonts, said = run('lite', work / 'b013d_rt5', staged, delete=True, only={'demo'})
    assert (
        fonts['demo']['tier'] == 'lite' and (staged / 'demo-b1-lite.sf3').read_bytes() == small and 'your copy' in said
    ), (fonts, said)
    # a bank of the user's own under a name of the lock's: its entry (add-soundfont's, which lists the presets) is for
    # another file than the lock's bank or its lite edition, and stays.  Nothing is fetched for it, the message says
    # whose the name is and how to have both, the other banks are installed, and it ends as a failed one does
    mine = {'path': 'mine.sf2', 'sha256': 'f' * 64, 'license': 'mine', 'source': 'me', 'version': 'build b1'}
    mine['presets'] = [[0, 0, 'Mine']]
    turn = 0
    for tier in ('full', 'lite'):
        for name, other in (('demo', 'arch'), ('arch', 'demo')):
            turn += 1
            rt = work / f'own_rt{turn}'
            (rt / 'arch' / 'Bank').mkdir(parents=True)
            (rt / 'arch' / 'Bank' / 'arch.sf2').write_bytes(full)
            (rt / 'arch' / 'Bank' / 'LICENSE').write_bytes(b'CC0')
            try:
                run(tier, rt, given, only={'demo', 'arch'}, fonts0={name: mine})
                raise AssertionError(f'{name}, {tier}: replaced without a word')
            except ValueError as e:
                said = str(e)
            fonts = json.loads((rt / 'out.json').read_text(encoding='utf-8'))['soundfonts']
            assert fonts[name] == mine and fonts[other]['sha256'] in (sha(full), sha(small)), (tier, fonts)
            assert '1 bank(s) failed' in said and name in said and 'add-soundfont' in said and 'mine.sf2' in said, said
            assert name == 'arch' or not (rt / 'build').exists() and not list((rt / 'archives').iterdir()), said
            # the lock's own file, whole or lite, added by hand, is written as the installer writes it; and so is an entry the
            # installer wrote, whatever file it is for: an earlier build is brought up to today's
            hands = [{**mine, 'version': '1', 'sha256': sha(b)} for b in (full, small)]
            for hand in (*hands, {k: v for k, v in mine.items() if k != 'presets'}):
                turn += 1
                again = rt.with_name(f'own_rt{turn}')
                rt.replace(again)
                rt = again
                fonts, said = run(tier, rt, given, only={name}, out=f'out{turn}.json', fonts0={name: hand})
                assert 'presets' not in fonts[name] and fonts[name]['sha256'] in (sha(full), sha(small)), fonts
    # 8: --tier minimal says what it does: the banks configured stay, none is installed
    fonts, said = run('minimal', work / 'b013d_rt6', None)
    assert fonts == {} and 'stay in it' in said and 'plays every part' not in said, said
    return {'bytes': len(data)}


def lite_editions_are_read_as_their_full_banks(S):
    # every lite edition in the lock names the full bank it was made from (a build's output hash, an archive
    # member's), a build's asset is named for the build, and the tables that pick behaviour by a bank's hash read a lite
    # edition as its full bank: the amp's measured levels (amp.BANK_FILES) and the General MIDI kits (kits.GM_KITS)
    from musiclib import amp, editions, kits

    lock = json.loads((SCRIPTS.parent / 'references' / 'soundbank-lock.json').read_text(encoding='utf-8'))
    lite = lock['prebuilt']['lite']
    full = {i['name']: i['output_sha256'] for i in lock['builds']} | {
        i['name']: i['member_sha256'] for i in lock['archives']
    }
    assert set(lite['builds']) == {i['name'] for i in lock['builds']} and set(lite['archives']) == {
        i['name'] for i in lock['archives']
    }
    assert (
        lite['quality'] == 6
        and lite['release'].startswith('https://github.com/')
        and lite['release'].endswith('/soundbanks-2/')
    )
    for group in ('builds', 'archives'):
        for name, e in lite[group].items():
            if e is None:
                continue  # a bank with no lite edition (none since 0.13: every one has its own)
            assert e['from_sha256'] == full[name] and len(e['sha256']) == 64 and e['sha256'] != e['from_sha256'], (
                name,
                e,
            )
            assert editions.full_of(e['sha256']) == full[name] and editions.full_of(full[name]) == full[name]
    for i in lock['builds']:
        e = lite['builds'][i['name']]
        assert e is None or e['file'] == f'{i["name"]}-{i["version"].split()[-1]}-lite.sf3', e
    measured = 0
    for (name, preset), level in amp.BANKS.items():
        e = lite['builds'].get(name) or lite['archives'].get(name)
        if e:
            bank, program = (int(x) for x in preset.split(':'))
            part = {'engine': 'soundfont', 'soundfont': 'x', 'patch': {'bank': bank, 'program': program}}
            assert (
                amp.bank_gain_db(part, {'sha256': e['sha256']})
                == level
                == amp.bank_gain_db(part, {'sha256': amp.BANK_FILES[name]})
            ), (name, preset)
            assert 'another file' not in amp.described({**part, 'id': 'p', 'soundfont': name}, {'sha256': e['sha256']})
            measured += 1
    rusty = lite['builds'].get('rusty')
    if rusty:
        kit = {'id': 'k', 'engine': 'soundfont', 'drums': True, 'patch': {'bank': 0, 'program': 0}}
        assert (
            kits.kit_program(kit, {'sha256': rusty['sha256']})
            == kits.kit_program(kit, {'sha256': kits.RUSTY})
            == (0, 0)
        )
    return {'builds': len(lite['builds']), 'archives': len(lite['archives']), 'measured_banks': measured}


def setup_states_the_locked_sizes(S):
    # the download and install sizes setup.md states for the full and lite tiers are the lock's (the
    # prebuilt assets, the FreePats mirrors, the lite editions, the groups), rounded as written; and so is every number of
    # banks that it, soundbanks.md and SKILL.md write in words
    lock = json.loads((SCRIPTS.parent / 'references' / 'soundbank-lock.json').read_text(encoding='utf-8'))
    text = (SCRIPTS.parent / 'references' / 'setup.md').read_text(encoding='utf-8')
    pb = lock['prebuilt']
    lite = pb['lite']
    gb = lambda b: f'{b / 1e9:.1f} GB'
    xz = sum(a['bytes'] for a in pb['assets'].values())
    mirrors = sum(a['bytes'] for a in pb['archives'].values())
    lb = sum(e['bytes'] for e in lite['builds'].values() if e)
    la = sum(e['bytes'] for e in lite['archives'].values() if e)

    def group(name):
        names = set(lock['groups'][name])
        return sum(pb['assets'][n]['bytes'] for n in names if n in pb['assets']) + sum(
            pb['archives'][n]['bytes'] for n in names if n in pb['archives']
        )

    stated = [
        f'release `soundbanks-1`, {gb(xz)} in all',
        f'repacked unchanged as tar.xz ({gb(mirrors)})',
        f'about {gb(xz + mirrors)} to download',
        f'`orchestra` ({gb(group("orchestra"))} to download)',
        f'`band` ({gb(group("band"))})',
        f'`world` ({gb(group("world"))})',
        f'published examples use ({gb(group("examples"))})',
        f'`soundbanks-2` ({gb(lb)} in all)',
        f'made lite here ({la / 1e9:.2f} GB)',
        f'about {gb(lb + mirrors)} to download and {gb(lb + la)} installed',
    ]
    missing = [x for x in stated if x not in text]
    assert not missing, missing
    small = 'one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen'
    small, tens = (
        (small + ' eighteen nineteen').split(),
        'twenty thirty forty fifty sixty seventy eighty ninety'.split(),
    )
    words = small + [t + d for t in tens for d in ('', *(f'-{w}' for w in small[:9]))]
    built, given = words[len(lock['builds']) - 1], words[len(lock['archives']) - 1]
    iowa = words[sum('University of Iowa' in b['license'] for b in lock['builds']) - 1]
    every = words[len(lock['builds']) + len(lock['archives']) - 1]
    for name, counted in {
        'references/setup.md': {
            r'(\S+) (?:FreePats )?banks (?:are fetched as above|built here)': [built, given],
            r'The (\S+) come (?:as this project|from the repository)': [built, built],
            r'All (\S+) (?:are|take) (?:then )?about': [every, every, every],
            r'all (\S+) repacked unchanged from FreePats': [given],
            r'The (\S+) FreePats banks come from': [given],
        },
        'references/soundbanks.md': {
            r'(\S+) optional banks: (\S+) published as SF2 by FreePats and (\S+) built here': [
                (every.capitalize(), given, built)
            ],
            r'downloads all (\S+) from the repository\'s release: the (\S+) as this project': [(every, built)],
            r'and the (\S+) repacked unchanged as tar\.xz': [given],
            r'except the (\S+) Iowa banks': [iowa],
            r'builds the (\S+) from the samples and takes the (\S+) from FreePats': [(built, given)],
            r'installed for all (\S+),': [every],
        },
        'SKILL.md': {
            r'\((\S+) built here, (\S+) repacked unchanged from FreePats\)': [(built, given)],
            r'not all (\S+) up front': [every],
        },
    }.items():
        page = (SCRIPTS.parent / name).read_text(encoding='utf-8')
        for phrase, right in counted.items():
            assert re.findall(phrase, page) == right, (name, phrase, re.findall(phrase, page), right)
    return {
        'full_download_gb': round((xz + mirrors) / 1e9, 2),
        'lite_download_gb': round((lb + mirrors) / 1e9, 2),
        'lite_installed_gb': round((lb + la) / 1e9, 3),
    }


def bad_hash(S):
    config, rejects, work = S['config'], S['rejects'], S['work']
    cfg = json.loads(Path(config).read_text(encoding='utf-8'))
    for key in ('fluidsynth', 'ffmpeg', 'soundfont'):
        value = Path(cfg[key]['path'])
        cfg[key]['path'] = str(value if value.is_absolute() else Path(config).resolve().parent / value)
    cfg['soundfont']['sha256'] = '0' * 64
    save_json(work / 'bad_config.json', cfg)
    rejects(lambda: audio.load_config(work / 'bad_config.json'))
    return True


def read_by_another_skill(S):
    # A sound-effects skill built beside this one uses it through two things only, the
    # configuration file and `studio.py doctor` (it imports nothing; its own contract lists the rest).  What it
    # reads is pinned here, so that a change on this side fails here first:
    # - the entries `ffmpeg`, `fluidsynth`, `soundfont` and every `soundfonts.<name>`, each with `path`,
    #   `sha256` and `license` as text;
    # - `scripts/studio.py` in the skill's folder, and `doctor --config` ending 0 where the setup passes and
    #   otherwise where a file is not the one the configuration names (a bank beside the default: with `--banks`);
    # - FFmpeg's coders and filters it encodes, decodes and measures with;
    # - the first word of the licence of every bank the setup installs (it plays a bank only where that says
    #   the sounds made with it ask no credit).
    config, work = S['config'], S['work']
    import subprocess, sys

    cfg = json.loads(Path(config).read_text(encoding='utf-8'))
    entries = [
        ('ffmpeg', cfg['ffmpeg']),
        ('fluidsynth', cfg['fluidsynth']),
        ('soundfont', cfg['soundfont']),
        *((f'soundfonts.{k}', v) for k, v in (cfg.get('soundfonts') or {}).items()),
    ]
    for name, e in entries:
        assert all(isinstance(e.get(k), str) and e[k] for k in ('path', 'sha256', 'license')), (name, sorted(e))
    studio = SCRIPTS / 'studio.py'
    assert studio.is_file()
    run = lambda c: subprocess.run(
        [sys.executable, str(studio), 'doctor', '--config', str(c)],
        capture_output=True,
        text=True,
        encoding='utf-8',
        errors='replace',
    )
    ok = run(config)
    assert ok.returncode == 0, ok.stderr[-300:]
    # doctor passed where still and video could not run, so it names Pillow's state.
    assert any(x.startswith('Pillow') for x in ok.stdout.splitlines()), ok.stdout[-300:]
    without = subprocess.run(
        [
            sys.executable,
            '-X',
            'utf8',
            '-c',
            f"import sys,runpy;sys.modules['PIL']=None;sys.argv=['studio.py','doctor','--config',{str(config)!r}];sys.path.insert(0,{str(SCRIPTS)!r});runpy.run_path({str(studio)!r},run_name='__main__')",
        ],
        capture_output=True,
        text=True,
        encoding='utf-8',
        errors='replace',
    )
    assert without.returncode == 0 and 'Pillow: not installed; only still and video need it' in without.stdout, (
        without.stdout[-300:] + without.stderr[-300:]
    )
    old = subprocess.run(
        [
            sys.executable,
            '-X',
            'utf8',
            '-c',
            f"import sys,runpy,types;m=types.ModuleType('PIL');m.__version__='9.5.0';sys.modules['PIL']=m;sys.argv=['studio.py','doctor','--config',{str(config)!r}];sys.path.insert(0,{str(SCRIPTS)!r});runpy.run_path({str(studio)!r},run_name='__main__')",
        ],
        capture_output=True,
        text=True,
        encoding='utf-8',
        errors='replace',
    )
    assert old.returncode == 0 and 'Pillow 9.5.0 (still and video need 10.1 or newer' in old.stdout, (
        old.stdout[-300:] + old.stderr[-300:]
    )
    wrong = dict(cfg)
    for key in ('fluidsynth', 'ffmpeg', 'soundfont'):
        value = Path(cfg[key]['path'])
        wrong[key] = {
            **cfg[key],
            'path': str(value if value.is_absolute() else Path(config).resolve().parent / value),
        }
    wrong['soundfonts'] = {}
    wrong.pop('surge', None)
    wrong.pop('pedalboard', None)
    wrong['soundfont'] = {**wrong['soundfont'], 'sha256': '0' * 64}
    save_json(work / 'contract_wrong.json', wrong)
    assert run(work / 'contract_wrong.json').returncode != 0
    ffmpeg = audio.load_config(config)['ffmpeg']['path']
    listed = {
        kind: subprocess.run(
            [ffmpeg, '-hide_banner', f'-{kind}'], capture_output=True, text=True, errors='replace'
        ).stdout
        for kind in ('encoders', 'decoders', 'filters')
    }
    has = lambda kind, name: any(name in line.split() for line in listed[kind].splitlines())
    # libvorbis only where this FFmpeg has it: a build without it is a setup the skill supports (doctor
    # passes, a loop is delivered as WAV), and the check failed there
    from bootstrap import has_vorbis

    vorbis = ('libvorbis',) if has_vorbis(ffmpeg) else ()
    missing = [
        (k, n)
        for k, names in (
            ('encoders', ('pcm_s16le', 'pcm_s24le', 'pcm_f32le', *vorbis, 'libmp3lame', 'flac')),
            ('decoders', ('vorbis', 'mp3', 'flac')),
            ('filters', ('ebur128', 'aresample')),
        )
        for n in names
        if not has(k, n)
    ]
    assert not missing, missing
    lock = json.loads((SCRIPTS.parent / 'references' / 'soundbank-lock.json').read_text(encoding='utf-8'))
    first = {i['name']: str(i.get('license', '')) for k in ('archives', 'builds') for i in lock[k]}
    ways = ('CC0', 'University of Iowa', 'Unlicense', 'MIT', 'Public domain')
    other = {k: v[:40] for k, v in first.items() if not v.startswith(ways)}
    assert first and not other, other
    return {'entries': len(entries), 'locked_banks': len(first), 'libvorbis': bool(vorbis)}


def a_lite_edition_made_here_gives_the_locked_hash_or_none(S):
    # where its asset cannot be had, a bank's lite edition is made here from the verified full bank
    # (convert_lite: soundbank.py lite with the configured FFmpeg) and takes its place only with the locked lite
    # hash; another hash (another FFmpeg's bytes) is refused and leaves nothing in its place.  The lite bank holds
    # every preset of the full one, compressed, with its copyright notice.
    config, work, xf_bank = S['config'], S['work'], S['xf_bank']
    import fetch_soundbanks as fs
    from musiclib import sf2, sf3

    cfg = audio.load_config(config)
    if not sf3.has_encoder(cfg['ffmpeg']['path']):
        return {'skipped': 'the configured FFmpeg has no libvorbis encoder'}
    made = sf3.convert(xf_bank(), work / 'lite_made_ref.sf3', cfg['ffmpeg']['path'], 6)
    item = {'name': 'xf', 'version': 'build b1', 'license': 'CC0 1.0'}
    lite = {
        'file': 'xf-b1-lite.sf3',
        'bytes': made['output_bytes'],
        'sha256': made['output_sha256'],
        'from_sha256': made['source_sha256'],
    }
    out = fs.convert_lite(xf_bank(), fs.lite_path(item, work / 'lite_made_rt'), lite, 6, cfg['ffmpeg']['path'])
    assert out.read_bytes() == (work / 'lite_made_ref.sf3').read_bytes() and fs.have_lite(out, lite) == out
    try:
        fs.convert_lite(
            xf_bank(),
            fs.lite_path(item, work / 'lite_made_other'),
            {**lite, 'sha256': '0' * 64},
            6,
            cfg['ffmpeg']['path'],
        )
        raise AssertionError('a lite edition with another hash took its place')
    except ValueError as e:
        assert 'locked lite bank' in str(e), e
    left = (
        [x.name for x in (work / 'lite_made_other' / 'build').iterdir()]
        if (work / 'lite_made_other' / 'build').exists()
        else []
    )
    assert not [x for x in left if x.endswith('.sf3')], left
    a, b = sf2.read(xf_bank()), sf2.read(out)
    assert [(q['bank'], q['program'], q['name']) for q in a['presets']] == [
        (q['bank'], q['program'], q['name']) for q in b['presets']
    ]
    assert (
        b['samples']
        and all(sf2.compressed(x) for x in b['samples'])
        and b['info'].get('ICOP', '') == a['info'].get('ICOP', '')
    )
    return {'bytes': made['output_bytes'], 'from': made['source_bytes']}


# The checks of this area by name: CHECKS whatever the configuration, CONFIG_CHECKS only with one.
CHECKS = {
    'a_bank_fluidsynth_is_not_safe_with_is_refused': a_bank_fluidsynth_is_not_safe_with_is_refused,
    'archive_cannot_escape_destination': zip_traversal,
    'surge_catalog_patch_by_id_search_and_install': surge_catalog,
    'soundbank_lock_hosts_hashes_and_member_paths': soundbank_lock,
    'prebuilt_banks_unpack_only_when_they_match_the_lock': prebuilt_bank,
    'a_config_written_elsewhere_keeps_relative_banks': relative_banks,
    'a_short_or_damaged_download_is_never_kept': short_downloads,
    'bootstrap_receipts_set_aside_what_it_did_not_write': bootstrap_receipts_set_aside_what_it_did_not_write,
    'delete_sources_takes_only_the_installers_files': delete_sources_takes_only_the_installers_files,
    'pedalboard_checked_against_its_record': pedalboard_checked_against_its_record,
    'source_listing_must_name_the_pinned_samples': source_listing_must_name_the_pinned_samples,
    'pedalboard_wheel_fetched_by_its_lock': pedalboard_wheel_fetched_by_its_lock,
    'a_python_without_pip_is_told_before_any_download': a_python_without_pip_is_told_before_any_download,
    'the_selfcheck_keeps_its_temporary_files_and_bytecode_in_its_work_folder': the_selfcheck_keeps_its_temporary_files_and_bytecode_in_its_work_folder,
    'surge_xt_effects_come_from_the_pinned_archive': surge_xt_effects_come_from_the_pinned_archive,
    'doctor_reads_the_other_banks_whole_when_asked': doctor_reads_the_other_banks_whole_when_asked,
    'lite_banks_install_only_by_their_locked_hash': lite_banks_install_only_by_their_locked_hash,
    'lite_editions_are_read_as_their_full_banks': lite_editions_are_read_as_their_full_banks,
    'setup_states_the_locked_sizes': setup_states_the_locked_sizes,
}
CONFIG_CHECKS = {
    'dependency_hash_mismatch_stops_before_render': bad_hash,
    'another_skill_reads_the_configuration_and_doctor': read_by_another_skill,
    'a_lite_edition_made_here_gives_the_locked_hash_or_none': a_lite_edition_made_here_gives_the_locked_hash_or_none,
}
