"""Repository tests: packaging, links, privacy, the examples and the skill's own selfcheck.

Run from the repository root: python -m pytest -q tests
Set MUSIC_SKILL_CONFIG to a renderer configuration written by bootstrap.py to include the render checks."""

import ast
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tokenize
import unicodedata
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / 'skills' / 'music-production'
CHECKS, CHECKS_WITH_A_RENDERER = 278, 362  # what selfcheck.py runs without a renderer configuration, and with one
SCRIPTS = SKILL / 'scripts'
BEFORE_AFTER = ROOT / 'examples' / 'before-after'
AGENT_PIECES = {  # folder: the agent's script and its arguments, as the example's README gives them
    'twenty-called-nineteen-answered': ('compose.py', []),
    'while-the-ink-is-still-wet': ('compose.py', []),
    'nettlewing': ('compose.py', []),
    'whale-on-a-pin': ('compose.py', []),
    'homeward-by-squid-light': ('compose.py', []),
    'the-dandelion-strikes-twelve': ('compose.py', []),
}
# its README runs it beside the published project, whose performance it keeps
KEEPS_ITS_PROJECT = {'while-the-ink-is-still-wet'}
# Runs an agent's script with what the configured sound banks gave for the instruments it names (the example's presets.json) in
# their place, so that no bank is needed here.
RUN_SCRIPT = """
import json, os, runpy, sys
sys.path.insert(0, sys.argv[1])
from musiclib import builder
presets = json.load(open('presets.json', encoding='utf-8'))
builder.Song._preset = lambda self, ident, instrument: presets[instrument]
sys.argv = [sys.argv[2], *sys.argv[3:]]
runpy.run_path(sys.argv[0], run_name='__main__')
"""
CONFIG = os.environ.get('MUSIC_SKILL_CONFIG') or None  # empty, as CI's documentation-only path sets it: none


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def frontmatter():
    yaml = pytest.importorskip('yaml')
    text = (SKILL / 'SKILL.md').read_text(encoding='utf-8')
    m = re.match(r'^---\n(.*?)\n---\n', text, re.S)
    assert m, 'SKILL.md starts with a YAML frontmatter'
    # a strict parser, as the agents' skill loaders use: an unquoted value holding ": " does not load
    return text, yaml.safe_load(m.group(1))


def test_skill_frontmatter():
    text, front = frontmatter()
    assert front['name'] == SKILL.name and re.fullmatch(r'[a-z0-9-]{1,64}', front['name'])
    assert 0 < len(front['description']) <= 1024
    assert '<' not in front['description'] and '>' not in front['description']
    assert len(front.get('compatibility', '')) <= 500
    assert all(isinstance(v, str) for v in front['metadata'].values())
    assert len(text.splitlines()) < 500


def test_plugin_manifests_agree():
    _, front = frontmatter()
    claude, codex = load(ROOT / '.claude-plugin' / 'plugin.json'), load(ROOT / '.codex-plugin' / 'plugin.json')
    assert front['metadata']['version'] == claude['version'] == codex['version']
    for path in claude['skills']:
        assert (ROOT / path / 'SKILL.md').is_file()
    for key in ('name', 'version', 'description', 'author', 'homepage', 'repository', 'license', 'keywords'):
        assert codex[key] == claude[key], key
    ui = codex['interface']
    assert len(ui['displayName']) <= 30 and len(ui['shortDescription']) <= 30 and len(ui['longDescription']) <= 4000
    assert len(ui['defaultPrompt']) <= 3 and all(len(p) <= 128 for p in ui['defaultPrompt'])
    assert re.fullmatch(r'#[0-9A-Fa-f]{6}', ui['brandColor'])
    markets = (
        load(ROOT / '.claude-plugin' / 'marketplace.json'),
        load(ROOT / '.agents' / 'plugins' / 'marketplace.json'),
    )
    assert all(m['name'] == claude['name'] and [p['name'] for p in m['plugins']] == [claude['name']] for m in markets)


def image_size(path):
    """(width, height) of a PNG from its header, or of an SVG from its viewBox."""
    if path.suffix == '.svg':
        w, h = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', path.read_text(encoding='utf-8')).groups()
        return float(w), float(h)
    data = path.read_bytes()[:24]
    assert data[:8] == b'\x89PNG\r\n\x1a\n', path
    return int.from_bytes(data[16:20], 'big'), int.from_bytes(data[20:24], 'big')


def test_listing_icons():
    """Every icon a listing names exists, is square and at least 48 px; Claude's directory wants 512 to 2048 px."""
    claude, codex = load(ROOT / '.claude-plugin' / 'plugin.json'), load(ROOT / '.codex-plugin' / 'plugin.json')
    for rel in (claude['icon'], codex['interface']['composerIcon'], codex['interface']['logo']):
        w, h = image_size(ROOT / rel)
        assert w == h >= 48, (rel, w, h)
    w, _ = image_size(ROOT / claude['icon'])
    assert 512 <= w <= 2048 and (ROOT / claude['icon']).stat().st_size < 2_000_000
    assert all((ROOT / rel).is_file() for rel in codex['interface'].get('screenshots', []))


def test_skill_carries_its_codex_icons():
    """The skill's own Codex metadata travels with the folder: its icons are inside it, the brand's own."""
    yaml = pytest.importorskip('yaml')
    ui = yaml.safe_load((SKILL / 'agents' / 'openai.yaml').read_text(encoding='utf-8'))['interface']
    for key, brand in (('icon_small', 'icon-small.svg'), ('icon_large', 'icon-512.png')):
        assert (SKILL / ui[key]).read_bytes() == (ROOT / 'assets' / 'brand' / brand).read_bytes(), key


def test_skill_folder_carries_the_licence():
    """The skill is often copied on its own, without the repository round it: its folder keeps the licence."""
    assert (SKILL / 'LICENSE').read_text(encoding='utf-8') == (ROOT / 'LICENSE').read_text(encoding='utf-8')


def test_markdown_links_resolve():
    """Markdown links and the HTML images and links in the READMEs' headers point at files that exist."""
    bad = []
    for md in [*ROOT.glob('*.md'), *(ROOT / 'examples').rglob('*.md'), *SKILL.rglob('*.md')]:
        text = md.read_text(encoding='utf-8')
        for target in re.findall(r'\]\(([^)#\s]+)', text) + re.findall(r'(?:src|srcset|href)="([^"#]+)"', text):
            if not re.match(r'[a-z]+:', target) and not (md.parent / target).exists():
                bad.append(f'{md.relative_to(ROOT)} -> {target}')
    assert not bad, bad


def heading_anchor(heading):
    """GitHub's anchor for a heading, from its text as rendered: inline code kept as its text, raw HTML tags outside
    it dropped (GFM renders `<name>` written bare as a tag, so a heading's text loses it), link markup dropped, then
    lower case, punctuation other than hyphens and underscores removed, spaces to hyphens."""
    parts = re.split(r'(`[^`]+`)', heading.strip())
    text = ''.join(
        part[1:-1] if part.startswith('`') else re.sub(r'</?[A-Za-z][A-Za-z0-9-]*(\s[^<>]*)?/?>', '', part)
        for part in parts
    )
    text = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', text).lower()
    return re.sub(r'[^\w\- ]', '', text).replace(' ', '-')


def test_markdown_section_links_resolve():
    """Links to a section (file.md#anchor, or #anchor within a file) in the skill name a heading that exists."""

    def anchors(path):
        seen, found, code = {}, set(), False
        for line in path.read_text(encoding='utf-8').splitlines():
            code = code ^ line.startswith('```')
            if not code and re.match(r'#{1,6} ', line):
                a = heading_anchor(line.lstrip('#'))
                found.add(a if a not in seen else f'{a}-{seen[a]}')
                seen[a] = seen.get(a, 0) + 1
        return found

    bad = []
    for md in SKILL.rglob('*.md'):
        for target, anchor in re.findall(r'\]\(([^)#\s]*)#([^)\s]+)\)', md.read_text(encoding='utf-8')):
            dest = md.parent / target if target else md
            if not re.match(r'[a-z]+:', target) and dest.suffix == '.md' and anchor not in anchors(dest):
                bad.append(f'{md.relative_to(ROOT)} -> {target}#{anchor}')
    assert not bad, bad


