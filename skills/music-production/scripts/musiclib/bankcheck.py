"""Whether FluidSynth may be given a SoundFont, checked before it ever is.

FluidSynth up to 2.6.2 keeps a modulator's 16-bit destination in 8 bits and uses it as an index into a voice's 63
generators, so a destination of 63 or more can write outside them (CVE-2026-111123).  Its fix (commit d0431d3f, released
in 2.6.3) drops a modulator with `dest >= GEN_LAST`.  The check stays, since a configuration may name an older FluidSynth
(a system's: Ubuntu 24.04 ships 2.3.4), and the same bound refuses the bank here: every record of the preset and
instrument modulator tables and of the default modulators (INFO/DMOD, which FluidSynth imports the same way), whether or
not a part plays that preset, since the file is loaded whole.

FluidSynth 2.6.4, the build the setup pins since 0.18, answers three more, all open in 2.6.3.  A sample that ends one
word past the sound data (GHSA-3h4j-9xqh-rhp2), and one marked as compressed in a bank that is not of version 3
(GHSA-98rq-5q6c-cvfm), are read past their buffer by every version before it: such a bank is broken, and is refused
whatever the version.  A root key or a key number past 127 (GHSA-pxcf-p2rm-2g6g) is looked up past the end of a table by
2.6.0 to 2.6.3 alone, and the format has samples with one (255, a sound without a pitch), so a bank whose instruments
play one is refused only where the configuration's FluidSynth is one of those four, or says no version; whether a
preset's note can reach that sample is not asked (2.6.4 plays every such bank, and is the way out of all).  All three are
read in the tables FluidSynth takes, the file's first INFO, sdta and pdta lists, where sf2.read takes the last of each.

One that 2.6.3 answered needs the version too (GHSA-g4r7-g73m-843m).  A modulator on a loop's start or end lets a controller
that an ordinary score writes move the loop of a sounding note.  FluidSynth up to 2.6.2 stops holding the loop to its sample
once it has been made too short, and reads wherever it is moved next (2.3.4 crashes there).  The format allows such a
modulator, and later versions play it, so a bank with one is refused only where the configuration's FluidSynth is that old, or
says no version, whatever moves the loop and however far.

The module is kept apart from sf2.py and audio.py so that adding it changes nothing a cached synthesis depends on
(render.SYNTHESIS): a Surge take is not repeatable, so an upgrade that invalidated the cache would change a piece's sound."""

import contextlib
import re
import struct
import tempfile
from itertools import islice
from pathlib import Path

from . import audio
from .sf2 import COMPRESSED, MAX_RECORDS, MOD, PDTA, _chunks, _name, structure

GEN_LAST = 63  # FluidSynth's count of generators (include/fluidsynth/gen.h): 0 to 62 exist
# the modulator tables of each list, all read by one importer
TABLES = {b'pdta': (b'pmod', b'imod'), b'INFO': (b'DMOD',)}
# what FluidSynth's process_pdta takes, in turn
ORDER = (b'phdr', b'pbag', b'pmod', b'pgen', b'inst', b'ibag', b'imod', b'igen', b'shdr')
KEY, SAMPLE, ROOT = 46, 53, 58  # the generators of a zone's key number, its sample and its root key
LOOP = {2, 3, 45, 50}  # those of a loop's start and end, in words and in steps of 32,768
# what the format allows and some versions of FluidSynth are not safe with: the first and the last of them, and what they do
LOOKS_UP = (2, 6, 0), (2, 6, 3), '2.6.0 to 2.6.3 looks that up past the end of a table (GHSA-pxcf-p2rm-2g6g)'
LOOPS = (0, 0, 0), (2, 6, 2), 'up to 2.6.2 can then read past the sound data (GHSA-g4r7-g73m-843m)'
# the line of FluidSynth's --version that names the library it plays with; another program's lines may come before it
NUMBER = r'(\d+)\.(\d+)\.(\d+)'
SAYS = re.compile(f'^FluidSynth runtime version {NUMBER}', re.MULTILINE)


