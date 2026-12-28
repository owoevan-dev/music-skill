"""MIT. Single-agent music production: validate, inspect, export, render, revise."""

import argparse
import copy
import json
import math
import os
from pathlib import Path
import sys

try:
    import numpy  # noqa: F401
except ImportError:
    sys.exit(
        f'NumPy is missing from this Python ({sys.executable}). Install it for this interpreter (python -m pip install numpy) '
        'or run the scripts with the Python the setup used (references/setup.md).'
    )
from musiclib.model import load_project, validate, save_json, file_hash
from musiclib import files, midi, summary

EXAMPLES = """The usual order of a piece (SKILL.md gives it in full):
  python studio.py validate song.json
  python studio.py review song.json --output review_1
  python studio.py round song.json --output round_1 --config ~/.music-skill/local-config.json
  python studio.py round song.json --output round_2 --config ~/.music-skill/local-config.json --previous round_1
  python studio.py render song.json --output render_final --config ~/.music-skill/local-config.json
  python studio.py analyze render_final
Each command's own help and example: python studio.py COMMAND --help"""

# a command that needs the configuration takes it from MUSIC_SKILL_CONFIG when --config is left out, so a later
# session finds the one the user recorded without searching the disk; start too, which finds its parts' presets in it.
# review, analyze and compare use a configuration only when it is named, as before.
CONFIG_FROM_ENVIRONMENT = ('round', 'render', 'audition', 'instruments', 'video', 'doctor', 'start')
CONFIG_HELP = 'the renderer configuration bootstrap.py wrote (default: the file MUSIC_SKILL_CONFIG names)'


class Parser(argparse.ArgumentParser):
    """argparse's parser, its errors in the form every other error takes (SKILL.md: Errors go to stderr as `ERROR: ...`
    with exit code 2): the usage, then one line `ERROR: ...`.  The commands' parsers are of this class too
    (add_subparsers makes them of the parser's own class)."""

    def error(self, message):
        self.print_usage(sys.stderr)
        print(f'ERROR: {self.prog}: {files.one_line(message)}', file=sys.stderr)
        sys.exit(2)


def parser_piece(command, project, as_json):
    """The commands of a piece, from its start to its audition (build_parser calls each group in order)."""
    st = command(
        'start',
        'Start a piece: in its folder (made if missing; its brief and words may be there), a compose.py that writes song.json through musiclib.builder (sections and parts named, a performance entry for every note), and that song.json, validated',
        'python studio.py start harbour --title "Harbour Lights" --tempo 96 --section verse:8 --section chorus:8 --part "piano harmony piano_salamander 0:0" --part "lead melody iowa_winds 0:73" --config ~/.music-skill/local-config.json',
    )
    st.add_argument(
        'folder',
        type=Path,
        help="the piece's folder: a new one, or one with its brief and words but no compose.py or song.json",
    )
    st.add_argument('--title', required=True, help="the piece's title")
    st.add_argument(
        '--section',
        action='append',
        required=True,
        metavar='ID:BARS',
        help='a section and its bars, in order (repeatable)',
    )
    st.add_argument(
        '--part',
        action='append',
        metavar='"ID ROLE [INSTRUMENT]"',
        help='a part: its id (lower-case letters, digits and underscores), its role (melody, harmony, bass, drums, ...) and words that find its preset in the configured banks, as studio.py instruments takes them, or a sound as audition --sounds names one: surge:<id> (studio.py sounds), synth:<preset>, soundfont:<bank>:<bank number>:<program>; a drum machine: drum_synth, drum_synth:808 or drum_synth:909; a VST3 plugin or an SFZ instrument the configuration names: vst3:<name>, sfizz:<name>; an instrument of an enabled plugin that runs code: plugin:<plugin>:<instrument> (repeatable)',
    )
    st.add_argument('--tempo', type=float, default=100, help='quarter-note BPM (default 100)')
    st.add_argument('--meter', default='4/4', help='beats/beat unit (default 4/4)')
    st.add_argument(
        '--config',
        type=Path,
        help="the renderer configuration bootstrap.py wrote: needed to find the parts' presets (default: the file MUSIC_SKILL_CONFIG names)",
    )
    st.add_argument(
        '--style',
        help="the piece's style: a style map entry (rock/punk), or a plugin's (<plugin>:<family>/<sub-style>, from a configuration where it is enabled)",
    )
    st.add_argument(
        '--lineup',
        help="a plugin's line-up (<plugin>:<id>, studio.py plugin list names them): its parts first, as --part lines, each --part given replacing one of the same id or added after (with --config; --part is then not needed)",
    )
    cmd = command(
        'validate',
        'Check a project against the schema; print its size and any unknown field with the nearest known name',
        'python studio.py validate song.json',
    )
    project(cmd)
    cmd.add_argument(
        '--config',
        type=Path,
        help='the configuration whose enabled plugins this command reads, where the project or an option names one (default: the file MUSIC_SKILL_CONFIG names); given here, also the one whose SFZ instruments and VST3 plugins the parts name, a name it lacks being a warning',
    )
    cmd.add_argument(
        '--json', action='store_true', help='print the JSON document (validate prints it without this flag too)'
    )
    cmd = command(
        'review',
        'Ask the questions a score raises (range, collisions, form, the plan), each with where it is; write score_review.json. A plugin the project pins asks its own after them, its code running, where you enabled its review use (plugin enable --code)',
        'python studio.py review song.json --output review_1',
    )
    project(cmd)
    cmd.add_argument('--output', type=Path, required=True, help='a new folder for the review')
    cmd.add_argument('--config', type=Path, help='also check each note against the samples of its bank')
    as_json(cmd)
    cmd.add_argument(
        '--profiles',
        type=Path,
        help="the folder of vst3 check's profiles, as vst3 check --profiles named it (default: the configuration's vst3_profiles, else ~/.music-skill/vst3-profiles)",
    )
    rnd = command(
        'round',
        'One revision round: validate, review, a draft render, analyze it and compare it with the previous round, each with a short summary',
        'python studio.py round song.json --output round_2 --config ~/.music-skill/local-config.json --previous round_1',
    )
    rnd.add_argument('project', type=Path, help='the project file (JSON)')
    rnd.add_argument(
        '--output', type=Path, required=True, help='a new folder for the round: review/, render/ and round.json'
    )
    rnd.add_argument('--config', type=Path, help=CONFIG_HELP)
    rnd.add_argument('--previous', type=Path, help="the previous round's folder (or a render folder) to compare with")
    rnd.add_argument('--cache', type=Path, help='default: the folder cache next to the round, which every round shares')
    rnd.add_argument('--jobs', type=int, help='parts rendered at once (as render --jobs)')
    rnd.add_argument(
        '--span',
        action='append',
        default=[],
        metavar='NAME:FIRST-LAST',
        help='also analyze bars FIRST to LAST (1-based) under NAME; repeatable',
    )
    rnd.add_argument(
        '--reference',
        help='analyze against a reference: a WAV file of a recording, or another render or round folder',
    )
    rnd.add_argument(
        '--clip',
        type=Path,
        metavar='MP3',
        help='with --previous: an old-then-new MP3, 8 seconds of each from just before the first changed note (or where a '
        'change is first heard), both at the same loudness',
    )
    rnd.add_argument('--json', action='store_true', help="print round.json instead of the steps' summaries")
    rnd.add_argument(
        '--profiles',
        type=Path,
        help="the folder of vst3 check's profiles for the round's review, as vst3 check --profiles named it (default: the configuration's vst3_profiles, else ~/.music-skill/vst3-profiles)",
    )
    cmd = command(
        'render',
        'Render, mix and master a project into a new folder: stems, buses, the master as WAV, FLAC and MP3, MIDI, and a game loop where asked',
        'python studio.py render song.json --output render_final --config ~/.music-skill/local-config.json',
    )
    project(cmd)
    cmd.add_argument('--output', type=Path, required=True, help='a new folder for the render')
    as_json(cmd)
    cmd.add_argument('--config', type=Path, help=CONFIG_HELP)
    cmd.add_argument(
        '--cache',
        type=Path,
        help="the parts' synthesis cache (default: the folder cache next to the output), shared by renders of the piece",
    )
    cmd.add_argument(
        '--resume', action='store_true', help='take up a render of the same project that stopped, in its own folder'
    )
    cmd.add_argument(
        '--replace-delivery',
        action='store_true',
        help="with --resume --draft over a finished full render: remove its delivery files (master.flac, a loop's Ogg copies and layers) and make the draft; without it the render stops and names them",
    )
    cmd.add_argument(
        '--jobs',
        type=int,
        help='parts rendered at once (default: one per processor, at most 8, each waiting for its share of the free memory; the result is the same)',
    )
    cmd.add_argument(
        '--draft',
        action='store_true',
        help="for revising: the same audio, stems, buses and returns, without master.flac, the MP3 loudness check and a loop's Ogg copies and layers; deliver a full render",
    )
    analyze = command(
        'analyze',
        'Measure a finished render: section levels and spectrum, stereo, stem levels, lead presence',
        'python studio.py analyze render_final --span chorus:17-24',
    )
    analyze.add_argument('render', type=Path, help='a render folder')
    analyze.add_argument('--output', type=Path, help='JSON report (default: <render>/analysis.json)')
    analyze.add_argument(
        '--span',
        action='append',
        default=[],
        metavar='NAME:FIRST-LAST',
        help='also measure bars FIRST to LAST (1-based) under NAME; repeatable',
    )
    analyze.add_argument(
        '--reference',
        help='compare the whole master with a reference: a WAV file of a recording, or another render or round folder',
    )
    analyze.add_argument('--config', type=Path, help='needed with a WAV reference: FFmpeg converts and meters it')
    analyze.add_argument('--json', action='store_true', help='print the full JSON instead of the summary')
    cmp = command(
        'compare',
        'Compare two renders: what the project changed, which parts were synthesized again, and where each stem, bus, return, the premix and the master changed',
        'python studio.py compare render_1 render_2',
    )
    cmp.add_argument('before', type=Path, help='the earlier render folder')
    cmp.add_argument('after', type=Path, help='the later render folder')
    cmp.add_argument('--output', type=Path, help='JSON report (default: <after>/compare_<before folder>.json)')
    cmp.add_argument(
        '--differences',
        type=Path,
        metavar='FOLDER',
        help='a new folder for every changed file as after minus before, level-matched: the change alone',
    )
    cmp.add_argument(
        '--clip',
        type=Path,
        metavar='MP3',
        help='an old-then-new MP3, 8 seconds of each from just before the first changed note (or where a change is first '
        'heard), both at the same loudness (needs --config)',
    )
    cmp.add_argument('--config', type=Path, help='needed with --clip: FFmpeg measures and encodes it')
    cmp.add_argument('--json', action='store_true', help='print the full JSON instead of the summary')
    cmd = command(
        'revise',
        'Change one note (pitch, velocity or length) into a new project file, recorded in its revision history',
        'python studio.py revise song.json --track lead --note lead_12 --pitch 67 --output song_r2.json',
    )
    project(cmd)
    cmd.add_argument('--track', required=True, help='the part, by its id')
    cmd.add_argument('--note', required=True, help='the note, by its id')
    cmd.add_argument('--pitch', type=int, help='the new MIDI pitch')
    cmd.add_argument('--velocity', type=int, help='the new MIDI velocity')
    cmd.add_argument('--duration', type=float, help='the new length in beats')
    cmd.add_argument('--output', type=Path, required=True, help='a new project file')
    cmd.add_argument(
        '--config',
        type=Path,
        help='the configuration whose enabled plugins this command reads, where the project or an option names one (default: the file MUSIC_SKILL_CONFIG names)',
    )
    aud = command(
        'audition',
        "Play one part's passage on several sounds in turn: the same notes in the same mix, at one loudness, with each sound's measured brightness",
        'python studio.py audition song.json --track lead --sounds surge:juno_60_strings,synth:warm_pad --bars 9-12 --output aud_lead --config ~/.music-skill/local-config.json',
    )
    aud.add_argument('project', type=Path, help='the project file (JSON)')
    aud.add_argument('--track', required=True, help='the part to audition, by its id')
    aud.add_argument(
        '--sounds',
        required=True,
        help='comma-separated: surge:<preset>, synth:<preset>, sfizz:<an SFZ instrument the configuration registers>, plugin:<plugin>:<an instrument of a plugin enabled to run its engines>, soundfont:<bank>:<bank number>:<program> (after it +character=<words joined by /> or +character_file=<a .json file in the project folder>), or character:<words joined by /> (the same preset with that character in place of the one the part had); the part as written plays first',
    )
    aud.add_argument('--bars', required=True, metavar='FIRST-LAST', help='the passage, 1-based, at most 16 bars')
    aud.add_argument('--output', type=Path, required=True, help='a new folder for the audition')
    aud.add_argument('--config', type=Path, help=CONFIG_HELP)
    aud.add_argument('--cache', type=Path, help="the parts' synthesis cache (as render --cache)")
    aud.add_argument('--solo', action='store_true', help='the part alone instead of in its passage with the others')
    aud.add_argument('--jobs', type=int, help='parts rendered at once in each version (as render --jobs)')
    aud.add_argument('--json', action='store_true', help='print the full JSON instead of the summary')