def prose_of(text):
    """The text without its code and comments, each taken where it opens first, as a reader of the page meets them: a fenced
    block (to its closing fence, or to the end), an HTML comment (to its close, or to the end), an inline span of backticks
    (to the next run of as many, within its paragraph).  A fence opened inside a comment is the comment's, a comment opened
    inside code is the code's, and a "<!--" shown in inline code opens nothing
    (taken one kind after another, each order lost a real link)."""
    out, i, n = [], 0, len(text)
    while i < n:
        if i == 0 or text[i - 1] == '\n':
            fence = re.match(r' {0,3}(`{3,}|~{3,})', text[i : i + 64])
            if fence:
                mark = fence.group(1)
                close = re.compile(r'(?m)^ {0,3}%s{%d,}[ \t]*$' % (re.escape(mark[0]), len(mark)))
                line_end = text.find('\n', i)
                found = close.search(text, n if line_end < 0 else line_end + 1)
                i = n if found is None else found.end()
                continue
        if text.startswith('<!--', i):
            close = text.find('-->', i + 4)
            i = n if close < 0 else close + 3
            continue
        if text[i] == '`':
            ticks = re.match(r'`+', text[i:]).group(0)
            span = re.compile(r'(?<!`)%s(?!`)' % ticks)
            found = span.search(text, i + len(ticks))
            paragraph_end = re.compile(r'\n[ \t]*\n').search(text, i)
            if found and (paragraph_end is None or found.start() < paragraph_end.start()):
                i = found.end()
                continue
            out.append(ticks)  # no closing run in its paragraph: the backticks are text
            i += len(ticks)
            continue
        out.append(text[i])
        i += 1
    return ''.join(out)


def linked_files(text):
    """The files a Markdown text links to, as a reader can follow them: inline links ([text](target "title")), reference
    links whose definition ([label]: target) a link uses, and HTML links (<a href="...">, '...' or unquoted), each target
    without "./", angle brackets or an anchor; not text inside code (fenced blocks, an unclosed one to the end, indented
    blocks after a blank line, inline spans of any number of backticks, across lines), an HTML comment, an image (inline
    or by reference), a bracket escaped by an odd run of backslashes or an attribute that only ends in "href", and not a
    name written as plain text, which no reader can follow
    (the whole and its fixes)."""
    prose = re.sub(r'(?m)(?:^[ \t]*\n|\A)(?:(?: {4}|\t)[^\n]*(?:\n|\Z))+', '\n', text)  # indented blocks
    prose = prose_of(prose)  # fences, comments, inline code
    prose = re.sub(r'(?<!\\)((?:\\\\)*)\\\[', r'\1', prose)  # an escaped bracket
    prose = re.sub(r'!\[[^\]]*\](?:\([^)]*\)|\[[^\]]*\])?', '', prose)  # images
    targets = re.findall(r'\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+["\'(][^)]*)?\)', prose)
    label = lambda s: ' '.join(s.lower().split())
    defs = {label(k): v for k, v in re.findall(r'(?m)^ {0,3}\[([^\]]+)\]:[ \t]*<?([^\s>]+)', prose)}
    rest = re.sub(r'(?m)^ {0,3}\[[^\]]+\]:.*$', '', prose)
    used = {label(b or a) for a, b in re.findall(r'\[([^\]]*)\]\[([^\]]*)\]', rest)}
    used |= {label(a) for a in re.findall(r'\[([^\]]+)\](?![\[(:])', rest)}
    targets += [v for k, v in defs.items() if k in used]
    targets += [
        a or b or c
        for a, b, c in re.findall(
            r'<a\s(?:[^>]*?\s)?href\s*=\s*(?:"([^"]*)"|\'([^\']*)\'|([^\s>"\']+))', prose, re.I | re.S
        )
    ]
    return {re.sub(r'^\./', '', t.split('#', 1)[0]) for t in targets}


def test_readmes_offer_every_language():
    """Each README links to every other one, so a reader can switch from any of them.  The five here stay, and a new
    translation joins them with its link in every README's line of languages."""
    readmes = sorted(p.name for p in ROOT.glob('README*.md'))
    assert {'README.md', 'README.ja.md', 'README.ko.md', 'README.zh-CN.md', 'README.zh-TW.md'} <= set(readmes), readmes
    for name in readmes:
        linked = linked_files((ROOT / name).read_text(encoding='utf-8'))
        missing = [other for other in readmes if other != name and other not in linked]
        assert not missing, f'{name} does not link {missing}: add them to the line of languages at its top'
    # ... and says how to ask for each of SKILL.md's three ways to make a piece, which stand there alone
    ways = (SKILL / 'SKILL.md').read_text(encoding='utf-8').partition('\n### How much work\n')[2].partition('\n### ')[0]
    assert '| | quick | standard | polished |' in ways, 'SKILL.md: the table of the three ways, under How much work'
    kept = ('`~/.claude/CLAUDE.md`', '`~/.codex/AGENTS.md`')  # where a default of the user's own is kept
    assert all(file in ways for file in kept), 'SKILL.md: How much work names the files that keep a default'
    for name in readmes:  # a table of a head, a rule and three rows, none twice
        rows = (ROOT / name).read_text(encoding='utf-8').split('(skills/music-production/SKILL.md#how-much-work)')
        table = rows[1].split('\n\n')[1].split('\n') if len(rows) == 2 else []
        assert len(table) == len(set(table)) == 5, f'{name}: its table of the three ways'
        assert all(file in rows[1].split('\n#')[0] for file in kept), f'{name}: where a default is kept'


# FreePats credits its SF2 assembly with this address; the selfcheck tests that an absolute archive member is refused.
ALLOWED = ("'C:/x.sf2'",)
PERSONAL = [
    re.compile(p)
    for p in (
        r'(?<![A-Za-z])[A-Za-z]:[\\/](?!/)',
        r'[\\/]Users[\\/]',
        r'[\\/]home[\\/]\w',
        r'\bsk-[A-Za-z0-9_-]{16,}',
        r'[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}\b',
        r'(?i)api[_-]?key\s*[:=]\s*[\'"]?\w{12,}',
    )
]

# The folders tools make in the tree: git's, Python's, pytest's, Ruff's and the environment CONTRIBUTING.md has one make.
MADE_BY_TOOLS = {'.git', '__pycache__', '.pytest_cache', '.ruff_cache', '.venv'}


def repository_files(root=ROOT):
    """The repository's own files: git's list in a checkout (a local .venv or render is not in it, and a tool's folder that
    somebody added is); every file in an unpacked archive, and in a tree git lists nothing of (an export not staged yet,
    whose files the tests checked none of: an empty out.wav reached the export so), but those in a folder a tool made."""
    try:
        listed = subprocess.run(['git', 'ls-files', '-z'], cwd=root, capture_output=True, check=True).stdout.decode(
            'utf-8'
        )
        files = [root / f for f in listed.split('\0') if f]
        if files:
            return files
    except (OSError, subprocess.CalledProcessError):
        pass
    return [
        p
        for p in root.rglob('*')
        if p.is_file() and not MADE_BY_TOOLS & set(p.relative_to(root).parts[:-1]) and p != root / '.git'
    ]


def test_repository_files_leave_out_only_what_a_tool_made(tmp_path):
    """Without git's list the folders of tools are passed over, and a file that bears such a name is not; with it, every file
    it names is looked at, a tool's folder that was added among them."""
    made = ('a.md', 'skills/__pycache__/b.pyc', 'tests/.ruff_cache', '.ruff_cache/0.17.7/c', '.venv/pyvenv.cfg')
    for name in made:
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text('x', encoding='utf-8')
    names = lambda: sorted(p.relative_to(tmp_path).as_posix() for p in repository_files(tmp_path))
    assert names() == ['a.md', 'tests/.ruff_cache']
    if shutil.which('git'):
        for args in (['init', '-q'], ['add', '-f', '.']):
            subprocess.run(['git', *args], cwd=tmp_path, check=True, capture_output=True)
        assert names() == sorted(made)


