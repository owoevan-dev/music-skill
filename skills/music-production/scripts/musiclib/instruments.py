"""studio.py instruments: the configured banks' presets found by words of their name, their General MIDI family or
their bank, each with the keys its samples cover and its velocity ranges, both read from the bank itself, and what the
skill's preset list (references/soundbank-presets.md) gives for it (notes outside an instrument's range
were the 0.7 agents' most frequent failure, 7 of 43).  The bank and program it reports are what a part's `soundfont`
and `patch` take (schema-sounds.md), so a part need not guess them."""

import difflib
import functools
import json
import os
import re
from pathlib import Path

from . import audio, files, sf2

# The General MIDI Level 1 sound set's families, eight programs each (MIDI Manufacturers Association, General MIDI
# System Level 1, 1991): the banks built here put each instrument at its General MIDI program (soundbank-presets.md).
FAMILIES = (
    'piano',
    'chromatic percussion',
    'organ',
    'guitar',
    'bass',
    'strings',
    'ensemble',
    'brass',
    'reed',
    'pipe',
    'synth lead',
    'synth pad',
    'synth effects',
    'ethnic',
    'percussive',
    'sound effects',
)
PRESET_LIST = Path(__file__).resolve().parents[2] / 'references' / 'soundbank-presets.md'
NAMES = ('C', 'C#', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'Ab', 'A', 'Bb', 'B')
note = lambda k: f'{NAMES[k % 12]}{k // 12 - 1}'


def documented():
    """(bank, bank number, program) -> what the preset list's table gives: the preset's name, keys and velocity layers."""
    rows = {}
    for line in PRESET_LIST.read_text(encoding='utf-8').splitlines():
        m = re.match(r'\| `([a-z0-9_]+)` \| (\d+):(\d+) \| ([^|]+)\| ([^|]+)\| ([^|]+)\|', line)
        if m:
            rows[(m.group(1), int(m.group(2)), int(m.group(3)))] = {
                'name': m.group(4).strip(),
                'keys': m.group(5).strip(),
                'velocity_layers': m.group(6).strip(),
            }
    return rows


MAX_PAIRS = 1_000_000  # preset zone and instrument zone pairs looked at in one bank; the largest bank installed holds 9,400 zones in all (our count)


def pairs(bank, preset, spent=None):
    """The preset's zone pairs that sound: (preset zone, instrument zone, the instrument's global gens, keys,
    velocities), keys and velocities the ranges the two share.  A preset zone and an instrument zone sound together
    where their key ranges and their velocity ranges both overlap; each zone without its own range takes its global
    zone's, the first zone when it names no instrument or sample (SoundFont 2.04, 7.3 and 7.7).  instruments and
    review read a preset through this one walk (review's own read no global zone and no velocity;
    over the 679 presets installed the two gave the same keys and shifts).  At most MAX_PAIRS pairs are looked
    at for all the presets that share `spent` (one bank's: many presets on one large instrument each stayed under a
    bound a preset)."""
    glob = lambda zones: zones[0]['gens'] if zones and zones[0]['target'] is None else {}
    spent, ptop = spent if spent is not None else [0], glob(preset['zones'])
    for pz in preset['zones']:
        if pz['target'] is None:
            continue
        plo, phi = pz['gens'].get(43, ptop.get(43, (0, 127)))
        pvlo, pvhi = pz['gens'].get(44, ptop.get(44, (0, 127)))
        inst = bank['instruments'][pz['target']]
        top = glob(inst['zones'])
        spent[0] += len(inst['zones'])
        if spent[0] > MAX_PAIRS:
            raise ValueError(
                f'preset {files.one_line(preset["name"])}: over {MAX_PAIRS:,} zone pairs to look at in its bank, more than a real bank holds'
            )
        for z in inst['zones']:
            if z['target'] is None:
                continue
            lo, hi = z['gens'].get(43, top.get(43, (0, 127)))
            vlo, vhi = z['gens'].get(44, top.get(44, (0, 127)))
            k, v = (max(lo, plo), min(hi, phi)), (max(vlo, pvlo), min(vhi, pvhi))
            if k[0] <= k[1] and v[0] <= v[1]:
                yield pz, z, top, k, v


