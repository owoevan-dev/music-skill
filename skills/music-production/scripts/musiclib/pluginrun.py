"""MIT. The one way the skill runs a plugin's code for a use the user enabled (`functions`, `review`, `engines`: a
plugin's code runs for those alone; `studio.py run` keeps its own folder and behaviour, coderun.run).

For a use enabled and a call that selects it: the plugin's packages are checked as coderun checks them; a private scratch
folder is made fresh outside every tree the tools manage (~/.music-skill/plugin-scratch/<random>/, or in the system's
temporary folder where nothing can be made there; never inside a render, a round, a review or a cache, whose journals
would not prove a child's file there); a job file is written there; the entry runs as `python -B <entry> <job.json>` with
the plugin's installed folder as its working folder and no bytecode written, under a timeout; it and everything it starts
are stopped at the timeout, at a cancel, and when the caller fails (coderun's process tree: a Windows job object, a POSIX
process group).  Cancellation is checked before the start,
while waiting and before anything is taken in.  Its output is taken in only as the files its result names, each checked
(inside the scratch folder, a regular file reached through no link, within its bound, of the form the caller asks), and
returned for the caller to copy into the place it owns, through that place's own journal; nothing of the child's tree is
adopted whole, and the scratch folder is removed after.  Its lines go to stderr marked `[<plugin>]`; stdout stays the
command's own.  A program the user enabled runs with the user's rights: the job's paths are its interface, not a
sandbox."""

import contextlib
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

from . import coderun, files, plugins

MAX_FILE = 2_000_000_000  # a returned file at most (a take of a long part in 32-bit float stereo is far under it)
POLL = 0.1  # seconds between looks at a cancel while the program runs
LEFT_AFTER = 86_400  # seconds: no run lasts so long (plugins.MAX_TIMEOUT is four hours), so an older folder is no run's
IN_TEMP = 'music-skill-plugin-'  # how the name of a run's folder in the system's temporary folder begins


class Cancelled(Exception):
    """The call was cancelled (another part of a render failed, or the user stopped it); the program was stopped."""


def scratch_home():
    return Path.home() / '.music-skill' / 'plugin-scratch'


def _new_folder():
    """A run's own folder, made new in scratch_home(); where none can be made there (an agent's sandbox may let a program
    write only in its project and the temporary folder) or a link leads there, in the system's temporary folder, for its
    user alone."""
    name = secrets.token_hex(8)
    try:
        home = scratch_home()
        files.no_links(home)
        home.mkdir(parents=True, exist_ok=True)
        _clear_left(home)
        folder = home / name
        folder.mkdir()
    except (OSError, RuntimeError, ValueError):  # (RuntimeError: no home folder is known)
        home = Path(tempfile.gettempdir()).resolve()  # as it really is: macOS reaches its own through a link
        _clear_left(home, IN_TEMP)
        folder = home / (IN_TEMP + name)
        folder.mkdir(mode=0o700)
    return folder


def _clear_left(home, prefix=''):
    """Remove the scratch folders of `home` that commands killed outright left (one can hold a whole part's take): each
    named as a run names its own (`prefix` and its random part), and a day old or more."""
    with contextlib.suppress(OSError):
        for d in home.iterdir():
            if re.fullmatch(prefix + '[0-9a-f]{16}', d.name):
                begun = files.lstat(d / 'job.json') or files.lstat(d)
                old = begun is not None and time.time() - begun.st_mtime > LEFT_AFTER
                if old and files.real_folder(d):
                    shutil.rmtree(d, ignore_errors=True)


def enabled(name, use, snap=None):
    """The plugin `name` as the registry has it (`snap`, else the one this process holds), usable and enabled for `use`;
    a refusal otherwise, naming its problem or the line that enables it (`plugin enable <name> --code`, its version named
    where several are installed, on the user's word) with those for what it needs."""
    snap = plugins.current() if snap is None else snap
    p = snap.plugins.get(name) if snap is not None else None
    if snap is not None and not any(k.partition('@')[0] == name for k in snap.installed):
        raise ValueError(
            f'the plugin {name} is not installed in this configuration (studio.py plugin list shows what it holds); '
            "studio.py plugin add installs one, only on the user's word"
        )
    if p is None:
        fit = [] if snap is None else snap.versions(name, use=use)
        if snap is not None and not fit:
            raise ValueError(
                f'the plugin {name} is not enabled in this configuration, and no version of it installed there declares '
                f'{use} (studio.py plugin list shows what it holds)'
            )
        which = f'{name} --code' if snap is None else snap.to_enable(name, use=use)
        raise ValueError(
            f'the plugin {name} is not enabled in this configuration (studio.py plugin list shows what it holds); '
            f"{plugins.enable_line(which)} enables a plugin's code, only on the user's word"
            + (snap.needed(fit) if fit else '')
        )
    if p.problems:
        why = f'{p.key} cannot be used: {p.problems[0][1]} ({p.problems[0][0]})'
        raise ValueError(why + snap.needed([p.key], '; '))
    if use not in plugins.code_uses(p.manifest or {}):
        raise ValueError(f'{p.key} declares no {use}')
    if use not in p.code_uses:
        raise ValueError(
            f"{p.key} is not enabled to run its {use}: {plugins.enable_line(p.key + ' --code')}, only on the user's word"
        )
    return p


