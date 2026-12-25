"""Audition one part on several sounds: the same notes, performance and mix, rendered in its passage with the other
parts (or alone), each brought to one loudness and played in turn, with the part's measured brightness for each.

Choosing a sound by ear on the music it will play, rather than by its name or on a test scale: an A/B on identical
notes.  The part plays first as written, then once per sound asked for:
- `surge:<preset>`, a curated Surge XT patch (references/surge-presets.json); what its mod wheel and macros move is
  reported from references/surge-controls.json;
- `synth:<preset>`, a built-in synth preset (references/synth-presets.json);
- `soundfont:<bank>:<bank number>:<program>`, a SoundFont preset of the configuration.

Each version is a passage project (excerpt.extract: held notes re-attack at the cut) rendered with the render cache, so
the other parts are synthesized once.  The part's stem (before its bus and the shared reverbs) is measured for level,
spectral centroid and the share of its power above 2 kHz and 5 kHz.  Each version's cut, as the MP3 plays it (the
passage and a second of ring-out, faded), is measured by FFmpeg and brought to the quietest cut's integrated loudness.
The figures describe the sounds; they do not rank them."""

import contextlib
import copy
import json
import math
import os
from pathlib import Path

import numpy as np

from . import audio, files, surge
from .model import load_project, save_json, validate

MAX_BARS = 16
GAP_S = 0.8
TAIL_S = 1.0  # of each version's ring-out kept in the MP3
CONTROLS_FILE = Path(__file__).resolve().parents[2] / 'references' / 'surge-controls.json'


SURGE_SETTINGS = ('glide_ms', 'velocity_to_cutoff', 'swell')


def parse_sound(text):
    """('surge', preset) | ('surge', preset, settings) | ('synth', preset) | ('soundfont', bank, bank number, program),
    checked against the lists.  A Surge patch takes the part's Surge settings after it, each after a '+':
    `surge:a_liv/basses/bonsai_808+glide_ms=80`, `+velocity_to_cutoff=24`, `+swell`; review names patches with the
    settings that play the part, and they are heard with them (they were not)."""
    kind, _, rest = text.strip().partition(':')
    if kind == 'surge':
        rest, *extra = rest.split('+')
        from . import plugins

        snap = plugins.current()
        if plugins.split(rest):  # a plugin's own patch, of the registry the command holds
            if snap is None:
                raise ValueError(
                    f"No Surge patch {rest!r}: a plugin's patch needs --config naming a configuration where it is enabled"
                )
            snap.surge_patch(rest)
        elif surge.entry(rest) is None:
            raise ValueError(
                f'No Surge patch {rest!r}: name a curated one (references/surge-presets.json) or a catalog id '
                '(studio.py sounds searches references/surge-catalog.json)'
            )
        settings = {}
        for x in extra:
            key, eq, value = x.partition('=')
            try:
                if key == 'swell' and not eq:
                    settings['swell'] = True
                elif key in SURGE_SETTINGS[:2] and eq:
                    settings[key] = int(value) if value.lstrip('-').isdigit() else float(value)
                else:
                    raise ValueError
            except ValueError:
                raise ValueError(
                    f'A Surge setting after a patch is +glide_ms=<ms>, +velocity_to_cutoff=<semitones> or '
                    f'+swell, not {x!r}'
                ) from None
        return ('surge', rest, tuple(sorted(settings.items()))) if settings else ('surge', rest)
    if kind == 'synth':
        from . import plugins

        if not plugins.has_preset(rest):  # a plugin's preset `<plugin>:<name>` of the held snapshot too
            if plugins.split(rest):
                raise ValueError(
                    f'No synth preset {rest!r}: no plugin this configuration enables provides it (studio.py plugin list)'
                )
            raise ValueError(f'No built-in synth preset {rest!r}; they are listed in references/synth-presets.json')
        return ('synth', rest)
    if kind == 'sfizz':  # an SFZ instrument the configuration registered, by its name
        import re

        from .model import BANK_NAME

        if not re.fullmatch(BANK_NAME, rest):
            raise ValueError(
                f"An sfizz sound is sfizz:<the name studio.py add-sfz registered> or a plugin's bank (sfizz:<plugin>:<bank>), not {text!r}"
            )
        return ('sfizz', rest)
    if kind == 'plugin':  # an instrument of a plugin that runs code, of the registry the command holds
        from . import plugengine

        plugengine.declared(rest, 'instrument')
        return ('plugin', rest)
    if kind == 'character':
        # the part's own preset with a character of these words (joined by '/', a strength after '@')
        return ('character', character_words(rest, text))
    if kind == 'soundfont':
        import re

        from .model import BANK_NAME

        rest, *extra = rest.split('+')
        parts = rest.split(':')  # the numbers read from the right: a plugin's bank is <plugin>:<bank>
        if len(parts) == 3 and not parts[0] and all(p.isdigit() for p in parts[1:]):
            # "soundfont::0:41" read as the words " 0:41" took whichever bank had that preset
            raise ValueError(
                f'A SoundFont sound names its bank, soundfont:<bank>:<bank number>:<program>, not {text!r}'
            )
        if not (
            3 <= len(parts) <= 4
            and all(p.isdigit() for p in parts[-2:])
            and re.fullmatch(BANK_NAME, ':'.join(parts[:-2]))
        ):
            raise ValueError(f'A SoundFont sound is soundfont:<bank>:<bank number>:<program>, not {text!r}')
        out = ('soundfont', ':'.join(parts[:-2]), int(parts[-2]), int(parts[-1]))
        if not extra:
            return out
        if len(extra) > 1:
            raise ValueError(f'A SoundFont sound takes one +character=... or +character_file=..., not {text!r}')
        key, eq, value = extra[0].partition('=')
        if key == 'character' and eq:
            return out + (('character', character_words(value, text)),)
        # a file name alone: no folder or drive
        if key == 'character_file' and eq and value.endswith('.json') and value == Path(value).name:
            return out + (('character_file', value),)
        if key == 'makeover':
            raise ValueError(
                'a makeover is heard through +character_file=<file.json>, the file holding {"makeover": "<name>", '
                '"purpose": "<what it is for here>"}'
            )
        raise ValueError(
            f'After a SoundFont sound: +character=<words joined by />, or +character_file=<a .json file in the '
            f"project's folder>, not {extra[0]!r}"
        )
    raise ValueError(
        f'A sound is surge:<preset>, synth:<preset>, soundfont:<bank>:<bank number>:<program>, sfizz:<instrument>, '
        f'plugin:<plugin>:<instrument> or character:<words>, not {text!r}'
    )


