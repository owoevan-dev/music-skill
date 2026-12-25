"""selfcheck.py's checks of one area. A part that plays audio files: its form, its files and their place,
its spans on the played clock, its take and its level.

Each check is a function of S, named in CHECKS (whatever the configuration) or CONFIG_CHECKS (only with one); S holds
selfcheck.checks' work folder, configuration, judging helpers and bank fixture.  Paths are the scripts folder's
(SCRIPTS)."""

import copy
import importlib.util
import json
import os
import re
import struct
import subprocess
import sys
from pathlib import Path

import numpy as np
from musiclib.model import save_json, validate

SCRIPTS = Path(__file__).resolve().parents[1]  # the skill's scripts folder, selfcheck.py's own
RATE = 48000


def write_wav(path, x, rate=RATE, bits=32):
    """A WAV as a recording or another tool writes one: float32 at any rate, or 16-bit PCM; mono or stereo."""
    x = np.asarray(x, dtype=np.float64)
    x = x[:, None] if x.ndim == 1 else x
    ch = x.shape[1]
    if bits == 16:
        raw = np.clip(np.round(x * 32767), -32768, 32767).astype('<i2').tobytes()
        tag = 1
    else:
        raw = x.astype('<f4').tobytes()
        tag = 3
    fmt = struct.pack('<HHIIHH', tag, ch, rate, rate * ch * bits // 8, ch * bits // 8, bits)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_bytes(
        b'RIFF'
        + struct.pack('<I', 36 + len(raw))
        + b'WAVEfmt '
        + struct.pack('<I', 16)
        + fmt
        + b'data'
        + struct.pack('<I', len(raw))
        + raw
    )
    return Path(path)


def tone(seconds, freq, rate=RATE, level=0.3):
    t = np.arange(int(seconds * rate)) / rate
    y = level * np.sin(2 * np.pi * freq * t) * np.minimum(1, t / 0.005)
    return np.stack([y, y], axis=1)


def _flac_frames(frames, rate, size, varied, first):
    """The frames of a FLAC of `frames` samples, `size` to each but the last, numbered from `first`, or by their samples
    where `varied`: the header of each as RFC 9639 (9.1) lays it out, its checksum, and for its sound a few bytes, two
    of them a frame's first two and the rest no header."""
    out = []
    code, more = {44100: (9, b''), 48000: (10, b'')}.get(rate, (13, struct.pack('>H', rate % 65536)))
    for k, at in enumerate(range(0, frames, size)):
        n, number = min(size, frames - at), first + (at if varied else k)
        if number < 128:
            coded = bytes([number])
        else:  # as UTF-8 codes a character, and on to seven bytes
            long = next(i for i in range(2, 8) if number < 1 << 5 * i + 1)
            coded = bytes([0xFF00 >> long & 0xFF | number >> 6 * (long - 1)])
            coded += bytes(0x80 | number >> 6 * i & 0x3F for i in range(long - 2, -1, -1))
        kind = {192: 1, 576: 2, 1152: 3, 2304: 4, 4608: 5, **{1 << i: i for i in range(8, 16)}}.get(n, 6 + (n > 256))
        told = {6: struct.pack('>B', (n - 1) % 256), 7: struct.pack('>H', n - 1)}.get(kind, b'')
        head = bytes([0xFF, 0xF8 | varied, kind << 4 | code, 0x18]) + coded + told + more
        crc = 0
        for bit in (byte >> i & 1 for byte in head for i in range(7, -1, -1)):
            crc = (crc << 1 ^ (7 if crc >> 7 ^ bit else 0)) & 0xFF
        out.append(head + bytes([crc]) + b'\xff' + head[1:4] + bytes(9))
    return out


def _ogg(heads, packets, end, moved=0, lost=None, over=False, segments=7):
    """An Ogg of one stream (RFC 3533, 6): its headers `heads`, the first on a page of its own, then `packets`, each
    (its bytes, the samples up to its end), `segments` of 255 bytes at most to a page, so that packets go on over pages;
    the last page is flagged as the stream's end, `end` its position.  `moved`: by how much every position of its sound
    is other than what it holds (as where it was cut out of a longer one); `lost`: a page of its sound left out; `over`:
    a page after its end."""
    pages = []
    for group in ([(heads[0], 0)], [(x, 0) for x in heads[1:]], [(x, at + moved) for x, at in packets]):
        parts = [
            (x[i : i + 255], at if i + 255 > len(x) else None) for x, at in group for i in range(0, len(x) + 1, 255)
        ]
        pages += [parts[i : i + segments] for i in range(0, len(parts), segments)]
    pages += pages[-1:] * over
    out = []
    for k, page in enumerate(pages):
        at = [at for _, at in page if at is not None]
        last = k == len(pages) - 1 - over
        flags = (k > 0 and pages[k - 1][-1][1] is None) | 2 * (not k) | 4 * last
        out.append(b'OggS' + struct.pack('<BBqIII', 0, flags, end + moved if last else at[-1] if at else -1, 7, k, 0))
        out[-1] += bytes([len(page), *(len(x) for x, _ in page)]) + b''.join(x for x, _ in page)
    if lost is not None:
        del out[lost]
    return b''.join(out)


OPUS = (  # the first bytes of a packet of Opus, and the samples at 48 kHz it holds (RFC 6716, 3.1 and 3.2)
    (b'\xf8', 960),
    (b'\x18', 2880),
    (b'\x80', 120),
    (b'\x60', 480),
    (b'\x69', 1920),
    (b'\xfa', 1920),
    (b'\xfb\x03', 2880),
    (b'\x08', 960),
    (b'\x88', 240),
    (b'\x00', 480),
    (b'\x90', 480),
    (b'\x10', 1920),
)