def test_no_personal_data():
    """Nothing of the people who made it: no paths on their machines, no keys, no addresses."""
    hits = []
    for p in repository_files():
        if not p.is_file() or p.resolve() == Path(__file__).resolve():
            continue
        if p.suffix == '.mp3':
            data = p.read_bytes()
            size = (data[6] << 21 | data[7] << 14 | data[8] << 7 | data[9]) if data[:3] == b'ID3' else 0
            if re.search(rb'[A-Za-z]:\\|/Users/|/home/|@', data[10 : 10 + size]):  # the ID3 tags, not the audio
                hits.append(f'{p.relative_to(ROOT)}: a path or address in the tags')
            continue
        if p.suffix not in ('.py', '.md', '.json', '.txt', '.yaml', '.yml', '.toml', '.cfg', '.svg', ''):
            continue
        for i, line in enumerate(p.read_text(encoding='utf-8', errors='replace').splitlines(), 1):
            for allowed in ALLOWED:
                line = line.replace(allowed, '')
            if any(b.search(line) for b in PERSONAL):
                hits.append(f'{p.relative_to(ROOT)}:{i}: {line.strip()[:100]}')
    assert not hits, '\n'.join(hits)


JOINERS = {chr(0x200B), chr(0x200C), chr(0x200D)}  # zero-width space, non-joiner and joiner


def between_letters(line, k):
    """Whether line[k] stands between two letters or marks outside ASCII: where Persian writes the zero-width non-joiner
    in ordinary words, Indic scripts the joiners and Thai the zero-width space, and where no ASCII command or address
    can hold it."""
    return 0 < k < len(line) - 1 and all(
        ord(c) > 127 and unicodedata.category(c)[0] in 'LM' for c in (line[k - 1], line[k + 1])
    )


def test_no_hidden_characters():
    """No text file holds a character that does not show: bidirectional controls, zero-width characters, a byte order
    mark, other format or control characters.  A reader cannot see them and a viewer may reorder the text around them
    (Trojan Source, CVE-2021-42574); code that needs one writes its escape.  A README in another language may hold a
    zero-width space, non-joiner or joiner between two letters of its script, as the language is written."""
    hits = []
    for p in repository_files():
        if not p.is_file():
            continue
        if p.suffix not in ('.py', '.md', '.json', '.txt', '.tsv', '.yaml', '.yml', '.toml', '.cfg', '.svg', ''):
            continue
        translation = p.parent == ROOT and re.fullmatch(r'README\..+\.md', p.name)
        # split on LF alone: splitlines() also breaks at U+2028, U+2029, U+0085, VT, FF and FS to RS, and so would drop
        # the very separators this looks for; CR is a line ending's part
        for i, line in enumerate(p.read_text(encoding='utf-8', errors='replace').split('\n'), 1):
            line = line.removesuffix('\r')
            bad = sorted(
                {
                    f'U+{ord(c):04X} {unicodedata.name(c, "")}'.rstrip()
                    for k, c in enumerate(line)
                    if unicodedata.category(c) in ('Cc', 'Cf', 'Zl', 'Zp', 'Co', 'Cs')
                    and c != '\t'
                    and not (translation and c in JOINERS and between_letters(line, k))
                }
            )
            if bad:
                hits.append(f'{p.relative_to(ROOT)}:{i}: {", ".join(bad)}')
    assert not hits, '\n'.join(hits[:40])


def test_example_projects():
    sys.path.insert(0, str(SCRIPTS))
    from musiclib.model import validate

    for folder in AGENT_PIECES:
        assert validate(load(ROOT / 'examples' / folder / 'song.json'))['seconds'] > 60, folder


@pytest.mark.parametrize('folder', AGENT_PIECES)
def test_agent_piece_script_writes_the_published_project(tmp_path, folder):
    """Each agent's script, run as its example's README says, writes a valid project equal to the published one.  It
    runs on a copy in an empty folder, with the files it reads beside it (every file of the example but its page and
    its project) and the skill's scripts on PYTHONPATH, since the scripts write song.json beside themselves; the sound banks it
    looks its instruments up in are stood in for by presets.json (RUN_SCRIPT).  A script whose README runs it beside the published project
    (KEEPS_ITS_PROJECT) does, and writes the same project."""
    published = load(ROOT / 'examples' / folder / 'song.json')
    script, args = AGENT_PIECES[folder]
    for p in (ROOT / 'examples' / folder).iterdir():
        if p.is_file() and p.name not in ('README.md', 'song.json'):
            shutil.copyfile(p, tmp_path / p.name)
    if folder in KEEPS_ITS_PROJECT:
        shutil.copyfile(ROOT / 'examples' / folder / 'song.json', tmp_path / 'song.json')
    r = subprocess.run(
        [sys.executable, '-c', RUN_SCRIPT, str(SCRIPTS), script, *args],
        capture_output=True,
        text=True,
        encoding='utf-8',
        errors='replace',
        cwd=tmp_path,
        env={**os.environ, 'PYTHONPATH': str(SCRIPTS), 'PYTHONDONTWRITEBYTECODE': '1'},
    )
    assert r.returncode == 0, r.stderr[-2000:]
    sys.path.insert(0, str(SCRIPTS))
    from musiclib.model import validate

    made = load(tmp_path / 'song.json')
    validate(made)  # the renderer's checks: a pitch written 60.0 equals 60 once parsed, but does not render
    assert made == published


def test_examples_group_installs_the_examples_banks():
    """`fetch_soundbanks.py --only examples`, as each example's README says, installs the sound banks the examples'
    projects name, and only those."""
    # beside a project: lists of decisions, words
    projects = [p for p in map(load, (ROOT / 'examples').glob('*/*.json')) if isinstance(p, dict)]
    named = {
        t['soundfont'] for p in projects for t in p.get('tracks', []) if t.get('soundfont') not in (None, 'default')
    }
    assert set(load(SKILL / 'references' / 'soundbank-lock.json')['groups']['examples']) == named


RECORDINGS = 'https://github.com/owoevan-dev/music-skill/releases/download/examples-7/'


def test_recordings_are_release_assets():
    """The example recordings are assets of the release examples-7: each language's README links the six pieces there,
    each example folder its own piece, and no recording is a repository file."""
    pieces = {f'{folder}.mp3' for folder in AGENT_PIECES}
    expected = {
        **{f'README{s}.md': pieces for s in ('', '.ja', '.ko', '.zh-CN', '.zh-TW')},
        **{f'examples/{folder}/README.md': {f'{folder}.mp3'} for folder in AGENT_PIECES},
    }
    for name, recordings in expected.items():
        text = (ROOT / name).read_text(encoding='utf-8')
        # Markdown links and HTML ones
        links = re.findall(r'\]\(([^)\s]+\.mp3)\)', text) + re.findall(r'href="([^"\s]+\.mp3)"', text)
        assert (
            all(link.startswith(RECORDINGS) for link in links)
            and {link[len(RECORDINGS) :] for link in links} == recordings
        ), name
    assert not [p for p in repository_files() if p.is_file() and p.suffix.lower() in ('.mp3', '.wav', '.flac', '.ogg')]


def test_requirements_pin_numpy_by_hash():
    """requirements.txt names NumPy with the SHA-256 of every file PyPI publishes for the pinned version (pip's
    hash-checking mode), one pinned version per Python range and nothing else, so pip installs NumPy only as published."""
    lines = [
        l.strip()
        for l in (SKILL / 'requirements.txt').read_text(encoding='utf-8').splitlines()
        if l.strip() and not l.lstrip().startswith('#')
    ]
    entries, current = [], []
    for line in lines:
        current.append(line.rstrip('\\').strip())
        if not line.endswith('\\'):
            entries.append(' '.join(current))
            current = []
    assert not current and len(entries) == 2, entries
    for entry in entries:
        assert re.match(r'numpy==\d+\.\d+\.\d+; python_version [<>]=? "3\.\d+" ', entry), entry[:80]
        assert len(re.findall(r'--hash=sha256:[0-9a-f]{64}', entry)) >= 20, entry[:80]