def character_words(spec, text):
    """('warm', 'rosiny:0.5', ...) from 'warm/rosiny@0.5': the table's words, a strength from 0 to 1 after '@'."""
    from . import characters

    known, out = characters.table()['words'], []
    for w in spec.split('/'):
        name, at, strength = w.partition('@')
        if name not in known:
            raise ValueError(f'{text!r}: {name!r} is not a character word; the words are {", ".join(sorted(known))}')
        if at:
            try:
                s = float(strength)
            except ValueError:
                s = -1
            if not 0 <= s <= 1:
                raise ValueError(f'{text!r}: a strength after @ is from 0 to 1')
            out.append(f'{name}:{s:g}')
        else:
            out.append(name)
    if not 1 <= len(out) <= 6:
        raise ValueError(f'{text!r}: one to six words')
    return tuple(out)


def label(sound):
    """A version's name, also its folder: a catalog id's slashes become dots, and a Surge patch's settings follow it."""
    if sound is None:
        return 'as_written'
    if sound[0] == 'surge':
        from . import plugins

        # a plugin's own patch: no ':' in a folder name
        name = plugins.safe_name(sound[1]) if ':' in sound[1] else sound[1]
        if len(sound) > 2:
            extra = '_'.join(k if v is True else f'{k}-{v:g}' for k, v in sound[2])
            return f'surge_{name}_{extra}'.replace('/', '.')
        return f'surge_{name}'.replace('/', '.')
    # warm:0.5 -> warm_p05
    words = lambda ws: '-'.join(w.replace(':', '_p').replace('.', '') if ':' in w else w for w in ws)
    if sound[0] == 'character':
        return 'character_' + words(sound[1])
    if sound[0] == 'without_character':
        return 'without_character'
    if sound[0] == 'soundfont' and len(sound) > 4:
        tail = sound[4]
        extra = ('character_' + words(tail[1])) if tail[0] == 'character' else ('character_file_' + tail[1][:-5])
        from . import plugins

        bank = plugins.safe_name(sound[1]) if ':' in sound[1] else sound[1]  # a plugin's bank: no ':' in a folder name
        return f'soundfont_{bank}_{sound[2]}_{sound[3]}_{extra}'.replace('/', '.')
    if sound[0] == 'synth' and ':' in sound[1]:
        from . import plugins

        return 'synth_' + plugins.safe_name(sound[1])  # a plugin's preset: no ':' in a folder name
    if sound[0] in ('soundfont', 'sfizz', 'plugin') and ':' in sound[1]:
        from . import plugins

        # a plugin's bank or instrument: no ':' in a folder name
        return '_'.join([sound[0], plugins.safe_name(sound[1])] + [str(x) for x in sound[2:]])
    return '_'.join(str(x) for x in sound).replace('/', '.')


SOUNDFONT_ONLY = ('legato', 'dynamics', 'dynamics_mode', 'round_robin', 'bow_change_s', 'bow_ms')


