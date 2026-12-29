"""SFZ files read as a documented subset (the SFZ format documentation, sfzformat.com): the regions of
SFZ 1 with their key and velocity ranges and crossfades, pitch centre, tune and transpose, volume, offset and end, loop
mode and points, amplitude envelope, and group and off_by, under the headers and directives that carry their defaults
(<control> default_path, <global>, <master>, <group>, #define, #include; <master> is ARIA's level between <global> and
<group>, found in the official legato tutorial's programs).  What else decides whether a region plays, and how loud
(LOGIC: its trigger, controllers, round robins, key switches, velocity curve), is kept with it, and each controller's
value as the instrument loads (set_ccN): soundbank.py sfz judges them.  Every other header and opcode is counted and
named as not used: soundbank.py sfz writes them into its receipt, so nothing of a region's sound is dropped without a
word.

Read as the documentation has it:
- a header or an opcode may follow another on a line with or without a space between;
- a comment is // to the line's end or /* ... */, whichever begins first (a /* inside a line comment starts nothing);
- `key` sets lokey, hikey and pitch_keycenter where it stands; a pitch_keycenter its own header sets wins (ARIA);
- default_path holds for the regions after its <control> until the next <control>, which resets it (ARIA);
- an #include and a sample are named from the main file's folder, not an included file's ("the SFZ is interpreted as
  if it was in the main SFZ file's path"); both must lie inside the root, reached through no link or junction;
- a #define or an #include may follow a header, an opcode or another of them on its line, an #include with a space
  before its name or none, and what stands after it is read on (as sfizz 1.2.3 takes it).

The format's site states that SFZ files may be created, used and distributed free of charge for free or commercial
applications; this reads such text and hands the regions to the bank builder."""

import codecs
import os
import re
import unicodedata
from collections import Counter
from pathlib import Path, PurePosixPath

from . import files

HEADERS = ('control', 'global', 'master', 'group', 'region')
REGION = {
    'sample',
    'lokey',
    'hikey',
    'key',
    'pitch_keycenter',
    'lovel',
    'hivel',
    'tune',
    'transpose',
    'volume',
    'offset',
    'end',
    'loop_mode',
    'loop_start',
    'loop_end',
    'ampeg_delay',
    'ampeg_attack',
    'ampeg_hold',
    'ampeg_decay',
    'ampeg_sustain',
    'ampeg_release',
    'group',
    'off_by',
    'xfin_lokey',
    'xfin_hikey',
    'xfout_lokey',
    'xfout_hikey',
    'xfin_lovel',
    'xfin_hivel',
    'xfout_lovel',
    'xfout_hivel',
}
# What decides whether a region plays, beside its keys and velocities (the documentation's region logic, and a
# controller's crossfade, silent at one end), and how loud each velocity is.  Kept with the region, and counted as not used
# all the same: soundbank.py judges it, while the sfizz engine's program plays every region and asks only whether an
# instrument holds any.
LOGIC = re.compile(
    r'trigger|(on|start)_(lo|hi)cc\d{1,3}|(xf(in|out)_)?(lo|hi)cc\d{1,3}|xf_cccurve'
    r'|(lo|hi)(bend|chanaft|polyaft|prog|chan|bpm|rand)|seq_(length|position)'
    r'|sw_(lokey|hikey|last|lolast|hilast|down|up|previous|default)|amp_vel(track|curve_\d{1,3})'
)
SET_CC = re.compile(r'set_cc(\d{1,3})')  # under <control>: the controller's value as the instrument loads
ZEROS = re.compile(r'(?<=cc)0+(?=\d)|(?<=curve_)0+(?=\d)')  # locc004 is locc4, amp_velcurve_007 amp_velcurve_7
ALIASES = {'loopmode': 'loop_mode', 'loopstart': 'loop_start', 'loopend': 'loop_end'}  # SFZ 1's spellings of v2's names
CONTROL = {'default_path'}
MAX_DEPTH = 32  # SFZ files open at once, the main file one of them, as in sfizz 1.2.3: an #include of itself stops here
MAX_INCLUDES = 4_000  # files an SFZ may pull in, each time counted (32 in all refused a piano of 60)
MAX_BYTES = 4_000_000  # the SFZ text with its includes, and again once its #define names are replaced
MAX_NAME = 32_767  # an #include's name once its #define names are replaced: Windows' longest path
MAX_NAMED = 100  # #define names one within another's value: one that names itself stops here
DIRECTIVE = re.compile(r'(?:^|(?<=[\s>"]))(?=#(?:define|include)\b)')  # where sfizz takes one: a line's start, or after
# a header, an opcode or another directive on the line
INCLUDE = re.compile(r'#include[ \t]*"([^"]+)"')
DEFINE = re.compile(
    r'\s*#define[ \t]*(\$\w+)[ \t]*(\S*)(.*)', re.S | re.A
)  # a name, its value (one word), the line's rest
NAMED = re.compile(r'\$\w+', re.A)
NAMES = {'c': 0, 'd': 2, 'e': 4, 'f': 5, 'g': 7, 'a': 9, 'b': 11}