def headed(path, frames, rate=44100, skip=0, count=None, size=4096, varied=False, first=0, less=0, **ogg):
    """A FLAC, an Ogg (Vorbis, or Opus or FLAC where `path` says so) or an MP3 of `frames`, built as its format's
    standard lays it out, with no sound in it.  A FLAC tells that it holds `count` where given, its frames as
    _flac_frames makes them; an Ogg as _ogg does (`ogg`), the place of its end `less` than it holds; of an MP3, `skip`
    samples are the delay and padding its encoder notes (None: it notes neither, nor the number of its frames)."""
    path = Path(path)
    word = rate << 44 | 1 << 41 | 15 << 36 | (frames if count is None else count)
    info = bytes(10) + word.to_bytes(8, 'big') + bytes(16)
    if path.suffix == '.flac':
        data = b'fLaC' + bytes([0, 0, 0, 34]) + info + bytes([0x81, 0, 0, 20]) + b'\xff' * 20  # (a block of padding)
        data += b''.join(_flac_frames(frames, rate, size, varied, first))
    elif path.suffix == '.ogg':
        held, packets, before = 0, [], 0
        if 'opus' in path.name:
            heads = [b'OpusHead' + struct.pack('<BBHIhB', 1, 2, 312, rate, 0, 0), b'OpusTags' + bytes(300)]
            frames += 312
            while held < frames:
                start, n = OPUS[len(packets) % len(OPUS)]
                held += n
                packets.append((start + bytes(200), held))
        elif 'flac' in path.name:
            heads = [b'\x7fFLAC\x01\x00\x00\x01fLaC' + bytes([0, 0, 0, 34]) + info, bytes([0x84, 0, 0, 8]) + bytes(8)]
            for x in _flac_frames(frames, rate, size, varied, first):
                held = min(frames, held + size)
                packets.append((x, held))
        else:  # Vorbis: blocks of 256 and of 2048, by the two modes at the end of its setup (Vorbis I, 4.2)
            modes, setup = (1, 0, 1), int.from_bytes(b'\x05vorbis' + b'\xff' * 600, 'little')
            at = 8 * 607
            setup, at = setup | len(modes) - 1 << at, at + 6
            for long in modes:
                setup, at = setup | long << at, at + 41
            heads = [b'\x01vorbis' + struct.pack('<IBIiii', 0, 2, rate, 0, 0, 0) + bytes([0xB8, 1])]
            heads += [b'\x03vorbis' + bytes(500), (setup | 1 << at).to_bytes(at // 8 + 1, 'little')]
            while held < frames:
                mode = (0, 0, 1, 1, 2, 0)[len(packets) % 6]
                now = (256, 2048)[modes[mode]]
                held, before = held + ((before + now) // 4 if before else 0), now
                packets.append((bytes([mode << 1]) + bytes(400), held))
        data = _ogg(heads, packets, frames - less, **ogg)
    else:
        frame = b'\xff\xfb\x90\x00' + bytes(413)  # 128 kbit/s at 44.1 kHz, 1152 samples in 417 bytes
        count = (frames + (skip or 0)) // 1152
        note = b'Info' + struct.pack('>II', 1, count) + b'LAME3.100' + bytes(12)
        note += ((skip or 0) // 2 << 12 | (skip or 0) - (skip or 0) // 2).to_bytes(3, 'big')
        first = b'' if skip is None else frame[:36] + note + frame[36 + len(note) :]
        data = b'ID3\x04\x00\x00\x00\x00\x01\x00' + bytes(128) + first + frame * count + b'TAG' + bytes(125)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def _beats(t, clock):
    """[(start, end, clip, whether it begins with an attack)] of the spans of a clips part, in beats, each edge on the
    tick nearest it."""
    from musiclib import clips

    on = lambda s: round(clock.beat(s) * 960) / 960
    return [(on(a), on(b), k, attack) for a, b, k, attack in clips.spans(t, clock)]


def _piece(folder, clips_of, tempo=120, bars=4, level=-18):
    """A piece of `bars` bars whose one part plays the clips `clips_of(folder)` gives, saved as folder/song.json."""
    from musiclib.builder import Song

    song = Song('Clips', bars=bars, tempo=tempo)
    song.section('a', bars, 'a section')
    song.part('rec', 'melody', engine='clips', clips=clips_of(folder), mix={'level_dbfs': level})
    save_json(Path(folder) / 'song.json', song.project)
    return song.project


def clips_checked_placed_and_spanned(S):
    """A part that plays audio files: its clips checked for their form (a file inside the project's folder by a path of
    its own, its SHA-256, a place on the played clock, a gain, fades, a trim and a loop), its notes none; its files
    checked where the project's folder is known (a changed file, one inside a folder the tools made, a trim past a WAV's
    end, refused); each clip placed by the played clock (a clip at bar 2 falls on bar 2 at either tempo) and spanned by
    its length, trim and loop, by the frames the render cuts it in; each file's length as the file itself tells it, no
    decoder started.  A file's name is any that every system can hold ("門鈴.wav", "Door (2).wav"), and what is wrong with
    another is said."""
    rejects_with, work = S['rejects_with'], S['work']
    from musiclib import clips
    from musiclib.model import Clock

    folder = work / 'clips_piece'
    write_wav(folder / 'clips' / 'rec.wav', tone(2.0, 440))  # a recording at the render's rate, 2 s
    write_wav(folder / 'clips' / 'hit44.wav', tone(0.75, 220, rate=44100)[:, 0], rate=44100, bits=16)  # another rate

    def two(f):
        return [
            clips.clip(f, 'clips/rec.wav', bar=2),
            clips.clip(f, 'clips/hit44.wav', bar=1, beat=2, trim=[0, 0.5], loop={'until': {'bar': 2}}, gain_db=-6),
        ]

    p = _piece(folder, two)
    assert validate(p)['warnings'] == []
    assert clips.check_files(p, folder) == {
        str((folder / 'clips' / 'rec.wav').resolve()): p['tracks'][0]['clips'][0]['sha256'],
        str((folder / 'clips' / 'hit44.wav').resolve()): p['tracks'][0]['clips'][1]['sha256'],
    }
    clock = Clock(p)
    with clips.reading(folder):
        spans = lambda q, at: [
            (round(at.seconds(a), 3), round(at.seconds(b), 3), k) for a, b, k, _ in _beats(q['tracks'][0], at)
        ]
        got = spans(p, clock)
        # bar 2 at 120 BPM: 2 s, for the recording's 2 s; the other from beat 2, 0.5 s each until bar 2
        assert got == [(0.5, 1.0, 1), (1.0, 1.5, 1), (1.5, 2.0, 1), (2.0, 4.0, 0)], got
        slower = copy.deepcopy(p)
        slower['clock']['tempo'] = [[0, 60]]
        assert spans(slower, Clock(slower))[-1][0] == 4.0  # still bar 2
    # what the form refuses
    t = p['tracks'][0]
    for bad, said in (
        ({'file': '../outside.wav'}, 'inside the project'),
        ({'file': '/clips/rec.wav'}, 'inside the project'),
        ({'file': 'C:' + '/clips/rec.wav'}, 'inside the project'),
        ({'file': 'clips\\rec.wav'}, 'inside the project'),
        ({'file': 'clips/rec.aiff'}, 'is not a .wav, .flac, .ogg, .mp3 file: convert it to a WAV first'),
        ({'file': 'clips/what?.wav'}, "'what?.wav' (one of :"),
        ({'file': 'clips/ rec.wav'}, 'a space at an end'),
        ({'file': 'clips./rec.wav'}, "not every system can hold, 'clips.'"),
        ({'file': 'clips/a\x1b[2Jb.wav'}, 'a character that does not show'),
        ({'file': 'clips/\u202evaw.wav'}, 'a character that does not show'),
        ({'file': 'clips/\ud83d.wav'}, 'not every system can hold'),
        ({'file': 'clips/aux.wav'}, 'the name of a device on Windows'),
        ({'file': 'clips/' + '\u9580' * 84 + '.wav'}, 'or too long'),  # 256 bytes in UTF-8
        ({'file': 'a/b/c/d/e/f/g/h/rec.wav'}, 'lies 9 names deep, 8 at most'),
        ({'sha256': 'x' * 64}, 'SHA-256'),
        ({'sha256': 'AB' * 32}, 'their letters lower-case'),
        ({'at': {'bar': 0, 'beat': 1}}, 'bar'),
        ({'at': {'bar': 1, 'beat': 0.5}}, 'beat'),
        ({'trim': [1.0, 0.5]}, 'trim ends after it starts'),
        ({'loop': {'until': {'bar': 2}, 'times': 2}}, 'loop is'),
        ({'gain_db': 30}, 'gain_db'),
    ):
        q = copy.deepcopy(p)
        q['tracks'][0]['clips'][0].update(bad)
        try:
            validate(q)
            raise AssertionError(f'{bad} passed')
        except ValueError as e:
            assert said in str(e), (bad, e)
        if 'file' in bad:  # the helper says it too, before it looks for the file
            rejects_with(ValueError, lambda: clips.clip(folder, bad['file']))
    assert clips.path_problem('clips/' + '\u9580' * 83 + '.wav') is None
    for name in ('門鈴.wav', 'Door (2).wav', 'pluie, prise 1 [été].wav', "it's 50% & more.wav"):
        write_wav(folder / 'clips' / name, tone(0.2, 440))
        q = _piece(folder, lambda f: [clips.clip(f, f'clips/{name}', bar=1)])
        assert len(clips.check_files(q, folder)) == 1, name
    save_json(folder / 'song.json', p)
    q = copy.deepcopy(p)
    q['tracks'][0]['notes'] = [{'id': 'n1', 'on': 0, 'duration': 1, 'pitch': 60}]
    q['tracks'][0]['performance']['notes'] = {'n1': {'velocity': 80}}
    rejects_with(ValueError, lambda: validate(q))  # a clips part holds no notes
    # written by hand without the fields it keeps empty: both are said, as they are written (the first missing one's
    # name alone was, or an example of a note's velocity)
    for gone in ({'notes'}, {'performance'}, {'notes', 'performance'}, None):
        q = copy.deepcopy(p)
        q['tracks'][0].update({} if gone else {'performance': {}})
        for k in gone or ():
            del q['tracks'][0][k]
        try:
            validate(q)
            raise AssertionError(f'a clips part without {gone} passed')
        except ValueError as e:
            assert '"notes": [] and "performance": {"notes": {}}' in str(e), (gone, e)
    # a part of another engine that holds one of 0.18's fields plays as before it, with the word that it does nothing (a
    # project with an empty list of clips on a sampled part had rendered in 0.17, and stopped)
    q = copy.deepcopy(example_with_synth())
    told = validate(q)['warnings']
    for field, value in (('clips', t['clips']), ('clips', []), ('plugin', {})):
        got = validate({**q, 'tracks': [{**q['tracks'][0], field: value}, *q['tracks'][1:]]})['warnings']
        also = f'{q["tracks"][0]["id"]}: "{field}" belongs to engine "{field}"; it has no effect here'
        assert [w for w in got if w not in told] == [also], got
    # what the files refuse: a changed file; a file inside a folder the tools made (a render's)
    q = copy.deepcopy(p)
    q['tracks'][0]['clips'][0]['sha256'] = '0' * 64
    try:
        clips.check_files(q, folder)
        raise AssertionError('a changed file passed')
    except ValueError as e:
        assert 'is not the file the clip names' in str(e), e
    made = folder / 'old_render'
    write_wav(made / 'take.wav', tone(1.0, 330))
    save_json(made / 'files.json', {'version': 1})
    q = copy.deepcopy(p)
    q['tracks'][0]['clips'][0] = clips.clip(folder, 'old_render/take.wav', bar=1)
    validate(q)
    try:
        clips.check_files(q, folder)
        raise AssertionError('a file inside a render passed')
    except ValueError as e:
        assert 'a folder the tools made' in str(e) and 'copy it into the project' in str(e), e
    # a trim past a WAV's end is refused with the files, before anything renders (validate passed it and the round
    # stopped partway), by a figure that can be written as its end; a trim to the file's own end is taken at any rate
    write_wav(folder / 'clips' / 'odd.wav', tone(1.0008, 220))
    for name, end, wrong in (
        ('rec.wav', 2.0, None),
        ('rec.wav', 2.001, '2.000 s long'),
        ('hit44.wav', 0.75, None),
        ('hit44.wav', 0.76, '0.750 s long'),
        ('odd.wav', 1.001, '1.000 s long'),
        ('odd.wav', 1.0, None),
        ('odd.wav', clips.wav_seconds(folder / 'clips' / 'odd.wav'), None),
    ):
        q = _piece(folder, lambda f: [clips.clip(f, f'clips/{name}', bar=1, trim=[0.25, end])])
        try:
            clips.check_files(q, folder)
            assert wrong is None, f'{name} to {end} s passed'
        except ValueError as e:
            assert wrong and f'trim ends at {end} s, past the end of its file ({wrong})' in str(e), (name, end, e)
    # a WAV compressed in blocks: its header says how many frames each holds (ADPCM's blocks were counted as frames, a
    # second read as half a millisecond, and its trim refused); one of a frame a block (mu-law) is as long as its bytes;
    # another encoding's length its header does not tell
    q = _piece(folder, lambda f: [clips.clip(f, 'clips/rec.wav', bar=1, trim=[0.25, 0.8])])
    form = lambda *fields: struct.pack('<HHIIHH', *fields)
    for tag, fmt, held, length in (
        ('adpcm', form(0x11, 1, 48000, 24333, 256, 4) + struct.pack('<HH', 2, 505), 256 * 95, 95 * 505 / 48000),
        ('mulaw', form(7, 1, 8000, 8000, 1, 8) + bytes(2), 8000, 1.0),
        ('other', form(0x55, 1, 48000, 16000, 1, 0) + bytes(14), 16000, None),
    ):
        body = b'WAVEfmt ' + struct.pack('<I', len(fmt)) + fmt + b'data' + struct.pack('<I', held) + bytes(held)
        (folder / 'clips' / f'{tag}.wav').write_bytes(b'RIFF' + struct.pack('<I', len(body)) + body)
        assert clips.wav_seconds(folder / 'clips' / f'{tag}.wav') == length, tag
        q['tracks'][0]['clips'][0].update(clips.clip(folder, f'clips/{tag}.wav', trim=[0.25, 0.8]))
        clips.check_files(q, folder)
    # and one whose last block is cut short holds the frames of its bytes, as the decoder gives them (measured)
    whole = (folder / 'clips' / 'adpcm.wav').read_bytes()
    (folder / 'clips' / 'part.wav').write_bytes(whole[:-101])
    assert clips.wav_seconds(folder / 'clips' / 'part.wav') == (95 * 505 - 208) / 48000
    # a clip whose length is not known to a reader that decodes nothing: to its loop's end, or to the piece's
    looped = _piece(folder, lambda f: [clips.clip(f, 'clips/other.wav', bar=1, loop={'until': {'bar': 2}})])
    with clips.reading(folder):
        assert _beats(looped['tracks'][0], Clock(looped)) == [(0.0, 4.0, 0, True)]
        del looped['tracks'][0]['clips'][0]['loop']
        assert _beats(looped['tracks'][0], Clock(looped)) == [(0.0, 16.0, 0, True)]
    # a FLAC, an Ogg and an MP3 tell theirs, read without a decoder: a door slammed once sounded to the piece's end for
    # review, which asked about it there.  It is taken where every frame or page of the file agrees with it: a stream
    # that counts nothing, and one cut out of another without encoding it anew, whose count is the whole's or whose
    # places begin before the first, are not guessed at (review placed their ends 0.5 s and more from the render's);
    # places that begin late are counted from there, where another page than the last tells it
    files = folder / 'clips'
    n = 100 * 1152 - 2000  # whole frames of an MP3, less its encoder's delay and padding
    for name, more, seconds in (
        ('told.flac', {}, n / 44100),
        ('long.flac', {'frames': 2100 * 192 + 100, 'size': 192, 'rate': 22050}, (2100 * 192 + 100) / 22050),
        ('varied.flac', {'frames': 40 * 65535, 'size': 65535, 'varied': True}, 40 * 65535 / 44100),
        ('told.ogg', {}, n / 44100),
        ('opus.ogg', {}, n / 48000),
        ('flac.ogg', {}, n / 44100),
        ('told.mp3', {'skip': 2000}, n / 44100),
        ('plain.mp3', {'skip': None}, (n // 1152) * 1152 / 44100),
        ('stream.flac', {'count': 0}, None),
        ('broken.flac', {'rate': 0}, None),
        ('broken.ogg', {'rate': 0}, None),
        ('cut.flac', {'count': 6 * n, 'first': 12}, None),
        ('begun.flac', {'first': 12}, None),
        ('fewer.flac', {'count': n + 1}, None),
        ('more.flac', {'count': n - 4096}, None),
        ('late.ogg', {'moved': 5000}, n / 44100),
        ('late_opus.ogg', {'moved': 1}, n / 48000),
        ('late_flac.ogg', {'moved': 1 << 40}, n / 44100),
        ('page.ogg', {'frames': 5000, 'segments': 255}, 5000 / 44100),
        ('late_page.ogg', {'frames': 5000, 'segments': 255, 'moved': 5000}, None),
        ('early.ogg', {'moved': -5000}, None),
        ('early_opus.ogg', {'moved': -1}, None),
        ('early_flac.ogg', {'moved': -1}, None),
        ('lost.ogg', {'lost': 5}, None),
        ('over.ogg', {'over': True}, None),
    ):
        got = clips.header_seconds(headed(files / name, **{'frames': n, **more}))
        assert got == seconds, (name, got, seconds)
    # its end is the last page's place, which may lie inside the last packet: the encoder filled the rest of it (a
    # FLAC's holds no more than its samples)
    ends = {}
    for name, whole, last in (('end.ogg', 26 * 4352 - 1024, 1024), ('end_opus.ogg', 7 * 15240 - 312, 1920)):
        for less in (-1, 0, 1, last - 1, last):  # (more than it holds: a gap)
            got = clips.header_seconds(headed(files / name, whole, rate=48000, less=less, moved=448 * (less > 0)))
            ends[name, less] = got and whole - round(got * 48000)
    for less in (0, 1):
        got = clips.header_seconds(headed(files / 'end_flac.ogg', 7 * 4096, rate=48000, less=less))
        ends['end_flac.ogg', less] = got and round(got * 48000)
    assert ends == {
        **{('end.ogg', k): k for k in (0, 1, 1023)},
        **{('end_opus.ogg', k): k for k in (0, 1, 1919)},
        **dict.fromkeys((('end.ogg', -1), ('end.ogg', 1024), ('end_opus.ogg', -1), ('end_opus.ogg', 1920))),
        ('end_flac.ogg', 0): 7 * 4096,
        ('end_flac.ogg', 1): None,
    }, ends
    # two joined into one, or one twice; bytes of another kind after its end, and a tag before a FLAC, are neither
    two = {x: (files / f'told.{x}').read_bytes() for x in ('flac', 'ogg', 'mp3')}
    other = two['ogg'].replace(struct.pack('<I', 7), struct.pack('<I', 8))
    tag = b'ID3\x04\x00\x10\x00\x00\x01\x00' + bytes(128) + b'3DI\x04\x00\x10\x00\x00\x01\x00'  # (its footer)
    click = headed(files / 'page.ogg', 100, segments=255).read_bytes()

    def with_page(form, k, change):
        """The Ogg with one field of its sixth page changed."""
        data, k = bytearray(two['ogg']), [x.start() for x in re.finditer(b'OggS', two['ogg'])][5] + k
        struct.pack_into(form, data, k, change(*struct.unpack_from(form, data, k)))
        return bytes(data)

    joined = {
        **{f'twice.{x}': (data * 2, None) for x, data in two.items()},
        'both.ogg': (two['ogg'] + other, None),
        # (a click before another file, of fewer samples than that one's last packet holds; a page that tells one sample
        # fewer than it holds, or that it is the last, before others)
        'click.ogg': (click + headed(files / 'page.ogg', 5000, segments=255).read_bytes(), None),
        'dip.ogg': (with_page('<q', 6, lambda x: x - 1), None),
        'ended.ogg': (with_page('<B', 5, lambda x: x | 4), None),
        'mixed.mp3': (two['mp3'] + (b'\xff\xfb\x94\x00' + bytes(380)) * 50, None),  # the second at 48 kHz
        # (joined with nothing between: more frames than the first noted, or others at another rate where none did)
        'longer.mp3': (two['mp3'][:-128] + (b'\xff\xfb\x90\x00' + bytes(413)) * 50, None),
        'rates.mp3': ((files / 'plain.mp3').read_bytes()[:-128] + (b'\xff\xfb\x94\x00' + bytes(380)) * 50, None),
        'cut.mp3': (b'\xff\xfb', None),
        'tagged.flac': (tag + two['flac'] + b'TAG' + bytes(125), n),
        'tagged.ogg': (two['ogg'] + b'TAG' + bytes(125), n),
    }
    # and one not downloaded to its end: an MP3 by the frames it holds, whatever its encoder noted, and an Ogg by the
    # pages, each to its end; so is an MP3 cut out of another inside a frame
    begins, late = 10 + 128, 1000 + 529  # after its tag; the delay noted, and the samples a decoder is late by
    plain, pages = (files / 'plain.mp3').read_bytes(), two['ogg']
    at = [x.start() for x in re.finditer(b'OggS', pages)][:10]
    held = max(struct.unpack_from('<q', pages, k + 6)[0] for k in at[:9])
    joined |= {
        'short.mp3': (two['mp3'][: begins + 41 * 417 + 200], 41 * 1152 - late),
        'begun.mp3': (plain[begins + 100 :], 97 * 1152),
        'short.ogg': (pages[: at[9] + 500], held),
        'short.flac': (two['flac'][:-20], None),
    }
    for name, (data, samples) in joined.items():
        (files / name).write_bytes(data)
        got = clips.header_seconds(files / name)
        assert got == (samples and samples / 44100), (name, got and got * 44100, samples)
    q = _piece(folder, lambda f: [clips.clip(f, 'clips/told.flac', bar=2)])  # 2.57 s from 2 s
    with clips.reading(folder):
        assert _beats(q['tracks'][0], Clock(q)) == [(4.0, round((2 + n / 44100) * 2 * 960) / 960, 0, True)]
    # by the frames the render plays: two bars at 110 BPM end at frame 209,455, and the file on their line (by its
    # seconds it went on 6 microseconds into the next section, which it was then said to sound in)
    write_wav(files / 'two_bars.wav', np.zeros(209455))
    write_wav(files / 'two_bars_long.wav', np.zeros(209455 + 240))  # cut by hand, 5 ms long
    for name, places in (
        ('two_bars', ({'bar': 1},)),
        ('two_bars_long', ({'bar': 1}, {'seconds': 0.004})),
    ):
        for at in places:
            q = _piece(folder, lambda f: [{**clips.clip(f, f'clips/{name}.wav', bar=1), 'at': at}], tempo=110)
            with clips.reading(folder):
                rec, clock = q['tracks'][0], Clock(q)
                inside, after = clips.sounding(rec, clock, 0, 8), clips.sounding(rec, clock, 8, 16)
                assert len(inside.attacks) == 1 and inside[1:] == (False, False), (name, at, inside)
                assert after == ([], False, False), (name, at, after)
                assert name != 'two_bars' or _beats(rec, clock) == [(0.0, 8.0, 0, True)]
    # what goes on past a line for 10 ms is not held there, and for a frame more it is, at any tempo (by the seconds, 480
    # frames were at 110 BPM, and not at 120)
    for tempo, line in ((120, 192000), (110, 209455)):
        for over, held in ((479, False), (480, False), (481, True)):
            write_wav(files / 'edge.wav', np.zeros(line + over))
            q = _piece(folder, lambda f: [clips.clip(f, 'clips/edge.wav', bar=1)], tempo=tempo)
            with clips.reading(folder):
                got = clips.sounding(q['tracks'][0], Clock(q), 8, 16)
            assert got == ([], held, False), (tempo, over, got)
    # and a hit of 5 ms that ends before a line is before it, however near (it was counted after it, and in no other
    # place), while one that goes on past it, begun 10 ms before it at most, begins on it: for a reader that counts by
    # lines of its own too.  One whose length its file does not tell (a stream) may be on either side of a line it
    # begins that little before (it was said to begin after it), and to sound on in what follows
    write_wav(files / 'ping.wav', np.zeros(240))
    write_wav(files / 'knock.wav', np.zeros(960))
    line = 2 * RATE  # beat 4
    for name, at, where in (
        ('ping.wav', 1.993 * RATE, [1, 0]),
        ('ping.wav', 1.997 * RATE, [0, 1]),
        ('ping.wav', line, [0, 1]),
        ('knock.wav', line - 480, [0, 1]),
        ('knock.wav', line - 481, [1, 0]),
        ('stream.flac', line - 480, [None, None]),
        ('stream.flac', line - 1, [None, None]),
        ('stream.flac', line - 481, [1, None]),
        ('stream.flac', line, [0, 1]),
    ):
        q = _piece(folder, lambda f: [clips.clip(f, f'clips/{name}', seconds=at / RATE)])
        with clips.reading(folder):
            rec, clock = q['tracks'][0], Clock(q)
            bars = [clips.sounding(rec, clock, k, k + 4) for k in (0, 4)]
            assert bars == [(x.attacks, False, k is None) for x, k in zip(bars, where)], (name, at, bars)
            assert [len(x.attacks) for x in bars] == [k or 0 for k in where], (name, at, bars)
            assert [x.sure for x in bars] == [bool(k) for k in where], (name, at, bars)
            beats, more = clips.attack_beats(rec, clock, [0, 4, 8])
            own = at / line * 4
            if where[0] is None:
                assert beats == [] and len(more) == 1 and abs(more[0][0] - own) < 1e-3 and more[0][1] == 4 + 1 / 960, (
                    at,
                    more,
                )
            else:
                assert more == [] and len(beats) == 1, (name, at, beats, more)
                assert beats == [4] if where[1] else abs(beats[0] - own) < 1e-3 and beats[0] < 4, (name, at, beats)
            if name != 'stream.flac':
                assert [len(clips.content(rec, clock, k, k + 4)) for k in (0, 4)] == where, (name, at)
    # a loop of such a file is held to its end, and how often it begins again is not known (it was counted as once)
    row = clips.clip(folder, 'clips/stream.flac', bar=1, beat=2, loop={'until': {'bar': 3}})
    q = _piece(folder, lambda f: [row])
    with clips.reading(folder):
        rec, clock = q['tracks'][0], Clock(q)
        got = [clips.sounding(rec, clock, k, k + 4) for k in (0, 4, 8)]
        assert [(len(x.attacks), *x[1:]) for x in got] == [(1, False, True), (0, True, True), (0, False, False)], got
        assert clips.attack_beats(rec, clock, [0, 4]) == ([1.0], [(1.0, 8.0)])
        ends = [clips.held_to(rec, clock, k) for k in (1, 4, 8, 12)]
        assert ends == [(0, False), (1, False), (1, False), (0, False)], ends
        del rec['clips'][0]['loop']
        assert [clips.held_to(rec, clock, k) for k in (1, 16)] == [(0, False), (0, True)]
    # a part of another engine has no clips, whatever it holds under that name (a project of 0.17 may, and `profile`
    # stopped on it)
    q = example_with_synth()
    q['tracks'][0]['clips'] = [{'my own': 'notes'}]
    assert clips.spans(q['tracks'][0], Clock(q)) == [] and clips.sounding(q['tracks'][0], Clock(q), 0, 4) == (
        [],
        False,
        False,
    )
    save_json(folder / 'own_field.json', q)
    r = _cli('studio.py', 'profile', folder / 'own_field.json', '--output', folder / 'own_field_profile.json')
    assert r.returncode == 0, r.stderr[-400:]
    # one placed in seconds a hair before a bar line (4.3636 s of 4.363636) begins in the bar it was meant for
    q = _piece(folder, lambda f: [clips.clip(f, 'clips/hit44.wav', seconds=4.3636)], tempo=110)
    with clips.reading(folder):
        rec, clock = q['tracks'][0], Clock(q)
        before, after = clips.sounding(rec, clock, 0, 8), clips.sounding(rec, clock, 8, 16)
        assert before == ([], False, False) and len(after.attacks) == 1, (before, after)
    # a loop begins as often as it is heard to: sixteen beats at 144 BPM, of 20,000 frames each, and of a file a frame
    # short of one (each was read as beginning once more at its end)
    counts = {}
    for name, frames in {'beat': 20000, 'short': 19999}.items():
        write_wav(files / f'{name}.wav', np.full(frames, 0.25))
        row = clips.clip(folder, f'clips/{name}.wav', bar=1, loop={'until': {'bar': 5}})
        q = _piece(folder, lambda f: [row], tempo=144, bars=5)
        with clips.reading(folder):
            counts[name] = len(clips.spans(q['tracks'][0], Clock(q)))
        clips.render(q['tracks'][0], Clock(q), folder, None, folder / f'{name}_take.wav', 400000)
        from musiclib import audio

        take = np.array(audio.read_wav(folder / f'{name}_take.wav')[0])
        assert np.count_nonzero(take[:, 0]) == 16 * frames, (name, np.count_nonzero(take[:, 0]))
    assert counts == {'beat': 16, 'short': 16}, counts
    # however often it is: a tenth of a second for seven minutes (past the 4,096th, none was read and the rest held);
    # one so short that it is heard as a tone is one
    write_wav(files / 'pulse.wav', np.zeros(4800))
    write_wav(files / 'cycle.wav', np.zeros(480))
    for name, attacks in (('pulse', 4200), ('cycle', 1)):
        row = clips.clip(folder, f'clips/{name}.wav', bar=1, loop={'until': {'bar': 211}})
        q = _piece(folder, lambda f: [row], bars=210)
        with clips.reading(folder):
            rows = _beats(q['tracks'][0], Clock(q))
            assert (len(rows), rows[-1][1], all(r[3] for r in rows)) == (attacks, 840.0, True), (name, rows[-2:])
    q = _piece(folder, lambda f: [clips.clip(f, 'clips/odd.wav', bar=1, trim=[0.25, 1.0])])
    r = _cli('studio.py', 'validate', folder / 'song.json')  # as saved last: a trim to the file's own end
    assert r.returncode == 0, r.stderr[-400:]
    q['tracks'][0]['clips'][0]['trim'][1] = 1.001
    save_json(folder / 'song.json', q)
    r = _cli('studio.py', 'validate', folder / 'song.json')
    assert r.returncode == 2 and 'past the end of its file (1.000 s long)' in r.stderr, (r.returncode, r.stderr[-400:])
    return {'spans': 4, 'refused': 27}


def clips_decoded_as_their_format(S):
    """A clip's file at another rate than the render's, or a FLAC, Ogg or MP3, is read by a command of its own: FFmpeg
    held to the format the file's extension names, reading files alone, the first audio stream, an hour at most, no tag
    kept (here a stand-in writing the WAV it would).  What it wrote is read out of its private folder and let go before
    that folder is removed: its map kept open stopped the render on Windows ("[WinError 32] ... used by another
    process") and left the folder behind.  A mono file plays in both channels at its own level, as a mono WAV at the
    render's rate does: FFmpeg's own upmix (-ac 2) puts each channel 3 dB down, its centre mix level (measured on the
    configured FFmpeg: a 0.3 peak came out 0.2121), and two clips' balance came out 15 dB for 12.  A WAV of four
    channels is mixed down to two by FFmpeg.  A clip's trim is decoded as far as it reaches, of a file longer than a render
    too (a cue of a second from a recording of half an hour stopped the render), and its frames are the whole file's own.
    What the decoder gives of an Ogg or MP3 ends some milliseconds from where the file tells it ends, the sound in its
    place: it is given the file's own length, which review reads, so that a loop of it repeats on the beat; what comes
    after is the padding its encoder filled its last packet with, and up to 0.1 s that the decoder left out is silence;
    where it gave still less (a file with damage inside), the decoder's holds.  An Ogg Vorbis is asked for whole where
    FFmpeg has libvorbis, but one that does not tell its length (two joined) is not.
    A file FFmpeg cannot read stops the render naming the part, the clip and the file; so does one that needs FFmpeg where
    no configuration is given."""
    rejects_with, work = S['rejects_with'], S['work']
    from musiclib import audio, clips, sf2
    from musiclib.model import Clock

    folder = work / 'clips_decode'
    write_wav(folder / 'clips' / 'hit44.wav', tone(0.75, 220, rate=44100)[:, 0], rate=44100, bits=16)
    write_wav(folder / 'clips' / 'four.wav', np.repeat(tone(0.75, 220)[:, :1], 4, axis=1))
    (folder / 'clips' / 'line.flac').write_bytes(b'fLaC' + bytes(64))
    (folder / 'clips' / 'line.ogg').write_bytes(b'OggS' + bytes(64))
    (folder / 'clips' / 'line.mp3').write_bytes(b'\xff\xfb\x90\x00' + bytes(64))
    # what the stand-in gives of each, and what each tells
    given = {
        'short.ogg': 23872,
        'long.mp3': 24000,
        'edge.ogg': 24000 - 4800,
        'less.ogg': 24000 - 4801,
        'more.ogg': 24000,
    }
    told = {'short.ogg': 24000, 'long.mp3': 20 * 1152 - 2000, 'edge.ogg': 24000, 'less.ogg': 24000, 'more.ogg': 12000}
    for name, frames in told.items():
        rate, skip = (44100, 2000) if name == 'long.mp3' else (48000, 0)
        headed(folder / 'clips' / name, frames, rate=rate, skip=skip)
    (folder / 'clips' / 'twice.ogg').write_bytes((folder / 'clips' / 'short.ogg').read_bytes() * 2)
    (folder / 'tmp').mkdir()
    cfg = {'work_tmp': str(folder / 'tmp'), 'ffmpeg': {'path': 'ffmpeg'}}
    real, calls = audio.run, []
    stops = lambda argv: int(re.fullmatch(r'aresample=48000,atrim=end_sample=(\d+)', argv[argv.index('-af') + 1])[1])

    def stand_in(argv, into, label, **kw):
        # FFmpeg as it behaves: the file's own channels (one, or the four of four.wav), or two with -ac 2, a mono
        # source's each 3 dB down; its frames at the rate asked for, as many as its filter lets through
        # (an Ogg asked for whole: its padding too)
        argv = [str(a) for a in argv]
        frames = given.get(Path(argv[argv.index('-i') + 1]).name, 36000) + 192 * ('+skip_manual' in argv)
        y = tone(0.75, 220)[: min(stops(argv), frames), :1]
        if '-ac' in argv:
            y = np.repeat(y * np.sqrt(0.5), 2, axis=1)
        elif argv[argv.index('-i') + 1].endswith('four.wav'):
            y = np.repeat(y, 4, axis=1)
        write_wav(Path(argv[-1]), y)
        calls.append((Path(argv[-1]).parent, argv))

    audio.run = stand_in
    got = {}
    try:
        for name in ('hit44.wav', 'four.wav', 'line.flac', 'line.ogg', 'line.mp3'):
            calls.clear()
            got[name] = (clips.decode(folder / 'clips' / name, cfg), list(calls))
    finally:
        audio.run = real
    for name, (x, made) in got.items():
        assert x.shape == (36000, 2) and x.dtype == np.float32, (name, x.shape, x.dtype)
        assert [('-ac' in argv) for _, argv in made] == ([False, True] if name == 'four.wav' else [False]), (name, made)
        for private, argv in made:
            i = argv.index('-i')
            assert argv[i - 4 : i] == ['-protocol_whitelist', 'file,pipe', '-f', name.split('.')[1]], argv
            assert argv[i + 1 : i + 4] == [str(folder / 'clips' / name), '-map', '0:a:0'], argv
            assert stops(argv) == 3600 * 48000 and '-t' not in argv, argv
            assert argv[argv.index('-ar') + 1] == '48000' and argv[argv.index('-map_metadata') + 1] == '-1', argv
            assert not private.exists(), private
    # a render's longest file lowered under these files' 0.75 s
    write_wav(folder / 'clips' / 'over.wav', tone(0.75, 220)[:, :1])
    limit, audio.MAX_WAV_SECONDS, audio.run = audio.MAX_WAV_SECONDS, 0.5, stand_in
    try:
        for name in ('line.flac', 'over.wav'):
            calls.clear()
            whole = clips.decode(folder / 'clips' / name, cfg)
            part = clips.decode(folder / 'clips' / name, cfg, span=(4800, 9600))
            assert whole.shape == (36000, 2) and np.array_equal(part, whole[4800:9600]), (name, whole.shape, part.shape)
            assert [stops(argv) for _, argv in calls] == [3600 * 48000, 9600], (name, calls)
        q = _piece(folder, lambda f: [clips.clip(f, 'clips/line.flac', bar=1, trim=[0.1, 0.2], gain_db=-9)])
        clips.render(q['tracks'][0], Clock(q), folder, cfg, folder / 'cue.wav', 4800)
        assert np.array_equal(np.array(audio.read_wav(folder / 'cue.wav')[0]), whole[4800:9600])
        q['tracks'][0]['clips'][0]['trim'] = [0.1, 0.8]
        try:
            clips.render(q['tracks'][0], Clock(q), folder, cfg, folder / 'cue.wav', 48000)
            raise AssertionError('a trim past the end of a file FFmpeg reads passed')
        except ValueError as e:
            assert 'rec.clips[0].trim ends at 0.8 s, past the end of its file (0.750 s long)' in str(e), e
    finally:
        audio.MAX_WAV_SECONDS, audio.run = limit, real
    audio.run = stand_in
    try:
        # (its frames, those of sound among them) by whether FFmpeg has libvorbis
        for whole, rows in (
            (False, {'short.ogg': (24000, 23872), 'edge.ogg': (24000, 19200), 'less.ogg': (19199, 19199)}),
            (True, {'short.ogg': (24000, 24000), 'edge.ogg': (24000, 19392), 'less.ogg': (24000, 19391)}),
        ):
            sf2._decoders['ffmpeg'] = whole
            for name, (holds, has) in {**rows, 'more.ogg': (12000, 12000), 'long.mp3': (22901, 22901)}.items():
                file = folder / 'clips' / name
                calls.clear()
                x = clips.decode(file, cfg)
                sound = np.float32(tone(0.75, 220)[:has])
                assert len(x) == holds and np.array_equal(x[:has], sound) and not x[has:].any(), (name, whole, len(x))
                assert clips.file_seconds(file, cfg) == holds / 48000, (name, whole)
                assert np.array_equal(clips.decode(file, cfg, span=(holds - 480, holds + 480)), x[-480:]), (name, whole)
                asked = ['-flags2', '+skip_manual', '-c:a', 'libvorbis'] if whole and name != 'long.mp3' else []
                for _, argv in calls:
                    i, k = argv.index('-protocol_whitelist'), argv.index('-f')
                    assert argv[i + 2 : k] == asked, (name, whole, argv)
            # (and no further than its end, or than a span of it)
            for last, decoded in ((12100, 12000), (4800, 4800)):
                calls.clear()
                assert len(clips.decode(folder / 'clips' / 'more.ogg', cfg, span=(0, last))) == decoded, last
                assert [stops(argv) for _, argv in calls] == [decoded], (last, calls)
            q = _piece(folder, lambda f: [clips.clip(f, 'clips/short.ogg', bar=1, loop={'until': {'bar': 2}})])
            clips.render(q['tracks'][0], Clock(q), folder, cfg, folder / 'beats.wav', 96000)
            beats = np.array(audio.read_wav(folder / 'beats.wav')[0])
            assert np.array_equal(beats, np.tile(beats[:24000], (4, 1))) and beats[:23872].any(), whole
        calls.clear()
        clips.decode(folder / 'clips' / 'twice.ogg', cfg)
        assert '+skip_manual' not in calls[0][1], calls
    finally:
        audio.run = real
        sf2._decoders.pop('ffmpeg', None)
    with clips.reading(folder):
        assert [a for a, _, _, _ in clips.spans(q['tracks'][0], Clock(q))] == [0, 0.5, 1, 1.5]
    mono, four = got['hit44.wav'][0], got['four.wav'][1][1][1]
    assert np.array_equal(mono[:, 0], mono[:, 1]) and abs(float(np.max(np.abs(mono))) - 0.3) < 1e-3, float(mono.max())
    assert four[four.index('-ac') + 1] == '2', four
    rejects_with(ValueError, lambda: clips.decode(folder / 'clips' / 'four.wav', None))
    p = _piece(folder, lambda f: [clips.clip(f, 'clips/hit44.wav', bar=1), clips.clip(f, 'clips/line.flac', bar=2)])

    def broken(argv, into, label, **kw):
        if str(argv[-1]).endswith('.wav') and 'line.flac' in ' '.join(map(str, argv)):
            raise RuntimeError(  # (audio.run's, with the log the configured FFmpeg writes)
                'clip failed (3199971767): [in#0 @ 000002d0ab1d9140] Invalid sync code\n[in#0 @ 000002d0ab1d8fc0] Error '
                'opening input: Invalid data found when processing input\nError opening input files: Invalid data\n'
            )
        return stand_in(argv, into, label)

    said = []
    for run, config in ((broken, cfg), (stand_in, None)):
        audio.run = run
        try:
            clips.render(p['tracks'][0], Clock(p), folder, config, folder / 'take.wav', 48000 * 8)
            raise AssertionError('a take was made of a file that cannot be read')
        except ValueError as e:
            said.append(str(e))
        finally:
            audio.run = real
    assert said[0] == "rec.clips[1].file 'clips/line.flac' could not be read: Invalid sync code", said
    assert "rec.clips[0].file 'clips/hit44.wav' could not be read: " in said[1] and 'give --config' in said[1], said
    assert not list((folder / 'tmp').iterdir())
    return {'formats': [k.split('.')[1] for k in got], 'named': 2}


def _clips_part(*rows, tid='rec'):
    """A project's one clips part, as the clips module reads it."""
    return {'tracks': [{'id': tid, 'engine': 'clips', 'clips': list(rows)}]}


def _folder_link(at, target):
    """A link to a folder: a junction on Windows (no privilege needed), a symbolic link elsewhere; whether it was
    made."""
    if os.name == 'nt':
        return subprocess.run(['cmd', '/c', 'mklink', '/J', str(at), str(target)], capture_output=True).returncode == 0
    os.symlink(target, at, target_is_directory=True)
    return True


def clips_known_by_what_their_files_hold(S):
    """A clip's file is known by its first bytes as well as by its name: a WAV named .mp3, an MP3 or an Ogg named .wav
    and a text named .flac are refused, each named with its clip and with what it is; a FLAC after an ID3v2 tag passes,
    and so does an MP3 whose first bytes are no frame (players skip them), left to the decoder.  A WAV whose header
    gives no length, or one past the file's end (a program that wrote it as a stream left it so), is as long as the
    samples it holds.  A file put straight into a render cache's own folder, or into an entry of it, is refused as one
    in a render is, and one reached through a linked folder is refused by its clip's name."""
    work = S['work']
    from musiclib import clips

    folder = work / 'clips_kinds'
    wav = write_wav(folder / 'clips' / 'a.wav', tone(0.5, 440)).read_bytes()
    frame = b'\xff\xfb\x90\x00' + bytes(413)  # MPEG-1 layer III, 128 kbit/s at 44.1 kHz
    held = {
        'clips/wav.mp3': wav,
        'clips/mp3.wav': frame * 3,
        'clips/ogg.wav': b'OggS' + bytes(60),
        'clips/text.flac': b'This is no audio file.\n' * 40,
        'clips/tagged.flac': b'ID3\x04\x00\x00' + bytes([0, 0, 1, 2]) + bytes(130) + b'fLaC' + bytes(60),
        'clips/tagged.mp3': b'ID3\x04\x00\x00' + bytes([0, 0, 0, 9]) + bytes(9) + frame,
        'clips/late.mp3': bytes(700) + frame * 3,
        'clips/memo.mp3': b'\x00\x00\x00\x20ftypM4A \x00\x00\x00\x00M4A mp42isom' + bytes(60),
        'cache/loose.wav': wav,
        f'cache/{"0a" * 10}/inside.wav': wav,
        'beyond/linked.wav': wav,
    }
    for rel, data in held.items():
        (folder / rel).parent.mkdir(parents=True, exist_ok=True)
        (folder / rel).write_bytes(data)
    save_json(folder / 'cache' / ('0a' * 10) / 'receipt.json', {'track': 'rec'})
    linked = _folder_link(folder / 'linked', folder / 'beyond')

    def said(rel):
        try:
            clips.check_files(_clips_part(clips.clip(folder, rel, bar=1)), folder)
        except ValueError as e:
            return str(e)
        return None

    want = {
        'clips/a.wav': None,
        'clips/tagged.flac': None,
        'clips/tagged.mp3': None,
        'clips/late.mp3': None,
        'clips/wav.mp3': 'is a WAV file by its first bytes: name it .wav',
        'clips/mp3.wav': 'is an MP3 file by its first bytes: name it .mp3',
        'clips/ogg.wav': 'is an Ogg file by its first bytes: name it .ogg',
        'clips/text.flac': 'is no FLAC file: its first bytes are not those of one',
        'clips/memo.mp3': 'is an M4A file by its first bytes, which no clip plays: convert it to a WAV first (ffmpeg -i',
        'cache/loose.wav': 'lies inside cache, a folder the tools made',
        f'cache/{"0a" * 10}/inside.wav': 'a folder the tools made',
        **({'linked/linked.wav': 'is reached through a link'} if linked else {}),
    }
    for rel, wanted in want.items():
        got = said(rel)
        assert (got is None) if wanted is None else (got and f"rec.clips[0].file '{rel}'" in got and wanted in got), (
            rel,
            got,
        )
    lengths = {}
    at = wav.index(b'data') + 4
    for what, size in (('none', 0), ('past the end', 0xFFFFFFFF), ('its own', None)):
        data = wav if size is None else wav[:at] + struct.pack('<I', size) + wav[at + 4 :]
        (folder / 'clips' / 'stream.wav').write_bytes(data)
        lengths[what] = clips.wav_seconds(folder / 'clips' / 'stream.wav')
    assert lengths == dict.fromkeys(lengths, 0.5), lengths
    return {'refused': sum(v is not None for v in want.values()), 'linked': linked}


def clips_named_before_a_render(S):
    """What would stop a render at a clip's file is said where the project is checked: `validate` refuses a project
    whose clip's file is not there, is not the file the clip names or lies in a folder the tools made; `review`, with or
    without a configuration, writes its review and names each such part under `cannot_render`, the part's other
    questions asked as before."""
    work = S['work']
    from musiclib import clips

    folder = work / 'clips_named'
    write_wav(folder / 'clips' / 'rec.wav', tone(1.0, 440))
    write_wav(folder / 'clips' / 'other.wav', tone(1.0, 330))
    good = clips.clip(folder, 'clips/rec.wav', bar=1)
    s = _song('Named', [('a', 4)])
    s.part('rec', 'melody', engine='clips', clips=[good])
    s.part('gone', 'texture', engine='clips', clips=[{**good, 'file': 'clips/gone.wav'}])
    s.part('swapped', 'texture', engine='clips', clips=[{**good, 'file': 'clips/other.wav'}])
    save_json(folder / 'song.json', s.project)
    r = _cli('studio.py', 'validate', folder / 'song.json')
    assert r.returncode == 2 and "gone.clips[0].file 'clips/gone.wav' is not a file" in r.stderr, (
        r.returncode,
        r.stderr[-400:],
    )
    r = _cli('studio.py', 'review', folder / 'song.json', '--output', folder / 'review')
    assert r.returncode == 0, r.stderr[-600:]
    doc = json.loads((folder / 'review' / 'score_review.json').read_text(encoding='utf-8'))
    named = doc.get('cannot_render') or []
    assert len(named) == 2 and "gone.clips[0].file 'clips/gone.wav' is not a file" in named[0], named
    assert "swapped.clips[0].file 'clips/other.wav' is not the file the clip names" in named[1], named
    assert all('Cannot render: ' + n in r.stdout for n in named), r.stdout[-900:]
    p = copy.deepcopy(s.project)
    p['tracks'] = [t for t in p['tracks'] if t['id'] in ('keys', 'rec')]
    save_json(folder / 'good.json', p)
    r = _cli('studio.py', 'validate', folder / 'good.json')
    assert r.returncode == 0, r.stderr[-400:]
    asked, r = _asked(p, folder, folder / 'good_review')
    assert 'cannot_render' not in r and asked, r.get('cannot_render')
    return {'named': len(named)}


def clips_keyed_by_their_sound(S):
    """The key of a clips part's take, and of a stem that ducks to one, holds what plays: another recording, place, gain
    or trim is another key; the file's name and folder, and a clip's comment, are not in it (a file moved, or a comment
    edited, made the take and each stem ducked by it again).  A clip whose comment or file's name alone differs is no
    change between two versions."""
    from musiclib import clips, compare, render
    from musiclib.model import Clock

    clip = {'file': 'clips/a.wav', 'sha256': 'a' * 64, 'at': {'bar': 1, 'beat': 1}, 'trim': [0, 1]}
    s = _song('Keys', [('a', 4)])
    s.project['tracks'][0]['mix']['duck'] = {'by': 'rec', 'depth_db': 6}
    s.part('rec', 'melody', engine='clips', clips=[clip])
    cfg = {'ffmpeg': {'sha256': 'f' * 64}}

    def keys(**edit):
        p = copy.deepcopy(s.project)
        p['tracks'][1]['clips'][0].update(edit)
        take = render.synthesis_identity(
            p, Clock(p), p['tracks'][1], {'clips': clips.dependencies(p['tracks'][1], cfg)}, 'r'
        )
        stem = render.stem_identity(p, p['tracks'][0], "the take's key", 'its samples', 9600, 'e', cfg)
        return p, render.digest(take), render.digest(stem)

    p0, take, stem = keys()
    for edit in ({'comment': 'the second take'}, {'file': 'recordings/b.flac'}):
        p1, *same = keys(**edit)
        assert same == [take, stem], (edit, 'moved a key')
        assert clips.changed(p0['tracks'][1], p1['tracks'][1]) == [], edit
        assert compare.changed_place(p0, p1) is None, edit
    for edit in ({'gain_db': -3}, {'sha256': 'b' * 64}, {'at': {'bar': 2, 'beat': 1}}, {'trim': [0, 0.5]}):
        p1, *other = keys(**edit)
        assert other[0] != take and other[1] != stem, (edit, 'left a key as it was')
        assert len(clips.changed(p0['tracks'][1], p1['tracks'][1])) == 1, edit
    return {'same': 2, 'other': 4}


def clips_assembled_and_held(S):
    """A take is assembled in time that grows with its length, however short its loops (2 ms repeated for 100 s took
    minutes: every repeat counted the ones before it), each repeat in its place; and what a part needs of the memory
    counts the files it decodes, one recording once however many clips play it, one let go once no later clip does.  The
    clips' gains set their balance alone, and a clip is said to be silent at the level its part plays at."""
    work = S['work']
    import time
    import weakref

    from musiclib import audio, clips
    from musiclib.model import Clock
    from musiclib.render import part_memory

    folder = work / 'clips_assembled'
    x = np.linspace(-0.5, 0.5, 96, dtype=np.float32)  # 2 ms
    write_wav(folder / 'clips' / 'tick.wav', x)
    p = _piece(folder, lambda f: [clips.clip(f, 'clips/tick.wav', bar=1, loop={'until': {'bar': 51}})], bars=50)
    frames = 100 * RATE
    began = time.monotonic()
    record = clips.render(p['tracks'][0], Clock(p), folder, None, folder / 'take.wav', frames)
    took = time.monotonic() - began
    take = np.array(audio.read_wav(folder / 'take.wav')[0])
    assert np.array_equal(take[:, 1], np.tile(x, frames // 96)) and record['clips'][0]['end'] == 100.0, record
    assert took < 10, f'{took:.1f} s for 50,000 repeats of 2 ms'
    # a clip of which nothing is heard is marked (no one who made the piece heard it): a recording of silence, and one
    # trimmed past its sound; one under a 16-bit step of the scale is, one at that step is not
    late = np.concatenate([tone(1.0, 220), np.zeros((RATE, 2), dtype=np.float32)])
    step = np.full(RATE, 2.0**-15, dtype=np.float32)
    for name, y in {'none': step * 0, 'late': late, 'step': step, 'under': step * 0.99}.items():
        write_wav(folder / 'clips' / f'{name}.wav', y)
    row = lambda name, bar, **more: clips.clip(folder, f'clips/{name}.wav', bar=bar, **more)
    rows = [row('none', 1), row('late', 2, trim=[1.2, 1.9]), row('late', 3), row('step', 4), row('under', 5)]
    q = _piece(folder, lambda f: rows, bars=6)
    record = clips.render(q['tracks'][0], Clock(q), folder, None, folder / 'quiet.wav', 12 * RATE)
    # nothing is heard of a clip at the part's level: the last is, where the render raises the take by 40 dB
    raised = clips.take_rows(q['tracks'][0], record, 40.0)
    assert [r['clip'] for r in raised if 'silent' in r] == [0, 1], raised
    # one that still plays where the take ends is named, unless nothing is heard of it, and sounds to there (its row said
    # that it went on, and the reverb was set for the seconds no one hears)
    early = clips.render(q['tracks'][0], Clock(q), folder, None, folder / 'early.wav', int(8.5 * RATE))
    loud, low = (clips.take_rows(q['tracks'][0], early, gain) for gain in (40.0, 0.0))
    assert (clips.past({'rec': loud}), clips.past({'rec': low})) == (['rec.clips[4] (under.wav)'], []), loud
    assert clips.past({'rec': raised}) == [] and loud[4]['end'] == 8.5 and raised[4]['end'] == 9.0, (loud, raised)
    # the gains are the balance among the clips, so a lone clip's changes nothing (one of a quiet recording at -18 dB asked
    # for more gain than a part is given, and stopped the render)
    made = {}
    for case, gains in {'one': (0,), 'one low': (-18,), 'two': (0, -12), 'two low': (-30, -42)}.items():
        g = _piece(folder, lambda f: [row('late', 1 + k, gain_db=db, trim=[0, 1]) for k, db in enumerate(gains)])
        clips.render(g['tracks'][0], Clock(g), folder, None, folder / 'gains.wav', 4 * RATE)
        made[case] = np.array(audio.read_wav(folder / 'gains.wav')[0])
    assert np.array_equal(made['one'], made['one low']) and np.array_equal(made['two'], made['two low'])
    assert np.array_equal(made['one'][: 2 * RATE], made['two'][: 2 * RATE]) and not np.array_equal(
        *list(made.values())[1:3]
    )
    # nor does one of silence beside it, at a higher gain (the quiet one then asked for the gain it had been spared)
    g = _piece(folder, lambda f: [row('late', 1, gain_db=-18, trim=[0, 1]), row('none', 2, trim=[0, 1])])
    beside = clips.render(g['tracks'][0], Clock(g), folder, None, folder / 'gains.wav', 4 * RATE)
    apart = np.abs(np.array(audio.read_wav(folder / 'gains.wav')[0]) - made['one']).max()
    peaks = [r['peak'] for r in beside['clips']]
    assert apart < 1e-6 and abs(peaks[0] - np.abs(made['one']).max()) < 1e-6 and peaks[1] == 0, (apart, peaks)
    # the balance is held by the loudest as heard, wherever it stands and whatever its gain: it plays as its file does
    write_wav(folder / 'clips' / 'soft.wav', late * 0.01)
    for pair in ((('late', -12), ('late', 0)), (('soft', 0), ('late', -6))):
        rows = [row(name, 1 + k, gain_db=db, trim=[0, 1]) for k, (name, db) in enumerate(pair)]
        g = _piece(folder, lambda f: rows)
        clips.render(g['tracks'][0], Clock(g), folder, None, folder / 'gains.wav', 4 * RATE)
        got = np.array(audio.read_wav(folder / 'gains.wav')[0])
        assert np.abs(got[2 * RATE :] - made['one'][: 2 * RATE]).max() < 1e-6, pair
    marked = {'rec': clips.take_rows(q['tracks'][0], record)}
    assert [r['clip'] for r in marked['rec'] if 'silent' in r] == [0, 1, 4], marked
    assert clips.unheard(marked) == {
        'rec': [{'clip': k, 'file': f'{n}.wav'} for k, n in ((0, 'none'), (1, 'late'), (4, 'under'))]
    }
    assert clips.unheard({'rec': marked['rec'][2:4], 'keys': []}) == {}
    write_wav(folder / 'clips' / 'long.wav', tone(60.0, 220))
    write_wav(folder / 'clips' / 'half.wav', tone(30.0, 330))
    (folder / 'clips' / 'hour.flac').write_bytes(b'fLaC' + bytes(400_000))
    row = lambda name, bar: clips.clip(folder, f'clips/{name}.wav', bar=bar, trim=[0, 1])
    needs = {}
    for case, rows in {
        'tick': [row('tick', 1) | {'trim': [0, 0.001]}],
        'long': [row('long', 1)],
        'long twice': [row('long', 1), row('long', 3)],
        'long, then half': [row('long', 1), row('half', 3)],
        'long, half, long': [row('long', 1), row('half', 3), row('long', 5)],
        # a compressed file is decoded as far as its clips play it, and held from where the first of them begins
        'a cue of an hour': [clips.clip(folder, 'clips/hour.flac', bar=b, trim=[600 + b, 601 + b]) for b in (1, 3)],
    }.items():
        q = _piece(folder, lambda f: rows, bars=50)
        with clips.reading(folder):
            needs[case] = part_memory(q['tracks'][0], Clock(q), frames, None)
    # and so the take holds them: as each file is decoded, every one whose last clip has been placed is let go
    real, still, seen = clips.decode, [], {}

    def decode(path, cfg, rate=RATE, span=(0, None)):
        still.append((path.name, sorted(n for n, r in seen.items() if r() is not None)))
        x = real(path, cfg, rate, span)
        seen[path.name] = weakref.ref(x)
        return x

    rows = [row('long', 1), row('half', 3), row('long', 5), row('tick', 7) | {'trim': [0, 0.001]}]
    q = _piece(folder, lambda f: rows, bars=50)
    clips.decode = decode
    try:
        clips.render(q['tracks'][0], Clock(q), folder, None, folder / 'held.wav', 8 * RATE)
    finally:
        clips.decode = real
    assert still == [('long.wav', []), ('half.wav', ['long.wav']), ('tick.wav', [])], still
    # a finished render's spans are read as its take sounded, to the frame: a clip that ends 10 ms into a bar is not
    # held there for the readers of the render either (its start and its length rounded apart, it was by a frame, and
    # the keys were to be cut under a melody that had ended)
    write_wav(folder / 'clips' / 'hair.wav', np.full(227848, 0.1, dtype=np.float32))
    for more in (0, 1):
        write_wav(folder / 'clips' / 'hair.wav', np.full(227848 + more, 0.1, dtype=np.float32))
        q = _piece(folder, lambda f: [clips.clip(f, 'clips/hair.wav', bar=1, beat=3)], tempo=76)
        t, clock = q['tracks'][0], Clock(q)
        record = clips.render(t, clock, folder, None, folder / 'hair_take.wav', 10 * RATE)
        rows = clips.take_rows(t, record)
        saved = {'rec': [(r['start'], r['end'], r['clip']) for r in rows]}
        read = []
        for ctx in (clips.reading(folder), clips.reading(None, saved=saved)):
            with ctx:
                read.append(
                    (clips.sounding(t, clock, 8, 12), [round(b * RATE) for _, b, _, _ in clips.spans(t, clock)])
                )
        assert read[0] == read[1] == (([], bool(more), False), [303158 + 480 + more]), (more, read)
    # what the mix takes a clips part for: the seconds it is heard in the take, no more, and nothing where it has no clip
    # (an empty one, as a passage between its clips has, set the lead's compressor by its level)
    from musiclib import mixbus

    q = _piece(folder, lambda f: [clips.clip(f, 'clips/long.wav', bar=1)], bars=2)
    q['clock']['tail_seconds'] = 2
    with clips.reading(folder):
        assert mixbus.held_spans(q['tracks'][0], Clock(q)) == [(0.0, 6.0)]
        assert clips.sounding(q['tracks'][0], Clock(q), 4, 8) == ([], True, False)
    levels = [mixbus.lead_threshold_2(q)]
    q['tracks'][0]['clips'] = []
    assert mixbus.lead_threshold_2(q) is None and levels[0] is not None, levels
    more = {k: round((v - needs['tick']) / (RATE * 8), 1) for k, v in needs.items()}  # in seconds of stereo float32
    held = {'tick': 0, 'long': 60, 'long twice': 60, 'long, then half': 60, 'long, half, long': 90}
    assert more == {**held, 'a cue of an hour': 3}, more
    return {'took_s': round(took, 2), 'held_s': more}


def example_with_synth():
    """The example project, its first part on the built-in synth (a part of another engine than clips)."""
    from make_example import example

    p = example()
    t = p['tracks'][0]
    for k in ('soundfont', 'patch', 'key_map', 'character', 'program', 'bank'):
        t.pop(k, None)
    t.update(engine='synth', synth={'preset': 'warm_pad'})
    return p


def clips_render_at_their_level(S):
    """A clips part rendered: its take places each clip on the played clock, a file at another rate decoded through the
    configured FFmpeg; the part's level_dbfs sets its stem's level from its take (-18 and -30 give stems 12 dB apart);
    two clips at 0 and -12 dB keep 12 dB between them; a second render takes the take from the cache; a changed file
    stops the render before anything is made; the render keeps each clip's span (clip_spans.json)."""
    work = S['work']
    if not S.get('config'):
        raise AssertionError('needs a configuration')
    from musiclib import audio, clips

    env = {k: v for k, v in os.environ.items() if k != 'MUSIC_SKILL_CONFIG'}

    def render(folder, out, cache):
        return subprocess.run(
            [sys.executable, str(SCRIPTS / 'studio.py'), 'render', str(folder / 'song.json'), '--output', str(out)]
            + ['--config', str(S['config']), '--cache', str(cache), '--draft'],
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',  # a message in the console's code page (Windows' own, in its language) shown, not lost
            env=env,
        )

    levels = {}
    for level in (-18, -30):
        folder = work / f'clips_level_{-level}'
        write_wav(folder / 'clips' / 'rec.wav', tone(2.0, 440))
        _piece(folder, lambda f: [clips.clip(f, 'clips/rec.wav', bar=2)], level=level)
        out = work / f'clips_level_render_{-level}'
        if not out.exists():
            r = render(folder, out, work / 'clips_cache')
            assert r.returncode == 0, r.stderr[-900:]
        stem, _ = audio.read_wav(out / 'stems' / 'rec.wav')
        levels[level] = audio.level_of(np.array(stem), 'active_rms')
        spans = json.loads((out / 'clip_spans.json').read_text(encoding='utf-8'))['parts']['rec']
        assert spans[0]['file'] == 'rec.wav' and spans[0]['start'] == 2.0, spans
    assert abs((levels[-18] - levels[-30]) - 12) < 0.2, levels
    # a quiet recording's one clip lowered by 18 dB: the part's level alone is its level (the render asked for more gain
    # than a part is given, and stopped)
    folder = work / 'clips_level_low'
    write_wav(folder / 'clips' / 'rec.wav', tone(2.0, 440, level=0.004))
    _piece(folder, lambda f: [clips.clip(f, 'clips/rec.wav', bar=2, gain_db=-18)], level=-18)
    r = render(folder, folder / 'r', work / 'clips_cache')
    assert r.returncode == 0, r.stderr[-900:]
    low = audio.level_of(np.array(audio.read_wav(folder / 'r' / 'stems' / 'rec.wav')[0]), 'active_rms')
    assert abs(low - levels[-18]) < 0.1 and 'Nothing is heard' not in r.stdout, (low, levels, r.stdout[-600:])
    # What a part may ask for: 60 dB, since four soft notes at the top of a piano ask for 44 to 53 in a part of usual level
    # and are no silence; over that it is refused with its figures.  Around the part an audition plays, one that asks for
    # more than 45 keeps its own level.
    from musiclib.render import render as made

    for case, asks, quiet, heard in (
        ('asks_50', 50, False, True),
        ('asks_59', 59.5, False, True),
        ('asks_60', 60.5, False, False),
        ('around_44', 44.5, True, True),
        ('around_45', 45.5, True, False),
    ):
        folder = work / f'clips_level_{case}'
        write_wav(folder / 'clips' / 'rec.wav', tone(2.0, 440, level=10 ** ((-18 - asks + 3.01) / 20)))
        _piece(folder, lambda f: [clips.clip(f, 'clips/rec.wav', bar=2)], level=-18)
        said, row = '', {}
        try:
            made(
                folder / 'song.json',
                folder / 'r',
                S['config'],
                work / 'clips_cache',
                draft=True,
                quiet={'rec'} if quiet else (),
            )
            row = json.loads((folder / 'r' / 'stem_receipts.json').read_text(encoding='utf-8'))[0]
        except ValueError as e:
            said = str(e)
        if heard:
            assert abs(row.get('gain_db', 0) - asks) < 0.2 and 'nearly_silent' not in row, (case, row, said)
        elif quiet:
            assert row.get('nearly_silent') is True and row['gain_db'] == 0, (case, row, said)
        else:
            assert 'rec: its clips are nearly silent (-78.5 dBFS' in said and '+60.5 dB' in said, (case, said)
    # two clips 12 dB apart, the second at another rate (FFmpeg): their balance kept under the part's level
    folder = work / 'clips_balance'
    write_wav(folder / 'clips' / 'a.wav', tone(1.0, 440))
    write_wav(folder / 'clips' / 'b44.wav', tone(1.0, 440, rate=44100)[:, 0], rate=44100, bits=16)
    write_wav(folder / 'clips' / 'hush.wav', tone(0.5, 440) * 0)
    rows = (('a', 1, 0), ('b44', 3, -12), ('hush', 4, 0))
    _piece(folder, lambda f: [clips.clip(f, f'clips/{n}.wav', bar=bar, gain_db=db) for n, bar, db in rows])
    out = work / 'clips_balance_render'
    if not out.exists():
        r = render(folder, out, work / 'clips_cache')
        assert r.returncode == 0, r.stderr[-900:]
        assert 'Nothing is heard of rec.clips[2] (hush.wav): only silence plays there.' in r.stdout, r.stdout[-900:]
    stem, _ = audio.read_wav(out / 'stems' / 'rec.wav')
    stem = np.array(stem)
    first = audio.level_of(stem[int(0.1 * RATE) : int(0.9 * RATE)], 'active_rms')
    second = audio.level_of(stem[int(4.1 * RATE) : int(4.9 * RATE)], 'active_rms')
    assert abs((first - second) - 12) < 0.5, (first, second)
    # a file renamed and a comment written: the same take, with the file's new name; its record of the clips gone, the
    # take is made again with it (it was used without, and the render had no span for analyze, still and video to read)
    p = json.loads((folder / 'song.json').read_text(encoding='utf-8'))
    (folder / 'clips' / 'a.wav').replace(folder / 'clips' / 'renamed.wav')
    p['tracks'][0]['clips'][0].update(file='clips/renamed.wav', comment='the first take')
    save_json(folder / 'song.json', p)
    for case, hit in (('renamed', True), ('record gone', False)):
        out = work / f'clips_balance_{case.replace(" ", "_")}'
        r = render(folder, out, work / 'clips_cache')
        assert r.returncode == 0, r.stderr[-900:]
        row = json.loads((out / 'stem_receipts.json').read_text(encoding='utf-8'))[0]
        assert row['cache_hit'] == hit, (case, row['cache_hit'], row.get('cache_rejected'))
        spans = json.loads((out / 'clip_spans.json').read_text(encoding='utf-8'))['parts']['rec']
        assert [x['file'] for x in spans] == ['renamed.wav', 'b44.wav', 'hush.wav'], (case, spans)
        # said of a take from the cache as of one made now
        assert [x.get('silent') for x in spans] == [None, None, True] and 'rec.clips[2] (hush.wav)' in r.stdout, case
        (work / 'clips_cache' / row['cache_key'] / 'clips.json').unlink()
    (folder / 'clips' / 'renamed.wav').replace(folder / 'clips' / 'a.wav')
    p['tracks'][0]['clips'][0]['file'] = 'clips/a.wav'
    save_json(folder / 'song.json', p)
    # a changed file: refused before anything is made
    write_wav(folder / 'clips' / 'a.wav', tone(1.0, 330))
    r = render(folder, work / 'clips_balance_changed', work / 'clips_cache')
    assert r.returncode == 2 and 'is not the file the clip names' in r.stderr, r.stderr[-500:]
    return {'levels_db': {k: round(v, 2) for k, v in levels.items()}, 'balance_db': round(first - second, 2)}


def clips_of_each_format_rendered(S):
    """A FLAC, an Ogg and an MP3 made by the configured FFmpeg play as the WAV they were made of: each at its place
    within a millisecond and at its level within half a decibel, at the render's rate and at 44.1 kHz; one cut out of a
    longer file without encoding it anew tells no length and is played whole; a FLAC cut short stops the render, naming
    the part, the clip and the file."""
    work = S['work']
    if not S.get('config'):
        raise AssertionError('needs a configuration')
    from musiclib import audio, clips, roll, sf2

    ffmpeg = audio.load_config(S['config'])['ffmpeg']['path']
    have = roll.encoders(ffmpeg)  # (Homebrew's FFmpeg has no libvorbis: there no Ogg Vorbis is made to be played)
    assert 'libvorbis' in have or not os.environ.get('MUSIC_SKILL_REQUIRE_OGG')
    folder = work / 'clips_formats'
    t = np.arange(int(0.5 * RATE)) / RATE
    ways = {
        'flac': ['-c:a', 'flac'],
        'ogg': ['-c:a', 'libvorbis', '-q:a', '6'],
        'mp3': ['-c:a', 'libmp3lame', '-b:a', '256k'],
    }
    ways = {kind: how for kind, how in ways.items() if how[1] in have}
    rows = []
    for k, rate in enumerate((48000, 44100)):
        n = np.arange(int(0.5 * rate)) / rate
        burst = 0.5 * np.sin(2 * np.pi * 1000 * n) * np.exp(-n * 12)
        wav = write_wav(folder / 'clips' / f'made{rate}.wav', np.stack([burst, burst], axis=1), rate=rate)
        for j, (kind, how) in enumerate(ways.items()):
            to = folder / 'clips' / f'made{rate}.{kind}'
            r = subprocess.run(
                [ffmpeg, '-hide_banner', '-nostdin', '-y', '-i', str(wav), *how, str(to)], capture_output=True
            )
            assert r.returncode == 0 and to.is_file(), r.stderr[-400:]
            rows.append((kind, rate, 1 + k * 3 + j))  # a bar each, 2 s
    _piece(folder, lambda f: [clips.clip(f, f'clips/made{rate}.{kind}', bar=b) for kind, rate, b in rows], bars=6)
    r = _cli('studio.py', 'render', folder / 'song.json', '--config', S['config'], '--output', folder / 'r', '--draft')
    assert r.returncode == 0, r.stderr[-900:]
    stem = np.array(audio.read_wav(folder / 'r' / 'stems' / 'rec.wav')[0])[:, 0].astype(np.float64)
    whole = 0.5 * np.sin(2 * np.pi * 1000 * t) * np.exp(-t * 12)
    got = {}
    for kind, rate, bar in rows:
        at = (bar - 1) * 2 * RATE
        x = (
            np.concatenate([np.zeros(480), stem[at : at + len(t) + 480]])
            if at == 0
            else stem[at - 480 : at + len(t) + 480]
        )
        fit = np.correlate(x, whole, 'valid')
        k = int(np.argmax(fit))
        got[f'{kind} {rate}'] = (round((k - 480) / 48, 2), round(20 * np.log10(fit[k] / (whole @ whole)), 2))
    late, level = zip(*got.values())
    assert max(map(abs, late)) <= 1 and max(level) - min(level) < 0.5, got  # (ms late, dB of the part's level)
    # a trim's frames are the whole file's own, each format decoded from its start (FFmpeg asked to seek began an MP3 tens
    # of milliseconds off), and no more is decoded than it reaches
    cfg = audio.load_config(S['config'])
    for kind, rate, _ in rows:
        file = folder / 'clips' / f'made{rate}.{kind}'
        all_of_it = clips.decode(file, cfg)
        # half a second of each, as its file tells (an Ogg came 128 frames short, and its loop off the beat)
        assert len(all_of_it) == 24000 == round(clips.header_seconds(file) * RATE), (kind, rate, len(all_of_it))
        for a, b in ((0, 4800), (4801, 9603), (12000, None)):
            part = clips.decode(file, cfg, span=(a, b))
            assert np.array_equal(part, all_of_it[a:b]), (kind, rate, a, b, part.shape, all_of_it.shape)
    # and a short Ogg sounds to its end: as FFmpeg trims one of half a second at 16 kHz, its last 16 ms were missing
    level = lambda part: round(20 * np.log10(np.sqrt(np.mean(part**2)) + 1e-9), 1)
    if 'ogg' in ways:
        steady = write_wav(folder / 'clips' / 'steady.wav', 0.3 * np.sin(np.arange(8000)[:, None] / 6), rate=16000)
        ogg = steady.with_suffix('.ogg')
        argv = [ffmpeg, '-hide_banner', '-nostdin', '-y', '-i', str(steady), *ways['ogg'], str(ogg)]
        subprocess.run(argv, capture_output=True, check=True)
        whole = sf2.has_libvorbis(ffmpeg)
        x = clips.decode(ogg, cfg)[:, 0]
        assert len(x) == 24000 and (not whole or level(x[-480:]) > level(x) - 3), (len(x), level(x[-480:]))
        # and by an FFmpeg with no libvorbis, which trims it: at its place, as long as it tells
        sf2._decoders[ffmpeg] = False
        try:
            y = clips.decode(ogg, cfg)[:, 0]
        finally:
            sf2._decoders[ffmpeg] = whole
        assert len(y) == 24000 and np.abs(y[480:-960] - x[480:-960]).max() < 0.01, (len(y), level(y[480:-960]))
    # one cut out of a longer file without encoding it anew keeps the places it had there: it does not tell how long it
    # is, and all that decodes of it is played (its length was told wrong, and the last hit of one was cut off by it);
    # encoded anew the same seconds do, though FFmpeg has an Ogg made so begin late
    n = np.arange(int(3 * RATE)) / RATE
    hits = sum(0.5 * np.sin(2 * np.pi * 3000 * n) * ((n >= at) & (n < at + 0.02)) for at in (0.1, 2.02))
    write_wav(folder / 'clips' / 'cue.wav', np.stack([hits + 0.05 * np.sin(2 * np.pi * 300 * n)] * 2, axis=1))
    if 'libopus' in have:
        ways['opus.ogg'] = ['-c:a', 'libopus', '-b:a', '96k']
    told = {}
    for kind, how in ways.items():
        whole, cued, anew = (folder / 'clips' / f'{name}.{kind}' for name in ('cue', 'cued', 'anew'))
        for argv in (
            ['-i', str(whole.with_name('cue.wav')), *how, str(whole)],
            ['-ss', '1.003', '-i', str(whole), '-t', '1.05', '-c:a', 'copy', str(cued)],
            ['-ss', '1.003', '-i', str(whole), '-t', '1.05', *how, str(anew)],
        ):
            subprocess.run([ffmpeg, '-hide_banner', '-nostdin', '-y', *argv], capture_output=True, check=True)
        x = clips.decode(cued, cfg)[-round(0.12 * RATE) :, 0]
        high = np.abs(x - np.convolve(x, np.ones(16) / 16, 'same'))[8:-8].max()  # (3 kHz stays, 300 Hz goes)
        a, b, c = map(clips.header_seconds, (whole, cued, anew))
        told[kind] = (a == 3, b and abs(b - 1.05) < 0.1, abs(c - 1.05) < 0.02, bool(high > 0.2))
    # (an MP3 cut so is frames and no more, and they are its length)
    assert told == {k: (True, True if k == 'mp3' else None, True, True) for k in ways}, told
    cut = folder / 'clips' / 'cut.flac'
    cut.write_bytes((folder / 'clips' / 'made48000.flac').read_bytes()[:3000])
    _piece(folder, lambda f: [clips.clip(f, 'clips/cut.flac', bar=1)], bars=2)
    r = _cli('studio.py', 'render', folder / 'song.json', '--config', S['config'], '--output', folder / 'r2', '--draft')
    assert r.returncode == 2 and "rec.clips[0].file 'clips/cut.flac' could not be read" in r.stderr, r.stderr[-600:]
    # a recording still playing where the file ends is named, with what ends it in the piece (the advice spoke of note
    # releases and of a longer tail, which it would have filled too)
    write_wav(folder / 'clips' / 'rain.wav', tone(20.0, 440, level=0.1))
    song = _piece(folder, lambda f: [clips.clip(f, 'clips/rain.wav', bar=1, fade_out=2)], bars=1)
    for draft, code in ((['--draft'], 0), ([], 2)):
        out = folder / f'r3{len(draft)}'
        r = _cli('studio.py', 'render', folder / 'song.json', '--config', S['config'], '--output', out, *draft)
        said = r.stdout if draft else r.stderr
        assert r.returncode == code and 'ec.clips[0] (rain.wav) still plays where the file ends' in said, (
            code,
            said[-900:],
        )
        assert 'a trim, or a loop.until' in said and 'more second' not in said, said[-900:]
    song['tracks'][0]['clips'][0]['trim'] = [0, 2]
    save_json(folder / 'song.json', song)
    r = _cli('studio.py', 'render', folder / 'song.json', '--config', S['config'], '--output', folder / 'r4')
    assert r.returncode == 0, r.stderr[-900:]
    return {'placed': got}


def clips_known_to_every_worker(S):
    """What a render makes in threads of its own reads a clip's length as the render does: a pad ducked by half a second
    looped, and a game loop's seam after a recording that ended in its first bar, come out as with each clip's trim
    written (the pad's stem sample for sample; the pad dipped at the loop's first repeat alone, and the seam said the
    recording was held to the loop's end).  A FLAC's length, which no header here gives, is known to a render as it plays:
    the pad ducked by the same half second as a FLAC, its take made or from the cache, is the same stem."""
    work = S['work']
    if not S.get('config'):
        raise AssertionError('needs a configuration')
    from musiclib import audio, clips

    made, ffmpeg = {}, audio.load_config(S['config'])['ffmpeg']['path']
    for case in ('written', 'left out', 'a flac', 'a flac again'):
        folder = work / f'clips_workers_{case.replace(" ", "_")}'
        write_wav(folder / 'clips' / 'kick.wav', tone(0.5, 60))  # a beat at 120 BPM
        write_wav(folder / 'clips' / 'horn.wav', tone(1.5, 440))
        kind = 'flac' if 'flac' in case else 'wav'
        if kind == 'flac':
            for name in ('kick', 'horn'):
                at = [str(folder / 'clips' / f'{name}.{x}') for x in ('wav', 'flac')]
                subprocess.run(
                    [ffmpeg, '-hide_banner', '-nostdin', '-y', '-i', at[0], at[1]], capture_output=True, check=True
                )
        trim = lambda n: {'trim': [0, n]} if case == 'written' else {}
        s = _song('Workers', [('a', 4)], keys=False)
        s.project['loop'] = {'start_bar': 0}
        pad = s.part('pad', 'harmony', engine='synth', synth={'preset': 'warm_pad'}, mix={'level_dbfs': -18})
        pad.note(1, 1, 60, 16, 90)
        s.project['tracks'][0]['mix']['duck'] = {'by': 'kick', 'depth_db': 18}
        if case == 'a flac again':  # the kick's take is in the cache, and only the pad's own depth is another
            s.project['tracks'][0]['mix']['duck']['hold_ms'] = 21
        beat = clips.clip(folder, f'clips/kick.{kind}', bar=1, loop={'until': {'bar': 5}}, **trim(0.5))
        s.part('kick', 'drums', engine='clips', clips=[beat], mix={'level_dbfs': -14})
        horn = clips.clip(folder, f'clips/horn.{kind}', bar=1, **trim(1.5))
        s.part('horn', 'melody', engine='clips', clips=[horn], mix={'level_dbfs': -20})
        save_json(folder / 'song.json', s.project)
        out = folder / 'r'
        cache = work / f'clips_workers_cache_{kind}'
        r = _cli(
            *('studio.py', 'render', folder / 'song.json', '--config', S['config'], '--output', out, '--draft'),
            *('--cache', cache),
        )
        assert r.returncode == 0, r.stderr[-900:]
        stem = np.array(audio.read_wav(out / 'stems' / 'pad.wav')[0])
        seam = json.loads((out / 'report.json').read_text(encoding='utf-8'))['loop']['seam']
        made[case] = (stem, seam['abruptness']['sounding_at_end'], seam['timbre'])
    (x, held, timbre), (y, held2, timbre2) = made['written'], made['left out']

    def dips(z):
        """How far under each beat's level (from 0.2 s into it) its quietest 10 ms after the beat lies, in dB."""
        e = 20 * np.log10(np.sqrt((z[: 8 * RATE, 0].reshape(-1, 480) ** 2).mean(axis=1)) + 1e-9)
        return [
            round(float(np.median(e[b * 50 + 20 : b * 50 + 45]) - e[b * 50 : b * 50 + 6].min()), 1) for b in range(16)
        ]

    assert np.array_equal(x, y), (dips(x), dips(y))
    assert min(dips(y)) > 9 and held == held2 == {'pad': 1, 'kick': 1} and timbre == timbre2, (dips(y), held, held2)
    (z, held3, _), (again, held4, _) = made['a flac'], made['a flac again']
    assert np.array_equal(x, z) and min(dips(again)) > 9 and held3 == held4 == held, (
        dips(z),
        dips(again),
        held3,
        held4,
    )
    return {'dips_db': dips(y)}


def _asked(p, folder, out):
    """The identifiers review asks of the project `p`, its clips' files read in `folder`, and its summary."""
    from musiclib import clips
    from musiclib.review import review

    with clips.reading(folder):
        r = review(p, out)
    return [q['id'] for q in r['questions']], r


def _song(name, sections, tempo=120, style=None, keys=True):
    """A piece of these sections, with a keyboard playing the same whole note in every bar where `keys`."""
    from musiclib.builder import Song

    s = Song(name, bars=sum(n for _, n in sections), tempo=tempo, tail_seconds=2, **({'style': style} if style else {}))
    for sid, n in sections:
        s.section(sid, n)
    if keys:
        k = s.part('keys', 'harmony', engine='synth', synth={'preset': 'warm_pad'})
        for bar in range(1, s.project['clock']['bars'] + 1):
            k.note(bar, 1, 60, 4, velocity=70)
    return s


def clips_read_by_the_plan_and_the_sections(S):
    """The plan and the sections read a part that plays audio files by its clips' spans: a clip planned in the intro
    draws no plan question, a recorded solo planned to lead its span draws no "silent there", and the sections around
    it, a keyboard repeating under it, draw no sections_alike or literal_returns; two different recordings at the same
    offsets are not a repeat (one recording is); a recording held across a section planned to be led by it draws no
    plan question, and a section where nothing sounds still does; one whose length its file does not tell is said neither
    to sound nor to be silent in the sections after its own; the clock is the one the render plays, its own where it gives
    up the tempo changes version 2 draws; `profile` names it where it sounds; the plan's
    dynamics, read from velocities, are left unread where a recording sounds in what they compare."""
    work = S['work']
    from musiclib import clips, views

    folder = work / 'clips_plan'
    write_wav(folder / 'clips' / 'solo.wav', tone(4.0, 440))  # two bars at 120 BPM
    write_wav(folder / 'clips' / 'kit.wav', tone(1.0, 110))
    write_wav(folder / 'clips' / 'other.wav', tone(4.0, 660))
    write_wav(folder / 'clips' / 'long.wav', tone(8.0, 330))  # four bars
    s = _song('Plan', [('intro', 2), ('verse', 4), ('out', 2)])
    s.part(
        'rec',
        'melody',
        engine='clips',
        clips=[
            clips.clip(folder, 'clips/kit.wav', bar=1, loop={'until': {'bar': 3}}),
            clips.clip(folder, 'clips/solo.wav', bar=3),
        ],
    )
    s.project['plan'] = {
        'identity': 'a recorded solo',
        'high_point': {'section': 'verse', 'means': 'the solo'},
        'sections': [
            {'section': 'intro', 'sounds': ['keys', 'rec']},
            {'section': 'verse', 'leads': [{'part': 'rec', 'from': [3, 1], 'to': [5, 1]}]},
            {'section': 'out', 'sounds': ['keys']},
        ],
    }
    asked, r = _asked(s.project, folder, work / 'clips_plan_review')
    assert not [q for q in asked if q.startswith(('plan', 'sections_alike', 'literal_returns'))], asked
    assert r['plan']['differences'] == 0 and r['plan']['kept'] == 3, r['plan']
    # as with a sound that is no WAV, or on a bar line that falls between two frames (110 BPM), or on the clock a render
    # plays, whose sections begin later than written where version 2 slows into them: a recording that ends with a
    # section is not in the next
    from musiclib import perform
    from musiclib.model import Clock

    headed(folder / 'clips' / 'door.mp3', 40 * 1152, skip=0)  # a second
    write_wav(folder / 'clips' / 'exact.wav', np.zeros(209455))
    ends = {}
    for case in ('door', 'exact', 'played'):
        lengths = [('a', 2), ('b', 2)] if case != 'played' else [(x, 4) for x in 'cdefab']
        s = _song(f'Ends {case}', lengths, tempo=110 if case == 'exact' else 120)
        if case == 'played':
            s.project['performance'] = {'version': 2}
            clock = perform.clock_played(s.project)
            write_wav(folder / 'clips' / 'played.wav', np.zeros(round(clock.seconds(80) * RATE)))
            late = clock.seconds(80) - Clock(s.project).seconds(80)
            assert late > 0.02, late  # else this case shows nothing
        name = {'door': 'door.mp3', 'exact': 'exact.wav', 'played': 'played.wav'}[case]
        s.part('rec', 'melody', engine='clips', clips=[clips.clip(folder, f'clips/{name}', bar=1)])
        s.project['plan'] = {
            'identity': 'a recording that ends with a section',
            'high_point': {'section': 'a', 'means': 'the recording'},
            'sections': [{'section': 'a', 'sounds': ['keys', 'rec']}, {'section': 'b', 'sounds': ['keys']}],
        }
        save_json(folder / f'{case}.json', s.project)
        r = _cli('studio.py', 'review', folder / f'{case}.json', '--output', work / f'clips_ends_{case}', '--json')
        assert r.returncode == 0, r.stderr[-600:]
        r = json.loads(r.stdout)
        ends[case] = [q['id'] for q in r['questions'] if q['id'].startswith('plan')]
        assert [x['active_tracks'] for x in r['sections']][-2:] == [['keys', 'rec'], ['keys']], (case, r['sections'])
    assert ends == {'door': [], 'exact': [], 'played': []}, ends
    # a recording whose length its file does not tell (a FLAC written as a stream) may sound in the section after its own,
    # or not: neither is said, the lines of the plan that hang on it are not read there (review asked why it sounded), and
    # the glance shows that it may; one that differs besides is still asked
    headed(folder / 'clips' / 'stream.flac', 48000, count=0)
    untold = {}
    for case, sounds in (('as planned', ['keys']), ('planned on', ['keys', 'rec']), ('silent', ['keys', 'bass'])):
        s = _song('Stream', [('a', 2), ('b', 2)])
        s.part('bass', 'bass', engine='synth', synth={'preset': 'warm_pad'}).note(1, 1, 36, 8)
        s.part('rec', 'melody', engine='clips', clips=[clips.clip(folder, 'clips/stream.flac', bar=1)])
        led = [{'part': 'rec', 'from': [3, 1], 'to': [5, 1]}] if case == 'planned on' else 'rec'
        s.project['plan'] = {
            'identity': 'a recording written as a stream',
            'high_point': {'section': 'a', 'means': 'the recording'},
            'sections': [
                {'section': 'a', 'sounds': ['keys', 'rec', 'bass'], 'leads': 'rec'},
                {'section': 'b', 'sounds': sounds, 'leads': led},
            ],
        }
        asked, r = _asked(s.project, folder, work / f'clips_stream_{case.replace(" ", "_")}')
        b = r['plan']['sections'][1]
        text = views.describe(r['views'])
        assert '; `?`: it may, its file' in text and re.search(r'rec \(melody\) +audio +\?\n', text), text
        assert re.search(r'sounding +3 +1\n', text) and r['plan']['kept'] == 2, (text, r['plan'])
        untold[case] = ([q for q in asked if q.startswith('plan')], [u['what'] for u in b['unread']], b['kept'])
        said = [(x['active_tracks'], x.get('audio_unsure')) for x in r['sections']]
        assert said == [(['keys', 'bass', 'rec'], None), (['keys'], ['rec'])], said
        said = [tuple(map(x.get, ('recorded_melody', 'recorded_unsure'))) for x in r['melody_sections']]
        assert said == [(['rec'], None), (None, ['rec'])], said
        assert [x['written_melody_only'] for x in r['melody_sections']] == [True, True], r['melody_sections']
    leads = 'leads rec'
    assert untold == {
        'as planned': ([], ['sounds', leads], []),
        'planned on': ([], ['sounds', f'{leads} b.1'], []),
        'silent': (['plan:b'], [leads], []),
    }, untold
    # nor is one such section compared with the next, in its notes or by the plan (they were read as alike, and as no
    # louder, while the recording may end in the first), as they are where the clip's trim tells that it ended before;
    # `profile` names the part there apart from those that sound.  A loop of such a file sounds to its end, and what is
    # counted of it is the least
    apart = {}
    for case, more in (('untold', {}), ('told', {'trim': [0, 1]}), ('loop', {'loop': {'until': {'bar': 5}}})):
        s = _song('Three', [('a', 2), ('b', 2), ('c', 2)])
        s.part('rec', 'melody', engine='clips', clips=[clips.clip(folder, 'clips/stream.flac', bar=1, **more)])
        s.project['plan'] = {
            'identity': 'a recording written as a stream',
            'high_point': {'section': 'c', 'means': 'the keys'},
            'sections': [
                {'section': 'b', 'leads': [{'part': 'rec', 'from': [3, 1], 'to': [5, 1]}]},
                {'section': 'c', 'dynamics': 'louder'},
            ],
        }
        asked, r = _asked(s.project, folder, work / f'clips_three_{case}')
        rows = [x['parts'].get('rec') for x in r['views']['parts_by_section']]
        seen = [x and {k: v for k, v in x.items() if k not in ('role', 'audio')} for x in rows]
        save_json(folder / 'three.json', s.project)
        out = work / f'clips_three_{case}_profile.json'
        p = _cli('studio.py', 'profile', folder / 'three.json', '--output', out)
        assert p.returncode == 0, p.stderr[-400:]
        for doc in (json.loads(p.stdout), json.loads(out.read_text(encoding='utf-8'))):
            named = [(x.get('audio_parts'), x.get('audio_unsure')) for x in doc['sections']]
            apart.setdefault(case, named)
            assert apart[case] == named, (case, named)
        apart[case] = (
            sorted(q for q in asked if q in ('sections_alike:b+c', 'plan:b', 'plan:c')),
            named,
            seen,
            [u['why'] for x in r['plan']['sections'] for u in x['unread']],
            r['plan']['sections'][0]['lead_spans'][0].get('at_least'),
            [x.get('onsets_at_least') for x in r['sections']],
        )
    begins, there = {'attacks': 1, 'held_in': 0}, {'attacks': 0, 'held_in': 1, 'at_least': True}
    maybe, sounds = {'attacks': 0, 'held_in': 0, 'unsure': True}, (['rec'], None)
    why = 'whether rec sounds there is not known: the file of a clip begun before does not tell how long it is (a trim '
    why += 'on the clip would)'
    assert apart == {
        'untold': (
            [],
            [sounds, (None, ['rec']), (None, ['rec'])],
            [begins, maybe, maybe],
            [why, why],
            True,
            [None, True, True],
        ),
        'told': (
            ['plan:b', 'plan:c', 'sections_alike:b+c'],
            [sounds, (None, None), (None, None)],
            [begins, None, None],
            [],
            None,
            [None, None, None],
        ),
        'loop': (
            [],
            [sounds, sounds, (None, None)],
            [{**begins, 'at_least': True}, there, None],
            ['rec plays audio files there: no velocity is read from a recording'],
            True,
            [True, True, None],
        ),
    }, apart
    # and the tempo changes a render withdraws, since the piece does not hold with them (a loop would begin after its
    # `until`; one of thirty minutes would be longer), are none for its readers: they placed two recordings a section off
    s = _song('Withdrawn', [(x, 2) for x in 'abcdef'])
    s.project['performance'] = {'version': 2}
    for tid, row in (
        ('go', clips.clip(folder, 'clips/kit.wav', bar=9, loop={'until': {'seconds': 16.02}})),
        ('voice', clips.clip(folder, 'clips/kit.wav', seconds=20.015)),
    ):
        s.part(tid, 'effect', engine='clips', clips=[row])
    s.project['plan'] = {
        'identity': 'two recordings over keys',
        'high_point': {'section': 'e', 'means': 'the first'},
        'sections': [{'section': 'e', 'sounds': ['keys', 'go']}, {'section': 'f', 'sounds': ['keys', 'voice']}],
    }
    long = _song('Thirty minutes', [(f's{k}', 10) for k in range(45)], tempo=60)
    long.project['performance'] = {'version': 2}
    for p in (s.project, long.project):
        played, record = perform.effective(p)
        why = record['skipped']['(piece)']['tempo']
        assert why.startswith('withdrawn'), why  # else this case shows nothing
        assert perform.clock_played(p).tempo == Clock(played).tempo == Clock(p).tempo
    save_json(folder / 'withdrawn.json', s.project)
    r = _cli('studio.py', 'review', folder / 'withdrawn.json', '--output', work / 'clips_withdrawn', '--json')
    assert r.returncode == 0, r.stderr[-600:]
    r = json.loads(r.stdout)
    assert [x['active_tracks'] for x in r['sections']][-2:] == [['keys', 'go'], ['keys', 'voice']], r['sections']
    assert not [q['id'] for q in r['questions'] if q['id'].startswith('plan')], r['questions']
    # a loop is the same in every bar though its file is a frame off them, and is not where one long fade lets it in: a
    # house build under a fade was asked for a fade, and its hook said to repeat the build
    write_wav(folder / 'clips' / 'bar.wav', tone(104727 / RATE, 110))  # a bar at 110 BPM, less a quarter of a frame
    still = {}
    for case, more in (('flat', {}), ('click', {'fade_in': 0.01}), ('faded', {'fade_in': 34.0})):
        s = _song('House', [('build', 8), ('hook', 8)], tempo=110, style='electronic/house', keys=False)
        row = clips.clip(folder, 'clips/bar.wav', bar=1, loop={'until': {'bar': 17}}, **more)
        s.part('rec', 'rhythm', engine='clips', clips=[row])
        asked, _ = _asked(s.project, folder, work / f'clips_still_{case}')
        still[case] = sorted(q for q in asked if q.startswith(('static_texture', 'literal_returns')))
    same = ['literal_returns:hook', 'static_texture.still']
    assert still == {'flat': same, 'click': same, 'faded': []}, still
    # a recording with one fade alone is read wherever it starts: the seconds of its end can come a rounding step past
    # what it sounds, and the other fade, of no length, was divided by (review and round stopped)
    write_wav(folder / 'clips' / 'third.wav', tone(4 / 3, 220))
    for case, more in (
        ('in', {'fade_in': 0.5}),
        ('out', {'fade_out': 0.5}),
        ('both', {'fade_in': 0.5, 'fade_out': 0.5}),
    ):
        s = _song('Fades', [('a', 4), ('b', 4)], keys=False)
        rows = [clips.clip(folder, 'clips/third.wav', bar=bar, **more) for bar in range(1, 9)]
        s.part('rec', 'melody', engine='clips', clips=rows)
        asked, _ = _asked(s.project, folder, work / f'clips_one_fade_{case}')
        assert 'literal_returns:b' in asked, (case, asked)
    for name, second, repeat in (('Two', 'clips/other.wav', False), ('Same', 'clips/solo.wav', True)):
        s = _song(name, [('a', 2), ('b', 2)])
        s.part(
            'rec',
            'melody',
            engine='clips',
            clips=[clips.clip(folder, 'clips/solo.wav', bar=1), clips.clip(folder, second, bar=3)],
        )
        asked, _ = _asked(s.project, folder, work / f'clips_repeat_{name}')
        assert ('literal_returns:b' in asked) == repeat and 'sections_alike:a+b' not in asked, (name, asked)
    s = _song('Held', [('a', 2), ('b', 2), ('c', 2)])
    s.part('rec', 'melody', engine='clips', clips=[clips.clip(folder, 'clips/long.wav', bar=1)])
    s.project['plan'] = {
        'identity': 'one recording held',
        'high_point': {'section': 'b', 'means': 'the recording'},
        'sections': [{'section': x, 'leads': 'rec'} for x in ('a', 'b', 'c')],
    }
    asked, r = _asked(s.project, folder, work / 'clips_held_review')
    assert [q for q in asked if q.startswith('plan')] == ['plan:c'], asked  # c: nothing of rec sounds there
    # the dynamics are read from the notes' velocities, all alike here: with the recording in either of what is
    # compared they are not read (the keys alone were compared, and the plan was said to differ), without it they are
    planned = {'a': 'builds', 'b': 'louder', 'c': 'softer', 'd': 'louder'}
    s = _song('Dynamics', [(x, 2) for x in planned])
    s.part('rec', 'melody', engine='clips', clips=[clips.clip(folder, 'clips/long.wav', bar=1)])  # a and b
    s.project['plan'] = {
        'identity': 'one recording held',
        'high_point': {'section': 'b', 'means': 'the recording'},
        'sections': [{'section': x, 'dynamics': word} for x, word in planned.items()],
    }
    asked, r = _asked(s.project, folder, work / 'clips_dynamics_review')
    assert [q for q in asked if q.startswith('plan')] == ['plan:d'], asked
    unread = {x['section']: [u['why'] for u in x['unread']] for x in r['plan']['sections']}
    why = ['rec plays audio files there: no velocity is read from a recording']
    assert unread == {'a': why, 'b': why, 'c': why, 'd': []}, unread
    # profile, which counts notes, names the part in the sections it sounds in, and gives it no "0 notes a bar"
    save_json(folder / 'held.json', s.project)
    r = _cli('studio.py', 'profile', folder / 'held.json', '--output', work / 'clips_held_profile.json')
    assert r.returncode == 0, r.stderr[-600:]
    whole, brief = json.loads((work / 'clips_held_profile.json').read_text(encoding='utf-8')), json.loads(r.stdout)
    assert [x.get('audio_parts') for x in whole['sections']] == [['rec'], ['rec'], None, None], whole['sections']
    assert [list(x['notes_per_bar']) for x in whole['sections']] == [['keys']] * 4, whole['sections']
    assert [x.get('audio_parts') for x in brief['sections']] == [['rec'], ['rec'], None, None], brief['sections']
    assert brief['parts']['rec'] == {'audio': True, 'clips': 1}, brief['parts']
    return {'plan_kept': 3, 'held': ['a', 'b'], 'asked_of': 'c', 'repeats': still}


def clips_read_for_pushes_riffs_and_restatement(S):
    """Review's readers of attacks across parts read a part that plays audio files by its clip starts: a recorded melody
    whose clip starts on beat 4 1/2 across the downbeat draws no `pushes`, nor does the same melody written, while a
    piece of none draws it; in the riff-rock fixture with its bass recorded, a bass changing its rhythm into the chorus
    draws no `unchanging:gtr`, an unchanged one still does, and so does the pop control; an eight-bar verse whose upper
    melody is recorded draws no `restatement:verse`, while a texture clip, or a melody clip at the next section, leaves
    the question as written."""
    work = S['work']
    from musiclib import clips

    folder = work / 'clips_attacks'
    write_wav(folder / 'clips' / 'line.wav', tone(3.0, 523))
    write_wav(folder / 'clips' / 'bass.wav', tone(0.2, 82))
    headed(folder / 'clips' / 'stream.flac', 48000, count=0)
    # one placed a hair before a downbeat or a half-bar is on it, and no push
    for seconds, attacks in ((1.995, 1), (0.995, 1), (1.75, 1)):
        s = _song('Push', [('a', 4)])
        s.part('mel', 'melody', engine='clips', clips=[clips.clip(folder, 'clips/line.wav', seconds=seconds)])
        row = _asked(s.project, folder, work / f'clips_hair_{seconds}')[1]['stiffness']['parts']['mel']
        assert row == {
            'role': 'melody',
            'attacks': attacks,
            'downbeat_pushes_pct': 100.0 if seconds == 1.75 else 0.0,
            'audio': True,
        }, (seconds, row)
    # of a loop whose file does not tell its length the first attack alone is known, and it may push
    s = _song('Push', [('a', 4)])
    row = clips.clip(folder, 'clips/stream.flac', bar=1, loop={'until': {'bar': 5}})
    s.part('mel', 'melody', engine='clips', clips=[row])
    asked, r = _asked(s.project, folder, work / 'clips_push_loop')
    assert 'pushes' not in asked and r['stiffness']['parts']['mel']['at_least'] is True, r['stiffness']
    got = {}
    for case in ('clip', 'written', None):
        s = _song('Push', [('a', 4)])
        if case == 'clip':
            s.part('mel', 'melody', engine='clips', clips=[clips.clip(folder, 'clips/line.wav', bar=1, beat=4.5)])
        elif case == 'written':
            s.part('mel', 'melody', engine='synth', synth={'preset': 'warm_pad'}).note(1, 4.5, 72, 2)
        got[case] = 'pushes' in _asked(s.project, folder, work / f'clips_push_{case}')[0]
    assert got == {'clip': False, 'written': False, None: True}, got

    def riff(style, bass_moves, loop=None):
        s = _song('Riffs', [('verse', 4), ('chorus', 4), ('out', 1)], tempo=160, style=style, keys=False)
        gtr = s.part('gtr', 'rhythm', engine='soundfont', program=30)
        kit = s.part('kit', 'drums', engine='drum_synth')
        hits = []
        for bar in range(1, 9):
            chorus = bar >= 5
            for beat in (1, 1.5, 2.5, 3, 4):
                gtr.note(bar, beat, 55 if beat == 2.5 else 52, 0.4)
            for beat in (1, 2.5, 3.5) if chorus and bass_moves else (1, 2, 3, 4):
                hits.append(clips.clip(folder, 'clips/bass.wav', bar=bar, beat=beat))
            for key, beats in ((36, (1, 3)), (38, (2, 4))):
                for beat in beats:
                    kit.note(bar, beat, key, 0.25)
            for beat in (1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5):
                kit.note(bar, beat, 42, 0.25)
        if loop:  # of a file that does not tell its length, in these bars
            row = clips.clip(folder, 'clips/stream.flac', bar=loop[0], loop={'until': {'bar': loop[1]}})
            hits = [row] if loop[0] == 1 else [*hits, row]
        s.part('bass', 'bass', engine='clips', clips=hits)
        return s.project

    # (a bass whose attacks are not known there may change as well: nothing is asked; one in another section is not one)
    riffs, rock = [], 'rock/progressive'
    for n, case in enumerate(
        [(rock, True), (rock, False), ('pop/ballad', True), (rock, False, (1, 9)), (rock, False, (9, 10))]
    ):
        asked = _asked(riff(*case), folder, work / f'clips_riff_{n}')[0]
        riffs.append([q for q in asked if q.startswith('unchanging')])
    assert riffs == [[], ['unchanging:gtr'], ['unchanging:gtr'], [], ['unchanging:gtr']], riffs
    rhythms = [
        (1, 2, 3, 4),
        (1, 2.5, 3, 4),
        (1, 1.5, 2, 3.5),
        (1, 3, 3.5),
        (1.5, 2, 2.5, 4),
        (1, 2, 2.5, 3, 3.5),
        (1, 4),
        (2, 3, 4),
    ]

    def verse(extra, before=()):
        s = _song('Verse', [*before, ('verse', 8), ('out', 2)], keys=False)
        low = s.part('low', 'melody', engine='synth', synth={'preset': 'warm_pad'})
        for bar, beats in enumerate(rhythms, 1 + len(before)):
            for k, beat in enumerate(beats):
                low.note(bar, beat, 60 + ((bar * 5 + k * (bar % 3 + 1)) % 12), 0.4)
        if extra:
            role, bar = extra
            s.part('top', role, engine='clips', clips=[clips.clip(folder, 'clips/line.wav', bar=bar)])
        return s.project

    stated = {}
    for extra in (None, ('melody', 3), ('texture', 3), ('melody', 9)):
        stated[extra] = (
            'restatement:verse'
            in _asked(verse(extra), folder, work / f'clips_verse_{extra and extra[0]}_{extra and extra[1]}')[0]
        )
    assert stated == {None: True, ('melody', 3): False, ('texture', 3): True, ('melody', 9): True}, stated
    # nor is it asked where a recorded melody begun before the verse may sound on in it, its file not telling its length
    may = {}
    for case, more in (('untold', {}), ('told', {'trim': [0, 1]})):
        p = verse(None, before=[('in', 1)])
        s = _song('Top', [('a', 11)], keys=False)
        s.part('top', 'melody', engine='clips', clips=[clips.clip(folder, 'clips/stream.flac', bar=1, **more)])
        p['tracks'].append(s.project['tracks'][0])
        may[case] = 'restatement:verse' in _asked(p, folder, work / f'clips_verse_{case}')[0]
    assert may == {'untold': False, 'told': True}, may
    return {'pushes': got, 'riffs': riffs, 'restatement': {str(k): v for k, v in stated.items()}}


def clips_read_at_the_seam_and_for_tempo(S):
    """A loop's seam and the style's tempo read a part that plays audio files by its clips: a recording sounding before
    the seam draws no `loop_seam.pitch` (its pitches are not read), a written D before the seam and C after it still
    does; a house piece with one written attack at 100 BPM and recorded bar starts at 124 draws no tempo question, the
    same piece at a steady 100 BPM does."""
    work = S['work']
    from musiclib import clips

    folder = work / 'clips_seam'
    write_wav(folder / 'clips' / 'c4.wav', tone(4.0, 261.63))
    write_wav(folder / 'clips' / 'bar.wav', tone(2.0, 55))
    seams = {}
    for case in ('recorded', 'written'):
        s = _song('Seam', [('a', 4)], keys=False)
        s.project['loop'] = {'start_bar': 0}
        k = s.part('keys', 'harmony', engine='synth', synth={'preset': 'warm_pad'})
        k.note(1, 1, 60, 2)  # C after the seam
        if case == 'recorded':
            s.part('rec', 'melody', engine='clips', clips=[clips.clip(folder, 'clips/c4.wav', bar=3)])
        else:
            k.note(4, 1, 62, 4)  # D before it
        seams[case] = 'loop_seam.pitch' in _asked(s.project, folder, work / f'clips_seam_{case}')[0]
    assert seams == {'recorded': False, 'written': True}, seams
    from musiclib import loop
    from musiclib.model import Clock

    # of a recording whose file does not tell its length nothing is said on the side of the seam it may sound on: not
    # that it enters after it, nor that it leaves, nor that it is held to the end, nor that a pitch is missing there
    headed(folder / 'clips' / 'stream.flac', 48000, count=0)
    read = {}
    for case, start, names in (
        ('begins after it', 0, [('stream.flac', 1)]),
        ('begun before both', 1, [('stream.flac', 1)]),
        ('may be left', 1, [('stream.flac', 1), ('c4.wav', 3)]),
        ('told', 0, [('c4.wav', 1)]),
        ('told later', 0, [('c4.wav', 3)]),
    ):
        s = _song('Seam', [('a', 4)], keys=False)
        s.project['loop'] = {'start_bar': start}
        k = s.part('keys', 'harmony', engine='synth', synth={'preset': 'warm_pad'})
        k.note(start + 1, 1, 60, 2)  # C after the seam
        k.note(4, 1, 62, 4)  # D before it
        rows = [clips.clip(folder, f'clips/{name}', bar=bar) for name, bar in names]
        s.part('rec', 'melody', engine='clips', clips=rows)
        asked, r = _asked(s.project, folder, work / f'clips_seam_{case.replace(" ", "_")}')
        x = r['loop_seam']
        side = [x['timbre'][k] for k in ('before', 'after', 'entering', 'leaving')]
        said = {'pitch': 'loop_seam.pitch' in asked, 'timbre': 'loop_seam.timbre' in asked}
        read[case] = (
            [k.count('rec') for k in side],
            x['timbre'].get('unsure'),
            x['abruptness'].get('unsure'),
            x['abruptness']['sounding_at_end'],
            said,
        )
    quiet, keys, both = {'pitch': False, 'timbre': False}, {'keys': 1}, {'keys': 1, 'rec': 1}
    assert read == {
        'begins after it': ([0, 1, 0, 0], {'before': ['rec']}, ['rec'], keys, quiet),
        'begun before both': ([0, 0, 0, 0], {'before': ['rec'], 'after': ['rec']}, ['rec'], keys, quiet),
        'may be left': ([1, 0, 0, 0], {'after': ['rec']}, None, both, quiet),
        'told': ([1, 1, 0, 0], None, None, keys, quiet),
        'told later': ([1, 0, 0, 1], None, None, both, {'pitch': False, 'timbre': True}),
    }, read

    # (and no share of the pitches is given, which would be the written notes' alone)
    s = _song('Seam', [('a', 4)])
    s.project['loop'] = {'start_bar': 0}
    shares = []
    for rec in (False, True):
        if rec:
            s.part('rec', 'melody', engine='clips', clips=[clips.clip(folder, 'clips/c4.wav', bar=3)])
        with clips.reading(folder):
            shares.append(loop.seam(s.project, Clock(s.project))['pitch']['share_after_in_before'])
    assert shares == [1.0, None], shares
    tempos = {}
    for case, tempo in (('house', [[0, 100], [4, 124]]), ('steady', [[0, 100]])):
        s = _song('House', [('a', 8)], style='electronic/house', keys=False)
        s.project['clock']['tempo'] = tempo
        s.part('kick', 'drums', engine='drum_synth').note(1, 1, 36, 0.25)
        loop = clips.clip(folder, 'clips/bar.wav', bar=2, trim=[0, 240 / 124], loop={'until': {'bar': 9}})
        s.part('rec', 'rhythm', engine='clips', clips=[loop])
        asked, r = _asked(s.project, folder, work / f'clips_tempo_{case}')
        tempos[case] = ('tempo_range' in asked, r['tempo_range']['bpm'])
    assert tempos == {'house': (False, 124.0), 'steady': (True, 100.0)}, tempos
    # each under the tempo of the section it begins, one placed 5 ms before the change among them (it was counted under
    # the one before); and where a loop's file does not tell how often it begins under another, none is asked about
    headed(folder / 'clips' / 'stream.flac', 48000, count=0)
    line = 4 * 0.6  # beat 4, in seconds
    file = lambda name, **at: clips.clip(folder, f'clips/{name}', **at)
    to_end = {'loop': {'until': {'bar': 9}}}
    known = {}
    for case, tempo, beats, rows in (
        ('a hair before', [[0, 100], [4, 124]], (1,), [file('bar.wav', seconds=line - 0.005), file('bar.wav', bar=5)]),
        ('and earlier', [[0, 100], [4, 124]], (1,), [file('bar.wav', seconds=line - 0.02), file('bar.wav', bar=5)]),
        ('untold', [[0, 100], [4, 124]], (1, 2), [file('stream.flac', bar=2, **to_end)]),
        ('untold at one tempo', [[0, 100]], (1, 2), [file('stream.flac', bar=2, **to_end)]),
        (
            'untold under the main one',
            [[0, 100], [4, 124]],
            (1, 2),
            [file('stream.flac', bar=1, loop={'until': {'bar': 1, 'beat': 4}})],
        ),
        ('and to its end', [[0, 110], [8, 124]], (1, 2), [file('stream.flac', bar=1, loop={'until': {'bar': 3}})]),
    ):
        s = _song('House', [('a', 8)], style='electronic/house', keys=False)
        s.project['clock']['tempo'] = tempo
        kick = s.part('kick', 'drums', engine='drum_synth')
        for beat in beats:
            kick.note(1, beat, 36, 0.25)
        s.part('rec', 'rhythm', engine='clips', clips=rows)
        asked, r = _asked(s.project, folder, work / f'clips_tempo_{case.replace(" ", "_")}')
        known[case] = ('tempo_range' in asked, r['tempo_range']['bpm'], r['tempo_range'].get('unsure'))
    assert known == {
        'a hair before': (False, 124.0, None),
        'and earlier': (True, 100.0, None),
        'untold': (False, 100.0, True),
        'untold at one tempo': (True, 100.0, None),
        'untold under the main one': (True, 100.0, None),
        'and to its end': (True, 110.0, None),  # (the line at a frame a hair after it)
    }, known
    # and by every one of its repeats: a tenth of a second for seven minutes, most of them at 124 BPM (its first 4,096
    # were counted, and most of those stand at 100)
    write_wav(folder / 'clips' / 'pulse.wav', tone(0.1, 220))
    s = _song('Long house', [('a', 200)], style='electronic/house', keys=False)
    s.project['clock']['tempo'] = [[0, 100], [348, 124]]
    row = clips.clip(folder, 'clips/pulse.wav', bar=1, loop={'until': {'bar': 201}})
    s.part('rec', 'rhythm', engine='clips', clips=[row])
    asked, r = _asked(s.project, folder, work / 'clips_tempo_long')
    assert ('tempo_range' in asked, r['tempo_range']['bpm']) == (False, 124.0), r['tempo_range']
    # what a part ducks to: each beginning of the loop, none at its end (a seventeenth held the next downbeat down)
    from musiclib.production import duck

    write_wav(folder / 'clips' / 'beat.wav', tone(20000 / RATE, 55))
    s = _song('Duck', [('a', 5)], tempo=144)
    row = clips.clip(folder, 'clips/beat.wav', bar=1, loop={'until': {'bar': 5}})
    s.part('kick', 'drums', engine='clips', clips=[row])
    keys = next(t for t in s.project['tracks'] if t['id'] == 'keys')
    keys['mix']['duck'] = {'by': 'kick', 'depth_db': 12, 'release_ms': 100}
    with clips.reading(folder):
        y, _ = duck(np.ones((400000, 2)), s.project, keys, Clock(s.project))
    low = [float(y[k * 20000 + 600, 0]) < 0.5 for k in range(17)]
    assert low == [True] * 16 + [False], low
    # a recorded kit is drums to the advice on levels, its `drums` left out or not (it was told to be cut)
    from musiclib.analysis import balance

    p = s.project
    p['tracks'][-1].pop('drums', None)
    assert balance(p, {'keys': -20.0, 'kick': -10.0}, ['keys']) == []
    return {'seam': seams, 'tempo': tempos}


def _cli(script, *args):
    """A run of one of the skill's commands in a process of its own, without MUSIC_SKILL_CONFIG."""
    env = {k: v for k, v in os.environ.items() if k != 'MUSIC_SKILL_CONFIG'}
    return subprocess.run(
        [sys.executable, str(SCRIPTS / script), *map(str, args)],
        capture_output=True,
        text=True,
        encoding='utf-8',
        errors='replace',  # a message in the console's code page (Windows' own, in its language) shown, not lost
        env=env,
        stdin=subprocess.DEVNULL,
    )


def clips_cut_copied_and_left_out(S):
    """What else reads or writes a part that plays audio files: excerpt.py cuts its clips in played time (a cut two
    seconds into a three-second repeat plays the remaining second, then whole periods; a cut into a fade starts at the
    fade's progress; a passage between its clips leaves it silent, with no clip), a long loop by the render's own frames,
    so that the passage's take is the piece's there; a revision written into another folder carries the clip files beside it, checked by their hashes, and reopens in a new process, while a different
    file in the way stops it before anything is written; export-midi leaves the part out and names it; compare lists a
    changed clip at its place and starts its listening there; clean finds every clip file of the folder's projects."""
    work = S['work']
    from excerpt import extract
    from musiclib import audio, audition, clean, clips, compare, files
    from musiclib.model import Clock

    folder = work / 'clips_cut'
    write_wav(folder / 'clips' / 'three.wav', tone(3.0, 440))
    write_wav(folder / 'clips' / 'swell.wav', tone(5.0, 330))
    s = _song('Cut', [('a', 2), ('b', 2), ('c', 2), ('d', 2)])  # 2 s a bar
    s.part(
        'rec',
        'melody',
        engine='clips',
        clips=[
            clips.clip(folder, 'clips/three.wav', bar=1, loop={'until': {'seconds': 9}}, fade_in=4),
            clips.clip(folder, 'clips/swell.wav', bar=8, beat=3, fade_out=0.5),
        ],
    )
    save_json(folder / 'song.json', s.project)
    p = s.project
    with clips.reading(folder):
        q = extract(p, 2, 3)  # bars 2-4: from 2 s to 8 s of the piece
        between = extract(p, 6, 2)  # bars 6-7: 10 s to 14 s, where no clip sounds
    cut = q['tracks'][-1]['clips']
    assert [c['at'] for c in cut] == [{'seconds': 0.0}, {'seconds': 1.0}], cut
    assert cut[0]['trim'] == [2.0, 3.0] and cut[0]['fade_in'] == 2.0 and cut[0]['fade_in_from'] == 0.5, cut[0]
    assert cut[1]['trim'] == [0, 3.0] and cut[1]['loop'] == {'until': {'seconds': 6.0}}, cut[1]
    assert cut[1]['fade_in'] == 1.0 and cut[1]['fade_in_from'] == 0.75, cut[1]
    assert between['tracks'][-1]['clips'] == [] and validate(between)['warnings'] == [], between['tracks'][-1]
    spans = _beats(q['tracks'][-1], Clock(q))
    assert [(round(a, 3), round(b, 3)) for a, b, _, _ in spans] == [(0.0, 2.0), (2.0, 8.0), (8.0, 12.0)], spans
    # a loop of 0.7 beat at 97 BPM, 20783.5 frames that the render plays as 20784, cut after fifty repeats: counted in
    # seconds the passage began 25 frames from where the piece is there, further with each repeat before it
    ramp = np.linspace(0.2, 1, RATE // 2)  # a frame's value tells its place in the file
    write_wav(folder / 'clips' / 'ramp.wav', np.stack([ramp, ramp], axis=1))
    long = _song('Long loop', [('a', 12)], tempo=97, keys=False)
    beats = clips.clip(folder, 'clips/ramp.wav', bar=1, trim=[0, 0.43299], loop={'until': {'bar': 13, 'beat': 1}})
    long.part('rec', 'melody', engine='clips', clips=[beats])
    with clips.reading(folder):
        q = extract(long.project, 10, 3)
        takes = []
        for name, piece, seconds in (('whole', long.project, Clock(long.project).end), ('late', q, Clock(q).end)):
            out = folder / f'{name}_take.wav'
            clips.render(piece['tracks'][-1], Clock(piece), folder, None, out, round(seconds * RATE))
            takes.append(np.asarray(audio.read_wav(out)[0])[:, 0])
    whole, late = takes
    apart = np.abs(whole[len(whole) - len(late) :] - late) > 3 * (0.8 / len(ramp))
    assert apart.sum() <= 2 * len(late) / 20784, (int(apart.sum()), len(late))  # but where a repeat starts, a frame off
    # a clip none of whose frames is in the passage is left out of it: at 110 BPM a bar line falls between two frames, and
    # the lead of the section before, cut to no frame, set the compressor of the next one's by its own level.  One of a few
    # is not: the repeat that begins 5 ms before the passage ends is in it.  Nor is a piece of no frames left beside a
    # loop's whole repeats, where one ends between the line and the frame nearest to it
    write_wav(folder / 'clips' / 'two_bars.wav', np.full(209455, 0.1))
    write_wav(folder / 'clips' / 'near.wav', np.full(191760, 0.1))  # 3.995 s
    write_wav(folder / 'clips' / 'fifth.wav', np.full(41891, 0.1))  # five of them end half a frame past two bars
    write_wav(folder / 'clips' / 'over.wav', np.full(192001, 0.1))  # two bars at 120 BPM and a frame
    write_wav(folder / 'clips' / 'third.wav', np.full(32001, 0.1))  # three of them end three frames past one
    edges = {}
    for name, tempo, bars, more in (
        ('two_bars', 110, (3, 2), {}),
        ('two_bars', 110, (2, 1), {}),
        ('over', 120, (3, 2), {}),
        ('near', 120, (2, 1), {'loop': {'until': {'bar': 4}}}),
        ('third', 120, (2, 1), {'loop': {'until': {'bar': 4}}}),
        ('fifth', 110, (3, 2), {'loop': {'until': {'bar': 5}}}),
    ):
        s = _song('Edges', [('a', 2), ('b', 2)], tempo=tempo)
        s.part('rec', 'melody', engine='clips', clips=[clips.clip(folder, f'clips/{name}.wav', bar=1, **more)])
        with clips.reading(folder):
            q = extract(s.project, *bars)
            edges[name, bars[0]] = [[round(x * RATE) for x in c['trim']] for c in q['tracks'][-1]['clips']]
    line = round(4 * 60 / 110 * RATE)
    assert edges == {
        ('two_bars', 3): [],
        ('two_bars', 2): [[line, 209455]],
        ('over', 3): [[192000, 192001]],
        ('near', 2): [[96000, 191760], [0, 240]],
        ('third', 2): [[31998, 32001], [0, 32001]],
        ('fifth', 3): [[0, 41891]],
    }, edges
    # a last repeat of 10 ms at most is none, for the take, its readers, those of the finished render and a passage
    # alike, and one a frame longer is (the passage alone left out one of 10 ms, its remainder taken in seconds)
    write_wav(folder / 'clips' / 'half.wav', np.full(24000, 0.1, dtype=np.float32))
    for frames, sounds in ((480, False), (481, True)):
        s = _song('Last', [('a', 1), ('b', 1)])
        until = {'until': {'seconds': (96000 + frames) / RATE}}
        s.part('rec', 'melody', engine='clips', clips=[clips.clip(folder, 'clips/half.wav', bar=1, loop=until)])
        t, clock = s.project['tracks'][-1], Clock(s.project)
        with clips.reading(folder):
            read = [clips.sounding(t, clock, 4, 8).sure, len(clips.spans(t, clock)) == 5]
            q = extract(s.project, 2, 1)
            read.append([[round(x * RATE) for x in c['trim']] for c in q['tracks'][-1]['clips']])
        record = clips.render(t, clock, folder, None, folder / 'last.wav', 4 * RATE)
        rows = clips.take_rows(t, record)
        read.append(bool(np.array(audio.read_wav(folder / 'last.wav')[0])[96000:].any()))
        with clips.reading(None, saved={'rec': [(r['start'], r['end'], r['clip']) for r in rows]}):
            read.append(clips.sounding(t, clock, 4, 8).sure)
        assert read == [sounds, sounds, [[0, 481]] if sounds else [], sounds, sounds], (frames, read)
    # a passage of a version-2 piece carries the written score beside its copy, each cut on its own clock: a file that
    # the written one alone names goes with it (the passage validated, and its written score did not), and review reads
    # the clips as the copy plays them
    from excerpt import extract_played
    from musiclib import perform, review

    v2 = _song('Two clocks', [(x, 4) for x in 'abcde'])
    v2.project['performance'] = {'version': 2}
    ends_at = perform.clock_played(v2.project).seconds(64)
    write_wav(folder / 'clips' / 'line.wav', tone(round(ends_at * RATE) / RATE, 440))  # four sections, as played
    v2.part('rec', 'melody', engine='clips', clips=[clips.clip(folder, 'clips/line.wav', bar=1)])
    with clips.reading(folder):
        q = extract_played(v2.project, 17, 4, {})
        written = q['performance']['prepared']['authored']
        named = [[c['file'] for c in t['tracks'][-1]['clips']] for t in (q, written)]
        assert named == [[], ['clips/line.wav']], named  # else this case shows nothing
        # an audition of it names no file of its own as one of them (it named only what the copy plays)
        written['tracks'][-1]['clips'][0]['file'] = 'Cut.wav'
        assert (audition.own_name(q, 'cut.wav'), audition.own_name(q, 'render')) == ('cut_2.wav', 'render')
        written['tracks'][-1]['clips'][0]['file'] = 'clips/line.wav'
        plan = clips.copy_plan(q, folder, work / 'clips_passage')
        assert [str(b.relative_to(work / 'clips_passage').as_posix()) for _, b, _ in plan] == ['clips/line.wav'], plan
        # a review plugin is given the written score as it is, its clips on its own clock (they were the copy's)
        given, own = [], review._review_plugins
        review._review_plugins = lambda score, *_: given.append(score) or {}
        try:
            assert _asked(q, folder, work / 'clips_passage_review')[1]['sections'][0]['active_tracks'] == ['keys']
        finally:
            review._review_plugins = own
        assert [t.get('clips') for t in given[0]['tracks']] == [t.get('clips') for t in written['tracks']], given
    alone = work / 'clips_passage_alone'  # and clean leaves that file where this passage is the folder's one project
    save_json(alone / 'song.json', q)
    assert (alone / 'clips' / 'line.wav').resolve() in clean.clip_files(alone, clean._folders(alone), {})
    # a revision into another folder carries the clip files; a different file in the way stops it, nothing written
    note = p['tracks'][0]['notes'][0]['id']
    r = _cli(
        'studio.py',
        'revise',
        folder / 'song.json',
        '--track',
        'keys',
        '--note',
        note,
        '--velocity',
        60,
        '--output',
        work / 'clips_copy' / 'song.json',
    )
    assert r.returncode == 0, r.stderr[-600:]
    copied = json.loads((work / 'clips_copy' / 'song.json').read_text(encoding='utf-8'))
    assert sorted(clips.check_files(copied, work / 'clips_copy').values()) == sorted(
        {c['sha256'] for c in p['tracks'][-1]['clips']}
    )
    r = _cli('studio.py', 'validate', work / 'clips_copy' / 'song.json')
    assert r.returncode == 0, r.stderr[-400:]
    # and a note asked of the part that holds none says so (its first notes were listed, and there are none)
    change = ['--track', 'rec', '--note', note, '--velocity', 60, '--output', work / 'clips_no_note.json']
    r = _cli('studio.py', 'revise', folder / 'song.json', *change)
    assert r.returncode == 2 and 'ERROR: rec plays audio files and holds no notes' in r.stderr, r.stderr[-400:]
    write_wav(work / 'clips_blocked' / 'clips' / 'three.wav', tone(3.0, 220))  # not the clip's file
    r = _cli(
        'studio.py',
        'revise',
        folder / 'song.json',
        '--track',
        'keys',
        '--note',
        note,
        '--velocity',
        60,
        '--output',
        work / 'clips_blocked' / 'song.json',
    )
    assert (
        r.returncode == 2
        and 'is not the file the clip' in r.stderr
        and not (work / 'clips_blocked' / 'song.json').exists()
    ), r.stderr[-500:]
    assert not (work / 'clips_blocked' / 'clips' / 'swell.wav').exists()  # nothing written before the refusal
    # nor into a folder the tools made there, where the copy would name a file no clip may (it was written into the render,
    # and the copy refused by the next command), nor where a file stands for a folder (the first clip was copied before)
    write_wav(folder / 'more' / 'swell.wav', tone(5.0, 330))
    q = copy.deepcopy(p)
    q['tracks'][-1]['clips'][1]['file'] = 'more/swell.wav'
    save_json(folder / 'two_folders.json', q)
    save_json(work / 'clips_into_render' / 'more' / 'files.json', {'version': 1})
    (work / 'clips_no_folder').mkdir()
    (work / 'clips_no_folder' / 'more').write_text('a file of the user', encoding='utf-8')
    for into, why in (('clips_into_render', 'a folder the tools made'), ('clips_no_folder', 'needs a folder where')):
        change = ['--track', 'keys', '--note', note, '--velocity', 60, '--output', work / into / 'song.json']
        r = _cli('studio.py', 'revise', folder / 'two_folders.json', *change)
        assert r.returncode == 2 and why in r.stderr and 'nothing was written' in r.stderr, (into, r.stderr[-500:])
        assert sorted(x.name for x in (work / into).iterdir()) == ['more'], into
    # export-midi leaves the part out and says so
    r = _cli('studio.py', 'export-midi', folder / 'song.json', '--output', work / 'clips_export.mid')
    assert r.returncode == 0 and 'Left out: rec, which plays audio files and holds no notes.' in r.stderr, r.stderr[
        -400:
    ]
    # compare: a changed clip at its place, and the listening starts there
    b = json.loads(json.dumps(p))
    b['tracks'][-1]['clips'][1].update(gain_db=-6, file='clips/renamed.wav', comment='softer')  # (these two no edit)
    changes = compare.project_changes(p, b)
    assert changes['tracks']['rec']['clips'] == [
        {
            'clip': 1,
            'at': changes['tracks']['rec']['clips'][0]['at'],
            'change': 'changed',
            'fields': {'gain_db': [None, -6]},
        }
    ], changes
    assert compare.changed_place(p, b) == (8, 3.0), compare.changed_place(p, b)
    b['tracks'][-1]['clips'][1]['at'] = {'bar': 9, 'beat': 1}  # moved: the earlier of its two places
    assert compare.changed_place(p, b) == compare.changed_place(b, p) == (8, 3.0), compare.changed_place(b, p)
    # a field of that name on a part of another engine is none of its clips (a project of 0.17 may hold one, which does
    # nothing: comparing two such ended in a traceback)
    old, new = copy.deepcopy(p), copy.deepcopy(p)
    old['tracks'][0]['clips'], new['tracks'][0]['clips'] = ['draft'], ['draft', 'two']
    assert not compare.project_changes(old, new).get('tracks') and compare.changed_place(old, new) is None
    assert compare.changed_anchor(old, new) is None
    # clean finds the clip files of every project in the folder it cleans
    # a JSON file nested too deeply to read beside the projects is passed over, not a crash (json.loads raised
    # RecursionError on another check's file in this work folder)
    (folder / 'nested.json').write_text('[' * 100_000 + ']' * 100_000, encoding='utf-8')
    found = clean.clip_files(work, clean._folders(work), {})
    assert (folder / 'clips' / 'three.wav').resolve() in found and (
        work / 'clips_copy' / 'clips' / 'swell.wav'
    ).resolve() in found
    # in a project past 16 MB too (a big one's clips were not looked for)
    save_json(folder / 'big.json', {**s.project, 'comment': 'x' * 17_000_000})
    q = copy.deepcopy(s.project)
    q['tracks'][-1]['clips'][0]['file'] = 'clips/only_there.wav'
    big = work / 'clips_big'
    save_json(big / 'song.json', {**q, 'comment': 'x' * 17_000_000})
    assert (big / 'clips' / 'only_there.wav').resolve() in clean.clip_files(big, clean._folders(big), {})
    # and a cache's entry stays where a project names a file in it, as every other file a clip names does
    key = 'ab' * 32
    for k in (key, 'cd' * 32):  # the second is the kept render's, so the folder is its cache
        save_json(big / 'cache' / k / 'receipt.json', {'key': k, 'sha256': 'c' * 64, 'track': 'rec'})
        write_wav(big / 'cache' / k / 'raw.wav', tone(0.1, 440))
    kept = big / 'final'
    names = ('render_input.json', 'project.json', 'stem_receipts.json', 'master.wav')
    save_json(kept / names[0], {'project_sha256': 'a' * 64, 'renderer_sha256': 'b' * 64})
    save_json(kept / names[1], {'title': 'Cut', 'tracks': []})
    save_json(kept / names[2], [{'track': 'rec', 'cache_key': 'cd' * 32}])
    write_wav(kept / names[3], tone(0.1, 440))
    files.register(kept, [kept / n for n in names])
    for named, goes in (('clips/only_there.wav', ['cache entry']), (f'cache/{key}/raw.wav', [])):
        q['tracks'][-1]['clips'][0]['file'] = named
        save_json(big / 'song.json', q)
        listed = clean.clean(big, [kept])
        assert [x['kind'] for x in listed['listed']] == goes, (named, listed)
    return {'cut': len(cut), 'copied': 2, 'left_out': 'rec'}


def _sha_of(path):
    import hashlib

    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def clips_in_rounds_auditions_and_copies(S):
    """A part that plays audio files through the commands that render copies of its project: a round and an audition
    render it from the project's folder, and every version an audition saves opens again, also where the project's own
    files are named as the audition names its cut and its renders, one that only the written score of a version-2 passage
    names among them; a revision written into another folder renders there
    in a new process; with Surge XT, vst3 setup --output carries the clip files beside its copy, which renders in a new
    process, and a different file in the copy's way stops it before the plugin runs; clean --remove leaves every clip
    file."""
    work = S['work']
    if not S.get('config'):
        raise AssertionError('needs a configuration')
    from musiclib import audio, clips, perform
    from musiclib.audio import load_config

    cfg = S['config']
    folder = work / 'clips_round'
    write_wav(folder / 'clips' / 'rec.wav', tone(2.0, 440))
    write_wav(folder / 'Cut.wav', tone(0.5, 550))
    write_wav(folder / 'render' / 'bell.wav', tone(0.5, 660))
    s = _song('Round', [('a', 4)])
    s.part('rec', 'melody', engine='clips', clips=[clips.clip(folder, 'clips/rec.wav', bar=2)], mix={'level_dbfs': -18})
    more = [clips.clip(folder, 'Cut.wav', bar=1), clips.clip(folder, 'render/bell.wav', bar=4)]
    s.part('bells', 'effect', engine='clips', clips=more, mix={'level_dbfs': -24})
    save_json(folder / 'song.json', s.project)
    sha = _sha_of(folder / 'clips' / 'rec.wav')
    r = _cli('studio.py', 'round', folder / 'song.json', '--config', cfg, '--output', folder / 'r1')
    assert r.returncode == 0, r.stderr[-900:]
    stem = np.array(audio.read_wav(folder / 'r1' / 'render' / 'stems' / 'rec.wav')[0])
    assert np.max(np.abs(stem[: int(1.9 * RATE)])) < 1e-6 < np.max(np.abs(stem[int(2.1 * RATE) : int(3.9 * RATE)])), (
        'the clip at bar 2'
    )
    r = _cli(
        'studio.py',
        'audition',
        folder / 'song.json',
        '--track',
        'keys',
        '--sounds',
        'synth:warm_pad',
        '--bars',
        '1-4',
        '--output',
        folder / 'au',
        '--config',
        cfg,
    )
    assert r.returncode == 0, r.stderr[-900:]
    versions = [x for x in (folder / 'au').iterdir() if x.is_dir() and x.name[:2].isdigit()]
    assert len(versions) == 2, versions
    for v in versions:  # its cut was written over the project's own cut.wav, in every version
        assert (v / 'cut_2.wav').is_file() and (v / 'render_2' / 'report.json').is_file(), sorted(v.iterdir())
        r = _cli('studio.py', 'validate', v / 'song.json')
        assert r.returncode == 0, r.stderr[-600:]
    v2 = _song('Two clocks', [(x, 4) for x in 'abcde'])
    v2.project['performance'] = {'version': 2}
    alone = work / 'clips_round_v2'
    write_wav(alone / 'cut.wav', tone(round(perform.clock_played(v2.project).seconds(64) * RATE) / RATE, 440))
    v2.part('rec', 'melody', engine='clips', clips=[clips.clip(alone, 'cut.wav', bar=1)])  # four sections, as played
    save_json(alone / 'song.json', v2.project)
    of = ('--track', 'keys', '--sounds', 'synth:warm_pad', '--bars', '17-20')
    r = _cli('studio.py', 'audition', alone / 'song.json', *of, '--output', alone / 'au', '--config', cfg)
    assert r.returncode == 0, r.stderr[-900:]
    for v in sorted(x for x in (alone / 'au').iterdir() if x.is_dir() and x.name[:2].isdigit()):
        q = json.loads((v / 'song.json').read_text(encoding='utf-8'))
        written = q['performance']['prepared']['authored']
        named = [[c['file'] for t in part['tracks'] for c in t.get('clips') or []] for part in (q, written)]
        assert named == [[], ['cut.wav']], named  # else this case shows nothing
        clips.check_files({'tracks': clips.every_part(q)}, v)  # each the file its clip names
    note = s.project['tracks'][0]['notes'][0]['id']
    copy_dir = work / 'clips_round_copy'
    r = _cli(
        'studio.py',
        'revise',
        folder / 'song.json',
        '--track',
        'keys',
        '--note',
        note,
        '--velocity',
        60,
        '--output',
        copy_dir / 'song.json',
    )
    assert r.returncode == 0, r.stderr[-600:]
    r = _cli(
        'studio.py',
        'render',
        copy_dir / 'song.json',
        '--config',
        cfg,
        '--output',
        work / 'clips_round_copy_render',
        '--draft',
    )
    assert r.returncode == 0, r.stderr[-900:]
    base = load_config(cfg)
    vst3_done = False
    if base.get('surge') and base.get('pedalboard'):
        from selfchecks.plugins import vst3_args

        v3cfg = work / 'clips_v3_cfg.json'
        if not v3cfg.exists():
            r = _cli(
                'studio.py',
                'add-vst3',
                *vst3_args(base['surge']['path']),
                '--name',
                'surge_vst3',
                '--license',
                'GPL-3.0-or-later',
                '--source',
                'the configured Surge XT',
                '--config',
                cfg,
                '--output',
                v3cfg,
            )
            assert r.returncode == 0, r.stderr[-600:]
        v3 = work / 'clips_v3'
        write_wav(v3 / 'clips' / 'rec.wav', tone(2.0, 440))
        s3 = _song('Setup', [('a', 4)], keys=False)
        s3.part('keys', 'harmony', engine='vst3', vst3={'plugin': 'surge_vst3'}).note(1, 1, 60, 4)
        s3.part('rec', 'melody', engine='clips', clips=[clips.clip(v3, 'clips/rec.wav', bar=2)])
        save_json(v3 / 'song.json', s3.project)
        setup = lambda out: _cli(
            'studio.py',
            'vst3',
            'setup',
            'surge_vst3',
            '--project',
            v3 / 'song.json',
            '--part',
            'keys',
            '--sound',
            'Surge default',
            '--config',
            v3cfg,
            '--output',
            out,
        )
        write_wav(work / 'clips_v3_blocked' / 'clips' / 'rec.wav', tone(2.0, 220))
        r = setup(work / 'clips_v3_blocked' / 'song.json')
        assert r.returncode == 2 and 'is not the file the clip' in r.stderr, r.stderr[-600:]
        assert not (v3 / 'vst3').exists(), 'the plugin ran before the refusal'  # no state saved: it never started
        r = setup(work / 'clips_v3_set' / 'song.json')
        assert r.returncode == 0, r.stderr[-900:]
        assert _sha_of(work / 'clips_v3_set' / 'clips' / 'rec.wav') == s3.project['tracks'][1]['clips'][0]['sha256']
        r = _cli(
            'studio.py',
            'render',
            work / 'clips_v3_set' / 'song.json',
            '--config',
            v3cfg,
            '--output',
            work / 'clips_v3_render',
            '--draft',
        )
        assert r.returncode == 0, r.stderr[-900:]
        vst3_done = True
    r = _cli('studio.py', 'clean', folder, '--keep', folder / 'r1', '--remove')
    # clean leaves every clip file; the audition's version renders go, and a finished audition keeps its audition.mp3
    # and audition.json, as clean has kept them since 0.17 (an assertion that the whole folder went could never pass)
    au = folder / 'au'
    assert r.returncode == 0 and not (au / '00_as_written').exists() and (au / 'audition.mp3').is_file(), (
        r.stdout[-600:] + r.stderr[-600:]
    )
    assert _sha_of(folder / 'clips' / 'rec.wav') == sha
    return {'round': True, 'audition': True, 'revision': True, 'vst3_setup': vst3_done, 'clean': True}


def clips_in_excerpts_loops_analysis_and_video(S):
    """A part that plays audio files in the outputs that read a render: analyze groups a recorded melody the plan leads
    with as the lead; an excerpt across its clip renders it, one between its clips leaves its stem silent, and one where
    nothing sounds at all is said to be silent; a game loop with the clip across its end wraps it; still and video
    draw it."""
    work = S['work']
    if not S.get('config'):
        raise AssertionError('needs a configuration')
    from musiclib import audio, clips

    cfg = S['config']
    folder = work / 'clips_outputs'
    write_wav(folder / 'clips' / 'solo.wav', tone(4.0, 440))
    s = _song('Outputs', [('intro', 2), ('verse', 4), ('out', 2)])
    s.part(
        'rec', 'melody', engine='clips', clips=[clips.clip(folder, 'clips/solo.wav', bar=3)], mix={'level_dbfs': -12}
    )
    s.project['plan'] = {
        'identity': 'a recorded melody',
        'high_point': {'section': 'verse', 'means': 'the melody'},
        'sections': [{'section': 'verse', 'leads': 'rec'}],
    }
    save_json(folder / 'song.json', s.project)
    out = work / 'clips_outputs_render'
    r = _cli('studio.py', 'render', folder / 'song.json', '--config', cfg, '--output', out, '--draft')
    assert r.returncode == 0, r.stderr[-900:]
    r = _cli('studio.py', 'analyze', out, '--json')
    assert r.returncode == 0, r.stderr[-600:]
    groups = {g['region']: g['melody_group'] for g in json.loads(r.stdout)['melody_groups']}
    assert 'rec' in groups['verse'] and 'rec' not in groups['out'], groups
    peaks = {}
    for name, first, bars in (('across', 3, 2), ('between', 7, 2)):
        r = _cli(
            'excerpt.py',
            folder / 'song.json',
            '--first-bar',
            first,
            '--bars',
            bars,
            '--output',
            work / f'clips_ex_{name}' / 'song.json',
        )
        assert r.returncode == 0, r.stderr[-600:]
        r = _cli(
            'studio.py',
            'render',
            work / f'clips_ex_{name}' / 'song.json',
            '--config',
            cfg,
            '--output',
            work / f'clips_ex_{name}_render',
            '--draft',
        )
        assert r.returncode == 0, r.stderr[-900:]
        peaks[name] = float(
            np.max(np.abs(np.array(audio.read_wav(work / f'clips_ex_{name}_render' / 'stems' / 'rec.wav')[0])))
        )
    assert peaks['across'] > 1e-3 and peaks['between'] < 1e-6, peaks
    quiet = work / 'clips_quiet'
    write_wav(quiet / 'clips' / 'solo.wav', tone(4.0, 440))
    q = _song('Quiet', [('a', 8)], keys=False)
    q.part('rec', 'melody', engine='clips', clips=[clips.clip(quiet, 'clips/solo.wav', bar=1)])
    save_json(quiet / 'song.json', q.project)
    r = _cli(
        'excerpt.py',
        quiet / 'song.json',
        '--first-bar',
        6,
        '--bars',
        2,
        '--output',
        work / 'clips_quiet_ex' / 'song.json',
    )
    assert r.returncode == 0, r.stderr[-600:]
    r = _cli(
        'studio.py',
        'render',
        work / 'clips_quiet_ex' / 'song.json',
        '--config',
        cfg,
        '--output',
        work / 'clips_quiet_render',
        '--draft',
    )
    assert r.returncode == 2 and 'Nothing sounds in this render' in r.stderr, r.stderr[-600:]
    loop = work / 'clips_loop'
    write_wav(loop / 'clips' / 'solo.wav', tone(4.0, 440))
    g = _song('Loop', [('a', 4)])
    g.project['loop'] = {'start_bar': 0}
    g.part('rec', 'melody', engine='clips', clips=[clips.clip(loop, 'clips/solo.wav', bar=4)])  # 2 s past the end
    save_json(loop / 'song.json', g.project)
    r = _cli(
        'studio.py', 'render', loop / 'song.json', '--config', cfg, '--output', work / 'clips_loop_render', '--draft'
    )
    assert r.returncode == 0, r.stderr[-900:]
    wrapped = np.array(audio.read_wav(work / 'clips_loop_render' / 'loop.wav')[0])
    head = np.array(audio.read_wav(work / 'clips_loop_render' / 'stems' / 'rec.wav')[0])
    assert len(wrapped) == 8 * RATE and np.max(np.abs(head[: int(1.9 * RATE)])) < 1e-6 < np.max(
        np.abs(wrapped[int(0.2 * RATE) : int(1.8 * RATE)])
    )
    if not importlib.util.find_spec('PIL'):
        return {'groups': groups, 'peaks': peaks, 'pillow': 'not installed here: no picture and no video is made'}
    r = _cli('studio.py', 'still', out, '--at', 5, '--output', work / 'clips_still.png')
    assert r.returncode == 0 and (work / 'clips_still.png').is_file(), r.stderr[-600:]
    r = _cli('studio.py', 'video', out, '--output', work / 'clips_video.webm', '--config', cfg)
    assert r.returncode == 0 and (work / 'clips_video.webm').stat().st_size > 1000, r.stderr[-600:]
    return {'groups': groups, 'peaks': peaks}


CHECKS = {
    'clips_checked_placed_and_spanned': clips_checked_placed_and_spanned,
    'clips_decoded_as_their_format': clips_decoded_as_their_format,
    'clips_known_by_what_their_files_hold': clips_known_by_what_their_files_hold,
    'clips_named_before_a_render': clips_named_before_a_render,
    'clips_keyed_by_their_sound': clips_keyed_by_their_sound,
    'clips_assembled_and_held': clips_assembled_and_held,
    'clips_cut_copied_and_left_out': clips_cut_copied_and_left_out,
    'clips_read_by_the_plan_and_the_sections': clips_read_by_the_plan_and_the_sections,
    'clips_read_for_pushes_riffs_and_restatement': clips_read_for_pushes_riffs_and_restatement,
    'clips_read_at_the_seam_and_for_tempo': clips_read_at_the_seam_and_for_tempo,
}
# these stop without a renderer (each says it needs a configuration): selfcheck.py runs them in ROSTER_CONFIG
CONFIG_CHECKS = {
    'clips_render_at_their_level': clips_render_at_their_level,
    'clips_of_each_format_rendered': clips_of_each_format_rendered,
    'clips_known_to_every_worker': clips_known_to_every_worker,
    'clips_in_rounds_auditions_and_copies': clips_in_rounds_auditions_and_copies,
    'clips_in_excerpts_loops_analysis_and_video': clips_in_excerpts_loops_analysis_and_video,
}