def with_sound(track, sound):
    """The track playing `sound`: its engine and the engine's fields, its notes, mix and performance kept, except the
    performance settings only a SoundFont part takes (legato, dynamics, round robin, bow changes), which another engine
    leaves out.  Returns the names of the settings left out.

    `character:<words>` keeps the part's bank, patch and key map and gives it that character in place of any it had;
    `without_character` plays it with none (the recording each version's figures are read against); an explicit
    `soundfont:` sound clears the part's character before taking its own `+character`; another engine leaves the
    character out and says so."""
    if sound[0] in ('character', 'without_character'):
        if track['engine'] != 'soundfont':
            raise ValueError(f'{track["id"]}: a character changes a sampled part; this part plays {track["engine"]}')
        track.pop('character', None)
        if sound[0] == 'character':
            track['character'] = {'words': list(sound[1])}
        return []
    had_character = track.pop('character', None) is not None
    for key in ('synth', 'surge', 'instrument', 'soundfont', 'patch', 'key_map', 'sfizz', 'vst3', 'plugin'):
        track.pop(key, None)
    if sound[0] == 'surge':
        from . import plugins

        track['engine'] = 'surge'
        # a plugin's own patch is named in the score as written, <plugin>:<id> (pin_for pins the plugin), and the render
        # plays it by its token, as any render does; its fallback is its entry's (a token saved in the score was read by
        # no later command)
        played = plugins.surge_token(sound[1]) if plugins.split(sound[1]) else sound[1]
        track['surge'] = {
            'preset': sound[1],
            'fallback': surge.entry(played)['fallback'],
            **(dict(sound[2]) if len(sound) > 2 else {}),
        }
    elif sound[0] == 'sfizz':
        track['engine'] = 'sfizz'
        track['sfizz'] = {'instrument': sound[1]}
    elif sound[0] == 'plugin':
        track['engine'] = 'plugin'
        track['plugin'] = {'engine': sound[1]}
    elif sound[0] == 'synth':
        track['engine'] = 'synth'
        track['synth'] = {'preset': sound[1]}
        from . import plugins

        if plugins.split(sound[1]):  # a plugin's preset plays as its patch, no plugin named
            track['synth'] = plugins.resolved_track(track)['synth']
    else:
        track['engine'] = 'soundfont'
        track['soundfont'] = sound[1]
        track['patch'] = {'bank': sound[2], 'program': sound[3]}
        if len(sound) > 4 and sound[4][0] == 'character':
            track['character'] = {'words': list(sound[4][1])}
        elif len(sound) > 4:
            # +character_file, read by audition beside the project
            track['character'] = sound[4][2] if len(sound[4]) > 2 else None
    left = [k for k in SOUNDFONT_ONLY if k in track['performance']] if track['engine'] != 'soundfont' else []
    for k in left:
        track['performance'].pop(k)
    if had_character and track['engine'] != 'soundfont':
        left.append('character')  # a sampled part's own: another engine plays without it
    if track['engine'] != 'soundfont' and track.pop('reverse', None) is not None:
        left.append('reverse')  # a SoundFont part's own: another engine refused it
    if track['engine'] != 'soundfont' and track.pop('strings', None) is not None:
        # played by string is a sampled part's: on another engine the notes play as written
        # (the strings stayed, and the whole audition was refused before its first version)
        track['notes'] = [{k: v for k, v in n.items() if k not in ('string', 'mute')} for n in track['notes']]
        left.append('strings')
    return left


def pin_for(project, sound):
    """A sound naming a plugin's bank, Surge patch or instrument (soundfont:<plugin>:<bank>:..., sfizz:<plugin>:<bank>,
    surge:<plugin>:<id>, plugin:<plugin>:<instrument>) plays only in a score that pins the plugin: the audition's copy
    (`project`, or a prepared passage's authored score) pins the version this configuration enables, where it pins none
    (the piece itself is not changed)."""
    from . import plugins

    q = plugins.split(sound[1]) if sound and sound[0] in ('soundfont', 'sfizz', 'surge', 'plugin') else None
    snap = plugins.current()
    if q and snap is not None and q[0] in snap.plugins:
        if not isinstance(project.get('plugins'), dict):
            project['plugins'] = {}
        project['plugins'].setdefault(q[0], snap.plugins[q[0]].pin())


def alone(q, track_id):
    """The passage with the auditioned part alone, in the copy it plays and, for a passage prepared from a version-2
    piece, in its written score and records beside it (a solo's written MIDI held two bass
    notes)."""
    q['tracks'] = [t for t in q['tracks'] if t['id'] == track_id]
    prep = (q.get('performance') or {}).get('prepared')
    if isinstance(prep, dict):
        prep['authored']['tracks'] = [t for t in prep['authored']['tracks'] if t['id'] == track_id]
        for t in prep['authored']['tracks']:
            # its duck follows a part the solo leaves out, as the copy's does (the caller says so): the written score
            # would otherwise name a part it no longer holds
            (t.get('mix') or {}).pop('duck', None)
        for key in ('repeats', 'tempos'):
            if key in prep:
                prep[key] = {k: v for k, v in prep[key].items() if k == track_id}