def run(name, use, job, timeout, accept=None, cancel=None, inputs=None, log_to=None, snap=None):
    """Run plugin `name`'s entry for `use` on `job` (a JSON object; `output` is added: the scratch folder) and return
    (its result, {name: checked path in the scratch folder}) with the scratch folder still there, inside a context the
    caller leaves (`with run(...) as (result, got)`), which removes it.  `accept(rel, path)` checks each returned file's
    form; `cancel()` returns True to stop; `inputs` {file name: a path copied, or a function writing the path} are put
    in the scratch folder before the program starts; `log_to`, a file in a folder the caller owns, keeps the program's
    log once it ends (an error names it); `snap`, the registry it runs by, else the one this process holds."""
    return _Call(name, use, job, timeout, accept, cancel, inputs, log_to, snap)


class _Call:
    def __init__(self, name, use, job, timeout, accept, cancel, inputs=None, log_to=None, snap=None):
        self.name, self.use, self.job, self.timeout, self.snap = name, use, job, timeout, snap
        self.accept, self.cancel = accept or (lambda rel, path: None), cancel or (lambda: False)
        self.inputs, self.log_to = inputs or {}, log_to
        self.scratch, self.key = None, name
        # what an error is about: the function, instrument or effect the job names, else the use
        kind = 'function' if use == 'functions' else job.get('kind')
        which = job.get('function') if use == 'functions' else job.get('engine')
        self.what = f'{kind} {which}' if kind and which else use

    def __enter__(self):
        p = enabled(self.name, self.use, self.snap)
        self.key, m = p.key, p.manifest  # its name and version, as every message says it
        problems = coderun.dependency_problems(m.get('python_needs') or {})
        if problems:
            raise ValueError(f'{p.key} needs ' + '; '.join(problems))
        if self.cancel():
            raise Cancelled(f'{self.name}: cancelled before it started')
        self.scratch = _new_folder()
        try:
            return self._run(p, m)
        except BaseException:
            self._clean()
            raise

    def __exit__(self, *exc):
        self._clean()

    def _clean(self):
        if self.scratch is not None:
            shutil.rmtree(self.scratch, ignore_errors=True)
            self.scratch = None

    def _run(self, p, m):
        for fname, source in self.inputs.items():
            if (
                not isinstance(fname, str)
                or Path(fname).name != fname
                or fname in ('job.json', 'log.txt', 'result.json')
            ):
                raise ValueError(f'an input of the job is named by a plain file name, not {fname!r}')
            if callable(source):
                source(self.scratch / fname)
            else:
                shutil.copyfile(source, self.scratch / fname)
        job = {
            **self.job,
            'job': 1,
            'use': self.use,
            'plugin': p.key,
            'output': str(self.scratch),
            'python': sys.executable,
        }
        (self.scratch / 'job.json').write_text(json.dumps(job, ensure_ascii=False), encoding='utf-8')
        env = {k: v for k, v in os.environ.items() if k not in ('PYTHONPATH', 'PYTHONSTARTUP', 'PYTHONHOME')}
        env.update(PYTHONDONTWRITEBYTECODE='1', PYTHONUNBUFFERED='1', PYTHONIOENCODING='utf-8')
        argv = [sys.executable, '-B', str(p.folder / Path(*m['entry'].split('/'))), str(self.scratch / 'job.json')]
        timeout = min(float(self.timeout), float(m.get('timeout_s') or self.timeout))
        with open(self.scratch / 'log.txt', 'xb') as log:
            tree = coderun._Tree(argv, str(p.folder), env, subprocess.PIPE, subprocess.STDOUT)
            pump = threading.Thread(target=coderun._pump, args=(tree.proc.stdout, log, self.name), daemon=True)
            pump.start()
            try:
                code = self._wait(tree, timeout)
            except BaseException:
                tree.stop()
                raise
            finally:
                tree.close()
                pump.join(timeout=10)
                if not pump.is_alive():
                    tree.proc.stdout.close()
                self._keep_log()
        if code is None:
            raise ValueError(
                f'{p.key} {self.what} ran past its {timeout:g} s and was stopped with everything it started'
                + self._log_named()
                + self._last_line()
            )
        if self.cancel():
            raise Cancelled(f'{self.name}: cancelled')
        result_path = self.scratch / 'result.json'
        result = self.read('result.json', result_path) if files.regular_file(result_path) else None
        # a result a plugin's command may write (coderun.result_shape), `files` left out where the use returns none
        if not isinstance(result, dict) or not coderun.result_shape({'files': [], **result}):
            raise ValueError(  # the cause first: what a result has to be is long, and a reader may keep the beginning alone
                f'{p.key} {self.what} exited with {code}'
                + self._log_named()
                + self._last_line()
                + '; it left no result.json of the form {"result": 1, "status": "ok" or "failed"}, with "files" a list of '
                'names and "message" text where they are given'
            )
        if code != 0 or result['status'] != 'ok':
            message = files.one_line(result.get('message') or 'no message')[:500]
            said = '' if result.get('message') else self._last_line()
            raise ValueError(f'{p.key} {self.what} failed (exit {code}): {message}' + self._log_named() + said)
        got = {}
        for rel in result.get('files', []):
            with self.naming('result.json'):
                path = coderun.returned_files(self.scratch, [rel])[0]
            if path.stat().st_size > MAX_FILE:
                raise ValueError(f'{p.key} {self.what}: {rel} is over {MAX_FILE} bytes')
            why = self.accept(rel, path)
            if why:
                raise ValueError(f'{p.key} {self.what}: {rel}: {why}' + self._log_named())
            got[rel] = path
        return result, got

    def _wait(self, tree, timeout):
        """The program's exit code, or None where it ran past its time and was stopped."""
        began = time.monotonic()
        while True:
            try:
                return tree.proc.wait(timeout=POLL)
            except subprocess.TimeoutExpired:
                pass
            if self.cancel():
                tree.stop()
                raise Cancelled(f'{self.name}: cancelled while it ran; it was stopped with everything it started')
            if time.monotonic() - began > timeout:
                tree.stop()
                return None

    def read(self, name, path):
        """The JSON the program left in `path`, called `name` in what is said of it.  Text that is no Unicode (half of a
        surrogate pair, which JSON's escapes can write) is refused here: no file of ours could be written with it."""
        with self.naming(name):
            value = files.read_json(path)
            try:
                json.dumps(value, ensure_ascii=False).encode('utf-8')
            except UnicodeEncodeError:
                raise ValueError('it holds text that is no Unicode (a lone surrogate)') from None
            return value

    @contextlib.contextmanager
    def naming(self, name):
        """What goes wrong with a file the program left, said of its plugin and use, with its log and without the
        scratch folder's path, which goes with the folder."""
        try:
            yield
        except (OSError, ValueError) as e:
            said = files.one_line(str(e)).replace(str(self.scratch) + os.sep, '')
            said = said if name in said else f'{name}: {said}'
            raise ValueError(f'{self.key} {self.what}: {said}' + self._log_named()) from e

    def _keep_log(self):
        """The program's log copied to `log_to` (whole or not at all), where the caller asked for it.  Where it cannot
        be written there, nothing names it: what the program itself came to is what is reported."""
        if self.log_to is None or self.scratch is None or not (self.scratch / 'log.txt').is_file():
            return
        try:
            Path(self.log_to).parent.mkdir(parents=True, exist_ok=True)
            with files.staged(Path(self.log_to)) as f:
                f.write((self.scratch / 'log.txt').read_bytes())
        except OSError:
            self.log_to = None

    def _log_named(self):
        return f' (its log: {self.log_to})' if self.log_to is not None else ''

    def _last_line(self):
        """The last line the program printed, for an error with no log to name (a function's, a review's), whose lines
        went by on the terminal alone: a Python program's last line is its error."""
        if self.log_to is not None:
            return ''
        try:
            with open(self.scratch / 'log.txt', 'rb') as f:
                f.seek(max(0, f.seek(0, os.SEEK_END) - 4096))
                lines = f.read().decode('utf-8', 'replace').splitlines()
        except OSError:
            return ''
        last = next((x.strip() for x in reversed(lines) if x.strip()), '')
        return f'; the last line it printed: {files.one_line(last)[:200]}' if last else ''
