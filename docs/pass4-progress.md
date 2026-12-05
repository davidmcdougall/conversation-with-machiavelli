# Review pass 4 (Argument notes): progress note

Resume from here. Prompt: David's review pass 4 prompt of 2026-12-05.
Started 2026-12-05 from 1af8325 (tree clean). Model: claude-opus-5-5.

Rule applied: every Argument note is cut to one or two sentences of
interpretation (what is at stake in the paragraph, or how it moves the
dispute), never a paraphrase of the text beside it; a note that only
restated the text is deleted. Any `[[ID]]` link an Argument note carried
is kept in that paragraph, moved into a Cross-reference note where the
Argument note went. History notes are untouched. Each cut file carries an
`argument_cut:` front-matter line.

Per batch: edit, `build.py --all`, `validate`, `state --check`,
`checklinks`, commit, update this note.

## Batches

- [x] 1. I.1, I.2, I.3, I.4, I.5, I.6, I.7, I.8 (also: the about page's
      description of Argument notes, in `scripts/build.py`)
- [x] 2. I.9, I.10, I.11, I.12, I.14, I.16, I.23, I.24
- [x] 3. I.25, I.26, I.28, I.29, I.30, I.32, I.39, I.40
- [x] 4. I.47, I.49, I.58, I.60, II.proem, II.10, II.12, II.13
- [x] 5. II.14, II.15, II.19, II.24, III.17, III.19, III.24
- [x] Cold check by a separate subagent (model recorded)
- [x] CHANGELOG entry; full diff to `Claude outputs/pass4.diff`

## Cold check (done 2026-12-05)

Four separate reviewers (claude-opus-5-5), none of which had seen the
drafting, read every Argument note against the Italian and English beside
it, ten or so pairs each. They checked 307 notes and made about 125
findings: notes that still paraphrased, notes that dropped a condition or
hedge in the text (`credo`, `forse`, "almost always", "many times"), a few
misreadings, and some places where the text needed a note it lacked. No
note ran over two sentences. The fixes were applied as the reviewers
proposed, or reworded where a proposal itself overstated. Three more notes
that only restated the text were deleted (Machiavelli I.1.01, I.2.01,
III.19.01). The one reading-adjacent point, the reversed "the one ... the
other" at Machiavelli I.14.04, is glossed in its note and leaves the
reading unchanged.
