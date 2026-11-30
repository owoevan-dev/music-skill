stiffness:stabs: the stabs are the style's polysynth hits, short chords struck and released as one block, as a sequenced 1980s polysynth plays them. Their movement is in the rhythm (1, 2+, 4 against the lead's 2, 3+, 4+; a bar of its own at the half of each section; a push into bars 53 and 61) and in the voice-led top note; the held, overlapping motion is the pads' job.

parallels: the arpeggio and the bass meet in octaves or fifths for one sixteenth at a chord's root; the arpeggio is a broken chord over the bass, not a second voice, and the bass is sequenced. The lead doubled an octave down in the return is a doubling meant as one line.

vertical: what is left are passing tones of the octave doubling on its two sounds, lead2 and lead3 (F sharp against a held G, A against a held B flat, half a beat to a beat long) under the same notes in the lead, and two pushes where the next chord's tone is struck an eighth early over the old one. The chordal parts are voiced against every melody (voice_lead's `against`), so nothing is held against a long melody note; taking these out would break the stepwise hook.

builtin_preset:sub: a plain sine on the octave-folded root under the gallop bass and alone in the tunnel. It must be the same at every note and carry nothing above its fundamental; a patch with a character of its own would be a second bass.

builtin_preset:riser: the built-in noise riser's filter opens over 8 s and the two notes are 7.8 s and 8.3 s long, so it reaches its top where the bar ends, on every render alike.

builtin_preset:rev: the built-in reverse cymbal swells for 2 s and its notes are one bar (2.22 s), ending on the downbeat; a fixed, repeatable noise swell is all the place needs.

Treatment, shared: the kick, the bass and (in the tunnel and from the return on) the sub carry the lows and nothing else does: every other part has a high-pass about an octave under its lowest note, the pads and the arpeggio duck to the kick, the mix is mono under 120 Hz. The snare is the one part with the gated room (kit.gated_ms, the style's documented treatment), doubled from the chorus on by a sampled Power kit snare whose reverb (Surge XT Reverb 2) is cut by a pattern gate after three sixteenths; the tunnel has a snare of its own, lower and gated longer (560 ms), because the tiles of the story are the place where the snare is heard alone. The pad and the stabs take Surge XT's chorus (documented on 1980s polysynths). The arpeggio takes a dotted-eighth ping-pong delay (documented). The intercom is band-limited and bit-crushed: it is a voice through a grille. Lead and keys are left without drive or modulation of their own: the patches bring it, and the lead must stay in front.

Sounds: every Surge patch was first played on this piece's own notes and its stem measured for pitch. Of the first choice, lead benny, counter horns_2 and pad string_machine_9 measured an octave above the written note, delicate an octave and a fraction off it, and the pluck lighter and the bass multisaw_ring had little fundamental (lighter also a negative left/right correlation). They were replaced by patches whose partials are the written note's: some_analog, reso_brassy, juno_60_strings, nice_and_elegant_retro, pie, x0x_bassline.

Form: the same approach bar (D, a suspended fourth resolving) ends every turn of the hook and leaves another way each time: E in the verse, C in the tunnel, G minor on the upper deck (the F sharp that twice fell back to E is there the leading tone of G), and home to G major through the minor subdominant. This is the one expectation turned before it is met.

vocab:electronic.rhythm.tresillo-ostinato: the arpeggio strikes its accent note in groups of 3+3+2 sixteenths over the steady eighths of the bass; in the verse the pattern itself thins to the tresillo.

vocab:electronic.device.continuous-process: low-passes opening over the intro, the ramp and the gate (arpeggio, pad, intercom).

Loudness: a dense electronic master at -12 LUFS with the soft clipper on (`loudness: "loud"`), between streaming's -14 and the club level; chosen so that the limiter has little to do and the return keeps its step up.

Plan change after r2: the return and the upper deck gained lead3. The first plan had one octave doubling near the middle; r2 measured the return about as narrow as the hook (L/R correlation 0.88 against 0.90), so the same line now plays on two sounds, one to each side, and the arrival differs in width as well as in level.
