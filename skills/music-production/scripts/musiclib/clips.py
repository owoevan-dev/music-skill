"""MIT. A part that plays audio files: `"engine": "clips"`, `"clips": [...]`.

Each clip names a file inside the project's folder (`clips/` is the guide's name), outside every folder the tools made
there (a render, a round, an audition, a cache: managed_folder), by its path relative to that folder and its SHA-256;
where it starts (`at`: `{"bar": n, "beat": b}` on the played clock, or `{"seconds": s}`); and, as it needs, its
`gain_db` (the balance among the part's clips: the part's `level_dbfs` sets the whole), `fade_in` and `fade_out`
(seconds), `trim` ([start, end] seconds of the file) and `loop` (`{"until": <a place as at>}`: the trimmed clip repeated
from its start until there).  A WAV at the render's rate (48 kHz) is read directly; another rate, and FLAC, Ogg and MP3,
through the configured FFmpeg held to the demuxer of the file's own format, bounded in length, made the render's rate
and stereo.  The take places each clip by the played clock (the tempo map and the meters), trims, fades, gains, loops
and sums them; its identity holds each file's SHA-256, the timing and edits, the decoder where one is used and this
module's code, never a path or a comment (plays).  A part with clips holds no notes: the readers that expect notes read
`notes: []`."""

import bisect
import contextlib
import contextvars
import hashlib
import json
import math
import mmap
import os
import re
import struct
import tempfile
import threading
from pathlib import Path
from typing import NamedTuple

from . import files
from .codekey import code_digest
from .played import TPQ

RATE = 48000  # the render's rate: a clip is placed, cut and looped in whole frames of it
MAX_CLIPS = 512
MAX_SECONDS = 3600.0  # a clip's file at most an hour (a render's longest piece is 30 minutes)
FORMATS = {'.wav': 'wav', '.flac': 'flac', '.ogg': 'ogg', '.mp3': 'mp3'}  # each FFmpeg's demuxer of that name
SPOKEN = {'wav': 'a WAV', 'flac': 'a FLAC', 'ogg': 'an Ogg', 'mp3': 'an MP3', 'm4a': 'an M4A'}
CONVERT = 'convert it to a WAV first (ffmpeg -i memo.m4a memo.wav)'
NOT_SOUND = ('file', 'comment')  # what a clip holds that is no sound: where its file lies, and a comment
SILENT = 2.0**-15  # one step of 16-bit audio (-90 dBFS): nothing is heard of a clip that never reaches it
CACHE_ENTRY = re.compile(r'[0-9a-f]{20}|[0-9a-f]{64}')  # a cache entry's folder, named by its key (clean.ENTRY_NAME)
MAX_NAMES = 8  # the folders of a clip's path with its file (a stated limit, CWE-770)
NOT_IN_NAMES = frozenset(':*?"<>|')  # what Windows refuses in a name: a project opens on every system
FRAMED = {1, 3, 6, 7}  # the WAV encodings of one frame a block (PCM, float, A-law, mu-law): its bytes give its length
BLOCKED = {2, 0x11}  # ADPCM, Microsoft's and IMA's (many games' sounds): their headers tell the frames of a block
SLIVER = (
    0.01  # seconds (ours: a click): what sounds for less past a line, or of a loop's last repeat, counts for nothing
)
FIT = 0.1  # seconds (ours): of a file decoded to so much less than it tells itself, or less, the rest is silent
TONE = 0.05  # seconds: a loop repeated more than twenty times a second is heard as a tone, not as its attacks
MAX_SPANS = 40_000  # a part's repeats read one by one (more than thirty minutes hold of one clip); the rest as one held
MOST = 1 << 22  # the pages, or the frames, read of one file (a stated limit, CWE-770; an hour holds a third as many)


def code():
    """The digest of this module's code: a clips take's identity holds it."""
    return code_digest(Path(__file__))


def plays(spec):
    """A part's clips as their sound depends on them: each without its file's path and its comment, so a file moved or
    renamed, or a comment edited, is the same clip (its SHA-256 says which recording it is).  The key of a clips take,
    and of a stem that ducks to one, holds this."""
    return [{k: v for k, v in c.items() if k not in NOT_SOUND} for c in spec or []]


def _number(v, lo, hi, what):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not lo <= v <= hi:
        raise ValueError(f'{what} is a number from {lo} to {hi}, not {v!r}')
    return float(v)


def path_problem(file):
    """What is wrong with a clip's `file`, or None: the path of a file inside the project's folder, "/" between its
    folders, of a format a clip plays, each name one every system can hold and a printed line can show (any script's
    letters, spaces and brackets are: "Door (2).wav")."""
    names = file.split('/') if isinstance(file, str) else ['']
    if any(n in ('', '.', '..') for n in names) or '\\' in file or re.match('[A-Za-z]:', file):
        return (
            'has to be a path inside the project\'s folder, "/" between its folders (no "..", no drive): copy the file '
            "into the project (clips/ is the guide's name)"
        )
    if len(names) > MAX_NAMES:
        return f'lies {len(names)} names deep, {MAX_NAMES} at most: copy it into clips/'
    if Path(file).suffix.lower() not in FORMATS:
        return f'is not a {", ".join(FORMATS)} file: {CONVERT}'
    from .model import RESERVED

    for n in names:
        shown = files.one_line(n) == n and '\t' not in n and len(n.encode('utf-8', 'replace')) <= 255
        whole = not any(0xD800 <= ord(ch) <= 0xDFFF for ch in n)  # (half a surrogate pair is no character)
        if NOT_IN_NAMES & set(n) or not shown or not whole or n != n.strip(' ') or n.endswith('.'):
            why = (
                'one of : * ? " < > |, a character that does not show, a space at an end, a dot at its end, or too long'
            )
        elif n.split('.')[0].strip(' ').lower() in RESERVED:
            why = 'the name of a device on Windows'
        else:
            continue
        return f'holds a name that not every system can hold, {n!r} ({why}): rename it'
    return None


def clip(folder, file, bar=None, beat=1, seconds=None, **edits):
    """A clip for a clips part (song.part(id, role, engine='clips', clips=[...])): the file `file`, a path inside
    `folder` (the project's, the composition script's own: Path(__file__).parent) with "/" between its folders, its
    SHA-256 read from the file as it is now; placed at `bar` and `beat` (from 1, on the played clock) or at `seconds`;
    with `gain_db`, `fade_in`, `fade_out` (seconds), `trim` ([start, end] seconds of the file) and `loop` ({"until":
    {"bar": n, "beat": b}}) as given.  Copy the file into the project first (clips/ is the guide's name)."""
    why = path_problem(str(file))
    if why:
        raise ValueError(f'{str(file)!r} {why}')
    path = Path(folder) / Path(*str(file).split('/'))
    if not path.is_file():
        raise ValueError(f'{file}: no such file in {folder}: copy it into the project (clips/)')
    at = {'seconds': seconds} if seconds is not None else {'bar': bar if bar is not None else 1, 'beat': beat}
    return {'file': str(file), 'sha256': _sha(path), 'at': at, **edits}


def place_problem(at, where):
    """What is wrong with a place (`at`, a loop's `until`): {"bar": n, "beat": b} (1-based) or {"seconds": s}."""
    if not isinstance(at, dict) or not (set(at) == {'seconds'} or set(at) == {'bar', 'beat'} or set(at) == {'bar'}):
        return f'{where} is {{"bar": n, "beat": b}} (from 1) or {{"seconds": s}}'
    if 'seconds' in at:
        if (
            isinstance(at['seconds'], bool)
            or not isinstance(at['seconds'], (int, float))
            or not 0 <= at['seconds'] <= 1800
        ):
            return f'{where}.seconds is from 0 to 1800'
        return None
    if isinstance(at['bar'], bool) or not isinstance(at['bar'], int) or not 1 <= at['bar'] <= 10000:
        return f'{where}.bar is a whole number from 1'
    b = at.get('beat', 1)
    if isinstance(b, bool) or not isinstance(b, (int, float)) or not 1 <= b < 33:
        return f'{where}.beat is a number from 1, inside its bar'
    return None