def test_readmes_name_every_download_host():
    """Each README names every host the setup's downloaders may reach (HOSTS in bootstrap.py and fetch_soundbanks.py), as
    SECURITY.md and PRIVACY.md say them: from 0.4.0 to 0.10.0 the READMEs left out PyPI's file host, from which the setup
    fetches the pedalboard wheel itself."""
    import ast

    hosts = set()
    # `plugin add` (musiclib/pluginstall.py) and the trusted list's items (`install`) fetch too, on the user's word
    for name in ('bootstrap.py', 'fetch_soundbanks.py', 'musiclib/pluginstall.py'):
        found = re.search(r'^HOSTS\s*=\s*([({].*?[)}])', (SCRIPTS / name).read_text(encoding='utf-8'), re.M | re.S)
        assert found, name
        hosts |= set(ast.literal_eval(found.group(1)))
    trusted = json.loads((SKILL / 'references' / 'trusted-sources.json').read_text(encoding='utf-8'))
    hosts |= {h for item in trusted['items'].values() for h in item['hosts']}
    assert 'files.pythonhosted.org' in hosts and 'github.com' in hosts and 'codeload.github.com' in hosts, hosts
    for readme in sorted(ROOT.glob('README*.md')):
        missing = sorted(h for h in hosts if h not in readme.read_text(encoding='utf-8'))
        assert not missing, (readme.name, missing)


def test_files_fit_the_plugin_directory():
    """The repository root is the plugin folder the Claude plugin directory checks: every file under 5 MiB, and nothing
    binary but images (its pre-submission checklist)."""
    for p in repository_files():
        if not p.is_file():
            continue
        assert p.stat().st_size < 5 * 2**20, f'{p.relative_to(ROOT)} is 5 MiB or larger'
        if p.suffix.lower() not in ('.png', '.jpg', '.jpeg', '.gif', '.webp'):
            assert b'\0' not in p.read_bytes(), f'{p.relative_to(ROOT)} is a binary file'


def test_before_after_example(tmp_path):
    """The before-and-after example as its README runs it: the script writes the published project, and the revision
    changes the flute's held note in bar 5 and nothing else."""
    r = subprocess.run(
        [sys.executable, str(BEFORE_AFTER / 'porch_light.py'), str(tmp_path)],
        capture_output=True,
        text=True,
        encoding='utf-8',
        errors='replace',
    )
    assert r.returncode == 0, r.stderr[-2000:]
    before = load(BEFORE_AFTER / 'porch_light.json')
    assert load(tmp_path / 'song.json') == before and before['mix']['chain'] == 'bus'
    assert not any(t.get('soundfont') for t in before['tracks']), 'every part plays on the default bank'
    r = subprocess.run(
        [
            sys.executable,
            str(SCRIPTS / 'studio.py'),
            'revise',
            str(tmp_path / 'song.json'),
            '--track',
            'flute',
            '--note',
            'flute_b005_n000',
            '--pitch',
            '76',
            '--output',
            str(tmp_path / 'song_r2.json'),
        ],
        capture_output=True,
        text=True,
        encoding='utf-8',
        errors='replace',
    )
    assert r.returncode == 0, r.stderr[-2000:]
    after = load(tmp_path / 'song_r2.json')
    assert [h['note'] for h in after.pop('revision_history')] == ['flute_b005_n000']
    changed = [
        (n['id'], n['pitch'], m['pitch'])
        for t, u in zip(before['tracks'], after['tracks'])
        for n, m in zip(t['notes'], u['notes'])
        if n != m
    ]
    assert changed == [('flute_b005_n000', 73, 76)]
    after['tracks'] = before['tracks']
    assert after == before


def test_selfcheck(tmp_path):
    work = tmp_path / 'selfcheck'
    cmd = [sys.executable, str(SCRIPTS / 'selfcheck.py'), '--work', str(work)] + (
        ['--config', CONFIG] if CONFIG else []
    )
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-3000:]
    report = load(work / 'selfcheck_report.json')
    assert report['status'] == 'PASS' and all(c['passed'] for c in report['checks'])
    assert len(report['checks']) == (CHECKS_WITH_A_RENDERER if CONFIG else CHECKS), [
        c['name'] for c in report['checks']
    ]


def test_pages_give_the_number_of_checks():
    """Every page that says how many checks the selfcheck runs has both of today's numbers, with and without a renderer: a
    version that adds a check changes them on all these pages.  Which is which, and the words around them, a reader checks."""
    for name in ['AGENTS.md', 'CONTRIBUTING.md', *sorted(p.name for p in ROOT.glob('README*.md'))]:
        # (ASCII: Chinese puts a number beside its letters)
        given = re.findall(r'(?<![\w.,-])\d{3}(?![.,]?\d)', (ROOT / name).read_text(encoding='utf-8'), re.ASCII)
        missing = {str(CHECKS), str(CHECKS_WITH_A_RENDERER)} - set(given)
        assert not missing, (
            f'{name} does not give {sorted(missing)}: the selfcheck runs {CHECKS} checks without a renderer and '
            f'{CHECKS_WITH_A_RENDERER} with one'
        )


CHECK_NAMES = """
import json, selfcheck
areas = {a.__name__: {'CHECKS': list(a.CHECKS), 'CONFIG_CHECKS': list(a.CONFIG_CHECKS)} for a in selfcheck.AREAS}
print(json.dumps({'areas': areas, 'roster': list(selfcheck.ROSTER), 'roster_config': list(selfcheck.ROSTER_CONFIG)}))
"""


def test_every_check_is_named_once_and_placed_once():
    """A check is a function named in one area's CHECKS or CONFIG_CHECKS and placed once in selfcheck.py's ROSTER or
    ROSTER_CONFIG, which say when it runs: one named and placed in neither roster would never run, and nothing else would
    say so.  A check of ROSTER is named in a CHECKS (it runs without a renderer), and a check of a CONFIG_CHECKS is placed
    in ROSTER_CONFIG; a check of CHECKS may be placed there (it needs no renderer of its own, but runs with those that do).
    Those are named below: a check that stops without a renderer, left in CHECKS, failed when called alone.
    """
    r = subprocess.run(
        [sys.executable, '-c', CHECK_NAMES], cwd=SCRIPTS, capture_output=True, text=True, encoding='utf-8'
    )
    assert r.returncode == 0, r.stderr[-3000:]
    x = json.loads(r.stdout)
    named = [n for area in x['areas'].values() for registry in area.values() for n in registry]
    placed = x['roster'] + x['roster_config']
    assert len(set(named)) == len(named), sorted({n for n in named if named.count(n) > 1})
    assert len(set(placed)) == len(placed), sorted({n for n in placed if placed.count(n) > 1})
    assert set(named) == set(placed), (
        f'named and in no roster: {sorted(set(named) - set(placed))}; in a roster and not named: '
        f'{sorted(set(placed) - set(named))}'
    )
    base = {n for area in x['areas'].values() for n in area['CHECKS']}
    configured = {n for area in x['areas'].values() for n in area['CONFIG_CHECKS']}
    assert set(x['roster']) <= base, sorted(set(x['roster']) - base)
    assert configured <= set(x['roster_config']), sorted(configured - set(x['roster_config']))
    renderer_free = {'sfizz_s3_fixture_events_and_native_tones'}  # runs a part of itself without one
    assert set(x['roster_config']) & base == renderer_free, (
        f'in CHECKS and run with a renderer: {sorted(set(x["roster_config"]) & base - renderer_free)}: a check that '
        "needs one goes in its area's CONFIG_CHECKS (CONTRIBUTING.md)"
    )


def code_files():
    """The skill's modules and the hosts it starts: the code whose identity a cache key can hold."""
    return [*sorted((SCRIPTS / 'musiclib').glob('*.py')), *sorted(SCRIPTS.glob('*_host.py'))]


def test_pages_give_the_linter_ci_runs():
    """CI installs one version of Ruff and runs its two commands, the formatter's with the --check that only looks and
    fails; the two pages install that version and give the same commands, whole and no others, the formatter's without it:
    with another version, folder or option a contributor would read of a finding only from CI, or of none."""
    yaml = pytest.importorskip('yaml')
    check, layout = 'ruff check --no-cache skills tests', 'ruff format --no-cache skills tests'
    workflow = yaml.safe_load((ROOT / '.github' / 'workflows' / 'tests.yml').read_text(encoding='utf-8'))
    job = workflow['jobs']['lint']
    install, *runs = [step['run'] for step in job['steps'] if 'run' in step]
    assert runs == [check, layout.replace('format', 'format --check')], runs
    assert not [k for part in (job, *job['steps']) for k in ('if', 'continue-on-error') if k in part]
    version = re.fullmatch(
        r'echo "(ruff==[\d.]+) --hash=sha256:[0-9a-f]{64}" > "\$RUNNER_TEMP/ruff\.txt"\n'
        r'python -I -m pip install --require-hashes --only-binary ":all:" -r "\$RUNNER_TEMP/ruff\.txt"\n?',
        install,
    )
    assert version, install
    for name in ('CONTRIBUTING.md', 'AGENTS.md'):
        page = (ROOT / name).read_text(encoding='utf-8')
        blocks = re.findall(r'^```bash\n(.*?)^```', page, re.M | re.S)
        # as the shell reads a line: a # begins a comment only where a word would begin
        lines = [re.sub(r'(^|\s)#.*', '', line).strip() for block in blocks for line in block.splitlines()]
        given = [line for line in lines if 'ruff' in line]
        assert given == [f'python -m pip install {version[1]}', check, layout], (name, given)