def none(value):
    """Whether an SFZ value is -1, however it is written: no key, no key switch, a sample that does not play."""
    return re.fullmatch(r'-0*1', str(value).strip()) is not None


def key(value, where):
    """A MIDI key from a number or an SFZ note name (c4 is 60; c#4 and db4 are 61)."""
    v = value.strip().lower()
    if re.fullmatch(r'[+-]?\d+', v):
        k = int(v)
    else:
        m = re.fullmatch(r'([a-g])([#b]?)(-?\d)', v)
        if not m:
            raise ValueError(f'{where}: {value!r} is no key (a MIDI number or a note name such as c4, c#4 or eb3)')
        k = 12 * (int(m[3]) + 1) + NAMES[m[1]] + {'#': 1, 'b': -1, '': 0}[m[2]]
    if not 0 <= k <= 127:
        raise ValueError(f'{where}: key {value!r} is outside 0-127')
    return k


def below(root, start, name, what, listed=None):
    """root/start/name walked one name at a time from the root: '..' goes back up, never above the root, and no name
    on the way is a link or a junction (CWE-59), so nothing the file names is read from outside the root.  Each name is
    taken as its folder lists it (spelled)."""
    text = name.replace('\\', '/')
    if text.startswith('/') or ':' in text:  # a drive, or on Windows a file's stream (a:b.wav)
        raise ValueError(
            f"{what} {name!r}: a path from a drive's root, or with a colon, is not taken; name it from the .sfz file's folder"
        )
    listed = {} if listed is None else listed
    path = Path(root)
    for part in (*start, *PurePosixPath(text).parts):
        if part == '..':
            if path == Path(root):
                raise ValueError(f'{what} {name!r} leads out of --root {root}')
            path = path.parent
        elif part not in ('', '.'):
            path = path / spelled(path, part, listed)
            if (path,) not in listed:  # looked at once for the file being read: a drum kit names 9,000 samples
                listed[(path,)] = files.linked(path)
            if listed[(path,)]:
                raise ValueError(
                    f'{what} {name!r}: {path.relative_to(root).as_posix()} is a link or a junction; the build opens none below its root'
                )
    return path


def _fold(name):
    return unicodedata.normalize('NFC', name).casefold()


def spelled(folder, part, listed):
    """`part` as `folder` lists it: itself where it is listed, else the one name there that differs from it only in case
    or Unicode form, else itself (then no file is found by it).  SFZ files made where case does not count name PIANO.WAV
    for Piano.wav: Windows and macOS find it, and the build, which looks a sample up by its listed name, did not;
    taken so on every system, an instrument reads alike everywhere.  `listed` keeps each folder's
    names for the file being read."""
    names = listed.get(folder)
    if names is None:
        try:
            entries = os.listdir(folder)
        except OSError:  # no folder there: the name stays as written and is reported where it is used
            entries = []
        folded = {}
        for entry in entries:
            folded.setdefault(_fold(entry), []).append(entry)
        names = listed[folder] = (set(entries), folded)
    exact, folded = names
    if part in exact:
        return part
    alike = folded.get(_fold(part), [])
    return alike[0] if len(alike) == 1 else part


def _parts(line):
    """The line in the order ARIA and sfizz read it: ('text', words), ('include', name) and ('define', name, value).  A
    #define's value is one word; what follows it on the line is read on, as what follows an #include is."""
    for part in DIRECTIVE.split(line):
        include, define = INCLUDE.match(part), DEFINE.match(part)
        if include:
            yield 'include', include[1], None
            part = part[include.end() :]
        elif define:
            yield 'define', define[1], define[2]
            part = define[3]
        yield 'text', part, None