def validate_part(t):
    """A clips part's form: its clips, each by the fields above, and no notes (validation of the project; the files
    themselves are checked where a command knows the project's folder, check_files)."""
    tid, spec = t['id'], t.get('clips')
    if t['notes'] or any(v for v in t['performance'].values()):
        raise ValueError(
            f'{tid}: a part that plays audio files holds no notes and no performance ("notes": [], "performance": '
            '{"notes": {}}): an edit of its sound is a clip\'s gain, fades, trim and loop, or the part\'s mix'
        )
    if not isinstance(spec, list) or not 0 <= len(spec) <= MAX_CLIPS:
        raise ValueError(
            f'{tid}: a clips part lists up to {MAX_CLIPS} clips (none: it is silent, as an excerpt between its clips leaves '
            'it): "clips": [{"file": "clips/<name>.wav", "sha256": "<64 hex>", "at": {"bar": 1, "beat": 1}}]'
        )
    for k, c in enumerate(spec):
        where = f'{tid}.clips[{k}]'
        if not isinstance(c, dict):
            raise ValueError(f'{where} is an object')
        why = path_problem(c.get('file'))
        if why:
            raise ValueError(f'{where}.file {c.get("file")!r} {why}')
        if not isinstance(c.get('sha256'), str) or not re.fullmatch(r'[0-9a-f]{64}', c['sha256']):
            raise ValueError(f"{where}.sha256 is the file's SHA-256 (64 hex digits, their letters lower-case)")
        why = place_problem(c.get('at'), f'{where}.at')
        if why:
            raise ValueError(why)
        _number(c.get('gain_db', 0), -60, 24, f'{where}.gain_db')
        _number(c.get('fade_in', 0), 0, 60, f'{where}.fade_in')
        _number(c.get('fade_out', 0), 0, 60, f'{where}.fade_out')
        # where a fade begins or ends partway (an excerpt that cuts into one): the gain it starts from, or ends at
        _number(c.get('fade_in_from', 0), 0, 1, f'{where}.fade_in_from')
        _number(c.get('fade_out_to', 0), 0, 1, f'{where}.fade_out_to')
        if 'trim' in c:
            tr = c['trim']
            if not (isinstance(tr, list) and len(tr) == 2):
                raise ValueError(f'{where}.trim is [start, end] seconds of the file')
            a, b = (
                _number(tr[0], 0, MAX_SECONDS, f'{where}.trim start'),
                _number(tr[1], 0, MAX_SECONDS, f'{where}.trim end'),
            )
            if b <= a:
                raise ValueError(f'{where}.trim ends after it starts')
        if 'loop' in c:
            lp = c['loop']
            if not isinstance(lp, dict) or set(lp) != {'until'}:
                raise ValueError(f'{where}.loop is {{"until": <a place as at>}}')
            why = place_problem(lp['until'], f'{where}.loop.until')
            if why:
                raise ValueError(why)
    return spec


def seconds_at(at, clock):
    """A place in seconds on the played clock: {"seconds": s} as written; {"bar", "beat"} (from 1) through the clock's bars
    and meters, the beat inside its bar (bar `bars` + 1, beat 1, is the piece's end, as a loop's `until` may be)."""
    if 'seconds' in at:
        return float(at['seconds'])
    k = at['bar'] - 1
    bars = len(clock.bar_starts) - 1 if not clock.uniform else round(clock.total_beats / clock.beats_per_bar)
    into = float(at.get('beat', 1)) - 1
    if k > bars or (k == bars and into > 0) or into >= clock.bar_length(k):
        raise ValueError(f"bar {at['bar']}, beat {at.get('beat', 1)} is not a place in the piece's {bars} bars")
    return float(clock.seconds(clock.bar_beat(k) + into))


def places_check(t, clock):
    """Each clip's place, and its loop's end, in the piece (validation, with the project's clock): a start before the
    piece's end, a loop's `until` after its clip's start and no later than the piece's end."""
    for k, c in enumerate(t['clips']):
        where = f'{t["id"]}.clips[{k}]'
        try:
            start = seconds_at(c['at'], clock)
        except ValueError as e:
            raise ValueError(f'{where}.at: {e}') from None
        if start >= clock.end - 1e-9:
            raise ValueError(
                f"{where}.at is at or after the piece's end ({clock.end:.3f} s): a clip starts inside the piece"
            )
        if 'loop' in c:
            try:
                until = seconds_at(c['loop']['until'], clock)
            except ValueError as e:
                raise ValueError(f'{where}.loop.until: {e}') from None
            if until <= start + 1e-9 or until > clock.end + 1e-6:
                raise ValueError(f"{where}.loop.until is after the clip's start and no later than the piece's end")


# The readers of a score (review, the plan, the views, profile) find a clips part's files through this: the project's
# folder, and the lengths read there, by SHA-256.  Outside it a clip without a trim has no known length.
_READING = contextvars.ContextVar('clips_reading', default=None)


class _Reading(NamedTuple):
    """What `reading` holds for the readers inside it."""

    folder: Path | None
    known: dict  # (a file's SHA-256, whether decoded) -> its length in seconds, or None; 'clock' -> the played clock
    cfg: dict | None
    saved: dict
    decode: bool
    score: dict | None
    lock: threading.Lock


class reading:
    """`with clips.reading(folder):` the readers inside find a clips part's files in `folder`, the project's, for each
    clip's length, as the file itself tells it (inside the folder, outside every folder the tools made there, reached
    through no link).  No decoder is started for a reader of the score: a clip whose length its file does not tell may
    sound to the piece's end, for them (a loop does to its `until`, and begins again they cannot tell how often), and
    neither its silence there nor its sound is claimed (`Heard`).  `score`: the project they read, whose clips play on
    the clock its render plays, which is not the written one where version 2 draws the tempo (a recording cut to four
    bars was read as sounding on in the fifth).  A render reads with `decode`: the parts it ducks, its buses and its
    sections take the length the file has once decoded."""

    def __init__(self, folder, cfg=None, saved=None, decode=False, score=None):
        # `saved`: a finished render's spans ({part: [(start, end, clip)]} in seconds, saved_spans), read in place of
        # any file
        self.value = _Reading(
            Path(folder).resolve() if folder else None, {}, cfg, saved or {}, decode, score, threading.Lock()
        )

    def __enter__(self):
        self.token = _READING.set(self.value)
        return self

    def __exit__(self, *exc):
        _READING.reset(self.token)


def length(c, where, exact=False):
    """A clip's sounding length in seconds as a reader knows it: its trim's; else, inside `reading`, a WAV's by its
    header, another file's as the render plays it (file_seconds), in a render or where `exact` asks it (an excerpt, which
    writes trims from it), and else as its header tells it, which an `exact` reader does not take; or None.  `where`
    names the clip in an error ("rec.clips[0]")."""
    if 'trim' in c:
        return c['trim'][1] - c['trim'][0]
    ctx = _READING.get()
    if ctx is None or ctx.folder is None:
        return None
    told, wav = _by_header(c, ctx), c['file'].lower().endswith('.wav')
    if told is not None and wav:
        return told
    if (exact or ctx.decode) and ctx.cfg is not None:
        with ctx.lock:  # one reader decodes it, the parts being made at once take what it found
            key = (c['sha256'], True)
            if key not in ctx.known:
                path = _check_file(c, where, ctx.folder, {}, {})  # its hash, before FFmpeg
                with _named(c, where):
                    ctx.known[key] = file_seconds(path, ctx.cfg)
            return ctx.known[key]
    return None if exact else told


@contextlib.contextmanager
def _named(c, where):
    """What goes wrong in reading a clip's file, said of that clip."""
    try:
        yield
    except (ValueError, OSError, RuntimeError) as e:  # (a render stopped elsewhere, audio.Cancelled, goes on up)
        raise ValueError(f'{where}.file {c["file"]!r} could not be read: {_said(e)}') from e


def _by_header(c, ctx):
    """A clip's file's length in seconds as the file itself tells it (header_seconds), None where it does not."""
    key = (c['sha256'], False)
    if key not in ctx.known:
        path = ctx.folder / Path(*c['file'].split('/'))
        try:
            files.no_links(path, below=ctx.folder)
            ok = files.regular_file(path) and managed_folder(path, ctx.folder) is None
        except (OSError, ValueError):
            ok = False
        ctx.known[key] = header_seconds(path) if ok else None
    return ctx.known[key]


def _played_clock(clock):
    """The clock a clip's place and length are read on: inside the reading of a score, the one its render plays; else the
    reader's own."""
    ctx = _READING.get()
    if ctx is None or ctx.score is None:
        return clock
    if 'clock' not in ctx.known:
        from . import perform

        ctx.known['clock'] = perform.clock_played(ctx.score)
    return ctx.known['clock']


def looped(need, n, sliver=round(SLIVER * RATE)):
    """How many of `need` frames a loop fills with a clip of `n`: all of them, but for a last repeat that would sound
    for `sliver` at most (a loop a few frames shorter than its bars began once more at its end: one attack too many), as
    what goes on that little past a line counts for nothing (_heard)."""
    whole = need // n * n
    return whole if whole and n > sliver and need - whole <= sliver else need


def _frames(c, told):
    """The frames of the render a clip sounds for (one repeat of it), as it cuts them; `told` is its length in seconds."""
    if 'trim' in c:
        return round(c['trim'][1] * RATE) - round(c['trim'][0] * RATE)
    # (a file at another rate is as many whole frames as hold it, as the resampler gives it)
    return math.ceil(told * RATE - 1e-6)


def _placed(t, clock):
    """[(clip index, first frame, frames of one repeat, frames in all, whether its length is known)] of the clips of a
    part that sound, as the render places them on `clock` (the played one); one whose length no reader can tell is taken
    to its loop's `until`, or to the piece's end, in one.  [] for a part of another engine, whatever it holds."""
    ctx = _READING.get()
    if not audio_part(t):
        return []
    if ctx is not None and t.get('id') in ctx.saved:  # a finished render's own, each as it sounded
        rows = ((k, round(a * RATE), round(b * RATE)) for a, b, k in ctx.saved[t['id']])
        return [(k, at, end - at, end - at, True) for k, at, end in rows if end > at]
    out = []
    for k, c in enumerate(t.get('clips') or []):
        start = seconds_at(c['at'], clock)
        at, need = round(start * RATE), None
        if 'loop' in c:
            need = round((seconds_at(c['loop']['until'], clock) - start) * RATE)
        told = length(c, f'{t["id"]}.clips[{k}]')
        n = None if told is None else _frames(c, told)
        known = n is not None
        if n is None:
            n = need = round(clock.end * RATE) - at if need is None else need
        whole = n if need is None else looped(need, n) if n > 0 else 0
        if n > 0 and whole > 0:
            out.append((k, at, n, whole, known))
    return out