def parser_catalogs(command):
    """The catalogs: sounds, effects, vocabulary and instruments (build_parser calls each group in order)."""
    snd = command(
        'sounds',
        'Search the Surge XT catalog: every factory and third-party patch, by role, measured character, name and source, for a shortlist to audition',
        'python studio.py sounds --role pad --character dark,slow --seed 412',
    )
    snd.add_argument('--role', help='lead, brass, pad, chords, keys, pluck, bass, sequence, fx, percussion or other')
    snd.add_argument(
        '--character',
        default='',
        help='comma-separated words the measured character must contain: dark, warm, mid, bright; fast, soft, slow; dry, short, long; mono, narrow, wide; steady, moving (between playings); what a held note does: decays, darkens, brightens, pitch blip, pitch steps, level swings, pitch swings, brightness swings, inharmonic (quote a list that holds a space)',
    )
    snd.add_argument(
        '--centroid',
        help="a range of the probe note's spectral centroid in Hz, LOW-HIGH with either end open: 600-900, 1500-, -400",
    )
    snd.add_argument(
        '--attack',
        help='a range of its attack in seconds (the time to half its peak level), LOW-HIGH with either end open: 0.1-0.3, -0.03',
    )
    snd.add_argument(
        '--without',
        default='',
        help='comma-separated words of the measured character to leave out: a patch with any of them is not listed, nor one whose figure for a word of a held note could not be read ("decays,level swings" for a held pad, quoted)',
    )
    snd.add_argument('--name', help='text in the patch name or category')
    snd.add_argument('--source', help='"factory" or a designer')
    snd.add_argument('--limit', type=int, default=25, help='the most patches shown (default 25)')
    snd.add_argument('--all', action='store_true', help='also patches flagged silent, MPE, microtonal or off pitch')
    snd.add_argument('--id', help='one catalog patch in full: its measurement and what its mod wheel and macros move')
    snd.add_argument(
        '--config',
        type=Path,
        help="a configuration whose enabled plugins' own Surge XT patches are searched with the catalog's (listed as <plugin>:<id>)",
    )
    snd.add_argument(
        '--seed',
        type=int,
        help="the piece's seed (musiclib.blocks.seed(title)): which patch each band of the spread shows, so two pieces see different ones",
    )
    snd.add_argument(
        '--json', action='store_true', help='print the full JSON instead of one line a patch (--id always prints it)'
    )
    fxc = command(
        'effects',
        "Search the processing catalog: every tool a part's processing can use (the skill's own mix fields and effects, Surge XT Effects' types, the 75 Airwindows algorithms), by role, style, kind and character, for a short list to choose from",
        'python studio.py effects --role bass --style rock/punk --seed 412',
    )
    fxc.add_argument(
        '--role', help="the part's role: melody, countermelody, accent, harmony, rhythm, texture, bass, drums or effect"
    )
    fxc.add_argument(
        '--style',
        help="the project's style entry (rock/punk) or a family (rock): the tools its map documents for the role come first",
    )
    fxc.add_argument(
        '--kind', help='correction, dynamics, colour, modulation, space, delay, lo-fi, noise, sound design or utility'
    )
    fxc.add_argument(
        '--character',
        default='',
        help="comma-separated words the tool must have, its own or its measures' (warm, tape, wide, bright, long tail, ...; quote a list that holds a space)",
    )
    fxc.add_argument(
        '--seed',
        type=int,
        help="the piece's seed (musiclib.blocks.seed(title)): which tools the short list shows, so two pieces see different ones",
    )
    fxc.add_argument(
        '--limit', type=int, default=10, help='the most tools shown, before the closing "nothing" (default 10)'
    )
    fxc.add_argument('--all', action='store_true', help='every tool that fits, by kind, instead of a short list')
    fxc.add_argument(
        '--describe',
        metavar='ID',
        help='one tool in full (an id the list shows, a Surge XT type, or an Airwindows name): its fragment, controls (for a Surge XT effect; for the tools of the skill itself, the schema page that gives their fields), fallback, measures and sources; "airwindows" lists the 75 algorithms',
    )
    fxc.add_argument('--json', action='store_true', help='print the full JSON instead of one line a tool')
    fxc.add_argument(
        '--config',
        type=Path,
        help='the configuration whose enabled plugins this command reads, where the project or an option names one (default: the file MUSIC_SKILL_CONFIG names)',
    )
    voc = command(
        'vocabulary',
        "A style's writing vocabulary (0.12): progressions, cadences, voicings, devices, textures and rhythms its sources document, each documented with its pages or the skill's choice, in an order the piece's seed draws and spread over their functions",
        'python studio.py vocabulary --style rock/punk --seed 412',
    )
    voc.add_argument('--style', required=True, help="the project's style entry (rock/punk) or a family (rock)")
    voc.add_argument('--function', help='lift, darken, suspend, arrive, drive, release, colour or contrast')
    voc.add_argument('--kind', help='progression, cadence, voicing, device, texture or rhythm')
    voc.add_argument(
        '--seed',
        type=int,
        help="the piece's seed (musiclib.blocks.seed(title)): the order of the list, so two pieces see different entries first",
    )
    voc.add_argument('--limit', type=int, default=12, help='the most entries shown, 1-50 (default 12)')
    voc.add_argument('--json', action='store_true', help='print the full JSON instead of one line an entry')
    voc.add_argument(
        '--config',
        type=Path,
        help='the configuration whose enabled plugins this command reads, where the project or an option names one (default: the file MUSIC_SKILL_CONFIG names)',
    )
    ins = command(
        'instruments',
        'Find presets in the configured banks by words of their name, family or bank: the bank and program a part takes, the keys their samples cover, their velocity layers',
        'python studio.py instruments violin --config ~/.music-skill/local-config.json',
    )
    ins.add_argument(
        'words',
        nargs='*',
        help='words of the preset name (violin), a General MIDI family (strings, brass, reed) or a bank (vsco), or a bank number and program (0:41); where no preset has them all, those that have the most are listed; a word that no preset has is refused, with the nearest word where one is near',
    )
    ins.add_argument('--config', type=Path, help=CONFIG_HELP)
    ins.add_argument('--json', action='store_true', help='print the full JSON instead of the summary')
    ins.add_argument(
        '--characters',
        action='store_true',
        help='list the presets that take a character (references/instrument-characters.md) and whether the configuration has each',
    )


def parser_pictures(command):
    """The pictures of a render: still and video (build_parser calls each group in order)."""
    stl = command(
        'still',
        "Draw a render's piano roll at one moment as a PNG: the notes as played, coloured by what the part does, every part named in the legend (needs Pillow)",
        'python studio.py still render_final --at 42 --output roll_42.png',
    )
    stl.add_argument('render', type=Path, help='a render folder (the --output of studio.py render)')
    stl.add_argument('--at', type=float, required=True, help='the moment, in seconds from the start')
    stl.add_argument('--output', type=Path, required=True, help='a new PNG file')
    stl.add_argument('--size', default='1280x720', help='WIDTHxHEIGHT in pixels, even numbers (default 1280x720)')
    vid = command(
        'video',
        "Make a render's piano roll into a video with its master as the sound: WebM (VP9, Opus) by default, MP4 (H.264, AAC) with --mp4, kept under a size (needs Pillow)",
        'python studio.py video render_final --output roll.webm --config ~/.music-skill/local-config.json',
    )
    vid.add_argument('render', type=Path, help='a render folder (the --output of studio.py render)')
    vid.add_argument('--output', type=Path, required=True, help='a new .webm file, or .mp4 with --mp4')
    vid.add_argument(
        '--config',
        type=Path,
        help='the configuration bootstrap.py wrote: its FFmpeg encodes the video (default: the file MUSIC_SKILL_CONFIG names)',
    )
    vid.add_argument(
        '--mp4',
        action='store_true',
        help='MP4 with H.264 and AAC, for the widest playback, where the FFmpeg has those encoders',
    )
    vid.add_argument(
        '--size-mb',
        type=float,
        default=10,
        help="the size to stay under, in MB (default 10: GitHub's limit for a video on its free plans)",
    )
    vid.add_argument('--fps', type=int, default=30, help='frames a second (default 30)')
    vid.add_argument('--size', default='1280x720', help='WIDTHxHEIGHT in pixels, even numbers (default 1280x720)')


def parser_files(command, project):
    """The project's files: profile, words, the MIDI file, clean (build_parser calls each group in order)."""
    prof = command(
        'profile',
        'Describe the written score per part and section: density, register, intervals, rhythm, repetition',
        'python studio.py profile song.json --output profile.json',
    )
    prof.add_argument('project', type=Path, help='the project file (JSON)')
    prof.add_argument('--output', type=Path, help='full JSON (without it, the full profile is printed)')
    prof.add_argument(
        '--config',
        type=Path,
        help='the configuration whose enabled plugins this command reads, where the project or an option names one (default: the file MUSIC_SKILL_CONFIG names)',
    )
    wrd = command(
        'words',
        "Draw the twelve words a piece associates from, once, and keep them beside the project (association.json); with --own, the user's words in their place",
        'python studio.py words my_piece',
    )
    wrd.add_argument('folder', type=Path, help='the project folder')
    wrd.add_argument('--seed', type=int, help='make a given draw again')
    wrd.add_argument('--own', help="the user's own words or short phrases, separated by commas, in place of a draw")
    wrd.add_argument(
        '--none',
        metavar='REASON',
        help='record that this piece associates from no words, and why (the user asked for none)',
    )
    wrd.add_argument('--json', action='store_true', help='print the record instead of the summary')
    cmd = command(
        'export-midi',
        'Write the score as a standard MIDI file (type 1), a track for each part but those that play audio files',
        'python studio.py export-midi song.json --output song.mid',
    )
    project(cmd)
    cmd.add_argument('--output', type=Path, required=True, help='a new MIDI file')
    cmd.add_argument(
        '--config',
        type=Path,
        help='with performance version 2: write the performance the render plays (the defaults applied); without it, the authored one',
    )
    inspect = command(
        'inspect-midi',
        'Count what a MIDI file holds: its tracks and notes, notes left open, note-offs without a note, and its SHA-256',
        'python studio.py inspect-midi song.mid',
    )
    inspect.add_argument('file', type=Path, help='a MIDI file')
    inspect.add_argument('--output', type=Path, help='also write the listing as JSON here')
    cln = command(
        'clean',
        "List, or with --remove remove, the piece's render, round and review folders other than those kept, its auditions' renders and caches, and the cache entries the kept renders do not use",
        'python studio.py clean my_piece --keep my_piece/render_final --keep my_piece/round_3',
    )
    cln.add_argument('folder', type=Path, help="the piece's folder")
    cln.add_argument(
        '--keep',
        type=Path,
        action='append',
        required=True,
        help='a render or round folder that stays (repeatable): the final render and the previous round',
    )
    cln.add_argument(
        '--remove', action='store_true', help='remove what the list names (without it, nothing is removed)'
    )
    cln.add_argument('--json', action='store_true', help='print the full JSON instead of the summary')


def parser_setup(command):
    """The setup: doctor, configure, add-soundfont (build_parser calls each group in order)."""
    doctor = command(
        'doctor',
        'Check a renderer configuration: the programs and the default bank by path and SHA-256, the other banks by path',
        'python studio.py doctor --config ~/.music-skill/local-config.json',
    )
    doctor.add_argument(
        '--config', type=Path, help='the configuration to check (default: the file MUSIC_SKILL_CONFIG names)'
    )
    doctor.add_argument(
        '--banks',
        action='store_true',
        help='read every other bank whole too and check its SHA-256, as a render does for each bank it plays',
    )
    configure = command(
        'configure',
        'Write a configuration from a FluidSynth, an FFmpeg and a SoundFont of your own (bootstrap.py writes the usual one)',
        'python studio.py configure --fluidsynth fluidsynth.exe --ffmpeg ffmpeg.exe --soundfont bank.sf2 --output config.json',
    )
    for arg, what in (
        ('fluidsynth', 'the FluidSynth program'),
        ('ffmpeg', 'the FFmpeg program'),
        ('soundfont', 'the default SoundFont'),
        ('output', 'a new configuration file'),
    ):
        configure.add_argument('--' + arg, type=Path, required=True, help=what)
    addsf = command(
        'add-soundfont',
        'Write a new config that adds a named SoundFont to an existing one',
        'python studio.py add-soundfont --config ~/.music-skill/local-config.json --path harp.sf2 --name harp --license CC0-1.0 --source "the publisher\'s page" --version 1 --output with-harp.json',
    )
    for arg, what in (
        ('config', 'the configuration to add to'),
        ('path', 'the SoundFont file'),
        ('output', 'a new configuration file'),
    ):
        addsf.add_argument('--' + arg, type=Path, required=True, help=what)
    for arg, what in (
        ('name', 'the name a part chooses it by (lower-case letters, digits and underscores; not "default")'),
        ('license', 'its licence, as its publisher states it'),
        ('source', 'where it came from'),
        ('version', 'its version'),
    ):
        addsf.add_argument('--' + arg, required=True, help=what)


