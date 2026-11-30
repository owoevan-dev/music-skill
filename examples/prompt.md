# The prompt each piece was made from

Each of the nine pieces in these examples was made by one agent session of Claude Opus 5.5 (xhigh effort) from one message: the opening below,
the same for all nine, followed by the piece's own brief. Nobody replied to the agent while it worked, and nobody edited the notes it wrote.
Every brief was run once, and all nine pieces are here.

## The opening

> Make one piece of original instrumental music with the music-production skill (version 0.12.0), from the brief at the end. Work alone in the folder `<the piece's folder>` and in one take: nobody will answer questions or give feedback, so decide everything yourself and finish the piece.
>
> Rules
> - Use the copy of the music-production skill in `<skill folder>`, and no other: read its SKILL.md there, follow its steps and run its scripts from that folder. A note in this machine's instructions about which copy of the skill to use does not apply to this session. Render, review, round and audition with --config `<config>`, where the sound banks, Surge XT and its patches are set up. Set TMP and TEMP to `<temp folder>` first. Do not install or download anything, and delete files only with the skill's `studio.py clean`.
> - Create and change files only in the folder named above. No subagents, no commits, nothing uploaded or published.
> - Entirely original: do not quote or imitate the melody, chord progression or title of an existing work, nor a particular piece by a particular composer, band or singer.
> - One Python script writes every note into song.json. Mix on the bus chain with the rules of version 2. Review, render and analyze, then revise from what they point out, at least one more round, each render in a new folder. Every review question gets a musical decision: a change, or a written reason for keeping it.
> - You cannot hear the music. Do not say how it sounds; measurements are only measurements.
> - Leave in the folder: the script, song.json, the final render folder and NOTES.md in English (title, style, length, tempo and key; instruments, banks and patches; the sections; what changed in each round and why; the final measurements and any warning left). End your last message with the path of the final preview.mp3 and, if you can read them, the time and tokens the piece took.
>
> Brief

The message ended with the brief. Four folders of the machine the sessions ran on are written here as `<the piece's folder>`,
`<skill folder>` (a copy of this version of the skill), `<config>` (the renderer's configuration file) and `<temp folder>`; nothing else is changed.
That machine had an earlier version of the skill installed, which its own instructions named; hence the line about the copy to use.

## The pieces

| Piece | What it is |
|---|---|
| [Noon Comes Down the Canyon](noon-comes-down-the-canyon) | indie rock and folk-pop, for a band |
| [Raft of Lace](raft-of-lace) | a virtuoso solo piano, in the manner of an anime theme |
| [Neon Cloverleaf](neon-cloverleaf) | synthwave, an evening drive |
| [Heron Hour](heron-hour) | a lo-fi beat for studying, which loops |
| [Below the Bungalow](below-the-bungalow) | melodic house |
| [A Braid of Three Roads](a-braid-of-three-roads) | a fantasy adventure theme, Celtic in colour |
| [The Haystack Beacons](the-haystack-beacons) | an epic trailer cue, for full orchestra |
| [The Florist Rows Home](the-florist-rows-home) | a relaxed swing tune, for a jazz quartet |
| [Halftime at Dusk](halftime-at-dusk) | a gentle solo piano |

Each piece's page gives its brief word for word.

The sessions were started by another agent session, which sent each the message and nothing else.

The pieces were made with a copy of this version taken before its release. Each recording is the agent's project rendered with the skill and the
sound banks of this version; the notes and the mix are the agent's. (The six examples of 0.7.0, by six models, are on the release
[examples-5](https://github.com/owoevan-dev/music-skill/releases/tag/examples-5).)