def reads_a_docstring(node):
    """A name or attribute `__doc__`, or one of inspect's readers of docstrings and comments, by attribute, by name or
    imported (all of inspect's names among them), or given as a string (as `getattr(f, '__doc__')` and
    `getattr(inspect, 'getdoc')` take them)."""
    readers = ('__doc__', 'getdoc', 'getcomments', 'cleandoc')
    if isinstance(node, ast.Constant):
        return node.value in readers
    if isinstance(node, ast.ImportFrom) and node.module == 'inspect':
        return any(a.name in (*readers, '*') for a in node.names)
    return getattr(node, 'id', None) in readers or getattr(node, 'attr', None) in readers


def test_no_module_reads_a_docstring():
    """A cache key leaves the docstrings out (codekey.code_digest), so nothing a module does may hang on one, by any of
    the ways Python offers to read one."""
    found = [
        f'{p.name}:{n.lineno}'
        for p in code_files()
        for n in ast.walk(ast.parse(p.read_bytes()))
        if reads_a_docstring(n)
    ]
    assert not found, found
    planted = (
        'import inspect\nfrom inspect import getdoc as g\n\n\ndef f():\n    """F."""\n\n\n'
        "a = f.__doc__\nb = getattr(f, '__doc__')\nc = inspect.getdoc(f)\nd = inspect.getcomments(f)\n"
        'e = inspect.cleandoc("x")\nh = g(f)\ni = getattr(inspect, "getdoc")(f)\nfrom inspect import *\nj = getdoc(f)\n'
    )
    found = sorted(n.lineno for n in ast.walk(ast.parse(planted)) if reads_a_docstring(n))
    assert found == [2, 9, 10, 11, 12, 13, 15, 16, 17], (found, planted)


# A ticket's or a review's number as the project's own records write them: a letter, three or four digits, a letter and
# maybe one or two digits, standing alone; such a name after an upper-case word and an underscore; a review folder's
# name. A check named after the review that brought its cases holds one after an underscore, and is a name, not a
# reference.
REVIEW_NUMBER = re.compile(
    r'(?<![A-Za-z0-9_])[a-z]\d{3,4}[a-z]\d{0,2}(?![A-Za-z0-9])|\b[A-Z]{3,}_[a-z]\d{3,4}[a-z]?\d{0,2}|\breview-\d+\.\d+'
)


def comments_and_docstrings(text):
    """A Python file's comments and docstrings, each with its line."""
    found = [
        (t.start[0], t.string)
        for t in tokenize.generate_tokens(io.StringIO(text).readline)
        if t.type == tokenize.COMMENT
    ]
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            doc = ast.get_docstring(node, clean=False)
            if doc:
                found.append((node.body[0].lineno, doc))
    return found


# A review, or the design note, named in prose: a build phase's numbered review, or a decision, a rule, an item or a bound
# cited from the design note by its number. The project's development records stay outside the repository, so a comment says the
# rule itself, or names a file under research/ by its path (CONTRIBUTING.md). A review the skill makes ("a second
# review into the same folder") is no such name.
REVIEW_PROSE = re.compile(
    r"\bphase\s+\d+'s\s+(?:(?:first|second|third|fourth|fifth|sixth|last)\s+)?review\b|\b(?:of|in|by)\s+the\s+design\b"
    r"|\bthe\s+design's\b|\bthe\s+\d+\.\d+\s+design\b|\brule\s+\d+\b|\(P\d{1,2}\)|\bP\d{1,2}\s+of\s+the\b|'s\s+P\d{1,2}\b",
    re.IGNORECASE,
)


def review_numbers(text):
    """The names above in a Python file's comments and docstrings, each with its line; comments on consecutive lines
    read as one text, since a phrase may wrap from one to the next."""
    found = comments_and_docstrings(text)
    blocks = []
    for line, words in found:
        if words.startswith('#') and blocks and blocks[-1][1].startswith('#') and blocks[-1][2] == line - 1:
            blocks[-1] = (blocks[-1][0], blocks[-1][1] + ' ' + words.lstrip('#').strip(), line)
        else:
            blocks.append((line, words, line))
    return [
        (line, m.group(0))
        for line, words, _ in blocks
        for pattern in (REVIEW_NUMBER, REVIEW_PROSE)
        for m in pattern.finditer(words)
    ]


def test_comments_carry_no_review_number():
    """A comment or a docstring of the skill or the tests says why the code is as it is, and names no ticket or review
    (AGENTS.md). The rule finds such names where they stand, and leaves a check's name, a round of anything and a year."""
    files = [
        p
        for p in repository_files()
        if p.suffix in ('.py', '.pyi') and p.is_file() and p.relative_to(ROOT).parts[0] in ('skills', 'tests')
    ]
    assert len(files) > 50, len(files)
    found = [
        f'{p.relative_to(ROOT)}:{line}: {name}'
        for p in files
        for line, name in review_numbers(p.read_text(encoding='utf-8'))
    ]
    assert not found, found
    planted = (
        '"""After x0123y4."""\n# z042q, and NOTES_k017b in x0123y4_notes\n# the cases of fixes_of_review_y014a\n\n\n'
        'def f():\n    """As review-9.9 asked."""\n    return 1  # round a, as a study of 2006 found, and q017w12\n'
        "# (phase 1's second review: it read the row), decision 3 of the design; a second review into it is refused\n"
        "x = 2  # the design's bound, and Phase 4's review\n\n"
        "y = 3  # as read in phase 2's second\n# review\n"
        "# rule 7: the parts (P42), as the 9.9 design says, P43 of the list, and 9.9's P44\n"
    )
    names = [name for _, name in review_numbers(planted)]
    assert names == [
        'z042q',
        'NOTES_k017b',
        'x0123y4',
        'q017w12',
        "phase 1's second review",
        'of the design',
        "the design's",
        "Phase 4's review",
        "phase 2's second review",
        'rule 7',
        '(P42)',
        'the 9.9 design',
        'P43 of the',
        "'s P44",
        'x0123y4',
        'review-9.9',
    ], names


# Python that uses every kind of syntax the skill's code uses, and some it does not, for test_the_code_digest_is_pinned.
EVERY_SYNTAX = '''"""A docstring, which is no code."""
import os, sys as system
from . import one as first
from ..far.away import (two, three)


@decorated
@decorated_with(3, key='value', **others)
class Kind(Base, metaclass=Meta):
    """Another."""
    x = y = 1
    z: int = [2, 3]

    @decorated
    def method(self, a, /, b=2, *rest, c, d=None, **more) -> str:
        """A third."""
        global counted
        counted += 1
        if a and not b or c:
            return -a + ~b - (a * b / c // d % 2 ** 3) + +a
        elif a is None or a is not b or a in b or a not in c:
            raise Error(f'{a!r:>{b}} and {c}') from b
        else:
            pass
        del rest[0], self.x
        return


async def wait(x):
    async with open_(x) as f, other():
        async for line in f:
            await line
    return [i async for i in x if i]


def flow(x, y):
    n = 0

    def inner():
        nonlocal n
        n = x @ y
        yield n
        yield from x

    for a, *b in x:
        if a == 1 or a != 2 or a < 3 <= 4 > 5 >= y:
            continue
        break
    else:
        n = a if b else y
    while (k := next(x)) | 1 & 2 ^ 3 << 4 >> 5:
        n -= k
    try:
        with lock, held(x) as (p, q):
            assert p, 'a word'
    except (ValueError, TypeError) as e:
        raise
    except OSError:
        n = lambda *args, j=1, **kw: (args, j, kw)
    else:
        n = {**x, 'a': 1.5, b'b': 2j, None: ..., True: False}
    finally:
        n = {1, 2}, {i: j for i, j in y}, {i for i in y if i if n}, (i for i in x for j in i), [i for i in y]
    match x:
        case [1, *_] | {'a': 2, **rest} if n:
            n = u'old', 'caf\u00e9', x[1:2, ::3], x[...], 0x10, 1_000
        case Point(x=0) as p:
            n = 0
        case _:
            n = ''
    return inner
'''


