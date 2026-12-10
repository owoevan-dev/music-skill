"""Repository tests: packaging, links, privacy, the examples and the skill's own selfcheck.

Run from the repository root: python -m pytest -q tests
Set MUSIC_SKILL_CONFIG to a renderer configuration written by bootstrap.py to include the render checks."""
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / 'skills' / 'music-production'
SCRIPTS = SKILL / 'scripts'
BEFORE_AFTER = ROOT / 'examples' / 'before-after'
AGENT_PIECES = {  # folder: the agent's script and its arguments, as the example's README gives them
    'noon-comes-down-the-canyon': ('compose.py', ['--keep']),
    'raft-of-lace': ('compose.py', []),
    'neon-cloverleaf': ('compose.py', []),
    'heron-hour': ('compose.py', []),
    'below-the-bungalow': ('compose.py', []),
    'a-braid-of-three-roads': ('compose.py', []),
    'the-haystack-beacons': ('compose.py', []),
    'the-florist-rows-home': ('compose.py', []),
    'halftime-at-dusk': ('compose.py', []),
}
KEEPS_ITS_PROJECT = {'noon-comes-down-the-canyon'}  # its README runs it beside the published project, whose performance it keeps
# Runs an agent's script with what the configured sound banks gave for the instruments it names (the example's presets.json) in
# their place, so that no bank is needed here.
RUN_SCRIPT = '''
import json, os, runpy, sys
sys.path.insert(0, sys.argv[1])
from musiclib import builder
presets = json.load(open('presets.json', encoding='utf-8'))
builder.Song._preset = lambda self, ident, instrument: presets[instrument]
sys.argv = [sys.argv[2], *sys.argv[3:]]
runpy.run_path(sys.argv[0], run_name='__main__')
'''
CONFIG = os.environ.get('MUSIC_SKILL_CONFIG') or None   # empty, as CI's documentation-only path sets it: none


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
    markets = load(ROOT / '.claude-plugin' / 'marketplace.json'), load(ROOT / '.agents' / 'plugins' / 'marketplace.json')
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
    text = ''.join(part[1:-1] if part.startswith('`') else re.sub(r'</?[A-Za-z][A-Za-z0-9-]*(\s[^<>]*)?/?>', '', part)
                   for part in parts)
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
    inside code is the code's, and a "<!--" shown in inline code opens nothing (the Astra reviews of 0.10's whole and of its
    fixes: taken one kind after another, each order lost a real link)."""
    out, i, n = [], 0, len(text)
    while i < n:
        if i == 0 or text[i - 1] == '\n':
            fence = re.match(r' {0,3}(`{3,}|~{3,})', text[i:i + 64])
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
            out.append(ticks)   # no closing run in its paragraph: the backticks are text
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
    name written as plain text, which no reader can follow (GPT Pro's final review of 0.9.3; the Astra reviews of 0.10's
    step 2, step 3, the whole and its fixes)."""
    prose = re.sub(r'(?m)(?:^[ \t]*\n|\A)(?:(?: {4}|\t)[^\n]*(?:\n|\Z))+', '\n', text)        # indented blocks
    prose = prose_of(prose)                                                                    # fences, comments, inline code
    prose = re.sub(r'(?<!\\)((?:\\\\)*)\\\[', r'\1', prose)                                    # an escaped bracket
    prose = re.sub(r'!\[[^\]]*\](?:\([^)]*\)|\[[^\]]*\])?', '', prose)                          # images
    targets = re.findall(r'\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+["\'(][^)]*)?\)', prose)
    label = lambda s: ' '.join(s.lower().split())
    defs = {label(k): v for k, v in re.findall(r'(?m)^ {0,3}\[([^\]]+)\]:[ \t]*<?([^\s>]+)', prose)}
    rest = re.sub(r'(?m)^ {0,3}\[[^\]]+\]:.*$', '', prose)
    used = {label(b or a) for a, b in re.findall(r'\[([^\]]*)\]\[([^\]]*)\]', rest)}
    used |= {label(a) for a in re.findall(r'\[([^\]]+)\](?![\[(:])', rest)}
    targets += [v for k, v in defs.items() if k in used]
    targets += [a or b or c for a, b, c in re.findall(r'<a\s(?:[^>]*?\s)?href\s*=\s*(?:"([^"]*)"|\'([^\']*)\'|([^\s>"\']+))', prose, re.I | re.S)]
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


