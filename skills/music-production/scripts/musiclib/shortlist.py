"""MIT. `studio.py sounds` since 0.10: the catalog search of musiclib.sounds, its words matched as 0.9.3 matched them,
the words of what a held note does (musiclib.motion) matched whole, and `--without`, which leaves out the patches whose
character holds any word given; then spread over the range as sounds.search spreads it.  Here and not in sounds.py,
which a cached synthesis depends on (render.SYNTHESIS, through surge.py): a change there would make every Surge take be
synthesized again, and a Surge take is not repeatable."""

from collections import Counter

from . import sounds, surge


def motion_terms():
    """The words of what a held note does (musiclib.motion), as phrases and their words ("pitch blip", "blip", "pitch"...);
    none is a word of the catalog's older vocabulary."""
    from .motion import WORDS

    return set(WORDS) | {t for w in WORDS for t in w.split()}


def older(character):
    """A patch's character as 0.9.3's catalog held it: the words of a held note, which 0.10 appended, taken off.  A word
    asked for with --character that is not one of those is matched here, inside the text, as sounds.search matches it, so
    it finds what it found in 0.9.3: matched in the whole text, "bright" also found "brightens" and "brightness swings",
    and 526 patches in place of 336."""
    from .motion import WORDS

    return ', '.join(p for p in character.split(', ') if p and p not in WORDS)


def whole(phrases):
    """Phrases and their words, each matched whole: "pitch blip" holds "pitch blip", "pitch" and "blip"."""
    phrases = list(phrases)
    return set(phrases) | {t for p in phrases for t in p.split()}


def held(character):
    """The words of a held note in a patch's character, as whole phrases and their words."""
    from .motion import WORDS

    return whole(p for p in character.split(', ') if p in WORDS)


def unread(entry, word):
    """Whether a patch is not known to lack the held note's `word` (a phrase, or a word of phrases): it has none of the
    phrases the word covers, and for one of them the figure was not read (None, or no measurement: a silent playing gives
    a measurement of Nones, which --without decays once listed), or a swing reaches the
    word's line with no rate read, so whether it repeats is not known (a gated vibrato of 86 cents passed --without "pitch
    swings")."""
    from .motion import FIGURES, LINES, RATES

    phrases = [p for p in FIGURES if word == p or word in p.split()]
    have = held(entry.get('character', ''))
    measured = entry.get('measured') or {}
    if have & set(phrases):
        return False
    return any(
        measured.get(FIGURES[p]) is None
        or (p in RATES and measured[FIGURES[p]] >= LINES[p] and measured.get(RATES[p]) is None)
        for p in phrases
    )


def named_plugin(own, source):
    """The enabled plugin whose whole name `source` is, or None: its patches alone are listed then (read as a part of a
    name, `aurora` listed `aurora-keys` too, and `luna` a hundred patches of a designer whose name holds it)."""
    asked = (source or '').strip().lower()
    return asked if any(key.split(':')[0] == asked for key in own or ()) else None


def plugin_rows(own, role=None, name=None, source=None, everything=False, centroid=None, attack=None):
    """The enabled plugins' own measured patches (`own`, <plugin>:<id> -> its row) through sounds.search's filters but
    the words, as rows of its form: the role; the name (in its id); the source (the plugin's name: that plugin alone
    where `source` is its whole name, else each whose name holds it); the patches the list hides by default (flagged as
    HIDDEN, no clear pitch in a pitched role, a special role, none measured), which `everything` shows; the probe note's
    ranges."""
    rows, whole_name = [], named_plugin(own, source)
    for key, r in own.items():
        plugin, flags, m = key.split(':')[0], set(r.get('flags') or []), r.get('measured') or {}
        if role and r.get('role') != role.lower():
            continue
        if source and (plugin != whole_name if whole_name else source.lower() not in plugin.lower()):
            continue
        if name and name.lower() not in key.lower():
            continue
        if not everything and (
            flags & sounds.HIDDEN
            or ('no clear pitch' in flags and r.get('role') in sounds.PITCHED)
            or r.get('role') == 'special'
            or 'measured' not in r
        ):
            continue
        if not (sounds.within(m.get('centroid_hz') or None, centroid) and sounds.within(m.get('attack_s'), attack)):
            continue
        rows.append(
            {
                'id': key,
                'role': r.get('role'),
                'character': r.get('character') or '',
                **{k: m.get(k) for k in ('centroid_hz', 'centroid_spread_pct', 'above_2k_pct', 'attack_s', 'tail_s')},
                'source': plugin,
                'category': None,
                'flags': r.get('flags') or [],
                'wheel': (r.get('wheel') or [])[:2],
                'labelled_macros': {k: v['label'] for k, v in (r.get('macros') or {}).items() if v.get('label')},
            }
        )
    return rows