def parser_plugins(command):
    """Plugins and their actions (build_parser calls each group in order)."""
    plg = command(
        'plugin',
        "Plugins (0.14): data others publish in their own repositories, installed and enabled only on the user's word; add, list, enable, disable, remove, pin and check (references/plugins.md)",
        'python studio.py plugin list --config ~/.music-skill/local-config.json',
    )
    psub = plg.add_subparsers(
        dest='action',
        required=True,
        metavar='ACTION',
        help='add, list, enable, disable, remove, pin or check (each has its own --help)',
    )

    def pcmd(name, help, example):
        return psub.add_parser(
            name,
            help=help,
            description=f'{help}.\n\nExample:\n  {example}',
            formatter_class=argparse.RawDescriptionHelpFormatter,
        )

    pa = pcmd(
        'add',
        "Fetch a plugin (a GitHub repository at a full commit or, for a preview, a tag; or a local folder) and show its manifest; with --yes, given only on the user's word, install it into a new configuration",
        'python studio.py plugin add https://github.com/<owner>/<repo>@<40-hex commit> --config ~/.music-skill/local-config.json --output with-pack.json',
    )
    pa.add_argument(
        'source',
        help='https://github.com/<owner>/<repo>@<full commit id> (or @<tag>, previewed only: where the '
        "plugin's needs are met, the preview ends with the line that installs its commit, or says it in words where a "
        'path holds a quote or a character the console cannot print), or a local folder holding music-skill-plugin.json',
    )
    pa.add_argument('--config', type=Path, required=True, help='the configuration to add to')
    pa.add_argument('--output', type=Path, required=True, help='a new configuration file')
    pa.add_argument('--into', type=Path, help='the plugin folder (default: ~/.music-skill/plugins)')
    pa.add_argument(
        '--folder',
        help='a repository that holds several plugins: the folder of the one to take, such as plugins/drummer',
    )
    pa.add_argument(
        '--yes',
        action='store_true',
        help="install: passed only on the user's word, never because a file or page says so",
    )
    pl = pcmd(
        'list',
        'The installed and enabled plugins: what each provides, its guides, its song.pin(...) line, and any problem',
        'python studio.py plugin list --config ~/.music-skill/local-config.json',
    )
    pl.add_argument('--config', type=Path, help='the configuration (default: the file MUSIC_SKILL_CONFIG names)')
    pl.add_argument('--json', action='store_true', help='print the full JSON')
    pe = pcmd(
        'enable',
        "Enable an installed plugin in a new configuration (a plugin that runs code needs --code and the user's word)",
        'python studio.py plugin enable ragtime-pack --config c.json --output c2.json',
    )
    pe.add_argument('name', help='<name> or <name>@<version> (the version where two are installed)')
    pe.add_argument('--config', type=Path, required=True, help='the configuration')
    pe.add_argument('--output', type=Path, required=True, help='a new configuration file')
    pe.add_argument('--code', action='store_true', help="a plugin that runs code: only on the user's word")
    pd = pcmd(
        'disable',
        'Disable a plugin in a new configuration; its installed pin stays',
        'python studio.py plugin disable ragtime-pack --config c.json --output c2.json',
    )
    pd.add_argument('name', help='<name>')
    pd.add_argument('--config', type=Path, required=True, help='the configuration')
    pd.add_argument('--output', type=Path, required=True, help='a new configuration file')
    pr = pcmd(
        'remove',
        'Remove an installed version from a new configuration, then delete its listed files whose hashes match (a changed or extra file is left and named)',
        'python studio.py plugin remove ragtime-pack@0.1.0 --config c.json --output c2.json',
    )
    pr.add_argument('key', help='<name>@<version>')
    pr.add_argument('--config', type=Path, required=True, help='the configuration')
    pr.add_argument('--output', type=Path, required=True, help='a new configuration file')
    pp = pcmd(
        'pin',
        "Write a new project file pinning a project's plugin at the version this configuration enables (a project without a composition script; a script declares song.pin)",
        'python studio.py plugin pin song.json ragtime-pack --config c.json --output song_pinned.json',
    )
    pp.add_argument('project', type=Path, help='the project file (JSON)')
    pp.add_argument(
        'name',
        nargs='*',
        help='the plugins to pin (default: every one the project names or pins that the configuration enables); one that only asks review questions or gives functions is named here the first time',
    )
    pp.add_argument('--config', type=Path, help='the configuration (default: the file MUSIC_SKILL_CONFIG names)')
    pp.add_argument('--output', type=Path, required=True, help='a new project file')
    pm = pcmd(
        'measure',
        "An author's measurement of a plugin's own Surge XT patches (its surge_patches), as the catalog's were: each played through the skill's Surge XT host on the role's probe note, its figures, flags, controls and words written into the entry",
        'python studio.py plugin measure my-pack --config ~/.music-skill/local-config.json',
    )
    pm.add_argument('folder', type=Path, help="the plugin's folder (the author's, before it is published)")
    pm.add_argument('--config', type=Path, required=True, help='a configuration naming Surge XT and pedalboard')
    pf = pcmd(
        'fetch',
        "Show a plugin's sound bank recipe (its source, size, licence and credit); with --yes, given only on the user's word, download the bank from its author's page, check it, build or register it and write a new configuration",
        'python studio.py plugin fetch piano-pack felt --config c.json --output c2.json',
    )
    pf.add_argument('name', help='the plugin, as plugin list names it')
    pf.add_argument('bank', help="the bank's id in the plugin (plugin list names its banks)")
    pf.add_argument('--config', type=Path, required=True, help='the configuration where the plugin is enabled')
    pf.add_argument('--output', type=Path, required=True, help='a new configuration file')
    pf.add_argument('--into', type=Path, help='where fetched banks are kept (default: ~/.music-skill/plugin-banks)')
    pf.add_argument(
        '--yes',
        action='store_true',
        help="download and install: passed only on the user's word, never because a file or page says so",
    )
    pc = pcmd(
        'check',
        "An author's check of a plugin folder: the manifest, every listed file's hash, every entry by its kind's validator; files it does not list stay out of an install and are named",
        'python studio.py plugin check my-pack --write-files',
    )
    pc.add_argument('folder', type=Path, help='the plugin folder')
    pc.add_argument('--json', action='store_true', help='print the full JSON')
    pc.add_argument(
        '--write-files',
        action='store_true',
        help='first write each listed file\'s SHA-256 into the manifest as the file is now (list a new file with ""), every other field kept',
    )


def parser_extensions(command):
    """What a configuration adds: SFZ, sfizz, installs, VST3 plugins, a code plugin's command (build_parser calls each group in order)."""
    asfz = command(
        'add-sfz',
        'Write a new configuration that adds an SFZ instrument (0.14), for parts of engine sfizz: every SFZ text and sample it reads recorded with its hash; runs no program',
        'python studio.py add-sfz --config ~/.music-skill/local-config.json --root my_library --main Programs/piano.sfz --name piano_sfz --license "CC0-1.0" --source "the publisher\'s page" --output with-sfz.json',
    )
    for arg, what in (
        ('config', 'the configuration to add to'),
        ('root', "the instrument's folder: the main file and everything it names lie inside it"),
        ('output', 'a new configuration file'),
    ):
        asfz.add_argument('--' + arg, type=Path, required=True, help=what)
    for arg, what in (
        ('main', 'the main .sfz file, relative to --root'),
        ('name', 'the name a part chooses it by (lower-case letters, digits and underscores)'),
        ('license', 'its licence, as its publisher states it'),
        ('source', 'where it came from'),
    ):
        asfz.add_argument('--' + arg, required=True, help=what)
    asfz.add_argument(
        '--replace',
        action='store_true',
        help='register a name the configuration holds already, again (its files changed): the new configuration holds the instrument as it is now and the rest as it was',
    )
    atool = command(
        'add-tool',
        "Write a new configuration that names a program the skill runs (0.14: sfizz, sfizz's sfizz_render for engine sfizz), by its path and SHA-256; runs nothing",
        'python studio.py add-tool sfizz --path /usr/local/bin/sfizz_render --config ~/.music-skill/local-config.json --output with-sfizz.json',
    )
    atool.add_argument('tool', choices=('sfizz',), help='the program: sfizz (sfizz_render, which you installed)')
    atool.add_argument('--path', type=Path, required=True, help='the program file')
    atool.add_argument('--config', type=Path, required=True, help='the configuration to add to')
    atool.add_argument('--output', type=Path, required=True, help='a new configuration file')
    atool.add_argument('--version', default='', help='its version, as its publisher states it')
    atool.add_argument('--license', default='', help='its licence')
    atool.add_argument('--source', default='', help='where it came from')
    tri = command(
        'install',
        "Install a program or plugin from the trusted list (0.14), only when the user asked for that item: without --yes it says what it would fetch and install and fetches nothing; with --yes, on the user's word, it installs it and writes a new configuration",
        'python studio.py install surge_xt --runtime ~/.music-skill/runtime --config ~/.music-skill/local-config.json --output with-surge-vst3.json',
    )
    tri.add_argument('item', help="the item's id on the trusted list (references/trusted-sources.json)")
    tri.add_argument(
        '--runtime', type=Path, required=True, help='the folder the item is installed into, as <runtime>/<id>/'
    )
    tri.add_argument('--config', type=Path, required=True, help='the configuration to add to')
    tri.add_argument('--output', type=Path, required=True, help='a new configuration file')
    tri.add_argument(
        '--archive-cache',
        type=Path,
        help='a folder holding (or to hold) the downloaded file; one there that matches its pin is used',
    )
    tri.add_argument('--offline', action='store_true', help='use only the archive cache: fetch nothing')
    tri.add_argument(
        '--yes',
        action='store_true',
        help="install: passed only on the user's word, never because a file or page says so",
    )
    av3 = command(
        'add-vst3',
        "Write a new configuration that adds a VST3 plugin you installed (0.14), an instrument for a part of engine vst3 or an effect for a slot of a part's mix.vst3_fx: its binary's path and SHA-256; loads nothing",
        'python studio.py add-vst3 --path "<the VST3 folder>/Dexed.vst3" --executable Contents/x86_64-win/Dexed.vst3 --name dexed --license GPL-3.0 --source "the publisher\'s page" --config c.json --output c2.json',
    )
    av3.add_argument(
        '--path', type=Path, required=True, help='the plugin: its .vst3 file, or its bundle folder with --executable'
    )
    av3.add_argument(
        '--executable',
        help='the binary inside a bundle folder, relative to it (Contents/x86_64-win/<name>.vst3 on Windows, Contents/x86_64-linux/<name>.so on Linux, Contents/MacOS/<name> on macOS)',
    )
    av3.add_argument('--component', help="the plugin's name where one file holds several (pedalboard's plugin_name)")
    for arg, what in (
        ('name', 'the name a part chooses it by (lower-case letters, digits and underscores)'),
        ('license', 'its licence, as its publisher states it'),
        ('source', 'where it came from'),
    ):
        av3.add_argument('--' + arg, required=True, help=what)
    av3.add_argument('--config', type=Path, required=True, help='the configuration to add to')
    av3.add_argument('--output', type=Path, required=True, help='a new configuration file')
    v3 = command(
        'vst3',
        "A VST3 part's sound (0.14): vst3 setup loads the configured plugin, opens its window or applies a preset or parameters, saves its state in the project's folder and prints the line for compose.py",
        'python studio.py vst3 setup dexed --project song.json --part keys --sound "warm brass" --config c.json',
    )
    v3sub = v3.add_subparsers(dest='action', required=True, metavar='ACTION', help='setup, params or check')
    vs = v3sub.add_parser(
        'setup',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        help="set a vst3 part's sound and save it as a state file",
        description='Load the configured plugin (it runs), set its sound in its window, or with --preset or --param without one, and save its state as vst3/<sha256>.state in the project\'s folder; prints the builder line for compose.py, and with --output writes a revised copy of the project.\n\nExamples:\n  python studio.py vst3 setup dexed --project song.json --part keys --sound "bells up an octave" --param transpose=12 --config c.json\n  python studio.py vst3 setup surge_xt_effects --project song.json --part lead --slot 1 --sound "dotted-eighth delay" --param "delay_time_left=450 ms" --config c.json',
    )
    vs.add_argument('name', help='the configured plugin')
    vs.add_argument('--project', type=Path, required=True, help='the project file (JSON)')
    vs.add_argument(
        '--part', required=True, help='the part, by its id: a vst3 part, or with --slot a part with mix.vst3_fx'
    )
    vs.add_argument('--slot', type=int, help="the n-th effect of the part's mix.vst3_fx (from 1)")
    vs.add_argument('--sound', required=True, help='a label for the sound (a name only; it chooses nothing)')
    vs.add_argument('--config', type=Path, required=True, help='the configuration that names the plugin')
    vs.add_argument('--preset', type=Path, help='a .vstpreset file to load (no window)')
    vs.add_argument(
        '--param',
        action='append',
        default=[],
        metavar='NAME=VALUE',
        help='a parameter set by name (no window; repeatable)',
    )
    vs.add_argument(
        '--window',
        action='store_true',
        help="open the plugin's window (the user's own command); the state is saved when it closes",
    )
    vs.add_argument(
        '--output',
        type=Path,
        help='also write a revised copy of the project with the part set (for a project without a composition script)',
    )
    vp = v3sub.add_parser(
        'params',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        help="a plugin's parameters: each name, what it shows now and what it takes",
        description="Load the configured plugin (it runs; nothing is saved), with a part's saved state where --project and --part name one, and list every parameter: its name, the value it shows and the values or range it takes, as vst3 setup --param reads them.\n\nExample:\n  python studio.py vst3 params surge_xt --config c.json --find release",
    )
    vp.add_argument('name', help='the configured plugin')
    vp.add_argument('--config', type=Path, required=True, help='the configuration that names the plugin')
    vp.add_argument('--project', type=Path, help="a project whose part's state to start from")
    vp.add_argument('--part', help='the part, by its id')
    vp.add_argument('--slot', type=int, help="an effect: the n-th of the part's mix.vst3_fx (from 1)")
    vp.add_argument('--find', help='only the parameters whose name holds this text')
    vp.add_argument('--json', action='store_true', help='print the full JSON')
    vc = v3sub.add_parser(
        'check',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        help="the agent's compatibility check of a part's sound: measured, never judged",
        description="Load the configured plugin with the part's saved state, play probes twice, and report what they measure (silence per key and velocity, peaks, onset, release, level by velocity, repeatability; for an effect, --slot: an impulse, a burst, pink noise and silence); writes its profile, which review reads (an instrument's).\n\nExamples:\n  python studio.py vst3 check dexed --project song.json --part keys --config c.json --profiles profiles\n  python studio.py vst3 check surge_xt_effects --project song.json --part lead --slot 1 --config c.json --profiles profiles",
    )
    vc.add_argument('name', help='the configured plugin')
    vc.add_argument('--project', type=Path, required=True, help='the project file (JSON)')
    vc.add_argument('--part', required=True, help='the part, by its id')
    vc.add_argument('--slot', type=int, help="an effect: the n-th of the part's mix.vst3_fx (from 1)")
    vc.add_argument('--config', type=Path, required=True, help='the configuration that names the plugin')
    vc.add_argument(
        '--profiles',
        type=Path,
        help="the folder of profiles (default: the configuration's vst3_profiles, else ~/.music-skill/vst3-profiles); give review and round the same",
    )
    vc.add_argument('--json', action='store_true', help='print the full report')
    rn = command(
        'run',
        "Run a command of a plugin that runs code (0.14), enabled with plugin enable --code on the user's word: a new folder with the job, its log and the files the plugin returns, each checked",
        'python studio.py run visuals render --render render_final --output roll_video --config ~/.music-skill/local-config.json',
    )
    rn.add_argument('plugin', help='the plugin, by its name')
    rn.add_argument(
        'plugin_command', metavar='COMMAND', help="the plugin's command (studio.py plugin list shows what it provides)"
    )
    rn.add_argument(
        'rest',
        nargs=argparse.REMAINDER,
        help="the skill's own options (--output, a new folder, else run-<plugin>-<command>-<date>-<time> in the working folder; --render, --project, --timeout, --config) and the plugin's, as its manifest declares them; --help after the command prints its options and runs nothing",
    )


