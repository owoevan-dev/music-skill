"""MIT. The render folder as a contract: which files a render guarantees, and the
report saying which it wrote, so that a plugin or any other reader opens only what is there.

Guaranteed where `status` is TECHNICAL_PASS_AUDITION_PENDING or DRAFT_PASS: report.json (master, sections, chain, buses,
mastering), master.wav, preview.mp3, stems/<id>.wav for every receipt, stem_receipts.json and project.json (the authored
project; its `mix` holds the mix settings); master.flac only where `draft` is false; effective.json (the played time of
each written note) only where `outputs` says so (a version-2 render with its performance record).

Where `status` is FAIL two kinds stay apart, as the readers of 0.13 already tell them:
an interrupted render has `failed` ({after_stage, part, error}) and only the files of the stages it completed; a
render that completed and failed a delivery check has no `failed`, its `checks` name the one that failed, and its files
are those of the passing case.  A report without `outputs_contract` (every render before 0.14) is read as before: the
regular files present.  Paths are relative to the render folder, with '/' (a 0.13 receipt on Windows held a backslash;
readers take both).  A resumed render's report names only the files that run wrote: one left as an earlier run of it
left it is false (a resume that stops early leaves the earlier master and stems in the folder)."""

import re
from pathlib import Path

from . import files

CONTRACT = 1
FILES = (
    'report.json',
    'master.wav',
    'preview.mp3',
    'stem_receipts.json',
    'project.json',
    'master.flac',
    'effective.json',
)


def outputs(folder, stems=(), earlier=None):
    """{file: written} for every file the contract names, as `folder` holds them now (report.json, being written, is
    True); `stems`, the receipts' processed stems (or every part's, for a render stopped before its receipts), else the
    folder's stems/*.wav.  `earlier`: what a resumed render kept of the run before it ({posix path: stamp}, files.adopt);
    a file still as that run left it was not written by this one and is false: a resume that stops early leaves the
    earlier run's master and stems in the folder, and they are not this render's."""
    folder = Path(folder)
    earlier = earlier or {}

    def written(name):
        path = folder / Path(*name.split('/'))
        return files.regular_file(path) and not files.unchanged(path, earlier.get(name, (-1, -1)))

    out = {name: written(name) for name in FILES}
    out['report.json'] = True
    names = [str(s).replace('\\', '/') for s in stems]
    if not names and files.real_folder(folder / 'stems'):
        names = sorted(f'stems/{p.name}' for p in (folder / 'stems').glob('*.wav'))
    for name in names:
        out[name] = written(name)
    return out


STEM = re.compile(r'stems/[^/\\:]+\.wav')


def read(folder):
    """What a reader may open in a render folder: {'contract': 1 or None, 'status', 'interrupted', 'failed_checks',
    'files': {name: written}}.  Raises where the folder has no report (a render that stopped before it claimed its
    folder may have none), where its report names a contract version this skill does not read, and where a version-1
    map is not one (names other than the guaranteed files and stems/<id>.wav, or values other than true and false).
    Only a report without `outputs_contract` and `outputs` (every render before 0.14) is read by the files present
    (a future version and a string "false" had been read as files present)."""
    folder = Path(folder)
    report = files.read_json(folder / 'report.json')
    if not isinstance(report, dict):
        raise ValueError(f'{folder}: its report.json is no render report')
    interrupted = isinstance(report.get('failed'), dict)
    checks = report.get('checks') if isinstance(report.get('checks'), dict) else {}
    version = report.get('outputs_contract')
    if 'outputs_contract' not in report and 'outputs' not in report:  # before the contract: the regular files present
        written = outputs(folder)
        written['report.json'] = True
        contract = None
    elif type(version) is int and version == CONTRACT:
        listed = report.get('outputs')
        if (
            not isinstance(listed, dict)
            or not set(FILES) <= set(listed)
            or not all(
                isinstance(k, str) and (k in FILES or STEM.fullmatch(k)) and type(v) is bool for k, v in listed.items()
            )
        ):
            raise ValueError(
                f'{folder}: its report is of outputs_contract 1, and its outputs are not a map of each file it '
                'guarantees (and stems/<id>.wav) to true or false'
            )
        written = dict(listed)
        contract = CONTRACT
    else:
        raise ValueError(
            f'{folder}: its report is of outputs_contract {files.one_line(repr(version))[:40]}, which this skill '
            f'does not read (it reads {CONTRACT})'
        )
    return {
        'contract': contract,
        'status': report.get('status'),
        'interrupted': interrupted,
        'failed_checks': sorted(k for k, ok in checks.items() if not ok),
        'files': written,
    }


def require(folder, names, what):
    """Refuse a render whose report says it did not write one of `names`, as `what` reads it: a reader honours the map
    besides its own checks of the files.  A render before the contract is read as before (its readers'
    own checks: the full checks of 0.14 found a required master refusing a 0.13-shaped folder that had read)."""
    r = read(folder)
    # a render before the contract is read as before: the reader's own checks of its files apply
    if r['contract'] is None:
        return r
    missing = [n for n in names if not r['files'].get(n)]
    if missing:
        raise ValueError(
            f'{what} {folder}: its report says it did not write {", ".join(missing)}'
            if r['contract']
            else f'{what} {folder}: it holds no {", ".join(missing)}'
        )
    return r
