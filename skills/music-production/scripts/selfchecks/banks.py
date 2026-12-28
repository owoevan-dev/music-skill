"""selfcheck.py's checks of one area. SoundFont banks and their sources: the SoundFont reader and writer, soundbank.py's build, split, cut and cleaning, the WAV, AIFF and FLAC readers, and the lookups of presets and sounds.

Each check is a function of S, named in CHECKS (whatever the configuration) or CONFIG_CHECKS (only with one); S holds
selfcheck.checks' work folder, configuration, judging helpers and bank fixture, and with a configuration the example
render's project, cache and render.  selfcheck runs the checks in its one order (ROSTER, and with a configuration
ROSTER_CONFIG).  Paths are the scripts folder's (SCRIPTS), as they were when these checks lived in selfcheck.py."""

import json
import numpy as np
import os
import struct
from musiclib import audio
from musiclib.model import file_hash, save_json
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]  # the skill's scripts folder, selfcheck.py's own
# soundbank.moved_words on a fixed input, for the ratios 3103/3483, 3483/3103 and 1/2, and the resampler's own numbers
# for the first before they are rounded: the same on every machine
FIXED_DIGESTS = [
    '7c4df2f3bb52f19a329ebb5d92f1ba83e6173caf4007e39998fb68fd7baae5c7',
    'd9611108f6eece71f91e0eb912c96c1483ba84a463149a376cb3f1e492b23803',
    '29549e59d312398a49368b63e6567acdb63c9ff669bce9b61775984a37ac25e4',
    '604dff0d19a52ad4f2f57b5a04da2ced01162c6f4f54bea1fe9295acc23cf9e8',
]


def sf2_roundtrip(S):
    work = S['work']
    from musiclib import sf2

    tone = (0.4 * np.sin(2 * np.pi * 440 * np.arange(4800) / 48000)).astype(np.float32)
    sf2.write(
        work / 'tiny.sf2',
        'tiny',
        [{'name': 'A4', 'data': tone, 'rate': 48000, 'root': 69}],
        [
            {
                'name': 'inst',
                'global': {38: sf2.timecents(0.2)},
                'zones': [{'gens': {43: (60, 80), 44: (1, 127)}, 'sample': 0}],
            }
        ],
        [{'name': 'tiny', 'bank': 0, 'program': 0, 'global': {}, 'zones': [{'gens': {}, 'instrument': 0}]}],
    )
    bank = sf2.read(work / 'tiny.sf2')
    inv = sf2.inventory(bank)[0]
    back = sf2.load_sample(bank, 0)
    assert inv['keys'] == [60, 80] and inv['samples'] == 1 and inv['sample_rates'] == [48000]
    assert np.max(np.abs(back - np.round(tone * 32767) / 32767)) < 1e-4
    # A bank past SoundFont 2's 16-bit indices is refused as ValueError before anything is written: struct.error went
    # past the commands' handlers (an SFZ of 14,000 regions reaches it): 22,000 zones of four
    # generators, and 65,537 samples whose last stereo pair links past 65,535
    many = [{'gens': {43: (k % 128, k % 128), 58: 60, 51: 0}, 'sample': 0} for k in range(22000)]
    mono = {'name': 's', 'data': tone[:2], 'rate': 48000, 'root': 69}
    pair = [{**mono, 'name': 'L', 'link': 65536, 'type': 4}, {**mono, 'name': 'R', 'link': 65535, 'type': 2}]
    for samples, zones in (([mono], many), ([mono] * 65535 + pair, [{'gens': {}, 'sample': 0}])):
        try:
            sf2.write(
                work / 'too_many.sf2',
                'too many',
                samples,
                [{'name': 'inst', 'zones': zones}],
                [{'name': 'p', 'bank': 0, 'program': 0, 'zones': [{'gens': {}, 'instrument': 0}]}],
            )
            raise AssertionError('a bank past its indices written')
        except ValueError as e:
            assert 'index limit' in str(e), e
    assert not (work / 'too_many.sf2').exists()
    return inv


def sf2_inventory(S):
    # sf2.inventory, which `soundbank.py inspect` prints and 0.8's instrument lookup reads, on a bank whose contents
    # are known: keys over every zone (a zone with no key range spans 0-127), velocity layers, samples, their rates
    # and seconds, looped zones. Two one-line faults in it passed every check before (0.8's mutation run).
    work = S['work']
    from musiclib import sf2

    a = (0.3 * np.sin(2 * np.pi * 220 * np.arange(4800) / 48000)).astype(np.float32)
    b = (0.3 * np.sin(2 * np.pi * 110 * np.arange(9600) / 24000)).astype(np.float32)
    sf2.write(
        work / 'inventory.sf2',
        'inventory',
        [
            {'name': 'a', 'data': a, 'rate': 48000, 'root': 57, 'loop': (100, 4000)},
            {'name': 'b', 'data': b, 'rate': 24000, 'root': 45},
        ],
        [
            {
                'name': 'inst',
                'global': {},
                'zones': [
                    {'gens': {43: (40, 50), 44: (1, 63), 54: 1}, 'sample': 0},
                    {'gens': {44: (64, 127)}, 'sample': 1},
                ],
            }
        ],
        [{'name': 'inventory', 'bank': 0, 'program': 5, 'global': {}, 'zones': [{'gens': {}, 'instrument': 0}]}],
    )
    inv = sf2.inventory(sf2.read(work / 'inventory.sf2'))
    assert inv == [
        {
            'preset': 'inventory',
            'bank': 0,
            'program': 5,
            'keys': [0, 127],
            'velocity_layers': 2,
            'samples': 2,
            'sample_rates': [24000, 48000],
            'sample_seconds': 0.5,
            'looped_zones': 1,
        }
    ], inv
    return inv[0]


def kit_build(S):
    rejects, work = S['rejects'], S['work']
    import wave
    from musiclib import sf2
    from soundbank import build

    root = work / 'kit_source'
    t = np.arange(14400) / 48000
    s = np.sin(2 * np.pi * 200 * t) * np.exp(-t / 0.05)

    def wav(path, x):
        path.parent.mkdir(parents=True, exist_ok=True)
        q = np.clip(np.round(x * 32767), -32768, 32767).astype('<i2')
        with wave.open(str(path), 'wb') as w:
            w.setnchannels(q.shape[1])
            w.setsampwidth(2)
            w.setframerate(48000)
            w.writeframes(q.tobytes())

    for dyn, a in (('1', 0.25), ('2', 0.5)):
        for rr in '12':
            wav(root / 'kick' / 'close' / f'k_vl{dyn}_rr{rr}.wav', (a * s)[:, None])
            wav(root / 'kick' / 'oh' / f'k_vl{dyn}_rr{rr}.wav', np.repeat((0.8 * a * s)[:, None], 2, 1))
    wav(root / 'hat' / 'close' / 'h_vl1_rr1.wav', (0.125 * s)[:, None])
    kick = {
        'mics': [{'dir': 'kick/close', 'gain': 1.0, 'pan': 0.5}, {'dir': 'kick/oh', 'gain': 0.5}],
        'template': 'k_vl{dyn}_rr{rr}.wav',
        'root': 36,
        'keys': [36, 36],
        'dynamics': ['1', '2'],
        'velocity': {'1': [1, 64], '2': [65, 127]},
        'level': 'peak',
        'match_notes': False,
        'pitch_check': False,
        'rr_block': 1,
        'velocity_attenuation_cb': 60,
        'velocity_filter_cents': 0,
    }
    hat = {
        'mics': [{'dir': 'hat/close'}],
        'template': 'h_vl{dyn}_rr{rr}.wav',
        'root': 42,
        'keys': [42, 42],
        'dynamics': ['1'],
        'velocity': {'1': [1, 127]},
        'level': 'peak',
        'match_notes': False,
        'pitch_check': False,
        'exclusive_class': 1,
    }
    spec = {
        'name': 'kit',
        'presets': [{'name': 'kit', 'program': 0, 'level_reference': 'preset', 'layers': [kick, hat]}],
    }
    kit_receipt = build(spec, root, work / 'kit.sf2')
    bank = sf2.read(work / 'kit.sf2')
    # A kit's takes are not pitch-measured: pitch_check is false (a mutant that read the switch from another field
    # measured them: 0.8's second mutation sample, 2026-11-15).
    assert kit_receipt['files'] and all(r['f0_hz'] is None for r in kit_receipt['files']), [
        (r['file'], r['f0_hz']) for r in kit_receipt['files']
    ]
    # A microphone's `name` changes a take's file name, never its folder: a separator, "..", or on Windows a drive
    # names another place.  One that keeps the folder is used.
    for swap in (['k_', '../close/k_'], ['k_', 'sub/k_'], ['k_vl1_rr1.wav', '..']):
        odd = {**kick, 'mics': [kick['mics'][0], {**kick['mics'][1], 'name': swap}]}
        try:
            build(
                {'name': 'kit', 'presets': [{'name': 'kit', 'program': 0, 'layers': [odd]}]},
                root,
                work / 'kit_odd.sf2',
            )
            raise AssertionError(swap)
        except ValueError as e:
            assert 'file name, not its folder' in str(e), e
    if os.name == 'nt':
        odd = {**kick, 'mics': [kick['mics'][0], {**kick['mics'][1], 'name': ['k_', 'D:k_']}]}
        try:
            build(
                {'name': 'kit', 'presets': [{'name': 'kit', 'program': 0, 'layers': [odd]}]},
                root,
                work / 'kit_odd.sf2',
            )
            raise AssertionError('a drive in a take name')
        except ValueError as e:
            assert 'file name, not its folder' in str(e), e
    assert not (work / 'kit_odd.sf2').exists()
    assert sf2.inventory(bank)[0]['keys'] == [36, 42]
    names = {x['name']: i for i, x in enumerate(bank['samples'])}
    peak = lambda n: float(np.max(np.abs(sf2.load_sample(bank, names[n]))))
    # The close microphone panned right of a centred overhead pair; the hat keeps its recorded level against the kick.
    pan_ratio = peak('k_vl2_rr1R') / peak('k_vl2_rr1L')
    balance = peak('h_vl1_rr1') / peak('k_vl2_rr1R')
    assert (
        abs(pan_ratio - (0.5 * 0.75**0.5 + 0.2) / (0.5 * 0.25**0.5 + 0.2)) < 0.01
        and abs(balance - 0.125 / (0.5 * 0.75**0.5 + 0.2)) < 0.005
    ), (pan_ratio, balance)
    kz, hz = bank['instruments'][0]['zones'], bank['instruments'][1]['zones']
    assert (
        set(kz[0]['mods']) == {(0x0502, 48, 60, 0, 0), (0x0102, 8, 0, 0, 0), (0x0102, 8, 0, 0x0C02, 0)}
        and not hz[0]['mods']
    )
    assert all(z['gens'].get(57) == 1 for z in hz if z['target'] is not None) and not any(57 in z['gens'] for z in kz)
    rr = {
        bank['samples'][z['target']]['name'][:9]: z['gens'][44]
        for z in kz
        if z['target'] is not None and z['gens'][44][0] in (65, 66)
    }
    assert rr == {'k_vl2_rr1': (65, 65), 'k_vl2_rr2': (66, 66)}, rr
    (root / 'kick' / 'oh' / 'k_vl1_rr2.wav').unlink()
    rejects(lambda: build(spec, root, work / 'kit_missing.sf2'))
    return {'pan_ratio': round(pan_ratio, 3), 'hat_vs_kick': round(balance, 4), 'velocity_mods': len(kz[0]['mods'])}


def loop_build(S):
    work = S['work']
    from musiclib import sf2
    from musiclib.loop import write_wav
    from soundbank import build

    root = work / 'loop_source'
    root.mkdir(parents=True, exist_ok=True)
    rate = 48000
    t = np.arange(3 * rate) / rate
    # Three sustained takes, each looped from 1 s to its end; the middle one was recorded 6 dB hot and every take
    # sags 6 dB over the last 0.4 s of its loop, as a bow easing off.
    for name, f0, amp in (('A3', 220.0, 0.1), ('C4', 261.63, 0.2), ('D#4', 311.13, 0.1)):
        x = amp * np.where(t < 2.6, 1, 0.5) * np.sin(2 * np.pi * f0 * t)
        write_wav(root / f'c_{name}.wav', np.repeat(x[:, None], 2, 1), rate, len(x))
    layer = {
        'dir': '.',
        'template': 'c_{note}.wav',
        'dynamics': ['default'],
        'velocity': {'default': [1, 127]},
        'keys': [55, 66],
        'loop': 'recorded',
        'loop_repair': {'sag_db': 1.5, 'crossfade': 0.12},
        'match_notes': 'local',
        'vibrato': {'rate_hz': 5.5, 'depth_cents': 12, 'delay_seconds': 0.35},
        'velocity_attenuation_cb': 300,
        'velocity_curve': 'linear',
    }
    build({'name': 'loops', 'presets': [{'name': 'held', 'program': 42, 'layers': [layer]}]}, root, work / 'loops.sf2')
    bank = sf2.read(work / 'loops.sf2')
    inv = sf2.inventory(bank)[0]
    zones = bank['instruments'][0]['zones']
    glob = zones[0]
    assert inv['looped_zones'] == inv['samples'] == 6 and all(z['gens'].get(54) == 1 for z in zones[1:]), inv
    assert {k: glob['gens'][k] for k in (6, 23, 24)} == {6: 12, 23: sf2.timecents(0.35), 24: -686}
    assert set(glob['mods']) == {(0x0502, 48, 0, 0, 0), (0x0102, 48, 300, 0, 0)}, glob['mods']
    # Each loop now ends before the sag, the frames after its end repeat its first ones, and the hot take was evened.
    peaks = {}
    for i, s in enumerate(bank['samples']):
        x = sf2.load_sample(bank, i)
        ls, le = s['loop'][0] - s['start'], s['loop'][1] - s['start']
        peaks[s['name']] = float(np.max(np.abs(x[:rate])))
        assert (
            ls == rate and 1.9 * rate < le <= 2.6 * rate and np.allclose(x[le : le + 8], x[ls : ls + 8], atol=2e-4)
        ), (s['name'], ls, le)
    hot = 20 * np.log10(peaks['c_C4R'] / peaks['c_A3R'])
    assert abs(hot) < 0.2, peaks
    recorded = [round((s['loop'][0] - s['start']) / rate, 3), round((s['loop'][1] - s['start']) / rate, 3)]
    # A take with no loop of its own and a key noise at 1.9 s: the loop found in it, crossfade included, keeps clear.
    import wave

    y = 0.1 * np.where(t < 2.6, 1, 0.5) * np.sin(2 * np.pi * 329.63 * t)
    y[int(1.9 * rate) : int(1.905 * rate)] += 0.5
    (root / 'found').mkdir(exist_ok=True)
    q = np.round(np.repeat(y[:, None], 2, 1) * 32767).astype('<i2')
    with wave.open(str(root / 'found' / 'f_E4.wav'), 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(q.tobytes())
    found = {
        **layer,
        'dir': 'found',
        'template': 'f_{note}.wav',
        'keys': [60, 70],
        'loop': 'found',
        'loop_window': [0.5, 600.0],
        'loop_repair': {'sag_db': 1.5, 'crossfade': 0.1},
    }
    build({'name': 'found', 'presets': [{'name': 'held', 'program': 42, 'layers': [found]}]}, root, work / 'found.sf2')
    fb = sf2.read(work / 'found.sf2')
    f = fb['samples'][0]
    ls, le = (f['loop'][0] - f['start']) / rate, (f['loop'][1] - f['start']) / rate
    assert (
        le - ls >= 0.8
        and (ls - 0.1 > 1.905 or le < 1.9)
        and all(z['gens'].get(54) == 1 for z in fb['instruments'][0]['zones'][1:])
    ), (ls, le)
    return {
        'loop_seconds': recorded,
        'hot_take_after_db': round(hot, 2),
        'found_loop_seconds': [round(ls, 3), round(le, 3)],
    }


def across_levels(S):
    work = S['work']
    from musiclib import sf2
    from musiclib.loop import write_wav
    from soundbank import build

    root = work / 'across_source'
    root.mkdir(parents=True, exist_ok=True)
    rate = 48000
    t = np.arange(int(1.5 * rate)) / rate
    # Two recorded dynamics on six notes: the loud one even, the soft one 2 dB quieter each note up (a soft layer
    # recorded quieter in the treble).  Local levels keep each layer's own slope, so the velocity split jumps more
    # and more up the keyboard; "across" puts both dynamics of every note at one level.
    notes = ('C3', 'E3', 'G3', 'C4', 'E4', 'G4')
    for k, (name, f0) in enumerate(zip(notes, (130.81, 164.81, 196.0, 261.63, 329.63, 392.0))):
        tone = np.exp(-t / 0.8) * (np.sin(2 * np.pi * f0 * t) + 0.3 * np.sin(4 * np.pi * f0 * t))
        for dyn, amp in (('p', 0.08 * 10 ** (-2 * k / 20)), ('f', 0.3)):
            write_wav(root / f'a_{name}_{dyn}.wav', (amp * tone)[:, None], rate, len(t))
    steps = {}
    for mode in ('local', 'across'):
        layer = {
            'dir': '.',
            'template': 'a_{note}_{dyn}.wav',
            'dynamics': ['p', 'f'],
            'velocity': {'p': [1, 64], 'f': [65, 127]},
            'keys': [48, 67],
            'match_notes': mode,
            'layer_levels_db': {'p': 0, 'f': 0},
            'match_limit_db': 12,
            'pitch_check': False,
        }
        build(
            {'name': 'across', 'presets': [{'name': 'keys', 'program': 0, 'layers': [layer]}]},
            root,
            work / f'across_{mode}.sf2',
        )
        bank = sf2.read(work / f'across_{mode}.sf2')
        rms = {
            s['name']: 20 * np.log10(np.sqrt(np.mean(sf2.load_sample(bank, i)[:rate].astype(float) ** 2)))
            for i, s in enumerate(bank['samples'])
        }
        lvl = lambda n, d: next(v for k, v in rms.items() if k.startswith(f'a_{n}_{d}'))
        steps[mode] = [round(lvl(n, 'f') - lvl(n, 'p'), 2) for n in notes]
    assert max(map(abs, steps['across'])) < 0.2 and steps['local'][-1] - steps['local'][0] > 4, steps
    return {'split_step_db_local': steps['local'], 'split_step_db_across': steps['across']}


def expressive_bank(S):
    work, xf_bank = S['work'], S['xf_bank']
    from musiclib import layered, sf2

    bank, plain = sf2.read(xf_bank()), sf2.read(work / 'xf_plain.sf2')
    # Dynamics play a program's recorded layers, which only its bank-0 preset has: review --config and the render
    # name another bank's preset, or a bank without layers, with the programs that have them.
    part = lambda patch: {'id': 'v', 'performance': {'notes': {}, 'dynamics': [[0, 64]]}, 'patch': patch}
    off = layered.unsupported(part({'bank': 1, 'program': 48}), xf_bank())
    bare = layered.unsupported(part({'bank': 0, 'program': 48}), work / 'xf_plain.sf2')
    assert layered.unsupported(part({'bank': 0, 'program': 48}), xf_bank()) is None
    # A preset the bank lacks is refused before synthesis, with what the bank has: FluidSynth put another in its
    # place, which the render found only after synthesis.
    assert 'no preset at bank 1 program 48' in layered.unsupported(
        {**part({'bank': 1, 'program': 48}), 'performance': {'notes': {}}}, xf_bank()
    )
    assert 'bank 1 program 48' in off and '48 (held)' in off and 'has none' in bare and 'at bank 0: none' in bare, (
        off,
        bare,
    )
    assert sorted((x['bank'], x['program']) for x in bank['presets']) == [
        (0, 48),
        (16, 48),
        (17, 48),
        (32, 48),
        (33, 48),
    ]
    # The derived presets reuse the stored takes: the samples are the plain build's, byte for byte.
    assert len(bank['samples']) == len(plain['samples']) and all(
        sf2.load_sample(bank, i).tobytes() == sf2.load_sample(plain, i).tobytes() for i in range(len(plain['samples']))
    )
    derived = [i for i in bank['instruments'] if ' d' in i['name'] or ' L' in i['name']]
    assert len(derived) == 4 and all(
        set(i['zones'][0]['mods']) == {(0x0502, 48, 0, 0, 0), (0x0102, 8, 0, 0, 0), (0x0102, 8, 0, 0x0C02, 0)}
        for i in derived
    )
    legato = [i for i in derived if ' L' in i['name']]
    rate = 48000
    offsets = [
        (z['gens'].get(0, 0) + 32768 * z['gens'].get(4, 0)) / rate
        for i in legato
        for z in i['zones']
        if z['target'] is not None
    ]
    # The takes reach 2 dB under their steady level at about 0.24 s: legato entries start there (+20 ms).
    assert all(0.2 < o < 0.32 for o in offsets) and all(
        i['zones'][0]['gens'][34] == sf2.timecents(0.01) for i in legato
    ), offsets
    return {'presets': len(bank['presets']), 'legato_offset_s': [round(min(offsets), 3), round(max(offsets), 3)]}


def ring_cut(S):
    work = S['work']
    import wave
    from soundbank import build
    from musiclib import sf2

    # Two struck tones that fall 60 dB in 2 s and in 5 s, recorded 8 s long: each is kept to its own ring.
    root = work / 'ring_source'
    root.mkdir(parents=True, exist_ok=True)
    rate = 48000
    t = np.arange(8 * rate) / rate
    for name, f0, fall in (('C4', 261.63, 2.0), ('G4', 392.0, 5.0)):
        x = 0.5 * np.sin(2 * np.pi * f0 * t) * 10 ** (-3 * t / fall)
        q = np.clip(np.round(np.repeat(x[:, None], 2, 1) * 32767), -32768, 32767).astype('<i2')
        with wave.open(str(root / f'r_{name}_f.wav'), 'wb') as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(rate)
            w.writeframes(q.tobytes())
    layer = {
        'dir': '.',
        'template': 'r_{note}_{dyn}.wav',
        'dynamics': ['f'],
        'velocity': {'f': [1, 127]},
        'keys': [55, 72],
        'level': 'peak',
        'ring_db': -60,
        'max_seconds': 7,
    }
    lengths = lambda bank: sorted(round((x['end'] - x['start']) / rate, 2) for x in bank['samples'][::2])
    build({'name': 'ring', 'presets': [{'name': 'struck', 'program': 0, 'layers': [layer]}]}, root, work / 'ring.sf2')
    free = lengths(sf2.read(work / 'ring.sf2'))
    build(
        {'name': 'ring', 'presets': [{'name': 'struck', 'program': 0, 'layers': [{**layer, 'max_seconds': 3}]}]},
        root,
        work / 'ring_capped.sf2',
    )
    capped = lengths(sf2.read(work / 'ring_capped.sf2'))
    assert abs(free[0] - 2.05) < 0.15 and abs(free[1] - 5.05) < 0.15 and abs(capped[1] - 3) < 0.05, (free, capped)
    # Two layers of one build that cut the same take otherwise each keep their own cut: the G4 take stays 5 s long
    # in one preset and 3 s in the other (a take loaded once was shared by its file name alone, so the second
    # preset got the first's).
    both = {
        'name': 'ring',
        'presets': [
            {'name': 'struck', 'program': 0, 'layers': [layer]},
            {'name': 'capped', 'program': 1, 'layers': [{**layer, 'max_seconds': 3}]},
        ],
    }
    build(both, root, work / 'ring_both.sf2')
    shared = lengths(sf2.read(work / 'ring_both.sf2'))
    assert any(abs(x - 3) < 0.05 for x in shared) and any(abs(x - 5.05) < 0.15 for x in shared), shared
    return {'kept_seconds': free, 'capped_at_3s': capped, 'one_build_two_cuts': shared}


def denoise_keeps_each_layers_partials(S):
    # Two layers that denoise one take but give it different measured pitches keep each its own partials as
    # recorded: the take loaded once was shared by everything but that pitch, so the second layer got the first's
    # cleaning.
    work = S['work']
    import wave
    from soundbank import build
    from musiclib import sf2

    root = work / 'partials_source'
    root.mkdir()
    rate = 48000
    t = np.arange(6 * rate) / rate
    rng = np.random.default_rng(5)
    # quiet frames over 35 dB under the loud ones, as soundbank.quiet_power needs
    x = 0.3 * np.exp(-t) * (np.sin(2 * np.pi * 110 * t) + np.sin(2 * np.pi * 165 * t)) + 0.0005 * rng.standard_normal(
        len(t)
    )
    q = np.clip(np.round(np.repeat(x[:, None], 2, 1) * 32767), -32768, 32767).astype('<i2')
    with wave.open(str(root / 'p_a_f.wav'), 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(q.tobytes())
    layer = {
        'dir': '.',
        'template': 'p_{id}_{dyn}.wav',
        'dynamics': ['f'],
        'velocity': {'f': [1, 127]},
        'keys': [40, 64],
        'level': 'peak',
        'denoise': {'reduce_db': 12, 'keep_partials_below': 300},
    }
    spec = {
        'name': 'partials',
        'presets': [
            {'name': 'on_a', 'program': 0, 'layers': [{**layer, 'pitches': {'a': 45.0}}]},
            {'name': 'on_e', 'program': 1, 'layers': [{**layer, 'pitches': {'a': 52.0}}]},
        ],
    }
    build(spec, root, work / 'partials.sf2')
    bank = sf2.read(work / 'partials.sf2')
    data = [sf2.load_sample(bank, i).tobytes() for i in range(len(bank['samples']))]
    # each layer's two channels, its own cleaning
    assert len(data) == 4 and set(data[:2]).isdisjoint(data[2:]), len(set(data))
    return {'samples': len(data), 'shared_between_layers': 0}


def aiff(path, x, rate, bits=16):
    """A big-endian PCM AIFF, as the University of Iowa recordings are published."""
    x = np.asarray(x, dtype=np.float64)
    x = x[:, None] if x.ndim == 1 else x
    e = int(np.floor(np.log2(rate)))
    q = np.clip(np.round(x * (2 ** (bits - 1) - 1)), -(2 ** (bits - 1)), 2 ** (bits - 1) - 1).astype(np.int64).ravel()
    data = (
        b''.join(int(v).to_bytes(bits // 8, 'big', signed=True) for v in q) if bits == 24 else q.astype('>i2').tobytes()
    )
    comm = struct.pack('>hIh', x.shape[1], len(x), bits) + struct.pack('>HQ', 16383 + e, int(rate) << (63 - e))
    body = (
        b'AIFF' + b'COMM' + struct.pack('>I', 18) + comm + b'SSND' + struct.pack('>I', 8 + len(data)) + b'\0' * 8 + data
    )
    Path(path).write_bytes(b'FORM' + struct.pack('>I', len(body)) + body)


def chromatic_run():
    """Six notes C4-F4 played one at a time as a sample library records them: D4 twice (first 45 cents flat), a
    breath between C#4 and D4, E4 slurred into F4 with no gap."""
    rate = 44100
    rng = np.random.default_rng(7)
    parts = []
    truth = []

    def tone(midi, cents, sec):
        t = np.arange(int(sec * rate)) / rate
        f = 440 * 2 ** ((midi + cents / 100 - 69) / 12)
        y = sum(np.sin(2 * np.pi * k * f * t) / k for k in range(1, 9)) * 0.15
        env = np.minimum(1, t / 0.02) * np.minimum(1, (t[-1] - t) / 0.05)
        return y * env

    gap = lambda sec: np.zeros(int(sec * rate))
    for midi, cents, lead in ((60, 8, 0.3), (61, -12, 0.15), (62, -45, 0.6), (62, 4, 0.15), (63, 0, 0.15)):
        parts.append(gap(lead))
        if midi == 62 and cents == -45:  # the breath sits in the middle of the gap before the flat take
            parts[-1][int(0.2 * rate) : int(0.4 * rate)] = rng.normal(0, 0.01, int(0.2 * rate))
        truth.append((midi, cents, sum(map(len, parts)) / rate))
        parts.append(tone(midi, cents, 1.2))
    parts.append(gap(0.15))
    truth.append((64, -5, sum(map(len, parts)) / rate))
    t = np.arange(int(2.4 * rate)) / rate
    f = np.where(t < 1.2, 440 * 2 ** ((64 - 0.05 - 69) / 12), 440 * 2 ** ((65 + 0.1 - 69) / 12))
    ph = 2 * np.pi * np.cumsum(f) / rate
    y = (
        sum(np.sin(k * ph) / k for k in range(1, 9))
        * 0.15
        * np.minimum(1, t / 0.02)
        * np.minimum(1, (t[-1] - t) / 0.05)
    )
    parts.append(y)
    truth.append((65, 10, truth[-1][2] + 1.2))
    parts.append(gap(0.3))
    return np.concatenate(parts), rate, [x for x in truth if not (x[0] == 62 and x[1] == -45)]


def split_run(S):
    rejects, work = S['rejects'], S['work']
    from soundbank import split_sources, read_audio

    root = work / 'split_source'
    root.mkdir(parents=True, exist_ok=True)
    x, rate, truth = chromatic_run()
    aiff(root / 'T.mf.C4F4.aiff', x, rate)
    aiff(root / 'T24.aiff', np.stack([x, -x], 1), rate, 24)
    a, ia = read_audio(root / 'T.mf.C4F4.aiff')
    b, ib = read_audio(root / 'T24.aiff')
    assert (
        ia['rate'] == ib['rate'] == rate
        and ib['channels'] == 2
        and np.abs(a[:, 0] - b[:, 0]).max() < 1e-4
        and np.abs(b[:, 0] + b[:, 1]).max() < 1e-6
    )
    group = {'name': 'T', 'files': [{'file': 'T.mf.C4F4.aiff', 'dyn': 'mf', 'notes': ['C4', 'F4']}]}
    m = split_sources({'groups': [group]}, root, work / 'split_notes')
    save_json(work / 'split_notes' / 'split.json', m)
    got = [(n['file'], n['cents'], n['start'] / rate) for n in m['notes']]
    names = [f'T/T_mf_{k}.wav' for k in ('C4', 'C#4', 'D4', 'D#4', 'E4', 'F4')]
    assert [g[0] for g in got] == names, got
    by = {g[0]: g for g in got}
    for midi, cents, start in truth:
        g = by[f'T/T_mf_{["C", "C#", "D", "D#", "E", "F"][midi - 60]}4.wav']
        assert abs(g[1] - cents) < 4 and -0.03 < start - g[2] < 0.03, (midi, g, cents, start)
    # The retake replaced the flat D4, and no cut reaches into the breath (0.2-0.4 s into the gap before it).
    breath = (truth[1][2] + 1.2 + 0.2, truth[1][2] + 1.2 + 0.4)
    assert all(n['end'] / rate <= breath[0] or n['start'] / rate >= breath[1] for n in m['notes'])
    lacking = {'name': 'T', 'files': [{'file': 'T.mf.C4F4.aiff', 'dyn': 'mf', 'notes': ['C4', 'F#4']}]}
    rejects(lambda: split_sources({'groups': [lacking]}, root, work / 'split_lacking'))
    partial = split_sources({'groups': [{**lacking, 'partial': True}]}, root, work / 'split_partial')
    assert partial['sources'][0]['missing'] == ['F#4'] and len(partial['notes']) == 6
    # A label that becomes part of a note file's name (a group's name, a dynamic, an `out` name) is one name of
    # portable characters: a path in one wrote the note outside the output, over a file that was there.  Two notes
    # never take one name.
    victim = work / 'split_victim_x.wav'
    victim.write_bytes(b'not the splitter')
    whole = {'file': 'T.mf.C4F4.aiff', 'whole': True, 'pitch': False}
    for k, (name, dyn, out) in enumerate(
        (
            ('T', '/../../split_victim', 'x'),
            ('T', 'mf', '/../split_victim_x'),
            ('../T', 'mf', 'x'),
            ('T/U', 'mf', 'x'),
            ('T', 'm:f', 'x'),
            ('CON', 'mf', 'x'),
            ('T', '..', 'x'),
            ('T', 'mf', 'x.'),
            ('T', 5, 'x'),
            ('T', '-mf', 'x'),
            ('T', 'mf', 'x' * 65),
        )
    ):
        try:
            split_sources(
                {'groups': [{'name': name, 'files': [{**whole, 'dyn': dyn, 'out': out}]}]},
                root,
                work / f'split_label_{k}',
            )
            raise AssertionError((name, dyn, out))
        except ValueError as e:
            assert 'a name of letters' in str(e), e
    assert victim.read_bytes() == b'not the splitter'
    try:
        split_sources(
            {'groups': [{'name': 'T', 'files': [{**whole, 'dyn': 'mf', 'out': 'x'}]}] * 2},
            root,
            work / 'split_twice',
        )
        raise AssertionError('one note written over another')
    except ValueError as e:
        assert 'two notes' in str(e), e
    plain = split_sources(
        {'groups': [{'name': 'T.1_a-b', 'files': [{**whole, 'dyn': 'mf', 'out': 'Tam-Tam_40.x'}]}]},
        root,
        work / 'split_labels_kept',
    )
    assert (
        plain['notes'][0]['file'] == 'T.1_a-b/T.1_a-b_mf_Tam-Tam_40.x.wav'
        and (work / 'split_labels_kept' / plain['notes'][0]['file']).is_file()
    )

    # An AIFF's sample rate is held to the range a WAV's is (wavfile.info): the header's number sized working
    # arrays whatever it claimed, and the format's infinity stopped the reader with OverflowError.
    def odd_rate(exponent, mantissa):
        comm = struct.pack('>hIh', 1, 10, 16) + struct.pack('>HQ', exponent, mantissa)
        body = b'AIFF' + b'COMM' + struct.pack('>I', 18) + comm + b'SSND' + struct.pack('>I', 28) + bytes(28)
        (work / 'odd_rate.aiff').write_bytes(b'FORM' + struct.pack('>I', len(body)) + body)
        return work / 'odd_rate.aiff'

    # 2**39 Hz, infinity, 4096 Hz, 0
    for exponent, mantissa in ((16383 + 39, 1 << 63), (0x7FFF, 1 << 63), (16383 + 12, 1 << 63), (0, 0)):
        try:
            read_audio(odd_rate(exponent, mantissa))
            raise AssertionError((exponent, mantissa))
        except ValueError as e:
            assert 'unsupported AIFF' in str(e), e
    return {'notes': len(m['notes']), 'cents': {g[0][7:-4]: g[1] for g in got}}


def split_highpass(S):
    work = S['work']
    from soundbank import split_sources, highpass, spectral_pitch, read_audio

    rate = 44100
    t = np.arange(rate) / rate
    mid = slice(rate // 4, -rate // 4)
    # The zero-phase high-pass: -3 dB at its cutoff, about -36 dB an octave under it (order 6), flat at four times
    # it, and a click left where it was.
    gain = lambda f: (
        20
        * np.log10(np.std(highpass(np.sin(2 * np.pi * f * t), rate, 100)[mid]) / np.std(np.sin(2 * np.pi * f * t)[mid]))
    )
    g = [round(gain(f), 2) for f in (50, 100, 400)]
    assert abs(g[0] + 36.1) < 1 and abs(g[1] + 3.01) < 0.3 and abs(g[2]) < 0.05, g
    click = np.zeros(rate)
    click[rate // 2] = 1
    assert int(np.argmax(np.abs(highpass(click, rate, 100)))) == rate // 2
    # The chromatic run under a 60 Hz hum about 5 dB under its notes, so the gaps are never quiet: the split reads a
    # copy high-passed at 120 Hz (the hum 41 dB under the notes there), cuts the notes from the recording as it is
    # (the hum still in them), and drops the take named in leave_out.
    root = work / 'split_source'
    x, _, truth = chromatic_run()
    aiff(root / 'H.mf.C4F4.aiff', x + 0.1 * np.sin(2 * np.pi * 60 * np.arange(len(x)) / rate), rate)
    group = {
        'name': 'H',
        'files': [{'file': 'H.mf.C4F4.aiff', 'dyn': 'mf', 'notes': ['C4', 'F4'], 'analysis_highpass_hz': 120}],
        'leave_out': [{'dyn': 'mf', 'note': 'D#4', 'why': 'a take judged unusable'}],
    }
    m = split_sources({'groups': [group]}, root, work / 'split_hum')
    got = {n['file'].split('_')[-1][:-4]: n for n in m['notes']}
    assert sorted(got) == sorted(['C4', 'C#4', 'D4', 'E4', 'F4']) and m['sources'][0]['analysis_highpass_hz'] == 120, (
        sorted(got),
        m['sources'],
    )
    for midi, cents, start in truth:
        name = ['C', 'C#', 'D', 'D#', 'E', 'F'][midi - 60] + '4'
        if name in got:
            assert abs(got[name]['cents'] - cents) < 4 and -0.03 < start - got[name]['start'] / rate < 0.03, (
                name,
                got[name],
                cents,
                start,
            )
    y, _ = read_audio(work / 'split_hum' / got['C4']['file'])
    y = np.asarray(y, dtype=np.float64).reshape(len(y), -1)[:, 0]
    n = np.arange(len(y)) / rate
    hum = float(2 * abs(np.mean(y * np.exp(-2j * np.pi * 60 * n))))  # the 60 Hz amplitude in the cut
    assert 0.07 < hum < 0.13, hum
    # Tuning from the spectrum: an A4 played 20 cents flat reads -20 cents.
    f = spectral_pitch(np.sin(2 * np.pi * 440 * 2 ** (-20 / 1200) * t) * 0.3, rate, 69, (0.2, 0.9))
    cents = 1200 * np.log2(f / 440)
    assert abs(cents + 20) < 1, cents
    return {
        'gain_db_at_50_100_400_hz': g,
        'notes': len(got),
        'hum_in_cut': round(hum, 3),
        'spectral_cents': round(float(cents), 2),
    }


def soft_take_from_the_loud_one(S):
    # `soft_from`: a soft dynamic whose recording stands little over its own noise is made from the louder
    # take of the same key.  Known answers on a made-up key: twenty partials that decay as a string's do, a loud
    # take, and a soft take whose partials are 3 dB lower for each one up, under hiss 30 dB louder than the loud
    # take's.  The curve read from the two must be that fall; the take made from it must hold the soft take's
    # partials, its level, and the loud take's hiss lowered, not the soft take's.  The lowest keys once never
    # ended: at 29 Hz between partials the search window reached back to the partial before.
    from soundbank import soft_curve, soft_from_loud, SOFT_PARTIALS

    rate, f0, n = 44100, 220.0, 3 * 44100
    t = np.arange(n) / rate
    rng = np.random.default_rng(7)

    def take(fall_db, noise_db):
        x = sum(
            10 ** ((-2.0 * k - fall_db * k) / 20)
            * np.exp(-t * (1.0 + 0.5 * k))
            * np.sin(2 * np.pi * f0 * (k + 1) * np.sqrt(1 + 0.0004 * (k + 1) ** 2) * t)
            for k in range(20)
        )
        x = np.concatenate([np.zeros(200), x])[:n] * 0.25 + 10 ** (noise_db / 20) * rng.standard_normal(n)
        return np.stack([x, x], axis=1).astype(np.float32)

    loud, soft = take(0.0, -90.0), take(3.0, -60.0)
    c = soft_curve(soft, loud, rate, f0)
    assert c['clear'] >= SOFT_PARTIALS, c['clear']
    fall = [c['db'][k] - c['db'][0] for k in range(min(5, c['clear']))]
    assert all(abs(got + 3.0 * k) < 1.0 for k, got in enumerate(fall)), fall  # 3 dB a partial, within 1 dB
    assert c['slope'] < 0 and abs(c['hz'][0] - f0) < 3, (c['slope'], c['hz'][0])
    made = soft_from_loud(soft, loud, rate, c)
    assert made.shape == loud.shape and made.dtype == np.float32
    early = lambda z: float(np.sqrt(np.mean(z[200 : 200 + int(0.3 * rate)].astype(np.float64) ** 2)))
    assert abs(20 * np.log10(early(made) / early(soft))) < 0.1  # the soft take's level

    def band(z, lo, hi):
        w = np.hanning(n)
        p = np.abs(np.fft.rfft(z[:, 0] * w)) ** 2
        f = np.fft.rfftfreq(n, 1 / rate)
        return 10 * np.log10(p[(f >= lo) & (f < hi)].sum() + 1e-30)

    hiss = lambda z: band(z, 12000, 18000)  # no partial of this key lies there
    assert hiss(made) < hiss(soft) - 20, (hiss(made), hiss(soft))  # the loud take's hiss, lowered
    for k in (0, 2, 4):  # each partial where the soft blow put it
        lo, hi = f0 * (k + 1) * 0.97, f0 * (k + 1) * 1.04
        assert abs(band(made, lo, hi) - band(soft, lo, hi)) < 1.5, (k, band(made, lo, hi), band(soft, lo, hi))
    low = soft_curve(take(3.0, -60.0), take(0.0, -90.0), rate, 29.14)  # ends, whatever it reads
    assert low is None or isinstance(low['clear'], int)
    quiet = soft_curve((soft * 0 + 1e-4 * rng.standard_normal(soft.shape)).astype(np.float32), loud, rate, f0)
    assert quiet['clear'] < SOFT_PARTIALS, quiet  # noise alone shows no partials
    return {'clear': c['clear'], 'fall_db': [round(v, 2) for v in fall], 'slope': round(c['slope'], 1)}


def settled_bands_are_closed_once(S):
    # `close_hiss`: a band of a take that has come down to the recording's hiss is taken out from then on,
    # once.  Known answers on a made-up take: two low partials that ring for seconds, one at 5 kHz gone within half
    # a second, steady hiss, and a publisher's fade over the second half, which lowers every band alike.  The bands
    # of the ringing partials stay as recorded, the 5 kHz band closes after its partial and not before, the bands
    # above close at once, nothing under 1 kHz moves, and the hiss is gone from the later part.
    from soundbank import close_settled_bands

    rate, n = 48000, 6 * 48000
    t = np.arange(n) / rate
    rng = np.random.default_rng(11)
    tone = (
        0.3 * np.exp(-t * 0.6) * np.sin(2 * np.pi * 440 * t)
        + 0.1 * np.exp(-t * 0.9) * np.sin(2 * np.pi * 1500 * t)
        + 0.05 * np.exp(-t * 12) * np.sin(2 * np.pi * 5000 * t)
    )
    fade = np.where(t < 3, 1.0, 10 ** (-(t - 3) * 4 / 20))  # 4 dB a second from the third second
    x = (tone + 10 ** (-70 / 20) * rng.standard_normal(n)) * fade
    x = np.concatenate([np.zeros(300), x])[:n]
    x = np.stack([x, x], axis=1).astype(np.float32)
    y, report = close_settled_bands(x, rate)
    got = {r['band'][0]: r for r in report}
    assert y.shape == x.shape and y.dtype == x.dtype
    assert 'left' in got[1000] and 'left' in got[1414], report  # the 1.5 kHz partial still rings there
    five = got[4000]  # 4000-5657 Hz holds the 5 kHz partial
    # after the partial has gone (it is 6 dB over the hiss at about 0.3 s)
    assert 'closed_s' in five and 0.15 < five['closed_s'] < 1.2, five
    assert all('closed_s' in got[b] and got[b]['closed_s'] < 0.3 for b in got if b >= 8000), report
    # No band closes through the blow: nothing is touched in the first 0.05 s after the onset, though the bands
    # over 8 kHz read as settled from the first frame (their levels are read over 0.1 s, the blow's top lasts
    # less; the first Osiris and guitar builds lost up to 9 dB above 8 kHz in a note's first 30 ms).
    assert all(got[b]['closed_s'] >= 0.06 for b in got if 'closed_s' in got[b]), report
    assert np.array_equal(y[: 300 + int(0.05 * rate)], x[: 300 + int(0.05 * rate)])
    z, _ = close_settled_bands(x, rate, not_before_s=0.0)
    assert not np.array_equal(z[: 300 + int(0.05 * rate)], x[: 300 + int(0.05 * rate)])

    def band(z, lo, hi, a, b):
        seg = z[int(a * rate) : int(b * rate), 0].astype(np.float64)
        w = np.hanning(len(seg))
        p = np.abs(np.fft.rfft(seg * w)) ** 2
        f = np.fft.rfftfreq(len(seg), 1 / rate)
        return 10 * np.log10(p[(f >= lo) & (f < hi)].sum() + 1e-30)

    assert band(y, 8000, 20000, 1.5, 2.5) < band(x, 8000, 20000, 1.5, 2.5) - 30  # the hiss, gone
    # the blow's own 5 kHz, kept
    assert abs(band(y, 4800, 5200, 0.01, 0.12) - band(x, 4800, 5200, 0.01, 0.12)) < 1.0
    assert abs(band(y, 300, 900, 0.0, 5.0) - band(x, 300, 900, 0.0, 5.0)) < 0.01  # nothing under 1 kHz moves
    assert abs(band(y, 1400, 1600, 0.0, 5.0) - band(x, 1400, 1600, 0.0, 5.0)) < 0.05  # nor a band that was left
    short, rep = close_settled_bands(x[:rate], rate)
    assert np.array_equal(short, x[:rate]) and 'left' in rep[0]
    # A take that begins with a knock and sounds its note 0.4 s later reads as settled in between; closing its
    # bands there would take the note's own top, so the take stays as recorded and says why (the nylon guitar's
    # soft D sharp 3 lost 1.6 dB of its peak that way in a trial build).
    late = np.concatenate(
        [
            np.zeros(300),
            0.12 * np.exp(-np.arange(960) / 96) * np.sin(2 * np.pi * 3000 * np.arange(960) / rate),
            np.zeros(int(0.4 * rate)),
            0.3 * (np.exp(-t * 0.6) * np.sin(2 * np.pi * 440 * t) + np.exp(-t * 12) * np.sin(2 * np.pi * 2500 * t)),
        ]
    )[:n] + 10 ** (-70 / 20) * rng.standard_normal(n)
    late = np.stack([late, late], axis=1).astype(np.float32)
    # Since the take is read for partials, the bands the late note's 2.5 kHz
    # reaches wait for it and close after it: the note keeps its top and the take loses its hiss.  The guard is
    # what is left where that reading finds nothing, shown here with the reading switched off.
    import soundbank

    kept, rep = close_settled_bands(late, rate)
    waited = {r['band'][0]: r for r in rep}
    assert waited[2000].get('after_a_partial') and waited[2000]['closed_s'] > 0.7, rep
    assert (
        abs(band(kept, 2300, 2700, 0.42, 0.7) - band(late, 2300, 2700, 0.42, 0.7)) < 0.2
        and band(kept, 8000, 20000, 2, 4) < band(late, 8000, 20000, 2, 4) - 30
    )
    share, soundbank.CLOSE_NARROW_SHARE = soundbank.CLOSE_NARROW_SHARE, 9.0
    try:
        kept, rep = close_settled_bands(late, rate)
    finally:
        soundbank.CLOSE_NARROW_SHARE = share
    assert np.array_equal(kept, late) and 'more than hiss' in rep[0].get('left', ''), rep
    return {'closed': {b: got[b].get('closed_s') for b in sorted(got)}}


def full_scale_keeps_the_level(S):
    # `full_scale`: a take is stored as loud as 16 bits hold and its zone attenuates it by as much, so the
    # level heard is the one it had and the dither lies that much lower under the note.  Two small banks from the
    # same two takes, one built with it: every stored sample then peaks at full scale, give or take one step of
    # attenuation, and its peak less its zone's attenuation is the peak the plain build stored; a bank without the
    # option is bit for bit what it was (the Osiris, rebuilt with this code, kept its file hash).
    work = S['work']
    from musiclib import sf2
    from musiclib.loop import write_wav
    from soundbank import build

    root = work / 'full_scale_source'
    root.mkdir(parents=True, exist_ok=True)
    rate = 48000
    t = np.arange(2 * rate) / rate
    for name, f0, amp in (('A3', 220.0, 0.5), ('C4', 261.63, 0.03)):
        x = amp * np.exp(-t * 2) * np.sin(2 * np.pi * f0 * t)
        write_wav(root / f'p_{name}.wav', np.repeat(x[:, None], 2, 1), rate, len(x))
    layer = {
        'dir': '.',
        'template': 'p_{note}.wav',
        'dynamics': ['default'],
        'velocity': {'default': [1, 127]},
        'keys': [55, 62],
        'pitch_check': False,
    }

    def made(name, extra):
        # under the 36 dB the lift stops at
        build(
            {
                'name': name,
                'target_rms': 0.05,
                'presets': [{'name': 'p', 'program': 0, 'layers': [{**layer, **extra}]}],
            },
            root,
            work / f'{name}.sf2',
        )
        bank = sf2.read(work / f'{name}.sf2')
        out = {}
        for z in bank['instruments'][0]['zones'][1:]:
            i = z['gens'][53]
            out[bank['samples'][i]['name']] = (
                float(np.max(np.abs(sf2.load_sample(bank, i)))),
                z['gens'].get(48, 0) * sf2.EMU_ATTENUATION / 10,
            )
        return out

    plain, full = made('plain', {}), made('full', {'full_scale': True})
    assert set(plain) == set(full) and len(plain) == 4, (sorted(plain), sorted(full))
    lifts = {}
    for name in plain:
        (p0, a0), (p1, a1) = plain[name], full[name]
        assert a0 == 0 and p0 < 0.5, (name, p0, a0)  # stored under full scale, no attenuation
        assert 0.98 * 10 ** (-0.05 / 20) <= p1 <= 0.981, (name, p1)  # as loud as 16 bits hold
        assert abs(20 * np.log10(p1 / p0) - a1) < 0.02, (name, p0, p1, a1)  # and attenuated by as much
        lifts[name] = round(a1, 2)
    assert all(v > 3 for v in lifts.values()), lifts  # each take had room to be raised
    return {'stored_lift_db': lifts}


def split_bank(S):
    work = S['work']
    from soundbank import build
    from musiclib import sf2

    root = work / 'split_notes'
    manifest = json.loads((root / 'split.json').read_text(encoding='utf-8'))
    layer = {
        'dir': 'T',
        'template': 'T_{dyn}_{note}.wav',
        'dynamics': ['pp', 'mf'],
        'velocity': {'pp': [1, 63], 'mf': [64, 127]},
        'keys': [60, 65],
        'pitch_source': 'split',
        'max_correction_cents': 100,
        'layer_levels_db': {'pp': -10, 'mf': 0},
        'borrowed_level': 'served',
    }
    build({'name': 'split', 'presets': [{'name': 't', 'program': 0, 'layers': [layer]}]}, root, work / 'split.sf2')
    bank = sf2.read(work / 'split.sf2')
    # With denoise too, as the Iowa banks build from their sources: the manifest's noise is read (a local name hid
    # the files module, and every such build stopped).
    denoised = build(
        {
            'name': 'split',
            'presets': [{'name': 't', 'program': 0, 'layers': [{**layer, 'denoise': {'reduce_db': 12}}]}],
        },
        root,
        work / 'split_denoised.sf2',
    )
    assert sf2.read(work / 'split_denoised.sf2')['presets']
    # Each take records the noise it was cleaned of, measured in its own recording (one here, so one measure for
    # all), and the round robin it was given (1: the pattern names none).  A mutant that left the measure out lived
    # through every check (0.8's mutation analysis, 2026-11-15).
    rows = denoised['files']
    noise = {r.get('denoised_noise_dbfs') for r in rows}
    assert rows and all(r.get('noise_measured_from') == 'recording' and r['round_robin'] == '1' for r in rows), [
        (r['file'], r.get('noise_measured_from'), r['round_robin']) for r in rows
    ]
    assert len(noise) == 1 and isinstance(min(noise, key=str), float) and -140 < min(noise, key=str) < 0, noise
    zones = [z for z in bank['instruments'][0]['zones'] if z['target'] is not None]
    cents = {n['file'].split('_')[-1][:-4]: n['cents'] for n in manifest['notes']}
    names = ['C4', 'C#4', 'D4', 'D#4', 'E4', 'F4']
    for z in zones:
        note = names[z['gens'][58] - 60]
        assert z['gens'].get(52, 0) == -round(cents[note]), (note, z['gens'])
        # 10 dB quieter as heard: FluidSynth applies the generator at 0.4 of its centibels, so 250 is written.
        assert z['gens'].get(48, 0) == (250 if z['gens'][44][1] <= 63 else 0), z['gens']
    # Tuning from the spectrum, through the build: one take of an A4 played 30 cents flat for a second and 30 cents
    # sharp the next, read by two presets over their own windows, keeps each preset's tuning in either order (the
    # takes are shared between layers, a pitch is not); and a 150 ms A4 ends before the default window, so it is
    # left as it is rather than pulled toward the band's edge.
    rate = 44100
    tt = np.arange(2 * rate) / rate
    for d in ('S', 'Q'):
        (work / 'spec_notes' / d).mkdir(parents=True, exist_ok=True)
    aiff(
        work / 'spec_notes' / 'S' / 'S_mf_A4.aiff',
        0.3 * np.sin(2 * np.pi * np.cumsum(np.where(tt < 1, 440 * 2 ** (-30 / 1200), 440 * 2 ** (30 / 1200))) / rate),
        rate,
    )
    aiff(
        work / 'spec_notes' / 'Q' / 'Q_mf_A4.aiff',
        0.3 * np.sin(2 * np.pi * 440 * np.arange(int(0.15 * rate)) / rate),
        rate,
    )

    def spec_layer(folder, window=None):
        return {
            'dir': folder,
            'template': folder + '_{dyn}_{note}.aiff',
            'dynamics': ['mf'],
            'velocity': {'mf': [1, 127]},
            'keys': [69, 69],
            'pitch_source': 'spectrum',
            'max_correction_cents': 100,
            **({'spectrum_window': window} if window else {}),
        }

    def tunes(path):
        bank = sf2.read(path)
        return {
            p['name']: [
                z['gens'].get(52, 0)
                for z in bank['instruments'][p['zones'][0]['gens'][41]]['zones']
                if z['target'] is not None
            ]
            for p in bank['presets']
        }

    early = {'name': 'early', 'program': 0, 'layers': [spec_layer('S', [0.2, 0.8])]}
    late = {'name': 'late', 'program': 1, 'layers': [spec_layer('S', [1.2, 1.8])]}
    for order, name in (([early, late], 'early_first'), ([late, early], 'late_first')):
        build({'name': name, 'presets': order}, work / 'spec_notes', work / f'{name}.sf2')
        assert tunes(work / f'{name}.sf2') == {'early': [30], 'late': [-30]}, (name, tunes(work / f'{name}.sf2'))
    build(
        {'name': 'short', 'presets': [{'name': 'short', 'program': 0, 'layers': [spec_layer('Q')]}]},
        work / 'spec_notes',
        work / 'short.sf2',
    )
    assert tunes(work / 'short.sf2') == {'short': [0]}, tunes(work / 'short.sf2')
    return {
        'zones': len(zones),
        'borrowed_attenuation_heard_cb': 100,
        'written_cb': 250,
        'spectrum_fine_tunes': {'early': 30, 'late': -30, 'short': 0},
    }


def noise_reduction(S):
    import soundbank as sbk

    rate = 44100
    rng = np.random.default_rng(7)
    t = np.arange(rate * 4) / rate
    note = (
        sum(0.3 / k * np.sin(2 * np.pi * 220 * k * t) for k in range(1, 15))
        * ((t > 1) & (t < 3))
        * np.clip((t - 1) / 0.02, 0, 1)
    )
    x = (note + rng.standard_normal(len(t)) * 10 ** (-50 / 20))[:, None].astype(np.float32)
    y = sbk.denoise(x, sbk.quiet_power(x).mean(axis=0), 12)[:, 0].astype(float)
    x = x[:, 0].astype(float)
    db = lambda v: 20 * np.log10(np.sqrt(np.mean(v**2)) + 1e-30)
    sil = slice(int(0.2 * rate), int(0.9 * rate))
    mid = slice(int(1.5 * rate), int(2.5 * rate))
    flick = lambda v: float(
        (10 * np.log10((np.lib.stride_tricks.sliding_window_view(v, 1024)[::512] ** 2).mean(axis=1))).std()
    )
    # The hiss between notes falls by the 12 dB asked for, the note keeps its level, and what is left of the
    # noise stays steady instead of flickering into 'musical noise'.
    assert (
        10.5 < db(x[sil]) - db(y[sil]) < 13.5
        and abs(db(y[mid]) - db(x[mid])) < 0.1
        and flick(y[sil]) < flick(x[sil]) + 0.3
    ), (db(x[sil]) - db(y[sil]), db(y[mid]) - db(x[mid]))
    same = sbk.denoise(x[:, None].astype(np.float32), np.full(sbk.DENOISE_FRAME // 2 + 1, 1e-20), 12)[:, 0]
    assert np.abs(same - x).max() < 1e-6
    return {
        'hiss_reduction_db': round(db(x[sil]) - db(y[sil]), 1),
        'note_change_db': round(db(y[mid]) - db(x[mid]), 3),
    }


def _named_places(S):
    """The places a recipe names itself: `"declick": {"places": {"<take>": [[from, to], ...]}}`, in seconds of the
    recording.  Each is mended in the order given, from the sound the one before it left, in frames of at least four
    periods of the note, so a low note's partials keep their level; one that ends in null ends the take there.  A wrong
    form is refused before a recording is read and a place that cannot be mended once its take has been, by their names,
    and no bank is written.  Two layers share a take only where its own places and its note are the same."""
    import wave
    from musiclib import sf2
    from soundbank import build

    work = S['work']
    rate, f0 = 48000, 46.25  # F#1, whose partials share a bin in a click's frame of 1,024 samples
    rng = np.random.default_rng(3)
    t = np.arange(5 * rate) / rate
    note = sum(
        0.2 / k**0.7 * np.sin(2 * np.pi * f0 * k * t + k * k) * np.exp(-t * (0.3 + 0.04 * k)) for k in range(1, 13)
    )
    note *= 0.7 / np.abs(note).max() * np.minimum(1, np.arange(len(t)) / 200)
    # the recording begins 0.1 s before the note: the places are its seconds, not the bank's
    clean = np.concatenate([np.zeros(rate // 10), note]) + rng.standard_normal(rate // 10 + len(note)) * 1e-5
    band = np.fft.rfft(rng.standard_normal(len(clean)))
    f = np.fft.rfftfreq(len(clean), 1 / rate)
    band[(f < 700) | (f > 3000)] = 0  # over the note's partials, so that both can be read
    rustle = np.fft.irfft(band, len(clean))
    # two stretches of rustling 10 ms apart, within a frame of each other; at the third place nothing was added
    places = [[1.5, 1.62], [1.63, 1.75], [3.0, 3.1]]
    frames = lambda spans: [(round(a * rate), round(b * rate)) for a, b in spans]
    knocked = clean.copy()
    for a, b in frames(places[:2]):
        knocked[a:b] += 0.02 / rustle.std() * rustle[a:b]

    def written(folder, x):
        root = work / folder
        root.mkdir()
        for name in ('n_F#1.wav', 'n_A1.wav'):
            with wave.open(str(root / name), 'wb') as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(rate)
                w.writeframes(np.round(np.clip(x, -1, 1) * 32767).astype('<i2').tobytes())
        return root

    layer = {
        'dir': '.',
        'template': 'n_{note}.wav',
        'dynamics': ['default'],
        'velocity': {'default': [1, 127]},
        'keys': [28, 35],
        'level': 'peak',
        'pitch_check': False,
    }
    named = lambda spans, take='n_F#1', **more: {**layer, 'declick': {'places': {take: spans}}, **more}

    def made(name, root, *layers):
        """The bank's takes, [(name, words)], and the receipt's rows."""
        path = work / f'{name}.sf2'
        presets = [{'name': 'p', 'program': i, 'layers': [l]} for i, l in enumerate(layers)]
        got = build({'name': name, 'target_rms': 0.05, 'presets': presets}, root, path)
        bank = sf2.read(path)
        return [
            (s['name'], sf2.load_sample(bank, i).reshape(-1).astype(float)) for i, s in enumerate(bank['samples'])
        ], got['files']

    root = written('places_knocked', knocked)
    whole = made('places_clean', written('places_clean', clean), layer)[0][0][1]
    noisy = made('places_left', root, layer)[0][0][1]
    takes, rows = made('places_named', root, named(places))
    kept, row = takes[0][1], rows[0]
    begins = len(knocked) - len(noisy)  # what the onset cut before the note
    # (the receipt says each place in milliseconds of what is kept)
    assert [[a, b] for a, b, _ in row['declicked_ms']] == [
        [round(1000 * (v - begins) / rate, 1) for v in span] for span in frames(places)
    ], row
    spectrum = lambda x, a, b: np.abs(np.fft.rfft(x[a:b] * np.hanning(b - a)))
    left, moved = [], []
    for a, b in frames(places):
        a, b = a - begins, b - begins
        f = np.fft.rfftfreq(b - a, 1 / rate)
        rustling = lambda x: 10 * np.log10((spectrum(x, a, b)[(f > 900) & (f < 2800)] ** 2).sum())
        left.append(float(rustling(kept) - rustling(noisy)))
        mid = (a + b) // 2
        bins = [round(f0 * k * 8192 / rate) for k in range(1, 13)]
        here, was = (spectrum(x, mid - 4096, mid + 4096)[bins] for x in (kept, whole))
        moved.append(float(np.abs(20 * np.log10(here / was)).max()))
    # all from the first sound: -4 dB in one of the two; in a click's frames: -17, and the partials 0.7 dB down
    assert max(left[:2]) < -30 and max(moved) < 0.1, (left, moved)
    apart = np.ones(len(kept), bool)
    for a, b in frames(places):
        apart[a - begins - 9216 : b - begins + 9216] = False
    assert len(kept) == len(noisy) and np.array_equal(kept[apart], noisy[apart])
    assert np.array_equal(takes[1][1], made('places_left_again', root, layer)[0][1][1])  # a take the list does not name
    # a place that ends in null: the take ends there, over 50 ms, and no place of it can follow
    cut = made('places_cut', root, named([places[0], [3.0, None]]))[0][0][1]
    end = 3 * rate - begins
    # (the dither of a take is drawn over its length: a step of 16 bits either way)
    assert len(cut) == end and abs(cut[-1]) < 1e-4 and np.abs(cut[:rate] - kept[:rate]).max() <= 2 / 32768, (
        len(cut),
        end,
    )
    fade = np.abs(cut[end - 2400 :]).max(), np.abs(kept[end - 2400 : end]).max(), np.abs(cut[end - 600 :]).max()
    assert fade[0] > 0.6 * fade[1] and fade[2] < 0.35 * fade[1], fade

    def refused(words, layers, root=root, name='places_refused'):
        try:
            made(name, root, *layers)
        except ValueError as e:
            assert all(w in str(e) for w in words) and not (work / f'{name}.sf2').exists(), (words, str(e))
            return
        raise AssertionError(f'accepted: {words}')

    # what cannot be mended, by the take and the place: under a frame and a quarter of kept sound beside it (this note's
    # frame is 8,192 samples: 213 ms), past the take's end, a cut before the note, a place of no sample
    ends = round(len(knocked) / rate, 3)
    early, past, late = 's into what is kept', "past the take's end", 's after it to mend it by'
    for span, why in (
        ([0.25, 0.3], early),
        ([0.05, 0.3], early),
        ([ends - 0.25, ends - 0.15], late),
        ([1.5, ends + 1], past),
        ([ends + 1, ends + 2], past),
        ([ends + 1, None], past),
        ([0.05, None], early),
        ([1.5, 1.500001], 'holds no sample'),
    ):
        refused(('n_F#1', f'{span[0]:g} s', why), [named([span])])
    made('places_near_the_edges', root, named([[0.35, 0.4], [ends - 0.35, ends - 0.25]]))
    # a wrong form, by the preset and the layer, before a recording is read: these are none
    unread = work / 'places_unread'
    unread.mkdir()
    (unread / 'n_F#1.wav').write_bytes(b'no recording')
    good = {'n_F#1': [[1.5, 1.6]]}
    for wrong in (
        [],
        'yes',
        True,
        {'shares': 0.5},
        {'share': '0.5'},
        {'share': True},
        {'share': float('nan')},
        {'rise_db': None},
        {'places': good, 'share': 0.5},
        {'places': [[1.5, 1.6]]},
        {'places': {'n_F#1': [1.5, 1.6]}},
        {'places': {'n_F#1': [[1.5]]}},
        {'places': {'n_F#1': [[1.5, 1.6, 1.7]]}},
        {'places': {'n_F#1': [[1.6, 1.5]]}},
        {'places': {'n_F#1': [[1.5, 1.5]]}},
        {'places': {'n_F#1': [[-0.1, 1.5]]}},
        {'places': {'n_F#1': [['1.5', 1.6]]}},
        {'places': {'n_F#1': [[1.5, '1.6']]}},
        {'places': {'n_F#1': [[True, 1.6]]}},
        {'places': {'n_F#1': [[None, 1.6]]}},
        {'places': {'n_F#1': [[1.5, float('inf')]]}},
        {'places': {'n_F#1': [[float('nan'), None]]}},
        {'places': {'n_F#1': [[-0.1, None]]}},
        {'places': {'n_F#1': [[3.0, None], [3.5, 3.6]]}},
        {'places': {'n_F#1': [[2.0, None], [1.5, 1.9]]}},
        {'places': {'n_F#1': [[1.5, 1.9], [1.7, None]]}},
        {'places': {'n_F#1.wav': [[1.5, 1.6]]}},
        {'places': {'n_G1': [[1.5, 1.6]]}},
    ):
        refused(("preset 'p', layer 1", 'declick'), [{**layer, 'declick': wrong}], unread)
    # (a layer whose keys the named take does not reach loads it all the same)
    for right, keys in (
        (None, [28, 35]),
        ({}, [28, 35]),
        ({'share': 0.5}, [28, 35]),
        ({'places': good}, [28, 35]),
        ({'places': good}, [33, 35]),
        ({'places': {}}, [28, 35]),
        ({'places': {'n_F#1': [[1.5, 1.9], [1.9, None]]}}, [28, 35]),
    ):
        said = 'accepted'
        try:
            made('places_unread', unread, {**layer, 'keys': keys, 'declick': right})
        except (ValueError, OSError) as e:
            said = str(e)
        assert 'declick' not in said and said != 'accepted', (right, said)
    # shared where the places are the same, whatever is named of other takes; apart where they differ
    count = lambda *layers: len(made(f'places_shared_{len(list(work.glob("places_shared_*")))}', root, *layers)[0])
    both = {**layer, 'declick': {'places': {'n_F#1': places, 'n_A1': [[2.0, 2.1]]}}}
    alone, same, other, more, none = (
        count(named(places)),
        count(named(places), named(places)),
        count(named(places), named(places[:1])),
        count(named(places), both),
        count(named([]), layer),  # an empty list names no place
    )
    assert (alone, same, other, more, none) == (2, 2, 3, 3, 2), (alone, same, other, more, none)
    # and one file at two roots, whose frames differ, is mended for each (the bank holds it twice either way)
    single = lambda root_key: {
        **{k: v for k, v in named(places).items() if k != 'template'},
        'template': 'n_F#1.wav',
        'root': root_key,
    }
    low, high = (x for _, x in made('places_two_roots', root, single(30), single(69))[0])
    assert np.array_equal(low, kept) and np.abs(high - low).max() > 1e-3, np.abs(high - low).max()
    return {'rustling_db': [round(v, 1) for v in left[:2]], 'partials_moved_db': round(max(moved), 3)}


def click_repair(S):
    import soundbank as sbk

    rate = 48000
    rng = np.random.default_rng(11)
    n = int(rate * 2.5)
    t = np.arange(n) / rate
    # A ringing G3 with a little hiss and a 4 ms knock 0.9 s in: the knock is found and taken out, the partials
    # keep their level through it, and nothing outside the repaired frames moves.  A low string whose sound
    # pulses once a period (A0, every 36 ms) is left alone.
    tone = (
        sum(0.2 / k * np.sin(2 * np.pi * 196 * k * t) * np.exp(-t * (0.6 + 0.15 * k)) for k in range(1, 13))
        + rng.standard_normal(n) * 1e-4
    )
    clean = np.stack([tone, 0.9 * tone], axis=1).astype(np.float32)
    x = clean.copy()
    at = int(0.9 * rate)
    x[at : at + 192] += (rng.standard_normal((192, 2)) * 0.02).astype(np.float32)
    spans = sbk.find_clicks(x, rate)
    y = sbk.declick(x, rate, spans)
    fs = np.fft.rfftfreq(2048, 1 / rate)
    band = lambda v, lo, hi: (
        10
        * np.log10(
            (np.abs(np.fft.rfft(v[at - 480 : at + 1568].astype(float).mean(axis=1) * np.hanning(2048))) ** 2)[
                (fs >= lo) & (fs < hi)
            ].sum()
        )
    )
    knock, left, partials = (
        band(x, 3000, 12000) - band(clean, 3000, 12000),
        band(y, 3000, 12000) - band(clean, 3000, 12000),
        band(y, 150, 2500) - band(clean, 150, 2500),
    )
    a, b = spans[0][0] - sbk.CLICK_FRAME, spans[0][1] + sbk.CLICK_FRAME
    assert len(spans) == 1 and spans[0][0] <= at <= spans[0][1] and knock > 20 and left < 2 and abs(partials) < 0.2, (
        spans,
        knock,
        left,
        partials,
    )
    assert np.array_equal(y[:a], x[:a]) and np.array_equal(y[b:], x[b:])
    pulses = np.zeros(n)
    burst = rng.standard_normal(48) * np.hanning(48)
    for k in range(0, n - 48, int(rate / 27.5)):
        pulses[k : k + 48] += burst * np.exp(-k / rate * 1.5)
    low = sum(0.1 / k * np.sin(2 * np.pi * 27.5 * k * t) for k in range(1, 30)) * np.exp(-t * 0.5) + 0.05 * pulses
    assert sbk.find_clicks(np.stack([low, low], axis=1).astype(np.float32), rate) == []
    return {
        'knock_db': round(knock, 1),
        'after_repair_db': round(left, 1),
        'partials_change_db': round(partials, 3),
        'named_places': _named_places(S),
    }


def denoise_keeps_low_partials(S):
    import soundbank as sbk

    rate = 44100
    rng = np.random.default_rng(5)
    n = rate * 4
    t = np.arange(n) / rate
    f = np.fft.rfftfreq(n, 1 / rate)
    # Rumble falling 6 dB an octave from 20 Hz, as loud at 82 Hz as the fundamental of a soft E2 played over it
    # from the second second: the gain alone takes the fundamental for rumble; told the note's pitch, it keeps the
    # partials under 300 Hz as recorded while the rumble under the note still falls.
    rumble = np.fft.irfft(np.fft.rfft(rng.standard_normal(n)) * 20 / np.maximum(f, 20), n) * 0.02
    noise = sbk.bands_to_bins(sbk.noise_bands(rumble[:rate, None].astype(np.float32), rate, []), rate)
    f0 = 440 * 2 ** ((40 - 69) / 12)
    fb = np.fft.rfftfreq(sbk.DENOISE_FRAME, 1 / rate)
    a = np.sqrt(noise[np.argmin(np.abs(fb - f0))]) / (np.sqrt(np.hanning(sbk.DENOISE_FRAME + 1)[:-1]).sum() / 2)
    x = (rumble + (t >= 1) * sum(a / k * np.sin(2 * np.pi * f0 * k * t) for k in range(1, 13)))[:, None].astype(
        np.float32
    )
    kept = sbk.denoise(x, noise, 12, keep=sbk.partial_bins(40, 300, rate))[:, 0]
    plain = sbk.denoise(x, noise, 12)[:, 0]
    seg = slice(int(1.5 * rate), int(3.5 * rate))
    fs = np.fft.rfftfreq(seg.stop - seg.start, 1 / rate)
    band = lambda v, lo, hi: (
        10
        * np.log10((np.abs(np.fft.rfft(v[seg] * np.hanning(seg.stop - seg.start))) ** 2)[(fs >= lo) & (fs < hi)].sum())
    )
    raw = x[:, 0].astype(float)
    fund = lambda v: band(v, f0 - 3, f0 + 3)
    keep_db, plain_db, low_db = (
        fund(kept) - fund(raw),
        fund(plain) - fund(raw),
        band(raw, 25, 55) - band(kept, 25, 55),
    )
    assert abs(keep_db) < 0.5 and plain_db < -2 and low_db > 6, (keep_db, plain_db, low_db)
    return {
        'fundamental_change_db': round(keep_db, 2),
        'without_its_pitch_db': round(plain_db, 1),
        'rumble_under_note_reduction_db': round(low_db, 1),
    }


def noise_profile(S):
    import soundbank as sbk

    rate = 44100
    rng = np.random.default_rng(11)
    starts = [0.2 + k * 2.5 for k in range(10)]
    n = int((starts[-1] + 1.8) * rate)
    t = np.arange(n) / rate
    hiss = rng.standard_normal((n, 2)) * 10 ** (-60 / 20)
    x = hiss.copy()
    notes = []
    for k, a in enumerate(starts):
        b = a + 1.5
        notes.append({'start': int(a * rate), 'end': int(b * rate)})
        x += ((t >= a) & (t < b))[:, None] * 0.2 * np.sin(2 * np.pi * 220 * 2 ** (k / 12) * t)[:, None]
        if k < 9:
            # A publisher's gate leaves digital silence in the middle of each pause, and three notes have a breath
            # before them: only short open stretches next to the notes hold the noise.
            g = int(b * rate)
            x[g + int(0.25 * rate) : g + int(0.75 * rate)] = 0
            if k % 3 == 0:
                x[g + int(0.8 * rate) : g + int(0.95 * rate)] += rng.standard_normal(
                    (int(0.95 * rate) - int(0.8 * rate), 2)
                ) * 10 ** (-35 / 20)
    truth = sbk.noise_bands(hiss.astype(np.float32), rate, [])
    got = sbk.noise_bands(x.astype(np.float32), rate, notes)
    level = lambda b: 10 * np.log10(sbk.bands_to_bins(b, rate).sum())
    assert got is not None, 'no profile'
    err = abs(level(got) - level(truth))
    band = float(np.median(np.abs(np.subtract(got, truth))))
    assert err < 0.5 and band < 0.75, (err, band)
    return {'level_error_db': round(err, 2), 'median_band_error_db': round(band, 2)}


def split_ignores_faint_rings(S):
    import soundbank as sbk

    rate = 44100
    t = np.arange(int(13 * rate)) / rate
    rng = np.random.default_rng(3)

    def tone(midi, a, b, db):
        env = ((t >= a) & (t < b)) * np.clip((t - a) / 0.03, 0, 1) * np.clip((b - t) / 0.05, 0, 1)
        return (
            10 ** (db / 20)
            * env
            * sum(np.sin(2 * np.pi * 440 * 2 ** ((midi - 69) / 12) * k * t) / k for k in range(1, 6))
        )

    # A bowed A#3 played 35 cents sharp, then, seconds later, its faint ring 40 dB down and in tune: the run keeps
    # the bowed note, where the better-tuned ring used to win.
    x = (
        tone(57, 0.5, 1.6, -12)
        + tone(58.35, 3.5, 4.7, -12)
        + tone(58, 6.5, 9.5, -52)
        + tone(59, 11, 12.2, -12)
        + rng.standard_normal(len(t)) * 10 ** (-70 / 20)
    )
    found, _ = sbk.align_run(x[:, None], rate, [57, 58, 59])
    starts = [round(n['start'] / rate, 1) for n in found]
    assert starts == [0.5, 3.5, 11.0], starts
    return {'starts_s': starts}


def files_stay_inside(S):
    rejects, work = S['rejects'], S['work']
    from soundbank import cut_sources

    root = work / 'cut_check'
    src = root / 'src'
    src.mkdir(parents=True, exist_ok=True)
    victim = root / 'victim.txt'
    victim.write_text('keep', encoding='utf-8')
    audio.write_wav(src / 's.wav', np.zeros((16, 2), dtype=np.float32))
    bad = {
        'groups': [],
        'sources': [],
        'notes': [{'source': 's.wav', 'file': '../victim.txt', 'start': 0, 'end': 8, 'fade': 0, 'sha256': '0' * 64}],
    }
    rejects(lambda: cut_sources(bad, src, root / 'out'))
    bad['notes'][0]['file'] = str(victim.resolve())
    rejects(lambda: cut_sources(bad, src, root / 'out'))
    assert victim.read_text(encoding='utf-8') == 'keep'
    # A note cut from a changed recording does not match its hash: no note of the run is kept (the one that matched
    # is taken out again), the command says why with no traceback, and its folder is gone; a bank build whose
    # receipt would replace the bank is refused before it starts.
    import subprocess, sys
    from soundbank import _cut_note, read_audio
    from musiclib import files as owned

    rate = audio.RATE
    audio.write_wav(
        src / 'take.wav',
        (np.sin(2 * np.pi * 220 * np.arange(rate) / rate) * 0.5).astype(np.float32)[:, None].repeat(2, axis=1),
    )
    x, info = read_audio(src / 'take.wav')
    x = np.asarray(x, dtype=np.float32)
    good = {'groups': [], 'sources': [{'file': 'take.wav'}], 'notes': []}
    for k, (a, b) in enumerate(((0, rate // 4), (rate // 4, rate // 2))):
        good['notes'].append(
            {
                'source': 'take.wav',
                'file': f'n{k}.wav',
                'start': a,
                'end': b,
                'fade': 0,
                'sha256': _cut_note(x, a, b, 0, info['rate'], root / f'probe{k}.wav'),
            }
        )
    assert cut_sources(good, src, root / 'ok') == 2 and sorted(p.name for p in (root / 'ok').iterdir()) == [
        'n0.wav',
        'n1.wav',
    ]
    y = x.copy()
    y[rate // 4 :] *= 0.5
    audio.write_wav(src / 'take.wav', y)
    rejects(lambda: cut_sources(good, src, root / 'changed'))
    assert not owned.occupied(root / 'changed')
    save_json(root / 'manifest.json', good)
    script = str(SCRIPTS.joinpath('soundbank.py'))
    r = subprocess.run(
        [
            sys.executable,
            script,
            'cut',
            str(root / 'manifest.json'),
            '--root',
            str(src),
            '--output',
            str(root / 'cli'),
        ],
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert (
        r.returncode == 2
        and 'does not reproduce' in r.stderr
        and 'Traceback' not in r.stderr
        and not owned.occupied(root / 'cli')
    ), (r.returncode, r.stderr[-400:])
    r = subprocess.run(
        [
            sys.executable,
            script,
            'build',
            str(root / 'manifest.json'),
            '--root',
            str(src),
            '--output',
            str(root / 'same.sf2'),
            '--receipt',
            str(root / '.' / 'same.sf2'),
        ],
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert r.returncode == 2 and 'one file' in r.stderr and not owned.occupied(root / 'same.sf2'), (
        r.returncode,
        r.stderr[-400:],
    )
    # So is one that names the bank through another folder name for the same folder (a junction, a link).
    (root / 'banks').mkdir()
    aliased = False
    if os.name == 'nt':
        aliased = (
            subprocess.run(
                ['cmd', '/c', 'mklink', '/J', str(root / 'alias'), str(root / 'banks')], capture_output=True
            ).returncode
            == 0
        )
    else:
        os.symlink(root / 'banks', root / 'alias', target_is_directory=True)
        aliased = True
    if aliased:
        r = subprocess.run(
            [
                sys.executable,
                script,
                'build',
                str(root / 'manifest.json'),
                '--root',
                str(src),
                '--output',
                str(root / 'banks' / 'kit.sf2'),
                '--receipt',
                str(root / 'alias' / 'kit.sf2'),
            ],
            capture_output=True,
            text=True,
            timeout=120,
        )
        assert r.returncode == 2 and 'one file' in r.stderr and not owned.occupied(root / 'banks' / 'kit.sf2'), (
            r.returncode,
            r.stderr[-400:],
        )
    return {
        'refused': ['..', 'absolute'],
        'changed_source_kept_nothing': True,
        'receipt_on_the_bank_refused': True,
        'receipt_through_an_alias_refused': aliased,
    }


def wav_readers(S):
    # The two WAV readers' samples and header rules: audio.read_wav for the skill's own files (48 kHz, 16- and
    # 24-bit PCM, 32-bit float) and wavfile for third-party samples (any rate from 8 to 192 kHz, PCM of 8 to 32
    # bits, float).  Mutants that lived through every check (0.8's mutation analysis, 2026-11-15): either reader's
    # RIFF/WAVE test joined by `and` (a RIFF file of another form, or a big-endian RIFX one, read on as WAV),
    # wavfile's bound on a chunk loosened by 16 bytes (a data chunk cut short read as whole), and read_wav's 16-bit
    # scale multiplied.  Every encoding below holds the same five values exactly.
    work = S['work']
    from musiclib import wavfile

    E = np.array([-1, -0.5, 0, 0.25, 0.5], dtype=np.float32)
    S = np.stack([E, E[::-1]], 1)  # stereo: the right channel reversed
    enc = {
        8: lambda x: (x * 128 + 128).astype('u1').tobytes(),
        16: lambda x: (x * 32768).astype('<i2').tobytes(),
        24: lambda x: b''.join(int(v).to_bytes(3, 'little', signed=True) for v in (x * 8388608).astype(np.int64)),
        32: lambda x: (x.astype(np.float64) * 2147483648).astype('<i4').tobytes(),
        'f': lambda x: x.astype('<f4').tobytes(),
    }

    def chunk(cid, data):
        return cid + struct.pack('<I', len(data)) + data + (b'\0' if len(data) % 2 else b'')

    def riff(*chunks, form=b'WAVE', magic=b'RIFF'):
        body = form + b''.join(chunks)
        return magic + struct.pack('<I', len(body)) + body

    def fmt(tag, channels, rate, bits, sub=None):  # sub: WAVE_FORMAT_EXTENSIBLE with that subformat
        align = channels * bits // 8
        f = struct.pack('<HHIIHH', tag, channels, rate, rate * align, align, bits)
        if sub is not None:
            f += struct.pack('<HHIH', 22, bits, (1 << channels) - 1, sub) + bytes.fromhex(
                '000000001000800000aa00389b71'
            )
        return chunk(b'fmt ', f)

    def write(name, data):
        (work / f'wav08_{name}.wav').write_bytes(data)
        return work / f'wav08_{name}.wav'

    refusals = []

    def refused(read, data, words):
        try:
            read(write('refused', data))
        except ValueError as e:
            assert words in str(e), (words, str(e))
            refusals.append(words)
            return
        raise AssertionError(f'read: {words}')

    R = audio.RATE
    # The skill's own reader, with an odd-sized chunk of another kind (and its pad byte) before the format.
    own = [
        ('own16s', riff(chunk(b'LIST', b'abc'), fmt(1, 2, R, 16), chunk(b'data', enc[16](S.ravel()))), S, 16, 1),
        ('own24m', riff(fmt(1, 1, R, 24), chunk(b'data', enc[24](E))), E[:, None], 24, 1),
        ('ownfs', riff(fmt(3, 2, R, 32), chunk(b'data', enc['f'](S.ravel()))), S, 32, 3),
        ('own16x', riff(fmt(0xFFFE, 2, R, 16, sub=1), chunk(b'data', enc[16](S.ravel()))), S, 16, 1),
    ]
    for name, data, want, bits, tag in own:
        x, info = audio.read_wav(write(name, data))
        got = np.array(x)  # a copy: the reader maps the file
        del x
        assert got.dtype == np.float32 and np.array_equal(got, want), (name, got)
        assert (info['bits'], info['format'], info['frames'], info['channels'], info['sample_rate']) == (
            bits,
            tag,
            5,
            want.shape[1],
            R,
        ), (name, info)
    good = (fmt(1, 1, R, 16), chunk(b'data', enc[16](E)))
    refused(audio.read_wav, riff(*good, form=b'AVI '), 'Only RIFF WAV supported')
    refused(audio.read_wav, riff(*good, magic=b'RIFX'), 'Only RIFF WAV supported')
    refused(audio.read_wav, riff(fmt(1, 1, 44100, 16), good[1]), 'Unsupported WAV dimensions')
    # A WAV without its format or its data chunk is refused as such, by both readers.  A mutant that dropped
    # read_wav's starting value for the data turned the refusal into UnboundLocalError, and one that joined the
    # test by `and` read on into a TypeError (0.8's second mutation sample, 2026-11-15).
    for missing in (riff(good[0]), riff(good[1])):
        refused(audio.read_wav, missing, 'Missing WAV format/data')
        refused(wavfile.info, missing, 'Missing fmt/data')
    # The third-party reader: 8-bit PCM is unsigned (5 bytes here, so the data chunk has its pad byte).
    third = [
        ('tp8m', riff(fmt(1, 1, 22050, 8), chunk(b'data', enc[8](E))), E[:, None], 22050, 8, 1),
        ('tp16s', riff(fmt(1, 2, 44100, 16), chunk(b'data', enc[16](S.ravel()))), S, 44100, 16, 1),
        ('tp24m', riff(fmt(1, 1, 96000, 24), chunk(b'data', enc[24](E))), E[:, None], 96000, 24, 1),
        ('tp32m', riff(fmt(1, 1, 8000, 32), chunk(b'data', enc[32](E))), E[:, None], 8000, 32, 1),
        ('tpfs', riff(fmt(3, 2, 192000, 32), chunk(b'data', enc['f'](S.ravel()))), S, 192000, 32, 3),
        ('tpfx', riff(fmt(0xFFFE, 1, 48000, 32, sub=3), chunk(b'data', enc['f'](E))), E[:, None], 48000, 32, 3),
    ]
    for name, data, want, rate, bits, tag in third:
        x, info = wavfile.read(write(name, data))
        assert np.array_equal(x, want) and (
            info['rate'],
            info['bits'],
            info['tag'],
            info['frames'],
            info['channels'],
        ) == (rate, bits, tag, 5, want.shape[1]), (name, x, info)
    refused(wavfile.info, riff(*good, form=b'AVI '), 'Not RIFF/WAVE')
    refused(wavfile.info, riff(*good, magic=b'RIFX'), 'Not RIFF/WAVE')
    for rate in (7999, 192001):
        refused(wavfile.info, riff(fmt(1, 1, rate, 16), good[1]), 'Unsupported WAV layout')
    # A data chunk that says it holds more than the file has: one byte more is read as the bytes there are, two are
    # refused as cut short; a chunk after the audio that runs past the end is left unread.
    body = enc[16](E)
    refused(
        wavfile.info,
        riff(fmt(1, 1, 44100, 16), b'data' + struct.pack('<I', len(body) + 2) + body),
        'Truncated chunk',
    )
    x, info = wavfile.read(
        write('tp_one_over', riff(fmt(1, 1, 44100, 16), b'data' + struct.pack('<I', len(body) + 1) + body))
    )
    assert np.array_equal(x, E[:, None]) and info['frames'] == 5, info
    x, info = wavfile.read(
        write('tp_tail', riff(fmt(1, 1, 44100, 16), chunk(b'data', body), b'LIST' + struct.pack('<I', 100) + b'INFO'))
    )
    assert np.array_equal(x, E[:, None]) and info['frames'] == 5, info
    # 1 to 7 bytes after the last chunk, too few for a chunk's header: the skill's reader refuses the file and the
    # third-party one reads its audio, each by its own policy through the walker they share.
    for extra in range(1, 8):
        short_tail = riff(fmt(1, 1, R, 16), good[1]) + bytes(extra)
        refused(audio.read_wav, short_tail, 'Truncated WAV chunk')
        x, info = wavfile.read(write(f'tp_short_tail_{extra}', short_tail))
        assert np.array_equal(x, E[:, None]) and info['frames'] == 5, (extra, info)
    return {'own_encodings': len(own), 'third_party_encodings': len(third), 'refusals': len(refusals)}


def wav_policies_side_by_side(S):
    # the skill's reader (audio.read_wav, for its own files) and the third-party
    # reader (wavfile.info, for the samples a bank is built from) keep their own policies, pinned on the same bytes:
    # an extensible format chunk of 26-39 bytes is refused by the first and read by the second (the subformat's code
    # is there from byte 24), 40 by both, 25 by neither, and 40 whose sub-format GUID is not KSDATAFORMAT's (which
    # FFmpeg does not read either) by the second alone; a format chunk under 16 bytes is refused by both, the second
    # now naming the file, also through the builder's command (it stopped with struct.error); a smpl chunk after the
    # data still gives its loop.  The two chunk walks stay apart: they differ in a truncated tail, a chunk past the
    # end, the format chunk's size and the data's end, and each difference is held by a check here or above.
    work = S['work']
    import struct, subprocess, sys
    from musiclib import audio, loop, wavfile

    R = 48000
    pcm = struct.pack('<4h', 1000, -1000, 2000, -2000)  # two stereo frames
    chunk = lambda cid, p: cid + struct.pack('<I', len(p)) + p + (b'\0' if len(p) & 1 else b'')
    wav = lambda *cs: (lambda body: b'RIFF' + struct.pack('<I', len(body)) + body)(b'WAVE' + b''.join(cs))
    # KSDATAFORMAT's sub-format GUID after its first two bytes, the code
    GUID = bytes.fromhex('000000001000800000aa00389b71')
    ext = lambda n: (struct.pack('<HHIIHHHHI', 0xFFFE, 2, R, R * 4, 4, 16, 22, 16, 3) + struct.pack('<H', 1) + GUID)[:n]

    def write(name, data):
        path = work / name
        path.write_bytes(data)
        return path

    own, third = {}, {}
    for n in (25, 26, 39, 40):
        path = write(f'ext{n}.wav', wav(chunk(b'fmt ', ext(n)), chunk(b'data', pcm)))
        try:
            audio.read_wav(path)
            own[n] = 'read'
        except ValueError as e:
            own[n] = str(e)
        try:
            i = wavfile.info(path)
            third[n] = (i['tag'], i['frames'])
        except ValueError as e:
            third[n] = str(e)
    assert own[40] == 'read' and all('Short extensible WAV' in own[n] for n in (25, 26, 39)), own
    assert third[26] == third[39] == third[40] == (1, 2) and 'Unsupported WAV encoding' in third[25], third
    # the GUID's last 14 bytes 0
    other = write('ext40_other.wav', wav(chunk(b'fmt ', ext(26) + bytes(14)), chunk(b'data', pcm)))
    try:
        audio.read_wav(other)
        own['40, another GUID'] = 'read'
    except ValueError as e:
        own['40, another GUID'] = str(e)
    i = wavfile.info(other)
    third['40, another GUID'] = (i['tag'], i['frames'])
    assert 'unknown sub-format' in own['40, another GUID'] and third['40, another GUID'] == (1, 2), (own, third)
    # one bit off in each byte of the GUID after its code (one byte alone checked would pass the rest)
    for k in range(14):
        flipped = write(
            f'ext40_bit{k}.wav',
            wav(chunk(b'fmt ', ext(26) + GUID[:k] + bytes([GUID[k] ^ 1]) + GUID[k + 1 :]), chunk(b'data', pcm)),
        )
        try:
            audio.read_wav(flipped)
            raise AssertionError(f'a GUID one bit off in byte {k} read')
        except ValueError as e:
            assert 'unknown sub-format' in str(e), str(e)
    # a 40-byte extensible format naming float32 is float32 to both: the samples exactly (one taking every extensible
    # format as PCM passed the PCM cases above)
    F32 = np.array([[0.5, -0.25], [0.125, -1]], dtype='<f4')
    fext = write(
        'ext_float.wav',
        wav(
            chunk(
                b'fmt ',
                struct.pack('<HHIIHHHHI', 0xFFFE, 2, R, R * 8, 8, 32, 22, 32, 3) + struct.pack('<H', 3) + GUID,
            ),
            chunk(b'data', F32.tobytes()),
        ),
    )
    assert (
        np.array_equal(audio.read_wav(fext)[0], F32)
        and wavfile.info(fext)['tag'] == 3
        and np.array_equal(wavfile.read(fext)[0], F32)
    )
    for n in (15, 14):  # one byte short of the 16 read, and two (a check of < 15 took 15 bytes into struct.error)
        short = write(
            f'fmt{n}.wav',
            wav(chunk(b'fmt ', (struct.pack('<HHIIH', 1, 2, R, R * 4, 4) + b'\x10')[:n]), chunk(b'data', pcm)),
        )
        for read, words in (
            (audio.read_wav, 'Short WAV format chunk'),
            (wavfile.info, f'Short WAV format chunk in fmt{n}.wav'),
        ):
            try:
                read(short)
                raise AssertionError(f'{read.__module__} read a {n}-byte format chunk')
            except ValueError as e:
                assert words in str(e), str(e)
    root = work / 'fmt14_source'
    root.mkdir()
    (root / 'n_C4.wav').write_bytes(short.read_bytes())
    spec = {
        'name': 'short',
        'presets': [
            {
                'name': 'p',
                'program': 0,
                'layers': [
                    {
                        'dir': '.',
                        'template': 'n_{note}.wav',
                        'dynamics': ['default'],
                        'velocity': {'default': [1, 127]},
                        'keys': [60, 60],
                        'pitch_check': False,
                    }
                ],
            }
        ],
    }
    save_json(work / 'fmt14_spec.json', spec)
    run = subprocess.run(
        [
            sys.executable,
            str(SCRIPTS.joinpath('soundbank.py')),
            'build',
            str(work / 'fmt14_spec.json'),
            '--root',
            str(root),
            '--output',
            str(work / 'fmt14.sf2'),
            '--receipt',
            str(work / 'fmt14_receipt.json'),
        ],
        capture_output=True,
        text=True,
        encoding='utf-8',
        errors='replace',
    )
    assert (
        run.returncode == 2 and 'Short WAV format chunk in n_C4.wav' in run.stderr and 'Traceback' not in run.stderr
    ), (run.returncode, run.stderr[-600:])
    after = write(
        'smpl_after.wav',
        wav(
            chunk(b'fmt ', struct.pack('<HHIIHH', 1, 2, R, R * 4, 4, 16)),
            chunk(b'data', pcm),
            chunk(b'smpl', struct.pack('<9I', 0, 0, 20833, 60, 0, 0, 0, 1, 0) + struct.pack('<6I', 0, 0, 0, 1, 0, 0)),
        ),
    )
    assert wavfile.info(after)['loops'] == [(0, 2)] and audio.read_wav(after)[1]['frames'] == 2
    # The loop file's writer: a cue label of odd length is padded, and the next label's header lies at its even place.
    loop.write_wav(work / 'cues.wav', np.zeros((480, 2), dtype=np.float32), 0, 480, cues=[(0, 'ab'), (240, 'cdef')])
    b = (work / 'cues.wav').read_bytes()
    i = b.find(b'adtl') + 4
    assert struct.unpack_from('<4sI', b, i) == (b'labl', 7) and b[i + 15] == 0 and b[i + 16 : i + 20] == b'labl', b[
        i : i + 40
    ]
    assert struct.unpack_from('<I', b, 4)[0] == len(b) - 8 and audio.read_wav(work / 'cues.wav')[1]['frames'] == 480
    # A cached take of no frames is no take, whatever length the render asks of it: one passed for a sampled part,
    # whose length varies, and stopped the level's measure
    audio.write_wav(work / 'take_no_frames.wav', np.zeros((0, 2), dtype=np.float32))
    assert (
        audio.take_fault(work / 'take_no_frames.wav') == 'no frames'
        and audio.take_fault(work / 'take_no_frames.wav', 0) == 'no frames'
    )
    return {
        'extensible': {
            'own': {n: ('read' if v == 'read' else 'refused') for n, v in own.items()},
            'third_party': {n: ('read' if isinstance(v, tuple) else 'refused') for n, v in third.items()},
        },
        'short_format': 'refused by both, named',
    }


def bank_files_named_by_template(S):
    # CWE-1333: a spec names a layer's files with a template, matched in one
    # pass without backtracking; only the skill's own recipes keep their regular expressions, told by the canonical
    # digest of the parsed spec that the lock records.  Through `soundbank.py build` on a synthetic source tree for
    # the bundled vocal_ah recipe: a renamed copy with CRLF line endings builds (its regex kept), the same with one
    # value changed is refused with the template it would be, the recipe with that template builds the same bank,
    # and a 0.7 user's regex spec is refused before any recording is read.
    rejects, work = S['rejects'], S['work']
    import subprocess, sys
    import soundbank as sb

    P = lambda t: sb.template_parts(t, 't')
    m = lambda t, n: sb.template_match(P(t), n)
    assert (
        m('p_{note}', 'p_C4') == {'note': 'C4'}
        and m('p_{note}', 'p_C4x') is None
        and m('take.wav', 'take.wav') == {}
        and m('take.wav', 'take.wav.wav') is None
    )
    # no later x tried
    assert m('{id}x{rr}.wav', 'abx02.wav') == {'id': 'ab', 'rr': '02'} and m('{id}x{rr}.wav', 'axbx2.wav') is None
    assert m('r{rr}5', 'r255') == {'rr': '25'}  # a last literal is matched at the end, not where it first appears
    try:
        sb.naming({'presets': [{'name': 'p', 'layers': [{'template': 'p_{note}.wav'}]}]})
        raise AssertionError('a layer without dir taken')
    except ValueError as e:
        assert 'no `dir`' in str(e), str(e)  # a KeyError past the command's handler
    for mics in ([{}], [{'dir': 'k'}, {'gain': 0.5}], 'k', [3]):  # and each microphone's folder (a KeyError)
        try:
            sb.naming(
                {
                    'presets': [
                        {
                            'name': 'p',
                            'layers': [{'template': 'x.wav', 'root': 60, 'mics': mics, 'dynamics': ['default']}],
                        }
                    ]
                }
            )
            raise AssertionError(f'mics {mics!r} taken')
        except ValueError as e:
            assert '`mics` lists objects, each with its `dir`' in str(e), str(e)
    whole = {
        'dir': '.',
        'template': 'p_{note}.wav',
        'dynamics': ['default'],
        'keys': 'auto',
        'velocity': {'default': [1, 127]},
    }
    # and the fields the build reads of every layer, each named
    sb.naming({'presets': [{'name': 'p', 'layers': [whole]}]})
    for field in ('dynamics', 'keys', 'velocity'):
        try:
            sb.naming({'presets': [{'name': 'p', 'layers': [{k: v for k, v in whole.items() if k != field}]}]})
            raise AssertionError(f'a layer without {field} taken')
        except ValueError as e:
            assert f'no `{field}`' in str(e), str(e)
    assert (
        m('p_{note}.wav', 'P_C4.wav') is None
        and m('p_{note}.wav', 'p_c#4.wav') == {'note': 'c#4'}
        and m('p_{note}.wav', 'p_Bb-1.wav') == {'note': 'Bb-1'}
    )
    assert (
        m('p_{note}.wav', 'p_C10.wav') is None
        and m('p_{note}.wav', 'p_C4.wav.wav') is None
        and m('p_{note}_{dyn}.wav', 'p_C4_.wav') is None
    )
    assert (
        m('p_{note}_{dyn}.wav', 'p_C4_ff.wav') == {'note': 'C4', 'dyn': 'ff'}
        and m('p_{dyn}.wav', 'p_fé.wav') is None
        and m('r{rr}.wav', 'r٢.wav') is None
    )
    for bad in ('', '{note}{dyn}.wav', '{tone}.wav', '{note}_{note}.wav', 'a}b.wav', '{note.wav', 'p_{Note}.wav'):
        rejects(lambda: P(bad))
    one = lambda **layer: {
        'name': 't',
        'presets': [
            {
                'name': 'p',
                'program': 0,
                'layers': [
                    {
                        'dir': '.',
                        'dynamics': ['default'],
                        'velocity': {'default': [1, 127]},
                        'keys': [60, 60],
                        **layer,
                    }
                ],
            }
        ],
    }
    assert sb.naming(one(template='hit.wav', root=60)) == [[('hit.wav', None)]] and sb.naming(
        one(template='t_{id}.wav', pitches={'a': 60.0})
    ) == [[('t_', None), ('', 'id'), ('.wav', None)]]
    for bad in (
        one(template='hit.wav'),
        one(template='p_{note}.wav', pattern='p_(?P<note>C4).wav'),
        one(pattern=r'p_(?P<note>[A-G]\d)\.wav'),
        one(),
    ):
        rejects(lambda: sb.naming(bad))
    recipe_path = sb.LOCK.parent / 'soundbanks' / 'vocal_ah.json'
    text = recipe_path.read_text(encoding='utf-8')
    recipe = json.loads(text)
    src = work / 'tpl_src'
    folder = src / recipe['presets'][0]['layers'][0]['dir']
    folder.mkdir(parents=True)
    for name, midi in (('C4', 60), ('E4', 64), ('G4', 67)):  # 3 s of a steady vowel-like tone at each note
        f0 = 440 * 2 ** ((midi - 69) / 12)
        t = np.arange(3 * 48000) / 48000
        x = (
            sum(np.sin(2 * np.pi * f0 * k * t) / k for k in range(1, 7))
            * np.minimum(1, t / 0.05)
            * np.minimum(1, (3 - t) / 0.2)
            * 0.2
        )
        pcm = (np.clip(x, -1, 1) * 32767).astype('<i2').tobytes()
        (folder / f'vowel_a_{name}.wav').write_bytes(
            b'RIFF'
            + struct.pack('<I', 36 + len(pcm))
            + b'WAVEfmt '
            + struct.pack('<IHHIIHH', 16, 1, 1, 48000, 96000, 2, 16)
            + b'data'
            + struct.pack('<I', len(pcm))
            + pcm
        )

    def build(spec_text, tag, root=src):
        (work / f'tpl_{tag}.json').write_bytes(spec_text.encode('utf-8'))
        return subprocess.run(
            [
                sys.executable,
                str(SCRIPTS.joinpath('soundbank.py')),
                'build',
                str(work / f'tpl_{tag}.json'),
                '--root',
                str(root),
                '--output',
                str(work / f'tpl_{tag}.sf2'),
                '--receipt',
                str(work / f'tpl_{tag}_receipt.json'),
            ],
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
        )

    crlf = build(text.replace('\r\n', '\n').replace('\n', '\r\n'), 'crlf')
    assert crlf.returncode == 0, crlf.stderr[-600:]
    changed = json.loads(text)
    changed['presets'][0]['layers'][0]['fmax'] = 1201
    refused = build(json.dumps(changed), 'changed')
    assert (
        refused.returncode == 2
        and "preset 'Vocal Ah', layer 1" in refused.stderr
        and '"template": "vowel_a_{note}.wav"' in refused.stderr
        and 'Traceback' not in refused.stderr
    ), refused.stderr
    templated = json.loads(text)
    layer = templated['presets'][0]['layers'][0]
    del layer['pattern']
    layer['template'] = 'vowel_a_{note}.wav'
    same = build(json.dumps(templated), 'template')
    assert same.returncode == 0 and (work / 'tpl_template.sf2').read_bytes() == (work / 'tpl_crlf.sf2').read_bytes(), (
        same.stderr[-600:]
    )
    (work / 'tpl_old').mkdir()
    (work / 'tpl_old' / 'n_C4.wav').write_bytes(b'not a wav')  # read, it would fail as no WAV
    old = build(json.dumps(one(pattern=r'n_(?P<note>[A-G]#?\d)\.wav', pitch_check=False)), 'old', work / 'tpl_old')
    assert (
        old.returncode == 2
        and '"template": "n_{note}.wav" (the nearest one' in old.stderr
        and 'RIFF' not in old.stderr
        and 'Traceback' not in old.stderr
    ), old.stderr
    # a template of no field: its one file, the folder's others neither read (miss.wav is no WAV) nor listed (an
    # SFZ's 352 regions in one folder listed 123,552 of them in its receipt)
    (work / 'tpl_hit').mkdir()
    (work / 'tpl_hit' / 'hit.wav').write_bytes((folder / 'vowel_a_C4.wav').read_bytes())
    (work / 'tpl_hit' / 'miss.wav').write_bytes(b'not a wav')
    hit = build(json.dumps(one(template='hit.wav', root=60, pitch_check=False)), 'hit', work / 'tpl_hit')
    rows = (
        json.loads((work / 'tpl_hit_receipt.json').read_text(encoding='utf-8'))['files']
        if hit.returncode == 0
        else hit.stderr[-300:]
    )
    assert [(r['file'], r['root_key'], r['keys']) for r in rows if 'skipped' not in r] == [
        ('hit.wav', 60, [60, 60])
    ] and not [r for r in rows if 'skipped' in r], rows
    # a regex whose nearest template the grammar refuses (two fields side by side) is shown the general form instead
    try:
        sb.naming(one(pattern=r'n_(?P<note>C4)(?P<dyn>p)\.wav'))
        raise AssertionError('a regex spec taken')
    except ValueError as e:
        assert '{note}{dyn}' not in str(e) and 'literal text and the fields' in str(e), str(e)
    return {
        'bundled_copy': 'built',
        'one_value_changed': 'refused',
        'template': 'same bank',
        'regex_spec': 'refused before reading',
        'one_file': 'built',
    }


def bank_build_opens_no_link_below_its_root(S):
    # a link or a junction on a path the builder opens below its root
    # is refused, named (0.7 followed one that stayed inside the root); the root itself may be one, resolved once;
    # links the build does not open do not matter.  Through `soundbank.py build` and `cut`; junctions on Windows,
    # where a file link needs a privilege the runner may lack (then those cases are reported as skipped).
    work = S['work']
    import subprocess, sys
    from musiclib import files as fl

    def tone(path, midi):
        f0 = 440 * 2 ** ((midi - 69) / 12)
        t = np.arange(48000) / 48000
        pcm = (
            (np.sin(2 * np.pi * f0 * t) * np.minimum(1, t / 0.01) * np.minimum(1, (1 - t) / 0.1) * 0.3 * 32767)
            .astype('<i2')
            .tobytes()
        )
        path.write_bytes(
            b'RIFF'
            + struct.pack('<I', 36 + len(pcm))
            + b'WAVEfmt '
            + struct.pack('<IHHIIHH', 16, 1, 1, 48000, 96000, 2, 16)
            + b'data'
            + struct.pack('<I', len(pcm))
            + pcm
        )

    def dir_link(link, target):
        try:
            os.symlink(target, link, target_is_directory=True)
        except OSError:
            if os.name != 'nt':
                raise
            subprocess.run(['cmd', '/c', 'mklink', '/J', str(link), str(target)], capture_output=True)
        return fl.linked(link)

    def file_link(link, target):
        try:
            os.symlink(target, link)
        except OSError:
            return False
        return fl.linked(link)

    root = work / 'lk_root'
    (root / 'L').mkdir(parents=True)
    (root / 'M').mkdir()
    (root / 'P' / 'inner' / 'L').mkdir(parents=True)
    for folder in (root / 'L', root / 'M', root / 'P' / 'inner' / 'L'):
        tone(folder / 'n_C4.wav', 60)
    made = {
        'alias': dir_link(work / 'lk_alias', root),
        'J': dir_link(root / 'J', root / 'L'),
        'Q': dir_link(root / 'Q', root / 'P'),
        'other': dir_link(root / 'other', root / 'M'),
    }
    assert all(made.values()), made
    spec = lambda **layer: {
        'name': 'links',
        'presets': [
            {
                'name': 'p',
                'program': 0,
                'layers': [
                    {
                        'template': 'n_{note}.wav',
                        'dynamics': ['default'],
                        'velocity': {'default': [1, 127]},
                        'keys': [60, 62],
                        'pitch_check': False,
                        **layer,
                    }
                ],
            }
        ],
    }
    runs = [0]

    def build(s, at=root):
        runs[0] += 1
        tag = f'lk_{runs[0]}'
        save_json(work / f'{tag}.json', s)
        return subprocess.run(
            [
                sys.executable,
                str(SCRIPTS.joinpath('soundbank.py')),
                'build',
                str(work / f'{tag}.json'),
                '--root',
                str(at),
                '--output',
                str(work / f'{tag}.sf2'),
                '--receipt',
                str(work / f'{tag}_receipt.json'),
            ],
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
        )

    # a link elsewhere in the root, and the root as an alias
    ok = build(spec(dir='L'))
    alias = build(spec(dir='L'), work / 'lk_alias')
    assert (
        ok.returncode == 0
        and alias.returncode == 0
        and (work / 'lk_1.sf2').read_bytes() == (work / 'lk_2.sf2').read_bytes()
    ), (ok.stderr[-300:], alias.stderr[-300:])
    for layer, named in (
        ({'dir': 'J'}, 'J is a link'),
        ({'dir': 'Q/inner/L'}, 'Q is a link'),
        ({'mics': [{'dir': 'L'}, {'dir': 'other'}]}, 'other is a link'),
    ):
        r = build(spec(**layer))
        assert r.returncode == 2 and named in r.stderr and 'Traceback' not in r.stderr, (
            layer,
            r.returncode,
            r.stderr[-400:],
        )
    skipped = []
    if file_link(root / 'L' / 'n_D4.wav', root / 'L' / 'n_C4.wav'):
        r = build(spec(dir='L'))
        assert r.returncode == 2 and 'L/n_D4.wav is a link' in r.stderr, r.stderr[-400:]
        (root / 'L' / 'n_D4.wav').unlink()
    else:
        skipped.append('a file link in a layer (no privilege to make one)')
    # cut: a manifest's source through a junction below the root is refused before anything is cut
    manifest = {
        'groups': [],
        'sources': [],
        'notes': [
            {'source': 'J/n_C4.wav', 'file': 'x/n_C4.wav', 'start': 0, 'end': 100, 'fade': 0, 'sha256': '0' * 64}
        ],
    }
    save_json(work / 'lk_manifest.json', manifest)
    r = subprocess.run(
        [
            sys.executable,
            str(SCRIPTS.joinpath('soundbank.py')),
            'cut',
            str(work / 'lk_manifest.json'),
            '--root',
            str(root),
            '--output',
            str(work / 'lk_cut'),
        ],
        capture_output=True,
        text=True,
        encoding='utf-8',
        errors='replace',
    )
    assert r.returncode == 2 and 'J is a link' in r.stderr and not (work / 'lk_cut').exists(), r.stderr[-400:]
    # split.json, read where the pitches come from it and where the noise does: each read refused as a link.  A file
    # link needs a privilege, so the link is the reader's view here (files.linked answering for split.json alone);
    # built without that view, both read the manifest and build.
    import soundbank as sb

    sroot = work / 'lk_split'
    (sroot / 'S').mkdir(parents=True)
    tone(sroot / 'S' / 'n_C4.wav', 60)
    save_json(
        sroot / 'split.json',
        {
            'groups': [],
            'sources': [{'file': 'rec.wav', 'noise_bands': None}],
            'notes': [{'file': 'S/n_C4.wav', 'source': 'rec.wav', 'cents': 0.0}],
        },
    )
    reads = ({'pitch_source': 'split'}, {'denoise': {'reduce_db': 12}})
    for k, layer in enumerate(reads):
        sb.build(spec(dir='S', **layer), sroot, work / f'lk_split_{k}.sf2')
    # and the manifest never read before its link is refused
    real, real_read, opened = fl.linked, fl.read_object, []
    fl.linked = lambda p: Path(p).name == 'split.json' or real(p)
    fl.read_object = lambda p, *a, **k: (opened.append(Path(p).name), real_read(p, *a, **k))[1]
    try:
        for k, layer in enumerate(reads):
            try:
                sb.build(spec(dir='S', **layer), sroot, work / f'lk_split_linked_{k}.sf2')
                raise AssertionError(f'split.json read through a link: {layer}')
            except ValueError as e:
                assert 'the split manifest: split.json is a link' in str(e), (layer, str(e))
    finally:
        fl.linked, fl.read_object = real, real_read
    assert 'split.json' not in opened, opened
    return {
        'refused': [
            'a layer folder',
            'a parent folder',
            'a second microphone',
            'a cut source',
            'split.json for pitches',
            'split.json for noise',
        ],
        'taken': ['the root as an alias', 'a link not opened'],
        'skipped': skipped,
    }


def bank_cut_checks_each_span_first(S):
    # a split manifest's start, end and fade are whole numbers, not
    # booleans, with 0 <= start <= end <= the source's frames and 0 <= fade <= end - start, checked once the source
    # is decoded and before the slice and the ramp (0.7 took a boolean fade as 1, stopped on a float with a
    # TypeError and on a long fade with NumPy's broadcast error); a refused note after a good one leaves no file.
    work = S['work']
    import subprocess, sys
    import soundbank as sb

    src = work / 'span_src'
    src.mkdir()
    sb.write_float_wav(src / 'take.wav', (np.sin(np.arange(4800) / 7) * 0.3).astype(np.float32)[:, None], 48000)
    x, info = sb.read_audio(src / 'take.wav')

    def note(i, start, end, fade):  # its recorded hash is the cut's where the cut can be made
        n = {
            'source': 'take.wav',
            'file': f'n{i}.wav',
            'start': start,
            'end': end,
            'fade': fade,
            'sha256': '0' * 64,
        }
        if (
            all(isinstance(v, int) and not isinstance(v, bool) for v in (start, end, fade))
            and 0 <= start <= end <= 4800
            and 0 <= fade <= end - start
        ):
            n['sha256'] = sb._cut_note(x, start, end, fade, info['rate'], work / f'span_ref_{i}.wav')
        return n

    good = [note(0, 0, 4800, 0), note(1, 100, 1100, 1000)]  # no fade, and a fade over the whole note
    # empty spans at the edges are whole numbers in bounds
    assert sb._span({'file': 'z', 'start': 100, 'end': 100, 'fade': 0}, 4800) == (100, 100, 0) and sb._span(
        {'file': 'z', 'start': 4800, 'end': 4800, 'fade': 0}, 4800
    ) == (4800, 4800, 0)
    assert sb.cut_sources({'notes': good}, src, work / 'span_good') == 2 and sorted(
        p.name for p in (work / 'span_good').iterdir()
    ) == ['n0.wav', 'n1.wav']
    bad = [
        (100, 1100, 1001),
        (100, 1100, -1),
        (100, 1100, 1.5),
        (100, 1100, True),
        (-1, 1100, 0),
        (100, 4801, 0),
        (4000, 4801, 10),
        (1100, 100, 0),
        (0, True, 0),
    ]
    # each cut's span: a bad note must not reach the cut (its wrong hash would refuse it later)
    cuts, real_cut = [], sb._cut_note
    sb._cut_note = lambda x, s, e, f, rate, path: (cuts.append((s, e, f)), real_cut(x, s, e, f, rate, path))[1]
    try:
        for k, (s, e, f) in enumerate(bad):
            out = work / f'span_bad_{k}'
            cuts.clear()
            try:
                sb.cut_sources({'notes': [good[0], note(2, s, e, f)]}, src, out)
                raise AssertionError(f'cut {s}-{e} fade {f}')
            except ValueError as err:
                assert "'n2.wav'" in str(err), str(err)
            assert cuts == [(0, 4800, 0)], ((s, e, f), cuts)
            assert not out.exists() or not [p for p in out.rglob('*') if p.is_file()], (
                s,
                e,
                f,
                list(out.rglob('*')),
            )
    finally:
        sb._cut_note = real_cut
    save_json(work / 'span_manifest.json', {'groups': [], 'sources': [], 'notes': [good[0], note(2, 100, 1100, 1.5)]})
    r = subprocess.run(
        [
            sys.executable,
            str(SCRIPTS.joinpath('soundbank.py')),
            'cut',
            str(work / 'span_manifest.json'),
            '--root',
            str(src),
            '--output',
            str(work / 'span_cli'),
        ],
        capture_output=True,
        text=True,
        encoding='utf-8',
        errors='replace',
    )
    assert (
        r.returncode == 2
        and 'whole numbers' in r.stderr
        and 'Traceback' not in r.stderr
        and not (work / 'span_cli').exists()
    ), r.stderr[-400:]
    return {'cut': len(good), 'refused': len(bad) + 1}


def aiff_reader_walks_headers_and_refuses_what_it_cannot_hold(S):
    # AIFF 1.3, the AIFF-C draft of 1991: soundbank.read_aiff walks the chunk
    # headers by seeking.  Kept from 0.7: either chunk order, a wrong FORM length, no FVER, surplus sample bytes, the
    # last SSND, bytes after COMM and SSND that make no chunk (an odd SSND whose writer left out the pad byte shifts
    # the next header, as in one Iowa recording), an .aifc read by its path while folders list .aif and .aiff.
    # Refused now (0.7 read a shorter take, or took the second COMM): a second COMM after SSND or after another
    # chunk, unprintable bytes before both chunks are found (a zero-filled file), a sample payload cut short, an
    # offset that leaves too few bytes, a wrong compression-name count, an AIFF COMM of another size, and a
    # recording over MAX_SOURCE_SECONDS, refused before any sample byte is read (here with the limit lowered).
    work = S['work']
    import builtins
    import soundbank as sb

    ext80 = lambda rate: (lambda e: struct.pack('>HQ', 16383 + e, int(rate) << (63 - e)))(int(np.floor(np.log2(rate))))
    S = np.array([[0.5, -0.5], [0.25, -0.25], [0, 0]])
    pcm = b''.join(int(v * 32768).to_bytes(2, 'big', signed=True) for v in S.ravel())
    chunk = lambda cid, payload: cid + struct.pack('>I', len(payload)) + payload + (b'\0' if len(payload) % 2 else b'')
    comm = lambda frames=3, ch=2, bits=16, extra=b'': chunk(
        b'COMM', struct.pack('>hIh', ch, frames, bits) + ext80(48000) + extra
    )
    ssnd = lambda data=pcm, offset=0: chunk(b'SSND', struct.pack('>II', offset, 0) + bytes(offset) + data)
    aiff = lambda *cs, kind=b'AIFF', form=None: (
        lambda body: b'FORM' + struct.pack('>I', len(body) if form is None else form) + body
    )(kind + b''.join(cs))

    def read(name, data, suffix='.aif'):
        p = work / f'aiffs_{name}{suffix}'
        p.write_bytes(data)
        return sb.read_audio(p)

    want = S.astype(np.float32)
    odd = (
        b'FORM'
        + struct.pack('>I', 4)
        + b'AIFF'
        + chunk(b'COMM', struct.pack('>hIh', 1, 3, 8) + ext80(48000))
        + b'SSND'
        + struct.pack('>I', 11)
        + struct.pack('>II', 0, 0)
        + bytes([64, 192, 0])
        + chunk(b'APPL', b'stoc')
    )
    kept = [
        ('comm_first', aiff(comm(), ssnd())),
        ('ssnd_first', aiff(ssnd(), comm())),
        ('form_length', aiff(comm(), ssnd(), form=7)),
        ('surplus', aiff(comm(), ssnd(pcm + b'\1\2\3\4'))),
        ('last_ssnd', aiff(comm(), ssnd(bytes(len(pcm))), ssnd())),
        ('tail_after', aiff(comm(), ssnd()) + b'\0\0\0\0junk!'),
        ('offset', aiff(comm(), ssnd(offset=6))),
    ]
    for name, data in kept:
        x, info = read(name, data)
        assert np.array_equal(x, want) and info['frames'] == 3, (name, x)
    x, info = read('odd_no_pad', odd)
    assert x[:, 0].tolist() == [0.5, -0.5, 0.0] and info['frames'] == 3, x
    # an .aifc by its path
    x, _ = read('named', aiff(comm(extra=b'NONE' + bytes([4]) + b'none' + b'\0'), ssnd(), kind=b'AIFC'), '.aifc')
    assert np.array_equal(x, want)
    (work / 'aiffs_folder').mkdir()
    (work / 'aiffs_folder' / 'a.aifc').write_bytes(b'')
    (work / 'aiffs_folder' / 'b.aif').write_bytes(b'')
    assert [p.name for p in sb.audio_files(work / 'aiffs_folder')] == ['b.aif']
    refused = [
        ('comm_after_ssnd', aiff(comm(), ssnd(), comm()), 'two COMM'),
        ('comm_after_other', aiff(comm(), chunk(b'NAME', b'x'), comm(), ssnd()), 'two COMM'),
        # the walk goes on past a chunk it skips
        ('comm_after_both_and_other', aiff(comm(), ssnd(), chunk(b'NAME', b'x'), comm()), 'two COMM'),
        # no pad byte after an even one
        ('comm_after_an_even_chunk', aiff(comm(), ssnd(), chunk(b'NAME', b'ab'), comm()), 'two COMM'),
        ('bad_before', aiff(comm()) + b'\0' * 8 + ssnd(), 'unprintable'),
        ('zero_filled', b'FORM' + struct.pack('>I', 4 + 64) + b'AIFF' + bytes(64), 'unprintable'),
        ('cut_short', aiff(comm(), ssnd())[:-2], 'holds fewer'),
        ('offset_short', aiff(comm(), chunk(b'SSND', struct.pack('>II', 4, 0) + pcm)), 'holds fewer'),
        (
            'pascal_count',
            aiff(comm(extra=b'NONE' + bytes([9]) + b'none' + b'\0'), ssnd(), kind=b'AIFC'),
            'compression name',
        ),
        ('comm_20', aiff(comm(extra=b'\0\0'), ssnd()), 'AIFF has 18'),
    ]
    for name, data, words in refused:
        try:
            read(name, data)
            raise AssertionError(f'{name} read')
        except ValueError as e:
            assert words in str(e), (name, str(e))

    class Counting:  # how far into the file any read reached (a count of bytes let one sample byte by)
        def __init__(self, f):
            self.f, self.reach = f, 0

        def read(self, k=-1):
            at = self.f.tell()
            b = self.f.read(k)
            self.reach = max(self.reach, at + len(b))
            return b

        def seek(self, *a):
            return self.f.seek(*a)

        def __enter__(self):
            return self

        def __exit__(self, *a):
            self.f.close()

    opened = []
    sb.open = lambda p, mode='rb': opened.append(Counting(builtins.open(p, mode))) or opened[-1]
    limit = sb.MAX_SOURCE_SECONDS
    try:
        sb.MAX_SOURCE_SECONDS = 3 / 48000
        assert read('at_cap', aiff(comm(), ssnd()))[1]['frames'] == 3  # at the limit: read
        before = len(opened)
        try:
            read('over_cap', aiff(comm(frames=4), ssnd(pcm + b'\0' * 4)))
            raise AssertionError('over the limit read')
        except ValueError as e:
            assert 'longer than' in str(e), str(e)
        # the headers only: no read through any file the refused attempt opened reached the first sample byte, at 54
        assert len(opened) > before and all(h.reach <= 12 + 26 + 16 for h in opened[before:]), [
            h.reach for h in opened[before:]
        ]
    finally:
        del sb.open
        sb.MAX_SOURCE_SECONDS = limit
    return {'kept': len(kept) + 2, 'refused': len(refused) + 1}


def sounds_search_names_what_it_does_not_know(S):
    # The Command Line Interface Guidelines (suggest, never correct silently): `sounds`
    # matches a role without regard to case, refuses a role or a character word the catalog does not hold with the
    # nearest one and all of them (0.7 matched nothing and said nothing), takes the catalog's phrases ("fast attack"),
    # and gives each range's own examples (--attack showed the centroid's Hz).
    import subprocess, sys

    def sounds(*a):
        r = subprocess.run(
            [sys.executable, str(SCRIPTS.joinpath('studio.py')), 'sounds', *a, '--json'],
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
        )
        return r.returncode, (json.loads(r.stdout) if r.returncode == 0 else r.stderr)

    code, lower = sounds('--role', 'lead', '--limit', '3')
    code2, upper = sounds('--role', 'Lead', '--limit', '3')
    assert code == code2 == 0 and lower['count'] == upper['count'] > 0 and lower['shown'] == upper['shown'], (
        code,
        code2,
    )
    for args, words in (
        (('--role', 'leads'), "did you mean 'lead'?"),
        (('--character', 'brite'), "did you mean 'bright'?"),
        (('--role', 'zzz'), 'It knows: bass, brass,'),
    ):
        code, err = sounds(*args)
        assert code == 2 and words in err and err.count('\n') == 1, (args, err)
    code, phrase = sounds('--character', 'fast attack,warm', '--limit', '2')  # every word asked, the second too
    assert (
        code == 0
        and phrase['count'] > 0
        and all('fast attack' in r['character'] and 'warm' in r['character'] for r in phrase['shown'])
    ), phrase
    code, loud = sounds('--character', 'FAST ATTACK,Warm', '--limit', '2')
    assert code == 0 and loud == phrase, (code, loud)  # character words without regard to case too
    # an instrument's name is a name (a test piece's agent asked --character "electric piano")
    # and the search it suggests lists what it says, the flagged patches apart (it counted 2, the
    # search listed 1; for "DX Electric Piano" it promised one and the search listed none without --all)
    # it suggests the name search and promises no count (a count was wrong under some mix of
    # options), the same whatever the other options; a word in no patch's name gets the usual refusal
    for extra in ((), ('--without', 'level swings'), ('--role', 'keys', '--name', 'DX Electric Piano')):
        code, err = sounds('--character', 'electric piano,warm' if extra else 'electric piano', *extra)
        assert (
            code == 2
            and "search for it with --name 'electric piano' (with --all for the patches the list hides by default)"
            in err
        ), (extra, err)
        assert not any(ch.isdigit() for ch in err.split('search for it', 1)[1].split('.', 1)[0]), err
    code, listed = sounds('--name', 'electric piano')
    assert code == 0 and listed['count'] >= 1, listed
    code, err = sounds('--character', 'zzzz')
    assert code == 2 and 'search for it with --name' not in err, err
    code, none = sounds('--name', 'dx electric piano')
    code2, flagged = sounds('--name', 'dx electric piano', '--all')
    assert code == code2 == 0 and none['count'] == 0 and flagged['count'] == 1, (none['count'], flagged['count'])
    code, err = sounds('--attack', 'fast')
    assert code == 2 and 'seconds: 0.1-0.3' in err, err
    code, err = sounds('--centroid', 'bright')
    assert code == 2 and 'Hz: 600-900' in err, err
    # by default one line a patch, with what tells them apart (the JSON of 25 patches was about 12 KB a call); --json keeps it all.
    short = subprocess.run(
        [sys.executable, str(SCRIPTS.joinpath('studio.py')), 'sounds', '--role', 'lead', '--limit', '3'],
        capture_output=True,
        text=True,
        encoding='utf-8',
        errors='replace',
    )
    lines = short.stdout.strip().splitlines()
    assert short.returncode == 0 and len(lines) == 5 and lines[0].endswith('3 shown:'), short.stdout[:300]
    assert (
        all(r['id'] in short.stdout for r in lower['shown'])
        and all(' Hz, attack ' in x for x in lines[1:4])
        and '--json' in lines[-1]
    ), short.stdout[:600]
    return {'case': 'Lead = lead', 'refused': ['leads', 'brite', 'zzz'], 'phrase': 'fast attack'}


def instruments_reads_keys_and_layers_from_the_bank(S):
    # `studio.py instruments` finds a configured bank's presets by words of their
    # name, General MIDI family or bank, and reports the bank and program a part takes, the keys the samples cover
    # and the velocity ranges, read from the bank (here one the builder makes: a viola over G3-G4 in two layers).
    rejects, work = S['rejects'], S['work']
    import subprocess, sys
    import soundbank as sb

    src = work / 'ins_src'
    src.mkdir()
    for dyn, level in (('p', 0.1), ('f', 0.5)):
        t = np.arange(48000) / 48000
        x = (np.sin(2 * np.pi * 261.63 * t) * np.minimum(1, (1 - t) / 0.1) * level).astype(np.float32)
        sb.write_float_wav(src / f'v_C4_{dyn}.wav', np.stack([x, x], 1), 48000)
    spec = {
        'name': 'ins',
        'presets': [
            {
                'name': 'Test Viola',
                'program': 41,
                'layers': [
                    {
                        'dir': '.',
                        'template': 'v_{note}_{dyn}.wav',
                        'dynamics': ['p', 'f'],
                        'velocity': {'p': [1, 64], 'f': [65, 127]},
                        'keys': [55, 67],
                        'pitch_check': False,
                    }
                ],
            }
        ],
    }
    sb.build(spec, src, work / 'ins.sf2')
    save_json(
        work / 'ins_config.json',
        {'soundfont': {'path': str(work / 'ins.sf2'), 'sha256': file_hash(work / 'ins.sf2')}},
    )

    def ins(*words):
        r = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS.joinpath('studio.py')),
                'instruments',
                *words,
                '--config',
                str(work / 'ins_config.json'),
                '--json',
            ],
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
        )
        return r.returncode, (json.loads(r.stdout) if r.returncode == 0 else r.stderr)

    for words in (('viola',), ('Strings',), ('default', 'viola')):
        code, found = ins(*words)
        row = found['presets'][0] if code == 0 else None
        assert (
            code == 0
            and found['count'] == 1
            and row['patch'] == {'bank': 0, 'program': 41}
            and row['family'] == 'strings'
            and row['keys'] == 'G3-G4'
            and row['velocity_ranges'] == 2
        ), (words, found)
        # the ranges themselves (a preset of 90-127 alone read as one of 1-127)
        assert row['velocities'] == [[1, 64], [65, 127]], row
    code, err = ins('viloa')
    assert code == 2 and "did you mean 'viola'?" in err and err.count('\n') == 1, err
    # From real sessions.  A bank number and program, as a part's instrument is written, find the preset
    # ("vsco_strings 1:41" was refused with a did-you-mean); where no preset has every word, those that have the
    # most are listed with the words each has ("electric bass slap" found nothing: the preset is "Slap Bass");
    # a word that is a built-in synth preset's name, or no match at all, points to the synthesizers.
    for words in (('default', '0:41'), ('0:41',), ('viola', '0:41')):
        code, found = ins(*words)
        assert (
            code == 0 and found['count'] == 1 and found['presets'][0]['preset'] == 'Test Viola' and found['every_word']
        ), (words, found)
    code, err = ins('default', '0:40')
    assert code == 2 and '0:40' in err and err.count('\n') == 1, err
    code, err = ins('0:41', '1:41')
    assert code == 2 and 'one bank number and program' in err, err
    spec2 = {
        'name': 'ins2',
        'presets': [{**spec['presets'][0]}, {**spec['presets'][0], 'name': 'Slap Bass', 'program': 36}],
    }
    sb.build(spec2, src, work / 'ins2.sf2')
    save_json(
        work / 'ins2_config.json',
        {'soundfont': {'path': str(work / 'ins2.sf2'), 'sha256': file_hash(work / 'ins2.sf2')}},
    )
    import musiclib.instruments as mi2

    # no preset has all three: the one that has two
    part = mi2.search(work / 'ins2_config.json', ['viola', 'slap', 'bass'])
    assert (
        part['count'] == 1
        and part['every_word'] is False
        and part['words'] == 3
        and part['presets'][0]['preset'] == 'Slap Bass'
        and part['presets'][0]['has'] == ['slap', 'bass']
    ), part
    shown = mi2.summary(part)
    assert shown.startswith('No preset has every word; 1 has 2 of the 3:') and 'has: slap, bass' in shown, shown
    both = mi2.search(work / 'ins2_config.json', ['viola', 'slap'])
    assert (
        both['count'] == 2 and not both['every_word'] and [r['has'] for r in both['presets']] == [['slap'], ['viola']]
    ), both
    whole = mi2.search(work / 'ins2_config.json', ['slap', 'bass'])
    assert (
        whole['count'] == 1
        and whole['every_word']
        and 'has' not in whole['presets'][0]
        and mi2.summary(whole).startswith('1 preset:')
    )
    # a word no preset has at all is still refused
    code, err = ins('electric', 'viola')
    assert code == 2 and 'No configured preset matches' in err and err.count('\n') == 1, err
    # one quoted argument is its words; a miss on a kit's sound says where the kits' keys are; the preset list's dash prints as a hyphen.
    code, found = ins('default 0:41')
    assert code == 0 and found['count'] == 1 and found['presets'][0]['preset'] == 'Test Viola', found
    code, err = ins('tambourine')
    assert code == 2 and 'key maps' in err, err
    row = {
        'bank': 'b',
        'patch': {'bank': 0, 'program': 0},
        'preset': 'p',
        'family': 'piano',
        'keys': 'A0-C8',
        'keys_midi': [21, 108],
        'keys_without_a_sample': 0,
        'velocity_ranges': 1,
        'preset_list': {'keys': 'A0–C8', 'velocity_layers': '3'},
    }
    shown = mi2.summary({'count': 1, 'every_word': True, 'words': 1, 'note': 'n', 'presets': [row]})
    assert 'the preset list: keys A0-C8,' in shown and chr(0x2013) not in shown, shown
    rejects(lambda: mi2.search(work / 'ins2_config.json', ['viola', 'viloa']))
    # (1) A word with a hyphen is in a preset's name as written ("Honky-tonk Piano"), not
    # among the name's separate words: it was called a word no preset has, and the search refused.  (2) The
    # builder, and start through it, took the one nearest preset for the instrument asked: "viola slap bass"
    # gave a part the Slap Bass.  A part plays a preset that has every word, or the script is told which have some.
    spec3 = {
        'name': 'ins3',
        'presets': [{**spec['presets'][0]}, {**spec['presets'][0], 'name': 'Honky-tonk Piano', 'program': 3}],
    }
    sb.build(spec3, src, work / 'ins3.sf2')
    save_json(
        work / 'ins3_config.json',
        {'soundfont': {'path': str(work / 'ins3.sf2'), 'sha256': file_hash(work / 'ins3.sf2')}},
    )
    hy = mi2.search(work / 'ins3_config.json', ['honky-tonk', 'viola'])
    assert (
        hy['count'] == 2 and not hy['every_word'] and [r['has'] for r in hy['presets']] == [['honky-tonk'], ['viola']]
    ), hy
    assert mi2.search(work / 'ins3_config.json', ['honky-tonk'])['presets'][0]['preset'] == 'Honky-tonk Piano'
    try:
        mi2.search(work / 'ins3_config.json', ['honky-tonk', 'viloa'])
        raise AssertionError('a word no preset has, taken')
    except ValueError as e:
        assert "did you mean 'viola'" in str(e), str(e)
    from musiclib.builder import Song

    try:
        Song('near', bars=1, config=work / 'ins2_config.json').part('p', 'bass', 'viola slap bass')
        raise AssertionError('the nearest preset taken for the one asked')
    except ValueError as e:
        assert 'no preset has every word' in str(e) and 'Slap Bass' in str(e) and 'has: slap, bass' in str(e), str(e)
    assert Song('whole', bars=1, config=work / 'ins2_config.json').part('p', 'bass', 'slap bass').track['patch'] == {
        'bank': 0,
        'program': 36,
    }
    # the summary printed a guitar bank's preset on program 0 as "(piano)".  The family
    # is General MIDI's name for the program number, which a bank of one instrument need not follow: said as
    # that, and the note says what velocity_ranges counts where a bank chooses among takes by the velocity.
    line = mi2.summary(whole).splitlines()[1]
    assert '(GM family of program 36: bass)' in line and '(bass)' not in line, line
    assert 'General MIDI' in whole['note'] and 'takes by the velocity' in whole['note'], whole['note']
    code, err = ins('fm_epiano')
    assert (
        code == 2
        and "'fm_epiano' is a built-in synth preset" in err
        and 'studio.py sounds' in err
        and err.count('\n') == 1
    ), err
    # as a part is named, not only as a project writes it
    assert 'start and audition take it as synth:fm_epiano' in err, err
    code, err = ins('qqqq')
    assert code == 2 and 'studio.py sounds' in err and 'built-in synth preset' not in err, err
    # a preset zone and an instrument zone sound together only where their keys and their
    # velocities both overlap, each zone taking its global zone's ranges; the keys come as runs (holes kept); a
    # preset of no General MIDI program and a bank named with an underscore are read; the pairs measured are bounded.
    import musiclib.instruments as mi

    zone = lambda gens, target=0: {'gens': gens, 'target': target}
    inst = {'zones': [zone({}, None), zone({43: (48, 84), 44: (1, 127)})]}
    bank = {'instruments': [inst]}
    cases = [
        # the preset's global zone bounds its zone
        ([zone({43: (60, 64), 44: (50, 60)}, None), zone({})], ({*range(60, 65)}, [(50, 60)])),
        ([zone({43: (60, 64), 44: (1, 10)})], ({*range(60, 65)}, [(1, 10)])),
        # keys apart: neither keys nor velocities
        ([zone({43: (90, 100), 44: (1, 127)})], (set(), [])),
    ]
    apart = {'instruments': [{'zones': [zone({43: (60, 64), 44: (100, 127)})]}]}
    for zones, want in cases:
        assert mi.measured(bank, {'name': 'p', 'zones': zones}) == want, (
            zones,
            mi.measured(bank, {'name': 'p', 'zones': zones}),
        )
    # velocities apart: neither
    assert mi.measured(apart, {'name': 'p', 'zones': [zone({43: (60, 64), 44: (1, 50)})]}) == (set(), [])
    # an instrument's global zone bounds its zones, a zone's own range over it
    narrow = {'instruments': [{'zones': [zone({43: (60, 64)}, None), zone({}), zone({43: (70, 72)})]}]}
    assert mi.measured(narrow, {'name': 'p', 'zones': [zone({})]}) == (
        {*range(60, 65), *range(70, 73)},
        [(0, 127)],
    ), mi.measured(narrow, {'name': 'p', 'zones': [zone({})]})
    assert mi.key_ranges({60, 72, 61, 62}) == [[60, 62], [72, 72]] and mi.key_ranges(set()) == []
    # review's map of keys to samples reads a preset through the same walk (it read no global zone
    # and no velocity, so a key outside the preset's own range counted as covered)
    from musiclib.review import transposition

    tb = {
        'instruments': [inst],
        'samples': [{'root': 60}],
        'presets': [{'name': 'p', 'bank': 0, 'program': 0, 'zones': cases[0][0]}],
    }
    tv = {
        'instruments': apart['instruments'],
        'samples': [{'root': 60}],
        'presets': [{'name': 'p', 'bank': 0, 'program': 0, 'zones': [zone({43: (60, 64), 44: (1, 50)})]}],
    }
    assert transposition(tb, 0, 0) == {k: k - 60 for k in range(60, 65)} and transposition(tv, 0, 0) == {}, (
        transposition(tb, 0, 0),
        transposition(tv, 0, 0),
    )
    limit = mi.MAX_PAIRS
    mi.MAX_PAIRS = 3
    try:
        rejects(lambda: mi.measured(bank, {'name': 'p', 'zones': [zone({})] * 2}))  # 4 pairs over a bound of 3
        # 2, and 2 more of the same bank: over 3 (a bound a bank, not a preset)
        spent = [0]
        mi.measured(bank, {'name': 'p', 'zones': [zone({})]}, spent)
        rejects(lambda: mi.measured(bank, {'name': 'q', 'zones': [zone({})]}, spent))
    finally:
        mi.MAX_PAIRS = limit
    from musiclib import sf2

    tone = (np.sin(np.arange(4800) / 5) * 0.3).astype(np.float32)
    sf2.write(
        work / 'ins_odd.sf2',
        'odd',
        [{'name': 't', 'data': tone, 'rate': 48000, 'root': 60}],
        [{'name': 'i', 'zones': [{'gens': {43: (60, 60)}, 'sample': 0}, {'gens': {43: (72, 72)}, 'sample': 0}]}],
        [{'name': 'Odd Viola', 'bank': 0, 'program': 128, 'zones': [{'gens': {}, 'instrument': 0}]}],
    )
    save_json(
        work / 'ins_odd_config.json',
        {
            'soundfont': {'path': str(work / 'ins.sf2'), 'sha256': file_hash(work / 'ins.sf2')},
            'soundfonts': {
                'iowa_strings': {'path': str(work / 'ins_odd.sf2'), 'sha256': file_hash(work / 'ins_odd.sf2')}
            },
        },
    )
    odd = mi.search(work / 'ins_odd_config.json', ['odd'])['presets'][0]
    assert (
        odd['family'] == 'no General MIDI family'
        and odd['key_ranges'] == [[60, 60], [72, 72]]
        and odd['keys_without_a_sample'] == 11
    ), odd
    # a preset over 120 keys is said to stretch its samples over 120 of the 128 (it was "all keys"); a configuration
    # naming a bank "default" among the others is refused, as doctor refuses it (it was listed)
    sf2.write(
        work / 'ins_wide.sf2',
        'wide',
        [{'name': 't', 'data': tone, 'rate': 48000, 'root': 60}],
        [{'name': 'i', 'zones': [{'gens': {43: (0, 119)}, 'sample': 0}]}],
        [{'name': 'Wide Pad', 'bank': 0, 'program': 88, 'zones': [{'gens': {}, 'instrument': 0}]}],
    )
    save_json(
        work / 'ins_wide_config.json',
        {'soundfont': {'path': str(work / 'ins_wide.sf2'), 'sha256': file_hash(work / 'ins_wide.sf2')}},
    )
    wide = mi.search(work / 'ins_wide_config.json', ['wide'])
    assert '120 of the 128 keys' in wide['presets'][0]['every_key'] and '(stretched over 120 keys' in mi.summary(
        wide
    ), wide['presets'][0]
    save_json(
        work / 'ins_named_default.json',
        {
            'soundfont': {'path': str(work / 'ins.sf2'), 'sha256': file_hash(work / 'ins.sf2')},
            'soundfonts': {'default': {'path': str(work / 'ins_wide.sf2'), 'sha256': file_hash(work / 'ins_wide.sf2')}},
        },
    )
    try:
        mi.search(work / 'ins_named_default.json', ['wide'])
        raise AssertionError('a bank named default among the others listed')
    except ValueError as e:
        assert '(not "default")' in str(e), str(e)
    try:
        mi.search(work / 'ins_odd_config.json', ['iowa_strings', 'viloa'])
        raise AssertionError('a misspelt word matched')
    except ValueError as e:
        assert "did you mean 'viola'?" in str(e), str(e)  # not 'strings', a piece of the bank's name
    try:
        mi.search(work / 'ins_odd_config.json', [], bank='nowhere')
        raise AssertionError('an unknown bank searched')
    except ValueError as e:
        assert "No configured bank is named 'nowhere'; the configuration names default, iowa_strings" in str(e), str(e)
    assert [r['preset'] for r in mi.search(work / 'ins_odd_config.json', [], bank='iowa_strings')['presets']] == [
        'Odd Viola'
    ]
    sf2.write(
        work / 'ins_two.sf2',
        'two',
        [{'name': 't', 'data': tone, 'rate': 48000, 'root': 60}],
        [{'name': 'i', 'zones': [{'gens': {43: (60, 60)}, 'sample': 0}, {'gens': {43: (72, 72)}, 'sample': 0}]}],
        [{'name': f'Two {k}', 'bank': 0, 'program': k, 'zones': [{'gens': {}, 'instrument': 0}]} for k in range(2)],
    )
    save_json(
        work / 'ins_two_config.json',
        {
            'soundfont': {'path': str(work / 'ins.sf2'), 'sha256': file_hash(work / 'ins.sf2')},
            'soundfonts': {'two': {'path': str(work / 'ins_two.sf2'), 'sha256': file_hash(work / 'ins_two.sf2')}},
        },
    )
    limit = mi.MAX_PAIRS
    mi.MAX_PAIRS = 3
    # 2 pairs a preset, 4 in its bank: search bounds the bank
    try:
        rejects(lambda: mi.search(work / 'ins_two_config.json', [], bank='two'))
    finally:
        mi.MAX_PAIRS = limit
    return {
        'found': 'default 0:41 Test Viola, keys G3-G4, 2 velocity ranges',
        'misspelt': 'viloa -> viola',
        'measured': 'keys and velocities overlapping together, global zones',
        'review': 'the same walk',
        'bound': "a bank's pairs together",
    }


def config_taken_from_music_skill_config(S):
    # a command that needs the configuration takes the file MUSIC_SKILL_CONFIG
    # names when --config is left out, and says so on stderr; --config given wins; with neither the command stops as a
    # missing option stops; review, analyze and compare do not read the variable; ~ is the user's home in both.
    work = S['work']
    import argparse, contextlib, io, subprocess, sys
    from musiclib import sf2
    import studio

    t = np.arange(4800) / 48000
    tone = (np.sin(2 * np.pi * 261.63 * t) * 0.3).astype(np.float32)
    sf2.write(
        work / 'env_bank.sf2',
        'env',
        [{'name': 't', 'data': tone, 'rate': 48000, 'root': 60}],
        [{'name': 'i', 'zones': [{'gens': {43: (48, 72)}, 'sample': 0}]}],
        [{'name': 'Env Viola', 'bank': 0, 'program': 41, 'zones': [{'gens': {}, 'instrument': 0}]}],
    )
    home = work / 'env_home'
    (home / '.music-skill').mkdir(parents=True)
    cfg = home / '.music-skill' / 'local-config.json'
    save_json(cfg, {'soundfont': {'path': str(work / 'env_bank.sf2'), 'sha256': file_hash(work / 'env_bank.sf2')}})
    # as CI sets it for the repository's tests
    base = {k: v for k, v in os.environ.items() if k != 'MUSIC_SKILL_CONFIG'}

    def ins(*a, env=None, cwd=None):
        r = subprocess.run(
            [sys.executable, str(SCRIPTS.joinpath('studio.py')), 'instruments', 'viola', *a, '--json'],
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
            env={**base, **(env or {})},
            cwd=cwd,
        )
        return r.returncode, r.stdout, r.stderr

    noted = lambda err: (
        err.count('\n') == 1
        and err.startswith('NOTE: --config ')
        and err.rstrip().endswith('(from MUSIC_SKILL_CONFIG)')
    )
    code, out, err = ins()
    assert (
        code == 2
        and err.count('\n') == 1
        and 'the following arguments are required: --config' in err
        and 'MUSIC_SKILL_CONFIG' in err
    ), (code, err)
    code, out, err = ins(env={'MUSIC_SKILL_CONFIG': str(cfg)})
    assert code == 0 and json.loads(out)['presets'][0]['preset'] == 'Env Viola' and noted(err), (code, err)
    missing = work / 'env_missing.json'
    code, out, err = ins('--config', str(cfg), env={'MUSIC_SKILL_CONFIG': str(missing)})
    assert code == 0 and err == '', (code, err)  # the option given wins, and nothing is said
    code, out, err = ins(env={'MUSIC_SKILL_CONFIG': str(missing)})
    assert code == 2 and err.startswith('NOTE: --config ') and 'ERROR:' in err and 'env_missing.json' in err, (
        code,
        err,
    )
    # a relative name would be read from each command's folder, so a project's folder could choose the configuration:
    # refused, and the value is taken as it is, a leading space and all
    code, out, err = ins(env={'MUSIC_SKILL_CONFIG': 'local-config.json'}, cwd=home / '.music-skill')
    assert code == 2 and 'names a relative path' in err and len(err.splitlines()) == 1, (code, err)
    code, out, err = ins(env={'MUSIC_SKILL_CONFIG': ' ' + str(cfg)})
    assert code == 2 and 'names a relative path' in err, (code, err)
    # "~" is the home only alone or before a slash: a file named "~own.json" is that file, as in 0.9.3
    (home / '.music-skill' / '~own.json').write_bytes(cfg.read_bytes())
    code, out, err = ins('--config', '~own.json', cwd=home / '.music-skill')
    assert code == 0 and err == '', (code, err)
    homes = {'HOME': str(home), 'USERPROFILE': str(home)}  # where ~ points: USERPROFILE on Windows, HOME elsewhere
    for a, env in (
        (('--config', '~/.music-skill/local-config.json'), homes),
        ((), {**homes, 'MUSIC_SKILL_CONFIG': '~/.music-skill/local-config.json'}),
        # "~//": the home's, not the drive's
        ((), {**homes, 'MUSIC_SKILL_CONFIG': '~//.music-skill/local-config.json'}),
    ):
        code, out, err = ins(*a, env=env)
        assert code == 0 and json.loads(out)['count'] == 1, (a, code, err)
    held = os.environ.get('MUSIC_SKILL_CONFIG')
    os.environ['MUSIC_SKILL_CONFIG'] = str(cfg)
    try:
        for command in ('review', 'analyze', 'compare', 'validate'):
            ns = argparse.Namespace(command=command, config=None)
            studio.config_from_environment(ns)
            assert ns.config is None, command
        said = io.StringIO()
        with contextlib.redirect_stderr(said):
            ns = argparse.Namespace(command='start', config=None)
            studio.config_from_environment(ns)
        assert ns.config == cfg and noted(said.getvalue()), (ns, said.getvalue())
    finally:
        if held is None:
            os.environ.pop('MUSIC_SKILL_CONFIG', None)
        else:
            os.environ['MUSIC_SKILL_CONFIG'] = held
    # a configuration inside the folder of the project a command works on is said in a WARNING line, one elsewhere is
    # not
    beside = work / 'cfg_beside'
    beside.mkdir()
    (beside / 'song.json').write_text('{}', encoding='utf-8')
    (beside / 'cfg.json').write_text('{}', encoding='utf-8')
    for given, warned in ((beside / 'cfg.json', True), (cfg, False)):
        said = io.StringIO()
        with contextlib.redirect_stderr(said):
            studio.config_beside(argparse.Namespace(command='render', config=given, project=beside / 'song.json'))
        assert (
            said.getvalue().startswith('WARNING: studio.py render: the configuration') == warned
            and (said.getvalue() == '') != warned
        ), (given, said.getvalue())
    # by what each argument is: compare's renders are folders it works on;
    # start's folder, not made yet, holds nothing, so a configuration beside it is not in it
    for ns, warned in (
        (
            argparse.Namespace(
                command='compare', config=beside / 'cfg.json', before=work / 'cfg_elsewhere', after=beside
            ),
            True,
        ),
        (
            argparse.Namespace(command='start', config=beside / 'cfg.json', folder=beside.parent / 'cfg_new_piece'),
            False,
        ),
        (argparse.Namespace(command='start', config=beside / 'cfg.json', folder=beside / 'new_piece'), False),
    ):
        said = io.StringIO()
        with contextlib.redirect_stderr(said):
            studio.config_beside(ns)
        assert (said.getvalue() != '') == warned, (ns, said.getvalue())
    return {
        'without either': 'refused in one line',
        'from the variable': 'a NOTE line',
        'the option given': 'wins, silently',
        '~': 'the home folder',
        'review': 'reads no variable',
        "a configuration in the piece's folder": 'a WARNING line',
    }


def motion_reads_what_a_held_note_does(S):
    # musiclib.motion on probe notes whose course is known, each given the
    # words it should have and no other: a steady tone none, nor a tremolo under the line; a decay, a tremolo, a vibrato,
    # a pitch blip, an inharmonic set and an arpeggio their own; a note silent after 100 ms decays and has no swings; noise, with no
    # pitch to read, none.  The catalog's probe: 50 ms of lead, 1.2 s held, 2.4 s of release.  Also:
    # a 5 Hz gate swings and does not decay whatever its phase; a blip under a 100 ms attack is still read;
    # a filter closing or opening over the note darkens or brightens and does not swing; one channel cancelling the
    # other leaves a steady tone steady.
    from musiclib import motion

    rate, lead, hold, after = 48000, 0.05, 1.2, 2.4
    t = np.arange(int((lead + hold + after) * rate)) / rate
    held = (t >= lead) & (t < lead + hold)

    def tone(freq, partials=8):
        phase = 2 * np.pi * np.cumsum(freq) / rate
        return sum(np.sin(k * phase) / k for k in range(1, partials + 1))

    def gated(x):
        env = np.where(held, 1.0, 0.0)
        after_ = t >= lead + hold
        env[after_] = np.exp(-(t[after_] - lead - hold) / 0.2 * 6.9)
        rise = (t >= lead) & (t < lead + 0.01)
        env[rise] = (t[rise] - lead) / 0.01
        return np.stack([x * env * 0.3] * 2, 1)

    f0 = 261.63
    flat = np.full_like(t, f0)
    cases = {
        'steady': (tone(flat), []),
        'decaying': (tone(flat) * 10 ** (-20 * np.maximum(0, t - lead) / 20), ['decays']),
        'tremolo': (tone(flat) * 10 ** (4 * np.sin(2 * np.pi * 5 * t) / 20), ['level swings']),
        'shallow tremolo': (tone(flat) * 10 ** (1.5 * np.sin(2 * np.pi * 5 * t) / 20), []),
        'vibrato': (tone(f0 * 2 ** (30 * np.sin(2 * np.pi * 6 * t) / 1200)), ['pitch swings']),
        'blip': (tone(f0 * 2 ** (200 * np.exp(-np.maximum(0, t - lead) / 0.02) / 1200)), ['pitch blip']),
        'inharmonic': (
            np.sin(2 * np.pi * f0 * t)
            + 0.8 * np.sin(2 * np.pi * f0 * 2.76 * t)
            + 0.5 * np.sin(2 * np.pi * f0 * 5.4 * t),
            ['inharmonic'],
        ),
        'arpeggio': (
            tone(f0 * 2 ** (np.array([0, 4, 7])[(np.floor(np.maximum(0, t - lead) * 8) % 3).astype(int)] / 12)),
            ['pitch steps'],
        ),
        'short': (tone(flat) * (t < lead + 0.1), ['decays']),
        'gate': (tone(flat) * (np.sin(2 * np.pi * 5 * (t - lead)) >= 0), ['level swings']),
        'gate, other phase': (tone(flat) * (np.sin(2 * np.pi * 5 * (t - lead) + np.pi) >= 0), ['level swings']),
        'blip under a slow attack': (
            tone(f0 * 2 ** (200 * np.exp(-np.maximum(0, t - lead) / 0.02) / 1200)) * np.clip((t - lead) / 0.1, 0, 1),
            ['pitch blip'],
        ),
    }
    tt = np.clip(t - lead, 0, hold)
    for label, lo, hi, word in (
        ('closing filter', 12000, 200, 'darkens'),
        ('opening filter', 200, 12000, 'brightens'),
    ):
        cut = lo * (hi / lo) ** (tt / hold)
        cases[label] = (
            sum((1 / k) / (1 + (k * f0 / cut) ** 4) * np.sin(2 * np.pi * k * f0 * t) for k in range(1, 33)),
            [word],
        )
    got = {}
    for name, (x, want) in cases.items():
        m = motion.measure(gated(x), rate, 60, 1.0, lead, hold)
        got[name] = motion.words(m)
        assert got[name] == want, (name, got[name], m)
    both = gated(tone(flat))
    m = motion.measure(np.stack([both[:, 0], -both[:, 1]], 1), rate, 60, 1.0, lead, hold)
    # the channels in opposite phase
    assert motion.words(m) == [] and m['hold_end_db'] == 0 and m['pitch_swing_cents'] is not None, m
    m = motion.measure(gated(tone(f0 * 2 ** (30 * np.sin(2 * np.pi * 6 * t) / 1200))), rate, 60, 1.0, lead, hold)
    # +-30 cents read as 60 between the 5th and 95th percentiles, at 6 Hz
    assert 50 <= m['pitch_swing_cents'] <= 62 and abs(m['pitch_swing_hz'] - 6) < 0.5, m
    m = motion.measure(gated(tone(flat) * 10 ** (3 * np.sin(2 * np.pi * 5 * t) / 20)), rate, 60, 1.0, lead, hold)
    # +-3 dB read as about 6 between the 5th and 95th percentiles
    assert 5.3 <= m['level_swing_db'] <= 6.6 and m['level_swing_hz'] == 5.0, m
    noise = motion.measure(gated(np.random.default_rng(1).standard_normal(len(t))), rate, 60, None, lead, hold)
    assert motion.words(noise) == [] and noise['pitch_swing_cents'] is None and noise['inharmonic_pct'] is None, noise
    assert motion.measure(np.zeros((len(t), 2)), rate, 60, 1.0, lead, hold) == {'silent': True}
    # A vibrato heard through a gate has no rate (its course in the gaps is not known: a
    # 5 Hz vibrato read 8.3 Hz with them closed up); a vibrato of 75 cents is not inharmonic (each frame is judged by the
    # pitch heard in it); a partial on one channel only counts (the channels' summed spectra); a swing under its floor
    # has no rate (a steady tone's level "swung" at 7.7 Hz).
    m = motion.measure(
        gated(tone(f0 * 2 ** (48 * np.sin(2 * np.pi * 5 * t) / 1200)) * (np.sin(2 * np.pi * 5 * (t - lead)) >= 0)),
        rate,
        60,
        1.0,
        lead,
        hold,
    )
    assert m['pitch_swing_hz'] is None and 'pitch swings' not in motion.words(m), m
    m = motion.measure(gated(tone(f0 * 2 ** (75 * np.sin(2 * np.pi * 5 * t) / 1200))), rate, 60, 1.0, lead, hold)
    assert m['inharmonic_pct'] < 5 and motion.words(m) == ['pitch swings'], m
    side = np.stack([gated(tone(flat, 4))[:, 0], gated(np.sin(2 * np.pi * f0 * 2.76 * t) * 1.2)[:, 0]], 1)
    m = motion.measure(side, rate, 60, 1.0, lead, hold)
    assert m['inharmonic_pct'] >= 30 and 'inharmonic' in motion.words(m), m
    m = motion.measure(gated(tone(flat)), rate, 60, 1.0, lead, hold)
    assert m['level_swing_hz'] is None and m['pitch_swing_hz'] is None and m['centroid_swing_hz'] is None, m
    # A bass's fundamental counts (at C2 its third of an
    # octave was its own bin, and a partial of 1% read 100% inharmonic); a gate open a quarter of the time at 3 Hz does
    # not decay at any phase (at 2 Hz and under, a hold that holds one gap and ends in a silence cannot be told from a
    # shot, an echo and an end); a shot, one echo and 410 ms of silence decays; a vibrato through closures of 30 ms keeps
    # its rate.
    x = np.maximum(0, t - lead)
    for pitch in (36, 48):
        f = 440 * 2 ** ((pitch - 69) / 12)
        m = motion.measure(
            gated(np.sin(2 * np.pi * f * t) + 0.1 * np.sin(2 * np.pi * 5.4 * f * t)), rate, pitch, 1.0, lead, hold
        )
        assert m['inharmonic_pct'] is not None and m['inharmonic_pct'] < 5, (pitch, m)
    for k in range(16):
        m = motion.measure(gated(tone(flat) * (((x * 3 + k / 16) % 1) < 0.25)), rate, 60, 1.0, lead, hold)
        assert 'decays' not in motion.words(m), (k, m)
    m = motion.measure(gated(tone(flat) * ((x < 0.08) | ((x >= 0.6) & (x < 0.79)))), rate, 60, 1.0, lead, hold)
    assert 'decays' in motion.words(m), m
    m = motion.measure(
        gated(tone(f0 * 2 ** (48 * np.sin(2 * np.pi * 5 * t) / 1200)) * ((x * 5 % 1) < 0.85)),
        rate,
        60,
        1.0,
        lead,
        hold,
    )
    assert m['pitch_swing_hz'] == 5.0, m
    # Under LOWEST Hz there
    # is no share (a harmonic bass at 33 Hz read 100% once: 85 ms cannot place its partials); a bell's partials (1,
    # 2.76, 5.40, 8.93, 13.34) at 65 Hz are inharmonic though the pitch track settles 183 cents low, on a
    # pseudo-fundamental: against the measured pitch and the track's median alike; a sine 51 cents over its measured
    # pitch has no share (the two references fall either side of the line: it read 100%); a full tremolo at 18 Hz on
    # a harmonic tone is not inharmonic (its sidebands stay inside the partials' peaks).
    m = motion.measure(gated(tone(np.full_like(t, 440 * 2 ** ((24 - 69) / 12)), 16)), rate, 24, 1.0, lead, hold)
    assert m['inharmonic_pct'] is None and 'inharmonic' not in motion.words(m), m
    f = 440 * 2 ** ((36 - 69) / 12)
    bell = sum(
        a * np.sin(2 * np.pi * f * r * t + i)
        for i, (r, a) in enumerate(zip((1, 2.76, 5.40, 8.93, 13.34), (1, 0.8, 0.6, 0.4, 0.25)))
    )
    m = motion.measure(gated(bell), rate, 36, 1.0, lead, hold)
    assert m['inharmonic_pct'] >= 30 and 'inharmonic' in motion.words(m), m
    m = motion.measure(gated(np.sin(2 * np.pi * f0 * 2 ** (51 / 1200) * t)), rate, 60, 1.0, lead, hold)
    assert m['inharmonic_pct'] is None, m
    m = motion.measure(gated(tone(flat, 12) * (1 + np.sin(2 * np.pi * 18 * t)) / 2), rate, 60, 1.0, lead, hold)
    assert m['inharmonic_pct'] is not None and m['inharmonic_pct'] < 5, m
    # The share needs both references, on the same peaks: harmonics
    # 17 to 24 of 91.2 Hz alone, measured as 100 Hz, have none (one reading had a peak in its band, the other none,
    # and the one gave the word); a second partial 50 cents sharp on the other channel, under a vibrato of 30 cents,
    # is inharmonic and a true one is not; a glide over the held part, a vibrato heard through a gate and a synth tom
    # still falling after its attack are harmonic (read against a fixed pitch, their motion gave 44, 48 and 46%); a
    # vibrato too fast for the frames (90 cents at 8 Hz, read 35%) has no share; a C2 at 51.9 Hz keeps its
    # fundamental (its bin lies under 50 Hz: a partial of 1% read 100%); at 96 kHz an 18 Hz tremolo on C2 is harmonic
    # (frames of 4,096 samples there read it 99%).
    f = 1550 / 17
    m = motion.measure(
        gated(sum(np.sin(2 * np.pi * k * f * t) for k in range(17, 25))),
        rate,
        43,
        100 / (440 * 2 ** ((43 - 69) / 12)),
        lead,
        hold,
    )
    assert m['inharmonic_pct'] is None, m
    ph = 2 * np.pi * np.cumsum(f0 * 2 ** (30 * np.sin(2 * np.pi * 2 * (t - lead)) / 1200)) / rate
    for cents, want in ((50, ['pitch swings', 'inharmonic']), (0, ['pitch swings'])):
        m = motion.measure(
            np.stack([gated(np.sin(ph))[:, 0], gated(0.83 * np.sin(2 * 2 ** (cents / 1200) * ph))[:, 0]], 1),
            rate,
            60,
            1.0,
            lead,
            hold,
        )
        assert motion.words(m) == want and m['inharmonic_pct'] is not None, (cents, m)
    glide = f0 * 2 ** (75 * np.clip(2 * (t - lead - 0.15) / (hold - 0.15) - 1, -1, 1) / 1200)
    vibrato = f0 * 2 ** (60 * np.sin(2 * np.pi * 3 * (t - lead)) / 1200)
    tom = 440 * 2 ** ((48 - 69) / 12) * 2 ** (300 * np.exp(-np.maximum(0, t - lead) / 0.15) / 1200)
    for name, x, pitch in (
        ('glide', tone(glide, 1), 60),
        ('gated vibrato', tone(vibrato, 1) * ((((t - lead) * 5) % 1) < 0.5), 60),
        ('falling tom', tone(tom) * np.exp(-np.maximum(0, t - lead) / 0.25), 48),
    ):
        m = motion.measure(gated(x), rate, pitch, 1.0, lead, hold)
        assert m['inharmonic_pct'] is not None and m['inharmonic_pct'] < 5 and 'inharmonic' not in motion.words(m), (
            name,
            m,
        )
    m = motion.measure(gated(tone(f0 * 2 ** (90 * np.sin(2 * np.pi * 8 * t) / 1200), 1)), rate, 60, 1.0, lead, hold)
    assert m['inharmonic_pct'] is None and 'pitch swings' in motion.words(m), m
    f = 440 * 2 ** ((32 - 69) / 12)
    m = motion.measure(
        gated(np.sin(2 * np.pi * f * t) + 0.1 * np.sin(2 * np.pi * 5.4 * f * t)), rate, 32, 1.0, lead, hold
    )
    assert m['inharmonic_pct'] is not None and m['inharmonic_pct'] < 5, m
    r96 = 96000
    u = np.arange(int((lead + hold + after) * r96)) / r96 - lead
    f = 440 * 2 ** ((36 - 69) / 12)
    # every partial at phase 0 at the note-on
    x96 = (
        sum(np.sin(2 * np.pi * k * f * u) / k for k in range(1, 17))
        * (1 + np.cos(2 * np.pi * 18 * u))
        * np.clip(u / 0.01, 0, 1)
        * (u < hold)
        * 0.15
    )
    m = motion.measure(np.stack([x96] * 2, 1), r96, 36, 1.0, lead, hold)
    assert m['inharmonic_pct'] is not None and m['inharmonic_pct'] < 5, m
    # A sine gliding up 800 cents and holding is harmonic (its
    # track readings over 600 cents from the median let the glide's frames by: 37%); a vibrato of 150 cents at 14 Hz,
    # which the track narrows to about 80, has no share (three frames passed and read 66%); a 50.2 Hz tone whose
    # vibrato takes it under 50 Hz, a partial at 5.4 times sounding only there, is not inharmonic (frames whose moved
    # reference lay under 50 Hz were read: 36%); a partial at 16.4 times, past the 16th harmonic's 40 cents, does not
    # count (40%); a partial's power does not hang on where it falls between bins (modes at 1 and 2.75 times, 25.8%
    # off, read 32.1% and 20.1% with the fundamental midway between bins and on one).
    u = t - lead
    rise = f0 * 2 ** (800 * (0.5 - 0.5 * np.cos(np.pi * np.clip((u - 0.72) / 0.085, 0, 1))) / 1200)
    m = motion.measure(gated(tone(rise, 1)), rate, 60, 1.0, lead, hold)
    assert m['inharmonic_pct'] is not None and m['inharmonic_pct'] < 5, m
    m = motion.measure(gated(tone(f0 * 2 ** (75 * np.sin(2 * np.pi * 14 * t) / 1200), 1)), rate, 60, 1.0, lead, hold)
    assert m['inharmonic_pct'] is None and 'pitch swings' in motion.words(m), m
    cents = 65 * np.sin(2 * np.pi * 2.5 * u)
    under = 50.2 * 2 ** (cents / 1200) < 49.5
    ph = 2 * np.pi * np.cumsum(50.2 * 2 ** (cents / 1200)) / rate
    m = motion.measure(
        np.stack([gated(np.sin(ph) * (1 + under))[:, 0], gated(np.sin(5.4 * ph) * under * (1 + under))[:, 0]], 1),
        rate,
        32,
        50.2 / (440 * 2 ** ((32 - 69) / 12)),
        lead,
        hold,
    )
    assert 'inharmonic' not in motion.words(m), m

    def pair(f, partials):  # the first partial on one channel, the others on the other, at f
        return np.stack(
            [
                gated(np.sin(2 * np.pi * f * t))[:, 0],
                gated(sum(a * np.sin(2 * np.pi * r * f * t) for r, a in partials))[:, 0],
            ],
            1,
        )

    hz54 = 440 * 2 ** ((54 - 69) / 12)
    m = motion.measure(pair(187.5, ((16.4, 0.9),)), rate, 54, 187.5 / hz54, lead, hold)
    assert m['inharmonic_pct'] is not None and m['inharmonic_pct'] < 5, m
    shares = [
        motion.measure(pair(k * 48000 / 4096, ((2.75, 0.59),)), rate, 54, k * 48000 / 4096 / hz54, lead, hold)[
            'inharmonic_pct'
        ]
        for k in (17.5, 18)
    ]
    assert all(s is not None and abs(s - 25.8) < 2.5 for s in shares), shares
    # Under a vibrato of 30 cents the same 800-cent rise is
    # harmonic (frames whose only readings were the far ones were judged unmoved: 38%); a vibrato of 200 cents at
    # 18 Hz, begun at its crest, has no share (its swing read 9.1 Hz, and its frames passed at 100%); two partials two
    # bins apart, 26.5% off, read so (the bin between them counted by both: 33%); a partial at 8.45 times 750 Hz that
    # a vibrato of 100 cents spreads, 38.4% of the power, reads so (three bins held 54% of it: 26%); a second note a
    # fifth up is left out with its frames, one an octave down counts against the share, as the guide says.
    rise = 800 * (0.5 - 0.5 * np.cos(np.pi * np.clip((u - 0.72) / 0.085, 0, 1)))
    m = motion.measure(
        gated(tone(f0 * 2 ** ((30 * np.sin(2 * np.pi * 5 * u) + rise) / 1200), 1)), rate, 60, 1.0, lead, hold
    )
    assert m['inharmonic_pct'] is not None and m['inharmonic_pct'] < 5, m
    m = motion.measure(
        gated(tone(f0 * 2 ** (100 * np.sin(2 * np.pi * 18.15 * u + np.pi / 2) / 1200), 1)),
        rate,
        60,
        1.0,
        lead,
        hold,
    )
    assert m['inharmonic_pct'] is None, m
    b24 = 24 * 48000 / 4096
    m = motion.measure(pair(b24, ((26 / 24, 0.6),)), rate, 60, b24 / f0, lead, hold)
    assert m['inharmonic_pct'] is not None and abs(m['inharmonic_pct'] - 26.5) < 1.5, m
    ph = 2 * np.pi * np.cumsum(750 * 2 ** (50 * np.sin(2 * np.pi * 3 * u) / 1200)) / rate
    m = motion.measure(
        np.stack([gated(np.sin(ph))[:, 0], gated(0.79 * np.sin(8.45 * ph))[:, 0]], 1),
        rate,
        72,
        750 / (440 * 2 ** ((72 - 69) / 12)),
        lead,
        hold,
    )
    assert (
        m['inharmonic_pct'] is not None and abs(m['inharmonic_pct'] - 38.4) < 2 and 'inharmonic' in motion.words(m)
    ), m
    for cents, marked in ((702, False), (-1200, True)):
        m = motion.measure(gated(tone(f0 * 2 ** (cents * (u >= 0.72) / 1200), 1)), rate, 60, 1.0, lead, hold)
        assert m['inharmonic_pct'] is not None and (m['inharmonic_pct'] >= 30) == marked, (cents, m)
    # A harmonic C4 under a 140-cent vibrato whose second
    # harmonic outweighs it until 0.34 s, so the track reads an octave off there, is harmonic (those frames, judged
    # unmoved, read 43%); two partials two bins apart, both between bins, 37.2% off, read so (shared by their bins,
    # 27%).
    cents = -70 * np.cos(2 * np.pi * 2 * (u - 0.26))
    ph = 2 * np.pi * np.cumsum(f0 * 2 ** (cents / 1200)) / rate
    fade = 1 - np.clip((u - 0.34) / 0.015, 0, 1)
    m = motion.measure(
        gated(np.sin(ph) * (1 - 0.91 * fade) + np.sin(2 * ph) * (0.15 + 2.25 * fade)), rate, 60, 1.0, lead, hold
    )
    assert m['inharmonic_pct'] is not None and m['inharmonic_pct'] < 5, m
    b = 23.5625 * 48000 / 4096
    m = motion.measure(pair(b, ((25.5625 / 23.5625, 0.77),)), rate, 60, b / f0, lead, hold)
    assert m['inharmonic_pct'] is not None and abs(m['inharmonic_pct'] - 37.2) < 1.5, m
    # A 600 Hz sine under a vibrato of 180 cents at 18 Hz, read
    # against a measured pitch 75 cents off (so with the references held fixed), has no share (the fixed test took no
    # account of the track's narrowing: 100%); a partial 62 cents under the fundamental, both between bins, is placed
    # where it is (by a parabola it was taken for 39 cents off: 0.0% for 44.4%); a second note 1,100 cents up after a
    # first one with a vibrato is left out with its frames, as the guide says.
    x = np.arange(len(t)) / rate - lead
    hz74 = 440 * 2 ** ((74 - 69) / 12)
    m = motion.measure(
        gated(np.sin(2 * np.pi * np.cumsum(600 * 2 ** (90 * np.sin(2 * np.pi * 18 * x) / 1200)) / rate)),
        rate,
        74,
        600 * 2 ** (75 / 1200) / hz74,
        lead,
        hold,
    )
    assert m['inharmonic_pct'] is None, m
    b = 56.625 * 48000 / 4096
    hz76 = 440 * 2 ** ((76 - 69) / 12)
    m = motion.measure(pair(b, ((54.625 / 56.625, 1 / 1.12),)), rate, 76, b / hz76, lead, hold)
    assert (
        m['inharmonic_pct'] is not None and abs(m['inharmonic_pct'] - 44.4) < 1.5 and 'inharmonic' in motion.words(m)
    ), m
    hz57 = 440 * 2 ** ((57 - 69) / 12)
    m = motion.measure(
        gated(tone(hz57 * 2 ** (np.where(x < 0.72, 30 * np.sin(2 * np.pi * 4 * x), 1100.0) / 1200), 1)),
        rate,
        57,
        1.0,
        lead,
        hold,
    )
    assert m['inharmonic_pct'] is not None and m['inharmonic_pct'] < 5, m
    # The 18 Hz vibrato of 180 cents with one 120 ms gap (which
    # takes the swing's rate) has no share (100%); a C#2 under a 60% tremolo at 16 Hz is not inharmonic (placed by the
    # two-bin ratio, which reads one side, its fundamental fell 80 cents off: 60%); an accented note 1,100 cents up
    # fading into a vibrato's note is left out with its frames (one octave-off reading set aside, one kept: 52%).
    m = motion.measure(
        gated(
            np.sin(2 * np.pi * np.cumsum(600 * 2 ** (90 * np.sin(2 * np.pi * 18 * x) / 1200)) / rate)
            * np.clip(np.maximum(0.5 - x, x - 0.62) / 0.005, 0, 1)
        ),
        rate,
        74,
        600 / hz74,
        lead,
        hold,
    )
    assert m['inharmonic_pct'] is None, m
    hz37 = 440 * 2 ** ((37 - 69) / 12)
    m = motion.measure(
        gated(np.sin(2 * np.pi * hz37 * t) * (1 + 0.6 * np.cos(2 * np.pi * 16 * x))), rate, 37, 1.0, lead, hold
    )
    assert m['inharmonic_pct'] is not None and m['inharmonic_pct'] < 20, m
    fade = 0.5 - 0.5 * np.cos(np.pi * np.clip((x - 0.33) / 0.01, 0, 1))
    m = motion.measure(
        gated(
            5 * tone(np.full_like(t, hz57 * 2 ** (1100 / 1200)), 1) * (1 - fade)
            + tone(hz57 * 2 ** (30 * np.sin(2 * np.pi * 4 * x) / 1200), 1) * fade
        ),
        rate,
        57,
        1.0,
        lead,
        hold,
    )
    assert m['inharmonic_pct'] is not None and m['inharmonic_pct'] < 5, m
    return {'words': got}


def sounds_without_leaves_out_whole_words(S):
    # --without leaves out the
    # patches whose character holds any of its words, as a whole phrase or one of its words, and the patches not known
    # to lack a held note's word of it (its figure was not read: None, a silent playing, or no measurement), before the
    # count and the seeded spread; --character keeps every word it is given, an older word matched as 0.9.3 matched it
    # ("bright" does not find "brightens" or "brightness swings"), a held note's word whole; an unknown word is refused
    # with the nearest.
    import subprocess, sys
    from musiclib import motion, shortlist, surge

    catalog = surge.catalog()

    def phrases(r):
        return [x for x in r.get('character', '').split(', ') if x]

    def words_of(r):
        return set(phrases(r)) | {t for x in phrases(r) for t in x.split()}

    # read here again from motion's own tables: none of the phrases the word names held, and for one of them no
    # figure, or a swing at its line with no rate (whether it repeats is not known)
    def unread(e, w):
        names = [p for p in motion.WORDS if w == p or w in p.split()]
        m = e.get('measured') or {}
        return not set(names) & set(phrases(e)) and any(
            m.get(motion.FIGURES[p]) is None
            or (p in motion.RATES and m[motion.FIGURES[p]] >= motion.LINES[p] and m.get(motion.RATES[p]) is None)
            for p in names
        )

    gated = {
        'character': 'mid, soft, short, wide, steady',
        'measured': {
            'hold_end_db': 0.0,
            'centroid_drift_oct': 0.0,
            'onset_pitch_cents': 3.0,
            'pitch_steps_pct': 0.0,
            'level_swing_db': 2.0,
            'level_swing_hz': None,
            'pitch_swing_cents': 85.7,
            'pitch_swing_hz': None,
            'centroid_swing_oct': 0.2,
            'centroid_swing_hz': None,
            'inharmonic_pct': 1.0,
        },
    }
    assert (
        shortlist.unread(gated, 'pitch swings')
        and shortlist.unread(gated, 'swings')
        and not shortlist.unread(gated, 'level swings')
        and not shortlist.unread(gated, 'decays')
    )
    timed = {t for w in motion.WORDS for t in [w] + w.split()}
    everything = shortlist.search('pad', limit=10**6)
    for words in (['decays'], ['swings'], ['pitch'], ['decays', 'level swings'], ['pitch blip'], ['bright']):
        kept = shortlist.search('pad', limit=10**6, without=words)
        gone = {
            r['id']
            for r in everything['shown']
            if set(words) & words_of(r) or any(unread(catalog[r['id']], w) for w in words if w in timed)
        }
        assert (
            kept['count'] == everything['count'] - len(gone)
            and {r['id'] for r in kept['shown']} == {r['id'] for r in everything['shown']} - gone
        ), (words, kept['count'], len(gone))
    assert any('pitch swings' in phrases(r) or 'pitch blip' in phrases(r) for r in everything['shown']), (
        'the catalog holds the words of a held note'
    )
    # an older word finds what it found in 0.9.3: none of the patches whose "bright" is only in a held note's word
    older_bright = lambda e: any('bright' in x for x in phrases(e) if x not in motion.WORDS)
    only_held = [
        k for k, e in catalog.items() if not older_bright(e) and {'brightens', 'brightness swings'} & set(phrases(e))
    ]
    bright = shortlist.search(None, character=['bright'], limit=10**6, everything=True)
    assert (
        only_held
        and not {r['id'] for r in bright['shown']} & set(only_held)
        and all(older_bright(r) for r in bright['shown'])
    )
    assert not shortlist.search(None, character=['bright'], limit=10**6, everything=True, without=['bright'])['count']
    darkens = shortlist.search(None, character=['darkens'], limit=10**6, everything=True)
    assert darkens['count'] and all('darkens' in phrases(r) for r in darkens['shown'])
    both = shortlist.search('pad', character=['slow swell'], limit=10**6, without=['decays'])
    assert all('slow swell' in phrases(r) and 'decays' not in phrases(r) for r in both['shown']) and both[
        'count'
    ] == len(both['shown'])
    few = shortlist.search('pad', limit=5, seed=3, without=['decays'])
    assert (
        few['count'] == shortlist.search('pad', limit=10**6, without=['decays'])['count']
        and len(few['shown']) == 5
        and 'left out by --without decays' in few['note']
    ), few['note']
    try:
        shortlist.search('pad', without=['decay'])
        raise AssertionError('an unknown word taken')
    except ValueError as e:
        assert "did you mean 'decays'?" in str(e), e
    unknown = {k for k, e in catalog.items() if (e.get('measured') or {}).get('hold_end_db') is None}
    all_kept = shortlist.search(None, limit=10**6, everything=True, without=['decays'])
    assert (
        unknown
        and not {r['id'] for r in all_kept['shown']} & unknown
        and len(shortlist.search(None, limit=10**6, everything=True)['shown']) > all_kept['count']
    )
    r = subprocess.run(
        [
            sys.executable,
            str(SCRIPTS.joinpath('studio.py')),
            'sounds',
            '--role',
            'pad',
            '--without',
            'decays',
            '--limit',
            '3',
            '--json',
        ],
        capture_output=True,
        text=True,
        encoding='utf-8',
        errors='replace',
    )
    assert (
        r.returncode == 0
        and json.loads(r.stdout)['count'] == shortlist.search('pad', limit=10**6, without=['decays'])['count']
    ), r.stderr[-300:]
    return {
        'pads': everything['count'],
        'without decays': shortlist.search('pad', limit=10**6, without=['decays'])['count'],
        'bright': bright['count'],
        'not read': len(unknown),
    }


def own_folder_and_sfz_build_banks(S):
    # `soundbank.py folder` builds one preset from a folder of one's own samples named by
    # a template (each pitch from {note}, checked; levels matched; the velocity range shared evenly by the dynamics,
    # given softest first), and `soundbank.py sfz` one from an SFZ instrument in the documented subset (a zone a
    # region, its levels and pitch as written; what lies outside the subset named in the receipt); each keeps the
    # licence stated in the bank and its receipt.
    work = S['work']
    import subprocess, sys
    import soundbank as sb
    from musiclib import loop, sf2, sfz

    src = work / 'own_src'
    (src / 'samples').mkdir(parents=True)
    t = np.arange(int(1.2 * 48000)) / 48000
    tone = lambda midi, a: (
        sum(np.sin(2 * np.pi * 440 * 2 ** ((midi - 69) / 12) * h * t) / h for h in range(1, 6))
        * np.exp(-t * 2)
        * np.minimum(1, t / 0.005)
        * a
    ).astype(np.float32)
    for name, midi in (('C4', 60), ('G4', 67)):
        for dyn, a in (('p', 0.08), ('f', 0.4)):
            sb.write_float_wav(src / 'samples' / f'pno_{name}_{dyn}.wav', np.stack([tone(midi, a)] * 2, 1), 48000)
    # a sample holding its own loop (smpl)
    loop.write_wav(src / 'samples' / 'held note.wav', np.stack([tone(64, 0.2)] * 2, 1), 24000, 48000)

    def run(*a):
        return subprocess.run(
            [sys.executable, str(SCRIPTS.joinpath('soundbank.py')), *map(str, a)],
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
        )

    lic = "CC0 (the check's own tones)"
    folder = lambda tag, *a: run(
        'folder',
        src / 'samples',
        '--template',
        'pno_{note}_{dyn}.wav',
        '--name',
        'Own Piano',
        '--program',
        0,
        '--license',
        lic,
        '--output',
        work / f'own_{tag}.sf2',
        '--receipt',
        work / f'own_{tag}.json',
        *a,
    )
    r = folder('one', '--dynamics', 'p,f')
    assert r.returncode == 0 and 'Keys with a sample: Bb3-A4.' in r.stdout and 'p 1-64, f 65-127' in r.stdout, r.stderr[
        -400:
    ]
    receipt = json.loads((work / 'own_one.json').read_text(encoding='utf-8'))
    bank = sf2.read(work / 'own_one.sf2')
    assert (
        receipt['license'] == lic
        and receipt['folder_spec']['presets'][0]['layers'][0]['velocity'] == {'p': [1, 64], 'f': [65, 127]}
        and lic.encode() in (work / 'own_one.sf2').read_bytes()
    )
    assert [(p['name'], p['bank'], p['program']) for p in bank['presets']] == [('Own Piano', 0, 0)] and len(
        {x['file'] for x in receipt['files'] if 'skipped' not in x and 'file' in x}
    ) == 4
    for tag, args, words in (
        ('two', (), 'softest first'),
        ('three', ('--dynamics', 'f'), 'the folder holds f, p'),
        ('four', ('--dynamics', 'p,f', '--keys', '70-60'), 'LOW-HIGH'),
        ('one', ('--dynamics', 'p,f'), 'Choose new output'),
    ):
        r = folder(tag, *args)
        assert r.returncode == 2 and words in r.stderr and 'Traceback' not in r.stderr, (tag, r.stderr[-300:])
    r = run(
        'folder',
        src / 'samples',
        '--template',
        'pno_{id}.wav',
        '--name',
        'X',
        '--program',
        0,
        '--license',
        lic,
        '--output',
        work / 'own_id.sf2',
        '--receipt',
        work / 'own_id.json',
    )
    assert r.returncode == 2 and '{note}' in r.stderr, r.stderr[-300:]
    r = folder('keys', '--dynamics', 'p,f', '--keys', '55-72')
    assert r.returncode == 0 and 'Keys with a sample: G3-C5.' in r.stdout, (r.stdout, r.stderr[-300:])
    # An SFZ: comments (each holding what would be an opcode), #define, #include, default_path, <global> and <group>
    # defaults (a later level wins), crossfades over keys and velocities (made splits: SF2 has no crossfade, and
    # layers left overlapping both sound), note names with sharps and flats, a sample's name with a space, SFZ 1's
    # spellings, tune, transpose, volume, offset and end (one file in two regions, each its own span), loop points
    # and modes (the file's own loop under an offset), the envelope, group and off_by; a <curve> and a cutoff,
    # outside the subset, named as not used.
    (src / 'more.sfz').write_text(
        '<group> lovel=49 hivel=127 xfin_lovel=49 xfin_hivel=80 group=1 off_by=2\n'
        '<region> sample=pno_C4_f.wav lokey=57 hikey=eb4 pitch_keycenter=60 offset=100 end=40000\n'
        '<region> sample=pno_G4_f.wav lokey=59 hikey=70 xfin_lokey=59 xfin_hikey=g#4 pitch_keycenter=55 transpose=12 cutoff=2000 group=2\n',
        encoding='utf-8',
    )
    (src / 'own.sfz').write_text(
        '// a test instrument: sample=nothing.wav\n/* two velocity groups,\n   lokey=0 for none */\n#define $SOFT 49\n<control> default_path=samples/\n'
        '<global> ampeg_release=0.3\n<group> lovel=1 hivel=80 xfout_lovel=$SOFT xfout_hivel=80\n'
        '<region> sample=pno_C4_p.wav lokey=a3 hikey=d#4 pitch_keycenter=c4 // hikey=99\n'
        '<region> sample=pno_G4_p.wav lokey=64 hikey=70 pitch_keycenter=67 tune=20 volume=-3 loopmode=loop_sustain loop_start=24000 loopend=47999 ampeg_release=0.5\n'
        '#include "more.sfz"\n<group> lovel=1 hivel=127 ampeg_release=0.2\n<region> sample=held note.wav key=e4 ampeg_sustain=50 ampeg_delay=0.05 offset=1000\n'
        '<region> sample=pno_C4_f.wav key=50 pitch_keycenter=60 end=20000\n'
        '<region> sample=pno_C4_f.wav key=50 trigger=release rt_decay=6\n<curve> curve_index=1\n'
        '<group> key=52 pitch_keycenter=60\n<region> sample=pno_C4_f.wav end=20000 amp_veltrack=90 lovel=64 hivel=125\n'
        '<region> sample=pno_C4_f.wav end=20000 lovel=126 amp_velcurve_126=.01\n',
        encoding='utf-8',
    )
    r = run(
        'sfz',
        src / 'own.sfz',
        '--name',
        'Own SFZ',
        '--program',
        0,
        '--license',
        lic,
        '--output',
        work / 'own_sfz.sf2',
        '--receipt',
        work / 'own_sfz.json',
    )
    assert r.returncode == 0 and 'cutoff (1)' in r.stdout and 'curve (1)' in r.stdout, (r.stdout, r.stderr[-400:])
    # the crossfades over velocities 49-80 and keys 59-68 as splits at their middles (64 | 65, 63 | 64), named
    assert all(
        f'{words}: each crossfade is a split at its middle' in r.stdout
        for words in (
            '1 region of keys 59-70 play keys 64-70',
            '2 regions of velocities 1-80 play velocities 1-64',
            '2 regions of velocities 49-127 play velocities 65-127',
        )
    ), r.stdout
    assert '1 region left out for starting as a key is released' in r.stdout and 'trigger (' not in r.stdout, r.stdout
    receipt = json.loads((work / 'own_sfz.json').read_text(encoding='utf-8'))
    bank = sf2.read(work / 'own_sfz.sf2')
    assert receipt['license'] == lic and receipt['sfz_not_used'] == {
        'headers': {'curve': 1},
        'opcodes': {'curve_index': 1, 'cutoff': 1, 'rt_decay': 1},
    }, receipt['sfz_not_used']
    zones, curves = [], []
    for pz in bank['presets'][0]['zones']:
        inst = bank['instruments'][pz['target']]
        top = inst['zones'][0]['gens'] if inst['zones'][0]['target'] is None else {}
        curves.append(sorted(m for m in inst['zones'][0]['mods'] if m[1] == 48) if top else [])
        zones += [
            {**top, **z['gens'], 'sample': bank['samples'][z['target']]}
            for z in inst['zones']
            if z['target'] is not None
        ]
    assert f'at program 0, {len(curves)} zones.' in r.stdout, r.stdout
    # the velocity curves are in the file: a region of 100 % has SF2's own, one of 90 % a shallower one, and a layer that
    # rises by 40 dB over its last velocity the deepest a file holds (a signed 16-bit amount: deeper ended in a
    # traceback); each of the kind its fit took, a straight one in the place of SF2's concave one
    fits = [
        (x.get('velocity_curve'), x['velocity_attenuation_cb']) for x in receipt['sfz_spec']['presets'][0]['layers'][6:]
    ]
    kind = lambda c, n: [(0x0102, 48, n, 0, 0), (0x0502, 48, 0, 0, 0)] if c else [(0x0502, 48, n, 0, 0)]
    assert curves[:6] == [[]] * 6 and curves[6:] == [kind(*fit) for fit in fits], (curves, fits)
    assert 0 < fits[0][1] < 960 and fits[1][1] == 32767 and {c for c, _ in fits} == {None, 'linear'}, fits
    # a stereo take: its left and right zones
    assert len(zones) == 16 and all(zones[k][17] == -zones[k + 1][17] == -500 for k in range(0, 16, 2)), len(zones)
    zones = zones[:12:2]
    got = [(z[43], z[44], z[58], z.get(52, 0), z.get(54, 0), z.get(57, 0)) for z in zones]
    assert got == [
        ((57, 63), (1, 64), 60, 0, 0, 0),
        ((64, 70), (1, 64), 67, 20, 3, 0),
        ((57, 63), (65, 127), 60, 0, 0, 1),
        ((64, 70), (65, 127), 43, 0, 0, 1),
        ((64, 64), (1, 127), 64, 0, 1, 0),
        ((50, 50), (1, 127), 60, 0, 0, 0),
    ], got
    # the global's release; a region's, a group's over it
    assert [z[38] for z in zones] == [sf2.timecents(s) for s in (0.3, 0.5, 0.3, 0.3, 0.2, 0.2)], [z[38] for z in zones]
    # a sustain of 50 %; a delay
    assert (
        zones[4][37] == round(10 * 20 * np.log10(2))
        and zones[4][33] == sf2.timecents(0.05)
        and all(33 not in z for z in zones[:4])
    ), zones[4]
    g = [
        x['requested_gain_db']
        for x in receipt['files']
        if x.get('file', '').endswith(('pno_C4_p.wav', 'pno_G4_p.wav')) and 'skipped' not in x
    ]
    assert len(g) == 2 and abs(g[1] - g[0] + 3) < 0.01, g  # volume=-3 as written, the levels not matched
    s = zones[2]['sample']
    assert s['end'] - s['start'] == 39901, (s['start'], s['end'])  # offset 100 to end 40000, both kept
    s = zones[5]['sample']
    assert s['end'] - s['start'] == 20001, (s['start'], s['end'])  # the same file to end 20000: a take of its own
    s = zones[1]['sample']
    assert s['loop'][1] - s['loop'][0] == 24000  # points
    # the file's own, less the offset
    s = zones[4]['sample']
    assert s['loop'][1] - s['loop'][0] == 24000 and s['loop'][0] - s['start'] == 23000, (s['start'], s['loop'])
    (src / 'bad.sfz').write_text('<region> sample=../outside.wav\n', encoding='utf-8')
    (work / 'outside.wav').write_bytes((src / 'samples' / 'held note.wav').read_bytes())
    (src / 'mode.sfz').write_text('<region> sample=samples/held note.wav loop_mode=loop_backward\n', encoding='utf-8')
    # the file's loop runs to 48000
    (src / 'short.sfz').write_text('<region> sample=samples/held note.wav end=30000\n', encoding='utf-8')
    (src / 'self.sfz').write_text('#include "self.sfz"\n', encoding='utf-8')
    for name, words in (
        ('bad.sfz', 'leads out of --root'),
        ('mode.sfz', 'loop_mode'),
        ('short.sfz', 'cuts into the recorded loop'),
        ('self.sfz', 'through #include'),
    ):
        r = run(
            'sfz',
            src / name,
            '--name',
            'X',
            '--program',
            0,
            '--license',
            lic,
            '--output',
            work / f'own_{name}.sf2',
            '--receipt',
            work / f'own_{name}.json',
        )
        assert r.returncode == 2 and words in r.stderr and 'Traceback' not in r.stderr, (name, r.stderr[-300:])
    # The rules of reading that were missing, each an SFZ the code before read otherwise
    # (sfz_spec in this process; nothing is built).
    cases = work / 'own_cases'
    for d in ('s', 'A', 'B', 'inc', 'dyn'):
        (cases / d).mkdir(parents=True)
    for d in ('s', 'A', 'B'):
        (cases / d / 'x.wav').write_bytes((src / 'samples' / 'pno_C4_p.wav').read_bytes())
    (cases / 'held.wav').write_bytes((src / 'samples' / 'held note.wav').read_bytes())  # its own loop, 24000-48000

    def spec(text):
        (cases / 'case.sfz').write_text(text, encoding='utf-8')
        return sb.sfz_spec(cases / 'case.sfz', cases, 'X', 0, lic)

    layers = lambda text: spec(text)[0]['presets'][0]['layers']
    # a header and an opcode with no space between
    L = layers('<region>key=64 sample=s/x.wav\n<region>sample=s/x.wav key=65')
    assert [(l['keys'], l['root']) for l in L] == [([64, 64], 64), ([65, 65], 65)], L
    # a /* inside a line comment starts nothing
    assert len(layers('// /*\n<region> sample=s/x.wav key=60\n// */\n')) == 1
    L = layers(
        '<group> lokey=50 hikey=70 pitch_keycenter=60\n<region> sample=s/x.wav key=64\n<region> sample=s/x.wav pitch_keycenter=62 key=64'
    )
    # key over what is inherited; its own header's pitch_keycenter over key
    assert [(l['keys'], l['root']) for l in L] == [([64, 64], 64), ([64, 64], 62)], L
    L = layers(
        '<control> default_path=A/\n<region> sample=x.wav\n<control> default_path=B/\n<region> sample=x.wav\n<control>\n<region> sample=s/x.wav'
    )
    # each default_path for the regions after it; a new <control> resets it
    assert [l['dir'] for l in L] == ['A', 'B', 's'], L
    (cases / 'inc' / 'a.sfz').write_text('#include "inc/b.sfz"\n', encoding='utf-8')
    (cases / 'inc' / 'b.sfz').write_text('<region> sample=s/x.wav key=61\n', encoding='utf-8')
    # an include in an include, named from the main file's folder
    assert [l['keys'] for l in layers('#include "inc/a.sfz"\n')] == [[61, 61]]
    L = layers('<region> sample=held.wav key=64 loop_start=200\n<region> sample=held.wav key=64 loop_end=39999')
    # each loop point the SFZ gives, over the file's own
    assert [l.get('loop_points') for l in L] == [[200, 48000], [24000, 40000]], L
    L = layers(
        '<region> sample=s/x.wav group=0 off_by=0\n<region> sample=s/x.wav group=01 off_by=1\n<region> sample=s/x.wav group=1\n'
        '<region> sample=s/x.wav off_by=7\n<region> sample=s/x.wav group=7\n<region> sample=s/x.wav'
    )
    # numbers, 0 none; a region of no group cut by 7 apart from group 0
    assert [l.get('exclusive_class') for l in L] == [None, 1, 1, 2, 2, None], L
    # a chain of 1,100 groups: one class
    L = layers(''.join(f'<region> sample=s/x.wav group={k} off_by={k + 1}\n' for k in range(1, 1101)))
    assert {l['exclusive_class'] for l in L} == {1}, {l['exclusive_class'] for l in L}
    L = layers(
        '<region> sample=s/x.wav xfin_lovel=64 xfin_hivel=64\n<region> sample=s/x.wav tune=.5 transpose=+1 volume=+3'
    )
    assert L[0]['velocity'] == {'default': [65, 127]} and (
        L[1]['tune_cents'],
        L[1]['root'],
        round(20 * np.log10(L[1]['gain']), 6),
    ) == (0.5, 59, 3.0), L
    # A region becomes a zone only where a key pressed on the instrument as it loads starts it: beside one that always
    # plays, each of these is kept, at the gain given, or left out for the reason named, and no opcode judged is among
    # those not used.  A controller stands at its set_ccN, else at 0 (volume 100, pan 64, expression 127).
    keyless, released, after, other = 'that no key starts', 'as a key is released', 'after another note', 'another key'
    turn, state = 'later turn of a round robin', 'stands elsewhere than as the instrument loads'
    for control, words, kept in (
        ('', 'end=-1', 'for playing nothing'),
        ('', 'sample=*Silence', 'for playing nothing'),
        ('', 'sample=*Sine', 'the player makes itself'),
        ('', 'key=-1', keyless),
        ('', 'lokey=-1 hikey=-1 on_locc64=64 on_hicc64=127', keyless),
        ('', 'on_locc64=64 on_hicc64=127', keyless),
        ('', 'start_locc64=0 start_hicc64=127', keyless),
        ('', 'on_locc64=-1 on_hicc64=-1', 1),  # the page's default: none
        ('', 'lokey=-1', 1),
        ('', 'trigger=release', released),
        ('', 'trigger=release_key', released),
        ('', 'trigger=legato', after),
        ('', 'sw_previous=60', after),
        ('', 'sw_previous=c4', after),
        ('', 'trigger=attack', 1),
        ('', 'trigger=first', 1),
        ('', 'sw_down=24', other),
        ('', 'sw_up=24', 1),
        ('', 'seq_length=3 seq_position=2', turn),
        ('', 'seq_length=3 seq_position=1', 1),
        ('', 'lorand=0.5 hirand=1', turn),
        ('', 'lorand=0 hirand=0.5', 1),
        ('', 'lorand=0 hirand=0', turn),  # up to hirand, not at it
        ('', 'lorand=-1 hirand=0.1', 1),
        ('', 'sw_down=-1 sw_previous=-1 sw_last=-1 sw_lolast=-1 sw_hilast=-1', 1),  # -1: none, as sfizz has it
        # however it is written, as sfizz reads it (one that 0.17 built was refused)
        ('', 'sw_up=-01 sw_down=-01 sw_previous=-001 sw_last=-01', 1),
        ('', 'key=-01', keyless),
        ('', 'lokey=-01', 1),
        ('', 'locc64=1', state),
        ('', 'hicc64=63', 1),
        ('set_cc64=127', 'locc64=64', 1),
        ('set_cc64=127', 'hicc64=63', state),
        # a number written with zeros before it is that number: read as another name, it was counted as used and not judged
        ('', 'locc064=1', state),
        ('', 'hicc004=63', 1),
        ('set_cc004=127', 'hicc04=63', state),
        ('set_cc01=32', 'xfin_locc001=0 xfin_hicc001=64 xf_cccurve=gain', 0.5),
        ('', 'locc9=1', state),
        ('', 'locc7=100 hicc7=100 locc10=64 hicc10=64 locc11=127', 1),
        ('', 'hicc7=99', state),
        ('', 'hicc10=63', state),
        ('', 'hicc11=126', state),
        ('', 'lobend=1', state),
        ('', 'hibend=-1', state),
        ('', 'lobend=0 hibend=0', 1),
        ('', 'lochanaft=1', state),
        ('', 'lopolyaft=1', state),
        ('', 'loprog=1 hiprog=5', state),
        ('', 'lochan=2', state),
        ('', 'lochan=1 hichan=1 hiprog=0 hichanaft=0 hipolyaft=0', 1),
        ('', 'lobpm=121', state),
        ('', 'lobpm=100 hibpm=120', state),  # up to hibpm, not at it
        ('', 'lobpm=120 hibpm=140', 1),
        ('', 'xfin_locc1=0 xfin_hicc1=127', state),
        ('', 'xfout_locc1=0 xfout_hicc1=127', 1),
        ('set_cc1=127', 'xfout_locc1=0 xfout_hicc1=127', state),
        ('set_cc1=32', 'xfin_locc1=0 xfin_hicc1=64', 0.5**0.5),  # equal power, the page's default
        ('set_cc1=32', 'xfin_locc1=0 xfin_hicc1=64 xf_cccurve=gain volume=-6', 0.5 * 10 ** (-6 / 20)),
        ('set_cc1=16', 'xfout_locc1=0 xfout_hicc1=64 xf_cccurve=gain', 0.75),
        ('set_cc1=16', 'xfin_locc1=0 xfin_hicc1=32 xfout_locc1=8 xfout_hicc1=24', 0.5),
    ):
        sp, left = spec(
            f'<control> {control}\n<region> sample=s/x.wav key=40\n<region> sample=s/x.wav key=60 {words}\n'
        )
        L, notes = sp['presets'][0]['layers'], left['approximated']
        if isinstance(kept, str):
            assert len(L) == 1 and [n for n in notes if n.startswith('1 region left out ') and kept in n], (words, left)
        else:
            assert len(L) == 2 and abs(L[1].get('gain', 1) - kept) < 1e-6 and not notes, (control, words, L, left)
        assert not left['not_used']['opcodes'], (words, left)
    # and it is that number before anything is inherited: the region's own bound stands, not its group's
    assert len(layers('<control> set_cc4=100\n<group> hicc004=63\n<region> sample=s/x.wav hicc4=127')) == 1
    # a controller past MIDI's, one that no region asks about and one set outside <control>, which sets nothing, are named
    # still; and a group's key=-1, however it is written, gives its regions no pitch centre
    left = spec('<control> set_cc7=90\n<region> sample=s/x.wav locc131=1')[1]
    assert left['not_used']['opcodes'] == {'set_cc7': 1, 'locc131': 1}, left
    # a region's opcode under a header that gives regions nothing changes none, and is named
    sp, left = spec('<control> volume=-30\n<effect> lokey=60\n<region> sample=s/x.wav')
    assert sp == spec('<region> sample=s/x.wav')[0] and left['not_used']['opcodes'] == {'volume': 1, 'lokey': 1}, (
        sp,
        left,
    )
    for none in ('-1', '-001'):
        sp, left = spec(
            '<global> set_cc64=127\n<region> sample=s/x.wav key=60 locc64=64\n'
            f'<group> key={none}\n<region> sample=s/x.wav lokey=61 hikey=62'
        )
        assert [(l['keys'], l['root']) for l in sp['presets'][0]['layers']] == [([61, 62], 60)], (none, sp)
        assert left['not_used']['opcodes'] == {'set_cc64': 1}, left

    # How loud each velocity plays: c of the level, (v/127)^2 or the straight line between the amplitudes amp_velcurve_N
    # names (0 at 0, 1 at 127), and amp_veltrack's part of it, 1 - track * (1 - c).  The curve built (SF2's concave one,
    # 40 dB for each 960 cB a decade of velocity, or a straight one, its depth from 127 to 0) and its gain come within
    # half a decibel of that in a layer, and within 1.5 dB over the whole range
    def built(l, v):
        """The level in dB the bank plays velocities `v` of a layer at."""
        curve = (127 - v) / 1270 if l.get('velocity_curve') == 'linear' else np.log10(127 / v) / 24
        return 20 * np.log10(l['gain']) - l['velocity_attenuation_cb'] * curve

    rises = (
        'velocity curves (amp_veltrack, amp_velcurve_N) of 1 region: within {:.1f} dB of them where built as a curve'
    )
    for words, low, high, points, track, within in (
        ('amp_veltrack=0', 1, 127, {}, 0, 0.001),
        ('amp_veltrack=73 lovel=57 hivel=64', 57, 64, {}, 0.73, 0.1),
        ('amp_veltrack=73 lovel=1 hivel=26', 1, 26, {}, 0.73, 0.2),
        ('amp_veltrack=90 lovel=32 hivel=63 volume=-3', 32, 63, {}, 0.9, 0.5),
        ('amp_veltrack=50', 1, 127, {}, 0.5, 1),
        ('amp_veltrack=73', 1, 127, {}, 0.73, 1.5),
        ('amp_velcurve_31=1 hivel=31', 1, 31, {0: 0, 31: 1}, 1, 0.01),
        ('amp_velcurve_63=1 lovel=32 hivel=63 amp_veltrack=100', 32, 63, {0: 0, 63: 1}, 1, 0.01),
        ('amp_velcurve_1=0.5', 1, 127, {0: 0, 1: 0.5, 127: 1}, 1, 1),
        (
            'amp_velcurve_0=.2 amp_velcurve_127=0.8 amp_veltrack=50 lovel=30 hivel=60',
            30,
            60,
            {0: 0.2, 127: 0.8},
            0.5,
            0.1,
        ),
        ('amp_velcurve_1=0 amp_veltrack=0', 1, 127, {}, 0, 0.001),
        ('amp_velcurve_031=1 hivel=31', 1, 31, {0: 0, 31: 1}, 1, 0.01),  # (31, with a zero before it)
        # levels far down count as they are: one velocity at -80 dB, and one such point under a loud layer
        ('amp_velcurve_64=0.0001 lovel=64 hivel=64', 64, 64, {64: 0.0001}, 1, 0.01),
        ('amp_velcurve_64=0.0001 amp_velcurve_65=1 lovel=64', 64, 127, {64: 0.0001, 65: 1, 127: 1}, 1, 81),
        # an accent layer, up from -20 dB over its last five velocities; and one that asks for more than a file holds
        ('lovel=123 amp_velcurve_123=.10', 123, 127, {0: 0, 123: 0.1, 127: 1}, 1, 3.1),
        ('lovel=126 amp_velcurve_126=.01', 126, 127, {0: 0, 126: 0.01, 127: 1}, 1, 7.2),
        # up and down again, the loudest note softer than the softest: a curve all the same
        ('amp_veltrack=73 amp_velcurve_90=.25 amp_velcurve_127=0', 1, 127, {0: 0, 90: 0.25, 127: 0}, 0.73, 3.3),
        # down and up again: one curve, and what it departs by where it falls is in what is said
        ('amp_velcurve_1=.3 amp_velcurve_64=.1', 1, 127, {0: 0, 1: 0.3, 64: 0.1, 127: 1}, 1, 9.7),
    ):
        sp, left = spec(f'<group> {words}\n<region> sample=s/x.wav')
        (l,) = sp['presets'][0]['layers']
        v = np.arange(low, high + 1.0)
        c = np.interp(v, list(points), list(points.values())) if points else (v / 127) ** 2
        depth = l['velocity_attenuation_cb']
        off = np.abs(built(l, v) + (3 if 'volume' in words else 0) - 20 * np.log10(1 - track * (1 - c))).max()
        assert 0 <= depth <= 32767 and off <= within and not left['not_used']['opcodes'], (words, l, off, left)
        said = [n for n in left['approximated'] if 'amp_vel' in n]
        assert said == ([rises.format(off)] if off >= 0.05 else []), (words, off, left)
    # one velocity far under the rest does not bend the curve where it is heard
    (l,) = layers('<region> sample=s/x.wav lovel=60 amp_velcurve_60=.000001 amp_velcurve_61=.5')
    v = np.arange(61, 128.0)
    off = np.abs(built(l, v) - 20 * np.log10(np.interp(v, [61, 127], [0.5, 1]))).max()
    assert off < 4, (l, off)
    # a point written in two ways at three levels: the one nearest the region stands
    assert layers(
        '<global> amp_velcurve_31=.2\n<group> amp_velcurve_031=.5\n<region> sample=s/x.wav hivel=31 amp_velcurve_31=1'
    ) == layers('<region> sample=s/x.wav hivel=31 amp_velcurve_31=1')
    # silence is silence: a velocity its curve leaves at 0 lies in no zone of the region, each run of velocities it sounds
    # at is a zone with a level and a curve of its own, and one silent at every velocity plays nothing
    for words, runs in (
        ('amp_velcurve_1=0', [[2, 127]]),
        ('amp_velcurve_120=0 lovel=120', [[121, 127]]),
        ('amp_velcurve_20=1 amp_velcurve_40=0 amp_velcurve_60=0', [[1, 39], [61, 127]]),
        ('amp_velcurve_1=1 amp_velcurve_64=0', [[1, 63], [65, 127]]),
        ('amp_velcurve_64=0', [[65, 127]]),  # (the curve is at 0 from velocity 0 on)
        ('amp_veltrack=-100', [[1, 126]]),
    ):
        sp, left = spec(f'<region> sample=s/x.wav key=60 {words}')
        L = sp['presets'][0]['layers']
        assert [l['velocity']['default'] for l in L] == runs and not left['not_used']['opcodes'], (words, L)
        assert not any('left out' in n for n in left['approximated']), (words, left)
    assert L[0]['velocity_attenuation_cb'] == 0, L
    # (each run as a region of its velocities alone is)
    soft, hard = 'amp_velcurve_1=1 amp_velcurve_40=1', 'amp_velcurve_81=.1'
    assert layers(f'<region> sample=s/x.wav {soft} amp_velcurve_41=0 amp_velcurve_80=0 {hard}') == [
        *layers(f'<region> sample=s/x.wav hivel=40 {soft}'),
        *layers(f'<region> sample=s/x.wav lovel=81 {hard}'),
    ]
    sp, left = spec('<region> sample=s/x.wav\n<region> sample=s/x.wav amp_velcurve_64=0 lovel=64 hivel=64 group=3')
    assert len(sp['presets'][0]['layers']) == 1 and any(
        n.startswith('1 region left out for playing nothing') for n in left['approximated']
    ), left
    # louder as the note is softer, which neither curve is: one level, the middle one, and said, with the most it departs
    # by; below 0 the track turns the curve over (at -100 the loudest note is silent)
    louder = "1 region louder as the note is softer (amp_veltrack below 0, amp_velcurve_N): played at one level there, within {:.1f} dB of the SFZ's"
    v = np.arange(1, 41.0)
    for words, asked in (
        ('amp_veltrack=-100', 1 - (v / 127) ** 2),
        ('amp_veltrack=-50', (1 - (v / 127) ** 2) / 2),
        ('amp_velcurve_1=1 amp_velcurve_40=0.5', 1 - (v - 1) / 78),
    ):
        sp, left = spec(f'<region> sample=s/x.wav hivel=40 {words}')
        (l,) = sp['presets'][0]['layers']
        asked = 20 * np.log10(asked)
        said = [louder.format(np.abs(asked - asked.mean()).max())]
        assert l['velocity_attenuation_cb'] == 0 and left['approximated'] == said, (words, l, left)
        assert abs(20 * np.log10(l['gain']) - asked.mean()) < 0.01, (words, l)
    # a region that falls over its soft notes and rises over the rest is said of both, each with what it departs by (the
    # first line alone said 3.7 dB of one whose soft notes were 31.5 dB off)
    sp, left = spec('<region> sample=s/x.wav amp_velcurve_1=1 amp_velcurve_63=.01 amp_velcurve_64=0 amp_velcurve_65=.1')
    off = []
    for l, x, y in zip(sp['presets'][0]['layers'], ([1, 63], [65, 127]), ([1, 0.01], [0.1, 1])):
        v = np.arange(x[0], x[1] + 1.0)
        off.append(np.abs(built(l, v) - 20 * np.log10(np.interp(v, x, y))).max())
    assert left['approximated'] == [rises.format(off[1]), louder.format(off[0])] and off[1] < 4 < 30 < off[0], (
        off,
        left,
    )
    # a steep curve far down does not push the whole preset's level under it: its gain is held to 30 dB, and what it
    # departs by is said
    sp, left = spec('<region> sample=s/x.wav lovel=20 hivel=24 amp_velcurve_19=0.001 amp_velcurve_24=1')
    assert sp['presets'][0]['layers'][0]['gain'] < 10 ** (30.1 / 20), sp
    assert any(' dB of them where built as a curve' in n for n in left['approximated']), left
    # at 100 % SF2's own curve is SFZ's; a velocity MIDI does not have is named as not used; and a take is stored as loud
    # as 16 bits hold, so a soft layer's level going down does not raise the floor under its notes
    sp, left = spec('<region> sample=s/x.wav amp_veltrack=100 amp_velcurve_128=1')
    (l,) = sp['presets'][0]['layers']
    assert 'velocity_attenuation_cb' not in l and 'gain' not in l and l['full_scale'] is True, l
    assert left['not_used']['opcodes'] == {'amp_velcurve_128': 1}, left
    # Key switches: the articulation sw_default loads with (the last one named), or, where none is named, the lowest
    # whose regions a key starts, which is said.
    takes = ''.join(f'<region> sample=s/x.wav key={k} sw_last={k - 36}\n' for k in (60, 61, 62))
    for head, more, keys, words in (
        ('sw_default=25', '', [61], '2 regions left out for waiting for another key switch'),
        ('sw_default=25', '<group> sw_default=26\n<region> sample=s/x.wav key=63\n', [62, 63], '2 regions left out'),
        ('', '', [60], 'no sw_default: the articulation of key switch 24, the lowest'),
        ('', '<region> sample=s/x.wav key=59 sw_last=23 trigger=release\n', [60], 'key switch 24, the lowest'),
        ('', '<region> sample=s/x.wav key=59 sw_last=23 end=-1\n', [60], 'key switch 24, the lowest'),
        ('', '<region> sample=s/x.wav key=59 sw_last=23 amp_velcurve_127=0\n', [60], 'key switch 24, the lowest'),
        ('sw_default=c1', '<region> sample=s/x.wav key=59 sw_lolast=23 sw_hilast=24\n', [60, 59], '2 regions left out'),
        ('sw_default=26', '<region> sample=s/x.wav key=59 sw_lolast=23 sw_hilast=25\n', [62], '3 regions left out'),
        # a range beside a single switch: the range alone decides
        (
            'sw_default=24',
            '<region> sample=s/x.wav key=59 sw_last=26 sw_lolast=23 sw_hilast=24\n',
            [60, 59],
            '2 regions',
        ),
        ('sw_default=26', '<region> sample=s/x.wav key=59 sw_last=26 sw_lolast=23 sw_hilast=24\n', [62], '3 regions'),
    ):
        sp, left = spec(f'<global> sw_lokey=23 sw_hikey=26 {head}\n{takes}{more}')
        got = [l['keys'][0] for l in sp['presets'][0]['layers']]
        assert got == keys and any(words in n for n in left['approximated']), (head, more, got, left)
        assert not left['not_used']['opcodes'], left
    sp, left = spec('<region> sample=s/x.wav end=-1 group=3\n<region> sample=s/x.wav off_by=3')
    # a region that does not play, left out and said
    assert len(sp['presets'][0]['layers']) == 1 and any('end=-1' in n for n in left['approximated']), left
    # and the region it cut gets no exclusive class, nor one whose off_by names a group no region plays in: a class
    # of its own made its notes cut each other, a chord lost its first notes
    assert 'exclusive_class' not in sp['presets'][0]['layers'][0], sp['presets'][0]['layers'][0]
    assert 'exclusive_class' not in layers('<region> sample=s/x.wav lokey=60 hikey=72 off_by=99')[0]
    import os

    outside = work / 'own_outside'
    outside.mkdir()
    (outside / 'x.wav').write_bytes(b'')
    (outside / 'y.sfz').write_text('<region> sample=s/x.wav\n', encoding='utf-8')
    junction = (
        subprocess.run(['cmd', '/c', 'mklink', '/J', str(cases / 'j'), str(outside)], capture_output=True).returncode
        == 0
        if os.name == 'nt'
        else (os.symlink(outside, cases / 'j', target_is_directory=True) or True)
    )
    assert junction
    # 519 bytes to 4 MB
    doubling = '#define $n01 x\n' + ''.join(f'#define $n{k:02d} $n{k - 1:02d}$n{k - 1:02d}\n' for k in range(2, 24))
    doubling += '<region> sample=$n23'
    for text, words in (
        ('<region> sample=s/x.wav volume=100000', 'outside -144.6 to 24'),
        ('<region> sample=s/x.wav tune=' + '9' * 400, 'is outside'),
        ('<region> sample=s/x.wav xfin_lovel=80 xfin_hivel=40', 'xfin_hivel below xfin_lovel'),
        ('<region> sample=s/x.wav xfin_lovel=200', 'outside 0 to 127'),
        ('<region> sample=s/x.wav trigger=release', 'holds no region that plays as a key is pressed; 1 region left'),
        ('<region> sample=s/x.wav trigger=on', "trigger='on' is none of attack, first, legato"),
        ('<region> sample=s/x.wav locc64=on', "locc64='on' is no number"),
        ('<region> sample=s/x.wav seq_length=three', "seq_length='three' is no number"),
        ('<region> sample=s/x.wav hirand=all', "hirand='all' is no number"),
        ('<region> sample=s/x.wav sw_up=up', "'up' is no key"),
        ('<region> sample=s/x.wav sw_previous=up', "'up' is no key"),
        ('<region> sample=s/x.wav sw_previous=999', "key '999' is outside 0-127"),
        ('<region> sample=s/x.wav sw_up=-10', "key '-10' is outside 0-127"),
        ('<region> sample=s/x.wav xf_cccurve=linear', "xf_cccurve='linear' is none of gain, power"),
        ('<region> sample=s/x.wav amp_veltrack=101', "amp_veltrack='101' is outside -100 to 100"),
        ('<region> sample=s/x.wav amp_velcurve_64=2', "amp_velcurve_64='2' is outside 0 to 1"),
        ('#include "../case.sfz"\n', 'leads out of --root'),
        ('<region> sample=../x.wav', 'leads out of --root'),
        ('#include "j/y.sfz"\n', 'is a link or a junction'),
        ('<region> sample=j/x.wav', 'is a link or a junction'),
        (doubling, 'once its #define names are replaced'),
    ):
        try:
            spec(text)
            raise AssertionError(f'taken: {text[:80]!r}')
        except ValueError as e:
            assert words in str(e), (words, str(e)[:300])
    for k in range(128):
        (cases / 'dyn' / f'n_C4_d{k}.wav').write_bytes(b'')  # names only: folder_spec reads none
    try:
        sb.folder_spec(cases / 'dyn', 'n_{note}_{dyn}.wav', 'X', 0, lic, [f'd{k}' for k in range(128)])
        raise AssertionError('128 dynamics taken')
    except ValueError as e:
        assert '127 velocities' in str(e), str(e)
    # a layer's numbers, checked before any reading (no OverflowError)
    for field, value in (
        ('span', [0.5, 5]),
        ('span', [0]),
        ('span', [True, 5]),
        ('tune_cents', '20'),
        ('tune_cents', 10**400),
        ('onset_db', 10**400),
        ('loop', 'points'),
        ('loop_points', ['a', 5]),
    ):
        try:
            sb.naming({'presets': [{'name': 'p', 'layers': [{'template': 'x.wav', 'root': 60, field: value}]}]})
            raise AssertionError(f'{field}={value!r} taken')
        except ValueError as e:
            assert f'`{field}`' in str(e) or 'loop_points' in str(e), str(e)
    sb.naming(
        {
            'presets': [
                {
                    'name': 'p',
                    'layers': [
                        {
                            'dir': '.',
                            'template': 'x.wav',
                            'root': 60,
                            'loop': 'points',
                            'loop_points': [0, None],  # null: to the end kept
                            'dynamics': ['default'],
                            'keys': 'auto',
                            'velocity': {'default': [1, 127]},
                        }
                    ],
                }
            ]
        }
    )
    # More cases: a main file below the root, and one reached through a junction; key after
    # bounds in its own header; a loop with no loop_end on a sample with none of its own (to the sample's end), and
    # points with no loop_mode on such a sample (unlooped, said); text grown past the bound by the lines after a
    # replaced one; silent samples alone; 127 dynamics taken where 128 are not.
    (cases / 'prog').mkdir()
    (cases / 'prog' / 'main.sfz').write_text('<region> sample=../s/x.wav key=60\n', encoding='utf-8')
    assert [
        l['dir'] for l in sb.sfz_spec(cases / 'prog' / 'main.sfz', cases, 'X', 0, lic)[0]['presets'][0]['layers']
    ] == ['s']
    (outside / 'main.sfz').write_text('<region> sample=x.wav\n', encoding='utf-8')
    try:
        sb.sfz_spec(cases / 'j' / 'main.sfz', cases, 'X', 0, lic)
        raise AssertionError('a main file through a junction taken')
    except ValueError as e:
        assert 'is a link or a junction' in str(e), str(e)

    # a root named through a junction (an alias) is the root, resolved once; a junction between
    # it and the main file is refused through the command as through sfz_spec (both resolved the root first, and a main
    # file named through the alias passed unchecked); one named through the alias with none on the way is taken, and
    # one named from neither spelling of the root is refused
    def dir_link(at, to):
        return (
            subprocess.run(['cmd', '/c', 'mklink', '/J', str(at), str(to)], capture_output=True).returncode == 0
            if os.name == 'nt'
            else (os.symlink(to, at, target_is_directory=True) or True)
        )

    aka, aka2 = work / 'own_alias', work / 'own_alias2'
    assert dir_link(aka, cases) and dir_link(aka2, cases) and dir_link(cases / 'jp', cases / 'prog')
    try:
        sb.sfz_spec(aka / 'jp' / 'main.sfz', aka, 'X', 0, lic)
        raise AssertionError('a main file through a junction behind an aliased root taken')
    except ValueError as e:
        assert 'jp is a link or a junction' in str(e), str(e)
    r = run(
        'sfz',
        aka / 'jp' / 'main.sfz',
        '--root',
        aka,
        '--name',
        'X',
        '--program',
        0,
        '--license',
        lic,
        '--output',
        work / 'own_alias_jp.sf2',
        '--receipt',
        work / 'own_alias_jp.json',
    )
    assert (
        r.returncode == 2 and 'jp is a link or a junction' in r.stderr and not (work / 'own_alias_jp.sf2').exists()
    ), r.stderr[-300:]
    # through the alias, or by the root's own path, none on the way
    for named in (aka / 'prog' / 'main.sfz', cases / 'prog' / 'main.sfz'):
        assert [l['dir'] for l in sb.sfz_spec(named, aka, 'X', 0, lic)[0]['presets'][0]['layers']] == ['s'], named
    try:
        sb.sfz_spec(aka2 / 'prog' / 'main.sfz', aka, 'X', 0, lic)
        raise AssertionError('a main file named from neither spelling of the root taken')
    except ValueError as e:
        assert 'name the .sfz file by a path inside the root' in str(e), str(e)
    # a sample and an include named in another case than their files (SFZ files made where case does not count) are
    # taken by the names their folders list, on every system (Windows and macOS found the file, and the build then
    # matched none)
    L = layers('<region> sample=S/X.WAV key=60\n#include "INC/B.SFZ"\n')
    assert [(l['dir'], l['template']) for l in L] == [('s', 'x.wav'), ('s', 'x.wav')], L
    sb.build(spec('<region> sample=S/X.WAV key=60')[0], cases, work / 'own_case.sf2')
    L = layers('<region> sample=s/x.wav lokey=50 hikey=70 key=64')
    assert (L[0]['keys'], L[0]['root']) == ([64, 64], 64), L
    # <master>, ARIA's level between <global> and <group> (the legato tutorial's programs set their mono there): over
    # the global, under the group, a new one starting afresh
    L = layers(
        '<global> ampeg_release=0.3\n<master> group=1 off_by=1 ampeg_attack=0.1\n<group> ampeg_attack=0.2\n<region> sample=s/x.wav key=60\n'
        '<region> sample=s/x.wav key=61\n<master>\n<region> sample=s/x.wav key=62'
    )
    assert [(l.get('exclusive_class'), l['envelope']) for l in L] == [
        (1, {'attack': 0.2, 'release': 0.3}),
        (1, {'attack': 0.2, 'release': 0.3}),
        (None, {'release': 0.3}),
    ], L
    sp, left = spec(
        '<region> sample=s/x.wav loop_mode=loop_continuous\n<region> sample=s/x.wav loop_start=10 loop_end=99'
    )
    L = sp['presets'][0]['layers']
    assert (
        L[0].get('loop_points') == [0, None]
        and 'loop' not in L[1]
        and [
            '1 region with loop_start or loop_end, no loop_mode and no loop in the sample: played unlooped, as SFZ has it'
        ]
        == left['approximated']
    ), (L, left)
    # one line for every region of a drum kit
    left = spec('<global> loop_mode=one_shot\n' + '<region> sample=s/x.wav\n' * 40)[1]
    assert [n.partition(':')[0] for n in left['approximated']] == ['40 regions with loop_mode=one_shot'], left
    sb.build(
        spec('<region> sample=s/x.wav key=60 loop_mode=loop_continuous loop_start=4800')[0],
        cases,
        work / 'own_to_end.sf2',
    )
    from musiclib import wavfile

    s = sf2.read(work / 'own_to_end.sf2')['samples'][0]
    frames = wavfile.info(cases / 's' / 'x.wav')['frames']
    # built: the loop runs to the take's last frame
    assert s['loop'][0] - s['start'] == 4800 and s['loop'][1] - s['start'] == frames, (s, frames)
    grow = (
        '#define $W '
        + 'w' * 1_500_000
        + '\n<region> sample=s/$W.wav\n<region> sample=s/$W.wav\n<region> sample=s/'
        + 'y' * 1_100_000
        + '.wav\n'
    )
    try:
        spec(grow)
        raise AssertionError('text grown past the bound by the line after taken')
    except ValueError as e:
        assert 'once its #define names are replaced' in str(e), str(e)
    sb.write_float_wav(cases / 's' / 'silent.wav', np.zeros((4800, 2), np.float32), 48000)
    try:
        sb.build(spec('<region> sample=s/silent.wav key=60')[0], cases, work / 'own_silent.sf2')
        raise AssertionError('silent samples alone built')
    except ValueError as e:
        assert 'samples are silent' in str(e), str(e)
    (cases / 'dyn127').mkdir()
    for k in range(127):
        (cases / 'dyn127' / f'n_C4_d{k}.wav').write_bytes(b'')
    wide = sb.folder_spec(cases / 'dyn127', 'n_{note}_{dyn}.wav', 'X', 0, lic, [f'd{k}' for k in range(127)])[
        'presets'
    ][0]['layers'][0]['velocity']
    assert len(wide) == 127 and wide['d0'] == [1, 1] and wide['d126'] == [127, 127], wide
    # A byte order mark before a first-line #include (an editor's UTF-8) and an #include named by
    # a #define are read: the included regions were left out, or looked for under "$part"
    (cases / 'case.sfz').write_bytes(b'\xef\xbb\xbf#include "inc/b.sfz"\n<region> sample=s/x.wav key=62\n')
    assert [l['keys'] for l in sb.sfz_spec(cases / 'case.sfz', cases, 'X', 0, lic)[0]['presets'][0]['layers']] == [
        [61, 61],
        [62, 62],
    ]
    assert [l['keys'] for l in layers('#define $part inc/b.sfz\n#include "$part"\n')] == [[61, 61]]
    # an #include or a #define stands wherever on a line sfizz 1.2.3 takes one, and what follows it is read (each tried
    # there on 2026-12-27): after a header, an opcode or another of them it was passed over, and its regions left out
    own = '<region> sample=s/x.wav key=62'
    (cases / 'inc two').mkdir()
    (cases / 'inc two' / 'c.sfz').write_bytes((cases / 'inc' / 'b.sfz').read_bytes())
    for text in (
        f'{own}\n<group> #include "inc/b.sfz"\n',
        f'{own}\n<group>#include"inc/b.sfz"\n',
        f'{own}\n<group> volume=-1 #include "inc/b.sfz"\n',
        f'{own} #include "inc/b.sfz"\n',
        f'#include "inc/b.sfz" {own}\n',
        f'#define $part inc/b.sfz #include "$part"\n{own}\n',
        f'{own}\n<control> #define $part inc/b.sfz\n<group> #include "$part"\n',
        f'{own}\n<group> #define $part inc/b.sfz #include "$part"\n',
        f'<global> volume=-1 #define $part inc/b.sfz\n{own}\n#include "$part"\n',
        f'#define $dir inc #define $part b.sfz\n{own}\n#include "$dir/$part"\n',
        f'#define $part inc/b.sfz <group> volume=-1\n{own}\n#include "$part"\n',
        f'<control> #define $far 61\n{own}\n<region> sample=s/x.wav key=$far\n',
        # a name within another's value
        f'#define $folder inc\n#define $part $folder/b.sfz\n{own}\n<group> #include "$part"\n',
        f'#define $folder 61\n#define $part $folder\n{own}\n<region> sample=s/x.wav key=$part\n',
        # of two names that begin alike the shorter, also where another's value brings them ($d, then c)
        f'#define $d in\n#define $dc out\n{own}\n#include "$dc/b.sfz"\n',
        f'#define $d in\n#define $dc out\n#define $part $dc/b.sfz\n{own}\n#include "$part"\n',
        f'#define $k1 99\n#define $k 6\n{own}\n<region> sample=s/x.wav key=$k1\n',
        f'#define $k 6\n#define $k1 99\n#define $n $k\n{own}\n<region> sample=s/x.wav key=$n1\n',
        # a value is one word, and what follows it on the line is read on
        f'#define $part inc/b.sfz volume=-6\n{own}\n#include "$part"\n',
        f'#define $dir inc pan=10\n#define $part $dir/b.sfz volume=-6\n{own}\n<group> #include "$part"\n',
        f'#define $dir inc two\n{own}\n#include "$dir/b.sfz"\n',
        f'#define $none\n#define$part inc/b\n{own}\n#include "$part$none.sfz"\n',
    ):
        assert sorted(l['keys'] for l in layers(text)) == [[61, 61], [62, 62]], text
    assert [l['keys'] for l in layers('#include "inc/b.sfz" #include "inc/b.sfz"\n')] == [[61, 61]] * 2
    said = lambda text: (cases / 'case.sfz').write_text(text, encoding='utf-8') and sfz.read(cases / 'case.sfz', cases)
    for between in (' ', '\n'):
        assert said(f'<global>{between}#define $x 3 volume=-6\n{own}\n')['regions'][0]['volume'] == '-6', between
    # an opcode after a #define stands where it is written, and can use the name (the whole line was the name's value)
    use = said(
        f'<group>\n#define $base 61 pitch_keycenter=$base\n<region> sample=s/x.wav lokey=$base hikey=62\n{own}\n'
    )
    assert [(r['lokey'], r['pitch_keycenter'], r.get('volume')) for r in use['regions']] == [
        ('61', '61', None),
        ('62', '62', None),
    ], use
    after = said('#include "inc/b.sfz" #define $far 62 volume=-6\n<region> sample=s/x.wav key=$far\n')['regions']
    assert [(r['lokey'], r.get('volume')) for r in after] == [('61', '-6'), ('62', None)], after
    two = said(f'<group>\n#define $near 1 #define $far 61 volume=-6\n<region> sample=s/x.wav key=$far\n{own}\n')
    assert [(r['lokey'], r.get('volume')) for r in two['regions']] == [('61', '-6'), ('62', '-6')], two
    # as many files as an instrument brings in (a piano of 60 was refused), as deep as sfizz goes, and no deeper
    assert len(layers('#include "inc/b.sfz"\n' * 60)) == 60
    for deep, last in ((31, own), (32, own)):
        for k in range(1, deep + 1):
            (cases / 'inc' / f'd{k}.sfz').write_text(
                f'#include "inc/d{k + 1}.sfz"\n' if k < deep else last, encoding='utf-8'
            )
        if deep == 31:
            assert [l['keys'] for l in layers('#include "inc/d1.sfz"\n')] == [[62, 62]]
    S['rejects_with'](ValueError, lambda: layers('#include "inc/d1.sfz"\n'))
    most, sfz.MAX_INCLUDES = sfz.MAX_INCLUDES, 5
    try:
        assert len(layers('#include "inc/b.sfz"\n' * 4)) == 4
        S['rejects_with'](ValueError, lambda: layers('#include "inc/b.sfz"\n' * 5))
    finally:
        sfz.MAX_INCLUDES = most
    # whether an instrument asks sfizz to read its samples whole: the last word of its <control> headers
    for text, whole in (
        ('', False),
        ('<control> hint_ram_based=1\n', True),
        ('<control> hint_ram_based=on\n', True),
        ('<control> hint_ram_based=1\n<control> hint_ram_based=0\n', False),
        ('<global> hint_ram_based=1\n', False),
        # sfizz passes over the whole line a byte order mark stands in: then it is not sure (tried there, 2026-12-27)
        ('\ufeff<control> hint_ram_based=1\n', None),
        ('\ufeff<control>\nhint_ram_based=1\n', None),
        ('<control> hint_ram_based=1\n#include "inc/marked.sfz"\n', None),
        ('\ufeff// no word of it\n', False),
    ):
        (cases / 'inc' / 'marked.sfz').write_text('\ufeff<control> hint_ram_based=0\n', encoding='utf-8')
        assert said(text + own)['read_whole'] is whole, text
    # an #include's name grown by #define names that double at each step is refused before it grows (1 KB made a
    # name of 4 MB, and more steps grew it without end)
    chain = '#define $n01 x\n' + ''.join(f'#define $n{k + 1:02d} $n{k:02d}$n{k:02d}\n' for k in range(1, 23))
    chain += '#include "$n23"\n'
    try:
        layers(chain)
        raise AssertionError('an #include name grown past any path taken')
    except ValueError as e:
        assert 'grows past' in str(e), str(e)
    # a name that names itself, by itself or through another, stops (sfizz 1.2.3 goes round for ever)
    for ring in ('#define $a x$a\n', '#define $a $b\n#define $b $a\n'):
        for use in ('#include "$a"\n', '<region> sample=s/x.wav key=$a\n'):
            try:
                layers(ring + use)
                raise AssertionError(f'a #define that names itself taken: {ring + use}')
            except ValueError as e:
                assert 'one that names itself' in str(e), str(e)
    # a sample kept from its first frame with a second of silence before its tone builds: it was measured over that
    # second and refused as silent
    late = np.concatenate(
        [
            np.zeros((48000, 2), np.float32),
            np.stack([(np.sin(2 * np.pi * 261.63 * np.arange(24000) / 48000) * 0.3).astype(np.float32)] * 2, 1),
        ]
    )
    sb.write_float_wav(cases / 's' / 'late.wav', late, 48000)
    sb.build(spec('<region> sample=s/late.wav key=60')[0], cases, work / 'own_late.sf2')
    # a take quieter than -80 dBFS throughout is measured from its first sound: it measured 0, so an SFZ of it alone
    # was refused as silent and, beside a louder take in a layer that matches its notes, the match divided by 0; a
    # take of no sound beside sounding ones is refused by its name
    tone = lambda amp: np.stack(
        [(np.sin(2 * np.pi * 261.63 * np.arange(48000) / 48000) * amp).astype(np.float32)] * 2, 1
    )
    sb.write_float_wav(cases / 's' / 'quiet.wav', tone(0.00005), 48000)
    sb.build(spec('<region> sample=s/quiet.wav key=60')[0], cases, work / 'own_quiet.sf2')
    pair = work / 'own_pair'
    pair.mkdir()
    sb.write_float_wav(pair / 'n_C4.wav', tone(0.00005), 48000)
    sb.write_float_wav(pair / 'n_D4.wav', tone(0.3), 48000)
    two = {
        'name': 'Pair',
        'presets': [
            {
                'name': 'Pair',
                'program': 0,
                'layers': [
                    {
                        'dir': '.',
                        'template': 'n_{note}.wav',
                        'dynamics': ['default'],
                        'keys': 'auto',
                        'velocity': {'default': [1, 127]},
                        'onset_db': None,
                        'pitch_check': False,
                    }
                ],
            }
        ],
    }
    sb.build(two, pair, work / 'own_pair.sf2')
    sb.write_float_wav(pair / 'n_C4.wav', np.zeros((48000, 2), np.float32), 48000)
    try:
        sb.build(two, pair, work / 'own_pair_silent.sf2')
        raise AssertionError('a silent take beside a sounding one built')
    except ValueError as e:
        assert 'n_C4.wav is silent' in str(e), str(e)
    # and in a layer of two dynamics whose soft take is silent, before "across" or layer_levels_db divides by that
    # dynamic's median (each a division by 0 before the first fix's check)
    dyn = work / 'own_dyn'
    dyn.mkdir()
    sb.write_float_wav(dyn / 'n_C4_pp.wav', np.zeros((48000, 2), np.float32), 48000)
    sb.write_float_wav(dyn / 'n_C4_ff.wav', tone(0.3), 48000)
    two_dyn = {
        'dir': '.',
        'template': 'n_{note}_{dyn}.wav',
        'dynamics': ['pp', 'ff'],
        'keys': 'auto',
        'velocity': {'pp': [1, 63], 'ff': [64, 127]},
        'onset_db': None,
        'pitch_check': False,
    }
    for extra in (
        {'match_notes': 'across'},
        {'layer_levels_db': {'pp': -6}},
        {'match_notes': False, 'layer_levels_db': {'pp': -6}},
    ):
        try:
            sb.build(
                {'name': 'Dyn', 'presets': [{'name': 'Dyn', 'program': 0, 'layers': [{**two_dyn, **extra}]}]},
                dyn,
                work / 'own_dyn.sf2',
            )
            raise AssertionError(f'a silent dynamic built with {extra}')
        except ValueError as e:
            assert 'n_C4_pp.wav is silent' in str(e), (extra, str(e))
    # where nothing divides by it, a silent take is kept as before: no match, and a shape of the sounding dynamic
    # only (the guard refused it too)
    sb.build(
        {
            'name': 'Dyn',
            'presets': [
                {
                    'name': 'Dyn',
                    'program': 0,
                    'layers': [{**two_dyn, 'match_notes': False, 'layer_levels_db': {'ff': 0}}],
                }
            ],
        },
        dyn,
        work / 'own_dyn_kept.sf2',
    )
    # a take whose name gives a key outside MIDI 0-127 is refused by name (Cb-1 stopped the writer with a traceback,
    # B9 built a bank of no sample); a preset name the bank cannot hold is refused; a licence beyond Latin-1 is kept
    # in the receipt as given and in the bank's copyright field as its escapes, and the printout says which
    odd = work / 'own_odd'
    odd.mkdir()
    for note_name in ('Cb-1', 'B9'):
        (odd / f'p_{note_name}.wav').write_bytes((src / 'samples' / 'pno_C4_p.wav').read_bytes())
        r = run(
            'folder',
            odd,
            '--template',
            'p_{note}.wav',
            '--name',
            'Odd',
            '--program',
            0,
            '--license',
            lic,
            '--output',
            work / f'own_odd_{note_name}.sf2',
            '--receipt',
            work / f'own_odd_{note_name}.json',
        )
        assert (
            r.returncode == 2
            and 'outside 0-127' in r.stderr
            and 'Traceback' not in r.stderr
            and not (work / f'own_odd_{note_name}.sf2').exists()
        ), (note_name, r.stderr[-300:])
        (odd / f'p_{note_name}.wav').rename(odd / f'p_{note_name}.wav.off')
    for bad_name in ('A preset name too long', '鋼琴'):
        r = folder('badname', '--dynamics', 'p,f', '--name', bad_name)
        assert r.returncode == 2 and '19 Latin-1' in r.stderr and not (work / 'own_badname.sf2').exists(), (
            bad_name,
            r.stderr[-300:],
        )
    wide_lic = '錄音授權, CC0'
    r = run(
        'sfz',
        src / 'own.sfz',
        '--name',
        'Own SFZ',
        '--program',
        0,
        '--license',
        wide_lic,
        '--output',
        work / 'own_wide.sf2',
        '--receipt',
        work / 'own_wide.json',
    )
    assert (
        r.returncode == 0 and json.loads((work / 'own_wide.json').read_text(encoding='utf-8'))['license'] == wide_lic
    ), r.stderr[-300:]
    assert (
        b'\\u9304\\u97f3\\u6388\\u6b0a, CC0\0' in (work / 'own_wide.sf2').read_bytes()
        and 'keeps it as \\u9304' in r.stdout
    ), r.stdout[-400:]
    # a take too short to read its pitch is moved by the octave its layer's measured takes agree on, and a key that
    # leaves MIDI 0-127 that way is refused by its name: +12 wrote a root of 139 into the bank and built, -12 stopped
    # the writer with struct.error
    sine = lambda hz, n: np.stack([(np.sin(2 * np.pi * hz * np.arange(n) / 48000) * 0.3).astype(np.float32)] * 2, 1)
    for tag, takes, short in (
        ('up', (('C4', 523.25), ('E4', 659.26)), 'G9'),
        ('down', (('C5', 261.63), ('E5', 329.63)), 'C-1'),
    ):
        oct_dir = work / f'own_oct_{tag}'
        oct_dir.mkdir()
        for note_name, hz in takes:
            sb.write_float_wav(oct_dir / f'n_{note_name}.wav', sine(hz, 48000), 48000)
        sb.write_float_wav(oct_dir / f'n_{short}.wav', sine(1000, 4800), 48000)
        octave = {
            'name': 'Oct',
            'presets': [
                {
                    'name': 'Oct',
                    'program': 0,
                    'layers': [
                        {
                            'dir': '.',
                            'template': 'n_{note}.wav',
                            'dynamics': ['default'],
                            'keys': 'auto',
                            'velocity': {'default': [1, 127]},
                            'onset_db': None,
                        }
                    ],
                }
            ],
        }
        try:
            sb.build(octave, oct_dir, work / f'own_oct_{tag}.sf2')
            raise AssertionError(f'a key moved past MIDI 0-127 by the octave fix built ({tag})')
        except ValueError as e:
            assert f'n_{short}.wav' in str(e) and 'outside 0-127' in str(e), (tag, str(e))
        assert not (work / f'own_oct_{tag}.sf2').exists(), tag
    # a layer's keys, dynamics and velocities, and a preset's layers, are checked before any recording is read: keys or
    # a velocity range given high first left the preset no key or no velocity that plays, and no layers no zone at all,
    # and each built and was published
    base = {
        'dir': '.',
        'template': 'x.wav',
        'root': 60,
        'dynamics': ['default'],
        'keys': [60, 72],
        'velocity': {'default': [1, 127]},
    }
    sb.naming({'presets': [{'name': 'p', 'layers': [base]}]})
    for field, value in (
        ('keys', [72, 60]),
        ('keys', [0, 128]),
        ('keys', [60]),
        ('keys', [60.0, 72]),
        ('keys', [True, 72]),
        ('keys', 'all'),
        ('velocity', {'default': [127, 1]}),
        ('velocity', {'pp': [1, 127]}),
        ('velocity', {'default': [0, 128]}),
        ('velocity', [1, 127]),
        ('dynamics', []),
        ('dynamics', 'default'),
        ('dynamics', ['p', 'p']),
    ):
        try:
            sb.naming({'presets': [{'name': 'p', 'layers': [{**base, field: value}]}]})
            raise AssertionError(f'{field}={value!r} taken')
        except ValueError as e:
            assert f'`{field}`' in str(e), (field, value, str(e))
    # keys "auto" with a key_margin below 0 made [62, 58] of one note, and the bank no key that plays;
    # a margin of 0 is taken, and one beside fixed keys, which the build does not read, is left alone
    for margin in (-2, 1.5, True, '2'):
        try:
            sb.naming({'presets': [{'name': 'p', 'layers': [{**base, 'keys': 'auto', 'key_margin': margin}]}]})
            raise AssertionError(f'key_margin={margin!r} taken')
        except ValueError as e:
            assert '`key_margin`' in str(e), (margin, str(e))
    for keys in ('auto', [60, 72]):
        sb.naming(
            {'presets': [{'name': 'p', 'layers': [{**base, 'keys': keys, 'key_margin': 0 if keys == 'auto' else -2}]}]}
        )
    (work / 'own_revkeys.json').write_text(
        json.dumps(
            {
                'name': 'K',
                'presets': [
                    {'name': 'K', 'program': 0, 'layers': [{**two['presets'][0]['layers'][0], 'keys': [72, 60]}]}
                ],
            }
        ),
        encoding='utf-8',
    )
    (work / 'own_nolayers.json').write_text(
        json.dumps({'name': 'N', 'presets': [{'name': 'N', 'program': 0, 'layers': []}]}), encoding='utf-8'
    )
    for spec_name, words in (('revkeys', '`keys`'), ('nolayers', 'no layers')):
        r = run(
            'build',
            work / f'own_{spec_name}.json',
            '--root',
            pair,
            '--output',
            work / f'own_{spec_name}.sf2',
            '--receipt',
            work / f'own_{spec_name}_receipt.json',
        )
        assert (
            r.returncode == 2
            and words in r.stderr
            and not (work / f'own_{spec_name}.sf2').exists()
            and not (work / f'own_{spec_name}_receipt.json').exists()
        ), (spec_name, r.stderr[-300:])
    return {
        'folder': '2 notes x 2 dynamics, keys Bb3-A4, or G3-C5 as asked; 128 dynamics refused',
        'sfz': '6 regions; a header and 2 opcodes named as not used; 4 refusals',
        'reading': '9 rules and 9 refusals in this process',
        'fields': '4 refused before reading',
    }


def aiff_reader(S):
    # The bank builder's AIFF reader (soundbank.read_aiff) on well-formed files of each kind it takes: AIFF of 8 to
    # 32 bits, AIFC uncompressed ('NONE', 'twos') and little-endian ('sowt'), 1 to 8 channels, 8 to 192 kHz.  AIFF's
    # 8-bit samples are signed, unlike WAV's.  A mutant that refused 8-bit AIFF lived through every check (0.8's
    # mutation analysis, 2026-11-15).  The AIFC files carry the FVER chunk and the compression name AIFC asks for.
    work = S['work']
    from soundbank import read_aiff

    E = np.array([-1, -0.5, 0, 0.25, 0.5])
    S = np.stack([E, E[::-1]], 1)

    def ext80(rate):  # the sample rate as an 80-bit extended float
        e = int(np.floor(np.log2(rate)))
        return struct.pack('>HQ', 16383 + e, int(rate) << (63 - e))

    def aiff_bytes(
        x, bits, rate, kind=None, order='big', store=None, magic=b'FORM', form=None, sound=True, name=b'', offset=0
    ):
        x = np.asarray(x, dtype=np.float64)
        x = x[:, None] if x.ndim == 1 else x
        store = store or bits
        data = b''.join(
            int(v).to_bytes(store // 8, order, signed=True) for v in (x.ravel() * 2.0 ** (store - 1)).astype(np.int64)
        )
        comm = struct.pack('>hIh', x.shape[1], len(x), bits) + ext80(rate)
        # the compression name: count, text, a pad to even
        pstring = bytes([len(name)]) + name
        pstring += b'\0' * (len(pstring) % 2)
        if kind is None:
            head = (form or b'AIFF') + b'COMM' + struct.pack('>I', 18) + comm
        else:
            head = (
                (form or b'AIFC')
                + b'FVER'
                + struct.pack('>II', 4, 0xA2805140)
                + b'COMM'
                + struct.pack('>I', 22 + len(pstring))
                + comm
                + kind
                + pstring
            )
        # SSND: offset and block size, `offset` bytes, the samples
        sound_data = struct.pack('>II', offset, 0) + bytes(offset) + data
        body = head + (
            b'SSND' + struct.pack('>I', len(sound_data)) + sound_data + (b'\0' if len(sound_data) % 2 else b'')
            if sound
            else b''
        )
        return magic + struct.pack('>I', len(body)) + body

    E8 = np.stack([np.roll(E, k) for k in range(8)], 1)  # eight channels, each the five values turned by one more
    cases = [
        ('8m', aiff_bytes(E, 8, 44100), E[:, None], 44100, 8),  # 5 bytes: the sound chunk has its pad byte
        ('16s', aiff_bytes(S, 16, 44100), S, 44100, 16),
        ('24m', aiff_bytes(E, 24, 96000), E[:, None], 96000, 24),
        ('32s', aiff_bytes(S, 32, 22050), S, 22050, 32),
        ('8ch', aiff_bytes(E8, 16, 48000), E8, 48000, 16),
        ('sowt', aiff_bytes(S, 16, 48000, kind=b'sowt', order='little'), S, 48000, 16),
        ('twos', aiff_bytes(E, 16, 8000, kind=b'twos'), E[:, None], 8000, 16),
        ('none24', aiff_bytes(S, 24, 192000, kind=b'NONE'), S, 192000, 24),
        # a compression name, as AIFF-C writers give it: 15 bytes with its count (one pad byte) and 6 (none), and
        # sound data after an offset the SSND chunk names
        ('named', aiff_bytes(S, 16, 44100, kind=b'NONE', name=b'not compressed'), S, 44100, 16),
        ('named_even', aiff_bytes(E, 24, 48000, kind=b'NONE', name=b'none!'), E[:, None], 48000, 24),
        ('offset', aiff_bytes(S, 16, 44100, offset=4), S, 44100, 16),
    ]
    for name, data, want, rate, bits in cases:
        (work / f'aiff08_{name}.aif').write_bytes(data)
        x, info = read_aiff(work / f'aiff08_{name}.aif')
        assert x.dtype == np.float32 and np.array_equal(x, want.astype(np.float32)), (name, x)
        assert (info['rate'], info['bits'], info['channels'], info['frames']) == (rate, bits, want.shape[1], 5), (
            name,
            info,
        )
    refusals = []

    def refused(data, words):
        (work / 'aiff08_refused.aif').write_bytes(data)
        try:
            read_aiff(work / 'aiff08_refused.aif')
        except ValueError as e:
            assert words in str(e), (words, str(e))
            refusals.append(words)
            return
        raise AssertionError(f'read: {words}')

    refused(aiff_bytes(E, 32, 44100, kind=b'fl32'), 'unsupported AIFF')  # a float AIFC
    refused(aiff_bytes(E, 12, 44100, store=16), 'unsupported AIFF')  # 12 bits, stored in 16
    refused(aiff_bytes(np.repeat(E[:, None], 9, 1), 16, 44100), 'unsupported AIFF')
    for rate in (7999, 192001):
        refused(aiff_bytes(E, 16, rate), 'unsupported AIFF')
    refused(aiff_bytes(E, 16, 44100, magic=b'RIFF'), 'not an AIFF file')
    refused(aiff_bytes(E, 16, 44100, form=b'AIFX'), 'not an AIFF file')
    refused(aiff_bytes(E, 16, 44100, sound=False), 'AIFF without COMM or SSND')
    return {'decoded': len(cases), 'refusals': len(refusals)}


def flac_source_must_be_flac(S):
    # A file named .flac that is not FLAC (a playlist, another container) is refused before FFmpeg opens it.
    work = S['work']
    from soundbank import read_audio

    fake = work / 'not_flac.flac'
    fake.write_bytes(b'#EXTM3U\nfile:///etc/passwd\n')
    try:
        read_audio(fake, ffmpeg='ffmpeg-is-not-started')
        raise AssertionError('a non-FLAC .flac was read')
    except ValueError as e:
        assert 'fLaC' in str(e), e
    # one FFmpeg cannot decode, or not in time, is refused by its name: its errors went past the command's handler as
    # a traceback (FFmpeg's run stood in for here)
    import subprocess as sp
    import soundbank

    real = soundbank.subprocess.run
    bad = work / 'undecodable.flac'
    bad.write_bytes(b'fLaC' + bytes(64))
    for fault, words in (
        (sp.CalledProcessError(1, ['ffmpeg']), 'could not decode'),
        (sp.TimeoutExpired(['ffmpeg'], 600), 'within 600 seconds'),
    ):

        def stopped(*a, **k):
            raise fault

        soundbank.subprocess.run = stopped
        try:
            try:
                read_audio(bad, ffmpeg='ffmpeg')
                raise AssertionError('an undecodable FLAC taken')
            except ValueError as e:
                assert words in str(e) and 'undecodable.flac' in str(e), e
        finally:
            soundbank.subprocess.run = real
    return {'refused_before_ffmpeg': True}


def soundfont_tables_must_hold_together(S):
    # A bank whose header or bag indices run backwards, end short of their table, or name an instrument that is not
    # there is refused, as the SoundFont 2.04 specification (7.2-7.7) and FluidSynth refuse it: indices running back
    # and forth made a 4 KB file expand into thousands of zones.
    work = S['work']
    import struct
    from musiclib import sf2

    tone = (np.sin(2 * np.pi * 440 * np.arange(4800) / 48000) * 0.5).astype(np.float32)
    sf2.write(
        work / 'three.sf2',
        'three',
        [{'name': 'A4', 'data': tone, 'rate': 48000, 'root': 69}],
        [{'name': 'inst', 'zones': [{'gens': {43: (0, 127)}, 'sample': 0}]}],
        [{'name': f'p{k}', 'bank': 0, 'program': k, 'zones': [{'gens': {}, 'instrument': 0}]} for k in range(3)],
    )
    good = (work / 'three.sf2').read_bytes()
    assert len(sf2.read(work / 'three.sf2')['presets']) == 3

    def broken(edit):
        data = bytearray(good)
        i = data.find(b'phdr')
        off = i + 8
        n = struct.unpack_from('<I', data, i + 4)[0] // 38
        edit(data, off, n)
        path = work / 'broken.sf2'
        path.write_bytes(bytes(data))
        return path

    cases = [
        # 1, 0, ...
        lambda d, off, n: (
            struct.pack_into('<H', d, off + 1 * 38 + 24, 0) or struct.pack_into('<H', d, off + 0 * 38 + 24, 1)
        ),
        # the terminal record names bag 2, not the last (3)
        lambda d, off, n: struct.pack_into('<H', d, off + (n - 1) * 38 + 24, 2),
    ]
    for edit in cases:
        try:
            sf2.read(broken(edit))
            raise AssertionError('a defective bank was read')
        except ValueError as e:
            assert 'structurally defective' in str(e), e
    data = bytearray(good)
    i = data.find(b'pgen')
    off = i + 8
    n = struct.unpack_from('<I', data, i + 4)[0] // 4
    for k in range(n):
        if struct.unpack_from('<H', data, off + 4 * k)[0] == 41:
            struct.pack_into('<HH', data, off + 4 * k, 41, 9)
    (work / 'broken.sf2').write_bytes(bytes(data))
    try:
        sf2.read(work / 'broken.sf2')
        raise AssertionError('a bank naming a missing instrument was read')
    except ValueError as e:
        assert 'structurally defective' in str(e), e
    return {'refused': 3}


def sf2_tables_by_their_size(S):
    # A pdta table whose size is no whole number of its records, or that holds more records than the reader takes
    # (sf2.MAX_RECORDS), is refused by its size before it is read.  A mutant that let either through (the test joined
    # by `and`) lived through every check (0.8's second mutation sample, 2026-11-15).
    work = S['work']
    import struct
    from musiclib import sf2

    tone = (np.sin(2 * np.pi * 440 * np.arange(4800) / 48000) * 0.5).astype(np.float32)
    sf2.write(
        work / 'sized.sf2',
        'sized',
        [{'name': 'A4', 'data': tone, 'rate': 48000, 'root': 69}],
        [{'name': 'inst', 'zones': [{'gens': {43: (0, 127)}, 'sample': 0}]}],
        [{'name': f'p{k}', 'bank': 0, 'program': k, 'zones': [{'gens': {}, 'instrument': 0}]} for k in range(3)],
    )
    good = (work / 'sized.sf2').read_bytes()
    assert len(sf2.read(work / 'sized.sf2')['presets']) == 3
    # Two bytes more in the preset headers (38 a record), the LIST and the RIFF sizes grown to match: every other
    # chunk stays where its size says.
    data = bytearray(good)
    i = data.find(b'phdr')
    size = struct.unpack_from('<I', data, i + 4)[0]
    at = data.rfind(b'LIST', 0, i)
    data[i + 8 + size : i + 8 + size] = bytes(2)
    struct.pack_into('<I', data, i + 4, size + 2)
    for where in (at + 4, 4):
        struct.pack_into('<I', data, where, struct.unpack_from('<I', data, where)[0] + 2)
    (work / 'sized_odd.sf2').write_bytes(bytes(data))
    try:
        sf2.read(work / 'sized_odd.sf2')
        raise AssertionError('a table of 38n+2 bytes was read')
    except ValueError as e:
        assert 'table size' in str(e), e
    real = sf2.MAX_RECORDS
    sf2.MAX_RECORDS = 3  # the preset headers hold 4 records: three and the end
    try:
        try:
            sf2.read(work / 'sized.sf2')
            raise AssertionError('a table over MAX_RECORDS was read')
        except ValueError as e:
            assert 'table size' in str(e), e
    finally:
        sf2.MAX_RECORDS = real
    assert len(sf2.read(work / 'sized.sf2')['presets']) == 3
    return {'refused': 2}


def sf2_tables_without_terminal_records(S):
    # A bank whose generator or modulator table ends without its terminal record (the bag's terminal record then
    # names the table's end) is read as the same bank with it: SoundFont 2.04 asks for the record and FluidSynth
    # accepts its absence (sf2.structure).  The skill's writer always writes it, so no check had read a bank without
    # one.  Without its terminal record a modulator table of this bank is empty.
    work = S['work']
    import struct
    from musiclib import sf2

    tone = (np.sin(2 * np.pi * 440 * np.arange(4800) / 48000) * 0.5).astype(np.float32)
    sf2.write(
        work / 'terminal.sf2',
        'terminal',
        [{'name': 'A4', 'data': tone, 'rate': 48000, 'root': 69}],
        [{'name': 'inst', 'zones': [{'gens': {43: (0, 127)}, 'sample': 0}]}],
        [{'name': 'p0', 'bank': 0, 'program': 0, 'zones': [{'gens': {}, 'instrument': 0}]}],
    )
    good = (work / 'terminal.sf2').read_bytes()
    whole = sf2.read(work / 'terminal.sf2')
    same = lambda b: {k: b[k] for k in ('presets', 'instruments', 'samples')}
    for table, size in ((b'pgen', 4), (b'pmod', 10), (b'igen', 4), (b'imod', 10)):
        data = bytearray(good)
        i = data.find(table)
        n = struct.unpack_from('<I', data, i + 4)[0]
        at = data.rfind(b'LIST', 0, i)
        # the table's last record goes, and the sizes with it
        del data[i + 8 + n - size : i + 8 + n]
        struct.pack_into('<I', data, i + 4, n - size)
        for where in (at + 4, 4):
            struct.pack_into('<I', data, where, struct.unpack_from('<I', data, where)[0] - size)
        path = work / f'terminal_without_{table.decode()}.sf2'
        path.write_bytes(bytes(data))
        assert same(sf2.read(path)) == same(whole), table
    return {'tables': 4}


def sf2_reader_refuses_early_and_keeps_its_forms(S):
    # the reader locates the pdta tables by name and checks what their counts
    # say (each header table's terminal record against its bag table, each bag table's terminal record against its
    # generator and modulator tables) before it reads a table whose size depends on another, so a bag table of two
    # million records that its header does not name is refused after a few records are read.  What 0.7.0 took stays
    # taken: the tables in any order, two tables at once without their terminal records, a preset of no zones
    # (equal neighbouring indices), a real modulator with a negative amount, negative generator amounts, key ranges
    # as pairs, and the parse's own types; the expected parse is written out here, not read back by the reader.
    work = S['work']
    import struct, time, tracemalloc
    from musiclib import sf2

    tone = (np.sin(2 * np.pi * 440 * np.arange(4800) / 48000) * 0.5).astype(np.float32)
    sf2.write(
        work / 'kept.sf2',
        'kept',
        [{'name': 'A4', 'data': tone, 'rate': 48000, 'root': 69, 'loop': (100, 4000)}],
        [
            {
                'name': 'inst',
                'mods': [(0x0102, 48, -120, 0, 0)],
                'zones': [{'gens': {43: (36, 72), 52: -50, 54: 1}, 'sample': 0}],
            }
        ],
        [
            {'name': 'p0', 'bank': 0, 'program': 5, 'zones': [{'gens': {}, 'instrument': 0}]},
            {'name': 'empty', 'bank': 0, 'program': 6, 'zones': []},
        ],
    )
    good = (work / 'kept.sf2').read_bytes()
    presets = [
        {'name': 'p0', 'program': 5, 'bank': 0, 'zones': [{'gens': {41: 0}, 'mods': [], 'target': 0}]},
        {'name': 'empty', 'program': 6, 'bank': 0, 'zones': []},
    ]
    instruments = [
        {
            'name': 'inst',
            'zones': [
                {'gens': {}, 'mods': [(0x0102, 48, -120, 0, 0)], 'target': None},
                {'gens': {43: (36, 72), 52: -50, 54: 1, 53: 0}, 'mods': [], 'target': 0},
            ],
        }
    ]
    samples = [
        {
            'name': 'A4',
            'start': 0,
            'end': 4800,
            'loop': (100, 4000),
            'rate': 48000,
            'root': 69,
            'correction': 0,
            'link': 0,
            'type': 1,
        }
    ]

    def parse_is_the_written_bank(path):
        b = sf2.read(path)
        assert (b['presets'], b['instruments'], b['samples']) == (presets, instruments, samples), (
            b['presets'],
            b['instruments'],
            b['samples'],
        )
        z = b['instruments'][0]['zones'][1]
        assert all(type(k) is int for p in b['presets'] + b['instruments'] for zz in p['zones'] for k in zz['gens']), (
            'generator keys are ints'
        )
        assert (
            type(z['gens'][43]) is tuple
            and type(b['instruments'][0]['zones'][0]['mods']) is list
            and type(b['instruments'][0]['zones'][0]['mods'][0]) is tuple
        )
        assert type(b['samples'][0]['loop']) is tuple and json.dumps(sf2.inventory(b))  # the inventory stays JSON
        return b

    parse_is_the_written_bank(work / 'kept.sf2')

    def pdta(data, change):
        # The bank with its pdta sub-chunks given to `change` as [(id, payload)], the sizes of the LIST and the RIFF
        # made to match what comes back.
        data = bytearray(data)
        at = data.find(b'LIST', 12)
        while data[at + 8 : at + 12] != b'pdta':
            at = data.find(b'LIST', at + 8)
        size = struct.unpack_from('<I', data, at + 4)[0]
        subs, pos = [], at + 12
        while pos < at + 8 + size:
            cid, n = struct.unpack_from('<4sI', data, pos)
            subs.append((cid, bytes(data[pos + 8 : pos + 8 + n])))
            pos += 8 + n + (n & 1)
        body = b'pdta' + b''.join(
            cid + struct.pack('<I', len(p)) + p + (b'\0' if len(p) & 1 else b'') for cid, p in change(subs)
        )
        out = data[:at] + b'LIST' + struct.pack('<I', len(body)) + body + data[at + 8 + size :]
        struct.pack_into('<I', out, 4, len(out) - 8)
        return bytes(out)

    (work / 'kept_reordered.sf2').write_bytes(pdta(good, lambda s: s[::-1]))  # shdr first, phdr last
    parse_is_the_written_bank(work / 'kept_reordered.sf2')
    size = {b'pgen': 4, b'igen': 4, b'pmod': 10, b'imod': 10}
    # two terminal records missing at once
    for gone in ((b'pgen', b'igen'), (b'pmod', b'imod'), (b'igen', b'imod')):
        (work / 'kept_short.sf2').write_bytes(
            pdta(good, lambda s: [(c, p[: -size[c]] if c in gone else p) for c, p in s])
        )
        parse_is_the_written_bank(work / 'kept_short.sf2')

    def refused(data, words, label):
        (work / 'kept_bad.sf2').write_bytes(data)
        try:
            sf2.read(work / 'kept_bad.sf2')
        except ValueError as e:
            assert words in str(e), (label, str(e))
            return str(e)
        raise AssertionError(f'read: {label}')

    # A bag index that runs back inside its table, both ends right: refused (unsigned differences would hide it).
    def back(s):
        out = []
        for c, p in s:
            if c == b'ibag':
                recs = [list(struct.unpack_from('<HH', p, 4 * k)) for k in range(len(p) // 4)]
                recs[1][0] = recs[2][0] + 1
                p = b''.join(struct.pack('<HH', *r) for r in recs)
            out.append((c, p))
        return out

    refused(pdta(good, back), 'structurally defective', 'an instrument bag index running back')
    # Several faults: the error is the first the specification's order reaches (the preset tables before the
    # instrument tables), as in 0.7.0.
    both = pdta(good, lambda s: [(c, p + bytes(4) if c in (b'pbag', b'ibag') else p) for c, p in s])
    assert 'preset' in refused(both, 'structurally defective', 'both bag tables a record long')

    # the preset headers' bag indices; the last instrument's; the last preset bag's generator and modulator indices
    def faults(phdr=None, inst_end=None, pbag_gen_end=None, pbag_mod_end=None):
        def change(s):
            out = []
            for c, p in s:
                if c == b'phdr' and phdr:
                    p = b''.join(
                        p[38 * k : 38 * k + 24] + struct.pack('<H', x) + p[38 * k + 26 : 38 * k + 38]
                        for k, x in enumerate(phdr)
                    )
                if c == b'inst' and inst_end is not None:
                    p = p[:-2] + struct.pack('<H', inst_end)
                if c == b'pbag' and pbag_gen_end is not None:
                    p = p[:-4] + struct.pack('<H', pbag_gen_end) + p[-2:]
                if c == b'pbag' and pbag_mod_end is not None:
                    p = p[:-2] + struct.pack('<H', pbag_mod_end)
                out.append((c, p))
            return out

        return pdta(good, change)

    # a preset header running back beside an instrument header's wrong end, and beside a preset bag's wrong end
    assert 'preset header' in refused(
        faults(phdr=(1, 0, 1), inst_end=1),
        'structurally defective',
        'a preset header back, an instrument end wrong',
    )
    assert 'preset header' in refused(
        faults(phdr=(1, 0, 1), pbag_gen_end=7),
        'structurally defective',
        'a preset header back, a preset bag end wrong',
    )
    assert 'instrument header' in refused(faults(inst_end=1), 'structurally defective', 'an instrument end wrong')
    # generators before modulators, as 0.7
    assert 'generator table' in refused(
        faults(pbag_gen_end=7, pbag_mod_end=9), 'structurally defective', "both of a bag's ends wrong"
    )

    # The early refusal: a preset bag table of two million records (8 MB) that the header's terminal record does not
    # name, and a generator table likewise.  Each is refused having read the headers and a few records.
    class Counting:
        def __init__(self, f):
            self.f, self.bytes, self.spans = f, 0, []

        def read(self, k=-1):
            at = self.f.tell()
            b = self.f.read(k)
            self.bytes += len(b)
            self.spans.append((at, at + len(b)))
            return b

        def seek(self, *a):
            return self.f.seek(*a)

        def __enter__(self):
            return self

        def __exit__(self, *a):
            self.f.close()

    out = {}
    for table, label in ((b'pbag', 'preset bags'), (b'pgen', 'preset generators')):
        data = pdta(good, lambda s: [(c, bytes(4 * 2_000_000) if c == table else p) for c, p in s])
        begin = data.find(table, data.find(b'pdta')) + 8
        forbidden = (begin, begin + 8_000_000)  # not a byte of the table read
        (work / 'kept_huge.sf2').write_bytes(data)
        opened = []
        # the reader opens with open()
        sf2.open = lambda p, mode='rb': opened.append(Counting(open(p, mode))) or opened[-1]
        tracemalloc.start()
        began = time.perf_counter()
        try:
            try:
                sf2.read(work / 'kept_huge.sf2')
                raise AssertionError(f'read: {label}')
            except ValueError as e:
                assert 'structurally defective' in str(e), (label, str(e))
            seconds = time.perf_counter() - began
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
            del sf2.open
        read = sum(c.bytes for c in opened)
        # within 1 s and 50 MB of traced allocations (tracemalloc: Python's, not the process's); the bytes read are
        # the RIFF and LIST headers, INFO and a few records, against 8 MB in the table
        assert opened and read < 65536 and seconds < 1 and peak < 50e6, (label, read, round(seconds, 3), peak)
        assert not [s for c in opened for s in c.spans if s[0] < forbidden[1] and s[1] > forbidden[0]], (
            label,
            [c.spans for c in opened],
        )
        out[label] = {'bytes_read': read, 'peak_kb': round(peak / 1024)}
    return {'forms_kept': 6, 'refused': 3, 'early': out}


def stored_patch_changes_the_named_take_alone(S):
    # `stored_patch`: numbers added to named takes as stored.  The take is the plain build's plus the numbers,
    # word for word; every other sample is the plain build's; a preset sharing the recording without the field keeps it
    # as it was, whichever comes first, also where the two gains only round alike and the plain build stores one set of
    # words for both; a dynamic layer made from the preset plays the patched take; the receipt's ids are the samples that
    # hold it; and whatever the numbers were not made for is refused, for its own reason, with no bank written and, where
    # the field itself is wrong, no recording read: among them a take no key or velocity plays (it would be left out in
    # silence) and a first layer whose words are others than those the numbers were made for.
    work = S['work']
    import hashlib
    import fetch_soundbanks as fb
    import soundbank as sb
    from musiclib import sf2
    from musiclib.model import digest
    from soundbank import StoredPatchMismatch, build

    root = work / 'stored_patch_source'
    folder = work / 'stored_patch_files'
    root.mkdir(parents=True, exist_ok=True)
    folder.mkdir(exist_ok=True)
    (root / 'rr').mkdir(exist_ok=True)
    rate = 44100
    t = np.arange(rate) / rate
    tone = lambda f0, amp: np.stack(
        [
            amp * np.exp(-t * 3) * np.sin(2 * np.pi * f0 * t),
            0.8 * amp * np.exp(-t * 3) * np.sin(2 * np.pi * 1.002 * f0 * t),
        ],
        1,
    )
    for name, f0, amp in (
        ('p_A3', 220.0, 0.4),
        ('p_C4', 261.63, 0.3),
        ('rr/A3_ff_1', 222.0, 0.3),
        ('rr/A3_ff_2', 224.0, 0.3),
    ):
        audio.write_wav(root / f'{name}.wav', tone(f0, amp), rate)
    layer = {
        'dir': '.',
        'template': 'p_{note}.wav',
        'dynamics': ['default'],
        'velocity': {'default': [1, 127]},
        'keys': [55, 62],
        'pitch_check': False,
    }
    word = lambda bank, i: np.round(sf2.load_sample(bank, i).astype(np.float64) * 32768).astype(np.int64)

    def stored(path):  # {(bank, program): {sample name: its 16-bit words}}
        bank = sf2.read(path)
        out = {}
        for p in bank['presets']:
            one = out.setdefault((p['bank'], p['program']), {})
            for pz in p['zones']:
                for z in bank['instruments'][pz['target']]['zones'] if pz['target'] is not None else ():
                    if z['target'] is not None:
                        one[bank['samples'][z['target']]['name']] = word(bank, z['target'])
        return out

    receipts = {}

    def made(name, layers, rms=0.05, **preset):
        receipts[name] = build(
            {
                'name': name,
                'target_rms': rms,
                'presets': [{'name': f'p{i}', 'program': i, 'layers': [l], **preset} for i, l in enumerate(layers)],
            },
            root,
            work / f'{name}.sf2',
            patch_folder=folder,
        )
        return stored(work / f'{name}.sf2')

    def patch(name, takes):
        doc = {'comment': 'a test', 'takes': takes}
        (folder / f'{name}.json').write_text(json.dumps(doc), encoding='utf-8')
        return {'file': f'{name}.json', 'digest': digest(doc)}

    same = lambda got, ref: set(got) == set(ref) and all(np.array_equal(got[k], ref[k]) for k in ref)
    plain = made('patch_plain', [layer])[(0, 0)]
    assert set(plain) == {'p_A3L', 'p_A3R', 'p_C4L', 'p_C4R'}, sorted(plain)
    adds = {'L': (100, [5, -13, 3, 0, 11]), 'R': (400, [-2, 9])}
    channels = [
        {
            'before_sha256': hashlib.sha256(plain['p_A3' + c].astype('<i2').tobytes()).hexdigest(),
            'start': a,
            'add': d,
        }
        for c, (a, d) in adds.items()
    ]
    good = patch('good', {'p_A3.wav': channels})
    want = {k: v.copy() for k, v in plain.items()}
    for c, (a, d) in adds.items():
        want['p_A3' + c][a : a + len(d)] += np.asarray(d)

    # each id the receipt gives is the sample that holds that channel of the patched take, and a zone plays it at a
    # velocity of that row
    def receipt_is_true(name, stem='p_A3', words=None):
        words = words or want
        bank = sf2.read(work / f'{name}.sf2')
        rows = [r for r in receipts[name]['files'] if r.get('stored_patch')]
        assert rows, name
        for r in rows:
            lo, hi = r['velocities']
            for side, c in zip('LR', r['stored_patch']['channels']):
                assert bank['samples'][c['sample']]['name'] == stem + side and np.array_equal(
                    word(bank, c['sample']), words[stem + side]
                ), (name, side, c)
                assert any(
                    z['target'] == c['sample'] and z['gens'][44][0] <= hi and z['gens'][44][1] >= max(lo, 1)
                    for i in bank['instruments']
                    for z in i['zones']
                ), (name, r['serves_dynamic'], c)

    assert same(made('patch_on', [{**layer, 'stored_patch': good}])[(0, 0)], want)
    receipt_is_true('patch_on')
    rows = [r for r in receipts['patch_on']['files'] if r.get('stored_patch')]
    assert len(rows) == 1 and rows[0]['file'] == 'p_A3.wav' and rows[0]['stored_patch']['digest'] == good['digest'], (
        rows
    )
    assert [{k: v for k, v in c.items() if k != 'sample'} for c in rows[0]['stored_patch']['channels']] == [
        {'from_frame': 100, 'frames': 5, 'words_changed': 4, 'largest_change': 13},
        {'from_frame': 400, 'frames': 2, 'words_changed': 2, 'largest_change': 9},
    ], rows
    on = {**layer, 'stored_patch': good}
    for order, pair in enumerate(((on, dict(layer)), (dict(layer), on))):
        got = made(f'patch_two_{order}', list(pair))
        receipt_is_true(f'patch_two_{order}')
        assert same(got[(0, 0)], want if order == 0 else plain) and same(got[(0, 1)], plain if order == 0 else want), (
            order
        )
    # Two gains that round alike: a plain build stores the first's words for both, and the numbers go on those words.
    near = 1 + 4e-7
    # alone, the second gain stores other words
    assert not same(made('patch_near_alone', [{**layer, 'gain': near}])[(0, 0)], plain)
    for name, pair, ref in (
        ('patched_first', (on, {**layer, 'gain': near}), (want, plain)),
        ('plain_first', (dict(layer), {**on, 'gain': near}), (plain, want)),
        ('both', (on, {**on, 'gain': near}), (want, want)),
    ):
        got = made(f'patch_near_{name}', list(pair))
        receipt_is_true(f'patch_near_{name}')
        assert same(got[(0, 0)], ref[0]) and same(got[(0, 1)], ref[1]), name
    # Two patches on one take: each preset holds its own numbers.
    other = patch('other', {'p_A3.wav': [{**channels[0], 'add': [29, -13, 3, 0, 11]}, channels[1]]})
    other_want = {**want, 'p_A3L': want['p_A3L'].copy()}
    other_want['p_A3L'][100] += 24
    got = made('patch_two_kinds', [on, {**layer, 'stored_patch': other}])
    assert same(got[(0, 0)], want) and same(got[(0, 1)], other_want)
    assert [
        r['stored_patch']['channels'][0]['largest_change']
        for r in receipts['patch_two_kinds']['files']
        if r.get('stored_patch')
    ] == [13, 29]
    # Gains that round alike in the key and not in what is stored (the lift; the gain the receipt gives): a plain preset
    # beside a patched one keeps the first's figures and attenuation, as in a plain build.
    one = {**layer, 'template': 'p_A3.wav', 'root': 57, 'match_notes': False}
    loaded, _, medians = sb._load_layer(
        one, root.resolve(), None, {}, {'files': []}, sb.template_parts(one['template'], 'a test')
    )
    peak = float(np.abs(loaded[0]['x']).max())
    shown = lambda g, full: (
        int(min(36.0, 20 * np.log10(0.98 / (peak * g))) * 10 / sf2.EMU_ATTENUATION)
        if full
        else round(20 * np.log10(g), 2)
    )

    def straddle(full):
        for n in range(100, 650):
            g = 0.98 / (peak * 10 ** (n * sf2.EMU_ATTENUATION / 200)) if full else 10 ** ((-n * 0.01 - 0.005) / 20)
            if round(g - 1.2e-7, 6) == round(g + 1.2e-7, 6) and shown(g - 1.2e-7, full) != shown(g + 1.2e-7, full):
                return g - 1.2e-7, g + 1.2e-7
        raise AssertionError('no two such gains')

    def figures(name, program):
        bank = sf2.read(work / f'{name}.sf2')
        p = next(x for x in bank['presets'] if (x['bank'], x['program']) == (0, program))
        return (
            [
                (r['applied_gain_db'], r.get('stored_lift_db'))
                for r in receipts[name]['files']
                if r.get('preset') == f'p{program}'
            ],
            [
                z['gens'].get(48)
                for pz in p['zones']
                for z in bank['instruments'][pz['target']]['zones']
                if z['target'] is not None
            ],
        )

    for full in (False, True):
        pair = [{**one, 'gain': g, 'full_scale': full} for g in straddle(full)]
        words = made(f'patch_step_plain_{full}', pair, rms=medians['default'])[(0, 0)]
        step = patch(
            f'step_{full}',
            {
                'p_A3.wav': [
                    {
                        'before_sha256': hashlib.sha256(words['p_A3' + c].astype('<i2').tobytes()).hexdigest(),
                        'start': 10,
                        'add': [3],
                    }
                    for c in 'LR'
                ]
            },
        )
        made(f'patch_step_{full}', [{**pair[0], 'stored_patch': step}, pair[1]], rms=medians['default'])
        assert figures(f'patch_step_{full}', 1) == figures(f'patch_step_plain_{full}', 1), (
            full,
            figures(f'patch_step_{full}', 1)[0],
        )
        # the patched one second: the first's figures too
        made(f'patch_step_second_{full}', [pair[0], {**pair[1], 'stored_patch': step}], rms=medians['default'])
        assert figures(f'patch_step_second_{full}', 1) == figures(f'patch_step_plain_{full}', 1), (
            full,
            figures(f'patch_step_second_{full}', 1)[0],
        )
    derived = made('patch_derived', [on], dynamic_layers={'bank': 16})
    assert len(derived) == 2 and all(same(v, want) for v in derived.values()), sorted(derived)
    refusals = []

    def refused(why, field, rms=0.05, kind=ValueError, **extra):
        try:
            made('patch_refused', [{**layer, 'stored_patch': field, **extra}], rms=rms)
        except kind as e:
            assert why in str(e), (why, str(e))
        else:
            raise AssertionError(f'not refused: {why}')
        refusals.append(why)

    second = lambda **c: [channels[0], {**channels[1], **c}]
    refused('its digest differs', {**good, 'digest': '0' * 64})
    for field in (
        {},
        None,
        'good.json',
        {'file': 'good.json'},
        {**good, 'extra': 1},
        {**good, 'file': 'good.txt'},
        {**good, 'digest': 'ABC'},
    ):
        refused('`stored_patch` is {', field)
    for name in ('../good.json', 'a/good.json', 'CON.json'):
        refused('a name of letters', {**good, 'file': name})
    refused('is missing from', {**good, 'file': 'absent.json'})
    refused('does not have', patch('lacks', {'p_B3.wav': channels}))
    refused('channels, the patch', patch('one_channel', {'p_A3.wav': channels[:1]}))
    refused('no key or velocity', good, keys=[60, 62])  # A3 is loaded and outside the keys
    # one block of velocities, two takes
    rr = {
        'dir': 'rr',
        'template': '{note}_{dyn}_{rr}.wav',
        'dynamics': ['ff'],
        'velocity': {'ff': [121, 127]},
        'rr_block': 8,
    }
    # where the second take is played, to read its words
    wide = made('patch_rr_wide', [{**layer, **rr, 'velocity': {'ff': [1, 127]}}])[(0, 0)]
    rr_patch = lambda name, take: patch(
        name,
        {
            f'rr/A3_ff_{take}.wav': [
                {
                    'before_sha256': hashlib.sha256(wide[f'A3_ff_{take}{c}'].astype('<i2').tobytes()).hexdigest(),
                    'start': 10,
                    'add': [3],
                }
                for c in 'LR'
            ]
        },
    )
    far = rr_patch('rr', 2)
    refused('no key or velocity', far, **rr)
    # its one velocity is 0, a note's end in MIDI
    refused('no key or velocity', rr_patch('rr_zero', 1), **{**rr, 'velocity': {'ff': [0, 1]}, 'rr_block': 1})
    # the first preset plays it, the second cannot
    try:
        made(
            'patch_refused',
            [
                {**layer, **rr, 'velocity': {'ff': [1, 127]}, 'stored_patch': far},
                {**layer, **rr, 'stored_patch': far},
            ],
        )
    except ValueError as e:
        assert 'no key or velocity' in str(e), str(e)
    else:
        raise AssertionError("a layer that cannot play the take let by on an earlier preset's zones")
    refusals.append('each layer its own zones')
    try:
        build(
            {
                'name': 'x',
                'target_rms': 0.05,
                'presets': [
                    {
                        'name': 'p',
                        'program': 0,
                        'layers': [
                            {**layer, **rr, 'velocity': {'ff': [1, 127]}, 'stored_patch': far},
                            {**layer, **rr, 'stored_patch': far},
                        ],
                    }
                ],
            },
            root,
            work / 'patch_refused.sf2',
            patch_folder=folder,
        )
    except ValueError as e:
        assert 'no key or velocity' in str(e), str(e)  # the same, between two layers of one preset
    else:
        raise AssertionError('a layer that cannot play the take let by on another layer of its preset')
    refusals.append('each layer its own zones')
    rr_first = {k: v.copy() for k, v in wide.items()}
    for c in 'LR':
        rr_first['A3_ff_1' + c][10] += 3
    # heard in ff, at 0 alone in soft
    made(
        'patch_zero_row',
        [
            {
                **layer,
                **rr,
                'dynamics': ['soft', 'ff'],
                'velocity': {'soft': [0, 0], 'ff': [1, 127]},
                'stored_patch': rr_patch('rr_first', 1),
            }
        ],
    )
    assert [r['serves_dynamic'] for r in receipts['patch_zero_row']['files'] if r.get('stored_patch')] == ['ff']
    receipt_is_true('patch_zero_row', 'A3_ff_1', rr_first)
    rr_want = {k: v.copy() for k, v in wide.items()}
    for c in 'LR':
        rr_want['A3_ff_2' + c][10] += 3
    # played only where it is borrowed
    made(
        'patch_borrowed',
        [
            {
                **layer,
                **rr,
                'dynamics': ['soft', 'ff'],
                'velocity': {'soft': [1, 60], 'ff': [121, 127]},
                'stored_patch': far,
            }
        ],
    )
    assert [r['serves_dynamic'] for r in receipts['patch_borrowed']['files'] if r.get('stored_patch')] == ['soft']
    receipt_is_true('patch_borrowed', 'A3_ff_2', rr_want)
    # A preset made from the layer (`dynamic_layers`, `legato`) gives each round robin blocks of 16 velocities of its own, so it
    # can play a take the main preset leaves out: that take is used, and is taken with its numbers, the receipt naming the
    # banks that play it.  One that none of them plays, or that only another layer's presets play, is still refused.
    for sub, here in (
        ('gen', (('A3_soft_1', 221.0, 0.12), ('A3_ff_1', 222.0, 0.3), ('A3_ff_2', 224.0, 0.3))),
        ('nine', tuple((f'A3_ff_{n}', 222.0 + n, 0.3) for n in range(1, 10))),
    ):
        (root / sub).mkdir(exist_ok=True)
        for name, f0, amp in here:
            audio.write_wav(root / sub / f'{name}.wav', tone(f0, amp), rate)
    versions = {'dynamic_layers': {'bank': 16}, 'legato': {'bank': 32, 'attack': 0.01}}
    one_word = lambda name, words, take, stem: patch(
        name,
        {
            take: [
                {
                    'before_sha256': hashlib.sha256(words[stem + c].astype('<i2').tobytes()).hexdigest(),
                    'start': 10,
                    'add': [3],
                }
                for c in 'LR'
            ]
        },
    )
    gen = {
        **layer,
        'dir': 'gen',
        'template': '{note}_{dyn}_{rr}.wav',
        'dynamics': ['soft', 'ff'],
        'velocity': {'soft': [1, 120], 'ff': [121, 127]},
        'rr_block': 8,
    }
    gen_plain = made('patch_gen_plain', [gen], **versions)
    assert (
        'A3_ff_2L' not in gen_plain[(0, 0)]
        and 'A3_ff_2L' not in gen_plain[(16, 0)]
        and 'A3_ff_2L' in gen_plain[(17, 0)]
    ), sorted(gen_plain)
    assert 'stored_patch' not in receipts['patch_gen_plain']['derived'][0]
    gen_patch = one_word('gen', gen_plain[(17, 0)], 'gen/A3_ff_2.wav', 'A3_ff_2')
    gen_got = made('patch_gen', [{**gen, 'stored_patch': gen_patch}], **versions)
    gen_want = {k: {n: w.copy() for n, w in v.items()} for k, v in gen_plain.items()}
    for b in (17, 33):
        for c in 'LR':
            gen_want[(b, 0)]['A3_ff_2' + c][10] += 3
    assert set(gen_got) == set(gen_want) and all(same(gen_got[k], gen_want[k]) for k in gen_want), sorted(gen_got)
    # no row of the main preset plays it
    assert not any(r.get('stored_patch') for r in receipts['patch_gen']['files'])
    gen_rows = receipts['patch_gen']['derived'][0]['stored_patch']
    assert [(r['file'].replace('\\', '/'), r['banks'], r['digest']) for r in gen_rows] == [
        ('gen/A3_ff_2.wav', [17, 33], gen_patch['digest'])
    ], gen_rows
    gen_bank = sf2.read(work / 'patch_gen.sf2')
    for side, c in zip('LR', gen_rows[0]['channels']):
        assert {k: v for k, v in c.items() if k != 'sample'} == {
            'from_frame': 10,
            'frames': 1,
            'words_changed': 1,
            'largest_change': 3,
        }, c
        assert gen_bank['samples'][c['sample']]['name'] == 'A3_ff_2' + side and np.array_equal(
            word(gen_bank, c['sample']), gen_want[(17, 0)]['A3_ff_2' + side]
        ), c
        for p in gen_bank['presets']:  # the banks it names are those that play it
            plays = any(
                z['target'] == c['sample'] and z['gens'][44][1] >= 1
                for pz in p['zones']
                for z in gen_bank['instruments'][pz['target']]['zones']
            )
            assert plays == (p['bank'] in (17, 33)), (p['bank'], c)
    # played by both: named in both
    assert [r['banks'] for r in receipts['patch_derived']['derived'][0]['stored_patch']] == [[16]], receipts[
        'patch_derived'
    ]['derived']
    assert [r for r in receipts['patch_derived']['files'] if r.get('stored_patch')]
    nine = {
        **layer,
        'dir': 'nine',
        'template': '{note}_{dyn}_{rr}.wav',
        'dynamics': ['ff'],
        'velocity': {'ff': [121, 127]},
        'rr_block': 8,
    }
    nine_words = made('patch_nine_wide', [{**nine, 'velocity': {'ff': [1, 127]}, 'rr_block': 1}])[(0, 0)]
    # the eighth has the last block
    made(
        'patch_nine_eighth',
        [{**nine, 'stored_patch': one_word('nine8', nine_words, 'nine/A3_ff_8.wav', 'A3_ff_8')}],
        **versions,
    )
    try:
        made(
            'patch_refused',
            [{**nine, 'stored_patch': one_word('nine9', nine_words, 'nine/A3_ff_9.wav', 'A3_ff_9')}],
            **versions,
        )
    except ValueError as e:
        assert 'no key or velocity' in str(e), str(e)
    else:
        raise AssertionError('a ninth round robin, which no preset gives a block, taken in silence')
    refusals.append('no preset made from the layer')
    try:
        build(
            {
                'name': 'x',
                'target_rms': 0.05,
                'presets': [
                    {
                        'name': 'p',
                        'program': 0,
                        **versions,
                        'layers': [
                            {**layer, 'keys': [60, 62], 'stored_patch': good},
                            {**layer, 'stored_patch': good},
                        ],
                    }
                ],
            },
            root,
            work / 'patch_refused.sf2',
            patch_folder=folder,
        )
    except ValueError as e:
        assert 'no key or velocity' in str(e), str(e)
    else:
        raise AssertionError("a layer that cannot play the take let by on another layer's presets")
    refusals.append('each layer its own presets')
    twice = build(
        {
            'name': 'x',
            'target_rms': 0.05,
            'presets': [
                {
                    'name': 'p',
                    'program': 0,
                    **versions,
                    'layers': [{**layer, 'stored_patch': good}, {**layer, 'stored_patch': good}],
                }
            ],
        },
        root,
        work / 'patch_two_layers.sf2',
        patch_folder=folder,
    )
    # one take in two layers: one row, each bank once
    assert [r['banks'] for r in twice['derived'][0]['stored_patch']] == [[16, 32]], twice['derived']

    def misplaced(where):
        p = {'name': 'p', 'program': 0, 'layers': [dict(layer)]}
        s = {'name': 'x', 'target_rms': 0.05, 'presets': [p]}
        if where == 'recipe':
            s['stored_patch'] = good
        elif where == 'preset':
            p['stored_patch'] = good
        elif where == 'inside a layer':
            p['layers'][0]['envelope'] = {'stored_patch': good}
        else:
            p['dynamic_layers'] = {'bank': 16, 'stored_patch': good}
        return s

    for where in ('recipe', 'preset', 'deeper', 'inside a layer'):  # anywhere but a layer it would do nothing
        try:
            build(misplaced(where), root, work / 'patch_refused.sf2', patch_folder=folder)
        except ValueError as e:
            assert 'belongs on a layer' in str(e), str(e)
        else:
            raise AssertionError(f'a field on the {where}: a plain bank, in silence')
        refusals.append('placement')
    refused('names no take', patch('empty', {}))
    refused('was made for', good, rms=0.06, kind=StoredPatchMismatch)  # the recording stored at another level
    # the first layer's words are the second gain's
    refused('was made for', good, gain=near, kind=StoredPatchMismatch)
    flipped = plain['p_A3R'].copy()
    flipped[1000] += 1  # a channel one word away from its words
    refused(
        'was made for',
        patch(
            'one_word',
            {'p_A3.wav': second(before_sha256=hashlib.sha256(flipped.astype('<i2').tobytes()).hexdigest())},
        ),
        kind=StoredPatchMismatch,
    )
    # A wrong field on a later preset stops the build before the first preset's recordings are read.
    reader = sb.read_audio
    opened = []
    sb.read_audio = lambda *a, **k: (opened.append(a[0]), reader(*a, **k))[1]
    try:
        for bad in (
            {},
            None,
            {**good, 'digest': '0' * 64},
            {**good, 'file': 'absent.json'},
            patch('late_number', {'p_A3.wav': second(start=-1)}),
        ):
            try:
                made('patch_refused', [dict(layer), {**layer, 'stored_patch': bad}])
            except ValueError as e:
                assert 'stored_patch' in str(e) or '.json' in str(e), str(e)
            else:
                raise AssertionError(f'not refused: {bad}')
            refusals.append('before any recording')
    finally:
        sb.read_audio = reader
    assert not opened, (len(opened), 'recordings read before a wrong field was refused')
    last = len(plain['p_A3R']) - 1
    ends = made(
        'patch_end', [{**layer, 'stored_patch': patch('to_the_end', {'p_A3.wav': second(start=last, add=[1])})}]
    )[(0, 0)]['p_A3R']
    # a span may end on the last frame
    assert ends[last] == plain['p_A3R'][last] + 1 and np.array_equal(ends[:last], plain['p_A3R'][:last])
    refused('runs to frame', patch('past', {'p_A3.wav': second(start=last, add=[1, 1])}))
    refused('outside 16 bits', patch('over', {'p_A3.wav': second(start=int(np.argmax(plain['p_A3R'])), add=[32767])}))
    refused('outside 16 bits', patch('under', {'p_A3.wav': second(start=int(np.argmin(plain['p_A3R'])), add=[-32768])}))
    for bad in (
        {'add': [1.5]},
        {'add': [True]},
        {'add': []},
        {'add': [32768]},
        {'add': [-32769]},
        {'start': -1},
        {'start': 1.0},
        {'before_sha256': 'x'},
    ):
        refused('a list of whole numbers', patch('bad', {'p_A3.wav': second(**bad)}))
    assert not (work / 'patch_refused.sf2').exists()
    # Through the installer the same refusal names the take and says what to do about it, as a bank that misses its hash does.
    kept = sb.PATCH_FOLDER
    try:
        sb.PATCH_FOLDER = folder
        try:
            fb.build_bank(
                {'name': 'x', 'output_sha256': '0' * 64},
                {
                    'name': 'x',
                    'target_rms': 0.06,
                    'presets': [{'name': 'p', 'program': 0, 'layers': [{**layer, 'stored_patch': good}]}],
                },
                root,
                work / 'patch_installer.sf2',
                None,
            )
        except ValueError as e:
            assert all(s in str(e) for s in ('p_A3.wav', 'was made for', 'NumPy', 'Install the prebuilt bank')), str(e)
        else:
            raise AssertionError('the installer built on words the patch was not made for')
    finally:
        sb.PATCH_FOLDER = kept
    assert not (work / 'patch_installer.sf2').exists()
    return {
        'channels_patched': len(channels),
        'numbers': sum(len(d) for _, d in adds.values()),
        'refused': len(refusals),
    }


def the_steinway_patch_is_as_described(S):
    # The correction the vcsl recipe names, read as the build reads it: on the Steinway's layer alone, for its take at G#5
    # in three dynamics and two channels; nothing in the first 3 ms or from 0.35 s (at 44.1 kHz, frames 133 to 15,434);
    # each span starts and ends on a word it changes, and the numbers are as many as the notes on it count.
    from soundbank import PATCH_FOLDER, read_stored_patch

    spec = json.loads((PATCH_FOLDER / 'vcsl.json').read_text(encoding='utf-8'))
    fields = [(p['name'], l) for p in spec['presets'] for l in p['layers'] if 'stored_patch' in l]
    assert [name for name, _ in fields] == ['Grand Steinway B'], [name for name, _ in fields]
    layer = fields[0][1]
    takes = read_stored_patch(layer['stored_patch'])
    assert sorted(takes) == [f'{layer["dir"]}/JHPiano_NoSus_Close_G#5_vl{v}_rr1.wav' for v in (2, 3, 4)], sorted(takes)
    assert all(len(c) == 2 for c in takes.values())
    channels = [c for v in takes.values() for c in v]
    assert all(
        c['start'] >= 133 and c['start'] + len(c['add']) <= 15435 and c['add'][0] != 0 and c['add'][-1] != 0
        for c in channels
    )
    numbers, changed = sum(len(c['add']) for c in channels), sum(v != 0 for c in channels for v in c['add'])
    assert (numbers, changed) == (72529, 60694), (numbers, changed)
    # both of them words it changes
    first, last = min(c['start'] for c in channels), max(c['start'] + len(c['add']) - 1 for c in channels)
    assert (first, last) == (137, 12671), (first, last)
    return {
        'takes': len(takes),
        'numbers': numbers,
        'words_changed': changed,
        'first_frame': first,
        'last_frame': last,
    }


def take_from_plays_a_key_with_the_take_beside_it(S):
    # `take_from`: {"59": 57} leaves the take of root 59 out of the bank and gives its keys the take of root 57, moved up
    # two semitones.  The moved samples are the other take's stored words resampled (soundbank.moved_words), dynamic by
    # dynamic: at the left-out root's pitch, at the other take's level, without the left-out recording's own sound.  The
    # zones keep their keys, velocities, pan and root key and take the other take's fine tuning.  Every other sample is
    # the plain build's word for word, because the take left out still counts in the layer's levels.  A stored correction
    # of the other take is carried; a preset sharing the recordings without the field keeps them; the receipt names what
    # plays and what is left out; whatever cannot be carried out is refused, with no bank written; and the resampler gives
    # the same words on any machine (a fixed input, a fixed digest).
    work = S['work']
    import hashlib
    from musiclib import sf2
    from musiclib.model import digest
    from soundbank import MOVE_RATIOS, _moved, build, move_ratio, moved_words
    from fractions import Fraction

    root = work / 'take_from_source'
    folder = work / 'take_from_files'
    root.mkdir(parents=True, exist_ok=True)
    folder.mkdir(exist_ok=True)
    rate = 44100
    t = np.arange(rate) / rate
    hz = lambda key, cents=0.0: 440.0 * 2 ** ((key - 69 + cents / 100) / 12)
    one = lambda amp, f: amp * np.exp(-t * 3) * np.sin(2 * np.pi * f * t)
    tone = lambda key, amp, cents, mark: np.stack(
        [
            one(amp, hz(key, cents)) + one(mark, 8 * hz(key, cents)),
            one(0.8 * amp, hz(key, cents)) + one(mark, 8 * hz(key, cents)),
        ],
        1,
    )
    # Roots 57, 59 and 61 in two dynamics.  The take at 59 is the middle one in level (left out of the levels, the gains
    # of the other two would move), 9 cents flat where the take at 57 is 7 sharp, and carries an eighth partial of its own.
    for key, name, amp, cents, mark in (
        (57, 'A3', 0.40, 7.0, 0.0),
        (59, 'B3', 0.25, -9.0, 0.05),
        (61, 'C#4', 0.20, 0.0, 0.0),
    ):
        audio.write_wav(root / f't_{name}_ff.wav', tone(key, amp, cents, mark), rate)
        audio.write_wav(root / f't_{name}_pp.wav', tone(key, 0.3 * amp, cents, mark), rate)
    layer = {
        'dir': '.',
        'template': 't_{note}_{dyn}.wav',
        'dynamics': ['pp', 'ff'],
        'velocity': {'pp': [1, 80], 'ff': [81, 127]},
        'keys': [55, 64],
    }
    word = lambda bank, i: np.round(sf2.load_sample(bank, i).astype(np.float64) * 32768).astype(np.int64)

    # {(bank, program): {(root key, first velocity, pan): (keys, velocities, fine tuning, the sample's words,
    # attenuation)}}
    def zones(path):
        bank = sf2.read(path)
        out = {}
        for p in bank['presets']:
            here = out.setdefault((p['bank'], p['program']), {})
            for pz in p['zones']:
                for z in bank['instruments'][pz['target']]['zones'] if pz['target'] is not None else ():
                    if z['target'] is not None:
                        g = z['gens']
                        key = (g[58], g[44][0], g.get(17, 0))
                        assert key not in here, key
                        here[key] = (
                            tuple(g[43]),
                            tuple(g[44]),
                            g.get(52, 0),
                            word(bank, z['target']),
                            g.get(48, 0),
                        )
        return out

    receipts = {}

    def made(name, layers, **preset):
        receipts[name] = build(
            {
                'name': name,
                'target_rms': 0.05,
                'presets': [{'name': f'p{i}', 'program': i, 'layers': [l], **preset} for i, l in enumerate(layers)],
            },
            root,
            work / f'{name}.sf2',
            patch_folder=folder,
        )
        return zones(work / f'{name}.sf2')

    plain = made('take_plain', [layer])[(0, 0)]
    assert sorted({k[0] for k in plain}) == [57, 59, 61] and len(plain) == 12, sorted(plain)
    # each take's own fine tuning
    assert [plain[(k, 81, -500)][2] for k in (57, 59, 61)] == [-7, 9, 0], [
        plain[(k, 81, -500)][2] for k in (57, 59, 61)
    ]
    up, down = move_ratio(2)
    assert (up, down) == (3103, 3483) and move_ratio(-2) == (3483, 3103) and move_ratio(12) == (1, 2), (up, down)
    # each written ratio is the nearest fraction of numbers up to 4000, within 0.0005 cents
    for semis, ratio in MOVE_RATIOS.items():
        near = Fraction(2.0 ** (-semis / 12.0)).limit_denominator(4000)
        assert (
            ratio == (near.numerator, near.denominator)
            and abs(1200 * np.log2(ratio[1] / ratio[0]) - 100 * semis) < 5e-4
        ), (semis, ratio, near)
    assert sorted(MOVE_RATIOS) == list(range(1, 13))
    got = made('take_up', [{**layer, 'take_from': {'59': 57}}])[(0, 0)]
    assert set(got) == set(plain)
    for key, (keys, vels, fine, words, _) in got.items():
        was = plain[key]
        assert (keys, vels) == was[:2], key  # every zone keeps its keys and velocities
        # the other takes: word for word, the same tuning
        if key[0] != 59:
            assert fine == was[2] and np.array_equal(words, was[3]), key

    # the two channels of a stored take, moved together as the build moves them
    def as_moved(source, ratio=(up, down)):
        q = moved_words(np.stack([source[(-500,)], source[(500,)]], 1).astype(np.int16), *ratio, 'a take')
        return {-500: q[:, 0].astype(np.int64), 500: q[:, 1].astype(np.int64)}

    level = lambda w: 10 * np.log10(np.mean(w[: rate // 2].astype(np.float64) ** 2))

    def peak_hz(w, lo=100.0, hi=2000.0):
        n = len(w)
        spec = np.abs(np.fft.rfft(w.astype(np.float64) * np.hanning(n)))
        f = np.fft.rfftfreq(n, 1 / rate)
        band = (f >= lo) & (f <= hi)
        i = np.flatnonzero(band)[np.argmax(spec[band])]
        a, b, c = np.log(spec[i - 1 : i + 2])
        return f[i] + 0.5 * (a - c) / (a - 2 * b + c) * (f[1] - f[0])

    at = lambda w, f0: np.abs(
        np.sum(
            w[: rate // 2].astype(np.float64)
            * np.exp(-2j * np.pi * f0 * np.arange(rate // 2) / rate)
            * np.hanning(rate // 2)
        )
    )
    mark_hz = 8 * hz(59, -9.0)
    for vel in (1, 81):
        want = as_moved({(pan,): plain[(57, vel, pan)][3] for pan in (-500, 500)})
        for pan in (-500, 500):
            keys, vels, fine, words, _ = got[(59, vel, pan)]
            source = plain[(57, vel, pan)][3]
            old = plain[(59, vel, pan)][3]
            assert fine == -7, (vel, pan, fine)  # the tuning of the take that plays
            assert np.array_equal(words, want[pan]), (vel, pan)  # the other take's stored words, moved
            assert len(words) == ((len(source) - 1) * up) // down + 1, (len(words), len(source))
            # two semitones up
            assert abs(1200 * np.log2(peak_hz(words) / (peak_hz(source) * 2 ** (2 / 12)))) < 0.5, (
                vel,
                pan,
                peak_hz(words),
                peak_hz(source),
            )
            # at its level, over the same stretch of the take
            assert abs(level(words[: rate // 2 * up // down]) - level(source)) < 0.05, (
                vel,
                pan,
                level(words[: rate // 2 * up // down]),
                level(source),
            )
            # none of the left-out take's own partial
            assert at(old, mark_hz) > 100 * at(words, mark_hz), (vel, pan, at(old, mark_hz), at(words, mark_hz))
    rows = receipts['take_up']['files']
    moved_rows = [r for r in rows if r.get('take_from')]
    # the pitch the moved take sounds, not its source's
    assert all(abs(r['f0_hz'] - hz(57, 7.0) * down / up) < 0.5 for r in moved_rows), [r['f0_hz'] for r in moved_rows]
    assert sorted((r['file'], r['root_key'], r['serves_dynamic']) for r in moved_rows) == [
        ('t_A3_ff.wav', 59, 'ff'),
        ('t_A3_pp.wav', 59, 'pp'),
    ], moved_rows
    assert all(
        r['take_from']
        == {
            'root_key': 57,
            'semitones': 2,
            'frames': '3103/3483',
            'off_cents': 0.0001,
            'in_place_of': ['t_B3_ff.wav', 't_B3_pp.wav'],
        }
        and r['fine_tune_cents'] == -7
        and r['keys'] == [59, 60]
        for r in moved_rows
    ), moved_rows
    assert sorted(r['file'] for r in rows if 'take_from' in str(r.get('skipped'))) == [
        't_B3_ff.wav',
        't_B3_pp.wav',
    ], rows
    # no row says the left-out take plays
    assert not any(r['file'].startswith('t_B3') for r in rows if 'skipped' not in r), rows
    # Down as well as up: root 57 played by the take of 59, two semitones lower and longer.
    down_got = made('take_down', [{**layer, 'take_from': {'57': 59}}])[(0, 0)]
    for pan in (-500, 500):
        keys, vels, fine, words, _ = down_got[(57, 81, pan)]
        source = plain[(59, 81, pan)][3]
        assert fine == 9 and len(words) == ((len(source) - 1) * down) // up + 1, (fine, len(words))
        assert (
            abs(1200 * np.log2(peak_hz(words) / (peak_hz(source) * 2 ** (-2 / 12)))) < 0.5
            and abs(level(words[: rate // 2]) - level(source[: int(rate // 2 * up / down)])) < 0.3
        ), pan
        assert np.array_equal(down_got[(61, 81, pan)][3], plain[(61, 81, pan)][3]) and np.array_equal(
            down_got[(59, 81, pan)][3], plain[(59, 81, pan)][3]
        )
    # A stored correction of the take that plays is carried into the moved take; a preset sharing the recordings without
    # the fields keeps the plain build's samples, whichever comes first.
    adds = {-500: (100, [5, -13, 3, 0, 11]), 500: (400, [-2, 9])}
    channels = [
        {
            'before_sha256': hashlib.sha256(plain[(57, 81, pan)][3].astype('<i2').tobytes()).hexdigest(),
            'start': a,
            'add': d,
        }
        for pan, (a, d) in adds.items()
    ]
    doc = {'comment': 'a test', 'takes': {'t_A3_ff.wav': channels}}
    (folder / 'take_patch.json').write_text(json.dumps(doc), encoding='utf-8')
    field = {'file': 'take_patch.json', 'digest': digest(doc)}
    patched = {pan: plain[(57, 81, pan)][3].copy() for pan in (-500, 500)}
    for pan, (a, d) in adds.items():
        patched[pan][a : a + len(d)] += np.asarray(d)
    want = as_moved({(pan,): patched[pan] for pan in (-500, 500)})
    both = {**layer, 'take_from': {'59': 57}, 'stored_patch': field}
    for order, pair in enumerate(((both, dict(layer)), (dict(layer), both))):
        two = made(f'take_patched_{order}', list(pair))
        mine, other = two[(0, order)], two[(0, 1 - order)]
        for pan in (-500, 500):
            assert np.array_equal(mine[(57, 81, pan)][3], patched[pan]) and np.array_equal(
                mine[(59, 81, pan)][3], want[pan]
            ), (order, pan)
            # not the unpatched take moved
            assert not np.array_equal(mine[(59, 81, pan)][3], got[(59, 81, pan)][3]), (order, pan)
            assert all(np.array_equal(other[k][3], plain[k][3]) for k in plain), (order, pan)
        carried = [
            r['take_from'].get('carries_stored_patch')
            for r in receipts[f'take_patched_{order}']['files']
            if r.get('take_from')
        ]
        assert carried == [None, field['digest']], carried  # pp is not patched, ff is
    # Two gains that round alike: a plain build stores the first preset's words for both.  With the take left out of the
    # first preset, the second still gets those words, and a correction made for them still fits.
    near = 1 + 2e-7
    second = {**layer, 'gain': near}
    shared = made('take_near_plain', [dict(layer), second])
    alone = made('take_near_alone', [second])[(0, 0)]
    # the second plays the first's words
    assert all(np.array_equal(shared[(0, 1)][k][3], plain[k][3]) for k in plain)
    assert not np.array_equal(alone[(59, 81, -500)][3], plain[(59, 81, -500)][3])  # which are not its own
    left = made('take_near_left', [{**layer, 'take_from': {'59': 57}}, second])
    assert all(np.array_equal(left[(0, 1)][k][3], plain[k][3]) for k in plain)
    doc = {
        'comment': 'a test',
        'takes': {
            't_B3_ff.wav': [
                {**c, 'before_sha256': hashlib.sha256(plain[(59, 81, pan)][3].astype('<i2').tobytes()).hexdigest()}
                for c, pan in zip(channels, (-500, 500))
            ]
        },
    }
    (folder / 'take_near_patch.json').write_text(json.dumps(doc), encoding='utf-8')
    fits = made(
        'take_near_patched',
        [
            {**layer, 'take_from': {'59': 57}},
            {**second, 'stored_patch': {'file': 'take_near_patch.json', 'digest': digest(doc)}},
        ],
    )
    for pan, (a, d) in adds.items():
        want_b3 = plain[(59, 81, pan)][3].copy()
        want_b3[a : a + len(d)] += np.asarray(d)
        assert np.array_equal(fits[(0, 1)][(59, 81, pan)][3], want_b3), pan
    # A third preset after a corrected one and one that leaves the take out, all at gains that round alike: it still gets
    # the first preset's plain words, as in a build without the fields.
    order3 = made(
        'take_near_three',
        [
            {**layer, 'stored_patch': {'file': 'take_near_patch.json', 'digest': digest(doc)}},
            {**second, 'take_from': {'59': 57}},
            dict(second),
        ],
    )
    assert all(np.array_equal(order3[(0, 2)][k][3], plain[k][3]) for k in plain)
    # One take moved in two presets, with its correction in the first alone: each preset plays its own moved take.
    twice = made('take_two_sources', [both, {**layer, 'take_from': {'59': 57}}])
    for pan in (-500, 500):
        assert np.array_equal(twice[(0, 0)][(59, 81, pan)][3], want[pan]) and np.array_equal(
            twice[(0, 1)][(59, 81, pan)][3], got[(59, 81, pan)][3]
        ), pan
    # Round robins, on a layer stored at full scale: the left-out root's keys play every round robin of the other root
    # in its own block of velocities, each with its own tuning and words and with the lift its zones take back; a later
    # preset on the same recordings without the field is the plain build's.
    (root / 'more').mkdir(exist_ok=True)
    for name, key, amp, cents in (
        ('A3_ff_1', 57, 0.30, 7.0),
        ('A3_ff_2', 57, 0.27, 4.0),
        ('A3_ff_3', 57, 0.24, -3.0),
        ('B3_ff_1', 59, 0.25, -9.0),
        ('C#4_ff_1', 61, 0.20, 0.0),
    ):
        audio.write_wav(root / 'more' / f'{name}.wav', tone(key, amp, cents, 0.0), rate)
    robin = {
        'dir': 'more',
        'template': '{note}_{dyn}_{rr}.wav',
        'dynamics': ['ff'],
        'velocity': {'ff': [1, 127]},
        'keys': [55, 64],
        'rr_block': 8,
        'full_scale': True,
    }
    plain_rr = made('take_rr_plain', [robin])[(0, 0)]
    got_rr = made('take_rr', [{**robin, 'take_from': {'59': 57}}, dict(robin)])
    mine_rr, later_rr = got_rr[(0, 0)], got_rr[(0, 1)]
    of = lambda zs, key: sorted((v, pan) for k, v, pan in zs if k == key)
    assert len(of(plain_rr, 57)) > len(of(plain_rr, 59)) > 0 and of(mine_rr, 59) == of(plain_rr, 57), (
        of(plain_rr, 57),
        of(plain_rr, 59),
        of(mine_rr, 59),
    )
    # three tunings; every zone takes a lift back
    assert len({plain_rr[(57, v, pan)][2] for v, pan in of(plain_rr, 57)}) == 3 and all(
        plain_rr[k][4] > 0 for k in plain_rr
    )
    for v, pan in of(plain_rr, 57):
        src = plain_rr[(57, v, pan)]
        mov = mine_rr[(59, v, pan)]
        # under the left-out root's own keys
        assert mov[0] == plain_rr[(59,) + of(plain_rr, 59)[0]][0], (v, pan, mov[0])
        # its velocities, tuning and lift
        assert mov[1] == src[1] and mov[2] == src[2] and mov[4] == src[4], (
            v,
            pan,
            mov[1:3],
            mov[4],
            src[1:3],
            src[4],
        )
        pair = as_moved({(q,): plain_rr[(57, v, q)][3] for q in (-500, 500)})
        assert np.array_equal(mov[3], pair[pan]), (v, pan)
    assert all(
        mine_rr[k][1:3] == plain_rr[k][1:3]
        and mine_rr[k][4] == plain_rr[k][4]
        and np.array_equal(mine_rr[k][3], plain_rr[k][3])
        for k in plain_rr
        if k[0] != 59
    )
    assert set(later_rr) == set(plain_rr) and all(
        later_rr[k][1:3] == plain_rr[k][1:3]
        and later_rr[k][4] == plain_rr[k][4]
        and np.array_equal(later_rr[k][3], plain_rr[k][3])
        for k in plain_rr
    )
    # Twice the same file.
    made('take_again', [{**layer, 'take_from': {'59': 57}}])
    assert file_hash(work / 'take_up.sf2') != file_hash(work / 'take_plain.sf2')
    twin = build(
        {
            'name': 'take_up',
            'target_rms': 0.05,
            'presets': [{'name': 'p0', 'program': 0, 'layers': [{**layer, 'take_from': {'59': 57}}]}],
        },
        root,
        work / 'take_twin.sf2',
        patch_folder=folder,
    )
    assert twin['output']['sha256'] == receipts['take_up']['output']['sha256']
    # The resampler's words do not depend on the machine: a fixed input has this digest wherever it is run.
    fixed = np.random.default_rng(7).integers(-8000, 8001, size=(30000, 2)).astype(np.int16)
    digests = [
        hashlib.sha256(moved_words(fixed, *ratio, 'fixed').astype('<i2').tobytes()).hexdigest()
        for ratio in ((3103, 3483), (3483, 3103), (1, 2))
    ]
    # the resampler alone, before any rounding
    digests.append(hashlib.sha256(_moved(fixed[:, 0], 3103, 3483).astype('<f8').tobytes()).hexdigest())
    assert digests == FIXED_DIGESTS, digests
    # The words a moved take would be written as decide whether it fits 16 bits: its dither is under one step either
    # way and the words are rounded to the nearest, so a moved signal from -32767.5 to 32766.5 fits.  A take whose moved
    # peak lies just over 32766 is kept, not refused, and a tone a quarter of the rate (below) is still refused.
    # A tone faded in and out over 20 ms: a sudden start rings over its own peak when moved.
    tt = np.arange(30000) / rate
    fade = 0.5 - 0.5 * np.cos(np.pi * np.minimum(1.0, np.minimum(tt, tt[-1] - tt) / 0.02))
    for tenths in range(327655, 327675):
        near = np.round(tenths / 10 * fade * np.sin(2 * np.pi * 3001.0 * tt + 0.3)).astype(np.int16)[:, None]
        peak = _moved(near[:, 0].astype(np.float64), up, down)
        if 32766.0 < peak.max() <= 32766.5 and peak.min() >= -32767.5:
            break
    else:
        raise AssertionError('no tone found whose moved peak lies just over 32766')
    kept = moved_words(near, up, down, 'near the top')
    assert kept.dtype == np.int16 and len(kept) == ((len(near) - 1) * up) // down + 1, (kept.dtype, len(kept))
    # The bottom of the scale fits as its top does: words moved to exactly -32768 are kept, and a take whose dither would
    # carry one a step lower is refused (a bound of -32767 refused the first and passed every case above).
    low = np.zeros((9, 2), np.int16)
    low[4, 1], low[8, 0] = -32768, 1
    at_bottom = moved_words(low, 2, 1, 'at the bottom')
    assert int(at_bottom.min()) == -32768, int(at_bottom.min())
    low[8, 0] = 5  # another seed for the dither, which carries the same word to -32769
    try:
        moved_words(low, 2, 1, 'under the bottom')
    except ValueError:
        pass
    else:
        raise AssertionError('moved words under -32768 were kept')
    # A layer of two microphones: a left-out take's row in the receipt lists each microphone's file and hash, as a
    # played take's row does (the take's own `sha256` is then the digest of its microphones' hashes together).
    for mic in ('mic_a', 'mic_b'):
        (root / mic).mkdir(exist_ok=True)
        for key, name, amp, cents, mark in (
            (57, 'A3', 0.40, 7.0, 0.0),
            (59, 'B3', 0.25, -9.0, 0.05),
            (61, 'C#4', 0.20, 0.0, 0.0),
        ):
            audio.write_wav(
                root / mic / f't_{name}_ff.wav', tone(key, amp if mic == 'mic_a' else 0.6 * amp, cents, mark), rate
            )
    two = {
        'mics': [{'dir': 'mic_a'}, {'dir': 'mic_b', 'gain': 0.5}],
        'template': 't_{note}_{dyn}.wav',
        'dynamics': ['ff'],
        'velocity': {'ff': [1, 127]},
        'keys': [55, 64],
    }
    made('take_mics', [{**two, 'take_from': {'59': 57}}])
    left_rows = [r for r in receipts['take_mics']['files'] if 'take_from' in str(r.get('skipped'))]
    want_mics = sorted(
        (str((root / mic / 't_B3_ff.wav').relative_to(root)), file_hash(root / mic / 't_B3_ff.wav'))
        for mic in ('mic_a', 'mic_b')
    )
    assert (
        len(left_rows) == 1
        and sorted((m['file'], m['sha256']) for m in left_rows[0].get('microphones') or []) == want_mics
    ), left_rows
    # A root outside the layer's keys (C#4, key 61, beyond 55-60) is left out with each of its takes named, here a soft
    # one and a loud one, each row whole as a played take's: its file, its dynamic and round robin, its hash (the digest
    # of its microphones' hashes together) and each microphone's file, hash, gain and pan. The row of its key alone
    # named none.
    for mic in ('mic_a', 'mic_b'):
        for key, name, amp, cents, mark in (
            (57, 'A3', 0.40, 7.0, 0.0),
            (59, 'B3', 0.25, -9.0, 0.05),
            (61, 'C#4', 0.20, 0.0, 0.0),
        ):
            soft = 0.4 * (amp if mic == 'mic_a' else 0.6 * amp)
            audio.write_wav(root / mic / f't_{name}_pp.wav', tone(key, soft, cents, mark), rate)
    made(
        'outside_mics',
        [{**two, 'dynamics': ['pp', 'ff'], 'velocity': {'pp': [1, 63], 'ff': [64, 127]}, 'keys': [55, 60]}],
    )
    outside = [r for r in receipts['outside_mics']['files'] if r.get('skipped') == 'root outside layer key range']

    def left_out(dyn):
        takes = [(root / mic / f't_C#4_{dyn}.wav', gain) for mic, gain in (('mic_a', 1.0), ('mic_b', 0.5))]
        hashes = [file_hash(f) for f, _ in takes]
        return {
            'file': str(takes[0][0].relative_to(root)),
            'sha256': hashlib.sha256(''.join(hashes).encode()).hexdigest(),
            'root_key': 61,
            'dynamic': dyn,
            'round_robin': '1',
            'skipped': 'root outside layer key range',
            'microphones': [
                {'file': str(f.relative_to(root)), 'sha256': h, 'gain': g, 'pan': None}
                for (f, g), h in zip(takes, hashes)
            ],
        }

    assert outside == [left_out('pp'), left_out('ff')], outside
    # Refused, each for its own reason, with no bank written and, where the field itself is wrong, no recording read.
    refusals = []

    def refused(why, field, spec=None, **extra):
        try:
            if spec is None:
                made('take_refused', [{**layer, 'take_from': field, **extra}])
            else:
                build(spec, root, work / 'take_refused.sf2', patch_folder=folder)
        except ValueError as e:
            assert why in str(e), (why, str(e))
            refusals.append(why)
        else:
            raise AssertionError(f'built, where it should say: {why}')
        assert not (work / 'take_refused.sf2').exists(), why

    for bad in (
        [],
        {},
        {'59': '57'},
        {59: 57},
        {'59': 57.0},
        {'59': True},
        {'B3': 57},
        {'59': None},
        {'59': 57, '059': 61},
        {'059': 57},
    ):
        refused('`take_from` is {', bad)
    # before any recording is read: the root given here is not there to read
    for bad in ({'59': '57'}, {'59': 59}, {'59': 72}):
        try:
            build(
                {
                    'name': 'x',
                    'target_rms': 0.05,
                    'presets': [{'name': 'p', 'program': 0, 'layers': [{**layer, 'take_from': bad}]}],
                },
                work / 'take_from_no_such_root',
                work / 'take_refused.sf2',
                patch_folder=folder,
            )
        except ValueError as e:
            assert '`take_from`' in str(e), str(e)
            refusals.append('unread')
        else:
            raise AssertionError('built from a folder that is not there')
    refused('MIDI keys are 0 to 127', {'59': 128})
    refused('from itself', {'59': 59})
    refused('which is itself left out', {'59': 57, '57': 61})
    refused('12 at most', {'59': 72})
    refused('not the root of a take of this layer', {'60': 57})
    refused('not the root of a take of this layer', {'59': 58})
    refused("outside the layer's keys", {'61': 59}, keys=[55, 60])
    refused("outside the layer's keys", {'59': 61}, keys=[55, 60])
    refused('not for looped layers', {'59': 57}, loop='found')
    spec = lambda **preset: {
        'name': 'x',
        'target_rms': 0.05,
        'presets': [{'name': 'p', 'program': 0, 'layers': [{**layer, 'take_from': {'59': 57}}], **preset}],
    }
    refused('`dynamic_layers`', None, spec(dynamic_layers={'bank': 16}))
    for where, s in (
        ('the recipe', {**spec(), 'take_from': {'59': 57}}),
        (
            "preset 'p'",
            {
                'name': 'x',
                'target_rms': 0.05,
                'presets': [{'name': 'p', 'program': 0, 'take_from': {'59': 57}, 'layers': [dict(layer)]}],
            },
        ),
        (
            "preset 'p'",
            {
                'name': 'x',
                'target_rms': 0.05,
                'presets': [{'name': 'p', 'program': 0, 'layers': [{**layer, 'envelope': {'take_from': {'59': 57}}}]}],
            },
        ),
    ):
        refused(f'`take_from` belongs on a layer: {where}', None, s)
    doc = {
        'comment': 'a test',
        'takes': {
            't_B3_ff.wav': [
                {**c, 'before_sha256': hashlib.sha256(plain[(59, 81, pan)][3].astype('<i2').tobytes()).hexdigest()}
                for c, pan in zip(channels, (-500, 500))
            ]
        },
    }
    (folder / 'take_left_out.json').write_text(json.dumps(doc), encoding='utf-8')
    # a correction of the take that is left out
    refused('no key or velocity', {'59': 57}, stored_patch={'file': 'take_left_out.json', 'digest': digest(doc)})
    # A take stored at the top of the scale that overshoots between its samples when moved: refused, not clipped.
    (root / 'top').mkdir(exist_ok=True)
    n = np.arange(rate)
    # at a quarter of the rate its samples miss every crest
    quarter = np.sin(2 * np.pi * (rate / 4) * n / rate + np.pi / 4) * np.exp(-n / rate)
    for name, f in (('A3', None), ('B3', hz(59))):
        audio.write_wav(
            root / 'top' / f'f_{name}.wav', np.stack([quarter if f is None else 0.5 * one(1.0, f)] * 2, 1), rate
        )
    top = {
        'dir': 'top',
        'template': 'f_{note}.wav',
        'dynamics': ['default'],
        'velocity': {'default': [1, 127]},
        'keys': [55, 62],
        'pitch_check': False,
        'full_scale': True,
    }
    try:
        made('take_refused', [{**top, 'take_from': {'59': 57}}])
    except ValueError as e:
        assert 'would not fit 16 bits' in str(e), str(e)
        refusals.append('16 bits')
    else:
        raise AssertionError('a moved take beyond 16 bits was stored')
    assert not (work / 'take_refused.sf2').exists()
    return {'zones': len(got), 'moved': len(moved_rows), 'refused': len(refusals), 'ratio': f'{up}/{down}'}


def the_steinway_take_from_is_as_described(S):
    # The recipe of the vcsl bank: on the Steinway's layer alone, the keys of root 82 (A#5 and B5) play the take of root 80
    # (G#5), the take 0.9.1's stored correction is for; no other layer of the skill's recipes carries the field.
    from soundbank import PATCH_FOLDER, read_stored_patch, read_take_from

    found = []
    for path in sorted(PATCH_FOLDER.glob('*.json')):
        spec = json.loads(path.read_text(encoding='utf-8'))
        for p in spec.get('presets', []) if isinstance(spec, dict) else []:
            found += [(path.name, p['name'], l, p) for l in p['layers'] if 'take_from' in l]
    assert [(name, preset) for name, preset, _, _ in found] == [('vcsl.json', 'Grand Steinway B')], [
        (name, preset) for name, preset, _, _ in found
    ]
    layer, preset = found[0][2], found[0][3]
    assert read_take_from(layer, preset, 'the Steinway') == {82: 80}
    assert (
        layer['keys'][0] <= 80 < 82 <= layer['keys'][1] and not layer.get('loop') and not preset.get('dynamic_layers')
    )
    takes = read_stored_patch(layer['stored_patch'])
    # the correction is of the take that plays
    assert all('_G#5_' in name for name in takes) and not any('_A#5_' in name for name in takes), sorted(takes)
    return {'left_out_root': 82, 'plays_root': 80, 'semitones': 2}


def a_stroke_is_kept_from_just_before_it(S):
    # `"onset": "stroke"` keeps a take from 4 ms before its stroke where room sound lies 20 dB and more under
    # it (a pluck after 1.5 s of room, 30 dB down: kept from the pluck), keeps a take that sounds from its start (a
    # gong struck at once whose bloom peaks 400 ms later, its stroke 15 dB under the bloom: nothing cut), and the
    # spec takes `onset` as "stroke" and `swell` as true or a list of dynamics, nothing else
    import soundbank

    rate = 48000
    rng = np.random.default_rng(3)
    t = np.arange(int(3 * rate)) / rate
    room = 10 ** (-30 / 20) * 0.5 * rng.standard_normal(len(t))
    at = int(1.5 * rate)
    pluck = np.zeros(len(t))
    n = len(t) - at
    pluck[at:] = 0.5 * np.exp(-np.arange(n) / rate * 4) * np.sin(2 * np.pi * 110 * np.arange(n) / rate)
    start = soundbank.stroke(room + pluck, rate)
    assert abs(start - (at - int(0.004 * rate))) <= int(0.002 * rate), start / rate
    # the stroke at -15 dB, the top at 0.4 s
    bloom = 0.5 * np.sin(2 * np.pi * 200 * t) * np.minimum(1, (0.18 + t / 0.4)) * np.exp(-np.maximum(0, t - 0.4) * 2)
    assert soundbank.stroke(bloom, rate) == 0
    # never from inside the stroke: a 41 Hz pluck that reaches its loudest over 25 ms, whose zero crossings on
    # the way dip more than 12 dB on 1 ms, is kept from just before it (the first version kept it from 21 ms
    # inside, and cut 38 cello and 68 double-bass pizzicato recordings so: a pluck peaking in its first half-cycle did
    # not show it); a note sounding from the start with a louder knock at 450 ms is kept whole
    tt = np.arange(n) / rate
    low = np.zeros(len(t))
    low[at:] = 0.5 * np.minimum(1, tt / 0.025) * np.exp(-tt * 2) * np.sin(2 * np.pi * 41.2 * tt)
    s_low = soundbank.stroke(room + low, rate)
    assert at - int(0.006 * rate) <= s_low <= at + int(0.003 * rate), s_low / rate
    knock = 0.3 * np.exp(-t * 4) * np.sin(2 * np.pi * 220 * t) + 10 ** (-50 / 20) * rng.standard_normal(len(t))
    knock[int(0.45 * rate) : int(0.47 * rate)] += 0.6 * rng.standard_normal(int(0.02 * rate))
    assert soundbank.stroke(knock, rate) == 0
    # nor kept from an early sound far ahead of the stroke (the denoising left one at a loud gong's head, and the take
    # kept 280 ms of lead-in): the stroke is the last rise out of the room before the loudest
    early = room + pluck
    early[: int(0.04 * rate)] += 0.15 * rng.standard_normal(int(0.04 * rate))
    s_early = soundbank.stroke(early, rate)
    assert abs(s_early - (at - int(0.004 * rate))) <= int(0.002 * rate), s_early / rate
    # `"onset": "tone"`: a soft bell struck at 1.5 s under room noise with louder clicks before it, which the
    # broadband reading takes for the stroke; read in the band of the take's own pitch it is kept from before the
    # strike (by up to the window's length), never after it, also with a louder off-pitch knock 14 ms after the
    # strike; noise alone (no band 25 dB over its floor) reads None (stroke() then decides)
    f0 = 1500.0
    bell = np.zeros(len(t))
    bell[at:] = 0.2 * np.exp(-np.arange(n) / rate * 1.5) * np.sin(2 * np.pi * f0 * np.arange(n) / rate)
    bell[at : at + 30] += 0.15 * rng.standard_normal(30)
    noisy = 10 ** (-28 / 20) * rng.standard_normal(len(t))
    for c in (0.3, 0.9, 1.2):
        noisy[int(c * rate) : int(c * rate) + 40] += 0.3 * rng.standard_normal(40)
    pitch = 69 + 12 * np.log2(f0 / 440)
    found = soundbank.tone_stroke(noisy + bell, rate, pitch)
    assert found is not None and at - int(0.05 * rate) <= found <= at, found
    knocked = noisy + bell
    knocked[at + int(0.014 * rate) : at + int(0.016 * rate)] += 0.8 * rng.standard_normal(
        int(0.016 * rate) - int(0.014 * rate)
    )
    k_found = soundbank.tone_stroke(knocked, rate, pitch)
    assert k_found is not None and k_found <= at, k_found
    # and a weak sound at the bell's own pitch long before its strike (a soft G5 kept 6 s of lead-in so) is passed over
    bump = noisy + bell
    bump[int(0.1 * rate) : int(0.18 * rate)] += 0.02 * np.sin(
        2 * np.pi * f0 * np.arange(int(0.18 * rate) - int(0.1 * rate)) / rate
    )
    b_found = soundbank.tone_stroke(bump, rate, pitch)
    assert b_found is not None and at - int(0.05 * rate) <= b_found <= at, b_found
    assert soundbank.stroke(noisy + bell, rate) <= at
    assert soundbank.tone_stroke(noisy, rate, pitch) is None
    for bad in (
        {'onset': 'peak'},
        {'swell': 'yes'},
        {'swell': [1]},
        {'swell': ['']},
        {'swell': ['mf'], 'dynamics': ['pp', 'ff']},
    ):
        try:
            soundbank.step3_fields(bad, 'layer')
            raise AssertionError(bad)
        except ValueError:
            pass
    for good in (
        {'onset': 'stroke'},
        {'onset': 'tone'},
        {'swell': True},
        {'swell': ['pp', 'mf']},
        {'swell': ['pp'], 'dynamics': ['pp', 'ff']},
    ):
        soundbank.step3_fields(good, 'layer')
    return {
        'kept_from_s': round(start / rate, 3),
        'low_pluck_kept_from_s': round(s_low / rate, 4),
        'tone_kept_from_s': round(found / rate, 3),
    }


def preset_list_matches_the_banks(S):
    # what `instruments` reads from each configured bank against references/soundbank-presets.md, row
    # by row: the same keys (a sharp and its flat alike; drum kits by MIDI number) for every preset the list gives.
    config = S['config']
    from musiclib import instruments as ins, sf2

    norm = lambda s: s.replace('–', '-').replace('♯', '#').replace('♭', 'b')
    flat = lambda k: ins.note(k)
    sharp = lambda k: f'{["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"][k % 12]}{k // 12 - 1}'
    banks = ins.banks(config)
    checked = 0
    rows = ins.documented()
    # the list itself is read: a table it no longer parsed would check nothing
    assert len(rows) >= 60, len(rows)
    # Each row of a bank this setup has: one with the default bank alone (bootstrap.py --system, as CI's Ubuntu and
    # macOS jobs) has none of the listed banks, and the check asked for 60 rows and the strings there
    for (name, b, pr), row in rows.items():
        if name not in banks:
            continue
        bank = sf2.read(banks[name])
        preset = next(x for x in bank['presets'] if x['bank'] == b and x['program'] == pr)
        keys, _ = ins.measured(bank, preset)
        lo, hi = min(keys), max(keys)
        assert norm(row['keys']) in (f'{flat(lo)}-{flat(hi)}', f'{sharp(lo)}-{sharp(hi)}', f'{lo}-{hi}'), (
            name,
            b,
            pr,
            row,
            lo,
            hi,
        )
        checked += 1
    if 'iowa_strings' in banks:
        found = ins.search(config, ['violin'])
        assert any(
            r['bank'] == 'iowa_strings' and r['patch'] == {'bank': 0, 'program': 40} and r['keys'] == 'G3-B7'
            for r in found['presets']
        )
    return {'rows_checked': checked}


def flac_sources_decode_within_a_limit(S):
    # A FLAC source is decoded to at most a second past soundbank.MAX_SOURCE_SECONDS and refused when longer,
    # so the temporary WAV stays bounded whatever the file holds (here with the limit set to 2 s).
    config, work = S['config'], S['work']
    import soundbank

    cfg = audio.load_config(config)
    wav = work / 'three_seconds.wav'
    audio.write_wav(wav, np.zeros((3 * audio.RATE, 2), dtype=np.float32))
    audio.ffmpeg(cfg, ['-i', wav, '-c:a', 'flac', work / 'three_seconds.flac'], work / 'logs_flac', 'to_flac')
    x, _ = soundbank.read_audio(work / 'three_seconds.flac', cfg['ffmpeg']['path'])
    assert len(x) == 3 * audio.RATE, len(x)
    limit = soundbank.MAX_SOURCE_SECONDS
    try:
        soundbank.MAX_SOURCE_SECONDS = 2
        try:
            soundbank.read_audio(work / 'three_seconds.flac', cfg['ffmpeg']['path'])
            raise AssertionError('a FLAC over the limit was read')
        except ValueError as e:
            assert 'cut it first' in str(e), e
    finally:
        soundbank.MAX_SOURCE_SECONDS = limit
    return {'limit_s': limit}


def struck_and_plucked_iowa_takes_sound_at_their_stroke(S):
    # every struck or plucked take of the University of Iowa banks (a take that rises from its onset to
    # its loudest within 40 ms and is 12 dB down a second later) sounds within 60 ms of where its zone starts it,
    # the onset being its first 1 ms within 12 dB of its loudest; a layer its spec marks `swell` (a tam-tam, a
    # gong's bloom) is left out.  The recordings keep room sound between notes, which left 55 of the cello's
    # pizzicato takes up to 3.9 s late.  A layer marked `"onset": "tone"` (the bells and
    # crotales, struck so softly at pp that the room stands as loud as the stroke across the band) is read in the
    # band of each take's own pitch (+-3%, as soundbank.tone_stroke): where its band last rose out of 30 ms under its
    # own floor + min(20 dB, half its range) before its loudest (the floor its 10th percentile before the loudest)
    # lies in a window centred within 60 ms of the start (a weak sound at the note's pitch seconds ahead of its
    # strike does not pass it); the broadband reading passed 38 of these takes late by up to 12.5 s, the stroke being buried in the
    # room's noise.  (Not "within 12 dB of its loudest": a soft crotale's partial grows for 300 to 500 ms after its
    # stroke, which is the instrument's, not lateness.)  A take is read once, both halves of a stereo pair, from
    # where its zone starts it, decoded where the bank is a lite edition (the check read an SF3's Ogg bytes
    # as PCM and stopped on every lite Iowa install); a tone take whose band stands less than 25 dB over its floor
    # (a short take ringing throughout) takes the broadband reading.
    config = S['config']
    from musiclib import sf2

    cfg = audio.load_config(config)
    late, read, pitched = [], 0, 0
    ffmpeg = cfg['ffmpeg']['path']
    for name in ('iowa_strings', 'iowa_perc'):
        if name not in cfg.get('soundfonts', {}):
            continue
        spec = json.loads((SCRIPTS.parent / 'references' / 'soundbanks' / f'{name}.json').read_text(encoding='utf-8'))
        bank = sf2.read(cfg['soundfonts'][name]['path'])
        seen = set()
        layers = {(p.get('bank', 0), p['program']): p['layers'] for p in spec['presets']}
        for p in bank['presets']:
            own = layers.get((p['bank'], p['program']))
            if own is None:
                continue  # a dynamic-layer or legato copy of a preset is checked with it
            for pz in p['zones']:
                if pz['target'] is None:
                    continue
                for iz in bank['instruments'][pz['target']]['zones']:
                    i = iz['target']
                    off = max(0, iz['gens'].get(0, 0) + 32768 * iz['gens'].get(4, 0))
                    if i is None or (i, off) in seen:
                        continue  # a take read once for each start a zone gives it
                    seen.add((i, off))
                    smp = bank['samples'][i]
                    layer = (
                        next(
                            (l for l in own if l.get('keys', [0, 127])[0] <= smp['root'] <= l.get('keys', [0, 127])[1]),
                            own[0],
                        )
                        if len(own) > 1
                        else own[0]
                    )
                    dyn = next((d for d in layer.get('dynamics', []) if f'_{d}_' in smp['name']), None)
                    sw = layer.get('swell', False)
                    if sw is True or (isinstance(sw, list) and dyn in sw):
                        continue
                    x = np.asarray(sf2.load_sample(bank, i, ffmpeg), dtype=np.float64)[off:]
                    ms = max(1, smp['rate'] // 1000)
                    n = len(x) // ms
                    if n < 2:
                        continue
                    if layer.get('onset') == 'tone':
                        root = iz['gens'].get(58, -1)
                        root = smp['root'] if root < 0 else root
                        f0 = 440 * 2 ** ((root - iz['gens'].get(51, 0) - iz['gens'].get(52, 0) / 100 - 69) / 12)
                        size, hop = (2048 if f0 < 1000 else 1024), 64
                        freqs = np.fft.rfftfreq(size, 1 / smp['rate'])
                        band = (freqs > 0.97 * f0) & (freqs < 1.03 * f0)
                        frames = 1 + (len(x) - size) // hop
                        tone = (
                            np.concatenate(
                                [
                                    10
                                    * np.log10(
                                        (
                                            np.abs(
                                                np.fft.rfft(
                                                    x[
                                                        np.arange(size)[None, :]
                                                        + hop * np.arange(a, min(frames, a + 1024))[:, None]
                                                    ]
                                                    * np.hanning(size),
                                                    axis=1,
                                                )
                                            )[:, band]
                                            ** 2
                                        ).sum(axis=1)
                                        + 1e-24
                                    )
                                    for a in range(0, frames, 1024)
                                ]
                            )
                            if frames >= 2
                            else np.zeros(1)
                        )
                        # (the floor also from the whole take: a take kept from just before its strike holds its band
                        # near its loudest from the first windows on, and the windows before the loudest hold no floor)
                        kt = int(np.argmax(tone))
                        fl = min(
                            float(np.percentile(tone[:kt], 10)) if kt > 10 else 1e9,
                            float(np.percentile(tone, 10)),
                        )
                        if tone[kt] - fl >= 25:
                            under = tone[: kt + 1] < fl + min(20.0, 0.5 * (tone[kt] - fl))
                            gap = max(1, int(0.03 * smp['rate'] / hop))
                            run = rise = 0
                            # where the band last rose out of 30 ms under it before its loudest
                            for j in range(kt - 1, -1, -1):
                                run = run + 1 if under[j] else 0
                                if run >= gap:
                                    rise = j + run
                                    break
                            at = (rise * hop + size / 2) / smp['rate'] * 1000
                            pitched += 1
                            # and the band first within 12 dB of its loudest within 150 ms: a strike after a weak sound at
                            # its pitch that never falls quiet has no last rise to read (847 ms, passed)
                            near = (int(np.flatnonzero(tone >= tone[kt] - 12)[0]) * hop + size / 2) / smp['rate'] * 1000
                            if at > 60 or near > 150:
                                late.append(
                                    (
                                        name,
                                        f'{p["bank"]}:{p["program"]}',
                                        smp['name'],
                                        round(max(at, near if near > 150 else 0)),
                                    )
                                )
                            continue
                    lev = 20 * np.log10(np.sqrt(np.mean(x[: n * ms].reshape(n, ms) ** 2, axis=1)) + 1e-12)
                    k = int(np.argmax(lev))
                    onset = int(np.flatnonzero(lev >= lev[k] - 12)[0])
                    later = min(n - 1, k + 1000)
                    tail = float(np.median(lev[max(k + 1, later - 20) : later + 1])) if later > k else lev[k]
                    if not (k - onset <= 40 and lev[k] - tail >= 12):
                        continue
                    read += 1
                    if onset > 60:
                        late.append((name, f'{p["bank"]}:{p["program"]}', smp['name'], onset))
    assert not late, (len(set(late)), 'late; the latest:', sorted(set(late), key=lambda r: -r[3])[:20])
    # a configured Iowa bank whose takes the check could not read tested nothing
    assert read + pitched > 0 or not any(n in cfg.get('soundfonts', {}) for n in ('iowa_strings', 'iowa_perc')), (
        'no take read'
    )
    return {'struck_or_plucked_takes': read, 'read_by_their_pitch': pitched}


# The checks of this area by name: CHECKS whatever the configuration, CONFIG_CHECKS only with one.
CHECKS = {
    'sf2_writer_reader_roundtrip': sf2_roundtrip,
    'sf2_inventory_reports_keys_layers_seconds_and_loops': sf2_inventory,
    'soundbank_builds_a_kit_with_microphones_and_choke': kit_build,
    'soundbank_keeps_recorded_loops_and_evens_takes': loop_build,
    'soundbank_levels_every_dynamic_of_a_note_together': across_levels,
    'soundbank_builds_dynamic_layers_and_legato_presets': expressive_bank,
    'soundbank_ring_db_keeps_each_take_to_its_own_decay': ring_cut,
    'soundbank_denoise_keeps_each_layers_partials': denoise_keeps_each_layers_partials,
    'split_finds_each_note_of_a_chromatic_run': split_run,
    'split_reads_a_high_passed_copy_and_leaves_out_takes': split_highpass,
    'a_soft_take_made_from_the_loud_one': soft_take_from_the_loud_one,
    'settled_bands_are_closed_once': settled_bands_are_closed_once,
    'full_scale_storage_keeps_the_level_heard': full_scale_keeps_the_level,
    'stored_patch_changes_the_named_take_alone': stored_patch_changes_the_named_take_alone,
    'the_steinway_patch_is_as_described': the_steinway_patch_is_as_described,
    'soundbank_tunes_split_notes_and_quiets_borrowed_dynamics': split_bank,
    'noise_reduction_lowers_hiss_and_keeps_the_note': noise_reduction,
    'click_repair_takes_out_a_knock_and_keeps_the_ring': click_repair,
    'denoise_keeps_a_soft_low_note_out_of_the_rumble': denoise_keeps_low_partials,
    'noise_profile_reads_gated_and_breathy_recordings': noise_profile,
    'split_keeps_the_note_not_its_faint_ring': split_ignores_faint_rings,
    'a_cut_manifest_writes_only_inside_its_folder': files_stay_inside,
    'wav_readers_decode_each_encoding_and_keep_their_header_rules': wav_readers,
    'wav_readers_keep_their_policies_on_the_same_bytes': wav_policies_side_by_side,
    'bank_files_named_by_template': bank_files_named_by_template,
    'bank_build_opens_no_link_below_its_root': bank_build_opens_no_link_below_its_root,
    'bank_cut_checks_each_span_first': bank_cut_checks_each_span_first,
    'aiff_reader_walks_headers_and_refuses_what_it_cannot_hold': aiff_reader_walks_headers_and_refuses_what_it_cannot_hold,
    'sounds_search_names_what_it_does_not_know': sounds_search_names_what_it_does_not_know,
    'instruments_reads_keys_and_layers_from_the_bank': instruments_reads_keys_and_layers_from_the_bank,
    'config_taken_from_music_skill_config': config_taken_from_music_skill_config,
    'motion_reads_what_a_held_note_does': motion_reads_what_a_held_note_does,
    'sounds_without_leaves_out_whole_words': sounds_without_leaves_out_whole_words,
    'own_folder_and_sfz_build_banks': own_folder_and_sfz_build_banks,
    'aiff_reader_decodes_each_kind_it_takes': aiff_reader,
    'flac_source_must_be_flac': flac_source_must_be_flac,
    'soundfont_tables_must_hold_together': soundfont_tables_must_hold_together,
    'sf2_tables_are_refused_by_their_size': sf2_tables_by_their_size,
    'sf2_tables_may_end_without_their_terminal_records': sf2_tables_without_terminal_records,
    'sf2_reader_refuses_early_and_keeps_its_forms': sf2_reader_refuses_early_and_keeps_its_forms,
    'a_stroke_is_kept_from_just_before_it': a_stroke_is_kept_from_just_before_it,
    'take_from_plays_a_key_with_the_take_beside_it': take_from_plays_a_key_with_the_take_beside_it,
    'the_steinway_take_from_is_as_described': the_steinway_take_from_is_as_described,
}
CONFIG_CHECKS = {
    'preset_list_keys_match_the_banks': preset_list_matches_the_banks,
    'flac_sources_decode_within_a_limit': flac_sources_decode_within_a_limit,
    'struck_and_plucked_iowa_takes_sound_at_their_stroke': struck_and_plucked_iowa_takes_sound_at_their_stroke,
}