def measured(bank, preset, spent=None):
    """The keys the preset's zones give a sample, and the velocity ranges they split at: the dynamic layers, and, in
    banks that alternate round robins by velocity (the ones built here), those too (pairs: the zones that sound)."""
    keys, ranges = set(), set()
    for _, _, _, k, v in pairs(bank, preset, spent):
        keys.update(range(k[0], k[1] + 1))
        ranges.add(v)
    return keys, sorted(ranges)


def zones_of(config_file, bank, bank_no, program):
    """The (keys, velocities) of each zone pair that sounds in a configured preset (pairs), merged where equal: what a
    note may be written on and how hard it may be played to sound (a preset may give a key a sample at some velocities
    only: start's placeholder at velocity 64 was silent on one of 90-127)."""
    configured = banks(config_file, [bank])
    if bank not in configured:
        raise ValueError(
            f'No configured bank is named {files.one_line(bank)!r}; the configuration names {", ".join(sorted(configured))}'
        )
    sounds = read(configured[bank])
    preset = next((p for p in sounds['presets'] if (p['bank'], p['program']) == (bank_no, program)), None)
    if preset is None:
        raise ValueError(f'{bank} has no preset at {bank_no}:{program}')
    return sorted({(k, v) for _, _, _, k, v in pairs(sounds, preset)})


def key_ranges(keys):
    """Keys as runs, [[first, last], ...]: what a preset covers, and where it has no sample between."""
    out = []
    for k in sorted(keys):
        if out and k == out[-1][1] + 1:
            out[-1][1] = k
        else:
            out.append([k, k])
    return out


@functools.lru_cache(maxsize=64)
def _read(path, stamp):
    return sf2.read(path)


def read(path):
    """A bank's tables, read once a process while the file is unchanged (a script's parts look up one bank each)."""
    s = os.stat(path)
    return _read(os.path.abspath(path), (s.st_mtime_ns, s.st_size))


def banks(config_file, names=()):
    """The configured banks, name -> path: `default` and the named ones (soundfonts), their paths read as the
    configuration gives them (not hashed: nothing is played); and each plugin bank `names` names (`<plugin>:<bank>`),
    fetched on the user's word and verified (pluginbank.view), which an unqualified search never reads."""
    config = files.read_json(os.path.abspath(config_file))
    if not isinstance(config, dict):
        raise ValueError(f'{config_file}: a configuration is a JSON object')
    config = audio.absolute_paths(config, Path(config_file).resolve().parent, config_file)
    # the name doctor and the render refuse there (it listed that bank)
    if 'default' in (config.get('soundfonts') or {}):
        raise ValueError(
            f'{config_file}: soundfonts must map lower-case names (not "default") to entries; "default" is the bank under "soundfont"'
        )
    out = {'default': config['soundfont']['path']} if isinstance(config.get('soundfont'), dict) else {}
    out.update(
        {name: e['path'] for name, e in (config.get('soundfonts') or {}).items() if isinstance(e, dict) and 'path' in e}
    )
    qualified = {n for n in names if isinstance(n, str) and ':' in n}
    if qualified:
        from . import pluginbank, plugins

        snap = plugins.current() or plugins.snapshot_for(Path(config_file))
        viewed = pluginbank.view(config, qualified, snap)
        out.update({n: viewed['soundfonts'][n]['path'] for n in qualified if n in viewed['soundfonts']})
    return out


