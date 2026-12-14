"""A part's raw take, made: the choice of its engine and what that engine is given, and a part whose notes play backwards.

What shapes a raw take must stand in its cache key.  render.SYNTHESIS starts from this module, and its closure
(render.module_closure) is this module with all it imports, so a change of any code here or there is a new key.  What
render.py does of its own, from finding the take missing to writing it, only names the file.  An sfizz and a VST3 part
are called from render.py: their keys name sfizz.py and vst3.py, which would enter every part's if they were imported
here."""

import numpy as np

from . import audio, drums, layered, midi, strung, surge, synth, variation
from .played import save_json

# the reversed ring starts from its level at the note's end: a 20 ms fade-in keeps it from clicking
REVERSE_FADE_S = 0.02


def reversed_notes(p, t, clock, cfg, font, folder, out):
    """A sampled part whose notes play backwards (`reverse: true`): each note rendered alone at its written time, held
    for its written length, on the beat (no timing deviation) and at full gate, and the first `duration` of its sound,
    attack and ring, reversed into the span the note sat in, so it swells and stops on the note's end: a crash cymbal
    reversed into a downbeat, as tape reversal made it.  A note held longer takes more of the ring.  Swing, the part's
    offset, bends and controllers are left out: the reversed sound fills the written span exactly."""
    frames = round((clock.end + clock.tail) * audio.RATE)
    mix = np.zeros((frames, 2), dtype=np.float64)
    fade = max(1, round(REVERSE_FADE_S * audio.RATE))
    for k, n in enumerate(sorted(t['notes'], key=lambda n: (n['on'], n['id']))):
        played = {**t['performance']['notes'][n['id']], 'timing_ms': 0, 'gate': 1.0}
        perf = {k2: v for k2, v in t['performance'].items() if k2 not in ('swing', 'offset_ms', 'bend', 'cc')}
        one = {**t, 'notes': [n], 'performance': {**perf, 'notes': {n['id']: played}, 'cc': []}}
        mid, wav = folder / f'reverse_{k}.mid', folder / f'reverse_{k}.wav'
        midi.write(p, mid, [one], single_stem=True, render=True)
        audio.fluidsynth(cfg, font['path'], mid, wav, folder, label=f'fluidsynth_reverse_{k}')
        x, _ = audio.read_wav(wav)
        a = round(clock.seconds(n['on']) * audio.RATE)
        b = min(frames, round(clock.seconds(n['on'] + n['duration']) * audio.RATE))
        seg = np.array(x[a:b], dtype=np.float64)[::-1]
        del x
        ramp = np.linspace(0, 1, min(fade, len(seg)))[:, None]
        seg[: len(ramp)] *= ramp
        mix[a : a + len(seg)] += seg
        for f in (mid, wav):
            f.unlink()
    audio.write_wav(out, mix.astype(np.float32))


def make(p, t, clock, cfg, font, folder, out, frames, plays=None):
    """The take of part `t` into the new file `out`, its working files and its records (strung.json, layered.json,
    surge.json) in `folder`, the part's cache entry.  Returns whether the take may be kept under the part's key: not the
    fallback's of a Surge XT part that the plugin, which the key says plays it (`plays`, surge.dependencies), failed to
    play this once."""
    engine, perf = t['engine'], t['performance']
    if not t['notes']:
        audio.write_wav(out, np.zeros((frames, 2), dtype=np.float32))
        if t.get('strings'):
            save_json(folder / 'strung.json', strung.empty())
    elif engine == 'soundfont' and t.get('reverse'):
        reversed_notes(p, t, clock, cfg, font, folder, out)
    elif engine == 'soundfont' and t.get('strings'):
        # Played by string (musiclib/strung.py): passes of the ordinary synthesis, summed.
        save_json(folder / 'strung.json', strung.render(p, t, clock, cfg, font, folder, out))
    elif engine == 'soundfont' and layered.wanted(t):
        layered.render(p, t, clock, cfg, font, folder, out)
    elif engine == 'soundfont':
        # The synthesis MIDI applies the track's render patch/key map; the exported part MIDI does not.
        patch = t.get('patch') or {'bank': t.get('bank', 0), 'program': t.get('program', 0)}
        preset = font['path'], patch.get('bank', 0), patch.get('program', 0)
        keys = variation.key_samples(*preset) if perf.get('round_robin') else None
        # Each hit of a drum part takes one of the bank's recorded takes unless round_robin is set false.
        takes = t.get('drums') and perf.get('round_robin', True) is not False
        cycles = variation.velocity_cycles(*preset) if takes else None
        synth_midi = folder / 'synth.mid'
        midi.write(p, synth_midi, [t], single_stem=True, render=True, keys=keys, cycles=cycles)
        audio.fluidsynth(cfg, font['path'], synth_midi, out, folder)
    elif engine == 'additive':
        audio.synthesize(p, t, out)
    elif engine == 'synth':
        synth.render(p, t, out, clock)
    elif engine == 'surge':
        return _surge(p, t, clock, cfg, folder, out, plays)
    elif engine == 'drum_synth':
        drums.render(p, t, out, clock)
    else:
        audio.noise_fx(p, t, out)
    return True


def _surge(p, t, clock, cfg, folder, out, plays):
    """A Surge XT part: the plugin where it is installed, otherwise the part's fallback preset on the built-in synth."""
    played, kept = {'preset': t['surge']['preset']}, True
    try:
        played.update(surge.render(p, t, out, folder, cfg) or {})
        played['rendered_with'] = 'Surge XT'
    except surge.Unavailable as e:
        fallback = surge.fallback_track(t)
        synth.render(p, fallback, out, clock)
        played.update(rendered_with='built-in synth', fallback=fallback['synth']['preset'], reason=str(e))
        # Surge XT was there to play it and failed this time: the fallback's take serves this render and is not kept
        # under the plugin's key (no receipt), so the next render tries the plugin again; the receipt says what was
        # expected and what played.
        if plays == 'Surge XT':
            kept = False
            played.update(
                expected='Surge XT', not_kept='the plugin failed for the moment; the next render tries it again'
            )
    save_json(folder / 'surge.json', played)
    return kept