def test_the_code_digest_is_pinned():
    """One digest for one piece of code on every Python: a cache, a render's record and a VST3 profile made with one are
    read with another.  The piece uses every node and field of Python's syntax tree that the skill's code uses, so that a
    Python that writes one of them otherwise is seen here."""
    spec = importlib.util.spec_from_file_location('codekey', SCRIPTS / 'musiclib' / 'codekey.py')
    codekey = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(codekey)

    def used(data):
        return {
            (type(n).__name__, f)
            for n in ast.walk(ast.parse(data))
            for f in ('', *n._fields)
            if not f or getattr(n, f, None) not in (None, [])
        }

    missing = {x for p in code_files() for x in used(p.read_bytes())} - used(EVERY_SYNTAX)
    assert not missing, f'add to EVERY_SYNTAX, and pin its digest again: {sorted(missing)}'
    assert (
        codekey.digest_of(EVERY_SYNTAX.encode('utf-8'))
        == '6349c4251c5fc4d0613b38ad7a29835f651d9d04a42fac6ba5de55b1467ba50e'
    )


def test_ci_scope_takes_only_prose_as_documentation():
    # CI's fast path (tests/ci_scope.py) is for prose alone: code, a test, the workflow, a table, an example, the two
    # Markdown files the code reads, a plugin pack's guide, either side of a rename into Markdown and an empty list take
    # the full path.
    sys.path.insert(0, str(ROOT / 'tests'))
    import ci_scope

    packs = ci_scope.pack_folders(ROOT)
    example = next(p for p in packs if p.endswith('references/plugin-example/'))
    judge = lambda *lines: ci_scope.docs_only(list(lines), packs)  # noqa: E731
    prose = (
        'M\tREADME.md',
        'A\tdocs/images/roll.png',
        'M\t.github/DISCUSSION_TEMPLATE/ideas.yml',
        'M\tskills/music-production/references/setup.md',
    )
    assert judge(*prose)
    for line in (
        'M\tskills/music-production/scripts/studio.py',
        'M\ttests/test_repository.py',
        'M\t.github/workflows/tests.yml',
        'M\tskills/music-production/references/surge-presets.json',
        'A\texamples/x/song.json',
        'M\tskills/music-production/SKILL.md',
        'M\tskills/music-production/references/soundbank-presets.md',
        f'M\t{example}guides/example.md',
        'D\tskills/music-production/scripts/old.py',
    ):
        assert not judge(*prose, line), line
    assert not judge('D\tskills/music-production/references/x.py', 'A\tskills/music-production/references/x.md')
    assert not judge() and not judge('not a status line')
    out = subprocess.run(
        [sys.executable, str(ROOT / 'tests' / 'ci_scope.py')],
        input='M\tREADME.md\n',
        capture_output=True,
        text=True,
        cwd=ROOT,
    ).stdout
    assert out.strip() == 'docs_only=true', out


# .md strings in the product's code that name no file the skill reads, each counted by its module
DECLARED_MARKDOWN = {
    ('musiclib/review.py', 'arrangement.md'): 2,  # review's output, written into its --output folder
    # the project's own decisions, beside its script
    ('musiclib/builder.py', 'decisions.md'): 1,
}
# strings that cannot be resolved to a file, each declared: a plugin manifest's guides must end in .md (the pack's own files)
DECLARED_UNRESOLVED = {('musiclib/plugins.py', 'suffix', '.md'): 1}


def test_runtime_markdown_list_matches_the_code():
    # Every string in the product's code (scripts/*.py, scripts/musiclib/*.py) that is a whole file name or path ending in
    # .md names a Markdown file the code reads, which CI's fast path must not skip: each such name, less the declared
    # ones, is one file in the skill, and ci_scope.RUNTIME_MARKDOWN lists those files' paths and nothing else.  A string
    # that only ends a built name (an f-string's or a sum's last part), a pattern or a bare suffix cannot be resolved and
    # fails unless declared.  The selfchecks are left out: their prose assertions run on the fast path too.
    import ast

    sys.path.insert(0, str(ROOT / 'tests'))
    import ci_scope

    scripts = SKILL / 'scripts'
    whole = re.compile(r'^[\w./\\-]+\.md$', re.I)
    pattern = re.compile(r'^[\w./\\*?\[\]-]*[*?\[][\w./\\*?\[\]-]*\.md$', re.I)
    names, unresolved, declared = {}, {}, {}

    def count(table, key):
        table[key] = table.get(key, 0) + 1

    for f in sorted(list(scripts.glob('*.py')) + list((scripts / 'musiclib').glob('*.py'))):
        rel = f.relative_to(scripts).as_posix()
        for node in ast.walk(ast.parse(f.read_text(encoding='utf-8'))):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                v = node.value
                if whole.match(v):
                    if (rel, v) in DECLARED_MARKDOWN:
                        count(declared, (rel, v))
                    else:
                        names.setdefault(re.split(r'[/\\]', v)[-1], []).append(rel)
                elif pattern.match(v):
                    count(unresolved, (rel, 'pattern', v))
                elif v.lower() == '.md':
                    count(unresolved, (rel, 'suffix', v))
            elif isinstance(node, ast.JoinedStr) and len(node.values) > 1:
                last = node.values[-1]
                if (
                    isinstance(last, ast.Constant)
                    and isinstance(last.value, str)
                    and last.value.lower().endswith('.md')
                    and ' ' not in last.value
                ):
                    count(unresolved, (rel, 'f-string', ast.unparse(node)))
            elif (
                isinstance(node, ast.BinOp)
                and isinstance(node.op, ast.Add)
                and isinstance(node.right, ast.Constant)
                and isinstance(node.right.value, str)
                and node.right.value.lower().endswith('.md')
                and ' ' not in node.right.value
            ):
                count(unresolved, (rel, 'sum', ast.unparse(node)))
    assert declared == DECLARED_MARKDOWN, declared  # a declared string gone, or used more or less often
    assert unresolved == DECLARED_UNRESOLVED, unresolved
    found = set()
    for name, where in sorted(names.items()):
        files = sorted(p for p in SKILL.rglob(name) if p.is_file())
        # one file of that name in the skill, or the classifier cannot know which a reader opens (a second
        # soundbank-presets.md under references/banks/, read by the code, passed while the list named the other)
        assert len(files) == 1, (name, where, [p.relative_to(SKILL).as_posix() for p in files])
        found.add(files[0].relative_to(ROOT).as_posix())
    assert found == set(ci_scope.RUNTIME_MARKDOWN), (found, ci_scope.RUNTIME_MARKDOWN)


# The skill's scripts that read their command line with argparse: a fenced line that runs one of them is parsed.
DOC_SCRIPTS = (
    'studio.py',
    'selfcheck.py',
    'bootstrap.py',
    'fetch_soundbanks.py',
    'excerpt.py',
    'soundbank.py',
    'make_example.py',
)
# Parses each argument list with the script's own parser and stops there: parse_args is replaced by one that parses and
# then raises, so nothing a command would do is done.
PARSE_ONLY = """
import argparse, contextlib, io, json, os, runpy, sys
scripts = sys.argv[1]
sys.path.insert(0, scripts)
os.environ.pop('MUSIC_SKILL_CONFIG', None)
class Parsed(Exception):
    pass
real = argparse.ArgumentParser.parse_args
def parse_only(self, args=None, namespace=None):
    real(self, args, namespace)
    raise Parsed()
argparse.ArgumentParser.parse_args = parse_only
out = []
for script, argv in json.load(sys.stdin):
    sys.argv = [os.path.join(scripts, script), *argv]
    said = io.StringIO()
    try:
        with contextlib.redirect_stderr(said), contextlib.redirect_stdout(io.StringIO()):
            runpy.run_path(sys.argv[0], run_name='__main__')
        out.append('the script went on past its parser')
    except Parsed:
        out.append(None)
    except SystemExit as e:
        out.append(None if e.code in (0, None) else 'exit %s: %s' % (e.code, ' '.join(said.getvalue().split())[-300:]))
    except Exception as e:
        out.append('%s: %s' % (type(e).__name__, e))
print(json.dumps(out))
"""