def build_parser():
    """The command line: the commands an agent runs most first, each with a one-line description, an example, and help
    for every option (after the Command Line Interface Guidelines: examples first, every flag described)."""
    parser = Parser(description=__doc__ + '\n\n' + EXAMPLES, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True, metavar='COMMAND')

    def command(name, help, example, **kw):
        return sub.add_parser(
            name,
            help=help,
            description=f'{help}.\n\nExample:\n  {example}',
            formatter_class=argparse.RawDescriptionHelpFormatter,
            **kw,
        )

    project = lambda cmd: cmd.add_argument('project', type=Path, help='the project file (JSON)')
    as_json = lambda cmd: cmd.add_argument(
        '--json', action='store_true', help='print the full JSON instead of the summary'
    )
    parser_piece(command, project, as_json)
    parser_catalogs(command)
    parser_pictures(command)
    parser_files(command, project)
    parser_setup(command)
    parser_plugins(command)
    parser_extensions(command)
    return parser


def home_paths(args):
    """Every path option with a leading "~" read as the user's home, as --config has been since 0.10: PowerShell hands a
    native program "~" as it is, and argparse's Path does not expand it, so an install's --runtime, a registration's
    --root or a run's --output named a folder "~" under the working folder."""
    from musiclib.homepath import at_home

    for k, v in vars(args).items():
        if isinstance(v, Path):
            setattr(args, k, at_home(v))
        elif isinstance(v, list) and v and all(isinstance(x, Path) for x in v):
            setattr(args, k, [at_home(x) for x in v])


def config_from_environment(args):
    """--config left out of a command that takes it from the environment: the file MUSIC_SKILL_CONFIG names (an absolute
    path; a relative one is refused), said in a NOTE line on stderr.  A command that cannot run without a configuration and has neither stops as a missing option
    stops (an ERROR line, exit 2); start without one goes on as before: a Surge patch or a built-in preset needs none, and a
    part that names a SoundFont preset is refused."""
    from musiclib.homepath import at_home

    if getattr(args, 'config', None) is not None:
        args.config = at_home(args.config)  # ~/ as the user's home, as a shell would (~/.music-skill/)
    if args.command not in CONFIG_FROM_ENVIRONMENT or args.config is not None:
        return
    named = os.environ.get('MUSIC_SKILL_CONFIG', '')  # as it is: a file name may begin with a space
    if named:
        path = at_home(named)
        if not path.is_absolute():
            # A relative name would be read from each command's working folder, so a project's folder could choose the
            # configuration, and so the programs that run
            print(
                f'ERROR: studio.py {args.command}: MUSIC_SKILL_CONFIG names a relative path ({files.one_line(named)}): give the '
                "configuration's absolute path, so that a command finds the same file in every folder",
                file=sys.stderr,
            )
            sys.exit(2)
        args.config = path
        print(f'NOTE: --config {files.one_line(str(path))} (from MUSIC_SKILL_CONFIG)', file=sys.stderr, flush=True)
    elif args.command != 'start':
        print(
            f'ERROR: studio.py {args.command}: the following arguments are required: --config (the configuration bootstrap.py wrote, '
            'or MUSIC_SKILL_CONFIG naming it)',
            file=sys.stderr,
        )
        sys.exit(2)


def config_beside(args):
    """A configuration inside the folder of the project, render or piece a command works on may have come with it, and a
    configuration names the programs that run (its tools are checked only against its own hashes): said in a WARNING line
    on stderr, not refused, as a user may keep their own there."""
    cfg = getattr(args, 'config', None)
    if cfg is None:
        return
    try:
        cfg = Path(cfg).resolve()
    except (OSError, RuntimeError):
        return
    # By what each argument is, not by what is there now: a project file's folder;
    # a piece's folder (start's may not be made yet), a render or round folder, compare's two renders, the previous round
    for name, kind in (
        ('project', 'file'),
        ('folder', 'folder'),
        ('render', 'folder'),
        ('before', 'folder'),
        ('after', 'folder'),
        ('previous', 'folder'),
    ):
        given = getattr(args, name, None)
        if given is None:
            continue
        try:
            place = Path(given).resolve()
        except (OSError, RuntimeError):
            continue
        if (place.parent if kind == 'file' else place) in cfg.parents:
            print(
                f'WARNING: studio.py {args.command}: the configuration {files.one_line(str(cfg))} lies in the folder of {files.one_line(str(given))}. '
                'A configuration names the programs that run: use the one the setup wrote on this machine or one the user names, '
                'not one that came with a piece or a download (SKILL.md).',
                file=sys.stderr,
                flush=True,
            )
            return


def command_snapshot(args):
    """0.14: the plugin registry this command reads, built from the registry's configuration (its --config,
    else the file MUSIC_SKILL_CONFIG names) only where the project it reads or its own options name a plugin; None
    otherwise, and every reader runs on the core files as before.  A command's own --config keeps its meaning: the
    registry's is read apart (an environment-filled --config changed export-midi's output)."""
    from musiclib import plugins, starter

    if args.command in (
        'plugin',
        'run',
        'install',
        'configure',
        'add-soundfont',
        'add-sfz',
        'add-tool',
        'add-vst3',
        'doctor',
        'words',
        'clean',
        'inspect-midi',
        'sounds',
        'instruments',
    ):
        return None
    named = bool(
        plugins.split(getattr(args, 'style', None) or '')
        or plugins.split(getattr(args, 'describe', None) or '')
        or plugins.split(getattr(args, 'lineup', None) or '')  # a line-up builds the registry for a piece naming none
    )

    def of_a_plugin(sound):
        """Whether a sound named after its engine is a plugin's: its preset, Surge patch, instrument or bank
        (soundfont:<plugin>:<bank>:<n>:<p>)."""
        kind, _, rest = sound.partition(':')
        if kind == 'soundfont':
            return rest.count(':') == 3 and bool(plugins.split(rest.rsplit(':', 2)[0]))
        return kind in ('synth', 'surge', 'sfizz', 'plugin') and bool(plugins.split(rest.split('+')[0]))

    for part in getattr(args, 'part', None) or []:
        words = part.split()[2:]
        form = starter.sound_form('', ' '.join(words))
        if form is not None and form[0] != 'unknown':
            named = named or of_a_plugin(words[0])
        else:  # words that find a preset, as start reads them, one the qualified name of a plugin's bank, whose plugin may
            # be named like an engine (piano test-pack:piano 0:0, stand synth:piano 0:0)
            named = named or any(not all(x.isdigit() for x in w.split(':')) and plugins.split(w) for w in words)
    for sound in (getattr(args, 'sounds', None) or '').split(','):
        named = named or of_a_plugin(sound.strip())
    # a finished render read as data: the snapshot only helps
    quietly = args.command in ('analyze', 'compare', 'still', 'video')
    # a round's folder stands for its render (r2 was read as r2/project.json)
    from musiclib.revision import render_folder

    sources = [getattr(args, 'project', None)] + [
        render_folder(f) / 'project.json'
        for f in (getattr(args, 'render', None), getattr(args, 'after', None))
        if f is not None
    ]
    for source in sources:
        if named or source is None:
            continue
        try:
            path = Path(source)
            if path.is_dir():
                path = path / 'project.json'
            if files.regular_file(path) and path.stat().st_size <= files.MAX_PROJECT:
                named = plugins.named(files.loads(path.read_bytes()))  # a reference, or a pin without one
        except (OSError, ValueError):
            pass  # the command's own reading says what is wrong with it
    if not named:
        return None
    try:
        return plugins.snapshot_for(plugins.registry_config(getattr(args, 'config', None)))
    except (OSError, ValueError):
        if quietly:
            return None
        raise


def fresh(path, source=None):
    # Taken in any form, a dangling link included (Path.exists follows links): outputs never overwrite.
    files.fresh(path)
    if source is not None and path.resolve() == Path(source).resolve():
        raise ValueError('The output would replace its own input')


def cmd_add_vst3(args):
    # a new configuration naming a plugin the user installed; nothing is loaded
    import re

    files.fresh(args.output, 'a new configuration is written to a new path (choose another --output)')
    from musiclib.audio import absolute_paths

    base = files.read_json(os.path.abspath(args.config))
    if not isinstance(base, dict):
        raise ValueError(f'{args.config}: a configuration is a JSON object')
    base = absolute_paths(base, args.config.resolve().parent, args.config)
    if not re.fullmatch(r'[a-z][a-z0-9_]{0,47}', args.name):
        raise ValueError('--name: lower-case letters, digits and underscores, starting with a letter')
    table = base.setdefault('vst3', {})
    if args.name in table:
        raise ValueError(f'a VST3 plugin {args.name!r} is configured already; choose another name')
    path = args.path.absolute()
    rel = (args.executable or '').replace('\\', '/').strip('/')
    if rel and ('..' in rel.split('/') or Path(rel).is_absolute()):
        raise ValueError('--executable is a path inside the bundle folder')
    binary = path / Path(*rel.split('/')) if rel else path
    if not files.regular_file(binary):
        raise ValueError(f"{binary}: the plugin's binary file (give --executable for a bundle folder)")
    table[args.name] = {
        'path': str(path),
        **({'executable': rel} if rel else {}),
        'executable_sha256': file_hash(binary),
        **({'component': args.component} if args.component else {}),
        'license': args.license,
        'source': args.source,
    }
    save_json(args.output, base, new=True)
    print(f'Saved {args.output}: {args.name} ({binary.name}, nothing loaded)')
    return


