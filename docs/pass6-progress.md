# Review pass 6 (Conversation view): progress note

<!-- SPDX-License-Identifier: CC0-1.0 -->

Resume from here. Prompt: David's "Yes" of 2026-12-06 to starting review
pass 6 (row 6 of the plan in `docs/review-2026-11-25.md`).
Started 2026-12-06 from 4634f64 (tree clean, pushed). Model: claude-opus-5-5.

Per batch: edit, `build.py --all`, `validate`, `state --check`,
`checklinks`, commit, update this note.

## Audit (done 2026-12-06)

The plan asks first which paragraphs lack a mapping. The pairing map
claims only chapter-level responses and says that paragraph alignment
"must be argued per unit" in the annotations. The audit therefore counts,
for each of Guicciardini's 77 paragraphs, the Machiavelli paragraphs of the
same chapter that the commentary links to it, in either direction: a
`[[NM-DISC…]]` in the Guicciardini paragraph's notes, or a `[[FG-CONS…]]`
in the Machiavelli paragraph's notes.

- 76 of 77 paragraphs have at least one link. The one without is I.2 .05,
  whose Argument note names "the mixture Machiavelli described" without a
  link.
- 17 of the 39 replies are a single paragraph, answering most or all of
  the chapter (the notes link II.15 and II.proem to all seven of
  Machiavelli's paragraphs).
- The mapping is many-to-many and does not keep Machiavelli's order: at
  I.16 the second paragraph answers Machiavelli's last, and the third to
  fifth go back to his third to eighth. Placing each reply paragraph in a
  row beside "its" Machiavelli paragraph would put Guicciardini's text out
  of his order, or leave most of it beside the wrong paragraph.
- Not every link is an answer. The notes say plainly where Guicciardini
  does not take a passage up ("passes over … in silence", "says nothing
  of Appius", "does not take up this limit"). 12 such links, in 10 pairs,
  are left out of the mapping. Where a note says a passage is not taken up
  but another note says the reply answers it in part (II.10 .06, III.17
  .03, I.32 .01), the link is kept.

## Batches

- [x] 1. Pass 5 rulings recorded (review log, D516); this note.
- [x] 2. The mapping: an `answers:` block in the front matter of each
      Guicciardini annotation file; a Cross-reference note for I.2 .05;
      the rule as D517; validate check 7.
- [x] 3. The view: `pairs/<pair>-side.html` for each pair, linked from the
      pair page and the About page. The chapter and the reply in two
      panes, each whole and in its own order (a row-by-row layout would
      have reordered Guicciardini, see the audit). Each reply paragraph
      lists "Answers Machiavelli ¶…" and each chapter paragraph "Answered by
      Guicciardini ¶…"; a link brings its paragraph into view in the other
      pane and marks what the reply paragraph answers. On a wide screen,
      reading down the reply brings the chapter along. On a phone the two
      are tabs, and the links switch between them. Each paragraph number
      opens the full page, where the notes are. Without JavaScript the
      links are plain anchors and both texts show. The pages are not in the
      search index or the sitemap, so search finds each pair once. The
      mapping is also in `site/data/edition.json` (`answers`). Checked in
      headless Chrome: wide and phone, light and dark, a link, the follow,
      a URL pointing at a reply paragraph; no console errors.
- [x] Cold check by separate subagents (claude-opus-5-5), none of which
      had seen the work: three read the 77 mappings against the Italian,
      the English and the notes (40 findings), one read and tested the
      side-by-side pages as a first-time reader, wide and phone, light and
      dark, with and without JavaScript (9 findings). See below.
- [ ] CHANGELOG entry; full diff to `Claude outputs/pass6.diff`.

## Cold check (done 2026-12-07)

Mapping. As with the hedges in passes 4 and 5, the commonest finding was
a link the notes themselves qualify: "does not take up this premise",
"the word, not the thing", "an editorial observation". My first pass
caught such phrases only in the sentence that carried the link, and
missed them where the qualification stood in a neighbouring sentence. 22
listings were removed (among them I.39, I.40 .10, I.47 .03–.05, I.60 .03,
II.14 .01, II.24 .13, III.19 .01). 13 were added, each with a new
Cross-reference sentence quoting the Italian that shows the answer (I.1
.05, .07, .08; I.2 .04; I.3 .02; I.7 .06; I.8 .05; I.12 .05; I.16 .06;
I.23 .04; I.29 .07; I.58 .02; III.24 .03). The order of the list now
matters: the first paragraph is the one the reply chiefly answers, which
the page brings into view first (20 reply paragraphs changed their first
listing). The new note at I.2 .05 was hedged and re-grounded on duration.
Rejected: III.17 .03 stays, because the Machiavelli note says the reply
answers that paragraph's precept and example; II.10 .06 stays.

Pages. Fixed: the follow never reached a short last paragraph (the
reading line is now 30% down the pane, and the end of the pane picks the
last paragraph); the panes could not be scrolled from the keyboard (now
focusable, with a visible outline); a wheel over a pane did not bring the
panes up to fill the window (it now does); the follow overrode a reader
who had moved the chapter by hand (it now waits two paragraphs); the
phone tabs lost the reader's place; `#c-…` links landed badly; without
JavaScript the two languages ran together and the language buttons did
nothing; on opening, the chapter did not show what the first reply
paragraph answers. Focus now moves to the paragraph a link brings into
view, and the links name their paragraph for screen readers.
