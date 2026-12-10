"""Whether a change is prose only, for CI's fast path.  Reads `git diff --name-status --no-renames` lines on stdin, each a
status letter and a path (a rename, where one is still listed, gives both its paths), and prints `docs_only=true` or
`docs_only=false`, the line GitHub Actions reads from $GITHUB_OUTPUT.

Prose is a Markdown file other than the two the code reads at run time (the skill's SKILL.md, whose front matter gives
the version plugins.py checks a plugin against, and references/soundbank-presets.md, which instruments.py parses) and
outside any plugin pack's folder (a folder with a music-skill-plugin.json, which hashes the pack's files, its guides
among them), an image of the README (docs/images/), or a Discussions form (.github/DISCUSSION_TEMPLATE/).  Anything
else, an empty list, or a line it cannot read takes the full path.  test_repository.py keeps RUNTIME_MARKDOWN in step
with the code.

    git diff --name-status --no-renames BASE HEAD | python tests/ci_scope.py >> "$GITHUB_OUTPUT"
"""
import re
import sys
from pathlib import Path

RUNTIME_MARKDOWN = ('skills/music-production/SKILL.md', 'skills/music-production/references/soundbank-presets.md')
PROSE = re.compile(r'(?:[^\0]*\.md|docs/images/[^/]+|\.github/DISCUSSION_TEMPLATE/[^/]+)')


def pack_folders(root='.'):
    """The folders of the plugin packs in the checkout, each as 'path/' (relative to `root`)."""
    base = Path(root)
    return sorted(p.parent.relative_to(base).as_posix() + '/' for p in base.rglob('music-skill-plugin.json'))


def paths(lines):
    """Every path the lines name, both sides of a rename or copy; None where a line cannot be read."""
    out = []
    for line in lines:
        if not line.strip():
            continue
        parts = line.rstrip('\n').split('\t')
        status = parts[0].strip()
        if not status or status[0] not in 'ACDMRTUXB' or len(parts) < 2:
            return None
        out += [p.strip().replace('\\', '/') for p in parts[1:] if p.strip()]
    return out


def docs_only(lines, packs=()):
    found = paths(lines)
    return bool(found) and all(PROSE.fullmatch(p) and p not in RUNTIME_MARKDOWN and not any(p.startswith(k) for k in packs)
                               for p in found)


if __name__ == '__main__':
    print('docs_only=' + ('true' if docs_only(sys.stdin.read().splitlines(), pack_folders()) else 'false'))