class Row(NamedTuple):
    """One span of a clips part, in the frames of the render."""

    first: int
    last: int
    clip: int
    attack: bool  # whether it begins with the clip's start or a repeat's
    ends: bool  # whether its end is known: a loop's is its `until`, whatever its file tells
    more: bool  # whether it holds attacks that are not read: the repeats of a loop whose length no reader can tell


def _rows(t, clock, first=0, stop=None):
    """`spans` in frames, in order: those that sound between the frames `first` and `stop` of `clock` (the played
    one)."""
    last = round((clock.end + clock.tail) * RATE)
    stop = last if stop is None else min(last, stop)
    out = []
    for k, at, n, whole, known in _placed(t, clock):
        loop = 'loop' in t['clips'][k]
        n = whole if n < TONE * RATE else n
        for i in range(max(0, (first - at) // n), -(-whole // n)):
            a = at + i * n
            if a >= stop:
                break
            if len(out) >= MAX_SPANS:
                out.append(Row(a, min(last, at + whole), k, False, known or loop, True))
                break
            b = min(last, at + min(whole, (i + 1) * n))
            if b > first:
                out.append(Row(a, b, k, True, known or loop, loop and not known))
    return sorted(out)


def spans(t, clock):
    """[(start, end, clip index, attack)] of a clips part in seconds of the clock its render plays, in order, by the
    render's own frames: each clip from its start for its length, each loop repeat a span of its own (one repeated so
    fast that it is heard as a tone is one span); `attack` is True where the span begins with the clip's start or a
    repeat's (a recording's own attacks inside it are not read).  None goes on past the take's end.  [] for any other
    part."""
    if t.get('engine') != 'clips':
        return []
    return [(r.first / RATE, r.last / RATE, r.clip, r.attack) for r in _rows(t, _played_clock(clock))]


def attack_beats(t, clock, lines):
    """(the beats the attacks of a clips part fall on, [(from, to)] where others may, from the one beat and before the
    other) for a reader that counts them by `lines`, beats in order (the tempo's changes, the bars, the strong beats):
    each where `sounding` between two of those lines has it, so that a hit placed a hair before a bar is that bar's for
    every reader.  Others: the repeats of a loop whose length no reader can tell, and a hit of such a length that a line
    follows at once, on either side of which it may be."""
    at, near = _played_clock(clock), round(SLIVER * RATE)
    marks = [round(at.seconds(x) * RATE) for x in lines]
    there = dict(zip(marks, lines))  # (a line may fall between two frames: what is on it is not past it)
    beat = lambda frame: there.get(frame, at.beat(frame / RATE))
    out, more = [], []
    for row in _rows(t, at):
        i = bisect.bisect_right(marks, row.first)  # the next line after it
        on = i < len(marks) and marks[i] - near <= row.first and row.last > marks[i]
        if on and not row.ends:
            more.append((beat(row.first), lines[i] + 1 / TPQ))
        elif row.attack:
            out.append(lines[i] if on else beat(row.first))
        if row.more:
            more.append((beat(row.first), beat(row.last)))
    return sorted(out), more


def held_to(t, clock, beat):
    """(how many spans of a clips part sound up to `beat`, whether one more may, its length untold), each edge on the
    MIDI's tick nearest it, as a note's is: a recording cut to its bars is held to their line."""
    at = _played_clock(clock)
    on = lambda frame: round(at.beat(frame / RATE) * TPQ) / TPQ
    ends = [row.ends for row in _rows(t, at) if on(row.first) < beat - 1e-9 <= on(row.last)]
    return sum(ends), not all(ends)


def saved_spans(render_dir):
    """{part: [(start, end, clip)]} in seconds from a finished render's clip_spans.json, read as data (a regular file
    reached through no link, 4 MB at most, each span two numbers in order inside an hour), or {} where it has none.  The
    readers of a render take a clips part's sounding from here and open no clip file."""
    path = Path(render_dir) / 'clip_spans.json'
    if files.linked(path) or not files.regular_file(path) or path.stat().st_size > 4_000_000:
        return {}
    try:
        doc = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    parts = doc.get('parts') if isinstance(doc, dict) and doc.get('version') == 1 else None
    out = {}
    for tid, rows in parts.items() if isinstance(parts, dict) else ():
        if not isinstance(rows, list) or len(rows) > MAX_CLIPS:
            continue
        good = []
        for r in rows:
            ok = isinstance(r, dict) and all(
                isinstance(r.get(k), (int, float)) and not isinstance(r.get(k), bool) for k in ('start', 'end', 'clip')
            )
            if ok and 0 <= r['start'] <= r['end'] <= MAX_SECONDS:
                good.append((float(r['start']), float(r['end']), int(r['clip'])))
        out[str(tid)] = good
    return out


def audio_part(t):
    """Whether a part plays audio files (a clips part): its notes are [] and its sound is read by its spans."""
    return t.get('engine') == 'clips'


def _heard(t, clock, lo, hi):
    """[(row, whether it begins there)] of the rows (_rows) of a clips part that sound between two beats, or may, by
    whole frames.  What lies within SLIVER of a line is on it: a recording cut by hand ends a few frames past its bar,
    and is not held there; one placed in seconds starts a few before the bar it goes on into, and begins there (a hit
    that ends before the line too is before it; one whose length is untold may be either: None)."""
    at, near = _played_clock(clock), round(SLIVER * RATE)
    a, b = (round(at.seconds(x) * RATE) for x in (lo, hi))
    out = []
    for row in _rows(t, at, a, b):
        line = next((x for x in (a, b) if x - near <= row.first < x < row.last), None)
        if line is not None and not row.ends:
            out.append((row, None))
        elif line == a or line is None and row.first >= a:
            out.append((row, True))
        elif line is None and row.last > a + near:
            out.append((row, False))
    return out


class Heard(NamedTuple):
    """What a clips part sounds between two beats, as far as a reader of the score can tell (`sounding`)."""

    attacks: list  # the spans that begin there with an attack: (start, end, clip) in seconds
    held: bool  # whether one begun before sounds on there
    more: bool  # whether more than that may sound or begin there: the file of a clip does not tell how long it is

    @property
    def sure(self):
        """Whether something of the part certainly sounds there; where nothing does, `more` says that it may."""
        return bool(self.attacks or self.held)


def sounding(t, clock, lo, hi):
    """What a clips part sounds between two beats (Heard): what is certain, and whether there may be more.  A claim that
    it sounds rests on `sure`, one that it is silent, or that no more of it begins, on `more` too."""
    rows = _heard(t, clock, lo, hi)
    begun = [(r.first / RATE, r.last / RATE, r.clip) for r, begins in rows if begins and r.attack]
    held = any(r.ends for r, begins in rows if begins is False or begins and not r.attack)
    return Heard(begun, held, any(r.more or not (begins or r.ends) for r, begins in rows))


def content(t, clock, lo, hi):
    """What a clips part sounds between two beats, for a reader of sameness: each span there by its clip's file hash, its
    offset from `lo` and its end there (to a 96th of a beat, so that a loop a few frames off its bars is the same in
    each), its edits, and how loud its fades have it in the first and the second half of what sounds there (two
    recordings, one at other offsets, or two bars of one long fade, are never the same)."""
    rows = _heard(t, clock, lo, hi)
    if not rows:
        return ()
    at = _played_clock(clock)
    a, b, grid = at.seconds(lo), at.seconds(hi), lambda s: round((at.beat(s) - lo) * 96)
    placed = {k: (first / RATE, whole / RATE) for k, first, _, whole, _ in _placed(t, at)}
    apart = (*NOT_SOUND, 'sha256', 'at', 'loop', 'fade_in', 'fade_out', 'fade_in_from', 'fade_out_to')
    out = []
    for row, _ in rows:
        c, (began, whole) = t['clips'][row.clip], placed[row.clip]
        start, u, v = row.first / RATE, max(row.first / RATE, a), min(row.last / RATE, b)
        middle = (u + v) / 2
        faded = tuple(_faded(c, x - began, y - began, whole) for x, y in ((u, middle), (middle, v)))
        edits = json.dumps({x: w for x, w in c.items() if x not in apart}, sort_keys=True)
        out.append((grid(start), grid(v), row.attack, c['sha256'], edits, *faded))
    return tuple(sorted(out))


def _faded(c, u, v, whole):
    """How far a clip's fades bring it down from `u` to `v` seconds after its start, on the mean, in half decibels (0: not
    at all, as where a few milliseconds of fade take its click away); `whole` is all it sounds, its repeats included."""
    fi, fo = c.get('fade_in', 0), c.get('fade_out', 0)
    if v <= u or not (fi or fo):
        return 0
    low, end = c.get('fade_in_from', 0), c.get('fade_out_to', 0)
    # (a time read back in seconds may lie a rounding step past either end: with no fade there, it is as loud as inside)
    up = lambda x: 1 if not fi or x >= fi else low + (1 - low) * x / fi
    down = lambda x: 1 if not fo or x <= whole - fo else 1 - (1 - end) * (x - whole + fo) / fo
    gain = lambda x: up(x) * down(x)
    at = sorted({u, v, *(x for x in (fi, whole - fo) if u < x < v)})
    # Simpson's rule, exact for a product of two straight lines
    area = sum((y - x) * (gain(x) + 4 * gain((x + y) / 2) + gain(y)) / 6 for x, y in zip(at, at[1:]))
    return round(40 * math.log10(max(area / (v - u), 1e-4)))


def cut(c, clock, S, T, n, shift):
    """The clip `c` as a passage from S to T seconds of the piece's played clock plays it, as clips of the passage:
    none where no frame of its take lies there (a clip of no frames set the lead's compressor by its part's level, and
    changed the passage's master); its place moved by the passage's start (`shift` bars where it starts inside the
    passage at a bar and beat, else in seconds); its trim advanced where the passage cuts into it; a loop cut inside a
    repeat as the rest of that repeat, then whole periods until the loop's end or the passage's; each fade as far as the
    piece had it there (fade_in_from, fade_out_to).  `n` is the clip's length (a repeat's) in frames of the render, in
    which the take repeats it and leaves out its last repeat (by the seconds, one of 480 frames was left out here
    alone)."""
    a = seconds_at(c['at'], clock)
    if n <= 0:
        return []
    until = seconds_at(c['loop']['until'], clock) - a if 'loop' in c else None
    need = n if until is None else round(until * RATE)
    held = need if until is None else looped(need, n)
    L, at = n / RATE, round(a * RATE)
    E = a + (until if until is not None and held == need else held / RATE)
    P0, P1 = max(a, S), min(E, T)
    if min(at + held, round(T * RATE)) <= max(at, round(S * RATE)):
        return []
    t0, t1 = c['trim'] if 'trim' in c else (0.0, L)
    fi, fo = c.get('fade_in', 0), c.get('fade_out', 0)
    g_in, g_out = c.get('fade_in_from', 0), c.get('fade_out_to', 0)
    whole = E - a
    keep = {
        k: v
        for k, v in c.items()
        if k not in ('at', 'trim', 'loop', 'fade_in', 'fade_out', 'fade_in_from', 'fade_out_to')
    }

    def piece(u, v, looped):
        """The clip's sounding from u to v seconds after its start, as a clip of the passage."""
        x = dict(keep)
        if u == 0 and a >= S - 1e-9 and 'bar' in c['at']:
            x['at'] = {**c['at'], 'bar': c['at']['bar'] - shift}
        else:
            x['at'] = {'seconds': round(max(0.0, a + u - S), 9)}
        r = into(u) if 'loop' in c else u
        if looped:
            x['trim'] = [t0, t1]
            x['loop'] = {'until': {'seconds': round(a + v - S, 9)}}
        else:
            to = t0 + r + (v - u)
            x['trim'] = [round(t0 + r, 9), round(to if to < t1 - 1 / RATE else t1, 9)]
        if fi and u < fi:
            x['fade_in'] = round(fi - u, 9)
            if g_in + (1 - g_in) * u / fi > 0:
                x['fade_in_from'] = round(g_in + (1 - g_in) * u / fi, 9)
        if fo and whole - v < fo:
            x['fade_out'] = round(fo - (whole - v), 9)
            if g_out + (1 - g_out) * (whole - v) / fo > 0:
                x['fade_out_to'] = round(g_out + (1 - g_out) * (whole - v) / fo, 9)
        return x

    def into(x):
        """Seconds into its repeat at x seconds after the clip's start (a repeat's start within a microsecond is one)."""
        r = x - math.floor(x / L + 1e-9) * L
        return 0.0 if r < 1e-6 or L - r < 1e-6 else r

    u, v = P0 - a, P1 - a
    if 'loop' not in c:
        return [piece(u, v, False)]
    out = []
    edge = u if into(u) == 0 else u + (L - into(u))  # the next repeat's start
    if edge - u > 1e-6:  # cut inside a repeat: the rest of it
        out.append(piece(u, min(v, edge), False))
    if v - edge > 1e-6:  # then whole periods, the last cut at the loop's end or the passage's
        out.append(piece(edge, v, v - edge > L + 1e-6))
    return [x for x in out if 'loop' in x or _frames(x, None) > 0]


def cut_part(t, clock, start, end):
    """A clips part's clips as the passage from beat `start` to beat `end` of the piece plays them (cut): their lengths
    read inside `reading`, to the frame (a WAV's header; another format's through the configuration's FFmpeg where one is
    given); one whose length cannot be read so stops the cut, named."""
    S, T = clock.seconds(start), clock.seconds(end)
    shift = clock.bar_index(start + 1e-9)
    out = []
    for k, c in enumerate(t.get('clips') or []):
        L = length(c, f'{t["id"]}.clips[{k}]', exact=True)
        if L is None:
            raise ValueError(
                f'{t["id"]}.clips[{k}]: excerpt cuts a clip by its length, and {c["file"]!r} has none it can read here: '
                'give --config (FFmpeg reads a FLAC, Ogg or MP3), or give the clip a trim'
            )
        out += cut(c, clock, S, T, _frames(c, L), shift)
    return out


def start_beat(c, clock):
    """A clip's start in beats of the played clock."""
    return clock.beat(seconds_at(c['at'], clock))


def changed(x, y):
    """[(index, clip before or None, clip after or None)] of two versions of a part's clips, by their order: each place
    where what plays differs (a clip added, removed, or changed in anything but its comment and its file's name); a part
    of another engine plays none, whatever a field of that name holds."""
    a, b = (t.get('clips') or [] if audio_part(t) else [] for t in (x, y))
    at = lambda rows, k: rows[k] if k < len(rows) else None
    pa, pb = plays(a), plays(b)
    return [(k, at(a, k), at(b, k)) for k in range(max(len(a), len(b))) if at(pa, k) != at(pb, k)]


def managed_folder(path, root):
    """The first folder from `path`'s up to `root` (not included) that the tools made, or None: one that holds their
    record (a render, a round, an audition, a cache entry), or a cache, whose own folder keeps none."""
    p = Path(path).parent
    root = Path(root)
    while p != root and root in p.parents:
        if any((p / name).exists() for name in ('files.json', 'report.json', 'round.json')) or _cache(p):
            return p
        p = p.parent
    return None


def _cache(folder):
    """Whether a folder is a render cache: it holds an entry, a folder named by its key with a record or a receipt."""
    try:
        with os.scandir(folder) as found:
            return any(
                CACHE_ENTRY.fullmatch(e.name)
                and any((folder / e.name / n).exists() for n in ('files.json', 'receipt.json'))
                for e in found
            )
    except OSError:
        return False


def file_kind(path):
    """What a file is by its first bytes: 'wav' (RIFF, or its 64-bit forms, with WAVE), 'flac', 'ogg', 'mp3' (a frame of
    an MPEG audio layer, or an ID3v2 tag with no FLAC after it, where some taggers put one), or None."""
    with open(path, 'rb') as f:
        h = f.read(12)
        if h[:3] == b'ID3' and len(h) >= 10:
            size = h[6] << 21 | h[7] << 14 | h[8] << 7 | h[9]  # seven bits a byte (ID3v2.4.0 structure, 3.1)
            f.seek(10 + size + (10 if h[5] & 0x10 else 0))
            return 'flac' if f.read(4) == b'fLaC' else 'mp3'
    if h[:4] in (b'RIFF', b'RF64', b'BW64') and h[8:12] == b'WAVE':
        return 'wav'
    if h[:4] in (b'fLaC', b'OggS'):
        return 'flac' if h[:4] == b'fLaC' else 'ogg'
    if h[4:8] == b'ftyp':  # an MP4's first box (ISO/IEC 14496-12): a phone's voice memo, renamed
        return 'm4a'
    # an MPEG audio frame's header: eleven bits set, then a version, a layer, a bit rate and a sample rate that exist
    if len(h) > 2 and h[0] == 0xFF and h[1] & 0xE0 == 0xE0 and h[1] & 0x18 != 0x08 and h[1] & 0x06:
        return 'mp3' if h[2] & 0xF0 != 0xF0 and h[2] & 0x0C != 0x0C else None
    return None


def kind_problem(path):
    """Why a clip file is not of the format its extension names, or None.  An MP3 may begin with bytes that are no
    frame, which players skip, so one whose first bytes say nothing is left to the decoder, held to MP3."""
    named, found = FORMATS[Path(path).suffix.lower()], file_kind(path)
    if found == named or (found is None and named == 'mp3'):
        return None
    if found is None:
        return f'is no {SPOKEN[named].split()[1]} file: its first bytes are not those of one'
    if found not in FORMATS.values():
        return f'is {SPOKEN[found]} file by its first bytes, which no clip plays: {CONVERT}'
    return f'is {SPOKEN[found]} file by its first bytes: name it .{found}'


def _past_end(where, end, seconds):
    """The refusal of a trim that ends past its file, with the file's length cut to the millisecond, so that the figure
    it gives can be written as the trim's end."""
    return f'{where}.trim ends at {end} s, past the end of its file ({math.floor(seconds * 1000) / 1000:.3f} s long)'


def check_files(project, folder):
    """Each clip file of the project's clips parts, checked: inside `folder` (the project's), outside every folder the
    tools made there, a regular file reached through no link, of the SHA-256 the clip names, and as long as the clip's
    trim says where it is a WAV (its header's length; another format's is known once it is decoded, in the render).
    Returns {path: sha256} in the order met; raises naming the first that fails, saying to copy it into the project."""
    folder = Path(folder).resolve()
    seen, lengths = {}, {}
    for t in project.get('tracks') or []:
        if t.get('engine') == 'clips':
            for k, c in enumerate(t.get('clips') or []):
                _check_file(c, f'{t["id"]}.clips[{k}]', folder, seen, lengths)
    return seen


def _check_file(c, where, folder, seen, lengths):
    """One clip's file checked (check_files, whose `seen` and `lengths` keep each file's hash and length): its path."""
    path = folder / Path(*c['file'].split('/'))
    link = next((x for x in (path, *path.parents) if folder in x.parents and files.linked(x)), None)
    if link is not None:
        raise ValueError(
            f'{where}.file {c["file"]!r} is reached through a link ({link}): copy the file itself into the project '
            '(clips/)'
        )
    if not files.regular_file(path):
        raise ValueError(
            f"{where}.file {c['file']!r} is not a file in the project's folder {folder}: copy it there (clips/)"
        )
    made = managed_folder(path, folder)
    if made is not None:
        raise ValueError(
            f'{where}.file {c["file"]!r} lies inside {made.name}, a folder the tools made (a render, a round, an '
            'audition or a cache), which they may remove: copy it into the project (clips/)'
        )
    if path.stat().st_size > 4_000_000_000:
        raise ValueError(f'{where}.file is over 4 GB')
    if str(path) not in seen:
        wrong = kind_problem(path)
        if wrong:
            raise ValueError(f'{where}.file {c["file"]!r} {wrong}')
        seen[str(path)] = _sha(path)
    if seen[str(path)] != c['sha256']:
        raise ValueError(
            f'{where}.file {c["file"]!r} is not the file the clip names: its SHA-256 is {seen[str(path)]}, the clip '
            f"says {c['sha256']} (a changed file is refused; give the new one's SHA-256 if it is meant)"
        )
    if 'trim' in c and path.suffix.lower() == '.wav':
        if str(path) not in lengths:
            lengths[str(path)] = wav_seconds(path)
        whole = lengths[str(path)]
        # in frames of the render's rate, as it cuts them
        if whole is not None and int(round(c['trim'][1] * 48000)) > math.ceil(whole * 48000 - 1e-6):
            raise ValueError(_past_end(where, c['trim'][1], whole))
    return path


def problems(project):
    """What stops a render of each clips part whose files are not as its clips name them (check_files), a text a part,
    inside `reading` with the project's folder; [] outside it.  Review says each as it says what a bank cannot play."""
    ctx = _READING.get()
    if ctx is None or ctx.folder is None:
        return []
    out = []
    for t in project.get('tracks') or []:
        try:
            check_files({'tracks': [t]}, ctx.folder)
        except (OSError, ValueError) as e:
            out.append(str(e))
    return out


def every_part(project):
    """The parts of a project file and of the written score a passage carries (performance.prepared.authored), whatever
    else the file holds where these should be."""
    written = project
    for key in ('performance', 'prepared', 'authored'):
        written = written.get(key) if isinstance(written, dict) else None
    lists = [p.get('tracks') for p in (project, written) if isinstance(p, dict)]
    return [t for tracks in lists if isinstance(tracks, list) for t in tracks if isinstance(t, dict)]


def copy_plan(project, source, dest):
    """[(source file, destination file, SHA-256)] of the clip files a copy of `project` written into the folder `dest`
    needs beside it: every clip's file checked in `source`, the project's folder (check_files), and each destination
    either absent or a regular file with the clip's SHA-256, which is taken as it is; any other file there, a folder the
    tools made there (whose files no clip may name, so the copy would not open), or a file where a folder has to be,
    stops the command, named, before anything is written.  The clips of the written score a passage carries are among
    them (cut on the written clock, it may name one its copy does not play).  [] where `dest` is `source`."""
    tracks = every_part(project)
    found = check_files({'tracks': tracks}, source)
    source, dest = Path(source).resolve(), Path(dest).resolve()
    if source == dest or not found:
        return []
    out, seen = [], set()
    for t in tracks:
        if t.get('engine') != 'clips':
            continue
        for c in t.get('clips') or []:
            rel = Path(*c['file'].split('/'))
            if rel in seen:
                continue
            seen.add(rel)
            dst = dest / rel
            files.no_links(dst, below=dest)
            made = managed_folder(dst, dest)
            under = next((x for x in dst.parents if dest in x.parents and x.exists() and not x.is_dir()), None)
            if made is not None or under is not None:
                why = (
                    f'would lie in {made}, a folder the tools made (a render, a round, an audition or a cache)'
                    if made is not None
                    else f'needs a folder where {under} is a file'
                )
                raise ValueError(
                    f'the copy of the clip {c["file"]!r} {why}: write the copy into another folder; nothing was written'
                )
            if dst.exists() or files.linked(dst):
                if not files.regular_file(dst) or _sha(dst) != c['sha256']:
                    raise ValueError(
                        f'{dst} is there already and is not the file the clip {c["file"]!r} names (SHA-256 '
                        f'{c["sha256"][:12]}): move it, or write the copy into another folder; nothing was written'
                    )
                continue
            out.append((source / rel, dst, c['sha256']))
    return out


def copy_files(project, source, dest, plan=None):
    """Copy the clip files a copy of `project` in `dest` needs from `source` (copy_plan, made first by a caller that
    must check before it writes anything else), each written whole and checked by its SHA-256.  Every command that
    writes a project into another folder carries its clips through this, so the copy renders in a later process.
    Returns the files written."""
    out = []
    for src, dst, sha in copy_plan(project, source, dest) if plan is None else plan:
        dst.parent.mkdir(parents=True, exist_ok=True)
        with files.staged(dst, new=True) as f, open(src, 'rb') as g:
            for block in iter(lambda: g.read(1 << 20), b''):
                f.write(block)
        if _sha(dst) != sha:
            raise ValueError(f'{dst}: the copy of the clip file is not the file its clip names; copy it again')
        out.append(dst)
    return out


def _sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def _wav_header(path):
    """(encoding, channels, rate, bytes a block, where its data begins, the bytes it holds, the frames of a block or 0
    where the header does not tell them) of a WAV, whatever its rate and encoding (the data the file holds, where a
    program that wrote it as a stream left no size, or a wrong one), or None where it is not one that can be read."""
    try:
        with open(path, 'rb') as f:
            whole = os.fstat(f.fileno()).st_size
            h = f.read(12)
            if h[:4] != b'RIFF' or h[8:12] != b'WAVE':
                return None
            found = None
            while True:
                head = f.read(8)
                if len(head) < 8:
                    return None
                name, size = struct.unpack('<4sI', head)
                if name == b'fmt ':
                    fmt = f.read(min(size, 64))
                    f.seek(size - len(fmt), 1)
                    tag, channels, rate, _, align, _ = struct.unpack_from('<HHIIHH', fmt)
                    if tag == 0xFFFE and len(fmt) >= 26:  # extensible: the encoding is its sub-format's first two bytes
                        tag = struct.unpack_from('<H', fmt, 24)[0]
                    # (compressed in blocks, its own field after the format's size says how many frames each holds)
                    held = struct.unpack_from('<H', fmt, 18)[0] if tag in BLOCKED and len(fmt) >= 20 else 0
                    found, held = (tag, channels, rate, align), 1 if tag in FRAMED else held
                elif name == b'data':
                    at = f.tell()
                    size = min(size, whole - at) if size else whole - at
                    return (*found, at, size, held) if found and rate and align else None
                else:
                    f.seek(size, 1)
                if size % 2:
                    f.seek(1, 1)
    except (OSError, struct.error):
        return None


def wav_seconds(path):
    """A WAV's length in seconds from its header, any rate, or None where the header does not tell it: a file that is not
    one, or one of an encoding whose blocks' frames its header does not give, known once it is decoded."""
    found = _wav_header(path)
    if found is None or not found[6]:
        return None
    tag, channels, rate, align, _, size, held = found
    frames, lost = size // align * held, -size % align
    if lost and held > 1:  # its last block cut short: the frames of the bytes it has (IMA's in eights), as FFmpeg gives
        frames += max(0, held - (lost * 2 // channels if tag == 2 else -(-lost // (4 * channels)) * 8))
    return min(MAX_SECONDS, frames / rate)


def header_seconds(path):
    """A clip file's length in seconds as the file itself tells it, read without a decoder, or None where it does not: a
    WAV by its header, an MP3 by its frames, less the delay and the padding its encoder noted, a FLAC and an Ogg by the
    count they hold, where every frame or page of theirs agrees with it.  A count is not taken on its word: cut out of a
    longer file without encoding it anew (FFmpeg's -c copy), an Ogg begins before its first position and a FLAC tells
    the length of the whole it was cut from; review placed their ends elsewhere than the render, and the render cut
    their last sound off by it."""
    try:
        kind = file_kind(path) or FORMATS[Path(path).suffix.lower()]  # (an MP3 whose first bytes are no frame)
        if kind == 'wav':
            return wav_seconds(path)
        with open(path, 'rb') as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as m:
            seconds = {'flac': _flac_seconds, 'ogg': _ogg_seconds, 'mp3': _mp3_seconds}[kind](m)
    except (OSError, ValueError, LookupError, ArithmeticError, struct.error):  # (a rate of 0 among them)
        return None
    return min(MAX_SECONDS, seconds) if seconds and seconds > 0 else None


def _after_tags(m, at=0):
    """Where a file's sound begins: after its ID3v2 tags, those from `at` on."""
    while m[at : at + 3] == b'ID3':
        size = m[at + 6 : at + 10]  # seven bits a byte (ID3v2.4.0 structure, 3.1), a footer after it where flagged
        at += 10 + (size[0] << 21 | size[1] << 14 | size[2] << 7 | size[3]) + (10 if m[at + 5] & 0x10 else 0)
    return at


def _flac_frame(h):
    """(its number, its samples) of the FLAC frame whose header the bytes `h` begin with, by the header's own checksum
    (RFC 9639, 9.1), or None."""
    if len(h) < 6 or h[0] != 0xFF or h[1] & 0xFE != 0xF8:
        return None
    size, rate, ones = h[2] >> 4, h[2] & 15, 8 - (h[4] ^ 0xFF).bit_length()
    if not size or rate == 15 or h[3] >> 4 > 10 or h[3] >> 1 & 7 == 3 or h[3] & 1 or ones in (1, 8):
        return None
    number, at = h[4] & 0x7F >> ones, 4 + max(1, ones)  # coded as UTF-8 codes a character, in seven bytes at most
    for x in h[5:at]:
        number = number << 6 | x & 0x3F
    samples = 192 if size == 1 else 144 << size if size < 6 else 1 << size
    if size in (6, 7):  # told after the number, in one byte or two
        samples, at = int.from_bytes(h[at : at + size - 5], 'big') + 1, at + size - 5
    at += {12: 1, 13: 2, 14: 2}.get(rate, 0)
    crc = 0
    for x in h[:at]:
        crc ^= x
        for _ in range(8):
            crc = crc << 1 & 0xFF ^ (7 if crc & 0x80 else 0)
    return (number, samples) if at < len(h) and h[at] == crc else None


def _flac_samples(packet):
    """How many samples a packet of a FLAC in an Ogg holds: a frame."""
    frame = _flac_frame(packet)
    if frame is None:
        raise ValueError('no frame')
    return frame[1]


def _flac_seconds(m):
    """A FLAC's samples by its rate, as its STREAMINFO counts them (RFC 9639, 8.2; none where it was written as a
    stream), where its frames, numbered in a row from the first (9.1.5), hold as many and nothing follows them."""
    at = _after_tags(m)
    if m[at : at + 4] != b'fLaC' or m[at + 4] & 0x7F:
        return None
    word = int.from_bytes(m[at + 18 : at + 26], 'big')  # the rate in 20 bits, channels in 3, sample size in 5, samples
    count, at, last = word & (1 << 36) - 1, at + 4, False
    while not last:  # its blocks of metadata
        last, at = m[at] & 0x80, at + 4 + int.from_bytes(m[at + 1 : at + 4], 'big')
    sync = m[at : at + 2]  # of every frame: whether they are numbered by their samples is its last bit
    if not count or sync not in (b'\xff\xf8', b'\xff\xf9'):
        return None
    held = number = 0
    for _ in range(MOST):
        frame = _flac_frame(m[at : at + 16])
        if frame is not None and held == count:  # another after its last: a second file joined to it
            return None
        if frame is not None and frame[0] == (held if sync[1] & 1 else number):  # (else two bytes of a frame's sound)
            held, number = held + frame[1], number + 1
        at = m.find(sync, at + 1)
        if at < 0:
            return count / (word >> 44) if held == count else None
    return None


def _ogg_packets(m):
    """(its bytes, where it ends) of each packet of an Ogg that is one stream, its pages in a row (RFC 3533, 6): the
    first three whole, 16 bytes of any other; where: for the last one that ends on a page that page's position and
    whether the stream ends there by its flag, else None.  A page cut short, and bytes after the last that are none, are
    left out. Raises ValueError for any other file: two joined, one stream beside another, pages lost."""
    at, stream, packet, n, begun = 0, None, b'', 0, False
    for page in range(MOST):
        if m[at : at + 5] != b'OggS\0' or at + 27 > len(m):
            break
        flags, position, serial, number = struct.unpack_from('<BqII', m, at + 5)
        sizes = m[at + 27 : at + 27 + m[at + 26]]
        body = at + 27 + len(sizes)
        if body + sum(sizes) > len(m):
            break
        stream = stream or (serial, number)
        if (serial, number) != (stream[0], stream[1] + page) or bool(flags & 2) != (not page):
            raise ValueError('not one stream')
        ends = [i for i, size in enumerate(sizes) if size < 255]
        for i, size in enumerate(sizes):
            if not begun:
                packet = m[body : body + (size if n < 3 else min(size, 16))]
            elif n < 3:
                packet += m[body : body + size]
            body, begun = body + size, size == 255
            if not begun:
                n += 1
                yield packet, (position, bool(flags & 4)) if i == ends[-1] else None
        at = body
    if m.find(b'OggS', at + 1) >= 0:
        raise ValueError('bytes between its pages')


def _vorbis_samples(heads):
    """How many samples each packet of a Vorbis stream completes, as a function of the packet, from the stream's three
    headers (Vorbis I, 4.2.2 and 4.2.4): a quarter of its block and of the one before.  Its modes, which say which of
    the two blocks a packet has, are the last its setup holds: their number in 6 bits, 41 for each, and a bit that ends
    it."""
    sizes, bits = (1 << (heads[0][28] & 15), 1 << (heads[0][28] >> 4)), int.from_bytes(heads[2], 'little')
    top, modes = bits.bit_length() - 1, 0
    for n in range(1, 65):
        at = top - 41 * n
        if at < 6 or bits >> at + 1 & 0xFFFFFFFF or bits >> at + 33 & 0xFF > 63:  # (its window and transform are 0)
            break
        modes = n if bits >> at - 6 & 63 == n - 1 else modes
    blocks = [sizes[bits >> top - 41 * (modes - k) & 1] for k in range(modes)]
    mask, before = (1 << (modes - 1).bit_length()) - 1, 0

    def samples(packet):
        nonlocal before
        now = blocks[packet[0] >> 1 & mask]
        both, before = before + now if before else 0, now
        return both // 4

    return samples


def _opus_samples(packet):
    """How many samples at 48 kHz a packet of Opus holds, by its first byte or two (RFC 6716, 3.1 and 3.2)."""
    kind, frames = packet[0] >> 3, packet[0] & 3
    each = (480, 960, 1920, 2880)[kind & 3] if kind < 12 else 480 << (kind & 1) if kind < 16 else 120 << (kind & 3)
    return each * (1 if not frames else 2 if frames < 3 else packet[1] & 63)


def _ogg_seconds(m):
    """An Ogg's length by its last page's position, which counts the samples to its end: Vorbis's and FLAC's at the
    stream's rate, Opus's at 48 kHz with the first of them skipped (RFC 7845, 4), where each page's position is the
    count of the samples its packets and those before them hold.  All may lie later by as much as the first does, where
    the stream begins late (Vorbis I, A.2: FFmpeg writes one so that it encoded from the middle of another file); none
    begins before 0, whose sound there some decoders leave out and others give.  The last page of all may count fewer,
    by less than its last packet holds: what its encoder added to fill that packet (but for FLAC, whose packets are
    filled by none)."""
    heads, samples, rate, skip, headed = [], None, 0, 0, None
    held, begins, position, ended = 0, None, 0, False
    for packet, where in _ogg_packets(m):
        if ended:  # more after the page that ends it
            return None
        if not heads:
            if packet[:7] == b'\x01vorbis':
                rate, headed = struct.unpack_from('<I', packet, 12)[0], lambda x: x[0] & 1
            elif packet[:8] == b'OpusHead':
                rate, skip, headed = 48000, struct.unpack_from('<H', packet, 10)[0], lambda x: x[:4] == b'Opus'
                samples = _opus_samples
            elif packet[:5] == b'\x7fFLAC' and packet[9:13] == b'fLaC':
                rate, headed = int.from_bytes(packet[27:35], 'big') >> 44, lambda x: x[0] != 0xFF
                samples = _flac_samples
            else:
                return None
        if headed(packet):
            heads.append(packet if len(heads) < 3 else None)
            continue
        samples = samples or _vorbis_samples(heads)
        last = samples(packet)
        held += last
        if where is not None:
            position, ended = where
            if begins is None:
                begins = 0 if ended else position - held
            position -= begins
            padded = ended and held - last < position < held and samples is not _flac_samples
            if begins < 0 or position != held and not padded:
                return None
    return (position - skip) / rate


MP3_RATES = {3: (44100, 48000, 32000), 2: (22050, 24000, 16000), 0: (11025, 12000, 8000)}  # by the version's two bits
MP3_KBPS = {  # layer III's bit rates, of version 1 and of 2 and 2.5 (ISO/IEC 11172-3, 2.4.2.3; 13818-3, 2.4.2.3)
    True: (32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320),
    False: (8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160),
}


def _mp3_frame(m, at):
    """(its bytes, its samples, its rate, whether it is mono, whether it is of version 1) of the MPEG audio layer III frame
    that begins at `at`, or None."""
    h = m[at : at + 4]
    if len(h) < 4 or h[0] != 0xFF or h[1] & 0xE6 != 0xE2:
        return None
    version, bits, rate = h[1] >> 3 & 3, h[2] >> 4, h[2] >> 2 & 3
    if version == 1 or not 0 < bits < 15 or rate == 3:
        return None
    first, hz = version == 3, MP3_RATES[version][rate]
    samples = 1152 if first else 576
    size = samples // 8 * MP3_KBPS[first][bits - 1] * 1000 // hz + (h[2] >> 1 & 1)
    return size, samples, hz, h[3] >> 6 == 3, first


def _mp3_start(m, at):
    """Where the first of two frames in a row begins, past the tags at `at` and up to 64 KB of bytes that are no frame
    (some files begin with such, and one cut out of another begins inside a frame), or None."""
    at = _after_tags(m, at)
    for i in range(at, min(len(m), at + 65536)):
        if m[i] == 0xFF and (frame := _mp3_frame(m, i)) and _mp3_frame(m, i + frame[0]):
            return i
    return None


def _mp3_seconds(m):
    """An MP3's frames, counted, by the samples of each at its rate, less the delay its encoder noted in the first (the
    Xing or Info header), which a player leaves out, and the padding where the frames it counted there are all held: one
    cut short holds fewer.  None where it holds more, or others at another rate or after bytes that are none: another
    file joined to it, whose own delay and padding decoders treat each in their way."""
    at = _mp3_start(m, 0)
    if at is None:
        return None
    size, _, rate, mono, first = _mp3_frame(m, at)
    head = at + 4 + ((17 if mono else 32) if first else (9 if mono else 17))
    count = noted = delay = padding = 0
    if m[head : head + 4] in (b'Xing', b'Info'):
        flags = m[head + 7]
        noted = int.from_bytes(m[head + 8 : head + 12], 'big') if flags & 1 else 0
        encoder = head + 8 + 4 * bool(flags & 1) + 4 * bool(flags & 2) + 100 * bool(flags & 4) + 4 * bool(flags & 8)
        if m[encoder : encoder + 4] in (b'LAME', b'Lavf', b'Lavc'):
            # its delay and its padding, twelve bits each, and the 529 samples that a decoder itself is late by
            both = int.from_bytes(m[encoder + 21 : encoder + 24], 'big')
            delay, padding = (both >> 12) + 529, max(0, (both & 0xFFF) - 529)
        at += size
    elif m[at + 36 : at + 40] == b'VBRI':
        at += size
    held = 0  # samples
    while count < MOST and (frame := _mp3_frame(m, at)) is not None and frame[2] == rate:
        count, held, at = count + 1, held + frame[1], at + frame[0]
    if 0 < noted < count or _mp3_frame(m, at) is not None or _mp3_start(m, at) is not None:
        return None
    return (held - delay - (padding if noted == count else 0)) / rate


def _own_frames(path, rate):
    """The frames at `rate` of the length a file tells itself (header_seconds), or None."""
    told = header_seconds(path)
    return None if told is None else math.ceil(told * rate - 1e-6)


def _fitted(frames, own, rate):
    """The frames a file decoded to `frames` of them holds: as many as it tells itself (`own`), by which the readers of
    the score go (a loop of one kept another time than they said).  What the decoder gave past them is its encoder's
    padding (up to 40 ms of a short Ogg or MP3), and what it left out at the end is silent, up to FIT (16 ms where
    FFmpeg cannot give an Ogg whole: _whole); where it gave still fewer, of a file with damage inside, the decoder's."""
    return frames if own is None or own - frames > FIT * rate else own


def _whole(path, kind, cfg):
    """The options with which FFmpeg gives every frame an Ogg Vorbis holds, its padding after them: as it trims the end
    itself, up to 16 ms of a short one's last sound were missing.  They need its libvorbis decoder (its own gives frames
    before the first one so: sf2.decode_stream); an FFmpeg without one trims, as it does any other format."""
    from . import sf2

    with open(path, 'rb') as f:
        head = f.read(27 + 255 + 7)  # an Ogg's first page: its header, the lengths of its segments, the packet's name
    vorbis = kind == 'ogg' and len(head) > 26 and head[27 + head[26] :][:7] == b'\x01vorbis'
    whole = vorbis and sf2.has_libvorbis(cfg['ffmpeg']['path'])
    return ['-flags2', '+skip_manual', '-c:a', 'libvorbis'] if whole else []


def file_seconds(path, cfg=None):
    """A clip file's length in seconds as the render plays it: a WAV's from its header; another format's through the
    configured FFmpeg, by the length it tells itself where the two are about alike (_fitted); None where neither can say
    (no configuration given for a compressed file)."""
    path = Path(path)
    if path.suffix.lower() == '.wav':
        s = wav_seconds(path)
        if s is not None:
            return s
    if cfg is None:
        return None
    kind, most, own = FORMATS[path.suffix.lower()], int(MAX_SECONDS * 48000), _own_frames(path, 48000)
    with _as_wav(path, kind, cfg, 48000, most, own, ['-ac', '1']) as (_, _, _, frames):
        return _fitted(frames, own, 48000) / 48000


def decode(path, cfg, rate=RATE, span=(0, None)):
    """A clip file as float32 stereo at the render's rate, the frames `span` names of it (first, last; None: to its
    end): a WAV at that rate read directly; another rate, FLAC, Ogg and MP3 through the configured FFmpeg, held to the
    demuxer of the file's own format and to MAX_SECONDS, and stopped after the span's last frame (a short cue from a
    recording longer than a piece stopped the render: the whole of it was decoded, and read as a render's own file).
    Its end is where the file tells it is (_fitted), what the decoder left out there silent.  A mono file plays in both
    channels at its own level, whatever its format and rate: FFmpeg decodes it with its own channel, since its upmix to
    two puts each 3 dB down (its centre mix level), and a mono WAV read directly was not; a file of more than two
    channels is mixed down to two by FFmpeg."""
    import numpy as np

    from . import audio

    path = Path(path)
    kind = FORMATS[path.suffix.lower()]
    if kind == 'wav':
        try:
            mapped, _ = audio.read_wav(path)
            x = np.array(mapped[span[0] : span[1]], dtype=np.float32, copy=True)
            del mapped
            return np.repeat(x, 2, axis=1) if x.shape[1] == 1 else x
        except ValueError:
            pass  # another rate, encoding or number of channels, or longer than a render: FFmpeg, as a compressed file
    if cfg is None:
        raise ValueError(
            f'{path.name}: a {kind} file (or a WAV at another rate than {rate}, or of more than two channels) is read '
            'through FFmpeg: give --config'
        )
    most, own = int(MAX_SECONDS * rate), _own_frames(path, rate)
    if span[1] is not None:
        most = min(most, max(1, span[1] if own is None else min(span[1], own)))
    mix = []
    while True:
        with _as_wav(path, kind, cfg, rate, most, own, mix) as (out, channels, at, frames):
            if channels > 2 and not mix:  # decoded again, mixed down to two
                mix = ['-ac', '2']
                continue
            last = _fitted(frames, own, rate)
            last = last if span[1] is None else min(last, span[1])
            mapped = np.memmap(out, dtype='<f4', mode='r', offset=at, shape=(frames, channels)) if frames else None
            x = np.array(np.zeros((0, 2)) if mapped is None else mapped[span[0] : last], dtype=np.float32, copy=True)
            del mapped  # (Windows refuses to remove a file still mapped)
        x = np.repeat(x, 2, axis=1) if x.shape[1] == 1 else x
        short = last - span[0] - len(x)
        return np.concatenate([x, np.zeros((short, 2), dtype=np.float32)]) if short > 0 else x


@contextlib.contextmanager
def _as_wav(path, kind, cfg, rate, most, own, extra):
    """The file decoded by the configured FFmpeg to a float32 WAV at `rate` in a private folder, gone after: (the WAV, its
    channels, where its data begins, its frames).  Its own channels, unless `extra` says other.  The command is this
    module's own: audio.ffmpeg reads the tools' own WAVs and nothing else.  The file is read as the format its extension
    names and as no other, from the disk alone, its first audio stream only (a cover picture is a stream too), its first
    `most` frames at most, counted as they are written (stopped by the clock instead, an Ogg, whose first frame is
    stamped a few milliseconds late, came as much short), and no tag of it goes on.  One that tells its length (`own`)
    is given whole where FFmpeg can (_whole): of two joined, the first one's padding would come before the second."""
    from . import audio

    whole = [] if own is None else _whole(path, kind, cfg)
    with tempfile.TemporaryDirectory(dir=str(Path(cfg.get('work_tmp') or tempfile.gettempdir()))) as tmp:
        out = Path(tmp) / 'clip.wav'
        audio.run(
            [cfg['ffmpeg']['path'], '-hide_banner', '-nostdin', '-y', '-threads', '1', '-filter_threads', '1']
            + ['-protocol_whitelist', 'file,pipe', *whole, '-f', kind, '-i', path]
            + ['-map', '0:a:0', '-af', f'aresample={rate},atrim=end_sample={most}', '-ar', rate, *extra]
            + ['-map_metadata', -1, '-map_chapters', -1, '-c:a', 'pcm_f32le', out],
            out.parent,
            out.stem,
        )
        found = _wav_header(out)  # (not audio.read_wav, which takes nothing longer than a render)
        if found is None or found[0] != 3 or found[2] != rate or found[3] != 4 * found[1]:
            raise ValueError('FFmpeg wrote no float32 WAV of it')
        yield out, found[1], found[4], found[5] // found[3]


def dependencies(t, cfg):
    """What a clips take depends on beside the part (its clips' timing and edits are in it): each file's SHA-256 in the
    clips' order (check_files found each file to be the one its clip names), the decoder (FFmpeg's SHA-256: every take
    names it, since a WAV at another rate is read through it too, which its name does not tell), and this module's
    code.  No path."""
    return {
        'files': [c['sha256'] for c in t['clips']],
        'decoder': (cfg.get('ffmpeg') or {}).get('sha256') if isinstance(cfg, dict) else None,
        'code': code(),
    }


def _uses(t):
    """[(clip, whether no later clip plays its file)] of a clips part, in order: a decoded file is held to its last."""
    last = {c['sha256']: k for k, c in enumerate(t['clips'])}
    return [(c, last[c['sha256']] == k) for k, c in enumerate(t['clips'])]


def _played(t, sha):
    """(first, last) second of a file that a part's clips play of it, from the earliest to the latest; last is None where
    one plays it to its end."""
    spans = [c['trim'] if 'trim' in c else (0, None) for c in t['clips'] if c['sha256'] == sha]
    return min(a for a, _ in spans), None if any(b is None for _, b in spans) else max(b for _, b in spans)


def _said(e):
    """An error in one line.  Of FFmpeg's log its first, which says what is wrong with the file (those after it say that
    it could not be opened), without the log's heading and the address FFmpeg puts before a line."""
    line = next((x for x in str(e).splitlines() if x.strip()), type(e).__name__)
    return files.one_line(re.sub(r'^(\w+ failed \(-?\d+\): )?(\[[^]]* @ \w+\] )*', '', line))[:300]


def decoded_bytes(t):
    """About the most bytes a clips part's decoded files hold at once (float32 stereo at the render's rate), each held
    to the last clip that plays it: a WAV's by its header (one of whole numbers is read whole); another format's by what
    the clips' trims play of it, or by its size, 24 times it (an MP3 at 128 kbit/s; a better one is fewer times its
    size), an hour's at most.  Read inside `reading`; 0 outside it."""
    ctx = _READING.get()
    if ctx is None or ctx.folder is None:
        return 0
    held, most = {}, 0
    for c, last in _uses(t):
        if c['sha256'] not in held:
            path = ctx.folder / Path(*c['file'].split('/'))
            seconds, (first, end) = _by_header(c, ctx), _played(t, c['sha256'])
            if seconds is None and end is not None:
                seconds = end - first
            size = files.lstat(path).st_size if files.regular_file(path) else 0
            held[c['sha256']] = min(MAX_SECONDS * 384000, 24 * size if seconds is None else seconds * 384000)
        most = max(most, sum(held.values()))
        if last:
            del held[c['sha256']]
    return most


def take_rows(t, record, gain_db=0.0):
    """The rows of a clips take's record (render's, kept as clips.json in its cache entry), each with the base name its
    clip's file has in this project (a take is kept when a file is renamed) and `silent` where nothing of it is heard at
    the part's level (`gain_db`, what the render raised the take by); None where the record is not there or not of its
    form, and the take is then made again."""
    rows = record.get('clips') if isinstance(record, dict) else None
    number = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool)
    if not isinstance(rows, list) or not all(
        isinstance(r, dict)
        and type(r.get('clip')) is int
        and 0 <= r['clip'] < len(t['clips'])
        and number(r.get('start'))
        and number(r.get('end'))
        and number(r.get('peak'))
        for r in rows
    ):
        return None
    name = lambda k: Path(t['clips'][k]['file']).name
    return [
        {'clip': r['clip'], 'file': name(r['clip']), 'start': r['start'], 'end': r['end']}
        | ({'cut': True} if r.get('cut') else {})
        | ({'silent': True} if r['peak'] * 10 ** (gain_db / 20) < SILENT else {})
        for r in rows
    ]


def unheard(spans):
    """{part: [{'clip', 'file'}]} of the clips of which nothing is heard, from a render's rows (take_rows') by part: a
    recording of silence, one trimmed past its sound, or one far under the part's others."""
    out = {tid: [{k: r[k] for k in ('clip', 'file')} for r in rows if r.get('silent')] for tid, rows in spans.items()}
    return {tid: rows for tid, rows in out.items() if rows}


def past(spans):
    """["part.clips[k] (file)"] of the clips that a render's file ends in the middle of, from its rows (take_rows') by part:
    they are cut there, their own ends unheard."""
    return [
        f'{tid}.clips[{r["clip"]}] ({r["file"]})'
        for tid, rows in spans.items()
        for r in rows
        if r.get('cut') and not r.get('silent')
    ]


def render(t, clock, folder, cfg, out, frames, rate=RATE):
    """The part's take: each clip decoded, trimmed, looped until its `until`, faded, given its gain and placed at its
    start on the played clock, summed into float32 stereo of exactly `frames`, written to `out`.  The gains are the
    balance among the clips, so each is taken from that of the clip that is loudest there (a quiet recording at -18 dB,
    alone or with one of silence at 0 dB beside it, needed more gain than a part may be given, and stopped the render
    its level sets).  Returns its record: each clip's span in seconds (take_rows adds its file's name; the render keeps
    them for analyze, still and video), `cut` where the take ends before the clip does, and the highest sample of it
    that is heard (`peak`)."""
    import numpy as np

    from . import audio

    take = np.zeros((frames, 2), dtype=np.float32)
    record = []
    decoded = {}
    ctx = _READING.get()
    top = max((c.get('gain_db', 0) for c in t['clips']), default=0)
    for k, (c, last) in enumerate(_uses(t)):
        sha, x, y = c['sha256'], None, None  # (the clip before is let go before the next file is decoded)
        path, where = Path(folder) / Path(*c['file'].split('/')), f'{t["id"]}.clips[{k}]'
        if sha not in decoded:
            first, end = (None if v is None else int(round(v * rate)) for v in _played(t, sha))
            with _named(c, where):
                decoded[sha] = first, decode(path, cfg, rate, (first, end))
            if ctx is not None and (first, end) == (0, None):  # its length, for the parts that duck to it
                ctx.known.setdefault((sha, True), len(decoded[sha][1]) / rate)
        first, x = decoded.pop(sha) if last else decoded[sha]  # let go with the last clip that plays it
        if 'trim' in c:
            a, b = (int(round(v * rate)) - first for v in c['trim'])
            if b > len(x):
                with _named(c, where):
                    whole = (first + len(x)) / rate if len(x) else file_seconds(path, cfg) or 0.0
                raise ValueError(_past_end(where, c['trim'][1], whole))
            x = x[a:b]
        if not len(x):
            continue
        start = seconds_at(c['at'], clock)
        y = x
        if 'loop' in c:
            until = seconds_at(c['loop']['until'], clock)
            need = looped(max(0, int(round((until - start) * rate))), len(x), SLIVER * rate)
            y = np.tile(x, (-(-need // len(x)), 1))[:need]
        y = y * np.float32(10 ** ((c.get('gain_db', 0) - top) / 20))
        # each fade a straight line over its own length, from `fade_in_from` (0) and to `fade_out_to` (0); one longer
        # than the clip is the part of that line the clip holds
        fi, fo = int(round(c.get('fade_in', 0) * rate)), int(round(c.get('fade_out', 0) * rate))
        if fi:
            n = min(fi, len(y))
            y[:n] *= np.linspace(c.get('fade_in_from', 0), 1, fi, endpoint=False, dtype=np.float32)[:n, None]
        if fo:
            n = min(fo, len(y))
            y[len(y) - n :] *= np.linspace(1, c.get('fade_out_to', 0), fo, endpoint=True, dtype=np.float32)[
                fo - n :, None
            ]
        at = int(round(start * rate))
        if at >= frames:
            continue
        end = min(frames, at + len(y))
        heard = y[: end - at]
        take[at:end] += heard
        peak = max(float(heard.max()), -float(heard.min())) if len(heard) else 0.0
        record.append({'clip': k, 'start': round(at / rate, 6), 'end': round(end / rate, 6), 'peak': peak})
        if at + len(y) > frames + rate // 1000:  # it plays on where the take ends
            record[-1]['cut'] = True
    loud = max(record, key=lambda r: r['peak'], default=None)
    up = top - t['clips'][loud['clip']].get('gain_db', 0) if loud and loud['peak'] > 0 else 0
    if up:
        take *= np.float32(10 ** (up / 20))
        for r in record:
            r['peak'] *= 10 ** (up / 20)
    if not np.isfinite(take).all():
        raise ValueError(f'{t["id"]}: its clips gave samples that are not finite')
    audio.write_wav(out, take)
    return {'clips': record}


def need_notes(t, does):
    """Refuse a part that plays audio files where a command works on a part's notes; `does` says what it does."""
    if audio_part(t):
        raise ValueError(f'{t["id"]} plays audio files and holds no notes: {does}')


def leave_out_line(project):
    """The line a command that writes no audio says for each clips part it leaves out (export-midi, the MIDI)."""
    parts = [t['id'] for t in project.get('tracks') or [] if t.get('engine') == 'clips']
    return (
        f'Left out: {", ".join(parts)}, which {"plays" if len(parts) == 1 else "play"} audio files and '
        f'{"holds" if len(parts) == 1 else "hold"} no notes.'
        if parts
        else ''
    )