def _release(entry):
    """The FluidSynth a configuration's entry names, as (2, 6, 4): by the version it records (the pin's number, or the line a
    system's program began with), else as the program says it, its file held to its hash first: `configure` records none, and
    a system's first line can be another program's warning, whose numbers say nothing.  None where neither says one."""
    entry = entry if isinstance(entry, dict) else {}
    recorded = f'{entry.get("version")}'
    said = re.fullmatch(NUMBER, recorded) or SAYS.search(recorded)
    if said is None and isinstance(entry.get('path'), str):
        audio.verify_tool({'fluidsynth': entry}, 'fluidsynth')
        with contextlib.suppress(OSError, RuntimeError), tempfile.TemporaryDirectory(prefix='version-') as logs:
            said = SAYS.search(audio.run([entry['path'], '--version'], logs, 'fluidsynth'))
    return said and tuple(map(int, said.groups()))


def _refuse_samples(path, version, words, samples):
    """Hold the samples of a bank of `version`, with `words` 16-bit words of sound data, to the two that every FluidSynth
    before 2.6.4 reads past their buffer."""
    for name, _, end, *_, kind in samples:
        what = None
        if kind & COMPRESSED:
            if version != 3:
                what, advisory = 'is marked as compressed, which only a bank of version 3 holds', 'GHSA-98rq-5q6c-cvfm'
        elif end == words + 1:  # further past, FluidSynth leaves the sample out itself
            what, advisory = 'ends past the sound data', 'GHSA-3h4j-9xqh-rhp2'
        if what:
            raise ValueError(
                f'{path}: its sample {_name(name)!r} {what}. FluidSynth before 2.6.4 is not safe with such a bank '
                f'({advisory}), so it is not played; choose another, or ask its maker for a corrected one.'
            )


def _moved(table, dests):
    """What the modulators of `table`, by their destinations, move that some versions are not safe with: in words, and which."""
    its = f'its {table.decode()} table has a modulator on'
    if KEY in dests:
        yield f'{its} the key number, which can take it past 127', LOOKS_UP
    if dests & LOOP:
        yield f"{its} a loop's start or end, which can take it out of its sample", LOOPS


def _looked_up(tables):
    """The key 2.6.0 to 2.6.3 look up past the end of their table when the bank's instruments play, in words, or None."""
    samples, gens, bags = tables[b'shdr'][:-1], tables[b'igen'], tables[b'ibag']
    # FluidSynth takes the generators one after another and the zones' indices for their number alone: where the first
    # index is not 0, every zone lies that much earlier than its index says
    before = bags[0][0]
    for (name, first), (_, last) in zip(tables[b'inst'], tables[b'inst'][1:]):
        shared = {}  # what its global zone gives, the first where it has no sample
        for i in range(first, last):
            zone = {}
            for oper, amount in gens[bags[i][0] - before : bags[i + 1][0] - before]:
                zone[oper] = amount
                if oper == SAMPLE:  # FluidSynth takes no generator after it
                    break
            if i == first and SAMPLE not in zone:
                shared = zone
            if zone.get(SAMPLE, len(samples)) >= len(samples):  # it plays none, or one the bank does not have
                continue
            zone = {**shared, **zone}
            key, root = zone.get(KEY, 0xFFFF), zone.get(ROOT, 0xFFFF)  # signed: from 0x8000 on, none given
            if root > 0x7FFF:
                root = samples[zone[SAMPLE]][6]
            if root > 127 or 127 < key < 0x8000:
                kind = 'root key' if root > 127 else 'key number'
                return f'its instrument {_name(name)!r} plays a sample with a {kind} past 127'
    return None