def _named(text, defines, most, grown):
    """`text` with the names that #define gave replaced by their values as ARIA and sfizz replace them: after each $ the
    shortest name known ($mic before $mic2), and again while one is left, a name within another's value (`#define $part
    $folder/high.inc`; gone through once, $folder stayed in the file's name).  Where a step would pass `most` characters
    it stops before it grows, saying `grown`: names doubling at each step made a name of 4 MB from 1 KB."""
    lengths = sorted({len(k) for k in defines}) if '$' in text else ()
    for _ in range(MAX_NAMED):
        out, at, size = [], 0, len(text)
        for m in NAMED.finditer(text):
            name = next((m[0][:k] for k in lengths if m[0][:k] in defines), None)
            if name is not None:
                out += [text[at : m.start()], defines[name]]
                at, size = m.start() + len(name), size + len(defines[name]) - len(name)
        if not out:
            return text
        if size > most:
            raise ValueError(grown)
        text = ''.join(out) + text[at:]
    raise ValueError(f'#define names more than {MAX_NAMED} deep in one another (or one that names itself)')


def _text(path, root, start, seen, size, listed, defines, depth=1):
    """The file's text with each #include pulled in (named from the main file's folder, `start` below the root),
    comments left out and each #define on a line of its own, for _tokens; the size is counted before a file is read, so
    none is taken whole to learn it is too large.  A file's byte order mark is read as one (it hid a first-line #include
    or #define, and the regions it brought were left out); an #include's name takes the #define names before it ("$part",
    as sfizz takes it).  One after a header or an opcode was passed over, and so was what stood after one: `<group>
    #include "low.sfz"` lost its regions."""
    if depth > MAX_DEPTH:
        raise ValueError(
            f'{path.name}: SFZ files more than {MAX_DEPTH} deep through #include (or one that includes itself)'
        )
    if len(seen) >= MAX_INCLUDES:
        raise ValueError(f'{path.name}: more than {MAX_INCLUDES:,} SFZ files through #include')
    size[0] += path.stat().st_size
    if size[0] > MAX_BYTES:
        raise ValueError(f'{path.name}: more than {MAX_BYTES:,} bytes of SFZ text with its includes')
    seen.append(path)
    # // to the line's end, or /* ... */, whichever begins first; a block comment keeps its line breaks
    text = re.sub(
        r'//[^\n]*|/\*.*?\*/',
        lambda m: '' if m[0].startswith('//') else ' ' + '\n' * m[0].count('\n'),
        path.read_bytes().decode('utf-8-sig', 'replace'),
        flags=re.S,
    )
    out = []
    for kind, part, value in (x for line in text.split('\n') for x in _parts(line)):
        if kind != 'include':
            if kind == 'define':
                defines[part] = value
                part = f'#define {part} {value}'  # in the text too: _tokens replaces the names in the opcodes after it
            out.append(part)
            continue
        # no system takes a path this long
        grown = f'{path.name}: #include "{part}" grows past {MAX_NAME:,} characters once its #define names are replaced'
        name = _named(part, defines, MAX_NAME, grown)
        target = below(root, start, name, f'{path.name}: #include', listed)
        if not target.is_file():
            raise ValueError(
                f'{path.name}: #include "{part}"' + (f' ({name})' if name != part else '') + ' names no file'
            )
        out.append(_text(target, root, start, seen, size, listed, defines, depth + 1))
    return '\n'.join(out)


def _tokens(text):
    """('h', header) and ('o', opcode, value) in order, each #define's $name replaced in the lines after it (the text
    then bounded again: a chain of names doubling at each step grew a 391-byte file a thousandfold); a value runs to
    the next opcode or header (a sample's path may hold spaces)."""
    defines, tokens, grown = {}, [], 0
    past = f'more than {MAX_BYTES:,} characters of SFZ text once its #define names are replaced'
    for line in text.split('\n'):
        m = DEFINE.match(line)
        if m:
            defines[m[1]] = m[2]
            continue
        line = _named(line, defines, MAX_BYTES - grown, past)
        grown += len(line)  # the text so far, replaced: lines after a grown one count too (3.9 MB made 7.8)
        if grown > MAX_BYTES:
            raise ValueError(past)
        marks = sorted(
            [(mm.start(), mm.end(), 'h', mm[1]) for mm in re.finditer(r'<(\w+)>', line)]
            + [(mm.start(), mm.end(), 'o', mm[1]) for mm in re.finditer(r'(?:(?<=[\s>])|^)(\w+)=', line)]
        )
        for k, (at, after, kind, name) in enumerate(marks):
            if kind == 'h':
                tokens.append(('h', name.lower(), None))
            else:
                tokens.append(
                    ('o', name.lower(), line[after : marks[k + 1][0] if k + 1 < len(marks) else len(line)].strip())
                )
    return tokens