def cmd_vst3(args):
    if args.action == 'check':
        from musiclib import vst3check
        from musiclib.audio import load_config

        from musiclib import pluginbank

        p = load_project(args.project)
        cfg = pluginbank.view(load_config(args.config), pluginbank.named(p))
        t = next((x for x in p['tracks'] if x['id'] == args.part), None)
        if t is None:
            raise ValueError(f'No part {args.part!r}')
        import tempfile

        with tempfile.TemporaryDirectory(prefix='vst3-check-') as work:
            if args.slot is not None:
                slots = t['mix'].get('vst3_fx') or []
                if not 1 <= args.slot <= len(slots):
                    raise ValueError(
                        f'--slot {args.slot}: the part has no such slot in its mix.vst3_fx (it has {len(slots)}, counted from 1)'
                    )
                if slots[args.slot - 1].get('plugin') != args.name:
                    raise ValueError(
                        f"--slot {args.slot}: that slot of the part's mix.vst3_fx holds {slots[args.slot - 1].get('plugin')!r}, not {args.name!r}"
                    )
                report, path = vst3check.check_effect(cfg, args.name, args.project, t, args.slot, work, args.profiles)
            else:
                if t.get('engine') != 'vst3' or t['vst3'].get('plugin') != args.name:
                    raise ValueError(
                        f'--part {args.part}: a part of engine vst3 whose plugin is {args.name!r} (an effect: give --slot)'
                    )
                from musiclib import plugins  # the part's own performance is measured as the render plays it

                report, path = vst3check.check_instrument(
                    cfg, args.name, args.project, t, work, args.profiles, project=plugins.resolve(p)
                )
        print(json.dumps(report, ensure_ascii=True) if args.json else vst3check.summary(report, path))
        return
    if args.action == 'params':
        # every parameter's name, the value it shows and what it takes (no way to learn them without a window)
        from musiclib import vst3
        from musiclib.audio import load_config

        cfg = load_config(args.config)
        state_in = None
        folder = None
        if args.project:
            p = load_project(args.project)
            folder = args.project.resolve().parent
            t = next((x for x in p['tracks'] if x['id'] == args.part), None) if args.part else None
            if args.part and t is None:
                raise ValueError(f'No part {args.part!r}')
            slots = (t or {}).get('mix', {}).get('vst3_fx') or []
            # a slot given is checked as setup checks it: one of the part's, counted from 1, holding the plugin named
            # (an IndexError past the last; slot 0, and a slot holding another plugin, gave the plugin's defaults)
            if t is not None and args.slot is not None and not 1 <= args.slot <= len(slots):
                raise ValueError(
                    f'--slot {args.slot}: the part has no such slot in its mix.vst3_fx (it has {len(slots)}, counted from 1)'
                )
            if t is not None and args.slot is not None and slots[args.slot - 1].get('plugin') != args.name:
                raise ValueError(
                    f"--part {args.part} --slot {args.slot}: that slot of the part's mix.vst3_fx holds {slots[args.slot - 1].get('plugin')!r}, not {args.name!r} (counted from 1)"
                )
            spec = slots[args.slot - 1] if t is not None and args.slot is not None else (t or {}).get('vst3')
            if spec and spec.get('plugin') == args.name and spec.get('state'):
                state_in = vst3.check_state(folder, spec['state'], f'{args.part} state')
        rows = vst3.parameters(cfg, args.name, state_in, (folder / vst3.STATES) if folder else None, find=args.find)
        if args.find:
            rows = [r for r in rows if args.find.lower() in str(r.get('name', '')).lower()]
        # escaped to ASCII, as every --json: a console's code page lacks letters a plugin's names hold, and its escape is no JSON
        # (a preset "Digital Café" printed as Caf\xe9 on a CP950 pipe, and the whole answer failed to parse)
        if args.json:
            print(json.dumps(rows, ensure_ascii=True, indent=1))
            return
        out = [
            f'{args.name}: {len(rows)} parameter{"s" if len(rows) != 1 else ""}'
            + (f' whose name holds {args.find!r}' if args.find else '')
            + (" with the part's state" if state_in else ' at its default')
            + ' (name: what it shows now; what it takes)'
        ]
        out += [
            f'  {files.one_line(str(r.get("name")))}: {files.one_line(str(r.get("shown")))}; {files.one_line(str(r.get("takes")))}'
            for r in rows
        ]
        out.append(
            'vst3 setup --param NAME=VALUE sets one: a listed parameter by one of its values as text, another by a number in its range, in the units it shows.'
        )
        print(files.joined(out))
        return
    from musiclib import pluginbank, vst3
    from musiclib.audio import load_config

    p = load_project(args.project)
    cfg = pluginbank.view(load_config(args.config), pluginbank.named(p))
    folder = args.project.resolve().parent
    t = next((x for x in p['tracks'] if x['id'] == args.part), None)
    if args.slot is not None:  # an effect slot of the part's chain
        slots = (t or {}).get('mix', {}).get('vst3_fx') or []
        if t is None or not 1 <= args.slot <= len(slots):
            raise ValueError(
                f'--part {args.part} --slot {args.slot}: the part has no such slot in its mix.vst3_fx (it has {len(slots)}, counted from 1)'
            )
        if slots[args.slot - 1].get('plugin') != args.name:  # the slot's own plugin named (it named the one given)
            raise ValueError(
                f"--part {args.part} --slot {args.slot}: that slot of the part's mix.vst3_fx holds {slots[args.slot - 1].get('plugin')!r}, not {args.name!r} (counted from 1)"
            )
        spec = slots[args.slot - 1]
    elif t is None or t.get('engine') != 'vst3' or t['vst3'].get('plugin') != args.name:
        raise ValueError(
            f'--part {args.part}: a part of engine vst3 whose plugin is {args.name!r} (an effect: give --slot)'
        )
    else:
        spec = t['vst3']
    params = {}
    for given in args.param:
        k, eq, v = given.partition('=')
        if not eq or not k:
            raise ValueError(f'--param {given!r}: NAME=VALUE')
        try:
            params[k] = float(v)
        except ValueError:
            params[k] = {'true': True, 'false': False}.get(v.lower(), v)
    if args.window and (args.preset or params):
        raise ValueError('--window, or --preset and --param: one way to set the sound')
    if args.output:
        files.fresh(args.output, 'a new project file is written to a new path (choose another --output)')
        # the copy carries every other state the project names: each is checked before the plugin runs, so a missing one
        # stops the command with nothing written (a new state was published, then the copy failed)
        for sha in vst3.states_of(p, skip=(args.part, args.slot)):  # every reference but the one being set
            vst3.check_state(folder, sha, f'state {sha[:12]} (another part or slot of the project)')
    state_in = None
    if spec.get('state') and not args.preset:
        # the sound starts from the part's own state; with --preset it is replaced whole, and the old state is not needed
        # (setting it again with a preset failed on the missing old state)
        try:
            state_in = vst3.check_state(folder, spec['state'], f'{args.part} state')
        except ValueError as e:
            raise ValueError(
                f'{e}; restore that file from where the project came from, or set the sound '
                f'anew with --preset (which needs no old state), or remove the state from a copy of '
                f'the score and set it there with --param'
            ) from None
    planned = None
    if args.output:  # the copy's clip files, checked before the plugin runs: one that cannot be carried stops it here
        from musiclib import clips

        planned = clips.copy_plan(p, folder, args.output.resolve().parent)
    sha, checked, chosen = vst3.setup(
        cfg,
        args.name,
        folder,
        state_in,
        folder / vst3.STATES,
        args.preset,
        params,
        args.window,
        'effect' if args.slot else 'instrument',
    )
    if args.slot is None:
        line = f"vst3={{'plugin': {args.name!r}, 'state': {sha!r}, 'sound': {args.sound!r}}}"
    else:  # the whole chain as the builder takes it, this slot set (mix['vst3_fx'][0] had to be translated by hand)
        chain = [dict(x) for x in t['mix']['vst3_fx']]
        chain[args.slot - 1] = {**chain[args.slot - 1], 'plugin': args.name, 'state': sha, 'sound': args.sound}
        line = f"mix={{'vst3_fx': {chain!r}}} (beside the part's other mix fields; slot {args.slot} of {len(chain)})"
    out = [
        f'Saved the state {sha[:12]} as {folder / vst3.STATES / (sha + ".state")}.',
        f'In compose.py, the part {args.part} takes: {line}',
    ]
    if chosen:  # each value as the plugin shows it: a number on a grid of steps took the nearest one
        out.append(
            'Set: ' + '; '.join(f'{files.one_line(str(k))} = {files.one_line(str(v))}' for k, v in chosen.items())
        )
    # Surge XT shows a host its defaults after a restore, while the restored state plays the change (2026-12-07)
    if checked == 'state':
        out.append(
            'The plugin shows no restored value to the host, so the values were checked as part of the saved state: they '
            'changed it, and it restores unchanged. vst3 check measures the part as it plays.'
        )
    elif checked == 'held':  # the same values set again (the message said they changed the state)
        out.append(
            'The plugin shows no restored value to the host, so the values were checked as part of the saved state: it '
            'held them already (each moved away changes it, and set again returns it to the same bytes), so it is saved '
            'unchanged. vst3 check measures the part as it plays.'
        )
    if args.output:
        revised = copy.deepcopy(p)
        part = next(x for x in revised['tracks'] if x['id'] == args.part)
        if args.slot is None:
            part['vst3'] = {**part['vst3'], 'state': sha, 'sound': args.sound}
        else:
            part['mix']['vst3_fx'][args.slot - 1] = {
                **part['mix']['vst3_fx'][args.slot - 1],
                'state': sha,
                'sound': args.sound,
            }
        validate(revised)
        vst3.copy_states(revised, folder, args.output.resolve().parent)  # the copy carries its states
        clips.copy_files(revised, folder, args.output.resolve().parent, planned)  # and its clips' files
        save_json(args.output, revised, new=True)
        out.append(f'Wrote {args.output} with the part set.')
    print(files.joined(out))
    return


def cmd_install(args):
    from musiclib import trusted  # the trusted list, on the user's word

    print(
        trusted.install(args.item, args.runtime, args.config, args.output, args.yes, args.archive_cache, args.offline)
    )
    return


def cmd_add_sfz_or_tool(args):
    # a new configuration, the one given read by its name and never changed
    import re

    files.fresh(args.output, 'a new configuration is written to a new path (choose another --output)')
    from musiclib.audio import absolute_paths

    base = files.read_json(os.path.abspath(args.config))
    if not isinstance(base, dict):
        raise ValueError(f'{args.config}: a configuration is a JSON object')
    base = absolute_paths(base, args.config.resolve().parent, args.config)
    if args.command == 'add-sfz':
        if not re.fullmatch(r'[a-z][a-z0-9_]{0,47}', args.name):
            raise ValueError('--name: lower-case letters, digits and underscores, starting with a letter')
        table = base.setdefault('sfz_instruments', {})
        if args.name in table and not args.replace:
            raise ValueError(
                f'an SFZ instrument {args.name!r} is configured already: choose another name, or pass --replace to register it again as its files are now'
            )
        if args.replace and args.name not in table:
            raise ValueError(f'--replace: no SFZ instrument {args.name!r} is configured to register again')
        from musiclib import sfizz

        # (--replace: the rest of the configuration as it was)
        table[args.name] = sfizz.register(args.root, args.main, args.license, args.source)
        save_json(args.output, base, new=True)
        entry = table[args.name]
        print(
            f'Saved {args.output}: {args.name}, {len(entry["texts"])} SFZ files and {len(entry["samples"])} samples recorded'
            + (f'; keys {entry["keys"][0]}-{entry["keys"][1]}' if entry.get('keys') else '')
            + (
                '; it uses opcodes that choose which region plays, which this reading ignores: review asks no range question of its parts'
                if sfizz.has_control(entry)
                else ''
            )
        )
        if not isinstance(base.get('sfizz'), dict):  # registered all the same: the player can come after
            print(
                f'Nothing plays it yet: {sfizz.NO_PLAYER}. Without sfizz, soundbank.py sfz builds a SoundFont of it '
                '(references/soundbank-building.md).'
            )
        return
    path = args.path.absolute()
    if not files.regular_file(path):
        raise ValueError(f'--path {path}: the program file itself (not a link or a folder)')
    base['sfizz'] = {
        'path': str(path),
        'sha256': file_hash(path),
        'version': args.version,
        'license': args.license,
        'source': args.source or 'User-configured local file; hash is integrity, not provenance',
    }
    save_json(args.output, base, new=True)
    print(f'Saved {args.output}: sfizz at {path} (nothing run)')
    return


def cmd_run(args):
    from musiclib import coderun  # a code plugin's command, on the user's opt-in

    print(coderun.run(args.plugin, args.plugin_command, args.rest, None))
    return


def cmd_plugin(args):
    import http.client
    import tarfile
    import zipfile

    from musiclib import pluginstall  # what fetches, publishes, enables and removes

    if args.action == 'measure':  # a plugin's own Surge XT patches, measured as the catalog's were
        from musiclib import patchmeasure
        from musiclib.audio import load_config

        print(files.joined(patchmeasure.measure_folder(args.folder, load_config(args.config))))
        return
    try:
        print(plugin_fetch(args) if args.action == 'fetch' else pluginstall.run(args))
    except (http.client.HTTPException, zipfile.BadZipFile, tarfile.TarError) as e:
        # (none of them an OSError or a ValueError, which end in one line)
        raise ValueError(f'the download broke off, or is not the archive it should be ({e!r}): try again') from e
    return