def refuse_unsafe(path, fluidsynth=None):
    """Raise ValueError for a SoundFont FluidSynth is not safe with, `fluidsynth` being the configuration's entry of its
    own.  Only the bank's chunk headers and tables are read, never its sound.  A top-level chunk of odd
    size is refused too: RIFF pads it and FluidSynth's reader does not, so the two would find different tables after it
    (one inside INFO FluidSynth refuses itself).  So is a file that does not hold exactly what its RIFF header says:
    FluidSynth compares the two in 32 bits, so a file 4 GiB longer passes there, and its reader can then take tables this
    walk never reaches.  Under 4 GiB FluidSynth refuses such a file itself.  The first pdta list must begin with the nine
    tables in the order FluidSynth takes them: it counts the bytes left in 32 bits, so a table of over 2 GiB could
    otherwise stand past the list's end, where it reads on and this walk does not."""
    path, found = Path(path), []  # what some versions of FluidSynth are not safe with, in words, and which they are
    with open(path, 'rb') as f:
        head = f.read(12)
        if head[:4] != b'RIFF' or head[8:12] != b'sfbk':
            raise ValueError(f'{path}: not a SoundFont 2 file')
        end, holds = 8 + struct.unpack('<I', head[4:8])[0], path.stat().st_size
        if end != holds:
            raise ValueError(
                f'{path}: its RIFF header says {end} bytes and the file holds {holds}, so it is not played; '
                'it was cut short or has something after its end. Get a whole copy from its maker.'
            )
        seen, version, words, places = set(), None, 0, {}
        for cid, off, size in _chunks(f, 12, end):
            if size & 1:
                raise ValueError(
                    f'{path}: its {cid.decode("latin-1")!r} chunk has an odd size, which SoundFont 2 does not allow, so it is not played'
                )
            if cid != b'LIST':
                continue
            f.seek(off)
            kind = f.read(4)
            first = kind not in seen
            seen.add(kind)
            if kind == b'INFO' and first:
                for sub, at, length in _chunks(f, off + 4, off + size):
                    if sub == b'ifil' and length == 4:
                        f.seek(at)
                        version = struct.unpack('<H', f.read(2))[0]
            if kind == b'sdta' and first:  # FluidSynth wants smpl as its first chunk
                words = next((length for _, _, length in _chunks(f, off + 4, off + size)), 0) // 2
            tables = TABLES.get(kind)
            if tables is None:
                continue
            if kind == b'pdta' and first:
                nine = list(islice(_chunks(f, off + 4, off + size), len(ORDER)))
                if tuple(sub for sub, _, _ in nine) != ORDER:
                    raise ValueError(
                        f'{path}: its pdta list does not begin with the nine SoundFont 2 tables in their order, so FluidSynth could read '
                        'other tables than this check does and it is not played. Choose another, or ask its maker for a corrected one.'
                    )
                for sub, at, length in nine:
                    places[sub] = at, length // PDTA[sub].size
                    if length % PDTA[sub].size or places[sub][1] > MAX_RECORDS:
                        raise ValueError(f'{path}: bad {sub!r} table size')
            for sub, table, length in _chunks(f, off + 4, off + size):
                if sub not in tables:
                    continue
                # FluidSynth 2.5.0 to 2.5.5 takes one record off a DMOD of none and asks for memory without end (CVE-2026-61720);
                # later ones refuse the bank.  The other two may be empty.
                none = sub == b'DMOD' and not length
                if none or length % MOD.size or length // MOD.size > MAX_RECORDS:
                    raise ValueError(f'{path}: bad {sub!r} table size')
                f.seek(table)
                dests = set()
                for _, dest, *_rest in MOD.iter_unpack(f.read(length)):
                    if dest >= GEN_LAST:
                        raise ValueError(
                            f'{path}: a modulator in its {sub.decode()} table has the destination {dest}, past the '
                            f'{GEN_LAST} generators FluidSynth has. FluidSynth is not safe with such a bank '
                            '(CVE-2026-111123), so it is not played; choose another, or ask its maker for a corrected one.'
                        )
                    dests.add(dest)
                if kind == b'INFO' and first:
                    found += _moved(sub, dests)
        if places:
            try:
                tables = structure(f, places)
            except ValueError as e:
                raise ValueError(f'{path}: {e}') from None
            _refuse_samples(path, version, words, tables[b'shdr'][:-1])
            for table in (b'pmod', b'imod'):
                found += _moved(table, {dest for _, dest, *_rest in tables[table]})
            if played := _looked_up(tables):
                found.append((played, LOOKS_UP))
    release = _release(fluidsynth) if found else None
    for what, (oldest, latest, does) in found:
        if release is None or oldest <= release <= latest:
            which = '.'.join(map(str, release)) if release else 'of a version it does not say'
            raise ValueError(
                f"{path}: {what}. FluidSynth {does}, and the configuration's is {which}, so the bank is not played. 2.6.4 plays "
                'it as the format says; how to move to it: references/setup.md, "Moving to another FluidSynth".'
            )