def read(path, root, visited=None):
    """An SFZ file's regions, each with the opcodes of the <global>, <master> and <group> in force where it stands under
    its own (a later level wins; a <global> starts the masters and groups afresh, a <master> the groups), `sample` the
    path below `root` it names (from the main file's folder and the default_path in force), or None where it names a sound
    the player makes itself, `made` (*silence, *sine); the controllers' values as the instrument loads; whether it asks
    sfizz to read its samples whole (hint_ram_based, the last one's word; None where that is not sure, for sfizz 1.2.3
    passes over the whole line a byte order mark stands in); and what was not used: {'regions': [...],
    'set_cc': {number: value}, 'read_whole': False, 'not_used': {'headers': {...}, 'opcodes': {...}}}.  The file itself
    lies inside `root`.  With `visited` (the sfizz engine), that list is given every SFZ file the text was read
    from, an #include as often as it was pulled in."""
    # the file named, and each folder between the root and it, no link (the root itself may be one, resolved once): a
    # link resolved first was never seen, nor one behind a root resolved before it came here
    # (the command resolved it), so the file is named from the root as given or as resolved, or refused
    given, top = Path(path).absolute(), Path(root).absolute()
    if files.linked(given):
        raise ValueError(f'{given.name} is a link or a junction; give the .sfz file itself')
    real = top.resolve()
    base = next((b for b in (top, real) if given.is_relative_to(b)), None)
    if base is None:
        raise ValueError(
            f'{given.name} lies outside --root {top}: name the .sfz file by a path inside the root, which holds it and '
            'everything it names'
        )
    for p in list(given.relative_to(base).parents)[:-1]:
        if files.linked(base / p):
            raise ValueError(
                f'{given.name}: {p.as_posix()} is a link or a junction; the build opens none below its root'
            )
    root, path = real, given.resolve()
    if not path.is_relative_to(root):
        raise ValueError(
            f'{path.name} lies outside --root {root}: the root holds the .sfz file and everything it names'
        )
    start = path.parent.relative_to(root).parts
    listed = {}  # each folder's names, for the names the file gives in another case (spelled)
    control, glob, master, group, region, regions, current, own = {}, {}, {}, {}, None, [], None, set()
    not_headers, not_opcodes, set_cc, hints = Counter(), Counter(), {}, []
    seen = []
    for kind, name, value in _tokens(_text(path, root, start, seen, [0], listed, {})):
        if kind == 'h':
            if region is not None:
                regions.append(region)
                region = None
            current, own = (name if name in HEADERS else 'skip'), set()
            if current == 'skip':
                not_headers[name] += 1
            elif name == 'control':
                control = {}
            elif name == 'global':
                glob, master, group = {}, {}, {}
            elif name == 'master':
                master, group = {}, {}
            elif name == 'group':
                group = {}
            elif name == 'region':
                region = {**glob, **master, **group, 'default_path': control.get('default_path', '')}
            continue
        name = ZEROS.sub('', ALIASES.get(name, name))
        if current == 'control' and name in CONTROL:
            control[name] = value
        elif current in ('global', 'master', 'group', 'region') and (name in REGION or LOGIC.fullmatch(name)):
            level = {'global': glob, 'master': master, 'group': group, 'region': region}[current]
            if name == 'key':
                level.update(lokey=value, hikey=value)
                if 'pitch_keycenter' not in own and not none(value):  # -1 is no key: a region no key plays
                    level['pitch_keycenter'] = value
            else:
                level[name] = value
            own.add(name)
            if name not in REGION:
                not_opcodes[name] += 1
        else:
            m = SET_CC.fullmatch(name) if current == 'control' else None
            if m:
                set_cc[int(m[1])] = value
            if current == 'control' and name == 'hint_ram_based':
                hints.append(re.fullmatch(r'on|0*[1-9]\d*', value.strip(), re.I) is not None)
            not_opcodes[name] += 1
    if region is not None:
        regions.append(region)
    for k, r in enumerate(regions):
        if not r.get('sample'):
            raise ValueError(f'{path.name}: region {k + 1} names no sample')
        folder = r.pop('default_path')
        if r['sample'].startswith('*'):  # a sound the player makes itself (*silence, *sine): no file
            r['sample'], r['made'] = None, r['sample'].lower()
            continue
        r['sample'] = below(root, start, folder + r['sample'], f'{path.name}, region {k + 1}: sample', listed)
    if visited is not None:
        visited.extend(seen)
    sure = not hints or not any(p.read_bytes().startswith(codecs.BOM_UTF8) for p in seen)
    return {
        'regions': regions,
        'set_cc': set_cc,
        'read_whole': hints[-1:] == [True] if sure else None,
        'not_used': {'headers': dict(not_headers), 'opcodes': dict(not_opcodes)},
    }