def search(
    role=None,
    character=(),
    name=None,
    source=None,
    limit=25,
    everything=False,
    seed=None,
    centroid=None,
    attack=None,
    without=(),
    own=None,
):
    """sounds.search with the catalog's older words matched as 0.9.3 matched them and the words of a held note matched whole,
    leaving out the patches whose character holds any word of `without`, and those not known to lack a held note's word of
    it (its figure could not be read).  A word, asked for or left out, is checked against the catalog's words as
    sounds.search checks one: an unknown word is refused with the nearest one.  `own`, the enabled plugins' own patches
    (<plugin>:<id> -> its row), are searched with the catalog's as one list: counted with them, and shown among them by the
    same spread, a plugin counting as one more designer."""
    asked = [w.strip().lower() for w in character if w.strip()]
    without = [w.strip().lower() for w in without if w.strip()]
    terms = sorted(
        {
            t
            for e in surge.catalog().values()
            for phrase in e.get('character', '').split(', ')
            if phrase
            for t in [phrase] + phrase.split()
        }
    )
    for w in without:
        if w not in terms:
            raise sounds.unknown('--without', w, terms)
    for w in asked:  # an instrument's name is a name, not a measured character ("electric piano": a test piece met it)
        if w not in terms:
            # the name search suggested, with no count promised: a count was wrong under some mix of the other options in
            # several ways (patches the list hides, --without, a second character word,
            # a --name already given)
            if any(w in (e['name'] + ' ' + e['category']).lower() for e in surge.catalog().values()):
                raise ValueError(
                    f'--character {w!r} is not a word of the measured character, but a word of patch names or categories: '
                    f'search for it with --name {w!r} (with --all for the patches the list hides by default). --character '
                    'takes how a patch sounds: dark, warm, bright, fast, soft, slow, wide and the like.'
                )
    # every match of the other filters and the words (sounds.search checks each word; it matches inside the whole text, which
    # finds every patch 0.9.3 found and more), dark to bright, then the words matched again as said
    every = sounds.search(role, character, name, source, 10**9, everything, None, centroid, attack)
    found = [] if named_plugin(own, source) else every['shown']
    if own:  # dark to bright, as sounds.search orders its own
        found = sorted(
            found + plugin_rows(own, role, name, source, everything, centroid, attack),
            key=lambda r: (r['centroid_hz'] is None, r['centroid_hz'] or 0, r['id']),
        )
    timed = motion_terms()
    rows = [
        r for r in found if all(w in held(r['character']) if w in timed else w in older(r['character']) for w in asked)
    ]
    note = every['note']
    if without:
        entries = {**surge.catalog(), **(own or {})}
        # whole, as 0.10 matched them
        lacking = [r for r in rows if not set(without) & whole(p for p in r['character'].split(', ') if p)]
        known = [r for r in lacking if not any(unread(entries.get(r['id'], {}), w) for w in without if w in timed)]
        note += f' {len(rows) - len(known)} left out by --without {", ".join(without)}'
        note += (
            f' ({len(lacking) - len(known)} of them because the figure could not be read).'
            if len(lacking) > len(known)
            else '.'
        )
        rows = known
    shown = sounds.spread(rows, limit, seed)
    if len(rows) > len(shown):
        note += (
            f' {len(shown)} of {len(rows)} matches, spread over the range and the designers'
            + (
                " and picked by this piece's seed"
                if seed is not None
                else "; pass the piece's --seed for its own picks"
            )
            + '; --limit shows more.'
        )
    theirs = Counter(r['source'] for r in rows if own and r['id'] in own)
    if theirs:
        each = ', '.join(f'{name} {n}' for name, n in sorted(theirs.items()))
        note += (
            f" Of the matches, plugins' own patches: {each}. --source <plugin> lists one plugin's alone. start and "
            "audition name one surge:<plugin>:<id>, a part's surge.preset <plugin>:<id>."
        )
    return {'count': len(rows), 'shown': shown, 'note': note}