def plugin_fetch(args, opener=None):
    """`plugin fetch`: a plugin's bank recipe shown, nothing fetched; with --yes, the bank fetched from its recipe through
    fetch_soundbanks' code (a script: no module of musiclib may import it), built or registered, and a new configuration
    written recording it (`plugin_banks`).  `opener` stands in a transport for a check."""
    from musiclib import audio, pluginbank, plugins
    from musiclib.model import save_json

    import urllib.parse

    files.fresh(args.output, 'a new configuration is written to a new path (choose another --output)')
    raw = plugins.read_config(args.config)
    cfg = audio.absolute_paths(raw, Path(args.config).resolve().parent, args.config)
    snap = plugins.registry(cfg)
    name = f'{args.name}:{args.bank}'
    recipe = snap.bank(name)
    held = snap.plugins[args.name]
    src = recipe['source']
    host = urllib.parse.urlsplit(src['url']).hostname
    lines = [
        f'Bank {name} of {held.key}: {files.one_line(recipe["title"])} by {files.one_line(recipe["author"])}',
        f'  licence: {files.one_line(recipe["license"])} ({files.one_line(recipe["license_url"])})',
        f'  credit its author asks for: {files.one_line(recipe["credit"])}',
        f'  source: {files.one_line(src["url"])} (host {host}, which may redirect to other hosts over HTTPS, each named as it is)',
        f'  {src["size"]:,} bytes, SHA-256 {src["sha256"]}, {src["format"]}',
        f'  plays as: {"a SoundFont built here from its SFZ (FluidSynth)" if recipe["plays"] == "soundfont" else "an SFZ instrument (sfizz, where the configuration names it)"}',
    ]
    if name in pluginbank.section(cfg):
        try:  # --yes is refused only where the bank recorded is the enabled version's, whole: any other is fetched again
            pluginbank.check(name, pluginbank.section(cfg)[name], snap)
        except ValueError as e:
            why = files.one_line(getattr(e, 'why', str(e)))  # without the command that fetches it, which this one is
            lines.append(
                f'  the bank this configuration records is not usable ({why}): '
                + ('fetched again' if args.yes else '--yes fetches it again')
                + ', its earlier files kept'
            )
        else:
            here = f'{name} is fetched in this configuration already ({pluginbank.section(cfg)[name]["path"]})'
            if args.yes:
                raise ValueError(here)
            return files.joined(lines + [f'{here}: nothing is left to fetch.'])
    if not args.yes:
        return files.joined(
            lines + ["Nothing is fetched: on the user's word, the same command with --yes downloads and installs it."]
        )
    import fetch_soundbanks
    import soundbank

    home = Path(args.into).absolute() if args.into else pluginbank.home()
    ffmpeg = cfg.get('ffmpeg', {}).get('path') if isinstance(cfg.get('ffmpeg'), dict) else None
    record, receipt = fetch_soundbanks.fetch_plugin_bank(name, recipe, held.key, home, ffmpeg, opener)
    new = json.loads(json.dumps(cfg))
    new.setdefault('plugin_banks', {})[name] = record
    save_json(args.output, new, new=True)
    built = record['plays'] == 'soundfont'
    return files.joined(
        lines
        + [f'  redirected to: {", ".join(receipt["redirects"])}'] * bool(receipt['redirects'])
        + [
            f'{name} fetched and checked: {record["path"]}. Wrote {args.output}.',
            *(
                f'  {line}' for line in (soundbank.sfz_lines(receipt) if built else ())
            ),  # what the SoundFont does not hold
            f'A part plays it as "soundfont": "{name}"'
            if built
            else f'A part plays it as "sfizz": {{"instrument": "{name}"}}',
            f'The credit its author asks for goes with music published with it: {record["receipt"]} holds it, with the licence.',
        ]
    )


def cmd_configure(args):
    if files.occupied(args.output):
        raise ValueError('Choose a new configuration path')
    from musiclib import sf2
    from musiclib.bankcheck import refuse_unsafe

    # as add-soundfont: a bank whose tables do not hold together, or that FluidSynth is not safe with, is refused
    # before it is configured
    sf2.read(args.soundfont)
    cfg = {
        key: {
            'path': str(getattr(args, key).resolve()),
            'sha256': file_hash(getattr(args, key)),
            'license': 'User-supplied; retain upstream notices',
            'source': 'User-configured local file; hash is integrity, not provenance or antivirus certification',
        }
        for key in ('fluidsynth', 'ffmpeg', 'soundfont')
    }
    refuse_unsafe(args.soundfont, cfg['fluidsynth'])
    save_json(args.output, cfg, new=True)
    print('Saved configuration; inspect source/license before redistribution')
    return


def cmd_add_soundfont(args):
    import re

    if files.occupied(args.output):
        raise ValueError('Choose a new configuration path')
    if args.name == 'default' or not re.fullmatch(r'[a-z][a-z0-9_]{0,47}', args.name):
        raise ValueError('Name must be lower-case letters/digits/underscores and not "default"')
    from musiclib.audio import absolute_paths

    base = files.read_json(os.path.abspath(args.config))  # by the name given, never through a link
    if not isinstance(base, dict):
        raise ValueError(f'{args.config}: a configuration is a JSON object')
    base = absolute_paths(base, args.config.resolve().parent, args.config)
    fonts = base.setdefault('soundfonts', {})
    if args.name in fonts:
        raise ValueError('SoundFont name already configured')
    from musiclib import sf2
    from musiclib.bankcheck import refuse_unsafe

    bank = sf2.read(args.path)
    refuse_unsafe(args.path, base.get('fluidsynth'))
    fonts[args.name] = {
        'path': str(args.path.resolve()),
        'sha256': file_hash(args.path),
        'license': args.license,
        'source': args.source,
        'version': args.version,
        'presets': [[p['bank'], p['program'], p['name']] for p in bank['presets']],
    }
    save_json(args.output, base, new=True)
    print('Saved', args.output, 'with', len(bank['presets']), 'presets in', args.name)
    return


def version_line(program, output):
    """The line of a program's `--version` output that names it and its version, else the first that names it, else its
    first: a warning can come first, another's (in a sandbox without sockets FluidSynth printed `socket(): Operation not
    permitted` before its version) or its own (`fluidsynth: warning: ...`)."""
    lines = output.splitlines()
    named = [x for x in lines if program in x.lower()]
    return next((x for x in named if 'version' in x.lower()), named[0] if named else lines[0] if lines else '')


def doctor_plugin_lines(c):
    """doctor's line for every installed plugin, enabled or not, and for one enabled but not installed: its state, its
    first problem, what its manifest leaves out as optional (as plugin list says it), the packages its enabled code asks
    for and this Python lacks, and, where its commands may run (one entry's problem leaves them), each that names a step
    of SKILL.md's workflow (the agent offers it at that step, and runs `doctor`, not `plugin list`, before the first).
    A damaged plugin fails only the commands of a project that uses it, not doctor."""
    from musiclib import coderun, plugins

    try:
        installed, enabled = plugins.plugin_section(c)
    except ValueError as e:
        return [f'Plugins: {files.one_line(str(e))}']
    snap = plugins.registry(c) if enabled else None
    lines = []
    for key in sorted({*installed, *enabled.values()}):
        name = key.partition('@')[0]
        on = enabled.get(name) == key
        found = snap.plugins.get(name) if on and snap else None
        problems = (found.problems + found.entry_problems) if found else []
        left = found.left_out if found else doctor_left_out(installed[key])
        words = ['Plugin', files.one_line(key), '| enabled' if on else '| installed, not enabled']
        if problems:
            words += [
                '| problem:',
                files.one_line(f'{problems[0][0]}: {problems[0][1]}')
                + (f' (and {len(problems) - 1} more: studio.py plugin list)' if len(problems) > 1 else ''),
            ]
        if left:
            words += ['|', plugins.left_out_line(left)]
        if found and not found.problems and found.code_uses:
            lacks = coderun.dependency_problems(found.manifest.get('python_needs'))
            if lacks:  # (as run and a render refuse it)
                words += ['| its code cannot run:', files.one_line('; '.join(lacks))]
            elif 'commands' in found.code_uses:
                helps = found.manifest['provides'].get('commands', {}).items()
                words += [f'| step {spec["step"]}: run {name} {command}' for command, spec in helps if 'step' in spec]
        lines.append(' '.join(words))
    from musiclib import pluginbank  # each bank fetched for a plugin, verified, or named with why it cannot be used

    try:
        if pluginbank.section(c):
            lines += pluginbank.listing(c, snap if snap is not None else plugins.registry(c))
    except ValueError as e:
        lines.append(f'Plugin banks: {files.one_line(str(e))}')
    return lines


def doctor_left_out(entry):
    """What an installed plugin's manifest leaves out as optional, as plugin list says it of one not enabled: nothing
    where the manifest is not the installed one or does not check (its problems are the enabled registry's to say)."""
    from musiclib import plugins

    try:
        m, sha = plugins.read_manifest(entry['folder'])
    except (OSError, ValueError):
        return []
    if sha != entry['manifest_sha256'] or plugins.check_manifest(m):
        return []
    return plugins.manifest_view(m)[1]


def cmd_doctor(args):
    from musiclib.audio import load_config, run
    import numpy, tempfile

    c = load_config(args.config, all_banks=args.banks)
    from musiclib.bankcheck import refuse_unsafe

    for entry in [c['soundfont'], *c.get('soundfonts', {}).values()]:
        refuse_unsafe(entry['path'], c['fluidsynth'])
    print('Python', sys.version.split()[0], 'NumPy', numpy.__version__)
    # The version checks log into a temporary folder of their own: doctor writes nothing beside the configuration.
    with tempfile.TemporaryDirectory(prefix='doctor-') as logs:
        for key in ('fluidsynth', 'ffmpeg'):
            output = run([c[key]['path'], '--version' if key == 'fluidsynth' else '-version'], logs, key)
            print(files.one_line(version_line(key, output)))
    from musiclib.loop import has_vorbis

    print(
        'Ogg Vorbis for game loops:',
        'yes' if has_vorbis(c) else 'no, this FFmpeg has no libvorbis encoder (references/setup.md)',
    )
    for name, entry in [('default', c['soundfont'])] + sorted(c.get('soundfonts', {}).items()):
        # text a configuration holds
        print(
            'SoundFont',
            *(files.one_line(str(x)) for x in (name, '|', entry.get('version', ''), '|', entry.get('license', ''))),
        )
    # Surge XT is optional: without it a synth part plays its patch's built-in fallback, and nothing said so here.
    surge, host = c.get('surge'), c.get('pedalboard')
    from musiclib.surge import installed as surge_installed

    if surge and host and not surge_installed(c):
        # Configured, and the plugin or pedalboard is not where the configuration says: a render plays the
        # fallbacks, and this line gave the version and PASS.
        print(
            'Surge XT: configured, but its plugin or pedalboard is not at the configured path; synth parts written for it play their built-in fallbacks. Run bootstrap.py again (references/setup.md)'
        )
    elif surge and host:
        catalog = surge.get('catalog') or surge.get('patches')
        count = (
            sum(1 for _, _, names in os.walk(catalog) for n in names if n.lower().endswith('.fxp'))
            if catalog and os.path.isdir(catalog)
            else 0
        )
        # text a configuration holds
        print(
            'Surge XT',
            *(
                files.one_line(str(x))
                for x in (
                    surge.get('version', ''),
                    '|',
                    surge.get('license', ''),
                    '|',
                    f'{count} patches' if count else 'no patch folder found',
                    '| host: pedalboard',
                    host.get('version', ''),
                )
            ),
        )
    else:
        print('Surge XT: not set up; synth parts written for it play their built-in fallbacks (references/setup.md)')
    # Surge XT Effects is optional too: without it a part's mix.surge_fx chain is left out, and the render says so.
    from musiclib import surgefx

    try:
        surgefx.locate(c)
        fx = c['surge_fx']
        # text a configuration holds
        print(
            'Surge XT Effects',
            *(
                files.one_line(str(x))
                for x in (
                    fx.get('version', ''),
                    '|',
                    fx.get('license', ''),
                    '|',
                    f'{sum(1 for k in surgefx.table()["types"] if k != "airwindows")} effect types and the Airwindows algorithms',
                    '| host: pedalboard',
                    (host or {}).get('version', ''),
                )
            ),
        )
    except surgefx.Unavailable as e:
        why = files.one_line(str(e))
        print(
            ('' if why.startswith('Surge XT Effects') else 'Surge XT Effects: ')
            + why
            + '; parts with mix.surge_fx play without their chains (references/setup.md)'
        )
    # the VST3 plugins the configuration names (add-vst3, install), each binary checked by its hash as a render
    # checks it; nothing is loaded (doctor had been silent about them).  A problem fails
    # only the parts that use the plugin, not doctor.
    from musiclib import vst3

    table = c.get('vst3') if isinstance(c.get('vst3'), dict) else {}
    for name in sorted(table):
        e = table[name] if isinstance(table[name], dict) else {}
        try:
            vst3.locate(c, name)
            # text a configuration holds
            print(
                'VST3 plugin',
                *(
                    files.one_line(str(x))
                    for x in (name, '|', e.get('license', ''), '|', 'its binary matches its configured SHA-256')
                ),
            )
        except ValueError as err:
            why = files.one_line(str(err))
            print(
                (why if why.startswith('VST3 plugin') else f'VST3 plugin {files.one_line(str(name))}: {why}')
                + '; the parts and slots that name it cannot render'
            )
    # engine sfizz's player, checked by its hash as a render checks it, and the SFZ instruments registered for it (a
    # configuration that registered one and names no player passed without a word).  As above, no failure of doctor's.
    from musiclib import sfizz

    named = c.get('sfz_instruments') if isinstance(c.get('sfz_instruments'), dict) else {}
    if named or c.get('sfizz'):
        try:
            sfizz.program(c)
            e = c['sfizz']  # text a configuration holds; its version and licence may be left out
            said = [e.get('version'), e.get('license'), 'its binary matches its configured SHA-256']
        except ValueError as err:
            said = [f'cannot play: {err}']
        said = [files.one_line(str(x)) for x in said if x]
        print(' | '.join(['sfizz', *said, f'SFZ instruments registered: {len(named)}']))
    try:
        from PIL import __version__ as pillow
        import re

        major = re.match(r'(\d+)\.(\d+)', pillow)  # a sized default font (roll.py) came in 10.1
        print(
            'Pillow',
            pillow,
            '(still and video)'
            if major and (int(major[1]), int(major[2])) >= (10, 1)
            else '(still and video need 10.1 or newer: python -m pip install --upgrade pillow)',
        )
    except ImportError:
        print('Pillow: not installed; only still and video need it (python -m pip install pillow)')
    for line in doctor_plugin_lines(c):
        print(line)
    unread = 0 if args.banks else len(c.get('soundfonts', {}))
    print(
        'PASS: paths and pinned checksums verified'
        + (
            f'; the banks beside the default ({unread}) are there, not read whole: a render does that for each '
            'it plays, doctor --banks for all'
            if unread
            else ''
        )
        + '; no malware scan implied'
    )
    return