def sfz_rows(config_file, words, qualified=()):
    """The configured SFZ instruments (`sfz_instruments`, registered with add-sfz) every word matches, in its
    registered name, its main file's path or the words "sfz" and "sfizz": each with the keys its regions cover as
    registration read them, whether a region-choosing opcode was left unread (then the keys are uncertain), and the
    spellings a part and an audition take (one just registered was not found).  `qualified`: a plugin's sfizz banks
    by their qualified names, read through the bank view (pluginbank.view), and they alone."""
    from . import sfizz

    config = files.read_json(os.path.abspath(config_file))
    table = config.get('sfz_instruments') if isinstance(config, dict) else None
    if qualified and isinstance(config, dict):
        from . import pluginbank, plugins

        snap = plugins.current() or plugins.snapshot_for(Path(config_file))
        viewed = pluginbank.view(config, set(qualified), snap).get('sfz_instruments') or {}
        table = {n: viewed[n] for n in qualified if n in viewed}
    out = []
    for name, entry in sorted((table or {}).items()) if isinstance(table, dict) else ():
        if not isinstance(entry, dict) or not isinstance(entry.get('main'), str):
            continue
        text = f'{name} {entry["main"]} sfz sfizz'.lower()
        if words and not all(w in text for w in words):
            continue
        runs = sfizz.valid_runs(entry.get('key_ranges'))  # a malformed record: the span it records
        if runs is not None:  # the keys its regions play, where the registration records them
            keys = [runs[0][0], runs[-1][1]] if runs else None
        else:
            span = sfizz.valid_runs([entry.get('keys')])
            keys = span[0] if span else None
        out.append(
            {
                'engine': 'sfizz',
                'instrument': name,
                'main': entry['main'],
                'keys': f'{note(keys[0])}-{note(keys[1])}' if keys else None,
                'keys_midi': keys,
                'keys_uncertain': sfizz.has_control(entry),
                'license': entry.get('license'),
                'source': entry.get('source'),
                'part': {'engine': 'sfizz', 'sfizz': {'instrument': name}},
                'audition': f'sfizz:{name}',
            }
        )
    return out


def vst3_rows(config_file, words):
    """The configured VST3 plugins (`vst3`, added with add-vst3 or install) every word matches, in their name, their
    file's name, their component or the words "vst3" and "vst": each with the spelling a part takes and the command that
    sets its sound (a configured plugin was not found).  Nothing is loaded."""
    config = files.read_json(os.path.abspath(config_file))
    table = config.get('vst3') if isinstance(config, dict) else None
    out = []
    for name, e in sorted((table or {}).items()) if isinstance(table, dict) else ():
        if not isinstance(e, dict) or not isinstance(e.get('path'), str):
            continue
        text = f'{name} {Path(e["path"]).name} {e.get("component") or ""} vst3 vst'.lower()
        if words and not all(w in text for w in words):
            continue
        out.append(
            {
                'engine': 'vst3',
                'plugin': name,
                'file': Path(e['path']).name,
                'component': e.get('component'),
                'license': e.get('license'),
                'source': e.get('source'),
                'part': {'engine': 'vst3', 'vst3': {'plugin': name}},
                'effect_slot': {'plugin': name},
                'setup': f'studio.py vst3 setup {name} --project <song.json> --part <id> --sound "<label>" --config <config>',
                'setup_slot': f'studio.py vst3 setup {name} --project <song.json> --part <id> --slot <n> --sound "<label>" --config <config>',
            }
        )
    return out


def _refuse_unfetched(config, config_file, words):
    """Refuse a search whose words name a bank that an enabled plugin gives and this configuration has not fetched
    (test-pack:piano), with the line that fetches it (the search told of no such preset, and not of the fetch)."""
    from . import pluginbank, plugins

    words = [w for w in words if plugins.split(w)]
    if not words:
        return
    try:
        snap = plugins.snapshot_for(plugins.registry_config(config_file))
    except (OSError, ValueError):
        return
    given = [w for w in words if snap is not None and w in snap._banks]
    if given:
        pluginbank.view(config, given[:1], snap)