def substitute_prepared(q, track_id, sound, cfg):
    """The part a sound auditioned on a passage prepared from a version-2 piece plays: the part as written (the passage's
    authored copy, without what the defaults gave the old sound, an FM bell inherited a guitar's
    strum), on the new sound, its Surge tempo the whole piece's, then the defaults that sound takes (perform.part_defaults,
    on the passage's played clock, the conductor's line already in it), as the whole piece would give it; left as written
    where they leave it invalid.  Returns (the part, the settings left out)."""
    from excerpt import fonts_of, holds_pedal
    from . import perform

    prep = q['performance']['prepared']
    at = next(i for i, t in enumerate(q['tracks']) if t['id'] == track_id)
    written = next(i for i, t in enumerate(prep['authored']['tracks']) if t['id'] == track_id)
    part = copy.deepcopy(prep['authored']['tracks'][written])
    left = with_sound(part, sound)
    pin_for(q, sound)
    tempo = (prep.get('tempos') or {}).get(track_id)
    if part['engine'] == 'surge' and tempo and 'tempo_bpm' not in part['surge']:
        part['surge']['tempo_bpm'] = float(tempo)
    # the written score names the new sound too, so a comparison of two versions says so, and pins its plugin as the
    # played one does (the written score of a version-2 passage stopped validation without it)
    prep['authored']['tracks'][written] = copy.deepcopy(part)
    pin_for(prep['authored'], sound)
    if not holds_pedal(part):
        # a note the cut kept only because the sustain pedal held it into the passage is not held by a sound that takes no
        # pedal (Surge XT takes it, so a Surge sound auditioned on a saved passage keeps it): it goes, from
        # the written score too
        drop = set((prep.get('pedal_held') or {}).get(track_id, ()))
        if drop:
            for t in (part, prep['authored']['tracks'][written]):
                t['notes'] = [n for n in t['notes'] if n['id'] not in drop]
                t['performance']['notes'] = {k: v for k, v in t['performance']['notes'].items() if k not in drop}
    q['tracks'][at] = part
    plain = copy.deepcopy(part)
    record = {
        'version': 2,
        'depth': prep['depth'],
        'off': sorted((q.get('performance') or {}).get('off', [])),
        'applied': {},
        'skipped': {},
    }
    perform.part_defaults(q, part, fonts_of(q, cfg), record)
    try:
        validate(q)
    except ValueError as e:
        q['tracks'][at] = part = plain
        left.append('defaults')
        record['applied'].pop(track_id, None)
        record['skipped'][track_id] = {'defaults': f'left as written: with them the part did not validate ({e})'}
    if isinstance(prep.get('record'), dict):
        # the record its render writes is the piece's with this part as the new sound takes it (it said nothing
        # was applied while the new piano's pedal played)
        for key in ('applied', 'skipped'):
            prep['record'][key].pop(track_id, None)
            if track_id in record[key]:
                prep['record'][key][track_id] = record[key][track_id]
    if any(str(x).startswith('piano') for x in record['applied'].get(track_id, [])):
        # a saved passage holds only its bars: what the new sound's pedal would hold into them from before is not there;
        # auditioned from the piece, it is
        left.append(
            'notes a pedal would hold into the passage from before it (audition the bars from the piece to hear them)'
        )
    return part, left