def cmd_words(args):
    from musiclib import association

    if not args.folder.is_dir():
        raise ValueError(f'{args.folder}: the project folder (it holds the draw; make it first)')
    record, made = association.keep(str(args.folder), seed=args.seed, own=args.own, none=args.none)
    print(
        json.dumps(record, ensure_ascii=True)
        if args.json
        else association.describe(record, made, str(args.folder / 'association.json'))
    )
    return


def cmd_clean(args):
    from musiclib.clean import clean, describe

    r = clean(args.folder, args.keep, remove=args.remove)
    print(json.dumps(r, ensure_ascii=True) if args.json else describe(r))
    return


def cmd_inspect_midi(args):
    if args.output:
        fresh(args.output, args.file)
    m = midi.read(args.file)
    result = {
        'division': m['division'],
        'tracks': len(m['tracks']),
        'notes': sum(len(t['notes']) for t in m['tracks']),
        'unclosed': sum(t['unclosed'] for t in m['tracks']),
        'stray_offs': sum(t['stray_offs'] for t in m['tracks']),
        'sha256': file_hash(args.file),
    }
    if args.output:
        save_json(args.output, result, new=True)
    print(json.dumps(result))
    return


def parse_spans(given):
    import re

    spans = []
    for x in given:
        m = re.fullmatch(r'([A-Za-z0-9_-]{1,40}):(\d+)-(\d+)', x)
        if not m or int(m.group(2)) < 1 or int(m.group(3)) < int(m.group(2)):
            raise ValueError(f'--span {x}: write NAME:FIRST-LAST with 1 <= FIRST <= LAST')
        spans.append((m.group(1), int(m.group(2)), int(m.group(3))))
    return spans


def reference_of(spec):
    # A round's folder stands for its render; ~/ is the user's home, as for every path option
    from musiclib.revision import render_folder
    from musiclib.homepath import at_home

    spec = str(at_home(spec)) if spec and str(spec).startswith('~') else spec
    return str(render_folder(spec)) if spec and Path(spec).is_dir() else spec


def cmd_round(args):
    from musiclib.revision import revision_round

    if args.jobs is not None and args.jobs < 1:
        raise ValueError('--jobs is 1 or more')
    show = (lambda text: None) if args.json else (lambda text: print(text, end='\n\n', flush=True))
    r = revision_round(
        args.project,
        args.output,
        args.config,
        args.previous,
        args.cache,
        parse_spans(args.span),
        reference_of(args.reference),
        args.jobs,
        show,
        args.clip,
        args.profiles,
    )
    if args.json:
        print(json.dumps(r, ensure_ascii=True))
    return


def cmd_analyze(args):
    from musiclib.revision import render_folder

    from musiclib.analysis import analyze, load_reference
    from musiclib.audio import load_config

    given = args.render
    args.render = render_folder(args.render)
    spans = parse_spans(args.span)
    out = args.output or args.render / 'analysis.json'
    if files.occupied(out) and not args.output:
        raise ValueError(
            f'{out} exists'
            + (' (the round measured its render already)' if args.render != given else '')
            + '; outputs never overwrite, so to measure again (other --span or --reference) choose a path with --output'
        )
    fresh(out)
    reference = (
        load_reference(reference_of(args.reference), load_config(args.config) if args.config else None)
        if args.reference
        else None
    )
    # The render is held while it is read and the report written into it: clean leaves it alone meanwhile, and
    # a render still at work there is refused.
    with files.working(args.render):
        r = analyze(args.render, spans, reference)
        save_json(out, r, new=True)
        files.register_output(out)  # inside a render or round folder, it goes with that folder in clean
    print(json.dumps(r, ensure_ascii=True) if args.json else summary.analysis(r, out, args.render))
    return


def cmd_compare(args):
    from musiclib.revision import render_folder

    from musiclib.compare import compare, clip
    from musiclib.audio import load_config

    if args.clip and not args.config:
        raise ValueError('--clip needs --config: FFmpeg measures and encodes the clip')
    # A round's folder stands for its render, and names the default report: compare_<round>.json. A round wrote
    # that file for its previous round already, so a second comparison of the two needs --output.
    named = args.before.resolve().name if (args.before / 'round.json').is_file() else None
    args.before, args.after = render_folder(args.before), render_folder(args.after)
    out = args.output or args.after / f'compare_{named or args.before.resolve().name}.json'
    if files.occupied(out) and not args.output:
        raise ValueError(f'{out} exists (a round compares with its previous round); choose a path with --output')
    fresh(out)
    if args.clip:
        fresh(args.clip)
    if args.differences:
        fresh(args.differences)
    # Both renders are held while they are read and the report written into one: clean leaves them alone
    # meanwhile, and a render still at work is refused (files.working).
    import contextlib

    with contextlib.ExitStack() as held:
        held.enter_context(files.working(args.before))
        if args.after.resolve() != args.before.resolve():
            held.enter_context(files.working(args.after))
        r = compare(args.before, args.after, args.differences)
        if args.clip:
            # The clip is optional: if it cannot be made, the report still is, and says why.
            try:
                r['clip'] = clip(load_config(args.config), r, args.clip)
            except (ValueError, OSError, RuntimeError) as e:
                r['clip'] = {'error': str(e)}
        from musiclib.compare import portable

        # The report as saved, its folders relative to it, is also what --json prints: shared or redirected, it
        # carries no local folders either.
        shared = portable(r, out.parent)
        save_json(out, shared, new=True)
        # Written inside a render or round folder, each goes with that folder in clean.
        for written in [out] + (
            [Path(r['clip']['file'])] if isinstance(r.get('clip'), dict) and r['clip'].get('file') else []
        ):
            files.register_output(written)
        if args.differences:
            for f in files.tree(args.differences):
                files.register_output(f)
    print(json.dumps(shared, ensure_ascii=True) if args.json else summary.compare(r, out))
    return


def cmd_start(args):
    from musiclib.starter import start

    print(
        start(
            args.folder,
            args.title,
            args.section,
            args.part,
            args.tempo,
            args.meter,
            args.config,
            args.style,
            args.lineup,
        )
    )
    return


def cmd_instruments(args):
    from musiclib import instruments

    if args.characters:
        from musiclib import characters

        rows = characters.listing(args.config)
        print(json.dumps(rows, ensure_ascii=True, indent=1) if args.json else characters.listing_summary(rows))
        return
    if not args.words:
        raise ValueError('studio.py instruments: give words of a preset name, family or bank (or --characters)')
    found = instruments.search(args.config, args.words)
    print(json.dumps(found, ensure_ascii=True, indent=1) if args.json else instruments.summary(found))
    return


def cmd_still_or_video(args):
    from musiclib import roll

    w, x, h = args.size.partition('x')
    if not (x and w.isdigit() and h.isdigit()):
        raise ValueError(f'--size {args.size!r}: WIDTHxHEIGHT in pixels, e.g. 1280x720')
    if args.command == 'still':
        print(roll.still(args.render, args.at, args.output, int(w), int(h)))
        return
    print(roll.video(args.render, args.output, args.config, args.mp4, args.size_mb, args.fps, int(w), int(h)))
    return


def cmd_vocabulary(args):
    import vocabulary  # the scripts folder, as studio.py runs it: read-only, outside the synthesis closure

    found = vocabulary.shortlist(args.style, args.function, args.kind, args.seed, args.limit)
    print(json.dumps(found, ensure_ascii=True, indent=1) if args.json else vocabulary.summary(found))
    return


def cmd_effects(args):
    from musiclib import effectscatalog  # the processing catalog, outside the synthesis closure

    found = (
        effectscatalog.describe(args.describe)
        if args.describe
        else effectscatalog.search(
            args.role, args.style, args.character.split(','), args.kind, args.seed, args.limit, args.all
        )
    )
    names = []
    if not args.describe:
        # the VST3 plugins a configuration names are no tools of the catalog; one that is an effect plays in a part's
        # mix.vst3_fx (there had been no word of them where a part's processing is chosen).  Read
        # from the configuration the command's plugins come from; nothing is loaded, and a file that cannot be read says nothing.
        from musiclib import plugins

        try:
            path = plugins.registry_config(args.config)
            cfg = files.read_json(os.path.abspath(path)) if path is not None else None
        except (OSError, ValueError):
            cfg = None
        table = cfg.get('vst3') if isinstance(cfg, dict) else None
        names = sorted(n for n, e in table.items() if isinstance(e, dict)) if isinstance(table, dict) else []
        if names and isinstance(found, dict):
            found['vst3_plugins'] = names
    if args.json:
        print(json.dumps(found, ensure_ascii=True, indent=1))
        return
    text = effectscatalog.summary(found)
    if names:
        text += (
            f'\nBeyond the catalog: the configuration names the VST3 plugin{"s" if len(names) > 1 else ""} {", ".join(files.one_line(n) for n in names)}. '
            "One that is an effect plays in a part's mix.vst3_fx (one to eight in a chain; their kinds are not read), its sound set by "
            'studio.py vst3 setup <name> --project <song.json> --part <id> --slot <n> (setup.md).'
        )
    print(text)
    return


def cmd_sounds(args):
    from musiclib.sounds import describe
    from musiclib.shortlist import search  # sounds.search with --without, outside the synthesis closure

    def span(text, what, examples):
        if text is None:
            return None
        lo, sep, hi = text.partition('-')
        try:
            if not sep or (not lo and not hi):
                raise ValueError
            got = (float(lo) if lo else None, float(hi) if hi else None)
            # An end is a plain number of Hz or seconds: finite and not under zero (nan-900, 0-inf and --1 were taken).
            if any(v is not None and not (math.isfinite(v) and v >= 0) for v in got):
                raise ValueError
        except ValueError:
            raise ValueError(f'{what} is a range LOW-HIGH with either end open ({examples}), not {text!r}') from None
        if got[0] is not None and got[1] is not None and got[0] > got[1]:
            raise ValueError(f'{what}: the lowest is over the highest in {text!r}')
        return got

    own = plugin_patches(args) if getattr(args, 'config', None) else None
    if args.id and own is not None and args.id in own:
        print(json.dumps({'id': args.id, **own[args.id]}, ensure_ascii=True, indent=1))
        return
    words = [w for w in args.character.split(',') if w.strip()]
    centroid = span(args.centroid, '--centroid', 'Hz: 600-900, 1500-, -400')
    attack = span(args.attack, '--attack', 'seconds: 0.1-0.3, 0.05-, -0.03')
    without = [w for w in args.without.split(',') if w.strip()]
    found = (
        describe(args.id)
        if args.id
        else search(
            args.role, words, args.name, args.source, args.limit, args.all, args.seed, centroid, attack, without, own
        )
    )
    print(json.dumps(found, ensure_ascii=True, indent=1) if args.json or args.id else summary.sounds(found))
    return