def without_comment(line):
    """A command line without its trailing `# comment`: a `#` after a space, outside quotes."""
    quote = None
    for i, ch in enumerate(line):
        if quote:
            quote = None if ch == quote else quote
        elif ch in '"\'':
            quote = ch
        elif ch == '#' and (i == 0 or line[i - 1].isspace()):
            return line[:i]
    return line


def forms(line):
    """Every form a synopsis stands for: each optional group `[...]` left out and put in, each alternative `a | b`
    inside a group taken in turn."""
    start = line.find('[')
    if start < 0:
        return [line]
    depth = 0
    for end in range(start, len(line)):
        depth += {'[': 1, ']': -1}.get(line[end], 0)
        if depth == 0:
            break
    else:
        return [line]
    inner, alternatives, depth, at = line[start + 1 : end], [], 0, 0
    for i, ch in enumerate(inner):
        depth += {'[': 1, ']': -1}.get(ch, 0)
        if depth == 0 and inner[i : i + 3] == ' | ':
            alternatives.append(inner[at:i])
            at = i + 3
    alternatives.append(inner[at:])
    out = []
    for rest in forms(line[end + 1 :]):
        out.append(line[:start] + rest)
        out += [line[:start] + chosen + rest for alternative in alternatives for chosen in forms(alternative)]
    return out


def documented_commands():
    """Every fenced line of the repository's Markdown that runs one of DOC_SCRIPTS, as (document, line number, script,
    the argument lists it stands for), and the lines that leave their arguments out with `...`.  A placeholder
    `<...>` becomes `1`, which an option that takes a whole number, a number, a path or any text accepts."""
    import shlex

    found, elided = [], []
    for md in sorted(p for p in ROOT.rglob('*.md') if p.name != 'CHANGELOG.md' and '.git' not in p.parts):
        fenced = False
        for number, line in enumerate(md.read_text(encoding='utf-8').split('\n'), 1):
            if line.lstrip().startswith('```'):
                fenced = not fenced
                continue
            if not fenced or not any(s in line for s in DOC_SCRIPTS):
                continue
            lists = {}
            for form in forms(re.sub(r'<[^<>\n]+>', '1', without_comment(line))):
                segment = []
                for word in shlex.split(form) + [';']:
                    if word in ('&&', ';', '{', '}') or word.endswith(';'):
                        segment.append(word.rstrip(';'))
                        at = next(
                            (i for i, w in enumerate(segment) if w.replace('\\', '/').split('/')[-1] in DOC_SCRIPTS),
                            None,
                        )
                        if at is not None:
                            script, argv = (
                                segment[at].replace('\\', '/').split('/')[-1],
                                [w for w in segment[at + 1 :] if w],
                            )
                            if '...' in argv:
                                elided.append((md.relative_to(ROOT).as_posix(), number))
                            else:
                                lists.setdefault(script, []).append(argv)
                        segment = []
                    else:
                        segment.append(word)
            for script, argument_lists in lists.items():
                found.append((md.relative_to(ROOT).as_posix(), number, script, argument_lists))
    return found, sorted(set(elided))


def test_documented_commands_parse():
    # Every command line the documents show in a code block is one its script's own parser takes: an option that does
    # not exist, a command that does not, a value of the wrong kind or a required argument left out fails here as it
    # fails for whoever copies the line.  Nothing is run: each script stops once its parser has read the line.  The
    # two lines of commands.md that show how to chain compose.py and a round leave the round's arguments out (`...`)
    # and are not parsed.
    found, elided = documented_commands()
    assert len(found) >= 80, len(found)  # the documents show about ninety; far fewer means the lines were not found
    assert [doc for doc, _ in elided] == ['skills/music-production/references/commands.md'] * 2, elided
    jobs = [(doc, number, script, argv) for doc, number, script, lists in found for argv in lists]
    done = subprocess.run(
        [sys.executable, '-B', '-c', PARSE_ONLY, str(SCRIPTS)],
        input=json.dumps([[s, a] for _, _, s, a in jobs]),
        capture_output=True,
        text=True,
        encoding='utf-8',
        cwd=SCRIPTS,
    )
    assert done.returncode == 0, done.stderr[-2000:]
    results = json.loads(done.stdout.strip().splitlines()[-1])
    assert len(results) == len(jobs)
    bad = [
        f'{doc}:{number}: {script} {" ".join(argv)} -> {said}'
        for (doc, number, script, argv), said in zip(jobs, results)
        if said
    ]
    assert not bad, bad[:12]


def test_contributing_map_names_files_that_exist():
    # CONTRIBUTING's "Where things are" and AGENTS.md name modules and checks by file: each is there, a module in
    # scripts/musiclib/ (or in scripts/, or at the path given), a check in scripts/selfchecks/.
    table = (ROOT / 'CONTRIBUTING.md').read_text(encoding='utf-8').split('## Where things are')[1].split('\n## ')[0]
    rows = [
        [cell.strip() for cell in row.strip('|').split('|')]
        for row in table.split('\n')
        if row.startswith('| ') and '.py' in row
    ]
    assert len(rows) >= 15, len(rows)
    missing = []
    for _, modules, checks in rows:
        for name in re.findall(r'`([\w/]+\.py)`', modules):
            if not (
                (SCRIPTS / 'musiclib' / name).is_file()
                or (SCRIPTS / name).is_file()
                or (name.startswith('scripts/') and (SKILL / name).is_file())
            ):
                missing.append(name)
        missing += [
            name for name in re.findall(r'`([\w/]+\.py)`', checks) if not (SCRIPTS / 'selfchecks' / name).is_file()
        ]
    for name in re.findall(r'`((?:scripts/)?[\w/]+\.py)`', (ROOT / 'AGENTS.md').read_text(encoding='utf-8')):
        if not any(p.is_file() for p in (SKILL / name, SCRIPTS / name, SCRIPTS / 'musiclib' / name, ROOT / name)):
            missing.append('AGENTS.md: ' + name)
    assert not missing, missing


# The pages of the project schema: schema.md and one page for each part of the project a piece may not need.
SCHEMA_PAGES = (
    'schema.md',
    'schema-plan.md',
    'schema-sounds.md',
    'schema-performance.md',
    'schema-mix.md',
    'schema-clock-and-loop.md',
)
# The rows of schema.md's table "Where every field is", each by the name validation gives its object (model.KNOWN).
SCHEMA_OBJECTS = {
    'the project': 'project',
    '`clock`': 'clock',
    "the project's `performance`": 'project performance',
    "the project's `mix`": 'mix',
    'a part': 'track',
    'a note': 'note',
    "a part's `performance`": 'performance',
    "a note's entry in `performance.notes`": 'played note',
    "a part's `mix`": 'track mix',
}


def known_fields():
    """model.KNOWN, read from the module's text: the documentation-only path of CI imports nothing of the skill."""
    import ast

    for node in ast.parse((SCRIPTS / 'musiclib' / 'model.py').read_text(encoding='utf-8')).body:
        if isinstance(node, ast.Assign) and any(getattr(target, 'id', '') == 'KNOWN' for target in node.targets):
            return ast.literal_eval(node.value)
    raise AssertionError('musiclib/model.py has no KNOWN')


def code_of(text):
    """What a page writes as code, as one text: its fenced examples and its code spans."""
    fence = re.compile(r'^```.*?^```', re.S | re.M)
    return '\n'.join(fence.findall(text) + re.findall(r'`([^`\n]+)`', fence.sub('', text)))


