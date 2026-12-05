# Review pass 5 (amateur navigation): progress note

Resume from here. Prompt: David's review pass 5 prompt of 2026-12-05 (row 5
of the plan in `docs/review-2026-11-25.md`).
Started 2026-12-05 from 272308c (tree clean). Model: claude-opus-5-5.

Per batch: edit, `build.py --all`, `validate`, `state --check`,
`checklinks`, commit, update this note.

## Batches

- [x] 1. Reference pages: glossary, names, Latin words and introduction
      published; decision log in its final form; every mention of them on
      a page linked (to the row where the term has one). 836 of 895
      glossary mentions, 87 of 89 names and 9 of 10 Latin open the row of
      the term the note has just named; the rest open the page.
      `register.md` and `problematic.md` stay working files and link to the
      repository. Two notes (FG I.10, I.11) cited `problematic.md` for the
      four acts; they now cite the glossary's `non so già`.
- [x] 2. Pair pages: a jump link to the reply and back; commentary
      (Argument, History, Cross-reference) shown by default; notes and
      variants behind a toggle; contrast checked to WCAG AA. Muted and
      faint text recoloured: light #4A504C / #606662 (7.1 and 5.1 on the
      paper, 6.6 and 4.7 on the sunk panels), dark #ABB1AB / #8C928D (8.1
      and 5.6; 7.5 and 5.1). Every other text colour already passed. The
      toggle opens itself when a marker or a URL points into it (checked
      in headless Chrome).
- [x] 3–4. Editor's summaries cut to three sentences (at most 75 words)
      ending with Guicciardini's move; a one-line gist, a move and theme
      tags for each pair, in the front matter of the Guicciardini
      translation; five pairs marked `start_here`. Done for all 39 in one
      commit, since they were drafted together. Rule recorded as D516 and in
      `register.md`; themes named in `apparatus/themes.md`. Moves: 21
      distinguishes, 14 corrects the evidence, 3 concedes, 1 rejects as
      impertinent. Cold check owed.
- [x] 5. Index: gists, moves, a start-here set (I.4, I.7, I.12, I.58,
      II.24: one pair for each move), theme tags with a Themes section,
      Pagefind search (index built at deploy, not committed; pinned
      pagefind 1.6.0; tested locally: 44 pages indexed, a query returns
      pair pages and glossary rows). The index, 404 and decision log are
      not indexed.
- [x] Cold check by separate subagents (claude-opus-5-5), none of which had
      seen the work: three read the 39 summaries, gists, moves and themes
      against the Italian and English (57 findings), one read the built
      site as a first-time reader, desktop and phone, light and dark (10
      findings). See below.
- [ ] CHANGELOG entry; full diff to `Claude outputs/pass5.diff`

## Cold check (done 2026-12-05)

Summaries: as in pass 4, the commonest finding was a dropped hedge or
condition (`credo`, `forse`, `quasi`, "many other cities", "at times"), and
some Machiavelli sentences lacked his reason or scope. 33 summaries were
revised, mostly as the reviewers proposed. Five moves changed: I.1, I.39,
I.47, I.58 and III.17 to "distinguishes". With I.58 changed, no reply's
main turn is "rejects as impertinent"; Guicciardini's "impertinente" at
I.58 is a side turn. Final count: 26 distinguishes, 11 corrects the
evidence, 2 concedes. Gists for I.23, I.39 and I.49 were shortened or
made neutral; II.proem gains Florence and Italy, III.17 trades Rome for
justice.

Site: fixed the glossary filter (it hid its own box), wrong-row name
links (the English-name fallback now links only when the name stands
right before the mention: 58 of 89 name mentions now open a row, the rest
the page), short-word glossary lookups, note markers that made 17 pages
scroll sideways on phones, the decision log's width on phones, *virtù*
shown as markdown in the II.19 title and rubric, search result links
under the Pages path, the search placeholder's contrast, a stronger
highlight for a linked row, "put to David" / "ruled by David" (now "the
editor") and "SCOPE §3" on pair pages, file names in the list footers, and
an explanation of the four moves on the contents page.

Left open (not this pass's scope): note 3 at I.12 and unanchored notes on
18 other pairs sit in the numbered sequence without a marker; I.12's
variant entries against M contradict note 4 on `religione`; the
introduction calls I.4 a rejection where the contents page says
"distinguishes" (for David's rewrite); some glossary rows are only a
ruling number and paragraph references; the Capitano link at II.24 lands
on the Florentine magistracy.