def search(config_file, words, bank=None):
    """The presets every word matches (in the preset's name, its family or its bank's name, without regard to case),
    by bank, bank number and program, in every configured bank or in `bank` alone (then words may be none).  A word
    of the form "0:41" is a bank number and program, as a part's instrument is written.  Where no preset has every
    word, those that have the most are given (`every_word` false, each with the words it `has`): a search for
    "electric bass slap" is answered with "Slap Bass".  Where no word matches, the refusal names the nearest word
    that would, and the synthesizers' own lists."""
    words = [x for w in words for x in w.lower().split()]  # one quoted argument, "vcsl 0:0", is its words
    numbers = [w for w in words if re.fullmatch(r'\d+:\d+', w)]
    if len(numbers) > 1:
        raise ValueError(f'instruments takes one bank number and program at a time, not {" and ".join(numbers)}')
    patch = tuple(int(x) for x in numbers[0].split(':')) if numbers else None
    words = [w for w in words if w not in numbers]
    # a plugin's fetched bank named by its qualified name among the words (test-pack:piano): searched as `bank`, a
    # SoundFont through the bank view, an sfizz bank as its SFZ instrument (a search by that name found neither)
    from . import pluginbank

    config = files.read_json(os.path.abspath(config_file))
    records = pluginbank.section(config) if isinstance(config, dict) else {}
    named = [w for w in words if w in records]
    if bank is None:
        _refuse_unfetched(config, config_file, [w for w in words if w not in records])
    only_sfz = None
    if bank is None and len(named) == 1:
        if records[named[0]].get('plays') == 'sfizz':
            only_sfz = named[0]
        else:
            bank = named[0]
        words = [w for w in words if w != named[0]]
    if only_sfz is not None:
        sfz = sfz_rows(config_file, words, qualified=[only_sfz])
        return {
            'count': len(sfz),
            'every_word': True,
            'words': len(words),
            'presets': [],
            'sfz': sfz,
            'vst3': [],
            'note': f'A part plays it with "sfizz": {{"instrument": "{only_sfz}"}} (schema-sounds.md).',
        }
    if not words and patch is None and bank is None:
        raise ValueError(
            "instruments takes one or more words: a part of a preset's name (violin), a family (strings) or a bank (vsco)"
        )
    configured = banks(config_file, [bank] if bank else ())
    if bank is not None and bank not in configured:
        raise ValueError(
            f'No configured bank is named {files.one_line(bank)!r}; the configuration names {", ".join(sorted(configured))}'
        )
    listed, rows, vocabulary, texts = documented(), [], set(), []
    # first what each preset has of the words, then the rows of those that have the most
    candidates, most = [], 0
    for name, path in sorted(configured.items()):
        if bank is not None and name != bank:
            continue
        sounds = read(path)
        for p in sounds['presets']:
            family = (
                'drum kit'
                if p['bank'] >= 128
                else FAMILIES[p['program'] // 8]
                if p['program'] < 128
                else 'no General MIDI family'
            )
            text = f'{p["name"]} {family} {name}'.lower()
            # a bank's name whole (iowa_strings), as a word may give it
            vocabulary.update(re.findall(r'[a-z0-9_]+', text))
            texts.append(text)
            if patch is not None and (p['bank'], p['program']) != patch:
                continue
            has = [w for w in words if w in text]
            if has or not words:
                candidates.append((name, sounds, p, family, has))
                most = max(most, len(has))
    every = most == len(words)
    sfz = sfz_rows(config_file, words) if bank is None and patch is None else []
    plugged = vst3_rows(config_file, words) if bank is None and patch is None else []
    # a word is some preset's where it is in that preset's text as written: "honky-tonk" is in no single word of it
    held = lambda w: any(w in x for x in texts)
    if not every and any(not held(w) for w in words):
        candidates = []  # a word that no preset has at all is a slip of the pen: refused with the nearest word (below)
    spent = {}
    for name, sounds, p, family, has in candidates:
        if len(has) == most:
            # one bound for a bank's presets together (pairs)
            keys, ranges = measured(sounds, p, spent.setdefault(name, [0]))
            row = {
                'bank': name,
                'patch': {'bank': p['bank'], 'program': p['program']},
                'preset': p['name'],
                'family': family,
                'keys': f'{note(min(keys))}-{note(max(keys))}' if keys else None,
                'keys_midi': [min(keys), max(keys)] if keys else None,
                'keys_without_a_sample': (max(keys) - min(keys) + 1 - len(keys)) if keys else None,
                'key_ranges': key_ranges(keys),
                # the ranges too, not their count alone
                'velocity_ranges': len(ranges),
                'velocities': [list(v) for v in ranges],
            }
            # a General MIDI bank stretches its samples over the keyboard: the keys say nothing of the instrument
            if len(keys) >= 120:
                row['every_key'] = (
                    f"the bank stretches its samples over {len(keys)} of the 128 keys: take the instrument's range from "
                    'orchestration.md'
                )
            if (name, p['bank'], p['program']) in listed:
                row['preset_list'] = listed[(name, p['bank'], p['program'])]
            if not every:
                row['has'] = has
            rows.append(row)
    if (sfz or plugged) and not every:
        rows = []  # an SFZ instrument or a VST3 plugin has every word: the soundfont presets with only some of them are not asked for
    if not rows and not sfz and not plugged:
        asked = ' '.join(words + numbers)
        near = [w for w in words if not held(w)]
        hint = difflib.get_close_matches(near[0], sorted(vocabulary), n=1) if near else []
        # the built-in synthesizer's presets are not in any bank: a word that names one says so
        synth_file = Path(__file__).resolve().parents[2] / 'references' / 'synth-presets.json'
        builtin = (
            sorted(json.loads(synth_file.read_text(encoding='utf-8')).get('presets', {}))
            if synth_file.is_file()
            else []
        )
        named = [w for w in words if w in builtin]
        # nor are an enabled plugin's synth presets (a search for a pack's night_pad was
        # told of the core's presets alone): read from the configuration's plugins, only to name one, never to install
        theirs = []
        if not named:
            from . import plugins

            try:
                snap = plugins.snapshot_for(plugins.registry_config(config_file))
                theirs = (
                    [ref for ref in sorted(snap.presets()) if ref in words or ref.partition(':')[2] in words]
                    if snap
                    else []
                )
            except (OSError, ValueError):
                theirs = []
        if named or theirs:
            hint = []  # the word names a preset of the synthesizers: a near word of the banks would only mislead
        raise ValueError(
            f'No configured preset matches {asked!r}'
            + (f'; did you mean {hint[0]!r}?' if hint else '.')
            # each as a project writes it and as start --part and audition --sounds take it
            + (
                f' {named[0]!r} is a built-in synth preset: "engine": "synth", "synth": {{"preset": "{named[0]}"}}'
                f' (start and audition take it as synth:{named[0]}).'
                if named
                else ''
            )
            + (
                f' {files.one_line(theirs[0])!r} is a synth preset of an enabled plugin: "engine": "synth", "synth": {{"preset": "{files.one_line(theirs[0])}"}}'
                f' (start and audition take it as synth:{files.one_line(theirs[0])}).'
                if theirs
                else ''
            )
            + " Words match a preset's name, its family ("
            + ', '.join(FAMILIES)
            + ') or its bank; a bank number and '
            "program are written 0:41. A kit's single sounds (a tambourine, a cabasa) are keys of its preset: "
            "references/soundbank-presets.md has the kits' key maps. The synthesizers are not in the banks: references/synth-presets.json lists the "
            'built-in presets, and studio.py sounds finds the Surge XT patches.'
        )
    rows.sort(key=lambda r: (r['bank'], r['patch']['bank'], r['patch']['program']))
    return {
        'count': len(rows),
        'every_word': every or bool(sfz or plugged),
        'words': len(words),
        'presets': rows,
        'sfz': sfz,
        'vst3': plugged,
        'note': (
            'A part plays one with "soundfont": <bank> and "patch": {"bank": ..., "program": ...} (schema-sounds.md). keys: the '
            'notes its samples cover (MIDI 60 is C4), read from the bank; write inside them, and nearer the middle for an '
            "even tone. family is General MIDI's name for the program number, which a bank of one instrument need not "
            'follow (a guitar on program 0 is listed under piano). velocity_ranges counts the ranges of velocity its '
            "samples are split into: dynamic layers, and where a bank chooses among takes by the velocity's value "
            '(the banks built here, fsbs_direct) those too; velocities lists them (a note below every range sounds '
            'nothing); '
            'preset_list gives the recorded layers as references/soundbank-presets.md lists them.'
        ),
    }


def summary(found):
    """One line a preset (and one an SFZ instrument)."""
    lines = []
    for r in found.get('sfz') or ():
        lines.append(
            f'SFZ instrument {r["instrument"]} ({r["main"]}): keys {r["keys"] or "unknown"}'
            + (' (a region-choosing opcode was left unread: the keys are uncertain)' if r['keys_uncertain'] else '')
            + f'; a part: "engine": "sfizz", "sfizz": {{"instrument": "{r["instrument"]}"}}; audition: {r["audition"]}'
        )
    for r in found.get('vst3') or ():
        # whether it is an instrument or an effect is known only once it is loaded, which a listing does not do: both places
        # are given, each with its command, and vst3 setup refuses the wrong one (the
        # instrument and the effect were worded alike)
        lines.append(
            f'VST3 plugin {r["plugin"]} ({r["file"]}'
            + (f', {r["component"]}' if r.get('component') else '')
            + '): an instrument '
            f'is a part\'s sound, "engine": "vst3", "vst3": {{"plugin": "{r["plugin"]}"}}, set by {r["setup"]}; an effect is a slot '
            f'of a part\'s mix.vst3_fx, {{"plugin": "{r["plugin"]}"}}, set by the same command with --slot <n>. Which of the two it is shows '
            'when it loads: vst3 setup refuses it in the wrong place'
        )
    if lines and not found['count']:
        return files.joined(lines)
    lines.append(f'{found["count"]} preset{"s" if found["count"] != 1 else ""}:')
    if not found.get('every_word', True):  # the nearest, said as such
        most = max(len(r.get('has', ())) for r in found['presets'])
        lines[-1] = (
            f'No preset has every word; {found["count"]} ha{"s" if found["count"] == 1 else "ve"} {most} of the {found["words"]}:'
        )
    for r in found['presets'][:60]:
        listed = r.get('preset_list')
        family = (
            r['family']
            if r['patch']['bank'] >= 128 or r['patch']['program'] >= 128
            else f'GM family of program {r["patch"]["program"]}: {r["family"]}'
        )
        lines.append(
            f'  {r["bank"]} {r["patch"]["bank"]}:{r["patch"]["program"]} {r["preset"]} ({family}): keys {r["keys"]}'
            + (f', {r["keys_without_a_sample"]} without a sample' if r['keys_without_a_sample'] else '')
            + (
                f" (stretched over {r['keys_midi'][1] - r['keys_midi'][0] + 1 - r['keys_without_a_sample']} keys: the instrument's range is in orchestration.md)"
                if r.get('every_key')
                else ''
            )
            + f', {r["velocity_ranges"]} velocity range{"s" if r["velocity_ranges"] != 1 else ""}'
            # a plain hyphen: a console on another code page printed the list's dash garbled
            + (
                f'; the preset list: keys {listed["keys"]}, velocity layers {listed["velocity_layers"]}'.replace(
                    '\u2013', '-'
                )
                .replace('\u266d', 'b')
                .replace('\u266f', '#')
                if listed
                else ''
            )
            + (f'; has: {", ".join(r["has"])}' if 'has' in r else '')
        )
    if found['count'] > 60:
        lines.append(f'  and {found["count"] - 60} more (--json lists all)')
    lines.append(found['note'])
    return files.joined(lines)