def test_schema_pages_name_every_field():
    # Every field validation knows (model.KNOWN) stands as code on a page of the schema, and the first page's table
    # "Where every field is" names each field of the project, its clock, mix and performance, a part, its notes, its
    # performance and its mix exactly once, with the page it stands on.  A field given to the validator without a line
    # in the documents, or moved to another page without the table, fails here.
    refs = SKILL / 'references'
    pages = {name: code_of((refs / name).read_text(encoding='utf-8')) for name in SCHEMA_PAGES}
    known = known_fields()

    def stands(field, page):
        return re.search(rf'(?<!\w){re.escape(field)}(?!\w)', pages[page]) is not None

    missing = sorted(
        (obj, field) for obj, fields in known.items() for field in fields if not any(stands(field, p) for p in pages)
    )
    assert not missing, missing
    table = (refs / 'schema.md').read_text(encoding='utf-8').split('\n## Where every field is\n')[1].split('\n## ')[0]
    rows = [
        [cell.strip() for cell in row.strip().strip('|').split('|')]
        for row in table.split('\n')
        if row.startswith('| ') and '`' in row
    ]
    seen = set()
    for label, here, elsewhere in rows:
        assert label in SCHEMA_OBJECTS and label not in seen, label
        seen.add(label)
        placed = {field: 'schema.md' for field in re.findall(r'`([^`]+)`', here)}
        for part in filter(None, (p.strip() for p in elsewhere.split(' · '))):
            m = re.fullmatch(r'\[([\w.-]+\.md)\]\(\1\): (.*)', part)
            assert m, (label, part)
            for field in re.findall(r'`([^`]+)`', m.group(2)):
                assert field not in placed, (label, field)
                placed[field] = m.group(1)
        want = known[SCHEMA_OBJECTS[label]]
        assert set(placed) == want, (label, sorted(set(placed) ^ want))
        wrong = sorted((field, page) for field, page in placed.items() if page not in pages or not stands(field, page))
        assert not wrong, (label, wrong)
    assert seen == set(SCHEMA_OBJECTS), sorted(set(SCHEMA_OBJECTS) - seen)


def test_every_guide_is_one_step_from_skill_md():
    # A guide reached only through another guide is often read in part or not at all: every Markdown guide in
    # references/ has its row in SKILL.md's reference map, which says when to read it.  The schema's pages are these
    # six and no other, each also named by schema.md's table of pages.
    refs = SKILL / 'references'
    skill = (SKILL / 'SKILL.md').read_text(encoding='utf-8')
    linked = set(re.findall(r'\]\(references/([\w.-]+\.md)', skill.split('\n## Reference map\n')[1]))
    unlinked = sorted(p.name for p in refs.glob('*.md') if p.name not in linked)
    assert not unlinked, unlinked
    assert sorted(p.name for p in refs.glob('schema*.md')) == sorted(SCHEMA_PAGES)
    first = (refs / 'schema.md').read_text(encoding='utf-8').split('\n## ')[0]
    assert all(f']({name})' in first for name in SCHEMA_PAGES[1:]), first[:400]


def test_helper_reference_is_in_step_with_the_docstrings():
    # references/compose-helpers.md and compose-helpers-blocks.md are written from the docstrings of the helpers a
    # composition script calls (tests/helpers_reference.py --write): each is what that writes now, and every public
    # function, class and method of the five modules is on a page or declared one of the modules' own working parts.
    sys.path.insert(0, str(ROOT / 'tests'))
    import helpers_reference

    assert not helpers_reference.unlisted(SKILL), helpers_reference.unlisted(SKILL)
    made = helpers_reference.pages(SKILL)
    assert sorted(made) == ['compose-helpers-blocks.md', 'compose-helpers.md']
    for name, text in made.items():
        assert (SKILL / 'references' / name).read_text(encoding='utf-8') == text, (
            f'{name} is out of step: python tests/helpers_reference.py --write'
        )
    # what the pages are for: each helper's call with its arguments, and the values an argument takes by name
    assert (
        'part.note(bar, beat, pitch, beats, velocity=80, gate=None, timing_ms=None, id=None, **fields)'
        in made['compose-helpers.md']
    )
    assert (
        '`m7b5`' in made['compose-helpers.md']
        and '`afrocuban`' in made['compose-helpers-blocks.md']
        and '`walking`' in made['compose-helpers-blocks.md']
    )


# A short citation in a guide: an author (or the first of several) and a year.
CITATION = re.compile(
    r"\b([A-Z][A-Za-zÀ-ÿ\-]+)(?:'s|’s)?(?:,? (?:and|&) [A-Z][A-Za-zÀ-ÿ'’\-]+| et al\.?)?,? \(?((?:19|20)\d\d)[a-z]?\)?"
)
# Capitalised words that stand before a year and are no author.
NO_AUTHOR = {
    'In',
    'On',
    'By',
    'From',
    'Since',
    'Until',
    'Before',
    'After',
    'Version',
    'December',
    'November',
    'October',
    'September',
    'August',
    'July',
    'June',
    'May',
    'April',
    'March',
    'February',
    'January',
    'Windows',
    'Surge',
    'Dexed',
    'Python',
    'The',
    'Of',
    'And',
    'Around',
    'Between',
    'Read',
    'Circa',
    'Opus',
    'Sonnet',
    'Haiku',
    'Recordings',
}
# Works a guide names through the work that reports them (which is in its list), and one title that reads as a citation.
CITED_THROUGH = {
    ('game-music.md', 'Bresin', '2011'),  # a production study as Eerola, Friberg and Bresin (2013) report it
    ('rock-and-metal.md', 'Attas', '2015'),  # as cited in Hudson (2021)
    ('electronic.md', 'Snoman', '2019'),  # as cited by Smith (2021)
    ('style-map-electronic.md', 'McKinnon', '2007'),  # the encyclopaedia article's own source, named with it
    ('style-map-rock.md', 'Hagen', '2011'),  # as cited in Garza (2021)
    ('style-map-beats.md', 'Dre', '2001'),  # the album 2001
}


def source_lists():
    """references/sources.md by guide: {guide: [entry, ...]}."""
    text = (SKILL / 'references' / 'sources.md').read_text(encoding='utf-8')
    return {
        m.group(1): re.split(r'\n(?=- )', m.group(2).strip())
        for m in re.finditer(r'^## ([\w.-]+\.md)\n(.*?)(?=^## |\Z)', text, re.S | re.M)
    }


def test_guides_keep_their_sources_in_sources_md():
    # A guide's list of sources stands in references/sources.md under the guide's name; the guide keeps the heading
    # and one line that points to it.  A list written into a guide again, a section of sources.md for a guide that
    # is gone, or a guide whose pointer finds no list, fails here.
    refs = SKILL / 'references'
    lists = source_lists()
    assert len(lists) >= 40 and all(entries and entries[0].startswith('- ') for entries in lists.values()), sorted(
        lists
    )
    pointing = set()
    for guide in sorted(refs.glob('*.md')):
        if guide.name == 'sources.md':
            continue
        text = guide.read_text(encoding='utf-8')
        m = re.search(r'^## Sources[^\n]*\n(.*?)(?=^## |\Z)', text, re.S | re.M)
        if m:
            body = m.group(1).strip()
            anchor = heading_anchor(guide.name)
            assert (
                body
                == f'The works cited here by author and year are listed in full in [sources.md](sources.md#{anchor}).'
            ), (guide.name, body[:200])
            pointing.add(guide.name)
    assert pointing == set(lists), sorted(pointing ^ set(lists))


def test_short_citations_find_their_entries():
    # A guide cites a work by author and year.  Each such citation finds an entry holding that name and year: in the
    # guide's own list, in the list of a guide the same paragraph links to, or in a list the guide's own list points to
    # ("...: in [other.md](other.md)").  A citation added without its reference fails here.
    refs = SKILL / 'references'
    lists = source_lists()

    def has(guide, who, year):
        return any(who in entry and year in entry for entry in lists.get(guide, []))

    missing, seen = [], 0
    for guide, own in lists.items():
        body = (refs / guide).read_text(encoding='utf-8').split('\n## Sources')[0]
        pointed = re.findall(r'\]\(([\w.-]+\.md)', '\n'.join(own))
        for paragraph in re.split(r'\n\s*\n|\n(?=- |\| )', body):
            linked = re.findall(r'\]\(([\w.-]+\.md)', paragraph)
            for m in CITATION.finditer(paragraph):
                who, year = m.group(1), m.group(2)
                if who in NO_AUTHOR or (guide, who, year) in CITED_THROUGH:
                    continue
                seen += 1
                if not (has(guide, who, year) or any(has(g, who, year) for g in linked + pointed)):
                    missing.append(f'{guide}: {who} {year}')
    assert seen > 800, seen  # the reading found the citations (913 when this was written)
    assert not missing, missing