def brightness(x, rate):
    """Spectral centroid (Hz) and the shares (%) of power above 2 kHz and 5 kHz, of the sounding frames, from 50 Hz."""
    mono = np.asarray(x, dtype=np.float64).mean(axis=1) if np.ndim(x) == 2 else np.asarray(x, dtype=np.float64)
    n = 8192
    if len(mono) < n:
        return None
    window = np.hanning(n)
    frames = [mono[i : i + n] for i in range(0, len(mono) - n, n // 2)]
    level = np.array([np.sqrt(np.mean(f**2)) for f in frames])
    keep = level > level.max() * 10 ** (-40 / 20) if level.max() > 0 else np.zeros(len(frames), bool)
    if not keep.any():
        return None
    power = sum(np.abs(np.fft.rfft(f * window)) ** 2 for f, k in zip(frames, keep) if k)
    f = np.fft.rfftfreq(n, 1 / rate)
    band = (f >= 50) & (f <= 16000)
    total = power[band].sum()
    return {
        'centroid_hz': round(float((f[band] * power[band]).sum() / total)),
        'above_2k_pct': round(float(100 * power[(f >= 2000) & band].sum() / total), 2),
        'above_5k_pct': round(float(100 * power[(f >= 5000) & band].sum() / total), 2),
    }


def own_name(q, name):
    """The name an audition gives a file or folder of its own beside a version's copies of the project's clips: `name`,
    or the first of name_2, name_3 ... that no clip's path begins with, one that only the written score of a passage
    names among them (a recording named cut.wav was written over in every version, and none of them validated again)."""
    from . import clips

    parts = [t for t in clips.every_part(q) if clips.audio_part(t)]
    taken = {c['file'].split('/')[0].casefold() for t in parts for c in t['clips']}
    stem, dot, ending = name.partition('.')
    tries = (f'{stem}{k}{dot}{ending}' for k in ('', *(f'_{n}' for n in range(2, len(taken) + 3))))
    return next(x for x in tries if x.casefold() not in taken)


def note_figures(made, q, track_id, cache):
    """A version's part on its longest held note in the passage, from its raw take (the synthesis before any processing):
    its pitch's swing (vibrato spread in cents and rate, motion.pitch_track and motion.swing), its noise against its
    partials (dB, by the SMS model) and its third-octave levels (dB, for the distance from the recording)."""
    from . import motion, sms
    from .model import key_map_pitches
    from .perform import played_clock

    receipts = json.loads((made / 'stem_receipts.json').read_text(encoding='utf-8'))
    row = next(r for r in receipts if r['track'] == track_id)
    raw = (
        (made / files.UNLOCKED_CACHE / row['cache_key'] / 'raw.wav')
        if row.get('unlocked_cache')
        else (Path(cache) / row['cache_key'] / 'raw.wav')
    )
    x = np.asarray(audio.read_wav(raw)[0], dtype=np.float64).mean(axis=1)
    clock = played_clock(made, q)
    part = next(t for t in q['tracks'] if t['id'] == track_id)
    rate = audio.RATE
    # the longest written note whose middle sounds (a gate of 0.25 left the longest written note's middle silent,
    # and its zeros were measured), at the key its key_map plays
    fr = int(0.05 * rate)
    loud = float(np.max(np.sqrt(np.mean(x[: len(x) // fr * fr].reshape(-1, fr) ** 2, axis=1)))) if len(x) >= fr else 0.0
    for note in sorted(part['notes'], key=lambda n: clock.seconds(n['on']) - clock.seconds(n['on'] + n['duration'])):
        a, b = clock.seconds(note['on']), clock.seconds(note['on'] + note['duration'])
        seg = x[int((a + 0.3 * (b - a)) * rate) : int((a + 0.8 * (b - a)) * rate)]
        if len(seg) < int(0.25 * rate):
            raise ValueError('no held note of a quarter second')  # the notes after it are shorter
        if loud > 0 and np.sqrt(np.mean(seg**2)) >= loud * 10 ** (-30 / 20):
            break
    else:
        raise ValueError('no held note sounds through its middle')
    key = (
        key_map_pitches(track_id, part['key_map']).get(note['pitch'], note['pitch'])
        if 'key_map' in part
        else note['pitch']
    )
    f0 = 440.0 * 2 ** ((key - 69) / 12)
    m = sms.analyze(seg, rate, f0)
    det = sms.synth_mq(m['freq'], m['amp'], m['phase'], m['hop'], rate, len(seg))
    noise = 10 * math.log10(max(np.mean((seg - det) ** 2), 1e-30) / max(np.mean(det**2), 1e-30))
    cents = [c for c in motion.pitch_track(seg, rate, f0, 0, int(len(seg) / rate / motion.HOP) - 2) if c is not None]
    # no rate for a swing under 5 cents
    spread, hz = motion.swing(cents, motion.FLOORS['pitch']) if len(cents) >= 30 else (None, None)
    spec = np.abs(np.fft.rfft(seg * np.hanning(len(seg)))) ** 2
    f = np.fft.rfftfreq(len(seg), 1 / rate)
    edges = sms.noise_bands(rate)
    total = max(spec.sum(), 1e-30)
    bands = [10 * math.log10(max(spec[(f >= lo) & (f < hi)].sum() / total, 1e-12)) for lo, hi in zip(edges, edges[1:])]
    name = ('C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B')[key % 12] + str(key // 12 - 1)
    return {
        'note': name,
        'held_s': round(b - a, 2),
        'noise_db_vs_tone': round(noise, 1),
        'vibrato_cents_spread': None if spread is None else round(spread, 1),
        'vibrato_hz': hz,
        'spectrum_db': bands,
    }


def audition(
    project_file, track_id, sounds, first_bar, last_bar, output, config_file, cache=None, solo=False, jobs=None
):
    """Render each version and play them in turn (the module notes).  Every version and the banks it plays are checked
    before any is rendered; the audition's record, audition.json, is written from the start and says which version
    stopped it, and the files it wrote are recorded for clean (musiclib.files).  `jobs` is render's: the most parts of a
    version rendered at once (the result is the same for any number)."""
    import contextlib

    with contextlib.ExitStack() as held:  # what the cuts read, held to the audition's end (_audition)
        return _audition(
            held, project_file, track_id, sounds, first_bar, last_bar, output, config_file, cache, solo, jobs
        )


def _audition(held, project_file, track_id, sounds, first_bar, last_bar, output, config_file, cache, solo, jobs):
    from excerpt import extract, extract_played, fonts_of, recut  # the scripts folder, as studio.py runs it
    from . import clips, perform

    output = Path(output)
    files.fresh(output)
    if not 1 <= first_bar <= last_bar or last_bar - first_bar + 1 > MAX_BARS:
        raise ValueError(f'--bars is FIRST-LAST, 1-based, at most {MAX_BARS} bars')
    p = load_project(project_file)
    track = next((t for t in p['tracks'] if t['id'] == track_id), None)
    if track is None:
        raise ValueError(f'No track {track_id!r}; the tracks are ' + ', '.join(t['id'] for t in p['tracks']))
    if track.get('drums') or track['engine'] in ('drum_synth', 'noise'):
        raise ValueError(f'{track_id} is a drum or noise part; audition plays pitched parts')
    clips.need_notes(track, "audition plays a part's notes on other sounds")
    if not sounds:
        raise ValueError('Name at least one sound to audition against the part as written')
    from . import ears, pluginbank  # the plugin banks the piece and the alternatives name, verified and added

    alternatives = {s[1] for s in sounds if isinstance(s, tuple) and len(s) > 1 and s[0] in ('soundfont', 'sfizz')}
    cfg = pluginbank.view(audio.load_config(config_file), pluginbank.named(p, alternatives))
    # every cut below reads a clips part's lengths from its files beside the project, a compressed one's through the
    # configuration's FFmpeg, as excerpt.py's cut does (outside it, a clip without a trim stopped the first cut)
    held.enter_context(clips.reading(Path(project_file).resolve().parent, cfg))
    # (an audition compares sounds in the ordinary mix: the passage's headphone version is not made)
    # (a saved passage of a version-2 piece is cut with its written score and its place in the piece)
    passage = ears.without((recut if perform.prepared(p) else extract)(p, first_bar, last_bar - first_bar + 1))
    # a version-2 piece sounds in its bars what its copy plays there: notes its pedal holds into them count
    # (four keys a default pedal held rang there, and the bars were refused as holding none)
    sounding = (
        ears.without(extract_played(copy.deepcopy(p), first_bar, last_bar - first_bar + 1, fonts_of(p, cfg), cfg))
        if perform.version(p) == 2 and not perform.prepared(p)
        else passage
    )
    if not any(n for t in sounding['tracks'] if t['id'] == track_id for n in t['notes']):
        raise ValueError(f'{track_id} plays no note in bars {first_bar}-{last_bar}')
    from .bankcheck import refuse_unsafe

    for sound in sounds:  # an alternative's bank, before the first version is rendered
        if sound[0] == 'soundfont':
            font = audio.soundfont_for(cfg, {'id': track_id, 'soundfont': sound[1]})[1]
            refuse_unsafe(font['path'], cfg['fluidsynth'])
    # a +character_file is read from the project's folder; a part written with a character is also heard
    # without it, the recording every version's figures are read against
    resolved = []
    for sound in sounds:
        if sound[0] == 'soundfont' and len(sound) > 4 and sound[4][0] == 'character_file':
            data = files.read_json(Path(project_file).resolve().parent / sound[4][1])
            if not isinstance(data, dict):
                raise ValueError(f'{sound[4][1]}: a character file holds one character object (schema-sounds.md)')
            sound = sound[:4] + (('character_file', sound[4][1], data),)
        resolved.append(sound)
    sounds = resolved
    if isinstance(track.get('character'), dict) and ('without_character',) not in sounds:
        sounds = [('without_character',)] + list(sounds)
    # each version's character as its render will check it, before the first version renders (a flute recorded
    # with vibrato, given a vibrato word, was refused after two versions had rendered)
    from . import characters

    for sound in sounds:
        if sound[0] == 'character' or (sound[0] == 'soundfont' and len(sound) > 4):
            trial = copy.deepcopy(p)
            t = next(x for x in trial['tracks'] if x['id'] == track_id)
            with_sound(t, sound)
            pin_for(trial, sound)
            if isinstance(t.get('character'), dict):
                characters.check(trial, {track_id: audio.soundfont_for(cfg, t)[1]}, cfg)
    cache = Path(cache) if cache else output / 'cache'
    controls = json.loads(CONTROLS_FILE.read_text(encoding='utf-8'))['presets'] if CONTROLS_FILE.is_file() else {}
    rows, cuts = [], []
    from . import layered
    from .render import render  # imported here: render pulls in every engine

    versions = []
    for i, sound in enumerate([None] + list(sounds)):
        if perform.version(p) == 2 and not perform.prepared(p):
            # a version-2 piece is played whole with this version's sound, then cut, so the passage plays
            # as those bars of the piece do (the conductor's line, a strum the preset allows) and nothing is applied again
            whole = copy.deepcopy(p)
            left_out = (
                with_sound(next(t for t in whole['tracks'] if t['id'] == track_id), sound) if sound is not None else []
            )
            pin_for(whole, sound)
            try:
                q = ears.without(extract_played(whole, first_bar, last_bar - first_bar + 1, fonts_of(whole, cfg), cfg))
            except ValueError as e:
                raise ValueError(f'{label(sound)}: {e}') from e
            if solo:
                alone(q, track_id)
            part = next(t for t in q['tracks'] if t['id'] == track_id)
        else:
            q = copy.deepcopy(passage)
            if solo:
                alone(q, track_id)
            part = next(t for t in q['tracks'] if t['id'] == track_id)
            if sound is None:
                left_out = []
            elif perform.prepared(q):
                part, left_out = substitute_prepared(q, track_id, sound, cfg)
            else:
                # the whole piece on the new sound, then cut, as the piece would play it: what the cut keeps of a note
                # held into the bars depends on the sound (a synth takes no sustain pedal), and every passage's
                # Surge parts keep the whole part's tempo
                whole = copy.deepcopy(p)
                left_out = with_sound(next(t for t in whole['tracks'] if t['id'] == track_id), sound)
                pin_for(whole, sound)
                q = ears.without(extract(whole, first_bar, last_bar - first_bar + 1))
                if solo:
                    alone(q, track_id)
                part = next(t for t in q['tracks'] if t['id'] == track_id)
        pin_for(q, sound)  # what the version renders pins the plugin whose bank it plays
        if solo and part['mix'].get('duck'):
            # A duck follows another part, which a solo audition leaves out: the part plays without it, and says so.
            part['mix'].pop('duck')
            left_out.append('duck')
        q['clock']['tail_seconds'] = max(q['clock'].get('tail_seconds', 0), 2)
        try:
            validate(q)  # every version is checked before any is rendered, and every bank it plays
            for t in q['tracks']:
                if t['engine'] == 'soundfont':
                    problem = layered.unsupported(t, audio.soundfont_for(cfg, t)[1]['path'])
                    if problem:
                        raise ValueError(problem)
        except ValueError as e:
            raise ValueError(f'{label(sound)}: {e}') from e
        versions.append((i, sound, q, part, left_out))
    output.mkdir(parents=True)
    with files.working(output):  # held for the whole audition: clean leaves one at work alone (files.working)
        try:
            project = os.path.relpath(Path(project_file).resolve(), output.resolve()).replace(os.sep, '/')
        except ValueError:  # another Windows drive: no relative path
            project = str(Path(project_file).resolve())
        record = {
            'kind': 'music-production audition',
            'title': p['title'],
            'project': project,
            'track': track_id,
            'bars': [first_bar, last_bar],
            'solo': solo,
            'status': 'RUNNING',
            'failed': None,
            'versions': rows,
        }
        save_json(output / 'audition.json', record)
        files.register(output, [output / 'audition.json'])  # recorded from the start: a killed audition is clean's
        renders, current = [], None  # each version's render, in the version's folder
        try:
            for i, sound, q, part, left_out in versions:
                current = label(sound)
                folder = output / f'{i:02d}_{label(sound)}'
                folder.mkdir()
                made = folder / own_name(q, 'render')
                renders.append(made)
                # A patch with its own long reverb or delay may still ring when the project's tail ends, which fails
                # the render's quiet-tail check; an audition only plays the passage and a short ring-out, so it renders
                # again with a longer tail, up to the 15 s validate allows.  The last try's render stays, with its
                # report.
                tails = [q['clock']['tail_seconds']] + [x for x in (10, 15) if x > q['clock']['tail_seconds']]
                # The other parts may barely sound in the passage (a held note's last moment): they play at their own
                # level.
                quiet = {t['id'] for t in q['tracks'] if t['id'] != track_id}
                for k, tail in enumerate(tails):
                    q['clock']['tail_seconds'] = tail
                    validate(q)
                    from . import vst3  # a version's project carries its states and clips, copied before it is written

                    vst3.copy_states(q, Path(project_file).resolve().parent, folder)
                    clips.copy_files(q, Path(project_file).resolve().parent, folder)
                    save_json(folder / 'song.json', q)
                    try:
                        # A draft: the audition plays the master and measures the stem, which a full render would
                        # only add to.
                        # (its tail has to be quiet, as a full render's: a tail that still sounds is the cue below to
                        # render again with a longer one)
                        render(
                            folder / 'song.json',
                            made,
                            config_file,
                            cache,
                            draft=True,
                            quiet=quiet,
                            jobs=jobs,
                            tail_fails=True,
                        )
                        break
                    except ValueError:
                        report = made / 'report.json'
                        checks = (
                            json.loads(report.read_text(encoding='utf-8')).get('checks', {}) if report.is_file() else {}
                        )
                        if [c for c, ok in checks.items() if not ok] != ['tail_quiet']:
                            raise
                        if k == len(tails) - 1:
                            # the render's advice names more seconds of tail, past the 15 s a project takes, and
                            # would send the user there: say what is left to do instead
                            raise ValueError(
                                f'{current}: its master still sounds at the end of a {tail:g} s tail, the longest a '
                                'project takes, so no tail ends it here (its own reverb or delay rings on): hear '
                                'the other sounds without it, or this one on a passage that ends in a rest; '
                                f'{made / "report.json"} has how loud it still is'
                            ) from None
                        # This run's own render, made again with a longer tail: only what its record lists goes; a file
                        # put there meanwhile keeps it, and the audition stops rather than remove it (the whole folder
                        # went).
                        if not files.remove_own(made):
                            raise ValueError(
                                f'{made} holds files the render did not write, or another run is '
                                'working in it; move them away and run the audition again'
                            ) from None
                stem, rate = audio.read_wav(made / 'stems' / f'{track_id}.wav')[0], audio.RATE
                master = audio.read_wav(made / 'master.wav')[0]
                lufs = audio.measure(cfg, made / 'master.wav', folder, 'measure')['integrated_lufs']
                played = sound or (('surge', part['surge']['preset']) if part['engine'] == 'surge' else None)
                receipts = json.loads((made / 'stem_receipts.json').read_text(encoding='utf-8'))
                heard = next((r.get('surge') for r in receipts if r.get('track') == track_id), None) or {}
                row = {
                    'order': i + 1,
                    'sound': label(sound),
                    'engine': part['engine'],
                    'master_lufs': round(lufs, 2),
                    'part_rms_dbfs': round(20 * math.log10(max(1e-12, audio.rms(stem))), 1),
                    'part_brightness': brightness(stem, rate),
                }
                if left_out:
                    row['performance_left_out'] = left_out
                # what a character changed, on the part's longest held note in its raw take, for every engine;
                # the receipt's parameters and range exception even where no note can be measured; they describe
                own = next((r.get('character') for r in receipts if r.get('track') == track_id), None)
                figures = {'past_measured': own.get('past_measured', []), 'params': own.get('params')} if own else {}
                with contextlib.suppress(OSError, ValueError, StopIteration, KeyError):
                    figures.update(note_figures(made, q, track_id, cache))
                if figures:
                    row['character_figures'] = figures
                if heard:
                    # What actually played: a Surge part falls back to a built-in preset where Surge or its patch is
                    # missing; the settings the patch was played with, where any.
                    row['rendered_with'] = heard.get('rendered_with')
                    if heard.get('played_as'):
                        row['played_as'] = heard['played_as']
                    if heard.get('rendered_with') != 'Surge XT':
                        row['fallback'], row['reason'] = heard.get('fallback'), heard.get('reason')
                        played = None
                if played and played[0] == 'surge':
                    from . import plugins

                    named = played[1]
                    if plugins.split(named):  # a plugin's own patch: its measured row by the token it played by
                        try:
                            named = plugins.surge_token(named)
                        except (ValueError, plugins.PluginProblem):
                            pass
                    found = controls.get(named) or surge.row(named)
                    if found:
                        row['surge_controls'] = {k: found[k] for k in ('wheel', 'macros') if k in found}
                    described = surge.presets()['presets'].get(named) or surge.row(named) or {}
                    if described.get('character'):
                        row['surge_character'] = described['character']
                rows.append(row)
                cuts.append((master, made))
                files.register_tree(output, skip={*renders, output / 'cache'})  # each version
            # each version's distance from the recording (the part with no character) on that note: the mean absolute
            # difference of their third-octave levels (dB)
            recording = next((r for r in rows if r['sound'] == 'without_character'), None) or (
                rows[0] if not isinstance(track.get('character'), dict) else None
            )
            ref = (recording or {}).get('character_figures', {}).get('spectrum_db')
            for r in rows:
                fig = r.get('character_figures')
                if fig and ref is not None and fig.get('spectrum_db') is not None and r is not recording:
                    a, b = np.asarray(fig['spectrum_db']), np.asarray(ref)
                    keep = (a > -90) & (b > -90)
                    if keep.any():
                        fig['distance_db_from_recording'] = round(float(np.mean(np.abs(a[keep] - b[keep]))), 2)
                if fig:
                    fig.pop('spectrum_db', None)
            current = 'the A/B'
            # The passage's length as played, plus a short ring-out; the quietest cut's loudness for all.  Each cut is
            # measured as it plays: the whole master's loudness counts a ring-out the cut leaves out, which played a
            # long release up to 2 LU above the version it was matched to.
            # (each version as its render played it: a version-2 passage's clock carries the conductor's line, and the
            # authored clock cut a slowed close's last note off)
            from .perform import played_clock

            n = max(int((played_clock(made, v[2]).end + TAIL_S) * audio.RATE) for (_, made), v in zip(cuts, versions))
            fade = int(0.03 * audio.RATE)
            played = []
            for (master, made), row, v in zip(cuts, rows, versions):
                cut = np.zeros((n, master.shape[1]))
                part = np.asarray(master[:n], dtype=np.float64)
                cut[: len(part)] = part
                cut[n - fade :] *= np.linspace(1, 0, fade)[:, None]
                heard = made.parent / own_name(v[2], 'cut.wav')
                audio.write_wav(heard, cut.astype(np.float32))
                try:
                    lufs = audio.measure(cfg, heard, made.parent, 'measure_cut')['integrated_lufs']
                except ValueError as e:  # a silent cut has no loudness to match
                    raise ValueError(
                        f"{row['sound']}: nothing audible in the passage ({e}); check the part's notes and level"
                    ) from e
                row['cut_lufs'] = round(lufs, 2)
                played.append((cut, lufs))
            target = min(l for _, l in played)
            pieces = []
            for cut, lufs in played:
                pieces += [cut * 10 ** ((target - lufs) / 20), np.zeros((int(GAP_S * audio.RATE), cut.shape[1]))]
            both = np.concatenate(pieces[:-1])
            peak = float(np.max(np.abs(both)))
            if peak > 0.89:
                both *= 0.89 / peak
                target += 20 * math.log10(0.89 / peak)  # the level every version now plays at
            audio.write_wav(output / 'audition.wav', both.astype(np.float32))
            audio.ffmpeg(
                cfg,
                ['-i', output / 'audition.wav', '-c:a', 'libmp3lame', '-b:a', '256k', output / 'audition.mp3'],
                output,
                'audition_mp3',
            )
            record.update(
                status='PASS',
                each_seconds=round(n / audio.RATE, 2),
                gap_seconds=GAP_S,
                loudness_lufs=round(target, 2),
                note="Played in this order at one loudness. The figures describe the part's sound (its stem, "
                'before its bus and the shared reverbs); they do not rank the sounds: listen.',
            )
            fell = [r['sound'] for r in rows if r.get('fallback')]
            if fell:
                record['fallbacks'] = fell
                record['note'] += (
                    ' ' + ', '.join(fell) + ' played the fallback preset named in each row, not the '
                    'Surge patch asked for, so they are not an A/B of those patches.'
                )
            return record
        except BaseException as e:
            record.update(status='FAIL', failed={'version': current, 'error': str(e) or type(e).__name__})
            raise
        finally:
            save_json(output / 'audition.json', record)
            # What the audition wrote, for clean; each render and the cache keep their own records.
            with contextlib.suppress(OSError):
                files.register_tree(output, skip={*renders, output / 'cache'})