# FreePats credits its SF2 assembly with this address; the selfcheck tests that an absolute archive member is refused.
ALLOWED = ("'C:/x.sf2'",)
PERSONAL = [re.compile(p) for p in (
    r'(?<![A-Za-z])[A-Za-z]:[\\/](?!/)', r'[\\/]Users[\\/]', r'[\\/]home[\\/]\w', r'\bsk-[A-Za-z0-9_-]{16,}',
    r'[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}\b', r'(?i)api[_-]?key\s*[:=]\s*[\'"]?\w{12,}')]


def repository_files():
    """The repository's own files: git's list in a checkout (a local .venv or render is not part of it), every file in
    an unpacked archive, and in a tree git lists nothing of (an export not staged yet, whose files the tests checked
    none of: an empty out.wav reached the export so)."""
    try:
        listed = subprocess.run(['git', 'ls-files', '-z'], cwd=ROOT, capture_output=True, check=True).stdout.decode('utf-8')
        files = [ROOT / f for f in listed.split('\0') if f]
        if files:
            return files
    except (OSError, subprocess.CalledProcessError):
        pass
    return [p for p in ROOT.rglob('*') if p.is_file() and not {'.git', '__pycache__', '.pytest_cache'} & set(p.relative_to(ROOT).parts)]


def test_no_personal_data():
    """Nothing of the people who made it: no paths on their machines, no keys, no addresses."""
    hits = []
    for p in repository_files():
        if not p.is_file() or {'.git', '__pycache__', '.pytest_cache'} & set(p.parts) or p.resolve() == Path(__file__).resolve():
            continue
        if p.suffix == '.mp3':
            data = p.read_bytes()
            size = (data[6] << 21 | data[7] << 14 | data[8] << 7 | data[9]) if data[:3] == b'ID3' else 0
            if re.search(rb'[A-Za-z]:\\|/Users/|/home/|@', data[10:10 + size]):  # the ID3 tags, not the audio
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
    return 0 < k < len(line) - 1 and all(ord(c) > 127 and unicodedata.category(c)[0] in 'LM' for c in (line[k - 1], line[k + 1]))


def test_no_hidden_characters():
    """No text file holds a character that does not show: bidirectional controls, zero-width characters, a byte order
    mark, other format or control characters.  A reader cannot see them and a viewer may reorder the text around them
    (Trojan Source, CVE-2021-42574); code that needs one writes its escape.  A README in another language may hold a
    zero-width space, non-joiner or joiner between two letters of its script, as the language is written."""
    hits = []
    for p in repository_files():
        if not p.is_file() or {'.git', '__pycache__', '.pytest_cache'} & set(p.parts):
            continue
        if p.suffix not in ('.py', '.md', '.json', '.txt', '.tsv', '.yaml', '.yml', '.toml', '.cfg', '.svg', ''):
            continue
        translation = p.parent == ROOT and re.fullmatch(r'README\..+\.md', p.name)
        # split on LF alone: splitlines() also breaks at U+2028, U+2029, U+0085, VT, FF and FS to RS, and so would drop
        # the very separators this looks for (the Astra review of the fixes for 0.8.0); CR is a line ending's part
        for i, line in enumerate(p.read_text(encoding='utf-8', errors='replace').split('\n'), 1):
            line = line.removesuffix('\r')
            bad = sorted({f'U+{ord(c):04X} {unicodedata.name(c, "")}'.rstrip() for k, c in enumerate(line)
                          if unicodedata.category(c) in ('Cc', 'Cf', 'Zl', 'Zp', 'Co', 'Cs') and c != '\t'
                          and not (translation and c in JOINERS and between_letters(line, k))})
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
    r = subprocess.run([sys.executable, '-c', RUN_SCRIPT, str(SCRIPTS), script, *args], capture_output=True, text=True, encoding='utf-8', errors='replace',
                       cwd=tmp_path, env={**os.environ, 'PYTHONPATH': str(SCRIPTS), 'PYTHONDONTWRITEBYTECODE': '1'})
    assert r.returncode == 0, r.stderr[-2000:]
    sys.path.insert(0, str(SCRIPTS))
    from musiclib.model import validate
    made = load(tmp_path / 'song.json')
    validate(made)  # the renderer's checks: a pitch written 60.0 equals 60 once parsed, but does not render
    assert made == published