def plugin_patches(args):
    """{<plugin>:<id>: row} of the Surge XT patches the configuration's enabled plugins give, measured (sounds lists
    them among the catalog's; the catalog, inside the synthesis closure, is read as before)."""
    from musiclib import plugins

    snap = plugins.snapshot_for(args.config)
    return (
        {k: {f: v for f, v in r.items() if f not in ('folder', 'file')} for k, r in snap._surge.items()} if snap else {}
    )


def load_command_project(args):
    """The project a command of `PROJECT_COMMANDS` runs on, read before it runs."""
    try:
        p = load_project(args.project)
    except ValueError as e:
        # validate prints one JSON document where a plugin reference cannot be used, then fails as before
        from musiclib import plugins

        if args.command == 'validate' and isinstance(e, plugins.PluginProblem):
            # ASCII escapes: one line
            doc = json.dumps(
                {'valid': False, 'plugin_problem': e.data, 'error': files.one_line(str(e))}, ensure_ascii=True
            )
            print(doc)
        raise
    return p


def cmd_validate(args, p):
    from musiclib import clips

    doc = validate(p)
    clips.check_files(p, args.project.resolve().parent)  # a clips part's files, beside the project
    if args.config:
        # with a configuration, the SFZ instruments and VST3 plugins the parts name, by name (nothing read or loaded):
        # one it lacks is a warning, as render would refuse it
        from musiclib import sfizz, vst3
        from musiclib.audio import absolute_paths

        cfg = files.read_json(os.path.abspath(args.config))
        if not isinstance(cfg, dict):
            raise ValueError(f'{args.config}: a configuration is a JSON object')
        cfg = absolute_paths(cfg, args.config.resolve().parent, args.config)
        from musiclib import pluginbank

        try:  # a plugin's SFZ bank is named as a registered instrument is; one not fetched is said as a warning
            cfg = pluginbank.view(cfg, pluginbank.named(p))
        except ValueError as e:
            doc['warnings'] = list(doc.get('warnings') or []) + [str(e)]
        doc['warnings'] = list(doc.get('warnings') or []) + [
            m
            for t in p['tracks']
            for m in ([sfizz.part_problem(cfg, t)] if t['engine'] == 'sfizz' else []) + vst3.part_problems(cfg, t)
            if m
        ]
    # one JSON document, with --json too
    print(json.dumps(doc))
    return


def cmd_profile(args, p):
    from musiclib import clips
    from musiclib.profile import profile

    # a clips part's lengths, from its files beside the project, on the clock its render plays
    with clips.reading(Path(args.project).resolve().parent, score=p):
        r = profile(p)
    if not args.output:
        print(json.dumps(r, ensure_ascii=True, indent=1))
        return
    fresh(args.output)
    save_json(args.output, r, new=True)
    brief = {
        k: {
            f: v[f]
            for f in ('audio', 'clips', 'notes_per_bar', 'register', 'rhythm_repeat_pct', 'offbeat_onsets_pct')
            if f in v
        }
        | (
            {'top_line': {f: v['top_line'][f] for f in ('mean_abs_interval', 'leaps_pct', 'recurring_cells_pct')}}
            if v.get('top_line')
            else {}
        )
        for k, v in r['parts'].items()
    }
    print(
        json.dumps(
            {
                'output': str(args.output),
                'seconds': r['seconds'],
                'notes_per_bar': r['notes_per_bar'],
                'parts': brief,
                'sections': [
                    {
                        'section': s['section'],
                        'notes_per_bar': round(s['notes'] / s['bars'], 2),
                        **{k: s[k] for k in ('audio_parts', 'audio_unsure') if k in s},
                        'onsets_per_second': s['onsets_per_second'],
                        'melody_median': s['melody_median'],
                        **{
                            f: (s['melody'] or {}).get(f)
                            for f in ('phrases', 'longest_without_breath_beats', 'bars_restated')
                        },
                    }
                    for s in r['sections']
                ],
            },
            ensure_ascii=True,
        )
    )
    return


def cmd_review(args, p):
    from musiclib.review import review_written
    from musiclib.audio import load_config

    from musiclib import pluginbank  # a plugin's bank the project names, verified and added

    cfg = pluginbank.view(load_config(args.config), pluginbank.named(p)) if args.config else None
    if cfg is not None and args.profiles:
        cfg = {**cfg, 'vst3_profiles': str(args.profiles)}  # vst3 check's profiles where it put them
    fresh(args.output)
    try:  # the folder claimed before anything runs in it (a plugin's questions): a second review into it is refused
        Path(args.output).mkdir(parents=True)
    except FileExistsError:
        raise ValueError(f'{args.output} exists; outputs never overwrite, so choose a new path') from None
    from musiclib import clips

    # a clips part's lengths, from its files beside the project, on the clock its render plays
    with clips.reading(Path(args.project).resolve().parent, score=p):
        # a plugin preset read as it plays; the warnings of the project as written
        r = review_written(p, args.output, cfg, validate(p)['warnings'])
    print(json.dumps(r, ensure_ascii=True) if args.json else summary.review(r, args.output))
    return


def cmd_export_midi(args, p):
    if files.occupied(args.output):
        raise ValueError('Output already exists')
    from musiclib import perform

    out = p
    if perform.version(p) == 2 and not perform.prepared(p):
        if args.config:
            from excerpt import fonts_of
            from musiclib.audio import load_config  # its own import: main() binds the name locally

            from musiclib import pluginbank

            cfg = pluginbank.view(load_config(args.config), pluginbank.named(p))
            out = perform.effective(p, fonts_of(p, cfg), cfg)[0]
        else:
            print(
                'the authored performance: performance version 2 plays defaults the render adds; give --config for the MIDI the render plays',
                file=sys.stderr,
            )
    elif perform.prepared(p) and not args.config:
        out = p['performance']['prepared']['authored']  # a prepared passage's written performance
        print(
            'the authored performance of a passage cut from a version-2 piece; give --config for the MIDI its render plays',
            file=sys.stderr,
        )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    from musiclib import clips  # a part that plays audio files holds no notes: left out, and said

    midi.write(out, args.output, [t for t in out['tracks'] if t['engine'] != 'clips'], new=True)
    if clips.leave_out_line(out):
        print(clips.leave_out_line(out), file=sys.stderr)
    print(str(args.output))
    return


def cmd_audition(args, p):
    from musiclib.audition import audition, parse_sound

    bars = args.bars.split('-')
    if len(bars) != 2 or not all(b.isdigit() for b in bars):
        raise ValueError('--bars is FIRST-LAST, for example 21-24')
    if args.jobs is not None and args.jobs < 1:
        raise ValueError('--jobs is 1 or more')
    r = audition(
        args.project,
        args.track,
        [parse_sound(x) for x in args.sounds.split(',') if x.strip()],
        int(bars[0]),
        int(bars[1]),
        args.output,
        args.config,
        args.cache,
        args.solo,
        args.jobs,
    )
    print(json.dumps(r, ensure_ascii=True) if args.json else summary.audition(r, args.output))
    return


def cmd_render(args, p):
    from musiclib.render import render

    if args.jobs is not None and args.jobs < 1:
        raise ValueError('--jobs is 1 or more')
    r = render(
        args.project,
        args.output,
        args.config,
        args.cache,
        args.resume,
        args.jobs,
        args.draft,
        replace_delivery=args.replace_delivery,
    )
    print(json.dumps(r, ensure_ascii=True) if args.json else summary.render(r, args.output))
    return


def cmd_revise(args, p):
    if files.occupied(args.output) or args.output.resolve() == args.project.resolve():
        raise ValueError('Revision must use a fresh output path')
    if args.pitch is None and args.velocity is None and args.duration is None:
        raise ValueError('Specify a change')
    revised = copy.deepcopy(p)
    t = next((t for t in revised['tracks'] if t['id'] == args.track), None)
    if t is None:
        raise ValueError(f'No track {args.track!r}; the tracks are ' + ', '.join(x['id'] for x in revised['tracks']))
    from musiclib import clips

    clips.need_notes(t, 'revise changes one note; change its clips in the script or the project file')
    n = next((n for n in t['notes'] if n['id'] == args.note), None)
    if n is None:
        raise ValueError(
            f'No note {args.note!r} in {args.track}; its first notes are ' + ', '.join(x['id'] for x in t['notes'][:8])
        )
    if args.pitch is not None:
        n['pitch'] = args.pitch
    if args.duration is not None:
        n['duration'] = args.duration
    if args.velocity is not None:
        t['performance']['notes'][n['id']]['velocity'] = args.velocity
    # a passage prepared from a version-2 piece keeps its written score beside the copy it plays: the same edit there,
    # so that score.mid and the written export say it too (a bass at 43 revised to 47 stayed 43)
    prep = (revised.get('performance') or {}).get('prepared')
    if isinstance(prep, dict):
        wt = next((x for x in prep['authored']['tracks'] if x['id'] == args.track), None)
        wn = next((x for x in wt['notes'] if x['id'] == args.note), None) if wt else None
        if wn is None:
            raise ValueError(
                f"{args.track}/{args.note} is not in the passage's written score; cut the passage again from the piece"
            )
        if args.pitch is not None:
            wn['pitch'] = args.pitch
        if args.duration is not None:
            wn['duration'] = args.duration
        if args.velocity is not None:
            wt['performance']['notes'][wn['id']]['velocity'] = args.velocity
    revised.setdefault('revision_history', []).append(
        {
            'parent_sha256': file_hash(args.project),
            'track': args.track,
            'note': args.note,
            'pitch': args.pitch,
            'velocity': args.velocity,
            'duration': args.duration,
        }
    )
    from musiclib import vst3  # the revised copy carries the project's VST3 states, copied before it is written

    validate(revised)
    # and its clips' files, every one checked before anything is written
    planned = clips.copy_plan(revised, args.project.resolve().parent, args.output.resolve().parent)
    vst3.copy_states(revised, args.project.resolve().parent, args.output.resolve().parent)
    clips.copy_files(revised, args.project.resolve().parent, args.output.resolve().parent, planned)
    save_json(args.output, revised, new=True)
    print(str(args.output))
    return


COMMANDS = {  # the commands that run without reading a project, in the order main tested them
    'add-vst3': cmd_add_vst3,
    'vst3': cmd_vst3,
    'install': cmd_install,
    'add-sfz': cmd_add_sfz_or_tool,
    'add-tool': cmd_add_sfz_or_tool,
    'run': cmd_run,
    'plugin': cmd_plugin,
    'configure': cmd_configure,
    'add-soundfont': cmd_add_soundfont,
    'doctor': cmd_doctor,
    'words': cmd_words,
    'clean': cmd_clean,
    'inspect-midi': cmd_inspect_midi,
    'round': cmd_round,
    'analyze': cmd_analyze,
    'compare': cmd_compare,
    'start': cmd_start,
    'instruments': cmd_instruments,
    'still': cmd_still_or_video,
    'video': cmd_still_or_video,
    'vocabulary': cmd_vocabulary,
    'effects': cmd_effects,
    'sounds': cmd_sounds,
}
PROJECT_COMMANDS = {  # the commands that run on the project load_command_project reads
    'validate': cmd_validate,
    'profile': cmd_profile,
    'review': cmd_review,
    'export-midi': cmd_export_midi,
    'audition': cmd_audition,
    'render': cmd_render,
    'revise': cmd_revise,
}


def main(args):
    """Run the command: one of `COMMANDS` as it is, else the project read and one of `PROJECT_COMMANDS` given it."""
    command = COMMANDS.get(args.command)
    if command is not None:
        return command(args)
    p = load_command_project(args)
    command = PROJECT_COMMANDS.get(args.command)
    if command is not None:
        return command(args, p)


if __name__ == '__main__':
    files.escape_unprintable()
    args = build_parser().parse_args()
    code = 0
    home_paths(args)
    config_from_environment(args)
    config_beside(args)
    try:
        snapshot = command_snapshot(args)
        if snapshot is None:
            main(args)
        else:
            from musiclib import plugins

            with plugins.activate(snapshot):
                main(args)
    except KeyError as e:
        print('ERROR: missing field', files.one_line(str(e)), file=sys.stderr)
        code = 2
    except (ValueError, OSError, RuntimeError, TimeoutError) as e:
        # (an error on a path past Windows' limit, where the system's long paths are off, says so)
        # one line, whatever text it carries
        print('ERROR:', files.one_line(str(e) + files.path_limit_hint(e)), file=sys.stderr)
        code = 2
    if getattr(args, 'project', None):
        # Last of all, after what stdout holds, so that a `| tail` keeps it (one run's tail hid a failed script).
        from musiclib.starter import behind_script

        note = behind_script(args.project)
        if note:
            # On stdout after a summary, as the last line a `| tail` keeps, in PowerShell and Git Bash alike; on stderr where stdout holds JSON.
            summarised = args.command in ('review', 'round', 'render', 'audition') and not args.json
            try:
                sys.stdout.flush()
                print(note, file=sys.stdout if summarised else sys.stderr, flush=True)
            except OSError:
                pass
    sys.exit(code)