def test_examples_group_installs_the_examples_banks():
    """`fetch_soundbanks.py --only examples`, as each example's README says, installs the sound banks the examples'
    projects name, and only those."""
    projects = [p for p in map(load, (ROOT / 'examples').glob('*/*.json')) if isinstance(p, dict)]  # beside a project: lists of decisions, words
    named = {t['soundfont'] for p in projects for t in p.get('tracks', []) if t.get('soundfont') not in (None, 'default')}
    assert set(load(SKILL / 'references' / 'soundbank-lock.json')['groups']['examples']) == named


RECORDINGS = 'https://github.com/owoevan-dev/music-skill/releases/download/examples-6/'


def test_recordings_are_release_assets():
    """The example recordings are assets of the release examples-6: each language's README links the nine pieces there,
    each example folder its own piece, and no recording is a repository file."""
    pieces = {f'{folder}.mp3' for folder in AGENT_PIECES}
    expected = {**{f'README{s}.md': pieces for s in ('', '.ja', '.ko', '.zh-CN', '.zh-TW')},
                **{f'examples/{folder}/README.md': {f'{folder}.mp3'} for folder in AGENT_PIECES}}
    for name, recordings in expected.items():
        text = (ROOT / name).read_text(encoding='utf-8')
        links = re.findall(r'\]\(([^)\s]+\.mp3)\)', text) + re.findall(r'href="([^"\s]+\.mp3)"', text)  # Markdown links and HTML ones
        assert all(link.startswith(RECORDINGS) for link in links) and {link[len(RECORDINGS):] for link in links} == recordings, name
    assert not [p for p in repository_files() if p.is_file() and p.suffix.lower() in ('.mp3', '.wav', '.flac', '.ogg')]


def test_requirements_pin_numpy_by_hash():
    """requirements.txt names NumPy with the SHA-256 of every file PyPI publishes for the pinned version (pip's
    hash-checking mode), one pinned version per Python range and nothing else, so pip installs NumPy only as published."""
    lines = [l.strip() for l in (SKILL / 'requirements.txt').read_text(encoding='utf-8').splitlines() if l.strip() and not l.lstrip().startswith('#')]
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
    # 0.14: `plugin add` (musiclib/pluginstall.py) and the trusted list's items (`install`) fetch too, on the user's word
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
        if not p.is_file() or {'.git', '__pycache__', '.pytest_cache'} & set(p.parts):
            continue
        assert p.stat().st_size < 5 * 2**20, f'{p.relative_to(ROOT)} is 5 MiB or larger'
        if p.suffix.lower() not in ('.png', '.jpg', '.jpeg', '.gif', '.webp'):
            assert b'\0' not in p.read_bytes(), f'{p.relative_to(ROOT)} is a binary file'


def test_before_after_example(tmp_path):
    """The before-and-after example as its README runs it: the script writes the published project, and the revision
    changes the flute's held note in bar 5 and nothing else."""
    r = subprocess.run([sys.executable, str(BEFORE_AFTER / 'porch_light.py'), str(tmp_path)],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    assert r.returncode == 0, r.stderr[-2000:]
    before = load(BEFORE_AFTER / 'porch_light.json')
    assert load(tmp_path / 'song.json') == before and before['mix']['chain'] == 'bus'
    assert not any(t.get('soundfont') for t in before['tracks']), 'every part plays on the default bank'
    r = subprocess.run([sys.executable, str(SCRIPTS / 'studio.py'), 'revise', str(tmp_path / 'song.json'), '--track', 'flute',
                        '--note', 'flute_b005_n000', '--pitch', '76', '--output', str(tmp_path / 'song_r2.json')],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    assert r.returncode == 0, r.stderr[-2000:]
    after = load(tmp_path / 'song_r2.json')
    assert [h['note'] for h in after.pop('revision_history')] == ['flute_b005_n000']
    changed = [(n['id'], n['pitch'], m['pitch']) for t, u in zip(before['tracks'], after['tracks'])
               for n, m in zip(t['notes'], u['notes']) if n != m]
    assert changed == [('flute_b005_n000', 73, 76)]
    after['tracks'] = before['tracks']
    assert after == before


def test_selfcheck(tmp_path):
    work = tmp_path / 'selfcheck'
    cmd = [sys.executable, str(SCRIPTS / 'selfcheck.py'), '--work', str(work)] + (['--config', CONFIG] if CONFIG else [])
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-3000:]
    report = load(work / 'selfcheck_report.json')
    assert report['status'] == 'PASS' and all(c['passed'] for c in report['checks'])
    assert len(report['checks']) == (315 if CONFIG else 245), [c['name'] for c in report['checks']]


def test_ci_scope_takes_only_prose_as_documentation():
    # CI's fast path (tests/ci_scope.py) is for prose alone: code, a test, the workflow, a table, an example, the two
    # Markdown files the code reads, a plugin pack's guide, either side of a rename into Markdown and an empty list take
    # the full path.
    sys.path.insert(0, str(ROOT / 'tests'))
    import ci_scope
    packs = ci_scope.pack_folders(ROOT)
    example = next(p for p in packs if p.endswith('references/plugin-example/'))
    judge = lambda *lines: ci_scope.docs_only(list(lines), packs)  # noqa: E731
    prose = ('M\tREADME.md', 'A\tdocs/images/roll.png', 'M\t.github/DISCUSSION_TEMPLATE/ideas.yml',
             'M\tskills/music-production/references/setup.md')
    assert judge(*prose)
    for line in ('M\tskills/music-production/scripts/studio.py', 'M\ttests/test_repository.py', 'M\t.github/workflows/tests.yml',
                 'M\tskills/music-production/references/surge-presets.json', 'A\texamples/x/song.json',
                 'M\tskills/music-production/SKILL.md', 'M\tskills/music-production/references/soundbank-presets.md',
                 f'M\t{example}guides/example.md', 'D\tskills/music-production/scripts/old.py'):
        assert not judge(*prose, line), line
    assert not judge('D\tskills/music-production/references/x.py', 'A\tskills/music-production/references/x.md')
    assert not judge() and not judge('not a status line')
    out = subprocess.run([sys.executable, str(ROOT / 'tests' / 'ci_scope.py')], input='M\tREADME.md\n', capture_output=True,
                         text=True, cwd=ROOT).stdout
    assert out.strip() == 'docs_only=true', out


# .md strings in the product's code that name no file the skill reads, each counted by its module
DECLARED_MARKDOWN = {('musiclib/review.py', 'arrangement.md'): 2,   # review's output, written into its --output folder
                     ('musiclib/builder.py', 'decisions.md'): 1}    # the project's own decisions, beside its script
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
                if isinstance(last, ast.Constant) and isinstance(last.value, str) and last.value.lower().endswith('.md') \
                        and ' ' not in last.value:
                    count(unresolved, (rel, 'f-string', ast.unparse(node)))
            elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add) and isinstance(node.right, ast.Constant) \
                    and isinstance(node.right.value, str) and node.right.value.lower().endswith('.md') and ' ' not in node.right.value:
                count(unresolved, (rel, 'sum', ast.unparse(node)))
    assert declared == DECLARED_MARKDOWN, declared   # a declared string gone, or used more or less often
    assert unresolved == DECLARED_UNRESOLVED, unresolved
    found = set()
    for name, where in sorted(names.items()):
        files = sorted(p for p in SKILL.rglob(name) if p.is_file())
        # one file of that name in the skill, or the classifier cannot know which a reader opens (a second
        # soundbank-presets.md under references/banks/, read by the code, passed while the list named the other)
        assert len(files) == 1, (name, where, [p.relative_to(SKILL).as_posix() for p in files])
        found.add(files[0].relative_to(ROOT).as_posix())
    assert found == set(ci_scope.RUNTIME_MARKDOWN), (found, ci_scope.RUNTIME_MARKDOWN)
